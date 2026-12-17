"""Integra as soluções independentes do apoio. Rigidez do fuste por unidade de área."""
from functools import lru_cache
import json
from pathlib import Path
from zipfile import ZipFile, BadZipFile
import numpy as np
from .modelo.campos import assinatura, entrada
from .modelo.rigidez import estimar, FATORES
from .modelo.ancoragem import avaliar, dados_fuste
from .modelo.soldas import incorporar
from .modelo.premissas import indice_solda
from .mapa_mef import obter

PASTA = Path(__file__).parent / 'apoios_r27'
INDICES = {'Uq':'filetes por comprimento', 'Uloc':'controle local dos filetes',
           'UPT':'penetração total', 'Umetal':'metal-base', 'Uel':'hastes',
           'VM':'chapa', 'Uanc':'ancoragem'}


def disponiveis():
    return sorted(f.stem for f in PASTA.glob('*.zip'))


@lru_cache(maxsize=2)
def _ler(nome, arquivo):
    if nome not in disponiveis():
        raise ValueError('Sem solução arquivada para este caso.')
    try:
        with ZipFile(PASTA/(nome+'.zip')) as z:
            return json.loads(z.read(arquivo))
    except (OSError, BadZipFile, KeyError) as exc:
        raise ValueError('Pacote de apoio incompleto. Recalcule antes de usar.') from exc


def parametros(obj,p):
    return estimar(obj['resumo']['t'],obj['resumo']['tipo'],p['h'],p['fck'],perfil=obj['resumo'].get('perfil'))


def salvo(obj,p):
    if obj['resumo'].get('perfil') is not None:
        return None
    n=obj['resumo']['id']
    if obj["resumo"].get("caminho") and p["h"]==900 and p["fck"]==25 and n=="Bt44_5":
        from .dados import acervo29
        return acervo29(obj["resumo"]["caminho"], "apoio")
    if not obj["resumo"].get("caminho") and n in disponiveis() and p['h']==900 and p['fck']==25:
        return _ler(n,'apoio.json')
    return None


def entrada_mef(obj,p):
    return dict(entrada(obj), apoio_elastico=dict(h=p['h'],fck=p['fck']))


def verificar_campo(obj,plano,k):
    """Verifica a lei de contato, área, resultante e momentos externos dos campos salvos."""
    r=obj['resumo']
    a=obj['apoio']
    campo=obter(obj)
    if campo is None or not (k==r['k_N_mm3']==a['k_N_mm3']):
        raise ValueError('A rigidez ou o mapa do apoio não corresponde ao caso.')
    xy,area,dz,p,uz=(np.asarray(campo[t],float) for t in ('xy_mm','area_mm2','dz_mm','p_MPa','uz_mm'))
    if not all(v.shape==(len(xy),) and np.isfinite(v).all() for v in [area,dz,p,uz]) or min(area)<=0 or min(p)<0:
        raise ValueError('Dados inválidos no mapa de apoio.')
    P=area*p
    def igual(x,y,tol=1.e-7):
        if not np.allclose(x,y,rtol=1.e-9,atol=tol):raise ValueError('O campo de apoio diverge da solução gravada.')
    igual(p,k*np.maximum(-dz,0.),1.e-9)
    igual(uz,np.maximum(dz,0.),1.e-10)
    igual(max(p),a['pico_MPa'])
    igual(a['recalque_mm'],max(0.,-min(dz)))
    igual(area.sum(),plano['A_liq'])
    igual(area@xy,[0.,0.],1.e-5)
    igual(P.sum()/1000,r['C'])
    igual(area[P>1.e-4].sum(),a['area_ativa_mm2'])
    if P.sum()>.01:igual(P@xy/P.sum(),a['centro_mm'])
    h=obj['hastes']
    xyz=np.array([[q['x_mm'],q['y_mm'],r.get('z_corte_mm',0.)] for q in h])
    f=np.array([[q['Vx_kN'],q['Vy_kN'],q['T_kN']] for q in h])
    df=1000*(f.sum(0)-[r['Vx'],r['Vy'],P.sum()/1000-r['N']])
    dm=1000*np.cross(xyz,f).sum(0)-[P@xy[:,1],-P@xy[:,0],0]+1.e6*np.array([r['Mx'],r['My'],0.])
    e1,e2=float(np.linalg.norm(df)),float(np.linalg.norm(dm))
    if not e1<.1 or not e2<20.:raise ValueError('Sem equilíbrio externo das reações.')
    return dict(erro_F_N=e1,erro_M_Nmm=e2)


def _avisar_soldas(nominal, grupos):
    """Mantém os índices de k₀ e distingue a revisão exigida pelos demais apoios."""
    linhas = [l for l in nominal['estudo_apoio']['linhas'] if l['fator'] is not None]
    sol = nominal['soldas']
    if not any(l['fator'] != 1 and (l[ch] or 0) > 1
               for l in linhas for ch in ('Uq', 'Uloc', 'UPT')):
        return
    excessos = []
    for ch in ('Uq', 'Uloc', 'UPT'):
        pior = max(linhas, key=lambda l: l[ch] or 0)
        if (pior[ch] or 0) > 1:
            fator = format(pior['fator'], 'g').replace('.', ',')
            excessos.append(f"{ch} {indice_solda(pior[ch])} em {fator} k₀")
    status = "Rever soldas pela envoltória • " + " e ".join(excessos)
    if sol['UPT'] is not None:
        status += " • Penetração total em revisão"
    texto = sol['orientacao']
    if grupos.difference(sol['grupos_rever']):
        texto = ("Rever " + " e ".join(sorted(grupos)) +
                 " e recalcular a junta completa nas quatro rigidezes após alterar o detalhe. " + texto)
    nominal['soldas'] = dict(sol, rever_envoltoria=True, grupos_rever=sorted(grupos),
                             status=status, orientacao=texto)


def integrar(rigido,pacote,p,detalhe=None):
    indices = dict(INDICES)
    if detalhe is not None:
        from .modelo.detalhe29 import aplicar
        from .modelo.escopo31 import registrar
        indices.update(Utransf="transferência do corte", Uarruela="arruelas")
    plano=parametros(rigido,p)
    if pacote['plano'] != plano or len(pacote['solucoes'])!=len(FATORES):
        raise ValueError('O apoio mudou ou a série está incompleta. Recalcule a sensibilidade.')
    if rigido['resumo'].get('k_N_mm3') is not None:
        raise ValueError('É necessária uma referência rígida para a comparação.')
    linhas=[]
    grupos_filetes=set()
    cenarios_armadura=[]
    controles31=[]
    nominal=None
    for fator,dados in [(None,rigido),*zip(FATORES,pacote['solucoes'])]:
        obj=incorporar(dados)
        r,s=obj['resumo'],obj['soldas']
        verificacao={}
        k=None
        if fator is not None:
            k=plano['k0']*fator
            teste=dict(r)
            del teste['k_N_mm3']
            if assinatura(dict(resumo=teste))!=assinatura(rigido):
                raise ValueError('Ações, geometria ou malha incompatíveis entre soluções.')
            verificacao=verificar_campo(obj,plano,k)
            grupos_filetes.update(s['grupos_rever'])
        locais = {}
        if detalhe is not None:
            obj=aplicar(obj,fck=p["fck"],**detalhe)
            r=obj["resumo"]
            locais={k:obj["r29"][k] for k in ("Utransf","Uarruela")}
        if fator==1:
            nominal=dict(obj,resumo=dict(r,id=rigido['resumo']['id']))
        anc=avaliar(obj,**p)
        z=anc['painel']
        apoio=anc['apoio']
        tr=z['transicao']
        if fator is not None:
            if detalhe is not None:
                controles31.append(registrar(obj, anc, fator))
            # Preservar os quatro esforços individuais e os outros modos da mesma solução.
            # O concreto será reavaliado para a geometria atual caso se simule a armadura.
            cenarios_armadura.append(dict(fator=fator, k=k, modelo={
                chave:obj[chave] for chave in ('resumo','hastes','apoio','r29') if chave in obj}))
        pico=obj['apoio'].get('pico_MPa')
        mb=max(r[t] for t in ('W_Usigma_local_ref','W_Utau_local_ref','faixa_Usigma_local_ref','faixa_Utau_local_ref'))
        if detalhe is not None:
            mb=obj["r29"]["Umetal"]
        linhas.append(dict(**locais,fator=fator,k=k,C=r['C'],Tmax=r['Tmax'],media=apoio['media_MPa'],pico=pico,
            Upico=None if pico is None else pico/apoio['limite_MPa'],Uq=s['Uq'],Uloc=s['Uloc'],UPT=s['UPT'],
            VM=r['VM'],Uel=r['Uel'],Umetal=mb,Uanc=z['U'],U_ref=tr['U_ref'],U_bruto=tr['U_bruto'],
            U_min=tr['U_min'],incertas=tr['incertas'],muda_grupo=tr['muda'],**verificacao))
    linhas[1:]=sorted(linhas[1:],key=lambda z:z['fator'])
    mudancas=[]; excessos=[]; alertas=[]; divergencias=[]; envoltoria={}
    for indice,rotulo in indices.items():
        if linhas[0][indice] is None:continue
        minimo=min(linhas[1:],key=lambda x:x[indice])
        maximo=max(linhas[1:],key=lambda x:x[indice])
        envoltoria[indice]=dict(minimo=minimo[indice],maximo=maximo[indice],k_min=minimo['k'],k_max=maximo['k'])
        if maximo[indice]>1:
            excessos.append(rotulo)
            if minimo[indice]<=1:mudancas.append(rotulo)
        if (linhas[0][indice]>1)!=(maximo[indice]>1):divergencias.append(rotulo)
    if mudancas:alertas.append('Revisar. A rigidez altera o atendimento em '+', '.join(mudancas)+'.')
    fixos=[x for x in excessos if x not in mudancas]
    if fixos:
        nomes=', '.join(fixos)
        alertas.append('Em todos os apoios deformáveis, o limite foi excedido para '+nomes+'.')
    if divergencias:alertas.append('O resultado rígido e a envoltória deformável divergem em '+', '.join(divergencias)+'. Justificar o apoio antes de aceitar o detalhe.')
    if any(z['muda_grupo'] for z in linhas[1:]):
        alertas.append('Revisar. A tração próxima de zero muda a conclusão da ancoragem em pelo menos um apoio deformável.')
    if max(x['Upico'] for x in linhas[1:])>1:
        alertas.append('O pico de pressão supera a referência sem confinamento em pelo menos uma hipótese. Conferir a região comprimida.')
    nominal['estudo_apoio']=dict(fuste=dados_fuste(anc),plano=plano,linhas=linhas,mudancas=mudancas,excessos=excessos,alertas=alertas,
        cenarios_armadura=cenarios_armadura,
        envoltoria=envoltoria,divergencias=divergencias,automatico=False)
    if controles31:
        nominal["estudo_apoio"]["controles31"]=sorted(controles31, key=lambda c:c["fator"])
    _avisar_soldas(nominal, grupos_filetes)
    return nominal

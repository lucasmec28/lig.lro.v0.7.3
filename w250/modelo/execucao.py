"""MEF elástico R27 com transferência integral pelas soldas. Usar com as assertivas ativas."""
from junta import *
from verificacoes import avaliar,serial
from metal_base import avaliar_metal_base
from analisar_mb import resumo
from soldas import incorporar, validar_detalhe
from placa import leitura_placa
from campos import extrair, assinatura
from rigidez import estimar, FATORES
from bitolas import BITOLAS
from pathlib import Path
import sys
from contextlib import redirect_stdout
pasta=Path(__file__).resolve().parent
acoes_ref={'B':[-100.,15/np.sqrt(2),15/np.sqrt(2),12.,-16.],'T1':[-160.,0.,0.,0.,0.],'C1':[600.,0.,0.,0.,0.]}
def calcular(acoes,t=32,d=10,tipo='D38',hef=400.,i=8,escala=1.,curta=False,ct=0,nome=None,log=False,alma=6,solda='filetes',apoio_elastico=None,caminho=None,perfil=None):
    if not __debug__:raise RuntimeError("Não use -O, mantenha as verificações ativas.")
    validar_detalhe(solda,d,alma,i,escala)
    if not isinstance(curta,bool) or ct not in (0,1) or (ct and solda!='filetes'):
        raise ValueError('Configuração de contato incompatível.')
    if any(isinstance(x,bool) or not isinstance(x,(float,int,np.number)) for x in [*acoes,t,d,alma,hef,i,escala]):
        raise ValueError('São necessários valores numéricos.')
    if not all(map(np.isfinite,[*acoes,escala,hef])) or not any(acoes) or len(acoes)!=5:raise ValueError("Ações não finitas ou nulas.")
    if not (100<=hef<=635 and .5<=escala<=2. and t in [9.5,12.7,16,19,22,25,32,38,44.5,50,63] and tipo in BITOLAS):raise ValueError('Parâmetros fora do intervalo de estudo.')
    if caminho is not None and (caminho not in ('solta','soldada') or ct):
        raise ValueError('O caminho de corte exige solta ou soldada e transferência integral pelas soldas.')
    c='B' if any(acoes[1:]) else ('C1' if acoes[0]>0 else 'T1')
    q=montar(c,t,d,i,tipo,ct,acoes,hef,curta,alma=alma,solda=solda,perfil=perfil)
    if caminho is not None:
        from caminho29 import aplicar
        aplicar(q,caminho)
    q.curta=curta
    if c=='B':
        if not acoes[2] and not acoes[3]:q.espelho=0
        elif not acoes[1] and not acoes[4]:q.espelho=1
    padrao=f'{c}_{tipo}_{i}_{int(d) if 0<d<10 else 10}'
    f=pasta/'inicios'/(padrao+'.npz')
    seed=None
    usar_inicio=(perfil is None and tipo in ('D32','D38','D44') and t>=19 and
                 solda=='filetes' and d in (6,8,9,10,11,12) and alma in (6,7,8) and not os.getenv('FRIO'))
    if usar_inicio and f.exists():
        seed=np.load(f)['active']
    elif usar_inicio and (pasta.parent/"resultados.zip").is_file():
        from io import BytesIO
        from zipfile import ZipFile
        with ZipFile(pasta.parent/"resultados.zip") as pacote:
            chave="inicios/"+f.name
            if chave in pacote.namelist():
                with np.load(BytesIO(pacote.read(chave)),allow_pickle=False) as arquivo:
                    seed=arquivo['active']
    if apoio_elastico is not None:
        if ct or not isinstance(apoio_elastico,dict) or set(apoio_elastico)!={'h','fck'}:raise ValueError("Conferir as entradas do apoio.")
        plano=estimar(t,tipo,perfil=perfil,**apoio_elastico)
        # Deduzir os segmentos circulares ausentes nos quatro furos poligonais.
        nv=q.ring.shape[1]
        q.area0[q.ring]-=q.par.rad**2*(np.pi/nv-.5*np.sin(2*np.pi/nv))
        np.testing.assert_allclose(q.area0.sum(),plano["A_liq"],rtol=1.e-9)
        np.testing.assert_allclose(q.area0@q.xy,[0,0],atol=1.e-5)
        if not np.all(q.area0>0.):raise ValueError("Pesos de contato inválidos.")
        saidas=[]
        for fator in FATORES:
            k=plano["k0"]*fator
            v,seed=_uma(q,escala,seed,log,k,nome)
            saidas.append(v)
        return dict(plano=plano,solucoes=saidas)
    return _uma(q,escala,seed,log,None,nome)[0]

def _uma(q,escala,seed,log,k,nome):
    tipo,i,ct=q.tipo,q.level,q.ct
    curta=q.curta
    try:
        r=resolver(q,escala,inicio=seed,log=log,k=k)
    except (ValueError,ArithmeticError):
        if seed is None:raise
        r=resolver(q,escala,log=log,k=k)
    v=avaliar(q,r,escala);m=avaliar_metal_base(q,r);m.update(id=nome or 'Livre',serie='R27' if k else 'R25',malha=label(i),tipo=tipo)
    vm_por_elemento=[]
    v.update(metal=m,placa=leitura_placa(q,r,vm_por_elemento))
    v['campos']=extrair(q,r,vm_por_elemento,k)
    assert max(v['campos']['vm'])==v['placa']['VM']['indice']
    # Distribuição nodal do apoio. Somente controle médio e posição da resultante.
    P=r['P'];area=q.area0
    z=P.sum()
    v['apoio']=dict(C_kN=z/1e3,centro_mm=(P@q.xy/z).tolist() if z>.01 else None,area_ativa_mm2=area[P>1e-4].sum(),
        area_bruta_menos_furos_mm2=q.geo.B*q.geo.L-4*np.pi*q.par.rad**2)
    v['resumo'].update(resumo(m),curta=curta,VM=v['placa']['VM']['indice'])
    if k is not None:
        v['resumo']['k_N_mm3']=k
        v['apoio'].update(pico_MPa=float(max(P/area)),recalque_mm=float(max(0.,-min(r['U'][:q.nn,2]))),k_N_mm3=k)
        np.testing.assert_allclose(v['apoio']['pico_MPa'],k*v['apoio']['recalque_mm'],atol=1.e-8)
    v['campos']['assinatura']=assinatura(v)
    return (v if ct else incorporar(v)),r["active"]
def serializar(v):
    return json.dumps(v,default=serial,ensure_ascii=False,indent=1,allow_nan=False)
if __name__=='__main__':
    entrada=json.loads(sys.stdin.read())
    if set(entrada)-{"acoes","t","d","tipo","hef","i","escala","curta","solda","alma","apoio_elastico","caminho","perfil"}:
        raise ValueError("Use o arquivo de entradas exportado pelo modelo 3D.")
    with redirect_stdout(sys.stderr):v=calcular(**entrada)
    print(serializar(v))

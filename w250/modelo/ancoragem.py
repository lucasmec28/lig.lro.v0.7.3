"""Avaliação separada do aço, concreto e alternativa de armadura. Entradas em kN, mm e MPa."""
from math import isfinite
if __package__:
    from . import tracao, corte, apoio
    from .geometria import geometria
else:
    import tracao, corte, apoio
    from geometria import geometria
cenarios={'Base':(700,800,0,0),'Compacto':(560,680,0,0),'Deslocado':(700,800,60,-50),
    'Ampliado':(900,1050,0,0),'Longo':(1000,1300,0,0),'Livre':(2000,2200,0,0),
    'Uma borda':(2000,2200,650,0)}
def interacao(un,uv):
    if min(un,uv)<=.20:return max(un,uv)
    return max(un,uv,(un+uv)/1.2)


def _transicao(detalhes, modos, uv):
    """Isola a sensibilidade da seleção de hastes do teste de subconjuntos."""
    tr = detalhes['transicao']
    fixo = max(modos[k] for k in ('aco_N', 'arrancamento', 'lateral'))
    cenarios = [dict(c,
                     U=interacao(max(c['U_cone'], fixo), uv),
                     U_sem_subconjuntos_cone=interacao(max(c['U_grupos'], fixo), uv))
                for c in tr['cenarios']]
    umin = min(c['U'] for c in cenarios)
    umax = max(c['U'] for c in cenarios)
    return dict(tr, cenarios=cenarios, U_ref=cenarios[0]['U'],
                U_bruto=next(c['U'] for c in cenarios if c['bruto']),
                U_min=umin, U_max=umax, muda=bool(umin <= 1. < umax))


def dados_fuste(anc):
    """Parâmetros efetivos da ancoragem, incluindo os padrões resolvidos em avaliar."""
    dados = {k: anc['painel'][k] for k in ('bx', 'by', 'h', 'ex', 'ey', 'fck', 'fc_aci')}
    return dict(dados, graute=anc['graute_MPa'])


def conferir_fuste(obj, anc):
    """A série integrada já contém a envoltória da ancoragem para um fuste específico."""
    estudo = obj.get('estudo_apoio')
    if estudo is not None and estudo.get('fuste') != dados_fuste(anc):
        raise ValueError('Fuste incompatível com a envoltória ou sem identificação na série. '
                         'Use integrar com o fuste atual antes de avaliar ou exportar.')
    if 'r29' in obj or 'r30' in anc:
        from .revisao30 import identificacao
        if 'r29' not in obj or anc.get('r30', {}).get('identificacao') != identificacao(obj):
            raise ValueError('Detalhe ou ações incompatíveis com a ancoragem. Recalcule antes de exportar.')

    if "r31" in obj:
        e = obj["r31"]
        if e["fuste"] != dados_fuste(anc) or e["referencia"] != anc.get("r30", {}).get("identificacao"):
            raise ValueError("A leitura R31 não corresponde ao fuste ou detalhe atual.")


def avaliar(obj,bx=700.,by=800.,h=900.,fck=25.,ex=0.,ey=0.,graute=50.,fc_aci=None):
    r=obj['resumo'];hastes=obj['hastes'];hef=r['hef'];db=r['diametro']
    if fc_aci is None:fc_aci=fck
    if not all(map(isfinite,[bx,by,h,fck,ex,ey,graute,fc_aci])) or min(fck,fc_aci)<20. or max(fck,fc_aci)>60. or graute<=0.:
        raise ValueError('Informe resistências de concreto entre 20 e 60 MPa, graute positivo e geometria finita.')
    geo=geometria(r.get('perfil'),r['tipo'])
    X,Y=geo.B,geo.L
    if r.get('perfil') is not None and (len(hastes)!=4 or
            {(h['x_mm'],h['y_mm']) for h in hastes} != set(geo.hastes)):
        raise ValueError('As posições das hastes não correspondem à seção selecionada. Recalcule o MEF.')
    margem=min((bx-X)/2-abs(ex),(by-Y)/2-abs(ey))
    if margem<0:raise ValueError('A projeção da placa deve ficar dentro do fuste.')
    dados=(hastes,bx,by,hef,fc_aci,db,r['area_apoio'],h,ex,ey)
    if "r29" in obj and obj["r29"]["fck"] != fck:
        raise ValueError("O fck mudou. Atualize o detalhe das hastes antes de recalcular a ancoragem.")
    n=tracao.avaliar(*dados)
    v=corte.avaliar(*dados, vetor="r29" in obj)
    # Limites inferiores de referência sem comprovação da classe de ductilidade.
    # 17.6.1 e 17.7.1, Tabela 17.5.3(a). Área de raiz para corte (conservadora).
    fu=min(517.,1.9*379.,125*6.894757293)
    fn=.65*r['area_efetiva']*fu/1000
    fv=.60*.80*.60*hastes[0]['raiz_mm2']*fu/1000
    modos=dict(**n['modos'],**v['modos'],aco_N=r['Tmax']/fn,aco_V=r['Vmax']/fv)
    if "r29" in obj:
        from .revisao30 import verificar
        adicional = verificar(obj, dict(bx=bx, by=by, ex=ex, ey=ey), fv)
        modos['aco_V'] = adicional["aco_V"]
    UN=max(n['U'],modos['aco_N']);UV=max(v['U'],modos['aco_V'])
    contato=apoio.verificar(obj,X,Y,.85*fck/1.4)
    pendencias=list(dict.fromkeys(n['pendencias']+v['pendencias']))
    if graute<2*fck:pendencias.append('Graute com resistência característica inferior ao dobro do fck.')
    if margem<r['graute']:pendencias.append('Projeção a 45° do graute ultrapassa o fuste.')
    if contato['estado'] not in ('sem_contato','indicativo'):pendencias.append(contato['mensagem'])
    if "r29" not in obj and max(abs(r['Vx']),abs(r['Vy']))>1.e-6:pendencias.append('O corte pressupõe quatro hastes em contato imediato. Com folga real, a transferência precisa de comprovação própria.')
    grupos=n['detalhes']['grupos']
    g=max(grupos,key=lambda x:x['U'],default=None)
    T=sum(max(0.,x['T_kN']) for x in hastes)
    # Pré-dimensionamento por força total. Exige detalhamento próprio e desenvolvimento.
    area_req=T*1000/(.75*420.)
    arm=dict(fy_MPa=420.,phi=.75,As_total_mm2=area_req,
        As_por_haste_mm2=[max(0.,p['T_kN'])*1000/(.75*420.) for p in hastes],
        credito=False,nota='Somente referência para aço dedicado à tração integral. Conferir a posição, os braços, o desenvolvimento dos dois lados e a transferência das forças. Sem soma ao cone.')
    tr = _transicao(n['detalhes'], modos, UV)
    if tr['muda']:
        pendencias.append('Revisar a ancoragem. A seleção das hastes com tração próxima de zero altera o atendimento ao limite de 1.')
    # Mesmos cenários, excluindo apenas a triagem de subconjuntos do cone.
    sem_extra = max(c['U_sem_subconjuntos_cone'] for c in tr['cenarios'])
    painel=dict(transicao=tr,U_sem_subconjuntos_cone=sem_extra,bx=bx,by=by,h=h,ex=ex,ey=ey,fck=fck,fc_aci=fc_aci,hef=hef,UN=UN,UV=UV,U=interacao(UN,UV),
                Uel=r['Uel'],As=area_req,modos=modos,grupo=g,critico=n['detalhes']['cone_critico'],
                borda=v['detalhes']['borda_critica'],pendencias=pendencias,automatico=False)
    resultado = dict(painel=painel,aco_aci=dict(phi_Nsa_kN=fn,phi_Vsa_kN=fv,phi_N=.65,phi_V=.60,graute=.80),
        tracao=n,corte=v,armadura=arm,Ttotal_kN=T,graute_MPa=graute,apoio=contato,automatico=False)
    if "r29" in obj:
        resultado["r30"] = adicional
    conferir_fuste(obj, resultado)
    return resultado


def armadura_dedicada(obj,anc,areas,fy,desenvolvida=False):
    """Cenário paralelo sob responsabilidade do projetista do detalhe de concreto.

    A entrada é a área EFETIVA de ramos independentes, desenvolvidos dos dois lados
    da superfície e capazes de equilibrar cada haste, depois das demais solicitações.
    A força integral de cada haste deve chegar ao seu aço. Não descontar Ncbg.
    """
    conferir_fuste(obj, anc)
    if not desenvolvida:raise ValueError('Falta comprovação do desenvolvimento e do caminho das forças.')
    if not isfinite(fy) or not 0<fy<=420.:raise ValueError('No estudo use fy efetivo de no máximo 420 MPa.')
    if len(areas)!=4 or not all(isfinite(x) and x>=0 for x in areas):raise ValueError('Forneça quatro áreas efetivas em mm².')
    if abs(anc['Ttotal_kN']-sum(max(0.,p['T_kN']) for p in obj['hastes']))>1.e-6:raise ValueError('Ações incompatíveis.')
    estudo=obj.get('estudo_apoio')
    if estudo is not None:
        casos=estudo.get('cenarios_armadura',[])
        if sorted(c['fator'] for c in casos)!=[.5,1.,2.,4.]:
            raise ValueError('Recalcule a série de apoios antes de comparar a armadura dedicada.')
        p=anc['painel']
        fuste={ch:p[ch] for ch in ('bx','by','h','fck','ex','ey','fc_aci')}
        fuste['graute']=anc['graute_MPa']
        plano=estudo['plano']
        if (p['h'],p['fck'])!=(plano['h'],plano['fck']):
            raise ValueError('A rigidez do apoio mudou. Recalcule a série antes de usar a armadura.')
        por_id={h['haste']:a for h,a in zip(obj['hastes'],areas)}
        solucoes=[]
        for c in sorted(casos,key=lambda linha:linha['fator']):
            modelo=c['modelo']
            if c['k']!=plano['k0']*c['fator'] or modelo['resumo']['k_N_mm3']!=c['k']:
                raise ValueError('Rigidez divergente na comparação da armadura.')
            acoes=avaliar(modelo,**fuste)
            acoes_as=[por_id[h['haste']] for h in modelo['hastes']]
            t=_armadura_unica(modelo,acoes,acoes_as,fy)
            solucoes.append(dict(fator=c['fator'],k=c['k'],**t))
        nominal=next(c for c in solucoes if c['fator']==1)
        critica=max(solucoes,key=lambda c:c['U'])
        maximos=[max(next(l['As_req_mm2'] for l in c['por_haste'] if l['haste']==h)
                     for c in solucoes) for h in por_id]
        return dict(critica,cenarios=solucoes,U_nominal=nominal['U'],
                    As_max_por_haste_mm2=maximos,excede=critica['U']>1.,
                    muda=min(c['U'] for c in solucoes)<=1.<critica['U'])
    return _armadura_unica(obj,anc,areas,fy)


def _armadura_unica(obj,anc,areas,fy):
    """Avalia as quatro hastes e a interação apenas com as ações deste cenário."""
    linhas=[]
    for h,area in zip(obj['hastes'],areas):
        T=max(0.,h['T_kN']);rd=.75*area*fy/1000
        if T>1.e-6 and rd==0:raise ValueError('Falta armadura dedicada para a haste '+str(h['haste']))
        linhas.append(dict(haste=h['haste'],T_kN=T,As_ef_mm2=area,As_req_mm2=T*1000/(.75*fy),
                           phi_R_kN=rd,U=T/rd if rd else 0.))
    p=anc['painel'];m=p['modos']
    un=max(m['aco_N'],m['arrancamento'],m['lateral'],max(l['U'] for l in linhas))
    return dict(por_haste=linhas,UN=un,UV=p['UV'],U=interacao(un,p['UV']),fy_MPa=fy,phi=.75,
        desenvolvimento_informado=True,automatico=False,nota='Alternativa condicionada à comprovação externa do detalhe e do desenvolvimento. Substitui apenas o cone de tração. Os outros modos e os controles de corte permanecem ativos.')

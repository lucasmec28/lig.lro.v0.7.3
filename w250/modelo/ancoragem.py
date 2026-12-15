"""Avaliação separada do aço, concreto e alternativa de armadura. Entradas em kN, mm e MPa."""
from math import isfinite
if __package__:
    from . import tracao, corte
else:
    import tracao, corte
cenarios={'Base':(700,800,0,0),'Compacto':(560,680,0,0),'Deslocado':(700,800,60,-50),
    'Ampliado':(900,1050,0,0),'Longo':(1000,1300,0,0),'Livre':(2000,2200,0,0),
    'Uma borda':(2000,2200,650,0)}
def interacao(un,uv):
    if min(un,uv)<=.20:return max(un,uv)
    return max(un,uv,(un+uv)/1.2)
def avaliar(obj,bx=700.,by=800.,h=900.,fck=25.,ex=0.,ey=0.,graute=50.,fc_aci=None):
    r=obj['resumo'];hastes=obj['hastes'];hef=r['hef'];db=r['diametro']
    if fc_aci is None:fc_aci=fck
    if not all(map(isfinite,[bx,by,h,fck,ex,ey,graute,fc_aci])) or min(fck,fc_aci)<20. or max(fck,fc_aci)>60. or graute<=0.:
        raise ValueError('Informe resistências de concreto entre 20 e 60 MPa, graute positivo e geometria finita.')
    X,Y=(410,550) if r['tipo']=='D44' else (340,470)
    margem=min((bx-X)/2-abs(ex),(by-Y)/2-abs(ey))
    if margem<0:raise ValueError('A projeção da placa deve ficar dentro do fuste.')
    dados=(hastes,bx,by,hef,fc_aci,db,r['area_apoio'],h,ex,ey)
    n=tracao.avaliar(*dados);v=corte.avaliar(*dados)
    # Limites inferiores de referência sem comprovação da classe de ductilidade.
    # 17.6.1 e 17.7.1, Tabela 17.5.3(a). Área de raiz para corte (conservadora).
    fu=min(517.,1.9*379.,125*6.894757293)
    fn=.65*r['area_efetiva']*fu/1000
    fv=.60*.80*.60*hastes[0]['raiz_mm2']*fu/1000
    modos=dict(**n['modos'],**v['modos'],aco_N=r['Tmax']/fn,aco_V=r['Vmax']/fv)
    UN=max(n['U'],modos['aco_N']);UV=max(v['U'],modos['aco_V'])
    pressao=obj['apoio'];area=pressao['area_ativa_mm2'];C=pressao['C_kN']
    media=1000*C/area if area>0 else 0.
    if C>.01 and area<=0: raise ValueError('Área ativa insuficiente para a reação.')
    limite=.85*fck/1.4
    pendencias=list(dict.fromkeys(n['pendencias']+v['pendencias']))
    if graute<2*fck:pendencias.append('Graute com resistência característica inferior ao dobro do fck.')
    if margem<r['graute']:pendencias.append('Projeção a 45° do graute ultrapassa o fuste.')
    if media>limite:pendencias.append('Pressão média na área ativa supera a referência sem confinamento. Revisar o apoio.')
    if max(abs(r['Vx']),abs(r['Vy']))>1.e-6:pendencias.append('O corte pressupõe quatro hastes em contato imediato. Com folga real, a transferência precisa de comprovação própria.')
    grupos=n['detalhes']['grupos']
    g=max(grupos,key=lambda x:x['U'],default=None)
    T=sum(max(0.,x['T_kN']) for x in hastes)
    # Pré-dimensionamento por força total. Exige detalhamento próprio e desenvolvimento.
    area_req=T*1000/(.75*420.)
    arm=dict(fy_MPa=420.,phi=.75,As_total_mm2=area_req,
        As_por_haste_mm2=[max(0.,p['T_kN'])*1000/(.75*420.) for p in hastes],
        credito=False,nota='Somente referência para aço dedicado à tração integral. Conferir a posição, os braços, o desenvolvimento dos dois lados e a transferência das forças. Sem soma ao cone.')
    painel=dict(bx=bx,by=by,h=h,ex=ex,ey=ey,fck=fck,fc_aci=fc_aci,hef=hef,UN=UN,UV=UV,U=interacao(UN,UV),
                Uel=r['Uel'],As=area_req,modos=modos,grupo=g,critico=n['detalhes']['cone_critico'],
                borda=v['detalhes']['borda_critica'],pendencias=pendencias,automatico=False)
    return dict(painel=painel,aco_aci=dict(phi_Nsa_kN=fn,phi_Vsa_kN=fv,phi_N=.65,phi_V=.60,graute=.80),
        tracao=n,corte=v,armadura=arm,Ttotal_kN=T,graute_MPa=graute,apoio=dict(media_MPa=media,limite_MPa=limite,
        Umedia=media/limite,nota='Indicador de pressão média apenas. Área tributária dos nós com reação no apoio rígido unilateral. Não certifica a pressão local.'),
        automatico=False)
def armadura_dedicada(obj,anc,areas,fy,desenvolvida=False):
    """Cenário paralelo sob responsabilidade do projetista do detalhe de concreto.

    A entrada é a área EFETIVA de ramos independentes, desenvolvidos dos dois lados
    da superfície e capazes de equilibrar cada haste, depois das demais solicitações.
    A força integral de cada haste deve chegar ao seu aço. Não descontar Ncbg.
    """
    if not desenvolvida:raise ValueError('Falta comprovação do desenvolvimento e do caminho das forças.')
    if not isfinite(fy) or not 0<fy<=420.:raise ValueError('No estudo use fy efetivo de no máximo 420 MPa.')
    if len(areas)!=4 or not all(isfinite(x) and x>=0 for x in areas):raise ValueError('Forneça quatro áreas efetivas em mm².')
    if abs(anc['Ttotal_kN']-sum(max(0.,p['T_kN']) for p in obj['hastes']))>1.e-6:raise ValueError('Ações incompatíveis.')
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

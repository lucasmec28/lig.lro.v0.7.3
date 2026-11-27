"""Single plate em corte simples. Procedimentos e limites em docs/METODOLOGIA.md.

NBR 8800:2024 + errata 2025 para resistências. AISC e material didático são complementos
identificados, nunca tabelas LRFD convertidas por um fator global.
"""
import math
from dataclasses import replace
from .models import SUPPORT_WEB_EXCLUSION, COMPLEMENT_ASSUMPTION, OPPOSITE_STIFFENER_ASSUMPTION, INTERFERENCE_ASSUMPTION
from .models import Connection, Check, SinglePlateCheck, SinglePlateNominalReferenceCheck, Issue, SinglePlateResult, STEELS, BOLTS, DIAMETERS, finite_real
from .single_plate_full_depth import (full_depth_weld_checks, full_depth_weld_segments,
                                      FULL_DEPTH_REPLACED_CHECKS, FULL_DEPTH_NOMINAL_IDS)
from .single_plate_detailing import effective_fillet_leg, short_fillet_note, beam_flange_clearances

from .additional_checks import additional_checks
from .column_checks import column_checks,design_factor
from .support_checks import support_component_checks,web_patch
from .local_checks import (grip_factor, elastic_group, elastic_moment_bound, coped_section,
                           single_cope_moment, web_shear, required_development_weld)

G1, G2, E = 1.10, 1.35, 200000.0
NBR = "ABNT NBR 8800:2024, versão corrigida 2025"


def bolt_shear(db, fub, threads=True, gamma=G2):
    return (0.45 if threads else 0.56)*math.pi*db**2/4*fub/gamma


def elastic_bolts(n, pitch, V, N, M):
    """Forças resistentes do grupo, coordenadas y positivas para cima."""
    return elastic_group(n,pitch,1,0,V,N,M)


def bearing(db, dh, edge, pitch, t, fu):
    lc=max(0,min(edge-dh/2,pitch-dh))
    return min(1.2*lc*t*fu,2.4*db*t*fu)/G2,lc


def block_strength(Agv, Anv, Ant, fy, fu, gamma=G2, *, Cts=1.0):
    """NBR 6.5.6; Cts belongs to the declared physical tensile path."""
    if not math.isfinite(Cts) or Cts not in (0.5, 1.0):
        raise ValueError('Cts deve ser 0,5 ou 1,0 conforme o caminho de ruptura.')
    return min(0.6*fu*max(0,Anv)+Cts*fu*max(0,Ant),0.6*fy*max(0,Agv)+Cts*fu*max(0,Ant))/gamma


def net_plastic_modulus(h,t,n,p,dh):
    # Integração exata de |y|: contempla também o furo sobre o eixo neutro.
    integral=lambda y:0.5*y*abs(y)
    void=sum(integral((i-(n-1)/2)*p+dh/2)-integral((i-(n-1)/2)*p-dh/2) for i in range(n))
    return t*(h*h/4-void)


def plate_ltb(h,t,L,fy,elastic_modulus=E,Cb=1.84):
    """Resistência nominal AISC F11, procedimento do P901 II.A-17B/19B."""
    lam=L*h/t**2;lp=.08*elastic_modulus/fy;lr=1.9*elastic_modulus/fy
    Mp=fy*t*h*h/4;My=fy*t*h*h/6
    if lam<=lp: Mn=Mp
    elif lam<=lr: Mn=min(Mp,Cb*(1.52-.274*lam*fy/elastic_modulus)*My)
    else: Mn=min(Mp,1.9*elastic_modulus*Cb/lam*(t*h*h/6))
    return Mn,lam


def interaction(N,Nr,M,Mr,V,Vr,My=0,Myr=1):
    """AISC Manual 16 ed., 12-2/12-3. Expoente 2 no colchete inteiro."""
    p=abs(N)/Nr;b=abs(M)/Mr+abs(My)/Myr
    return (p/2+b if p<.2 else p+8*b/9)**2+(abs(V)/Vr)**2


def geometry(c:Connection):
    out=[]
    def issue(level,text,ref="Geometria e domínio do modelo",origin="model"):out.append(Issue(level,text,ref,origin))
    if any(type(getattr(c,k)) is not bool for k in ('threads','restrained','norm_minimum','drilled','reinforced_weld','opposite_stiffener')):
        issue('error','As opções sim/não do projeto devem conter valores booleanos válidos.');return out,{}
    vals=[c.db,c.pitch,c.edge_v,c.edge_h,c.a,c.gap,c.tp,c.weld,c.fw,c.plate_top,c.beam_level,c.V,c.N,c.tool_radius,c.clearance,c.cope_top,c.cope_bottom,c.cope_length,c.root_width,c.corner_clip,c.flange_weld,c.stiffener_t,c.stiffener_width,c.stiffener_clip,c.stiffener_weld,c.gauge,c.support_joint_weld,c.support_edge_distance]
    if not all(finite_real(x) for x in vals):
        issue("error","Todos os valores precisam ser números finitos.");return out,{}
    if c.kind not in ("column_flange","beam_web") or c.cope not in ("none","top","both") or c.plate_shape not in ('rectangular','between_flanges') or c.bolt_columns not in (1,2):
        issue("error","Configuração de ligação não reconhecida.");return out,{}
    if not isinstance(c.n,int) or not 2<=c.n<=12:
        issue("error","O app permite de 2 a 12 linhas de parafusos em uma ou duas colunas.");return out,{}
    if min(c.db,c.pitch,c.edge_v,c.edge_h,c.a,c.tp,c.weld,c.fw)<=0 or min(c.gap,c.clearance,c.tool_radius,c.plate_top)<0:
        issue("error","Dimensões positivas são obrigatórias; folgas e cotas de posicionamento não podem ser negativas.");return out,{}
    if not any(abs(c.db-v)<1e-8 for v in DIAMETERS.values()):
        issue("error","Diâmetro fora do catálogo em polegadas desta versão.");return out,{}
    if c.bolt not in BOLTS or any(x not in STEELS for x in (c.beam_steel,c.support_steel,c.plate_steel,c.stiffener_steel)):
        issue("error","Material não reconhecido.");return out,{}
    for p in (c.beam,c.support):
        pv=[p.d,p.bf,p.tw,p.tf,p.clear,p.area,p.mass]
        if not all(finite_real(x) and x>0 for x in pv) or p.d<=2*p.tf or p.bf<=p.tw or p.clear>p.d-2*p.tf+1:
            issue("error",f"Geometria inconsistente do perfil {p.name}.");return out,{}
    if c.support_joint_weld<0:issue("error","Filete mesa–alma não pode ser negativo.")
    if c.support_edge_distance<0:issue('error','Distância longitudinal livre na alma do apoio não pode ser negativa.')
    if c.N<0:issue("outside_method","Compressão axial está fora do domínio validado desta versão. O valor negativo informado é preservado; os cálculos de tração não serão aplicados a esse caso.")
    if c.opposite_stiffener:
        if c.kind!='beam_web':
            issue('error','O enrijecedor oposto está disponível apenas na alma da viga de apoio.','Configuração','configuration');return out,{}
        if min(c.stiffener_width,c.stiffener_t,c.stiffener_weld)<=0 or not 0<=c.stiffener_clip<min(c.stiffener_width,c.root_height/2):
            issue('error','Dimensões inválidas do enrijecedor oposto: largura, espessura e filete positivos; alívio menor que a largura e a meia altura livre.');return out,{}
        opposite_note=('Enrijecedor oposto representado apenas no detalhamento, sem crédito de área, soldas, rigidez ou redistribuição no grupo de três bordas. Não são dimensionados o enrijecedor oposto, suas soldas ou sua função de contenção.' if c.full_depth else OPPOSITE_STIFFENER_ASSUMPTION)
        issue('excluded',opposite_note,'Premissa de detalhamento do enrijecedor oposto')
        radius=(c.support.d-c.support.clear)/2-c.support.tf
        if c.stiffener_clip<radius:
            issue('interference','O alívio de canto do enrijecedor oposto é menor que a concordância estimada do apoio. Ajustar o contorno na fabricação.')
        projection=(c.support.bf-c.support.tw)/2
        if c.stiffener_width>projection:
            issue('interference','O enrijecedor oposto ultrapassa a projeção das mesas do apoio. Conferir o contorno e a extensão efetiva das soldas às mesas.')
        # Mesmo filete nas três juntas: governa o maior mínimo exigido.
        smaller=min(c.stiffener_t,max(c.support.tw,c.support.tf))
        wmin=3 if smaller<=6.3 else 5 if smaller<=12.5 else 6 if smaller<=19 else 8
        if c.stiffener_weld<wmin:
            issue('error',f'Filete do enrijecedor oposto inferior ao mínimo de {wmin} mm.','NBR 8800, 6.2.6.2.1 / tabela 11')
    if c.full_depth:
        if c.kind!='beam_web':
            issue('error','O complemento entre mesas está disponível apenas na alma da viga de apoio.','Configuração','configuration');return out,{}
        if not 0<c.root_width<=c.width or not 0<=c.corner_clip<min(c.root_width,c.root_height/2) or c.flange_weld<=0:
            issue('error','Dimensões inválidas do complemento: largura positiva até a borda da chapa, alívio menor que a largura e a meia altura livre, filete positivo.');return out,{}
        issue('excluded',COMPLEMENT_ASSUMPTION,'Limite local do modelo de três bordas','local_scope')
        radius=(c.support.d-c.support.clear)/2-c.support.tf
        if c.corner_clip<radius:
            issue('error','O alívio de canto do complemento é menor que a concordância estimada do apoio; não há trecho reto demonstrado para as soldas de três bordas. Ajustar o contorno e recalcular.')
        projection=(c.support.bf-c.support.tw)/2
        if c.root_width>projection:
            issue('error','A largura do complemento excede a projeção física da mesa do apoio; o grupo de três bordas não pode creditar solda fora do receptor.')
        for segment in full_depth_weld_segments(c):
            length=math.dist(segment['start_mm'],segment['end_mm']);leg=segment['leg_mm']
            label={'web':'à alma','top':'à mesa superior','bottom':'à mesa inferior'}[segment['id']]
            note=short_fillet_note(length,leg,label)
            if note:
                issue('info',note,'NBR 8800, 6.2.6.2.3','detailing')
            if length/leg>100:
                issue('extrapolation',f'Solda de três bordas ({segment["id"]}) com L/w > 100: revisar aplicabilidade da redução de soldas longas; comprimentos físicos usados sem redução β.','NBR 8800, 6.2.2.2(d); limite do método adotado')
        smaller=min(c.tp,c.support.tf)
        flange_min=3 if smaller<=6.3 else 5 if smaller<=12.5 else 6 if smaller<=19 else 8
        flange_max=c.tp if c.tp<6.3 else c.tp-1.5
        if c.flange_weld<flange_min:
            issue('error',f'Filete às mesas inferior ao mínimo de {flange_min} mm.','NBR 8800, 6.2.6.2.1 / tabela 11')
        if c.flange_weld>flange_max+1e-8 and not c.reinforced_weld:
            issue('error',f'Filete às mesas superior a {flange_max:.2f} mm na borda da chapa; especificar execução reforçada ou redimensionar.','NBR 8800, 6.2.6.2.2')
        if c.root_width>c.gap-c.clearance:
            issue('interference','O complemento pode alcançar a ponta da viga apoiada; conferir o recorte do contorno e a folga de montagem.')
        tab_top=c.beam_level+c.plate_top
        tab_bottom=tab_top+c.hp
        overlap=min(tab_bottom,c.support.d-c.support.tf)-max(tab_top,c.support.tf)
        roundoff=8*math.ulp(max(c.support.d,abs(tab_top),abs(tab_bottom)))
        if overlap<=roundoff:
            issue('error','A aba nominal não possui sobreposição vertical positiva com a raiz entre mesas; o contorno e a transferência à raiz são degenerados.')
        if c.beam_level+c.plate_top<c.support.tf+c.corner_clip or c.beam_level+c.plate_top+c.hp>c.support.d-c.support.tf-c.corner_clip:
            issue('interference','O trecho nominal hₚ ou sua solda alcança os alívios do complemento. Preservar a seção e o comprimento útil considerados no cálculo ou atualizar os dados.')
    if c.cope!="none" and (min(c.cope_top,c.cope_length)<=0 or (c.cope=="both" and c.cope_bottom<=0)):
        issue("error","As dimensões dos recortes ativos devem ser positivas.")
    if c.coped_top+c.coped_bottom>=c.beam.d:
        issue("error","Os recortes eliminam a seção da viga.")
    if c.cope!="none":
        if c.coped_top<c.beam.tf or (c.cope=='both' and c.coped_bottom<c.beam.tf):
            issue('error','O modelo de recorte exige a retirada integral da mesa na região recortada.')
        if c.cope_length>2*c.beam.d or c.coped_top>.5*c.beam.d or c.coped_bottom>.5*c.beam.d:
            issue('extrapolation','Recorte profundo/longo fora do domínio verificado: comprimento ≤ 2d e profundidade ≤ d/2.','AISC Manual Parte 9')
        if (c.beam.d-c.coped_top-c.coped_bottom)/c.beam.tw>260:issue('extrapolation','Região recortada com h/tw > 260: fora do limite de esbeltez do modelo de corte adotado.','NBR 8800, 5.4.3.3')
        if c.cope=='top' and c.hp<.5*(c.beam.d-c.coped_top):
            issue('extrapolation','A altura conectada deve ser pelo menos metade da seção remanescente no modelo de recorte superior.','AISC Manual Parte 9; Dowswell (2018)')
    if c.support_web_combined_excluded:
        issue('excluded',SUPPORT_WEB_EXCLUSION,'SCI P358, seção 5; limite da implementação','local_scope')
    elif not c.full_depth and c.kind=="beam_web" and c.N>0:
        try:
            patch=web_patch(c)
            required=patch['required_end_distance']
            if c.support_edge_distance<required:
                issue('pending',f'Alma sob tração: informar/conferir distância livre longitudinal de pelo menos {required:.2f} mm, em cada sentido a partir do eixo da chapa, até extremidades, aberturas ou regiões de introdução de outras cargas. Valor informado: {c.support_edge_distance:g} mm (zero = não informado).','Kapp (1974), eq.7; domínio do mecanismo AISC 9-45','data')
            if c.hp/c.root_height>.8:
                issue('extrapolation','Chapa ocupa mais de 80% da altura entre mesas: o modelo isolado de plastificação não é liberado para conclusão nessa faixa.','Limite conservador de implementação; interação dos mecanismos localizados')
        except ValueError:
            pass # As inconsistências geométricas são detalhadas nos demais avisos.
    if not c.norm_minimum:
        issue("pending","Mínimo de 45 kN desativado: modo de comparação, sem conclusão de atendimento normativo.","NBR 8800, 6.1.5.2","configuration")
    materials=[("Chapa",c.plate_steel,[c.tp],True),("Viga",c.beam_steel,[c.beam.tf,c.beam.tw],c.beam.family in ('CS','CVS','VS','Soldado')),("Apoio",c.support_steel,[c.support.tf,c.support.tw],c.support.family in ('CS','CVS','VS','Soldado'))]
    if c.opposite_stiffener:materials.append(('Enrijecedor oposto',c.stiffener_steel,[c.stiffener_t],True))
    for label,steel,thicknesses,plate in materials:
        s=STEELS[steel];limit=s.plate_max if plate else s.profile_max
        minimum=s.plate_min if plate else s.profile_min
        if (plate and not s.plate_allowed) or (not plate and not s.rolled_allowed) or max(thicknesses)>limit or min(thicknesses)<minimum:
            issue("error",f"{label}: produto/espessura fora do intervalo cadastrado para {steel}. Intervalo: {minimum:g} a {limit:g} mm; conferir mesa e alma separadamente.",s.source,'material')
    pmin=max(2.7*c.db,c.dh+c.db)
    tmin=min(c.tp,c.beam.tw)
    pmax=min(24*tmin,300)
    if c.pitch<pmin:issue("error",f"Passo p = {c.pitch:g} mm inferior ao mínimo {pmin:.2f} mm.","NBR 8800, 6.3.9")
    if c.pitch>pmax:issue("noncompliance",f"Passo p excede {pmax:.2f} mm para elementos pintados ou não sujeitos à corrosão.","NBR 8800, 6.3.10(a)")
    if c.bolt_columns==2 and c.gauge<pmin:issue('error',f'Espaçamento horizontal inferior a {pmin:.2f} mm.','NBR 8800, 6.3.9')
    if c.bolt_columns==2 and c.gauge>pmax:issue('noncompliance',f'Espaçamento horizontal excede {pmax:.2f} mm.','NBR 8800, 6.3.10')
    if c.beam_edge<=c.dh/2:issue("error","O furo intercepta a extremidade da viga; aumentar a ou reduzir g.")
    emin={12.7:19,15.875:22,19.05:25,22.225:28,25.4:32,28.575:38,31.75:41}[c.db]
    for label,e in [("borda vertical da chapa",c.edge_v),("borda livre da chapa",c.edge_h),("extremidade da viga",c.beam_edge)]:
        if e<c.dh/2:issue("error",f"O furo intercepta a {label}.")
        elif e<emin:issue("info",f"Distância à {label} = {e:.2f} mm abaixo da tabela 16 ({emin} mm): aplicada sua exceção mediante a verificação conservadora de pressão de contato/rasgamento calculada abaixo.","NBR 8800, 6.3.11 / tabela 16")
    for label,e,t in [("borda vertical da chapa",c.edge_v,c.tp),("borda livre da chapa",c.edge_h,c.tp),("extremidade da viga",c.beam_edge,c.beam.tw)]:
        if e>min(12*t,150):
            detail=(f' a − g = {c.a:g} − {c.gap:g} = {e:g} mm; limite = {min(12*t,150):g} mm. Para manter g = {c.gap:g} mm, use a ≤ {c.gap+min(12*t,150):g} mm, respeitando também as bordas mínimas.' if label=='extremidade da viga' else f' Valor = {e:g} mm; limite = {min(12*t,150):g} mm.')
            issue("noncompliance",f"Distância à {label} excede min(12t; 150 mm)."+detail,"NBR 8800, 6.3.12")
    limit_t=c.db/2+(1.6 if c.n<=5 else -1.6)
    ductile=(min(c.tp,c.beam.tw) if c.bolt_columns==1 else max(c.tp,c.beam.tw))<=limit_t and min(c.edge_h,c.beam_edge)>=2*c.db
    if c.bolt=="ASTM A307":issue("pending","O detalhamento de ductilidade da single plate com parafusos comuns A307 não está validado nesta versão.")
    k=(c.beam.d-c.beam.clear)/2
    if c.plate_top<max(k,c.coped_top)+c.weld or c.plate_top+c.hp>min(c.beam.d-k,c.beam.d-c.coped_bottom)-c.weld:
        issue("interference","A chapa/solda invade a região de mesa, concordância ou recorte da viga apoiada. Conferir alívios e montagem, preservando as dimensões resistentes calculadas.")
    for y in c.y_bolts:
        if min(y-max(k,c.coped_top),min(c.beam.d-k,c.beam.d-c.coped_bottom)-y)<c.tool_radius:
            issue("interference","Há interferência do envelope de montagem de parafuso/porca com mesa, concordância ou recorte.");break
    if c.a<c.weld+c.tool_radius:issue("interference","Envelope de montagem do parafuso invade a solda/face do apoio.")
    ts=c.support.tf if c.kind=="column_flange" else c.support.tw
    smaller=min(c.tp,ts)
    wmin=3 if smaller<=6.3 else 5 if smaller<=12.5 else 6 if smaller<=19 else 8
    if c.weld<wmin:issue("error",f"Filete inferior ao mínimo de {wmin} mm para a menor espessura da junta.","NBR 8800, 6.2.6.2.1 / tabela 11")
    wmax=c.tp if c.tp<6.3 else c.tp-1.5
    if c.weld>wmax+1e-8 and not c.reinforced_weld:issue("error",f"Filete superior a {wmax:.2f} mm na borda da chapa. Redimensionar ou especificar execução reforçada.","NBR 8800, 6.2.6.2.2")
    if not c.full_depth:
        note=short_fillet_note(c.hp,c.weld,'vertical')
        if note:issue('info',note,'NBR 8800, 6.2.6.2.3','detailing')
    if c.kind=="beam_web":
        ks=(c.support.d-c.support.clear)/2
        py=c.beam_level+c.plate_top
        if py<ks+c.weld or py+c.hp>c.support.d-ks-c.weld:
            issue("interference","Chapa/solda interfere nas mesas ou concordâncias da viga de apoio.")
        for flange in beam_flange_clearances(c):
            label=flange['flange']
            if flange['physical_overlap']:
                issue('interference',f'Sobreposição física com a mesa {label} da viga de apoio. Afastar a ponta ou ajustar o recorte.')
            elif not flange['clearance_satisfied']:
                issue('info',f'Folga de montagem junto à mesa {label}: {flange["clearance_mm"]:.2f} mm, '
                      f'inferior aos {c.clearance:.2f} mm informados. Os contornos não se sobrepõem; '
                      'conferir a folga no detalhamento.','Folga de montagem informada pelo usuário','detailing')
    if c.plate_top+c.hp>c.beam.d:issue("interference","A chapa ultrapassa a altura da viga apoiada.")
    if any(y-c.dh_net/2<=c.coped_top or y+c.dh_net/2>=c.beam.d-c.coped_bottom for y in c.y_bolts):
        issue('error','Um furo ultrapassa a seção remanescente da viga; não há ligamento resistente válido para o modelo.')
    if c.cope=='none' and c.beam.d-c.n*c.dh_net<=0:
        issue('error','A seção líquida de corte da alma apoiada não é positiva: d − n·dh,net ≤ 0.','NBR 8800, 5.2.4 e 6.5.5')
    if grip_factor(c.tp+c.beam.tw,c.db)<=0:issue("error","Pega fora do domínio da redução positiva de resistência dos parafusos.","NBR 8800, 6.3.7")
    if c.gap<c.weld:issue("interference", "A ponta da alma apoiada interfere no filete junto ao apoio: g deve superar o alcance da solda.")
    if any(i.severity=='interference' for i in out):issue('excluded',INTERFERENCE_ASSUMPTION,'Premissa de detalhamento')
    if c.N>0 and abs(c.eccentric_n)>1e-6:
        suffix=(' nas envoltórias nominais de parafusos, alma e chapa; o grupo de soldas usa o ponto físico yP em relação ao meio da altura do apoio.' if c.full_depth else ' no momento local.')
        issue("info",f"N é referido ao eixo da viga. Incluído |N·eN|, com eN = {c.eccentric_n:.2f} mm,"+suffix)
    g=dict(hp=c.hp,width=c.width,dh=c.dh,dh_net=c.dh_net,beam_edge=c.beam_edge,e=c.bolt_centroid_x,emin=emin,pmin=pmin,pmax=pmax,ductile=ductile,ts=ts,
           support_flange_clearances=beam_flange_clearances(c))
    return out,g


def strength(c:Connection, V:float, N:float, case="Entrada"):
    if N<0:raise ValueError('Compressão axial fora do domínio da single plate.')
    if c.full_depth:
        nominal=strength(replace(c,plate_shape='rectangular',opposite_stiffener=False),V,N,case)
        return _full_depth_adapt(c,nominal,V,N,case)[0]
    rows=[]
    def add(id,name,S,R,unit,ref,eq,subst,variables):
        rows.append(Check(id,name,S,R,unit,ref,eq,subst,variables,case))
    b=STEELS[c.beam_steel];s=STEELS[c.support_steel];p=STEELS[c.plate_steel]
    V=abs(V);N=abs(N);h=c.hp;t=c.tp;dn=c.dh_net
    M=V*c.bolt_centroid_x+N*abs(c.eccentric_n)  # envoltória dos sinais da excentricidade axial
    F=elastic_group(c.n,c.pitch,c.bolt_columns,c.gauge,V,N,M);Fmax=max(math.hypot(x,y) for x,y in F)
    grip=grip_factor(c.tp+c.beam.tw,c.db)
    add("bolts","Parafusos em corte simples",Fmax,grip*bolt_shear(c.db,BOLTS[c.bolt],c.threads or c.bolt=="ASTM A307"),"N",f"{NBR}, 6.3.3.2","F_Rd = kpega·α·π·db²·fub / (4·γa2)",f"kpega = {grip:.6f}; pega = {c.tp+c.beam.tw:.3f} mm; Fmax = {Fmax:.2f} N; α = {0.45 if c.threads or c.bolt=='ASTM A307' else 0.56}; db = {c.db:g}; fub = {BOLTS[c.bolt]:g}; γa2 = {G2}","kpega: redução por pega longa, 6.3.7; Fmax: resultante do parafuso crítico; db: diâmetro; fub: ruptura do aço do parafuso; α: coeficiente do plano de corte.")
    for id,label,th,fu,edge in [("bearing_plate","Contato e rasgamento da chapa",t,p.fu,min(c.edge_h,c.edge_v,c.gauge-c.dh/2 if c.bolt_columns>1 else math.inf)),("bearing_beam","Contato e rasgamento da alma",c.beam.tw,b.fu,min(c.beam_edge,c.gauge-c.dh/2 if c.bolt_columns>1 else math.inf,c.pitch-c.dh/2,min(c.y_bolts)-c.coped_top,c.beam.d-c.coped_bottom-max(c.y_bolts)))]:
        R,lc=bearing(c.db,c.dh,edge,c.pitch,th,fu)
        add(id,label,Fmax,R,"N",f"{NBR}, 6.3.3.3(a)","F_Rd = min(1,2·lc·t·fu; 2,4·db·t·fu) / γa2",f"lc conservador = {lc:.3f} mm; t = {th:g}; fu = {fu:g}; Fmax = {Fmax:.2f} N","lc: menor distância livre possível a bordas ou furos, adotada para qualquer direção da força; t: espessura ligada; fu: ruptura do metal-base.")
    Ag=h*t;An=(h-c.n*dn)*t;Zg=t*h*h/4;Zn=net_plastic_modulus(h,t,c.n,c.pitch,dn)
    Vy=.6*p.fy*Ag/G1;Vu=.6*p.fu*An/G2;Ny=p.fy*Ag/G1;Nu=p.fu*An/G2
    Cb=1.0 if N>0 and abs(c.eccentric_n)>1e-9 else 1.84
    Mnom,lam=plate_ltb(h,t,c.bolt_centroid_x,p.fy,Cb=Cb);My=Mnom/G1;Mu=p.fu*Zn/G2
    for id,label,dem,cap,unit,ref,eq,sub,vars in [
        ("plate_vy","Chapa — escoamento por corte",V,Vy,"N","6.5.5(a)","V_Rd = 0,60·fy·Ag / γa1",f"Ag = {h:.3f}×{t:.4f} = {Ag:.3f} mm²; fy = {p.fy:g}","Ag: área bruta; fy: escoamento; γa1 = 1,10."),
        ("plate_vu","Chapa — ruptura por corte",V,Vu,"N","6.5.5(b)","V_Rd = 0,60·fu·An / γa2",f"An = ({h:.3f} − {c.n}×{dn:.4f})×{t:.4f} = {An:.3f} mm²","An: área líquida; desconto do furo inclui acréscimo de 2 mm, salvo furação com broca; γa2 = 1,35."),
        ("plate_ny","Chapa — escoamento por tração",N,Ny,"N","6.5.3(a)","N_Rd = fy·Ag / γa1",f"{p.fy:g}×{Ag:.3f}/{G1}","N: força axial de tração; Ag: área bruta."),
        ("plate_nu","Chapa — ruptura por tração",N,Nu,"N","6.5.3(b)","N_Rd = fu·An / γa2",f"{p.fu:g}×{An:.3f}/{G2}","Área diretamente conectada da chapa; Ct = 1,0; não é uma emenda de barras."),
        ("plate_mu","Chapa — ruptura por flexão",M,Mu,"Nmm","6.5; complemento AISC Manual 9-8","M_Rd = fu·Zn / γa2",f"Zn = {Zn:.3f} mm³; fu = {p.fu:g}; M = |V|e + |N·eN| = {M:.3f} Nmm","Zn: módulo plástico líquido integrado descontando todos os furos; M: momento local, não momento de engaste."),
    ]: add(id,label,dem,cap,unit,f"{NBR}, {ref}",eq,sub,vars)
    add("plate_ltb","Chapa — flexão e estabilidade",M,My,"Nmm","P901 II.A-17B/19B, AISC F11; γa1 da NBR 8800","Mn = min(Mp; Cb·(1,52 − 0,274·λ·fy/E)·fy·W); M_Rd = Mn/γa1",f"λ = e·h/t² = {lam:.3f}; Cb = {Cb:.2f}; Mp = {p.fy*Zg:.3f} Nmm; Mn = {Mnom:.3f} Nmm","E = 200 000 MPa; Cb=1,0 quando há momento adicional de N excêntrico, e 1,84 no caso de referência; Lb = e; W = th²/6; Mp = fyth²/4. Usar Mp se λ ≤ 0,08E/fy; para λ > 1,9E/fy, Mn = min(Mp; 1,9ECbW/λ).")
    minor=0.0  # contenção fixa: sem momento em torno da menor inércia
    minor_y=p.fy*h*t*t/4/G1;minor_u=p.fu*(h-c.n*dn)*t*t/4/G2
    for suffix,Nr,Mr,Vr,Myr,label in [("y",Ny,My,Vy,minor_y,"escoamento e estabilidade"),("u",Nu,Mu,Vu,minor_u,"ruptura")]:
        eta=interaction(N,Nr,M,Mr,V,Vr,minor,Myr)
        add("interaction_"+suffix,"Chapa — interação N V M / "+label,eta,1,"—","AISC Manual 16ª ed., 12-2/12-3; resistências NBR explícitas","η = [n/2 + m]² + v² (n < 0,2); η = [n + 8m/9]² + v² (n ≥ 0,2)",f"n = {N/Nr:.6f}; m = {M/Mr+minor/Myr:.6f}; v = {V/Vr:.6f}; η = {eta:.6f}","n = N/NRd; m = Mx/MxRd + My/MyRd; v = V/VRd; My=0: hipótese fixa de contenção eficaz; não há solicitação no eixo de menor inércia. Complemento técnico, não equação da NBR.")
    # Caminhos L e U envolvendo todas as colunas; furos descontados em cada ramo.
    L=c.edge_v+(c.n-1)*c.pitch
    le=c.edge_h+(c.bolt_columns-1)*c.gauge;lenet=le-(c.bolt_columns-.5)*dn
    Av=L*t;Anv=(L-(c.n-.5)*dn)*t;At=lenet*t
    # P901 II.A-19A/19B: nonuniform tension in the full two-column
    # plate L path under V. The rotated N and axial U paths retain Cts=1.
    cts_plate_v=.5 if c.bolt_columns==2 else 1.0
    Bv=block_strength(Av,Anv,At,p.fy,p.fu,Cts=cts_plate_v)
    Bn=block_strength(le*t,lenet*t,(L-(c.n-.5)*dn)*t,p.fy,p.fu)
    Bu=block_strength(2*le*t,2*lenet*t,((c.n-1)*c.pitch-(c.n-1)*dn)*t,p.fy,p.fu)
    blockeq="R_Rd = min(0,6·fu·Anv + fu·Ant; 0,6·fy·Agv + fu·Ant) / γa2"
    add("block_plate","Chapa — bloco L sob N e V",(V/Bv)**2+(N/Bn)**2,1,"—","NBR 8800, 6.5.6; AISC Manual 12-1; P901 II.A-19A p.IIA-209 e II.A-19B p.IIA-224–226",
        'Rv = min(0,6fu·Anv,V + Cts,V·fu·Ant,V; 0,6fy·Agv,V + Cts,V·fu·Ant,V)/γa2; Rn = min(0,6fu·Anv,N + fu·Ant,N; 0,6fy·Agv,N + fu·Ant,N)/γa2; η = (V/Rv)² + (N/Rn)²',
        f'Rv = {Bv:.6f} N; Rn = {Bn:.6f} N; Agv,V = {Av:.6f}; Anv,V = {Anv:.6f}; Ant,V = {At:.6f} mm²; Agv,N = {le*t:.6f}; Anv,N = {lenet*t:.6f}; Ant,N = {(L-(c.n-.5)*dn)*t:.6f} mm²; Cts,V={cts_plate_v:g}; Cts,N=1',
        'Caminho L completo da chapa. Agv, Anv: áreas bruta/líquida ao corte; Ant: área líquida à tração. Sob V, Cts,V=0,5 nas duas colunas por tensão não uniforme no ligamento terminal; Cts,V=1 na coluna única. O caminho rotacionado sob N e o bloco U axial mantêm Cts=1. Caminhos parciais de coluna externa permanecem distintos. Coeficientes resistentes e γa2=1,35 da NBR.')
    add("block_plate_u","Chapa — bloco U sob tração",N,Bu,"N",f"{NBR}, 6.5.6",blockeq,f"Agv = {2*le*t:.3f}; Anv = {2*lenet*t:.3f}; Ant = {((c.n-1)*c.pitch-(c.n-1)*dn)*t:.3f} mm²","Caminho U entre a borda livre e os furos extremos; Cts = 1,0.")
    beam_h=c.beam.d-c.coped_top-c.coped_bottom
    Hb=min(c.beam.clear,beam_h);Ab=Hb*c.beam.tw
    if c.cope=='none':
        Anv=(c.beam.d-c.n*dn)*c.beam.tw
        if Anv<=0:raise ValueError('Área líquida de corte não positiva.')
        vy=.6*b.fy*Ab/G1
        vb,cv=web_shear(c.beam.clear,c.beam.tw,b.fy)
        vu=.6*b.fu*Anv/G2
        mode,vr=min((('escoamento da alma livre',vy),('instabilidade da alma livre',vb),('ruptura da seção líquida',vu)),key=lambda item:item[1])
        add('beam_v','Alma apoiada — envoltória de corte',V,vr,'N',
            f'{NBR}, 5.2.4, 5.4.3.1 e 6.5.5; Gerdau, 7ª ed., 5.4.1, p.98',
            'VRd = min(Vy; Vb; Vu); Vy = 0,60fy·hweb·tw/γa1; Vb = Vy·Cv; Vu = 0,60fu·(d − n·dh,net)·tw/γa2',
            f'hweb={Hb:.6f} mm; Agv,local={Ab:.6f} mm²; d={c.beam.d:g} mm; n={c.n}; dh,net={dn:.6f} mm; Anv={Anv:.6f} mm²; tw={c.beam.tw:g} mm; fy,viga={b.fy:g} MPa; fu,viga={b.fu:g} MPa; Cv={cv:.9f}; Vy={vy:.9f} N; Vb={vb:.9f} N; Vu={vu:.9f} N; governa: {mode}',
            'Escoamento/instabilidade preservam a área local conservadora da altura livre hweb·tw. Ruptura usa a altura total d conforme Gerdau: um furo completo por linha em cada plano vertical, n furos para uma ou duas colunas; não soma planos nem dobra a área. Solicitação |V|. Cv: NBR 5.4.3.1, kv=5,34, E=200 000 MPa; γa1=1,10; γa2=1,35. A verificação global do membro permanece externa.')
    else:
        add("beam_v","Alma apoiada — corte local",V,.6*b.fy*Ab/G1,"N",f"{NBR}, 6.5.5(a)","V_Rd = 0,60·fy·hweb·tw/γa1",f"hweb = {Hb:.3f}; tw = {c.beam.tw:g}; fy = {b.fy:g}","hweb: altura livre da alma considerada localmente; o corte líquido e a instabilidade do recorte estão na interação da seção remanescente.")
    # Somente a faixa da alma conectada é usada na resistência axial (limite conservador).
    Ax=min(Hb,h)*c.beam.tw;Axn=(min(Hb,h)-c.n*dn)*c.beam.tw
    add("beam_n","Alma apoiada — tração na faixa conectada",N,min(b.fy*Ax/G1,b.fu*Axn/G2),"N",f"{NBR}, 6.5.3; 5.2.4","N_Rd = min(fy·Aweb/γa1; fu·Anweb/γa2)",f"Aweb = {Ax:.3f}; Anweb = {Axn:.3f} mm²; fy = {b.fy:g}; fu = {b.fu:g}","Adota apenas a alma, sem contribuição das mesas: limite conservador para introdução da tração.")
    eb=c.beam_edge+(c.bolt_columns-1)*c.gauge;ebn=eb-(c.bolt_columns-.5)*dn
    Bu_b=block_strength(2*eb*c.beam.tw,2*ebn*c.beam.tw,((c.n-1)*(c.pitch-dn))*c.beam.tw,b.fy,b.fu)
    add("block_beam_u","Alma apoiada — bloco U sob tração",N,Bu_b,"N",f"{NBR}, 6.5.6",blockeq,f"Agv = {2*eb*c.beam.tw:.3f}; Anv = {2*ebn*c.beam.tw:.3f}; Ant = {(c.n-1)*(c.pitch-dn)*c.beam.tw:.3f} mm²","Caminho U na extremidade da alma apoiada; Cts = 1,0.")
    # Mecanismo de interação da alma do roteiro didático / SCI, acrescido de N linear.
    ell=(c.n-1)*c.pitch
    Vbc=V*ell/beam_h;VbcR=.6*b.fy*ell*c.beam.tw/G1
    reduction=max(0,1-(2*Vbc/VbcR-1)**2) if Vbc>.5*VbcR else 1
    Mbc=c.beam.tw*ell**2/6*b.fy/G1*reduction
    Vab=.6*b.fy*c.beam_edge*c.beam.tw/G1
    webM=Mbc+Vab*ell
    Mweb=V*c.x_bolts[-1]+N*abs(c.eccentric_n)
    add("beam_vm","Alma apoiada — interação local",Mweb/webM+N/(b.fy*h*c.beam.tw/G1) if webM>0 else math.inf,1,"—","Material didático de ligações flexíveis p.41; SCI/BCSA 2014; extensão conservadora linear para N","η = M/(M_BC,Rd + V_AB,Rd·ℓ) + N/Nweb,Rd",f"Mweb = {Mweb:.3f}; braço = {c.x_bolts[-1]:.3f}; ℓ = {ell:.3f}; M_BC,Rd = {Mbc:.3f}; V_AB,Rd = {Vab:.3f}; M_Rd = {webM:.3f} Nmm","ℓ: altura entre furos extremos; BC: faixa vertical; AB: ligamento horizontal. M_BC é reduzido quando V_BC > 0,5V_BC,Rd. Interação linear adicional de N é opção conservadora de implementação.")
    # Dois filetes: análise elástica de linha, sem majoração direcional de resistência.
    q=math.hypot(N/(2*h)+3*M/h**2,V/(2*h))
    wcalc=effective_fillet_leg(h,c.weld)
    qr=.6*c.fw*(wcalc/math.sqrt(2))/G2
    add("weld","Soldas — metal de adição",q,qr,"N/mm",f"{NBR}, 6.2.5 / tabela 9; 6.2.6.2.3","qmax = √[(N/2h + 3M/h²)² + (V/2h)²]; wcalc = min(w; h/4); qRd = 0,6·fw·(wcalc/√2)/γw2",f"qmax = {q:.5f}; qRd = {qr:.5f}; h = {h:.3f}; w especificado = {c.weld:g}; wcalc = {wcalc:g}; fw = {c.fw:g}","Dois filetes verticais contínuos; γw2 = 1,35. Perna de cálculo limitada a h/4 conforme 6.2.6.2.3. Envoltória conservadora com o momento local completo também na solda; sem aumento direcional da resistência.")
    ts=c.support.tf if c.kind=="column_flange" else c.support.tw
    add("base_plate","Metal-base da chapa junto à solda",2*q,min(.6*p.fy*t/G1,.6*p.fu*t/G2),"N/mm",f"{NBR}, 6.5.5","qRd = min(0,6·fy·tp/γa1; 0,6·fu·tp/γa2)",f"qSd = 2×{q:.5f}; tp = {t:.4f}; fy = {p.fy:g}; fu = {p.fu:g}","Resultante por unidade de comprimento; critério de cisalhamento conservador para a resultante combinada.")
    add("support_shear","Apoio — corte e ruptura local",math.hypot(V,N),min(.6*s.fy*2*h*ts/G1,.6*s.fu*2*h*ts/G2),"N",f"{NBR}, 6.5.5; P901 II.A-17B/19B","R_Rd = min(0,6·fy·2h·ts/γa1; 0,6·fu·2h·ts/γa2)",f"h = {h:.3f}; ts = {ts:g}; fy = {s.fy:g}; fu = {s.fu:g}","ts: espessura efetivamente soldada, mesa do pilar ou alma da viga. Esta verificação não cobre flexão fora do plano da alma do apoio.")
    # SCI P358, p.128: duas alternativas. A rigorosa publicada é para V puro.
    conservative=ts*s.fu/(p.fy*G2)
    # A expressão impressa contém ts * tp, não ts². O tp em ambos os
    # lados cancela: 6 V e γa2 <= ts fu,s hp² (apenas cortante puro).
    rigorous=ts*t*s.fu*h*h/(6*V*c.bolt_centroid_x*G2) if V>0 and N==0 else 0
    punch_limit=max(conservative,rigorous)
    add("support_punch","Apoio — requisito contra punção",t,punch_limit,"mm",
        "SCI P358 (2014), p.128, Check 10; γa2 da NBR 8800",
        "tp ≤ max[ts·fu,s/(fy,p·γa2); ts·tp·fu,s·hp²/(6V·e·γa2)] (segunda parcela apenas V puro)",
        f"tp={t:.4f}; limite conservador={conservative:.4f}; termo à direita por V puro={rigorous:.4f}; adotado={punch_limit:.4f} mm",
        "Condição do método. ts: espessura original do apoio; tp: espessura da chapa; hp: altura conectada; e: excentricidade. A alternativa V puro contém tp nos dois lados e equivale a 6V·e·γa2 ≤ ts·fu,s·hp²; seu termo à direita não é uma espessura máxima independente de tp. Para N>0 mantém-se somente o requisito conservador. Não substitui a verificação fora do plano do apoio.")
    rows.extend(column_checks(c,V,N,case))
    rows.extend(additional_checks(c,V,N,M,case,bolt_shear,plate_ltb,block_strength))
    rows.extend(support_component_checks(c,V,N,case))
    return [SinglePlateCheck(**row.__dict__) for row in rows]


def _full_depth_adapt(c,rows,V,N,case):
    """Keep distinct component envelopes and replace the web-only transfer."""
    kept=[]
    for row in rows:
        if row.id in FULL_DEPTH_REPLACED_CHECKS:continue
        if row.id in FULL_DEPTH_NOMINAL_IDS:
            values=dict(row.__dict__)
            values['name']+=' / referência retangular nominal'
            values['variables']+=' Referência do modelo retangular nominal, com envelope legado M=|V|e+|N·eN|; não estabelece a distribuição física na chapa de três bordas nem comprova falha do complemento.'
            row=SinglePlateNominalReferenceCheck(**values)
        kept.append(row)
    weld_rows,group=full_depth_weld_checks(c,V,N,case)
    return kept+weld_rows,group


def evaluate(c:Connection):
    issues,g=geometry(c);r=SinglePlateResult(issues=issues,geometry=g)
    if any(i.severity=="error" for i in issues) or c.N<0:return r
    try:
        # Keep original bolt/beam envelopes and a separately labelled nominal
        # rectangular-plate reference. Never call the dormant full-depth branch
        # in support_component_checks, which applies scalar receiver shear.
        calc=replace(c,plate_shape='rectangular',opposite_stiffener=False) if c.full_depth or c.opposite_stiffener else c
        r.actual=strength(calc,c.V,c.N,'Entrada')
        R=math.hypot(c.V,c.N)
        factor=design_factor(c)
        r.minimum_factor=factor
        r.checks=strength(calc,c.V*factor,c.N*factor,"Mínimo normativo de 45 kN" if factor>1 else "Entrada")
        if c.full_depth:
            r.actual,r.actual_full_depth_weld_group=_full_depth_adapt(c,r.actual,c.V,c.N,'Entrada')
            r.checks,r.full_depth_weld_group=_full_depth_adapt(c,r.checks,c.V*factor,c.N*factor,"Mínimo normativo de 45 kN" if factor>1 else "Entrada")
        if R==0:r.issues.append(Issue("pending","Esforços nulos: a direção do mínimo normativo não está definida. Informe o caso de cálculo."))
        if factor>1:r.issues.append(Issue("info",f"Entrada preservada. Verificação adicional com resultante de 45 kN na mesma direção: V = {c.V*factor/1000:.3f} kN; N = {c.N*factor/1000:.3f} kN.","NBR 8800, 6.1.5.2"))
    except (ArithmeticError,ValueError) as exc:
        r.issues.append(Issue("error","Geometria produz áreas ou resistências inválidas. Revise furos, recortes e dimensões.",origin='numeric'))
        r.actual=[];r.checks=[]
        r.full_depth_weld_group=None;r.actual_full_depth_weld_group=None
    return r

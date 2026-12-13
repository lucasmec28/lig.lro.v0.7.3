"""Uma fonte de conteúdo para as exportações da combinação Tipo 2."""
from .base_analitica import fmt
from .base_analitica_mc import word,pdf
from .base_plate import DETAIL
from .rotulada_analitica import governing,index_text,STANDARDS,conclusion
from .rotulada_componentes import SPEC, CURRENT, FOUNDATION


def value(v,unit):
    divisor,label={'N':(1000,'kN'),'Nmm':(1e6,'kN·m')}.get(unit,(1,unit))
    return fmt(v/divisor,3),label


def results(r,short=False):
    rows=[]
    checks=r.checks
    if short:
        groups={}
        for row in checks:
            if row.id.startswith(('bp_uw_leg','bp_uw_length','bp_uw_overlap','bp_uw_shelf','bp_uw_edge','bp_anchor_washer_')):
                group='Detalhamento governante'
            elif row.id.startswith('p2_plate_'):
                group='Placa perfurada sob V'
            elif row.id.startswith('p2_geom_'):
                group='Dimensões da ancoragem'
            elif row.id.startswith('p2_') and row.id not in ('p2_open_friction','p2_union','p2_bearing_column','p2_panel'):
                group='Ancoragem e placa · condição governante'
            else:
                group=row.id
            if group not in groups or row.ratio>groups[group].ratio:
                groups[group]=row
        checks=list(groups.values())
    for row in checks:
        sd,u=value(row.demand,row.unit)
        rd,_=value(row.resistance,row.unit)
        rows.append((row.name,sd,rd,u,index_text(row.ratio)))
    return rows


def contents(data,c,r,cone,short):
    a=r.geometry
    t=DETAIL[data['bolt']]
    inputs=[
        ('Perfil e aço da placa',f"{c.column.name} · {c.plate_steel}"),
        ('Placa L × B × t',f"{fmt(c.L,1)} × {fmt(c.B,1)} × {fmt(c.tp,2)} mm"),
        ('Ações ELU na face superior',f"N = {fmt(c.N/1000)} kN · V = {fmt(c.V/1000)} kN · M aplicado = 0"),
        ('Hastes e corte',f"4 × {data['bolt']} A36 · porca enterrada ASTM A563 A heavy hex · passo {fmt(c.a2,0)} mm · {data['path']}"),
        ('Bloco e embutimento',f"{fmt(data['block_l'],0)} × {fmt(data['block_b'],0)} × {fmt(c.block_h,0)} mm · hef = {fmt(c.hef,1)} mm"),
        ('Concreto e graute',f"fck = {fmt(c.fck,1)} MPa · graute {fmt(c.grout_t,1)} mm, {fmt(c.grout_fck,1)} MPa")]
    inputs.append(('Detalhe pilar–placa e arruelas',data['detail']+f" · arruelas {fmt(c.anchor_washer_side,1)} × {fmt(c.anchor_washer_side,1)} × {fmt(c.anchor_washer_t,3)} mm"))
    gov=governing(r)
    warnings=[i.text for i in r.issues if i.severity in ('noncompliance','interference','model')]
    first=[('title','Placa de base W rotulada · memória '+('simplificada' if short else 'completa')),
        ('p',c.project+' · '+conclusion(r)),('table',['Entrada','Valor de projeto'],inputs,[.33,.67]),('image',),
        ('table',['Verificação','Sd','Rd','Un.','Índice'],results(r,short=True),[.46,.16,.16,.09,.13]),
        ('p',(f"Maior utilização resistente {index_text(gov.ratio)} · {gov.name}. " if gov else 'Combinação sem verificação resistente solicitada. ')+conclusion(r)+'.')]
    det=a['montagem_tipo2']
    review=[('title','Condições do resultado e montagem'),('p',c.project+' · '+conclusion(r))]
    review.extend(('p',text) for text in warnings)
    if any(not row.passed for row in r.checks):
        review.append(('p','Excedem o limite as verificações de '+', '.join(row.name for row in r.checks if not row.passed)+'.'))
    review.extend(('p',reason) for reason in dict.fromkeys(a['pendencias_tipo2']))
    review.append(('h','Ancoragem e dimensões de referência'))
    review.append(('p',a['detalhe_tipo2']))
    review.append(('p',f"Bloco com mínimos de {fmt(det['min_l'],1)} × {fmt(det['min_b'],1)} × {fmt(det['min_h'],1)} mm. "
                       "A altura considera também o comprimento real de projeto do bloco. "
                       "O comprimento enterrado soma hef, a altura da porca e a ponta de uma bitola."))
    if data['detail']==CURRENT:
        review.append(('p',a['roscas_tipo2']))
    review.append(('p',a['civil_tipo2']))
    if 'resumo_painel' in a:
        review.append(('p',a['resumo_painel']))
    if c.native_anchor_shear:
        review.append(('p',f"Perna dos filetes de {fmt(data['weld'],2)} mm. Folga geométrica estimada de {fmt(det['clearance'],2)} mm, "
                          "incluída a concordância do perfil W. Conferir acesso de execução."))
    review.append(('p',a['ancoragem_aci']))
    review.append(('p',FOUNDATION))
    if short:
        review.append(('h','Critérios e leitura'))
        review.append(('p',STANDARDS))
        if data['detail']==CURRENT:review.append(('p',SPEC))
        review.append(('p','A tabela apresenta os índices governantes de detalhamento e dos componentes adicionais. A memória completa discrimina cada condição.'))
        return [first,review]
    p=c.column
    detail=[('title','Geometria, equilíbrio e componentes'),('p',STANDARDS),
        ('eq',f"L = d + 4a₁ = {fmt(p.d,1)} + 4 × {fmt(c.a1,1)} = {fmt(c.L,1)} mm"),
        ('eq',f"B = a₂ + 2a₁ = {fmt(c.a2,1)} + 2 × {fmt(c.a1,1)} = {fmt(c.B,1)} mm"),
        ('p',f"Furos da placa e da arruela = {fmt(t['df'],1)} e {fmt(c.db+1.5,2)} mm. Arruela quadrada {fmt(c.anchor_washer_side,1)} × {fmt(c.anchor_washer_side,1)} × {fmt(c.anchor_washer_t,3)} mm."),
        ('p',f"Regime {a['case']}. N positivo comprime. Momento externo nulo. Corte na direção da alma, adotado na face superior. Os quatro chumbadores ocupam as coordenadas (±{fmt(c.a,1)}, ±{fmt(c.a,1)}) mm."),
        ('eq',f"C − ΣTi = {fmt(a['C']/1000,3)} − {fmt(a['T_total']/1000,3)} = {fmt(c.N/1000,3)} kN"),
        ('p',f"Comprimento comprimido = {fmt(a['lc'],2)} mm. Tração por haste = {fmt(a['Ft_max']/1000,3)} kN. Espessura de placa requerida = {fmt(a['t_required'],3)} mm.")]
    if data['detail']==CURRENT:
        detail.append(('p',SPEC))
        detail.append(('p',f"Altura da porca de {fmt(det['tip_min']-c.hef-c.db,3)} a {fmt(det['tip']-c.hef-c.db,3)} mm "
                         "segundo a série heavy hex ASME B18.2.2. A menor controla o alcance até h₁ e a maior controla o cobrimento."))
        detail.append(('eq',f"dₐ,máx = [mín(h₁, ponta mínima) − ({det['thread_bottom']} + db)/2]/2 = {fmt(det['da'],2)} mm"))
    if 'arruela_axial' in a:
        hole,side,thick=a['arruela_axial']
        detail.append(('p',f"Arruela à tração · DG1 Tab. 4-3. Furo de referência ≤ {fmt(hole,2)} mm, lado ≥ {fmt(side,2)} mm e espessura ≥ {fmt(thick,3)} mm."))
    if c.N>0:
        detail.extend([('eq','m = (L − 0,95d)/2     n = (B − 0,80bf)/2     n₀ = √(d bf)/4'),
                       ('eq','X = [4d bf/(d + bf)²] N/(L B σRd)     λ = mín[1, 2√X/(1 + √(1−X))]'),
                       ('eq',f"lmax = máx(m, n, λn₀) = máx({fmt(c.m,2)}, {fmt(c.n,2)}, {fmt(a['lambda']*c.n0,2)}) = {fmt(a['lmax'],2)} mm")])
    if c.N<0:
        detail.append(('eq',f"Tᵢ = |N|/4 = {fmt(abs(c.N)/1000,3)}/4 = {fmt(a['Ft_max']/1000,3)} kN"))
    if c.native_anchor_shear:
        detail.append(('p',f"Quatro filetes contínuos em cada arruela superior, perna {fmt(data['weld'],1)} mm, SMAW/E7018 em passe único. A solda de cada arruela recebe a resistência não reduzida de uma haste. O modelo de corte inclui a flexão local da haste."))
    else:detail.append(('p','Corte exclusivamente por atrito mobilizado pela compressão na interface placa–graute.'))
    if cone:
        detail.extend([('h','Cone em tração'),('eq','Nb = 24 √f′c hcalc^1,5 (lbf, psi e pol.)     ANco = 9 hcalc²'),
                       ('p',f"hef físico = {fmt(c.hef,1)} mm, hcalc = {fmt(cone['hcalc'],1)} mm e borda mínima = {fmt(cone['cmin'],1)} mm. Foram comparadas as hastes isoladas e o grupo quando aplicável.")])
    elif c.N>=0:detail.append(('p','O cone de tração está sem solicitação nesta combinação.'))
    else:detail.append(('p','Cone fora do domínio declarado de cálculo.'))
    pages=[first,review,detail]
    if c.native_anchor_shear and c.V and any(row.id=='p2_breakout' for row in r.checks):
        pages.append([('title','Ancoragem em concreto fissurado · corte'),
            ('p','As quatro hastes e as duas linhas alternativas equilibram a mesma força V. Para cada caso, o cálculo compara a borda na direção do corte e as duas bordas paralelas, conservando a geometria e os limites reais do bloco.'),
            ('eq','Vb = mín[7 (le/db)^0,2 √db √f′c ca^1,5; 9 √f′c ca^1,5]'),
            ('p','Expressão em lbf, pol. e psi. O motor converte 1 pol. = 25,4 mm, 1 psi = 0,0068947573 MPa e 1 lbf = 4,4482216 N. le = mín(hef, 8 db).'),
            ('eq','AVco = 4,5 ca²     ϕVcb = 0,70 (AVc/AVco) ψec ψed ψh kpar Vb'),
            ('p','AVc é a área projetada na face, limitada pelas bordas e pela profundidade real. Para carregamento perpendicular kpar = 1. Na construção perpendicular equivalente da borda paralela kpar = 2. O cálculo compara as linhas e apresenta o caso governante.'),
            ('eq','ϕVcp = 0,70 kcp Ncp     kcp = 1 se hef < 63,5 mm, ou 2 se hef ≥ 63,5 mm'),
            ('p','Ncp é a resistência nominal do cone do conjunto efetivamente solicitado ao corte. No estado com duas hastes a projeção considera aquela linha.'),
            ('eq','βN = máx(Nu/ϕNn)     βV = máx(Vu/ϕVn)'),
            ('p','Se βN e βV excedem 0,20, exige-se βN + βV ≤ 1,20. Os limites individuais βN ≤ 1 e βV ≤ 1 também se aplicam.')])

    ash=a.get('anchor_shear')
    if ash and c.washer_clearance>=0:
        rod=ash['rods'][0]
        pages.append([('title','Corte nas quatro hastes e solda das arruelas'),
            ('p','A mesma tração atua nas quatro hastes desta configuração centrada. As resistências das quatro hastes mobilizadas são somadas. As ações de entrada já estão majoradas.'),
            ('eq','Ab = π db²/4     Fv,Rd = 0,45 Ab fu/γa2     Ft,Rd = 0,75 Ab fu/γa2'),
            ('eq',f"Fv,Rd = {fmt(ash['shear_unreduced_rd']/1000,3)} kN     Ft,Rd = {fmt(ash['tension_rd']/1000,3)} kN"),
            ('eq','α = 1,45 [(tp + ta/2)/db] (fu/fy) (γa1/γa2)     si = 0,533 Ti/Fv,Rd'),
            ('eq',f"α = 1,45 [({fmt(c.tp,2)} + {fmt(c.anchor_washer_t,2)}/2)/{fmt(c.db,2)}] × (400/250) × (1,10/1,35) = {fmt(ash['alpha'],5)}"),
            ('eq','Vespecial,i = Fv,Rd [√(1 + α² − si²) − α smax] / (1 + α²)'),
            ('eq','Vinteração,i = Fv,Rd √[1 − (Ti/Ft,Rd)²]     Vconcreto,i = 5 db² σc,Rd'),
            ('eq',f"VRd,i = mín({fmt(rod['steel_rd']/1000,3)}, {fmt(rod['combined_rd']/1000,3)}, {fmt(ash['concrete_cap']/1000,3)}) = {fmt(rod['rd']/1000,3)} kN"),
            ('eq',f"VRd,grupo = ΣVRd,i = {fmt(ash['group_rd']/1000,3)} kN"),
            ('p',f"Esforço para a solda de cada arruela = Fv,Rd = {fmt(ash['weld_force_per_washer']/1000,3)} kN. O furo da placa é alargado e o da arruela é padrão. Conferir execução do detalhe centrado em quatro bordas e transferência local à placa."),
            ('p','As expressões especiais exigem tração admissível, radicando não negativo e si ≤ 1. Fora desse domínio o aplicativo atribui resistência de grupo nula.')])
    path=a.get('corte_local')
    if path:
        pages.append([('title','Caminho do corte na ligação com arruelas soldadas'),
            ('p','Cada metade simétrica recebe metade do corte. Para uma haste adota-se a linha inteira ativa, com duas hastes. '
                 'O braço de flexão local segue a hipótese de curvatura reversa do DG1.'),
            ('eq',f"Q = |V|/2 = {fmt(path['rod_force']/1000,3)} kN     er = (tp + ta/2)/2 = {fmt(path['arm'],3)} mm"),
            ('eq',f"Mr = Q er = {fmt(path['m']/1000,3)} kN·mm"),
            ('p','O grupo de filetes da arruela é dimensionado à força resistente não reduzida de uma haste. '
                 'O equilíbrio local da alma usa o cortante aplicado na ligação. A distância do centro da arruela '
                 'à face superior acrescenta ta/2, e a translação ao plano médio da placa acrescenta tp/2.'),
            ('eq','Malma = |V| (er + ta/2)     Mloc = |V| (er + ta/2 + tp/2)'),
            ('p','Os momentos nas três seções representam o mesmo caminho de forças. O equilíbrio global da base conserva M aplicado igual a zero.'),
            ('p',f"Abertura adotada para as áreas líquidas de {fmt(path['diameter'],2)} mm, com 2 mm de acréscimo. "
                 f"Trecho reto da alma de {fmt(path['web_length'],2)} mm. Cada corte longitudinal passa pelos dois furos físicos de um lado. "
                 + ("Os dois caminhos de rasgamento usam uma ou duas aberturas. O corte transversal usa a largura líquida da placa."
                    if 'moment' in path else "As dimensões impedem aplicar todas as verificações da faixa. Consultar as condições do resultado.")),
            ('p','As faixas nominais são verificadas separadamente. A interação local de N e V requer o painel bidimensional no domínio indicado.')])
    if 'painel_tipo2' in a:
        panel=a['painel_tipo2']
        levels=panel['levels']
        rows=[(str(v['n']),str(v['nel']),*(fmt(x,2) for x in v['peaks']),f"{v['error']:.2e}") for v in levels]
        pages.append([('title','Placa perfurada · distribuição bidimensional de N e V'),
            ('p',a['resumo_painel']),
            ('h','Hipóteses e aplicação das ações'),
            ('p','Meia placa por simetria em y. Origem no centro, x paralelo à alma, z positivo para cima. '
                 'Contorno externo livre e seção W rígida, com alma e mesas ligadas por solda de penetração total. '
                 'Furos físicos aproximados por polígonos circunscritos. O acréscimo de 2 mm aplica-se às áreas líquidas das faixas.'),
            ('p','A reação de compressão distribui-se sobre a área da placa sem furos. Na tração, Ti atua na área de cada '
                 'arruela apoiada sobre a placa. Pressão na malha fina, positiva para cima, de '+fmt(levels[-1]['pressure'],3)+' MPa.'),
            ('p','Na mesma combinação, o corte segue pelas quatro linhas de solda de cada arruela. '
                 'Q vale V/4 nas quatro hastes ou V/2 por haste na linha ativa. s é o lado da arruela e ξ a abscissa relativa ao seu centro.'),
            ('eq','qx = −Q/(4s)     qz = Q (er + ta/2) ξ /(2 s³/3)     my = qx tp/2'),
            ('h','Membrana Q4 e placa de Mindlin com corte MITC4'),
            ('p','Integração 2 × 2, E = 200.000 MPa, ν = 0,30 e fator de corte 5/6. A tensão de membrana soma-se à de flexão em '
                 'cada face. Por envoltória, combina-se o pico de corte transversal de seção retangular.'),
            ('eq','σx,y = nx,y/tp ± 6 mx,y/tp²     τxy = nxy/tp ± 6 mxy/tp²     τt = 1,5 √(Qx²+Qy²)/tp'),
            ('p','Máximos em MPa nos pontos de Gauss. n é o número de divisões por filete. O resíduo relativo compara as reações a N, V e ao momento local.'),
            ('table',['n','Elementos','Quatro hastes','Dianteira','Oposta','Resíduo'],rows,[.08,.17,.21,.17,.15,.22]),
            ('p','Exige-se resíduo até 10⁻⁷ e diferença relativa à malha fina até 10% em cada hipótese. '
                 'Esses limites internos detectam sensibilidade numérica. Picos nas quinas de vínculos rígidos podem depender da idealização. '
                 'O método complementar não mede tensões de contato tridimensionais.'),
            ('p','Formulação · Bathe e Dvorkin (1985), International Journal for Numerical Methods in Engineering 21, 367–383. '
                 'AISC Design Guide 1, 3ª ed., §4.3.3 para o braço de flexão da haste.')])
    for start in range(0,len(r.checks),5):
        page=[('title','Verificações dos componentes')]
        for row in r.checks[start:start+5]:
            page.extend([('h',row.name),('eq',row.equation),('p',row.substitution.replace('; ','. ').replace(';','. ')),
                         ('p',row.reference+' · índice '+index_text(row.ratio))])
        pages.append(page)
    return pages


def exports(data,c,r,cone,image,short):
    pages=contents(data,c,r,cone,short)
    return tuple(f(None,short,image,content=pages,title="Placa de base W rotulada",image_width=146) for f in (word,pdf))

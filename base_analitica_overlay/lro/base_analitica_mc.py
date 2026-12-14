"""Um conteúdo para o Word editável e o PDF, vinculado ao mesmo estado do cálculo."""
from io import BytesIO
from math import sqrt, pi
from xml.sax.saxutils import escape

from .models import STEELS
from .base_analitica import checks, fmt as f, SCOPE, SHEAR

def pages(s, short):
    c,p,r,a,pr=s["c"],s["p"],s["r"],s["anchor"],s["profile"]
    rod=r["rods"];cone=r["cone"]["worst"];v=max(rod,key=lambda a:a["I"])
    wing=max(r["wings"],key=lambda w:w["I"])
    maximum=max(row[-1] for row in checks(s) if row[-1] is not None)
    inputs=[
        ("Ações na face inferior",f"N = {f(p['N'])} kN, Mx* / My* = {f(p['Mx'])} / {f(p['My'])} kN·m"),
        ("Corte e torção",f"Vx / Vy = {f(p['Vx'])} / {f(p['Vy'])} kN, Mz = {f(p['Mz'])} kN·m"),
        ("Pilar e placa",f"{pr['name']} · {f(p['B'],1)} × {f(p['L'],1)} × {f(c['tp'],1)} mm"),
        ("Laterais",f"2 chapas · {c['steel']} · t = {f(p['ts'],1)} mm · H = {f(p['h'],1)} mm"),
        ("Chumbadores",f"{p['n']} × {c['bolt']} A36 · furo Ø {f(p['hole'],1)} mm · barra reta com porca embutida"),
        ("Concreto e ancoragem",f"Bloco {f(c['block_x'],0)} × {f(c['block_y'],0)} × {f(c['depth'],0)} mm · f′c = {f(c['fc'],1)} MPa · hef = {f(c['hef'],1)} mm")]
    inputs.extend([
        ("Aços do W e da placa",c["profile_grade"]+" / "+c["plate_grade"]),
        ("Pernas dos filetes", " / ".join(f(c[key],1) for key in ("leg_flange","leg_web","leg_base","leg_side"))+" mm · mesa/placa, alma/placa, lateral/placa, mesa/lateral"),
        ("Graute",f"{f(s['grout'],1)} mm · {f(c['grout_fc'],1)} MPa")])
    results=[(name,f(sd,3),f(rd,3) if rd is not None else "—",unit,f(ix,3) if ix is not None else "Sem tração") for name,sd,rd,unit,ix in checks(s)]
    first=[("title","Memória de cálculo "+("simplificada" if short else "completa")),
           ("p",c["project"]+" · Placa de base W com duas chapas laterais"),
           ("table",["Entrada","Valor de projeto"],inputs,[.28,.72]),
           ("image",),("p",f"Maior índice parcial {f(maximum,3)}. "+SCOPE)]
    summary=[("title","Verificações da combinação"),
             ("p","Resultados parciais. "+("Há limites ultrapassados." if maximum>1 else "Concluir as pendências do detalhe.")),
             ("table",["Verificação","Sd","Rd","Un.","Índice"],results,[.43,.15,.15,.14,.13])]
    issues=[("title","Condições para o uso dos resultados"),("p",SCOPE),("p",SHEAR),("h","Conferências necessárias")]
    issues.extend(("p","• "+text) for text in s["extra"]["issues"])
    if short:return [first,summary,issues]
    rowid=rod.index(v)+1
    count=sum(o["V"]>1e-8 for o in rod)
    d=r["d"]
    xs=[v for v in rod if v["T"]>0]
    pressure=r["qmax"]/p["qRd"]
    delta_units="N em kN e M em kN·m"
    support=[
      ("title","Geometria, apoio e equilíbrio vertical"),
      ("p","N positivo em compressão. Mx* e My* positivos elevam a pressão em +y e +x. As ações entram combinadas e majoradas na face inferior da placa."),
      ("table",["Dado","Valor utilizado"],[
       ("Perfil W · d / bf / tw / tf", " / ".join(f(pr[k],2) for k in ("d","bf","tw","tf"))+" mm"),
       ("Chumbadores · eixos e disposição",f"±ax = {f(p['ax'],1)} mm · ±ay = {f(p['ay'],1)} mm · duas linhas em "+("x" if p['layout']==0 else "y")),
       ("Tabela 18 · referência construtiva",f"h₁ = {f(a['h1'],0)} mm · Nb,mín = {f(a['block_min'],0)} mm · fck,mín = {f(a['fc_min'],0)} MPa. A tabela prevê armadura mínima no bloco."),
       ("Arruela solta e furo da placa",f"{f(a['washer'],0)} × {f(a['washer'],0)} × {f(a['washer_t'],1)} mm · furo Ø {f(p['hole'],2)} mm"),
       ("Afastamentos do centro às faces −x / +x / −y / +y", " / ".join(f(s["concrete"][k],1) for k in ("left","right","back","front"))+" mm"),
       ("Apoio após a cura",f"Graute com {f(s['grout'],1)} mm · kc = {f(p['kc'],3)} N/mm³ · sem reação de compressão nas porcas"),
       ("Haste · elasticidade",f"Rosca UNC {f(a['threads_inch'],1)} fios/pol. · E = 200.000 MPa · comprimento equivalente = {f(c['leq'],1)} mm"),
       ("Corte após o contato",f"kh = {f(c['kh'],2)} kN/mm por haste · folga radial = {f(r['contact']['gap'],3)} mm")],[.43,.57]),
      ("p",f"Referência construtiva para bloco centrado, conforme Tabela 18 corrigida. Com o Nb informado, Bb,ref / Nb,ref / Ab,ref = {f(s['extra']['fit']['block_min_x'],1)} / {f(s['extra']['fit']['block_min_y'],1)} / {f(s['extra']['fit']['depth_min'],1)} mm. Confirmar margens em caso de excentricidade."),
      ("h","Rigidez axial e contato unilateral"),
      ("eq","At = (π/4) (db − 0,9743 × 25,4/nUNC)²"),
      ("eq",f"At = {f(s['at'],3)} mm²     ki = E At / Leq = {f(p['ki'],1)} N/mm"),
      ("p","O comprimento equivalente representa os trechos deformáveis e as flexibilidades em série referidas à área de tração da rosca. Os valores iniciais de rigidez e os desvios de montagem centrados são hipóteses ilustrativas a confirmar no projeto."),
      ("eq","w = d₀ + d₁ (2y/L) + d₂ (2x/B)     q = kc max(w, 0)     Ti = ki max(−wi, 0)"),
      ("p","O polígono comprimido é integrado sobre a placa com exclusão dos furos. Os furos circulares são aproximados por polígonos de igual área. Os três coeficientes são resolvidos por equilíbrio de força e dos dois momentos."),
      ("eq","∫q dA − ΣTi = N     ∫yq dA − Σyi Ti = Mx*     ∫xq dA − Σxi Ti = My*"),
      ("p",f"d₀ / d₁ / d₂ = {' / '.join(f(k,6) for k in d)} mm. Área líquida {f(r['Ag'],1)} mm². Área comprimida {f(r['area'],1)} mm² ({f(r['pct'])}%)."),
      ("eq",f"Cg − ΣTi = {f(r['Cg'],3)} − {f(sum(o['T'] for o in rod),3)} = {f(p['N'],3)} kN"),
      ("p","Resíduos de N / Mx* / My*: "+" / ".join(f"{i:.2e}" for i in r["residual"])+f" ({delta_units})."),
      ("eq",f"qRd = 0,85 f′c / 1,40 = {f(p['qRd'],3)} MPa     qmáx / qRd = {f(r['qmax'],3)} / {f(p['qRd'],3)} = {f(pressure,3)}"),
      ("p","Pressão no concreto com A₂/A₁ = 1, sem aumento por confinamento. Conferir a resistência especificada e a execução do graute.")]
    steel=[("title","Hastes e raízes das chapas laterais"),
      ("h","Equilíbrio horizontal após o deslizamento"),("p",SHEAR),
      ("eq","uᵢ = (Δxi + ux − θ yi, Δyi + uy + θ xi)     g = (df − db)/2"),
      ("eq","Vi = kh max(‖uᵢ‖ − g, 0) uᵢ/‖uᵢ‖     ΣVi = V     Σ(xi Vyi − yi Vxi) = Mz"),
      ("p",f"Força nula enquanto a folga está aberta. ux / uy = {f(r['contact']['ux'],3)} / {f(r['contact']['uy'],3)} mm. θ = {f(1000*r['contact']['rotation'],4)} mrad. {count} de {p['n']} hastes transmitem cortante."),
      ("table",["Haste","x / y (mm)","Δx / Δy (mm)","T (kN)","Vx / Vy (kN)","I aço"],[
        (str(i),f"{f(o['x'],1)} / {f(o['y'],1)}",f"{f(dx,2)} / {f(dy,2)}",f(o['T'],3),
         f"{f(o['vx'],2)} / {f(o['vy'],2)}",f(o['I'],3)) for i,(o,(dx,dy)) in enumerate(zip(rod,s["offsets"]),1)],[.09,.20,.19,.15,.23,.14]),
      ("eq","Ab = π db²/4     TRd = 0,75 Ab fu / γa2     VRd = 0,45 Ab fu / γa2"),
      ("p",f"Ab = {f(pi*p['db']**2/4,2)} mm², fu = 400 MPa e γa2 = 1,35. Um plano de corte pela rosca."),
      ("eq",f"I{rowid} = ({f(v['T'],3)}/{f(r['TRd'],3)})² + ({f(v['V'],3)}/{f(r['VRd'],3)})² = {f(v['I'],3)}"),
      ("h","Faixas nas abas externas"),
      ("eq","s = (bf + ts)/2     r± = P/2 ± S/(2s)     Mraiz = ∫u r± du"),
      ("p","P é a resultante transversal de pressão por unidade de comprimento. S é seu primeiro momento em x. As forças concentradas das hastes entram com seus sinais e braços. Cada linha recebe parcela própria."),
      ("table",["Aba","x (mm)","V (kN)","M (kN·m)","|σ| (MPa)","Índice"],[
        ("+y" if w['side']>0 else "−y",f(w['line'],1),f(w['V'],3),f(w['M'],3),f(w['sigma'],2),f(w['I'],3)) for w in r['wings']],[.10,.15,.18,.22,.19,.16]),
      ("eq",f"|σ| = 6 |M| / (ts H²) = 6 × {f(abs(wing['M']),3)} × 10⁶ / ({f(p['ts'],1)} × {f(p['h'],1)}²) = {f(wing['sigma'],2)} MPa"),
      ("p",f"Limite fy/γa1 = {f(p['fy'],0)}/1,10 = {f(p['fy']/1.1,2)} MPa. Verificação nominal na raiz de cada aba externa.")]
    anch=[("title","Cone de concreto em tração"),
          ("p","Barra reta concretada com porca. Embutimento medido do topo do concreto estrutural até a face de apoio da porca inferior. Concreto normal fissurado e resistência do cone sem contribuição de armadura."),
          ("eq","ϕNcbg = 0,70 Nb (ANc/ANco) ψec ψed     ANco = 9h²"),
          ("eq","ψec = 1/[(1 + ex/1,5h)(1 + ey/1,5h)]     ψed = mín(1; 0,70 + 0,30 ca,mín / 1,5h)"),
          ("p","Agrupam-se hastes tracionadas com espaçamento inferior a 3hef. ANc é a união das projeções recortada pelas bordas. Com três ou mais bordas próximas, h é a profundidade reduzida do §17.6.2.1.2. Conferem-se também as hastes isoladas."),
          ("p","Para Nb em lbf, usar h em pol. e f′c em psi. Expressão básica 24√f′c h¹·⁵. Para a ancoragem com cabeça/porca entre 11 e 25 pol., considera-se também 16√f′c h^(5/3). Converte-se a resistência para kN antes da comparação.")]
    if cone:
        anch.append(("table",["Hastes","h (mm)","ANc (mm²)","ψec / ψed","T (kN)","ϕN (kN)","Índice"],[
         (", ".join(map(str,g['ids'])),f(g['h'],1),f(g['A'],0),f(g['psiEcc'],3)+" / "+f(g['psiEdge'],3),
          f(g['load'],2),f(g['rd'],2),f(g['index'],3)) for g in r['cone']['groups']],[.17,.12,.17,.19,.12,.13,.10]))
        hr=cone['h']/25.4;fcpsi=c['fc']/.006894757293168
        nb=24*sqrt(fcpsi)*hr**1.5
        if 11<=hr<=25:nb=max(nb,16*sqrt(fcpsi)*hr**(5/3))
        anch.extend([("eq",f"Nb = {f(nb*.0044482216152605,3)} kN     ANco = {f(cone['A0'],1)} mm²"),
                     ("eq",f"ϕN = 0,70 × {f(nb*.0044482216152605,3)} × {f(cone['A']/cone['A0'],4)} × {f(cone['psiEcc'],3)} × {f(cone['psiEdge'],3)} = {f(cone['rd'],3)} kN"),
                     ("p",f"Tração do grupo crítico = {f(cone['load'],3)} kN. As {len(xs)} hastes tracionadas da combinação foram consideradas na formação dos grupos.")])
    else:anch.append(("p","Todas as hastes estão sem tração. Solicitação do cone igual a zero."))
    if r['local']:
        i,sec=max(enumerate(r['local']['sections']),key=lambda t:t[1]['index'])
        anch.extend([("h","Verificação suplementar da raiz da rosca"),
          ("eq","Ar = π dr²/4     Wr = π dr³/32     M = V lv     σeq = √[(T/Ar + |M|/Wr)² + 3(4V/3Ar)²]"),
          ("p",f"dr = {f(p['core'],2)} mm, lv = {f(p['arm'],2)} mm. Haste {i+1}: M = {f(sec['moment'],3)} kN·m, σeq = {f(sec['stress'],2)} MPa, índice = {f(sec['index'],3)}.")])
    else:anch.append(("p","Flexão da haste na raiz da rosca não avaliada nesta combinação. Exige diâmetro mínimo da raiz e braço até a restrição lateral."))
    anch.extend([("h","Referências e domínio"),
                 ("p","ABNT NBR 8800:2024, Er1:2025, §§6.3, 6.6.5 e 6.7, Tabela 18. AISC Design Guide 1, 3ª ed., §§4.3.2–4.3.3. ACI 318-19(22), §§17.5 e 17.6.2. SCI P122, exemplo 5, referência uniaxial para chapas laterais."),
                 ("p",SCOPE)])
    return [first,summary,support,steel,anch,*detail_pages(s),issues]

def detail_pages(s):
    c,p,r,e=s["c"],s["p"],s["r"],s["extra"]
    fit=e["fit"]
    steel=STEELS[c["plate_grade"]]
    plate=[
        ("title","Placa, interferências e alavanca"),
        ("p",f"{c['plate_grade']} · fy / fu = {f(steel.fy,0)} / {f(steel.fu,0)} MPa. Graute de {f(c['grout_fc'])} MPa. Referência de 2 fck = {f(2*c['fc'])} MPa, admitindo f′c = fck. Limite de contato no graute por analogia com o concreto, 0,85 fgraute / 1,40."),
        ("p",f"Arruela quadrada solta com lados paralelos à placa. Deslocamento igual à folga radial da placa mais 0,75 mm do furo da arruela. Sobra de cobertura do furo {f(fit['cover'],3)} mm. Folgas à borda, ao conjunto soldado e entre arruelas de {f(fit['edge'],3)}, {f(fit['joint'],3)} e {f(fit['pitch'],3)} mm. Valores negativos indicam interferência potencial."),
        ("h","Pressão máxima por painel"),
        ("p","Faixas independentes de largura unitária. Consideram-se apoios simples entre faces internas das mesas e entre eixos das laterais, e engaste nos balanços. A pressão máxima de cada retângulo é estendida a todo o painel, sem descontar furos."),
        ("eq",f"m = q a² / k     mRd = fy tp² / (6 γa1) = {f(e['mrd'])} N·mm/mm     tmin = √(6 m γa1 / fy)"),
        ("table",["Faixa","a (mm)","q (MPa)","k","m (N·mm/mm)","tmin (mm)"],
            [(v["name"],f(v["span"]),f(v["q"],3),str(v["k"]),f(v["m"]),f(v["tp"])) for v in e["panels"]],[.26,.14,.13,.07,.24,.16]),
        ("h","Tração e possível contato na extremidade"),
        ("p","Por analogia com a Figura 15 e o §6.3.5.3, m vai do eixo da lateral ou da face da mesa à haste e n da haste à borda. A largura p soma as parcelas dos dois lados, limitadas pela extremidade da linha de apoio, metade do passo e 1,75m. A espessura rígida é uma referência adicional."),
        ("eq","tríg = √[4 (m − db/2) T γa1 /(p fu)]     I = (p − df) tp³ / 12     u = Leq I / At"),
        ("eq","κ = 1,5 (2u − m²n) / (n³ + 3mn² + 3u)     Q = T máx(0, −κ)     B = T + Q"),
        ("eq","mraiz = máx(T m, |T m − Q n|)/p     mfuro = Q n/(p − df)"),
        ("p","Adaptação elástica de Wald et al., equações (6) e (7), com largura líquida e braço físico n. A reação Q no bordo eleva a tração B da haste na verificação complementar. O contato global conserva T. Confirmar compatibilidade e combinação das faixas ortogonais.")]
    if e["lever"]:
        plate.append(("table",["Haste","m / n","p (mm)","κ","Q (kN)","B (kN)","tríg (mm)","m máx.¹"],
            [(i["id"]+" "+i["axis"],f(i["m"],1)+" / "+f(i["n"],1),f(i["b"],1),f(i["kappa"],3),f(i["Q"]/1e3),f(i["B"]/1e3),f(i["rigid"]),f(max(i["root"],i["bore"]),1)) for i in e["lever"]],[.10,.16,.11,.10,.11,.11,.13,.18]))
        plate.append(("p","¹ Maior dos momentos de raiz e furo em N·mm/mm. Hastes sem faixa compatível mantêm T e exigem avaliação própria."))
    g=e["group"]
    w=e["column"]
    lateral=[
        ("title","Laterais contínuas e seção do pilar"),
        ("p","As duas chapas recebem toda a ação vertical por meio das parcelas r±. Cada uma é tratada como viga contínua com apoios pontuais nos eixos das duas mesas. Sejam P a carga total da linha e S o primeiro momento em y, ambos com sinal."),
        ("eq","R± = P/2 ± S/(d − tf)     V(y) = Σ Fdireita     M(y) = Σ Fdireita (yi − y)"),
        ("p",f"Distância entre apoios de {f(p['d']-p['tf'])} mm. Corte na malha de 48 intervalos por trecho, apoios, quebras de inclinação, centros e bordas dos furos. Incluem-se os dois lados dos saltos. O comprimento reto do chanfro é {f(c['flat'])} mm. A busca discreta pode não capturar o extremo entre cortes."),
        ("table",["x (mm)","R− (kN)","R+ (kN)"],[(f(j["line"]),f(j["Rminus"]/1000),f(j["Rplus"]/1000)) for j in r["strips"]],[.3,.35,.35]),
        ("eq","σ = 6 |M|/(ts H²)     τmáx = 1,5 |V|/(ts H)     τlim = fy/(√3 γa1)"),
        ("p","Triagem da flambagem lateral com torção (FLT) por analogia com barra retangular do AISC 360-22, F11. Usa-se Cb = 1 e H máximo para a esbeltez. A seção resistente varia ao longo do chanfro. Confirmar os travamentos e a instabilidade local."),
        ("eq","λ = Lb Hmáx fy / (ts² E)     σFLT = 0,90 fy mín(1,5, g)"),
        ("p","Para λ até 0,08, g = 1,5. Até 1,90, g = 1,52 − 0,274 λ. Acima disso, g = 1,90/λ. Lb é o vão entre eixos das mesas ou a projeção livre."),
        ("table",["Máximo","x / y (mm)","H (mm)","M (kN·m)","V (kN)","σ / τ (MPa)","λ"],
         [(label,f(a["line"],1)+" / "+f(a["y"],1),f(a["height"]),f(a["M"]/1e6,3),f(a["V"]/1e3),f(a["sigma"],1)+" / "+f(a["tau"],1),f(a["lam"],3)) for label,a in zip(("Flexão","Corte","FLT"),e["cuts"])],[.14,.2,.12,.13,.12,.19,.1]),
        ("p","Flambagem local elástica em compressão uniforme por analogia com chapa longa de uma borda apoiada e uma livre. EN 1993-1-5, Tabela 4.2. É uma tensão crítica de referência, sem redução por imperfeições."),
        ("eq",f"σcr = 0,43 π² E (ts / Hmáx)² / [12 (1 − 0,30²)] = {f(e['local_cr'])} MPa"),
        ("h","Seção do W na face superior da placa"),
        ("p",f"{c['profile_grade']} · fy = {f(STEELS[c['profile_grade']].fy)} MPa. Seção retangularizada sem concordâncias. A = {f(w['area'])} mm². Ix / Iy = {f(w['ix'],0)} / {f(w['iy'],0)} mm⁴. Valores absolutos de N e momentos transportados, com Mz representado por um binário nas mesas."),
        ("eq",f"σ = N/A + Mx d/(2Ix) + My bf/(2Iy) = {f(w['normal'])} MPa"),
        ("eq","τ = 1,5 √{[(Vx/2 + Mz/(d − tf))/(bf tf)]² + [Vy/((d − 2tf) tw)]²}"),
        ("eq",f"τ = {f(w['shear'])} MPa     σeq = √(σ² + 3τ²) = {f(sqrt(w['normal']**2+3*w['shear']**2))} MPa"),
        ("p","Verificação elástica local do pé do pilar. Não abrange a estabilidade do pilar nem a distorção da seção.")]
    weld=[
        ("title","Soldas e metal-base"),
        ("p","Filetes E70, fw = 485 MPa. NBR 8800, §6.2 e Tabelas 9 e 11. Limites de perna em função da menor espessura e da espessura na borda sem reforço. A perna útil é limitada a L/4. Conferir retorno, terminação, acesso e soldagem das duas faces."),
        ("eq","a = perna / √2     τRd = 0,60 fw / 1,35 = 215,56 MPa"),
        ("table",["Junta","L (mm)","Mín. / máx.","Informada","Usada"],[(a["name"],f(a["length"]),f(a["lo"])+" / "+f(a["hi"]),f(a["nom"]),f(a["used"])) for a in e["legs"]],[.28,.15,.21,.18,.18]),
        ("h","Caminho direto do W"),
        ("p","Aplica-se a ação completa ao grupo elástico de duas linhas externas nas mesas e duas na alma, sem somar resistência das laterais. Descontam-se as duas pernas de canto do comprimento de cada mesa. O esforço na face inferior é transportado ao centro do grupo."),
        ("eq","F = (Vx, Vy, −N)     M = (−Mx*, My*, Mz) + (0, 0, −tp) × F"),
        ("eq","J = ∫ (r² I − r ⊗ r) dA     t = F/A + (J⁻¹ M) × r"),
        ("p",f"Área de garganta total de {f(g['area_mm2'])} mm². Momentos no grupo em kN·m de "+ " / ".join(f(j/1e6,3) for j in g["moment_about_centroid_Nmm"])+f". Máxima resultante de {f(g['max_stress_MPa'])} MPa no segmento {g['critical_point']['segment']} (M mesa, A alma)."),
        ("h","Caminho pelas chapas laterais"),
        ("p","Cada reação R atua com excentricidade ts/2 em relação à ponta da mesa. Dois filetes verticais de comprimento útil l resistem ao esforço. Este modelo de apoio permite rotação no plano da lateral. Se houver restrição, calcular os momentos transferidos e a flexão local correspondente."),
        ("eq","qz = R/l     qx = 6 R (ts/2)/l²     τsolda = √(qx² + qz²)/(2a)     σmesa = √(qx² + 3qz²)/tf"),
        ("table",["x (mm)","Mesa","R (kN)","qx / qz (N/mm)","τsolda (MPa)","σmesa (MPa)"],[(f(i["line"]),"+y" if i["sign"]>0 else "−y",f(i["V"]/1e3),f(i["qx"])+" / "+f(i["qz"]),f(i["stress"]),f(i["flange"])) for i in e["ends"]],[.12,.10,.13,.25,.2,.2]),
        ("p","Um filete externo contínuo ao pé de cada lateral. Soma-se a envoltória da pressão à intensidade das hastes de uma mesma ordenada, espalhadas na largura de faixa p, ou em df se indisponível. É uma estimativa superior, sem alívio por sinais opostos."),
        ("eq","b = B/2     be = b + (b − s)²/(2s)     qT = máx Σ [Bhaste |1 ± x/s|/(2p)]"),
        ("eq",f"q = be qmáx + qT = {f(e['qb'])} + {f(e['qt'])} = {f(e['qb']+e['qt'])} N/mm"),
        ("p","Metal-base por unidade de comprimento. Divide-se a resultante de linha pela menor espessura, com meia alma por filete, e compara-se com o menor entre 0,60 fy/1,10 e 0,60 fu/1,35 de ambos os metais. Confirmar a distribuição efetiva entre os caminhos.")]
    critical=e["critical"]
    ids={"bearing":"Contato no furo","nsteel":"Aço em tração","vsteel":"Aço em corte","pull":"Arrancamento","side":"Ruptura lateral","edge":"Borda ao corte","cone":"Cone básico","pry":"Pryout"}
    anchor=[
        ("title","Ancoragem complementar"),
        ("p","Ações em N e resistências em MPa no cálculo. ACI 318-19(22), §§17.6 a 17.8. Concreto normal fissurado, solicitação estática, sem crédito de armadura. Aço da haste sem comprovação de ductilidade. Mantêm-se separados os critérios ACI e NBR."),
        ("eq","ϕNsa = 0,65 At fu     ϕVsa = 0,60 × 0,60 At fu × 0,80     fu = 400 MPa"),
        ("p",f"Porca pesada ASTM A563 A, UNC, geometria ASME B18.2.2. Área líquida de apoio estimada em {f(e['nut']['area'])} mm². Verificar engate da rosca, porca, arruela e geometria real. Para hef > 2,5 ca1, avaliar também ruptura lateral."),
        ("eq","ϕNp = 0,70 × 8 Abrg f′c     ϕVcp = kcp ϕNcb     kcp = 1 se hef < 63,5 mm e 2 nos demais casos"),
        ("p","Investigam-se subgrupos com projeções conectadas, incluindo hastes isoladas, com a expressão básica do cone sem acréscimo por profundidade. Para pryout usa-se a soma dos módulos dos cortantes. Para a borda verificam-se haste, linha e acúmulo dos cortes na linha. As componentes normais e paralelas são alternativas em cada face."),
        ("eq","ϕVcb = 0,70 Vb (AVc / AVco) ψec ψed ψh kpar     kpar = 2 no corte paralelo e 1 no normal"),
        ("p","Contato no furo por analogia com o §6.3.3.3(a). O ligamento livre lf segue a reação da haste na placa até a borda ou outro furo. O furo alargado com arruela solta exige justificar o caminho do corte."),
        ("eq","FRd = mín(1,2 lf, 2,4 db) tp fu / 1,35")]
    if critical:
        anchor.append(("table",["Modo crítico","Hastes ou extremos","Sd (kN)","Rd (kN)","Índice"],[(ids[k],", ".join(a["ids"]),f(a["demand"]/1000),f(a["resistance"]/1000),f(a["ratio"],3)) for k,a in critical.items()],[.25,.3,.15,.15,.15]))
    if "edge" in critical:
        j=critical["edge"]
        anchor.append(("p",f"Borda {j['face']} · {j['component']} · {j['case']}. ca1 = {f(j['ca1_calc'])} mm. Vb = {f(j['vb']/1e3)} kN. AVc/AVco = {f(j['area']/j['area0'],4)}. ψec / ψed / ψh = {f(j['psi_ec'],3)} / {f(j['psi_ed'],3)} / {f(j['psi_h'],3)}."))
    if "bearing" in critical:
        j=critical["bearing"]
        anchor.append(("p",f"Ligamento crítico de {f(j['lf'])} mm até {j['stop']}."))
    env=e["env"]
    anchor.extend([("eq",f"βN = {f(env['beta_N'],3)}     βV = {f(env['beta_V'],3)}     I = {f(env['ratio'],3)}"),
        ("p","Envoltória dos maiores índices ACI da combinação. Se ambos excederem 0,20, inclui-se também (βN + βV)/1,20. O resultado continua parcial até verificar o conjunto e os mecanismos pendentes."),
        ("p","Referências adicionais · Wald et al., Base Plate in Bending and Anchor Bolts in Tension, eqs. (6) e (7). Hong Kong Buildings Department, Code of Practice for the Structural Use of Steel 2011, §9.4.1(b). AISC 360-22, F11.")])
    return [plate,lateral,weld,anchor]


def word(s, short, picture, *, content=None, title="Placa de base W", image_width=None):
    from docx import Document
    from docx.shared import Mm, Pt, RGBColor
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    doc=Document();sec=doc.sections[0]
    sec.page_width,sec.page_height=Mm(210),Mm(297)
    sec.left_margin=sec.right_margin=Mm(16);sec.top_margin=sec.bottom_margin=Mm(14)
    style=doc.styles["Normal"];style.font.name="Times New Roman";style.font.size=Pt(11)
    style.paragraph_format.space_after=Pt(3);style.paragraph_format.line_spacing=1.03
    doc.core_properties.author="LRO Soluções de Engenharia LTDA."
    doc.core_properties.title=title+" · "+("MC simplificada" if short else "MC completa")
    foot=sec.footer.paragraphs[0];foot.add_run("Desenvolvido por LRO Soluções de Engenharia LTDA.").font.size=Pt(9)
    for page_no,elements in enumerate(content if content is not None else pages(s,short)):
        if page_no:doc.add_page_break()
        for kind,*items in elements:
            if kind=="table":
                headers,rows,widths=items;t=doc.add_table(rows=0,cols=len(headers));t.style="Table Grid";t.autofit=False
                for col,width in zip(t.columns,widths):col.width=Mm(178*width)
                for j,values in enumerate([headers,*rows]):
                    row=t.add_row();pr=row._tr.get_or_add_trPr();pr.append(OxmlElement("w:cantSplit"))
                    if j==0:pr.append(OxmlElement("w:tblHeader"))
                    for cell,value,width in zip(row.cells,values,widths):
                        cell.width=Mm(178*width);par=cell.paragraphs[0];par.paragraph_format.space_after=Pt(1)
                        run=par.add_run(str(value));run.font.size=Pt(10);run.bold=j==0;run.font.name="Times New Roman"
            elif kind=="image":
                par=doc.add_paragraph();par.alignment=1;par.add_run().add_picture(BytesIO(items[0] if items else picture),width=Mm(image_width or 172))
            elif kind=="eq":
                par=doc.add_paragraph();m=OxmlElement("m:oMath");run=OxmlElement("m:r");t=OxmlElement("m:t");t.text=items[0]
                run.append(t);m.append(run);par._p.append(m)
            else:
                par=doc.add_paragraph();run=par.add_run(items[0])
                if kind in ("title","h"):
                    run.bold=True;run.font.size=Pt(16 if kind=="title" else 12);run.font.color.rgb=RGBColor.from_string("183F4D")
    out=BytesIO();doc.save(out);return out.getvalue()

def pdf(s,short,picture, *, content=None, title="Placa de base W", image_width=None):
    from matplotlib.font_manager import FontProperties, findfont
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import Image,PageBreak,Paragraph,SimpleDocTemplate,Spacer,Table,TableStyle
    for name,weight in [("LROText","normal"),("LROBold","bold")]:
        if name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(name,findfont(FontProperties(family="DejaVu Sans",weight=weight))))
    def par(t,size=9,bold=False):
        return Paragraph(escape(str(t)),ParagraphStyle("LRO",fontName="LROBold" if bold else "LROText",fontSize=size,leading=size*1.23,textColor=colors.HexColor("#1b323b")))
    out=BytesIO();doc=SimpleDocTemplate(out,pagesize=A4,leftMargin=14*mm,rightMargin=14*mm,topMargin=12*mm,bottomMargin=15*mm,title=title+" · memória de cálculo",author="LRO Soluções de Engenharia LTDA.")
    story=[]
    for idx,page in enumerate(content if content is not None else pages(s,short)):
        if idx:story.append(PageBreak())
        for kind,*items in page:
            if kind=="image":
                plot=Image(BytesIO(items[0] if items else picture))
                plot.drawWidth=(image_width or 170)*mm
                plot.drawHeight=plot.drawWidth*plot.imageHeight/plot.imageWidth
                story.append(plot)
            elif kind=="table":
                headers,rows,ws=items
                table=Table([[par(value,8,i==0) for value in row] for i,row in enumerate([headers,*rows])],colWidths=[w*176*mm for w in ws],repeatRows=1)
                table.setStyle(TableStyle([("GRID",(0,0),(-1,-1),.35,colors.HexColor("#9cacb1")),("BACKGROUND",(0,0),(-1,0),colors.HexColor("#e6eff0")),("VALIGN",(0,0),(-1,-1),"MIDDLE"),("TOPPADDING",(0,0),(-1,-1),3),("BOTTOMPADDING",(0,0),(-1,-1),3)]))
                story.append(table)
            else:story.append(par(items[0],{"title":15,"h":11,"eq":9,"p":9}[kind],kind in ("title","h")))
            story.append(Spacer(1,4))
    def footer(canvas,document):
        canvas.setFont("LROText",8);canvas.drawString(16*mm,8*mm,"Desenvolvido por LRO Soluções de Engenharia LTDA.")
        canvas.drawRightString(193*mm,8*mm,str(document.page))
    doc.build(story,onFirstPage=footer,onLaterPages=footer);return out.getvalue()

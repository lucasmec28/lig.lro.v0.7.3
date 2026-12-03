"""Um conteúdo para o Word editável e o PDF, vinculado ao mesmo estado do cálculo."""
from io import BytesIO
from math import sqrt, pi
from xml.sax.saxutils import escape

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
    results=[(name,f(sd,3),f(rd,3) if rd is not None else "—",unit,f(ix,3) if ix is not None else "Sem tração") for name,sd,rd,unit,ix in checks(s)]
    first=[("title","Memória de cálculo "+("simplificada" if short else "completa")),
           ("p",c["project"]+" · Placa de base W com duas chapas laterais"),
           ("table",["Entrada","Valor de projeto"],inputs,[.28,.72]),
           ("image",),("table",["Verificação","Sd","Rd","Un.","Índice"],results,[.49,.14,.14,.10,.13]),
           ("p",f"Maior índice parcial {f(maximum,3)}. "+SCOPE)]
    if short:return [first]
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
    return [first,support,steel,anch]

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
                par=doc.add_paragraph();par.alignment=1;par.add_run().add_picture(BytesIO(picture),width=Mm(image_width or 172))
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
                plot=Image(BytesIO(picture))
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

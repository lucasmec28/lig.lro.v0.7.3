"""Memória editável do estudo local MEF 3D W250. Sem nova solução do modelo."""
from io import BytesIO
import re

from docx import Document
from docx.enum.text import WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor

from .base_medidas import a11, linhas, notas
from w250.modelo.premissas import premissas


def _f(x, n=3):
    if round(x, n) == 0:
        x = 0
    return f"{x:,.{n}f}".translate(str.maketrans(",.-", ".,−"))


def _med(x):
    return _f(x, 3).rstrip("0").rstrip(",")


def _dim(r):
    return (410, 550) if r["tipo"] == "D44" else (340, 470)


def _planta(obj, painel):
    """Duas vistas, cada uma com escala própria. Projeções do grupo principal."""
    from PIL import Image, ImageDraw, ImageFont
    from matplotlib.font_manager import FontProperties, findfont
    img = Image.new("RGB", (1800, 660), "white")
    dr = ImageDraw.Draw(img)
    path = findfont(FontProperties(family="DejaVu Sans"))
    font, small = (ImageFont.truetype(path, size) for size in (36, 30))
    dark, blue, light = "#193d4b", "#277577", "#bacdd0"
    r, p = obj["resumo"], painel
    X, Y = _dim(r)
    for plate in (True, False):
        cx = 445 if plate else 1330
        w, h = (X, Y) if plate else (p["bx"], p["by"])
        dx, dy = (0, 0) if plate else (p["ex"], p["ey"])
        sc = min(640 / w, 476 / h)

        def xy(x, y):
            return (cx + x*sc, 260 - y*sc)

        def rect(x, y, width, height, color, line=None):
            dr.rectangle([xy(x-width/2, y+height/2), xy(x+width/2, y-height/2)],
                         fill=color, outline=line, width=4)

        if not plate:
            rect(0, 0, w, h, "#f1f3f4", dark)
            if p["grupo"]:
                for fill, line in [("#b2dcdc", None), (None, blue)]:
                    for a, b, c, d in p["grupo"]["projecoes_mm"]:
                        rect((a+b)/2, (c+d)/2, b-a, d-c, fill, line)
            rect(0, 0, w, h, None, dark)
        rect(dx, dy, X, Y, "#ecf2f4" if plate else None, dark)
        if plate:
            rect(0, 0, 7.6, 240, dark)
            for sign in (-1, 1):
                rect(0, sign * 126.5, 148, 13, dark)
        for haste in obj["hastes"]:
            x, y = haste["x_mm"] + dx, haste["y_mm"] + dy
            if plate:
                rect(x, y, r["arruela"], r["arruela"], "white", light)
            rad = max(4, r["furo"] * sc / 2)
            ax, ay = xy(x, y)
            dr.ellipse([ax-rad, ay-rad, ax+rad, ay+rad], fill=blue if plate else dark)
            if plate:
                dr.text((ax, ay), str(haste["haste"]), "white", font=small, anchor="mm")
        title = "Placa e chumbadores" if plate else "Fuste em planta"
        dr.text((cx, 557), title, dark, font=font, anchor="mm")
        dr.text((cx, 610), f"{_med(w)} × {_med(h)} mm", dark, font=small, anchor="mm")
    dr.text((821, 261), "+X →", dark, font=font, anchor="mm")
    dr.text((819, 173), "↑ +Y", dark, font=font, anchor="mm")
    out = BytesIO()
    img.save(out, "PNG")
    out.seek(0)
    return out


def _doc(curta, codigo):
    d = Document()
    sec = d.sections[0]
    sec.page_width, sec.page_height = Mm(210), Mm(297)
    sec.left_margin = sec.right_margin = Mm(19)
    sec.top_margin = sec.bottom_margin = Mm(20)
    sec.header_distance = sec.footer_distance = Mm(10)
    d.core_properties.title = "Placa de base W 250 × 44,8"
    d.core_properties.author = "LRO Soluções de Engenharia LTDA."
    for key, pt in (("Normal", 12), ("Heading 1", 19), ("Heading 2", 14)):
        s = d.styles[key]
        s.font.name, s.font.size = "Times New Roman", Pt(pt)
        for tag in ("asciiTheme", "hAnsiTheme"):
            s.element.rPr.rFonts.attrib.pop(qn("w:"+tag), None)
        s.font.color.rgb = RGBColor.from_string("183F4D" if key != "Normal" else "152630")
        pf = s.paragraph_format
        pf.space_before, pf.space_after, pf.line_spacing = Pt(8 if pt == 14 else 0), Pt(5), 1.08
    hd, ft = sec.header.paragraphs[0], sec.footer.paragraphs[0]
    for para in (hd, ft):
        para.paragraph_format.tab_stops.add_tab_stop(Mm(172), WD_TAB_ALIGNMENT.RIGHT)
        para.style = d.styles["Normal"]
    version = "resumida" if curta else "completa"
    hd.add_run(f"LRO   /   Memória de cálculo {version}\tMEF 3D   /   {codigo}")
    ft.add_run("LRO Soluções de Engenharia LTDA.\tEstudo local   /   Página ")
    for para in (hd, ft):
        para.runs[0].font.size = Pt(10)
        para.runs[0].font.color.rgb = RGBColor.from_string("3D626B")
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    ft._p.append(field)
    return d


def _table(doc, labels, data, widths, left=(0,), compact=False):
    t = doc.add_table(rows=0, cols=len(labels))
    t.autofit = False
    widths = [Mm(172*w/sum(widths)) for w in widths]
    for col, width in zip(t.columns, widths):
        col.width = width
    borders = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        border = OxmlElement("w:"+side)
        for k, v in (("val", "single"), ("color", "ADBDC2"), ("sz", "4")):
            border.set(qn("w:"+k), v)
        borders.append(border)
    t._tbl.tblPr.append(borders)
    for i, values in enumerate([labels, *data]):
        row = t.add_row()
        props = row._tr.get_or_add_trPr()
        props.append(OxmlElement("w:cantSplit"))
        if i == 0:
            props.append(OxmlElement("w:tblHeader"))
        for j, (cell, x, width) in enumerate(zip(row.cells, values, widths)):
            cell.width, cell.vertical_alignment = width, 1
            if i == 0 or i % 2 == 0:
                shade = OxmlElement("w:shd")
                shade.set(qn("w:fill"), "D9E8EB" if i == 0 else "F3F7F8")
                cell._tc.get_or_add_tcPr().append(shade)
            p = cell.paragraphs[0]
            pf = p.paragraph_format
            pf.space_after = pf.space_before = Pt(1.5 if compact else 3)
            pf.line_spacing = 1
            p.alignment = 0 if j in left else 2
            run = p.add_run(str(x))
            run.font.size, run.bold = Pt(10), i == 0


def _eq(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    m, run, v = (OxmlElement("m:"+tag) for tag in ("oMath", "r", "t"))
    v.text = text
    run.append(v)
    m.append(run)
    p._p.append(m)


def _page(doc, title):
    doc.add_heading(title, 1).paragraph_format.page_break_before = True


def _entrada(doc, obj, anc, projeto, alternativa, prem):
    r, p = obj["resumo"], anc["painel"]
    g = p["grupo"]
    doc.add_heading("Placa de base engastada sem enrijecedores", 1)
    if projeto:
        doc.add_paragraph(str(projeto))
    doc.add_paragraph(f"Perfil W 250 × 44,8 em A572 Gr. 50 sobre placa A36 de {_med(r['t'])} mm, "
                      f"com quatro chumbadores ASTM F1554 Gr. 55 de Ø {_med(r['diametro'])} mm. "
                      f"Análise estática por elementos finitos com a malha {r['malha']}.")
    doc.add_heading("Ações de cálculo no plano médio da placa", 2)
    _table(doc, ("N (kN)", "Mx (kN·m)", "My (kN·m)", "Vx (kN)", "Vy (kN)"),
           [[_f(r[k]) for k in ("N", "Mx", "My", "Vx", "Vy")]], [1]*5, ())
    h = doc.add_paragraph("N positivo em compressão. X paralelo às mesas. Vetores físicos (Vx, Vy, −N) e (−Mx, −My, 0).")
    h.paragraph_format.space_before = Pt(5)
    pa = doc.add_paragraph()
    pa.alignment = 1
    shape = pa.add_run().add_picture(_planta(obj, p), width=Mm(154))
    shape._inline.docPr.set("descr", "Plantas com a numeração das hastes e a posição da placa no fuste.")
    cap = "Vistas em escalas distintas. "
    cap += ("A área verde representa a projeção do grupo tracionado no fuste." if g
            else "Sem grupo tracionado para projetar no concreto.")
    doc.add_paragraph().add_run(cap).font.size = Pt(10)
    doc.add_heading("Resultados do cenário sem crédito de armadura", 2)
    resultados = [
        ("Solda por comprimento", r["Uq"], f"Cordão {r['cordao']}"),
        ("Chapa", r["VM"], "Von Mises linearizada"),
        ("Haste", r["Uel"], "Tração, flexão e corte na rosca"),
        ("Cone do grupo principal", g["U"] if g else None, "Hastes tracionadas"),
        ("Tração na ancoragem", p["UN"], "Inclui a triagem de subconjuntos"),
        ("Corte na ancoragem", p["UV"], "Aço e modos de ruptura do concreto"),
        ("Ancoragem local", p["U"], "Envoltória com interação entre tração e corte"),
    ]
    _table(doc, ("Verificação", "Índice", "Referência"),
           [(a, "—" if b is None else _f(b), c) for a, b, c in resultados], [39, 14, 47], (0, 2))
    excesso = [a.lower() for a, b, _ in resultados if b is not None and b > 1]
    if excesso:
        itens = " e ".join(filter(None, [", ".join(excesso[:-1]), excesso[-1]]))
        texto = f"O índice supera 1,00 em {itens}."
    else:
        texto = "Os índices acima ficam dentro das referências da análise parcial."
    para = doc.add_paragraph()
    para.paragraph_format.space_before = Pt(6)
    para.add_run("Sem aprovação automática. ").bold = True
    para.add_run(texto)
    if alternativa is not None:
        doc.add_paragraph(f"Com armadura dedicada, a interação local passa a {_f(alternativa['U'])}, "
                          "sujeita à comprovação externa do detalhe.")
    doc.add_heading("Critérios de cálculo", 2)
    doc.add_paragraph(prem[8])
    if r["ct"]:
        doc.add_paragraph(prem[2])


def _recomendacoes(doc, obj, anc, prem, alternativa):
    v = a11(obj, anc)
    dominio, leitura, concreto, armadura, corte, escopo = notas(v)
    _page(doc, "Medidas adotadas e referências construtivas")
    doc.add_paragraph(dominio)
    doc.add_paragraph(leitura)
    _table(doc, ("Medida", "Adotado", "Mín.", "Máx.", "Ref. / tabela"), linhas(v),
           [33, 15, 12, 12, 28], (0, 4))
    legend = doc.add_paragraph()
    legend.paragraph_format.space_before = Pt(6)
    legend.add_run("O traço indica um valor ausente ou um limite sem indicação no quadro. "
                   "As referências da Tabela 18 orientam o detalhamento. A geometria efetiva "
                   "entra no cálculo da ancoragem.").font.size = Pt(10)
    _page(doc, "Concreto, graute e armaduras")
    doc.add_paragraph(prem[7])
    doc.add_heading("Graute expansivo e apoio", 2)
    doc.add_paragraph(concreto)
    ap = anc["apoio"]
    doc.add_paragraph(f"Pressão média na área ativa de {_f(ap['media_MPa'])} MPa frente a "
                      f"{_f(ap['limite_MPa'])} MPa de referência, sem ganho por confinamento. "
                      "A média não verifica os picos locais.")
    doc.add_heading("Armadura mínima de referência", 2)
    doc.add_paragraph(armadura)
    doc.add_heading("Arruelas e transferência do corte", 2)
    doc.add_paragraph(corte)
    doc.add_heading("Verificações a cargo do projetista", 2)
    doc.add_paragraph(escopo)
    doc.add_paragraph("Ficam ainda fora da análise a rigidez global do engaste, a resistência completa "
                      "das arruelas, a montagem, a fadiga, o sismo e o incêndio.")
    if anc["painel"]["pendencias"]:
        doc.add_heading("Pendências deste caso", 2)
        for s in anc["painel"]["pendencias"]:
            doc.add_paragraph(s)
    if alternativa is None:
        doc.add_heading("Armadura dedicada à tração", 2)
        a = anc["armadura"]
        doc.add_paragraph(f"Para transferir {_f(anc['Ttotal_kN'])} kN, a área teórica total é "
                          f"{_f(a['As_total_mm2'], 1)} mm² com fy = {_med(a['fy_MPa'])} MPa e "
                          f"φ = {_med(a['phi'])}. A armadura dedicada só pode substituir o cone de "
                          "tração após comprovar o desenvolvimento dos dois lados da superfície de "
                          "ruptura. As capacidades não se somam.")
    else:
        _alternativa(doc, alternativa)


def _alternativa(doc, alt):
    _page(doc, "Alternativa com armadura dedicada")
    doc.add_paragraph(alt["nota"])
    doc.add_paragraph(f"Ramos independentes, desenvolvidos dos dois lados da superfície de ruptura. "
                      f"Aço com fy efetivo de {_med(alt['fy_MPa'])} MPa e φ = {_med(alt['phi'])}. "
                      "Confirmar a posição, o equilíbrio, os braços e a área disponível após outras solicitações.")
    _eq(doc, "As,req = 1000 T / (φ fy)")
    _table(doc, ("Haste", "T (kN)", "As,req (mm²)", "As,ef (mm²)", "φR (kN)", "Índice"),
           [[x["haste"]] + [_f(x[k]) for k in ("T_kN", "As_req_mm2", "As_ef_mm2", "phi_R_kN", "U")]
            for x in alt["por_haste"]], [10, 16, 20, 20, 17, 17])
    doc.add_heading("Interação com armadura dedicada", 2)
    _eq(doc, f"UN = {_f(alt['UN'])}     UV = {_f(alt['UV'])}     U = {_f(alt['U'])}")
    doc.add_paragraph("Esta alternativa conserva as verificações de aço, arrancamento sob a porca, "
                      "ruptura lateral e corte. A interação original continua indicada no cenário principal.")


def _soldas(doc, obj, prem):
    r = obj["resumo"]
    _page(doc, "Soldas entre o pilar e a placa")
    doc.add_paragraph(prem[2] + " " + prem[3])
    doc.add_heading("Junta elástica com eletrodo E70", 2)
    doc.add_paragraph("Os sólidos tridimensionais têm E = 200.000 MPa e ν = 0,30. A junta relaciona "
                      "o deslocamento relativo entre as faces à tensão na garganta. A rigidez por área "
                      "depende da garganta efetiva a e do multiplicador α.")
    _eq(doc, "G = E / [2 (1 + ν)]     a = d / √2     k = α G / a")
    doc.add_paragraph("Em cada estação, a soma vetorial das forças na garganta, dividida pelo "
                      "comprimento tributário, fornece q. A resistência linear usa a perna d em mm.")
    _eq(doc, "qRd = 0,60 × 485 × a / (1,35 × 1000)")
    rows = []
    for c in obj["cordoes"]:
        rd = c["qrd_kN_mm"]
        rows.append((c["cordao"], _med(c["compr_mm"]), _med(c["perna"]),
                     _f(c["garganta"]), _f(c["Uq"]*rd), _f(rd), _f(c["Uq"]), _f(c["Utracao"])))
    _table(doc, ("Cordão", "L (mm)", "d (mm)", "a (mm)", "qSd\nkN/mm", "qRd\nkN/mm", "Uq", "Uloc"),
           rows, [16, 12, 11, 12, 14, 13, 11, 11])
    _eq(doc, f"Uq = qSd / qRd = {_f(r['qsd'])} / {_f(r['qrd'])} = {_f(r['Uq'])}")
    doc.add_paragraph(f"Maior índice linear no cordão {r['cordao']}, a {_med(r['s_pico'])} mm do início. "
                      "Ext e Int indicam as faces externa e interna da mesa. S e N indicam −Y e +Y. "
                      "E e D indicam −X e +X.")
    doc.add_heading("Picos locais e controle numérico", 2)
    doc.add_paragraph(f"Em {r['n_est']} estações, {r['n_acima']} de {r['n_pts']} pontos ultrapassam "
                      "a tensão de referência. Uloc é a razão entre a maior tensão pontual e essa "
                      "referência. O controle de resistência usa Uq, sem impor um limite de deformação.")
    doc.add_paragraph(f"Maior deslocamento relativo de {_f(r['max_salto'], 5)} mm. "
                      f"Após {r['iteracoes']} iterações, os erros de equilíbrio foram "
                      f"{_f(r['errF'], 6)} N e {_f(r['errM'], 6)} N·mm. A rigidez e o pico junto às "
                      "extremidades ainda exigem validação independente.")


def _aco(doc, obj, anc, prem):
    r, h, plac = obj["resumo"], obj["hastes"], obj["placa"]
    _page(doc, "Chapa, metal-base e chumbadores")
    doc.add_heading("Referências elásticas de resistência", 2)
    doc.add_paragraph("A integração na espessura separa membrana e flexão. A combinação nas faces "
                      "fornece a tensão equivalente no plano da placa, com fy = 250 MPa.")
    _eq(doc, "U = √(σx² + σy² − σx σy + 3 τxy²) / (250 / 1,10)")
    _table(doc, ("Controle da placa A36", "x (mm)", "y (mm)", "Índice"),
           [(lab, _f(plac[k]["x_mm"], 1), _f(plac[k]["y_mm"], 1), _f(plac[k]["indice"]))
            for k, lab in (("VM", "Von Mises nas faces"), ("VM_mem", "Von Mises de membrana"),
                           ("V", "Cisalhamento transversal médio"))], [49, 17, 17, 17])
    p = doc.add_paragraph("Os cortes junto às soldas fornecem os índices parciais do metal-base.")
    p.paragraph_format.space_before = Pt(5)
    _table(doc, ("Metal-base junto às soldas", "Tração", "Compressão", "Corte", "Tensão linear"),
           [[lab] + [_f(r[key + suffix]) for suffix in ("Ut_ref", "Uc_ref", "Uv", "Usigma_ref")]
            for key, lab in (("W_partes_", "Alma e mesas do W"), ("faixa_", "Faixas da chapa"))],
           [36, 14, 18, 13, 19], compact=True)
    doc.add_heading("Esforços por haste na raiz da rosca", 2)
    doc.add_paragraph(prem[4])
    _table(doc, ("Haste", "x / y (mm)", "T (kN)", "Vx (kN)", "Vy (kN)", "V (kN)", "Uel", "Utv"),
           [[x["haste"], f"{_med(x['x_mm'])} / {_med(x['y_mm'])}"] +
            [_f(x[k]) for k in ("T_kN", "Vx_kN", "Vy_kN", "V_kN", "Uel", "interacao")]
            for x in h], [10, 18, 13, 13, 13, 11, 11, 11])
    _eq(doc, "σ = T / Ar + V e / Wr     τ = 4 V / (3 Ar)     Uel = √(σ² + 3 τ²) / (379 / 1,10)")
    doc.add_paragraph(f"Em N e mm, Ar = {_f(h[0]['raiz_mm2'], 2)} mm², Wr = {_f(h[0]['W_mm3'], 2)} mm³ "
                      f"e braço e = {_med(r['braco'])} mm. A combinação de máximos em pontos distintos "
                      "dá um limite superior elástico.")
    _eq(doc, "Utv = (T / Ft,Rd)² + (V / Fv,Rd)²")
    doc.add_paragraph(f"Com área bruta de {_f(h[0]['Ab_mm2'], 2)} mm², fu = 517 MPa e γ = 1,35, "
                      f"Ft,Rd = {_f(h[0]['FtRd_kN'])} kN e Fv,Rd = {_f(h[0]['FvRd_kN'])} kN. "
                      f"Maior índice de contato na parede do furo de {_f(max(x['Ufuro'] for x in h))}.")
    doc.add_heading("Apoio da placa", 2)
    doc.add_paragraph(prem[5])
    a = anc["apoio"]
    doc.add_paragraph(f"Reação de {_f(r['C'])} kN em {_f(obj['apoio']['area_ativa_mm2'], 1)} mm². "
                      f"Pressão média de {_f(a['media_MPa'])} MPa, com referência de "
                      f"0,85 fck / 1,40 = {_f(a['limite_MPa'])} MPa.")


def _ancoragem(doc, obj, anc, prem):
    p = anc["painel"]
    n, a = anc["tracao"]["detalhes"], anc["aco_aci"]
    g, crit, b = p["grupo"], p["critico"], p["borda"]
    _page(doc, "Ancoragem local no concreto fissurado")
    doc.add_paragraph(prem[6])
    doc.add_heading("Cone de tração e efeito de grupo", 2)
    if g:
        doc.add_paragraph("A projeção de cada haste é um quadrado de lado 3h′. A união conta uma só "
                          "vez as sobreposições e o recorte elimina a parcela externa ao fuste. "
                          "Com três ou mais bordas próximas, a profundidade de cálculo pode diminuir.")
        _eq(doc, "ANco = 9 (h′)²     φNcb = 0,70 Nb (ANc / ANco) ψec,x ψec,y ψed")
        groups = [g, crit] if g["hastes"] != crit["hastes"] else [g]
        _table(doc, ("Hastes", "h′ (mm)", "ANc (mm²)", "ANco (mm²)", "T (kN)", "φNcb (kN)", "Índice"),
               [[", ".join(map(str, x["hastes"])), _f(x["hef_calc_mm"], 1), _f(x["ANc_mm2"], 0),
                 _f(x["ANco_mm2"], 0), _f(x["T_kN"]), _f(x["phi_Ncb_kN"]), _f(x["U"])] for x in groups],
               [15, 12, 16, 17, 13, 16, 11])
        par = doc.add_paragraph()
        par.paragraph_format.space_before = Pt(5)
        par.add_run(
            f"No grupo principal, a distância mínima à borda é {_med(g['ca_min_mm'])} mm. "
            f"A união preserva {_f(100*g['red_sobreposicao'], 1)}% da soma isolada. O recorte preserva "
            f"{_f(100*g['red_bordas'], 1)}% da união. Nb = {_f(g['Nb_kN'])} kN, "
            f"ψec,x = {_f(g['psi_ec_x'])}, ψec,y = {_f(g['psi_ec_y'])} e ψed = {_f(g['psi_ed'])}.")
        if len(groups) > 1:
            doc.add_paragraph("A segunda linha mostra o subconjunto crítico da triagem adicional, "
                              "que entra na envoltória conservadora.")
    else:
        doc.add_paragraph("Sem tração positiva nas hastes. O modelo não mobiliza um cone de tração.")
    doc.add_heading("Modos de ruptura e interação", 2)
    doc.add_paragraph(f"Pelo ACI, o aço resiste a {_f(a['phi_Nsa_kN'])} kN em tração e "
                      f"{_f(a['phi_Vsa_kN'])} kN em corte. A resistência individual ao arrancamento "
                      f"sob a porca é {_f(n['phi_Np_kN'])} kN, sem crédito de armadura.")
    _eq(doc, "φNsa = 0,65 At fu     φVsa = 0,60 × 0,80 × 0,60 Ar fu     φNp = 0,70 × 8 Abr f′c")
    doc.add_paragraph(f"Forças em N e tensões em MPa. Área efetiva At = {_f(obj['resumo']['area_efetiva'], 2)} "
                      f"mm² e área de raiz Ar = {_f(obj['hastes'][0]['raiz_mm2'], 2)} mm². "
                      "Abr é a área líquida de apoio da porca.")
    m = p["modos"]
    _table(doc, ("Tração", "Índice", "Corte", "Índice"), [
        ("Aço", _f(m["aco_N"]), "Aço", _f(m["aco_V"])),
        ("Cone com subconjuntos", _f(m["cone"]), "Normal à borda", _f(m["borda_normal"])),
        ("Arrancamento sob a porca", _f(m["arrancamento"]), "Paralelo à borda", _f(m["borda_paralela"])),
        ("Ruptura lateral", _f(m["lateral"]), "Alavanca no concreto", _f(m["pryout"]))],
        [37, 13, 37, 13], (0, 2))
    if b:
        par = doc.add_paragraph(f"Borda crítica {b['face']}, hastes {', '.join(map(str,b['hastes']))}. "
                          f"Com ca1 = {_med(b['ca1_mm'])} mm e AVc / AVco = "
                          f"{_f(b['Avc_mm2']/b['Avco_mm2'])}, o corte de {_f(b['Vsd_kN'])} kN "
                          f"tem resistência de {_f(b['Vrd_kN'])} kN.")
        par.paragraph_format.space_before = Pt(5)
    _eq(doc, f"UN = {_f(p['UN'])}     UV = {_f(p['UV'])}     U = {_f(p['U'])}")
    doc.add_paragraph("A envoltória toma o maior índice por ação. Se ambos excederem 0,20, inclui "
                      "também (UN + UV) / 1,20. Cada índice deve ficar até 1,00.")


def word(obj, anc, alternativa=None, curta=False, projeto=''):
    """Gera o DOCX usando as ações, opções e resultados do cálculo exibido."""
    prem = [re.sub(r"(?<=\d)\.(?=\d+(?: (?:mm|MPa|×)|, |\)))", ",", s)
            for s in premissas(obj, anc)]
    doc = _doc(curta, obj["resumo"].get("id", "W 250"))
    _entrada(doc, obj, anc, projeto, alternativa, prem)
    _recomendacoes(doc, obj, anc, prem, alternativa)
    if not curta:
        _soldas(doc, obj, prem)
        _aco(doc, obj, anc, prem)
        _ancoragem(doc, obj, anc, prem)
    out = BytesIO()
    doc.save(out)
    return out.getvalue()

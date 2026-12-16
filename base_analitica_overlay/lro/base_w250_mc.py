"""Memória editável do estudo local MEF 3D W250. Sem nova solução do modelo."""
from io import BytesIO
import re

from docx import Document
from docx.enum.text import WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor

from .base_medidas import a11, linhas, notas
from w250.modelo.premissas import (
    CRITERIO_SOLDAS, LEGENDA_SOLDAS, indice_solda, premissas,
    quadro_soldas, redistribuicao_ativa, versao, texto_apoio,
)


def _f(x, n=3):
    if round(x, n) == 0:
        x = 0
    return f"{x:,.{n}f}".translate(str.maketrans(",.-", ".,−"))


def _med(x):
    return _f(x, 3).rstrip("0").rstrip(",")


def _dim(r):
    return (410, 550) if r["tipo"] == "D44" else (340, 470)


def _imagem(doc, img, legenda, largura=168):
    pa=doc.add_paragraph()
    pa.alignment=1
    pa.paragraph_format.space_before=Pt(4)
    pa.paragraph_format.space_after=Pt(3)
    pa.paragraph_format.keep_with_next=True
    shape=pa.add_run().add_picture(BytesIO(img), width=Mm(largura))
    shape._inline.docPr.set("descr",legenda)
    caption=doc.add_paragraph()
    caption.paragraph_format.line_spacing=1.02
    caption.paragraph_format.space_after=Pt(6)
    run=caption.add_run(legenda)
    run.font.size=Pt(10)
    run.font.color.rgb=RGBColor.from_string("385966")


def _mapas(doc,obj,anc,figs,curta):
    r=obj["resumo"]
    _page(doc, "Chapa e ancoragem no concreto")
    if figs["mef"]:
        _imagem(doc,figs["mef"],"As cores mostram os máximos de cada célula na geometria original. "
                "O índice de von Mises usa a tensão linearizada dividida por fy/1,10. A abertura mede o afastamento do apoio rígido.")
    else:
        _imagem(doc,figs["reacoes"],"Este resultado não contém o campo completo da chapa. A planta localiza o ponto de maior índice e a resultante do apoio. "
                "Nenhum valor entre os pontos foi estimado.")
    _imagem(doc,figs["cone"],"A projeção de cálculo de cada haste tem lado 3h′. A área comum entra uma vez. A hachura identifica a parcela fora do fuste. "
            "A planta representa a área resistente projetada, sem prever a fissura real." if anc["painel"]["grupo"] else
            "Sem grupo tracionado neste carregamento. Não há projeção de cone de tração mobilizada.")
    p=anc["painel"]
    if figs["subgrupo"]:
        k=p["critico"]
        doc.add_paragraph(f"O subconjunto de hastes {', '.join(map(str,k['hastes']))} atinge índice "
                          f"{indice_solda(k['U'])} na triagem adicional. A figura mostra o grupo principal.")
    if curta:
        return
    _page(doc,"Esforços nas hastes e nos filetes")
    if figs["mef"]:
        _imagem(doc,figs["reacoes"],"A planta localiza o ponto de controle da chapa e, se houver compressão, o centro da reação. "
                "A distância entre eles não é o braço do momento aplicado.")
    else:
        doc.add_paragraph("As reações e os pontos de controle estão na página anterior. "
                          "O mapa por elemento pode ser obtido no aplicativo mediante novo processamento do MEF.")
    if figs["solda"]:
        _imagem(doc,figs["solda"],"O perfil mostra os oito filetes em planta. O gráfico acompanha o cordão de maior Uq elástico. "
                "As duas curvas descrevem forças por comprimento. O valor Usup inclui a distribuição na espessura da garganta.")
    if figs["subgrupo"]:
        _page(doc,"Cones do subconjunto crítico")
        _imagem(doc,figs["subgrupo"],"A triagem testa combinações de hastes tracionadas. As projeções correspondem apenas ao subconjunto indicado.")
        g,c=p["grupo"],p["critico"]
        _table(doc,("Conjunto","Hastes","Tração (kN)","Resistência (kN)","Índice"),
            [[k,", ".join(map(str,v["hastes"])),_f(v["T_kN"]),_f(v["phi_Ncb_kN"]),indice_solda(v["U"])]
             for k,v in [("Principal",g),("Subconjunto",c)]],[22,16,20,26,16],(0,1))
        doc.add_heading("Efeito na verificação local",2)
        doc.add_paragraph(f"Com todas as demais verificações mantidas, a envoltória passa de "
                f"{indice_solda(p['U_sem_subconjuntos_cone'])} sem o teste adicional para {indice_solda(p['U'])} "
                "com o teste. O programa conserva o maior índice para a análise local.")
        doc.add_paragraph("A triagem de subconjuntos é uma precaução do estudo. Ela não permite somar resistências de cones "
                          "que ocupam o mesmo volume de concreto. Verificar o detalhe de ancoragem e a transferência das forças.")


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


def _entrada(doc, obj, anc, projeto, alternativa, prem, figs):
    r, p = obj["resumo"], anc["painel"]
    g = p["grupo"]
    red = redistribuicao_ativa(obj)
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
    _imagem(doc,figs["geometria"],"Eixos pela vista superior. Perspectiva ilustrativa com perfil interrompido e porcas esquemáticas.",141)
    doc.add_heading("Resultados do cenário sem crédito de armadura", 2)
    soldas = [
        ("Solda • Uq elástico", r["Uq"], f"Pico por comprimento em {r['cordao']}"),
        ("Solda • Uloc elástico", r["Utr"], "Pico na garganta do filete"),
        ("Solda • Ulinha", red["Ulinha"], "Resultante por comprimento redistribuída"),
        ("Solda • Usup", red["Usup"], f"Triagem após redistribuição em {red['cordao']}"),
    ] if red else [("Solda por comprimento", r["Uq"], f"Cordão {r['cordao']}")]
    resultados = [
        ("Chapa", r["VM"], "Von Mises linearizada"),
        ("Haste", r["Uel"], "Tração, flexão e corte na rosca"),
        ("Cone do grupo principal", g["U"] if g else None, "Hastes tracionadas"),
        ("Tração na ancoragem", p["UN"], "Inclui a triagem de subconjuntos"),
        ("Corte na ancoragem", p["UV"], "Aço e modos de ruptura do concreto"),
        ("Ancoragem local", p["U"], "Envoltória com interação entre tração e corte"),
    ]
    _table(doc, ("Verificação", "Índice", "Referência"),
           [(a, indice_solda(b), c) for a, b, c in soldas] +
           [(a, "—" if b is None else indice_solda(b), c) for a, b, c in resultados],
           [37, 14, 49] if red else [39, 14, 47], (0, 2), compact=bool(red))
    avaliar = resultados if red else soldas + resultados
    excesso = [a.lower() for a, b, _ in avaliar if b is not None and b > 1]
    if excesso:
        itens = " e ".join(filter(None, [", ".join(excesso[:-1]), excesso[-1]]))
        texto = f"O índice supera 1,00 em {itens}."
    else:
        texto = "" if red else "Os índices acima ficam dentro das referências da análise parcial."
    para = doc.add_paragraph()
    para.paragraph_format.space_before = Pt(6)
    para.add_run("Sem aprovação automática. ").bold = True
    para.add_run(" ".join(filter(None, (red["mensagem"] if red else "", texto))))
    if red and p["U"]>1 and p["U_sem_subconjuntos_cone"]<=1:
        doc.add_paragraph("Só a triagem de subconjuntos do cone eleva a envoltória acima de 1. Sem esse acréscimo, U = "+indice_solda(p["U_sem_subconjuntos_cone"])+".")
    if red and anc["apoio"]["estado"] not in ("indicativo", "sem_contato"):
        doc.add_paragraph(anc["apoio"]["mensagem"])
    if red and max(r[k] for k in ("W_Usigma_local_ref","W_Utau_local_ref","faixa_Usigma_local_ref","faixa_Utau_local_ref"))>1:
        doc.add_paragraph("A referência local do metal-base supera a unidade. Conferir as faixas do perfil e da chapa.")
    if alternativa is not None:
        doc.add_paragraph(f"Com armadura dedicada, a interação local passa a {_f(alternativa['U'])}, "
                          "sujeita à comprovação externa do detalhe.")
    if red:
        doc.add_paragraph(
            "Toda a carga passa pelas soldas. As verificações do metal-base são parciais. "
            "Usup é o maior índice na garganta após redistribuição estática. Resistência dos "
            "filetes pela ABNT NBR 8800:2024 e ancoragem local pelo ACI 318-19 e DG1."
        )
    else:
        doc.add_heading("Critérios de cálculo", 2)
        doc.add_paragraph(prem[8])
    if r["ct"]:
        doc.add_paragraph(prem[2])


def _recomendacoes(doc, obj, anc, prem, alternativa, curta, figs):
    v = a11(obj, anc)
    dominio, leitura, concreto, armadura, corte, escopo = notas(v)
    if curta:
        _page(doc,"Soldas e premissas do detalhe")
        if figs["solda"]:
            _imagem(doc,figs["solda"],"Índices por comprimento no cordão com maior solicitação elástica relativa. "
                    "O campo redistribuído depende de compatibilidade e ductilidade.",160)
        r=obj["resumo"]
        painel=anc["painel"]
        doc.add_heading("Geometria e materiais",2)
        doc.add_paragraph(f"Fuste {_med(painel['bx'])} × {_med(painel['by'])} × {_med(painel['h'])} mm. "
            f"Deslocamentos X e Y de {_med(painel['ex'])} e {_med(painel['ey'])} mm. "
            f"Embutimento efetivo de {_med(r['hef'])} mm. Filetes E70 de {_med(r['d'])} mm nas mesas e 6 mm na alma.")
        doc.add_heading("Concreto e execução",2)
        a=anc["apoio"]
        doc.add_paragraph(f"Concreto fissurado com fck de {_med(painel['fck'])} MPa e f′c de {_med(painel['fc_aci'])} MPa. "
            f"Graute expansivo de {_med(anc['graute_MPa'])} MPa. Mínimo recomendado de 2 fck = {_med(2*painel['fck'])} MPa. "
            f"Média tributária de {_f(a['media_MPa'])} MPa. Conferir pressões locais.")
        for texto in [armadura, "A Tabela 18 é referência para A36. O detalhe F1554 Gr. 55 requer verificação própria. "
            "Arruelas soltas, sem atrito. A mobilização simultânea das hastes no corte depende da montagem. "
            "Conferir filetes, arruelas e cobrimentos. Fuste global, fundação e rigidez do engaste fora do escopo."]:
            doc.add_paragraph(texto)
        pendentes=[x for x in painel["pendencias"] if x!=a["mensagem"] and not x.startswith("O corte pressupõe")]
        if pendentes:
            doc.add_heading("Pendências deste caso",2)
            for aviso in pendentes:
                doc.add_paragraph(aviso)
        if alternativa is not None:
            _alternativa(doc,alternativa)
        return
    _page(doc, "Medidas adotadas e referências construtivas")
    doc.add_paragraph(dominio)
    doc.add_paragraph(leitura)
    _table(doc, ("Medida", "Adotado", "Mín.", "Máx.", "Ref. / tabela"), linhas(v),
           [33, 15, 12, 12, 28], (0, 4), compact=True)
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
    red = redistribuicao_ativa(obj)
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
                     _f(c["garganta"]), _f(c["Uq"]*rd), _f(rd), indice_solda(c["Uq"]), indice_solda(c["Utracao"])))
    _table(doc, ("Cordão", "L (mm)", "d (mm)", "a (mm)", "qSd\nkN/mm", "qRd\nkN/mm", "Uq", "Uloc"),
           rows, [16, 12, 11, 12, 14, 13, 11, 11])
    _eq(doc, f"Uq = qSd / qRd = {_f(r['qsd'])} / {_f(r['qrd'])} ≈ {_f(r['Uq'], 5)}")
    doc.add_paragraph(f"Maior índice linear no cordão {r['cordao']}, a {_med(r['s_pico'])} mm do início. "
                      "Ext e Int indicam as faces externa e interna da mesa. S e N indicam −Y e +Y. "
                      "E e D indicam −X e +X.")
    doc.add_heading("Picos locais e controle numérico", 2)
    doc.add_paragraph(f"Em {r['n_est']} estações, {r['n_acima']} de {r['n_pts']} pontos ultrapassam "
                      "a tensão de referência. Uloc é a razão entre a maior tensão pontual e essa "
                      "referência. " + ("Esta tabela apresenta os picos elásticos antes da redistribuição."
                      if red else "O controle de resistência usa Uq, sem impor um limite de deformação."))
    doc.add_paragraph(f"Maior deslocamento relativo de {_f(r['max_salto'], 5)} mm. "
                      f"Após {r['iteracoes']} iterações, os erros de equilíbrio foram "
                      f"{_f(r['errF'], 6)} N e {_f(r['errM'], 6)} N·mm. A rigidez e o pico junto às "
                      "extremidades ainda exigem validação independente.")
    if red:
        _redistribuicao(doc, obj, red)


def _redistribuicao(doc, obj, red):
    _page(doc, "Redistribuição estática das soldas")
    doc.add_paragraph(CRITERIO_SOLDAS)
    doc.add_heading("Esforços conservados em cada cordão", 2)
    doc.add_paragraph("Forças em kN e momentos em kN·mm nos eixos globais, referidos ao centro "
                      "de cada garganta. As tensões das subáreas reproduzem essas resultantes.")
    _table(doc, ("Cordão", "Fx", "Fy", "Fz", "Mx", "My", "Mz"),
           [[c["cordao"]] + [_f(c[k], 3) for k in (
               "Fx_kN", "Fy_kN", "Fz_kN", "Mx_kNmm", "My_kNmm", "Mz_kNmm")]
            for c in obj["cordoes"]], [13, 12, 12, 12, 17, 17, 17], compact=True)
    doc.add_heading("Resistência e distribuição de tensões", 2)
    _eq(doc, "τRd = 0,60 × 485 / 1,35 = 215,556 MPa     Usup = máx ‖tᵢ‖ / τRd")
    doc.add_paragraph("Cada subárea i transmite a tensão vetorial tᵢ. " + LEGENDA_SOLDAS)
    titulos, linhas = quadro_soldas(red)
    _table(doc, titulos, linhas, [16, 14, 14, 14, 14, 14, 14], compact=True)
    doc.add_heading("Interpretação", 2)
    doc.add_paragraph(f"O maior Usup ocorre em {red['cordao']}. Os limites globais são "
                      f"Uinf = {indice_solda(red['Uinf'])} e Usup = {indice_solda(red['Usup'])}. "
                      + red["mensagem"])
    doc.add_paragraph("O equilíbrio não comprova a ductilidade da solda. Não se adota limite de "
                      "deformação. Conferir também a execução das terminações.")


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
    if redistribuicao_ativa(obj):
        doc.add_paragraph(" ".join(filter(None, (texto_apoio(a), a["mensagem"]))))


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


def word(obj, anc, alternativa=None, curta=False, projeto='', figuras=None):
    """Gera o DOCX usando as ações, opções e resultados do cálculo exibido."""
    prem = [re.sub(r"(?<=\d)\.(?=\d+(?: (?:mm|MPa|×)|, |\)))", ",", s)
            for s in premissas(obj, anc)]
    codigo = obj["resumo"].get("id", "W 250")
    doc = _doc(curta, f"{versao(obj)}   /   {codigo}")
    if figuras is None:
        from w250.figuras import gerar
        figuras=gerar(obj,anc)
    _entrada(doc, obj, anc, projeto, alternativa, prem, figuras)
    _mapas(doc, obj, anc, figuras, curta)
    _recomendacoes(doc, obj, anc, prem, alternativa, curta, figuras)
    if not curta:
        _soldas(doc, obj, prem)
        _aco(doc, obj, anc, prem)
        _ancoragem(doc, obj, anc, prem)
    out = BytesIO()
    doc.save(out)
    return out.getvalue()

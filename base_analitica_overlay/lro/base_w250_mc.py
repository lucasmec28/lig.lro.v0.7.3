"""Memória editável do estudo local MEF 3D de perfis I/H, sem recalcular o modelo."""
from io import BytesIO

from docx import Document
from docx.enum.text import WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor

from .base_medidas import a11, conferencia_solda, linhas, notas
from w250.modelo.bitolas import BITOLAS
from w250.modelo.escopo31 import aviso_detalhe
from w250.modelo.geometria import geometria
from w250.modelo.soldas import incorporar
from w250.modelo.premissas import resumo_armadura, tabela_armadura, resumo_ancoragem_apoios, excessos_fora_do_nominal
from w250.modelo.premissas import (
    avisos_detalhe, criterios_pt, criterios_soldas, detalhe_soldas, indice_solda, equacao_indice,
    premissas, texto_apoio, versao, resumo_apoio, leitura_apoio, tabelas_apoio,
    hipoteses_rigidez, calculo_rigidez, texto_transicao, cenarios_transicao, NOTA_TRANSICAO,
)


def _f(x, n=3):
    if round(x, n) == 0:
        x = 0
    return f"{x:,.{n}f}".translate(str.maketrans(",.-", ".,−"))


def _med(x, n=3):
    return _f(x, n).rstrip("0").rstrip(",")


def _legenda_soldas(r):
    modo = r.get("solda", "filetes")
    if modo == "total":
        return ("O mapa mostra a interação linearizada de cada parte. UPT combina a "
                "tensão normal e o corte no mesmo ponto. Os máximos de Un e Uv podem ocorrer em pontos distintos.")
    if modo == "mista":
        return ("Os filetes da alma usam Uq por comprimento e Uloc na garganta. Nas mesas, UPT combina "
                "tensão normal e corte da seção linearizada. O gráfico detalha a parte crítica.")
    return ("A planta mostra os máximos locais. No cordão destacado, Uq compara forças por comprimento "
            "e Uloc compara tensões na garganta. As duas curvas podem atingir o pico em posições distintas.")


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
                "O índice de von Mises usa a tensão linearizada dividida por fy/1,10. A abertura mede o afastamento da placa em relação ao apoio.")
    else:
        _imagem(doc,figs["reacoes"],"Este resultado não contém o campo completo da chapa. A planta localiza o ponto de maior índice e a resultante do apoio. "
                "Nenhum valor entre os pontos foi estimado.")
    _imagem(doc,figs["cone"],"A projeção de cálculo de cada haste tem lado 3h′. A área comum entra uma vez. A hachura identifica a parcela fora do fuste. "
            "A planta representa a área resistente projetada, sem prever a fissura real." if anc["painel"]["grupo"] else
            "Sem grupo tracionado neste carregamento. Não há projeção de cone de tração mobilizada.")
    p=anc["painel"]
    if figs["subgrupo"]:
        k=p["critico"]
        doc.add_paragraph(f"O conjunto de hastes {', '.join(map(str,k['hastes']))} atinge índice "
                          f"{indice_solda(k['U'])} na triagem adicional. A figura mostra o grupo principal.")
    if curta:
        return
    _page(doc,"Esforços nas hastes e nas soldas")
    if figs["mef"]:
        _imagem(doc,figs["reacoes"],"A planta localiza o ponto de controle da chapa e, se houver compressão, o centro da reação. "
                "A distância entre eles não é o braço do momento aplicado.")
    else:
        doc.add_paragraph("As reações e os pontos de controle estão na página anterior. "
                          "O mapa por elemento pode ser obtido no aplicativo mediante novo processamento do MEF.")
    if figs["solda"]:
        _imagem(doc, figs["solda"], _legenda_soldas(r))
    if figs["subgrupo"]:
        _page(doc,"Cones do conjunto crítico")
        _imagem(doc,figs["subgrupo"],"A triagem testa combinações de hastes. As projeções correspondem apenas ao conjunto indicado.")
        g,c=p["grupo"],p["critico"]
        _table(doc,("Conjunto","Hastes","Tração (kN)","Resistência (kN)","Índice"),
            [[k,", ".join(map(str,v["hastes"])),_f(v["T_kN"]),_f(v["phi_Ncb_kN"]),indice_solda(v["U"])]
             for k,v in [("Principal",g),("Crítico",c)]],[22,16,20,26,16],(0,1))
        doc.add_heading("Efeito na verificação local",2)
        doc.add_paragraph(f"A envoltória da ancoragem é {indice_solda(p['U_sem_subconjuntos_cone'])} sem "
                f"a triagem de subconjuntos e {indice_solda(p['U'])} com a triagem. "
                "As duas leituras usam os mesmos cenários de seleção das hastes.")
        doc.add_paragraph("A triagem de subconjuntos é uma precaução do estudo. Ela não permite somar resistências de cones "
                          "que ocupam o mesmo volume de concreto. Verificar o detalhe de ancoragem e a transferência das forças.")


def _doc(curta, codigo, secao, em_estudo):
    d = Document()
    sec = d.sections[0]
    sec.page_width, sec.page_height = Mm(210), Mm(297)
    sec.left_margin = sec.right_margin = Mm(19)
    sec.top_margin = sec.bottom_margin = Mm(20)
    sec.header_distance = sec.footer_distance = Mm(10)
    d.core_properties.title = f"Placa de base {secao.nome}"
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
    alcance = "Estudo sem liberação para projeto" if em_estudo else "Estudo local"
    ft.add_run(f"LRO Soluções de Engenharia LTDA.\t{alcance}   /   Página ")
    for para in (hd, ft):
        para.runs[0].font.size = Pt(10)
        para.runs[0].font.color.rgb = RGBColor.from_string("3D626B")
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    ft._p.append(field)
    return d


def _table(doc, labels, data, widths, left=(0,), compact=False, padding_pt=None):
    t = doc.add_table(rows=0, cols=len(labels))
    t.autofit = False
    if padding_pt is None:
        padding_pt = 1.5 if compact else 3.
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
            if i == 0 and data:
                pf.keep_with_next = True
            pf.space_after = pf.space_before = Pt(padding_pt)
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


def _subtitulo(doc, titulo, compacto=False):
    cabecalho = doc.add_heading(titulo, 2)
    if compacto:
        cabecalho.paragraph_format.space_before = Pt(4)
        cabecalho.paragraph_format.space_after = Pt(2)


def _compactar(paragrafos):
    for par in paragrafos:
        par.paragraph_format.space_after = Pt(3)
        par.paragraph_format.line_spacing = 1


def _identificar_secao(doc, r, secao):
    """Identifica a geometria do cálculo nas duas versões da memória."""
    adicional = r.get("perfil") is not None
    detalhe = aviso_detalhe(r)
    if adicional or detalhe:
        aviso = doc.add_paragraph()
        aviso.paragraph_format.keep_with_next = True
        rotulo = aviso.add_run("Estudo sem liberação para projeto. " + (
            "Esta seção exige verificação independente da malha e do detalhe." if adicional else detalhe))
        rotulo.bold = True
        rotulo.font.color.rgb = RGBColor.from_string("913C13")
    doc.add_paragraph(f"{secao.nome} A572 Gr. 50, placa A36 de {_med(secao.B)} × {_med(secao.L)} × {_med(r['t'])} mm e "
                      f"4 hastes ASTM F1554 Gr. 55 de {BITOLAS[r['tipo']].nome} (Ø {_med(r['diametro'])} mm). "
                      f"Malha {r['malha']}. " + detalhe_soldas(r))
    if r.get("perfil"):
        dimensoes = doc.add_paragraph(
            f"Altura {_med(secao.d, 4)} mm  ·  Mesas {_med(secao.bf, 4)} × {_med(secao.tf, 4)} mm  ·  "
            f"Alma {_med(secao.tw, 4)} mm  ·  Raio {_med(secao.r, 4)} mm")
        dimensoes.runs[0].font.size = Pt(10)


def _entrada(doc, obj, anc, projeto, alternativa, figs, secao):
    r, p = obj["resumo"], anc["painel"]
    detalhe = obj.get("r29")
    g = p["grupo"]
    solda = obj.get("soldas", {})
    doc.add_heading("Placa de base engastada sem enrijecedores", 1)
    if projeto:
        doc.add_paragraph(str(projeto))
    _identificar_secao(doc, r, secao)
    resumos = []
    if obj.get("r31"):
        from w250.modelo.leitura31 import resumo as escopo
        resumos.append(escopo(obj["r31"]))
    if "r30" in anc:
        from w250.modelo.leitura30 import resumo as corte
        resumos.append(corte(anc))
    for texto in resumos:
        alerta = doc.add_paragraph()
        alerta.paragraph_format.keep_together = True
        alerta.paragraph_format.keep_with_next = True
        decisao = alerta.add_run(texto)
        decisao.bold = True
        decisao.font.color.rgb = RGBColor.from_string("183F4D")
    doc.add_heading("Ações de cálculo no plano médio da placa", 2)
    _table(doc, ("N (kN)", "Mx (kN·m)", "My (kN·m)", "Vx (kN)", "Vy (kN)"),
           [[_f(r[k]) for k in ("N", "Mx", "My", "Vx", "Vy")]], [1]*5, (), compact="r30" in anc)
    h = doc.add_paragraph("N positivo em compressão. X paralelo às mesas. Vetores físicos (Vx, Vy, −N) e (−Mx, −My, 0).")
    h.paragraph_format.space_before = Pt(5)
    largura = 116 if "r30" in anc else (126 if detalhe else 141)
    if obj.get("r31"):
        largura = 106
    _imagem(doc,figs["geometria"],"Eixos pela vista superior. Perspectiva ilustrativa com perfil interrompido e porcas esquemáticas.", largura)
    doc.add_heading("Resultados sem crédito de armadura", 2)
    nota = doc.add_paragraph(resumo_apoio(obj))
    nota.runs[0].font.size = Pt(10)
    nota.paragraph_format.keep_with_next = True
    soldas = []
    if r.get("solda", "filetes") != "total":
        local = solda.get("cordao_local")
        soldas.extend([
            ("Filete • Uq", r["Uq"], f"Força por comprimento em {r['cordao']}"),
            ("Filete • Uloc", r["Utr"], "Pico na garganta" + (f" em {local}" if local else "")),
        ])
    if r.get("solda", "filetes") != "filetes":
        pt = obj["penetracao"]
        soldas.append(("Penetração total • UPT", pt["Umax"], f"Seção linearizada em {pt['critico']}"))
    alternativo = anc.get("r30", {})
    por_fileira = alternativo.get("condicao") == "montagem" and bool(alternativo["cenarios"])
    resultados = [
        ("Chapa", r["VM"], "Von Mises linearizada"),
        ("Haste", r["Uel"], "Raiz da rosca na distribuição original"
         if alternativo.get("cenarios") else "Tração, flexão e corte na rosca"),
    ]
    if detalhe:
        soldada = detalhe["soldada"]
        controle = "Hastes e grupo com arruelas soldadas" if soldada else "Hastes e parede do furo da placa"
        if detalhe["Vsd_kN"] == 0:
            controle = "Interação nas hastes sem corte externo"
        resultados.extend([
            ("Transferência do corte", detalhe["Utransf"], controle),
            ("Arruela superior", detalhe["Uarruela"],
             f"Soldada com filete de {_med(detalhe['perna'])} mm" if soldada else "Solta, sem parcela de corte na arruela"),
            ("Metal-base", detalhe["Umetal"], "Mesas, alma e placa junto às soldas"),
        ])
    resultados.extend([
        ("Cone do grupo principal", g["U"] if g else None, "Hastes tracionadas"),
        ("Tração na ancoragem", p["UN"], "Inclui a triagem dos grupos e da transição"),
        ("Corte na ancoragem", p["UV"], "Aço por fileira e ruptura do concreto" if por_fileira
         else "Aço e modos de ruptura do concreto"),
        ("Ancoragem local", p["U"], "Envoltória com interação entre tração e corte"),
    ])
    _table(doc, ("Verificação", "Índice", "Referência"),
           [(a, "—" if b is None else indice_solda(b), c) for a, b, c in soldas + resultados],
           [37, 14, 49], (0, 2), compact=True)
    excesso = [a.lower() for a, b, _ in resultados if b is not None and b > 1]
    para = doc.add_paragraph()
    para.paragraph_format.space_before = Pt(6)
    para.add_run("Sem aprovação automática. ").bold = True
    if detalhe:
        para.add_run(detalhe["status"].rstrip(".") + ". ")
    if excesso:
        itens = " e ".join(filter(None, [", ".join(excesso[:-1]), excesso[-1]]))
        para.add_run(f"Índice acima de 1 em {itens}. ")
    para.add_run(solda.get("status", "Estudo elástico sem redistribuição").rstrip(".") + ".")
    estudo = obj.get("estudo_apoio", {})
    if estudo.get("mudancas") or estudo.get("divergencias") or p.get("transicao", {}).get("muda"):
        para.add_run(" Rever as mudanças de conclusão na análise de sensibilidade.").bold = True
    elif estudo.get("alertas"):
        para.add_run(" Conferir os alertas da análise de sensibilidade.").bold = True
    if obj.get("penetracao"):
        pt = obj["penetracao"]
        doc.add_paragraph(f"{equacao_indice('Pico local na PT', pt['U_pico_pt'])}. "
                          "O índice de seção UPT e o pico local exigem revisão independente.")
    if p["U"] > 1 and p["U_sem_subconjuntos_cone"] <= 1:
        doc.add_paragraph("Só a triagem de subconjuntos do cone eleva a envoltória acima de 1. "
                          "Sem esse acréscimo, " + equacao_indice("U", p["U_sem_subconjuntos_cone"]) + ".")
    if anc["apoio"]["estado"] not in ("indicativo", "sem_contato"):
        doc.add_paragraph(anc["apoio"]["mensagem"])
    if aviso := excessos_fora_do_nominal(estudo):
        para.add_run(" " + aviso).bold = True
    if estudo:
        doc.add_paragraph(resumo_ancoragem_apoios(estudo))
    if alternativa is not None:
        doc.add_paragraph(resumo_armadura(alternativa))
    if not detalhe:
        metal = max(r[k] for k in ("W_Usigma_local_ref", "W_Utau_local_ref",
                                   "faixa_Usigma_local_ref", "faixa_Utau_local_ref"))
        if metal > 1:
            doc.add_paragraph(f"Índice local do metal-base de {indice_solda(metal)}. Conferir o perfil e a chapa.")
        doc.add_paragraph("ABNT NBR 8800:2024 para o aço. ACI 318-19 e DG1 para a ancoragem local. "
                          "As verificações do metal-base são parciais.")
    if obj.get("r31"):
        _compactar(doc.paragraphs)


def _desenho_cotado(doc, obj, anc, imagem):
    """Registra a mesma geometria e os mesmos avisos da tela, sem alterar os índices."""
    v = a11(obj, anc)
    _page(doc, "Detalhe cotado da placa de base")
    _imagem(doc, imagem, "Cotas em mm. As vistas têm escalas distintas. Os deslocamentos ex e ey "
            "localizam o centro da placa em relação ao centro do fuste.", 172)
    _subtitulo(doc, "Margens entre a placa e as faces do fuste", compacto=True)
    _table(doc, ("Eixo", "Placa (mm)", "Fuste (mm)", "Face negativa (mm)", "Face positiva (mm)"),
           [("X", _med(v["b"]), _med(v["bx"]), _med(v["m_xm"]), _med(v["m_xp"])),
            ("Y", _med(v["l"]), _med(v["by"]), _med(v["m_ym"]), _med(v["m_yp"]))],
           [9, 17, 17, 29, 28], compact=True)
    nota = doc.add_paragraph(f"Para acomodar a projeção do graute a 45°, reservar {_med(v['h_grout'])} mm "
                             "em cada face. Margem negativa indica que a placa ultrapassa o fuste.")
    nota.paragraph_format.space_before = Pt(5)
    avisos = obj.get("interferencias", [])
    _subtitulo(doc, "Interferências a conferir" if avisos else "Conferência de montagem", compacto=True)
    for aviso in avisos:
        p = doc.add_paragraph()
        p.paragraph_format.keep_together = True
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1
        marca = p.add_run("•  ")
        marca.font.color.rgb = RGBColor.from_string("A34C17")
        p.add_run(aviso).font.size = Pt(11)
    doc.add_paragraph(("Os alertas não impedem o cálculo. " if avisos else "") +
                      "Conferir tolerâncias, acesso para aperto e espaço para soldagem antes da fabricação. "
                      "Recalcular se houver alteração das medidas.")


def _escopo_local(doc, escopo, curta):
    """Exibe os mesmos limites, grupos e pressões da tela, sem alterar os índices."""
    from w250.modelo.leitura31 import tabelas, textos
    if curta:
        _subtitulo(doc, "Alcance da verificação local", compacto=True)
    else:
        _page(doc, "Escopo, contato e ancoragem")
    for texto in textos(escopo, curta=curta):
        p = doc.add_paragraph(texto)
        p.paragraph_format.keep_together = True
    pesos = {"Apoio": 14, "Regiões": 14, "p máx. (MPa)": 19, "Hastes em tração": 24, "Cone crítico": 22}
    for titulo, cab, corpo in tabelas(escopo, curta=curta):
        _subtitulo(doc, titulo, compacto=curta)
        _table(doc, cab, corpo, [pesos.get(c, 14) for c in cab], (0, len(cab) - 1), compact=curta)


def _nota_arruela(doc, detalhe):
    nota = doc.add_paragraph()
    nota.paragraph_format.space_before = Pt(6)
    nota.add_run("Leitura do índice da arruela. ").bold = True
    nota.add_run("Vale o maior índice entre resistência e geometria. ")
    if detalhe["soldada"]:
        nota.add_run("A parcela geométrica inclui os limites da perna, o espaço para a solda, "
                     "o comprimento dos filetes e a sobreposição das chapas.")
    else:
        nota.add_run("A parcela geométrica compara o deslocamento possível nas folgas com o "
                     "espaço disponível até o perfil ou o filete da mesa.")


def _distribuicao_corte(doc, anc, curta):
    """Os máximos alternativos ficam separados das forças usadas nos mapas."""
    from w250.modelo.leitura30 import tabelas, textos
    for titulo, cab, corpo in tabelas(anc, curta=curta):
        _subtitulo(doc, titulo, compacto=not curta)
        _table(doc, cab, corpo, [11, 22, 10, 13, 12, 16, 16], left=(0, 1, 2), compact=True)
    for i, texto in enumerate(textos(anc, curta=curta)):
        p = doc.add_paragraph(texto)
        p.paragraph_format.keep_together = True
        p.paragraph_format.space_before = Pt(5 if i == 0 else 0)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1


def _detalhe_local(doc, obj, anc, curta):
    """Mesmo caminho das forças, hipóteses e índices da tela e da memória em texto."""
    from w250.modelo.leitura29 import tabelas, textos
    detalhe = obj["r29"]
    controle_corte = "r30" in anc
    _page(doc, "Corte, arruelas e metal-base")
    if controle_corte and anc["r30"]["cenarios"]:
        doc.add_heading("Distribuição original", 2)
    for texto in textos(obj, curta=curta):
        p = doc.add_paragraph(texto)
        p.paragraph_format.keep_together = True
        if controle_corte:
            p.paragraph_format.space_after = Pt(3)
    if not curta:
        if controle_corte:
            _nota_arruela(doc, detalhe)
        _page(doc, "Verificações por haste e por seção")
    else:
        doc.add_paragraph("Uel combina tração, flexão e corte na raiz da rosca. A coluna Transf. considera "
                          "a interação de tração e corte e a pressão no furo" +
                          (", além do limite de corte por haste." if detalhe["soldada"] else "."))
    for titulo, cab, corpo in tabelas(obj, curta=curta):
        _subtitulo(doc, titulo, compacto=controle_corte and not curta)
        alinhar = tuple(i for i, coluna in enumerate(cab) if coluna in ("Haste", "Parte", "Seção", "Controle"))
        _table(doc, cab, corpo, [1]*len(cab), left=alinhar, compact=True,
               padding_pt=.9 if controle_corte and not curta else None)
    if curta or not controle_corte:
        _nota_arruela(doc, detalhe)
    if controle_corte:
        _distribuicao_corte(doc, anc, curta)


def _orientacao(doc, obj):
    solda = obj.get("soldas", {})
    avisos = [solda.get("orientacao"), *avisos_detalhe(solda)]
    if any(avisos):
        doc.add_heading("Revisão do detalhe", 2)
        for aviso in filter(None, avisos):
            doc.add_paragraph(aviso)


def _sensibilidade(doc, obj, anc, curta):
    estudo, painel = obj.get("estudo_apoio"), anc["painel"]
    transicao = texto_transicao(obj, painel)
    if not estudo and not transicao:
        return
    compacto = bool(curta and estudo and transicao)
    if estudo:
        _page(doc, "Sensibilidade à rigidez do apoio")
        introducao, limites = leitura_apoio(obj)
        doc.add_paragraph(introducao)
        for cab, linhas_ in tabelas_apoio(estudo):
            titulo = "Contato e tração nas hastes" if "C (kN)" in cab else "Índices por componente"
            if "Arruela" in cab:
                titulo = "Arruelas e transferência do corte"
            if "r30" in anc and anc["r30"]["cenarios"]:
                if "Arruela" in cab:
                    titulo = "Arruelas e transferência na distribuição original"
                elif "Haste" in cab:
                    titulo = "Índices por componente com Uel da distribuição original"
            _subtitulo(doc, titulo, compacto)
            pesos = {"Apoio": 14, "Metal-base": 15, "Ancoragem": 16}
            _table(doc, cab, linhas_, [pesos.get(c, 11) for c in cab], compact=True,
                   padding_pt=1. if compacto else None)
        par = doc.add_paragraph(limites)
        par.paragraph_format.space_before = Pt(5)
        for aviso in estudo["alertas"]:
            doc.add_paragraph(aviso)
    if transicao:
        if not estudo or not curta:
            _page(doc, "Hastes com tração próxima de zero")
        else:
            _subtitulo(doc, "Hastes com tração próxima de zero", compacto)
        for texto in transicao:
            doc.add_paragraph(texto)
        if not curta:
            doc.add_paragraph(NOTA_TRANSICAO)
            doc.add_heading("Grupos de hastes e interação local", 2)
            cab, linhas_ = cenarios_transicao(painel)
            _table(doc, cab, linhas_, [21, 17, 14, 24, 24], (0, 1), compact=True)
            nota = doc.add_paragraph(
                "Cada linha mantém as hastes com tração significativa e varia as demais na faixa numérica. "
                "U do cone inclui a triagem de subconjuntos. As duas últimas colunas comparam a interação "
                "de tração e corte sem e com essa triagem.")
            nota.paragraph_format.space_before = Pt(5)
    if estudo and not curta:
        _page(doc, "Estimativa da rigidez nominal")
        plano = estudo["plano"]
        introducao, area, referencia = hipoteses_rigidez(plano)
        doc.add_paragraph(introducao)
        doc.add_heading("Módulo do concreto e área de referência", 2)
        eq = calculo_rigidez(plano)
        for expressao in eq[:4]:
            _eq(doc, expressao)
        doc.add_heading("Molas de compressão na face inferior", 2)
        for expressao in eq[4:]:
            _eq(doc, expressao)
        doc.add_paragraph(area)
        doc.add_heading("Alcance da representação", 2)
        doc.add_paragraph("O apoio não resiste à tração. As molas independentes representam o concreto "
                          "e o graute em conjunto. O cálculo não simula esmagamento, fissuração ou "
                          "interação lateral das molas. Nenhum pico de pressão foi limitado artificialmente.")
        doc.add_paragraph(referencia)


def _recomendacoes(doc, obj, anc, prem, alternativa, curta, figs):
    v = a11(obj, anc)
    dominio, leitura, concreto, armadura, corte, escopo = notas(v)
    if curta:
        r = obj["resumo"]
        painel = anc["painel"]
        _page(doc, "Soldas entre o pilar e a placa")
        if figs["solda"]:
            _imagem(doc, figs["solda"], _legenda_soldas(r), 160)
        doc.add_heading("Transferência das ações e limites", 2)
        doc.add_paragraph(prem[2] + " " + prem[3])
        for texto in criterios_soldas(r):
            doc.add_paragraph(texto)
        _orientacao(doc, obj)
        for alerta in conferencia_solda(v)[1]:
            doc.add_paragraph(alerta)
        inicio_concreto = len(doc.paragraphs)
        _page(doc, "Concreto e execução")
        doc.add_heading("Geometria e materiais", 2)
        doc.add_paragraph(f"Fuste {_med(painel['bx'])} × {_med(painel['by'])} × {_med(painel['h'])} mm. "
            f"Deslocamentos X e Y de {_med(painel['ex'])} e {_med(painel['ey'])} mm. "
            f"Embutimento efetivo de {_med(r['hef'])} mm.")
        a = anc["apoio"]
        doc.add_paragraph(f"Concreto fissurado com fck de {_med(painel['fck'])} MPa. "
            f"Graute expansivo de {_med(anc['graute_MPa'])} MPa. Pressão média de {_f(a['media_MPa'])} MPa.")
        doc.add_paragraph(concreto)
        doc.add_heading("Armadura e transferência do corte", 2)
        doc.add_paragraph("A Tabela 18 é referência para A36. O detalhe F1554 Gr. 55 requer verificação própria. "
                          + armadura)
        if obj.get("r29"):
            doc.add_paragraph(corte)
        else:
            doc.add_paragraph("Arruelas soltas, sem atrito. A mobilização simultânea das hastes no corte depende da montagem. "
                              + corte)
        if obj.get("r31"):
            _escopo_local(doc, obj["r31"], curta=True)
        doc.add_heading("Limites da análise", 2)
        doc.add_paragraph(escopo)
        doc.add_paragraph("Conferir também arruelas, soldas, montagem e rigidez global do engaste.")
        pendentes=[x for x in painel["pendencias"] if x!=a["mensagem"] and not x.startswith("O corte pressupõe")]
        if pendentes:
            doc.add_heading("Pendências deste caso",2)
            for aviso in pendentes:
                doc.add_paragraph(aviso)
        if obj.get("r31"):
            _compactar(doc.paragraphs[inicio_concreto:])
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
    if ap["centro_mm"] is not None:
        doc.add_paragraph(texto_apoio(ap))
    doc.add_heading("Armadura mínima de referência", 2)
    doc.add_paragraph(armadura)
    doc.add_heading("Arruelas e transferência do corte", 2)
    doc.add_paragraph(corte)
    doc.add_heading("Verificações a cargo do projetista", 2)
    doc.add_paragraph(escopo)
    if obj.get("r29"):
        doc.add_paragraph("Conferir as tolerâncias e o procedimento de montagem. A análise local não comprova "
                          "a rigidez global do engaste nem cobre fadiga, sismo ou incêndio.")
    else:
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
    doc.add_paragraph(resumo_armadura(alt))
    if alt.get("cenarios"):
        cab, linhas = tabela_armadura(alt)
        _table(doc, cab, linhas, [17,25,18,18,22])
        doc.add_paragraph("Áreas máximas por haste de 1 a 4 em mm² • " +
                          " / ".join(_f(x, 2) for x in alt["As_max_por_haste_mm2"]) + ".")
        doc.add_heading(f"Interação máxima em {_med(alt['fator'])} k₀", 2)
    doc.add_paragraph(f"Ramos independentes, desenvolvidos dos dois lados da superfície de ruptura. "
                      f"Aço com fy efetivo de {_med(alt['fy_MPa'])} MPa e φ = {_med(alt['phi'])}. "
                      "Confirmar a posição, o equilíbrio, os braços e a área disponível após outras solicitações.")
    _eq(doc, "As,req = 1000 T / (φ fy)")
    _table(doc, ("Haste", "T (kN)", "As,req (mm²)", "As,ef (mm²)", "φR (kN)", "Índice"),
           [[x["haste"]] + [_f(x[k]) for k in ("T_kN", "As_req_mm2", "As_ef_mm2", "phi_R_kN")] + [indice_solda(x["U"])]
            for x in alt["por_haste"]], [10, 16, 20, 20, 17, 17])
    doc.add_heading("Interação com armadura dedicada", 2)
    _eq(doc, "     ".join(equacao_indice(k, alt[k]) for k in ("UN", "UV", "U")))
    doc.add_paragraph("Esta alternativa conserva as verificações de aço, arrancamento sob a porca, "
                      "ruptura lateral e corte. A interação original continua indicada no cenário principal.")


def _soldas(doc, obj, prem):
    r = obj["resumo"]
    if r.get("solda", "filetes") != "total":
        _filetes(doc, obj, prem)
    if r.get("solda", "filetes") != "filetes":
        _penetracao(doc, obj, prem)
    _page(doc, "Esforços e controle da solução")
    if obj["cordoes"]:
        doc.add_heading("Resultantes em cada filete", 2)
        doc.add_paragraph("Forças em kN e momentos em kN·mm nos eixos globais, referidos ao "
                          "centro da garganta de cada cordão.")
        _table(doc, ("Cordão", "Fx", "Fy", "Fz", "Mx", "My", "Mz"),
               [[c["cordao"]] + [_f(c[k]) for k in (
                   "Fx_kN", "Fy_kN", "Fz_kN", "Mx_kNmm", "My_kNmm", "Mz_kNmm")]
                for c in obj["cordoes"]], [13, 12, 12, 12, 17, 17, 17], compact=True)
    if obj.get("penetracao"):
        pt = obj["penetracao"]
        doc.add_heading("Resultantes nas áreas de penetração total", 2)
        doc.add_paragraph("Forças em kN e momentos em kN·m nos eixos globais, referidos ao centro da "
                          "espessura da placa. Transportar os momentos para o mesmo ponto e converter as "
                          "unidades antes de somar resultantes.")
        partes = [(c["nome"], c) for c in pt["partes"]] + [("Total PT", pt)]
        _table(doc, ("Parte", "Fx", "Fy", "Fz", "Mx", "My", "Mz"),
               [[nome] + [_f(v) for v in (*c["F_kN"], *c["M_kNm"])] for nome, c in partes],
               [16, 14, 14, 14, 14, 14, 14], compact=True)
    doc.add_heading("Equilíbrio numérico", 2)
    if r.get("solda") == "total":
        doc.add_paragraph(criterios_soldas(r)[0])
    doc.add_paragraph(f"Após {r['iteracoes']} iterações, os resíduos de força e momento são "
                      f"{_f(r['errF'], 6)} N e {_f(r['errM'], 6)} N·mm. A convergência do modelo "
                      "não comprova a resistência ou a execução do detalhe.")
    _orientacao(doc, obj)


def _filetes(doc, obj, prem):
    r = obj["resumo"]
    solda = obj.get("soldas", {})
    _page(doc, "Filetes entre o pilar e a placa")
    doc.add_paragraph(prem[2] + " " + prem[3])
    doc.add_heading("Junta elástica com eletrodo E70", 2)
    doc.add_paragraph("Os sólidos têm E = 200.000 MPa e ν = 0,30. A rigidez por área da junta "
                      "relaciona o deslocamento relativo das faces à tensão na garganta. "
                      "O modelo usa a garganta efetiva a e o multiplicador α.")
    _eq(doc, "G = E / [2 (1 + ν)]     a = d / √2     k = α G / a")
    doc.add_paragraph("Em cada estação, qSd é o módulo da soma vetorial das forças na garganta "
                      "dividido pelo comprimento tributário. Com a perna d em mm, obtém-se qRd em kN/mm.")
    _eq(doc, "τRd = 0,60 × 485 / 1,35 = 215,556 MPa     qRd = τRd a / 1000")
    rows = []
    for c in obj["cordoes"]:
        rd = c["qrd_kN_mm"]
        rows.append((c["cordao"], _med(c["compr_mm"]), _med(c["perna"]),
                     _f(c["garganta"]), _f(c["Uq"]*rd), _f(rd), indice_solda(c["Uq"]), indice_solda(c["Utracao"])))
    _table(doc, ("Cordão", "L (mm)", "d (mm)", "a (mm)", "qSd\nkN/mm", "qRd\nkN/mm", "Uq", "Uloc"),
           rows, [16, 12, 11, 12, 14, 13, 11, 11], compact=True)
    _eq(doc, "Uq = qSd / qRd     Uloc = máx ‖tᵢ‖ / τRd")
    local = ""
    if solda.get("cordao_local") and solda.get("s_local_mm") is not None:
        local = f" em {solda['cordao_local']} a {_med(solda['s_local_mm'])} mm do início"
    doc.add_paragraph(f"Maior {equacao_indice('Uq', r['Uq'])} em {r['cordao']}, a {_med(r['s_pico'])} mm do início. "
                      f"Maior {equacao_indice('Uloc', r['Utr'])}{local}.")
    if r.get("solda", "filetes") == "filetes":
        doc.add_paragraph("Ext e Int indicam as faces externa e interna da mesa. S e N indicam −Y e +Y. "
                          "E e D indicam −X e +X.")
    doc.add_heading("Leitura dos picos", 2)
    doc.add_paragraph("O vetor tᵢ representa a tensão em um ponto da garganta. "
                      f"Em {r['n_est']} estações, {r['n_acima']} de {r['n_pts']} pontos ultrapassam τRd. "
                      f"Deslocamento relativo máximo de {_f(r['max_salto'], 5)} mm.")
    for texto in criterios_soldas(r)[:2]:
        doc.add_paragraph(texto)


def _penetracao(doc, obj, prem):
    pt = obj["penetracao"]
    _page(doc, "Penetração total entre o pilar e a placa")
    doc.add_paragraph(prem[2] + " " + prem[3])
    doc.add_heading("Tensões na seção efetiva", 2)
    doc.add_paragraph("Admite-se continuidade plena na região fundida. O cálculo recupera as forças "
                      "nodais na interface e ajusta uma tensão linear em cada parte, preservando a força "
                      "e os primeiros momentos de cada componente. A origem local é o centro da parte.")
    _eq(doc, "A = [1, x − xc, y − yc]     t = A c     (∫ Aᵀ A dS) c = Σ Aᵢᵀ Fᵢ")
    doc.add_paragraph("Com o menor fy entre perfil e placa, a ABNT NBR 8800:2024, 6.2.5.1 e Tabela 9, orienta as "
                      "referências de tensão normal e corte. A interação quadrática no mesmo ponto é "
                      "uma triagem adicional do estudo.")
    _eq(doc, "σRd = 250 / 1,10 MPa     τRd = 0,60 σRd     τ = √(τx² + τy²)")
    _eq(doc, "UPT = máx √[(σ / σRd)² + (τ / τRd)²]")
    _table(doc, ("Parte", "Área (mm²)", "Un", "Uv", "UPT", "Pico local"),
           [[c["nome"], _med(c["area_mm2"])] + [indice_solda(c[k]) for k in ("Un", "Uv", "Umax", "U_pico_pt")]
            for c in pt["partes"]], [19, 21, 14, 14, 14, 18])
    doc.add_heading("Pontos de maior interação na seção linearizada", 2)
    _table(doc, ("Parte", "x (mm)", "y (mm)", "σ (MPa)", "τ (MPa)", "UPT"),
           [[c["nome"]] + [_f(c[k]) for k in ("x_mm", "y_mm", "sigma_MPa", "tau_MPa")]
            + [indice_solda(c["Umax"])] for c in pt["partes"]], [18, 16, 16, 18, 18, 14])
    p = doc.add_paragraph(f"Área total com PT de {_med(pt['area_mm2'])} mm². "
                          f"{equacao_indice('UPT', pt['Umax'])} em {pt['critico']}. "
                          "Un e Uv são máximos independentes e podem ocorrer em pontos distintos.")
    p.paragraph_format.space_before = Pt(5)
    doc.add_heading("Pico local e condições de execução", 2)
    doc.add_paragraph(f"O pico local de {indice_solda(pt['U_pico_pt'])} na projeção nodal Q4 "
                      "é sensível à malha e às terminações. A penetração total exige revisão "
                      "independente mesmo com UPT abaixo da unidade.")
    for texto in criterios_pt(pt["modo"])[1:]:
        doc.add_paragraph(texto)


def _aco(doc, obj, anc, prem):
    r, h, plac = obj["resumo"], obj["hastes"], obj["placa"]
    _page(doc, "Chapa, metal-base e chumbadores")
    doc.add_heading("Referências elásticas de resistência", 2)
    doc.add_paragraph("A integração na espessura separa membrana e flexão. A combinação nas faces "
                      "fornece a tensão equivalente no plano da placa, com fy = 250 MPa.")
    _eq(doc, "U = √(σx² + σy² − σx σy + 3 τxy²) / (250 / 1,10)")
    _table(doc, ("Controle da placa A36", "x (mm)", "y (mm)", "Índice"),
           [(lab, _f(plac[k]["x_mm"], 1), _f(plac[k]["y_mm"], 1), indice_solda(plac[k]["indice"]))
            for k, lab in (("VM", "Von Mises nas faces"), ("VM_mem", "Von Mises de membrana"),
                           ("V", "Cisalhamento transversal médio"))], [49, 17, 17, 17], compact=True)
    p = doc.add_paragraph("Os índices abaixo são máximos individuais. Consulte a interação em "
                          "“Corte, arruelas e metal-base”." if obj.get("r29") else
                          "Os cortes junto às soldas fornecem os índices parciais do metal-base.")
    p.paragraph_format.space_before = Pt(5)
    _table(doc, ("Metal-base", "Tração", "Compressão", "Corte", "Tensão\nlinear", "Normal\nlocal", "Corte\nlocal"),
           [[lab] + [indice_solda(r[key + suffix]) for suffix in ("Ut_ref", "Uc_ref", "Uv", "Usigma_ref")]
            + [indice_solda(r[local + suffix]) for suffix in ("Usigma_local_ref", "Utau_local_ref")]
            for key, local, lab in (("W_partes_", "W_", "Alma e mesas"), ("faixa_", "faixa_", "Faixas da chapa"))],
           [24, 11, 16, 10, 13, 13, 13], compact=True)
    doc.add_heading("Esforços por haste na distribuição original" if anc.get("r30", {}).get("cenarios")
                    else "Esforços por haste na raiz da rosca", 2)
    doc.add_paragraph(prem[4])
    _table(doc, ("Haste", "x / y (mm)", "T (kN)", "Vx (kN)", "Vy (kN)", "V (kN)", "Uel", "Utv"),
           [[x["haste"], f"{_med(x['x_mm'])} / {_med(x['y_mm'])}"] +
            [_f(x[k]) for k in ("T_kN", "Vx_kN", "Vy_kN", "V_kN")] +
            [indice_solda(x[k]) for k in ("Uel", "interacao")]
            for x in h], [10, 18, 13, 13, 13, 11, 11, 11], compact=True)
    _eq(doc, "σ = T / Ar + V e / Wr     τ = 4 V / (3 Ar)     Uel = √(σ² + 3 τ²) / (379 / 1,10)")
    doc.add_paragraph(f"Em N e mm, Ar = {_f(h[0]['raiz_mm2'], 2)} mm², Wr = {_f(h[0]['W_mm3'], 2)} mm³ "
                      f"e braço e = {_med(r['braco'])} mm. A combinação de máximos em pontos distintos "
                      "dá um limite superior elástico.")
    _eq(doc, "Utv = (T / Ft,Rd)² + (V / Fv,Rd)²")
    contato = ("O corte atua no furo da arruela superior soldada." if obj.get("r29", {}).get("soldada") else
               f"Maior índice de contato na parede do furo da placa de {indice_solda(max(x['Ufuro'] for x in h))}.")
    doc.add_paragraph(f"Com área bruta de {_f(h[0]['Ab_mm2'], 2)} mm², fu = 517 MPa e γ = 1,35, "
                      f"Ft,Rd = {_f(h[0]['FtRd_kN'])} kN e Fv,Rd = {_f(h[0]['FvRd_kN'])} kN. " + contato)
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
                 _f(x["ANco_mm2"], 0), _f(x["T_kN"]), _f(x["phi_Ncb_kN"]), indice_solda(x["U"])] for x in groups],
               [15, 12, 16, 17, 13, 16, 11])
        par = doc.add_paragraph()
        par.paragraph_format.space_before = Pt(5)
        par.add_run(
            f"No grupo principal, a distância mínima à borda é {_med(g['ca_min_mm'])} mm. "
            f"A união preserva {_f(100*g['red_sobreposicao'], 1)}% da soma isolada. O recorte preserva "
            f"{_f(100*g['red_bordas'], 1)}% da união. Nb = {_f(g['Nb_kN'])} kN, "
            f"ψec,x = {_f(g['psi_ec_x'])}, ψec,y = {_f(g['psi_ec_y'])} e ψed = {_f(g['psi_ed'])}.")
        if len(groups) > 1:
            doc.add_paragraph("A segunda linha mostra o conjunto crítico da triagem adicional, "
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
        ("Aço", indice_solda(m["aco_N"]), "Aço", indice_solda(m["aco_V"])),
        ("Cone com subconjuntos", indice_solda(m["cone"]), "Normal à borda", indice_solda(m["borda_normal"])),
        ("Arrancamento sob a porca", indice_solda(m["arrancamento"]), "Paralelo à borda", indice_solda(m["borda_paralela"])),
        ("Ruptura lateral", indice_solda(m["lateral"]), "Alavanca no concreto", indice_solda(m["pryout"]))],
        [37, 13, 37, 13], (0, 2))
    if b:
        par = doc.add_paragraph(f"Borda crítica {b['face']}, hastes {', '.join(map(str,b['hastes']))}. "
                          f"Com ca1 = {_med(b['ca1_mm'])} mm e AVc / AVco = "
                          f"{_f(b['Avc_mm2']/b['Avco_mm2'])}, o corte de {_f(b['Vsd_kN'])} kN "
                          f"tem resistência de {_f(b['Vrd_kN'])} kN.")
        par.paragraph_format.space_before = Pt(5)
    _eq(doc, "     ".join(equacao_indice(k, p[k]) for k in ("UN", "UV", "U")))
    doc.add_paragraph("A envoltória toma o maior índice por ação. Se ambos excederem 0,20, inclui "
                      "também (UN + UV) / 1,20. Cada índice deve ficar até 1,00.")


def word(obj, anc, alternativa=None, curta=False, projeto='', figuras=None):
    """Gera o DOCX usando as ações, opções e resultados do cálculo exibido."""
    if "soldas" not in obj:
        obj = incorporar(obj)
    prem = premissas(obj, anc)
    r = obj["resumo"]
    secao = geometria(r.get("perfil"), r["tipo"])
    codigo = r.get("id", "Livre")
    doc = _doc(curta, f"{versao(obj)}   /   {codigo}", secao,
               em_estudo=r.get("perfil") is not None or bool(aviso_detalhe(r)))
    if figuras is None:
        from w250.figuras import gerar
        figuras=gerar(obj,anc)
    _entrada(doc, obj, anc, projeto, alternativa, figuras, secao)
    cotado = figuras.get("cotado")
    if obj.get("r31") and isinstance(cotado, bytes) and cotado.startswith(b"\x89PNG\r\n\x1a\n"):
        _desenho_cotado(doc, obj, anc, cotado)
    if obj.get("r31") and not curta:
        _escopo_local(doc, obj["r31"], curta=False)
    if obj.get("r29"):
        _detalhe_local(doc, obj, anc, curta)
    _sensibilidade(doc, obj, anc, curta)
    _mapas(doc, obj, anc, figuras, curta)
    _recomendacoes(doc, obj, anc, prem, alternativa, curta, figuras)
    if not curta:
        _soldas(doc, obj, prem)
        _aco(doc, obj, anc, prem)
        _ancoragem(doc, obj, anc, prem)
    out = BytesIO()
    doc.save(out)
    return out.getvalue()

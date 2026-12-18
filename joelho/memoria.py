"""Memórias em Word da ligação soldada no topo do pilar. Sem recálculo de resistências."""

from dataclasses import replace
from io import BytesIO
from math import degrees, hypot
import re

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from .modelo import ACOS, ELETRODOS, envoltoria
from .geometria import d_borda, descricao_zona, fora_do_dominio, rec

_AZUL, _TEXTO, _COR, _ALERTA = "133A51", "213A48", "006E6A", "9A380B"
_LARGURA = 17.4
_FONTE = "Times New Roman"


def _limpo(x):
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]", "", str(x))


def _n(v, casas=3):
    s = f"{v:.{casas}f}"
    if float(s) == 0 and v:
        s = f"{v:.4g}"
    elif "." in s:
        s = s.rstrip("0").rstrip(".")
    return ("0" if not v else s).replace(".", ",").replace("-", "−")


def _uso(u):
    if u != 1 and round(100 * u, 2) == 100:
        return ("> " if u > 1 else "< ") + "100,00%"
    if u and round(100 * u, 2) == 0:
        return "< 0,01%"
    return f"{100 * u:.2f}%".replace(".", ",")


def _xml(parent, tag, **attrs):
    el = OxmlElement(tag)
    for k, v in attrs.items():
        el.set(qn("w:" + k), str(v))
    parent.append(el)
    return el


def _run(par, texto, pt=12, cor=_TEXTO, forte=False):
    r = par.add_run(_limpo(texto))
    r.font.name, r.font.size = _FONTE, Pt(pt)
    r.font.color.rgb = RGBColor.from_string(cor)
    r.bold = forte
    return r


def _par(doc, texto="", pt=12, cor=_TEXTO, forte=False, junto=False, antes=0, depois=4):
    par = doc.add_paragraph()
    fmt = par.paragraph_format
    fmt.space_before, fmt.space_after = Pt(antes), Pt(depois)
    fmt.keep_with_next, fmt.keep_together = junto, True
    if texto:
        _run(par, texto, pt, cor, forte)
    return par


def _pagina(par, campo):
    r = _run(par, "", 9, _AZUL)
    _xml(r._r, "w:fldChar", fldCharType="begin")
    _xml(r._r, "w:instrText").text = " " + campo + " "
    _xml(r._r, "w:fldChar", fldCharType="separate")
    _xml(r._r, "w:t").text = "1"
    _xml(r._r, "w:fldChar", fldCharType="end")


def _documento(detalhada):
    d = Document()
    sec = d.sections[0]
    sec.page_height, sec.page_width = Cm(29.7), Cm(21)
    sec.left_margin = sec.right_margin = Cm(1.8)
    sec.top_margin = sec.bottom_margin = Cm(1.85)
    sec.header_distance = sec.footer_distance = Cm(0.85)
    tipo = "detalhada" if detalhada else "resumida"
    d.core_properties.author = "LRO Soluções de Engenharia"
    d.core_properties.title = f"Memória {tipo} da ligação soldada no topo do pilar"
    for name, size, before, after, color in (
        ("Normal", 12, 0, 5, _TEXTO),
        ("Title", 18, 0, 5, _AZUL),
        ("Heading 1", 15, 9, 5, _AZUL),
        ("Heading 2", 13, 7, 4, _COR),
    ):
        s = d.styles[name]
        s.font.name, s.font.size = _FONTE, Pt(size)
        s.font.bold = name != "Normal"
        s.font.color.rgb = RGBColor.from_string(color)
        fonts = s.element.rPr.rFonts
        for attr in list(fonts.attrib):
            if "theme" in attr.lower():
                del fonts.attrib[attr]
        for b in s.element.xpath("./w:pPr/w:pBdr"):
            b.getparent().remove(b)
        f = s.paragraph_format
        f.keep_with_next = name != "Normal"
        f.space_before, f.space_after, f.line_spacing = Pt(before), Pt(after), 1.05
    top = sec.header.paragraphs[0]
    foot = sec.footer.paragraphs[0]
    for par in (top, foot):
        par.style = "Normal"
        par.paragraph_format.tab_stops.add_tab_stop(Cm(_LARGURA), WD_TAB_ALIGNMENT.RIGHT)
    _run(top, "LRO   /   ENGENHARIA", 9, _COR, True)
    _run(top, f"\tMemória de cálculo {tipo}   /   R02", 10, _AZUL)
    _run(foot, "LRO Soluções de Engenharia Ltda.     /     Estudo analítico em validação", 9, _AZUL)
    _run(foot, "\tPágina ", 9, _AZUL)
    _pagina(foot, "PAGE")
    _run(foot, " de ", 9, _AZUL)
    _pagina(foot, "NUMPAGES")
    return d


def _tabela(doc, cab, linhas, larguras, direita=(), excedidos=()):
    tabela = doc.add_table(rows=0, cols=len(cab))
    tabela.autofit = False
    for col, w in zip(tabela.columns, larguras):
        col.width = Cm(w)
    props = tabela._tbl.tblPr
    bordas = _xml(props, "w:tblBorders")
    for borda in ("top", "bottom", "left", "right", "insideH", "insideV"):
        _xml(bordas, "w:" + borda, val="single", sz=4, color="CCD8DE")
    margens = _xml(props, "w:tblCellMar")
    for side, val in (("top", 30), ("bottom", 30), ("left", 74), ("right", 74)):
        _xml(margens, "w:" + side, w=val, type="dxa")
    for i, values in enumerate([cab, *linhas]):
        row = tabela.add_row()
        row_props = row._tr.get_or_add_trPr()
        _xml(row_props, "w:cantSplit")
        if not i:
            _xml(row_props, "w:tblHeader")
        for k, (cell, value, w) in enumerate(zip(row.cells, values, larguras)):
            cell.width = Cm(w)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            critico = i - 1 in excedidos and k == len(cab) - 1
            fill = _AZUL if not i else "FDE8D8" if critico else "F1F6F8" if i % 2 == 0 else "FFFFFF"
            _xml(cell._tc.get_or_add_tcPr(), "w:shd", fill=fill)
            par = cell.paragraphs[0]
            par.paragraph_format.line_spacing = 1.0
            par.paragraph_format.space_after = Pt(0)
            par.paragraph_format.keep_with_next = not i
            if k in direita:
                par.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            cor = "FFFFFF" if not i else _ALERTA if critico else _TEXTO
            _run(par, value, 10, cor, not i or critico or (k == 0 and len(cab) == 2))


def _aco(nome):
    fy, fu = ACOS[nome]
    return f"{nome}, fy = {_n(fy)} MPa e fu = {_n(fu)} MPa"


def _perfil(perfil, material):
    return (
        f"{perfil.nome}, {_aco(material)}\n"
        f"d = {_n(perfil.d)}, bf = {_n(perfil.bf)}, tw = {_n(perfil.tw)}, "
        f"tf = {_n(perfil.tf)}, r = {_n(perfil.r)}, Ag = {_n(perfil.area)} mm²"
    )


def _acoes(c):
    nv = "não informado" if c.nv is None else "0 (usa |T|)" if c.nv == 0 else _n(c.nv) + " kN"
    vv = "não informado" if c.vv is None else _n(c.vv) + " kN"
    return f"N = {_n(c.n)} kN, V = {_n(c.v)} kN, M = {_n(c.m)} kN·m, Nv = {nv}, Vv = {vv}"


def _contencao(p):
    if p.travado:
        return "Deslocamento lateral relativo das mesas impedido no nó, conforme informado."
    vao = f"Lb = {_n(p.lb)} mm" if p.lb else "Lb não informado"
    cr = "Cr = 32 E (|Mv| < Mr em todos os casos)" if p.abaixo_mr else "Cr = 16 E"
    return f"Sem travamento confirmado. {vao}, rotação {p.rotacao}. {cr}."


def _dados(doc, p, imagem, com_piso, rotulos):
    dados = [
        ("Pilar", _perfil(p.pilar, p.aco_pilar)),
        ("Viga", _perfil(p.viga, p.aco_viga)),
        (
            "Geometria",
            f"Viga contínua, inclinação de {_n(p.i)}% ({_n(degrees(p.alfa))}°). "
            f"Esq. · {descricao_zona(p.zona_e)}. Dir. · {descricao_zona(p.zona_d)}.",
        ),
        (
            "Solda de contorno",
            f"{p.eletrodo}, fw = {_n(ELETRODOS[p.eletrodo])} MPa. "
            f"Pernas de {_n(p.dm)} nas mesas e {_n(p.da)} na alma do pilar.",
        ),
    ]
    if p.enrijecer:
        dados.append(
            (
                "Enrijecedores",
                f"Dois pares em {_aco(p.aco_chapa)}. "
                f"Chapas de {_n(p.viga.d - 2 * p.viga.tf)} × {_n(p.b)} × {_n(p.t)}, "
                f"recortes de {_n(p.c)} e filetes duplos de perna {_n(p.de)}.",
            )
        )
    else:
        dados.append(("Enrijecedores", "Sem chapas transversais na alma da viga."))
    dados.append(("Travamento lateral", _contencao(p)))
    dados.extend(((rotulos[c.nome] + " — " if rotulos else "") + c.nome, _acoes(c)) for c in p.casos)
    doc.add_heading("Entradas, materiais e geometria", 1)
    _tabela(doc, ("Elemento ou caso", "Dados adotados, dimensões em mm"), dados, (3.8, 13.6))
    _par(
        doc,
        "Na face inferior, N positivo comprime o pilar, V positivo atua à direita e M positivo é anti-horário. "
        "Nv é o maior módulo axial adjacente ao painel, já com a transferência tangencial T. "
        "Vv é a força cortante da parte direita da viga sobre o nó, positiva na normal local para cima.",
        10,
        antes=5,
    )
    if com_piso:
        _par(
            doc,
            "O sufixo “45 kN” indica a verificação adicional do item 6.1.5.2. Para 0 < F = √(N² + V²) < 45 kN, "
            "multiplicam-se N e V por 45/F e mantém-se M. A envoltória também inclui a combinação original.",
            10,
        )
    if imagem:
        par = _par(doc, junto=True, antes=4, depois=2)
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        largura = _LARGURA if len(p.casos) < 3 else 16
        shape = par.add_run().add_picture(BytesIO(imagem), width=Cm(largura))
        shape._inline.docPr.set(
            "descr", "Cotas da ligação soldada entre o topo do pilar e a face inferior da viga."
        )
        tipo = "com dois pares de enrijecedores" if p.enrijecer else "sem enrijecedores"
        legenda = _par(doc, f"Figura 1. Geometria da ligação {tipo}. Cotas em mm.", 10, _AZUL)
        legenda.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _par(
        doc,
        "ELU normal · ABNT NBR 8800:2024, Errata 1 de 2025. Almas coplanares e ações no plano. "
        "Verifique as barras e a estabilidade global no modelo estrutural. A rigidez do nó, a torção, a fadiga "
        "e a execução das soldas exigem avaliação própria.",
        10,
        antes=4,
    )


def _avisos(doc, resultados, rotulos, atributo, titulo):
    avisos = {}
    for res in resultados:
        for aviso in dict.fromkeys(getattr(res, atributo)):
            avisos.setdefault(aviso, []).append(rotulos.get(res.caso.nome, res.caso.nome))
    if not avisos:
        return
    h = doc.add_heading(titulo, 2)
    h.paragraph_format.space_before = Pt(5)
    h.paragraph_format.space_after = Pt(2)
    for aviso, casos in avisos.items():
        prefixo = "" if len(casos) == len(resultados) else ", ".join(casos) + " — "
        _par(doc, prefixo + aviso, 10, _ALERTA, depois=2)


def _picos(doc, resultados, ativos, rotulos):
    h = doc.add_heading("Aproveitamentos máximos por critério", 1)
    h.paragraph_format.page_break_before = True
    itens, acima = [], set()
    for i, (caso, item) in enumerate(sorted(ativos, key=lambda par: -par[1].u)):
        if item.u > 1:
            acima.add(i)
        itens.append(
            (
                item.nome,
                rotulos.get(caso, caso),
                _n(item.sd),
                _n(item.rd),
                item.unidade,
                _uso(item.u),
            )
        )
    nota = (
        "Só entram os critérios calculados para a configuração escolhida. U = Sd/Rd, com limite de 100%. "
        "Nas dimensões mínimas, Sd é o mínimo exigido e Rd é a medida adotada."
    )
    if len(resultados) > 1:
        nota += " Em empate, indica-se o primeiro caso."
    _par(doc, nota, 10, junto=True)
    _tabela(
        doc,
        ("Critério", "Combinação", "Sd", "Rd", "Unid.", "U máx."),
        itens,
        (6.45, 3.4, 2.05, 2.05, 1.35, 2.10),
        direita=(2, 3, 5),
        excedidos=acima,
    )
    _avisos(doc, resultados, rotulos, "pendencias", "Pendências de cálculo")
    _avisos(doc, resultados, rotulos, "avisos", "Pontos a conferir")


def _resumo(doc, p, resultados, ativos, comparativos):
    caso, item = max(ativos, key=lambda par: par[1].u)
    fora = fora_do_dominio(p)
    pendente = any(r.pendencias for r in resultados)
    titulo = "COM ENRIJECEDORES" if p.enrijecer else "SEM ENRIJECEDORES"
    titulo += "   /   EM VALIDAÇÃO"
    if item.u > 1:
        titulo += "   /   LIMITE EXCEDIDO"
    if pendente:
        titulo += "   /   HÁ PENDÊNCIAS"
    critico = fora or pendente or item.u > 1
    par = _par(doc, titulo, 10, _ALERTA if critico else _AZUL, True, junto=True, depois=4)
    _xml(par._p.get_or_add_pPr(), "w:shd", fill="FDE8D8" if critico else "E7F1F5")
    par = _par(doc, junto=True, depois=2)
    _run(par, "Maior aproveitamento   ", 12, _AZUL, True)
    _run(par, _uso(item.u), 13, _ALERTA if item.u > 1 else _AZUL, True)
    _run(par, f"   {item.nome}  /  {caso}.", 11)
    # Se um mínimo geométrico governar, preserve também o maior índice de resistência.
    if item.unidade == "mm":
        outro, j = max((par for par in ativos if par[1].unidade != "mm"), key=lambda par: par[1].u)
        _par(
            doc,
            f"Maior índice resistente · {_uso(j.u)} em {j.nome}  /  {outro}.",
            10,
            _ALERTA if j.u > 1 else _TEXTO,
            junto=True,
            depois=2,
        )
    if fora:
        _par(
            doc,
            "Geometria fora do domínio do modelo. Os índices servem apenas para diagnóstico.",
            11,
            _ALERTA,
            True,
            junto=True,
            depois=2,
        )
    if pendente:
        _par(
            doc,
            "Resultado parcial. Consulte as pendências após a tabela de aproveitamentos.",
            10,
            _ALERTA,
            True,
            junto=True,
            depois=2,
        )
    if comparativos:
        nome, j = max(comparativos, key=lambda par: par[1].u)
        par = _par(doc, antes=3, depois=2)
        label = "SEM REFORÇO EXCEDE" if j.u > 1 else "SEM REFORÇO · COMPARAÇÃO"
        _run(par, label + "   " + _uso(j.u), 10, _ALERTA if j.u > 1 else _AZUL, True)
        _run(par, f"   {j.nome}  /  {nome}. ", 10)
        _run(
            par,
            "Este índice mostra a viga sem as chapas e fica fora da envoltória da ligação reforçada.",
            10,
        )
        _xml(par._p.get_or_add_pPr(), "w:shd", fill="F5F4EF")


def _hipoteses(doc, p):
    h = doc.add_heading("Modelo analítico e premissas", 1)
    h.paragraph_format.page_break_before = True
    _par(
        doc,
        "O topo do pilar vertical é paralelo à mesa inferior da viga. Admite-se continuidade com espaço para executar os filetes externos. "
        "O eixo do pilar intercepta a face inferior no ponto de aplicação dos esforços de cálculo. "
        "O modelo transfere as ações pelo contorno soldado, sem descontar uma parcela por contato direto.",
    )
    _par(
        doc,
        "Considere os esforços simultâneos de cada combinação no ponto indicado. Transporte as ações até esse ponto se a análise global as fornecer em outra seção. "
        "Na convenção adotada, a tangente local aponta para a direita, a normal aponta para cima e a inclinação positiva eleva a extremidade direita.",
    )
    _par(
        doc,
        "Os critérios da ABNT NBR 8800:2024, com Errata 1 de 2025, abrangem as forças localizadas na viga, as ligações soldadas e o metal-base. "
        "As expressões específicas e os respectivos itens aparecem em cada verificação. As resistências são de cálculo. "
        "Os índices usam valores sem arredondamento intermediário. A verificação de 5.7.6 pressupõe duas compressões opostas na mesma seção. Aqui não há carga localizada oposta na mesa superior. A recomendação de 6.1.5.3 depende das resistências globais do membro e deve ser avaliada à parte.",
    )
    doc.add_heading("Soldas do pilar e painel de alma", 2)
    _par(
        doc,
        "As solicitações dos filetes do pilar vêm da envoltória de três distribuições. "
        "Comparam-se o binário das mesas, o grupo elástico de gargantas e a distribuição pela seção do perfil. "
        "Esta última segue o exemplo 5.12 do CBCA, Ligações em estruturas metálicas (2017, p. 105–106). "
        "A extensão à força axial e ao corte inclinado é uma hipótese deste modelo.",
    )
    _par(
        doc,
        "A força cortante no painel é Vv + Fd, com os sinais da combinação. "
        "O valor explícito Nv = 0 aciona a estimativa |T|. Confirme a hipótese no modelo de barras. "
        "Se Nv ou Vv não for informado, a verificação do painel fica pendente.",
    )
    doc.add_heading("Ações localizadas e contenção lateral", 2)
    _par(
        doc,
        "A faixa de cada linha de força é independente. A distância e até a extremidade da viga "
        "altera o escoamento da alma para e ≤ d, o enrugamento para e < d/2 e a flexão da mesa para e < 10 tf. "
        "A faixa interna dispensa as três reduções. As dimensões d e tf são da viga.",
    )
    _par(
        doc,
        "A flambagem lateral da alma (5.7.5) interessa às forças localizadas de compressão. "
        "O travamento se refere ao deslocamento lateral relativo entre as mesas no nó. "
        "Lb (ℓ nas expressões) é o maior trecho destravado das duas mesas que contém o nó. A rotação é a da mesa carregada. "
        "A adoção de Cr = 32 E depende de |Mv| < Mr em todas as combinações. Nos demais casos adota-se 16 E.",
    )
    if p.enrijecer:
        doc.add_heading("Transferência pelos enrijecedores", 2)
        _par(
            doc,
            "Cada par de chapas ocupa as duas faces da alma da viga, perpendicularmente às mesas. "
            "As faces externas acompanham as faces externas das mesas do pilar. "
            "Os recortes liberam os raios de laminação. Há filetes dos dois lados nas ligações à alma e às mesas.",
        )
        _par(
            doc,
            "Para cada força localizada Fi, o valor complementar é ΔF = máx(0, |Fi| − mín FRd,local). "
            "O menor valor entre as resistências locais aplicáveis define a parcela disponível. "
            "O AISC Design Guide 39 (2023, cap. 5, p. 148) ilustra essa diferença para uma ligação com chapa de topo. "
            "Aqui a comparação é informativa. O cálculo das chapas e dos filetes adota a força integral |Fi| em cada par.",
        )
        _par(
            doc,
            "O modelo de chapa carregada de um lado adapta o estudo de Mashayekh e Uang, Experimental Verification of a Procedure for SMF Continuity Plate Weld Design (UC San Diego, 2017). "
            "A Eq. (1.10) combina a flexão, o esforço normal e o corte na seção líquida. "
            "Para apresentar essa interação como índice de carga, determina-se por bisseção o fator que leva a interação à unidade. "
            "O aproveitamento é o inverso desse fator, ou zero na ausência de solicitação.",
        )
        _par(
            doc,
            "Para cada chapa, a Eq. (1.15) estima o corte. Os filetes da mesa recebem a resultante da Eq. (1.17) "
            "e os da alma recebem o esforço da Eq. (1.21). Os picos das Eqs. (1.19) e (1.20) ficam fora do índice, "
            "como no programa experimental. As resistências seguem a NBR 8800. Os ensaios de referência tratam de outro detalhe "
            "e não validam diretamente esta ligação.",
        )
    else:
        _par(
            doc,
            "A viga recebe as forças localizadas sem contribuição de chapas transversais. "
            "Cada estado-limite aplicável à mesa e à alma deve ser atendido pelo perfil.",
        )
    _par(
        doc,
        "Nas expressões, os comprimentos são dados em mm e as tensões em MPa. "
        "As conversões correspondem a 1 kN = 1 000 N e 1 kN·m = 1 000 000 N·mm.",
    )
    _limites(doc, p)


def _limites(doc, p):
    r = rec(p)
    a, v = p.pilar, p.viga
    doc.add_heading("Limites de detalhamento", 2)
    _par(
        doc,
        "A Tabela 11 da ABNT NBR 8800 define a perna mínima pela menor espessura da junta. "
        "Para soldas ao longo de bordas livres, 6.2.6.2.2 limita a perna à espessura da borda se t < 6,3 mm "
        "e a t − 1,5 mm se t ≥ 6,3 mm, salvo reforço especificado neste último caso. "
        "As referências de borda abaixo pressupõem a peça mais fina e dependem da posição real do filete.",
    )
    pernas = [
        ("Mesas do pilar", "dm", p.dm, min(a.tf, v.tf)),
        ("Alma do pilar", "da", p.da, min(a.tw, v.tf)),
    ]
    if p.enrijecer:
        pernas.append(("Enrijecedores", "de", p.de, min(p.t, v.tw, v.tf)))
    for nome, chave, dw, esp in pernas:
        par = _par(doc, depois=2)
        _run(par, nome + ". ", forte=True)
        _run(
            par,
            f"Perna de {_n(dw)} mm. Mínimo de {_n(r[chave])} mm e referência de borda de {_n(d_borda(esp))} mm.",
        )
    _par(
        doc,
        "Pelo item 6.2.6.2.3, se L < máx(4dw, 40 mm), adota-se no cálculo no máximo L/4 para a perna. "
        f"Cada trecho interno de mesa mede (bf − tw)/2 − r = {_n(r['li'])} mm. Cada trecho de alma mede "
        f"[d − 2(tf + r)]/cos α = {_n(r['la'])} mm.",
        antes=3,
    )
    _par(
        doc,
        f"A folga transversal por lado é (bf,viga − bf,pilar)/2 = {_n(r['sobra'])} mm.",
    )
    if p.enrijecer:
        _par(
            doc,
            f"Para a viga, 5.7.9.5 exige b ≥ bf/3 − tw/2 = {_n(r['bmin'])} mm e "
            f"t ≥ máx(tf/2, b/16) = {_n(r['tmin'])} mm. O espaço até a borda limita b a "
            f"(bf − tw)/2 = {_n(r['bmax'])} mm. Para liberar o raio sem eliminar os cordões, "
            f"{_n(r['cmin'])} mm ≤ c < {_n(r['cmax'])} mm.",
        )


def _termo(parent, texto):
    r = _xml(parent, "m:r")
    _xml(_xml(r, "m:rPr"), "m:nor")
    t = _xml(r, "m:t")
    t.set(qn("xml:space"), "preserve")
    t.text = _limpo(texto)


def _fracao(parent, num, den):
    frac = _xml(parent, "m:f")
    _termo(_xml(frac, "m:num"), num)
    _termo(_xml(frac, "m:den"), den)


def _formula(eq, texto):
    # Índices e expoentes nativos evitam cortes na troca de fonte dos glifos ₚ e ᵥ.
    ultimo = 0
    for match in re.finditer(r"([a-zA-Z]+)([ₚᵥ])|\^\((\d+,\d+)\)", texto):
        indice = match.group(2)
        if indice:
            _termo(eq, texto[ultimo : match.start()])
            sub = _xml(eq, "m:sSub")
            _termo(_xml(sub, "m:e"), match.group(1))
            _termo(_xml(sub, "m:sub"), "p" if indice == "ₚ" else "v")
        else:
            # A base entre parênteses precede imediatamente o expoente.
            trecho = texto[ultimo : match.start()]
            base = trecho.rfind("(")
            if base < 0 or not trecho.endswith(")"):
                continue
            _termo(eq, trecho[:base])
            sup = _xml(eq, "m:sSup")
            _termo(_xml(sup, "m:e"), trecho[base:])
            _termo(_xml(sup, "m:sup"), match.group(3))
        ultimo = match.end()
    if ultimo < len(texto):
        _termo(eq, texto[ultimo:])


def _conta(doc, j):
    par = _par(doc, junto=True, antes=5, depois=1)
    _run(par, j.nome, 12, _AZUL, True)
    if j.ref:
        _run(par, "    " + j.ref, 10, _COR)
    if j.info:
        _run(par, "    Informativo", 10, _TEXTO)
    if j.formula:
        par = _par(doc, junto=True, depois=2)
        eq = _xml(par._p, "m:oMath")
        _formula(eq, j.formula)
    if j.conta:
        _par(doc, j.conta, junto=True, depois=2)
    par = _par(doc, depois=4)
    eq = _xml(par._p, "m:oMath")
    _termo(eq, "U = ")
    _fracao(eq, "Sd", "Rd")
    _termo(eq, " = ")
    un = "" if j.unidade in ("", "–", "-") else " " + j.unidade
    _fracao(eq, _n(j.sd, 5) + un, _n(j.rd, 5) + un)
    _termo(eq, " = ")
    _run(par, _uso(j.u), 12, _ALERTA if j.u > 1 else _AZUL, True)


def _detalhes(doc, p, resultados):
    _hipoteses(doc, p)
    for ordem, res in enumerate(resultados, 1):
        h = doc.add_heading(f"Combinação {ordem} — {_limpo(res.caso.nome)}", 1)
        if ordem > 1:
            h.paragraph_format.page_break_before = True
        _par(doc, "Ações informadas. " + _acoes(res.caso), junto=True)
        for titulo, detalhe in res.passos:
            par = _par(doc)
            _run(par, titulo, 12, _AZUL, True)
            _run(par, "   " + detalhe)
        anterior = None
        for j in res.itens:
            if j.info:
                continue
            if j.grupo and j.grupo != anterior:
                doc.add_heading(_limpo(j.grupo), 2)
            anterior = j.grupo
            _conta(doc, j)
    if any(j.info for res in resultados for j in res.itens):
        h = doc.add_heading("Comparação · Viga sem reforço", 1)
        h.paragraph_format.page_break_before = False
        _par(
            doc,
            "Estes índices mostram como a viga responderia sem as chapas transversais. "
            "A envoltória da ligação com enrijecedores considera os controles da configuração selecionada.",
            junto=True,
        )
        for res in resultados:
            itens = [j for j in res.itens if j.info]
            if itens:
                doc.add_heading(_limpo(res.caso.nome), 2)
                for j in itens:
                    _conta(doc, j)


def gerar(p, resultados, imagem, detalhada=False, projeto="") -> bytes:
    """Exporta a mesma envoltória e os mesmos índices da tela, sem mesclar casos."""
    resultados = tuple(resultados)
    originais = set(p.casos)
    extras = {replace(c, nome=c.nome + " · 45 kN") for c in p.casos if 0 < hypot(c.n, c.v) < 45}
    recebidos = {r.caso for r in resultados}
    if (
        not resultados
        or recebidos != originais | extras
        or len(resultados) != len(recebidos)
        or any(r.entrada != p for r in resultados)
    ):
        raise ValueError("Recalcule todas as combinações antes de emitir a memória.")
    doc = _documento(detalhada)
    doc.add_heading("Topo de pilar W/HP com viga soldada", 0)
    if projeto:
        _par(doc, projeto, 12, _AZUL, junto=True)
    picos = envoltoria(resultados)
    ativos = [par for par in picos if not par[1].info]
    comparativos = [par for par in picos if par[1].info]
    _resumo(doc, p, resultados, ativos, comparativos)
    # Nomes longos se repetiriam em todas as linhas e fragmentariam a tabela.
    rotulos = {}
    if any(len(c.nome) > 17 for c in recebidos):
        for i, c in enumerate(p.casos, 1):
            rotulos[c.nome] = f"C{i}"
            rotulos[c.nome + " · 45 kN"] = f"C{i} · 45 kN"
    _dados(doc, p, imagem, bool(recebidos - originais), rotulos)
    _picos(doc, resultados, ativos, rotulos)
    if detalhada:
        _detalhes(doc, p, resultados)
    saida = BytesIO()
    doc.save(saida)
    return saida.getvalue()

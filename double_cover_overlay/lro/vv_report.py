"""Memórias editáveis da ligação viga–viga com chapa central e duas talas."""

from io import BytesIO
from math import hypot

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor

from .dc_guidance import EXPOSURE, inward, span
from .dc_report_summary import _flag, _format, _start, design_cases
from .double_cover import ASSEMBLY_NOTE, NBR
from .double_cover_report import equation as common_equation
from .double_cover_transfer_presentation import ratio_text
from .models import BOLTS, DIAMETERS, KGF, STEELS
from .report import _math, decimal_text, frac, group, number, sub, table
from .vv import evaluate, welds
from .vv_drawing import image_bytes

_ALERTS = {
    "interference": "Interferência",
    "noncompliance": "Detalhamento",
    "extrapolation": "Limite de aplicação",
    "pending": "A confirmar",
}
_SHARED = (
    "dc_bolt_",
    "dc_bearing_",
    "dc_block_",
    "dc_yield_",
    "dc_net_",
    "dc_stability_",
)


def _document(c, detailed):
    doc = Document()
    section = doc.sections[0]
    section.page_width, section.page_height = Inches(8.27), Inches(11.69)
    section.left_margin = section.right_margin = Inches(0.65)
    section.top_margin = section.bottom_margin = Inches(0.60)
    for name in ("Normal", "Title", "Heading 1", "Heading 2"):
        style = doc.styles[name]
        style.font.name = "Arial"
        for border in style.element.xpath(".//w:pBdr"):
            border.getparent().remove(border)
    doc.styles["Normal"].font.size = Pt(9.5)
    doc.styles["Normal"].paragraph_format.space_after = Pt(4)
    _format(doc, detailed)
    header = section.header.paragraphs[0]
    header.runs[0].text = "LRO LIGAÇÕES   /   VIGA–VIGA   /   DUAS TALAS   R01\t"
    doc.core_properties.title = "Ligação viga–viga com duas talas"
    doc.core_properties.subject = (
        c.project or "Chapa central soldada à alma da viga principal"
    )
    doc.core_properties.author = "LRO Soluções de Engenharia LTDA."
    return doc


def _dimension(value):
    # Retain fractional stock dimensions such as 7.9375 mm.
    return decimal_text(f"{value:.10g}")


def _component(row):
    key = row.id
    for prefix in ("dc_bolt_", "vv_support_", "vv_cope_", "vv_stiffener_"):
        if key.startswith(prefix):
            return prefix
    if key.startswith(_SHARED):
        for suffix, name in (
            ("_cover", "Duas talas"),
            ("_beam", "Alma da apoiada"),
            ("_fin", "Chapa central"),
            ("_root", "Chapa central"),
        ):
            if key.endswith(suffix):
                return name
    return key


def _critical(r):
    # Keep the exact row, including its simultaneous effects and case.
    groups = {}
    for i, row in enumerate(r.checks, 1):
        if not row.applicable:
            continue
        key = _component(row)
        if key not in groups or row.ratio > groups[key][1].ratio:
            groups[key] = (i, row)
    return sorted(groups.values(), key=lambda pair: pair[1].ratio, reverse=True)


def _result_table(doc, r, checks, compare=False):
    actual = {row.id: row for row in r.actual}
    headers = ["Nº", "Verificação", "Sd", "Rd", "Unid."]
    widths = [0.38, 2.55, 0.71, 0.71, 0.53]
    if compare:
        headers.append("η inicial")
        widths.append(0.65)
    headers.extend(["η final" if compare else "η", "Resultado"])
    widths.extend([0.65, 1.31])
    values = []
    for i, row in checks:
        factor, unit = {"N": (1000, "kN"), "Nmm": (1e6, "kN·m")}.get(
            row.unit, (1, row.unit)
        )
        values.append(
            [
                f"{i:02d}",
                row.name,
                number(row.demand / factor),
                number(row.resistance / factor),
                unit,
                *([ratio_text(actual[row.id].ratio)] if compare else []),
                ratio_text(row.ratio),
                row.outcome if row.applicable else "Sem solicitação",
            ]
        )
    t = table(doc, headers, values, widths)
    for num, (_, row) in enumerate(checks, 1):
        if not row.passed:
            for cell in t.rows[num].cells[-2:]:
                for run in cell.paragraphs[0].runs:
                    run.bold = True
                    run.font.color.rgb = RGBColor.from_string("923719")
    return t


def _opening(doc, c, r, critical, alerts):
    doc.add_paragraph("Ligação viga–viga com duas talas", style="Title")
    if c.project:
        doc.add_paragraph(c.project)
    doc.add_paragraph().add_run(
        f"Apoiada   {c.beam.name}      →      Principal   {c.support.name}"
    ).bold = True
    worst = r.governing
    title = doc.add_paragraph().add_run(
        r.status + "    ·    η = " + ratio_text(worst.ratio)
    )
    title.bold = True
    title.font.color.rgb = RGBColor.from_string("203B52" if worst.passed else "923719")
    ref = next(i for i, check in critical if check.id == worst.id)
    doc.add_paragraph(f"{ref:02d}    {worst.name}    ·    {worst.case}")
    doc.add_paragraph(worst.reference).runs[0].font.size = Pt(8)
    if r.resistance_failures and worst not in r.resistance_failures:
        failed = max(r.resistance_failures, key=lambda row: row.ratio)
        _flag(
            doc,
            f"Falha de resistência em {failed.name}    ·    η = {ratio_text(failed.ratio)}",
        )
    if not c.norm_minimum:
        _flag(doc, "Modo de comparação. Conferência do mínimo de 45 kN desativada.")
    if alerts:
        first = alerts[0]
        _flag(doc, _ALERTS[first.severity] + "   ·   " + decimal_text(first.text))
        if len(alerts) > 1:
            doc.add_paragraph(
                f"Há {len(alerts)} pontos a revisar. Consulte as condições de aplicação."
            )
    if r.calculation_note:
        doc.add_paragraph(r.calculation_note)
    doc.add_paragraph("Esforços de cálculo no meio da folga", style="Heading 1")
    values = []
    for source, label in design_cases(r):
        a = r.geometry[source]
        values.append(
            [
                label,
                number(a["N"] / KGF),
                number(a["V"] / KGF),
                number(a["N"] / 1000),
                number(a["V"] / 1000),
                number(hypot(a["N"], a["V"]) / 1000),
                number(a["M"] / 1e6),
            ]
        )
    table(
        doc,
        ["Caso", "N (kgf)", "V (kgf)", "N (kN)", "V (kN)", "F (kN)", "M local (kN·m)"],
        values,
        [1.3, 0.91, 0.91, 0.82, 0.82, 0.8, 1.36],
    )
    doc.add_paragraph(
        "N positivo indica tração e N negativo indica compressão. V positivo para cima. "
        "F é a resultante de N e V. O momento local atua na face da alma da principal."
    )
    _math(
        doc,
        group(
            sub("M", "local"),
            " = V (",
            sub("L", "chapa"),
            " + g/2) = V × ",
            _dimension(c.pin_x),
            " mm",
        ),
    )
    if r.minimum_factor > 1:
        doc.add_paragraph(
            "O mínimo de 45 kN multiplica N e V pelo mesmo fator de "
            + number(r.minimum_factor)
            + ", preservando a direção e o sentido."
        )
    doc.add_paragraph("Verificações governantes", style="Heading 1")
    _result_table(doc, r, critical, r.minimum_factor > 1)
    doc.add_paragraph(
        "Sd e Rd correspondem à solicitação e à resistência do caso final. Nas interações, "
        "Sd é o índice calculado e Rd é o limite unitário. A comparação de η com 1,00 usa os "
        "valores sem arredondamento. A numeração remete à memória detalhada."
    )


def _profile(profile):
    d = _dimension
    return (
        f"d = {d(profile.d)}, bf = {d(profile.bf)}, tw = {d(profile.tw)}, "
        f"tf = {d(profile.tf)}, altura livre = {d(profile.clear)}"
    )


def _geometry(doc, c, r):
    _start(doc, "Geometria e materiais")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    image = p.add_run().add_picture(BytesIO(image_bytes(c)), width=Inches(6.84))
    if image.height > Inches(3.80):
        image.width = int(image.width * Inches(3.80) / image.height)
        image.height = Inches(3.80)
    doc.add_paragraph(
        "Vigas a 90°. A chapa central fica a meia altura da apoiada. As duas talas são "
        "centradas na folga entre a chapa e a viga. Croqui para conferência, sem valor de fabricação."
    )
    d = _dimension
    dia = next((key for key, val in DIAMETERS.items() if val == c.db), "")
    thread = "com rosca" if c.threads else "sem rosca"
    rows = [
        ("Viga apoiada", _profile(c.beam), c.beam_steel),
        ("Viga principal", _profile(c.support), c.support_steel),
        (
            "Desnível",
            "Topo da apoiada em relação ao da principal, positivo para baixo",
            d(c.offset) + " mm",
        ),
        ("Chapa central", f"{d(c.fin_length)} × {d(c.hp)} × {d(c.fin_t)}", c.fin_steel),
        (
            "Duas talas",
            f"{d(c.cover_length)} × {d(c.hp)} × {d(c.cover_t)} por tala",
            c.cover_steel,
        ),
        (
            "Parafusos",
            f"2 × {c.n} unidades Ø{dia} ({d(c.db)} mm), corte duplo {thread}",
            c.bolt,
        ),
        (
            "Furos padrão",
            f"Ø = {d(c.dh)}, dedução líquida = {d(c.dh_net)}",
            "Broca" if c.drilled else "Acréscimo de 2 mm",
        ),
        (
            "Furação",
            f"Passo = {d(c.pitch)}, borda horizontal = {d(c.edge_x)}, vertical = {d(c.edge_v)}",
            f"Folga g = {d(c.gap)} mm",
        ),
        (
            "Chapa–principal",
            f"Dois filetes verticais, perna w = {d(c.weld_web)}",
            f"fw = {d(c.fw)} MPa",
        ),
    ]
    if c.cope_top or c.cope_bottom:
        rows.append(
            (
                "Recortes",
                f"Superior = {d(c.cope_top)}, inferior = {d(c.cope_bottom)}, comprimento = {d(c.cope_length)}",
                f"Raio = {d(c.cope_r)} mm",
            )
        )
    else:
        rows.append(("Recortes", "Viga apoiada sem recortes", "—"))
    if c.stiffener_t:
        rows.append(
            (
                "Enrijecedor oposto",
                f"t = {d(c.stiffener_t)}, alívio = {d(c.corner_clip)}, perna w = {d(c.weld_stiffener_column)}",
                c.stiffener_steel,
            )
        )
    else:
        rows.append(("Enrijecedor oposto", "Sem enrijecedor", "—"))
    shim = "Sem calços"
    if c.shim_each:
        shim = f"Dois calços de {d(c.shim_each)} mm no lado da {c.shim_side}"
    elif c.shim_mode == "fit":
        shim += f". Diferença de {d(c.thickness_difference)} mm, tolerância de {d(c.fit_tolerance)} mm"
    rows.append(("Ajuste", shim, "Sem crédito resistente"))
    if c.N > 0:
        rows.append(
            (
                "Viga principal",
                "Distância longitudinal à extremidade da principal",
                d(c.end_distance) + " mm" if c.end_distance else "Não informada",
            )
        )
    table(
        doc,
        ["Componente", "Dimensões em mm", "Material / critério"],
        rows,
        [1.4, 3.72, 1.85],
    )
    doc.add_paragraph("Montagem", style="Heading 2")
    doc.add_paragraph(
        f"Folga de montagem de {d(c.clearance)} mm. Raio de ferramenta informado de {d(c.tool_radius)} mm. "
        f"Raio adotado de {number(inward(c.access_radius))} mm, considerando a ferragem de referência."
    )
    limits = r.geometry["limits"]
    doc.add_paragraph(
        f"Faixas individuais com as demais cotas mantidas. Passo vertical — {span(*limits['pitch'])}. "
        f"Borda horizontal — {span(*limits['horizontal'])}. Borda vertical — {span(*limits['vertical'])}. "
        f"{EXPOSURE[c.spacing_class]}. NBR 8800, 6.3.9 a 6.3.12."
    )


def _scope(doc, c, r, alerts, critical, detailed):
    _start(doc, "Condições de aplicação")
    if alerts:
        doc.add_paragraph("Pontos a revisar", style="Heading 2")
        for issue in alerts:
            p = doc.add_paragraph()
            p.add_run(_ALERTS[issue.severity] + "   ·   ").bold = True
            p.add_run(decimal_text(issue.text))
            if issue.reference:
                p.add_run(" [" + issue.reference + "]").font.size = Pt(8)
    if not detailed:
        selected = {x.id for _, x in critical}
        others = [
            (i, row)
            for i, row in enumerate(r.checks, 1)
            if not row.passed and row.id not in selected
        ]
        if others:
            doc.add_paragraph("Outros limites excedidos", style="Heading 2")
            _result_table(doc, r, others)
    doc.add_paragraph("Transferência de esforços", style="Heading 2")
    doc.add_paragraph(
        "As ações informadas já são de cálculo. Cada grupo de parafusos transmite a totalidade "
        "de N e V. As duas talas simétricas dividem a força em partes iguais. A chapa central "
        "transfere as ações à alma da principal pelos dois filetes verticais."
    )
    _math(
        doc,
        group(
            sub("e", "g"),
            " = ",
            sub("e", "x"),
            " + g/2 = ",
            _dimension(c.group_e),
            " mm,    ",
            sub("M", "chapa"),
            " = V ",
            sub("e", "g"),
            ",     ",
            sub("M", "apoiada"),
            " = −V ",
            sub("e", "g"),
        ),
    )
    a = r.geometry["actions"]
    doc.add_paragraph(
        f"No caso final, V = {number(a['V'] / 1000)} kN gera momentos de "
        f"{number(a['bolt_groups']['fin']['moment'] / 1e6)} kN·m no grupo da chapa e "
        f"{number(a['bolt_groups']['beam']['moment'] / 1e6)} kN·m no da apoiada. "
        f"Na face da alma da principal o momento é {number(a['M'] / 1e6)} kN·m."
    )
    doc.add_paragraph("Soldas de filete", style="Heading 2")
    table(
        doc,
        ["Junta", "Espessuras (mm)", "Perna (mm)", "L útil (mm)"],
        [
            (
                label,
                _dimension(t) + " / " + _dimension(b),
                _dimension(w),
                _dimension(length),
            )
            for label, w, t, b, length in welds(c)
        ],
        [2.55, 1.85, 1.3, 1.27],
    )
    doc.add_paragraph("Premissas e limites", style="Heading 2")
    if c.N > 0:
        doc.add_paragraph(
            "A avaliação da plastificação local sob a parcela de tração isolada depende da distância "
            "longitudinal livre de cada lado da chapa até a extremidade da principal."
        )
    notes = dict.fromkeys(
        i.text for i in r.issues if i.severity == "excluded" and i.text != ASSEMBLY_NOTE
    )
    for note in notes:
        doc.add_paragraph(decimal_text(note))
    doc.add_paragraph(ASSEMBLY_NOTE)
    if c.notes:
        doc.add_paragraph("Observações do projeto", style="Heading 2")
        doc.add_paragraph(c.notes)
    doc.add_paragraph("Resistências dos materiais", style="Heading 2")
    names = [c.beam_steel, c.support_steel, c.fin_steel, c.cover_steel]
    if c.stiffener_t:
        names.append(c.stiffener_steel)
    table(
        doc,
        ["Aço", "fy (MPa)", "fu (MPa)"],
        [(s, number(STEELS[s].fy), number(STEELS[s].fu)) for s in dict.fromkeys(names)],
        [3.47, 1.74, 1.75],
    )
    doc.add_paragraph(
        f"Parafusos {c.bolt} com fub = {_dimension(BOLTS[c.bolt])} MPa. "
        f"Metal de solda com fw = {_dimension(c.fw)} MPa."
    )
    doc.add_paragraph(
        NBR
        + ", itens 5.3, 5.4, 6.1, 6.2, 6.3 e 6.5. Complementos ANSI/AISC 360-22, F11, "
        "e SCI P358, verificação 10. As referências específicas constam da memória detalhada."
    )


def _bolt_forces(doc, c, actions):
    doc.add_paragraph("Esforços por parafuso no caso final", style="Heading 1")
    doc.add_paragraph(
        "As linhas são numeradas de baixo para cima. A origem de y está no centro do grupo. "
        "O momento de cada grupo tem o sinal indicado no equilíbrio da ligação."
    )
    _math(
        doc,
        group(
            sub("F", "x,i"),
            " = ",
            frac("N", "n"),
            " − ",
            frac(group(sub("M", "g"), sub("y", "i")), "Σ yᵢ²"),
            ",     ",
            sub("F", "y,i"),
            " = ",
            frac("V", "n"),
        ),
    )
    forces = actions["bolt_groups"]
    rows = []
    for i, (a, b) in enumerate(zip(forces["fin"]["forces"], forces["beam"]["forces"])):
        y = (i - (c.n - 1) / 2) * c.pitch
        rows.append(
            [
                str(i + 1),
                number(y),
                *[
                    number(value / 1000)
                    for x, z in (a, b)
                    for value in (x, z, hypot(x, z))
                ],
            ]
        )
    table(
        doc,
        [
            "Linha",
            "y (mm)",
            "Fx chapa",
            "Fy chapa",
            "F chapa",
            "Fx viga",
            "Fy viga",
            "F viga",
        ],
        rows,
        [0.6, 0.76, 0.97, 0.97, 0.93, 0.93, 0.93, 0.87],
    )
    doc.add_paragraph(
        "Forças em kN. F é a resultante de Fx e Fy por parafuso em corte duplo."
    )


def _details(doc, c, r):
    _start(doc, "Quadro completo de verificações")
    doc.add_paragraph(
        "Cada número identifica a mesma verificação no resumo e nas substituições. "
        "O resultado de cada linha é local e depende das premissas indicadas."
    )
    _result_table(doc, r, list(enumerate(r.checks, 1)))
    _bolt_forces(doc, c, r.geometry["actions"])
    doc.add_paragraph("Equações e substituições", style="Heading 1")
    doc.add_paragraph(
        "As substituições usam N, mm e MPa. Os quadros convertem as forças em kN "
        "e os momentos em kN·m. Na entrada, 1 kgf equivale a 9,80665 N."
    )
    doc.add_paragraph(
        "Ag, An e Ae são as áreas bruta, líquida e efetiva. Wg e Wn indicam os módulos "
        "elásticos bruto e líquido. Ab é a área nominal do parafuso e lc é o ligamento livre. "
        "Os fatores kpega e kcalço representam as reduções por pega e enchimento."
    )
    for i, row in enumerate(r.checks, 1):
        start = len(doc.paragraphs)
        h = doc.add_paragraph(
            f"{i:02d}   {row.name}   ·   η = {ratio_text(row.ratio)}", style="Heading 2"
        )
        if not row.passed:
            h.runs[0].font.color.rgb = RGBColor.from_string("923719")
        if row.id.startswith(_SHARED):
            common_equation(doc, row)
        elif row.equation:
            # Word and Writer do not reliably wrap a long linear OMML expression.
            # Keep the interaction and the piecewise nominal moment on distinct lines.
            if row.id == "vv_cope_combined":
                for expression in row.equation.split(". "):
                    _math(doc, group(expression))
            else:
                _math(doc, group(row.equation))
        if row.substitution:
            doc.add_paragraph(decimal_text(row.substitution))
        if row.variables:
            doc.add_paragraph(decimal_text(row.variables))
        p = doc.add_paragraph(row.reference)
        p.paragraph_format.space_after = Pt(8)
        for run in p.runs:
            run.font.size = Pt(8)
            run.font.color.rgb = RGBColor.from_string("37536B")
        for p in doc.paragraphs[start:-1]:
            p.paragraph_format.keep_with_next = True


def create_report(c, r, detailed=False):
    """Export a consistent snapshot even if a prior result was passed by the UI."""
    r = evaluate(c)
    if (
        not r.governing
        or r.numeric_failures
        or any(i.severity == "error" for i in r.issues)
    ):
        raise ValueError(
            "Revise a geometria, as ações e a validade numérica antes de gerar a memória."
        )
    doc = _document(c, detailed)
    critical = _critical(r)
    alerts = [
        i
        for kind in _ALERTS
        for i in r.issues
        if i.severity == kind and not ("45 kN" in i.text and not c.norm_minimum)
    ]
    _opening(doc, c, r, critical, alerts)
    _geometry(doc, c, r)
    _scope(doc, c, r, alerts, critical, detailed)
    if detailed:
        _details(doc, c, r)
    out = BytesIO()
    doc.save(out)
    return out.getvalue()

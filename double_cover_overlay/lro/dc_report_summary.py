"""Shared opening pages for both Word reports, based only on evaluated local checks."""

from math import hypot

from docx.enum.text import WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

from .double_cover import NBR, ASSEMBLY_NOTE
from .double_cover_transfer_presentation import (
    BALANCE_HEADERS,
    balance_rows,
    component_summary,
    ratio_text,
)
from .dc_guidance import inward
from .models import KGF
from .package_identity import PACKAGE_ID
from .report import _math, decimal_text, group, number, sub, table


def _field(paragraph, instruction):
    node = OxmlElement("w:fldSimple")
    node.set(qn("w:instr"), instruction)
    paragraph._p.append(node)


def _format(doc, detailed):
    section = doc.sections[0]
    section.header_distance = section.footer_distance = Pt(18)
    for style, size in [("Title", 18), ("Heading 1", 13), ("Heading 2", 11)]:
        heading = doc.styles[style]
        heading.font.size = Pt(size)
        heading.font.color.rgb = RGBColor.from_string("203B52")
        heading.paragraph_format.space_before = Pt(7 if style != "Title" else 0)
        heading.paragraph_format.space_after = Pt(4)
        heading.paragraph_format.keep_with_next = True
    for idx, (area, text) in enumerate(
        [
            (section.header, "LRO LIGAÇÕES   /   DUAS TALAS"),
            (
                section.footer,
                "LRO Soluções de Engenharia LTDA.     ·     " + PACKAGE_ID,
            ),
        ]
    ):
        p = area.paragraphs[0]
        p.style = "Normal"
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.tab_stops.add_tab_stop(
            section.page_width - section.left_margin - section.right_margin,
            WD_TAB_ALIGNMENT.RIGHT,
        )
        run = p.add_run(text + "\t")
        run.font.size = Pt(8)
        run.font.color.rgb = RGBColor.from_string("37536B")
        if idx == 0:
            p.add_run(
                "MEMÓRIA DETALHADA" if detailed else "MEMÓRIA RESUMIDA"
            ).font.size = Pt(8)
        else:
            p.add_run("Pág. ").font.size = Pt(8)
            _field(p, "PAGE")
            p.add_run(" de ").font.size = Pt(8)
            _field(p, "NUMPAGES")


def _start(doc, text):
    p = doc.add_paragraph(text, style="Heading 1")
    p.paragraph_format.page_break_before = True
    p.paragraph_format.space_before = Pt(0)


def _highlights(result):
    # Each group retains one whole check. Additional failures remain identified below.
    groups = {key: item for key, _, item in component_summary(result)}
    for row in result.checks:
        key = row.id
        if key.startswith(("dc_rib_", "dc_receiver_")):
            continue
        if key.startswith("dc_weld_receiver_"):
            name = "Soldas à coluna"
        elif key.startswith("dc_weld_"):
            name = "Soldas"
        elif key.startswith("dc_base_"):
            name = "Metal-base"
        elif key.startswith("dc_bolt_"):
            name = "Parafusos"
        elif key.endswith("_beam"):
            name = "Alma da viga"
        elif key.endswith("_cover"):
            name = "Duas talas"
        elif key.startswith("dc_bearing_local_"):
            name = "Furos da nervura"
        elif key == "dc_stiffener":
            name = "Horizontais"
        elif key.endswith(("_root", "_fin")):
            name = "Nervura"
        else:
            name = row.name
        if name not in groups or row.ratio > groups[name].ratio:
            groups[name] = row
    return sorted(groups.items(), key=lambda item: item[1].ratio, reverse=True)


def _criterion(name, label):
    if label.startswith("Nervura interna — critério direcional local"):
        return "Contato e rasgamento direcional"
    result = label.removeprefix(name + " · ").removeprefix(name + " — ")
    return (
        result.replace(" — envoltória condicional", "")
        .replace("faixa conectada — ", "")
        .replace(
            "Alma da coluna sob a nervura · faixa transversal",
            "Faixa transversal sob a nervura",
        )
    )


def _flag(doc, text):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.color.rgb = RGBColor.from_string("923719")
    run.bold = True


def design_cases(r):
    if r.minimum_factor > 1:
        return [("actual_actions", "Entrada"), ("actions", "Mínimo de 45 kN")]
    return [("actions", "Entrada")]


def opening(doc, c, r, detailed):
    _format(doc, detailed)
    doc.add_paragraph("Viga na alma da coluna com duas talas", style="Title")
    if c.project:
        doc.add_paragraph(c.project)
    p = doc.add_paragraph()
    p.add_run(c.beam.name + "  →  " + c.support.name).bold = True
    p.add_run(
        "    ·    "
        + (
            "Nervura rente à coluna"
            if c.extension == 0
            else "Projeção adicional de " + number(c.extension) + " mm"
        )
    )
    worst = r.governing
    p = doc.add_paragraph()
    title = p.add_run(r.status + "    ·    η = " + ratio_text(worst.ratio))
    title.bold = True
    title.font.color.rgb = RGBColor.from_string(
        "923719" if not worst.passed else "203B52"
    )
    doc.add_paragraph(worst.name + "   /   " + worst.case)
    if worst.id.startswith("dc_receiver_") and "Governa " in worst.substitution:
        model = worst.substitution.split("Governa ", 1)[1].split(",", 1)[0]
        doc.add_paragraph("Hipótese crítica — " + model + ".")
    if r.resistance_failures and worst not in r.resistance_failures:
        failed = max(r.resistance_failures, key=lambda row: row.ratio)
        _flag(
            doc,
            "Falha de resistência em "
            + failed.name
            + "   ·   η = "
            + ratio_text(failed.ratio),
        )
    if not c.norm_minimum:
        _flag(
            doc,
            "Modo de comparação. Conferência da resistência mínima de 45 kN desativada.",
        )
    for severity in ("interference", "noncompliance", "extrapolation", "pending"):
        issues = [
            i
            for i in r.issues
            if i.severity == severity and not ("45 kN" in i.text and not c.norm_minimum)
        ]
        if issues:
            first = issues[0]
            preview = decimal_text(first.text)
            if first.origin == "assembly_access" and first.severity == "pending":
                preview = (
                    "Acesso axial pendente. Conferir o espaço para inserção e aperto."
                )
            if len(preview) > 210:
                preview = preview.split(". ", 1)[0] + ". Ver condições de aplicação."
            _flag(doc, preview)
    doc.add_paragraph("Esforços de cálculo", style="Heading 1")
    rows = []
    for key, label in design_cases(r):
        a = r.geometry[key]
        rows.append(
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
        rows,
        [1.3, 0.91, 0.91, 0.82, 0.82, 0.8, 1.36],
    )
    up = "cima" if c.internal_fin_perforation else "baixo"
    doc.add_paragraph(
        "N positivo indica tração e N negativo indica compressão. V positivo para "
        + up
        + ". F é a resultante de N e V. O momento local decorre da excentricidade na face da alma."
    )
    if r.minimum_factor > 1:
        doc.add_paragraph(
            "O mínimo de 45 kN amplia N e V pelo mesmo fator de "
            + number(r.minimum_factor)
            + ", mantendo direção e sentido."
        )
    elif c.norm_minimum:
        doc.add_paragraph("A resultante de entrada já atende ao mínimo de 45 kN.")
    doc.add_paragraph("Maior índice por componente", style="Heading 1")
    selected = _highlights(r)
    compare = r.minimum_factor > 1
    headers = (
        ["Componente", "Verificação crítica"]
        + (["η entrada", "η final"] if compare else ["η"])
        + ["Resultado"]
    )
    actual = {row.id: row for row in r.actual}
    values = []
    for name, row in selected:
        ratios = [ratio_text(actual[row.id].ratio)] if compare else []
        outcome = row.outcome if row.applicable else "Sem solicitação"
        values.append(
            [name, _criterion(name, row.name), *ratios, ratio_text(row.ratio), outcome]
        )
    t = table(
        doc,
        headers,
        values,
        [1.37, 2.47, 0.74, 0.72, 1.56] if compare else [1.5, 2.81, 0.8, 1.75],
    )
    for i, (_, row) in enumerate(selected, 1):
        if not row.passed:
            for cell in t.rows[i].cells[-2:]:
                for run in cell.paragraphs[0].runs:
                    run.bold = True
                    run.font.color.rgb = RGBColor.from_string("923719")
    doc.add_paragraph(
        (
            "O índice final considera 45 kN para as verificações de força. "
            if compare
            else ""
        )
        + "O limite é 1,00. A comparação usa os valores sem arredondamento. "
        "A conclusão local depende dos vínculos e das condições de montagem."
    )
    if not detailed and not c.internal_fin_perforation:
        _math(doc, group(sub("M", "col"), " = V (b + u + g/2)"))
    if r.calculation_note:
        doc.add_paragraph(r.calculation_note)


def access(doc, c, r):
    available = r.geometry.get("tool_available")
    doc.add_paragraph("Montagem", style="Heading 2")
    doc.add_paragraph(
        "Folga prevista de "
        + number(c.clearance)
        + " mm. Raio informado de "
        + number(c.tool_radius)
        + " mm. Para o acesso, adota-se o maior raio entre ferramenta e ferragem de referência ("
        + number(inward(c.access_radius))
        + " mm). Conferir a ferragem real."
    )
    if available is not None:
        text = (
            "Espaço axial disponível por lado a partir da tala de "
            + number(inward(available, False))
            + " mm."
        )
        if c.tool_depth:
            text += (
                " Necessário "
                + decimal_text(f"{c.tool_depth:.7g}")
                + " mm. Saldo de "
                + number(available - c.tool_depth)
                + " mm."
            )
        else:
            text += " Falta informar o espaço para inserção e aperto."
        doc.add_paragraph(text)
    elif c.tool_depth:
        doc.add_paragraph(
            "Espaço axial informado de "
            + number(c.tool_depth)
            + " mm. Acesso axial fora da verificação desta geometria."
        )


def conditions(doc, c, r, transfer, detailed):
    # Keep the actual warnings even when the main status is a resistance failure.
    pending = [
        issue
        for issue in r.issues
        if issue.severity
        in ("interference", "noncompliance", "extrapolation", "pending")
        and not (issue.origin == "assembly_access" and issue.severity == "pending")
        and not ("45 kN" in issue.text and not c.norm_minimum)
    ]
    if pending:
        doc.add_paragraph("Pontos a revisar no detalhe", style="Heading 2")
        for issue in pending:
            doc.add_paragraph(decimal_text(issue.text) + " [" + issue.reference + "]")
    if not detailed:
        shown = {row.id for _, row in _highlights(r)}
        more = [x for x in r.checks if x.id not in shown and not x.passed]
        if more:
            doc.add_paragraph("Outros limites excedidos", style="Heading 2")
            for x in more:
                doc.add_paragraph(
                    x.name
                    + "    ·    η = "
                    + ratio_text(x.ratio)
                    + "    ·    "
                    + x.outcome
                )
    if c.notes:
        doc.add_paragraph("Observações do projeto", style="Heading 2")
        doc.add_paragraph(c.notes)
    if transfer and not detailed:
        start = len(doc.paragraphs)
        doc.add_paragraph("Equilíbrio na face da alma da coluna", style="Heading 2")
        _math(doc, group(sub("M", "col"), " = V (b + u + g/2)"))
        for par in doc.paragraphs[start:]:
            par.paragraph_format.keep_with_next = True
        table(
            doc,
            BALANCE_HEADERS,
            balance_rows(transfer),
            [1.3, 0.95, 0.95, 1.0, 1.25, 1.35],
        )
        doc.add_paragraph(
            "As três hipóteses conservam seus esforços simultâneos. O modelo de três bordas "
            "inclui a solda vertical direta. As barras de Euler–Bernoulli e Timoshenko "
            "transferem as ações aos horizontais. Vale o maior índice de cada mecanismo."
        )
    scope = len(doc.paragraphs)
    doc.add_paragraph("Limites de aplicação", style="Heading 2")
    doc.add_paragraph(ASSEMBLY_NOTE)
    doc.add_paragraph(
        "O conjunto exige contenção eficaz da viga. Para perfis soldados, as juntas internas "
        "entre mesa e alma pressupõem penetração total e metal de adição compatível. "
        "Verificar em separado os esforços globais, a interação no painel da coluna e os efeitos "
        "de fadiga, atrito, vibração e carregamento cíclico."
    )
    if transfer and not detailed:
        doc.add_paragraph(
            "Os horizontais opostos ficam sem crédito resistente. Confirmar a rigidez dos apoios "
            "e a influência dos furos na estabilidade da nervura. "
            "As faixas elásticas exigem avaliação complementar da flexão de placa, do empenamento "
            "e das tensões locais junto às soldas e aos furos."
        )
    if not transfer:
        for issue in r.issues:
            if (
                issue.origin == "local_scope"
                and issue.severity == "excluded"
                and issue.text != ASSEMBLY_NOTE
            ):
                doc.add_paragraph(issue.text)
    if not detailed:
        doc.add_paragraph(
            NBR
            + ", itens 5.3, 6.1, 6.2, 6.3 e 6.5. Complemento ANSI/AISC 360-22, F11. "
            "As hipóteses elásticas e os cálculos por componente constam da memória detalhada."
        )
    if transfer:
        for p in doc.paragraphs[scope:-1]:
            p.paragraph_format.keep_with_next = True

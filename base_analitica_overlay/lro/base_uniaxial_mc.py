"""Memórias do Tipo 1. Word e PDF recebem o mesmo desenho e os mesmos resultados da tela."""

import re
from textwrap import wrap

from .base_analitica import fmt
from .base_analitica_mc import pdf, word
from .base_uniaxial import PATHS
from .base_uniaxial_desenho import png

TITLE = "Base W sem enrijecedores · momento no eixo forte"
SCOPE = (
    "O resultado vale para esta combinação e o detalhe adotado. Confirmar a execução da solda de penetração total, "
    "a ancoragem e a armadura do bloco. O projeto da fundação requer verificação própria."
)
CASES = {
    "C1": "compressão centrada",
    "C2": "compressão excêntrica sem tração nas hastes",
    "C3": "compressão excêntrica com tração nas hastes",
    "T1": "tração centrada",
    "T2": "tração excêntrica sem contato",
    "T3": "tração excêntrica com contato",
    "M0": "momento com força axial nula, extensão por equilíbrio",
    "V": "sem axial e sem momento efetivo",
}
SIGNS = "N positivo comprime. M positivo comprime à direita. V positivo atua para a direita, paralelo à alma."


def number(value, digits=3):
    if value is None:
        return "—"
    if value and (abs(value) < 10 ** (-digits) or abs(value) >= 1e6):
        return f"{value:.3e}".replace(".", ",")
    return fmt(value, digits).rstrip("0").rstrip(",")


def ratio(c):
    if c["ratio"] is None:
        return "Sem capacidade"
    if not c["ok"] and c["ratio"] < 1.0005:
        return "> 1,000"
    if 0.9995 <= c["ratio"] < 1:
        return "< 1,000"
    return number(c["ratio"])


def critical(result):
    failed = [c for c in result["checks"] if not c["ok"]]
    if failed:
        return "Limites excedidos · " + ", ".join(c["nome"] for c in failed) + "."
    if result["status"] != "Atende no escopo verificado":
        return ""
    # A pressão nos casos de contato plastificado é imposta pelo método.
    resistant = {
        "plate",
        "tension",
        "shear",
        "lug_plate",
        "lug_shear",
        "lug_cjp",
        "web_cjp",
        "flange_cjp",
        "weld_metal",
        "washer_hole",
    }
    if result["case"] in ("C1", "C2"):
        resistant.add("contact")
    eligible = [c for c in result["checks"] if c["id"] in resistant and c["ratio"]]
    if eligible:
        item = max(eligible, key=lambda c: c["ratio"])
        return f"Verificação resistente crítica · {item['nome']} · {ratio(item)}."
    return ""


def check_table(result):
    rows = [
        (
            c["nome"],
            number(c["sd"]),
            number(c["rd"]),
            c["unit"],
            ratio(c),
            "Sim" if c["ok"] else "Não",
            c["ref"].replace(", Er1:2025", ""),
        )
        for c in result["checks"]
    ]
    return (
        "table",
        [
            "Verificação",
            "Exigido",
            "Disponível",
            "Un.",
            "Índice",
            "Atende",
            "Referência",
        ],
        rows,
        [0.29, 0.12, 0.125, 0.075, 0.10, 0.095, 0.195],
    )


def anchor_table(result):
    rows = [
        (str(i), number(a["x"]), number(a["y"]), number(a["ft"]), number(a["vr"]))
        for i, a in enumerate(result["geometry"]["anchors"], 1)
    ]
    return (
        "table",
        ["Haste", "x (mm)", "y (mm)", "Tração por haste (kN)", "VRd por haste (kN)"],
        rows,
        [0.12, 0.15, 0.15, 0.30, 0.28],
    )


def _rows(data, g):
    def dimensions(*values):
        return " × ".join(number(x, 4) for x in values) + " mm"

    path = data["path"]
    if path == PATHS[1]:
        path += f" · filete de {number(data['weld'])} mm"
    elif path == PATHS[2]:
        path += " · bh × bv × tpv = " + dimensions(
            data["lug_bh"], data["lug_bv"], g["lug_t"]
        )
    return [
        (
            "Ações no topo da placa",
            f"N = {number(data['axial'])} kN   •   M = {number(data['moment'])} kN·m   •   V = {number(data['shear'])} kN",
        ),
        (
            "Pilar",
            f"{data['profile']} · ASTM A572 Gr.50 · d × bf × tw × tf = "
            + dimensions(g["d"], g["bf"], g["tw"], g["tf"]),
        ),
        (
            "Placa L × B × tp",
            dimensions(g["L"], g["B"], g["tp"])
            + f" · {data['plate']} · {data['steel']} · fy = {number(g['fy'])} MPa",
        ),
        (
            "Hastes ASTM A36",
            f"{data['nb']} × {data['bolt']} · Ø {number(g['db'])} mm · h₁ = {g['h1']} mm · h₂ = {g['h2']} mm · a₂ = {g['a2']} mm",
        ),
        (
            "Arruelas nas duas faces",
            dimensions(g["washer_side"], g["washer_side"], g["washer_t"])
            + f" · furo Ø {number(g['washer_hole'])} mm · ASTM A572 Gr.50",
        ),
        (
            "Bloco centrado",
            dimensions(data["block_l"], data["block_b"], data["block_h"])
            + f" · fck = {number(data['fc'])} MPa",
        ),
        (
            "Graute expansivo",
            f"Espessura {g['en']} mm · resistência {number(data['grout_fc'])} MPa",
        ),
        ("Cortante", path),
    ]


def _lines(text):
    # Preserva as sentenças de cálculo antes de quebrar expressões maiores.
    buf = ""
    for part in re.split(r"(?<=\.)\s+|\s+(?=•)", text):
        line = (buf + " " + part).strip()
        if len(line) <= 74:
            buf = line
            continue
        if buf:
            yield buf
        rows = wrap(
            part.removeprefix("• ").strip(),
            width=74,
            break_long_words=False,
            break_on_hyphens=False,
        )
        yield from rows[:-1]
        buf = rows[-1] if rows else ""
    if buf:
        yield buf


def _equations(result):
    """Mantém título, referência e equações de cada etapa na mesma página."""
    groups = []
    for title, expression, substitution, ref in result["equations"]:
        heading = title + " · " + ref
        lines = [*_lines(expression), *_lines(substitution)]
        size = 2 + (len(heading) > 70) + sum(1 + (len(line) > 79) for line in lines)
        groups.append((size, [("h", heading), *(("eq", line) for line in lines)]))
    pages = []
    units = 0
    for size, group in groups:
        if not pages or units + size > 37:
            pages.append([])
            units = 0
        pages[-1].append((size, group))
        units += size
    if len(pages) > 1:
        while len(pages[-2]) > 1 and units < 16:
            size, group = pages[-2].pop()
            pages[-1].insert(0, (size, group))
            units += size
    return [
        [
            ("title", "Desenvolvimento · " + result["case"]),
            *(row for _, group in page for row in group),
        ]
        for page in pages
    ]


def pages(result, short):
    data, g = result["data"], result["geometry"]
    case = result["case"] or "—"
    status = result["status"]
    label = "Resumida" if short else "Detalhada"
    first = [
        ("title", "Base W Tipo 1 · " + label),
        ("p", data["project"] or "Projeto sem identificação"),
        ("p", TITLE + " · ABNT NBR 8800:2024, Er1:2025, seção 6.7."),
        ("h", status + " · caso " + case),
        ("p", SIGNS),
        (
            "table",
            ["Dados de projeto", "Combinação normal de ELU · ações estáticas"],
            _rows(data, g),
            [0.275, 0.725],
        ),
        ("image",),
        ("p", SCOPE),
    ]
    if case in CASES:
        first.insert(4, ("p", CASES[case].capitalize() + "."))
    if caption := critical(result):
        first.insert(-1, ("h", caption))
    second = [
        ("title", "Verificações · " + status),
        (
            "p",
            "O índice compara o valor exigido com o disponível. O atendimento usa os valores sem arredondamento.",
        ),
        check_table(result),
    ]
    if case in ("C3", "T3", "M0") and g["lc"] is not None:
        second.append(
            (
                "p",
                "A pressão de contato é imposta pelo método e fica fora da seleção da verificação crítica.",
            )
        )
    if result["issues"]:
        second.extend(("p", s) for s in result["issues"])
    third = [
        ("title", "Equilíbrio e condições de aplicação"),
        ("h", "Caso " + case + " · " + data["path"]),
        (
            "p",
            (
                f"Momento considerado = {number(g['ME'])} kN·m. Comprimento de contato = {number(g['lc'])} mm. "
                f"Pressão = {number(g['sigma_sd'])} MPa. Resultantes de compressão e tração = {number(g['C'])} e {number(g['T'])} kN."
            ),
        ),
        anchor_table(result),
        (
            "p",
            (
                "Origem no centro da placa. Na planta, x cresce para a direita e y para cima. "
                "VRd por haste aplica-se às arruelas soldadas. O traço indica valor indisponível ou inaplicável."
            ),
        ),
        ("h", "Condições de uso"),
        *(("p", s) for s in result["notes"]),
    ]
    if short:
        # O resumo conserva o resultado de equilíbrio e as premissas específicas.
        first.insert(-1, third[2])
        first.extend(("p", s) for s in result["notes"][1:3])
        second.extend(("p", s) for s in result["notes"][3:])
        return [first, second]
    return [first, second, third, *_equations(result)]


def reports(result, short, picture=None):
    figure = png(result) if picture is None else picture
    layout = pages(result, short)
    return tuple(
        render(None, short, figure, content=layout, title=TITLE, image_width=171)
        for render in (word, pdf)
    )

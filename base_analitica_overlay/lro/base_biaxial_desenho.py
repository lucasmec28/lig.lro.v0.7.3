"""Planta em escala e esquema da ancoragem. Mesma geometria em tela e memória."""

from io import BytesIO

from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, Polygon, Rectangle

from .base_analitica import fmt

INK, DIM, BLUE, ORANGE = "#17354b", "#485e70", "#b4dced", "#c34b18"


def image(case, fmt_out="png"):
    if fmt_out not in ("png", "svg"):
        raise ValueError("Formato de desenho inválido.")
    b, p, r, f, d = (
        case[k] for k in ("base", "profile", "result", "foundation", "inputs")
    )
    detail = case["detail"]
    B, L = b.width, b.length
    x, y = B / 2 - b.edge_x, L / 2 - b.edge_y
    fig = Figure(figsize=(10, 5.6))
    ax = fig.add_axes((0.015, 0.12, 0.54, 0.79))
    ax.set_aspect("equal")
    ax.set_axis_off()
    pad = max(B, L) * 0.102
    ax.set_xlim(-B / 2 - 1.75 * pad, B / 2 + 1.75 * pad)
    ax.set_ylim(-L / 2 - 1.65 * pad, L / 2 + 1.65 * pad)
    fig.text(
        0.283,
        0.943,
        "Planta e contato   /   mm",
        ha="center",
        weight="bold",
        color=INK,
        size=12,
    )
    ax.add_patch(
        Rectangle(
            (-B / 2, -L / 2), B, L, facecolor="#f8fafc", edgecolor=INK, lw=1.4, zorder=1
        )
    )
    if case.get("primary") and r["qmax"] > 0:
        from .base_biaxial_mapa import draw_contact
        draw_contact(ax, case["flex"]["field"], BLUE)
    elif len(r["poly"]) >= 3 and r["qmax"] > 0:
        uv = r["poly"]
        ax.fill(-uv[:, 1] * B / 2, uv[:, 0] * L / 2, color=BLUE, zorder=1.1)
    for y0 in (-p.d / 2, p.d / 2 - p.tf):
        ax.add_patch(Rectangle((-p.bf / 2, y0), p.bf, p.tf, color=INK, zorder=2))
    ax.add_patch(Rectangle((-p.tw / 2, -p.d / 2), p.tw, p.d, color=INK, zorder=2))
    for a, h, off in (("x", B / 2, pad), ("y", L / 2, pad)):
        ax.annotate(
            "+" + a,
            xy=(h + 0.65 * off, 0) if a == "x" else (0, h + 0.65 * off),
            ha="center",
            va="center",
            fontsize=10,
            color=DIM,
        )
        a0 = (h + 0.4 * off, 0) if a == "x" else (0, h + 0.4 * off)
        a1 = (-h, 0) if a == "x" else (0, -h)
        ax.annotate(
            "",
            xy=a0,
            xytext=a1,
            arrowprops={"arrowstyle": "->", "color": DIM, "lw": 0.7, "linestyle": "-."},
            zorder=2.5,
        )

    def dim(a, h, g, label, vertical=False):
        xy = (lambda z, g: (g, z)) if vertical else (lambda z, g: (z, g))
        ax.annotate(
            "",
            xy=xy(a, g),
            xytext=xy(h, g),
            arrowprops={
                "arrowstyle": "|-|",
                "lw": 0.8,
                "color": DIM,
                "shrinkA": 0,
                "shrinkB": 0,
            },
        )
        ax.text(
            *xy((a + h) / 2, g),
            label,
            ha="center",
            va="center",
            size=9.4,
            rotation=90 if vertical else 0,
            color=INK,
            bbox={"fc": "white", "ec": "none", "pad": 2},
        )

    dim(-B / 2, B / 2, -L / 2 - pad, "B = " + fmt(B, 1))
    dim(-L / 2, L / 2, -B / 2 - pad, "L = " + fmt(L, 1), True)
    # Short dimensions use the dimension schedule, avoiding overlapping labels.
    if x > 1.15 * pad:
        dim(-x, x, L / 2 + 1.26 * pad, fmt(2 * x, 1))
    if y > 1.15 * pad:
        dim(-y, y, B / 2 + 1.26 * pad, fmt(2 * y, 1), True)
    for rod in case["patterns"][0]["rods"]:
        xx, yy = rod["x"], rod["y"]
        w = detail["washer_side"]
        color = ORANGE if rod["tension"] > 1e-5 else INK
        ax.add_patch(
            Rectangle(
                (xx - w / 2, yy - w / 2),
                w,
                w,
                fill=False,
                edgecolor=DIM,
                lw=0.85,
                zorder=3,
            )
        )
        ax.add_patch(
            Circle(
                (xx, yy),
                detail["df"] / 2,
                facecolor="white",
                edgecolor=INK,
                lw=0.9,
                zorder=4,
            )
        )
        ax.add_patch(Circle((xx, yy), case["db"] / 2, color=color, zorder=5))
        # Anchor IDs always occupy their own outer quadrants.
        ax.annotate(
            rod["id"],
            (xx, yy),
            xytext=(
                (1 if xx > 0 else -1) * (B / 2 + 0.42 * pad),
                (1 if yy > 0 else -1) * (L / 2 + 0.36 * pad),
            ),
            fontsize=9,
            ha="center",
            va="center",
            color=color,
            weight="bold",
            arrowprops={"arrowstyle": "-", "color": color, "lw": 0.7, "shrinkB": 6},
        )
    fig.legend(
        handles=[
            Line2D([], [], color=BLUE, lw=8, label="Contato")
            if r["qmax"] > 0
            else Line2D([], [], color="white", label="Sem contato"),
            Line2D(
                [],
                [],
                marker="o",
                color=ORANGE,
                linestyle="None",
                label="Haste tracionada",
            ),
        ],
        loc="lower left",
        bbox_to_anchor=(0.095, 0.014),
        ncol=2,
        frameon=False,
        fontsize=9,
    )
    # The vertical scheme deliberately magnifies short layers of grout and plate.
    fig.text(
        0.753,
        0.943,
        "Ancoragem   /   sem escala",
        ha="center",
        weight="bold",
        color=INK,
        size=12,
    )
    sec = fig.add_axes((0.556, 0.095, 0.43, 0.81))
    sec.set_xlim(0, 100)
    sec.set_ylim(0, 100)
    sec.set_axis_off()

    def box(a, h, w, t, c):
        sec.add_patch(Rectangle((a, h), w, t, facecolor=c, edgecolor=INK, lw=1))

    box(2, 32, 49, 37, "#ebf0f4")
    sec.add_patch(
        Polygon([(6, 69), (47, 69), (40, 76), (13, 76)], fc="#bfd2d7", ec=INK, lw=1)
    )
    box(13, 76, 27, 6, BLUE)
    box(23, 42, 5, 52, "#8fa5b3")
    for h in (42, 70, 84):
        box(20, h, 11, 5, INK)
    box(18, 82, 15, 2, INK)

    def leader(h, z, t):
        sec.plot([32, 49, 55], [h, h, z], lw=0.75, color=DIM)
        sec.text(57, z, t, va="center", fontsize=9.5, color=INK)

    leader(84, 93, "Arruela solta")
    leader(79, 83, "Placa de " + fmt(b.plate_t, 1) + " mm")
    leader(72, 73, "Graute de " + fmt(f.grout, 1) + " mm")
    leader(44, 41, "Porca embutida")
    sec.annotate(
        "",
        (10, 69),
        (10, 47),
        arrowprops={"arrowstyle": "<->", "color": DIM, "lw": 0.8},
    )
    sec.plot([9, 22], [47, 47], color=DIM, lw=0.8)
    sec.text(
        56,
        57,
        "h ef = " + fmt(f.embedment, 1) + " mm\nBloco H = " + fmt(f.depth, 1) + " mm",
        fontsize=9.5,
        color=INK,
        va="center",
    )
    sec.text(
        2,
        24,
        "4 × "
        + d["db"]
        + "   ·   furo Ø"
        + fmt(detail["df"], 1)
        + "   ·   arruela "
        + fmt(detail["washer_side"], 1)
        + " × "
        + fmt(detail["washer_t"], 1),
        fontsize=10,
        color=INK,
        weight="bold",
    )
    sec.text(
        2,
        16,
        "Passos x / y = " + fmt(2 * x, 1) + " / " + fmt(2 * y, 1) + " mm",
        fontsize=10,
        color=INK,
    )
    sec.text(
        2,
        8,
        "Bordas x / y = " + fmt(b.edge_x, 1) + " / " + fmt(b.edge_y, 1) + " mm",
        fontsize=10,
        color=INK,
    )
    buf = BytesIO()
    fig.savefig(buf, format=fmt_out, dpi=174, facecolor="white")
    fig.clear()
    return buf.getvalue()

"""Planta e corte longitudinal da base W com duas linhas externas de hastes."""

from io import BytesIO

from matplotlib.figure import Figure
from matplotlib.patches import Circle, Polygon, Rectangle

from .base_analitica import fmt
from .base_uniaxial import PATHS

INK = "#143a4d"
DIM = "#4c6774"
TEAL = "#057d80"
ORANGE = "#b44914"
PAPER = "#ffffff"


def _mm(value):
    return fmt(value, 2).rstrip("0").rstrip(",")


def png(result):
    """Usa as coordenadas e as trações por haste da combinação em tela."""
    data, g = result["data"], result["geometry"]
    fig = Figure(figsize=(12, 6.6), facecolor=PAPER)
    ax = fig.add_axes((0, 0, 1, 1), xlim=(0, 1200), ylim=(0, 660))
    ax.set_axis_off()

    def line(x1, y1, x2, y2, color=DIM, lw=0.85, ls="-"):
        ax.plot([x1, x2], [y1, y2], color=color, lw=lw, ls=ls, zorder=2)

    def rect(x, y, w, h, fill, edge=INK, lw=1):
        ax.add_patch(Rectangle((x, y), w, h, facecolor=fill, edgecolor=edge, lw=lw))

    def text(x, y, label, size=12, color=INK, bold=False, angle=0):
        ax.text(
            x,
            y,
            label,
            fontsize=size,
            color=color,
            weight="bold" if bold else "normal",
            va="center",
            ha="center",
            rotation=angle,
            parse_math=False,
        )

    def dim(start, end, edge, offset, label, vertical=False):
        pos = edge + offset
        step = 1 if offset > 0 else -1

        def stroke(a, b, c, d):
            line(*((b, a, d, c) if vertical else (a, b, c, d)), lw=0.7)

        stroke(start, pos, end, pos)
        for x in (start, end):
            stroke(x, edge + 3 * step, x, pos + 6 * step)
            stroke(x - 4, pos - 4, x + 4, pos + 4)
        mid = (start + end) / 2
        if vertical:
            text(pos + 14 * step, mid, label, 11, DIM, angle=90)
        else:
            text(mid, pos + 14 * step, label, 11, DIM)

    L, B = g["L"], g["B"]
    case = result["case"] or "—"
    text(339, 630, "Planta · " + data["profile"], 15, bold=True)
    text(937, 630, "Corte na direção da alma · " + case, 15, bold=True)
    line(24, 603, 1176, 603, lw=1.2)
    line(680, 582, 680, 115, color="#c4d4dc")
    text(
        340, 580, f"Placa {_mm(L)} × {_mm(B)} × {_mm(g['tp'])} mm   |   {data['steel']}"
    )
    text(
        938,
        580,
        f"Bloco {_mm(data['block_l'])} × {_mm(data['block_b'])} × {_mm(data['block_h'])} mm",
    )
    # Escalas independentes. A planta também enquadra mesas que extrapolem a placa.
    cx, cy = 340, 350
    s = min(515 / L, 323 / max(B, g["bf"]))
    x0, x1 = cx - L * s / 2, cx + L * s / 2
    y0, y1 = cy - B * s / 2, cy + B * s / 2
    a = g["a"] * s
    rect(x0, y0, L * s, B * s, "#f4f8fa")
    lc = g["lc"]
    if lc:
        start = x1 - lc * s if g["ME"] > 0 else x0
        rect(start, y0, lc * s, B * s, "#b9e5df", TEAL)
    d, bf, tf, tw = [s * g[key] for key in ("d", "bf", "tf", "tw")]
    rect(cx - d / 2 + tf, cy - tw / 2, d - 2 * tf, tw, INK)
    for edge in (cx - d / 2, cx + d / 2 - tf):
        rect(edge, cy - bf / 2, tf, bf, INK)
    line(cx, y0 - 6, cx, y1 + 6, ls="-.")
    line(x0 - 6, cy, x1 + 6, cy, ls="-.")
    side = g["washer_side"] * s
    for rod in g["anchors"]:
        x, y = cx + s * rod["x"], cy + s * rod["y"]
        color = ORANGE if rod["ft"] else DIM
        rect(
            x - side / 2,
            y - side / 2,
            side,
            side,
            "#fff2e5" if rod["ft"] else PAPER,
            color,
        )
        ax.add_patch(
            Circle(
                (x, y),
                s * g["df"] / 2,
                facecolor=PAPER,
                edgecolor=color,
                ls="--",
                lw=0.8,
            )
        )
        ax.add_patch(Circle((x, y), s * g["db"] / 2, facecolor=color, edgecolor=color))
    dim(x0, x1, y1, 27, "ℓx = " + _mm(L))
    dim(y0, y1, x1, 26, "ℓy = " + _mm(B), True)
    dim(cx - a, cx + a, y0, -28, "2a = " + _mm(2 * g["a"]))
    span = (B / 2 - g["a1"]) * s
    count = data["nb"] // 2 - 1
    dim(
        cy - span,
        cy + span,
        x0,
        -26,
        (f"{count} × " if count > 1 else "") + _mm(g["a2"]),
        True,
    )
    text(
        340,
        112,
        f"{data['nb']} hastes Ø {data['bolt']}   |   furo Ø {_mm(g['df'])}   |   borda a₁ = {_mm(g['a1'])}",
    )
    # Corte por uma linha de chumbadores, com a chave projetada na vista.
    key = data["path"] == PATHS[2]
    en, tp, h1, h2 = (g[k] for k in ("en", "tp", "h1", "h2"))
    bh, bl = data["block_h"], data["block_l"]
    top = max(h2 + 40, en + tp + d / s * 0.32)
    depth = max(bh, h1, data["lug_bv"] - en if key else 0)
    k = min(336 / max(bl, L + 2 * en, g["lug_t"] if key else 0), 358 / (top + depth))
    X, Y = 939, 350 + 0.5 * (depth - top) * k
    lo, hi = X - L * k / 2, X + L * k / 2
    bed, cap = Y + en * k, Y + (en + tp) * k
    rect(X - bl * k / 2, Y - bh * k, bl * k, bh * k, "#e1e9ed", DIM)
    ax.add_patch(
        Polygon(
            [(lo - en * k, Y), (lo, bed), (hi, bed), (hi + en * k, Y)],
            facecolor="#e0d7b5",
            edgecolor=DIM,
        )
    )
    if key:
        rect(
            X - k * g["lug_t"] / 2,
            bed - k * data["lug_bv"],
            k * g["lug_t"],
            k * data["lug_bv"],
            INK,
        )
    rect(lo, bed, k * L, k * tp, "#87acbe")
    rect(X - g["d"] * k / 2, cap, g["d"] * k, Y + top * k - cap, "#d9e7ec")
    for edge in [X - g["d"] * k / 2, X + g["d"] * k / 2 - g["tf"] * k]:
        rect(edge, cap, g["tf"] * k, Y + top * k - cap, INK)
    wt, ws, r = g["washer_t"] * k, g["washer_side"] * k, g["db"] * k
    for side_sign in (-1, 1):
        x = X + side_sign * g["a"] * k
        rect(x - r / 2, Y - h1 * k, r, (h1 + h2) * k, DIM)
        for z in [cap, bed - wt]:
            rect(x - ws / 2, z, ws, wt, INK)
        height, width = g["nut_h"] * k, g["nut_width"] * k
        for z in [
            cap + wt,
            cap + wt + height,
            bed - wt - height,
            Y - h1 * k + r * 0.45,
        ]:
            rect(x - width / 2, z, width, height, "#8ba4af")
    dim(
        Y - h1 * k,
        Y,
        X - g["a"] * k,
        -(X - g["a"] * k - min(lo - en * k, X - bl * k / 2) + 27),
        "h₁ = " + _mm(h1),
        True,
    )
    dim(Y - bh * k, Y, X + bl * k / 2, 27, "Ab = " + _mm(bh), True)
    if key:
        caption = f"Chave em projeção · {_mm(data['lug_bh'])} × {_mm(data['lug_bv'])} × {_mm(g['lug_t'])} mm"
    elif data["path"] == PATHS[1]:
        caption = f"Arruelas superiores · filete de {_mm(data['weld'])} mm"
    else:
        caption = "Transferência de V por atrito"
    text(937, 112, caption)
    line(24, 89, 1176, 89, lw=1)
    if lc is None:
        text(340, 60, "Contato e tração sem resultado", 12, ORANGE, True)
    else:
        text(169, 60, "Contato ℓc = " + _mm(lc) + " mm", 11, TEAL, True)
        text(
            504, 60, "Tração máx. por haste = " + fmt(g["ft"]) + " kN", 11, ORANGE, True
        )
    text(937, 60, f"Graute {_mm(en)} mm   |   h₂ = {_mm(h2)} mm")
    text(
        600,
        24,
        "Cotas em mm · escalas independentes · esquema para conferência · armaduras omitidas",
        10,
        DIM,
    )
    out = BytesIO()
    fig.savefig(out, format="png", dpi=165)
    return out.getvalue()

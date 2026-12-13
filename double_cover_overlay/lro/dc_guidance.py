"""Individual detailing ranges for a symmetric double-cover joint, in mm.

Each range holds the other inputs constant. Only the explicit simultaneous
alternative is a complete trial fit. No strength inference or automatic edits.
"""

from dataclasses import replace
from math import ceil, floor, isfinite

EPS = 1e-9
EDGE = {12.7: 19, 15.875: 22, 19.05: 25, 22.225: 28, 25.4: 32, 28.575: 38, 31.75: 41}
EXPOSURE = {
    "a": "Pintado ou sem exposição à corrosão",
    "b": "Aço resistente à corrosão sem pintura, exposto à atmosfera corrosiva",
    "other": "Outra condição ou a confirmar",
}


def spacing_limits(c):
    t = min(c.fin_t, c.cover_t, c.beam.tw)
    pmax = {"a": min(24 * t, 300.0), "b": min(14 * t, 180.0)}.get(c.spacing_class)
    return max(2.7 * c.db, c.dh + c.db), pmax


def edge_limit(t):
    return min(12 * t, 150.0)


def inward(value, minimum=True, step=0.01):
    """Round into a closed interval, never outward onto the failing side."""
    return (
        ceil((value - EPS) / step) if minimum else floor((value + EPS) / step)
    ) * step


def mm(value):
    return f"{value:.2f}".replace(".", ",")


def span(lo, hi):
    lo = inward(lo)
    hi = inward(hi, False)
    if lo > hi + EPS:
        return "Sem faixa compatível"
    if abs(hi - lo) < EPS:
        return mm(lo) + " mm"
    return mm(lo) + " a " + mm(hi) + " mm"


def guide(c):
    from .double_cover import weld_interfaces

    pmin, pmax = spacing_limits(c)
    emin = EDGE[c.db]
    emax = edge_limit(min(c.fin_t, c.cover_t, c.beam.tw))
    vmax = edge_limit(c.cover_t if c.extension == 0 else min(c.cover_t, c.fin_t))
    nr = c.n - 1
    row_height = nr * c.pitch
    radius = c.access_radius
    # The contact assumption of 6.3.10 applies within each vertical group.
    # 2e+g bridges a real gap on the same cover, and must satisfy 6.3.9.
    prox = max(pmin, radius + c.hardware_radius)
    beam_fit = c.beam.clear - 2 * c.clearance
    # Avoid tangency of the cover to the beam root at zero assembly allowance.
    if c.clearance == 0:
        beam_fit = inward(c.beam.clear, False)
        if abs(beam_fit - c.beam.clear) < EPS:
            beam_fit -= 0.01
    hmax = min(beam_fit, c.root_height - 2 * (c.weld_fin_stiffener + c.clearance))
    hmin = c.beam.d / 2
    bolt_fit = c.beam.clear - 2 * radius
    if c.extension == 0:
        bolt_fit = min(
            bolt_fit,
            c.root_height - 2 * (c.weld_fin_stiffener + radius),
            c.root_height - 2 * emin,
        )
    pitchlo = max(prox, (hmin - 2 * c.edge_v) / nr)
    pitchhi = min((hmax - 2 * c.edge_v) / nr, bolt_fit / nr)
    if pmax is not None:
        pitchhi = min(pitchhi, pmax)
    vlo = max(emin, (hmin - row_height) / 2)
    vhi = min(vmax, (hmax - row_height) / 2)
    xlo = max(emin, (prox - c.gap) / 2)
    xhi = min(emax, (c.fin_length - c.weld_web) / 2, c.fin_length - c.weld_web - radius)
    if c.extension == 0:
        xhi = min(xhi, c.fin_length - emin)
    rootmin = max(
        c.hp + 2 * (c.clearance + c.weld_fin_stiffener),
        2 * c.corner_clip + 4 * c.weld_web,
    )
    if c.extension == 0:
        rootmin = max(
            rootmin, row_height + 2 * max(emin, c.weld_fin_stiffener + radius)
        )
    lower_clip = max(0.0, (c.stiffener_span - c.support.clear) / 2)
    # Respect the strict upper bound used for the model's corner relief.
    model_cap = min(c.projection, c.stiffener_span / 2) / 2
    upper_clip = min(
        inward(model_cap) - 0.01,
        (c.projection - 4 * max(c.weld_fin_stiffener, c.weld_stiffener_column)) / 2,
        (c.stiffener_span - 4 * c.weld_stiffener_column) / 2,
        (c.root_height - 4 * c.weld_web) / 2,
    )
    welds = weld_interfaces(c)
    wlimits = []
    for group in (welds[:1], welds[1:2], welds[2:]):
        wlimits.append(
            (
                max(j["minimum"] for j in group),
                min(min(j["maximum"], j["length"] / 4) for j in group),
            )
        )
    lines = [
        n
        for n in range(2, 13)
        if hmin - EPS <= 2 * c.edge_v + (n - 1) * c.pitch <= hmax + EPS
        and (n - 1) * c.pitch <= bolt_fit + EPS
    ]
    return dict(
        height=(hmin, hmax),
        pitch=(pitchlo, pitchhi),
        step=(pmin, pmax),
        vertical=(vlo, vhi),
        horizontal=(xlo, xhi),
        lines=lines,
        rootmin=rootmin,
        rootmax=row_height + 2 * edge_limit(c.fin_t) if c.extension == 0 else None,
        clip=(lower_clip, upper_clip),
        gap=max(0.1, prox - 2 * c.edge_x),
        welds=wlimits,
    )


def trial_layout(c):
    """Smallest change on a 5 mm layout grid. Confirm with the engine before suggesting."""
    from .double_cover import geometry

    if c.extension != 0 or c.spacing_class not in ("a", "b"):
        return None
    pmin, pmax = spacing_limits(c)
    rad = c.access_radius
    lo = max(pmin, rad + c.hardware_radius)
    emin = EDGE[c.db]
    tmax = edge_limit(c.fin_t)
    maxh = c.beam.clear - 2 * c.clearance
    if (
        maxh < c.beam.d / 2
        or lo > pmax
        or not all(
            isfinite(v) and abs(v) < 1e6
            for v in (
                maxh,
                c.pitch,
                c.edge_v,
                c.edge_x,
                c.root_height,
                c.beam.d,
                c.projection,
                lo,
            )
        )
    ):
        return None
    xlo = max(emin, (lo - c.gap) / 2, c.projection - tmax)
    xhi = min(
        edge_limit(min(c.fin_t, c.cover_t, c.beam.tw)),
        (c.projection - c.weld_web) / 2,
        c.projection - c.weld_web - rad,
        c.projection - emin,
    )
    if xlo > xhi + EPS:
        return None

    def snap(target, low, high):
        if low - EPS <= target <= high + EPS:
            return target
        low5 = inward(low, step=5)
        high5 = inward(high, False, 5)
        if low5 <= high5:
            return min(max(round(target / 5) * 5, low5), high5)
        return inward(low) if inward(low) <= high + EPS else None

    ex = snap(c.edge_x, xlo, xhi)
    if ex is None:
        return None
    candidates = []
    for n in range(2, 13):
        for pitch in sorted(
            {c.pitch, *range(int(inward(lo, step=5)), floor(pmax + EPS) + 1, 5)}
        ):
            if not lo - EPS <= pitch <= pmax + EPS:
                continue
            row = (n - 1) * pitch
            if row > c.beam.clear - 2 * rad + EPS:
                continue
            ev = snap(
                c.edge_v,
                max(emin, (c.beam.d / 2 - row) / 2),
                min(
                    edge_limit(c.cover_t),
                    (maxh - row) / 2,
                    tmax - c.clearance - c.weld_fin_stiffener,
                ),
            )
            if ev is None:
                continue
            lower = max(
                row
                + 2
                * max(
                    ev + c.clearance + c.weld_fin_stiffener,
                    emin,
                    rad + c.weld_fin_stiffener,
                ),
                4 * c.weld_web + 2 * c.corner_clip,
            )
            h = snap(c.root_height, lower, row + 2 * tmax)
            if h is None:
                continue
            cost = (
                abs(n - c.n) * 20
                + abs(pitch - c.pitch)
                + 2 * abs(ev - c.edge_v)
                + 0.1 * abs(h - c.root_height)
                + max(0.0, 3 * c.db - pitch)
            )
            candidates.append((cost, n, pitch, ev, h))
    for _, n, p, ev, h in sorted(candidates)[:25]:
        test = replace(c, n=n, pitch=p, edge_v=ev, edge_x=ex, root_height=h)
        if test == c:
            return None
        issues, _ = geometry(test)
        if not any(
            i.severity in ("interference", "noncompliance", "error", "extrapolation")
            or i.origin == "rib_end_distance"
            for i in issues
        ):
            return test
    return None


def compatible_stock(c):
    """Nearest stocked rib compatible with both selected fillets and the shim policy."""
    from .double_cover import PLATE_STOCK, weld_interfaces
    from .models import STEELS

    steel = STEELS.get(c.fin_steel)
    if not steel or not steel.plate_allowed:
        return None
    for name, t in sorted(
        PLATE_STOCK.items(), key=lambda item: abs(item[1] - c.beam.tw)
    ):
        rib = replace(c, fin_t=t)
        if not steel.plate_min <= t <= steel.plate_max:
            continue
        if rib.thickness_difference > (
            19.0 if c.shim_mode == "automatic" else c.fit_tolerance
        ):
            continue
        if all(j["ok"] for j in weld_interfaces(rib)[:2]):
            return name
    return None

"""Cortes locais nos enrijecedores e na coluna, em N, mm e MPa.

x é a projeção da nervura, y o eixo vertical, z o vão entre mesas. As
resultantes de cada grupo U são transmitidas à coluna. O corte em cada
semivão usa apenas as reações da mesa desse lado e da porção de alma
externa ao corte. O binário de cada segmento é referido ao seu centro.
"""

from math import exp, fsum, hypot, pi, sqrt, tanh

from .models import STEELS

_NBR = "ABNT NBR 8800:2024, versão corrigida 2025, 6.5.1 e 6.5.2"
_ELASTIC = (
    _NBR + ". Faixa elástica suplementar. Torção de Saint-Venant, AISC DG9, "
    "Tabela 4.1 e USAF Stress Analysis Manual, eq. 1-57."
)
_LEVEL = {"top": "superior", "bottom": "inferior"}
_EDGES = {"web": "alma", "flange_negative_z": "mesa z−", "flange_positive_z": "mesa z+"}
_NOTES = [
    (
        "Modelo local por faixas elásticas. Confirmar rigidez dos apoios e estabilidade do conjunto. "
        "A flexão bidimensional, o empenamento impedido e as concentrações nas terminações das soldas "
        "exigem avaliação própria."
    ),
    (
        "Os cortes locais da coluna consideram cada junta isoladamente. Superpor os esforços globais "
        "e conferir a interação das juntas no painel de alma e nas mesas."
    ),
]


def _torsion_modulus(width, thickness):
    """Série de Saint-Venant para o máximo de cisalhamento do retângulo maciço."""
    long, short = max(width, thickness), min(width, thickness)
    ratio = long / short
    odd = range(1, 100, 2)
    # sech(u) via exp(−u) evita overflow em chapas delgadas.
    j_factor = 1 / 3 - 64 / (ratio * pi**5) * fsum(
        tanh(n * pi * ratio / 2) / n**5 for n in odd
    )
    stress_factor = 1 - 8 / pi**2 * fsum(
        2 * exp(-n * pi * ratio / 2) / (1 + exp(-n * pi * ratio)) / n**2 for n in odd
    )
    return long * short**2 * j_factor / stress_factor


def _section(width, thickness, normal, shear, m_out, m_in, torque):
    """Limite superior elástico da seção para um único estado de esforços."""
    area = width * thickness
    sigma = abs(normal) / area + 6 * (abs(m_out) / thickness + abs(m_in) / width) / area
    tau_v = 1.5 * shear / area
    wt = _torsion_modulus(width, thickness)
    tau_t = abs(torque) / wt
    return {
        "vm": hypot(sigma, sqrt(3) * (tau_v + tau_t)),
        "shear": shear / area,
        "values": (
            f"b={width:.3f} mm, t={thickness:.3f} mm, A={area:.3f} mm², Wt={wt:.3f} mm³, "
            f"N={normal:.3f} N, Q={shear:.3f} N, M⊥={m_out:.3f} N·mm, "
            f"M∥={m_in:.3f} N·mm, T={torque:.3f} N·mm, σ={sigma:.3f} MPa, "
            f"τQ={tau_v:.3f} MPa, τT={tau_t:.3f} MPa"
        ),
    }


def _strip_actions(c, web, flange, distance):
    """Corte a d da mesa, com fluxo constante na junta da alma em x = 0."""
    sign = 1 if flange["midpoint_mm"][2] > 0 else -1
    arm = sign * distance
    welded = max(distance - c.corner_clip, 0.0)
    fraction = welded / web["length_mm"]
    wx, wy = web["integrated_Fx_N"] * fraction, web["integrated_Fy_N"] * fraction
    fx, fy = flange["integrated_Fx_N"], flange["integrated_Fy_N"]
    mx = -arm * fy - sign * welded * wy / 2
    my = arm * fx + sign * welded * wx / 2
    tz = flange["local_couple_z_Nmm"] - c.projection * wy / 2
    return fx + wx, fy + wy, mx, my, tz


def _horizontal(c, group):
    """Limites analíticos em cada trecho, sem amostrar a força no centro apenas.

    Entre o fim do alívio e a nervura, Mx e My são quadráticos e todos os
    demais esforços são afins. Os pontos de controle de Bernstein de grau 2
    contêm a curva no seu fecho convexo. A função de tensões é convexa para
    seção constante, portanto o maior valor nos controles limita o trecho.
    No chanfro, usa-se a menor largura e as ações variam linearmente.
    """
    segments = {s["id"]: s for s in group["segments"]}
    web = segments["web"]
    half, clip = c.stiffener_span / 2, c.corner_clip
    for side in ("flange_negative_z", "flange_positive_z"):
        flange = segments[side]
        for start, stop, width in (
            (0.0, clip, c.projection - 2 * clip),
            (clip, half, c.projection),
        ):
            if stop <= start:
                continue
            first, mid, last = (
                _strip_actions(c, web, flange, d)
                for d in (start, (start + stop) / 2, stop)
            )
            # Para o trecho quadrático, subdivisão exata em duas metades.
            # Cada controle fica associado ao trecho que ele limita.
            for left, right, a, b in (
                (first, mid, start, (start + stop) / 2),
                (mid, last, (start + stop) / 2, stop),
            ):
                middle = _strip_actions(c, web, flange, (a + b) / 2)
                ctrl = tuple(
                    2 * m - (lo + hi) / 2 for lo, m, hi in zip(left, middle, right)
                )
                for tag, actions in (
                    ("início", left),
                    ("fim", right),
                    ("limite quadrático", ctrl),
                ):
                    qx, qy, mx, my, tz = actions
                    section = _section(
                        width, c.stiffener_t, 0.0, hypot(qx, qy), mx, my, tz
                    )
                    section["location"] = (
                        f"{_EDGES[side]}, d={a:.2f} a {b:.2f} mm da mesa ({tag}), "
                        f"Qx={qx:.3f} N, Qy={qy:.3f} N"
                    )
                    yield section


def _column_cut(c, seg):
    """Corte horizontal na coluna, com toda a resultante local em um lado.

    Deslocar o ponto da face até o plano médio da alma ou da mesa
    acrescenta e × F ao binário livre, inclusive a torção em torno de y.
    """
    fx, fy, fz = seg["integrated_force_N"]
    mx, my, mz = seg["local_couple_Nmm"]
    if seg["id"] == "web":
        t = c.support.tw
        m_out, m_in, torque = mz + t * fy / 2, mx, my - t * fz / 2
    else:
        t = c.support.tf
        e = t / 2 if seg["id"] == "flange_negative_z" else -t / 2
        m_out, m_in, torque = mx - e * fy, mz, my + e * fx
    return _section(seg["length_mm"], t, fy, hypot(fx, fz), m_out, m_in, torque)


def _envelope(rows, key, label, variants, steel, detail):
    for mode, suffix, resistance, equation, ref in [
        (
            "vm",
            "escoamento elástico",
            steel.fy / 1.10,
            "σ=|N|/A+6|M⊥|/(bt²)+6|M∥|/(tb²), τ=1,5Q/A+|T|/Wt, σeq=√(σ²+3τ²) ≤ fy/γa1",
            _ELASTIC,
        ),
        (
            "shear",
            "corte direto",
            min(0.60 * steel.fy / 1.10, 0.60 * steel.fu / 1.35),
            "Q/A ≤ mín(0,60fy/γa1, 0,60fu/γa2) com Anv=Ag",
            _NBR + " e 6.5.5",
        ),
    ]:
        # Os três campos são calculados separadamente antes da seleção do maior índice.
        envelope = [max(group, key=lambda v: v[mode]) for group in variants]
        worst = max(envelope, key=lambda v: v[mode])
        by_model = ", ".join(
            f"{v['model']} {v[mode] / resistance:.3f}" for v in envelope
        )
        rows.append(
            {
                "id": f"dc_receiver_{key}_{mode}",
                "label": f"{label} · {suffix}",
                "demand": worst[mode],
                "resistance": resistance,
                "unit": "MPa",
                "equation": equation,
                "substitution": (
                    f"η por modelo · {by_model}. Governa {worst['model']}, {worst['location']}. "
                    f"{worst['values']}. Sd={worst[mode]:.3f} MPa, Rd={resistance:.3f} MPa."
                ),
                "reference": ref,
                "detail": detail,
            }
        )


def _web_strip(c, three_group):
    # O fluxo afim tem máximo de norma em uma das extremidades.
    web = next(seg for seg in three_group["segments"] if seg["id"] == "web")
    span, t = c.stiffener_span, c.support.tw
    states = []
    for p in web["endpoint_stresses"]:
        qx, qy = p["qx_N_per_mm"], p["qy_N_per_mm"]
        bending = qx * span / 4
        sigma = 6 * bending / t**2
        tau = hypot(1.5 * qx, qy) / (2 * t)
        states.append(
            (hypot(sigma, sqrt(3) * tau), p["y_mm"], qx, qy, bending, sigma, tau)
        )
    demand, y, qx, qy, bending, sigma, tau = max(states)
    return {
        "id": "dc_receiver_web_fin",
        "label": "Alma da coluna sob a nervura · faixa transversal",
        "demand": demand,
        "resistance": STEELS[c.support_steel].fy / 1.10,
        "unit": "MPa",
        "equation": "m=qx·s/4, σ=6m/tw², τ=√[(1,5qx)²+qy²]/(2tw), σeq=√(σ²+3τ²) ≤ fy/γa1",
        "substitution": (
            f"Três bordas, y={y:.3f} mm, qx={qx:.3f} N/mm, qy={qy:.3f} N/mm, "
            f"s={span:.3f} mm, tw={t:.3f} mm, m={bending:.3f} N·mm/mm, "
            f"σ={sigma:.3f} MPa, τ={tau:.3f} MPa, σeq={demand:.3f} MPa."
        ),
        "reference": _NBR + ". Hipótese suplementar de faixa biapoiada.",
        "detail": (
            "Alma em faixas unitárias entre mesas. Fluxo transversal no meio do vão e fluxo "
            "tangencial de membrana dividido pelas duas metades, projetados no plano médio. "
            "A excentricidade de qy até o plano médio e a torção local associada requerem "
            "verificação própria. As barras biengastadas atribuem reação nula à solda vertical."
        ),
    }


def assess(c, transfer, three_group):
    """Envoltória de faixas locais da geometria retangular, por combinação."""
    if c.extension != 0 or transfer["status"] != "calculated_conditional":
        return [], [
            "O modelo de faixas requer a nervura retangular sem extensão e os três campos de transferência."
        ]
    rows = [_web_strip(c, three_group)]
    labels = {model["id"]: model["label"] for model in transfer["models"]}
    for level, name in _LEVEL.items():
        strips = []
        receivers = {edge: [] for edge in _EDGES}
        for key, groups in transfer["receiver_groups"].items():
            group = groups[level]
            strips.append(
                [dict(section, model=labels[key]) for section in _horizontal(c, group)]
            )
            for seg in group["segments"]:
                cut = _column_cut(c, seg)
                receivers[seg["id"]].append(
                    [dict(cut, model=labels[key], location=_EDGES[seg["id"]])]
                )
        _envelope(
            rows,
            level,
            "Horizontal " + name,
            strips,
            STEELS[c.stiffener_steel],
            "Faixa entre mesas. Integração das reações do grupo U em cada semivão. "
            "No alívio usa-se b reduzida em duas vezes o chanfro. O limite quadrático "
            "envolve o trecho por convexidade. Torção livre e máximos de tensões somados em módulo.",
        )
        for edge, cuts in receivers.items():
            _envelope(
                rows,
                level + "_" + edge,
                f"Coluna · {_EDGES[edge]} · horizontal {name}",
                cuts,
                STEELS[c.support_steel],
                "Corte local da coluna com a largura da solda e a espessura física da peça. "
                "A resultante integral de cada junta é levada a uma única seção adjacente, "
                "com a excentricidade de meia espessura da face até o plano médio.",
            )
    return rows, list(_NOTES)

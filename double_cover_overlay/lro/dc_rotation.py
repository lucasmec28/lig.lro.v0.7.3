"""Rotação relativa no plano da alma, com rótula nominal em g/2.

O critério de rigidez e a capacidade declarada são independentes da cinemática
de corpos rígidos. Distâncias em mm e ângulos de entrada em mrad.
"""

from math import atan2, cos, hypot, pi, sin

from .models import finite_real

NBR = "ABNT NBR 8800:2024, versão corrigida 2025, p. 69"
GEOMETRY = "Cinemática do detalhe em g/2, complementar ao item 6.1.3 da ABNT NBR 8800:2024"


def _sweep(a, b, angle):
    """Acréscimo máximo de a cos φ + b sen φ no intervalo [0, angle]."""
    phi = min(angle, atan2(b, a))
    return b * sin(phi) - 2 * a * sin(phi / 2) ** 2


def assess(c, rotation_mrad, *, stiffness_ratio=0.0, capacity_mrad=0.0):
    """Zero representa um dado externo ausente. Si e θdisp pertencem ao detalhe em análise."""
    for value in (rotation_mrad, stiffness_ratio, capacity_mrad):
        if not finite_real(value) or value < 0:
            raise ValueError(
                "Informe rotação, capacidade de giro e rigidez relativa finitas e não negativas."
            )
    if c.extension != 0:
        return [], ["A análise de giro das duas talas requer nervura rente à face da coluna (u = 0)."]

    rows = []
    notes = []
    if stiffness_ratio:
        rows.append(
            {
                "id": "dc_rot_stiffness",
                "label": "Rigidez relativa para idealização rotulada",
                "demand": stiffness_ratio,
                "resistance": 0.5,
                "unit": "—",
                "equation": "Si Lv / (E Iv) ≤ 0,50",
                "substitution": f"Si Lv / (E Iv) = {stiffness_ratio:.6g}, limite = 0,50",
                "reference": NBR + ", 6.1.2.1",
                "detail": "Relação informada para análise elástica. Si é a rigidez da ligação no ponto de 2/3 do momento resistente "
                "de cálculo da ligação. Iv e Lv são a inércia no plano e o comprimento da viga.",
            }
        )
        if stiffness_ratio > 0.5:
            notes.append(
                "Rigidez acima do limite para rótula pelo item 6.1.2.1. "
                "Rever o vínculo e os momentos transmitidos na análise estrutural."
            )
    else:
        notes.append(
            "Rigidez relativa Si Lv / (E Iv) ausente. O item 6.1.2.3 permite idealização "
            "simplificada para ligações usuais tradicionalmente rotuladas, a critério do "
            "responsável técnico. Confirmar a aplicabilidade a este detalhe."
        )

    if not rotation_mrad:
        notes.append(
            "Giro relativo requerido no apoio ausente. Informar a envoltória em mrad da análise "
            "estrutural para conferir interferências e acomodação do giro."
        )
        return rows, notes
    if capacity_mrad:
        rows.append(
            {
                "id": "dc_rot_capacity",
                "label": "Giro requerido e capacidade de rotação informada",
                "demand": rotation_mrad,
                "resistance": capacity_mrad,
                "unit": "mrad",
                "equation": "|θreq| ≤ θdisp",
                "substitution": f"|θreq| = {rotation_mrad:.6g} mrad, θdisp = {capacity_mrad:.6g} mrad",
                "reference": NBR + ", 6.1.3",
                "detail": "Capacidade fornecida para o detalhe real sob os esforços simultâneos, "
                "considerando o sentido de giro mais desfavorável.",
            }
        )
        if rotation_mrad > capacity_mrad:
            notes.append("A rotação requerida supera a capacidade de giro informada para a ligação.")
    else:
        notes.append(
            "Capacidade de rotação sob carga a demonstrar conforme o item 6.1.3. "
            "As folgas geométricas isoladas não comprovam ductilidade nem rigidez."
        )

    if c.gap <= 0 or c.beam.d <= 0:
        notes.append("Informe altura da viga e folga inicial positivas para conferir o giro.")
        return rows, notes
    theta = rotation_mrad / 1000
    if theta >= pi / 2:
        notes.append("Giro de 90° ou mais fora da cinemática de apoio. Conferir a unidade mrad.")
        return rows, notes

    # O canto da viga atinge o plano x = projeção quando
    # g/2 + (g/2) cos θ - (d/2) sen θ = 0.
    contact = 2000 * atan2(c.gap, c.beam.d)
    remaining = c.gap * cos(theta / 2) ** 2 - c.beam.d * sin(theta) / 2
    rows.append(
        {
            "id": "dc_rot_gap",
            "label": "Giro até o plano frontal da nervura e dos horizontais",
            "demand": rotation_mrad,
            "resistance": contact,
            "unit": "mrad",
            "equation": "θlim = 2 arctan(g/d), gmin = [g(1 + cos θ) − d sen(θ)] / 2",
            "substitution": f"g = {c.gap:.6g} mm, d = {c.beam.d:.6g} mm, θ = {theta:.6g} rad, "
            f"θlim = {contact:.6g} mrad, gmin = {remaining:.6g} mm",
            "reference": GEOMETRY,
            "detail": "Viga rígida em giro puro ao redor do meio da folga. A face frontal é o plano envolvente "
            "do apoio. O afastamento deve permanecer positivo para excluir contato. "
            "Conferir tolerâncias e deslocamentos adicionais no nó real.",
        }
    )
    if rotation_mrad >= contact:
        notes.append(
            "O canto da viga alcança o plano frontal do apoio. Conferir contato físico e "
            "aumentar a folga se necessário para manter a transferência só pelas talas."
        )

    # Em dois furos de igual diâmetro, o eixo da haste pode pertencer a ambos
    # os discos de raio (dh-db)/2 somente se o afastamento dos centros for ≤ dh-db.
    radius = hypot(c.group_e, (c.n - 1) * c.pitch / 2)
    offset = 2 * radius * sin(theta / 4)
    space = c.dh - c.db
    hole_note = (
        f"Furos extremos em ambos os grupos, r = {radius:.4g} mm. "
        f"Com as talas girando θ/2 em g/2, o afastamento entre centros 2r sen(θ/4) "
        f"é {offset:.4g} mm para folga diametral dh − db de {space:.4g} mm. "
    )
    if offset >= space:
        hole_note += (
            "A folga se esgota nesse percurso rígido. Conferir acomodação por deslizamento, "
            "contato e deformação no detalhe sob carga."
        )
        notes.append(hole_note)
    else:
        hole_note += (
            "Sobreposição geométrica de furos ideais com eixo da haste livre. Aperto, "
            "tolerâncias e contato inicial sob carga podem consumir a folga."
        )
    rows[-1]["detail"] += " " + hole_note

    # As duas talas iguais giram juntas por θ/2. O giro relativo é θ/2 tanto
    # em relação à nervura quanto no referencial da viga.
    half_l, half_h = c.cover_length / 2, c.hp / 2
    spaces = (
        ("web", "alma da coluna e filete", half_l, half_h, c.pin_x - c.weld_web),
        ("horizontal", "horizontais e filetes", half_h, half_l, c.root_height / 2 - c.weld_fin_stiffener),
        ("beam", "trecho reto da alma da viga", half_h, half_l, c.beam.clear / 2),
    )
    for code, name, a, b, limit in spaces:
        reserve = limit - a
        if reserve <= 0:
            notes.append(f"Sem folga inicial positiva no envelope tala × {name}. Rever o detalhamento.")
            continue
        growth = _sweep(a, b, theta / 2)
        rows.append(
            {
                "id": "dc_rot_cover_" + code,
                "label": "Giro das talas · " + name,
                "demand": growth,
                "resistance": reserve,
                "unit": "mm",
                "equation": "Δmax = b sen φ − 2a sen²(φ/2), φ = mín(θ/2, arctan(b/a)), folga = limite − a",
                "substitution": f"a = {a:.6g} mm, b = {b:.6g} mm, limite = {limit:.6g} mm, "
                f"θ = {theta:.6g} rad, Δmax = {growth:.6g} mm, folga restante = {reserve - growth:.6g} mm",
                "reference": GEOMETRY,
                "detail": "Envoltória da tala retangular centrada, girando metade do ângulo relativo em torno "
                "de g/2. Projeção máxima durante todo o giro nos dois sentidos. "
                "Este percurso idealizado considera apenas as dimensões nominais.",
            }
        )
        if growth >= reserve:
            notes.append(f"Folga esgotada no envelope tala × {name}. Conferir o percurso de rotação real.")

    return rows, notes

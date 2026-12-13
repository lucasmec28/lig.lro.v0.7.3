"""Viga secundária perpendicular à alma de outra viga. Forças em N, distâncias em mm."""

from dataclasses import asdict, dataclass, fields, replace
from math import hypot, sqrt
from .models import Profile, STEELS, BOLTS, DIAMETERS, Issue, profiles, finite_real
from .double_cover import (
    DoubleCoverResult,
    DoubleCoverCheck,
    ComponentCheck,
    connection_checks,
    compression_capacity,
    fillet_minimum,
    NBR,
)
from .local_checks import coped_section, single_cope_moment, web_shear, elastic_group
from .engine import plate_ltb
from .support_checks import web_yield_lines
from .welded_support_double_angle import hardware_envelope
from .dc_guidance import EDGE, EXPOSURE, EPS, spacing_limits, edge_limit, inward, mm

FAMILY = "Alma de viga · duas talas"
KIND = "beam_web_double_cover"
FIRST = "W360 → W410 · sem recorte"
G1, G2 = 1.1, 1.35


@dataclass(frozen=True)
class BeamPair:
    beam: Profile
    support: Profile
    project: str = "Viga secundária na alma da principal"
    beam_steel: str = "ASTM A572 Gr.50"
    support_steel: str = "ASTM A572 Gr.50"
    fin_steel: str = "ASTM A36"
    cover_steel: str = "ASTM A36"
    stiffener_steel: str = "ASTM A36"
    bolt: str = "ASTM F3125 A325"
    db: float = 19.05
    threads: bool = True
    n: int = 3
    pitch: float = 70.0
    edge_v: float = 40.0
    edge_x: float = 40.0
    gap: float = 10.0
    fin_length: float = 105.0
    fin_t: float = 7.9375
    cover_t: float = 7.9375
    stiffener_t: float = 0.0
    corner_clip: float = 18.0
    weld_web: float = 5.0
    weld_stiffener_column: float = 5.0
    fw: float = 485.0
    clearance: float = 10.0
    tool_radius: float = 24.0
    shim_mode: str = "automatic"
    fit_tolerance: float = 1.0
    drilled: bool = False
    norm_minimum: bool = True
    V: float = 45000.0
    N: float = 0.0
    notes: str = ""
    spacing_class: str = "a"
    offset: float = 0.0
    cope_top: float = 0.0
    cope_bottom: float = 0.0
    cope_length: float = 0.0
    cope_r: float = 12.0
    end_distance: float = 0.0

    @property
    def projection(self):
        return (self.support.bf - self.support.tw) / 2

    @property
    def hp(self):
        return 2 * self.edge_v + (self.n - 1) * self.pitch

    @property
    def plate_top(self):
        return (self.beam.d - self.hp) / 2

    @property
    def dh(self):
        return self.db + (1.5875 if self.db < 25.4 else 3.175)

    @property
    def dh_net(self):
        return self.dh + (0 if self.drilled else 2.0)

    @property
    def pin_x(self):
        return self.fin_length + self.gap / 2

    @property
    def group_e(self):
        return self.edge_x + self.gap / 2

    @property
    def fin_group_x(self):
        return self.fin_length - self.edge_x

    @property
    def cover_start_x(self):
        return self.fin_length - 2 * self.edge_x

    @property
    def internal_fin_perforation(self):
        return False

    @property
    def cover_length(self):
        return 4 * self.edge_x + self.gap

    @property
    def thickness_difference(self):
        return abs(self.fin_t - self.beam.tw)

    @property
    def shim_each(self):
        return self.thickness_difference / 2 if self.shim_mode == "automatic" else 0.0

    @property
    def shim_side(self):
        return (
            "chapa central"
            if self.fin_t < self.beam.tw
            else "viga"
            if self.fin_t > self.beam.tw
            else "nenhum"
        )

    @property
    def hardware_radius(self):
        return hardware_envelope(self.db)["minimum_hardware_radius_mm"]

    @property
    def access_radius(self):
        return max(self.tool_radius, self.hardware_radius)

    @property
    def coped(self):
        return bool(self.cope_top or self.cope_bottom)

    def to_dict(self):
        return dict(
            schema_version=1,
            connection_type=KIND,
            units="N-mm-MPa",
            connection=asdict(self),
        )

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict) or (
            data.get("schema_version"),
            data.get("connection_type"),
            data.get("units"),
        ) != (1, KIND, "N-mm-MPa"):
            raise ValueError("Use o JSON da tala dupla viga–viga em N e mm.")
        d = data.get("connection")
        if not isinstance(d, dict) or set(d) != {f.name for f in fields(cls)}:
            raise ValueError("Campos de projeto incompletos ou desconhecidos.")
        d = d.copy()
        cat = profiles()
        for key in ["beam", "support"]:
            p = d[key]
            if (
                not isinstance(p, dict)
                or not isinstance(p.get("name"), str)
                or p["name"] not in cat
                or asdict(cat[p["name"]]) != p
            ):
                raise ValueError(
                    "Perfil divergente do catálogo. Confira a seção salva."
                )
            d[key] = cat[p["name"]]
        c = cls(**d)
        faults = [i.text for i in geometry(c)[0] if i.severity == "error"]
        if faults:
            raise ValueError(" ".join(faults))
        return c


def presets():
    p = profiles()
    c = BeamPair(p["W 360 x 39,0"], p["W 410 x 38,8"])
    return {
        FIRST: c,
        "W310 → W530 · recorte superior": replace(
            c,
            beam=p["W 310 x 32,7"],
            support=p["W 530 x 82,0"],
            cope_top=40.0,
            cope_length=65.0,
            end_distance=450.0,
            offset=0.0,
            edge_v=35.0,
            pitch=65.0,
            fin_length=95.0,
            V=32000.0,
            N=5000.0,
            project="Recorte superior e tração",
        ),
        "W460 → W460 · dois recortes": replace(
            c,
            beam=p["W 460 x 74,0"],
            support=p["W 460 x 74,0"],
            n=4,
            fin_length=95.0,
            fin_t=9.525,
            stiffener_t=9.525,
            corner_clip=18.0,
            cope_top=40.0,
            cope_bottom=40.0,
            cope_length=75.0,
            V=-80000.0,
            N=-12000.0,
            project="Recorte duplo e enrijecedor oposto",
        ),
    }


def limits(c):
    a = c.offset + c.beam.d / 2
    r = c.access_radius
    R = max((c.support.d - c.support.clear) / 2, c.support.tf)
    free = min(
        c.beam.clear / 2,
        c.beam.d / 2 - max(c.cope_top, c.cope_bottom),
        a - R,
        c.support.d - R - a,
    )
    max_h = 2 * (free - c.clearance)
    low, high = spacing_limits(c)
    emin = EDGE[c.db]
    max_e = min(
        edge_limit(min(c.fin_t, c.cover_t, c.beam.tw)),
        (c.fin_length - c.weld_web - c.clearance) / 2,
        c.fin_length - c.weld_web - r,
    )
    min_e = max(emin, (max(low, r + c.hardware_radius) - c.gap) / 2)
    fin_min = max(2 * c.edge_x + c.weld_web + c.clearance, c.edge_x + r + c.weld_web)
    req_top = R + c.clearance - c.offset
    req_bot = c.offset + c.beam.d - c.support.d + R + c.clearance
    # No flange overlap is possible once the beam tip clears the support flange.
    if (req_top > 0 and not c.cope_top) or (req_bot > 0 and not c.cope_bottom):
        fin_min = max(fin_min, c.projection + c.clearance - c.gap)
    return dict(
        height=max_h,
        pitch=(
            max(low, r + c.hardware_radius),
            min(
                high or float("inf"),
                (max_h - 2 * c.edge_v) / (c.n - 1),
                2 * (free - r) / (c.n - 1),
            ),
        ),
        horizontal=(min_e, max_e),
        vertical=(
            emin,
            min(edge_limit(min(c.cover_t, c.fin_t)), (max_h - (c.n - 1) * c.pitch) / 2),
        ),
        fin_min=fin_min,
        free=free,
        top=req_top,
        bottom=req_bot,
        cope_min=max(
            c.cope_r if c.coped else 0,
            c.projection + c.clearance - c.fin_length - c.gap + c.cope_r,
        ),
        offset=(
            R + c.clearance - c.plate_top,
            c.support.d - R - c.clearance - (c.beam.d + c.hp) / 2,
        ),
    )


def geometry(c):
    issues = []

    def add(level, msg, ref="Geometria e montagem", origin="model"):
        issues.append(Issue(level, msg, ref, origin))

    for field in fields(c):
        x = getattr(c, field.name)
        if field.type is float and (
            not finite_real(x)
            or abs(x) > 1e10
            or (field.name not in ("V", "N", "offset") and x < 0)
        ):
            add("error", "Verifique o valor de " + field.name + ".", origin="data")
        if (field.type is bool and type(x) is not bool) or (
            field.type is str and not isinstance(x, str)
        ):
            add("error", "Tipo inválido para " + field.name + ".", origin="data")
    if issues:
        return issues, {}
    if (
        type(c.n) is not int
        or not 2 <= c.n <= 12
        or c.db not in EDGE
        or c.db not in DIAMETERS.values()
        or c.bolt not in BOLTS
        or c.bolt == "ASTM A307"
        or c.spacing_class not in EXPOSURE
    ):
        add("error", "Confira a classe, o diâmetro, as linhas e a exposição.")
        return issues, {}
    if (
        min(
            c.pitch,
            c.edge_v,
            c.edge_x,
            c.fin_length,
            c.fin_t,
            c.cover_t,
            c.weld_web,
            c.fw,
            c.gap,
            c.tool_radius,
        )
        <= 0
        or c.shim_mode not in ("automatic", "fit")
        or c.fit_tolerance > 1
    ):
        add(
            "error",
            "Dimensões e folga g devem ser positivas. Confira também o ajuste de espessuras.",
        )
        return issues, {}
    for label, name, t, is_plate in [
        (
            "Viga apoiada",
            c.beam_steel,
            [c.beam.tw, c.beam.tf],
            c.beam.family in ("VS", "CS", "CVS", "Soldado"),
        ),
        (
            "Principal",
            c.support_steel,
            [c.support.tw, c.support.tf],
            c.support.family in ("VS", "CS", "CVS", "Soldado"),
        ),
        ("Chapa central", c.fin_steel, [c.fin_t], True),
        ("Talas", c.cover_steel, [c.cover_t], True),
        ("Enrijecedor", c.stiffener_steel, [c.stiffener_t or 8.0], True),
    ]:
        steel = STEELS.get(name)
        if not steel or not (
            (
                steel.plate_allowed
                and steel.plate_min <= min(t)
                and max(t) <= steel.plate_max
            )
            if is_plate
            else (
                steel.rolled_allowed
                and steel.profile_min <= min(t)
                and max(t) <= steel.profile_max
            )
        ):
            add("error", label + " com aço ou espessura fora do catálogo.")
    if issues:
        return issues, {}
    l = limits(c)
    pmin, pmax = spacing_limits(c)
    if min(c.pitch, 2 * c.edge_x + c.gap) < pmin - EPS:
        add(
            "noncompliance",
            f"Passo vertical ou distância horizontal 2e + g menor que {mm(inward(pmin))} mm.",
            NBR + ", 6.3.9",
        )
    if pmax is None:
        add(
            "pending",
            "Confirmar a exposição para definir o passo máximo.",
            NBR + ", 6.3.10",
        )
    elif c.pitch > pmax + EPS:
        add(
            "noncompliance",
            f"Passo vertical superior a {mm(pmax)} mm.",
            NBR + ", 6.3.10",
        )
    for title, e, t in [
        ("horizontal", c.edge_x, min(c.beam.tw, c.fin_t, c.cover_t)),
        ("vertical", c.edge_v, min(c.cover_t, c.fin_t)),
    ]:
        if e < EDGE[c.db] - EPS or e > edge_limit(t) + EPS:
            add(
                "noncompliance",
                f"Borda {title} fora da faixa adotada de {EDGE[c.db]} a {mm(edge_limit(t))} mm.",
                NBR + ", 6.3.11 e 6.3.12, Tabela 16",
            )
    if min(c.edge_x, c.edge_v, c.fin_group_x) <= c.dh_net / 2 or c.pitch <= c.dh_net:
        add(
            "error",
            "Furos eliminam o ligamento líquido. Rever bordas, passo e comprimento da chapa.",
        )
    if c.hp > l["height"] + EPS or c.hp >= 2 * l["free"] - EPS:
        add(
            "interference",
            f"Altura da tala de {mm(c.hp)} mm. Limite com folgas de {mm(l['height'])} mm. Rever níveis, recortes, linhas e bordas.",
        )
    if c.cover_start_x < c.weld_web + c.clearance - EPS:
        add(
            "interference",
            f"As talas invadem a folga junto ao filete. Aumente a chapa central para pelo menos {mm(inward(2 * c.edge_x + c.weld_web + c.clearance))} mm.",
        )
    if (
        c.fin_group_x < c.weld_web + c.access_radius - EPS
        or l["free"] - (c.n - 1) * c.pitch / 2 < c.access_radius - EPS
        or min(c.pitch, 2 * c.edge_x + c.gap)
        < c.access_radius + c.hardware_radius - EPS
    ):
        add(
            "interference",
            "Conferir acesso da ferramenta junto ao filete, mesas, recortes ou parafuso vizinho.",
        )
    if (
        c.thickness_difference
        > (19 if c.shim_mode == "automatic" else c.fit_tolerance) + EPS
    ):
        add(
            "error",
            "Diferença de espessura incompatível com o ajuste escolhido.",
            NBR + ", 6.5.7.2",
        )
    if c.coped:
        if (
            c.cope_r <= 0
            or c.cope_length < c.cope_r
            or min(h for h in [c.cope_top, c.cope_bottom] if h)
            < max(c.beam.tf + c.cope_r, (c.beam.d - c.beam.clear) / 2) - EPS
        ):
            add(
                "error",
                "O recorte deve remover a mesa e sua concordância, com espaço para o raio e comprimento útil positivo.",
            )
        if (
            c.cope_length > 2 * c.beam.d
            or max(c.cope_top, c.cope_bottom) > c.beam.d / 2
            or (c.beam.d - c.cope_top - c.cope_bottom) / c.beam.tw > 260
        ):
            add(
                "extrapolation",
                "Recorte fora do domínio adotado para o modelo de estabilidade. Rever a geometria.",
            )
        if (c.beam.d - c.hp) / 2 <= max(
            c.cope_top, c.cope_bottom
        ) or c.beam.d - c.cope_top - c.cope_bottom <= c.n * c.dh_net:
            add(
                "error",
                "A seção útil da viga recortada não acomoda a faixa parafusada.",
            )
        if c.hp < (c.beam.d - c.cope_top - c.cope_bottom) / 2:
            add("extrapolation", "Altura conectada abaixo de meia seção remanescente.")
    elif c.cope_length:
        add("error", "Comprimento de recorte informado sem mesa recortada.")
    elif c.hp < c.beam.d / 2 - EPS:
        add(
            "extrapolation",
            "Faixa conectada abaixo de meia altura da viga, fora do domínio adotado.",
        )
    if c.fin_length + c.gap < c.projection + c.clearance - EPS:
        for name, key, h in [
            ("superior", "top", c.cope_top),
            ("inferior", "bottom", c.cope_bottom),
        ]:
            if l[key] > EPS and (
                h < l[key] - EPS or c.cope_length < l["cope_min"] - EPS
            ):
                add(
                    "interference",
                    f"Sobreposição ou folga insuficiente na mesa {name}. Afastar a ponta ou recortar com profundidade ≥ {mm(inward(l[key]))} mm e comprimento ≥ {mm(inward(l['cope_min']))} mm, respeitando o raio.",
                )
    if c.stiffener_t:
        if c.corner_clip < (c.support.d - c.support.clear) / 2 - c.support.tf - EPS:
            add(
                "interference",
                "Alívio do enrijecedor inferior à concordância da principal.",
            )
        if (
            c.projection - c.clearance - c.corner_clip <= 0
            or c.support.d - 2 * c.support.tf - 2 * c.corner_clip <= 0
            or c.weld_stiffener_column <= 0
        ):
            add("error", "Enrijecedor sem seção ou solda útil.")
    for title, w, t, b, length in welds(c):
        lo, hi = fillet_minimum(min(t, b)), min(t if t < 6.3 else t - 1.5, length / 4)
        if not lo - EPS <= w <= hi + EPS:
            add(
                "noncompliance",
                f"Filete {title} de {mm(w)} mm. Limites adotados de {mm(lo)} a {mm(hi)} mm.",
                NBR + ", 6.2.6.2",
            )
        if length > 100 * w:
            add(
                "extrapolation",
                f"Conferir hipótese de solda longa em {title}.",
                NBR + ", 6.2.2.2",
            )
    if c.support.tw and (
        c.support.d / 2 - abs(c.offset + c.beam.d / 2 - c.support.d / 2) - c.hp / 2
        <= c.support.tf
    ):
        add("error", "Chapa central ultrapassa o vão entre mesas da principal.")
    if c.beam.clear <= c.hp - 2 * c.edge_v + c.dh_net:
        add("error", "Furo da apoiada invade a concordância.")
    if not c.norm_minimum:
        add(
            "pending", "Mínimo de 45 kN desativado. Uso comparativo.", NBR + ", 6.1.5.2"
        )
    if not c.V and not c.N:
        add("pending", "Informe pelo menos um esforço não nulo.", origin="zero_actions")
    return issues, dict(
        hp=c.hp,
        cover_length=c.cover_length,
        fin_length=c.fin_length,
        pin_x=c.pin_x,
        group_e=c.group_e,
        limits=l,
    )


def welds(c):
    s = c.support
    ans = [("chapa central", c.weld_web, c.fin_t, s.tw, c.hp)]
    if c.stiffener_t:
        ans += [
            (
                "enrijecedor–alma",
                c.weld_stiffener_column,
                c.stiffener_t,
                s.tw,
                s.d - 2 * s.tf - 2 * c.corner_clip,
            ),
            (
                "enrijecedor–mesas",
                c.weld_stiffener_column,
                c.stiffener_t,
                s.tf,
                c.projection - c.clearance - c.corner_clip,
            ),
        ]
    return ans


def strength(c, V, N, case):
    """In-plane bolt groups about the nominal pin and transfer to the primary web."""
    rows = connection_checks(c, V, N, case, beam_support=True)

    def add(code, label, sd, rd, unit, ref, eq, sub, note="", *, model=False):
        cls = ComponentCheck if model else DoubleCoverCheck
        rows.append(cls("vv_" + code, label, sd, rd, unit, ref, eq, sub, note, case))

    b, s = c.beam, c.support
    main, sec, fin = STEELS[c.support_steel], STEELS[c.beam_steel], STEELS[c.fin_steel]
    h = c.hp
    M = V * c.pin_x
    # Force on the centre plate: N, V at x=pin. At the second group
    # the same action has the opposite eccentricity from the first.
    bolt_groups = {}
    for key, e in [("fin", c.group_e), ("beam", -c.group_e)]:
        forces = elastic_group(c.n, c.pitch, 1, 0, V, N, V * e)
        m = -sum((i - (c.n - 1) / 2) * c.pitch * f[0] for i, f in enumerate(forces))
        bolt_groups[key] = dict(forces=forces, moment=m)
    vx = abs(V)
    qn = abs(N) / h + 6 * abs(M) / h**2
    qv = vx / h
    q = hypot(qn, qv)
    cap = 0.6 * c.fw / G2
    t = c.weld_web / sqrt(2)
    add(
        "weld",
        "Chapa central à principal · dois filetes",
        q / (2 * t),
        cap,
        "MPa",
        NBR + ", 6.2.5, Tabela 9",
        "q = √[(|N|/h + 6|M|/h²)² + (V/h)²]  →  τ = q/(2a) ≤ 0,6fw/γw2",
        f"h={h:g} mm, a={t:.5f} mm, e={c.pin_x:g} mm, M={M:.3f} N·mm, qN,max={qn:.4f}, qV={qv:.4f}, q={q:.4f} N/mm, fw={c.fw:g} MPa",
        "Dois filetes verticais contínuos de mesmo comprimento. Ações simultâneas na extremidade mais solicitada, sem ganho direcional.",
    )
    rd = min(0.6 * fin.fy * c.fin_t / G1, 0.6 * fin.fu * c.fin_t / G2)
    add(
        "fin_base",
        "Chapa central · metal-base junto aos filetes",
        q,
        rd,
        "N/mm",
        NBR + ", 6.5.5, envoltória suplementar",
        "qRd = t min(0,6fy/γa1, 0,6fu/γa2)",
        f"q={q:.4f} N/mm, t={c.fin_t:g} mm, fy={fin.fy} MPa, fu={fin.fu} MPa",
        "Comparação da resultante por unidade de comprimento com o limite de corte de uma espessura da chapa.",
        model=True,
    )
    vr = min(0.6 * main.fy / G1, 0.6 * main.fu / G2) * s.tw * h
    add(
        "support_shear",
        "Alma da principal · corte localizado",
        vx,
        vr,
        "N",
        NBR + ", 6.5.5. SCI P358, verificação 10, analogia geométrica",
        "VRd = h tw min(0,6fy/γa1, 0,6fu/γa2)",
        f"h={h:g}, tw={s.tw:g}, fy={main.fy}, fu={main.fu}, V={V:.3f} N",
        "Uma faixa na altura da chapa. Sem contribuição de enrijecedor oposto.",
    )
    add(
        "support_punch",
        "Alma da principal · punção local",
        qn,
        s.tw * main.fu / G2,
        "N/mm",
        "SCI P358, p. 128, verificação 10, adaptada a M = V e. Envoltória com N suplementar.",
        "q⊥ = |N|/h + 6|V e|/h² ≤ tw fu/γa2",
        f"N={N:.3f}, V={V:.3f}, e={c.pin_x:g}, h={h:g}, tw={s.tw:g}, fu={main.fu}",
        "O termo axial soma-se pelo módulo à tensão de borda. A analogia com a chapa de alma não demonstra a flexão do painel sob N e M.",
        model=True,
    )
    add(
        "support_base",
        "Alma da principal · resultante nos dois lados",
        q,
        2 * min(0.6 * main.fy / G1, 0.6 * main.fu / G2) * s.tw,
        "N/mm",
        NBR + ", 6.5.5, verificação por faixas",
        "qRd = 2tw min(0,6fy/γa1, 0,6fu/γa2)",
        f"q={q:.5f} N/mm, tw={s.tw:g}, fy={main.fy}, fu={main.fu}",
        "Duas linhas de corte ao lado da chapa. A pressão transversal também é comparada ao critério de punção.",
        model=True,
    )
    if N > 0:
        a = c.offset + c.plate_top - s.tf
        w = s.d - 2 * s.tf
        d = w - a - h
        patch = web_yield_lines(a, d, w, c.fin_t, s.tw, main.fy)
        add(
            "support_yield",
            "Alma da principal · plastificação sob tração",
            N,
            patch["resistance"],
            "N",
            "AISC Manual 16, 9-45. Kapp (1974), tração centrada na área carregada.",
            "S = 1/u + 1/v, NRd = fy tw² [4√(2wS) + tp S] / (4γa1)",
            f"u={a:.4f}, v={d:.4f}, w={w:g}, tp={c.fin_t:g}, tw={s.tw:g}, fy={main.fy}, extensão livre requerida={patch['required_end_distance']:.4f} mm de cada lado",
            "Parcela axial isolada e bordas apoiadas. Largura na direção longitudinal igual à espessura da chapa.",
            model=True,
        )
    top, bottom = c.cope_top, c.cope_bottom
    k = (b.d - b.clear) / 2
    hw = b.d - max(top, k) - max(bottom, k)
    holes = [
        (
            b.d / 2 + (i - (c.n - 1) / 2) * c.pitch - c.dh_net / 2,
            b.d / 2 + (i - (c.n - 1) / 2) * c.pitch + c.dh_net / 2,
        )
        for i in range(c.n)
    ]
    rv, cv = web_shear(hw, b.tw, sec.fy, kv=1.2 if c.coped else 5.34)
    av = (hw - c.n * c.dh_net) * b.tw
    add(
        "web",
        "Alma da apoiada · corte",
        vx,
        min(rv, 0.6 * sec.fu * av / G2),
        "N",
        NBR + ", 5.4.3 e 6.5.5",
        "VRd = min(0,6fy h tw Cv/γa1, 0,6fu Anv/γa2)",
        f"h={hw:g}, tw={b.tw:g}, Cv={cv:.5f}, Anv={av:.4f}, fy={sec.fy}, fu={sec.fu}, V={V:.3f}",
        "Faixa livre limitada ao trecho de alma remanescente, sem crédito das mesas. Desconto de um furo por linha.",
    )
    if c.coped:
        gross = coped_section(b, top, bottom)
        net = coped_section(b, top, bottom, holes)
        height = b.d - top - bottom
        L = c.cope_length
        e = max(abs(b.d / 2 - net["yc"]), abs(b.d / 2 - gross["yc"]))
        arm = c.gap / 2 + max(L, c.edge_x)
        mc = vx * arm + abs(N) * e
        if top and bottom:
            mn0, lam = plate_ltb(height, b.tw, L, sec.fy, Cb=1.0)
            mn = mn0 * min(net["S"] / gross["S"], net["Z"] / gross["Z"])
            model = "AISC 360-22 F11, analogia de barra chata. Cb = 1"
            detail = f"λ={lam:.5f}, Mn,br={mn0:.3f}, Sg={gross['S']:.3f}, Zg={gross['Z']:.3f}"
            eq = "Mn = Mn,F11 min(Sn/Sg, Zn/Zg)"
        else:
            mn, z = single_cope_moment(b.d, height, b.tw, L, sec.fy, net["S"], net["Z"])
            detail = f"k1={z['k1']:.5f}, λ={z['lam']:.5f}, λp={z['lp']:.5f}"
            model = "AISC Manual 16, Parte 9. Dowswell (2018), recorte simples"
            eq = "Mn = Mp se λ ≤ λp, Mp − (Mp − My)(λ/λp − 1) até 2λp, 0,903 E k1 Sn/λ² acima"
        mr = mn / G1
        nr = min(net["A"] * sec.fy / G1, net["A"] * sec.fu / G2)
        if N < 0:
            nr = min(
                nr, compression_capacity(hw, b.tw, sec.fy, L, 2.0)[0] * av / (hw * b.tw)
            )
        vs = min(rv, 0.6 * sec.fu * av / G2)
        add(
            "cope_combined",
            "Recorte · flexão, estabilidade local, N e V",
            abs(N) / nr + mc / mr + vx / vs,
            1.0,
            "—",
            model + ". Interação linear suplementar.",
            "η = |N|/NRd + Mc/MRd + |V|/VRd ≤ 1. " + eq,
            f"h={height:g}, L={L:g}, braço V={arm:g}, excentricidade N={e:.3f}, Mc={mc:.3f}, An={net['A']:.3f}, Sn={net['S']:.3f}, Zn={net['Z']:.3f}, {detail}, MRd={mr:.4f}, NRd={nr:.4f}, VRd={vs:.4f}",
            "Envoltória com furos projetados e maior braço. Para compressão limita-se também a força pela faixa livre de alma como barra com K = 2. Sem crédito do raio.",
            model=True,
        )
        add(
            "cope_net",
            "Recorte · ruptura da seção líquida",
            max(0.0, N / net["A"] + mc / net["S"]),
            sec.fu / G2,
            "MPa",
            NBR + ", 6.5.3, distribuição elástica na seção remanescente",
            "σt = max(0, N/An + Mc/Sn)",
            f"N={N:.3f}, An={net['A']:.4f}, Mc={mc:.3f}, Sn={net['S']:.4f}, fu={sec.fu}",
        )
    if c.stiffener_t:
        # Additional path tested separately with all actions, no parallel stiffness credit.
        _, web, flange = welds(c)
        T = c.stiffener_t
        steel = STEELS[c.stiffener_steel]
        H = web[-1]
        D = flange[-1]
        mf = vx * (c.pin_x + s.tw) + abs(N) * abs(c.offset + b.d / 2 - s.d / 2)
        qweb = hypot(abs(N) / H + 6 * mf / H**2, vx / H)
        af = c.weld_stiffener_column / sqrt(2)
        qrd = min(2 * af * cap, 0.6 * steel.fy * T / G1, 0.6 * steel.fu * T / G2)
        add(
            "stiffener_web",
            "Enrijecedor oposto · ligação à alma",
            qweb,
            min(qrd, 0.6 * main.fy * s.tw / G1, 0.6 * main.fu * s.tw / G2),
            "N/mm",
            NBR + ", 6.2.5 e 6.5.5. Caminho suplementar",
            "q = √[(|N|/H + 6M/H²)² + (V/H)²] ≤ min(2a τRd, qRd,base)",
            f"H={H:g}, M={mf:.3f}, a={af:.5f}, q={qweb:.5f}, limite chapa e solda={qrd:.4f}",
            "Ensaio separado com ações integrais no reforço oposto e transferência através da alma. Sem redução nos esforços da principal.",
            model=True,
        )
        f = abs(N) / 2 + (mf + vx * (c.corner_clip + D / 2)) / (s.d - 2 * s.tf)
        demand = hypot(f, vx) / D
        add(
            "stiffener_flange",
            "Enrijecedor oposto · filetes nas mesas",
            demand,
            min(qrd, 0.6 * main.fy * s.tf / G1, 0.6 * main.fu * s.tf / G2),
            "N/mm",
            NBR + ", 6.2.5 e 6.5.5. Hipótese de binário",
            "Hmáx = |N|/2 + (M + |V| (c + D/2))/z, q = √(Hmáx² + V²)/D",
            f"D={D:g}, c={c.corner_clip:g}, z={s.d - 2 * s.tf:g}, Hmáx={f:.5f}, M={mf:.4f}, a={af:.5f}",
            "Binário entre mesas. Envoltória com V integral numa mesa de cada vez.",
            model=True,
        )
        limit = 0.56 * sqrt(200000 / steel.fy)
        add(
            "stiffener_local",
            "Enrijecedor oposto · esbeltez da borda livre",
            (c.projection - c.clearance) / T,
            limit,
            "—",
            "Referência de chapa não enrijecida em compressão, critério de triagem",
            "b/t ≤ 0,56√(E/fy)",
            f"b={c.projection - c.clearance:.3f}, t={T:g}, E=200000, fy={steel.fy}",
            "Comparação suplementar de esbeltez. Sem crédito de rigidez no cálculo da alma.",
            model=True,
        )
    return rows, dict(V=V, N=N, M=M, bolt_groups=bolt_groups, qn=qn, qv=qv)


def evaluate(c):
    issues, g = geometry(c)
    r = DoubleCoverResult(issues=issues, geometry=g)
    if any(i.severity == "error" for i in issues) or not (c.V or c.N):
        return r
    try:
        r.actual, act = strength(c, c.V, c.N, "Entrada")
        r.minimum_factor = max(1, 45000 / hypot(c.V, c.N)) if c.norm_minimum else 1
        if r.minimum_factor > 1:
            r.checks, design = strength(
                c, c.V * r.minimum_factor, c.N * r.minimum_factor, "Mínimo de 45 kN"
            )
        else:
            r.checks = list(r.actual)
            design = act
        g.update(actions=design, actual_actions=act)
        if c.N > 0:
            s = c.support
            a = c.offset + c.plate_top - s.tf
            w = s.d - 2 * s.tf
            req = web_yield_lines(
                a, w - a - c.hp, w, c.fin_t, s.tw, STEELS[c.support_steel].fy
            )["required_end_distance"]
            if c.end_distance < req - EPS:
                issues.append(
                    Issue(
                        "pending",
                        f"Confirmar distância livre ao longo da principal de pelo menos {mm(inward(req))} mm para cada lado da chapa.",
                        "AISC 9-45",
                        "end_distance",
                    )
                )
        if c.N < 0 or c.N and c.V:
            issues.append(
                Issue(
                    "pending",
                    "Avaliar a flexão transversal da alma da principal sob compressão ou interação de N com o momento local. Os índices isolados não cobrem esse efeito.",
                    "Domínio do modelo local",
                    "support_panel",
                )
            )
        if c.coped and c.N < 0:
            issues.append(
                Issue(
                    "pending",
                    "Conferir a instabilidade da seção recortada sob compressão e flexão combinadas.",
                    "Hipótese de faixa",
                    "cope",
                )
            )
        if c.stiffener_t:
            issues.append(
                Issue(
                    "excluded",
                    "Reforço oposto verificado em caminho separado, sem alívio da alma principal. Conferir a continuidade da transmissão através da alma e a resposta das mesas.",
                    origin="local_scope",
                )
            )
        issues.append(
            Issue(
                "excluded",
                "Ligação unilateral a 90°. Conferir a torção e a interação com os esforços globais da viga principal no modelo da estrutura.",
                origin="local_scope",
            )
        )
        return r
    except (ValueError, ArithmeticError) as e:
        return DoubleCoverResult(
            issues=issues + [Issue("error", str(e), origin="numeric")], geometry=g
        )

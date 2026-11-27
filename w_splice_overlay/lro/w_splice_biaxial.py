"""Signed five-action W splice: canonical inputs and physical force paths.

N, mm, MPa. Local x follows the bar, y is the web direction and z spans the
flanges. M is the strong-axis couple; M_weak is the couple in flange planes.
This layer does not turn an action-distribution result into a strength pass.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, fields, replace
import hashlib
import json
import math

from .models import Profile, finite_real
from .w_splice import WSplice, geometry
from .w_splice_conventional import WConventional, input_errors as legacy_errors
from .w_splice_distribution import Cover, bolt_group, flange_actions, flange_covers

CONNECTION_TYPE = 'w_splice_biaxial_n_mstrong_mweak_vweb_vflange'
COMPONENT_VERSION = 'WS-BI-R01'
UNITS = {'force': 'N', 'length': 'mm', 'stress': 'MPa', 'moment': 'N mm'}
NEW_ACTIONS = ('M_weak', 'V_flange', 'minimum_M_weak', 'minimum_V_flange',
               'slip_service_M_weak', 'slip_service_V_flange')


@dataclass(frozen=True)
class WBiaxial(WConventional):
    project: str = 'Emenda W por talas'
    M_weak: float = 0.
    V_flange: float = 0.
    minimum_M_weak: float = 0.
    minimum_V_flange: float = 0.
    slip_service_M_weak: float = 0.
    slip_service_V_flange: float = 0.

    @property
    def fixed_assumptions(self):
        return dict(model=CONNECTION_TYPE,
                    members='identical_coaxial_W',
                    allocation='N/Mstrong in flanges; Mweak/Vflange equally between flange assemblies; Vweb in web',
                    cover_distribution='parallel_prismatic_covers_common_rigid_end_sections',
                    equal_cover_E_and_length=True,
                    end_sections='local common rigid sections at actual bolt-group centroids',
                    shear_partition='own_inertia_only',
                    bending_partition='own_bending_plus_axial_couples',
                    bolt_distribution='elastic_equal_stiffness_per_piece_and_end',
                    ends='series_never_add',
                    no_end_bearing_credit=True,
                    no_composite_cover_buckling_credit=True,
                    torsion_supported=False,
                    global_member_analysis='external_Robot',
                    geometry_and_actions_are_signed=True)

    def to_dict(self):
        errors = input_errors(self)
        if errors:
            raise ValueError('; '.join(errors))
        return dict(schema_version=1, connection_type=CONNECTION_TYPE,
                    component_version=COMPONENT_VERSION, units=UNITS.copy(),
                    fixed_assumptions=self.fixed_assumptions, connection=asdict(self))

    @classmethod
    def from_dict(cls, data):
        expected = {'schema_version', 'connection_type', 'component_version',
                    'units', 'fixed_assumptions', 'connection'}
        if not isinstance(data, dict) or set(data) != expected:
            raise ValueError('JSON da emenda: campos ausentes ou desconhecidos.')
        if type(data['schema_version']) is not int or data['schema_version'] != 1:
            raise ValueError('Versão de JSON não reconhecida.')
        if data['connection_type'] != CONNECTION_TYPE or data['component_version'] != COMPONENT_VERSION:
            raise ValueError('Modelo de emenda não reconhecido; usar importação explícita para versões antigas.')
        raw = data['connection']
        if not isinstance(raw, dict) or set(raw) != {f.name for f in fields(cls)}:
            raise ValueError('Entradas da emenda incompletas ou desconhecidas.')
        raw = dict(raw)
        pr = raw['profile']
        if not isinstance(pr, dict) or set(pr) != {f.name for f in fields(Profile)}:
            raise ValueError('Perfil incompleto.')
        raw['profile'] = Profile(**pr)
        c = cls(**raw)
        canonical = c.to_dict()
        # JSON comparison also distinguishes true from 1, unlike Python ==.
        for key in ('units', 'fixed_assumptions'):
            if json.dumps(data[key], sort_keys=True) != json.dumps(canonical[key], sort_keys=True):
                raise ValueError(key + ': contrato de unidades/hipóteses incompatível.')
        return c


def as_conventional(c):
    """Only for reuse of geometry/validation; never a biaxial strength result."""
    return WConventional(**{f.name: getattr(c, f.name) for f in fields(WConventional)})


def input_errors(c):
    if not isinstance(c, WBiaxial):
        return ['Entrada deve ser WBiaxial.']
    errors = legacy_errors(as_conventional(c))
    for name in NEW_ACTIONS:
        if not finite_real(getattr(c, name)):
            errors.append(name + ': número finito obrigatório, com sinal.')
    return errors


def input_digest(c):
    return hashlib.sha256(json.dumps(c.to_dict(), sort_keys=True, ensure_ascii=False,
                                     separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def import_project(data):
    """Validate old schema first; migrate inputs, never saved results/status.

    Returns (new_input, notices). The axial model had a DIFFERENT load path.
    Both historical loaders retain their strict typed validation.
    """
    family = data.get('connection_type') if isinstance(data, dict) else None
    if family == CONNECTION_TYPE:
        return WBiaxial.from_dict(data), []
    if family == 'w_splice_conventional_nmv':
        old = WConventional.from_dict(data)
        c = WBiaxial(**{f.name: getattr(old, f.name) for f in fields(WConventional)})
        return c, ['Projeto N/M/V importado: M fraco e V paralelo às mesas não existiam e foram definidos como zero. Recalcular todos os resultados.']
    if family == 'w_splice_m004_balanced_axial_tension':
        old = WSplice.from_dict(data)
        values = {f.name: getattr(old, f.name) for f in fields(WSplice)}
        # Old member-strength policy is not the same input as a five-action
        # supplemental envelope. Require a new explicit selection in the UI.
        values.update(minimum_action_policy='pending', compression_resistance=0., compression_reference='')
        c = WBiaxial(**values)
        notices = ['Projeto axial antigo importado com geometria e N preservados. O modelo mudou: N passa pelas mesas, sem parcela axial nas talas da alma. Resultados antigos não são reutilizados.',
                   'A política de resistência mínima precisa ser selecionada novamente: a política axial antiga não é um envelope N/M/V.']
        if old.compression_resistance or old.compression_reference:
            notices.append('A resistência externa de compressão do arquivo antigo não foi convertida em resistência da nova emenda.')
        return c, notices
    raise ValueError('JSON de outra ligação ou modelo desconhecido.')


def action_cases(c):
    errors = input_errors(c)
    if errors:
        raise ValueError('; '.join(errors))
    cases = [dict(id='actual', N=c.N, M_strong=c.M, M_weak=c.M_weak,
                  V_web=c.V, V_flange=c.V_flange)]
    if c.minimum_action_policy == 'provided_envelope':
        cases.append(dict(id='minimum', N=c.minimum_N, M_strong=c.minimum_M,
                          M_weak=c.minimum_M_weak, V_web=c.minimum_V,
                          V_flange=c.minimum_V_flange))
    for case in tuple(cases):
        R = math.hypot(case['N'], case['V_web'], case['V_flange'])
        if 0 < R < 45000.:
            scale = 45000. / R
            floor = {**case, 'id': case['id'] + '_force_floor',
                     'source_case': case['id'], 'force_scale': scale}
            for key in ('N', 'V_web', 'V_flange'):
                floor[key] *= scale
            cases.append(floor)
    return cases


def section_cuts(bolts, length):
    """Exact cut equilibrium for every station on ONE complete cover.

    Both sides of a bolt row are retained. A constant midspan N or group-end
    moment is not substituted for the full field in the overlaps.
    """
    records = []
    stations = sorted({-length/2, 0., length/2, *(b['x'] for b in bolts)})
    for x in stations:
        for after in (False, True):
            selected = [b for b in bolts if b['x'] < x or (after and b['x'] == x)]
            records.append(dict(x=x, after=after,
                                N=-math.fsum(b['qx'] for b in selected),
                                V=-math.fsum(b['qy'] for b in selected),
                                moment=-math.fsum((b['x']-x)*b['qy']-b['y']*b['qx'] for b in selected)))
    return records


def _residual(bolts):
    return dict(Fx=math.fsum(b['qx'] for b in bolts),
                Fy=math.fsum(b['qy'] for b in bolts),
                moment=math.fsum(b['x']*b['qy']-b['y']*b['qx'] for b in bolts))


def mechanics(c, g, case):
    """Actual plate-local groups, physical shear planes and member reactions."""
    actions = flange_actions(**{k: case[k] for k in ('N', 'M_strong', 'M_weak', 'V_web', 'V_flange')},
                             h0=c.profile.d-c.profile.tf)
    gf = g['flange_gauge_mm']
    e = math.fsum(g['flange_x_mm'])/len(g['flange_x_mm'])
    plates = [Cover('outer', c.flange_outer_width, c.flange_t, 0.)]
    columns = {'outer': (-gf/2, gf/2)}
    if c.include_inner_flange_plates:
        plates.extend([Cover('inner_negative', c.flange_inner_width, c.flange_t, -gf/2),
                       Cover('inner_positive', c.flange_inner_width, c.flange_t, gf/2)])
        columns.update(inner_negative=(0.,), inner_positive=(0.,))
    flanges = {}
    for pos in ('top', 'bottom'):
        a = actions[pos]
        distribution = flange_covers(plates, axial=a['N'], shear=a['shear'],
                                     moment=a['moment'], half_length=e)
        member = {side: {} for side in ('left', 'right')}
        for physical, piece in zip(plates, distribution['pieces']):
            piece.update(width=physical.width, thickness=physical.thickness)
            groups = []
            for end, s in zip(piece['ends'], (-1, 1)):
                pts = sorted((s*x, z) for x in g['flange_x_mm'] for z in columns[piece['name']])
                group = bolt_group(pts, Fx=end['Fx'], Fy=end['Fy'], moment=end['moment'])
                group['side'] = end['side']
                groups.append(group)
                for b in group['bolts']:
                    x, z = b['x'], b['y']+physical.z
                    acc = member[end['side']].setdefault((x, z), dict(x=x, z=z, qx=0., qz=0., planes=[]))
                    acc['qx'] -= b['qx']
                    acc['qz'] -= b['qy']
                    acc['planes'].append(dict(piece=piece['name'], qx=b['qx'], qz=b['qy'], resultant=b['resultant']))
            bolts = [b for gr in groups for b in gr['bolts']]
            piece.update(groups=groups, cuts=section_cuts(bolts, g['flange_length_mm']),
                         residual_complete_cover=_residual(bolts))
        flanges[pos] = dict(distribution=distribution,
                            member_bolts={side: list(points.values()) for side, points in member.items()})
    # The two web covers have identical geometry and share Vweb equally.
    ew = math.fsum(g['web_x_mm'])/len(g['web_x_mm'])
    web_groups = []
    for side, s in (('left', -1), ('right', 1)):
        pts = sorted((s*x, y) for x in g['web_x_mm'] for y in g['web_y_mm'])
        gr = bolt_group(pts, Fx=0., Fy=s*case['V_web']/2, moment=-case['V_web']*ew/2)
        gr['side'] = side
        web_groups.append(gr)
    web_bolts = [b for gr in web_groups for b in gr['bolts']]
    xlast = max(g['flange_x_mm']+g['web_x_mm'])
    member_stations = []
    for x in sorted({-xlast, 0., xlast, *[-x for x in g['flange_x_mm']], *g['flange_x_mm'],
                     *[-x for x in g['web_x_mm']], *g['web_x_mm']}):
        ms = case['M_strong']-case['V_web']*x
        mw = case['M_weak']-case['V_flange']*x
        member_stations.append(dict(x=x, M_strong=ms, M_weak=mw,
                                    N_top=case['N']/2-ms/(c.profile.d-c.profile.tf),
                                    N_bottom=case['N']/2+ms/(c.profile.d-c.profile.tf)))
    return dict(case=case.copy(), allocation=actions, flanges=flanges,
                flange_group_half_length=e, web_group_half_length=ew,
                web=dict(groups=web_groups, cuts=section_cuts(web_bolts, g['web_length_mm']),
                         residual_complete_cover=_residual(web_bolts), copies=2),
                member_stations=member_stations, resistance_evaluated=False)


def distributed_project(c):
    errors = input_errors(c)
    if errors:
        raise ValueError('; '.join(errors))
    result = dict(issues=[], geometry={}, cases=[], resistance_evaluated=False,
                  input_digest=input_digest(c), inputs=c.to_dict())
    g = geometry(c, result)
    # Geometric fit warnings do not invalidate the statics. Nonpositive
    # ligaments are still reported; the capacity layer must not approve them.
    result['cases'] = [mechanics(c, g, case) for case in action_cases(c)]
    return result

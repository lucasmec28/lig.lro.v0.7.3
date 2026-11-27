"""NBR 8800:2024/Er1:2025, 6.3.3.4 and 6.3.5.2–6.3.5.4.

Pure component calculations, N / mm / MPa. Not a connection approval.
The caller supplies the actual geometry and the tension before prying.
No import into the deployed application until its topology is selected.
"""
from dataclasses import dataclass
from math import isfinite, sqrt


def _number(name, value, positive=True):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
        raise ValueError(f'{name}: número finito necessário.')
    if value < 0 or (positive and value == 0):
        raise ValueError(f'{name}: valor {"positivo" if positive else "não negativo"} necessário.')


def available_tension(tension_resistance, shear_resistance, shear_demand):
    """Positive intercept of the NBR interaction ellipse, per bolt.

    Zero capacity is returned at and beyond the shear resistance; the caller
    must retain the independent shear failure when demand exceeds resistance.
    """
    _number('Ft,Rd', tension_resistance)
    _number('Fv,Rd', shear_resistance)
    _number('Fv,Sd', shear_demand, positive=False)
    ratio = shear_demand / shear_resistance
    return tension_resistance * sqrt(max(0., 1. - ratio * ratio))


def tributary_widths(rows, lower_edge, upper_edge, arm):
    """Figure 15; ordered, equally spaced rows of a single bolt column.

    End rows retain their own actual distance to the edge. Equal spacing is
    part of this helper's scope, rather than an invented generalization of
    the internal-row expression in 6.3.5.2.
    """
    _number('b', arm)
    for value in (lower_edge, upper_edge, *rows):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
            raise ValueError('Coordenadas finitas necessárias.')
    if len(rows) < 2 or not lower_edge < rows[0] < rows[-1] < upper_edge:
        raise ValueError('São necessárias pelo menos duas linhas dentro das bordas.')
    spacings = [b-a for a, b in zip(rows, rows[1:])]
    pitch = spacings[0]
    if any(s <= 0 or abs(s-pitch) > 1e-9*max(1., abs(s), abs(pitch)) for s in spacings):
        raise ValueError('Este componente requer passo uniforme e linhas ordenadas.')
    return [min(rows[0]-lower_edge, 1.75*arm)+min(.5*pitch, 1.75*arm)] + [
        min(pitch, 3.5*arm) for _ in rows[1:-1]
    ] + [min(upper_edge-rows[-1], 1.75*arm)+min(.5*pitch, 1.75*arm)]


@dataclass(frozen=True)
class PryingResult:
    demand: float
    available_bolt_tension: float
    b: float
    a_effective: float
    p: float
    delta: float
    beta: float | None
    alpha: float | None
    rigid_minimum: float
    flexible_minimum: float | None
    bolt_adequate: bool
    note: str = ''


def flexible_plate(*, tension, available_bolt_tension, b, a, p, hole, diameter, fu, gamma=1.1):
    """Required plate thickness, with implicit prying, NBR 6.3.5.4.

    Ft,Rd is already reduced for the simultaneous shear. Apply to each actual
    tributary strip of the end plate AND of the supporting column flange.
    A negative beta is an inadequate bolt, not a numeric fault and not a
    reason to silently set beta to zero. No invented bolt force is reported:
    this method accounts for prying implicitly through the thickness check.
    """
    _number('Ft,0,Sd', tension, positive=False)
    _number('Ft,Rd disponível', available_bolt_tension, positive=False)
    for name, value in [('b', b), ('a', a), ('p', p), ('df', hole),
                        ('db', diameter), ('fu', fu), ('gamma', gamma)]:
        _number(name, value)
    if b <= diameter/2 or p <= hole or hole < diameter:
        raise ValueError('Requer b > db/2, p > df e df >= db.')
    a_effective = min(a, 1.25*b)
    delta = 1.-hole/p
    rigid = sqrt(4.*(b-.5*diameter)*tension*gamma/(p*fu))
    if tension == 0:
        return PryingResult(tension, available_bolt_tension, b, a_effective,
                            p, delta, None, None, 0., 0., True, 'Sem tração aplicada.')
    beta = ((a_effective+.5*diameter)/(b-.5*diameter)
            * (available_bolt_tension/tension-1.))
    if beta < 0:
        return PryingResult(tension, available_bolt_tension, b, a_effective,
                            p, delta, beta, None, rigid, None, False,
                            'Parafuso insuficiente antes do efeito alavanca (beta < 0).')
    # beta=0: continuous limit, no reserve for prying, rigid-plate thickness.
    alpha = 1. if beta >= 1 else min(1., beta/(delta*(1.-beta)))
    flexible = rigid/sqrt(1.+delta*alpha)
    return PryingResult(tension, available_bolt_tension, b, a_effective,
                        p, delta, beta, alpha, rigid, flexible, True)

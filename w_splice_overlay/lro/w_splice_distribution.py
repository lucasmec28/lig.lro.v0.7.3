"""Elastic distribution for the biaxial W splice under development.

This module computes actions only. It supplies no resistance or PASS status.
Units: N, mm, N mm. Geometry is supplied, never selected by the solver.

Each flange's longitudinal covers are parallel prismatic elastic beams of
equal length and E, connected to common rigid end sections. Their own bending
inertias and axial lever arms are kept separate. No end-bearing is credited.
This is a declared mechanical idealization, not a prescribed NBR split.
See docs/W_SPLICE_ELASTIC_MODEL.md for the derivation and limitations.
"""
from __future__ import annotations

from dataclasses import dataclass
import math


def _finite(*values):
    if not all(type(v) in (int, float) and math.isfinite(v) for v in values):
        raise ValueError('Dados numéricos finitos obrigatórios; booleanos não são números de entrada.')


@dataclass(frozen=True)
class Cover:
    name: str
    width: float
    thickness: float
    z: float

    def __post_init__(self):
        _finite(self.width, self.thickness, self.z)
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError('Identificação da tala obrigatória.')
        if min(self.width, self.thickness) <= 0:
            raise ValueError('Largura e espessura da tala devem ser positivas.')

    @property
    def area(self):
        return self.width * self.thickness

    @property
    def own_inertia(self):
        return self.thickness * self.width**3 / 12


def bolt_group(points, *, Fx, Fy, moment):
    """Equal-stiffness elastic group; moment is about its actual centroid.

    The points are the physical bolts of ONE end of ONE plate. The other
    serial end is evaluated independently; capacities must never be added.
    Source for the elastic eccentric-group model: SCNZ CON3102 pp.4–5 eq.7.
    The vector form also retains signed direct force in both in-plane axes.
    """
    _finite(Fx, Fy, moment)
    points = tuple(tuple(p) for p in points)
    if len(points) < 2 or any(len(p) != 2 for p in points):
        raise ValueError('Grupo exige pelo menos dois parafusos com coordenadas no plano.')
    for p in points:
        _finite(*p)
    if len(set(points)) != len(points):
        raise ValueError('Parafusos coincidentes.')
    n = len(points)
    cx = math.fsum(p[0] for p in points) / n
    cy = math.fsum(p[1] for p in points) / n
    offsets = [(x-cx, y-cy) for x, y in points]
    J = math.fsum(x*x+y*y for x, y in offsets)
    if not math.isfinite(J) or J <= 0:
        raise ValueError('Grupo sem braço de momento finito.')
    bolts = []
    for (x, y), (dx, dy) in zip(points, offsets):
        qx = Fx/n - moment*dy/J
        qy = Fy/n + moment*dx/J
        _finite(qx, qy)
        bolts.append(dict(x=x, y=y, qx=qx, qy=qy, resultant=math.hypot(qx, qy)))
    return dict(center=(cx, cy), J=J, bolts=bolts,
                input=dict(Fx=Fx, Fy=Fy, moment=moment),
                residual=dict(Fx=math.fsum(b['qx'] for b in bolts)-Fx,
                              Fy=math.fsum(b['qy'] for b in bolts)-Fy,
                              moment=math.fsum((b['x']-cx)*b['qy']-(b['y']-cy)*b['qx'] for b in bolts)-moment))


def flange_covers(covers, *, axial, shear, moment, half_length):
    """Actions in the pieces joining one flange, from the parallel-beam model.

    x runs along the member; z is transverse in the flange plane. Positive
    in-plane moment satisfies C = sum(C_piece - z_piece*N_piece). The input
    moment is at x=0, about the covers' area centroid. End sections are x=±e.

    Bending-couple partition uses total inertia (including axial lever arms).
    Transverse shear partition uses ONLY each piece's own bending inertia.
    This distinction follows from the condensed elastic beam stiffnesses;
    splitting all five actions by area would not represent this model.
    """
    _finite(axial, shear, moment, half_length)
    covers = tuple(covers)
    if not covers or any(not isinstance(c, Cover) for c in covers):
        raise ValueError('Informar as talas físicas da mesa.')
    if len({c.name for c in covers}) != len(covers):
        raise ValueError('Identificações de talas repetidas.')
    if half_length <= 0:
        raise ValueError('Distância entre seções de extremidade deve ser positiva.')
    A = math.fsum(c.area for c in covers)
    zc = math.fsum(c.area*c.z for c in covers)/A
    Io = math.fsum(c.own_inertia for c in covers)
    I = math.fsum(c.own_inertia+c.area*(c.z-zc)**2 for c in covers)
    _finite(A, zc, Io, I)
    pieces = []
    for c in covers:
        dz = c.z-zc
        N = axial*c.area/A - moment*c.area*dz/I
        V = shear*c.own_inertia/Io
        C = moment*c.own_inertia/I
        ends = [dict(side='left', x=-half_length, Fx=-N, Fy=-V, moment=-C-V*half_length),
                dict(side='right', x=half_length, Fx=N, Fy=V, moment=C-V*half_length)]
        pieces.append(dict(name=c.name, area=c.area, own_inertia=c.own_inertia,
                           z=c.z, offset=dz, N=N, V=V, moment_mid=C,
                           moment_envelope=abs(C)+abs(V)*half_length,
                           ends=ends))
    return dict(model='parallel_prismatic_covers_common_rigid_end_sections',
                resistance_evaluated=False, area=A, centroid_z=zc,
                own_inertia_sum=Io, total_inertia=I, pieces=pieces,
                residual=dict(N=math.fsum(p['N'] for p in pieces)-axial,
                              V=math.fsum(p['V'] for p in pieces)-shear,
                              moment=math.fsum(p['moment_mid']-p['offset']*p['N'] for p in pieces)-moment),
                shear_partition='own_inertia_only', moment_partition='own_bending_plus_axial_couples')


def flange_actions(*, N, M_strong, M_weak, V_web, V_flange, h0):
    """Nominal symmetric allocation, retaining the established h0=d−tf arm.

    N/Mstrong act through opposite flange axial resultants. Weak-axis moment
    and transverse shear are shared by the two identical flange assemblies.
    The web receives V_web, with its bolt eccentricity evaluated downstream.
    No torsion, independent web axial load or end-bearing is inferred.
    """
    _finite(N, M_strong, M_weak, V_web, V_flange, h0)
    if h0 <= 0:
        raise ValueError('Braço entre mesas deve ser positivo.')
    top = N/2-M_strong/h0
    bottom = N/2+M_strong/h0
    return dict(top=dict(N=top, moment=M_weak/2, shear=V_flange/2),
                bottom=dict(N=bottom, moment=M_weak/2, shear=V_flange/2),
                web_shear=V_web,
                residual=dict(N=top+bottom-N, M_strong=(bottom-top)*h0/2-M_strong,
                              M_weak=0., V_flange=0., V_web=0.))

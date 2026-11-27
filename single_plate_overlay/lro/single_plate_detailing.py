"""Single plate: short continuous fillets and actual flange clearances.

All dimensions are mm. Assembly clearance is an input, not added material.
The fillet rule below does not apply to intermittent welds (6.2.6.2.4).
"""
import math


def effective_fillet_leg(length, specified_leg):
    """NBR 8800 6.2.6.2.3: the calculation leg cannot exceed L/4."""
    if not all(math.isfinite(v) and v > 0 for v in (length, specified_leg)):
        raise ValueError('Comprimento e perna da solda devem ser positivos e finitos.')
    return min(specified_leg, length / 4.)


def short_fillet_note(length, specified_leg, label):
    if length >= max(40., 4. * specified_leg):
        return None
    design_leg = effective_fillet_leg(length, specified_leg)
    return (f'Solda {label}: comprimento útil de {length:.2f} mm inferior a max(4w; 40 mm). '
            f'Aplicada a alternativa para filete contínuo: wcalc = min(w; L/4) = '
            f'{design_leg:.2f} mm, para perna especificada de {specified_leg:.2f} mm. '
            'Cálculo mantido com a perna efetiva; conferir execução do cordão.')


def beam_flange_clearances(c):
    """Exact separation of the side-view contours, including both cope zones.

    Support flange projection is measured from the near web face, as is gap.
    Supported web/flanges fill the depth at the support cross-section. The
    coped prism and the uncut continuation are separate intervals so a short
    or shallow cope cannot conceal a true overlap. Radii and tool envelopes
    remain separate checks in engine.geometry.
    """
    if c.kind != 'beam_web':
        return []
    projection = (c.support.bf - c.support.tw) / 2.
    low, high = c.beam_level, c.beam_level + c.beam.d
    if c.cope == 'none':
        pieces = [(c.gap, math.inf, low, high)]
    else:
        pieces = [(c.gap, c.gap + c.cope_length, low + c.coped_top, high - c.coped_bottom),
                  (c.gap + c.cope_length, math.inf, low, high)]
    result = []
    tol = 1e-9
    for name, flo, fhi in [('superior', 0., c.support.tf),
                           ('inferior', c.support.d - c.support.tf, c.support.d)]:
        distances = []
        overlap = False
        for x0, x1, y0, y1 in pieces:
            dx = max(0., x0 - projection, -x1)
            dy = max(0., y0 - fhi, flo - y1)
            distances.append(math.hypot(dx, dy))
            overlap |= (min(x1, projection) - max(x0, 0.) > tol
                        and min(y1, fhi) - max(y0, flo) > tol)
        distance = min(distances)
        result.append(dict(flange=name, physical_overlap=overlap,
                           clearance_mm=distance, requested_clearance_mm=c.clearance,
                           clearance_satisfied=distance + tol >= c.clearance,
                           support_projection_mm=projection))
    return result

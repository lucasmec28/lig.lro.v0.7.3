"""Solid equal-leg fillets and unbonded seats of the rib T joints."""
import math


def weld_name(rib, side):
    return f"W_{rib.id}_{'P' if side == 1 else 'M'}"


def add_fillets(occ, groups, rib, top, leg):
    if not 0 < leg <= rib.flat:
        raise ValueError("The full-length fillet requires the straight end of the rib to fit its leg")

    def prism(vertices, direction):
        points = [occ.addPoint(*v) for v in vertices]
        edges = [occ.addLine(p, points[(i+1) % 3]) for i, p in enumerate(points)]
        face = occ.addPlaneSurface([occ.addCurveLoop(edges)])
        return [t for t in occ.extrude([(2, face)], *direction) if t[0] == 3]

    for side in (-1, 1):
        vx, vy = -side*rib.uy, side*rib.ux
        x, y = rib.x+vx*rib.thickness/2, rib.y+vy*rib.thickness/2
        root = (x,y,top)
        outer = (x+vx*leg,y+vy*leg,top)
        horizontal = prism([root, outer, (x,y,top+leg)], (rib.ux*rib.length,rib.uy*rib.length,0))
        if rib.family == 'web':
            vertical = prism([root, outer, (x+rib.ux*leg,y+rib.uy*leg,top)], (0,0,rib.height))
            horizontal, _ = occ.fuse(horizontal, vertical)
        groups[weld_name(rib, side)] = horizontal


def washer_gap(c, rib, leg):
    """Signed transverse clearance to a square upper washer overlapping the run."""
    gaps = []
    for x, y in c.anchor_coordinates:
        dx, dy = x-rib.x, y-rib.y
        u = dx*rib.ux+dy*rib.uy
        half = c.anchor_washer_side/2
        if max(0., u-half) < min(rib.length, u+half):
            v = abs(-dx*rib.uy+dy*rib.ux)
            gaps.append(v-half-rib.thickness/2-leg)
    return min(gaps, default=math.inf)

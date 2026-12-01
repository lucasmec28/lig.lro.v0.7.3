"""Plan clearance in mm from a square upper washer to the rib and both weld toes."""
import math


def clearance(rib, leg, washer_side, x, y):
    # Local axes follow the rib and its normal. All ribs are parallel to
    # one of the plate axes, so the washer is square in these axes as well.
    dx, dy = x-rib.x, y-rib.y
    u = dx*rib.ux + dy*rib.uy
    v = -dx*rib.uy + dy*rib.ux
    half = washer_side/2
    longitudinal = max(-u, u-rib.length) - half
    transverse = abs(v) - rib.thickness/2 - leg - half
    if max(longitudinal, transverse) <= 0:
        return max(longitudinal, transverse)
    return math.hypot(max(0., longitudinal), max(0., transverse))

"""Integrate elastic steel section forces at explicit physical cut locations.

These are stress-field diagnostics, not rod/weld/rib resistance checks. Cut
location and quadrature are recorded; integration and FE mesh sensitivity
must be checked separately. Tension is positive on a section normal to +z.
"""
import math
import numpy as np


def circular_section(stress_at,center,radius,*,radial_order=12,angular_order=48):
    center=np.asarray(center,float)
    if (center.shape!=(3,) or not np.isfinite(center).all() or
            not np.isfinite(radius) or radius<=0 or radial_order<2 or angular_order<4):
        raise ValueError('Invalid circular section or quadrature')
    xi,wi=np.polynomial.legendre.leggauss(radial_order)
    force=np.zeros(3);moment=np.zeros(3);area=0.
    for q,w in zip(xi,wi):
        r=radius*(q+1)/2
        da=w*radius/2*r*2*math.pi/angular_order
        for j in range(angular_order):
            angle=2*math.pi*(j+.5)/angular_order
            offset=np.array([r*math.cos(angle),r*math.sin(angle),0.])
            traction=np.asarray(stress_at(*(center+offset)),float)[:,2]
            if not np.isfinite(traction).all():raise ValueError('Nonfinite section stress')
            force+=traction*da;moment+=np.cross(offset,traction)*da;area+=da
    return {'center_mm':center.tolist(),'radius_mm':radius,'normal':[0.,0.,1.],
            'force_N':force.tolist(),'moment_Nmm':moment.tolist(),'area_mm2':area,
            'radial_order':radial_order,'angular_order':angular_order,'qualified_for_design':False}

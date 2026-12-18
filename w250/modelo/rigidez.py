"""R27. Escala de Winkler (mm, N, MPa). Triagem numérica, sem aprovação automática."""
from math import isfinite, pi, sqrt
if __package__:
    from .geometria import geometria
    from .bitolas import BITOLAS
else:
    from geometria import geometria
    from bitolas import BITOLAS

FATORES=(1., .5, 2., 4.)

def estimar(t,tipo,h=900.,fck=25.,*,perfil=None):
    """Nota técnica Winkler subsoil model for foundation pad, 2023, pp. 3 e 6.
    A limitação pela área líquida e as razões de sensibilidade são escolhas do estudo.
    """
    if tipo not in BITOLAS or not all(isfinite(x) and x>0 for x in (h,t,fck)) or not 20<=fck<=60:
        raise ValueError('Verifique a chapa, a altura de concreto e o fck entre 20 e 60 MPa.')
    g=geometria(perfil,tipo)
    b,l,d=float(g.B),float(g.L),BITOLAS[tipo].furo
    # Escala secante estimada para agregado de coeficiente 1. Sem acréscimo resistente.
    eci=5600*sqrt(fck) if fck<=50 else 21500*(fck/10+1.25)**(1/3)
    ec=eci*min(1.,.8+.2*fck/80.)
    fjd=.6*2*fck/1.5
    c=t*sqrt(250./(3*fjd))
    estimada=4*b*c+2*c*(l-c)
    liquida=b*l-pi*d*d
    a=min(estimada,liquida)
    if a<=0:raise ValueError('Área equivalente inválida.')
    k=ec/(1.85*sqrt(a))*(1+1/(h/(.5*b)+.3))
    return dict(k0=k,Ec_MPa=ec,fck=fck,h=h,b=b,l=l,t=t,furo=d,c_mm=c,A_est=estimada,A_liq=liquida,
                A_k=a,limitada=estimada>liquida,fatores=list(FATORES),automatico=False)

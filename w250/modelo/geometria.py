"""Geometria em mm de uma seção I/H centrada, com mesas iguais e paralelas."""
from math import ceil, isfinite
from types import SimpleNamespace
if __package__:
    from .bitolas import BITOLAS
else:
    from bitolas import BITOLAS

REFERENCIA = dict(nome="W 250 × 44,8", d=266., bf=148., tw=7.6, tf=13., r=10.)
MEDIDAS = ("d", "bf", "tw", "tf", "r")


def perfil(p=None):
    """Confere a seção antes de usá-la em qualquer desenho, malha ou cálculo."""
    if p is None:
        return REFERENCIA.copy()
    if not isinstance(p, dict) or set(p) != set(REFERENCIA):
        raise ValueError("Informe nome, d, bf, tw, tf e raio r da seção I/H.")
    nome = p["nome"]
    if (not isinstance(nome, str) or not nome.strip() or len(nome) > 80
            or not nome.isprintable()):
        raise ValueError("Informe um nome de perfil em uma linha com até 80 caracteres.")
    for chave in MEDIDAS:
        x = p[chave]
        if (isinstance(x, bool) or not isinstance(x, (int, float))
                or not 0 <= x <= 1.e4 or not isfinite(x) or abs(x-round(x, 4)) > 1.e-8):
            raise ValueError("Dimensões do perfil em mm, entre 0 e 10.000, com até quatro decimais.")
    v = {k: round(float(p[k]), 4) for k in MEDIDAS}
    d, bf, tw, tf, r = v.values()
    if min(tw, tf) < .1 or 0 < r < .1:
        raise ValueError("A malha exige espessuras de pelo menos 0,1 mm e raio nulo ou a partir de 0,1 mm.")
    # O detalhe reserva espaço para terminações e para a transição até os raios.
    s = max(r, 10.) + 1.
    if d/2 - tf - s <= 8. or (bf-tw)/2 - s <= 9.:
        raise ValueError("A seção não deixa trecho reto suficiente na alma ou nas mesas para a malha de solda.")
    return dict(nome=nome.strip(), **v)


def geometria(p=None, tipo="D38"):
    """Mantém o detalhe de referência e amplia a chapa e a furação se necessário."""
    if not isinstance(tipo, str) or tipo not in BITOLAS:
        raise ValueError("Verifique o tipo de haste.")
    v = perfil(p)
    xw, xf, ye = v["tw"]/2, v["bf"]/2, v["d"]/2
    yi = round(ye-v["tf"], 8)
    # Reserva mínima de 10 mm e mais 1 mm até a ponta de cada cordão.
    s = max(v["r"], 10.)
    xi, ya = round(xw+s+1., 8), round(yi-s-1., 8)
    b = BITOLAS[tipo]
    ax = max(b.ax_min, 5.*ceil((xf + b.dx)/5))
    ay = max(b.ay_min, 5.*ceil((ye + b.dy)/5))
    borda = b.borda
    return SimpleNamespace(**v, perfil=v, xw=xw, xf=xf, yi=yi, ye=ye,
                           xi=xi, ya=ya, s=s, ax=ax, ay=ay, borda=borda,
                           B=2*(ax+borda), L=2*(ay+borda), H=max(1330.,5*v["d"]),
                           hastes=((ax,-ay),(-ax,-ay),(ax,ay),(-ax,ay)),
                           referencia=all(v[k] == REFERENCIA[k] for k in MEDIDAS))

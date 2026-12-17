"""Triagem por região do campo de contato do apoio deformável W250."""
from math import isfinite

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components

from .campos import assinatura
from .geometria import geometria


def _igual(x, y, atol=1.e-7):
    if np.shape(x) != np.shape(y) or not np.allclose(x, y, atol=atol, rtol=1.e-9):
        raise ValueError("O campo de pressão diverge da solução de apoio.")


def _regioes(xy, elementos, ativos, forca, area, p, limite):
    """Ligar apenas vizinhos ativos sobre arestas de quadriláteros da chapa."""
    e = np.asarray(elementos)
    n = len(xy)
    if (e.ndim != 2 or e.shape[1] != 4 or not len(e) or e.dtype.kind not in "iu"
            or e.min() < 0 or e.max() >= n or np.unique(e).size != n):
        raise ValueError("Conectividade inválida no campo de pressão.")
    # A ordem cíclica impede que uma diagonal seja lida como aresta.
    vertices = xy[e]
    lados = np.roll(vertices, -1, axis=1) - vertices
    prox = np.roll(lados, -1, axis=1)
    cruz = lados[:, :, 0]*prox[:, :, 1] - lados[:, :, 1]*prox[:, :, 0]
    if not np.all(np.all(cruz > 0, axis=1) | np.all(cruz < 0, axis=1)):
        raise ValueError("Quadrilátero degenerado ou fora da ordem cíclica.")
    i, j = e.ravel(), np.roll(e, -1, axis=1).ravel()
    usar = ativos[i] & ativos[j]
    grafo = csr_matrix((np.ones(usar.sum(), bool), (i[usar], j[usar])), shape=(n, n))
    _, grupo = connected_components(grafo, directed=False)
    regioes = []
    for numero, g in enumerate(np.unique(grupo[ativos]), 1):
        nos = grupo == g
        f, a = float(forca[nos].sum()), float(area[nos].sum())
        media, pico = f/a, float(p[nos].max())
        regioes.append(dict(id=numero, C_kN=f/1000, area_mm2=a,
                            centro_mm=(forca[nos] @ xy[nos]/f).tolist(),
                            media_MPa=media, pico_MPa=pico, Umedia=media/limite,
                            Upico=pico/limite))
    return regioes


def verificar(obj, limite_MPa):
    """Conservar o pico nodal integral e separar a parcela residual de reação.

    As regiões usam a área tributária dos nós com força > 1e-4 N, como
    verificar_campo. A referência é fornecida pelo cálculo de apoio. A média
    por região é descritiva e não redistribui a pressão.
    """
    try:
        return _verificar(obj, limite_MPa)
    except (KeyError, TypeError, AttributeError, OverflowError) as erro:
        raise ValueError("Dados incompletos ou inválidos para avaliar a pressão.") from erro


def _verificar(obj, limite):
    r, a, campo = obj["resumo"], obj["apoio"], obj.get("campos")
    k, C, A = r.get("k_N_mm3"), float(r["C"]), float(a["area_ativa_mm2"])
    if (not isfinite(limite) or limite <= 0 or not isfinite(C) or C < 0
            or not isfinite(A) or A < 0 or a["C_kN"] < 0
            or a.get("k_N_mm3") != k or (k is not None and (not isfinite(k) or k <= 0))):
        raise ValueError("Referência, reação, área ou rigidez de apoio inválida.")
    _igual(C, a["C_kN"])
    limite = float(limite)
    base = dict(k_N_mm3=None if k is None else float(k), C_kN=C, area_mm2=A,
                limite_MPa=limite, regioes=[], regiao_critica=None, residuo_N=None,
                pico_MPa=None, Upico=None, automatico=False)
    if k is None:
        if campo is not None and campo.get("p_MPa") is not None:
            raise ValueError("Campo de pressão deformável incompatível com apoio rígido.")
        return dict(base, estado="rigido")
    if campo is None or campo.get("p_MPa") is None:
        return dict(base, estado="sem_campo")
    if ("assinatura" in campo or r.get("perfil") is not None) and campo.get("assinatura") != assinatura(obj):
        raise ValueError("Campo de pressão de outra solução.")
    xy, area, p, dz = (np.asarray(campo[t], float)
                       for t in ("xy_mm", "area_mm2", "p_MPa", "dz_mm"))
    if (xy.ndim != 2 or xy.shape[1] != 2 or not len(xy) or not np.isfinite(xy).all()
            or not all(v.shape == (len(xy),) and np.isfinite(v).all() for v in (area, p, dz))
            or area.min() <= 0 or p.min() < 0):
        raise ValueError("Dados nodais inválidos no campo de pressão.")
    if r.get("perfil") is not None:
        g = geometria(r["perfil"], r["tipo"])
        _igual(xy.max(0), [g.B/2, g.L/2])
        _igual(xy.min(0), [-g.B/2, -g.L/2])
        _igual(float(area.sum()), g.B*g.L - np.pi*r["furo"]**2)
    _igual(p, k*np.maximum(-dz, 0.), 1.e-9)
    _igual(float(p.max()), a["pico_MPa"])
    _igual(float(area.sum()), a["area_bruta_menos_furos_mm2"])
    forca = area*p
    ativos = forca > 1.e-4
    _igual(forca.sum()/1000, C)
    _igual(area[ativos].sum(), A)
    if forca.sum() > .01:
        _igual(forca @ xy/forca.sum(), a["centro_mm"])
    regioes = _regioes(xy, campo["elementos"], ativos, forca, area, p, limite)
    residuo = float(forca[~ativos].sum())
    _igual(sum(q["C_kN"] for q in regioes) + residuo/1000, C)
    pico = float(p.max())
    indice = pico/limite
    if not isfinite(indice):
        raise ValueError("Índice de pressão não finito.")
    critica = next((q["id"] for q in regioes if q["pico_MPa"] == pico), None)
    estado = "sem_excesso" if regioes else "sem_contato"
    if indice > 1:
        estado = "rever_pressao"
    return dict(base, estado=estado, regioes=regioes, regiao_critica=critica,
                residuo_N=residuo, pico_MPa=pico, Upico=indice)

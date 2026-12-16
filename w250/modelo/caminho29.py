"""R29. Campo suplementar para um caminho de corte prescrito, em N e mm.

A escolha da fileira é uma hipótese estática para uma placa centrada, sem
torção e sem atrito. Não se simula a ordem de encosto nem o deslizamento.
A tração mantém a mola e o apoio unilateral da arruela da análise original,
inclusive no estudo com filete periférico. O filete transfere aqui o corte
e o seu binário. Não se atribui a ele rigidez axial adicional.
"""
import numpy as np


def repartir(xy, corte, caminho):
    """Ação horizontal das quatro hastes sobre a fundação, na ordem da malha."""
    xy = np.asarray(xy, float)
    v = np.asarray(corte, float)
    if (xy.shape != (4, 2) or v.shape != (2,) or not np.isfinite(v).all()
            or not np.isfinite(xy).all() or min(abs(xy[0])) <= 0
            or not np.all(abs(xy) == abs(xy[0])) or len(set(map(tuple, xy))) != 4):
        raise ValueError("Use quatro hastes em retângulo centrado e duas componentes finitas.")
    if caminho == "solta":
        return np.where(np.sign(xy) == np.sign(v), v/2, 0.)
    if caminho == "soldada":
        return np.tile(v/4, (4, 1))
    raise ValueError("O caminho de corte deve ser solta ou soldada.")


def _semicirculo(delta, f):
    """Pressão radial proporcional ao cosseno no semicírculo comprimido.

    Os nós da circunferência estão igualmente espaçados e têm antípodas.
    A direção radial é medida do centro do furo para a chapa.
    """
    norma = np.linalg.norm(delta, axis=1)
    e = delta / norma[:, None]
    w = np.maximum(e @ f, 0.)
    return np.column_stack((e * (4/len(e)*w[:, None]), np.zeros(len(e))))


def _perimetro(delta, f, e):
    """Corte distribuído no contorno quadrado e binário com braço adicional e."""
    # Os nós equidistantes do contorno têm o mesmo comprimento tributário.
    # Somatório local de x.Fz = -e.Fx e de y.Fz = -e.Fy.
    grad = np.linalg.solve(delta.T @ delta, -e*f)
    return np.column_stack((np.tile(f/len(delta), (len(delta), 1)), delta @ grad))


def aplicar(q, caminho):
    """Troca o contato radial por forças prescritas, preservando o apoio vertical."""
    if hasattr(q, "caminho"):
        raise ValueError("Caminho de cisalhamento já aplicado.")
    xy = q.xyz[-4:, :2]
    v = repartir(xy, q.applied[:2], caminho)
    z = (q.t+q.par.ta)/2 if caminho == "soldada" else 0.
    nodais = []
    for j, (centro, forca) in enumerate(zip(xy, -v)):
        if caminho == "solta":
            ids = q.ring[j] + (q.n//2)*q.nn
            carga = _semicirculo(q.xyz[ids, :2]-centro, forca)
        else:
            # Só o perímetro da arruela, na face superior da placa.
            faixa = np.unique(q.c[q.pads[j]])
            borda = np.max(abs(q.xy[faixa]-centro), axis=1)
            ids = faixa[np.isclose(borda, q.par.pad, atol=1.e-7, rtol=0)] + q.n*q.nn
            carga = _perimetro(q.xyz[ids, :2]-centro, forca, q.par.ta/2)
        # Conferir a redução ao centro da haste antes de transferir as cargas.
        df = np.linalg.norm(carga.sum(0)-np.r_[forca, 0.])
        dm = np.linalg.norm(np.cross(q.xyz[ids]-np.r_[centro, z], carga).sum(0))
        if df > 1.e-3 or dm > .1:
            raise ValueError("Carga nodal incompatível com o centro de transferência do corte.")
        nodais.append((ids, carga))
    for j, (ids, carga) in enumerate(nodais):
        q.ks[q.g.rings[j]] = 0.
        q.load[ids] += carga
    # q.applied segue com as ações no perfil para conferir o corte nas soldas.
    q.f[:q.load.size] = q.load.ravel()
    q.caminho = caminho
    q.corte29 = v
    q.z_corte_mm = z
    q.par.arm += z
    q.par.soldada = caminho == "soldada"


def vinculos(q):
    """Retirar só os movimentos de corpo rígido livres no plano da chapa."""
    if q.caso != "B":
        # Duas reflexões. Não sobram translações X/Y nem giro Z.
        return np.array([], dtype=int)
    def no(x):
        i, = np.flatnonzero((q.xy[:, 0] == x) & (q.xy[:, 1] == 0.))
        return i + q.nn*(q.n//2)
    origem = 3*no(0.)
    if hasattr(q, "espelho"):
        # Uma reflexão. Só resta a translação paralela ao plano de simetria.
        return np.array([origem + 1-q.espelho])
    return np.array([origem, origem+1, 3*no(q.xy[:, 0].max())+1])


def conferir(q, R, P, res, fixos):
    """Checagem do conjunto com o plano real da transferência horizontal."""
    R[:, :2] = q.corte29
    xyz = q.xyz[-4:].copy()
    xyz[:, 2] = q.z_corte_mm
    df = R.sum(0)-np.array([0., 0., P.sum()])-q.applied[:3]
    dm = np.cross(xyz, R).sum(0)-np.array([P@q.xy[:, 1], -P@q.xy[:, 0], 0.])-q.applied[3:]
    erros = dict(reacao_vinculos_N=float(np.linalg.norm(res[fixos])),
                 erro_F_N=float(np.linalg.norm(df)), erro_M_Nmm=float(np.linalg.norm(dm)))
    if not (erros["reacao_vinculos_N"] < .01 and erros["erro_F_N"] < .1 and erros["erro_M_Nmm"] < 20.):
        raise ValueError("Equilíbrio externo do caminho de corte não confirmado.")
    q.controle29 = erros

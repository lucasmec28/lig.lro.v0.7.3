"""MEF com trajetórias prescritas de corte, sem arquivos externos."""
from types import SimpleNamespace
import numpy as np
import pytest
from w250.modelo.caminho29 import aplicar, conferir, repartir, vinculos


CENTROS = np.array([[120., -185.], [-120., -185.], [120., 185.], [-120., 185.]])


def apoio(corte):
    """Quatro furos discretizados em 16 pontos e quatro perímetros quadrados."""
    theta = np.arange(16)*np.pi/8
    circulo = 25*np.stack((np.cos(theta), np.sin(theta)), axis=1)
    quadrado = np.array([(x, y) for x in (-1, 0, 1) for y in (-1, 0, 1)
                         if x or y])*37.5
    xy = np.concatenate([np.array([[0., 0.], [170., 0.]])] +
                        [circulo + a for a in CENTROS] + [quadrado + a for a in CENTROS])
    nn = len(xy)
    xyz = np.concatenate([np.column_stack((xy, np.full(nn, z))) for z in [-16., 0., 16.]]
                         + [np.column_stack((CENTROS, np.zeros(4)))])
    return SimpleNamespace(xyz=xyz, xy=xy, nn=nn, n=2, t=32., caso='B',
                           par=SimpleNamespace(ta=12.5, pad=37.5, arm=95.05),
                           applied=np.r_[corte, 0., 0., 0., 0.],
                           ks=np.ones(64), g=SimpleNamespace(rings=[slice(i, i+16) for i in range(0, 64, 16)]),
                           ring=np.arange(2, 66).reshape(4, 16), c=np.arange(66, 98).reshape(4, 8),
                           pads=np.arange(4)[:, None], f=np.zeros(xyz.size+8), load=np.zeros_like(xyz))


@pytest.mark.parametrize("caminho", ["solta", "soldada"])
@pytest.mark.parametrize("corte", [(0., 0.), (48000., 0.), (0., -48000.), (12000., -16000.),
                                   (-12000., -16000.), (-12000., 16000.), (12000., 16000.)])
def test_acao_reacao(caminho, corte):
    q = apoio(corte)
    aplicar(q, caminho)
    np.testing.assert_allclose(q.corte29.sum(0), corte)
    np.testing.assert_allclose(q.load.sum(0), [*np.negative(corte), 0.], atol=1.e-8)
    np.testing.assert_allclose(q.f[:q.load.size], q.load.ravel())
    np.testing.assert_allclose(q.ks, 0.)
    z = 22.25 if caminho == "soldada" else 0.
    np.testing.assert_allclose(q.par.arm, 95.05+z)
    mx, my = z*corte[1], -z*corte[0]
    np.testing.assert_allclose(np.cross(q.xyz, q.load).sum(0), [mx, my, 0.], atol=1.e-8)
    # Isolar cada haste. Conferir a face e o quadrante da transferência.
    for i, (x, y) in enumerate(CENTROS):
        vizinhos = np.max(abs(q.xyz[:, :2]-[x, y]), axis=1) <= 37.5
        f = q.load[vizinhos]
        p = q.xyz[vizinhos]
        if caminho == "solta":
            vx = corte[0]/2 if x*corte[0] > 0 else 0.
            vy = corte[1]/2 if y*corte[1] > 0 else 0.
            r = p[:, :2]-[x, y]
            assert np.min(np.sum(f[:, :2]*r, axis=1)) >= -1.e-8
            np.testing.assert_allclose(f[:, 2], 0.)
            np.testing.assert_allclose(f[p[:, 2] != 0.], 0.)
        else:
            vx, vy = np.array(corte)/4
            np.testing.assert_allclose(f[p[:, 2] != 16.], 0.)
        np.testing.assert_allclose(q.corte29[i], [vx, vy])
        np.testing.assert_allclose(f.sum(0), [-vx, -vy, 0.], atol=1.e-8)
        np.testing.assert_allclose(np.cross(p-[x, y, z], f).sum(0), 0., atol=1.e-8)
    with pytest.raises(ValueError):
        aplicar(q, caminho)


def test_controle_equilibrio_com_e_sem_binario():
    q = apoio((12000., -16000.))
    aplicar(q, "soldada")
    R, P, res = np.zeros((4, 3)), np.zeros(q.nn), np.zeros_like(q.f)
    itens = vinculos(q)
    # Sem reequilíbrio vertical, aplicar V na arruela geraria momento residual.
    with pytest.raises(ValueError):
        conferir(q, R, P, res, itens)
    q.applied[3:5] = -q.z_corte_mm*q.applied[1], q.z_corte_mm*q.applied[0]
    conferir(q, R, P, res, itens)
    assert max(q.controle29.values()) == 0.
    res[itens[0]] = 1.
    with pytest.raises(ValueError):
        conferir(q, R, P, res, itens)


def test_apoios_minimos_e_recusa():
    q = apoio((1000., 500.))
    assert len(vinculos(q)) == 3
    q.espelho = 0
    assert vinculos(q).tolist() == [q.nn*3+1]
    q.espelho = 1
    assert vinculos(q).tolist() == [q.nn*3]
    q.caso = "C1"
    assert not len(vinculos(q))
    for xy, corte, modo in [(CENTROS, [1., 1.], "outro"), (CENTROS, [np.nan, 1.], "solta"),
                            (CENTROS+1., [1., 1.], "soldada"), (CENTROS[:3], [1., 1.], "solta")]:
        with pytest.raises(ValueError):
            repartir(xy, corte, modo)

"""A imagem preserva geometria, unidades, extremos e origem de cada campo."""
from io import BytesIO
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

import numpy as np
from PIL import Image
import pytest

from w250.dados import correspondente, ler
from w250.mapa_mef import arquivos, disponiveis, entrada, figura, obter


def test_mapa_solucoes_arquivadas():
    ids = set()
    for pacote in arquivos():
        with ZipFile(pacote) as z:
            nomes = {Path(k).stem for k in z.namelist()}
            assert not (ids & nomes)
            ids.update(nomes)
    assert len(ids) == 22
    assert ids == disponiveis()
    assert {"Bt32", "Bt44_5", "Mx15", "C1t32", "T1t32"} <= ids
    for k in sorted(ids):
        obj = ler(k)
        assert correspondente(entrada(obj)) == k
        campos = obter(obj)
        assert campos is not None, k
        xy = np.asarray(campos["xy_mm"])
        quad = xy[np.asarray(campos["elementos"])]
        area = .5 * np.sum(quad[:, :, 0] * np.roll(quad[:, :, 1], -1, axis=1)
                         - quad[:, :, 1] * np.roll(quad[:, :, 0], -1, axis=1), axis=1)
        assert min(area) > 0.
        # Quatro furos modelados por polígonos regulares de 16 lados.
        furos = 4 * 8 * (obj["resumo"]["furo"] / 2) ** 2 * np.sin(np.pi / 8)
        assert area.sum() == pytest.approx(np.prod(np.ptp(xy, axis=0)) - furos)
        assert max(campos["vm"]) == pytest.approx(obj["resumo"]["VM"], abs=1.e-6)
        assert min(campos["uz_mm"]) >= 0.
        if obj["resumo"]["C"] > 1.e-3:
            assert min(campos["uz_mm"]) < 1.e-9


def test_pequena_placa_com_membrana_e_flexao():
    """Contraprova analítica de quatro distribuições sobre seis hexaedros.

    O solver usa importações locais, por isso o ensaio roda no mesmo diretório
    e em processo independente, sem alterar os módulos já carregados pelo app.
    """
    teste = """
from types import SimpleNamespace
import numpy as np
from placa import leitura_placa
from campos import extrair
t=36.
xy=np.array([[-10.,-11.],[10.,-11.],[10.,11.],[-10.,11.]])
q=SimpleNamespace(xy=xy,c=np.array([[0,1,2,3]]),nn=4,nc=1,n=6,t=t,
                  level=8,par=SimpleNamespace(rad=25.))
q.xyz=np.array([(x,y,z) for z in np.linspace(-t/2,t/2,7) for x,y in xy]+[(120,185,0)]*4)
q.hexes=np.array([np.arange(i*4,i*4+8) for i in range(6)])
x,y,z=q.xyz.T
for m,b in [(100,0),(0,100),(40,90),(40,-90)]:
    # Tensão normal σx = m + 2 b z/t. Deslocamento rígido de 0,2 mm em z.
    E,nu=200000,.3
    eps=m/E
    k=b/(E*t/2)
    u=eps*x+k*x*z
    v=-nu*(eps*y+k*y*z)
    w=.2-nu*eps*z-k/2*(x*x-nu*y*y+nu*z*z)
    saida={'U':np.column_stack((u,v,w))}
    cache=[]
    controle=leitura_placa(q,saida,cache)
    dados=extrair(q,saida,cache)
    np.testing.assert_allclose(dados["vm"],[(m+abs(b))*1.10/250],atol=1e-10,rtol=0.)
    np.testing.assert_allclose(controle["VM_mem"]["indice"],m*1.10/250,atol=1e-10,rtol=0.)
    np.testing.assert_array_equal(dados["uz_mm"],w[:4])
"""
    subprocess.run([sys.executable, "-c", teste], check=True, timeout=30,
                   cwd=Path(__file__).resolve().parents[1] / "w250" / "modelo")


def test_sem_mapa_em_caso_incompativel():
    obj = ler("Bt32")
    obj["campos"] = obter(obj)
    obj["resumo"]["id"] = "Livre"
    assert obter(obj) is not None
    obj["resumo"]["Mx"] *= -1
    assert figura(obj) is None
    obj["resumo"]["Mx"] *= -1
    obj["placa"]["VM"]["x_mm"] += 1
    assert obter(obj) is None
    obj["placa"]["VM"]["x_mm"] -= 1
    obj["campos"]["uz_mm"][0] = float("nan")
    assert obter(obj) is None
    del obj["campos"]
    assert figura(obj) is None


def test_mapa_legivel_em_png():
    obj = ler("Bt44_5")
    png = figura(obj)
    with Image.open(BytesIO(png)) as im:
        assert im.format == "PNG" and im.width > 1500
        assert 1.8 < im.width / im.height < 2
        im.verify()


@pytest.mark.parametrize("caso", ("C1t32", "T1t32", "Mx15", "My15"))
def test_simetria_de_todo_campo(caso):
    """Reflexão nos eixos da geometria em ações puras, sem comparar só picos."""
    from scipy.spatial import cKDTree
    dados = obter(ler(caso))
    xy = np.array(dados["xy_mm"])
    centroides = xy[np.array(dados["elementos"])].mean(axis=1)
    for coord, valores in ((xy, dados["uz_mm"]), (centroides, dados["vm"])):
        busca = cKDTree(coord)
        for sinais in [(-1, 1), (1, -1)]:
            dist, ids = busca.query(coord * sinais)
            assert dist.max() < 1.e-8 and len(np.unique(ids)) == len(coord)
            diferenca = np.max(np.abs(np.array(valores) - np.array(valores)[ids]))
            if (caso == "Mx15" and sinais[1] < 0) or (caso == "My15" and sinais[0] < 0):
                assert diferenca > 1.e-7
            else:
                assert diferenca < 1.e-7

    if caso == "Mx15":
        assert xy[np.argmax(dados["uz_mm"]), 1] < 0
    elif caso == "My15":
        assert xy[np.argmax(dados["uz_mm"]), 0] > 0


def test_campos_ausentes_e_arquivo_invalido(tmp_path, monkeypatch):
    from w250 import mapa_mef
    obj = ler("Bt32")
    direto = dict(obj, campos=obter(obj))
    arquivo = tmp_path / "campos.zip"
    monkeypatch.setattr(mapa_mef, "ARQUIVO", arquivo)
    for _ in range(2):
        assert not mapa_mef.disponiveis()
        assert mapa_mef.obter(obj) is None
        assert mapa_mef.obter(direto) is direto["campos"]
        arquivo.write_bytes(b"zip incompleto")


def test_amplificacao_positiva_sem_alterar_o_contato():
    """Duas soluções do mesmo problema, sob B e sob 1,70 B."""
    base = obter(ler("Bt32"))
    amp = obter(ler("B170"))
    assert amp["xy_mm"] == base["xy_mm"]
    assert amp["elementos"] == base["elementos"]
    for k in ("vm", "uz_mm"):
        np.testing.assert_allclose(amp[k], 1.70 * np.array(base[k]), atol=1.e-7, rtol=0)

def test_falha_isolada_de_um_volume(tmp_path, monkeypatch):
    from w250 import mapa_mef
    import shutil
    a, b = arquivos()[:2]
    shutil.copyfile(a, tmp_path / "campos.zip")
    shutil.copyfile(b, tmp_path / "campos_B.zip")
    monkeypatch.setattr(mapa_mef, "ARQUIVO", tmp_path / "campos.zip")
    assert obter(ler("Bt32")) and obter(ler("Bt44_5"))
    (tmp_path / "campos_B.zip").write_bytes(b"incompleto")
    assert obter(ler("Bt32")) and obter(ler("Bt44_5")) is None

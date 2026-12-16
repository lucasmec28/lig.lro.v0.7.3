"""Contraprova das fileiras de Bt44_5 com arruelas soldadas. Executar como processo separado.

Use python estudos/r30_frente.py na raiz da R30. Os dados completos vão para
a saída padrão. O ensaio altera somente a distribuição prescrita no processo
local, preservando o MEF original do app e os seus arquivos.
"""
from pathlib import Path
import math
import sys
from unittest.mock import patch

import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from w250.dados import acervo29
from w250.sensibilidade import integrar, salvo
from w250.modelo.ancoragem import avaliar


def comparar(eixo, bx, by, posterior=False):
    # A rotina de execução do MEF também é usada pelo app em um processo isolado.
    sys.path.insert(0, str(RAIZ / "w250" / "modelo"))
    import caminho29
    import execucao
    p = dict(bx=bx, by=by, h=900., fck=25.)
    b = acervo29("soldada")
    obj = integrar(b, salvo(b, p), p, detalhe=dict(soldada=True))
    nome = ("fundo_" if posterior else "frente_") + "XY"[eixo]
    previsto = max((a for a in avaliar(obj, **p)["r30"]["cenarios"] if a["cenario"] == nome),
                   key=lambda a: a["Uel"])
    fator = previsto["fator"]

    def repartir(xy, v, caminho):
        assert caminho == "soldada"
        a = np.array(xy)
        cargas = np.tile(np.array(v)/4, (4, 1))
        # Faces +X e −Y do caso Bt44_5.
        ativa = a[:, 0] > 0 if eixo == 0 else a[:, 1] < 0
        if posterior:
            ativa = ~ativa
        cargas[:, eixo] = ativa * (v[eixo] / 2.)
        np.testing.assert_allclose(cargas.sum(axis=0), v)
        assert abs(a[:, 0] @ cargas[:, 1] - a[:, 1] @ cargas[:, 0]) < 1.e-7
        return cargas

    with patch.object(caminho29, "repartir", repartir), patch.object(execucao, "FATORES", (fator,)):
        m = 15. / math.sqrt(2.)
        res = execucao.calcular([-100., m, m, 12., -16.], t=44.5, d=10, alma=6,
                                 i=8, tipo="D38", hef=400., caminho="soldada",
                                 apoio_elastico=dict(h=900., fck=25.))
    sol = res["solucoes"][0]
    h = max(sol["hastes"], key=lambda a:a["Uel"])
    r = sol["resumo"]
    assert abs(r["Uel"] - h["Uel"]) < 1.e-7
    assert (previsto["Uel"] > 1) == (r["Uel"] > 1)
    print(dict(caso=nome, bx=bx, by=by, k_rel=fator, H=h["haste"], T=float(h["T_kN"]),
               Uel_pos=previsto["Uel"], Uel_MEF=r["Uel"], **r["controle_corte"]), flush=True)


if __name__ == "__main__":
    comparar(1, 750., 900., posterior=True)
    comparar(1, 1100., 1200.)
    comparar(0, 750., 900.)

"""Reprodução dos dez controles R29, sem recalcular a malha. Use na raiz do app."""
import csv
import sys
from pathlib import Path
from math import hypot, isclose

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from w250.dados import acervo29
from w250.modelo.ancoragem import avaliar
from w250.modelo.detalhe29 import aplicar
from w250.modelo.rigidez import FATORES
from w250.modelo.soldas import incorporar
from w250.sensibilidade import integrar, salvo

FUSTE = dict(bx=750., by=900., h=900., fck=25., fc_aci=25., graute=50., ex=0., ey=0.)


def linhas():
    for caminho in ("solta","soldada"):
        op = dict(soldada=caminho=="soldada", perna=6. if caminho=="soldada" else None)
        rigido = acervo29(caminho)
        pacote = salvo(rigido, FUSTE)
        estudado = integrar(rigido, pacote, FUSTE, detalhe=op)["estudo_apoio"]
        for fator,original in [(None,rigido), *zip(FATORES,pacote["solucoes"])]:
            obj = aplicar(incorporar(original), fck=FUSTE["fck"], **op)
            r = obj["resumo"]
            d = obj["r29"]
            h = obj["hastes"]
            anc = avaliar(obj, **FUSTE)["painel"]
            # Mesmas coordenadas em todas as linhas. O corte atua no plano do detalhe.
            cx,cy = obj["apoio"]["centro_mm"]
            z = d["z_mm"]
            C = r["C"]
            df = hypot(sum(t["Vx_kN"] for t in h)-12., sum(t["Vy_kN"] for t in h)+16.,
                       sum(t["T_kN"] for t in h)-C-100.)
            mx = sum(t["T_kN"]*t["y_mm"]-z*t["Vy_kN"] for t in h)-C*cy
            my = sum(z*t["Vx_kN"]-t["T_kN"]*t["x_mm"] for t in h)+C*cx
            mz = sum(t["x_mm"]*t["Vy_kN"]-t["y_mm"]*t["Vx_kN"] for t in h)
            dm = hypot(mx+15000/2**.5, my+15000/2**.5, mz)
            assert df*1000 < .1 and dm*1000 < 20
            ref = next(x for x in estudado["linhas"] if x["fator"]==fator)
            valores = dict(Uel=r["Uel"], Utransf=d["Utransf"], Uarruela=d["Uarruela"],
                           Umetal=d["Umetal"], Uanc=anc["U"], VM=r["VM"], Uq=r["Uq"], Uloc=r["Utr"])
            assert all(isclose(v,ref[k]) for k,v in valores.items())
            yield dict(arruela=caminho, apoio="rigido" if fator is None else str(fator)+" k0",
                       Vmax_kN=r["Vmax"], Tmax_kN=r["Tmax"], braco_mm=r["braco"], **valores,
                       Uflexao_arruela=max(a["Uflexao"] for a in d["arruelas"]),
                       Usolda_arruela=max(a["Usolda"] for a in d["arruelas"]),
                       erro_F_N=df*1000, erro_M_Nmm=dm*1000)


if __name__ == "__main__":
    resultados = list(linhas())
    out = csv.DictWriter(sys.stdout, fieldnames=list(resultados[0]), delimiter=";",lineterminator="\n")
    out.writeheader()
    for row in resultados:
        out.writerow({k:(format(v,".9g").replace(".",",") if isinstance(v,float) else v.replace(".",","))
                      for k,v in row.items()})

"""Reproduzir as 60 séries de regressão com o acervo, sem resolver o MEF novamente.

Executar na raiz do projeto com python estudos/r31_escopo.py [arquivo.csv].
Os 240 apoios incluem reutilização dos campos ao variar o fuste e o detalhe.
"""
import csv
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from w250.dados import acervo29, ler
from w250.modelo.ancoragem import avaliar
from w250.modelo import escopo31
from w250.sensibilidade import disponiveis, integrar, salvo


def resultados():
    for nome in disponiveis():
        for modo in ("solta","soldada"):
            origem = acervo29(modo) if nome=="Bt44_5" else ler(nome)
            d = dict(soldada=modo=="soldada", perna=6. if modo=="soldada" else None)
            for bx, by in [(750,900),(800,950),(850,1000)]:
                p = dict(bx=bx,by=by,h=900.,fck=25.)
                v = integrar(origem,salvo(origem,p),p,d)
                a = avaliar(v, **p)
                e = escopo31.avaliar(v,a)
                g = e["grupos"]
                assert not e["automatico"] and not e["validacao_integral"]
                assert g["U_final"] == max(l["Uanc"] for l in v["estudo_apoio"]["linhas"] if l["fator"])
                assert all(abs(sum(t["C_kN"] for t in q["regioes"])+q["residuo_N"]/1000-q["C_kN"])<1.e-7
                           for q in e["pressao"])
                assert g["U_grupo"] <= g["U_transicao"] <= g["U_final"]
                yield dict(caso=nome,arruela=modo,bx=bx,by=by,escopo=e["escopo"],chave=e["chave"],
                           caminho=e["transferencia"],excessos=" ".join(e["excessos"]),
                           **e["maximos"],
                           k_critico_anc=g["fator_critico"],k_pico=e["fator_pico"],
                           pico_MPa=max(q["pico_MPa"] for q in e["pressao"]),
                           Uel_original=a["r30"]["envoltoria"]["Uel"]["original"],
                           **{k:v for k,v in g.items() if k.startswith(("U_","muda_"))})


if __name__ == "__main__":
    itens = list(resultados())
    assert len(itens) == 60
    destino = Path(sys.argv[1] if len(sys.argv)>1 else "Comparacao_W250_R31.csv")
    with destino.open("w",encoding="utf-8-sig",newline="") as arq:
        w = csv.DictWriter(arq,fieldnames=list(dict.fromkeys(k for row in itens for k in row)),delimiter=";",lineterminator="\n")
        w.writeheader()
        for linha in itens:
            w.writerow({k:str(v).replace(".",",") if isinstance(v,float) else v for k,v in linha.items()})
    print("Séries",len(itens),"sem excesso",sum(not i["excessos"] for i in itens))
    for k in itens[0]:
        if k.startswith("muda_"):
            print(k,sum(i[k] for i in itens))

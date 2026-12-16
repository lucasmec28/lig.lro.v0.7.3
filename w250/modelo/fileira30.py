"""Sensibilidade local ao corte no retângulo de quatro hastes, em kN e mm.

Cada hipótese conserva Vx, Vy e o momento nulo no centro da chapa. Mantém
as trações do MEF nominal. Não determina a sequência de contatos, a resposta
da chapa ou uma nova superfície de ruptura do concreto.
"""
from itertools import combinations
from math import fsum, hypot, isclose, isfinite

from . import arruela29
from .caminho29 import repartir
from .detalhe29 import _haste


def _fileiras(xy, corte, painel):
    """Uma direção por vez. A componente ortogonal permanece nas quatro hastes."""
    for j, v in enumerate(corte):
        if not v:
            continue
        eixo = "XY"[j]
        largura = painel["bx" if j == 0 else "by"]
        desloc = painel["ex" if j == 0 else "ey"]
        sentido = 1 if v > 0 else -1
        coords = [sentido * p[j] for p in xy]
        s = max(coords) - min(coords)
        ca1 = largura / 2 - sentido * desloc - max(coords)
        if not isfinite(ca1) or ca1 <= 0:
            raise ValueError("Confira a distância entre a haste e a borda do fuste.")
        # Distância real até a face carregada, antes de limitar a projeção.
        # A igualdade entra como cautela. Nunca somar duas hipóteses de ruptura.
        fundo = s >= ca1 - 1.e-7
        pares = []
        for coord in coords:
            par = [c / 4 for c in corte]
            ativa = coord < 0 if fundo else coord > 0
            par[j] = v / 2 if ativa else 0.
            pares.append(tuple(par))
        yield ("fundo_" if fundo else "frente_") + eixo, pares, s, ca1


def _paralelas(xy, corte):
    """Extremos de reações paralelas a V, sem inversão de sentido ou torção.

    Os pesos não negativos somam 1 e anulam a soma dos momentos. Os vértices
    têm até dois pesos positivos. Trata-se de uma família de equilíbrio,
    sem garantia de que a folga e o assentamento permitam cada configuração.
    """
    vx, vy = corte
    norma = hypot(vx, vy)
    bracos = [(x * vy - y * vx) / norma for x, y in xy]
    for i, d in enumerate(bracos):
        if abs(d) < 1.e-10:
            bracos[i] = 0.
            pares = [(0., 0.)] * 4
            pares[i] = corte
            yield f"paralela_H{i+1}", pares, None, None
    for i, j in combinations(range(4), 2):
        a, b = bracos[i], bracos[j]
        if a * b >= 0:
            continue
        peso = b / (b - a)
        pares = [(0., 0.)] * 4
        pares[i] = (vx * peso, vy * peso)
        pares[j] = (vx * (1 - peso), vy * (1 - peso))
        yield f"paralela_H{i+1}H{j+1}", pares, None, None


def construir(obj, painel, phi_Vsa_kN):
    """Alternativas à solução de detalhe29.aplicar para um único apoio.

    UV_aco_ACI usa a resistência de corte informada pela ancoragem. A extensão
    da hipótese de fileira à flexão da raiz e à arruela é um controle adicional
    da LRO. Os índices de diferentes cenários não devem ser somados.
    """
    r, meta = obj["resumo"], obj["r29"]
    corte = tuple(0. if abs(r[k]) < 1.e-10 else r[k] for k in ("Vx", "Vy"))
    if not meta["acoplado"] or not any(corte):
        return []
    if not isfinite(phi_Vsa_kN) or phi_Vsa_kN <= 0:
        raise ValueError("Resistência do aço ao corte inválida.")
    hs = sorted(obj["hastes"], key=lambda h: h["haste"])
    if [h["haste"] for h in hs] != [1, 2, 3, 4]:
        raise ValueError("Confira as quatro hastes do caso nominal.")
    xy = [(h["x_mm"], h["y_mm"]) for h in hs]
    soldada = meta["soldada"]
    braco = r["t"] / 2 + r["graute"] + r["diametro"] / 2
    if soldada:
        braco += (r["t"] + r["ta"]) / 2
    if not isclose(braco, r["braco"], abs_tol=1.e-6):
        raise ValueError("O braço de transferência diverge do detalhe selecionado.")
    nominal = repartir(xy, corte, "soldada" if soldada else "solta").tolist()
    for h, (x, y) in zip(hs, nominal):
        if not hypot(h["Vx_kN"] - x, h["Vy_kN"] - y) < 1.e-6:
            raise ValueError("Corte nominal incompatível com o detalhe da arruela.")
    tmax = max(0., max(h["T_kN"] for h in hs))
    alternativas = _fileiras(xy, corte, painel) if soldada else _paralelas(xy, corte)
    resultado = []
    for nome, pares, s, ca1 in alternativas:
        # Na direção de um eixo a distribuição dianteira já é a nominal solta.
        if all(tuple(p) == tuple(q) for p, q in zip(pares, nominal)):
            continue
        fx, fy = zip(*pares)
        df = hypot(fsum(fx) - corte[0], fsum(fy) - corte[1])
        dm = abs(fsum(x * v - y * u for (x, y), (u, v) in zip(xy, pares)))
        if not (df < 1.e-7 and dm < 1.e-5):
            raise ValueError("A hipótese de distribuição não equilibra as ações de corte.")
        hastes, arruelas = [], []
        for h, (u, v) in zip(hs, pares):
            ar = arruela29.calcular(r, 1000 * max(0., h["T_kN"]), 1000 * hypot(u, v),
                                    soldada=soldada, perna=meta["perna"] if soldada else 6.)
            d = _haste(h, u, v, r, braco, ar, soldada, tmax, meta["fck"])
            d["UV_aco_ACI"] = d["V_kN"] / phi_Vsa_kN
            hastes.append(d)
            arruelas.append(dict(ar, haste=h["haste"]))
        resultado.append(dict(
            cenario=nome, s_mm=s, ca1_mm=ca1, hastes=hastes, arruelas=arruelas,
            Uel=max(h["Uel"] for h in hastes),
            Utransf=max(h["Utransf"] for h in hastes),
            Uarruela=max(a["U"] for a in arruelas),
            UV_aco_ACI=max(h["UV_aco_ACI"] for h in hastes),
            erro_V_kN=df, erro_Mz_kNmm=dm))
    return resultado

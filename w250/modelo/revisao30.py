"""Corte no aço e sensibilidade do detalhe. Nenhum cenário altera o MEF salvo."""
from .campos import assinatura
from .fileira30 import construir

INDICES = ("Uel", "Utransf", "Uarruela")


def identificacao(obj):
    """Impede exportar o controle de outra combinação, apoio ou arruela."""
    d = obj["r29"]
    return dict(mecanica=assinatura(obj), soldada=d["soldada"], perna=d["perna"],
                fck=d["fck"], rigido=obj["resumo"].get("k_N_mm3") is None, serie="estudo_apoio" in obj)


def _modelos(obj):
    serie = obj.get("estudo_apoio")
    if serie is None:
        yield None, obj
        return
    casos = serie["cenarios_armadura"]
    if sorted(c["fator"] for c in casos) != [.5, 1., 2., 4.]:
        raise ValueError("Série de apoios incompleta. Recalcule antes de verificar o corte.")
    k0 = serie["plano"]["k0"]
    for c in sorted(casos, key=lambda item: item["fator"]):
        m = c["modelo"]
        k = k0 * c["fator"]
        # Somente a rigidez muda. Os mapas e o resumo principal pertencem a k₀.
        if (c["k"] != k or m["resumo"]["k_N_mm3"] != k or
                obj["resumo"]["k_N_mm3"] != k0 or
                assinatura(dict(resumo=dict(m["resumo"], k_N_mm3=k0))) != assinatura(obj) or
                any(m["r29"][p] != obj["r29"][p] for p in ("soldada", "perna", "fck", "acoplado")) or
                (c["fator"] == 1 and m["hastes"] != obj["hastes"])):
            raise ValueError("Série de apoios incompatível com as hastes e o detalhe atual.")
        yield c["fator"], m


def verificar(obj, fuste, fv):
    """Vsa usa a repartição por fileira e a ação perpendicular mantida.

    A família de contatos paralelos com arruela solta é só sensibilidade.
    O corte nominal na quina já inclui Vx/2 e Vy/2 para as quatro hastes
    iguais. A troca da fileira do eixo não eleva o maior módulo nesse caso.
    """
    d = obj["r29"]
    corte = d["Vsd_kN"] > 0
    dados = dict(identificacao=identificacao(obj), automatico=False,
                 condicao=("sem_corte" if not corte else "historico" if not d["acoplado"]
                           else "montagem" if d["soldada"] else "triagem"),
                 nominal_aco_V=obj["resumo"]["Vmax"]/fv, cenarios=[])
    dados["aco_V"] = dados["nominal_aco_V"]
    originais = []
    for fator, modelo in _modelos(obj):
        r, meta = modelo["resumo"], modelo["r29"]
        originais.append(dict(fator=fator, Uel=r["Uel"], Utransf=meta["Utransf"],
                              Uarruela=meta["Uarruela"]))
        for caso in construir(modelo, fuste, fv):
            if meta["soldada"] and (fator is None or fator == 1):
                # Para a interação da ancoragem, comparar dentro do mesmo apoio.
                # Na série, cada chamada individual já fez o mesmo para o seu k.
                dados["aco_V"] = max(dados["aco_V"], caso["UV_aco_ACI"])
            dados["cenarios"].append(dict(caso, fator=fator))
    alternativas = dados["cenarios"]
    env = {}
    for nome in INDICES:
        original = max(l[nome] for l in originais)
        critico = max(alternativas, key=lambda c:c[nome], default=None)
        adicional = critico[nome] if critico else None
        env[nome] = dict(original=original, adicional=adicional,
                         maximo=max(original, adicional if adicional is not None else 0.),
                         cruza=adicional is not None and original <= 1 < adicional)
    dados["envoltoria"] = env
    dados["excessos"] = [ch for ch, item in env.items() if item["maximo"] > 1.]
    dados["muda"] = any(item["cruza"] for item in env.values())
    return dados

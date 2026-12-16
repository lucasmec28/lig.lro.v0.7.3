"""Leitura dos grupos de tração por apoio, sem alterar as verificações da R30.

ACI 318-19, Tabela 17.5.2 e R17.5.2, distingue o cone do grupo da resistência
individual do aço e do arrancamento. Os itens 17.6.2.3.2–3 e o PROFIS Design
Guide (2022), pp. 69–70, tratam das hastes tracionadas e da excentricidade
biaxial. A tolerância do MEF e a triagem de subconjuntos são escolhas do estudo.
"""
from math import fsum, isclose, isfinite

from .ancoragem import conferir_fuste, dados_fuste
from .campos import assinatura
from .rigidez import FATORES


def _etapas(grupo, positivo, transicao, final):
    # Índices de interação já calculados no mesmo apoio, com todos os outros
    # modos mantidos. O grupo T > 0 é uma comparação paralela à referência.
    if not (all(map(isfinite, (grupo, positivo, transicao, final))) and
            0 <= min(grupo, positivo) <= max(grupo, positivo) <= transicao <= final):
        raise ValueError("Índices incompatíveis na transição dos grupos de tração.")
    return dict(U_grupo=grupo, U_positivo=positivo, U_transicao=transicao, U_final=final,
                muda_transicao=grupo <= 1. < transicao,
                muda_subconjunto=transicao <= 1. < final, automatico=False)


def verificar(obj, anc):
    """Resume UM apoio. Em uma série integrada, obj contém somente as reações de k₀.

    'positivas' segue o sinal bruto do MEF. 'ativas' segue a referência R30,
    inclusive quando todas as trações são residuais. 'critico' identifica o
    cone mais solicitado, mesmo que outro modo governe a interação.
    """
    conferir_fuste(obj, anc)
    p = anc["painel"]
    tr = p["transicao"]
    cenarios = tr["cenarios"]
    referencia = cenarios[0]
    bruto = next(c for c in cenarios if c["bruto"])
    t = {h["haste"]: h["T_kN"] for h in obj["hastes"]}
    positivas = sorted(i for i, v in t.items() if v > 0)
    detalhes = anc["tracao"]["detalhes"]
    grupos = detalhes["grupos"]
    individuais = {g["hastes"][0]: g["T_kN"] for g in grupos + detalhes["subconjuntos"]
                   if len(g["hastes"]) == 1}
    if (len(t) != 4 or len(obj["hastes"]) != 4 or not all(map(isfinite, t.values()))
            or positivas != bruto["ativas"]
            or sorted(i for i in positivas if 1000.*t[i] > tr["tol_N"]) != tr["significativas"]
            or not isclose(fsum(t[i] for i in positivas), anc["Ttotal_kN"], rel_tol=1.e-12)
            or individuais != {i: t[i] for i in referencia["ativas"]}):
        raise ValueError("Trações incompatíveis com a ancoragem. Recalcule este apoio.")
    # O máximo do cone identifica a máscara mesmo em caso de empate na
    # interação por controle de aço, corte, arrancamento ou ruptura lateral.
    transicao = max(cenarios, key=lambda c: c["U_grupos"])
    critico = max(cenarios, key=lambda c: c["U_cone"])
    if (transicao["U_sem_subconjuntos_cone"] != p["U_sem_subconjuntos_cone"]
            or critico["U"] != p["U"]):
        raise ValueError("A envoltória da ancoragem diverge dos cenários de tração.")
    detalhe = obj.get("r29")
    caso = None
    if detalhe:
        caso = dict(mecanica=assinatura(dict(resumo=dict(obj["resumo"], k_N_mm3=None))),
                    soldada=detalhe["soldada"], perna=detalhe["perna"])
    return dict(
        caso=caso, significativas=list(tr["significativas"]),
        k_N_mm3=obj["resumo"].get("k_N_mm3"), fuste=dados_fuste(anc),
        ativas=list(referencia["ativas"]), positivas=positivas,
        incertas=list(tr["incertas"]), tol_N=tr["tol_N"],
        tracoes_N=[dict(haste=i, T_N=1000.*t[i]) for i in sorted(t)],
        grupos=[list(g["hastes"]) for g in grupos], critico=list(critico["critico"]),
        incluidas_transicao=list(transicao["incluidas"]),
        incluidas_final=list(critico["incluidas"]),
        U_cone_grupo=referencia["U_grupos"], U_cone_positivo=bruto["U_grupos"],
        U_cone_transicao=transicao["U_grupos"], U_cone_final=critico["U_cone"],
        muda_mascara=tr["muda"],
        **_etapas(referencia["U_sem_subconjuntos_cone"], bruto["U_sem_subconjuntos_cone"],
                  p["U_sem_subconjuntos_cone"], p["U"]))


def envolver(linhas):
    """Agrupa quatro apoios deformáveis ou um rígido isolado (fator None).

    As mudanças de etapa referem-se aos máximos da série. O cruzamento em
    cada apoio continua disponível nas linhas, inclusive quando outro apoio
    já excedia o limite. Nenhuma interação combina esforços de apoios distintos.
    """
    linhas = list(linhas)
    fatores = [l["fator"] for l in linhas]
    if fatores == [None]:
        if linhas[0]["k_N_mm3"] is not None:
            raise ValueError("A referência rígida não pode ter rigidez elástica.")
    else:
        if (any(f is None or isinstance(f, bool) for f in fatores)
                or sorted(fatores) != sorted(FATORES)):
            raise ValueError("Informe os quatro apoios deformáveis ou só o rígido.")
        linhas.sort(key=lambda l: l["fator"])
        nominal = next(l for l in linhas if l["fator"] == 1.)
        k0 = nominal["k_N_mm3"]
        if (k0 is None or not isfinite(k0) or k0 <= 0. or
                any(l["k_N_mm3"] != k0*l["fator"] or l["fuste"] != nominal["fuste"]
                    or l["caso"] != nominal["caso"]
                    for l in linhas)):
            raise ValueError("Rigidez, fuste ou caso incompatível com a série de apoios.")

    def mudou(chave):
        return any(l[chave] != linhas[0][chave] for l in linhas[1:])

    def maximo(chave):
        return max(l[chave] for l in linhas)

    pior = max(linhas, key=lambda l: l["U_final"])
    return dict(
        linhas=linhas, fator_critico=pior["fator"],
        muda_ativas=mudou("ativas"), muda_positivas=mudou("positivas"),
        muda_significativas=mudou("significativas"),
        muda_grupos=mudou("grupos"), muda_critico=mudou("critico"),
        muda_rigidez=min(l["U_final"] for l in linhas) <= 1. < pior["U_final"],
        muda_mascara=any(l["muda_mascara"] for l in linhas),
        **_etapas(maximo("U_grupo"), maximo("U_positivo"), maximo("U_transicao"),
                  pior["U_final"]))

"""Uma leitura das hipóteses de corte para a tela, o Word e o Markdown."""
from .premissas import indice_solda as ind
from .leitura29 import f


TOLERANCIA = ("Se as tolerâncias de montagem puderem mudar a fileira considerada, "
              "confira as duas posições e adote o resultado mais desfavorável.")


def apoio(fator):
    if fator is None:
        return "isolado"
    return "k₀" if fator == 1 else format(fator, "g").replace(".", ",") + " k₀"


def nome(caso):
    tipo, sufixo = caso["cenario"].split("_", 1)
    if tipo == "paralela":
        return "Contato " + sufixo.replace("H", " + H").removeprefix(" + ")
    return ("Posterior " if tipo == "fundo" else "Dianteira ") + sufixo


def _mais_solicitada(caso):
    return max(caso["hastes"], key=lambda h:h["Uel"])


def rotulo_apoio(d, c):
    if c["fator"] is not None:
        return apoio(c["fator"])
    return "rígido" if d["identificacao"]["rigido"] else "isolado"


def resumo(anc):
    d = anc["r30"]
    if d["condicao"] == "sem_corte":
        return "Sem corte externo. A folga não condiciona esta combinação. Conferir os demais componentes e a pressão no apoio."
    if d["condicao"] == "historico":
        return "Somente triagem. O acervo usa o contato original. Recalcular o MEF com o detalhe de arruela escolhido para verificar a repartição do corte."
    c = max(d["cenarios"], key=lambda a:a["Uel"])
    crit = _mais_solicitada(c)
    solta = d["condicao"] == "triagem"
    tipo = "Triagem com arruela solta." if solta else "Arruela soldada."
    rotulos = {"Uel":"a haste", "Utransf":"a transferência", "Uarruela":"a arruela"}
    itens = [rotulos[k] for k in d["excessos"]]
    if itens:
        acao = "Rever " + (", ".join(itens[:-1]) + " e " if len(itens) > 1 else "") + itens[-1] + "."
    else:
        acao = "Comprovar a transferência." if solta else "Confirmar centragem e mobilização das quatro hastes."
    return (f"{tipo} {acao} Uel máximo original {ind(d['envoltoria']['Uel']['original'])}. "
            f"{nome(c)} com Uel {ind(crit['Uel'])} em H{crit['haste']} no apoio {rotulo_apoio(d,c)}.")


def textos(anc, curta=False):
    d = anc["r30"]
    if not d["cenarios"]:
        return []
    soldada = d["condicao"] == "montagem"
    if soldada:
        nota = ("Confirmar centragem e mobilização das quatro hastes. O controle adicional mantém as trações do MEF. "
                "A flexão na raiz e a arruela são verificações de sensibilidade da LRO.")
    else:
        nota = ("Com corte e arruela solta, usar apenas como triagem. Os contatos alternativos equilibram as ações com as "
                "trações originais, sem prever o deslizamento. Comprovar a transferência em projeto.")
    if curta:
        return [nota]
    if soldada:
        geometria = {}
        for c in d["cenarios"]:
            sinal = "≥" if c["cenario"].startswith("fundo") else "<"
            s, ca = c["s_mm"], c["ca1_mm"]
            if sinal == "<" and f(s,2) == f(ca,2):
                geometria[nome(c)] = f"{f(s,2)} < c₁ (diferença inferior a 0,005 mm)"
            else:
                geometria[nome(c)] = f"{f(s,2)} {sinal} {f(ca,2)}"
        regra = ("Espaçamento e distância à borda em mm, um eixo por vez. " +
                 ". ".join(n+" com "+v for n,v in geometria.items()) +
                 ". A outra componente mantém a divisão por quatro.")
        aco = (f"ACI 318-19, 17.7.1.1 e R17.7.2.1. O índice de corte no aço passa de {ind(d['nominal_aco_V'])} "
               f"para {ind(d['aco_V'])} na ancoragem. A hipótese de fileira não altera os mapas do MEF.")
    else:
        regra = ("A força em cada contato é paralela ao corte total. As parcelas somam a resultante e anulam o momento "
                 "em torno do centro da chapa. A ordem de contato depende das folgas de montagem.")
        aco = ("A ancoragem mantém o corte da fileira dianteira por eixo. As reações paralelas são uma hipótese de "
               "sensibilidade local. Não se recalculam os cones ou a placa com essas reações.")
    return [nota, regra, aco]


def tabelas(anc, curta=False):
    """Haste e V correspondem a Uel. As duas últimas colunas são máximos independentes."""
    d = anc["r30"]
    if not d["cenarios"]:
        return []
    blocos = {}
    for caso in d["cenarios"]:
        blocos.setdefault(None if curta else caso["fator"], []).append(caso)
    linhas = []
    for grupo in blocos.values():
        c = max(grupo, key=lambda v:v["Uel"])
        h = _mais_solicitada(c)
        linhas.append([rotulo_apoio(d,c),nome(c),"H"+str(h["haste"]),f(h["V_kN"]),ind(h["Uel"]),
                       ind(max(v["Utransf"] for v in grupo)),ind(max(v["Uarruela"] for v in grupo))])
    return [("Corte alternativo por haste e máximos independentes",
             ["Apoio","Caso de Uel","Haste","V (kN)","Uel","Transf. máx.","Arruela máx."],linhas)]

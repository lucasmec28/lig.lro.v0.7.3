"""Leitura comum à tela e às memórias. Limites avaliados antes do arredondamento."""
from .premissas import indice_solda

ROTULOS = {
    "detalhe":"Detalhe em estudo",
    "secao":"Seção I/H em estudo",
    "fora":"Fora do domínio brasileiro de apoio",
    "experimental":"Penetração total em estudo",
    "referencia":"Referência parcial",
    "triagem":"Triagem com arruela solta",
    "pendente":"Montagem por confirmar",
    "rever":"Excesso com arruela soldada",
    "condicional":"Montagem declarada, uso condicional",
    "sem_corte":"Filetes sem corte externo",
}


def _apoio(f):
    return "Rígido" if f is None else format(f,"g").replace(".",",")+" k₀"


def _ids(ids):
    return " ".join(f"H{i}" for i in ids) or "—"


def resumo(e):
    if e["excessos"]:
        s = "Rever " + ", ".join(e["excessos"][:4]) + (" e outros" if len(e["excessos"]) > 4 else "")
    elif e["pendencias"]:
        s = "Há verificações pendentes"
    else:
        s = "Sem excesso nos controles locais"
    return f'{ROTULOS[e["escopo"]]} • {s}. Sem aprovação automática.'


def textos(e, curta=False):
    g = e["grupos"]
    montagem = {
        "sem_corte":"A combinação dispensa a verificação da folga ao corte.",
        "triagem":"A arruela solta exige comprovação independente do caminho do corte.",
        "historico":"Campo anterior ao detalhe. Recalcular com o corte na posição adotada.",
        "montagem":("Montagem declarada pelo projetista em " + e["documento"] + ". Confirmar em obra."
                    if e["declarada"] else "V/4 depende de ajuste e mobilização das quatro hastes. Falta comprovação da montagem."),
    }[e["condicao"]]
    if e["penetracao"]:
        montagem += " A junta com penetração total é experimental."
    if e["rigido"]:
        montagem += " Apoio rígido isolado."
    if e["transferencia"] == "rever":
        montagem += " Há excesso no caminho de corte."
    if e["rigido"]:
        pressao = "Sem pico local disponível. Recalcular nas quatro rigidezes de apoio."
    else:
        pressao = ("Pico local acima da referência. Rever o contato." if e["maximos"]["Upico"] > 1 else
                   "Picos locais dentro da referência elástica do estudo.")
        pressao += " A média de cada região é apenas informativa."
    if e["escopo"] == "fora":
        pressao = "fck acima de 50 MPa. Pressão fora do domínio considerado."
    else:
        pressao += " Referência sem confinamento de " + indice_solda(e["limite_MPa"]) + " MPa."
    etapas = (f'Ancoragem • referência {indice_solda(g["U_grupo"])}, transição '
              f'{indice_solda(g["U_transicao"])} e controle final {indice_solda(g["U_final"])}.')
    if g["muda_transicao"]:
        etapas += " A inclusão de trações quase nulas leva o máximo acima de 1."
    if g["muda_subconjunto"]:
        etapas += " Só a triagem adicional de subconjuntos leva o máximo acima de 1."
    if g["muda_rigidez"]:
        etapas += " A rigidez altera o atendimento."
    if g["muda_significativas"]:
        etapas += " Mudam as hastes com tração significativa."
    elif g["muda_ativas"] or g["muda_positivas"]:
        etapas += " A mudança de grupo envolve trações residuais."
    campanha = {
        "externa":"Entrada fora das 60 séries de referência.",
        "reproduzida":"Índices reproduzidos na campanha numérica.",
        "diverge":"Atenção. Índices divergentes da campanha numérica.",
        "indisponivel":"Campanha numérica indisponível."
    }[e["cobertura"]]
    saida = [montagem, pressao, etapas, campanha]
    if not curta:
        saida.extend([
            "A pressão de referência usa 0,85 fck/1,40 para ELU normal, concreto de peso normal aos 28 dias ou mais. "
            "O pico nodal sem alisamento é um controle da LRO. Confirmar a malha e as condições de apoio.",
            "Contam-se regiões ligadas por arestas ativas. As hastes na primeira tabela formam a referência após "
            "a tolerância do MEF. A segunda compara a seleção por sinal, a transição e a triagem de subconjuntos. "
            "O cone crítico pode diferir do modo que governa a interação.",
        ])
    return saida


def tabelas(e, curta=False):
    linhas = e["grupos"]["linhas"]
    def fmt(v):
        return "—" if v is None else indice_solda(v)
    corpo = [(_apoio(g["fator"]), str(len(p["regioes"])) if p["Upico"] is not None else "—",
              fmt(p["pico_MPa"]), fmt(p["Upico"]), fmt(g["U_final"]), _ids(g["ativas"]))
             for p,g in zip(e["pressao"], linhas)]
    yield ("Contato e ancoragem por apoio",
           ("Apoio", "Regiões", "p máx. (MPa)", "U pico", "U anc.", "Hastes em tração"), corpo)
    if not curta:
        yield ("Interação da ancoragem sem crédito de armadura",
               ("Apoio","U ref.","U (T > 0)","U trans.","U final","Cone crítico"),
               [(_apoio(g["fator"]), fmt(g["U_grupo"]), fmt(g["U_positivo"]), fmt(g["U_transicao"]),
                 fmt(g["U_final"]), _ids(g["critico"])) for g in linhas])

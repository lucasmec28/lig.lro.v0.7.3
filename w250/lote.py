"""Combinações simultâneas da base I/H, sem somar máximos de esforços.

A referência rígida só serve para comparação. Cada verificação usa o mesmo
caminho de cálculo individual, inclusive as quatro rigidezes e as alternativas
de distribuição de corte. Guardam-se apenas os índices e seus casos de origem.
"""
from copy import deepcopy
from math import isclose, isfinite, sqrt

from . import sensibilidade as sa
from .modelo import ancoragem, campos, escopo31, soldas

ROTULOS = {
    "VM": "Chapa · von Mises linearizada",
    "Uq": "Filetes · resistência por comprimento",
    "Uloc": "Filetes · pico local na garganta",
    "UPT": "Penetração total · interação na seção",
    "Umetal": "Metal-base · controle local",
    "Uel": "Hastes · tensão equivalente na raiz",
    "Utransf": "Hastes · transferência e interação",
    "Ugrupo": "Hastes · corte do grupo",
    "Uarruela": "Arruelas · controle do conjunto",
    "Udetalhe": "Arruelas · geometria ou folga",
    "Usolda": "Arruelas · solda perimetral",
    "Upico": "Concreto · pico de pressão",
    "Uanc": "Ancoragem · interação tração e corte",
    "UN": "Ancoragem · tração",
    "UV": "Ancoragem · corte",
    "cone": "Cone · com sobreposição, bordas e subgrupos",
    "cone_grupo": "Cone · grupo principal",
    "arrancamento": "Arrancamento sob a porca",
    "lateral": "Ruptura lateral do concreto",
    "borda_normal": "Corte normal à borda",
    "borda_paralela": "Corte paralelo à borda",
    "pryout": "Ruptura por alavanca no concreto",
    "aco_N": "Aço em tração · ACI",
    "aco_V": "Aço em corte · ACI",
    "Utv": "Haste · interação de tração e corte",
    "Ufuro": "Haste · resistência do furo solicitado",
    "UVrd": "Haste · corte individual com arruela soldada",
    "Uflexao": "Arruela · flexão",
    "Upuncao": "Arruela · punção",
    "Uapoio": "Porca e arruela · pressão de apoio",
    "Ucontato": "Arruela · contato no furo",
    "Urasgamento": "Arruela · rasgamento",
    "Umetal_arruela": "Arruela · metal-base dos filetes",
    "Uperfil": "Metal-base · perfil",
    "Uchapa": "Metal-base · chapa",
    "Ufaixas": "Metal-base · faixas",
    "Uinterface": "Metal-base · interfaces",
    "Uq_mesas": "Mesas · resistência dos filetes por comprimento",
    "Uq_alma": "Alma · resistência dos filetes por comprimento",
    "Uloc_mesas": "Mesas · pico nos filetes",
    "Uloc_alma": "Alma · pico nos filetes",
    "Umedia": "Concreto · pressão média",
    "U_inferior": "Concreto · limite inferior da pressão de pico",
    "U_pico_pt": "Penetração total · pico sensível à malha",
}
_INFORMATIVOS = {"Umedia", "U_inferior", "U_pico_pt", "cone_grupo"}


def _por_apoio(modelo, linha, solucao, p):
    """Cada presente interação já foi formada em um mesmo estado de equilíbrio."""
    anc = ancoragem.avaliar(modelo, **p)
    z, d, revisao = anc["painel"], modelo["r29"], anc["r30"]
    indices = {k: linha[k] for k in (*sa.INDICES, "Upico")}
    indices.update({k: v["maximo"] for k, v in revisao["envoltoria"].items()})
    indices.update(z["modos"], UN=z["UN"], UV=z["UV"], Ugrupo=d["Ugrupo"],
                   cone_grupo=z["grupo"]["U"] if z["grupo"] else None,
                   Umedia=anc["apoio"]["Umedia"], U_inferior=anc["apoio"]["U_inferior"])
    for k in ("Uperfil", "Uchapa", "Ufaixas", "Uinterface"):
        indices[k] = d["metal"][k]

    # Também são possíveis fileiras alternativas no mesmo apoio.
    arruelas = list(d["arruelas"])
    hastes = list(modelo["hastes"])
    for c in revisao["cenarios"]:
        arruelas.extend(c["arruelas"])
        hastes.extend(c["hastes"])
    for k in ("Udetalhe", "Uflexao", "Upuncao", "Uapoio", "Usolda"):
        indices[k] = max(a[k] for a in arruelas)
    if d["soldada"]:
        indices["Umetal_arruela"] = max(a["Umetal"] for a in arruelas)
        for k in ("Ucontato", "Urasgamento"):
            indices[k] = max(a[k] for a in arruelas)
        # Capacidade nula mantém a expressão equivalente da verificação individual.
        indices["UVrd"] = max(h["UVrd"] if h["UVrd"] is not None else h["Ueq"] for h in hastes)
    indices["Utv"] = max(sqrt(h["interacao"]) for h in hastes)
    indices["Ufuro"] = max(h["Ufuro"] for h in hastes)
    for nome in ("mesas", "alma"):
        grupo = [c for c in solucao["cordoes"] if c["cordao"].startswith("Alma") == (nome == "alma")]
        if grupo:
            indices["Uq_"+nome] = max(c["Uq"] for c in grupo)
            indices["Uloc_"+nome] = max(c["Utracao"] for c in grupo)
    if solucao.get("penetracao"):
        indices["U_pico_pt"] = solucao["penetracao"]["U_pico_pt"]
    return indices


def _resumir(obj, pacote, p, acoes):
    controle = escopo31.avaliar(obj, ancoragem.avaliar(obj, **p))
    estudo = obj["estudo_apoio"]
    linhas = {l["fator"]: l for l in estudo["linhas"]}
    modelos = {c["fator"]: c["modelo"] for c in estudo["cenarios_armadura"]}
    indices, fatores = {}, {}
    for f, sol in zip(sa.FATORES, pacote["solucoes"]):
        for k, v in _por_apoio(modelos[f], linhas[f], sol, p).items():
            if v is None:
                continue
            if not isfinite(v) or v < 0:
                raise ValueError("Índice de controle inválido em " + k + ".")
            if k not in indices or v > indices[k]:
                indices[k], fatores[k] = float(v), f
    # Não permitir um resultado de lote divergente do painel individual.
    for k, v in controle["maximos"].items():
        if v != indices.get(k) or (v is not None and k not in ROTULOS):
            raise ValueError("A envoltória individual diverge do lote em " + k + ".")
    pendencias = list(dict.fromkeys([*controle["pendencias"], *estudo["alertas"]]))
    if acoes[5]:
        pendencias.append(f"Mz = {acoes[5]:g} kN·m informado. Torção fora do modelo.")
    return dict(acoes=acoes, indices=indices, fatores=fatores, pendencias=pendencias,
                escopo=controle["escopo"], excessos=controle["excessos"])


def _resolver(nome, args, p, detalhe, vetor, resolver, guardar):
    if (not isinstance(vetor, (list, tuple)) or len(vetor) not in (5, 6)
            or any(type(v) not in (float, int) or not isfinite(v) for v in vetor)):
        raise ValueError("Informe N, Mx, My, Vx e Vy finitos. Mz é opcional e apenas informativo.")
    acoes = list(vetor) if len(vetor) == 6 else [*vetor, 0.]
    if not any(acoes[:5]):
        raise ValueError("Sem ação diferente de zero entre N, Mx, My, Vx e Vy. O MEF não avalia Mz.")
    dados = dict(args, acoes=acoes[:5])
    if any(acoes[3:5]):
        dados["caminho"] = "soldada" if detalhe["soldada"] else "solta"
    rigido = soldas.incorporar(resolver(dados))
    executado = campos.entrada(rigido)
    if (not all(isclose(a, b, rel_tol=0., abs_tol=1.e-9)
                for a, b in zip(acoes, executado["acoes"]))
            or any(executado.get(k) != dados.get(k) for k in
                   ("tipo", "t", "d", "hef", "escala", "curta", "i", "perfil", "caminho"))
            or executado.get("solda", "filetes") != dados.get("solda", "filetes")
            or executado.get("alma", 6) != dados.get("alma", 6)):
        raise ValueError("As ações ou o detalhe do resultado divergem da combinação enviada.")
    ancoragem.avaliar(rigido, **p)
    pacote = sa.salvo(rigido, p)
    if pacote is None:
        pacote = resolver(sa.entrada_mef(rigido, p), forcar=True)
    obj = sa.integrar(rigido, pacote, p, detalhe=detalhe)
    resumo = _resumir(obj, pacote, p, acoes)
    if guardar:
        guardar(nome, dados, rigido, pacote)
    return resumo


def _fechar(base, casos, falhas):
    linhas = []
    for k, rotulo in ROTULOS.items():
        avaliados = [nome for nome, c in casos.items() if k in c["indices"]]
        if not avaliados:
            continue
        valor = max(casos[nome]["indices"][k] for nome in avaliados)
        empates = [nome for nome in avaliados if casos[nome]["indices"][k] == valor]
        critico = empates[0]
        linhas.append(dict(chave=k, criterio=rotulo, valor=valor, caso=critico, empates=empates,
                           fator=casos[critico]["fatores"][k], informativo=k in _INFORMATIVOS))
    avisos = []
    if falhas:
        avisos.append("Há combinações sem solução. Os máximos parciais não cobrem todo o lote.")
    if any(c["acoes"][5] for c in casos.values()):
        avisos.append("Há Mz informado. A envoltória cobre apenas N, Mx, My, Vx e Vy. A torção exige verificação própria.")
    return dict(base=base, completo=not falhas, total=len(casos)+len(falhas),
                resolvidos=len(casos), casos=casos, falhas=falhas, avisos=avisos,
                rotulos=ROTULOS.copy(), envoltoria=[] if falhas else linhas, parcial=linhas if falhas else [])


def executar(args, p, detalhe, casos, resolver, *, progresso=None, guardar=None):
    """Resolve um caso por vez. O vetor contém cinco ações e, opcionalmente, Mz.

    resolver recebe as entradas do MEF. guardar(nome, dados, rigido, pacote)
    permite persistência privada dos campos. progresso(i, total, nome) inicia em 1.
    """
    if not isinstance(casos, dict) or not casos:
        raise ValueError("Adicione pelo menos uma combinação com nome.")
    if any(not isinstance(n, str) or not n.strip() for n in casos):
        raise ValueError("Identifique todas as combinações.")
    fixos = {k:v for k,v in args.items() if k not in ("acoes", "caminho", "apoio_elastico")}
    base = deepcopy(dict(args=fixos, fuste=p, arruelas=detalhe))
    ok, falhas = {}, {}
    for i, (nome, vetor) in enumerate(casos.items(), 1):
        if progresso:
            progresso(i, len(casos), nome)
        try:
            ok[nome] = _resolver(nome, fixos, p, detalhe, vetor, resolver, guardar)
        except Exception as exc:
            # Isola a falha desta combinação e continua com as seguintes.
            falhas[nome] = str(exc) or type(exc).__name__
    return _fechar(base, ok, falhas)


def combinar(resultados):
    """Reúne lotes já avaliados com o mesmo detalhe, inclusive tentativas parciais."""
    base, casos, falhas = None, {}, {}
    for bloco in resultados:
        if base is None:
            base = bloco["base"]
        if bloco["base"] != base:
            raise ValueError("Não combine análises com parâmetros de base diferentes.")
        if (not bloco["total"] or bloco["total"] != len(bloco["casos"])+len(bloco["falhas"])
                or (casos.keys() | falhas.keys()) & (bloco["casos"].keys() | bloco["falhas"].keys())):
            raise ValueError("Há nomes de combinação repetidos ou resultados incompletos.")
        casos.update(bloco["casos"])
        falhas.update(bloco["falhas"])
    if base is None:
        raise ValueError("Não há resultados para combinar.")
    return _fechar(base, casos, falhas)

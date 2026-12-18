"""Triagem das soldas do perfil I/H. Os índices não liberam a ligação."""
from math import isclose, isfinite, sqrt
if __package__:
    from .geometria import geometria
else:
    from geometria import geometria

MODOS = ("filetes", "mista", "total")
# Amostras da campanha original. Não limitam as novas entradas de cálculo.
MESAS = (6, 8, 9, 10, 11, 12)
ALMAS = (6, 7, 8)


def malhas(modo, d):
    if modo != "filetes":
        return (8, 9)
    return (13,) if d < 10 else (8, 9, 10)


def _perna(valor, parte, ativa):
    if (isinstance(valor, bool) or not isinstance(valor, (int, float)) or
            not 0. <= valor <= 10000. or abs(valor-round(valor, 2)) > 1.e-8):
        raise ValueError(f"Informe a perna {parte} em mm com até duas casas decimais.")
    if ativa and valor < .1:
        raise ValueError(f"A malha exige perna {parte} de pelo menos 0,1 mm.")
    if not ativa and valor != 0:
        raise ValueError(f"Na penetração total, informe zero na perna {parte}.")


def validar_detalhe(modo, d, alma, i, escala):
    if modo not in MODOS:
        raise ValueError("Conferir o tipo de solda.")
    _perna(d, "das mesas", modo == "filetes")
    _perna(alma, "da alma", modo != "total")
    if i not in malhas(modo, d) or (modo == "total" and escala != 1.):
        raise ValueError("Malha ou rigidez incompatível com o detalhe de solda.")


def validar_espaco(modo, d, alma, geo, pad):
    """Espaço para a faixa de avaliação na chapa, sem impor uma perna normativa."""
    def mm(x):
        return format(x, ".6g").replace(".", ",")
    if modo == "filetes":
        # A mesa externa precisa de duas colunas entre o pé e a arruela.
        # Na mesa interna, conservar a extremidade e uma faixa livre.
        limite = min(geo.ay-pad-geo.ye-.5, geo.yi-1.5)
        if d > limite + 1.e-8:
            raise ValueError(f"A malha desta seção e arruela admite até {mm(limite)} mm "
                             "nas mesas. Falta espaço livre após o pé do filete.")
        if d > geo.s and alma > geo.s:
            raise ValueError("As faixas de avaliação se sobrepõem na transição entre alma e mesa. "
                             f"Use até {mm(geo.s)} mm em pelo menos uma das pernas ou reveja a terminação.")
    limite = geo.xf-geo.xw-1.
    if alma > limite + 1.e-8:
        raise ValueError(f"A malha desta seção admite até {mm(limite)} mm na alma. "
                         "Falta espaço entre o pé e o corte da chapa na ponta da mesa.")


def _conferir(valor, esperado):
    if valor is None or not isfinite(valor) or valor < 0 or not isclose(valor, esperado, abs_tol=1.e-8):
        raise ValueError("Resultado de solda divergente da geometria ou das estações.")


def _filetes(r, cordoes, estacoes, g):
    nomes = {"AlmaD", "AlmaE"} if r["solda"] != "total" else set()
    if r["solda"] == "filetes":
        nomes.update(["ExtS", "IntSD", "IntSE", "ExtN", "IntND", "IntNE"])
    if (len(cordoes) != len(nomes) or {c["cordao"] for c in cordoes} != nomes
            or {x["cordao"] for x in estacoes} != nomes or len(estacoes) != r["n_est"]):
        raise ValueError("Cordões ou estações incompatíveis com a junta.")
    if not nomes:
        if any(r[k] is not None for k in ("Uq", "Utr", "qsd", "qrd", "cordao")):
            raise ValueError("Há índices de filete em junta de penetração total.")
        return None, []
    rever = set()
    for c in cordoes:
        nome = c["cordao"]
        alma = nome.startswith("Alma")
        d = r["alma"] if alma else r["d"]
        _conferir(c["perna"], d)
        _conferir(c["garganta"], d/sqrt(2))
        _conferir(c["qrd_kN_mm"], .60*485*d/sqrt(2)/1.35/1000)
        fim = g.xf - r["recuo"]
        L = 2*g.ya if alma else (2*fim if nome.startswith("Ext") else fim-g.xi)
        if L <= 0:
            raise ValueError("O detalhe da seção não admite esse comprimento de solda.")
        _conferir(c["compr_mm"], L)
        pontos = [x for x in estacoes if x["cordao"] == nome]
        _conferir(sum(x["Ltrib"] for x in pontos), L)
        for x in pontos:
            _conferir(x["Uq"], sqrt(sum(x[k]**2 for k in ("qx","qy","qz")))/c["qrd_kN_mm"])
            if not (0 <= x["s"] <= L+1.e-7 and isfinite(x["Umax"]) and x["Umax"] >= x["Uq"]-1.e-8):
                raise ValueError("Estação de solda inválida.")
        _conferir(c["Uq"], max(x["Uq"] for x in pontos))
        _conferir(c["Utracao"], max(x["Umax"] for x in pontos))
        if max(c["Uq"], c["Utracao"]) > 1:
            rever.add("alma" if alma else "mesas")
    local = max(estacoes, key=lambda x: x["Umax"])
    _conferir(r["Utr"], local["Umax"])
    _conferir(r["Uq"], max(x["Uq"] for x in estacoes))
    return local, sorted(rever)


def _penetracao(pt, modo, g):
    if modo == "filetes":
        if pt is not None:
            raise ValueError("Penetração indevida no modelo de filetes.")
        return
    areas = {"Mesa S": g.bf*g.tf, "Mesa N": g.bf*g.tf}
    if modo == "total":
        areas["Alma"] = 2*g.ya*g.tw
    if (not pt or pt["modo"] != modo or len(pt["partes"]) != len(areas)
            or {item["nome"] for item in pt["partes"]} != set(areas)):
        raise ValueError("Regiões fundidas incompatíveis com a junta.")
    _conferir(pt["area_mm2"], sum(areas.values()))
    for item in pt["partes"]:
        _conferir(item["area_mm2"], areas[item["nome"]])
        for x in item["estacoes"]:
            _conferir(x["Un"], abs(x["sigma_MPa"])*1.1/250)
            _conferir(x["Uv"], x["tau_MPa"]*1.1/150)
            _conferir(x["Umax"], sqrt(x["Un"]**2+x["Uv"]**2))
            if not 0 <= x["U_pico_pt"] < float("inf"):
                raise ValueError("Diagnóstico de penetração inválido.")
        for k in ("Un", "Uv", "Umax", "U_pico_pt"):
            _conferir(item[k], max(x[k] for x in item["estacoes"]))
    for k in ("Un", "Uv", "Umax", "U_pico_pt"):
        _conferir(pt[k], max(item[k] for item in pt["partes"]))


def incorporar(obj):
    """Admite os arquivos originais com filetes de 6 mm na alma. Não modifica a fonte."""
    r = dict(obj["resumo"])
    modo = r.setdefault("solda", "filetes")
    r.setdefault("alma", 6)
    if r["ct"] or abs(r["Cw"]) > 1.e-9:
        raise ValueError("A campanha principal exige transferência integral pelas soldas.")
    validar_detalhe(modo, r["d"], r["alma"], {"H":8,"I":9,"J":10,"M":13}[r["malha"]], r["escala"])
    _conferir(r["recuo"], 5. if r["malha"] == "J" else 0.)
    if not (0 <= r["errF"] < .1 and 0 <= r["errM"] < 20 and 0 <= r["residuo"] < 1.e-7):
        raise ValueError("Equilíbrio das soldas não confirmado.")
    g = geometria(r.get("perfil"), r["tipo"])
    local, grupos = _filetes(r, obj["cordoes"], obj["estacoes"], g)
    pt = obj.get("penetracao")
    _penetracao(pt, modo, g)
    uq, uloc = r["Uq"], r["Utr"]
    avisos = []
    if grupos:
        status = ("Rever filetes • resistência por comprimento excedida" if uq > 1
                  else "Rever filetes • limite local de estudo excedido")
        texto = "Rever " + " e ".join(grupos) + ". "
        for parte in grupos:
            d = r["d"] if parte == "mesas" else r["alma"]
            passos = []
            for aumento in (1., 2.):
                novo = round(d+aumento, 2)
                try:
                    validar_espaco(modo, novo if parte=="mesas" else r["d"],
                                   novo if parte=="alma" else r["alma"], g, r.get("arruela", 0.)/2)
                except ValueError:
                    continue
                passos.append(format(novo, "g").replace(".", ","))
            if passos:
                texto += f"{parte.capitalize()} com {' ou '.join(passos)} mm para novo cálculo, se executável. "
            else:
                texto += f"{parte.capitalize()} sem espaço para esses aumentos. Rever o detalhe ou avaliar penetração total. "
        texto += "Recalcular a junta completa após alterar a perna."
    else:
        status = "Filetes sem excesso nos dois controles" if local else ""
        texto = "Conferir geometria, acesso e metal-base antes de detalhar."
    if local:
        avisos.append("Uq compara a resultante elástica por comprimento com a resistência do filete. "
                      "Uloc é um controle conservador adicional do pico na garganta. Não se aplica redistribuição plástica.")
        if r["recuo"]:
            avisos.append("Terminações recuadas exigem conferência do comprimento efetivo e da sensibilidade à malha e ao contato.")
        if not r.get("perfil") and (r["d"],r["alma"],r["recuo"],r["t"],r["tipo"],r["hef"],r["curta"],r["escala"]) == (12,6,5,32,"D38",400,False,1) and all(
                abs(r[k]-v)<1.e-8 for k,v in zip(("N","Mx","My","Vx","Vy"),(-160,0,0,0,0))):
            avisos.append("T1 com recuo de 5 mm permanece em revisão. No refinamento RJ com contato, Uloc atingiu 0,999941 na R24.")
    if pt:
        status += (" • " if status else "") + ("Penetração total em revisão • interação de estudo acima de 1" if pt["Umax"] > 1 else "Penetração total em revisão")
        avisos.append("UPT usa uma distribuição linear por parte que conserva os esforços do MEF. O pico local da face é sensível à malha. A penetração total exige verificação própria.")
        texto += " Confirmar a continuidade da junta nas transições, a preparação e a inspeção."
    saida = {k:v for k,v in obj.items() if k != "redistribuicao"}
    saida["resumo"] = r
    saida["soldas"] = dict(modo=modo, Uq=uq, Uloc=uloc, UPT=pt and pt["Umax"],
                            U_pico_pt=pt and pt["U_pico_pt"], cordao_local=local and local["cordao"],
                            s_local_mm=local and local["s"], grupos_rever=grupos, status=status,
                            orientacao=texto, avisos=avisos, automatico=False)
    return saida

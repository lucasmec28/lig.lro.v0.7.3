"""Referências de detalhe para a base W tipo 1 com quatro chumbadores.

Unidades em mm e MPa. A comparação não modifica o modelo resistente.
ABNT NBR 8800:2024 com Errata 1 de 25/02/2025, pp. 2 a 4.
"""
from math import hypot, isfinite
from typing import NamedTuple


class _Detalhe(NamedTuple):
    db: float  # Valor em mm da Tabela 18. Não usar como diâmetro físico UNC.
    a1: float
    a2: float
    a3: float
    h1: float
    h2: float
    r1: float
    r2: float
    furo: float
    esp: float
    lado: float
    en: float
    fck: float
    nb: float
    passo: float
    barra: float


# Seleção pela bitola nominal. Sem interpolação por diâmetro ou resistência.
_T18 = {
    '3/4″': _Detalhe(19, 40, 80, 120, 450, 150, 175, 50, 33, 6.3, 50, 40, 20, 900, 125, 10),
    '7/8″': _Detalhe(22, 45, 90, 140, 465, 200, 225, 50, 40, 6.3, 65, 50, 20, 900, 100, 10),
    '1″': _Detalhe(25, 50, 100, 160, 465, 200, 225, 50, 45, 8, 75, 60, 25, 900, 125, 12.5),
    '1 1/4″': _Detalhe(32, 65, 130, 190, 525, 225, 250, 60, 50, 9.5, 75, 60, 25, 1100, 100, 12.5),
    '1 1/2″': _Detalhe(38, 80, 160, 230, 610, 250, 275, 70, 60, 9.5, 90, 70, 25, 1300, 150, 16),
    '1 3/4″': _Detalhe(44, 90, 180, 270, 700, 300, 325, 70, 70, 12.5, 100, 80, 25, 1600, 125, 16),
    '2″': _Detalhe(50, 100, 200, 300, 850, 350, 375, 100, 80, 16, 125, 90, 30, 1800, 100, 16),
}
_DB = dict(zip(_T18, (19.05, 22.225, 25.4, 31.75, 38.1, 44.45, 50.8)))
_VAZIO = "—"


def _n(x):
    """Permite exibir orientações mesmo durante a edição do formulário."""
    if isinstance(x, (int, float)) and isfinite(x):
        return x
    return None


def _positivo(x):
    return x if _n(x) is not None and x > 0 else None


def _f(x):
    if isinstance(x, str):
        return x
    if _n(x) is None:
        return _VAZIO
    return f"{x:.3f}".rstrip("0").rstrip(".").replace(".", ",")


def _par(a, b, sep=" / "):
    return _f(a) + sep + _f(b)


def _soma(*valores):
    if all(_n(x) is not None for x in valores):
        return sum(valores)
    return None


def a03(d, p, det):
    """Adaptador da base com perfil e geometria livres. X paralelo às mesas."""
    db = str(d.get("db", "")).strip().replace('"', '″')
    return dict(
        d, db=db, d=p.d, bf=p.bf, tf=p.tf, tw=p.tw,
        bx=_soma(d.get("b"), d.get("m_xm"), d.get("m_xp")),
        by=_soma(d.get("l"), d.get("m_ym"), d.get("m_yp")),
        df=det.get("df"), lado=det.get("washer_side"), ta=det.get("washer_t"),
        diametro=_DB.get(db), fc_aci=d.get("fc"), estudo=False,
    )


def a11(obj, anc):
    """Usa a mesma geometria na prévia, no resultado do MEF e na memória."""
    from w250.modelo.geometria import geometria
    from w250.modelo.bitolas import BITOLAS

    r, p = obj["resumo"], anc["painel"]
    bitola = BITOLAS[r["tipo"]].nome
    g = geometria(r.get("perfil"), r["tipo"])
    b, l = g.B, g.L
    x, y = abs(obj["hastes"][0]["x_mm"]), abs(obj["hastes"][0]["y_mm"])
    mx, my = (p["bx"] - b) / 2, (p["by"] - l) / 2
    modo = r.get("solda", "filetes")
    if modo not in ("filetes", "mista", "total"):
        raise ValueError("Modo de soldagem desconhecido.")
    # Na prévia, usar a geometria nominal. Com o resultado, ler a malha de cada
    # família de filetes. A medida não atesta o comprimento efetivo executado.
    menores = {}
    if modo == "filetes":
        menores["f"] = g.xf - r.get("recuo", 0.) - g.xi
    if modo != "total":
        menores["w"] = 2*g.ya
    if "cordoes" in obj:
        for parte in menores:
            menores[parte] = min((c["compr_mm"] for c in obj["cordoes"]
                                  if c["cordao"].startswith("Alma") == (parte == "w")), default=None)
    return dict(
        detalhe29=obj.get("r29"), db=bitola, diametro=r["diametro"], fy_rod=379, fu_rod=517,
        b=b, l=l, ex=b / 2 - x, ey=l / 2 - y, tp=r["t"],
        d=g.d, bf=g.bf, tf=g.tf, tw=g.tw, weld=True, solda=modo,
        raio=g.r, afastamento=g.xi - g.xw, trecho_alma=2*g.ya,
        leg_f=r["d"] if modo == "filetes" else 0, leg_w=r.get("alma", 6) if modo != "total" else 0,
        df=r["furo"], lado=r["arruela"], ta=r["ta"],
        bx=p["bx"], by=p["by"], h_bloco=p["h"], hef=r["hef"],
        m_xm=mx+p["ex"], m_xp=mx-p["ex"], m_ym=my+p["ey"], m_yp=my-p["ey"],
        fc=p["fck"], fc_aci=p["fc_aci"], grout=anc["graute_MPa"],
        h_grout=r["graute"], estudo=True, menores=menores,
        menor_cordao=min((x for x in menores.values() if x is not None), default=None),
    )


def limites_filete(tp, t):
    """Tabela 11 e 6.2.6.2.2. Borda de espessura t sem reforço de execução."""
    if not (_positivo(tp) and _positivo(t)):
        return None, None
    menor = min(t, tp)
    minimo = 3 if menor <= 6.3 else 5 if menor <= 12.5 else 6 if menor <= 19 else 8
    return minimo, t if t < 6.3 else t - 1.5


def _bloco(v, t):
    # Nota e. Usa-se a placa informada e o detalhe de graute da referência.
    # Na Figura 21, ℓx é paralelo à alma (L do aplicativo) e ℓy às mesas (B).
    if not t:
        return None, None, None
    margem = max(t.en, t.a3 - t.a1)
    nb = max(t.nb, v["l"] + 2*margem) if _positivo(v.get("l")) else None
    bb = v["b"] + 2*margem if _positivo(v.get("b")) else None
    # Para uma dimensão Nb adotada maior que a mínima, Ab acompanha Nb.
    ab = max(t.h1 + 100, nb, _positivo(v.get("by")) or 0) if nb else None
    return nb, bb, ab


def minimos_bloco(v):
    """Bb (X), Nb (Y) e Ab da nota e, para comparação com o detalhe A36.

    Considera a placa informada e a altura correspondente ao Nb adotado.
    Não verifica margens com placa excêntrica, embutimento ou cobrimento.
    """
    nb, bb, ab = _bloco(v, _T18.get(v.get("db")))
    return bb, nb, ab


def _comparacao_estudo(v):
    t = _T18.get(v.get("db"))
    if not t or not v.get("estudo"):
        return [], []
    avisos = []
    faltam = [
        nome for nome, adotado, ref in zip(
            ("Bb", "Nb", "Ab"), (v["bx"], v["by"], v["h_bloco"]), minimos_bloco(v)
        ) if _n(adotado) is not None and ref is not None and adotado < ref
    ]
    if faltam:
        avisos.append("Dimensões do bloco abaixo da referência para hastes A36 (nota e) em " +
                      ", ".join(faltam) + ".")
    if _positivo(v["fc"]) and v["fc"] < t.fck:
        avisos.append(f"O fck está abaixo dos {t.fck} MPa de referência junto à porca.")
    diferentes = []
    if v["df"] != t.furo:
        diferentes.append("furo da placa " + _par(v["df"], t.furo))
    if (v["lado"], v["ta"]) != (t.lado, t.esp):
        diferentes.append("arruela " + _par(v["lado"], v["ta"], " × ") +
                          " / " + _par(t.lado, t.esp, " × "))
    if v["h_grout"] != t.en:
        diferentes.append("espessura do graute " + _par(v["h_grout"], t.en))
    detalhes = (["Diferenças em mm (modelo / Tabela 18) para " + ", ".join(diferentes) + "."]
                if diferentes else [])
    return avisos, detalhes


def avisos_estudo(v):
    """Divergências de detalhe sem confundir a referência A36 com o MEF Gr. 55."""
    bloco, detalhes = _comparacao_estudo(v)
    return bloco + detalhes


def _duplo(v):
    fc = _positivo(v.get("fc"))
    return 2*fc if fc else None


def _da(t):
    return 0.5 * (t.h1 - 0.5 * (t.r2 + t.db)) if t else None


def _solda(v, parte):
    return limites_filete(v.get("tp"), v.get("t" + parte))


def _pt(v, parte):
    return v.get("estudo") and (v.get("solda") == "total" or (v.get("solda") == "mista" and parte == "f"))


def _garganta_pt(v, parte):
    return min(v["tp"], v["t" + parte])


def conferencia_solda(v):
    """Medidas para conferir na execução e alertas condicionais da base W."""
    if not v.get("estudo"):
        return "", []
    alertas, bordas, comprimentos = [], [], []
    for parte, nome in (("f", "mesa"), ("w", "alma")):
        if _pt(v, parte):
            continue
        perna = v["leg_" + parte]
        minimo, borda = _solda(v, parte)
        if minimo and perna < minimo:
            alertas.append(f"Filete da {nome} abaixo do mínimo de {_f(minimo)} mm da Tabela 11 para um passe.")
        if borda and perna > borda:
            bordas.append(f"{nome} ({_f(perna)} > {_f(borda)} mm)")
        menor = v["menores"].get(parte)
        alvo = max(40, 4*perna)
        comprimentos.append(f"{nome} {_f(menor)} mm / {_f(alvo)} mm")
        if menor is None or menor < alvo:
            alertas.append(f"Rever o comprimento do filete da {nome} antes de contar a perna integral.")
    if bordas:
        alertas.append("Perna acima da referência de borda na " + " e na ".join(bordas) +
                       ". Conferir a aplicação de 6.2.6.2.2 à junta em T. Onde se aplicar, "
                       "indicar reforço no desenho para garantir a garganta ou rever a perna.")
    medidas = ""
    if comprimentos:
        medidas = ("Menor comprimento modelado / efetivo mínimo para usar a perna integral "
                   "(6.2.6.2.3) · " + " e ".join(comprimentos) + ". ")
    if v["solda"] == "filetes":
        # Comparar as projeções com os afastamentos usados na malha.
        a = v["afastamento"]
        vao = hypot(max(0, a-v["leg_w"]), max(0, a-v["leg_f"]))
        medidas += (f"Em planta, os filetes distam {_f(round(vao, 2))} mm entre si na junção da alma com a mesa. "
                    f"Raio de {_f(v['raio'])} mm e afastamento de {_f(a)} mm até a face vizinha. "
                    "Conferir passagem da tocha e sequência de passes.")
    else:
        medidas += (f"O modelo considera penetração total (PT) em {_f(v['bf'])} mm por mesa" +
                    (f" e {_f(v['trecho_alma'])} mm de alma" if v["solda"] == "total" else "") +
                    ". Conferir acesso ao chanfro e continuidade em toda a largura ligada, inclusive junto aos raios.")
    return medidas, alertas


def linhas(v):
    """Medida, adotado, mínimo, máximo, referência. Só limites identificados."""
    t = _T18.get(v.get("db"))
    b, l = _positivo(v.get("b")), _positivo(v.get("l"))
    ex, ey = _positivo(v.get("ex")), _positivo(v.get("ey"))
    mx = (v.get("m_xm"), v.get("m_xp"))
    a3 = ex + min(mx) if ex and all(_n(m) is not None for m in mx) else None
    nb, bb, ab = _bloco(v, t)
    db = _positivo(v.get("diametro"))
    furo = db + 1.5 if t and db else None
    saida = []

    def item(nome, valor=None, minimo=None, maximo=None, ref=None):
        saida.append(tuple(map(_f, (nome, valor, minimo, maximo, ref))))

    item("Chumbadores · qtd.", 4, 4, 8, "Tipo 1 · nota a")
    item("Bitola · db", v.get("db"), ref=f"{_f(t.db)} mm · nota a" if t else "Sem linha na tabela")
    item("Haste · fy / fu (MPa)", _par(v.get("fy_rod"), v.get("fu_rod")), ref="250 / 400 · A36")
    item("Placa L · y", l, ref=f"{_f(v['d'] + 4*t.a1)} = d + 4a₁" if t else None)
    item("Placa B · x", b, v["bf"] + 25, ref=f"{_f(t.a2 + 2*t.a1)} = a₂ + 2a₁" if t else "bf + 25")
    item("Placa · espessura", v.get("tp"), ref="Por cálculo · 6.7.2.2")
    item("Borda x / y · a₁", _par(ex, ey), ref=t.a1 if t else None)
    item("Eixo à mesa em y", (l-v["d"])/2-ey if l and ey else None, ref=f"{t.a1} · a₁" if t else None)
    item("Passo em x · a₂", b-2*ex if b and ex else None, ref=t.a2 if t else None)
    item("Eixo à face x · a₃", a3, ref=t.a3 if t else None)
    item("Furo da placa · Ø", v.get("df"), ref=t.furo if t else None)
    item("Arruela · lado × t", _par(v.get("lado"), v.get("ta"), " × "),
         ref=_par(t.lado, t.esp, " × ") if t else None)
    item("Furo da arruela · Ø", None if v.get("estudo") and not v.get("detalhe29") else furo,
         ref=f"{_f(furo)} · db + 1,5" if furo else None)
    if v.get("detalhe29") and v["detalhe29"]["soldada"]:
        ar = v["detalhe29"]["arruelas"][0]
        item("Filete da arruela", v["detalhe29"]["perna"], ar["perna_min_mm"], ar["perna_max_mm"],
             "Perímetro contínuo · E70")
    item("Haste · h₁ / h₂", ref=_par(t.h1, t.h2) if t else None)
    item("Rosca · r₁ / r₂", ref=_par(t.r1, t.r2) if t else None)
    item("Embutimento hef", v.get("hef"), ref="Até o apoio da porca")
    for parte, nome in (("f", "mesa"), ("w", "alma")):
        if _pt(v, parte):
            item("Garganta PT · " + nome, _garganta_pt(v, parte), ref="6.2.2.1 · penetração total")
            continue
        perna = v.get("leg_" + parte) if v.get("weld") else None
        ref = "Tab. 11 · máx. em borda" if v.get("estudo") else "Tab. 11 e 6.2.6.2.2"
        item("Filete · " + nome, perna, *_solda(v, parte), ref=ref)
    item("Graute · eₙ", v.get("h_grout"), ref=t.en if t else None)
    item("Concreto · fck (MPa)", v.get("fc"), t.fck if t else None, ref="Sob a porca · nota b" if t else None)
    item("Graute (MPa)", v.get("grout"), _duplo(v), ref="2 fck · 6.7.1.5 d")
    item("Bloco · Nb em y", v.get("by"), nb, ref=f"Nb,mín = {t.nb} · nota e" if t else None)
    item("Bloco · Bb em x", v.get("bx"), bb, ref="Nota e" if t else None)
    item("Bloco · altura Ab", v.get("h_bloco"), ab, ref="≥ Nb e h₁ + 100" if t else None)
    item("Armadura · Ø", minimo=t.barra if t else None, ref="Nota h" if t else None)
    item("Armadura · passo S", maximo=t.passo if t else None, ref="Nota h" if t else None)
    item("Eixos haste–barra · dₐ", maximo=_da(t), ref="Nota h · ver condição" if t else None)
    return saida


def ajudas(v):
    """Textos dos controles em mm ou MPa. As cotas da Tabela 18 são referências."""
    t = _T18.get(v.get("db"))
    nb, bb, ab = _bloco(v, t)
    sem = "Bitola fora da Tabela 18. Definir o detalhe por cálculo."
    sem_bloco = "Informe dimensões positivas da placa." if t else sem
    borda = f"Tipo 1 · a₁ de referência {t.a1} mm do eixo à borda." if t else sem
    dupla = _duplo(v)
    ajuda = {
        "db": "Tabela 18 para chumbadores A36 em base tipo 1, com 4 a 8 hastes." if t else sem,
        "l": f"Tipo 1 · d + 4a₁ = {_f(v['d'] + 4*t.a1)} mm." if t else sem,
        "b": (f"Tipo 1 · a₂ + 2a₁ = {t.a2 + 2*t.a1} mm para 4 hastes. " if t else "")
             + f"Respeitar também bf + 25 = {_f(v['bf'] + 25)} mm.",
        "tp": "Dimensionar conforme as ações e os mecanismos de flexão da placa.",
        "ex": borda + (f" Passo a₂ de referência {t.a2} mm." if t else ""),
        "ey": borda + (" Reservar também a₁ entre o eixo e a face externa da mesa." if t else ""),
        "fc": f"Junto à porca, fck mínimo de {t.fck} MPa na Tabela 18. Confirmar fck e f′c." if t else sem,
        "grout": ("Usar graute expansivo com resistência característica mínima de 2 fck"
                  + (f" = {_f(dupla)} MPa." if dupla else ". Informe um fck positivo.")),
        "h_grout": f"Graute · espessura de referência {t.en} mm na Tabela 18." if t else sem,
        "hef": "Medir do topo do concreto até o apoio da porca embutida. Excluir graute e placa."
               + (f" A cota h₁ de {t.h1} mm vai até a ponta da haste." if t else ""),
        "h_bloco": f"Altura Ab mínima de referência {_f(ab)} mm pela nota e." if ab else sem_bloco,
    }
    for eixo, valor, nome in (("x", bb, "Bb"), ("y", nb, "Nb")):
        for sinal in "mp":
            ajuda["m_" + eixo + sinal] = (
                f"Nota e · {nome} mínimo de referência {_f(valor)} mm para o bloco inteiro. "
                "Usar a margem real em cada face para o cálculo do cone."
                if valor else sem_bloco
            )
    for parte in ("f", "w"):
        if _pt(v, parte):
            ajuda["leg_" + parte] = f"Penetração total com garganta de {_f(_garganta_pt(v, parte))} mm."
            continue
        minimo, maximo = _solda(v, parte)
        ajuda["leg_" + parte] = (
            f"Mínimo {_f(minimo)} mm para um passe. Máximo {_f(maximo)} mm na borda sem reforço."
            if minimo else "Informe espessuras positivas para conferir os filetes."
        )
    return ajuda


def notas(v):
    """Recomendações que acompanham o quadro na tela e na memória de cálculo."""
    t = _T18.get(v.get("db"))
    estudo = v.get("estudo")
    aco = ("As hastes ASTM F1554 Gr. 55 estão fora dessa solução." if estudo else
           "Confirmar aço A36 ou equivalente." if (v.get("fy_rod"), v.get("fu_rod")) == (250, 400)
           else "As resistências da haste diferem das do A36 de referência.")
    dominio = (
        "ABNT NBR 8800:2024 com Errata 1 de 2025. A Tabela 18 orienta o detalhe tipo 1. "
        "O procedimento simplificado admite momento apenas no eixo forte. " + aco +
        " A flexão biaxial requer método alternativo conforme 6.7.1.1 e 6.1.1.3."
    )
    aviso = ""
    if t and t.a2 + 2*t.a1 < v["bf"] + 25:
        aviso = " Para quatro hastes, a₂ + 2a₁ fica abaixo de bf + 25."
        if (_positivo(v.get("b")) or 0) >= v["bf"] + 25:
            aviso += " A largura adotada atende a esse mínimo, com arranjo diferente."
        else:
            aviso += " Rever a largura adotada."
    if not t:
        aviso = " Bitola fora da Tabela 18. Não extrapolar os valores."
    filetes = "Filetes com mínimo para um passe e máximo em borda sem reforço. "
    if estudo:
        filetes = "" if _pt(v, "w") else (
            "Filetes com mínimo para um passe e máximo apenas em borda sem reforço (6.2.6.2.2). ")
    leitura = ("Cotas em mm. L segue a alma e B, as mesas. " + filetes +
               "O furo da arruela usa a bitola convertida e dₐ usa db da tabela." + aviso)
    concreto = (
        (f"O ACI usa f′c = {_f(v.get('fc_aci'))} MPa. " if estudo else
         "Adotou-se o valor numérico de f′c para estimar fck. Confirmar a equivalência. ")
        + ajudas(v)["grout"] +
        " O mínimo de fck da tabela trata do esmagamento junto à porca. Conferir pressões locais e assentamento."
    )
    if _duplo(v) and _n(v.get("grout")) is not None and v["grout"] < _duplo(v):
        concreto += " O graute informado está abaixo do mínimo."
    armadura = (
        f"Para {v['db']} em A36, a nota h indica Ø{_f(t.barra)} mm a cada {t.passo} mm. "
        f"Se a distância dₐ entre eixos da haste e da barra vertical exceder {_f(_da(t))} mm, "
        "recalcular o mínimo. " if t else ""
    ) + "Dimensionar pela NBR 6118. A armadura mínima não aumenta a resistência calculada do cone."
    corte = (
        "Prever porcas hexagonais pesadas e arruelas especiais de fy = 345 MPa acima e abaixo da placa. "
        "A arruela solta não garante o corte. Prever dispositivo específico em T1 e T2 com corte "
        "e nos demais casos com Vsd > Vrd, conforme 6.7.2.3."
    )
    escopo = (
        "A análise termina na ancoragem local. Não se verificam integralmente cobrimentos, "
        "fendilhamento, ancoragem das barras, flexão, corte e estabilidade global do fuste, "
        "ligação à fundação, fundação e solo. Confirmar o detalhamento no projeto de concreto."
    )
    if estudo:
        medidas, alertas = conferencia_solda(v)
        leitura = " ".join([leitura, medidas, *alertas])
        if t:
            armadura += (f" O valor de dₐ usa h₁ tabelado de {t.h1} mm. "
                         "Reavaliar com a ancoragem real.")
        bloco, detalhes = _comparacao_estudo(v)
        concreto = " ".join([concreto, *bloco])
        if v.get("detalhe29") and v["detalhe29"]["soldada"]:
            corte = ("Arruelas especiais de fy = 345 MPa e porcas pesadas acima e abaixo da placa. "
                     "Soldar as quatro arruelas superiores à placa e conferir a montagem. "
                     "A resistência do dispositivo considera todo o corte, sem atrito.")
        corte = " ".join([corte, *detalhes])
    return [dominio, leitura, concreto, armadura, corte, escopo]

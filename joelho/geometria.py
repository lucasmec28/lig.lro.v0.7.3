"""Detalhamento geométrico do nó. As recomendações de oficina são explícitas."""

import json
import math
from dataclasses import asdict, replace

from .modelo import ACOS, ELETRODOS, Caso, Entrada, perfis


def fmt(x, n=2):
    return f"{x:.{n}f}".replace(".", ",").rstrip("0").rstrip(",") if n else f"{x:.0f}"


def zona(g, e):
    """Faixa local por linha de força. As três fronteiras têm desigualdades distintas."""
    return int(e <= g.d) + 2 * int(e < g.d / 2) + 4 * int(e < 10 * g.tf)


def zonas_validas(g):
    limites = sorted({0.0, g.d / 2, g.d, 10 * g.tf})
    return {0} | {zona(g, e) for e in limites} | {zona(g, (a + b) / 2) for a, b in zip(limites, limites[1:])}


def zonas_compativeis(p):
    """A distância à ponta mais próxima varia no máximo z entre as duas linhas."""
    g = p.viga

    def intervalo(codigo):
        baixo, alto = 0.0, math.inf
        for bit, limite in ((1, g.d), (2, g.d / 2), (4, 10 * g.tf)):
            if codigo & bit:
                alto = min(alto, limite)
            else:
                baixo = max(baixo, limite)
        return baixo, alto

    esq, dire = p.zona_e, p.zona_d
    validas = zonas_validas(g)
    if esq not in validas or dire not in validas:
        return False
    # Intervalos disjuntos são possíveis quando a menor distância entre
    # eles cabe em z. Na igualdade, as duas fronteiras devem estar incluídas.
    for longe, perto in ((esq, dire), (dire, esq)):
        minimo, maximo = intervalo(longe)[0], intervalo(perto)[1]
        diferenca = minimo - maximo
        if diferenca > p.z:
            return False
        if diferenca == p.z and (zona(g, minimo) != longe or zona(g, maximo) != perto):
            return False
    return True


def descricao_zona(z):
    if not z:
        return "Interna"
    return "Redução de " + ", ".join(
        nome for bit, nome in [(1, "escoamento"), (2, "enrugamento"), (4, "flexão da mesa")] if z & bit
    )


def d_min(t):
    return 3 if t <= 6.3 else 5 if t <= 12.5 else 6 if t <= 19 else 8


def d_borda(t):
    return t if t < 6.3 else t - 1.5


def posicao_resultante(g, b, c):
    """Braço na mesa desde a face da alma para o equilíbrio da chapa."""
    h = g.d - 2 * g.tf
    return 0.60 * b * h / (h - c)


_ESPESSURAS = (6.3, 8, 9.5, 12.7, 16, 19, 22.4, 25.4, 31.5, 38.1, 44.5, 50.8)


def rec(p):
    """Faixas dos filetes e da chapa. Resguardo de 2 mm no recorte é construtivo."""
    a, g = p.pilar, p.viga
    dm = d_min(min(a.tf, g.tf))
    da = d_min(min(a.tw, g.tf))
    bmin = g.bf / 3 - g.tw / 2
    bmax = (g.bf - g.tw) / 2
    c = math.ceil(g.r + 2)
    tmin = max(g.tf / 2, p.b / 16)
    # O mínimo acima é normativo. Na sugestão, admitem-se também compressão
    # e o limite de desalinhamento do modelo, seja qual for o caso ativo.
    tf_projetada = a.tf / math.cos(p.alfa)
    limite_bt = 0.56 * math.sqrt(200000 / ACOS[p.aco_chapa][0])
    b = math.floor(bmax / 5) * 5
    alcance = (a.bf - g.tw) / 2
    motivo = ""
    if a.bf > g.bf:
        motivo = "A mesa do pilar ultrapassa a largura da viga."
    elif abs(math.degrees(p.alfa)) > 10 + 1e-9:
        motivo = "A inclinação excede o domínio do modelo."
    elif not zonas_compativeis(p):
        motivo = "As faixas de extremidade são incompatíveis."
    espessura_possivel = False
    for largura in range(b, math.ceil(bmin) - 1, -5):
        ex = max(g.tf / 2, largura / 16, largura / limite_bt, tf_projetada / 2)
        t = next((s for s in _ESPESSURAS if ex <= s <= 2 * tf_projetada), None)
        if t is not None:
            espessura_possivel = True
            if not c < posicao_resultante(g, largura, c) <= min(largura, alcance):
                continue
            b = largura
            break
    else:
        motivo = motivo or (
            "Nenhuma largura da série posiciona a resultante no trecho sob a mesa do pilar."
            if espessura_possivel
            else "Nenhuma espessura da lista de oficina atende simultaneamente ao alinhamento das mesas, "
            "aos mínimos geométricos e à esbeltez para compressão."
        )
    sugestao_valida = not motivo
    if not sugestao_valida:
        # Não substituir as medidas do usuário na ausência de opção de oficina.
        t = p.t
    de = d_min(min(g.tf, p.t))
    de = max(de, d_min(min(g.tw, p.t)))
    return dict(
        dm=dm,
        da=da,
        de=de,
        bmin=bmin,
        bmax=bmax,
        tmin=tmin,
        cmin=g.r,
        cmax=min(p.b, (g.d - 2 * g.tf) / 2),
        b=b,
        c=c,
        t=t,
        sugestao_valida=sugestao_valida,
        motivo_sugestao=motivo,
        alcance=alcance,
        sobreposicao=max(0.0, min(p.b, alcance) - p.c),
        dm_rec=max(5, dm),
        da_rec=max(5, da),
        de_rec=max(5, d_min(min(g.tf, t)), d_min(min(g.tw, t))),
        espacamento=p.pilar.d / math.cos(p.alfa) - p.t,
        sobra=(g.bf - a.bf) / 2,
        li=(a.bf - a.tw) / 2 - a.r,
        la=a.h / math.cos(p.alfa),
    )


def fora_do_dominio(p):
    """Impede que uma extrapolação com interferências se confunda com uma aprovação."""
    r = rec(p)
    return (
        r["sobra"] < 0
        or not zonas_compativeis(p)
        or abs(math.degrees(p.alfa)) > 10 + 1e-9
        or r["li"] <= p.dm + p.da
        or p.pilar.h <= 2 * p.dm
        or (
            p.enrijecer
            and (
                p.b > r["bmax"]
                or p.c < p.viga.r
                or r["sobreposicao"] <= 0
                or r["espacamento"] <= p.t + 2 * p.de
                or abs(p.t - p.pilar.tf / math.cos(p.alfa)) > min(p.t, p.pilar.tf / math.cos(p.alfa))
            )
        )
    )


def alertas(p):
    """Interferências não anulam índices. Dados geometricamente impossíveis param antes de dividir."""
    a, g = p.pilar, p.viga
    r = rec(p)
    avisos = []
    if not zonas_compativeis(p):
        avisos.append(
            f"Faixas de extremidade incompatíveis. A diferença entre as distâncias das linhas à ponta "
            f"mais próxima não pode superar z = {fmt(p.z)} mm. Reveja as duas faixas."
        )
    if r["sobra"] < 0:
        avisos.append(
            "Mesa do pilar mais larga que a viga. Parte do contorno fica sem apoio. Os índices pressupõem toda a largura ligada e não são aplicáveis a esta montagem."
        )
    elif r["sobra"] < p.dm:
        avisos.append(
            "Bordas próximas ou coincidentes. Conferir o acesso e o retorno do filete nas pontas das mesas. Os retornos não participam da resistência."
        )
    if abs(p.i) > 100 * math.tan(math.radians(10)) + 1e-9:
        avisos.append(
            "Inclinação fora do escopo de ±10° deste modelo. Qualificar a junta e rever a garganta antes de usar os índices."
        )
    if r["li"] < max(40, 4 * p.dm):
        avisos.append(
            f"Filetes internos de {fmt(r['li'])} mm. Pela seção 6.2.6.2.3, a perna de cálculo fica limitada a L/4. Conferir terminação e acesso ao raio."
        )
    if r["li"] <= p.dm + p.da or a.h <= 2 * p.dm:
        avisos.append(
            "Espaço insuficiente no encontro de filetes do pilar. Conferir sobreposição e acesso à raiz."
        )
    if p.enrijecer:
        if r["sobreposicao"] <= 0:
            avisos.append(
                "Sem sobreposição transversal entre o trecho soldado do enrijecedor e a projeção da mesa "
                "do pilar. A transferência pela mesa da viga exige verificação específica. "
                "Reveja o recorte ou a geometria antes de considerar o reforço."
            )
        elif r["sobreposicao"] < p.b - p.c:
            avisos.append(
                f"Sobreposição parcial na mesa da viga. Por chapa, {fmt(r['sobreposicao'], 3)} mm dos "
                f"{fmt(p.b - p.c, 3)} mm de solda ficam na projeção da mesa do pilar. O modelo considera "
                "o trecho inteiro. Confira a distribuição da força na mesa antes de adotar essa hipótese."
            )
        if not r["sugestao_valida"]:
            avisos.append(r["motivo_sugestao"] + " Confira o detalhe manualmente.")
        if p.b > r["bmax"]:
            avisos.append(
                "A chapa ultrapassa a borda da mesa da viga. A largura adotada na resistência pressupõe encaixe integral."
            )
        if p.c < g.r:
            avisos.append("O recorte de canto interfere no raio de laminação da viga.")
        elif p.c < r["c"]:
            avisos.append(
                "O recorte tem menos de 2 mm de folga sobre o raio. Conferir tolerâncias do laminado."
            )
        if p.b - p.c < max(40, 4 * p.de):
            avisos.append(
                f"Trechos de {fmt(p.b - p.c)} mm nas mesas da viga. A perna considerada nessas soldas é no máximo L/4."
            )
        if r["espacamento"] <= p.t + 2 * p.de:
            avisos.append("As chapas dos dois pares ou seus filetes se sobrepõem.")
        if abs(p.t - a.tf / math.cos(p.alfa)) > min(p.t, a.tf / math.cos(p.alfa)):
            avisos.append(
                "Desalinhamento apreciável entre centros das chapas e das mesas do pilar. Verificar a flexão local de transferência."
            )
        if p.t < r["tmin"] or p.b < r["bmin"]:
            avisos.append("Enrijecedores abaixo dos mínimos de 5.7.9.5. Rever largura ou espessura.")
    for label, d, ref, t in [
        ("Mesas", p.dm, r["dm"], min(a.tf, g.tf)),
        ("Alma", p.da, r["da"], min(a.tw, g.tf)),
    ] + ([("Chapas", p.de, r["de"], min(p.t, g.tw, g.tf))] if p.enrijecer else []):
        if d < ref:
            avisos.append(f"{label} · perna menor que o mínimo da Tabela 11 de {fmt(ref)} mm.")
        if d > d_borda(t):
            avisos.append(
                f"{label} · perna acima de {fmt(d_borda(t))} mm se executada ao longo de borda livre da peça mais fina. Confirmar junta de face e procedimento de soldagem."
            )
    return avisos


def validar(p):
    if p.pilar not in perfis().values() or p.viga not in perfis().values():
        raise ValueError("Selecione perfis do catálogo W ou HP.")
    if any(v not in ACOS for v in (p.aco_pilar, p.aco_viga, p.aco_chapa)) or p.eletrodo not in ELETRODOS:
        raise ValueError("Aço ou eletrodo desconhecido.")
    if type(p.enrijecer) is not bool or type(p.travado) is not bool or type(p.abaixo_mr) is not bool:
        raise ValueError("Opções de montagem inválidas.")
    if type(p.zonas_confirmadas) is not bool or p.apoio not in ("incerto", "restrito", "livre"):
        raise ValueError("Confira as faixas de extremidade e a restrição ao giro da viga no apoio.")

    def num(x):
        return type(x) in (int, float) and abs(x) <= 1e7 and math.isfinite(x)

    if not num(p.lb) or not 0 <= p.lb <= 1000000 or p.rotacao not in ("livre", "impedida", "incerta"):
        raise ValueError("Confira o comprimento destravado e a rotação da mesa.")
    if any(type(z) is not int or z not in zonas_validas(p.viga) for z in (p.zona_e, p.zona_d)):
        raise ValueError("Faixa de extremidade incompatível com a viga.")
    if not num(p.i) or abs(p.i) > 100:
        raise ValueError("Informe a inclinação em porcentagem entre −100 e +100.")
    if any(
        not num(x) or not 0.1 <= x <= lim
        for x, lim in [
            (p.dm, 60),
            (p.da, 60),
            (p.de, 60),
            (p.t, 100),
            (p.b, 500),
            (p.c, 500),
        ]
    ):
        raise ValueError(
            "Confira as dimensões em mm e as pernas dos filetes. Use medidas positivas dentro dos limites dos campos."
        )
    if p.enrijecer and p.c >= rec(p)["cmax"]:
        raise ValueError("O recorte elimina o comprimento de solda. Reduza c ou aumente o espaço disponível.")
    if not p.casos:
        raise ValueError("Inclua ao menos uma combinação de cálculo.")
    nomes = set()
    for k in p.casos:
        if (
            not isinstance(k.nome, str)
            or k.nome.strip().casefold().endswith(" · 45 kn")
            or not k.nome.strip()
            or k.nome.strip().casefold() in nomes
            or len(k.nome) > 65
            or any(ord(c) < 32 or 0xD800 <= ord(c) <= 0xDFFF or ord(c) in (0xFFFE, 0xFFFF) for c in k.nome)
        ):
            raise ValueError(
                "Use nomes únicos de até 65 caracteres. O final “ · 45 kN” fica reservado ao cálculo."
            )
        nomes.add(k.nome.strip().casefold())
        if (
            not all(num(x) for x in (k.n, k.v, k.m))
            or any(x is not None and not num(x) for x in (k.nv, k.vv))
            or (k.nv is not None and k.nv < 0)
            or 0 < math.hypot(k.n, k.v) < 1e-12
        ):
            raise ValueError("Confira as ações. Informe a força axial da viga em módulo.")


def salvar(p, projeto=""):
    validar(p)
    if (
        not isinstance(projeto, str)
        or len(projeto) > 120
        or any(ord(c) < 32 or 0xD800 <= ord(c) <= 0xDFFF or ord(c) in (0xFFFE, 0xFFFF) for c in projeto)
    ):
        raise ValueError("Identificação inválida.")
    dados = asdict(p)
    dados.update(viga=p.viga.nome, pilar=p.pilar.nome)
    return json.dumps(
        dict(family="lro_joelho_w", version=3, projeto=projeto, inputs=dados),
        allow_nan=False,
        ensure_ascii=False,
        indent=2,
    ).encode("utf-8")


def abrir(blob):
    try:
        if len(blob) > 2_000_000:
            raise ValueError("Arquivo maior que 2 MB.")
        obj = json.loads(blob)
        if (
            obj["family"] != "lro_joelho_w"
            or type(obj["version"]) is not int
            or obj["version"] not in (1, 2, 3)
        ):
            raise ValueError("Use um JSON de topo de pilar W/HP, versão 1, 2 ou 3.")
        d = obj["inputs"]
        campos = set(Entrada.__dataclass_fields__)
        if obj["version"] < 3:
            campos -= {"apoio", "zonas_confirmadas"}
        if obj["version"] == 1:
            campos = (campos - {"zona_e", "zona_d", "lb", "rotacao", "abaixo_mr"}) | {"balanco"}
        if (
            not isinstance(d, dict)
            or set(d) != campos
            or not isinstance(d["casos"], list)
            or any(set(k) != set(Caso.__dataclass_fields__) for k in d["casos"])
        ):
            raise ValueError("Há dados faltantes ou campos não reconhecidos.")
        d.update(
            pilar=perfis()[d["pilar"]], viga=perfis()[d["viga"]], casos=tuple(Caso(**k) for k in d["casos"])
        )
        if obj["version"] == 1:
            B = d.pop("balanco")
            i = d["i"]
            if (
                type(B) not in (int, float)
                or not 0.1 <= B <= 100000
                or type(i) not in (int, float)
                or not -100 <= i <= 100
                or any(k.nv is None or k.vv is None for k in d["casos"])
            ):
                raise ValueError("Geometria ou esforços inválidos no arquivo antigo.")
            a = d["pilar"]
            x = (a.d - a.tf) * math.hypot(1, i / 100) / 2
            if type(d["dm"]) not in (int, float) or B < x + a.tf * math.hypot(1, i / 100) / 2 + d["dm"]:
                raise ValueError(
                    "O arquivo antigo não tem espaço para a solda externa. Confira a configuração da viga."
                )
            d.update(zona_e=zona(d["viga"], B + x), zona_d=zona(d["viga"], B - x))
        p = Entrada(**d)
        validar(p)
        if obj["version"] == 2:
            # A v2 conservava confirmações ao mudar perfil e acrescentar combinações.
            # A v1 tem distância física, da qual as faixas foram recalculadas acima.
            p = replace(p, abaixo_mr=False, zonas_confirmadas=not (p.zona_e or p.zona_d))
        projeto = obj.get("projeto", "")
        if (
            not isinstance(projeto, str)
            or len(projeto) > 120
            or any(ord(c) < 32 or 0xD800 <= ord(c) <= 0xDFFF or ord(c) in (0xFFFE, 0xFFFF) for c in projeto)
        ):
            raise ValueError("Identificação inválida.")
        return p, projeto
    except (
        KeyError,
        TypeError,
        AttributeError,
        RecursionError,
        OverflowError,
        json.JSONDecodeError,
        UnicodeError,
    ) as e:
        raise ValueError("JSON inválido ou incompatível com a ligação soldada de topo.") from e

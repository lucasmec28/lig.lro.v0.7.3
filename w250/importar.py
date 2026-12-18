"""Formato de intercâmbio da base I/H 3D. Só importa entradas editáveis."""
import json
from math import isfinite

from .modelo.bitolas import BITOLAS
from .modelo.geometria import geometria, perfil
from .modelo.soldas import validar_detalhe, validar_espaco

FAMILIA = "lro_base_ih_3d"
ESPESSURAS = (9.5, 12.7, 16, 19, 22, 25, 32, 38, 44.5, 50, 63)
LIMITE = 256 * 1024


def _objeto(pares):
    dados = dict(pares)
    if len(dados) != len(pares):
        raise ValueError("O JSON contém chaves repetidas.")
    return dados


def _campos(obj, nome, obrigatorios, opcionais=""):
    obrigatorios = set(obrigatorios.split())
    if (not isinstance(obj, dict) or not obrigatorios <= obj.keys()
            or obj.keys() - obrigatorios - set(opcionais.split())):
        raise ValueError(f"Campos ausentes ou desconhecidos em {nome}.")


def _numero(valor, nome):
    if type(valor) not in (float, int) or abs(valor) > 2**53 - 1 or not isfinite(valor):
        raise ValueError(f"Valor numérico inválido em {nome}.")
    return float(valor)


def validar_soldas(a):
    """Aplica ao JSON e à tela os mesmos limites de representação da malha."""
    validar_detalhe(a["solda"], a["d"], a["alma"], a["i"], a["escala"])
    geo = geometria(a.get("perfil"), a["tipo"])
    validar_espaco(a["solda"], a["d"], a["alma"], geo, BITOLAS[a["tipo"]].lado/2)


def perna_arruela_inicial(tipo):
    """Valor de partida editável quando o arquivo não especifica a perna."""
    return 4. if tipo in ("D19", "D22") else 6.


def _entradas(a):
    _campos(a, "entradas do MEF", "acoes t d tipo i hef escala curta",
            "alma solda perfil caminho apoio_elastico")
    if not isinstance(a["acoes"], list) or len(a["acoes"]) != 5:
        raise ValueError("Informe cinco ações na ordem N, Mx, My, Vx e Vy.")
    a["acoes"] = [_numero(x, "ações") for x in a["acoes"]]
    a.setdefault("solda", "filetes")
    a.setdefault("alma", 6)
    for k in ("t", "d", "i", "hef", "escala", "alma"):
        _numero(a[k], k)
    if a["t"] not in ESPESSURAS or not isinstance(a["tipo"], str) or a["tipo"] not in BITOLAS:
        raise ValueError("Chapa ou chumbador indisponível no formulário.")
    if not 100 <= a["hef"] <= 635 or type(a["curta"]) is not bool:
        raise ValueError("Confira o embutimento de 100 a 635 mm e a opção de trecho curto.")
    if a["escala"] not in (.5, 1., 2.):
        raise ValueError("Rigidez dos filetes indisponível no formulário.")
    if "perfil" in a:
        if a["perfil"] is None:
            raise ValueError("Omita o perfil para usar a seção de referência.")
        a["perfil"] = perfil(a["perfil"])
    validar_soldas(a)
    if "caminho" in a and a["caminho"] not in ("solta", "soldada"):
        raise ValueError("Caminho de corte desconhecido.")
    if "apoio_elastico" in a:
        apoio = a["apoio_elastico"]
        _campos(apoio, "apoio elástico", "h fck")
        for k in apoio:
            _numero(apoio[k], k)


def projeto(inputs, titulo, fuste, arruelas, origem=None):
    doc = dict(family=FAMILIA, version=1, inputs=inputs, projeto=titulo,
               fuste=fuste, arruelas=arruelas)
    if origem:
        doc["origem"] = origem
    return doc


def _ler(conteudo):
    if not isinstance(conteudo, (bytes, str)) or len(conteudo) > LIMITE:
        raise ValueError("Use um JSON de até 256 KiB.")
    try:
        if isinstance(conteudo, str) and len(conteudo.encode("utf-8")) > LIMITE:
            raise ValueError("Use um JSON de até 256 KiB.")
        if isinstance(conteudo, bytes):
            conteudo = conteudo.decode("utf-8-sig")
        obj = json.loads(conteudo.lstrip("\ufeff"), object_pairs_hook=_objeto)
        # Confere também strings inválidas e números não finitos nos metadados.
        json.dumps(obj, ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("Arquivo inválido. Use JSON em UTF-8.") from exc
    if not isinstance(obj, dict):
        raise ValueError("O arquivo deve conter um objeto JSON.")
    return obj


def decodificar(conteudo):
    """Aceita entradas históricas do MEF e projetos completos. Não aceita resultados."""
    return _normalizar(_ler(conteudo))


def para_painel(conteudo):
    obj = _ler(conteudo)
    completo = "family" in obj
    return _normalizar(obj), completo


def validar_lote(origem):
    if "lote" not in origem:
        return
    dados = origem["lote"]
    _campos(dados, "lote", "principal linhas selecao")
    linhas, selecao = dados["linhas"], dados["selecao"]
    if not isinstance(linhas, list) or not isinstance(selecao, list):
        raise ValueError("Confira as linhas do lote e a seleção de combinações.")
    if len(linhas) > 1999:
        raise ValueError("O arquivo permite até 2.000 linhas de esforços digitadas.")
    serie = origem.get("combinacoes", {})
    if any(not isinstance(k, str) or k not in serie for k in selecao):
        raise ValueError("O lote contém combinação ausente na série.")
    nomes = [dados["principal"], *selecao]
    for linha in linhas:
        if not isinstance(linha,list) or len(linha) != 6:
            raise ValueError("Informe nome, N, Mx, My, Vx e Vy em cada linha.")
        nomes.append(linha[0])
        for valor in linha[1:]:
            _numero(valor, "esforços do lote")
    if any(not isinstance(k,str) or not k.isprintable() or not k.strip() or
           k != k.strip() or len(k)>80 for k in nomes):
        raise ValueError("Use nomes de combinação de 1 a 80 caracteres.")
    if len(set(nomes)) != len(nomes):
        raise ValueError("Use um nome diferente para cada combinação do lote.")


def _serie(origem):
    if "combinacoes" not in origem:
        if "combinacao" in origem:
            raise ValueError("A combinação ativa exige a série de origem.")
        return
    casos = origem["combinacoes"]
    if not isinstance(casos, dict) or not 1 <= len(casos) <= 2000:
        raise ValueError("A série deve ter de 1 a 2.000 combinações.")
    for nome, vetor in casos.items():
        if not nome.strip() or len(nome) > 80 or not nome.isprintable():
            raise ValueError("Identifique cada combinação em uma linha com até 80 caracteres.")
        if not isinstance(vetor, list) or len(vetor) != 6:
            raise ValueError("Cada combinação deve ter N, Mx, My, Vx, Vy e Mz, nessa ordem.")
        for x in vetor:
            _numero(x, "combinações")
    chave = origem.get("combinacao")
    if not isinstance(chave, str) or chave not in casos:
        raise ValueError("Escolha uma combinação ativa existente na série.")
    mz = casos[chave][5]
    if origem.setdefault("Mz_kNm", mz) != mz:
        raise ValueError("O Mz da origem diverge do valor da combinação ativa.")


def alterada(origem, acoes):
    return bool(origem.get("combinacoes")) and list(acoes) != origem["combinacoes"][origem["combinacao"]][:5]


def titulo_mc(titulo, origem, acoes):
    if not origem.get("combinacoes"):
        return titulo
    referencia = "Combinação " + origem["combinacao"]
    if alterada(origem, acoes):
        referencia += " (ações editadas)"
    return " · ".join(filter(None, [titulo, referencia]))


def _normalizar(obj):
    completo = "family" in obj
    origem = obj.pop("origem", {})
    if not isinstance(origem, dict):
        raise ValueError("Os metadados de origem devem formar um objeto.")
    if "Mz_kNm" in origem:
        _numero(origem["Mz_kNm"], "Mz_kNm")
    _serie(origem)
    validar_lote(origem)
    if "detalhe_preliminar" in origem and type(origem["detalhe_preliminar"]) is not bool:
        raise ValueError("Indique detalhe_preliminar como verdadeiro ou falso.")
    if completo:
        _campos(obj, "projeto", "family version inputs projeto fuste arruelas")
        if obj["family"] != FAMILIA or type(obj["version"]) is not int or obj["version"] != 1:
            raise ValueError("Selecione um projeto da base I/H biaxial 3D, versão 1.")
        titulo = obj["projeto"]
        if not isinstance(titulo, str) or len(titulo) > 120 or not titulo.isprintable():
            raise ValueError("Nome do projeto inválido. Use uma linha de até 120 caracteres.")
        a, p, arr = obj["inputs"], obj["fuste"], obj["arruelas"]
        _entradas(a)
        _campos(p, "fuste", "bx by ex ey h fck fc_aci graute")
        _campos(arr, "arruelas", "soldada perna")
    else:
        a = obj
        _entradas(a)
        if any(a["acoes"][3:]) and "caminho" not in a:
            raise ValueError("Com corte, informe o campo caminho como solta ou soldada.")
        titulo = ""
        apoio = a.get("apoio_elastico", {})
        fck = apoio.get("fck", 25.)
        p = dict(bx=700., by=800., ex=0., ey=0., h=apoio.get("h", 900.),
                 fck=fck, fc_aci=fck, graute=2*fck)
        soldada = a.get("caminho") == "soldada"
        arr = dict(soldada=soldada, perna=perna_arruela_inicial(a["tipo"]) if soldada else None)

    for k in p:
        p[k] = _numero(p[k], k)
    if min(p[k] for k in ("bx", "by", "h", "graute")) <= 0 or not all(
            20 <= p[k] <= 60 for k in ("fck", "fc_aci")):
        raise ValueError("Confira as dimensões, o graute e as resistências do concreto (20 a 60 MPa).")
    if any(p[k] != v for k, v in a.get("apoio_elastico", {}).items()):
        raise ValueError("Altura ou fck do apoio elástico diverge do fuste.")
    if type(arr["soldada"]) is not bool:
        raise ValueError("Indique se as arruelas são soldadas.")
    if arr["soldada"]:
        if not 1 <= _numero(arr["perna"], "perna da arruela") <= 15:
            raise ValueError("Perna da arruela fora da faixa do formulário (1 a 15 mm).")
    elif arr["perna"] is not None:
        raise ValueError("Arruela solta não deve ter perna de solda.")
    caminho = "soldada" if arr["soldada"] else "solta"
    if a.get("caminho", caminho) != caminho:
        raise ValueError("O caminho de corte diverge da configuração das arruelas.")
    if any(a["acoes"][3:]):
        a["caminho"] = caminho
    else:
        a.pop("caminho", None)
    return projeto(a, titulo, p, arr, origem)


def avisos(origem, acoes):
    textos = []
    if alterada(origem, acoes):
        textos.append("As ações editadas diferem da combinação de origem. "
                      "A referência e a torção informada são as do caso original.")
    if origem.get("detalhe_preliminar"):
        textos.append("Detalhe preliminar. Confira as medidas, os materiais, o fuste e as arruelas "
                      "antes de usar os resultados. Os valores importados são de partida.")
    mz = origem.get("Mz_kNm")
    if mz:
        valor = f"{mz:.8g}".replace(".", ",")
        textos.append(f"O arquivo de origem informa Mz = {valor} kN·m. A torção não é calculada "
                      "nesta ligação. A verificação não cobre a combinação completa.")
    return textos

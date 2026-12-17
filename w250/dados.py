"""Campanhas de leitura R11, R19, R25 e R27."""

from functools import lru_cache
from math import isclose
from pathlib import Path
from zipfile import ZipFile
import json

ARQUIVO = Path(__file__).with_name("resultados.zip")


ADICIONAIS = ARQUIVO.with_name("adicionais.zip")


@lru_cache(maxsize=1)
def adicionais():
    if not ADICIONAIS.is_file():
        return ()
    with ZipFile(ADICIONAIS) as z:
        return tuple(Path(p).stem for p in z.namelist()
                     if p.startswith("dados/") and p.endswith(".json"))


def casos():
    if not ARQUIVO.exists():
        return []
    with ZipFile(ARQUIVO) as z:
        ids = {
            Path(p).stem
            for p in z.namelist()
            if p.startswith("dados/") and p.endswith(".json")
        }
    primeiros = [s for s in ("Bt32", "C1t32", "T1t32") if s in ids]
    return primeiros + sorted(ids.difference(primeiros))


@lru_cache(maxsize=1)
def novos():
    """Soluções R25 com o campo da própria combinação, indexadas por ID."""
    base = ARQUIVO.parent / "exemplos_r25"
    dados = {}
    for caminho in sorted(base.glob("*.zip")):
        with ZipFile(caminho) as z:
            dados[caminho.stem] = json.loads(z.read("resultado.json"))
    return dados


@lru_cache(maxsize=1)
def novos_apoio():
    """Referências rígidas da campanha de sensibilidade, fora das séries históricas."""
    from .sensibilidade import PASTA
    entradas={}
    for f in sorted(PASTA.glob('*.zip')):
        with ZipFile(f) as z:
            if 'rigido.json' in z.namelist():
                entradas[f.stem]=json.loads(z.read('rigido.json'))
    return entradas


def ler(nome):
    if Path(nome).name != nome:
        raise ValueError("Identificação de caso inválida.")
    if nome in novos_apoio():
        from copy import deepcopy
        return deepcopy(novos_apoio()[nome])
    if nome in novos():
        from copy import deepcopy
        return deepcopy(novos()[nome])
    with ZipFile(ADICIONAIS if nome in adicionais() else ARQUIVO) as z:
        return json.loads(z.read("dados/" + nome + ".json"))


@lru_cache(maxsize=1)
def _indice():
    return {n: ler(n)["resumo"] for n in [*casos(), *adicionais(), *novos(), *novos_apoio()]}


@lru_cache(maxsize=4)
def acervo29(caminho, parte="rigido"):
    """O ensaio biaxial R29 possui campo próprio para cada caminho de corte."""
    from .modelo.campos import entrada, assinatura
    if caminho not in ("solta", "soldada") or parte not in ("rigido","apoio"):
        raise ValueError("Caminho ou arquivo inválido.")
    arquivo=ARQUIVO.parent / "casos_r29" / (caminho+".zip")
    with ZipFile(arquivo) as z:
        v=json.loads(z.read(parte+".json"))
    ref=entrada(ler("Bt44_5"))
    ref.update(caminho=caminho)
    for campo in (v["solucoes"] if parte=="apoio" else [v]):
        if entrada(campo)!=ref or campo["campos"]["assinatura"]!=assinatura(campo):
            raise ValueError("Caso R29 incompatível com o detalhe.")
    return v


def correspondente(p):
    if p.get("perfil") is not None or p.get("caminho"):
        return None  # A campanha histórica restringia os quatro furos em z=0.
    for n, r in _indice().items():
        if (r.get("solda", "filetes"), r.get("alma", 6)) != (p.get("solda", "filetes"), p.get("alma", 6)):
            continue
        if r["ct"] or r["malha"] != {8: "H", 9: "I", 10: "J", 13: "M"}.get(p["i"]):
            continue
        if any(r[x] != p[x] for x in ("tipo", "t", "d", "hef", "escala", "curta")):
            continue
        if len(p["acoes"]) == 5 and all(
            isclose(r[k], v, abs_tol=1e-9, rel_tol=0)
            for k, v in zip(("N", "Mx", "My", "Vx", "Vy"), p["acoes"])
        ):
            return n
    return None


def casos_integral():
    """Preserva o arquivo histórico com 52 resultados e separa o teste de contato."""
    return [n for n, r in _indice().items() if n not in novos() and n not in novos_apoio() and n not in adicionais() and not r["ct"] and abs(r["Cw"]) <= 1.e-9]


def comparaveis(resumo):
    """Mantém fixos carregamento, chapa, chumbadores, rigidez e recuo."""
    if resumo.get("perfil") is not None:
        return
    for nome, r in _indice().items():
        if r["ct"] or abs(r["Cw"]) > 1.e-9:
            continue
        if any(r[k] != resumo[k] for k in ("tipo", "t", "hef", "curta", "escala", "recuo")):
            continue
        if all(isclose(r[k], resumo[k], abs_tol=1.e-9, rel_tol=0)
               for k in ("N", "Mx", "My", "Vx", "Vy")):
            yield nome

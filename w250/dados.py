"""Acesso somente de leitura à campanha resolvida da R11."""

from functools import lru_cache
from math import isclose
from pathlib import Path
from zipfile import ZipFile
import json

ARQUIVO = Path(__file__).with_name("resultados.zip")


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


def ler(nome):
    if Path(nome).name != nome:
        raise ValueError("Identificação de caso inválida.")
    with ZipFile(ARQUIVO) as z:
        return json.loads(z.read("dados/" + nome + ".json"))


@lru_cache(maxsize=1)
def _indice():
    return {n: ler(n)["resumo"] for n in casos()}


def correspondente(p):
    for n, r in _indice().items():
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

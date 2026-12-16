"""Comparação de resultados com a campanha de regressão. Sem crédito resistente."""
import csv
from hashlib import sha256
import json
from math import isclose
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]/"docs"/"Comparacao_W250_R31.csv"


def chave(identificacao, fuste):
    # 25 e 25.0 representam a mesma entrada. O nome livre do caso não a identifica.
    def normalizar(x):
        if isinstance(x, dict):
            return {k:normalizar(v) for k,v in x.items()}
        if isinstance(x, (tuple,list)):
            return [normalizar(v) for v in x]
        if type(x) in (int, float):
            return float(x) if x else 0.
        return x
    dados = normalizar([identificacao, fuste])
    return sha256(json.dumps(dados, sort_keys=True, allow_nan=False).encode()).hexdigest()


def comparar(codigo, maximos):
    """A ausência de registro não torna a referência um limite de projeto."""
    try:
        with BASE.open(encoding="utf-8-sig",newline="") as arq:
            linhas = [l for l in csv.DictReader(arq,delimiter=";") if l["chave"] == codigo]
        if not linhas:
            return "externa"
        if len(linhas) != 1:
            return "indisponivel"
        for k, v in maximos.items():
            ref = linhas[0][k]
            if (v is None) != (ref == ""):
                return "diverge"
            if v is not None:
                valor = float(ref.replace(",", "."))
                if (v > 1) != (valor > 1) or not isclose(v,valor,rel_tol=1.e-8,abs_tol=1.e-10):
                    return "diverge"
    except (OSError, ValueError, KeyError, AttributeError, csv.Error):
        return "indisponivel"
    return "reproduzida"

"""Dados em mm, MPa, kN e kN·m. Ações já combinadas à face inferior da viga."""

import json
import math
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from zipfile import ZipFile

ACOS = {"ASTM A572 Gr. 50": (345.0, 450.0), "ASTM A36": (250.0, 400.0)}
ELETRODOS = {"E70": 485.0}
PADRAO = "W 200 x 15,0"


def indice(u):
    """Elimina somente ruído de ponto flutuante na igualdade Sd = Rd."""
    return 1.0 if abs(u - 1.0) <= 8 * math.ulp(1.0) else u


def excede(u):
    return indice(u) > 1.0


@dataclass(frozen=True)
class Perfil:
    nome: str
    d: float
    bf: float
    tw: float
    tf: float
    r: float
    area: float

    @property
    def h(self):
        return self.d - 2 * (self.tf + self.r)


@lru_cache(maxsize=1)
def perfis():
    with ZipFile(Path(__file__).resolve().parents[1] / "codigo_lro.zip") as z:
        rows = json.loads(z.read("data/profiles.json"))
    return {
        a["name"]: Perfil(
            a["name"],
            a["d"],
            a["bf"],
            a["tw"],
            a["tf"],
            round((a["d"] - a["clear"]) / 2 - a["tf"], 3),
            round(a["area"], 3),
        )
        for a in rows
        if a["family"] in ("W", "HP")
    }


def _w200():
    return perfis()[PADRAO]


@dataclass(frozen=True)
class Caso:
    nome: str = "Exemplo 1"
    n: float = 60.0
    v: float = 12.0
    m: float = 6.0
    nv: float | None = 0.0
    vv: float | None = 0.0


@dataclass(frozen=True)
class Entrada:
    pilar: Perfil = field(default_factory=_w200)
    viga: Perfil = field(default_factory=_w200)
    i: float = 10.0
    zona_e: int = 0
    zona_d: int = 0
    lb: float = 0.0
    rotacao: str = "incerta"
    abaixo_mr: bool = False
    enrijecer: bool = True
    t: float = 6.3
    b: float = 45.0
    c: float = 13.0
    dm: float = 5.0
    da: float = 5.0
    de: float = 5.0
    aco_pilar: str = "ASTM A572 Gr. 50"
    aco_viga: str = "ASTM A572 Gr. 50"
    aco_chapa: str = "ASTM A36"
    eletrodo: str = "E70"
    travado: bool = False
    casos: tuple[Caso, ...] = (Caso(nv=30.0, vv=-20.0),)
    apoio: str = "incerto"
    zonas_confirmadas: bool = True

    @property
    def alfa(self):
        return math.atan(self.i / 100)

    @property
    def z(self):
        return (self.pilar.d - self.pilar.tf) / math.cos(self.alfa)


@dataclass(frozen=True)
class Item:
    nome: str
    sd: float
    rd: float
    unidade: str
    formula: str
    conta: str
    ref: str
    grupo: str
    info: bool = False

    @property
    def u(self):
        return indice(self.sd / self.rd)


@dataclass
class Resultado:
    caso: Caso
    itens: list[Item]
    passos: list[tuple[str, str]]
    avisos: list[str]
    entrada: Entrada
    pendencias: list[str] = field(default_factory=list)

    @property
    def pior(self):
        return max((j for j in self.itens if not j.info), key=lambda j: j.u)


def envoltoria(resultados):
    picos = {}
    for r in resultados:
        for j in r.itens:
            chave = (j.info, j.nome)
            if chave not in picos or j.u > picos[chave][1].u:
                picos[chave] = (r.caso.nome, j)
    return list(picos.values())

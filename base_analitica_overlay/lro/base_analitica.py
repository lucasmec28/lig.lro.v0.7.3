"""Dados da ligação e adaptação do mesmo motor analítico da revisão R03."""
import json
import math
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path

import quickjs

from .models import STEELS, profiles

FAMILY = "Placa de base W · duas chapas laterais · analítica"
SCOPE = ("Análise parcial, sem liberação global. Placa rígida no equilíbrio, faixas elásticas nos detalhes. "
         "Validar a compatibilidade entre esses modelos, o enrijecimento e a ligação ao bloco. "
         "A configuração enrijecida exige método alternativo ao procedimento simplificado da NBR 8800.")
SHEAR = ("Arruela solta, sem atrito. O corte passa à haste após o deslizamento. "
         "A nota d da Tabela 18 prevê solda da arruela quando necessária para transmitir o corte. "
         "O contato direto é uma hipótese de análise alternativa.")
# Tabela 18, corrigida em 25/02/2025. Diâmetro físico em polegadas convertido em mm.
@dataclass(frozen=True)
class Anchor:
    db: float
    hole: float
    washer: float
    washer_t: float
    h1: float
    grout: float
    block_min: float
    fc_min: float
    threads_inch: float

ANCHORS = {
    '3/4″': Anchor(19.05,33,50,6.3,450,40,900,20,10),
    '7/8″': Anchor(22.225,40,65,6.3,465,50,900,20,9),
    '1″': Anchor(25.4,45,75,8,465,60,900,25,8),
    '1 1/4″': Anchor(31.75,50,75,9.5,525,60,1100,25,7),
    '1 1/2″': Anchor(38.1,60,90,9.5,610,70,1300,25,6),
    '1 3/4″': Anchor(44.45,70,100,12.5,700,80,1600,25,5),
    '2″': Anchor(50.8,80,125,16,850,90,1800,30,4.5),
}
MATERIALS = ("ASTM A36", "ASTM A572 Gr.50", "USI-CIVIL 300", "USI-CIVIL 350")
PROFILE = "W 250 x 44,8"
DEFAULTS = dict(project="Base W", profile=PROFILE, steel="ASTM A36", bolt='3/4″', n=6,
                layout=0, B=320., L=480., tp=25., ts=10., h=120., flat=20., edge_x=40., edge_y=40.,
                N=84., Mx=44., My=12., Vx=48., Vy=-36., Mz=0., fc=30., hef=250.,
                block_x=800., block_y=900., depth=950., cx=0., cy=0., kc=20., leq=430.,
                plate_grade="ASTM A36", profile_grade="ASTM A572 Gr.50", grout_fc=60.,
                leg_flange=8., leg_web=6., leg_base=6., leg_side=6.,
                kh=20., offsets="", hole_override=None, grout_override=None, core=None, arm=None)

@lru_cache(maxsize=1)
def w_profiles():
    return {k:v for k,v in profiles().items() if v.family=="W"}

@lru_cache(maxsize=1)
def engine_source():
    return Path(__file__).with_name("base_analitica_motor.js").read_text(encoding="utf-8")

def fmt(x, digits=2):
    return f"{x:,.{digits}f}".replace(",", "_").replace(".", ",").replace("_", ".")

def parse_offsets(text, n, gap):
    if not text.strip():
        return [[0.,0.] for _ in range(n)]
    try:
        rows = [[float(v.replace(",", ".")) for v in row.replace(";", " ").split()]
                for row in text.splitlines() if row.strip()]
    except ValueError as e:
        raise ValueError("Use dois números em mm por haste, separados por espaço.") from e
    if len(rows)!=n or any(len(r)!=2 or not all(map(math.isfinite,r)) or math.hypot(*r)>gap+1e-10 for r in rows):
        raise ValueError("Informe um par Δx Δy por haste, com módulo até a folga radial do furo.")
    return rows

def calculate(data):
    c={**DEFAULTS, **data}
    for key,default in DEFAULTS.items():
        v=c[key]
        if isinstance(default,str):
            if not isinstance(v,str) or len(v)>(500 if key=="offsets" else 120) or any(ord(ch)<32 and (key!="offsets" or ch not in "\t\n\r") for ch in v):
                raise ValueError("Confira o campo de texto "+key+".")
        elif v is not None or default is not None:
            if isinstance(v,bool) or not isinstance(v,(int,float)) or abs(v)>1e8 or not math.isfinite(v):
                raise ValueError("Valor fora da faixa de cálculo em "+key+".")
    if (type(c["n"]) is not int or c["n"] not in (4,6,8) or type(c["layout"]) is not int
        or c["layout"] not in (0,1) or c["profile"] not in w_profiles() or c["bolt"] not in ANCHORS
        or c["steel"] not in MATERIALS or c["plate_grade"] not in MATERIALS or c["profile_grade"] not in MATERIALS[:2]):
        raise ValueError("Confira o perfil, aços, bitola e disposição das hastes.")
    if min(c[k] for k in ("grout_fc","leg_flange","leg_web","leg_base","leg_side","ts","kc","leq","kh"))<=0:
        raise ValueError("Informe resistências, pernas dos filetes, rigidezes e dimensões positivas.")
    plate=STEELS[c["plate_grade"]]
    if not plate.plate_min<=c["tp"]<=plate.plate_max:
        raise ValueError("Espessura da placa fora da faixa do material selecionado.")
    prof=w_profiles()[c["profile"]]
    steel=STEELS[c["steel"]]
    a=ANCHORS[c["bolt"]]
    hole=a.hole if c["hole_override"] is None else c["hole_override"]
    grout=a.grout if c["grout_override"] is None else c["grout_override"]
    if min(c["tp"],c["leq"],grout,c["edge_x"],c["edge_y"])<=0:
        raise ValueError("Espessuras, distâncias à borda e comprimento equivalente devem ser positivos.")
    if not steel.plate_min<=c["ts"]<=steel.plate_max:
        raise ValueError("Espessura da lateral fora da faixa do material selecionado.")
    if not 0<=c["flat"]<min(c["h"],(c["L"]-prof.d)/2):
        raise ValueError("O trecho reto do chanfro deve caber na altura e na projeção externa da chapa lateral.")
    if hole<=a.db:
        raise ValueError("O furo alargado deve ser maior que a haste.")
    offsets=parse_offsets(c["offsets"],c["n"],(hole-a.db)/2)
    at=math.pi/4*(a.db-0.9743*25.4/a.threads_inch)**2
    concrete=dict(hef=c["hef"],fc=c["fc"],depth=c["depth"],left=c["block_x"]/2-c["cx"],
                  right=c["block_x"]/2+c["cx"],back=c["block_y"]/2-c["cy"],
                  front=c["block_y"]/2+c["cy"],headed=True)
    if (min(concrete["left"],concrete["right"])<c["B"]/2 or
        min(concrete["front"],concrete["back"])<c["L"]/2):
        raise ValueError("O concreto deve alcançar o contorno da placa para este modelo de apoio.")
    if (c["core"] is None)!=(c["arm"] is None):
        raise ValueError("Para verificar a flexão da haste, informe o diâmetro mínimo da raiz e o braço.")
    p={k:c[k] for k in ("N","Mx","My","Vx","Vy","Mz","B","L","ts","h","n","layout","kc","kh")}
    p.update(flat=c["flat"],tf=prof.tf,d=prof.d,bf=prof.bf,ax=c["B"]/2-c["edge_x"],ay=c["L"]/2-c["edge_y"],db=a.db,
             fy=steel.fy,fub=400,ga1=1.10,ga2=1.35,ki=200000*at/c["leq"],hole=hole,
             mode=0,kn=0,pad=0,local=int(c["core"] is not None),fyb=250,
             core=c["core"] or 0,arm=c["arm"] or 0,qRd=.85*c["fc"]/1.40)
    ctx=quickjs.Context()
    ctx.eval(engine_source())
    fn=ctx.eval("""(str)=>{const {p,c,o}=JSON.parse(str);
      const r=BaseAnalitica.calculate(p,{k:p.kh,offsets:o});
      r.cone=BaseAnalitica.breakout(r.rods,c);return JSON.stringify(r);}""")
    try:
        result=json.loads(fn(json.dumps(dict(p=p,c=concrete,o=offsets),allow_nan=False)))
    except quickjs.JSException as e:
        raise ValueError(str(e).splitlines()[0].removeprefix("Error: ")) from e
    s=dict(c=c,p=p,profile=asdict(prof),anchor=asdict(a),concrete=concrete,offsets=offsets,
                at=at,grout=grout,r=result)
    from .base_analitica_componentes import supplement
    s["extra"]=supplement(s)
    return s

def checks(s):
    c,p,r=s["c"],s["p"],s["r"]
    critical=max(range(c["n"]),key=lambda i:r["rods"][i]["I"])
    wing=max(r["wings"],key=lambda w:w["I"])
    rows=[("Compressão de contato no concreto",r["qmax"],p["qRd"],"MPa",r["qmax"]/p["qRd"]),
          (f"Tração e corte · haste {critical+1}",r["Imax"],1.,"índice",r["Imax"]),
          (f"Flexão da lateral · aba {'+y' if wing['side']>0 else '−y'}, x = {fmt(wing['line'],1)} mm",
           wing["sigma"],p["fy"]/p["ga1"],"MPa",wing["I"])]
    cone=r["cone"]["worst"]
    if cone:
        rows.append(("Cone de tração · hastes "+", ".join(map(str,cone["ids"])),cone["load"],cone["rd"],"kN",cone["index"]))
    else:
        rows.append(("Cone de tração · sem haste tracionada",0.,None,"kN",None))
    if r["local"]:
        i,sec=max(enumerate(r["local"]["sections"]),key=lambda item:item[1]["index"])
        rows.append((f"Flexão, tração e corte · raiz da haste {i+1}",sec["stress"],p["fyb"]/p["ga1"],"MPa",sec["index"]))
    return rows + s["extra"]["rows"]


def dump_case(data):
    raw = {"modelo":"base_w_duas_laterais", "versao":1, "dados":{**DEFAULTS,**data}}
    return json.dumps(raw, ensure_ascii=False, allow_nan=False, indent=2).encode("utf-8")


def load_case(payload):
    if not isinstance(payload,bytes) or len(payload)>64000:
        raise ValueError("Informe um arquivo JSON da base com duas laterais de até 64 kB.")
    try:
        raw=json.loads(payload.decode("utf-8-sig"))
    except (ValueError,RecursionError) as exc:
        raise ValueError("Arquivo JSON inválido.") from exc
    if (not isinstance(raw,dict) or raw.get("modelo")!="base_w_duas_laterais"
        or raw.get("versao")!=1 or not isinstance(raw.get("dados"),dict)
        or set(raw["dados"])!=set(DEFAULTS)):
        raise ValueError("O arquivo deve corresponder ao modelo W com duas laterais e conter todos os campos.")
    c=raw["dados"]
    if c["hole_override"] is not None or c["grout_override"] is not None:
        raise ValueError("A tela utiliza as dimensões tabeladas do furo e do graute.")
    return calculate(c)["c"]

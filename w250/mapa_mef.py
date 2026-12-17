"""Mapas da placa a partir do MEF de sólidos, sem interpolar dados ausentes.

Os dados da campanha são reprocessados pelo mesmo solver das ações livres.
Uma figura só é emitida se os parâmetros, o índice de controle e a geometria
forem compatíveis. A assinatura inclui a rigidez quando o contato é deformável.
"""
from functools import lru_cache
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile, BadZipFile

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from matplotlib import get_data_path

from .modelo.campos import assinatura, entrada
from .modelo.geometria import geometria
from .modelo.premissas import indice_solda

ARQUIVO = Path(__file__).with_name("campos.zip")
NAVY, TEAL, AMBER = "#132F41", "#006B67", "#B64D20"
MUTED, LIGHT = "#466376", "#CFDDE3"
AZUIS = ("#E6F4F5", "#ACE1DB", "#55C0B6", "#109791", "#06677D", "#1C4268", "#142D50")
TENSOES = ("#E2F2F7", "#9BDCE4", "#44BCB0", "#07928E", "#0E697D",
           "#F4C760", "#EC7D33", "#AA2922")


def _campos_validos(obj, campo):
    r = obj["resumo"]
    if campo.get("assinatura") != assinatura(obj) or r["ct"]:
        return False
    xy = np.asarray(campo["xy_mm"], dtype=float)
    elem = np.asarray(campo["elementos"])
    vm, uz = (np.asarray(campo[k], dtype=float) for k in ("vm", "uz_mm"))
    if (xy.ndim != 2 or xy.shape[1] != 2 or uz.shape != (len(xy),)
            or elem.ndim != 2 or elem.shape[1] != 4 or vm.shape != (len(elem),)
            or elem.dtype.kind not in ('i', 'u') or not len(elem)
            or elem.min() < 0 or elem.max() >= len(xy) or campo["camadas"] != 6):
        return False
    if (not all(np.isfinite(x).all() for x in (xy, vm, uz))
            or vm.min() < 0 or uz.min() < 0):
        return False
    geo = geometria(r.get("perfil"), r["tipo"])
    dims = [geo.B/2, geo.L/2]
    if not (np.allclose(xy.max(0), dims) and np.allclose(-xy.min(0), dims)):
        return False
    # Não basta comparar o máximo global. A coordenada do ponto informado
    # deve pertencer a uma das células que atingem esse mesmo valor.
    local = obj["placa"]["VM"]
    if max(abs(vm.max() - v) for v in (r["VM"], local["indice"])) > 1.e-6:
        return False
    candidatas = xy[elem[np.abs(vm - vm.max()) <= 1.e-6]]
    gauss = np.array([[-1., -1.], [1., -1.], [1., 1.], [-1., 1.]])
    shape = ((1 + gauss[:, None] * gauss[None, :] / np.sqrt(3)) / 2).prod(axis=2)
    pontos = shape @ candidatas
    return bool(np.min(np.linalg.norm(pontos - [local["x_mm"], local["y_mm"]], axis=2)) < 1.e-5)


def arquivos():
    """Aceita o pacote único da distribuição local e os volumes independentes do repositório."""
    return (ARQUIVO, *sorted(ARQUIVO.parent.glob(ARQUIVO.stem + "_*.zip")))


def _indice():
    indice = {}
    for pacote in arquivos():
        try:
            with ZipFile(pacote) as z:
                for nome in z.namelist():
                    if nome.endswith(".json"):
                        indice[Path(nome).stem] = pacote
        except (BadZipFile, OSError):
            continue
    return indice


def disponiveis():
    """Identificadores pré-calculados. A leitura ainda confere cada campo."""
    return frozenset(_indice())


def obter(obj):
    """Dados do próprio cálculo ou caso arquivado conferido. Nunca estima um campo."""
    try:
        dados = obj.get("campos")
        if dados is None:
            identificador = obj["resumo"]["id"]
            if not identificador or Path(identificador).name != identificador:
                return None
            with ZipFile(_indice()[identificador]) as z:
                dados = json.loads(z.read(identificador + ".json"))
        return dados if _campos_validos(obj, dados) else None
    except (BadZipFile, KeyError, ValueError, TypeError, OSError, AttributeError):
        return None


def _fmt(x, dig=3):
    return f"{x:.{dig}f}".replace(".", ",").replace("-", "−")


@lru_cache(maxsize=4)
def _paleta(cores):
    rgb = np.array([tuple(bytes.fromhex(v[1:])) for v in cores])
    steps = np.linspace(0, 1, 256)
    xp = np.linspace(0, 1, len(rgb))
    paleta = np.stack([np.interp(steps, xp, c) for c in rgb.T], axis=1)
    return [tuple(row) for row in paleta.round().astype(int).tolist()]


def figura(obj, anc=None):
    """PNG para app e Word. Planta sem deformar a geometria. +Y para cima."""
    campo = obter(obj)
    if campo is None:
        return None
    xy = np.array(campo["xy_mm"])
    elementos = np.array(campo["elementos"])
    uz = np.array(campo["uz_mm"])
    vm = np.array(campo["vm"])
    r = obj["resumo"]
    vm_local = obj["placa"]["VM"]
    geo = geometria(r.get("perfil"), r["tipo"])
    modo = r.get("solda", "filetes")
    sx, sy = xy.max(0)
    largura, altura = 1664, 880
    esc = 2
    canvas = Image.new("RGB", (largura * esc, altura * esc), "white")
    draw = ImageDraw.Draw(canvas)
    fontes = {}

    def txt(x, y, s, pt=26, cor=NAVY, negrito=False, ancora='lm'):
        chave = (pt, negrito)
        if chave not in fontes:
            arq = 'DejaVuSans-Bold.ttf' if negrito else 'DejaVuSans.ttf'
            fonte = Path(get_data_path()) / "fonts" / "ttf" / arq
            fontes[chave] = ImageFont.truetype(str(fonte), pt * esc)
        draw.text((x * esc, y * esc), s, fill=cor, font=fontes[chave], anchor=ancora)

    def linha(coords, cor, esp=2):
        draw.line([(round(x * esc), round(y * esc)) for x, y in coords],
                  fill=cor, width=round(esp * esc), joint="curve")

    for k, (titulo, subtitulo, arr, pico, pal) in enumerate([
        ("Von Mises linearizado", "Índice máximo nas duas faces", vm,
         (vm_local["x_mm"], vm_local["y_mm"]), TENSOES),
        ("Abertura da chapa", "Deslocamento da face inferior", uz[elementos].max(1),
         xy[uz.argmax()], AZUIS),
    ]):
        a = 20 + k * largura / 2
        txt(a, 39, titulo, 35, NAVY, True)
        txt(a, 86, subtitulo, 27, MUTED)
        fator = min(290. / sy, 225. / sx)
        cx, cy = a + 240, 431
        pontos = (xy * [fator, -fator] + [cx, cy]) * esc
        quadrilateros = np.rint(pontos).astype(int)[elementos]
        cores = _paleta(pal)
        vmax = float(arr.max())
        niveis = np.rint(255 * arr / max(vmax, 1.e-14)).astype(int)
        for quad, n in zip(quadrilateros.tolist(), niveis):
            cor = cores[n]
            malha = tuple(int(.84 * v + .16 * base) for v, base in zip(cor, (18, 45, 60)))
            draw.polygon([tuple(p) for p in quad], fill=cor, outline=malha, width=1)

        # Projeção das raízes dos filetes e contorno das regiões de penetração.
        def traco(pontos):
            lados = [(cx+x*fator, cy-y*fator) for x,y in pontos]
            linha(lados, "white", 4.0)
            linha(lados, NAVY, 2.2)
        for nome in sorted({x["cordao"] for x in obj["estacoes"]}):
            trechos = [p for p in obj["estacoes"] if p["cordao"] == nome]
            traco([(p["x"], p["y"]) for p in (trechos[0], trechos[-1])])
        if modo in ("mista","total"):
            for y in (-geo.ye, geo.yi):
                traco([(-geo.xf,y),(geo.xf,y),(geo.xf,y+geo.tf),(-geo.xf,y+geo.tf),(-geo.xf,y)])
        if modo=="total":
            traco([(-geo.xw,-geo.ya),(geo.xw,-geo.ya),(geo.xw,geo.ya),
                   (-geo.xw,geo.ya),(-geo.xw,-geo.ya)])
        for h in obj["hastes"]:
            txt(cx + fator * h["x_mm"], cy - fator * h["y_mm"],
                str(h["haste"]), 27, NAVY, True, "mm")
        d = sx * fator
        ysup, yinf = cy-sy*fator, cy+sy*fator
        linha([(cx-d, ysup), (cx+d, ysup), (cx+d, yinf), (cx-d, yinf), (cx-d, ysup)], NAVY, 2.1)
        x, y = pico
        x0, y0 = cx + fator * x, cy - fator * y
        for raio, cor, esp in [(13, "white", 5), (11, NAVY, 2)]:
            draw.ellipse(((x0-raio)*esc, (y0-raio)*esc, (x0+raio)*esc, (y0+raio)*esc),
                         outline=cor, width=esp*esc)
        a += 515
        txt(a, 156, "PICO" if k == 0 else "MÁXIMO", 23, MUTED, True)
        txt(a, 203, indice_solda(vmax) if not k else _fmt(vmax, 3 if vmax >= .01 else 5) + " mm",
            36 if k == 0 else 32, AMBER if not k and vmax > 1 else NAVY, True)
        txt(a, 255, "X  " + _fmt(x, 1) + " mm", 25)
        txt(a, 292, "Y  " + _fmt(y, 1) + " mm", 25)
        txt(a, 358, "U = σVM / (fy/1,10)" if k == 0 else "uz  (mm)", 24, TEAL, True)
        for j, cor in enumerate(cores):
            yb = 706 - j * 300 / 256
            draw.rectangle((a * esc, (yb - 1.5)*esc, (a+39)*esc, yb * esc), fill=cor)
        for t in (0., .25, .5, .75, 1.):
            yb = 706 - 300*t
            linha([(a+39,yb),(a+51,yb)], NAVY, 1.5)
            txt(a+66, yb, _fmt(t*vmax, 3 if not k or vmax >= .01 else 5), 26)
        if k == 0 and vmax > 1.:
            y_lim = 706 - 300 / vmax
            linha([(a-9, y_lim), (a+45, y_lim)], "white", 6)
            linha([(a-9, y_lim), (a+45, y_lim)], AMBER, 3)
            txt(a+176, y_lim, "U = 1", 23, AMBER, True)
        txt(cx, 762, "Máximo entre 4 pontos de Gauss" if k == 0 else "Máximo entre 4 nós por célula",
            24, MUTED, False,"mm")
    linha([(832, 20), (832, 780)], LIGHT, 2)
    linha([(22, 801), (1642, 801)], LIGHT, 2)
    rodape = (f"Malha {r['malha']}   •   {len(elementos):,} células em planta   •   "
              f"{campo['camadas']} camadas   •   +X à direita e +Y para cima   •   "
              "Soldas em azul").replace(",", ".")
    txt(832, 841, rodape, 24, MUTED, False, "mm")
    buf = BytesIO()
    canvas.resize((largura, altura), Image.Resampling.LANCZOS).save(buf, format="PNG")
    return buf.getvalue()

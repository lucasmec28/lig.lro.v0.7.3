"""Memória resumida das combinações da base I/H. Usa o lote já calculado."""
from io import BytesIO
from itertools import groupby
from docx.shared import RGBColor
from base_analitica_overlay.lro.base_w250_mc import _doc, _table, _f, _med, _page, _imagem
from .desenho31 import desenhar
from .modelo.bitolas import BITOLAS
from .modelo.geometria import geometria
from .modelo.premissas import detalhe_soldas, indice_solda


def _valor(v):
    """Distingue esforços pequenos de zeros e conserva sinais no relatório."""
    return format(v, ".4g").replace(".", ",").replace("-", "−") if 0 < abs(v) < .001 else _f(v)


def _percentual(v):
    if v != 1. and round(v*100, 3) == 100:
        return ("> " if v > 1 else "< ") + "100,000%"
    return _f(v*100, 3) + "%"


def _intervalos(numeros):
    """Agrupa sequências de casos para que empates longos não ocultem o texto."""
    partes = []
    for _, grupo in groupby(enumerate(sorted(numeros)), lambda item: item[1]-item[0]):
        ids = [item[1] for item in grupo]
        partes.append(str(ids[0]) if len(ids) == 1 else f"{ids[0]}–{ids[-1]}")
    return [" / ".join(partes[j:j+18]) for j in range(0, len(partes), 18)]


def _alerta(doc, texto):
    r = doc.add_paragraph().add_run(texto)
    r.bold = True
    r.font.color.rgb = RGBColor.from_string("913C13")


def _dados(doc, g, a, p, detalhe):
    b = BITOLAS[a["tipo"]]
    arruela = (f"Soldadas com filete de {_med(detalhe['perna'])} mm" if detalhe["soldada"] else "Soltas")
    _table(doc, ("Componente", "Dados comuns às combinações"), [
        ("Pilar", f"{g.nome}, ASTM A572 Gr. 50, sem enrijecedores"),
        ("Placa", f"A36 · {_med(g.B)} × {_med(g.L)} × {_med(a['t'])} mm"),
        ("Soldas do pilar", detalhe_soldas(a)),
        ("Chumbadores", f"4 de {b.nome} (Ø {_med(b.db)} mm), F1554 Gr. 55. Embutimento efetivo de {_med(a['hef'])} mm."),
        ("Furação", f"Ø {_med(b.furo)} mm. Passos em X e Y de {_med(2*g.ax)} e {_med(2*g.ay)} mm."),
        ("Arruelas superiores", f"{_med(b.lado)} × {_med(b.lado)} × {_med(b.ta)} mm. {arruela}."),
        ("Fuste", f"{_med(p['bx'])} × {_med(p['by'])} mm, altura de {_med(p['h'])} mm. "
                  f"Deslocamentos em X e Y de {_med(p['ex'])} e {_med(p['ey'])} mm."),
        ("Concreto e graute", f"fck = {_med(p['fck'])} MPa e f′c = {_med(p['fc_aci'])} MPa. "
                              f"Graute de {_med(b.gr)} mm, resistência de {_med(p['graute'])} MPa."),
    ], (24, 76), left=(0, 1), compact=True)
    r = dict(a, diametro=b.db, furo=b.furo, arruela=b.lado, ta=b.ta, graute=b.gr,
             recuo=5. if a["i"] == 10 else 0.)
    _imagem(doc, desenhar(r, p, **detalhe), "Geometria comum a todas as combinações. Cotas em mm.", 147)


def _maximos(doc, linhas, parcial, numeros):
    titulo = "Máximos parciais" if parcial else "Máximos por critério"
    _page(doc, titulo)
    doc.add_paragraph("Cada linha conserva as ações simultâneas da combinação indicada. "
                      "Em caso de empate, a rigidez corresponde ao primeiro caso listado. "
                      "O índice U compara solicitação e resistência ou o limite do critério.")
    empates = []
    excessos = {item["criterio"] for item in linhas if item["valor"] > 1 and not item["informativo"]}
    for info in (False, True):
        tabela = []
        for item in linhas:
            if item["informativo"] != info:
                continue
            nome, u = item["caso"], item["valor"]
            ids = [numeros[n] for n in item["empates"]]
            if len(ids) > 1:
                empates.extend((item["criterio"], faixa) for faixa in _intervalos(ids))
            tabela.append((item["criterio"], indice_solda(u), _percentual(u),
                           f"{numeros[nome]} · {nome}", _med(item["fator"])))
        if tabela:
            if info:
                doc.add_heading("Referências informativas", 2)
                nota = doc.add_paragraph("Estas referências auxiliam a leitura dos resultados e não decidem a resistência.")
                nota.paragraph_format.keep_with_next = True
            _table(doc, ("Verificação", "U máx.", "Uso", "Nº e combinação", "k / k₀"),
                   tabela, (34, 11, 15, 31, 9), left=(0, 3), compact=True)
            if info:
                for row in doc.tables[-1].rows[:-1]:
                    for cell in row.cells:
                        cell.paragraphs[0].paragraph_format.keep_with_next = True
            else:
                for row, valores in zip(doc.tables[-1].rows[1:], tabela):
                    if valores[0] in excessos:
                        for celula in row.cells[1:3]:
                            run = celula.paragraphs[0].runs[0]
                            run.bold = True
                            run.font.color.rgb = RGBColor.from_string("913C13")
    if empates:
        doc.add_heading("Combinações com o mesmo máximo", 2)
        _table(doc, ("Verificação", "Números dos casos empatados"), empates, (40, 60), left=(0, 1), compact=True)


def _casos(doc, resultado, numeros):
    doc.add_heading("Combinações e esforços", 1)
    falhas = resultado["falhas"]
    if falhas:
        doc.add_heading("Combinações sem solução", 2)
        _alerta(doc, "Corrija as falhas e recalcule antes de adotar uma envoltória.")
        _table(doc, ("Combinação", "Motivo"), list(falhas.items()), (35, 65), left=(0, 1), compact=True)
    if not numeros:
        return
    doc.add_heading("Combinações calculadas", 2)
    doc.add_paragraph("Forças em kN e momentos em kN·m no plano médio da chapa. N positivo comprime. "
                      "O eixo X é paralelo às mesas e Y à alma. A torção Mz é apenas informativa.")
    rows, notas = [], {}
    for nome, caso in resultado["casos"].items():
        num = numeros[nome]
        rows.append((f"{num} · {nome}", *map(_valor, caso["acoes"])))
        for nota in caso["pendencias"]:
            if not nota.startswith("Mz = "):
                notas.setdefault(nota, []).append(num)
    _table(doc, ("Nº e combinação", "N", "Mx", "My", "Vx", "Vy", "Mz"),
           rows, (31, 11, 11, 11, 11, 11, 14), compact=True)
    if notas:
        doc.add_heading("Pendências por combinação", 2)
        dados = [(faixa, nota) for nota, ids in notas.items() for faixa in _intervalos(ids)]
        _table(doc, ("Nº dos casos", "Pendência"), dados, (24, 76), left=(0, 1), compact=True)


def word(resultado, args, p, detalhe, projeto=""):
    """Emite os máximos do lote e indica falhas sem misturar entradas alteradas."""
    fixos = {k: v for k, v in args.items() if k not in ("acoes", "caminho", "apoio_elastico")}
    if resultado["base"] != dict(args=fixos, fuste=p, arruelas=detalhe):
        raise ValueError("O detalhe mudou desde a análise. Recalcule as combinações antes de emitir.")
    parcial = bool(resultado["falhas"])
    linhas = resultado["parcial" if parcial else "envoltoria"]
    numeros = {nome: i for i, nome in enumerate(resultado["casos"], 1)}
    g = geometria(fixos.get("perfil"), fixos["tipo"])
    codigo = "Lote parcial" if parcial else "Combinações"
    doc = _doc(True, codigo, g, em_estudo=True)
    doc.add_heading("Placa de base · combinações de cálculo", 1)
    if projeto:
        doc.add_paragraph(str(projeto))
    doc.add_paragraph(f"Combinações calculadas  ·  {_f(resultado['resolvidos'],0)} de {_f(resultado['total'],0)}.")
    for texto in resultado["avisos"]:
        _alerta(doc, texto)
    controles = [x for x in linhas if not x["informativo"]]
    if controles:
        maior = max(controles, key=lambda x:x["valor"])
        nomes = maior["empates"]
        nome = maior["caso"] if len(nomes) == 1 else f"{maior['caso']} e mais {len(nomes)-1}"
        doc.add_paragraph(f"Maior índice entre os casos calculados  ·  {maior['criterio']}  ·  "
                          f"{_percentual(maior['valor'])}  ·  {nome}")
        if maior["valor"] > 1:
            _alerta(doc, "Há índices de controle acima de 1,000. Consulte os valores em destaque.")
        else:
            doc.add_paragraph("Os índices de controle dos casos calculados ficaram até 1,000. "
                              "Confira as pendências e o domínio de aplicação antes de usar os resultados.")
    _dados(doc, g, fixos, p, detalhe)
    doc.add_heading("Alcance da avaliação", 2)
    doc.add_paragraph("O modelo transfere os esforços pelas soldas e verifica a ancoragem local sem crédito de armadura. "
                      "A avaliação não inclui a fundação. A envoltória considera as rigidezes de apoio "
                      "0,5 k₀, k₀, 2 k₀ e 4 k₀. O caso rígido serve para comparação.")
    doc.add_paragraph("Consulte a memória individual de cada combinação para examinar o equilíbrio, "
                      "o contato, os mapas e as hipóteses de montagem. A emissão não aprova o projeto.")
    if linhas:
        _maximos(doc, linhas, parcial, numeros)
    _casos(doc, resultado, numeros)
    out = BytesIO()
    doc.save(out)
    return out.getvalue()

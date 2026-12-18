"""Conteúdo comum à tela e às memórias do estudo local da base I/H."""
from .soldas import incorporar
from .ancoragem import conferir_fuste
from .geometria import geometria


def versao(obj):
    """Indica a revisão do critério de leitura, inclusive nos casos de arquivo."""
    if "r31" in obj:
        return "R31 • apoio rígido" if obj["r31"]["rigido"] else "R31"
    if "r29" in obj:
        return "R30" if obj["resumo"].get("k_N_mm3") is not None else "R30 • apoio rígido"
    return "R28" if obj["resumo"].get("k_N_mm3") is not None else "R28 • apoio rígido"


def _med(x, spec="g"):
    return format(x, spec).replace(".", ",")


def detalhe_soldas(r):
    modo = r.get("solda", "filetes")
    if modo == "total":
        return "Penetração total (PT) nas duas mesas e no trecho reto da alma."
    alma = _med(r.get("alma", 6))
    if modo == "mista":
        return f"Penetração total (PT) nas duas mesas e dois filetes E70 de {alma} mm na alma."
    return f"Filetes E70 de {_med(r['d'])} mm nas mesas e {alma} mm na alma."


def geometria_soldas(r):
    modo = r.get("solda", "filetes")
    g = geometria(r.get("perfil"), r["tipo"])
    texto = detalhe_soldas(r)
    if g.r:
        texto += (f" Raio nominal de {_med(g.r, '.10g')} mm. "
                  f"Afastamento de {_med(g.s+1-g.r, '.10g')} mm da tangência.")
    else:
        texto += (f" Sem raio de concordância. Afastamento de {_med(g.s+1)} mm "
                  "do encontro entre alma e mesa. Verificar à parte as soldas de composição do perfil.")
    if modo == "filetes":
        texto += f" Recuo de {_med(r['recuo'])} mm nas pontas das mesas."
        if r.get("perfil"):
            texto += (f" Comprimentos de cada filete em mm. Mesa externa {_med(g.bf-2*r['recuo'], '.10g')}, "
                      f"mesa interna {_med(g.xf-r['recuo']-g.xi, '.10g')} e alma {_med(2*g.ya, '.10g')}.")
    else:
        texto += (f" Cada mesa tem {_med(g.bf, '.10g')} × {_med(g.tf, '.10g')} mm. "
                  f"A alma participa em {_med(2*g.ya, '.10g')} mm, sem crédito nos raios.")
        if modo == "total":
            texto += f" Espessura da alma de {_med(g.tw, '.10g')} mm."
    if modo != "total":
        texto += f" Filetes sem retornos, com rigidez por área de {_med(r['escala'])} × G/a."
    return texto


def transferencia_soldas(r):
    if r["ct"]:
        return "Contato direto entre faces preparadas admitido só como teste de sensibilidade."
    local = "fora das áreas de PT" if r.get("solda", "filetes") != "filetes" else "entre perfil e placa"
    fechamento = format(r["fechamento"], ".6f").replace(".", ",")
    return (f"Toda a carga passa pelas soldas, sem crédito de contato direto. Nas faces livres {local} "
            f"pode ocorrer sobreposição numérica. Fechamento máximo de {fechamento} mm.")


def criterios_pt(modo):
    textos = [
        "A PT admite continuidade plena. UPT combina tensão normal e corte na seção linearizada. "
        "O pico da projeção nodal é sensível à malha. Ambos exigem revisão independente.",
        "Confirmar penetração, chanfro, acesso, consumível, procedimento e inspeção. "
        "Na junta em T com chapa de espera mantida, verificar Charpy V ≥ 27 J a no máximo 4 °C "
        "conforme 6.2.4.2.",
    ]
    if modo == "mista":
        textos.append("Filetes e PT têm verificações separadas no mesmo modelo de equilíbrio, conforme 6.2.3.")
    else:
        textos.append("Confirmar a extensão útil na alma. O modelo não desconta recortes para acesso.")
    return textos


def criterios_soldas(r):
    modo = r.get("solda", "filetes")
    textos = [
        "Cálculo elástico sem redistribuição. Sem limite de deformação. "
        "Conferir sensibilidade à malha, metal-base e terminações."
    ]
    if modo != "total":
        textos.append(
            "Uq verifica a força por comprimento pela Tabela 9, nota d, da ABNT NBR 8800:2024. "
            "Uloc verifica o pico na garganta. Uloc > 1 exige rever o detalhe pelo critério do estudo. "
            "Essa precaução não caracteriza ruptura ou limite pontual prescrito pela norma."
        )
    if modo != "filetes":
        textos.extend(criterios_pt(modo))
    return textos


def indice_solda(x):
    """Evita representar uma ultrapassagem da unidade como exatamente 1,000."""
    if x != 1 and round(x, 3) == 1:
        return (">" if x > 1 else "<") + " 1,000"
    return format(x, ".3f").replace(".", ",")


def equacao_indice(nome, x):
    """Mantém um único sinal ao escrever um índice perto da unidade."""
    valor = indice_solda(x)
    sinal = " " if valor.startswith(("<", ">")) else " = "
    return nome + sinal + valor


def resumo_armadura(alt):
    if alt.get("cenarios"):
        texto = (f"Armadura dedicada • {equacao_indice('U', alt['U_nominal'])} em k₀. "
                 f"Máximo {indice_solda(alt['U'])} em {_med(alt['fator'])} k₀.")
    else:
        texto = f"Armadura dedicada • {equacao_indice('U', alt['U'])} no apoio consultado, sem comparação de rigidezes."
    return texto + (" Rever a alternativa." if alt["U"] > 1 else " Confirmar o detalhamento.")


def tabela_armadura(alt):
    cab = ["Apoio", "Tmáx (kN)", "UN", "UV", "Interação U"]
    dados = [[_med(c['fator'])+" k₀", _med(max(t["T_kN"] for t in c["por_haste"]), ".3f"),
              *[indice_solda(c[k]) for k in ("UN", "UV", "U")]] for c in alt["cenarios"]]
    return cab, dados


def excessos_fora_do_nominal(estudo):
    """Distingue a leitura do mapa nominal dos excessos em outro apoio."""
    if not estudo:
        return ""
    linhas = [c for c in estudo["linhas"] if c["fator"] is not None]
    nominal = next(c for c in linhas if c["fator"] == 1)
    alertas = []
    for chave, nome in (("VM", "chapa"), ("Umetal", "metal-base"), ("Uel", "haste"),
                        ("Uarruela", "arruela"), ("Utransf", "transferência")):
        if chave not in nominal:
            continue
        pior = max(linhas, key=lambda c: c[chave])
        if nominal[chave] <= 1 < pior[chave]:
            alertas.append(f"{nome} {indice_solda(pior[chave])} em {_med(pior['fator'])} k₀")
    return "Acima de 1 fora do apoio nominal • " + " e ".join(alertas) + "." if alertas else ""


def resumo_ancoragem_apoios(estudo):
    if not estudo:
        return ""
    linha = max((c for c in estudo["linhas"] if c["fator"] is not None),key=lambda c:c["Uanc"])
    return (f"Ancoragem sem crédito de armadura • máximo {indice_solda(linha['Uanc'])} em {_med(linha['fator'])} k₀."
            + (" Rever a ancoragem." if linha["Uanc"] > 1 else ""))


def _tabela(cab, linhas):
    return "\n".join("| " + " | ".join(linha) + " |" for linha in (cab, ["---"] * len(cab), *linhas))


def resumo_apoio(obj):
    k = obj["resumo"].get("k_N_mm3")
    if k is None:
        return ("Apoio rígido unilateral de referência. Recalcular com apoio deformável no aplicativo "
                "para avaliar a sensibilidade à rigidez do concreto e do graute.")
    if not obj.get("estudo_apoio"):
        return f"Apoio deformável com k = {_med(k, '.3f')} N/mm³. Falta a comparação entre rigidezes."
    return (f"Resultados e mapas para a rigidez nominal k₀ = {_med(k, '.3f')} N/mm³. "
            "Conferir a sensibilidade nas tabelas de apoio.")


def tabelas_apoio(estudo):
    """Esforços e índices de uma mesma solução em cada linha. Sem colunas inativas."""
    linhas = sorted(estudo["linhas"], key=lambda x: x["k"] if x["k"] is not None else float("inf"))
    def valor(linha, chave):
        if chave == "fator":
            return "Rígido" if linha[chave] is None else _med(linha[chave]) + " k₀"
        v = linha.get(chave)
        if v is None:
            return "—"
        if chave.startswith("U") or chave == "VM":
            return indice_solda(v)
        return _med(v, ".3f")
    for colunas in (
        [("fator", "Apoio"), ("k", "k (N/mm³)"), ("C", "C (kN)"), ("Tmax", "Tmáx (kN)"),
         ("media", "Média (MPa)"), ("pico", "Pico (MPa)")],
        [("fator", "Apoio"), ("Uq", "Uq"), ("Uloc", "Uloc"), ("UPT", "UPT"),
         ("VM", "Chapa"), ("Umetal", "Metal-base"), ("Uel", "Haste"), ("Uanc", "Ancoragem")],
        [("fator", "Apoio"), ("Uarruela", "Arruela"), ("Utransf", "Transferência")],
    ):
        if not any(k in linhas[0] for k, _ in colunas[1:]):
            continue
        ativas = [(k, titulo) for k, titulo in colunas if k == "fator" or any(r.get(k) is not None for r in linhas)]
        yield [t for k, t in ativas], [[valor(r, k) for k, t in ativas] for r in linhas]


def leitura_apoio(obj):
    a = obj["apoio"]
    return [
        "O concreto e o graute reagem apenas à compressão. C é a reação do apoio e Tmáx é a maior "
        "tração em uma haste. No cenário nominal, o recalque máximo é de "
        f"{_med(a['recalque_mm'], '.4f')} mm e o pico de pressão é de {_med(a['pico_MPa'], '.3f')} MPa.",
        "A média e o pico de pressão são indicadores de contato. Conferir as regiões comprimidas. "
        "O apoio rígido serve apenas para comparação. As quatro rigidezes são hipóteses do estudo. "
        "Justificar a rigidez adotada para a obra.",
    ]


def calculo_rigidez(plano):
    """Fórmulas e substituições comuns ao Word e ao Markdown. Grandezas em N, mm e MPa."""
    p = plano
    eci = "5.600 √fck" if p["fck"] <= 50 else "21.500 ∛(fck / 10 + 1,25)"
    return [
        f"Eci = {eci}    Ec = mín(1, 0,8 + 0,2 fck / 80) × Eci = {_med(p['Ec_MPa'], '.1f')} MPa",
        f"fjd = 0,6 × 2 × fck / 1,5 = {_med(.8*p['fck'])} MPa    c = t √[250 / (3 fjd)] = {_med(p['c_mm'], '.3f')} mm",
        f"Aest = 4 B c + 2 (L − c) c = {_med(p['A_est'], '.1f')} mm²",
        f"Alíq = B L − π d² = {_med(p['A_liq'], '.1f')} mm²    Ak = mín(Aest, Alíq) = {_med(p['A_k'], '.1f')} mm²",
        "k₀ = Ec / (1,85 √Ak) × [1 + 1 / (h / (0,5 B) + 0,3)]",
        f"k₀ = {_med(p['Ec_MPa'], '.1f')} / (1,85 √{_med(p['A_k'], '.1f')}) × "
        f"[1 + 1 / ({_med(p['h'])} / (0,5 × {_med(p['b'])}) + 0,3)] = {_med(p['k0'], '.3f')} N/mm³",
        "Pᵢ = k Aᵢ máx(−uz,ᵢ, 0)    pᵢ = Pᵢ / Aᵢ",
    ]


def hipoteses_rigidez(p):
    return [
        "Estimativa de Winkler para o apoio equivalente. Para o concreto, coeficiente do agregado igual a 1 "
        f"e coeficiente de Poisson de 0,20. fck = {_med(p['fck'])} MPa e altura h = {_med(p['h'])} mm. "
        f"Chapa B × L × t = {_med(p['b'])} × {_med(p['l'])} × {_med(p['t'])} mm com quatro furos de d = {_med(p['furo'])} mm.",
        ("A área estimada excedeu a superfície líquida. Aplicou-se o teto geométrico do estudo. " if p["limitada"]
         else "A área estimada está dentro da superfície líquida. ") +
        "Ak serve somente ao cálculo de k₀. O fator 2 em fjd não aumenta a resistência de apoio. "
        "Aᵢ é a área tributária de cada nó e uz,ᵢ é positivo na abertura. A pressão média usa a soma "
        "das áreas com reação superior a 0,0001 N.",
        "Referência para a rigidez • Winkler subsoil model for foundation pad (2023), pp. 3 e 6. "
        "O teto de área e os fatores 0,5, 1, 2 e 4 são escolhas de sensibilidade do estudo.",
    ]


def texto_transicao(obj, painel):
    tr = painel.get("transicao")
    if not tr or not tr["incertas"]:
        return []
    cargas = ", ".join(f"T{z['haste']} = {_med(1000*z['T_kN'], '.6f')} N"
                       for z in obj["hastes"] if z["haste"] in tr["incertas"])
    return [
        f"{cargas}. Faixa numérica de ±{_med(tr['tol_N'], '.6f')} N. "
        "O grupo de referência considera as trações significativas. A triagem testa a inclusão "
        "e a exclusão das hastes na faixa, sem alterar as reações do modelo.",
        f"Índice da ancoragem com o grupo de referência e seus subconjuntos, {equacao_indice('U', tr['U_ref'])}. "
        f"Com todas as trações positivas, {equacao_indice('U', tr['U_bruto'])}. "
        f"Faixa de {indice_solda(tr['U_min'])} a {indice_solda(tr['U_max'])}. Adota-se o maior valor. "
        + ("Rever a ancoragem. A seleção muda o atendimento ao limite de 1." if tr["muda"]
           else "A seleção preserva a conclusão quanto ao limite de 1."),
    ]


def cenarios_transicao(painel):
    tr = painel["transicao"]
    ids = lambda lista: ", ".join(map(str, lista)) or "—"
    cab = ["Hastes incluídas", "Cone crítico", "U do cone", "U sem subgrupos", "U da ancoragem"]
    dados = [[ids(x["ativas"]), ids(x["critico"]), indice_solda(x["U_cone"]),
              indice_solda(x["U_sem_subconjuntos_cone"]), indice_solda(x["U"])] for x in tr["cenarios"]]
    return cab, dados


NOTA_TRANSICAO = (
    "A faixa numérica é o maior valor entre 0,001 N e 10⁻⁷ vezes a maior tração em N. "
    "É uma precaução do estudo para o cálculo do cone. ACI 318-19, 17.6.2.3.2, "
    "considera as hastes tracionadas. Na transição, uma haste com força nula entra somente "
    "como limite geométrico de uma tração que tende a zero. Os controles do aço, do arrancamento "
    "individual e do corte conservam as forças originais."
)


def avisos_detalhe(solda):
    """As definições de Uq e UPT já são descritas junto às equações."""
    return [t for t in solda.get("avisos", []) if not t.startswith(("Uq compara ", "UPT usa "))]


def bloco_soldas(obj):
    r = obj["resumo"]
    s = obj.get("soldas", {})
    itens = [s.get("status"), s.get("orientacao"), *avisos_detalhe(s)]
    if r.get("solda", "filetes") != "total":
        itens.extend([
            "### Filetes E70",
            "Para a perna d em mm, a = d / √2 e τRd = 0,60 × 485 / 1,35 MPa. "
            "A resistência linear é qRd = a × τRd / 1000 em kN/mm.",
            f"Pico em {r['cordao']}. qSd = {_med(r['qsd'])} kN/mm. qRd = {_med(r['qrd'])} kN/mm. "
            f"{equacao_indice('Uq', r['Uq'])}. "
            f"Pico na garganta, {equacao_indice('Uloc', r['Utr'])}.",
            _tabela(("Cordão", "Perna (mm)", "Uq", "Uloc"),
                    [[c["cordao"], _med(c["perna"]), indice_solda(c["Uq"]), indice_solda(c["Utracao"])]
                     for c in obj["cordoes"]]),
        ])
    if r.get("solda", "filetes") != "filetes":
        pt = obj["penetracao"]
        itens.extend([
            "### Penetração total",
            "σRd = 250 / 1,10 MPa e τRd = 0,60 σRd. UPT = máx √[(σ/σRd)² + (τ/τRd)²]. "
            "Un e Uv são máximos independentes.",
            f"{equacao_indice('UPT na seção linearizada', pt['Umax'])} em {pt['critico']}. "
            f"{equacao_indice('Pico local da projeção nodal', pt['U_pico_pt'])}.",
            _tabela(("Parte", "Área (mm²)", "Un", "Uv", "UPT", "Pico local"),
                    [[c["nome"], _med(c["area_mm2"]), *[indice_solda(c[k]) for k in ("Un", "Uv", "Umax", "U_pico_pt")]]
                     for c in pt["partes"]]),
            "A seção linearizada conserva as forças e os primeiros momentos de cada parte.",
        ])
    return [p for p in itens if p]


def premissas(obj,anc):
    conferir_fuste(obj, anc)
    r=obj['resumo'];p=anc['painel']
    g = geometria(r.get("perfil"), r["tipo"])
    tipo = "Apoio deformável unilateral" if r.get("k_N_mm3") is not None else "Apoio rígido unilateral"
    textos = [
      f'Análise estática local do perfil {g.nome} A572 Gr. 50, sem enrijecedores, placa A36. Ações de cálculo referidas ao plano médio da placa. X paralelo às mesas, N positivo em compressão. Vetores físicos (Vx, Vy, −N) e (−Mx, −My, 0).',
      'Hipótese alternativa de cálculo conforme 6.1.1.3 e 6.7.1.1 da NBR 8800:2024, com Errata 1 de 2025. A base biaxial com chumbadores ASTM F1554 Gr. 55 está fora da solução padronizada da Tabela 18.',
      transferencia_soldas(r),
      geometria_soldas(r),
      f"Arruelas soltas. Quatro hastes em contato radial imediato, mesmo com furo real de {_med(r['furo'])} mm. Sem atrito ou força de protensão. A divisão do corte é condicional. A montagem e a garantia de mobilização simultânea não foram verificadas. As expressões de 6.7.2.5 para arruela soldada não são utilizadas.",
      f"Graute de {_med(r['graute'])} mm sob toda a chapa. {tipo}, sem mola adicional para porca de nivelamento. Pressão média na área ativa apenas indicativa. Sem benefício de confinamento. A flexão da haste considera o braço {_med(r['braco'], '.2f')} mm e a rigidez axial usa {_med(r['Le'], '.1f')} mm. Não há apoio lateral do graute.",
      f"Porca inferior sextavada pesada concretada, área líquida de {_med(r['area_apoio'], '.1f')} mm². Sem torque de projeto. Profundidade efetiva de {_med(r['hef'])} mm até a face superior de apoio da porca. Conferir diâmetro, área líquida, posição e cobrimento executados.",
      f"Concreto de peso normal fissurado. Fuste retangular alinhado, {_med(p['bx'])} × {_med(p['by'])} mm, altura disponível {_med(p['h'])} mm. Centro da placa deslocado em ({_med(p['ex'])}, {_med(p['ey'])}) mm. fck = {_med(p['fck'])} MPa, f’c = {_med(p['fc_aci'])} MPa e resistência do graute = {_med(anc['graute_MPa'])} MPa. Recomenda-se graute expansivo de pelo menos 2 fck = {_med(2*p['fck'])} MPa.",
      'Aço da ligação e pressão de apoio pela referência brasileira. ACI 318-19 capítulo 17 e DG1, 3ª edição, como verificação complementar de ancoragem. As ações de cálculo são repetidas nos dois controles. Compatibilidade de materiais, combinações e coeficientes sujeita à confirmação de projeto.',
      'No cenário principal não há crédito de armadura. O cone considera superposição, bordas e excentricidade. A envoltória dos subconjuntos é uma triagem adicional. Armadura dedicada desenvolvida nos dois lados pode substituir o cone de tração mediante verificação específica, sem somar capacidades. Detalhar o concreto conforme NBR 6118.',
      'O estudo termina na introdução local de esforços. Não dimensiona o fuste globalmente, a fundação ou o solo. Não demonstra rigidez de engaste, resistência completa das arruelas, fadiga, montagem, sismo ou incêndio. Sem aprovação automática da ligação.'
    ]
    if "r29" in obj:
        from .leitura29 import hipotese
        textos[4] = hipotese(obj)
        if anc["r30"]["condicao"] == "montagem":
            from .leitura30 import TOLERANCIA
            textos[4] += " " + TOLERANCIA
        textos[-1] = ("A análise termina na ancoragem local. Ficam fora a estabilidade do fuste, fundação, "
                      "solo, rigidez global do engaste, montagem, fadiga, sismo e incêndio. A arruela inferior "
                      "de nivelamento não recebe resistência no modelo. Sem aprovação automática.")
    if r.get("perfil"):
        textos[0] += (" Seção I/H com dois eixos de simetria. "
                      f"Altura {_med(g.d, '.10g')} mm, largura das mesas {_med(g.bf, '.10g')} mm, "
                      f"espessuras da alma e mesas de {_med(g.tw, '.10g')} e {_med(g.tf, '.10g')} mm.")
        textos[0] += (f" Trecho de pilar modelado de {_med(g.H, '.10g')} mm. "
                      "Entrada fora da campanha original. Conferir a malha e o detalhamento para esta seção.")
    if r["tipo"] not in ("D32","D38","D44"):
        textos.append("Bitola fora da campanha de referência. Conferir a rosca UNC e as porcas pesadas. "
                      "A profundidade efetiva do modelo vai de 100 a 635 mm e difere de h₁ da Tabela 18. "
                      "Verificar o detalhe efetivo da haste F1554 Gr. 55 independentemente da referência A36.")
    textos.append(resumo_apoio(obj))
    textos.extend(criterios_soldas(r))
    return textos


def texto_apoio(a):
    centro = a["centro_mm"]
    if centro is None:
        return ""
    def fmt(num):
        return format(0.0 if abs(num) < .0005 else num, ".3f").replace(".", ",")
    txt = f"Centro do apoio em X = {fmt(centro[0])} mm e Y = {fmt(centro[1])} mm"
    if a["p_inferior_MPa"] is not None:
        txt += f". Limite inferior geométrico do pico de pressão de {fmt(a['p_inferior_MPa'])} MPa"
    return txt + "."


def memoria(obj,anc,alternativa=None):
    if "soldas" not in obj:
        obj = incorporar(obj)
    r=obj['resumo'];p=anc['painel'];a=anc['apoio']
    f=lambda x:format(x,'.3f').replace('.',',')
    g = geometria(r.get("perfil"), r["tipo"])
    itens=[f'# {g.nome} • Estudo local {versao(obj)}','**Sem liberação automática para projeto.**',
        f"Chapa {_med(g.B)} × {_med(g.L)} × {_med(r['t'])} mm. Chumbadores Ø{_med(r['diametro'])} mm. Malha {r['malha']}.",
        ' | '.join(k+' = '+f(r[k])+(' kN·m' if k.startswith('M') else ' kN') for k in ['N','Mx','My','Vx','Vy']),
        '## Premissas e limites','\n'.join('- '+s for s in premissas(obj,anc))]
    if "r31" in obj:
        from . import leitura31
        e = obj["r31"]
        itens.extend(["## Escopo, contato e ancoragem", leitura31.resumo(e), *leitura31.textos(e), *e["pendencias"]])
        for titulo, cab, linhas in leitura31.tabelas(e):
            itens.extend(["### "+titulo, _tabela(cab, linhas)])
    estudo = obj.get('estudo_apoio')
    if estudo:
        plano = estudo['plano']
        hip = hipoteses_rigidez(plano)
        itens.extend(['## Sensibilidade à rigidez do apoio', resumo_ancoragem_apoios(estudo),
                      *filter(None, [excessos_fora_do_nominal(estudo)]), *leitura_apoio(obj),
                      *(_tabela(*t) for t in tabelas_apoio(estudo)), *estudo['alertas'],
                      '### Estimativa da rigidez nominal', hip[0], *calculo_rigidez(plano), *hip[1:]])
    if "r29" in obj:
        from .leitura29 import textos, tabelas
        itens.extend(["## Corte, arruelas e metal-base", obj["r29"]["status"], *textos(obj)])
        for titulo, cab, corpo in tabelas(obj):
            itens.extend(["### "+titulo, _tabela(cab, corpo)])
    if "r30" in anc:
        from . import leitura30
        itens.extend(["## Distribuição do corte nas hastes", leitura30.resumo(anc), *leitura30.textos(anc)])
        for titulo,cab,corpo in leitura30.tabelas(anc):
            itens.extend(["### "+titulo, _tabela(cab,corpo)])
    itens.extend(['## Soldas e aço',
        *bloco_soldas(obj), '### Chapa e hastes',
        f"{equacao_indice('Referência de von Mises linearizada na chapa', r['VM'])}. "
        f"{equacao_indice('Índice elástico da haste na raiz da rosca', r['Uel'])}.",
        "Componentes do metal-base junto às soldas. Os máximos locais são independentes.",
        _tabela(("Metal-base", "Normal local", "Corte local"),
                [[rotulo, indice_solda(r[k+'Usigma_local_ref']), indice_solda(r[k+'Utau_local_ref'])]
                 for rotulo, k in (("Alma e mesas do W", "W_"), ("Faixas da chapa", "faixa_"))]),
        _tabela(("Haste", "T (kN)", "Vx (kN)", "Vy (kN)", "Uel"),
                [[str(h["haste"]), f(h["T_kN"]), f(h["Vx_kN"]), f(h["Vy_kN"]), indice_solda(h["Uel"])]
                 for h in obj["hastes"]]),
        '## Ancoragem local',
        f"Tração total de {f(anc['Ttotal_kN'])} kN. Pressão média de {f(a['media_MPa'])} MPa. Referência de {f(a['limite_MPa'])} MPa."])
    itens.extend(filter(None, [a["mensagem"], texto_apoio(a)]))
    g=p['grupo']
    if g:itens.append(f"Grupo principal {g['hastes']}. Altura do cone de cálculo = {f(g['hef_calc_mm'])} mm. Área projetada = {f(g['ANc_mm2'])} mm². Resistência de cálculo do cone = {f(g['phi_Ncb_kN'])} kN. {equacao_indice('Índice do grupo', g['U'])}.")
    rotulos={'cone':'Cone com triagem de subconjuntos','arrancamento':'Arrancamento sob a porca','lateral':'Ruptura lateral','borda_normal':'Corte normal à face','borda_paralela':'Corte paralelo à face','pryout':'Ruptura por alavanca no corte','aco_N':'Aço em tração pelo ACI','aco_V':'Aço em corte pelo ACI'}
    if g and p['critico']['hastes']!=g['hastes']:
        cr=p['critico']
        itens.append(f"Na triagem adicional conservadora, o conjunto {cr['hastes']} governa com {f(cr['T_kN'])} kN para {f(cr['phi_Ncb_kN'])} kN resistentes. O índice do grupo principal permanece indicado separadamente.")
    transicao = texto_transicao(obj, p)
    if transicao:
        itens.extend(['### Hastes com tração próxima de zero', *transicao, NOTA_TRANSICAO,
                      _tabela(*cenarios_transicao(p)), '### Modos de ruptura da ancoragem'])
    itens.extend(['\n'.join('- '+equacao_indice(rotulos[k], v) for k,v in p['modos'].items()),
                f"Envoltória com subgrupos. {equacao_indice('UN', p['UN'])}, {equacao_indice('UV', p['UV'])}, "
                f"{equacao_indice('índice de interação', p['U'])}.",
                f"Aço dedicado à tração total para referência, com fy 420 MPa e φ 0,75. Área teórica = {f(p['As'])} mm², sem crédito na resistência acima."])
    if p["U"]>1 and p["U_sem_subconjuntos_cone"]<=1:
        itens.append("Somente a inclusão dos subconjuntos do cone eleva a envoltória acima de 1. Sem essa triagem, "+equacao_indice("U", p["U_sem_subconjuntos_cone"])+".")
    if alternativa is not None:
        itens.extend(['## Alternativa condicionada',alternativa['nota'],f"fy = {f(alternativa['fy_MPa'])} MPa. {equacao_indice('U', alternativa['U'])}.",
          '\n'.join(f"- Haste {x['haste']} com {f(x['As_ef_mm2'])} mm² efetivos. Necessidade de {f(x['As_req_mm2'])} mm²." for x in alternativa['por_haste'])])
        itens.append(resumo_armadura(alternativa))
        if alternativa.get("cenarios"):
            itens.append(_tabela(*tabela_armadura(alternativa)))
    if p['pendencias']:itens+=['## Pontos de atenção','\n'.join('- '+s for s in p['pendencias'])]
    return '\n\n'.join(itens)+'\n'

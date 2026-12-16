"""Texto do memorial usado nos arquivos exportados pela interface."""


def redistribuicao_ativa(obj):
    """A comparação não se aplica à variação histórica com contato direto."""
    return None if obj["resumo"]["ct"] else obj.get("redistribuicao")


def versao(obj):
    return "R20" if redistribuicao_ativa(obj) else "R11"


CRITERIO_SOLDAS = (
    "A R17 usa as ações do MEF elástico da R11 e mantém as reações calculadas. "
    "A redistribuição ocorre dentro de cada cordão contínuo, sem troca de esforços "
    "entre cordões. Preserva as três forças e os três momentos de cada cordão e busca "
    "o menor pico de tensão vetorial na garganta. Uq compara a resultante por comprimento com a resistência da Tabela 9, nota d. O pico local na garganta é um diagnóstico. A resistência dos filetes segue a "
    "ABNT NBR 8800:2024. A redistribuição é uma hipótese de cálculo."
)

CONDICAO_SOLDAS = (
    "O equilíbrio estático não comprova a capacidade de deformação. Para contar com "
    "a redistribuição, verificar a ductilidade, a compatibilidade de deslocamentos, "
    "o metal-base e a execução das terminações. A análise não adota limite de deformação."
)

LEGENDA_SOLDAS = (
    "qSd é a maior força resultante por comprimento após redistribuição. qSd e qRd estão "
    "em kN/mm. Ulinha = qSd / qRd. Uafim é o pico relativo de uma distribuição linear "
    "que equilibra os mesmos esforços. Uinf é o limite inferior por trabalho virtual. "
    "Usup é o maior índice nas subáreas do campo equilibrado e orienta a triagem. "
    "Cada coluna pode atingir o máximo em um cordão diferente."
)


def indice_solda(x):
    """Evita representar uma ultrapassagem da unidade como exatamente 1,000."""
    if x != 1 and round(x, 3) == 1:
        return (">" if x > 1 else "<") + " 1,000"
    return format(x, ".3f").replace(".", ",")


def quadro_soldas(red):
    titulo = ("Cordão", "qSd", "qRd", "Ulinha", "Uafim", "Uinf", "Usup")
    linhas = [
        [c["cordao"], *[format(c[k], ".3f").replace(".", ",") for k in ("qSd", "qRd")],
         *[indice_solda(c[k]) for k in ("Ulinha", "Uafim", "Uinf", "Usup")]]
        for c in red["cordoes"]
    ]
    return titulo, linhas


def bloco_soldas(red):
    cab, linhas = quadro_soldas(red)
    return [
        "### Redistribuição estática das soldas",
        "Para E70 e perna d em mm, a = d / √2 e τRd = 0,60 × 485 / 1,35 MPa. "
        "A resistência linear é qRd = a × τRd / 1000 em kN/mm.",
        "\n".join("| " + " | ".join(linha) + " |" for linha in (cab, ["---"] * len(cab), *linhas)),
        LEGENDA_SOLDAS,
        f"Máximos independentes de Uinf = {indice_solda(red['Uinf'])}, "
        f"Usup = {indice_solda(red['Usup'])} no cordão {red['cordao']} "
        f"e Ulinha = {indice_solda(red['Ulinha'])}.",
        red["mensagem"],
        "### Chapa e hastes",
    ]


def premissas(obj,anc):
    r=obj['resumo'];p=anc['painel']
    textos = [
      'Análise estática local do W 250 × 44,8 A572 Gr. 50, sem enrijecedores, placa A36 e eletrodo E70. Ações de cálculo referidas ao plano médio da placa. X paralelo às mesas, N positivo em compressão. Vetores físicos (Vx, Vy, −N) e (−Mx, −My, 0).',
      'Hipótese alternativa de cálculo conforme 6.1.1.3 e 6.7.1.1 da NBR 8800:2024, com Errata 1 de 2025. A base biaxial com chumbadores ASTM F1554 Gr. 55 está fora da solução padronizada da Tabela 18.',
      ('Contato direto de faces preparadas entre o perfil e a chapa admitido só como teste de sensibilidade.' if r['ct'] else 'Toda a carga passa pelas soldas, sem crédito de contato direto entre perfil e placa. O vínculo permite pequena sobreposição numérica das faces.'),
      f"Filetes de {r['d']:g} mm nas mesas e 6 mm na alma. Raio nominal de 10 mm, afastamento de 1 mm junto à tangência, recuo de {r['recuo']:g} mm nas pontas, sem retornos. O MEF inicial usa junta elástica de rigidez {r['escala']:g} × G/a, sem truncar picos ou usar médias longitudinais. A Tabela 9, nota d, orienta a comparação por comprimento. Conferir sensibilidade local, metal-base e execução.",
      f"Arruelas soltas. Quatro hastes em contato radial imediato, mesmo com furo real de {r['furo']:g} mm. Sem atrito ou força de protensão. A divisão do corte é condicional. A montagem e a garantia de mobilização simultânea não foram verificadas. As expressões de 6.7.2.5 para arruela soldada não são utilizadas.",
      f"Graute de {r['graute']:g} mm sob toda a chapa. Apoio rígido unilateral, sem mola adicional para porca de nivelamento. Pressão média na área ativa apenas indicativa. Sem benefício de confinamento. A flexão da haste considera o braço {r['braco']:.2f} mm e a rigidez axial usa {r['Le']:.1f} mm. Não há apoio lateral do graute.",
      f"Porca inferior sextavada pesada concretada, área líquida de {r['area_apoio']:.1f} mm². Sem torque de projeto. Profundidade efetiva de {r['hef']:g} mm até a face superior de apoio da porca. Conferir diâmetro, área líquida, posição e cobrimento executados.",
      f"Concreto de peso normal fissurado. Fuste retangular alinhado, {p['bx']:g} × {p['by']:g} mm, altura disponível {p['h']:g} mm. Centro da placa deslocado em ({p['ex']:g}, {p['ey']:g}) mm. fck = {p['fck']:g} MPa, f’c = {p['fc_aci']:g} MPa e resistência do graute = {anc['graute_MPa']:g} MPa.",
      'Aço da ligação e pressão de apoio pela referência brasileira. ACI 318-19 capítulo 17 e DG1, 3ª edição, como verificação complementar de ancoragem. As ações de cálculo são repetidas nos dois controles. Compatibilidade de materiais, combinações e coeficientes sujeita à confirmação de projeto.',
      'No cenário principal não há crédito de armadura. O cone considera superposição, bordas e excentricidade. A envoltória dos subconjuntos é uma triagem adicional. Armadura dedicada desenvolvida nos dois lados pode substituir o cone de tração mediante verificação específica, sem somar capacidades. Detalhar o concreto conforme NBR 6118.',
      'O estudo termina na introdução local de esforços. Não dimensiona o fuste globalmente, a fundação ou o solo. Não demonstra rigidez de engaste, resistência completa das arruelas, fadiga, montagem, sismo ou incêndio. Sem aprovação automática da ligação.'
    ]
    if redistribuicao_ativa(obj):
        textos.extend([CRITERIO_SOLDAS, CONDICAO_SOLDAS])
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
    r=obj['resumo'];p=anc['painel'];a=anc['apoio']
    f=lambda x:format(x,'.3f').replace('.',',')
    X,Y=(410,550) if r['tipo']=='D44' else (340,470)
    red=redistribuicao_ativa(obj)
    itens=[f'# W 250 × 44,8 • Estudo local {versao(obj)}','**Sem liberação automática para projeto.**',
        f"Chapa {X} × {Y} × {r['t']:g} mm. Chumbadores Ø{r['diametro']:g} mm. Malha {r['malha']}.",
        ' | '.join(k+' = '+f(r[k])+(' kN·m' if k.startswith('M') else ' kN') for k in ['N','Mx','My','Vx','Vy']),
        '## Premissas e limites','\n'.join('- '+s for s in premissas(obj,anc)), '## Soldas e aço',
        f"Pico elástico por comprimento no cordão {r['cordao']}. Uq = {f(r['qsd'])} / {f(r['qrd'])} = {indice_solda(r['Uq'])}. Forças em kN/mm. Pico elástico local na garganta, Uloc = {indice_solda(r['Utr'])}.",
        *(bloco_soldas(red) if red else []),
        f"Referência de von Mises linearizada na chapa = {f(r['VM'])}. Índice elástico da haste na raiz da rosca = {f(r['Uel'])}.",
        '| Haste | T (kN) | Vx (kN) | Vy (kN) | Uel |\n|---|---:|---:|---:|---:|\n'+'\n'.join('| '+str(h['haste'])+' | '+' | '.join(f(h[k]) for k in ('T_kN','Vx_kN','Vy_kN','Uel'))+' |' for h in obj['hastes']),
        '## Ancoragem local',
        f"Tração total de {f(anc['Ttotal_kN'])} kN. Pressão média de {f(a['media_MPa'])} MPa. Referência de {f(a['limite_MPa'])} MPa."]
    if red:
        itens.extend([a['mensagem'], texto_apoio(a)])
    g=p['grupo']
    if g:itens.append(f"Grupo principal {g['hastes']}. Altura do cone de cálculo = {f(g['hef_calc_mm'])} mm. Área projetada = {f(g['ANc_mm2'])} mm². Resistência de cálculo do cone = {f(g['phi_Ncb_kN'])} kN. Índice do grupo = {f(g['U'])}.")
    rotulos={'cone':'Cone com triagem de subconjuntos','arrancamento':'Arrancamento sob a porca','lateral':'Ruptura lateral','borda_normal':'Corte normal à face','borda_paralela':'Corte paralelo à face','pryout':'Ruptura por alavanca no corte','aco_N':'Aço em tração pelo ACI','aco_V':'Aço em corte pelo ACI'}
    if g and p['critico']['hastes']!=g['hastes']:
        cr=p['critico']
        itens.append(f"Na triagem adicional conservadora, o subconjunto {cr['hastes']} governa com {f(cr['T_kN'])} kN para {f(cr['phi_Ncb_kN'])} kN resistentes. O índice do grupo integral permanece indicado separadamente.")
    itens.extend(['\n'.join('- '+rotulos[k]+' = '+f(v) for k,v in p['modos'].items()),f"Envoltória com subgrupos. UN = {f(p['UN'])}, UV = {f(p['UV'])}, índice de interação = {f(p['U'])}.",
                f"Aço dedicado à tração total para referência, com fy 420 MPa e φ 0,75. Área teórica = {f(p['As'])} mm², sem crédito na resistência acima."])
    if p["U"]>1 and p["U_sem_subconjuntos_cone"]<=1:
        itens.append("Somente a inclusão dos subconjuntos do cone eleva a envoltória acima de 1. Sem essa triagem, U = "+indice_solda(p["U_sem_subconjuntos_cone"])+".")
    if alternativa is not None:
        itens.extend(['## Alternativa condicionada',alternativa['nota'],f"fy = {f(alternativa['fy_MPa'])} MPa. U = {f(alternativa['U'])}.",
          '\n'.join(f"- Haste {x['haste']} com {f(x['As_ef_mm2'])} mm² efetivos. Necessidade de {f(x['As_req_mm2'])} mm²." for x in alternativa['por_haste'])])
    if p['pendencias']:itens+=['## Pontos de atenção','\n'.join('- '+s for s in p['pendencias'])]
    return '\n\n'.join(itens)+'\n'

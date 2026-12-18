"""Formulário e atualização automática da ligação de topo soldada."""

from dataclasses import replace
from functools import partial
import math
import streamlit as st

from .calculo import calcular
from .desenho import desenhar
from .geometria import abrir, salvar, fmt, rec, fora_do_dominio, d_borda, zona, descricao_zona
from .memoria import gerar
from .modelo import ACOS, Caso, Entrada, envoltoria, perfis

WORD = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
S = "joelho_rascunho"


def _novo(p, projeto):
    ss = st.session_state
    ss[S] = (p, projeto)
    ss["joelho_versao"] = ss.get("joelho_versao", 0) + 1
    st.rerun()


def _projeto(projeto, K):
    """Reserva a posição do download no topo. Os dados vêm dos campos desta execução."""
    with st.container(border=True):
        a, b = st.columns(2)
        projeto = a.text_input(
            "Identificação do projeto",
            projeto,
            max_chars=120,
            key=K + "projeto",
            placeholder="Obra, eixo ou posição da ligação",
        )
        a.caption("O JSON guarda as entradas e as combinações para reabrir a ligação.")
        blob = b.file_uploader("Arquivo da ligação W/HP", type=["json"], key=K + "upload", max_upload_size=2)
        importar, baixar, restaurar = st.columns([1, 1, 1.4])
        if importar.button(
            "Importar JSON",
            key=K + "importar",
            disabled=blob is None,
            width="stretch",
            help="Escolha um arquivo acima. A importação substitui as entradas desta ligação.",
        ):
            try:
                novo = abrir(blob.getvalue())
            except ValueError as e:
                st.error(str(e))
            else:
                _novo(*novo)
        lugar_json = baixar.empty()
        if restaurar.button("Restaurar exemplo W 200 × 15", key=K + "restaurar", width="stretch"):
            _novo(Entrada(), "")
    return projeto, lugar_json


def _peca(area, titulo, atual, key):
    todos = perfis()
    nome = area.selectbox(
        titulo,
        list(todos),
        index=list(todos).index(atual.nome),
        key=key,
        help="Digite parte da designação para filtrar. A lista contém apenas laminados W e HP.",
    )
    a = todos[nome]
    area.caption(
        f"d × bf = {fmt(a.d)} × {fmt(a.bf)} mm  ·  alma {fmt(a.tw)}  ·  mesas {fmt(a.tf)}  ·  raio ≈ {fmt(a.r)} mm"
    )
    return a


def _mm(area, titulo, x, key, lim=60.0, ajuda=None):
    return area.number_input(
        titulo,
        min_value=0.1,
        max_value=float(lim),
        value=float(x),
        format="%.2f",
        step=0.5,
        key=key,
        help=ajuda,
    )


def _minimos(area, d, t):
    area.caption(f"Mín. {fmt(d)} mm  ·  se houver borda livre, ref. {fmt(d_borda(t))} mm na peça mais fina.")


def _faixas(g):
    """Particiona as posições pela geometria real. Em alguns HP, 10 tf supera d/2."""
    limites = sorted({g.d, g.d / 2, 10 * g.tf})
    opcoes = {}
    for a, b in zip([0, *limites], [*limites, None]):
        codigo = zona(g, (a + b) / 2 if b is not None else a + 1)
        if b is None:
            opcoes[codigo] = f"Interna · e {'≥' if zona(g, a) == codigo else '>'} {fmt(a)} mm"
            continue
        inf = "" if not a else f"{fmt(a)} {'≤' if zona(g, a) == codigo else '<'} "
        opcoes[codigo] = f"{inf}e {'≤' if zona(g, b) == codigo else '<'} {fmt(b)} mm"
        # Se d = 10 tf, a própria fronteira pode ter uma condição isolada.
        opcoes.setdefault(zona(g, b), f"e = {fmt(b)} mm")
    return dict(reversed(opcoes.items()))


def _posicao(p, K, trocou_viga):
    opcoes = _faixas(p.viga)
    if p.zona_e not in opcoes or p.zona_d not in opcoes:
        st.warning(
            "A faixa anterior não existe neste perfil. Adotou-se a faixa mais próxima da extremidade "
            "para a linha afetada. Confira a posição das duas forças."
        )
    with st.expander(
        "Avançado · posição das forças em relação às extremidades", expanded=bool(p.zona_e or p.zona_d)
    ):
        st.caption(
            "Para a viga contínua, mantenha as duas linhas na faixa interna. Se houver uma extremidade "
            "próxima, escolha a faixa de e para cada força. Meça e ao longo da viga, do eixo da mesa "
            "do pilar à extremidade mais próxima. Pressupõe-se espaço para executar toda a solda."
        )
        valores = {}
        for col, lado, chave in zip(st.columns(2), ("esquerda", "direita"), ("zona_e", "zona_d")):
            atual = getattr(p, chave)
            if trocou_viga:
                st.session_state.pop(K + chave, None)
            valores[chave] = col.selectbox(
                "Linha da mesa " + lado,
                list(opcoes),
                index=list(opcoes).index(atual) if atual in opcoes else len(opcoes) - 1,
                format_func=opcoes.__getitem__,
                key=K + chave,
            )
            if valores[chave]:
                col.caption(descricao_zona(valores[chave]))
    return replace(p, **valores)


def _lateral(p, K):
    st.markdown("**Flambagem lateral da alma da viga**")
    travado = st.checkbox(
        "Há contenção do deslocamento lateral relativo das mesas no nó",
        value=p.travado,
        key=K + "travado",
        help="Confirme apenas se o travamento atende a 5.7.5.1. As chapas, por si sós, não comprovam a contenção.",
    )
    if travado:
        st.caption("A contenção declarada deve ser garantida pelo projeto e pelo detalhamento.")
        return replace(p, travado=True)
    a, b = st.columns(2)
    lb = a.number_input(
        "Comprimento destravado Lb (mm)",
        min_value=0.0,
        max_value=1_000_000.0,
        value=float(p.lb),
        step=100.0,
        key=K + "lb",
        help="Compare os trechos sem contenção lateral de cada mesa que contêm o nó e use o maior. "
        "Zero mantém a verificação pendente quando há compressão local.",
    )
    rotacoes = {"incerta": "Não confirmada", "livre": "Livre", "impedida": "Impedida"}
    rotacao = b.selectbox(
        "Rotação da mesa carregada",
        list(rotacoes),
        index=list(rotacoes).index(p.rotacao),
        format_func=rotacoes.__getitem__,
        key=K + "rotacao",
        help="Considere a rotação local da mesa que recebe a força. A rigidez do nó no plano do pórtico "
        "não comprova essa restrição. Se houver dúvida, mantenha a opção não confirmada para avaliar os dois casos.",
    )
    abaixo_mr = st.checkbox(
        "Confirmei que o maior |M| da viga no trecho é inferior a Mr em todas as combinações",
        value=p.abaixo_mr,
        key=K + "abaixo_mr",
        help="Use os momentos da viga no modelo de barras. O momento do pilar informado abaixo é outra ação.",
    )
    st.caption(
        "Cr = 32 E com |M| < Mr confirmado. Sem essa confirmação, adota-se Cr = 16 E. "
        "Deixe Lb em zero se ainda não tiver esse dado."
    )
    return replace(p, travado=False, lb=lb, rotacao=rotacao, abaixo_mr=abaixo_mr)


def _geometria(p, K):
    st.subheader("1  ·  Perfis e montagem")
    anterior = p.viga
    a, g = st.columns(2)
    p = replace(p, pilar=_peca(a, "Pilar", p.pilar, K + "pilar"), viga=_peca(g, "Viga", p.viga, K + "viga"))
    a, g = st.columns(2)
    i = a.number_input(
        "Inclinação da viga (%)",
        value=float(p.i),
        min_value=-100.0,
        max_value=100.0,
        step=1.0,
        key=K + "i",
        help="Use 10 para 10%. Um valor positivo eleva o lado direito. Para viga horizontal, digite zero.",
    )
    en = g.checkbox(
        "Usar enrijecedores nos dois lados da alma",
        p.enrijecer,
        key=K + "enrijecer",
        help="Dois pares de chapas de altura total, normais à viga e alinhados às faces externas das duas mesas do pilar.",
    )
    p = replace(p, i=i, enrijecer=en)
    g.caption("Dois pares de chapas de altura total." if en else "Forças aplicadas diretamente à viga.")
    R = rec(p)
    a.caption(f"Ângulo de {fmt(math.degrees(p.alfa))}°  ·  estudo até ±10°.")
    p = _posicao(p, K, anterior != p.viga)
    with st.expander("Materiais", expanded=False):
        st.caption("Aços em MPa. Confirme a especificação de fornecimento dos laminados e das chapas.")
        cols = st.columns(3 if en else 2)
        for col, titulo, key in zip(
            cols, ["Aço do pilar", "Aço da viga", "Aço das chapas"], ["aco_pilar", "aco_viga", "aco_chapa"]
        ):
            nome = col.selectbox(titulo, list(ACOS), index=list(ACOS).index(getattr(p, key)), key=K + key)
            col.caption(f"fy = {fmt(ACOS[nome][0])}  ·  fu = {fmt(ACOS[nome][1])}")
            p = replace(p, **{key: nome})
        st.caption(
            "Consumível E70  ·  fw = 485 MPa. Conferir a especificação de soldagem da junta inclinada."
        )
    p = _lateral(p, K)
    st.subheader("2  ·  Soldas e chapas" if en else "2  ·  Soldas do pilar")
    st.caption(
        "Pernas dos filetes em mm. A Tabela 11 define os mínimos. O limite de borda de 6.2.6.2.2 depende do detalhe de execução."
    )
    cols = st.columns(3 if en else 2)
    dm = _mm(cols[0], "Mesas do pilar (mm)", p.dm, K + "dm")
    da = _mm(cols[1], "Alma do pilar (mm)", p.da, K + "da")
    _minimos(cols[0], R["dm"], min(p.pilar.tf, p.viga.tf))
    _minimos(cols[1], R["da"], min(p.pilar.tw, p.viga.tf))
    p = replace(p, dm=dm, da=da)
    if en:
        de = _mm(
            cols[2],
            "Enrijecedores (mm)",
            p.de,
            K + "de",
            ajuda="Filetes dos dois lados de cada chapa, nas duas mesas e na alma.",
        )
        a, b, c = st.columns(3)
        t = _mm(a, "Espessura t (mm)", p.t, K + "t", 100)
        largura = _mm(
            b, "Largura b (mm)", p.b, K + "b", 500, "De cada face da alma até a borda livre da chapa."
        )
        ch = _mm(
            c,
            "Recorte c (mm)",
            p.c,
            K + "c",
            500,
            "Dois chanfros a 45° por chapa, junto aos raios de laminação. O recorte reduz a seção ligada.",
        )
        p = replace(p, b=largura, c=ch, t=t, de=de)
        R = rec(p)
        _minimos(cols[2], R["de"], min(p.viga.tw, p.viga.tf, p.t))
        a.caption(f"Mín. {fmt(R['tmin'])} mm (5.7.9.5).")
        b.caption(f"De {fmt(R['bmin'])} a {fmt(R['bmax'])} mm entre o mínimo e a borda da mesa.")
        c.caption(f"Raio {fmt(R['cmin'])} mm  ·  c < {fmt(R['cmax'])} mm.")
    st.caption(
        f"Sugestão inicial de oficina  ·  mesas {fmt(R['dm_rec'])} e alma {fmt(R['da_rec'])} mm"
        + (
            f"  ·  quatro chapas {fmt(R['t'])} × {fmt(R['b'])} × {fmt(p.viga.d - 2 * p.viga.tf)} mm, recorte {fmt(R['c'])} mm e filetes {fmt(R['de_rec'])} mm."
            if en
            else "."
        )
    )
    sug = st.button(
        "Aplicar medidas sugeridas",
        key=K + "sugerir",
        help="Ajusta apenas filetes e chapas ativas. Preserva perfis, inclinação, restrições e ações. Confira o resultado após aplicar.",
    )
    return p, sug


def _acoes(p, K):
    st.subheader("3  ·  Combinações de cálculo")
    st.markdown(
        "Esforços do **pilar sobre a viga**, no encontro do eixo do pilar com a face inferior. "
        "**N** positivo comprime ↑  ·  **V** positivo →  ·  **M** positivo anti-horário ↺."
    )
    st.markdown(
        "Na **viga**, use o maior módulo axial **Nv** junto ao nó e o corte **Vv** do trecho direito "
        "sobre o nó. Se faltar um deles, deixe o campo vazio. O painel ficará pendente."
    )
    st.caption(
        "Valores simultâneos de cálculo, já majorados. Confira os sinais dos eixos do modelo de barras. "
        "O exemplo é ilustrativo. Os resultados mudam ao confirmar cada campo."
    )
    ajudas = {
        "n": "Axial do pilar. Compressão positiva e tração negativa.",
        "v": "Cortante do pilar sobre a viga. Positivo para a direita.",
        "m": "Momento na face inferior da viga, positivo no sentido anti-horário.",
        "nv": "Maior |N| da viga nos dois lados do painel, já incluindo a transferência tangencial T. "
        "Zero adota |T|. Deixe vazio se desconhecido.",
        "vv": "Força do trecho direito da viga sobre o nó. Positiva na normal local ascendente. "
        "No painel, V = Vv + Fd, com Fd na linha direita do pilar. Use zero somente se o corte for nulo.",
    }
    casos = []
    excluir = None
    for j, k in enumerate(p.casos):
        ch = K + str(j)
        cols = st.columns([1.45, 1, 1, 1, 1, 1, 0.5], vertical_alignment="bottom")
        nome = cols[0].text_input("Combinação", value=k.nome, key=ch + "nome", max_chars=65)
        args = {}
        for col, x, titulo in zip(
            cols[1:-1], ("n", "v", "m", "nv", "vv"), ("N (kN)", "V (kN)", "M (kN·m)", "Nv (kN)", "Vv (kN)")
        ):
            opcional = x in ("nv", "vv")
            valor = getattr(k, x)
            # Um valor padrão numérico repõe o número ao apagar o campo.
            # Inicializa o estado uma única vez e aceita a ausência dos esforços da viga.
            if opcional and valor is not None and ch + x not in st.session_state:
                st.session_state[ch + x] = float(valor)
            args[x] = col.number_input(
                titulo,
                value=None if opcional else float(valor),
                min_value=0.0 if x == "nv" else None,
                step=1.0,
                format="%.3f",
                key=ch + x,
                help=ajudas[x],
                placeholder="Pendente" if opcional else None,
            )
        casos.append(Caso(nome.strip(), **args))
        if cols[-1].button(
            "×", key=ch + "del", help=f"Excluir combinação {j + 1}", disabled=len(p.casos) == 1
        ):
            excluir = j
    adicionar = st.button("Adicionar combinação", key=K + "add")
    if excluir is not None:
        casos.pop(excluir)
    if adicionar:
        n = len(casos) + 1
        while f"elu {n}" in (x.nome.casefold() for x in casos):
            n += 1
        casos.append(Caso(f"ELU {n}", 0.0, 0.0, 0.0, nv=None, vv=None))
    return replace(p, casos=tuple(casos)), adicionar or excluir is not None


def _percentual(u):
    if u > 1 and round(100 * u, 2) == 100:
        return "> 100%"
    return f"{100 * u:.2f}%".replace(".", ",")


def _tabela(picos, fora):
    linhas = []
    for nome, j in sorted(picos, key=lambda par: -par[1].u):
        if j.info:
            situacao = "SEM REFORÇO EXCEDE" if j.u > 1 else "Comparação"
        else:
            situacao = "EXCEDE" if j.u > 1 else "Diagnóstico" if fora else "≤ 100%"
        linhas.append(
            {
                "Critério": j.nome,
                "Combinação": nome,
                "Uso (%)": round(j.u * 100, 3),
                "Situação": situacao,
                "Solicitação": fmt(j.sd, 3),
                "Resistência ou limite": fmt(j.rd, 3),
                "Unid.": j.unidade,
            }
        )
    st.dataframe(linhas, hide_index=True, width="stretch", height=min(525, 40 + 35 * len(linhas)))


def _conta(itens, comparacao):
    if not itens:
        return
    label = "Comparação · viga sem reforço" if comparacao else "Critério da ligação escolhida"
    chave = "jw_comparacao_" if comparacao else "jw_criterio_"
    j = itens[
        st.selectbox(
            label,
            list(range(len(itens))),
            format_func=lambda i: itens[i].nome,
            key=chave + str(len(itens)),
        )
    ]
    st.caption(j.ref)
    st.write(j.formula)
    st.write(j.conta)
    st.write(f"U = {fmt(j.sd, 4)} / {fmt(j.rd, 4)} = {_percentual(j.u)}")


def _resumo(p, res, picos):
    st.subheader("4  ·  Envoltória por critério")
    ativos = [(nome, j) for nome, j in picos if not j.info]
    comparacao = [(nome, j) for nome, j in picos if j.info]
    pendencias = {}
    for r in res:
        for texto in r.pendencias:
            pendencias.setdefault(texto, []).append(r.caso.nome)
    st.markdown("**Ligação escolhida · " + ("com" if p.enrijecer else "sem") + " enrijecedores**")
    nome, item = max((par for par in ativos if par[1].unidade != "mm"), key=lambda par: par[1].u)
    controle = max((j for _, j in ativos if j.unidade == "mm"), key=lambda j: j.u)
    a, b, c = st.columns(3)
    a.metric("Maior índice resistente", _percentual(item.u))
    a.caption(f"{item.nome} · {nome}")
    b.metric("Requisitos dimensionais", _percentual(controle.u))
    b.caption(controle.nome)
    c.metric("Combinações", len(p.casos))
    c.caption(
        f"{len(res)} avaliações incluindo o piso de força de 45 kN."
        if len(res) > len(p.casos)
        else "Esforços simultâneos preservados."
    )
    fora = fora_do_dominio(p)
    if fora:
        st.error(
            "Geometria fora do domínio do modelo. Os índices servem apenas para diagnóstico. "
            "Confira as interferências e a inclinação."
        )
    if max(item.u, controle.u) > 1:
        st.error("EXCEDE · Há critérios acima de 100% na ligação escolhida. Revise o detalhe e os esforços.")
    elif not fora and not pendencias:
        st.info(
            "Os critérios calculados ficaram até 100%. O método está em estudo e requer revisão do projetista."
        )
    if pendencias:
        st.warning(
            "Verificação parcial. As pendências abaixo não entram nos máximos dos critérios calculados."
        )
        for texto, casos in pendencias.items():
            st.write(texto)
            if len(casos) < len(res):
                st.caption("Combinações afetadas · " + ", ".join(casos))
    _tabela(ativos, fora)
    st.caption(
        "U = solicitação / resistência ou mínimo / dimensão adotada. Em caso de empate aparece a primeira "
        "combinação. Critérios geométricos são comuns ao lote. O método em estudo não emite aprovação global."
    )
    if comparacao:
        with st.container(border=True):
            st.markdown("**Comparação local · viga sem reforço**")
            caso, pior = max(comparacao, key=lambda par: par[1].u)
            if pior.u > 1:
                st.warning(f"SEM REFORÇO EXCEDE · {pior.nome} · {_percentual(pior.u)} · {caso}")
            st.caption(
                "Esta tabela mostra o que aconteceria nas mesas e na alma da viga sem as chapas. "
                "Os índices ficam fora da envoltória da ligação escolhida. Cada par e seus filetes recebem "
                "a força integral da mesa correspondente. A flambagem lateral da alma é tratada separadamente."
            )
            _tabela(comparacao, fora)
    with st.expander("Conferir esforços, hipóteses e contas por combinação"):
        r = res[
            st.selectbox(
                "Caso para conferência",
                list(range(len(res))),
                format_func=lambda j: res[j].caso.nome,
                key="jw_resultado_" + str(len(res)),
            )
        ]
        for t, x in r.passos:
            st.markdown("**" + t + "**")
            st.write(x)
        _conta([j for j in r.itens if not j.info], False)
        if any(j.info for j in r.itens):
            st.divider()
            st.caption("Cálculo informativo, excluído dos índices da ligação com enrijecedores.")
            _conta([j for j in r.itens if j.info], True)


def render():
    ss = st.session_state
    p, projeto = ss.get(S, (Entrada(), ""))
    K = "jw_" + str(ss.get("joelho_versao", 0)) + "_"
    st.title("Topo de pilar W/HP · viga soldada")
    st.caption(
        "R02  ·  Método analítico em estudo  ·  ELU normal  ·  ABNT NBR 8800:2024 com Errata 1 de 2025"
    )
    projeto, lugar_json = _projeto(projeto, K)
    st.write(
        "Pilar vertical sob viga contínua, com as almas no mesmo plano e espaço para executar as soldas."
    )
    p, sug = _geometria(p, K)
    imagem = desenhar(p)
    st.image(imagem, width="stretch")
    st.download_button(
        "Baixar desenho cotado", imagem, "Topo_W_HP.png", "image/png", key=K + "png", on_click="ignore"
    )
    p, mudar = _acoes(p, K)
    if sug:
        R = rec(p)
        p = replace(p, dm=R["dm_rec"], da=R["da_rec"])
        if p.enrijecer:
            p = replace(p, t=R["t"], b=R["b"], c=R["c"], de=R["de_rec"])
    if mudar or sug:
        _novo(p, projeto)
    ss[S] = (p, projeto)
    try:
        dados = salvar(p, projeto)
    except ValueError as e:
        lugar_json.download_button(
            "Baixar JSON",
            b"",
            "Topo_W_HP.json",
            "application/json",
            key=K + "json",
            width="stretch",
            disabled=True,
            help=str(e),
        )
        st.error(str(e))
        return
    lugar_json.download_button(
        "Baixar JSON",
        dados,
        "Topo_W_HP.json",
        "application/json",
        key=K + "json",
        on_click="ignore",
        width="stretch",
    )
    try:
        resultados = calcular(p)
    except ValueError as e:
        st.error(str(e))
        return
    avisos = list(dict.fromkeys(a for r in resultados for a in r.avisos))
    if avisos:
        with st.expander(f"Conferir o detalhe · {len(avisos)} avisos", expanded=True):
            st.warning("\n".join("- " + a for a in avisos))
    _resumo(p, resultados, envoltoria(resultados))
    st.subheader("5  ·  Memórias de cálculo")
    for area, det in zip(st.columns(2), (False, True)):
        tipo = "detalhada" if det else "resumida"
        area.download_button(
            "Word · " + tipo,
            partial(gerar, p, resultados, imagem, det, projeto),
            "Topo_W_HP_" + tipo + ".docx",
            WORD,
            key=K + tipo,
            on_click="ignore",
            width="stretch",
        )
    st.caption(
        "A resumida contém as duas tabelas e o desenho. A detalhada acrescenta premissas, fórmulas e substituições para cada combinação."
    )
    with st.expander("Escopo e limites"):
        st.write(
            "As soldas transferem integralmente os esforços. Em cada trecho do pilar, o cálculo adota "
            "a maior força por unidade de comprimento entre três modelos. São eles o binário das mesas, "
            "a distribuição elástica no grupo de filetes e a seção ligada projetada no plano do corte."
        )
        if p.enrijecer:
            st.write(
                "Nos filetes de cada par de enrijecedores, o método adota a força média por unidade de "
                "comprimento em cada trecho reto. Essa hipótese está em validação e não resolve os picos "
                "de força nas terminações dos cordões."
            )
        st.write(
            "A carga atua na mesa inferior, sem força oposta simultânea na mesa superior da mesma seção. "
            "O painel utiliza os esforços adjacentes da viga na mesma combinação do pilar."
        )
        st.write(
            "O cálculo trata os efeitos locais da ligação. Confira estabilidade, resistência global e interação "
            "das barras no modelo da estrutura. Verifique à parte o sistema de travamento, a rigidez da ligação, "
            "as ações fora do plano, a torção e a fadiga."
        )
        st.write(
            "Confirme os eixos e os sinais ao espelhar o pórtico. Confira em projeto os raios, os acessos, "
            "as tolerâncias e o procedimento de soldagem."
        )

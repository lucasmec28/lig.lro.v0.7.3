"""Formulário e atualização automática da ligação de topo soldada."""

from dataclasses import replace
from functools import partial
import math
import streamlit as st

from .calculo import calcular
from .desenho import desenhar
from .geometria import abrir, salvar, fmt, rec, fora_do_dominio, d_borda
from .memoria import gerar
from .modelo import ACOS, Caso, Entrada, envoltoria, perfis

WORD = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
S = "joelho_rascunho"


def _novo(p, projeto):
    ss = st.session_state
    ss[S] = (p, projeto)
    ss["joelho_versao"] = ss.get("joelho_versao", 0) + 1
    st.rerun()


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


def _geometria(p, K):
    st.subheader("1  ·  Perfis e montagem")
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
        help="Use 10 para 10%. Um valor positivo eleva a ponta direita. Para viga horizontal, digite zero.",
    )
    bal = _mm(
        g,
        "Balanço B (mm)",
        p.balanco,
        K + "balanco",
        100000,
        "Ao longo da face inferior, desde o eixo do pilar até a extremidade direita. A viga continua à esquerda.",
    )
    en = st.checkbox(
        "Usar enrijecedores nos dois lados da alma",
        p.enrijecer,
        key=K + "enrijecer",
        help="Dois pares de chapas de altura total, normais à viga e alinhados às faces externas das duas mesas do pilar.",
    )
    p = replace(p, i=i, balanco=bal, enrijecer=en)
    R = rec(p)
    a.caption(f"Ângulo de {fmt(math.degrees(p.alfa))}°  ·  estudo até ±10°.")
    legenda_b = g.empty()
    with st.expander("Materiais e travamento da viga", expanded=False):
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
        p = replace(
            p,
            travado=st.checkbox(
                "O deslocamento lateral relativo das mesas da viga está impedido no apoio",
                value=p.travado,
                key=K + "travado",
                help="Confirme apenas se o sistema de travamento satisfaz a condição de 5.7.5.1.",
            ),
        )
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
    legenda_b.caption(f"B mín. para acomodar o contorno e o filete externo = {fmt(rec(p)['fim'])} mm.")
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
        help="Ajusta apenas filetes e chapas ativas. Preserva perfis, inclinação, balanço e ações. Confira o resultado após aplicar.",
    )
    return p, sug


def _acoes(p, K):
    st.subheader("3  ·  Combinações de cálculo")
    st.markdown(
        "Esforços do **pilar sobre a viga**, no encontro do eixo do pilar com a face inferior. "
        "**N** positivo comprime ↑  ·  **V** positivo →  ·  **M** positivo anti-horário ↺."
    )
    st.caption(
        "Informe ações simultâneas já majoradas. O exemplo é ilustrativo. O cálculo é atualizado ao confirmar cada campo."
    )
    mostrar = st.checkbox(
        "Informar ações adicionais na viga",
        any(k.nv or k.vv for k in p.casos),
        key=K + "extras",
        help="Para o balanço livre de ações, mantenha desmarcado. Ao desmarcar, os valores adicionais deixam de ser considerados.",
    )
    if mostrar:
        st.caption(
            "Nv é o maior módulo axial da viga junto ao painel. Zero adota |T|. Vv é o corte do balanço direito na seção, positivo na normal local ascendente."
        )
    else:
        st.caption("Balanço sem carga externa. O painel considera Nv = |T| e Vv = 0.")
    casos = []
    excluir = None
    for j, k in enumerate(p.casos):
        ch = K + str(j)
        cols = st.columns([1.45, 1, 1, 1] + ([1, 1] if mostrar else []) + [0.5], vertical_alignment="bottom")
        nome = cols[0].text_input("Combinação", value=k.nome, key=ch + "nome", max_chars=65)
        args = {}
        for col, x, titulo in zip(
            cols[1:-1], ("n", "v", "m", "nv", "vv"), ("N (kN)", "V (kN)", "M (kN·m)", "Nv (kN)", "Vv (kN)")
        ):
            args[x] = col.number_input(
                titulo, value=float(getattr(k, x)), step=1.0, format="%.3f", key=ch + x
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
        casos.append(Caso(f"ELU {n}", 0.0, 0.0, 0.0))
    return replace(p, casos=tuple(casos)), adicionar or excluir is not None


def _resumo(p, res, picos):
    st.subheader("4  ·  Envoltória por critério")
    resistentes = [(k, j) for k, j in picos if j.unidade != "mm" and not j.info]
    nome, item = max(resistentes, key=lambda par: par[1].u)
    maior = max(j.u for _, j in picos if not j.info)
    a, b, c = st.columns(3)
    a.metric("Maior índice resistente", f"{fmt(item.u * 100)}%")
    a.caption(f"{item.nome} · {nome}")
    controle = max((j for _, j in picos if j.unidade == "mm" and not j.info), key=lambda j: j.u)
    b.metric("Requisitos dimensionais", f"{fmt(controle.u * 100)}%")
    b.caption(controle.nome)
    c.metric("Combinações", len(p.casos))
    c.caption(
        f"{len(res)} avaliações com o piso de força de 45 kN."
        if len(res) > len(p.casos)
        else "Esforços simultâneos preservados."
    )
    fora = fora_do_dominio(p)
    if fora:
        st.error(
            "Geometria fora do domínio do modelo. Os valores abaixo servem apenas para diagnóstico. Corrija as interferências ou a inclinação antes de adotar o detalhe."
        )
    if maior > 1:
        st.error("Há critérios de controle acima de 100%. Revise o detalhe e os esforços.")
    elif not fora:
        st.info(
            "Índices de controle até 100%. A utilização depende das hipóteses, dos alertas e da validação independente do modelo."
        )

    def tabela(informativo):
        rows = []
        for nome, j in picos:
            if j.info != informativo:
                continue
            rows.append(
                {
                    "Critério": j.nome,
                    "Combinação": nome,
                    "Solicitação": fmt(j.sd, 3),
                    "Resistência ou limite": fmt(j.rd, 3),
                    "Unid.": j.unidade,
                    "Uso (%)": round(j.u * 100, 3),
                    "Situação": (
                        "Comparação"
                        if informativo
                        else "Excede"
                        if j.u > 1
                        else "Diagnóstico"
                        if fora
                        else "Atende"
                    ),
                }
            )
        rows.sort(key=lambda a: -a["Uso (%)"])
        st.dataframe(rows, hide_index=True, width="stretch", height=min(525, 40 + 35 * len(rows)))

    tabela(False)
    st.caption(
        "U = solicitação / resistência ou mínimo / dimensão adotada. Em caso de empate aparece a primeira combinação. Critérios geométricos são comuns ao lote."
    )
    if p.enrijecer:
        with st.expander("Comparar com a viga sem enrijecedores", expanded=True):
            tabela(True)
            st.caption(
                "Esta comparação isola os efeitos locais. Cada par de chapas e suas soldas foram verificados com a força inteira da mesa correspondente."
            )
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
        j = r.itens[
            st.selectbox(
                "Critério",
                list(range(len(r.itens))),
                format_func=lambda i: r.itens[i].nome,
                key="jw_criterio_" + str(len(r.itens)),
            )
        ]
        st.caption(j.ref)
        st.write(j.formula)
        st.write(j.conta)
        st.write(f"U = {fmt(j.sd, 4)} / {fmt(j.rd, 4)} = {fmt(100 * j.u)}%")


def render():
    ss = st.session_state
    p, projeto = ss.get(S, (Entrada(), ""))
    K = "jw_" + str(ss.get("joelho_versao", 0)) + "_"
    st.title("Topo de pilar W/HP · viga soldada")
    st.caption("Método analítico em estudo  ·  ELU normal  ·  ABNT NBR 8800:2024 com Errata 1 de 2025")
    with st.sidebar:
        st.subheader("Projeto da ligação")
        projeto = st.text_input("Identificação", projeto, max_chars=120, key=K + "projeto")
        blob = st.file_uploader("Abrir projeto do topo soldado", type=["json"], key=K + "upload")
        if blob is not None and st.button("Importar JSON", key=K + "importar"):
            try:
                novo = abrir(blob.getvalue())
            except ValueError as e:
                st.error(str(e))
            else:
                _novo(*novo)
        if st.button("Restaurar exemplo W 200 × 15", key=K + "restaurar"):
            _novo(Entrada(), "")
    st.write("Pilar vertical soldado sob a viga, com almas no mesmo plano e extremidade livre à direita.")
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
        st.error(str(e))
        return
    st.sidebar.download_button(
        "Salvar projeto JSON", dados, "Topo_W_HP.json", "application/json", key=K + "json", on_click="ignore"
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
            "Transferência integral pelas soldas. O cálculo compara o binário das mesas e a distribuição elástica no grupo de filetes. "
            "Considera ações locais de um lado da viga. Não há carga oposta simultânea sobre a mesa superior na mesma seção. "
            "A verificação global das barras, o travamento, a rigidez de ligação, os esforços fora do plano, a torção e a fadiga ficam a cargo do projeto."
        )
        st.write(
            "A hipótese de extremidade distante à esquerda exige conferir o espelhamento de eixos e sinais ao representar outro lado do pórtico. "
            "As sugestões de oficina não substituem o cálculo. Conferir raios, acessos, tolerâncias e o procedimento de soldagem."
        )

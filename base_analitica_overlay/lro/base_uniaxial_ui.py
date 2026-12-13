"""Tela da base W sem enrijecedores, Tipo 1, ABNT NBR 8800:2024."""

import json
from hashlib import sha256
from math import ceil, floor

import streamlit as st

from .base_analitica import fmt
from .base_uniaxial import (
    ANCHORS,
    DEFAULTS,
    PATHS,
    STEEL_OPTIONS,
    STOCK,
    calculate,
    w_profiles,
)
from .base_uniaxial_desenho import png
from .base_uniaxial_mc import (
    CASES,
    SCOPE,
    SIGNS,
    TITLE,
    anchor_table,
    check_table,
    critical,
    reports,
)

FAMILY = "lro_base_w_uniaxial"
STATE = "u1_entradas"


def encode(data):
    return json.dumps(
        {"family": FAMILY, "version": 1, "inputs": data},
        indent=2,
        ensure_ascii=False,
        allow_nan=False,
    )


def decode(content):
    if len(content) > 200000:
        raise ValueError("Arquivo acima de 200 kB. Selecione um único projeto.")
    obj = json.loads(content)
    if (
        not isinstance(obj, dict)
        or obj.get("family") != FAMILY
        or type(obj.get("version")) is not int
        or obj["version"] != 1
    ):
        raise ValueError(
            "Selecione um projeto da base W Tipo 1 com momento no eixo forte."
        )
    data = obj.get("inputs")
    if not isinstance(data, dict) or set(data) != set(DEFAULTS):
        raise ValueError(
            "O conjunto de campos do projeto está incompleto ou é incompatível."
        )
    calculate(data)
    return data


def restore():
    file = st.session_state.get("u1_upload")
    st.session_state.pop("u1_error", None)
    if file is None:
        return
    try:
        data = decode(file.getvalue())
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError) as exc:
        st.session_state["u1_error"] = "O projeto atual foi mantido. " + str(exc)
        return
    st.session_state[STATE] = data
    st.session_state["u1_load_count"] = st.session_state.get("u1_load_count", 0) + 1
    st.session_state.pop("u1_report", None)


@st.cache_data(max_entries=12, show_spinner=False)
def _outputs(data):
    result = calculate(data)
    return result, png(result)


def _hints(data, g):
    if g["B"] < g["B_min"]:
        st.warning(
            f"A largura de {fmt(g['B'], 1)} mm é inferior a {fmt(g['B_min'], 1)} mm. Reveja a quantidade ou a bitola das hastes."
        )
    if g["tp_min"] is not None and g["tp_min"] > 0:
        minimum = g["tp_min"]
        stock = next((label for label, t in STOCK.items() if t >= minimum), None)
        note = (
            f"Primeira espessura de catálogo a partir desse valor · {stock}."
            if stock
            else "Espessura superior ao catálogo disponível."
        )
        st.caption(
            f"Flexão da placa · espessura requerida de {fmt(minimum, 3)} mm. {note} Recalcule após qualquer alteração."
        )
    if g["db_min"] is not None and g["db_min"] > 0:
        st.caption(
            f"Tração · diâmetro requerido de {fmt(g['db_min'], 3)} mm nesta geometria. A alteração da bitola também muda a placa e o bloco mínimo."
        )
    if data["path"] == PATHS[1]:
        lo, hi = ceil(g["weld_min"] * 100) / 100, floor(g["weld_max"] * 100) / 100
        if lo > hi:
            st.warning(
                "Sem faixa admissível para a perna do filete. Reveja a bitola e a chapa."
            )
        else:
            st.caption(
                f"Perna do filete · faixa geométrica de {fmt(lo)} a {fmt(hi)} mm. Confira a resistência na tabela de verificações."
            )
    elif data["path"] == PATHS[2]:
        if g.get("lug_t_min") is not None:
            st.caption(
                f"Espessura requerida para flexão da chave · {fmt(g['lug_t_min'], 3)} mm."
            )
        st.caption(
            f"Chave · largura máxima {fmt(g['lug_bh_max'])} mm, altura maior que {fmt(g['en'], 0)} e menor que {fmt(g['lug_bv_max'])} mm, espessura até {fmt(g['tp'], 3)} mm. Reserve o cobrimento previsto no projeto do bloco."
        )
    st.caption(
        f"Bloco mínimo em mm · comprimento {ceil(g['block_l_min'])} × largura {ceil(g['block_b_min'])} × altura {ceil(g['block_h_min'])}. "
        f"fck mínimo {fmt(g['fck_min'], 0)} MPa. Resistência mínima do graute {fmt(g['grout_fc_min'])} MPa."
    )


def _panel(result):
    st.subheader(f"{result['status']} · caso {result['case'] or '—'}")
    if result["case"] in CASES:
        st.caption(CASES[result["case"]].capitalize() + ".")
    if caption := critical(result):
        st.write(caption)
    if result["case"] == "M0":
        st.warning(
            "Momento com N nulo. O cálculo usa uma extensão por equilíbrio, sem caso próprio na seção 6.7."
        )
    for issue in result["issues"]:
        st.warning(issue)


def _memory(result, picture, code, prefix):
    st.caption(
        "A resumida reúne entradas, desenho e verificações. A detalhada acrescenta as equações com substituições numéricas e referências."
    )
    full = (
        st.radio(
            "Memória de cálculo",
            ("Resumida", "Detalhada"),
            horizontal=True,
            key="u1_kind",
        )
        == "Detalhada"
    )
    current = (code, full)
    previous = st.session_state.get("u1_report")
    if previous and previous[0] != current:
        st.session_state.pop("u1_report", None)
    if st.button("Gerar Word e PDF", key="u1_generate"):
        with st.spinner("Preparando a memória de cálculo…"):
            st.session_state["u1_report"] = (
                current,
                *reports(result, not full, picture),
            )
    if saved := st.session_state.get("u1_report"):
        slug = "detalhada" if full else "resumida"
        for col, blob, ext, mime in zip(
            st.columns(2),
            saved[1:],
            ("docx", "pdf"),
            (
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                "application/pdf",
            ),
        ):
            col.download_button(
                "Baixar " + slug + " · " + ext.upper(),
                blob,
                "Base_W_uniaxial_" + slug + "." + ext,
                mime,
                key=prefix + slug + ext,
                on_click="ignore",
            )


def render():
    st.title(TITLE)
    st.caption(
        "Tipo 1 · duas linhas externas de chumbadores · ABNT NBR 8800:2024 com Errata 1:2025 · ELU estático"
    )
    data = {**DEFAULTS, **st.session_state.get(STATE, {})}
    rev = st.session_state.get("u1_load_count", 0)
    prefix = f"u1_import{rev}_" if rev else "u1_"

    def num(col, key, label, **kwargs):
        data[key] = col.number_input(
            label, value=float(data[key]), key=prefix + key, **kwargs
        )

    def select(col, key, label, options, **kwargs):
        opts = list(options)
        data[key] = col.selectbox(
            label, opts, index=opts.index(data[key]), key=prefix + key, **kwargs
        )

    with st.expander("Abrir projeto JSON"):
        st.file_uploader(
            "Projeto de base W Tipo 1 uniaxial",
            type="json",
            key="u1_upload",
            on_change=restore,
        )
        if st.session_state.get("u1_error"):
            st.error(st.session_state["u1_error"])
    design, output, mc = st.tabs(
        ["Projeto", "Desenho e verificações", "Memórias de cálculo"]
    )
    with design:
        data["project"] = st.text_input(
            "Identificação", data["project"], key=prefix + "project"
        )
        st.caption(
            "Informe uma combinação de cálculo na face superior da placa. " + SIGNS
        )
        cols = st.columns(3)
        num(cols[0], "axial", "Axial N (kN) · positivo comprime")
        num(cols[1], "moment", "Momento no eixo forte M (kN·m)")
        num(cols[2], "shear", "Cortante V paralelo à alma (kN)")
        cols = st.columns(2)
        select(cols[0], "profile", "Perfil W", w_profiles())
        select(cols[1], "steel", "Aço da placa", STEEL_OPTIONS)
        cols = st.columns(3)
        select(
            cols[0],
            "plate",
            "Espessura de placa",
            STOCK,
            format_func=lambda v: f"{v} · {fmt(STOCK[v], 4)} mm",
        )
        select(
            cols[1],
            "bolt",
            "Bitola · ASTM A36",
            ANCHORS,
            format_func=lambda v: f"{v} · Ø {fmt(ANCHORS[v], 3)} mm",
        )
        select(cols[2], "nb", "Total de hastes", (4, 6, 8))
        plate = st.empty()
        select(st, "path", "Transferência do cortante", PATHS)
        if data["path"] == PATHS[1]:
            num(
                st,
                "weld",
                "Perna dos filetes das arruelas superiores (mm)",
                min_value=0.0,
            )
        elif data["path"] == PATHS[2]:
            cols = st.columns(3)
            num(cols[0], "lug_bh", "Largura da chave bh (mm)", min_value=0.0)
            num(
                cols[1],
                "lug_bv",
                "Altura da chave bv (mm)",
                min_value=0.0,
                help="Da face inferior da placa à ponta da chave, incluindo o graute.",
            )
            select(
                cols[2],
                "lug_plate",
                "Espessura da chave",
                STOCK,
                format_func=lambda v: f"{v} · {fmt(STOCK[v], 4)} mm",
            )
            st.caption(
                "Chave no aço da placa, com penetração total. O cálculo inclui o momento adicional da transferência do corte."
            )
        else:
            st.caption(
                "Apenas o atrito na área comprimida transmite o cortante. Sem contato, escolha outro mecanismo para transmitir V."
            )
        with st.expander("Concreto, graute e bloco centrado", expanded=True):
            cols = st.columns(2)
            num(
                cols[0],
                "fc",
                "fck do concreto (MPa)",
                min_value=0.0,
                help="Faixa considerada no cálculo de 20 a 50 MPa, respeitado o mínimo da bitola.",
            )
            num(cols[1], "grout_fc", "Resistência do graute (MPa)", min_value=0.0)
            cols = st.columns(3)
            num(cols[0], "block_l", "Comprimento na alma (mm)", min_value=0.0)
            num(cols[1], "block_b", "Largura transversal (mm)", min_value=0.0)
            num(cols[2], "block_h", "Altura do bloco (mm)", min_value=0.0)
    st.session_state[STATE] = data
    try:
        result, picture = _outputs(data)
    except ValueError as exc:
        st.session_state.pop("u1_report", None)
        for tab in (design, output, mc):
            tab.error(str(exc))
        return
    code = encode(data)
    export_id = prefix + "export_" + sha256(code.encode()).hexdigest()[:16]
    g = result["geometry"]
    with design:
        plate.caption(
            f"Placa automática · {fmt(g['L'], 1)} × {fmt(g['B'], 1)} mm. Borda a₁ = {fmt(g['a1'], 0)} mm, passo a₂ = {fmt(g['a2'], 0)} mm, furo Ø {fmt(g['df'], 0)} mm, graute {fmt(g['en'], 0)} mm."
        )
        _hints(data, g)
        _panel(result)
        st.caption(SCOPE)
        with st.expander("Condições de uso e hipóteses da combinação"):
            for note in result["notes"]:
                st.write(note)
        st.download_button(
            "Salvar projeto JSON",
            code,
            "Base_W_uniaxial.json",
            "application/json",
            key=export_id + "_json",
            on_click="ignore",
        )
    with output:
        _panel(result)
        if result["case"] in ("C3", "T3", "M0") and g["lc"] is not None:
            st.caption(
                "A pressão de contato é imposta pelo método e fica fora da seleção da verificação crítica."
            )
        st.image(picture, width="stretch")
        st.download_button(
            "Baixar desenho cotado",
            picture,
            "Base_W_uniaxial.png",
            "image/png",
            key=export_id + "_png",
            on_click="ignore",
        )
        for table in [anchor_table(result), check_table(result)]:
            _, header, rows, _ = table
            if rows:
                st.table([dict(zip(header, row)) for row in rows])
        for note in result["notes"]:
            st.caption(note)
        st.caption(SCOPE)
    with mc:
        _panel(result)
        st.caption(SCOPE)
        _memory(result, picture, code, export_id)

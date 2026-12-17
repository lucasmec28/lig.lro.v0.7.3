"""Placa sem enrijecedores sob esforços simultâneos na face da placa."""

import json

import streamlit as st

from . import base_medidas
from .base_analitica import ANCHORS as UNC
from .base_analitica import fmt as f
from .base_biaxial_desenho import image
from .base_biaxial_hastes import unc_area
from .base_biaxial_mc import (
    DATA,
    FLEX_METHOD,
    FLEX_LIMITS,
    HARDWARE,
    LEGENDA_MEDIDAS,
    MEDIDAS,
    flex_summary,
    flex_rows,
    flex_results,
    OBLIQUE,
    PATHS,
    PLATES,
    PROFILES,
    SCOPE,
    STANDARDS,
    direction,
    evaluate,
    faixa_placa,
    normalize,
    ratio,
    reports,
    situacao_ancoragem,
    uniaxial_text,
    washer_text,
)
from .base_plate import ANCHORS, DETAIL


def number(col, key, label, initial, hint=None):
    name = "bb_" + key
    if name not in st.session_state:
        st.session_state[name] = float(initial)
    return col.number_input(label, key=name, format="%.3f", help=hint)


def use_unc():
    st.session_state.bb_at = unc_area(st.session_state.bb_db)


def solve(values):
    # Retain only the last combination within the current engineering session.
    last = st.session_state.get("biaxial_last_result")
    if last is not None and last["inputs"] == values:
        return last
    if values["flexible"]:
        with st.spinner("Comparando duas malhas da placa e conferindo as hastes…"):
            result = evaluate(values)
    else:
        result = evaluate(values)
    st.session_state.biaxial_last_result = result
    return result


def load_json():
    try:
        up = st.session_state.biaxial_upload
        if up is None or up.size > 100000:
            raise ValueError("Selecione um projeto JSON da base de até 100 kB.")
        data = json.loads(up.getvalue())
        if (
            not isinstance(data, dict)
            or data.get("type") != "base_w_biaxial"
            or type(data.get("version")) is not int
            or data.get("version") != 1
        ):
            raise ValueError(
                "O arquivo deve ser um projeto base W biaxial da versão 1."
            )
        inputs = data["inputs"]
        if not isinstance(inputs, dict) or set(inputs) not in (
            set(DATA),
            set(DATA) - {"flexible"},
        ):
            raise ValueError(
                "O conjunto de dados da base está incompleto ou contém campos desconhecidos."
            )
        result = solve(normalize(inputs))
    except (KeyError, ValueError, TypeError, ArithmeticError, RecursionError) as exc:
        st.session_state.biaxial_import_error = "Projeto mantido. " + str(exc)
        return
    state = {"bb_" + k: v for k, v in result["inputs"].items()}
    st.session_state.update(state)
    st.session_state.biaxial_project_inputs = state
    st.session_state.pop("biaxial_import_error", None)
    st.session_state.pop("biaxial_report", None)


def show_result(case, encoded):
    r, b = case["result"], case["base"]
    st.subheader(r["method"])
    crit = case["critical"]
    msg = case["status"] + " · " + crit[0] + " · η = " + ratio(crit[-1])
    if crit[-1] > 1 or case["issues"]:
        st.warning(msg)
    else:
        st.info(msg)
    st.caption(SCOPE)
    if case["flex"]:
        st.info(flex_summary(case))
    else:
        st.caption(flex_summary(case))
    for note in case["issues"] + case["warnings"]:
        st.warning(note)
    a, p, q = st.columns(3)
    a.metric("Resultante de contato", f(r["concrete"][0] / 1000) + " kN")
    p.metric("Pressão máxima", f(r["qmax"], 3) + " MPa")
    q.metric("Área de contato", f(r["area"] / 100, 1) + " cm²")
    png = image(case)
    st.image(png, width="stretch")
    st.caption(
        "Planta com os furos reais e a região de contato do modelo principal. O corte à direita representa o detalhe em elevação. A tração nas hastes é indicada em laranja."
    )
    st.subheader("Projeto e memória")
    a, bx = st.columns(2)
    a.download_button(
        "Baixar projeto JSON",
        encoded,
        "Base_W_biaxial.json",
        "application/json",
        key="biaxial_save",
    )
    bx.download_button(
        "Baixar desenho SVG",
        image(case, "svg"),
        "Base_W_biaxial.svg",
        "image/svg+xml",
        key="biaxial_svg",
    )
    detailed = st.checkbox(
        "Memória detalhada com equações e hipóteses", key="biaxial_detailed"
    )
    key = ("medidas", encoded, detailed)
    if st.session_state.get("biaxial_report", (None,))[0] != key:
        st.session_state.pop("biaxial_report", None)
    if st.button("Gerar memória da base biaxial", key="biaxial_generate"):
        st.session_state.biaxial_report = (key, *reports(case, not detailed, png))
    if "biaxial_report" in st.session_state:
        _, doc, pdf = st.session_state.biaxial_report
        name = "Base_W_biaxial_" + ("detalhada" if detailed else "resumida")
        a, bx = st.columns(2)
        a.download_button(
            "Baixar Word",
            doc,
            name + ".docx",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            key="biaxial_word",
        )
        bx.download_button(
            "Baixar PDF", pdf, name + ".pdf", "application/pdf", key="biaxial_pdf"
        )
    st.subheader("Índices dos componentes")
    st.caption(
        "Limite de cada linha igual a 1,000. As comparações usam os valores sem arredondamento. Nas linhas sem unidade, Sd mostra o índice calculado."
    )
    st.dataframe(
        [
            {
                "Verificação": title,
                "Sd": sd,
                "Rd": rd,
                "Unidade": unit,
                "Índice": ratio(ix),
                "Situação": "Excede" if ix > 1 else "Dentro do limite",
            }
            for title, sd, rd, unit, ix in case["checks"]
        ],
        hide_index=True,
        width="stretch",
    )
    st.caption(
        " · ".join(
            f"Caso {i} — {a['title']}" for i, a in enumerate(case["patterns"], 1)
        )
    )
    with st.expander("Pressão, flexão da placa e equilíbrio", expanded=True):
        st.write(f"Resistência de apoio LRFD de {f(0.65 * b.nominal_bearing, 3)} MPa.")
        if r["limit"] is not None:
            st.write(
                "Pressão limite calibrada por Hassan de " + f(r["limit"], 3) + " MPa."
            )
            st.caption(
                "Bloco de pressão uniforme. Em grande excentricidade, as trações são proporcionais à distância ao eixo instantâneo adotado."
            )
        elif r["method"].endswith("elástica"):
            st.caption(
                "Placa rígida com reação unilateral em compressão e hastes em tração. O modelo elástico complementar depende das rigidezes informadas."
            )
        if r["interaction"] is not None:
            x, y = r["capacities"]
            st.write(
                f"Índice parcial · DG1 §4.3.11, equação 4-69 · ({f(case['inputs']['mx'])}/{f(x / 1e6, 3)})² + ({f(case['inputs']['my'])}/{f(y / 1e6, 3)})² = **{ratio(r['interaction'])}**."
            )
            st.caption(
                "Capacidades uniaxiais parciais para o mesmo N. A flexão considera o trecho efetivamente carregado até a maior projeção e a passagem de contato puro para contato com tração. A interação global exige todos os modos resistentes."
            )
        elif r["capacities"] is None:
            st.caption(
                "A interação 4-69 requer compressão axial e cortante independente das hastes."
            )
        uni = r.get("dg1_uniaxial")
        if uni:
            st.write(uni["ref"] + " · " + uni["case"] + ". " + uniaxial_text(uni))
        if max(r["tensions"]) > 0 and r["strip"]:
            width, arm, rd = r["strip"]
            st.write(
                f"DG1 §4.3.2 · Faixa de tração a 45° com largura de {f(width)} mm, braço de {f(arm)} mm e resistência de {f(rd / 1000)} kN por haste."
            )
        st.caption(
            "O corte bruto considera as ações simultâneas integradas além de cada linha de referência. A faixa comprimida representa a flexão local apenas pela reação de apoio."
        )
        if r.get("compression_strips"):
            st.dataframe(
                [
                    {
                        "Faixa": direction(v["axis"], v["side"]),
                        "Balanço (mm)": v["projection"],
                        "Momentos (kN·m/m)": v["peak_moment"] / 1000,
                        "Espessura necessária (mm)": v["required_t"],
                        "Índice": ratio(v["ratio"]),
                    }
                    for v in r["compression_strips"]
                ],
                hide_index=True,
            )
        dn, dmx, dmy = r["residual"]
        st.caption(
            f"Resíduos de equilíbrio · N = {dn / 1000:.3g} kN · Mx = {dmx / 1e6:.3g} kN·m · My = {dmy / 1e6:.3g} kN·m."
        )
    if case["flex"]:
        with st.expander("Placa flexível · trações, pressão e tensão", expanded=True):
            st.write(FLEX_METHOD)
            columns = [
                "Haste",
                "Principal (kN)",
                "Rígida elástica (kN)",
                "Flexível (kN)",
                "Acréscimo (kN)",
            ]
            st.dataframe(
                [dict(zip(columns, row)) for row in flex_rows(case)],
                hide_index=True,
                width="stretch",
            )
            st.dataframe(
                [
                    {"Grandeza": name, "Resultado": val}
                    for name, val in flex_results(case)
                ],
                hide_index=True,
                width="stretch",
            )
            st.caption(FLEX_LIMITS)
    with st.expander("Arruelas, porcas, flexão das hastes e metal-base"):
        st.caption(HARDWARE)
        for note in case["hardware_notes"]:
            st.write(note)
        st.dataframe(
            [
                {
                    "Caso": "/".join(q["cases"]),
                    "Verificação": q["label"],
                    "Sd": q["sd"],
                    "Rd": q["rd"],
                    "Unidade": q["unit"],
                    "Índice": ratio(q["ratio"]),
                    "Referência": q["reference"],
                    "Equação": q["equation"],
                    "Substituição": q["substitution"],
                }
                for q in case["hardware"]
            ],
            hide_index=True,
            width="stretch",
        )
    st.subheader("Chumbadores e ancoragem no concreto")
    st.caption(
        f"Resistências por haste de {f(case['tr'] / 1000, 3)} kN em tração e {f(case['vr'] / 1000, 3)} kN em corte. A tração considera o menor entre o valor declarado e a resistência do aço pelo ACI 318-19."
    )
    if any(q["mode"] == "near_row" for q in case["patterns"]):
        st.caption(
            "Hipóteses alternativas para o corte. Para cada modelo de tração, avaliam-se quatro hastes em contato desde o início e, separadamente, apenas a fileira dianteira de cada direção. Confirmar o contato no furo alargado com arruela solta."
        )
    for i, pattern in enumerate(case["patterns"], 1):
        st.markdown(f"**Caso {i} · {pattern['title']}**")
        st.dataframe(
            [
                {
                    "Haste": a["id"],
                    "x (mm)": a["x"],
                    "y (mm)": a["y"],
                    "T (kN)": a["tension"] / 1000,
                    "Vx (kN)": a["vx"] / 1000,
                    "Vy (kN)": a["vy"] / 1000,
                    "V (kN)": a["shear"] / 1000,
                    "T/Rd": a["beta_n"],
                    "V/Rd": a["beta_v"],
                    "Índice": ratio(a["ratio"]),
                }
                for a in pattern["rods"]
            ],
            hide_index=True,
        )
        if pattern["bearing"]:
            with st.expander("Contato nos furos · " + pattern["title"]):
                st.caption(
                    "Esmagamento e rasgamento da placa após a mobilização da folga. Estimativa por analogia com a NBR 8800, 6.3.3.3(a)."
                )
                st.dataframe(
                    [
                        {
                            "Haste": q["ids"][0],
                            "Limite": q["limit"],
                            "ℓf (mm)": q["lf"],
                            "V (kN)": q["demand"] / 1000,
                            "Esmagamento (kN)": q["bearing_rd"] / 1000,
                            "Rasgamento (kN)": q["tearout_rd"] / 1000,
                            "Índice": ratio(q["ratio"]),
                        }
                        for q in pattern["bearing"]
                    ],
                    hide_index=True,
                )
                st.caption(washer_text(pattern["bearing"][0]))
        con = pattern["concrete"]
        if not con:
            continue
        if con.get("pryout", {}).get("oblique"):
            st.caption(OBLIQUE)
        if con["checks"]:
            with st.expander("Resultados no concreto · " + pattern["title"]):
                st.dataframe(
                    [
                        {
                            "Modo": a["label"],
                            "Hastes": ", ".join(a["ids"]),
                            "Sd (kN)": a["demand"] / 1000,
                            "Rd (kN)": a["resistance"] / 1000,
                            "Índice": ratio(a["ratio"]),
                            "Referência": a["method"],
                        }
                        for a in con["checks"]
                    ],
                    hide_index=True,
                )
        else:
            st.caption("Sem solicitação nos modos do concreto para esta hipótese.")
        env = con["envelope"]
        st.write(
            f"Envoltória parcial aço e concreto · βN = {f(env['beta_N'], 3)} · βV = {f(env['beta_V'], 3)} · índice de {ratio(env['ratio'])}."
        )
    if case["inputs"]["weld"]:
        st.subheader("Solda entre pilar e placa")
        st.dataframe(
            [
                {
                    "Parte": v["part"],
                    "L útil (mm)": v["length"],
                    "Perna real (mm)": v["leg"],
                    "Mín. (mm)": v["minimum"],
                    "Máx. borda (mm)": v["maximum"],
                    "Perna de cálculo (mm)": v["effective"]
                    if v["length"] > 0
                    else None,
                }
                for v in case["limits"]
            ],
            hide_index=True,
        )
        st.caption(
            "Filetes contínuos. A perna usada no cálculo é limitada a L/4, inclusive para comprimentos inferiores a 40 mm. A faixa de borda adota o detalhe convencional sem reforço. ABNT NBR 8800, 6.2.6.2."
        )
    if case["weld"]:
        segments = case["weld"]["segments"]
        critical = max(segments, key=lambda s: s["ratio"])
        st.write(
            f"Filete crítico · {critical['id']} · Sd/Rd = {ratio(critical['ratio'])}."
        )
        st.dataframe(
            [
                {
                    "Filete": s["id"],
                    "L efetivo (mm)": s["length_mm"],
                    "Garganta (mm)": s["throat_mm"],
                    "Tensão (MPa)": s["max_stress_MPa"],
                    "Resistência (MPa)": s["design_MPa"],
                    "Índice": ratio(s["ratio"]),
                }
                for s in segments
            ],
            hide_index=True,
        )
        st.caption(
            "Grupo elástico com N integral inclusive em compressão, Mx, My, Vx e Vy. Garganta a = zc/√2. E70, fw = 485 MPa e γw2 = 1,35. Combinação normal."
        )
    st.caption(STANDARDS)


def render():
    """Único acesso do catálogo. A antiga rotina fica isolada para regressões."""
    from w250.interface import render as render_3d
    st.title("Base I/H sem enrijecedores · flexão biaxial 3D")
    return render_3d()


def _render_legado():
    """Somente leitura e testes de regressão dos projetos antigos por componentes."""
    st.title("Base W sem enrijecedores · flexão biaxial")
    st.info(
        "Recalcule os projetos anteriores à R02 que usaram a interação biaxial do DG1. "
        "A revisão corrige a resistência em situações nas quais a placa atinge o limite de flexão antes de os chumbadores entrarem em tração."
    )
    st.caption(
        "Quatro chumbadores externos iguais. Ações simultâneas de cálculo na face da placa. "
        "N positivo comprime. Para as reações, Mx = Σ yRz e My = −Σ xRz."
    )
    with st.sidebar:
        st.caption("Base W biaxial · R03")
        st.file_uploader(
            "Abrir projeto de base biaxial", type=["json"], key="biaxial_upload"
        )
        st.button("Carregar projeto da base", key="biaxial_load", on_click=load_json)
        if st.session_state.get("biaxial_import_error"):
            st.error(st.session_state["biaxial_import_error"])
    saved = st.session_state.get("biaxial_project_inputs", {})
    for key, value in saved.items():
        if key not in st.session_state:
            st.session_state[key] = value
    for key in (
        "project",
        "w",
        "weld",
        "steel",
        "db",
        "path",
        "flexible",
        "check_plastic",
    ):
        if "bb_" + key not in st.session_state:
            st.session_state["bb_" + key] = DATA[key]
    st.text_input(
        "Identificação da combinação",
        key="bb_project",
        max_chars=150,
    )
    st.markdown("**1 · Ações de cálculo e seção**")
    profile_catalog = PROFILES
    sections = list(profile_catalog)
    a, b, c = st.columns(3)
    number(a, "n", "N (kN)", 100)
    number(b, "mx", "Mx · eixo forte (kN·m)", 22)
    number(c, "my", "My · eixo fraco (kN·m)", 15)
    a, b = st.columns(2)
    p = profile_catalog[a.selectbox("Perfil W", sections, key="bb_w")]
    b.selectbox("Aço da placa", list(PLATES), key="bb_steel")
    if st.checkbox(
        "Conferir a faixa estudada por Hassan com Mpx e Mpy da coluna",
        key="bb_check_plastic",
    ):
        a, b = st.columns(2)
        number(a, "mpx", "Mpx nominal da coluna (kN·m)", 0.0)
        number(b, "mpy", "Mpy nominal da coluna (kN·m)", 0.0)
        st.caption(
            "Momentos plásticos da seção bruta do pilar, obtidos com os módulos plásticos e o aço do perfil."
        )
    st.markdown("**2 · Placa e chumbadores**")
    # Streamlit atualiza os campos com chave antes de executar o formulário.
    # As referências ficam disponíveis mesmo se a geometria impedir a análise.
    dados = {k: st.session_state.get("bb_" + k, v) for k, v in DATA.items()}
    medidas = base_medidas.a03(dados, p, DETAIL[dados["db"]])
    dicas = base_medidas.ajudas(medidas)
    a, b, c = st.columns(3)
    number(a, "l", "Placa L · direção y (mm)", 450, dicas["l"])
    number(b, "b", "Placa B · direção x (mm)", 320, dicas["b"])
    number(c, "tp", "Espessura da placa (mm)", 25, dicas["tp"] + " " + faixa_placa(dados["steel"]))
    number(a, "ey", "Centro da haste à borda em y (mm)", 40, dicas["ey"])
    number(b, "ex", "Centro da haste à borda em x (mm)", 40, dicas["ex"])
    label = c.selectbox("Bitola da haste", list(ANCHORS), key="bb_db", help=dicas["db"])
    det = DETAIL[label]
    st.caption(
        f"{p.name} · d = {f(p.d)} mm · bf = {f(p.bf)} mm. "
        f"Chumbador {label} · furo Ø{f(det['df'], 1)} mm · arruela solta {f(det['washer_side'], 1)} × {f(det['washer_t'], 1)} mm (lado × espessura). "
        f"Referência da Tabela 18 para borda e passo de {f(det['a1'], 1)} e {f(det['a2'], 1)} mm."
    )
    st.caption(HARDWARE)
    st.checkbox(
        "Analisar também a placa flexível e a redistribuição das trações",
        key="bb_flexible",
        help="Usa duas malhas e as rigidezes da haste e do apoio. Confira At, comprimento deformável e kc. O cálculo pode levar alguns segundos.",
    )
    with st.expander("Faixas geométricas para as bordas da placa"):
        half = det["washer_side"] / 2
        low = max(half, det["a1"])
        pitch = max(det["a2"] / 2, half)
        bx = st.session_state.bb_b / 2
        ly = st.session_state.bb_l / 2
        zf = (
            max(0.0, st.session_state.get("bb_leg_f", DATA["leg_f"]))
            if st.session_state.get("bb_weld", True)
            else 0.0
        )
        for axis, top in (
            ("x", bx - pitch),
            ("y", min(ly - pitch, ly - p.d / 2 - zf - half)),
        ):
            if top >= low:
                st.write(f"Borda em {axis} de {f(low, 1)} a {f(top, 1)} mm.")
            else:
                st.warning(
                    f"Sem intervalo para a borda em {axis}. Aumente a placa ou reveja a bitola e o detalhe."
                )
        st.caption(
            "Faixas considerando as referências de borda e passo da Tabela 18, arruelas centradas e filete externo à mesa em toda a largura. Nos limites pode faltar folga para montagem e ferramentas."
        )
        st.caption(
            f"Para avaliar a faixa local de tração do DG1, o centro da haste deve ficar dentro da largura da mesa. Isso exige borda em x maior que {f(bx - p.bf / 2, 1)} mm."
        )
    with st.expander("Chumbadores, apoio e transferência do corte", expanded=True):
        a, b, c = st.columns(3)
        fc = number(a, "fc", "Concreto f′c (MPa)", 30, dicas["fc"])
        graute = number(b, "grout", "Resistência do graute (MPa)", 60, dicas["grout"])
        number(c, "ratio", "A2/A1 efetiva para apoio", 1)
        referencia = dicas["grout"] + " Para essa comparação, confirme a equivalência entre f′c e fck."
        if fc > 0 and graute < 2 * fc:
            st.warning("Graute abaixo da referência. " + referencia)
        else:
            st.caption(referencia)
        st.caption(
            "O cálculo limita A2/A1 a 4 e à ampliação centrada que cabe no bloco. "
            "O croqui representa o contato sobre a área bruta do retângulo."
        )
        a, b, c = st.columns(3)
        number(a, "at", "Área resistente da rosca (mm²)", 215)
        number(b, "le", "Comprimento deformável equivalente (mm)", 400)
        number(c, "kc", "Rigidez equivalente do apoio (N/mm³)", 20)
        number(a, "rd", "Resistência de cálculo por haste à tração (kN)", 60)
        b.button(
            "Aplicar área UNC para " + label, key="biaxial_use_unc", on_click=use_unc
        )
        st.caption(
            f"Referência para rosca UNC de {label} com {f(UNC[label.replace(chr(34), '″')].threads_inch, 1)} fios/pol. · At = {f(unc_area(label), 3)} mm². Confirmar a rosca fornecida."
        )
        st.caption(
            "Informe a resistência da haste para a combinação e o critério adotados. "
            "Rigidez da haste = 200 000 MPa × área resistente / comprimento deformável. "
            "Os valores iniciais são ilustrativos."
        )
        path = st.selectbox(
            "Caminho do cortante",
            list(PATHS),
            key="bb_path",
        )
        a, b = st.columns(2)
        number(a, "fy_rod", "Aço da haste · fy (MPa)", 250)
        number(b, "fu_rod", "Aço da haste · fu (MPa)", 400)
        if path != "Sem cortante":
            number(a, "vx", "Vx · paralelo às mesas (kN)", 0)
            number(b, "vy", "Vy · paralelo à alma (kN)", 0)
    with st.expander("Bloco de concreto e graute"):
        st.caption(
            "Distâncias em planta da borda da placa até a face livre do concreto, em cada sentido. "
            "Admite-se concreto normal fissurado, solicitação estática, barra moldada com porca heavy hex "
            "enterrada diretamente em concreto íntegro e sem crédito de armadura."
        )
        cols = st.columns(4)
        for col, key, face in zip(
            cols, ("xm", "ym", "xp", "yp"), ("−x", "−y", "+x", "+y")
        ):
            number(col, "m_" + key, "Borda " + face + " (mm)", 150.0, dicas["m_" + key])
        a, b, c = st.columns(3)
        number(a, "h_bloco", "Altura do bloco (mm)", 700, dicas["h_bloco"])
        number(b, "hef", "Embutimento efetivo hef (mm)", 400, dicas["hef"])
        number(c, "h_grout", "Espessura do graute (mm)", 40, dicas["h_grout"])
        st.caption(dicas["h_grout"])
    with st.expander("Solda entre pilar e placa"):
        st.checkbox("Verificar os quatro filetes retos", key="bb_weld")
        st.caption(
            "Um filete na face externa de cada mesa e um em cada face da alma. "
            "O comprimento de alma usa a parte reta do perfil. Informe o desconto adicional em cada ponta."
        )
        a, b = st.columns(2)
        number(a, "leg_f", "Perna do filete de mesa (mm)", 6, dicas["leg_f"])
        number(b, "leg_w", "Perna do filete de alma (mm)", 5, dicas["leg_w"])
        number(a, "loss_f", "Desconto em cada ponta · mesa (mm)", 0)
        number(b, "loss_w", "Desconto em cada ponta · alma (mm)", 0)
    state = {
        "bb_" + k: st.session_state.get("bb_" + k, saved.get("bb_" + k, v))
        for k, v in DATA.items()
    }
    st.session_state.biaxial_project_inputs = state
    with st.expander("Medidas, graute e armaduras · NBR 8800 e limites do detalhe"):
        st.caption(LEGENDA_MEDIDAS)
        st.table([dict(zip(MEDIDAS, linha)) for linha in base_medidas.linhas(medidas)])
        st.markdown("**Recomendações para o concreto e limites da verificação**")
        for nota in base_medidas.notas(medidas):
            st.write(nota)
    try:
        data = normalize({k: state["bb_" + k] for k in DATA})
        case = solve(data)
    except (ValueError, ArithmeticError) as exc:
        st.session_state.pop("biaxial_report", None)
        st.error(str(exc))
        return
    st.caption(situacao_ancoragem(case))
    encoded = json.dumps(
        {"type": "base_w_biaxial", "version": 1, "inputs": data},
        ensure_ascii=False,
        indent=2,
    )
    show_result(case, encoded)

"""Interface independente para a placa sem nervuras sob flexão biaxial."""

import matplotlib.pyplot as plt
import numpy as np
import streamlit as st
from matplotlib.patches import Rectangle

from .base_biaxial import Base, calculate
from .base_plate import ANCHORS, DETAIL
from .models import STEELS, profiles


def number(col, key, label, initial):
    return col.number_input(label, value=float(initial), key="bb_" + key, format="%.3f")


def drawing(base, result):
    fig, ax = plt.subplots(figsize=(5, 4))
    ax.add_patch(
        Rectangle(
            (-base.width / 2, -base.length / 2), base.width, base.length, fill=False, linewidth=2
        )
    )
    poly = result["poly"]
    if len(poly) > 2 and result["qmax"] > 0:
        ax.fill(
            -poly[:, 1] * base.width / 2,
            poly[:, 0] * base.length / 2,
            color="#c1dbec",
            label="Contato",
        )
    for y in (-base.depth / 2, base.depth / 2 - base.flange_t):
        ax.add_patch(
            Rectangle(
                (-base.flange_width / 2, y), base.flange_width, base.flange_t, color="#485866"
            )
        )
    ax.plot([0, 0], [-base.depth / 2, base.depth / 2], color="#485866", linewidth=2)
    for i, ((u, v), force) in enumerate(zip(base.anchors, result["tensions"]), 1):
        x, y = -v * base.width / 2, u * base.length / 2
        ax.plot(x, y, "o", color="#a74b24" if force > 1e-4 else "#34404a")
        ax.annotate(str(i), (x, y), xytext=(4, 4), textcoords="offset points")
    ax.set(aspect="equal", xlabel="x · paralelo às mesas (mm)", ylabel="y · paralelo à alma (mm)")
    if result["qmax"] > 0:
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2))
    fig.tight_layout()
    return fig


def render():
    st.title("Base W sem enrijecedores · flexão biaxial")
    st.caption(
        "Quatro chumbadores externos iguais. Ações simultâneas de cálculo na face da placa. "
        "N positivo comprime. Para as reações, Mx = Σ yRz e My = −Σ xRz."
    )
    saved = st.session_state.get("biaxial_project_inputs", {})
    for key, value in saved.items():
        if key not in st.session_state:
            st.session_state[key] = value
    profile_catalog = {k: p for k, p in profiles().items() if p.family == "W"}
    sections = list(profile_catalog)
    default = next((k for k in sections if k == "W 250 x 44,8"), sections[0])
    a, b, c = st.columns(3)
    axial = number(a, "n", "N (kN)", 100)
    mx = number(b, "mx", "Mx · eixo forte (kN·m)", 22)
    my = number(c, "my", "My · eixo fraco (kN·m)", 15)
    a, b = st.columns(2)
    p = profile_catalog[
        a.selectbox("Perfil W", sections, index=sections.index(default), key="bb_w")
    ]
    steel = STEELS[
        b.selectbox(
            "Aço da placa", [k for k, v in STEELS.items() if v.plate_allowed], key="bb_steel"
        )
    ]
    a, b, c = st.columns(3)
    length = number(a, "l", "Placa L · direção y (mm)", 450)
    width = number(b, "b", "Placa B · direção x (mm)", 320)
    thickness = number(c, "tp", "Espessura da placa (mm)", 25)
    ey = number(a, "ey", "Centro da haste à borda em y (mm)", 40)
    ex = number(b, "ex", "Centro da haste à borda em x (mm)", 40)
    label = c.selectbox("Bitola da haste", list(ANCHORS), key="bb_db")
    with st.expander("Chumbadores, apoio e transferência do corte", expanded=True):
        a, b, c = st.columns(3)
        fc = number(a, "fc", "Concreto f′c (MPa)", 30)
        grout = number(b, "grout", "Resistência do graute (MPa)", 60)
        ratio = number(c, "ratio", "A2/A1 efetiva para apoio", 1)
        st.caption(
            "A2 é a área efetiva de confinamento. O ganho de pressão tem o limite do DG1. "
            "O croqui representa o contato sobre a área bruta do retângulo."
        )
        a, b, c = st.columns(3)
        area = number(a, "at", "Área resistente da rosca (mm²)", 215)
        le = number(b, "le", "Comprimento deformável equivalente (mm)", 400)
        kc = number(c, "kc", "Rigidez equivalente do apoio (N/mm³)", 20)
        rd = number(a, "rd", "Resistência de cálculo por haste à tração (kN)", 60)
        st.caption(
            "Informe a resistência da haste para a combinação e o critério adotados. "
            "Rigidez da haste = 200 000 MPa × área resistente / comprimento deformável. "
            "Os valores iniciais são ilustrativos."
        )
        path = st.selectbox(
            "Caminho do cortante",
            [
                "Sem cortante",
                "Atrito ou chave verificados separadamente",
                "Cortante transmitido pelos chumbadores",
            ],
            key="bb_path",
        )
    st.session_state["biaxial_project_inputs"] = {
        k: v for k, v in st.session_state.items() if isinstance(k, str) and k.startswith("bb_")
    }
    try:
        if not steel.plate_min <= thickness <= steel.plate_max:
            raise ValueError("Espessura fora do intervalo do aço selecionado.")
        if area <= 0 or area > np.pi * ANCHORS[label] ** 2 / 4 or le <= 0:
            raise ValueError("Confira a área resistente da rosca e o comprimento deformável.")
        hole = DETAIL[label]["df"]
        if (
            min(ex, ey, width / 2 - ex, length / 2 - ey) <= hole / 2
            or length / 2 - ey - hole / 2 <= p.d / 2
        ):
            raise ValueError(
                "O furo deve caber na placa, ficar além da mesa e separado dos demais furos."
            )
        base = Base(
            length,
            width,
            p.d,
            p.bf,
            p.tf,
            thickness,
            steel.fy,
            ey,
            ex,
            fc,
            grout,
            ratio,
            rd * 1000,
            200000 * area / le,
            kc,
        )
        result = calculate(
            base, axial * 1000, mx * 1e6, my * 1e6, path != "Cortante transmitido pelos chumbadores"
        )
    except ValueError as exc:
        st.error(str(exc))
        return
    st.subheader(result["method"])
    if result["note"]:
        st.warning(result["note"] + " Os resultados abaixo são do modelo elástico complementar.")
    if "elástica" in result["method"]:
        st.info(
            "Modelo complementar de placa globalmente rígida, apoio elástico apenas em compressão e "
            "hastes apenas em tração. Confirme as rigidezes e a aplicabilidade da hipótese de placa rígida. "
            "A calibração de Hassan et al. abrange compressão axial e momento."
        )
    elif result["method"].startswith("Hassan"):
        st.caption(
            "Hassan et al. (2021), β = 1. Pressão uniforme no polígono de contato e trações "
            "proporcionais à distância ao eixo instantâneo de rotação no regime de grande excentricidade."
        )
    if result["method"].startswith("Hassan"):
        st.caption(
            "O estudo variou |Mx|/Mpx + |My|/Mpy entre 0,2 e 0,7, com momentos plásticos do "
            "pilar. Confira esse intervalo para o perfil e o aço efetivamente utilizados."
        )
    if result["limit"] is not None:
        st.write(f"Limite de pressão calibrado pelo artigo: {result['limit']:.3f} MPa.")
        if (
            not 1 <= length / width <= 2
            or axial * 1000 > 0.30 * 0.65 * base.nominal_bearing * length * width
        ):
            st.warning(
                "A relação L/B ou a compressão axial extrapola o intervalo estudado por Hassan et al."
            )
    a, b = st.columns(2)
    fig = drawing(base, result)
    a.pyplot(fig)
    plt.close(fig)
    b.metric("Resultante de contato", f"{result['concrete'][0] / 1000:.2f} kN")
    pressure_label = (
        "Pressão do bloco equivalente"
        if result["method"].startswith("Hassan")
        else "Pressão máxima"
    )
    b.metric(pressure_label, f"{result['qmax']:.3f} MPa")
    b.metric("Área de contato", f"{result['area'] / 100:.1f} cm²")
    rows = [
        {
            "Haste": i,
            "x (mm)": -v * width / 2,
            "y (mm)": u * length / 2,
            "Tração (kN)": t / 1000,
            "T/Rd": t / base.rod_rd,
        }
        for i, ((u, v), t) in enumerate(zip(base.anchors, result["tensions"]), 1)
    ]
    st.dataframe(rows, hide_index=True)
    strip = result["strip"]
    if max(result["tensions"]) > 0:
        if strip is None:
            st.caption(
                "O centro da haste fica fora da largura da mesa. A faixa unidirecional de "
                "tração junto à mesa requer outro modelo para este arranjo."
            )
        else:
            width_strip, arm, rd_strip = strip
            st.write(
                f"Flexão local da placa por haste, DG1 §4.3.2 (dispersão a 45° até a mesa). "
                f"Largura efetiva {width_strip:.1f} mm, balanço {arm:.1f} mm, "
                f"resistência por faixa {rd_strip / 1000:.2f} kN, "
                f"maior T/Rd = {max(result['tensions']) / rd_strip:.3f}."
            )
    st.subheader("Verificações")
    bearing_rd = 0.65 * base.nominal_bearing
    st.write(
        f"Pressão do modelo / resistência de apoio LRFD = {result['qmax'] / bearing_rd:.3f} "
        f"(resistência utilizada: {bearing_rd:.3f} MPa)."
    )
    if result["interaction"] is not None:
        x, y = result["capacities"]
        st.write(
            f"Índice parcial · DG1 §4.3.11, equação 4-69: ({mx:.2f}/{x / 1e6:.2f})² + "
            f"({my:.2f}/{y / 1e6:.2f})² = **{result['interaction']:.3f}** · limite 1,000."
        )
        st.caption(
            "Índice dos componentes calculados para o mesmo N, considerando apoio, flexão da placa e "
            "resistência informada das hastes. Para a flexão no contato, a pressão uniforme "
            "é limitada pelas projeções completas da placa nas duas direções. A verificação global da eq. 4-69 requer as resistências uniaxiais que incluam todos os modos de falha."
        )
    elif result["capacities"] is not None:
        st.warning(
            "Sem capacidade positiva nos dois eixos, ou alavanca fora da geometria do exemplo 4.7-14. "
            "A interação 4-69 não foi calculada."
        )
    else:
        st.caption("A interação 4-69 requer compressão axial e cortante independente das hastes.")
    with st.expander("Flexão nas seções da placa e equilíbrio"):
        st.dataframe(
            [
                {
                    "Eixo do momento": "x" if axis == 0 else "y",
                    "Lado da coordenada física": ("+y" if side > 0 else "−y")
                    if axis == 0
                    else ("−x" if side > 0 else "+x"),
                    "Momento no corte (kN·m)": m / 1e6,
                    "Resistência bruta LRFD (kN·m)": cap / 1e6,
                    "|M|/Rd": abs(m) / cap,
                }
                for axis, side, m, cap in result["sections"]
            ],
            hide_index=True,
        )
        st.caption(
            "Integração das reações externas ao corte. São verificações de seção bruta. "
            "A distribuição local de flexão junto aos furos e soldas pode governar."
        )
        dn, dmx, dmy = result["residual"]
        st.write(
            f"Resíduos: N = {dn / 1000:.3g} kN; Mx = {dmx / 1e6:.3g} kN·m; My = {dmy / 1e6:.3g} kN·m."
        )
    st.info(
        "Verificação parcial de componentes. A ligação requer ainda a verificação das soldas, "
        "da ancoragem no concreto e do mecanismo de cisalhamento adotado. Em tração líquida, "
        "a flexão bidimensional da placa e o possível efeito de alavanca exigem validação independente."
    )
    st.caption(
        "AISC Design Guide 1, 3ª ed., §§4.3.2, 4.3.7, 4.3.8 e 4.3.11, exemplo 4.7-14. "
        "Hassan et al. (2021), Engineering Structures 237, 112165, doi:10.1016/j.engstruct.2021.112165."
    )

"""Tala dupla de viga em viga. Estado, projetos e exportações isolados da coluna."""

from math import hypot
from dataclasses import fields, replace
from hashlib import sha256
import json
import streamlit as st
import pandas as pd
from .vv import BeamPair, presets, evaluate, profiles, FIRST, welds, limits, geometry
from .double_cover import PLATE_STOCK, ASSEMBLY_NOTE, fillet_minimum
from .dc_guidance import EXPOSURE, span, inward, mm, spacing_limits
from .models import BOLTS, STEELS, DIAMETERS, KGF
from .double_cover_transfer_presentation import ratio_text
from .vv_drawing import image_bytes
from .vv_report import create_report

P = profiles()
S = st.session_state
CASES = presets()
UNITS = {"kN": 1000.0, "kgf": KGF}
OPT = (
    "cope_top",
    "cope_bottom",
    "cope_r",
    "cope_length",
    "stiffener_t",
    "corner_clip",
    "weld_stiffener_column",
    "end_distance",
    "fit_tolerance",
)


def seed(c):
    for f in fields(c):
        val = getattr(c, f.name)
        if f.name in ("beam", "support"):
            val = val.name
        if f.name in ("V", "N"):
            continue
        S["vv_" + f.name] = float(val) if f.type is float else val
    S.setdefault("vv_unit", "kN")
    S["vv_factor"] = UNITS[S.vv_unit]
    S["vv_values"] = {
        k: (getattr(c, k) / S.vv_factor, getattr(c, k)) for k in ("V", "N")
    }
    for k, x in S.vv_values.items():
        S["vv_" + k] = x[0]
    S.vv_rear = bool(c.stiffener_t)
    S.vv_cope = (
        "Ambas"
        if c.cope_bottom and c.cope_top
        else "Superior"
        if c.cope_top
        else "Inferior"
        if c.cope_bottom
        else "Sem recorte"
    )
    for key, d in [
        ("stiffener_t", 9.525),
        ("cope_top", 40.0),
        ("cope_bottom", 40.0),
        ("cope_length", 70.0),
    ]:
        if not S["vv_" + key]:
            S["vv_" + key] = d
    for k in ("vv_error", "vv_word", "vv_undo"):
        S.pop(k, None)


def force(k):
    f = S["vv_" + k]
    old, v = S.vv_values[k]
    return v if old == f else f * S.vv_factor


def units():
    raw = {k: force(k) for k in ("V", "N")}
    S.vv_factor = UNITS[S.vv_unit]
    for k, v in raw.items():
        S["vv_" + k] = v / S.vv_factor
        S.vv_values[k] = (S["vv_" + k], v)


def upload():
    try:
        f = S.vv_upload
        if not f or len(f.getvalue()) > 200000:
            raise ValueError("Selecione um JSON de até 200 kB.")
        c = BeamPair.from_dict(json.loads(f.getvalue()))
        if any(i.severity == "error" for i in evaluate(c).issues):
            raise ValueError("Reveja os dados numéricos.")
        seed(c)
    except (ValueError, KeyError, TypeError, OverflowError, RecursionError) as exc:
        S.vv_error = "Arquivo recusado. Projeto anterior mantido. " + str(exc)


def project():
    d = {f.name: S["vv_" + f.name] for f in fields(BeamPair)}
    for k in ("V", "N"):
        d[k] = force(k)
    for k in ("beam", "support"):
        d[k] = P[d[k]]
    if not S.vv_rear:
        d["stiffener_t"] = 0.0
    if S.vv_cope not in ("Ambas", "Superior"):
        d["cope_top"] = 0.0
    if S.vv_cope not in ("Ambas", "Inferior"):
        d["cope_bottom"] = 0.0
    if S.vv_cope == "Sem recorte":
        d["cope_length"] = 0.0
    return BeamPair(**d)


def num(name, key, low=0.0, help=None):
    return st.number_input(
        name, min_value=low, key="vv_" + key, format="%.2f", help=help
    )


def swap(k):
    # The available data is a material choice for this catalogue family.
    p = P[S["vv_" + k]]
    S["vv_" + k + "_steel"] = (
        "ASTM A36" if p.family in ("VS", "CS", "CVS", "Soldado") else "ASTM A572 Gr.50"
    )
    S.pop("vv_undo", None)


def fit(vals):
    S.vv_undo = {k: S["vv_" + k] for k in vals}
    for k, v in vals.items():
        S["vv_" + k] = v


def undo():
    for k, v in S.pop("vv_undo").items():
        S["vv_" + k] = v


def proposal(c):
    from math import ceil

    l = limits(c)
    low, high = spacing_limits(c)
    if not high:
        return
    # Only offer a checked alternative, without changing grades, welds, cuts or actions.
    ranked = []
    L = float(max(c.fin_length, 5 * ceil(l["fin_min"] / 5)))
    for n in range(2, 13):
        cl = replace(c, n=n, fin_length=L)
        lo, hi = limits(cl)["pitch"]
        for p in [c.pitch, *range(5 * ceil(lo / 5), int(hi) + 1, 5)]:
            if lo <= p <= hi:
                a = replace(cl, pitch=float(p))
                if a == c:
                    return
                ranked.append((abs(c.n - n) * 20 + abs(c.pitch - p), a))
    for _, a in sorted(ranked, key=lambda r: r[0])[:24]:
        if not any(
            i.severity in ("error", "interference", "noncompliance", "extrapolation")
            for i in geometry(a)[0]
        ):
            return {
                k: getattr(a, k)
                for k in ("n", "pitch", "fin_length")
                if getattr(a, k) != getattr(c, k)
            }


def stock(label, key):
    vals = {v: f"{k} · {str(v).replace('.', ',')} mm" for k, v in PLATE_STOCK.items()}
    cur = S["vv_" + key]
    if cur not in vals:
        vals[cur] = f"{cur:g} mm"
    st.selectbox(label, list(vals), key="vv_" + key, format_func=vals.get)


def render():
    initial = "vv_project" not in S
    if initial:
        seed(S.get("_vv_draft", CASES[FIRST]))
    for k in OPT:
        if "vv_" + k in S:
            S["vv_" + k] = S["vv_" + k]
    with st.sidebar:
        st.caption("LRO Ligações · Viga–viga R01")
        st.selectbox("Exemplos viga–viga", list(CASES), key="vv_example")
        st.button(
            "Usar exemplo viga–viga",
            key="vv_load",
            on_click=lambda: seed(CASES[S.vv_example]),
            width="stretch",
        )
        st.file_uploader(
            "Projeto de duas talas viga–viga", type="json", key="vv_upload"
        )
        st.button(
            "Abrir projeto viga–viga", key="vv_open", on_click=upload, width="stretch"
        )
        if "vv_error" in S:
            st.error(S.vv_error)
    anchor = st.empty()
    if initial:
        anchor.html(
            '<div id="vv-start" style="scroll-margin-top:5rem"></div><script>requestAnimationFrame(() => document.getElementById("vv-start")?.scrollIntoView({block:"start"}))</script>',
            unsafe_allow_javascript=True,
        )
    st.title("Viga na alma de viga · duas talas")
    st.caption(
        "Encontro unilateral a 90° · Chapa central soldada à principal · Talas parafusadas · Sem apoio direto"
    )
    st.text_input("Identificação do projeto", key="vv_project")
    left, right = st.columns([1.04, 1.4], gap="large")
    with left:
        st.markdown("**1 · Perfis e esforços de cálculo**")
        for k, label in [("beam", "Viga apoiada"), ("support", "Viga principal")]:
            p = P[
                st.selectbox(label, list(P), key="vv_" + k, on_change=swap, args=(k,))
            ]
            st.caption(
                f"{S['vv_' + k + '_steel']} · d = {mm(p.d)} · alma = {mm(p.tw)} · espaço livre = {mm(p.clear)} mm"
            )
        u = st.radio(
            "Unidade de força",
            list(UNITS),
            key="vv_unit",
            horizontal=True,
            on_change=units,
        )
        a, b = st.columns(2)
        with a:
            num("Cortante V (" + u + ")", "V", None)
        with b:
            num("Axial N (" + u + ")", "N", None)
        st.caption(
            "Ações majoradas no meio da folga. V positivo para cima, N positivo em tração. O momento local é calculado a partir de V."
        )
        st.markdown("**2 · Níveis e recortes**")
        num(
            "Desnível entre topos (mm)",
            "offset",
            None,
            "Positivo quando a apoiada está mais baixa que a principal.",
        )
        st.selectbox(
            "Mesas recortadas na viga apoiada",
            ["Sem recorte", "Superior", "Inferior", "Ambas"],
            key="vv_cope",
        )
        if S.vv_cope != "Sem recorte":
            a, b = st.columns(2)
            with a:
                if S.vv_cope in ("Superior", "Ambas"):
                    num("Altura superior (mm)", "cope_top")
                if S.vv_cope in ("Inferior", "Ambas"):
                    num("Altura inferior (mm)", "cope_bottom")
            with b:
                num("Comprimento (mm)", "cope_length")
                num("Raio (mm)", "cope_r")
        c = project()
        l = limits(c)
        st.caption("Desnível pela altura livre da principal · " + span(*l["offset"]))
        if c.coped:
            r = max(c.beam.tf + c.cope_r, (c.beam.d - c.beam.clear) / 2)
            st.caption(
                "Comprimento mínimo com raio · "
                + mm(inward(l["cope_min"]))
                + " mm. Altura mínima do recorte para remover a mesa e a concordância · "
                + mm(inward(r))
                + " mm. Confira também as folgas da principal."
            )
        st.markdown("**3 · Parafusos por grupo**")
        a, b = st.columns(2)
        with a:
            st.selectbox(
                "Parafuso", [b for b in BOLTS if b != "ASTM A307"], key="vv_bolt"
            )
            st.number_input("Linhas", min_value=2, max_value=12, key="vv_n")
            num("Passo vertical p (mm)", "pitch")
            st.caption(span(*l["pitch"]))
        with b:
            names = {v: k for k, v in DIAMETERS.items()}
            st.selectbox("Diâmetro", list(names), key="vv_db", format_func=names.get)
            num("Borda vertical (mm)", "edge_v")
            st.caption(span(*l["vertical"]))
            num("Borda horizontal (mm)", "edge_x")
            st.caption(span(*l["horizontal"]))
        st.caption(
            "Faixas individuais com as demais entradas fixas. Cada um dos dois grupos transmite V e N integrais em corte duplo."
        )
        st.markdown("**4 · Chapas e soldas**")
        a, b = st.columns(2)
        with a:
            stock("Chapa central", "fin_t")
            num("Comprimento central (mm)", "fin_length")
            st.caption(f"Mínimo de montagem · {mm(inward(l['fin_min']))} mm")
        with b:
            stock("Espessura das talas", "cover_t")
            num("Folga g (mm)", "gap")
        st.caption(
            "Duas talas de "
            + mm(c.hp)
            + " × "
            + mm(c.cover_length)
            + " mm. Altura máxima de montagem de "
            + mm(l["height"])
            + " mm."
        )
        num("Filete duplo da chapa central (mm)", "weld_web")
        st.checkbox("Enrijecedor oposto na principal", key="vv_rear")
        if S.vv_rear:
            stock("Espessura do enrijecedor", "stiffener_t")
            num("Alívio de canto (mm)", "corner_clip")
            num("Filete do enrijecedor na alma e mesas (mm)", "weld_stiffener_column")
            st.caption(
                "A verificação do enrijecedor considera as ações integrais. A alma continua verificada sem redução."
            )
        for title, w, t, ts, length in welds(c):
            st.caption(
                "Filete "
                + title
                + " · "
                + span(
                    fillet_minimum(min(t, ts)),
                    min(t if t < 6.3 else t - 1.5, length / 4),
                )
            )
        if c.N > 0:
            num(
                "Menor distância livre até uma extremidade da principal (mm)",
                "end_distance",
                help="Ao longo da principal, desde o eixo da chapa. Zero indica dado ausente.",
            )
        with st.expander("Acesso, tolerâncias e calços"):
            num("Folga de montagem (mm)", "clearance")
            num("Raio da ferramenta (mm)", "tool_radius")
            st.caption(
                f"Raio adotado · {mm(inward(c.access_radius))} mm. Confirmar o acesso axial para instalação."
            )
            st.selectbox(
                "Ajuste de espessuras",
                ["automatic", "fit"],
                key="vv_shim_mode",
                format_func=lambda k: (
                    "Calços simétricos"
                    if k == "automatic"
                    else "Tolerância de montagem"
                ),
            )
            if c.shim_mode == "fit":
                st.number_input(
                    "Tolerância (mm)",
                    min_value=0.0,
                    max_value=1.0,
                    key="vv_fit_tolerance",
                )
        with st.expander("Materiais e critérios"):
            for k, title in [
                ("beam", "Viga apoiada"),
                ("support", "Viga principal"),
                ("fin", "Chapa central"),
                ("cover", "Talas"),
                ("stiffener", "Enrijecedor"),
            ]:
                if k == "stiffener" and not c.stiffener_t:
                    S.vv_stiffener_steel = S.vv_stiffener_steel
                    continue
                st.selectbox("Aço · " + title, list(STEELS), key="vv_" + k + "_steel")
            num("Resistência do eletrodo (MPa)", "fw")
            st.selectbox(
                "Condição de exposição",
                list(EXPOSURE),
                key="vv_spacing_class",
                format_func=EXPOSURE.get,
            )
            st.checkbox("Rosca no plano de corte", key="vv_threads")
            st.checkbox(
                "Furos com broca, sem acréscimo de 2 mm na dedução líquida",
                key="vv_drilled",
            )
            st.checkbox("Conferir mínimo de 45 kN", key="vv_norm_minimum")
            st.text_area("Observações", key="vv_notes")
    c = project()
    S._vv_draft = c
    S._vv_saved = c.to_dict()
    encoded = json.dumps(S._vv_saved, indent=2, ensure_ascii=False)
    digest = sha256(encoded.encode()).hexdigest()
    r = evaluate(c)
    error = any(i.severity == "error" for i in r.issues)
    with right:
        bad = [
            i
            for i in r.issues
            if i.severity in ("error", "interference", "noncompliance", "extrapolation")
        ]
        if bad:
            st.markdown("**Revisar o detalhamento**")
            for i in bad:
                (st.error if i.severity in ("error", "noncompliance") else st.warning)(
                    i.text
                )
            alt = proposal(c)
            if alt:
                labels = dict(
                    n="linhas", pitch="p (mm)", fin_length="comprimento central (mm)"
                )
                st.info(
                    "Ajuste geométrico disponível · "
                    + ", ".join(labels[k] + " = " + mm(v) for k, v in alt.items())
                    + ". Confira a resistência após aplicar."
                )
                st.button(
                    "Aplicar dimensões e recalcular",
                    key="vv_fit",
                    on_click=fit,
                    args=(alt,),
                )
        if "vv_undo" in S:
            st.button("Desfazer ajuste de dimensões", key="vv_undo_btn", on_click=undo)
        st.markdown("**Resultado local**")
        if (
            error
            or r.conditional_model_failures
            or r.resistance_failures
            or any(i.severity == "noncompliance" for i in bad)
        ):
            st.error(r.status)
        elif bad or any(i.severity == "pending" for i in r.issues):
            st.warning(r.status)
        else:
            st.info(r.status)
        if r.governing:
            st.metric("Maior índice calculado", ratio_text(r.governing.ratio))
            st.caption(r.governing.name + " · " + r.governing.case)
            if r.minimum_factor > 1:
                st.caption(
                    f"Com a resultante de 45 kN · V = {mm(c.V * r.minimum_factor / 1000)} kN e N = {mm(c.N * r.minimum_factor / 1000)} kN."
                )
            st.caption(
                f"Braço até a raiz da chapa · {mm(c.pin_x)} mm. Momento na raiz · {mm(r.geometry['actions']['M'] / 1e6)} kN·m."
            )
            if r.resistance_failures and r.governing not in r.resistance_failures:
                st.error(
                    "Resistência excedida · "
                    + max(r.resistance_failures, key=lambda x: x.ratio).name
                )
        for i in r.issues:
            if i.severity == "pending":
                st.warning(i.text)
        if not error:
            st.image(image_bytes(c), width="stretch")
            st.caption(
                "Use a tela cheia para conferir as cotas. A folga g separa a chapa central da viga apoiada."
            )
            if c.shim_each:
                st.info(
                    f"Dois calços de {mm(c.shim_each)} mm no lado da {c.shim_side}."
                )
        st.markdown("**Projeto e memória de cálculo**")
        if not error:
            a, b = st.columns(2)
            a.download_button(
                "Baixar projeto JSON",
                encoded,
                "Tala_dupla_VV.json",
                "application/json",
                width="stretch",
            )
            b.download_button(
                "Baixar desenho SVG",
                image_bytes(c, "svg"),
                "Tala_dupla_VV.svg",
                "image/svg+xml",
                width="stretch",
            )
        if r.checks and not error and not r.numeric_failures:
            detail = st.checkbox("Memória detalhada com equações", key="vv_detail")
            if st.button("Gerar memória de viga–viga", key="vv_generate"):
                S.vv_word = (digest, detail, create_report(c, r, detail))
            if "vv_word" in S and S.vv_word[:2] == (digest, detail):
                st.download_button(
                    "Baixar memória Word",
                    S.vv_word[2],
                    "Tala_dupla_VV_"
                    + ("detalhada" if detail else "resumida")
                    + ".docx",
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                )
        else:
            st.caption(
                "Corrija a geometria e informe ao menos um esforço não nulo para exportar a memória."
            )
        for i in r.issues:
            if i.severity == "excluded":
                st.caption(i.text)
        st.caption(ASSEMBLY_NOTE)
    if r.checks and not error:
        st.subheader("Verificações por componente")
        actual = {x.id: x for x in r.actual}
        df = pd.DataFrame(
            [
                {
                    "Componente": x.name,
                    "η de entrada": ratio_text(actual[x.id].ratio),
                    "η final": ratio_text(x.ratio),
                    "Resultado": x.outcome,
                }
                for x in sorted(r.checks, key=lambda x: -x.ratio)
            ]
        )
        st.dataframe(df, width="stretch", hide_index=True)
        with st.expander("Forças de cálculo por parafuso e equilíbrio"):
            for name, title in [("fin", "Chapa central"), ("beam", "Viga apoiada")]:
                g = r.geometry["actions"]["bolt_groups"][name]
                st.write(title + " · M = " + mm(g["moment"] / 1e6) + " kN·m")
                st.dataframe(
                    pd.DataFrame(
                        [
                            {
                                "Linha de baixo para cima": i + 1,
                                "Fx (kN)": x / 1000,
                                "Fy (kN)": y / 1000,
                                "Resultante (kN)": hypot(x, y) / 1000,
                            }
                            for i, (x, y) in enumerate(g["forces"])
                        ]
                    ).round(3),
                    hide_index=True,
                )
        with st.expander("Equações, substituições e referências"):
            for x in r.checks:
                st.markdown("**" + x.name + "**")
                st.code(x.equation, language=None, wrap_lines=True)
                st.write(x.substitution)
                st.caption(x.variables + " · " + x.reference)

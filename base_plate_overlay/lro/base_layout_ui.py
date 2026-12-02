"""Edit a full physical base assembly with external, internal or mixed anchor rows."""

from dataclasses import asdict, replace
from hashlib import sha256
import json

import streamlit as st

from .base_mef_result import render_result
from .base_stiffeners import FAMILY_FIELDS, LAYOUTS, closest_washer_to_weld
from .base_stiffeners_drawing import image_bytes
from .models import KGF, STEELS
from tools.base_cfe.current import read_project


def render(example):
    st.header("Montagem da placa de base por gabarito")
    uploaded = st.file_uploader(
        "Abrir montagem física (.json)", type=["json"], key="mef_layout_file"
    )
    if uploaded is None:
        if st.button("Abrir exemplo com seis chumbadores e seis nervuras"):
            st.session_state["mef_use_example"] = True
        if not st.session_state.get("mef_use_example"):
            return
        raw = example.read_bytes()
        st.caption(
            "Exemplo numérico de coluna I soldada de 80 × 60 mm. As dimensões das ferragens são do ensaio."
        )
    else:
        raw = uploaded.getvalue()
    try:
        case, mounting = read_project(json.loads(raw))
    except (ValueError, TypeError, KeyError) as exc:
        st.error("Não foi possível abrir a montagem. " + str(exc))
        return
    prefix = "mef_" + sha256(raw).hexdigest()[:12] + "_"

    def number(container, label, key, value, *, unit=1.0, precision="%.2f"):
        shown = float(value / unit)
        actual = container.number_input(
            label, value=shown, format=precision, key=prefix + key
        )
        return value if actual == shown else actual * unit

    def select(container, label, key, options, current, labels=None):
        keys = list(options)
        return container.selectbox(
            label,
            keys,
            index=keys.index(current),
            key=prefix + key,
            format_func=(labels.__getitem__ if labels else str),
        )

    st.caption(
        f"Pilar {case.column.name} · d = {case.column.d:g} mm · bf = {case.column.bf:g} mm · tw = {case.column.tw:g} mm · tf = {case.column.tf:g} mm"
    )
    x, y, z = st.columns(3)
    name = st.text_input(
        "Identificação da montagem", case.base.project, key=prefix + "project"
    )
    base = dict(
        project=name,
        N=number(
            x, "Normal de cálculo (kN, compressão positiva)", "N", case.N, unit=1000
        ),
        M=number(y, "Momento de cálculo (kgf·m)", "M", case.M, unit=1000 * KGF),
        V=number(z, "Cortante de cálculo (kN)", "V", case.V, unit=1000),
    )
    geometry = {}
    x, y, z = st.columns(3)
    geometry["plate_length"] = number(x, "Comprimento da placa (mm)", "L", case.L)
    geometry["plate_width"] = number(y, "Largura da placa (mm)", "B", case.B)
    base["tp"] = number(z, "Espessura da placa (mm)", "tp", case.tp)
    layouts = {
        "external": "Linhas externas",
        "internal": "Entre as mesas",
        "mixed": "Linhas externas e entre as mesas",
    }
    layout = select(
        st, "Posição dos chumbadores", "layout", layouts, case.anchor_layout, layouts
    )
    geometry["anchor_layout"] = layout
    if layout in ("external", "mixed"):
        x, y, z = st.columns(3)
        geometry.update(
            external_per_row=select(
                x,
                "Chumbadores por linha externa",
                "external_per_row",
                (2, 3, 4),
                case.external_per_row or 2,
            ),
            external_offset=number(
                y,
                "Eixo do pilar à linha externa (mm)",
                "external_offset",
                case.external_offset,
            ),
            external_pitch=number(
                z, "Passo na linha externa (mm)", "external_pitch", case.external_pitch
            ),
        )
    if layout in ("internal", "mixed"):
        x, y, z = st.columns(3)
        geometry.update(
            internal_rows=select(
                x,
                "Posições internas ao longo de x",
                "internal_rows",
                (1, 2, 3, 4),
                case.internal_rows or 1,
            ),
            internal_pitch=number(
                y, "Passo interno em x (mm)", "internal_pitch", case.internal_pitch
            ),
            internal_gauge=number(
                z,
                "Distância entre hastes em y (mm)",
                "internal_gauge",
                case.internal_gauge,
            ),
        )
    detail = select(
        st, "Enrijecedores", "detail", LAYOUTS, case.stiffener_detail, LAYOUTS
    )
    base["stiffener_detail"] = detail
    if detail != "none":
        x, y, z = st.columns(3)
        base["rib_fillet_leg"] = number(
            x, "Perna dos dois filetes contínuos (mm)", "leg", case.rib_fillet_leg or 0
        )
        grades = [k for k, item in STEELS.items() if item.plate_allowed]
        base["rib_steel"] = select(
            y,
            "Aço das nervuras",
            "grade",
            [None, *grades],
            case.rib_steel,
            {None: "A especificar", **{k: k for k in grades}},
        )
        fw = number(
            z, "Resistência do metal de solda, fw (MPa)", "fw", case.rib_weld_fu or 0
        )
        base["rib_weld_fu"] = fw or None
        for family, label in (("web", "alma"), ("flange", "mesa")):
            if detail not in (family, "both"):
                continue
            columns = st.columns(3)
            for key, column, title in zip(
                FAMILY_FIELDS[family], columns, ("Espessura", "Altura", "Trecho reto")
            ):
                base[key] = number(
                    column,
                    title + " da nervura de " + label + " (mm)",
                    key,
                    getattr(case, key),
                )
    with st.expander("Ferragens e apoio"):
        x, y, z = st.columns(3)
        base["anchor_washer_side"] = number(
            x, "Lado da arruela (mm)", "washer_side", case.anchor_washer_side
        )
        base["anchor_washer_t"] = number(
            y, "Espessura da arruela (mm)", "washer_t", case.anchor_washer_t
        )
        base["grout_t"] = number(z, "Espessura do grout (mm)", "grout_t", case.grout_t)
        x, y, z = st.columns(3)
        hw = dict(
            lower_nut_diameter=number(
                x,
                "Diâmetro de apoio da porca inferior (mm)",
                "lower_d",
                mounting.lower_nut_diameter,
            ),
            lower_nut_height=number(
                y, "Altura da porca inferior (mm)", "lower_h", mounting.lower_nut_height
            ),
            washer_hole=number(
                z, "Furo da arruela (mm)", "washer_hole", mounting.washer_hole
            ),
        )
        x, y, z = st.columns(3)
        hw["nut_bearing_area"] = number(
            x,
            "Área de apoio da porca superior (mm²)",
            "nut_a",
            mounting.nut_bearing_area,
        )
        hw["nut_height"] = number(
            y, "Altura da porca superior (mm)", "nut_h", mounting.nut_height
        )
        geometry["rod_pitch_diameter"] = number(
            z,
            "Diâmetro da haste no modelo elástico (mm)",
            "pitch_d",
            case.rod_pitch_diameter,
        )
        hw["hardware_reference"] = st.text_area(
            "Referência das ferragens",
            mounting.hardware_reference,
            key=prefix + "hw_source",
        )
        st.caption(
            f"Diâmetro nominal da haste {case.db:g} mm · furo físico da placa {case.plate_hole:g} mm"
        )
    case = replace(case, base=replace(case.base, **base), **geometry)
    mounting = replace(mounting, grout_length=case.L, grout_width=case.B, **hw)
    project = dict(input=case.to_dict(), assembly=asdict(mounting))
    st.dataframe(
        [
            {"Haste": f"A{i}", "x (mm)": xx, "y (mm)": yy}
            for i, (xx, yy) in enumerate(case.anchor_coordinates, 1)
        ],
        hide_index=True,
    )
    errors = case.validate()
    try:
        mounting.validate(case)
    except ValueError as exc:
        errors.append(str(exc))
    for warning in errors:
        st.warning(warning)
    if case.L > 0 and case.B > 0 and case.rib_fillet_leg is not None:
        st.image(image_bytes(case, "png"), use_container_width=True)
        gap = closest_washer_to_weld(case)
        if gap is not None:
            message = f"Folga mínima entre arruela e filete {gap[0]:.2f} mm · {gap[1]} / A{gap[2]}."
            (st.warning if gap[0] < 0 else st.caption)(message)
    st.download_button(
        "Baixar montagem física (.json)",
        json.dumps(project, ensure_ascii=False, indent=2),
        "Montagem_placa_de_base.json",
        "application/json",
    )
    if not errors and mounting.shear_path == "anchor_bearing" and detail != "none":
        render_result(project, "mef_layout_result")

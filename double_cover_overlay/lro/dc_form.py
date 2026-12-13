"""Field-level feedback for the two-cover connection."""

import streamlit as st
from .dc_guidance import EDGE, compatible_stock, guide, inward, mm, span, trial_layout

LAYOUT = {
    "n": "linhas",
    "pitch": "p",
    "edge_v": "eᵥ",
    "edge_x": "e",
    "root_height": "H",
}


def apply_layout(values):
    # A deliberate click only edits the dimensions listed above the button.
    st.session_state["_dc_previous_layout"] = {
        k: st.session_state["dc_" + k] for k in values
    }
    for k, v in values.items():
        st.session_state["dc_" + k] = v
    st.session_state.pop("dc_report", None)


def undo_layout():
    for k, v in st.session_state.pop("_dc_previous_layout", {}).items():
        st.session_state["dc_" + k] = v
    st.session_state.pop("dc_report", None)


def field_guidance(c, r, slots):
    """Fill placeholders after all inputs, so every interval uses the current project."""
    if any(i.origin in ("numeric", "data") and i.severity == "error" for i in r.issues):
        return
    if min(c.projection, c.stiffener_span, c.beam.clear) <= 0:
        return
    g = guide(c)
    v = ", ".join(str(n) for n in g["lines"])
    slots["n"].caption("Pela altura e acesso · " + (v or "rever passo e bordas"))
    slots["pitch"].caption("Com estas linhas e bordas · " + span(*g["pitch"]))
    slots["edge_v"].caption("Com o passo atual · " + span(*g["vertical"]))
    slots["edge_x"].caption("Borda e montagem · " + span(*g["horizontal"]))
    pmin, pmax = g["step"]
    upper = (
        "máximo a confirmar"
        if pmax is None
        else "máximo de " + mm(inward(pmax, False)) + " mm"
    )
    slots["spacing"].caption(
        f"Passo vertical pela NBR 8800, itens 6.3.9 e 6.3.10 · mínimo de {mm(inward(pmin))} mm, "
        f"preferência a partir de {mm(inward(3 * c.db))} mm e {upper}. Entre grupos, 2e + g = {mm(2 * c.edge_x + c.gap)} mm."
    )
    stock = compatible_stock(c)
    msg = (
        "Opção de estoque mais próxima para os filetes e calços escolhidos · " + stock
        if stock
        else "Nenhuma espessura de estoque compatível com os filetes e calços escolhidos."
    )
    slots["stock"].caption(
        "Alma da viga · "
        + mm(c.beam.tw)
        + " mm. "
        + msg
        + " Verifique a resistência da nervura."
    )
    slots["gap"].caption(
        "Mínimo pelo espaçamento entre furos e acesso radial · "
        + mm(inward(g["gap"]))
        + " mm. Conferir também as tolerâncias de montagem."
    )
    root = "Mínimo de montagem · " + mm(inward(g["rootmin"])) + " mm."
    if g["rootmax"] is not None:
        root += (
            " Com o critério conservador junto aos horizontais soldados, H até "
            + mm(inward(g["rootmax"], False))
            + " mm."
        )
    slots["root"].caption(root)
    slots["clip"].caption(
        "Alívio pela concordância, solda e geometria do modelo · " + span(*g["clip"])
    )
    slots["radius"].caption(
        "Mínimo de referência da ferragem · "
        + mm(inward(c.hardware_radius))
        + " mm. Vale o maior entre esse raio e o da ferramenta, considerando cabeça e porca pesadas e arruela F436."
    )
    if "tool" in slots and r.geometry.get("tool_available") is not None:
        slots["tool"].caption(
            "Espaço disponível por lado · "
            + mm(inward(r.geometry["tool_available"], False))
            + " mm."
        )
    for i, limits in enumerate(g["welds"]):
        interval = span(*limits)
        if interval.startswith("Sem"):
            interval += (
                " para filete convencional. Reveja as espessuras e o comprimento útil."
            )
        slots["w" + str(i)].caption(
            interval + (" · alma e mesa em conjunto" if i == 2 else "")
        )
    with slots["overview"].container():
        st.caption(
            "Tala de "
            + mm(c.hp)
            + " × "
            + mm(c.cover_length)
            + " mm (altura × comprimento). "
            "Faixa de altura · " + span(*g["height"]) + "."
        )
        st.caption(
            "Cada faixa mantém as demais entradas fixas. O mínimo de altura de meia viga é uma premissa "
            "do modelo. Os limites de montagem incluem as folgas informadas."
        )
        if "_dc_previous_layout" in st.session_state:
            st.button(
                "Desfazer ajuste de dimensões", key="dc_undo_fit", on_click=undo_layout
            )
        if c.extension or not any(
            i.severity in ("error", "interference", "extrapolation", "noncompliance")
            or i.origin == "rib_end_distance"
            for i in r.issues
        ):
            return
        trial = trial_layout(c)
        if trial:
            values = {
                k: getattr(trial, k)
                for k in LAYOUT
                if getattr(trial, k) != getattr(c, k)
            }
            changes = [
                f"{val} linhas" if key == "n" else f"{LAYOUT[key]} = {mm(val)} mm"
                for key, val in values.items()
            ]
            st.info(
                "Sugestão de montagem · "
                + ", ".join(changes)
                + ". Confira a resistência após o ajuste."
            )
            st.button(
                "Aplicar dimensões e recalcular",
                key="dc_fit",
                on_click=apply_layout,
                args=(values,),
            )
        elif c.beam.clear - 2 * c.clearance < pmin + 2 * EDGE[c.db]:
            st.warning(
                "Nem duas linhas com as bordas da Tabela 16 cabem no vão livre da viga com a folga escolhida. "
                "Reveja perfil, diâmetro ou folga."
            )
        else:
            st.caption(
                "Nenhum ajuste conjunto encontrado na busca de montagem. Confira também chapas, filetes e ferramenta."
            )

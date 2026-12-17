"""Round trip between the four base plate forms in a single Streamlit session."""

from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_base_cards_independent_inputs_and_navigation():
    app = AppTest.from_file(
        str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=75
    ).run()
    cases = [
        ("base_plate_pinned", "p2a_axial", -35.0),
        ("base_w_uniaxial", "u1_axial", 250.0),
        ("base_w_biaxial", "w250_LivreN", 120.0),
        ("base_plate_w_analytical", "baw_N", 56.0),
    ]
    for edit in (True, False):
        for card, key, value in cases:
            assert not app.exception and not app.error
            app.button(key="nav_guide_card_" + card).click().run()
            assert not app.exception and not app.error
            if edit:
                app.number_input(key=key).set_value(value).run()
            assert app.number_input(key=key).value == value
            assert not app.error and not app.exception
            assert app.get("download_button")
            app.button(key="nav_guide_back_catalogue").click().run()
    assert "nav_guide_card_base_plate_fixed" not in {b.key for b in app.button}
    assert app.button(key="nav_guide_card_base_plate_channel")


def test_retired_base_hidden_in_all_navigation_and_old_sessions():
    root = Path(__file__).resolve().parents[1]
    retired = "Placa de base · engastada"
    for route in (retired, "Placa de base · Tipo 1"):
        app = AppTest.from_file(str(root / "app.py"), default_timeout=75)
        app.session_state["connection_family"] = route
        app.session_state["nav_guide_candidate"] = "base_plate_fixed"
        app.run()
        assert not app.error and not app.exception
        assert app.selectbox(key="connection_family").value == "Catálogo"
        assert app.selectbox(key="nav_guide_candidate").value == "none"
        assert all(not label.startswith(retired) for key in ("connection_family", "nav_guide_candidate")
                   for label in app.selectbox(key=key).options)
    from lro.catalogue_ui import catalogue_assets, open_catalogue_card, search_catalogue
    from lro.guided_selection import open_family, search_families

    expected = {"base_plate_pinned", "base_plate_channel", "base_plate_w_analytical",
                "base_w_uniaxial", "base_w_biaxial"}
    assert {x.id for x in search_catalogue(group="bases")} == expected
    assert {x.id for x in search_families("base_plate")} == expected
    assert "base_plate_fixed" not in catalogue_assets()
    assert not search_catalogue(query="versão anterior")
    stale = {"nav_guide_candidate": "base_plate_fixed", "connection_family": "Catálogo"}
    assert not open_family(stale) and not open_catalogue_card(stale, "base_plate_fixed")
    assert stale["connection_family"] == "Catálogo"
    app.button(key="nav_guide_card_base_w_uniaxial").click().run()
    app.toggle(key="nav_guide_catalog_enabled").set_value(False).run()
    assert not app.exception and not app.error
    choices = app.selectbox(key="nav_guide_candidate").options
    assert "Base W · eixo forte · NBR 8800" in choices
    assert not any(label.startswith(retired) for label in choices)

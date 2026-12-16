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
    assert app.button(key="nav_guide_card_base_plate_fixed")
    assert app.button(key="nav_guide_card_base_plate_channel")

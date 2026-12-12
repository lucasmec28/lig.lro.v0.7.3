"""Use the same verified sources as the Streamlit checkout, including on collection."""
from pathlib import Path
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[2] / "app.py"
startup = AppTest.from_file(str(APP), default_timeout=60).run()
if startup.exception or startup.error:
    raise RuntimeError([item.value for item in [*startup.exception, *startup.error]])

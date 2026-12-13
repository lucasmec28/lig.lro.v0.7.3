"""Word exports retain controlling checks, application limits and assembly data."""

from dataclasses import replace
from io import BytesIO

from docx import Document
import pytest

from lro import double_cover as dc
from lro.double_cover_report import create_report

BASE = dc.presets()[dc.INITIAL_PRESET]


def rendered(connection, detailed=False):
    # Deliberately pass a stale result. The report must recalculate its own case.
    doc = Document(BytesIO(create_report(connection, dc.evaluate(BASE), detailed)))
    section = doc.sections[0]
    assert ("MEMÓRIA DETALHADA" if detailed else "MEMÓRIA RESUMIDA") in (
        section.header.paragraphs[0].text
    )
    for field in ("PAGE", "NUMPAGES"):
        assert f'w:instr="{field}"' in section.footer._element.xml
    text = " ".join(doc.element.body.xpath(".//w:t/text()"))
    assert text.count(dc.ASSEMBLY_NOTE) == 1
    assert "fora do aplicativo" in dc.ASSEMBLY_NOTE
    for legacy_label in (
        "Giro requerido",
        "Giro até o plano frontal",
        "Rotação e rigidez",
        "Rigidez relativa",
        "mrad",
    ):
        assert legacy_label not in text
    return text


@pytest.mark.parametrize("detailed", [False, True])
def test_word_flags_access_before_geometry_and_preserves_signed_inputs(detailed):
    c = replace(
        BASE,
        V=-125000.0,
        N=-36000.0,
        tool_depth=108.0,
        threads=False,
        spacing_class="b",
        # Legacy projects may carry old rotation fields. They cannot govern a report.
        rotation_mrad=40.0,
        capacity_mrad=1.0,
        stiffness_ratio=2.0,
    )
    text = rendered(c, detailed)
    assert text.index("Acesso axial insuficiente") < text.index("Geometria e materiais")
    assert "V positivo para cima" in text
    assert "-125,00" in text and "-36,00" in text and "Mínimo de 45 kN" not in text
    assert "sem rosca" in text and "Máximo de 91,00 mm" in text
    assert "Espaço axial disponível" in text and "Necessário 108 mm" in text
    assert ("Equações e substituições" in text) is detailed
    assert "estabilidade de referência da barra bruta" in text
    assert ("estabilidade e interação" in text) is detailed


def test_word_summary_distinguishes_external_scope_and_comparison():
    legacy = next(c for c in dc.presets().values() if c.extension > 0)
    c = replace(legacy, spacing_class="other", norm_minimum=False)
    text = rendered(c)
    assert "Modo de comparação" in text and "V positivo para baixo" in text
    assert "Conferir o passo máximo" in text
    assert "Equilíbrio na face da alma da coluna" not in text


def test_word_short_weld_and_missing_assembly_data():
    text = rendered(replace(BASE, corner_clip=45.0))
    assert "Atende (w ≤ L/4)" in text
    assert "Falta informar o espaço" in text
    assert "Mínimo de 45 kN" in text
    assert "Nervura junto à solda" in text

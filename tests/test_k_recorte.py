"""Verificação independente do estudo de K. Não muda os parâmetros do aplicativo."""

from math import inf, pi, tan
import pytest
from scipy.optimize import brentq
from estudos.k_recorte import k_local, app_reference, scenarios, BOLT_X


@pytest.mark.parametrize(
    "kwargs,expected",
    [
        ({}, 2.0),
        (dict(root=0, end=inf), 1.0),
        (dict(end=inf), pi / brentq(lambda x: tan(x) - x, 3.15, 4.7)),
        (dict(end=inf, tip_rotation=inf), 0.5),
        (dict(bolts=(0.5,)), 1.0),
    ],
)
def test_exact(kwargs, expected):
    assert k_local(**kwargs) == pytest.approx(expected, abs=2e-6)


@pytest.mark.parametrize("root", [1.0, 3.0, 10.0, 50.0])
def test_rotational_spring(root):
    u = brentq(lambda x: x * tan(x) - root, 0.0, pi / 2 - 1e-8)
    assert k_local(root=root) == pytest.approx(pi / u, abs=2e-6)


def test_distributed_and_flexible():
    assert k_local(bolts=BOLT_X) < 2 < k_local(root=10)
    assert k_local(bolts=BOLT_X, group=1) < k_local(bolts=BOLT_X)
    for _, kwargs in scenarios():
        assert k_local(n=23, **kwargs) == pytest.approx(
            k_local(n=46, **kwargs), abs=5e-6
        )
    for kwargs in [
        dict(root=0),
        dict(root=-1),
        dict(root_trans=0),
        dict(bolts=(0,)),
        dict(group=1),
    ]:
        with pytest.raises(ValueError):
            k_local(**kwargs)


def test_integrated_app_reference():
    from pathlib import Path
    from dataclasses import replace
    from streamlit.testing.v1 import AppTest

    a = AppTest.from_file(
        str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=60
    ).run()
    assert not a.exception and not a.error
    from lro.w_brace_gusset import demo, evaluate

    c = replace(
        demo(),
        brace="W 200 x 52,0 (H)",
        column="W 460 x 60,0",
        theta=54.0,
        pitch=70.0,
        compression_N=45000.0,
        tension_N=0.0,
    )
    for k in (1.0, 1.5, 2.0, 2.1, 2.2, 2.4, 2.5, 3.0):
        r = evaluate(
            replace(c, stability_mode="k_l", K_brace=k, stability_source="Estudo local")
        )
        assert not r["errors"]
        assert r["details"]["stability"]["gusset"]["K"] == 1.2
        row = next(
            v
            for v in r["checks"]
            if v["group"] == "Diagonal recortada" and "buckling" in v
        )
        assert (
            row["buckling"]["Ne"] / 1000,
            row["capacity"] / 1000,
            row["utilization"],
        ) == pytest.approx(app_reference(k))

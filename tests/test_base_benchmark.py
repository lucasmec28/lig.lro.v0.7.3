"""Unit/provenance checks, not qualification of a connection model."""
from dataclasses import replace
import importlib.util
import math
import os
from pathlib import Path
import sys
from zipfile import ZipFile

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('base_benchmark', ROOT/'tools/base_benchmark.py')
b = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = b
spec.loader.exec_module(b)


def curve(response='tension_per_rod'):
    # Synthetic numbers, not experimental input or a simulated connection.
    return b.Curve(1, 'synthetic', 'synthetic.xlsx', 'synthetic', response, tuple(
        b.Point(r, b.Cell('D'+str(r), m, None), b.Cell('E'+str(r), m*.11, '=D*0.11'),
                b.Cell('F'+str(r), f, None), b.Cell('G'+str(r), f*4.4482, '=F*4.4482'))
        for r,m,f in [(6,0.,0.), (7,100.,2.), (8,200.,4.)]))


def selection(**kw):
    return curve().values(basis='original_imperial', rows=[6,7,8],
                          branch_reference='Synthetic linear test', **kw)


def test_exact_physical_unit_definitions_and_no_automatic_basis():
    assert b.KIP_N == pytest.approx(4448.2216152605)
    assert b.KIP_IN_NMM/1e6 == pytest.approx(.1129848290276167)
    assert 4.42*b.KSI_MPA == pytest.approx(30.4748272358)
    with pytest.raises(ValueError, match='unidades'):
        curve().values(basis=None, rows=[6,7], branch_reference='Synthetic')
    original = selection()
    provided = curve().values(basis='provided_si', rows=[6,7,8], branch_reference='Synthetic')
    assert original['points'][1]['moment_Nmm'] == pytest.approx(11298482.90276167)
    assert provided['points'][1]['moment_Nmm'] == 11000000.
    assert original['points'][1]['response'] == pytest.approx(8896.443230521)
    assert provided['points'][1]['response'] == 8896.4
    assert original['response_quantity'] == 'tension_per_rod'
    assert original['points'][1]['moment_cell'] == 'D7'
    assert provided['points'][1]['moment_cell'] == 'E7'


@pytest.mark.parametrize('rows', [[], [7,6], [6,6], [6,True], [6,99]])
def test_no_silent_sorting_duplicates_or_nonexistent_points(rows):
    with pytest.raises(ValueError):
        curve().values(basis='original_imperial', rows=rows, branch_reference='Synthetic')


def test_elastic_selection_requires_provenance_and_monotonic_load():
    with pytest.raises(ValueError, match='trecho elástico'):
        curve().values(basis='original_imperial', rows=[6,7], branch_reference='')
    c = curve()
    c = replace(c, points=c.points[:2]+(replace(c.points[2], moment_imperial=b.Cell('D8',50.,None)),))
    with pytest.raises(ValueError, match='reordenado'):
        c.values(basis='original_imperial', rows=[6,7,8], branch_reference='Synthetic')


def test_column_drift_is_not_assumed_to_be_rotation_or_displacement():
    c = curve('column_drift')
    common = dict(basis='original_imperial', rows=[6,7,8], branch_reference='Synthetic percent source')
    with pytest.raises(ValueError, match='unidade'):
        c.values(**common)
    with pytest.raises(ValueError, match='Altura'):
        c.values(**common, drift_unit='percent')
    result = c.values(**common, drift_unit='percent', height_mm=2349.5)
    assert result['points'][1]['response'] == pytest.approx(46.99)
    assert result['response_quantity'] == 'load_point_displacement'
    assert result['response_unit'] == 'mm'


def test_interpolate_predictions_only_and_no_approval_from_agreement():
    source = selection()
    x = [p['moment_Nmm'] for p in source['points']]
    y = [p['response'] for p in source['points']]
    result = b.compare_curve(source, [x[0],x[-1]], [y[0],y[-1]])
    assert result['max_absolute_error'] == pytest.approx(0)
    assert result['acceptance_criterion'] is None
    assert result['qualifies_base_connection'] is False
    assert result['points'][0]['percent_error'] is None
    assert [p['row'] for p in result['points']] == [6,7,8]
    with pytest.raises(ValueError, match='extrapolação'):
        b.compare_curve(source, [x[1],x[-1]], [y[1],y[-1]])
    with pytest.raises(ValueError, match='crescentes'):
        b.compare_curve(source, [x[0],x[-1],x[1]], y)
    with pytest.raises(ValueError, match='finito'):
        b.compare_curve(source, x, [0.,math.nan,1.])


@pytest.fixture(scope='module')
def received():
    source = os.environ.get('LRO_BASE_BENCHMARK_ZIP')
    if not source:
        pytest.skip('External experimental ZIP not distributed with application.')
    return b.read_archive(Path(source))


def test_real_archive_hash_seven_specimens_and_fifteen_independent_curves(received):
    assert received['matches_received_archive']
    assert len(received['metadata']) == 7
    assert len(received['curves']) == 15
    assert {c.test for c in received['curves']} == set(range(1,8))


def test_real_test3_never_borrows_drift_abscissae(received):
    curves = {c.name:c for c in received['curves'] if c.test == 3}
    assert curves['drift'].points[1].moment_imperial.value == -.008174349
    assert curves['inner'].points[1].moment_imperial.value == 248.72762
    assert curves['outer'].points[1].moment_imperial.value == 254.26459
    assert curves['inner'].points[1].response_original.value == 2.2115054
    assert curves['outer'].points[1].response_original.value == 6.621903
    assert len(curves['inner'].points) == 13
    assert len(curves['outer'].points) == 14


def test_real_drift_unit_is_declared_by_linked_chart_and_missing_forces_stay_missing(received):
    for c in received['curves']:
        if c.response == 'column_drift':
            assert c.declared_drift_unit == 'percent'
            assert 'xl/charts/chart2.xml' in c.drift_unit_source
            with pytest.raises(ValueError, match='conflita'):
                c.values(basis='original_imperial', rows=[6], branch_reference='Synthetic check',
                         drift_unit='ratio', height_mm=2349.5)
    c = next(c for c in received['curves'] if c.test==4 and c.name=='rod')
    assert c.unavailable_response_rows == (22,23,24,25,26,27)
    with pytest.raises(ValueError, match='sem pontos'):
        c.values(basis='original_imperial', rows=[22], branch_reference='Synthetic check')


def test_real_units_audit_preserves_formulas_and_decision_pending(received):
    report = b.audit(received)
    assert report['unit_basis'] is None
    assert report['qualifies_base_connection'] is False
    first = report['curves'][0]['max_unit_differences']['moment_kNm']
    assert first['percent_difference'] == pytest.approx(-2.64179379, rel=1e-6)
    assert first['formula'].endswith('*0.11')
    c = next(c for c in received['curves'] if c.test==1 and c.name=='rod')
    assert c.points[1].response_original.value == 3.39419
    assert c.points[1].response_si.value == pytest.approx(15.098035958)
    m4 = next(m for m in received['metadata'] if m['test']==4)['text']
    assert '4.42' in m4 and '29.2' in m4


def test_archive_paths_are_never_extracted(tmp_path):
    zpath = tmp_path/'hostile.zip'
    with ZipFile(zpath,'w') as z:
        z.writestr('../escaped.txt','not an experiment')
    with pytest.raises(ValueError, match='Conteúdo'):
        b.read_archive(zpath)
    assert not (tmp_path.parent/'escaped.txt').exists()

"""Reviewable brief reports must not hide failed branches or stale inputs."""
from dataclasses import replace
from io import BytesIO
from pathlib import Path
import sys
import tempfile
import zipfile
import pytest
from docx import Document

ROOT=Path(__file__).resolve().parents[1]
TEMP=tempfile.TemporaryDirectory(prefix='test_ep_moment_')
for archive in ('codigo_lro.zip','dg39_candidate.zip'):
    with zipfile.ZipFile(ROOT/archive) as z:z.extractall(TEMP.name)
sys.path.insert(0,TEMP.name)
from lro.end_plate import presets,evaluate
from lro.end_plate_report import create_report
from lro.end_plate_moment_summary import component_summary,GROUPS

CASES=[c for c in presets().values() if c.kind=='moment']

@pytest.mark.parametrize('c',CASES,ids=lambda c:c.variant+'_'+c.layout)
def test_brief_is_two_tables_and_does_not_drop_components(c):
    r=evaluate(c)
    doc=Document(BytesIO(create_report(c,r,False)))
    assert len(doc.tables)==2
    assert len(doc.tables[1].rows)==len(component_summary(r))+1
    covered={i for ids in GROUPS.values() for i in ids}
    assert all(q.id in covered for q in r.checks)
    text=' '.join(p.text for p in doc.paragraphs)
    assert r.status in text and 'SHA-256' in text
    assert not doc.inline_shapes
    assert '25/11/2024' in text

def test_failed_companion_case_cannot_hide_behind_finite_envelope():
    r=evaluate(CASES[0]);row=next(q for q in r.actual if q.id=='ep_bolt_shear')
    broken=replace(row,demand=1.,resistance=float('nan'),case='Outro caso')
    r.actual.append(broken)
    selected=next(q for q in component_summary(r) if q.id.startswith('ep_bolt_'))
    assert selected.case=='Outro caso' and not selected.numerically_valid

def test_passing_unqualified_branch_not_replaced_with_qualified_branch():
    r=evaluate(CASES[0])
    r.actual=[replace(q,no_prying_qualified=False) if q.id=='ep_bolt_tension' else q for q in r.actual]
    selected=next(q for q in component_summary(r) if q.id.startswith('ep_bolt_'))
    assert selected.id=='ep_bolt_tension' and not selected.no_prying_qualified

def test_report_recomputes_and_does_not_approve_stale_small_load():
    c=CASES[0];old=evaluate(c)
    changed=replace(c,M=c.M*20.,norm_minimum=False)
    d=Document(BytesIO(create_report(changed,old,False)))
    assert evaluate(changed).status=='NÃO ATENDE'
    assert 'NÃO ATENDE' in ' '.join(p.text for p in d.paragraphs)
    assert 'Não atende' in ' '.join(cell.text for row in d.tables[1].rows for cell in row.cells)

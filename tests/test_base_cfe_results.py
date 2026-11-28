"""Result-file interpretation safeguards; these are not resistance checks."""
from pathlib import Path
import sys
import numpy as np
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.base_cfe.results import dat_nodal,frd_nodal,resultant


def test_resultant_preserves_signed_force_couple_and_reference_point():
    # A known force couple: +100 N at x=-20, -100 N at x=+20 gives My=4000.
    points={1:np.array([-20.,0.,10.]),2:np.array([20.,0.,10.]),3:np.array([0.,0.,30.])}
    forces={1:np.array([0.,0.,100.]),2:np.array([0.,0.,-100.]),3:np.array([50.,0.,0.])}
    r=resultant([1,2,3,1],forces,points,origin=(0.,0.,10.))
    assert r['force_N']==pytest.approx([50.,0.,0.])
    assert r['moment_Nmm']==pytest.approx([0.,5000.,0.])


def test_dat_reads_final_nodal_table_not_total_or_earlier_increment(tmp_path):
    p=tmp_path/'model.dat'
    p.write_text('forces (fx,fy,fz) for set FIXED and time .25\n\n1 0 0 250\n\n'
                 'total force (fx,fy,fz) for set FIXED\n\n0 0 250\n\n'
                 'forces (fx,fy,fz) for set FIXED and time 1.\n\n1 0 0 1000\n2 0 0 -50\n\n'
                 'total force (fx,fy,fz) for set FIXED\n\n0 0 950\n')
    values=dat_nodal(p,'forces (fx,fy,fz) for set FIXED')
    assert sum(v[2] for v in values.values())==950.


def test_frd_reads_final_field_and_separates_adjacent_negative_values(tmp_path):
    p=tmp_path/'model.frd'
    def row(n,v):return ' -1'+f'{n:10d}'+''.join(f'{x:12.5E}' for x in v)+'\n'
    p.write_text(' -4  FORC 4 1\n'+row(1,[1.,2.,3.])+' -3\n'
                 ' -4  DISP 4 1\n'+row(1,[999.,999.,999.])+' -3\n'
                 ' -4  FORC 4 1\n'+row(1,[-1500.,-2000.,-2500.])+' -3\n')
    assert frd_nodal(p,'FORC')[1]==pytest.approx([-1500.,-2000.,-2500.])
    with pytest.raises(ValueError):frd_nodal(p,'STRESS')
    p.write_text(' -4  FORC 4 1\n'+row(1,[float('nan'),0.,0.])+' -3\n')
    with pytest.raises(ValueError,match='nonfinite'):frd_nodal(p,'FORC')

"""A converged large axial component must not hide unconverged shear."""
import numpy as np
from tools.base_cfe.compare_current import difference


def test_component_comparison_exposes_shear_change_even_with_large_axial_force():
    r=difference([[10.,0.,1e6]],[[20.,0.,1e6]])
    assert r['max_difference_percent_of_largest_component']==.001
    np.testing.assert_array_equal(r['component_max_difference_percent'],[50.,0.,0.])
    np.testing.assert_array_equal(r['component_max_absolute_difference'],[10.,0.,0.])

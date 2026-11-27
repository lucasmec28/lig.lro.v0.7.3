"""Independent component examples from the equations on NBR pp.88–90.

No whole-connection qualification is inferred from these component tests.
"""
import importlib.util
import math
from pathlib import Path
import sys
import unittest

path = Path(__file__).resolve().parents[1]/'end_plate_overlay/lro/end_plate_prying.py'
spec = importlib.util.spec_from_file_location('end_plate_prying_candidate', path)
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)


class PryingTests(unittest.TestCase):
    def calculation(self, **changes):
        args = dict(tension=10000., available_bolt_tension=25000., b=30.,
                    a=20., p=80., hole=20., diameter=20., fu=400.)
        args.update(changes)
        return module.flexible_plate(**args)

    def test_ellipse_intercept(self):
        self.assertAlmostEqual(module.available_tension(100000., 50000., 30000.), 80000.)
        self.assertEqual(module.available_tension(100000., 50000., 50000.), 0.)
        self.assertEqual(module.available_tension(100000., 50000., 60000.), 0.)

    def test_flexible_can_pass_where_no_prying_fails(self):
        # Hand substitution: delta=.75, beta=2.25, alpha=1;
        # t_rigid²=27.5 mm² and t_flexible²=110/7 mm².
        r = self.calculation()
        self.assertAlmostEqual(r.delta, .75)
        self.assertAlmostEqual(r.beta, 2.25)
        self.assertEqual(r.alpha, 1.)
        self.assertAlmostEqual(r.rigid_minimum, 5.244044240850758)
        self.assertAlmostEqual(r.flexible_minimum, 3.9641248358604595)
        self.assertLess(r.flexible_minimum, 4.)
        self.assertGreater(r.rigid_minimum, 4.)

    def test_intermediate_alpha(self):
        # beta=.25; delta*alpha=1/3; required thickness²=20.625.
        r = self.calculation(available_bolt_tension=35000./3.)
        self.assertAlmostEqual(r.beta, .25)
        self.assertAlmostEqual(r.alpha, 4./9.)
        self.assertAlmostEqual(r.flexible_minimum**2, 20.625)

    def test_beta_zero_uses_rigid_limit(self):
        r = self.calculation(available_bolt_tension=10000.)
        self.assertEqual(r.alpha, 0.)
        self.assertEqual(r.rigid_minimum, r.flexible_minimum)

    def test_insufficient_bolt_is_not_thickness_approval(self):
        r = self.calculation(available_bolt_tension=9000.)
        self.assertFalse(r.bolt_adequate)
        self.assertIsNone(r.flexible_minimum)
        self.assertLess(r.beta, 0.)

    def test_no_tension(self):
        r = self.calculation(tension=0., available_bolt_tension=0.)
        self.assertEqual(r.flexible_minimum, 0.)
        self.assertIsNone(r.beta)

    def test_edge_limited_by_standard(self):
        r = self.calculation(a=200.)
        self.assertEqual(r.a_effective, 37.5)

    def test_physical_tributaries(self):
        self.assertEqual(module.tributary_widths([20., 80., 140.], 0., 180., 30.),
                         [50., 60., 70.])
        self.assertEqual(module.tributary_widths([20., 80., 140.], 0., 180., 10.),
                         [35., 35., 35.])

    def test_invalid_inputs(self):
        for changes in [dict(tension=-1), dict(b=10), dict(p=20), dict(a=math.nan), dict(fu=True)]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.calculation(**changes)
        with self.assertRaises(ValueError):
            module.tributary_widths([20., 80., 145.], 0., 180., 30.)


if __name__ == '__main__':
    unittest.main()

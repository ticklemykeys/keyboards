"""Pure synthetic policy tests; no native libraries, no geometry, no STEP writes."""
import math
import unittest

from adaptive_step_policy import (
    BOUNDS_MM, EPS_LADDER, Measurement, audit_pair,
)


def inspect(mass=100000., *, bad=False, dx=0.):
    bounds = [dx, 0., 0., 100.+dx, 100., 100.]
    return {
        "passed": not bad, "brep_valid": not bad, "solid_count": 1,
        "other_leaf_types": [], "volume_mm3": mass, "bounds_mm": bounds,
        "solids": [{"shells": 1, "nonclosed_shells": 0,
                    "volume_mm3": mass, "bounds_mm": bounds}],
    }


def fake(levels, calls):
    def measure(side, method, eps):
        calls.append((side, method, eps))
        mass, error = levels[(side, method, eps)]
        return Measurement(method, eps, mass, error)
    return measure


def records(coarse, fine=None):
    d = {}
    for eps, pair in zip(EPS_LADDER, (coarse, fine)):
        if pair is None:
            continue
        for side, values in zip(("reference", "candidate"), pair):
            for method, datum in zip(("gauss", "gk"), values):
                d[(side, method, eps)] = datum
    return d


class PolicyTests(unittest.TestCase):
    def test_fast_path_preserves_original_default_red_as_diagnostic(self):
        calls = []
        levels = records((((100000., 1e-8), (100000.001, 1e-8)),
                          ((100000.004, 1e-8), (100000.005, 1e-8))))
        r = audit_pair(inspect(), inspect(100000.2), fake(levels, calls))
        self.assertTrue(r["passed"])
        self.assertFalse(r["default_volume_within_limit"])
        self.assertFalse(r["release"])
        self.assertFalse(r["stage_C"])
        self.assertEqual(r["frozen_volume_limit_mm3"], 1e-6 * 100000.)
        self.assertEqual(len(calls), 4)
        self.assertEqual({c[2] for c in calls}, {1e-8})

    def test_bounds_and_topology_stop_without_native_measurements(self):
        calls = []
        for candidate in (inspect(bad=True), inspect(dx=BOUNDS_MM*2)):
            r = audit_pair(inspect(), candidate, fake({}, calls))
            self.assertFalse(r["passed"])
        candidate = inspect()
        candidate["solids"][0]["shells"] = 2
        self.assertFalse(audit_pair(inspect(), candidate, fake({}, calls))["passed"])
        self.assertEqual(calls, [])

    def test_fixed_refinement_then_pass(self):
        calls = []
        levels = records((((100000., 1e-6), (100000.001, 1e-6)),
                          ((100000.005, 1e-6), (100000.006, 1e-6))),
                         (((100000., 1e-10), (100000.001, 1e-10)),
                          ((100000.005, 1e-10), (100000.006, 1e-10))))
        r = audit_pair(inspect(), inspect(), fake(levels, calls))
        self.assertTrue(r["passed"])
        self.assertEqual(len(calls), 8)
        self.assertEqual([x["eps"] for x in r["levels"]], list(EPS_LADDER))
        self.assertEqual({x["frozen_volume_limit_mm3"] for x in r["levels"]}, {1e-6 * 100000.})

    def test_real_material_drift_stays_red(self):
        calls = []
        level = (((100000., 1e-10), (100000.001, 1e-10)),
                 ((100000.2, 1e-10), (100000.201, 1e-10)))
        r = audit_pair(inspect(), inspect(), fake(records(level, level), calls))
        self.assertEqual(r["status"], "adaptive_volume_screen_RED")
        self.assertFalse(r["passed"])
        self.assertEqual(len(calls), 8)

    def test_borderline_inconclusive(self):
        calls = []
        level = (((100000., 1e-8), (100000.002, 1e-8)),
                 ((100000.1, 1e-8), (100000.102, 1e-8)))
        r = audit_pair(inspect(), inspect(), fake(records(level, level), calls))
        self.assertEqual(r["status"], "adaptive_volume_screen_INCONCLUSIVE")
        self.assertEqual(len(calls), 8)
        self.assertFalse(r["passed"])

    def test_bad_estimates_stop_no_retry(self):
        for bad in (-1., math.nan, math.inf):
            calls = []
            level = (((100000., bad), (100000., 1e-10)),
                     ((100000., 1e-10), (100000., 1e-10)))
            r = audit_pair(inspect(), inspect(), fake(records(level), calls))
            self.assertEqual(r["status"], "measurement_or_record_error")
            self.assertFalse(r["passed"])
            self.assertEqual(len(calls), 1)

    def test_frozen_limit_cannot_expand_with_measured_baseline(self):
        calls = []
        # Massive reference measurement cannot enlarge the original physical limit.
        level = (((200000., 0.), (200000., 0.)),
                 ((200000.15, 0.), (200000.15, 0.)))
        r = audit_pair(inspect(), inspect(), fake(records(level, level), calls))
        self.assertEqual(r["frozen_volume_limit_mm3"], 1e-6 * 100000.)
        self.assertEqual(r["status"], "adaptive_volume_screen_RED")

    def test_small_volume_floor(self):
        calls = []
        level = (((1., 0.), (1., 0.)), ((1.0005, 0.), (1.0005, 0.)))
        r = audit_pair(inspect(1.), inspect(1.), fake(records(level), calls))
        self.assertTrue(r["passed"])
        self.assertEqual(r["frozen_volume_limit_mm3"], .001)


if __name__ == "__main__":
    unittest.main()

"""Small source and optional local native roof checks; not a case release."""
import unittest

from battery import Battery
from battery_roof_revision import convex_cap_radius, extended_cavity_with_roof


class ParameterTests(unittest.TestCase):
    def test_nonzero_convex_cap(self):
        self.assertAlmostEqual(convex_cap_radius(4, 3.6, 9), .4)
        self.assertAlmostEqual(convex_cap_radius(6, 4, 10), 2)

    def test_reject_degenerate_or_impossible_roof(self):
        for plan, roof, depth in (
            (4, 4, 9), (4, 4.1, 9), (4, 0, 9), (4, -1, 9),
            (4, 3.6, 3.6), (4, 3.6, 3), (4, float("nan"), 9),
            (4, 3.6, float("inf")),
        ):
            with self.subTest(plan=plan, roof=roof, depth=depth):
                with self.assertRaises(ValueError):
                    convex_cap_radius(plan, roof, depth)


class NativeRoofTests(unittest.TestCase):
    def test_five_finite_convex_top_arcs(self):
        p = Battery()
        shape = extended_cavity_with_roof(p, roof_radius=3.6)
        self.assertTrue(shape.isValid())
        self.assertEqual(len(shape.Solids()), 1)
        self.assertAlmostEqual(shape.BoundingBox().zmax, p.depth, places=6)
        circles = [
            e for e in shape.Edges()
            if e.geomType() == "CIRCLE"
            and abs(e.BoundingBox().zmin - p.depth) < 1e-6
            and abs(e.BoundingBox().zmax - p.depth) < 1e-6
        ]
        convex = [e for e in circles if abs(e.radius() - .4) < 1e-6]
        self.assertEqual(len(convex), 5)
        self.assertTrue(all(e.Length() > 0 for e in convex))

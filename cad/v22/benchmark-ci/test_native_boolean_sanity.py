"""Pure helper tests; no CAD initialization, kernel operations or files."""
import math
import unittest
from native_boolean_sanity import CASES,check_vector,determinant,near,require

class SanityHelpers(unittest.TestCase):
    def test_reject_nonfinite_and_outside_absolute_tolerance(self):
        for v in (math.nan,math.inf,-math.inf,320.0001):
            self.assertFalse(near(v,320))
        self.assertTrue(near(320+1e-8,320))
    def test_vector_length_and_values(self):
        self.assertFalse(check_vector([1],[1,2]))
        self.assertFalse(check_vector([1,2],[1,3]))
        self.assertTrue(check_vector([1,2],[1,2]))
    def test_transform_determinant(self):
        self.assertEqual(determinant([[1,0,0,100],[0,1,0,0],[0,0,1,0]]),1)
        self.assertEqual(determinant([[-1,0,0,100],[0,1,0,0],[0,0,1,0]]),-1)
    def test_control_analytic_mass_identity(self):
        self.assertEqual(len(CASES),3)
        for row in CASES:
            self.assertEqual(row["cuts"][0]+row["common"],320)
            self.assertEqual(row["cuts"][1]+row["common"],320)
    def test_hold_raises(self):
        with self.assertRaisesRegex(RuntimeError,"HOLD"):
            require(False,"HOLD")

if __name__=="__main__":unittest.main()

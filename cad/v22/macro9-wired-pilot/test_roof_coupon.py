import sys,unittest,ast
from pathlib import Path
from roof_coupon import BASE,SHORT,plan
def roof_height(profile,x):
    for (a,z),(b,w) in zip(profile[2:],profile[3:]):
        if min(a,b)<=x<=max(a,b)and a!=b:return z+(w-z)*(x-a)/(b-a)
    raise ValueError(x)
class Tests(unittest.TestCase):
 def test_baseline_byte_convention(self):
  source=(Path(__file__).with_name('pilot.py')).read_text()
  self.assertIn('p=((-44,0),(-22,0),(-22,11),(-25,14),(-41,14),(-44,11))',source)
  self.assertEqual(BASE.profile,((-44,0),(-22,0),(-22,11),(-25,14),(-41,14),(-44,11)))
 def test_shorter_preserving_existing_roof(self):
  self.assertEqual((BASE.plateau_width,SHORT.plateau_width),(16,12))
  for r in (BASE,SHORT):
   self.assertEqual(18-r.plateau_z,r.skin)
   for (a,z),(b,w) in zip(r.profile[2:],r.profile[3:]):
    self.assertEqual(abs(w-z),abs(b-a))if z!=w else None
  # Both piecewise affine, extrema of their difference occur at union of vertices.
  for x in {-44,-41,-39,-27,-25,-22}:self.assertGreaterEqual(roof_height(SHORT.profile,x),roof_height(BASE.profile,x))
  self.assertEqual(SHORT.skin,2.)
 def test_no_native_or_release(self):
  self.assertNotIn('cadquery',sys.modules);self.assertNotIn('OCP',sys.modules)
  self.assertFalse(plan()['print_eligible']);self.assertFalse(plan()['physical_release'])
if __name__=='__main__':unittest.main()

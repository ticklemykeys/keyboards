import sys,unittest
from strain_relief import Measured,plan
class Test(unittest.TestCase):
 def test_measurements_required(self):
  with self.assertRaises(TypeError):Measured()
  with self.assertRaises(ValueError):plan(Measured(0,2,2.5,.8,3,10))
 def test_hypothetical_geometry_only(self):
  # Synthetic unit-test values, NOT physical dimensions or defaults.
  p=plan(Measured(4,2,2.5,.8,3,10));self.assertAlmostEqual(p["base_mm"][0],11.4)
  self.assertFalse(p['case_installation_proven']);self.assertFalse(p['print_eligible'])
 def test_slack_and_slot_reject(self):
  for x in (Measured(4,2,2.5,.8,3,1),Measured(4,2,2.5,.2,3,10)):
   with self.assertRaises(ValueError):plan(x)
 def test_no_native(self):
  self.assertNotIn('cadquery',sys.modules);self.assertNotIn('OCP',sys.modules)
if __name__=='__main__':unittest.main()

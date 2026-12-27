import ast,sys,unittest,os
from pathlib import Path
from dataclasses import replace
from fit_coupon import Fit,metadata,verify,ROOT,USB_PEAK,LOW,REAR,UP,SIDE,mirrored
from working_trial import verify_working_archive
class Test(unittest.TestCase):
 def test_measured_reference_pose(self):
  f=Fit();self.assertAlmostEqual(f.xs[0],-40.62);self.assertAlmostEqual(f.xs[1],-25.38);self.assertEqual(len(f.ys),13);self.assertAlmostEqual(f.ys[-1],-7.66)
  self.assertAlmostEqual(f.tail_tip,13.33);self.assertAlmostEqual(f.roof-f.tail_tip,.67)
  self.assertAlmostEqual(f.front,-39.93);self.assertAlmostEqual(f.end,-5.99)
  self.assertAlmostEqual(f.core_hi,11.23);self.assertAlmostEqual(f.core_lo,6.83)
 def test_local_candidate_only(self):
  f=Fit(bay_front=-40.2,port_profile='candidate-13.6-peaked');f.validate()
  self.assertAlmostEqual(Fit().front-Fit().bay_front,.07)
  self.assertAlmostEqual(f.front-f.bay_front,.27)
  self.assertAlmostEqual(f.plan_width if hasattr(f,'plan_width')else f.row_spacing+f.rail_width,20.04)
  with self.assertRaises(ValueError):replace(f,bay_front=-41.).validate()
 def test_usb_known_conflict(self):
  self.assertAlmostEqual(13.-13.2,-.2);self.assertAlmostEqual(max(x for x,z in USB_PEAK)-min(x for x,z in USB_PEAK)-13.2,.4)
  self.assertAlmostEqual(USB_PEAK[2][1]+4.1,USB_PEAK[3][1])
 def test_guides_no_auto_claim(self):
  for poly in (LOW,REAR,UP,SIDE):self.assertEqual(mirrored(mirrored(poly)),poly)
  self.assertAlmostEqual(max(x for x,z in LOW)-min(x for x,z in LOW),1.38)
  self.assertEqual(metadata(f=Fit(bay_front=-40.2,port_profile='candidate-13.6-peaked'))['print_eligible'],False)
 def test_actual_pins(self):
  self.assertEqual(len(verify(ROOT)),5)
 def test_original_working_receipt(self):
  p=os.environ.get('TMK_WORKING_ARCHIVE')
  if not p:self.skipTest('external actual archive required for receipt test')
  r=verify_working_archive(Path(p));self.assertEqual(len(r['native']['ops']),61);self.assertEqual(len(r['native']['witnesses']),32)
 def test_no_native(self):
  self.assertNotIn('cadquery',sys.modules);self.assertNotIn('OCP',sys.modules)
  src=(Path(__file__).with_name('fit_coupon.py')).read_text();t=ast.parse(src)
  self.assertFalse(any(isinstance(n,ast.ImportFrom)and any(a.name=='*' for a in n.names)for n in ast.walk(t)))
  self.assertNotIn('importStep',src);self.assertNotIn('exportStl',src)
if __name__=='__main__':unittest.main()

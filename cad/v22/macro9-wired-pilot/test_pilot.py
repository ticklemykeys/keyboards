"""Metadata/pure source tests; no native imports or shape operations."""
import ast,json,sys,unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
from pilot import Pilot,Mount,metadata,verify_sources,ROOT,HERE,BLOCKED
class Test(unittest.TestCase):
 def test_exact_layout(self):
  p=Pilot();x=metadata();self.assertEqual(x['assembled_envelope_mm'],[92.,84.,20.]);self.assertEqual(p.keys,tuple((a,b)for b in (-19,0,19)for a in (-10,9,28)))
  self.assertEqual(p.marker_diameter,.05);self.assertEqual(len(p.mounts),4)
 def test_no_unsupported_variant(self):
  for p in (replace(Pilot(),port_position='rear-right'),replace(Pilot(),height=19.),replace(Pilot(),marker_diameter=.06),replace(Pilot(),cover=3.)):
   with self.assertRaises(ValueError):p.validate()
 def test_mount_spec(self):
  h=Mount();self.assertEqual(h.screw_length,8.);self.assertEqual(h.insert_length,4.);self.assertAlmostEqual(h.seat_z+h.screw_length-(h.insert_start+h.insert_length),0.)
 def test_metadata_scope(self):
  p=metadata();self.assertFalse(p['print_eligible']);self.assertFalse(p['physical_release']);self.assertFalse(p['native_executed']);self.assertFalse(p['identity_reserved']);self.assertTrue(BLOCKED)
  self.assertIn('support/bridge layer and Bambu slicer proof',p['complete_assembly_blockers'])
 def test_exact_dependency_inventory(self):
  self.assertEqual(len(verify_sources(ROOT)),16)
  with patch('pilot.sha',return_value='bad'):
   with self.assertRaisesRegex(ValueError,'source bytes changed'):verify_sources(ROOT)
 def test_no_donor_or_export(self):
  t=ast.parse((HERE/'pilot.py').read_text())
  attrs={n.func.attr for n in ast.walk(t)if isinstance(n,ast.Call)and isinstance(n.func,ast.Attribute)}
  self.assertFalse(attrs & {'importStep','importStl','export','exportStl','clean'})
  self.assertFalse(any(isinstance(n,ast.ImportFrom)and any(a.name=='*'for a in n.names)for n in ast.walk(t)))
  self.assertNotIn('cadquery',sys.modules);self.assertNotIn('OCP',sys.modules)
if __name__=='__main__':unittest.main()

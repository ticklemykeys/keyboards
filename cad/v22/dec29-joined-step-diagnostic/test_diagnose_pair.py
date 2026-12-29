"""Bounded native diagnostic fixture; no real keyboard proof."""
import tempfile
import unittest
from pathlib import Path
import cadquery as cq
from diagnose_pair import diagnose,digest

class PairDiagnostic(unittest.TestCase):
 def test_roundtrip_equal_volume_translation_and_bad_hash(self):
  with tempfile.TemporaryDirectory() as tmp:
   a,b=(Path(tmp)/n for n in ('original.step','roundtrip.step'))
   shape=cq.Solid.makeBox(7,8,6).cut(cq.Solid.makeCylinder(1,6,cq.Vector(2,2,0)))
   cq.exporters.export(shape,str(a))
   parsed=cq.importers.importStep(str(a)).solids().val()
   cq.exporters.export(parsed,str(b))
   r=diagnose(a,digest(a),b,digest(b),True)
   self.assertTrue(all(x['absolute_delta_mm3']<1e-6 for x in r['integration']))
   for metric in ('original_missing_mm3','roundtrip_added_mm3'):
    self.assertLess(r['directed_material_diagnostic'][metric],1e-6)
   cq.exporters.export(parsed.translate((1,0,0)),str(b))
   r=diagnose(a,digest(a),b,digest(b),True)
   self.assertTrue(all(x['absolute_delta_mm3']<1e-6 for x in r['integration']))
   for metric in ('original_missing_mm3','roundtrip_added_mm3'):
    self.assertGreater(r['directed_material_diagnostic'][metric],50)
   with self.assertRaisesRegex(ValueError,'SHA256 mismatch'):diagnose(a,'0'*64,b,digest(b))

if __name__=='__main__':unittest.main()

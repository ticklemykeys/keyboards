import copy,sys,unittest
from unittest.mock import patch
from cad_display import export_display,validate_display,decode_json,digest

# Fake source fixture used only for pure schema tests, not real release proof.
# Use actual fixture output in separate isolated CLI test.
class DisplayTests(unittest.TestCase):
    def setUp(self):
        self.preset="original42";self.mode="joined"
        self.locations=[{"hand":h,"source_id":f"r{r}c{c}","profile":"standard",
                         "x":sign*(c+10),"y":r,"rotation":sign*6}
                        for h,sign in (("left",-1),("right",1))
                        for r in range(3) for c in range(6)]
        self.locations += [{"hand":h,"source_id":f"thumb{j}","profile":"saddle",
                            "x":sign*(j+2),"y":-2,"rotation":sign*8}
                           for h,sign in (("left",-1),("right",1)) for j in (1,2,3)]
        self.doc=export_display(self.preset,self.mode,self.locations)
    def validate(self,d):
        return validate_display(d,self.preset,self.mode,self.locations)
    def test_valid_and_geometry_digest(self):
        self.assertEqual(self.validate(self.doc),"display-only")
        self.assertEqual(self.doc["source_geometry_sha256"],digest(self.doc["sites"]))
    def test_firmware_every_nonnull_refused(self):
        for v in ({},[],False,0,"",{"review_ref":"pretend","positions":[]},True):
            with self.subTest(v=v):
                d=copy.deepcopy(self.doc);d["firmware_mapping"]=v
                with self.assertRaises(ValueError):self.validate(d)
        with self.assertRaises(TypeError):validate_display(self.doc,self.preset,self.mode,self.locations,reviewed_firmware={})
    def test_malformed_or_changed_geometry_even_with_recomputed_digest(self):
        for name,mutate in (
            ("duplicate_key",lambda d:d["sites"][1].update(source_id=d["sites"][0]["source_id"])),
            ("duplicate_coordinate",lambda d:d["sites"][1].update(x=d["sites"][0]["x"],y=d["sites"][0]["y"])),
            ("changed_x",lambda d:d["sites"][1].update(x=800)),
            ("changed_rotation",lambda d:d["sites"][1].update(rotation=0)),
            ("changed_profile",lambda d:d["sites"][1].update(profile="saddle")),
            ("boolean_x",lambda d:d["sites"][1].update(x=True)),
            ("missing",lambda d:d["sites"].pop()),
            ("unsorted",lambda d:d["sites"].reverse()),
            ("extra",lambda d:d["sites"][1].update(matrix_row=1))):
            with self.subTest(name=name):
                d=copy.deepcopy(self.doc);mutate(d);d["source_geometry_sha256"]=digest(d["sites"])
                with self.assertRaises(ValueError):self.validate(d)
    def test_nonfinite_refused(self):
        for v in (float("inf"),float("-inf"),float("nan")):
            d=copy.deepcopy(self.doc);d["sites"][1]["x"]=v
            with self.assertRaises(ValueError):self.validate(d)
    def test_bad_scope_provenance_and_fields(self):
        for field,value in (("schema","other"),("assembly_mode","split"),
          ("preset","SAM"),("cad_commit","0"*40),("family_blob","0"*40),
          ("layout_blob","0"*40),("units","inch"),("qualification","physical"),
          ("site_frame","installed"),("source_geometry_sha256","0"*64)):
            with self.subTest(field=field):
                d=copy.deepcopy(self.doc);d[field]=value
                with self.assertRaises(ValueError):self.validate(d)
        for k in self.doc:
            d=copy.deepcopy(self.doc);d.pop(k)
            with self.assertRaises(ValueError):self.validate(d)
    def test_duplicate_json_and_nonfinite_constants(self):
        for raw in ('{"a":1,"a":2}','{"a":{"x":1,"x":2}}','{"a":NaN}','{"a":Infinity}'):
            with self.assertRaises(ValueError):decode_json(raw)
    def test_unsupported_models(self):
        for preset in ("SAM","Clutch","compact289","macro15"):
            with self.assertRaises(ValueError):export_display(preset,"joined",[])
if __name__=="__main__":unittest.main()

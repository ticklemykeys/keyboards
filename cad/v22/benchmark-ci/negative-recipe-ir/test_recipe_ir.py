import copy, hashlib, unittest
from recipe_ir import *

def line(a,b):return {"kind":"line","from":a,"to":b}
def rectangle():
    p=[["0","0"],["2","0"],["2","1"],["0","1"]]
    return [line(a,b) for a,b in zip(p,p[1:]+p[:1])]
def fixture():
    return {"schema":SCHEMA,"units":"mm","angle_units":"deg",
        "source":{"kind":"synthetic","revision":"toy-1","closure_version":"v1","files":[{"path":"toy.txt","sha256":hashlib.sha256(b"synthetic example").hexdigest()}]},
        "shapes":[{"id":"base","kind":"box","origin_mm":["0","0","0"],"size_mm":["9","7","3"]},
          {"id":"pin","kind":"cylinder","base_mm":["0","0","0"],"axis":["0","0","1"],"radius_mm":"1","height_mm":"4"},
          {"id":"pin-placed","kind":"rigid_place","shape":"pin","translation_mm":["3","2","0"],"axis":["0","0","1"],"angle_deg":"90"}],
        "construction":[{"role":"seed","shape":"base"},{"role":"exclusion_cut","shape":"pin-placed"}]}
def contract():
    return {"schema":CAP_SCHEMA,"backend":"synthetic-adapter","version":"v1","representation":"native_brep",
      "capabilities":{k:("unsupported" if k=="arbitrary_loft" else "supported") for k in CAPS}}
def runtime():
    return {"schema":RUNTIME_SCHEMA,"platform":"toy-linux","runtime_version":"v1","dependency_pins":{"toy":"v1"},
       "tolerance":{"linear_mm":"0.001","angular_deg":"0.1"},"policy_sha256":"a"*64}

class TestIR(unittest.TestCase):
    def rejects(self,change):
        f=fixture();change(f)
        with self.assertRaises(ValueError):normalize_recipe(f)
    def test_canonical_identity(self):
        f=fixture();q=copy.deepcopy(f);q["shapes"][0]["size_mm"][0]="9.000"
        self.assertEqual(recipe_id(f),recipe_id(q));q["shapes"][0]["size_mm"][0]="9.001"
        self.assertNotEqual(recipe_id(f),recipe_id(q))
    def test_unit_drift(self):
        self.rejects(lambda x:x.update(units="inch"))
        self.rejects(lambda x:x.update(angle_units="rad"))
    def test_malformed_unknown(self):
        self.rejects(lambda x:x["shapes"][0].update(kind="mesh"))
        self.rejects(lambda x:x["shapes"][0].update(size_mm=[True,"1","2"]))
        self.rejects(lambda x:x["shapes"][0].update(size_mm=["NaN","1","2"]))
        self.rejects(lambda x:x["shapes"][0].update(extra=1))
        self.rejects(lambda x:x["construction"][1].update(role="cut"))
        self.rejects(lambda x:x["construction"][0].update(role="positive_union"))
        self.rejects(lambda x:x["construction"][1].update(shape="nonexistent"))
    def test_order_and_placement(self):
        self.rejects(lambda x:x["shapes"][2].update(shape="pin-placed"))
        self.rejects(lambda x:x["shapes"][2].update(axis=["0","0","2"]))
        self.rejects(lambda x:x["shapes"][2].update(scale="2"))
        self.rejects(lambda x:x["construction"].append({"role":"positive_union","shape":"pin"}))
    def test_source_closure(self):
        f=fixture();q=copy.deepcopy(f);q["source"]["files"][0]["sha256"]="b"*64
        self.assertNotEqual(recipe_id(f),recipe_id(q))
        self.rejects(lambda x:x["source"]["files"][0].update(path="../secret"))
        self.rejects(lambda x:x["source"]["files"].append(copy.deepcopy(x["source"]["files"][0])))
    def test_source_dot_and_noncanonical_names(self):
        for path in (".","./a","a//b","a/./b","a/../b","a/"):
            with self.subTest(path=path):
                self.rejects(lambda x:x["source"]["files"][0].update(path=path))
    def test_source_file_directory_collision(self):
        for paths in (("a","a/b"),("a/b","a")):
            def change(x):x["source"]["files"]=[{"path":p,"sha256":"a"*64} for p in paths]
            with self.subTest(paths=paths):self.rejects(change)
        f=fixture();f["source"]["files"]=[{"path":p,"sha256":"a"*64} for p in ("a/b","a/c","ab")]
        self.assertEqual(len(normalize_recipe(f)["source"]["files"]),3)
    def test_revolve_curves(self):
        f=fixture();f["shapes"].append({"id":"rev","kind":"revolve","profile_rz":rectangle(),"angle_deg":"360"});f["construction"].append({"role":"late_positive_union","shape":"rev"})
        self.assertIn("revolve",plan(f,contract(),runtime())["required_capabilities"])
        f["shapes"][-1]["profile_rz"][0]={"kind":"arc","from":["0","0"],"to":["2","0"],"center":["1","0"],"direction":"cw"}
        self.assertIn("arc",plan(f,contract(),runtime())["required_capabilities"])
        f["shapes"][-1]["profile_rz"][0]["center"]=["0","0"]
        with self.assertRaises(ValueError):normalize_recipe(f)
    def test_unsupported_loft_and_no_fallback(self):
        f=fixture();f["shapes"].append({"id":"loft","kind":"arbitrary_loft","sections":[{"z_mm":"1","profile_xy":rectangle()},{"z_mm":"2","profile_xy":rectangle()}]})
        f["construction"].append({"role":"late_positive_union","shape":"loft"})
        p=plan(f,contract(),runtime());self.assertEqual(p["status"],"UNSUPPORTED_OR_UNKNOWN");self.assertEqual(p["missing"]["arbitrary_loft"],"unsupported");self.assertIsNone(p["artifact"]);self.assertFalse(p["fallback"])
    def test_mixed_backend(self):
        c=contract();c["representation"]="mesh_preview"
        with self.assertRaises(ValueError):plan(fixture(),c,runtime())
        c["capabilities"]["ordered_analytic_solid"]="unsupported"
        self.assertEqual(plan(fixture(),c,runtime())["status"],"UNSUPPORTED_OR_UNKNOWN")
    def test_separate_identities(self):
        f=fixture();c=contract();r=runtime();p=plan(f,c,r)
        self.assertEqual(p["status"],"DECLARED_FEASIBLE_UNEXECUTED");self.assertIsNone(p["artifact"])
        r["tolerance"]["linear_mm"]="0.002";q=plan(f,c,r)
        self.assertEqual(p["recipe_id"],q["recipe_id"]);self.assertNotEqual(p["execution_intent_id"],q["execution_intent_id"])
        c["version"]="0.6.2";z=plan(f,c,r);self.assertNotEqual(q["execution_intent_id"],z["execution_intent_id"])
        f["shapes"][1]["radius_mm"]="1.01";self.assertNotEqual(recipe_id(f),p["recipe_id"])
    def test_missing_unknown_contract(self):
        c=contract();del c["capabilities"]["box"]
        with self.assertRaises(ValueError):plan(fixture(),c,runtime())
        c=contract();c["capabilities"]["box"]="unknown"
        self.assertEqual(plan(fixture(),c,runtime())["missing"],{"box":"unknown"})
    def test_duplicate_json(self):
        with self.assertRaises(ValueError):parse_json('{"x":1,"x":2}')
        with self.assertRaises(ValueError):parse_json('{"x":NaN}')

if __name__=="__main__":unittest.main()

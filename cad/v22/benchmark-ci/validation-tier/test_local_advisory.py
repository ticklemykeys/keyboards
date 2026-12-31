import copy, json, tempfile, unittest
from pathlib import Path
import source_graph
import tier_policy
from local_advisory import build_inputs,write_inputs,UNKNOWN_FIELDS
from test_source_graph import fixture

class TestLocalAdvisory(unittest.TestCase):
    def setUp(self):
        self.files=fixture();self.g=source_graph.build_graph(self.files)
    def test_all_known_nodes_edit_pr(self):
        with tempfile.TemporaryDirectory() as t:
            for tier,action in (("edit","RUN_ADVISORY_EDIT_CHECK"),("pr","RUN_EXISTING_FULL_COMPONENT_CHECK")):
                out=Path(t)/tier;r=write_inputs(out,tier,self.files,self.g)
                self.assertEqual(len(r["items"]),29);self.assertFalse(r["release_authorized"])
                self.assertTrue(all(x["action"]==action and "receipt" not in x for x in r["items"]))
                m=json.loads((out/"LOCAL-ONLY.json").read_text());self.assertFalse(m["external_trust"])
                self.assertEqual(set(m["synthetic_unverified_context_fields"]),UNKNOWN_FIELDS)
                p=json.loads((out/"LOCAL-PINS.json").read_text())
                for file,d in p["files"].items():self.assertEqual(d,tier_policy.sha_file(out/file))
                self.assertEqual(json.loads((out/"receipt-index.json").read_text())["receipts"],[])
    def test_no_release_or_complete_override(self):
        with self.assertRaises(ValueError):build_inputs("release",self.files,self.g)
        g=copy.deepcopy(self.g);g["complete"]=True
        with self.assertRaises(ValueError):build_inputs("pr",self.files,g)
    def test_source_inventory_propagates(self):
        a=build_inputs("edit",self.files,self.g)["contexts.json"]["contexts"]
        files=dict(self.files);files[source_graph.JOINED+"family.py"]="b"*40
        b=build_inputs("edit",files,self.g)["contexts.json"]["contexts"]
        self.assertNotEqual(a["extended54.right"]["source_closure_sha256"],b["extended54.right"]["source_closure_sha256"])
        self.assertEqual(a["compact289.right"]["source_closure_sha256"],b["compact289.right"]["source_closure_sha256"])
    def test_missing_or_bad_blob_refusal(self):
        for value in (None,"wrong"):
            f=dict(self.files);p=source_graph.JOINED+"family.py"
            if value is None:del f[p]
            else:f[p]=value
            with self.assertRaises(ValueError):build_inputs("pr",f,self.g)
    def test_fresh_only(self):
        with tempfile.TemporaryDirectory() as t:
            out=Path(t)/"out";write_inputs(out,"edit",self.files,self.g)
            old=(out/"plan.json").read_bytes()
            with self.assertRaises(FileExistsError):write_inputs(out,"pr",self.files,self.g)
            self.assertEqual(old,(out/"plan.json").read_bytes())

if __name__=="__main__":unittest.main()

import tempfile, unittest, copy, os
from unittest.mock import patch
from pathlib import Path
from tier_policy import *

def graph():
    return {"schema":"cad-tier-graph.v1","complete":True,"non_geometry_paths":["README.md"],"nodes":[
      {"id":"base","depends_on":[],"source_paths":["base.py"],"required_gates":["native","step","raw"],"artifact_roles":["step","stl"]},
      {"id":"side","depends_on":["base"],"source_paths":["side.py"],"required_gates":["native","step","raw"],"artifact_roles":["step","stl"]},
      {"id":"other","depends_on":[],"source_paths":["other.py"],"required_gates":["native","step","raw"],"artifact_roles":["step","stl"]}]}
def changes(paths,complete=True):
    return {"schema":"cad-tier-changes.v1","complete":complete,"base_revision":"a"*40,"head_revision":"b"*40,"paths":paths}
def contexts():
    return {"schema":"cad-tier-contexts.v1","contexts":{n:{k:"a"*64 for k in CONTEXT_KEYS} for n in ("base","side","other")}}

class TestTier(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name).resolve()
        self.g=graph();self.c=contexts();self.receipts=[]
        for n in ("base","side","other"):
            artifacts={}
            for role in ("step","stl"):
                f=self.root/(n+"."+role);f.write_text("synthetic "+n+role)
                artifacts[role]={"path":f.name,"sha256":sha_file(f)}
            evidence={}
            for g in ("native","step","raw"):
                f=self.root/(n+"-"+g+".json");f.write_text("synthetic evidence "+n+g)
                evidence[g]={"status":"PASS","evidence_path":f.name,"evidence_sha256":sha_file(f)}
            r={"schema":"cad-tier-receipt.v1","node":n,"producer_revision":"a"*40,"tier":"pr",
               "context_id":context_id(n,self.c["contexts"][n]),"status":"PASS",
               "gates":evidence,"artifacts":artifacts}
            self.receipts.append(("d"*64,r))
    def tearDown(self):self.tmp.cleanup()
    def actions(self,tier,paths,**kw):
        p=plan(tier,self.g,changes(paths),self.c,self.root,self.receipts,**kw)
        self.assertFalse(p["release_authorized"])
        return {x["node"]:x["action"] for x in p["items"]}
    def test_edit_never_qualifies(self):
        a=self.actions("edit",["base.py"])
        self.assertEqual(a,{"base":"RUN_ADVISORY_EDIT_CHECK","side":"RUN_ADVISORY_EDIT_CHECK","other":"NOT_RUN_EDIT_UNCHANGED"})
    def test_changed_dependency(self):
        a=self.actions("pr",["base.py"])
        self.assertEqual(a["base"],"RUN_EXISTING_FULL_COMPONENT_CHECK")
        self.assertEqual(a["side"],"RUN_EXISTING_FULL_COMPONENT_CHECK")
        self.assertEqual(a["other"],"REUSE_EXACT_ENGINEERING_RECEIPT")
    def test_non_geo_and_unknown(self):
        self.assertTrue(all(v=="REUSE_EXACT_ENGINEERING_RECEIPT" for v in self.actions("pr",["README.md"]).values()))
        self.assertTrue(all(v=="RUN_EXISTING_FULL_COMPONENT_CHECK" for v in self.actions("pr",["untracked.py"]).values()))
    def test_release_never_skips(self):
        self.assertTrue(all(v=="RUN_EXISTING_FULL_RELEASE_CHECK" for v in self.actions("release",[]).values()))
    def test_hold_overrides_pass(self):
        hold=copy.deepcopy(self.receipts[0][1]);hold["status"]="HOLD"
        self.receipts.append(("e"*64,hold))
        a=self.actions("pr",[])
        self.assertEqual(a["base"],"RUN_EXISTING_FULL_COMPONENT_CHECK")
        self.assertEqual(a["side"],"RUN_EXISTING_FULL_COMPONENT_CHECK")
    def test_edit_or_missing_gate_cannot_reuse(self):
        self.receipts[2][1]["tier"]="edit"
        self.assertEqual(self.actions("pr",[])["other"],"RUN_EXISTING_FULL_COMPONENT_CHECK")
        self.receipts[2][1]["tier"]="pr";del self.receipts[2][1]["gates"]["step"]
        self.assertEqual(self.actions("pr",[])["other"],"RUN_EXISTING_FULL_COMPONENT_CHECK")
    def test_changed_context_and_artifact_bytes(self):
        self.c["contexts"]["other"]["tolerance_sha256"]="b"*64
        self.assertEqual(self.actions("pr",[])["other"],"RUN_EXISTING_FULL_COMPONENT_CHECK")
        self.c["contexts"]["other"]["tolerance_sha256"]="a"*64
        (self.root/"other.step").write_text("tampered")
        self.assertEqual(self.actions("pr",[])["other"],"RUN_EXISTING_FULL_COMPONENT_CHECK")
    def test_changed_gate_evidence_bytes(self):
        (self.root/"other-step.json").write_text("tampered")
        self.assertEqual(self.actions("pr",[])["other"],"RUN_EXISTING_FULL_COMPONENT_CHECK")
    def test_untrusted_index_runs_all(self):
        self.assertTrue(all(v=="RUN_EXISTING_FULL_COMPONENT_CHECK" for v in self.actions("pr",[],index_valid=False).values()))
    def test_incomplete_and_cycle(self):
        self.g["complete"]=False
        self.assertTrue(all(v=="RUN_EXISTING_FULL_COMPONENT_CHECK" for v in self.actions("pr",[]).values()))
        self.g["nodes"][0]["depends_on"]=["side"]
        with self.assertRaises(ValueError):self.actions("pr",[])
    def test_conflicting_artifacts(self):
        r=copy.deepcopy(self.receipts[2][1]);f=self.root/"other-new.step";f.write_text("different")
        r["artifacts"]["step"]={"path":f.name,"sha256":sha_file(f)}
        self.receipts.append(("e"*64,r))
        self.assertEqual(self.actions("pr",[])["other"],"RUN_EXISTING_FULL_COMPONENT_CHECK")
    def test_conflicting_declared_missing_bytes(self):
        r=copy.deepcopy(self.receipts[2][1])
        r["artifacts"]["step"]={"path":"missing.step","sha256":"e"*64}
        self.receipts.append(("f"*64,r))
        self.assertEqual(self.actions("pr",[])["other"],"RUN_EXISTING_FULL_COMPONENT_CHECK")
    def test_pinned_same_buffer_and_rename_refusal(self):
        p=self.root/"p.json";p.write_text('{"x":1}');h=sha_file(p)
        self.assertEqual(read_pinned_json(self.root,"p.json",h),{"x":1})
        original=os.read;swapped=False
        def race(fd,n):
            nonlocal swapped
            b=original(fd,n)
            if b and not swapped:
                swapped=True
                q=self.root/"replacement";q.write_text('{"x":2}');q.replace(p)
            return b
        with patch("tier_policy.os.read",side_effect=race),self.assertRaises(ValueError):
            read_pinned_json(self.root,"p.json",h)
        with self.assertRaises(ValueError):read_pinned_json(self.root,"p.json",h)
    def test_pinned_symlink_and_nonregular_refusal(self):
        target=self.root/"target";target.write_text("{}")
        (self.root/"link").symlink_to(target)
        with self.assertRaises(OSError):read_pinned_json(self.root,"link",sha_file(target))
        (self.root/"linked-dir").symlink_to(self.root,target_is_directory=True)
        with self.assertRaises(OSError):read_pinned_json(self.root,"linked-dir/target",sha_file(target))
        os.mkfifo(self.root/"fifo")
        with self.assertRaises(ValueError):read_pinned_json(self.root,"fifo","a"*64)
    def test_context_changes_all_fields(self):
        n="other";c=self.c["contexts"][n];original=context_id(n,c)
        for field in CONTEXT_KEYS:
            altered=dict(c);altered[field]="b"*64
            self.assertNotEqual(original,context_id(n,altered))
    def test_index_pin_and_tamper(self):
        r=self.receipts[0][1];p=self.root/"r.json";p.write_bytes(canonical(r))
        index={"schema":"cad-tier-index.v1","receipts":[{"path":"r.json","sha256":sha_file(p)}]}
        self.assertEqual(load_receipts(self.root,index)[0][1],r)
        p.write_text("{}")
        with self.assertRaises(ValueError):load_receipts(self.root,index)
if __name__=="__main__":unittest.main()

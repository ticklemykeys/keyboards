"""Synthetic byte fixtures only; no CAD backend, no artifact qualification."""
import copy,hashlib,json,tempfile,unittest
from pathlib import Path
import prepared_identity as m
class IdentityTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.src=self.root/"source";self.art=self.root/"artifacts";self.src.mkdir();self.art.mkdir()
        for name in m.REQUIRED_SOURCE|{"README.md"}:
            p=self.src/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text("fixture only: "+name+"\n")
        self.dep=self.root/"requirements.txt";self.dep.write_text("fixture runtime lock\n")
        self.receipt=self.root/"prepared.json"
        def row(root,p):
            b=(root/p).read_bytes();return dict(path=p,sha256=hashlib.sha256(b).hexdigest(),bytes=len(b))
        src_rows=[row(self.src,p) for p in sorted(m.REQUIRED_SOURCE|{"README.md"})]
        source_hash=hashlib.sha256()
        for r in src_rows:
            p=r["path"]
            if p.endswith(".py"):source_hash.update(p.encode()+b"\0"+(self.src/p).read_bytes()+b"\0")
        self.runtime={"backend":"cadquery-ocp","python":"3.12.16","platform":"fixture-linux","machine":"x86_64","packages":dict(m.PACKAGES),
                      "thread_policy":{"OMP_NUM_THREADS":"1","OPENBLAS_NUM_THREADS":"1","MKL_NUM_THREADS":"1"},
                      "resolved_distributions":dict(m.PACKAGES,fixture_dependency="0.0.0"),
                      "native_backend_binary_sha256":"b"*64}
        self.spec={"preset":{"name":"extended54","rows":4,"columns":6,"stock_mode":"rear_extension","removed_column":None,"outward_offset_mm":0.0},
                   "layout_parameters":{"fixture":1.0},"stock_parameters":{"fixture":2.0},"key_count":54,"keys_per_hand":27,"assembly_mode":"joined",
                   "usb_port_intent":[{"side":"right","edge":"rear"}],"electronic_intent":"undetermined","pointing_module_intent":{"device":"none"}}
        self.recipe={"schema":m.RECIPE_SCHEMA,"source_commit":"a"*40,"source_digest":source_hash.hexdigest(),"source_files":src_rows,
          "variant":"extended54","unit":"mm","family_spec":copy.deepcopy(self.spec),"hardware":{"policy":"not-integrated","references":[]},
          "runtime":copy.deepcopy(self.runtime),"dependency_lock_sha256":hashlib.sha256(self.dep.read_bytes()).hexdigest(),"operations":copy.deepcopy(m.OPS)}
        artifacts=[]
        for p,role in sorted(m.ROLES.items()):
            (self.art/p).write_bytes(("fixture bytes only:"+role).encode())
            artifacts.append(dict(row(self.art,p),role=role,kind="native-step"))
        self.prep={"source_only":True,"status":"prepared","source_commit":self.recipe["source_commit"],"source_digest":self.recipe["source_digest"],
                   "variant":self.recipe["variant"],"layout":copy.deepcopy(self.spec),"stages":[dict(stage=s,valid=True) for s in m.STAGES],
                   "generated_inputs":[{k:r[k] for k in ("path","sha256","bytes")}for r in artifacts]}
        self.prep["stages"][-1]["marker_diameter_mm"]=.05
        self.receipt.write_bytes(m.canon(self.prep))
        self.trusted_receipt=hashlib.sha256(self.receipt.read_bytes()).hexdigest()
        self.man={"schema":m.MANIFEST_SCHEMA,"status":"prepared","recipe":copy.deepcopy(self.recipe),"artifacts":artifacts,
                  "preparation_receipt_sha256":self.trusted_receipt}
        self.rekey()
    def tearDown(self):self.tmp.cleanup()
    def rekey(self):
        self.man["recipe_key"],self.man["artifact_set_key"]=m.manifest_keys(self.man["recipe"],self.man["preparation_receipt_sha256"],self.man["artifacts"])
    def run_gate(self):
        return m.validate(self.man,expected_recipe=self.recipe,current_runtime=self.runtime,expected_receipt_sha256=self.trusted_receipt,
                          source_root=self.src,artifact_root=self.art,dependency_lock=self.dep,receipt_path=self.receipt)
    def update_trusted_receipt(self):
        # Even if a trusted caller pins a malformed original receipt, the
        # semantic prepared gate must reject it.
        self.receipt.write_bytes(m.canon(self.prep));self.trusted_receipt=hashlib.sha256(self.receipt.read_bytes()).hexdigest()
        self.man["preparation_receipt_sha256"]=self.trusted_receipt;self.rekey()
    def test_exact_identity_only(self):
        v=self.run_gate()
        self.assertEqual(v["status"],"IDENTITY_ONLY_PASS");self.assertEqual(v["artifact_count"],10)
        self.assertEqual(v["recipe_key"],self.man["recipe_key"])
        self.assertIn("no CAD",v["scope"])
    def test_variant_mismatch_even_rekeyed(self):
        self.man["recipe"]["variant"]="narrow36";self.rekey()
        with self.assertRaises(ValueError):self.run_gate()
    def test_variant_spec_inconsistent_even_expected(self):
        self.recipe["variant"]="wide36";self.man["recipe"]=copy.deepcopy(self.recipe);self.rekey()
        with self.assertRaises(ValueError):self.run_gate()
    def test_explicit_family_parameters_change(self):
        self.man["recipe"]["family_spec"]["layout_parameters"]["fixture"]=3.0;self.rekey()
        with self.assertRaises(ValueError):self.run_gate()
    def test_missing_artifact(self):
        (self.art/"stock.step").unlink()
        with self.assertRaises(ValueError):self.run_gate()
    def test_extra_artifact(self):
        (self.art/"bonus.step").write_bytes(b"fixture")
        with self.assertRaises(ValueError):self.run_gate()
    def test_extra_nonartifact(self):
        (self.art/"proof.json").write_text("{}")
        with self.assertRaises(ValueError):self.run_gate()
    def test_missing_manifest_role_row(self):
        self.man["artifacts"].pop();self.rekey()
        with self.assertRaises(ValueError):self.run_gate()
    def test_mixed_or_unknown_role(self):
        for role in ("mx-v9a-full-negative","unknown"):
            self.man["artifacts"][0]["role"]=role;self.rekey()
            with self.assertRaises(ValueError):self.run_gate()
    def test_mixed_representation(self):
        self.man["artifacts"][0]["kind"]="mesh";self.rekey()
        with self.assertRaises(ValueError):self.run_gate()
    def test_actual_artifact_drift(self):
        (self.art/"stock.step").write_bytes(b"changed")
        with self.assertRaises(ValueError):self.run_gate()
    def test_coordinated_candidate_artifact_repin(self):
        p="stock.step";b=b"changed"
        (self.art/p).write_bytes(b)
        for r in self.man["artifacts"]:
            if r["path"]==p:r.update(sha256=hashlib.sha256(b).hexdigest(),bytes=len(b))
        self.rekey()
        with self.assertRaises(ValueError):self.run_gate()
    def test_source_extra_file(self):
        (self.src/"untracked.py").write_text("shadow");
        with self.assertRaises(ValueError):self.run_gate()
    def test_source_extra_directory(self):
        (self.src/"__pycache__").mkdir()
        with self.assertRaises(ValueError):self.run_gate()
    def test_source_changed(self):
        (self.src/"joined_full_ci.py").write_text("fixture modified")
        with self.assertRaises(ValueError):self.run_gate()
    def test_source_symlink(self):
        p=self.src/"joined_full_ci.py";p.unlink();p.symlink_to(self.dep)
        with self.assertRaises(ValueError):self.run_gate()
    def test_artifact_symlink(self):
        p=self.art/"stock.step";p.unlink();p.symlink_to(self.dep)
        with self.assertRaises(ValueError):self.run_gate()
    def test_missing_required_source_even_in_expected_recipe(self):
        self.recipe["source_files"]=[x for x in self.recipe["source_files"] if x["path"]!="lower_v9/seat_upper.py"]
        self.man["recipe"]=copy.deepcopy(self.recipe);self.rekey()
        (self.src/"lower_v9/seat_upper.py").unlink()
        with self.assertRaises(ValueError):self.run_gate()
    def test_resolved_dependency_and_native_binary_drift(self):
        for k,v in (("resolved_distributions",dict(self.runtime["resolved_distributions"],fixture_dependency="0.0.1")),
                    ("native_backend_binary_sha256","c"*64)):
            old=self.runtime[k];self.runtime[k]=v
            with self.assertRaises(ValueError):self.run_gate()
            self.runtime[k]=old
    def test_runtime_mismatch(self):
        self.runtime["python"]="3.12.17"
        with self.assertRaises(ValueError):self.run_gate()
    def test_dependency_lock_mismatch(self):
        self.dep.write_text("modified lock")
        with self.assertRaises(ValueError):self.run_gate()
    def test_tolerance_or_hardware_substitution(self):
        for k,value in (("operations",dict(m.OPS,marker_diameter_mm="0.06")),("hardware",{"policy":"not-integrated","references":["measured6"]})):
            old=copy.deepcopy(self.recipe)
            self.recipe[k]=value;self.man["recipe"]=copy.deepcopy(self.recipe);self.rekey()
            with self.assertRaises(ValueError):self.run_gate()
            self.recipe=old
    def test_manifest_hold(self):
        self.man["status"]="HOLD"
        with self.assertRaises(ValueError):self.run_gate()
    def test_original_receipt_lineage_mismatch(self):
        self.prep["source_commit"]="d"*40;self.update_trusted_receipt()
        with self.assertRaises(ValueError):self.run_gate()
    def test_original_receipt_partial_or_hold(self):
        for status in ("running","HOLD","partial"):
            self.prep["status"]=status;self.update_trusted_receipt()
            with self.assertRaises(ValueError):self.run_gate()
    def test_original_receipt_missing_stage(self):
        self.prep["stages"].pop();self.update_trusted_receipt()
        with self.assertRaises(ValueError):self.run_gate()
    def test_original_receipt_wrong_marker(self):
        self.prep["stages"][-1]["marker_diameter_mm"]=.06;self.update_trusted_receipt()
        with self.assertRaises(ValueError):self.run_gate()
    def test_original_receipt_coordinated_tampering_not_trusted(self):
        self.prep["layout"]["layout_parameters"]["fixture"]=42
        self.receipt.write_bytes(m.canon(self.prep))
        self.man["preparation_receipt_sha256"]=hashlib.sha256(self.receipt.read_bytes()).hexdigest();self.rekey()
        with self.assertRaises(ValueError):self.run_gate()
    def test_bad_key(self):
        self.man["artifact_set_key"]="0"*64
        with self.assertRaises(ValueError):self.run_gate()
    def test_invalid_numeric_and_duplicate_json(self):
        for raw in ('{"x":1,"x":2}','{"x":NaN}','{"x":-0.0}'):
            with self.assertRaises(ValueError):m.strict_load(raw)
if __name__=="__main__":unittest.main()

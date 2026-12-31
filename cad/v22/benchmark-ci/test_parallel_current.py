"""Pure process/proof fixtures; no CAD or production geometry imports."""
import json,os,tempfile,textwrap,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import runner,reporter

FAKE = r'''
import hashlib,json,os,sys,time
from pathlib import Path
part=sys.argv[2];out=Path(sys.argv[-1]);d=out/part;d.mkdir(parents=True)
p=out/"prepare";manifest=p/"manifest.json"
def write(path,value):path.write_text(json.dumps(value))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
k={"event":"stage_call","function":"fake","caller":"fixture","line":1,"context":{}}
print(json.dumps(dict(k,state="START")),flush=True)
if part=="prepare":
    step=p/"stock.step";step.write_bytes(b"fixture")
    write(manifest,{"status":"prepared","source_commit":"a"*40,"source_digest":"b"*64,"variant":"extended54","generated_inputs":[{"path":"stock.step","bytes":7,"sha256":sha(step)}]})
else:
    time.sleep(.12 if part=="left" else .16)
    m=json.loads(manifest.read_text())
    proof={"status":"native engineering proof exact raw topology pass","part":part,"source_commit":m["source_commit"],"source_digest":m["source_digest"],"variant":m["variant"],"source_prepare_manifest_sha256":sha(manifest),"delivered_STEP_material_equivalence":{"passed":True},"rows":[{"stage":"native key cut","key":i} for i in range(1,28)] if part!="center" else []}
    for ext in ("step","stl"):(d/f"{part}.{ext}").write_bytes(b"fake artifact")
    proof.update(step_sha256=sha(d/f"{part}.step"),mesh_sha256=sha(d/f"{part}.stl"))
    proof["delivered_STEP_material_equivalence"]["delivered_STEP_sha256"]=proof["step_sha256"]
    proof["raw_mesh_source"]={"delivered_STEP_sha256":proof["step_sha256"]}
    if os.environ.get("FAKE_BAD_ARTIFACT")==part:(d/f"{part}.stl").write_bytes(b"changed")
    if os.environ.get("FAKE_BAD_PROOF")==part:proof["delivered_STEP_material_equivalence"]["passed"]=False
    if os.environ.get("FAKE_BAD_ID")==part:proof["part"]="other"
    if os.environ.get("FAKE_MUTATE")==part:(p/"stock.step").write_bytes(b"changed")
    write(d/"proof.json",proof)
    if os.environ.get("FAKE_FAIL")==part:sys.exit(3)
print(json.dumps(dict(k,state="RETURN",wall_s=.01)),flush=True)
'''
class ParallelCurrentTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.repo=self.root/"repo";base=self.repo/"cad/v22/dec26-joined-family-full-source-ci";base.mkdir(parents=True)
        (base/"joined_full_ci.py").write_text("# fake")
        self.here=self.root/"here";self.here.mkdir();(self.here/"current_profile.py").write_text(FAKE)
        self.out=self.root/"receipts";self.out.mkdir();self.work=self.root/"work";self.work.mkdir()
    def tearDown(self):self.tmp.cleanup()
    def fixture(self,jobs=2,**overrides):
        a=SimpleNamespace(lane="joined",preset="extended54",parts="left,right,center",keys=21,part_jobs=jobs)
        r={"schema":"tmk.cad.bench.v1","status":"HOLD","lane":"joined","source_commit":"a"*40,"runtime":{},"preset":a.preset,"parts":a.parts,"part_jobs":jobs,"requested_keys_per_side":27,"stages":[]}
        self.r=r;env=dict(os.environ,**overrides)
        with patch.object(runner,"HERE",self.here):
            runner.current(a,self.repo,self.out,self.work,r,env)
        r["status"]="PASS";runner.write(self.out/"receipt.json",r)
        return r
    def test_parallel_verified_all(self):
        r=self.fixture()
        self.assertEqual([x["stage"] for x in r["stages"]],["current-prepare","current-left","current-right","current-center"])
        self.assertEqual([x["status"] for x in r["stages"]],["PASS"]*4)
        self.assertEqual(r["parallel_max_active"],2)
        for p in ("left","right","center"):
            self.assertTrue((self.out/f"part-scheduler/current-{p}/stage.log").is_file())
            self.assertTrue((self.out/f"current-{p}-proof.json").is_file())
        report=reporter.analyze(self.out)
        self.assertEqual(report["status"],"PASS")
        self.assertTrue(any(x["phase"]=="parallel-schedule-wall" and x["status"]=="PASS" for x in report["rows"]))
        self.assertTrue(any(x["temperature"]=="concurrent-source-process" for x in report["rows"]))
    def test_parallel_exit_hold_siblings_still_qualified(self):
        with self.assertRaises(ValueError):self.fixture(FAKE_FAIL="left")
        r=json.loads((self.out/"receipt.json").read_text())
        self.assertEqual(r["status"],"HOLD")
        self.assertEqual([x["status"] for x in r["stages"]],["PASS","HOLD_EXIT","PASS","PASS"])
        self.assertEqual(reporter.analyze(self.out)["status"],"HOLD")
        self.assertTrue((self.out/"partial-left-proof.json").is_file())
        r["status"]="PASS";runner.write(self.out/"receipt.json",r)
        with self.assertRaises(ValueError):reporter.analyze(self.out)
    def test_parallel_zero_exit_bad_proof_holds(self):
        with self.assertRaises(ValueError):self.fixture(FAKE_BAD_PROOF="right")
        r=json.loads((self.out/"receipt.json").read_text())
        self.assertEqual([x["status"] for x in r["stages"]],["PASS","PASS","HOLD_PROOF","PASS"])
        self.assertEqual(reporter.analyze(self.out)["status"],"HOLD")
    def test_parallel_artifact_digest_mismatch_holds(self):
        with self.assertRaises(ValueError):self.fixture(FAKE_BAD_ARTIFACT="right")
        self.assertEqual(self.r["stages"][2]["status"],"HOLD_PROOF")
    def test_parallel_wrong_part_holds(self):
        with self.assertRaises(ValueError):self.fixture(FAKE_BAD_ID="right")
        self.assertEqual(self.r["stages"][2]["status"],"HOLD_PROOF")
    def test_parallel_preparation_mutation_holds_all(self):
        with self.assertRaises(ValueError):self.fixture(FAKE_MUTATE="left")
        self.assertEqual([x["status"] for x in self.r["stages"]],["PASS","HOLD_PREPARATION_CHANGED","HOLD_PREPARATION_CHANGED","HOLD_PREPARATION_CHANGED"])
    def test_default_unchanged_fail_fast(self):
        with self.assertRaises(RuntimeError):self.fixture(jobs=1,FAKE_FAIL="left")
        self.assertEqual([x["status"] for x in self.r["stages"]],["PASS","HOLD_EXIT"])
        self.assertFalse((self.work/"current/right").exists())
        self.assertFalse((self.out/"part-scheduler").exists())
    def test_reporter_cancelled_nested_log(self):
        r=self.fixture()
        row=r["stages"][1];row["status"]="HOLD_CANCELLED";r["status"]="HOLD"
        runner.write(self.out/"receipt.json",r)
        self.assertEqual(reporter.analyze(self.out)["status"],"HOLD")
        row["log"]="current-left.log";runner.write(self.out/"receipt.json",r)
        with self.assertRaises(ValueError):reporter.analyze(self.out)
if __name__=="__main__":unittest.main()

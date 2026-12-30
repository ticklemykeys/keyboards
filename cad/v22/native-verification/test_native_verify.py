"""Actual CLI self-tests using synthetic native fixtures only."""
import hashlib,json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
import cadquery as cq

HERE=Path(__file__).resolve().parent
CLI=HERE/"native_verify.py"
COMMIT="a"*40
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class CLIProof(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.root=Path(self.t.name)
  self.src=self.root/"source";self.src.mkdir()
  (self.src/"model.py").write_text("# model fixture\n");(self.src/"layout.json").write_text('{"rows":3}')
  self.source_digest=json.loads(subprocess.check_output([sys.executable,"-B",str(CLI),"source-manifest",str(self.src)]))["source_digest"]
  self.a=cq.Solid.makeBox(10,10,10)
  self.tool=cq.Solid.makeBox(1,1,11,cq.Vector(1,1,-.5))
  self.after=self.a.cut(self.tool)
  self.before_file=self.brep("before",self.a);self.tool_file=self.brep("tool",self.tool);self.after_file=self.brep("after",self.after)
  self.idx=0
 def tearDown(self):self.t.cleanup()
 def brep(self,n,s):
  p=self.root/(n+".brep");assert s.exportBrep(str(p));return p
 def run_cli(self,scope,*opts,expected=0,source_digest=None,pyflags=()):
  self.idx+=1;p=self.root/f"receipt{self.idx}.json"
  cmd=[sys.executable,*pyflags,"-B",str(CLI),scope,"--source-root",str(self.src),"--source-commit",COMMIT,"--source-digest",source_digest or self.source_digest,"--receipt",str(p),"--timeout-seconds","45",*map(str,opts)]
  r=subprocess.run(cmd,capture_output=True,text=True)
  self.assertEqual(r.returncode,expected,(r.stdout,r.stderr))
  report=json.loads(r.stdout)
  if p.exists():self.assertEqual(report,json.loads(p.read_text()))
  else:self.assertIn("-O",pyflags)
  self.assertFalse(report["release_authorized"])
  return report
 def assembly(self,after,expected=0,adaptive=False):
  opts=["--before",self.before_file,"--before-sha256",sha(self.before_file),"--after",after,"--after-sha256",sha(after),"--tool",self.tool_file,"--tool-sha256",sha(self.tool_file),"--extent","local"]
  if adaptive:opts.append("--adaptive-diagnostic")
  return self.run_cli("assembly",*opts,expected=expected)
 def test_fast_actual(self):
  r=self.run_cli("fast",self.before_file,"--sha256",sha(self.before_file));self.assertTrue(r["passed"])
 def test_fast_reject_two_solids(self):
  p=self.brep("two",cq.Compound.makeCompound([self.a,cq.Solid.makeBox(1,1,1,cq.Vector(20,0,0))]))
  r=self.run_cli("fast",p,"--sha256",sha(p),expected=1);self.assertFalse(r["passed"])
 def test_fast_reject_extra_face(self):
  face=cq.Face.makePlane(2,2,cq.Vector(20,0,0));p=self.brep("extra",cq.Compound.makeCompound([self.a,face]))
  r=self.run_cli("fast",p,"--sha256",sha(p),expected=1);self.assertFalse(r["passed"])
 def test_non_python_source_change(self):
  (self.src/"layout.json").write_text('{"rows":4}')
  r=self.run_cli("fast",self.before_file,"--sha256",sha(self.before_file),expected=2);self.assertFalse(r["passed"])
 def test_wrong_native_hash(self):
  r=self.run_cli("fast",self.before_file,"--sha256","0"*64,expected=2);self.assertFalse(r["passed"])
 def test_assembly_actual(self):
  r=self.assembly(self.after_file);self.assertTrue(r["passed"]);self.assertEqual(r["extent"],"local")
 def test_equal_mass_wrong_location(self):
  p=self.brep("moved",self.a.cut(self.tool.translate((3,0,0))))
  r=self.assembly(p,expected=1)
  self.assertEqual(r["stages"][-2]["status"],"PASS")
  self.assertGreater(r["stages"][-1]["result"]["missing_mm3"],0)
  self.assertGreater(r["stages"][-1]["result"]["added_mm3"],0)
 def test_default_hold_adaptive_never_promotes(self):
  p=self.brep("wrong",self.a.cut(cq.Solid.makeBox(2,1,11,cq.Vector(1,1,-.5))))
  r=self.assembly(p,expected=1,adaptive=True);self.assertFalse(r["passed"])
  a=next(s["result"]for s in r["stages"]if s["name"]=="adaptive_integration_diagnostic")
  self.assertFalse(a["can_override_default_gate"])
 def test_release_old_hold(self):
  step=self.root/"part.step";stl=self.root/"part.stl";cq.exporters.export(self.a,str(step));self.a.exportStl(str(stl),.05,.1,relative=False)
  opts=["--step",step,"--step-sha256",sha(step),"--stl",stl,"--stl-sha256",sha(stl)]
  r=self.run_cli("release",*opts,"--historical-verdict","HOLD",expected=1)
  self.assertFalse(r["passed"]);self.assertTrue(all(x["status"]=="PASS"for x in r["stages"]))
  r=self.run_cli("release",*opts,"--historical-verdict","PASS")
  self.assertTrue(r["passed"]);self.assertFalse(r["release_authorized"])
 def test_env_bypass_not_possible(self):
  p=self.root/"existing.json";p.write_text("sentinel")
  cmd=[sys.executable,"-B",str(CLI),"fast",str(self.before_file),"--sha256",sha(self.before_file),"--source-root",str(self.src),"--source-commit",COMMIT,"--source-digest",self.source_digest,"--receipt",str(p)]
  r=subprocess.run(cmd,env={**os.environ,"TMK_VERIFY_INTERNAL_WORKER":"1"},capture_output=True,text=True)
  self.assertEqual(r.returncode,2);self.assertEqual(p.read_text(),"sentinel")
 def test_optimized_source_mismatch(self):
  (self.src/"layout.json").write_text('{"rows":4}')
  r=self.run_cli("fast",self.before_file,"--sha256",sha(self.before_file),expected=2,pyflags=("-O",));self.assertFalse(r["passed"])
if __name__=="__main__":unittest.main(verbosity=2)

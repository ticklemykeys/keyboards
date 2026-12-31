"""Pure YAML/text and actual Bash wrapper fixtures, no CAD or network."""
import json,os,re,subprocess,tempfile,unittest
from pathlib import Path
BASELINE="13dc184721562b0ea7f195352a041e7435eea66d"
CANDIDATE="749f920792b809ad32c7882d674deffbabcb25ee"
WORKFLOW=Path(__file__).resolve().parents[3]/".github/workflows/cad-prefix-ab.yml"
TEXT=WORKFLOW.read_text()

def step_blocks():
    # This is intentionally a constrained text fixture for the reviewed
    # workflow layout, not a general YAML parser or a new dependency.
    starts=[m.start() for m in re.finditer(r"^      - (?:name|uses):",TEXT,re.M)]
    return [TEXT[a:b] for a,b in zip(starts,starts[1:]+[len(TEXT)])]
STEPS=step_blocks()
def script(prefix):
    block=next(s for s in STEPS if s.startswith("      - name: "+prefix))
    lines=block.splitlines();start=lines.index("        run: |")+1;out=[]
    for line in lines[start:]:
        if line and not line.startswith("          "):break
        out.append(line[10:] if line else "")
    return "\n".join(out)+"\n"
FAKE=r'''
import json,os,sys
from pathlib import Path
a=sys.argv[1:];assert a[0]=="run"
get=lambda k:a[a.index(k)+1]
assert get("--baseline-commit")=="13dc184721562b0ea7f195352a041e7435eea66d"
assert get("--candidate-commit")=="749f920792b809ad32c7882d674deffbabcb25ee"
assert get("--keys") in ("3","6","12")
p=Path(get("--out"));p.mkdir()
mode=os.environ.get("FIXTURE_MODE","match")
if mode!="missing":
    d={"schema":"tmk.cad.prefix-ab.v1","status":"EXACT_PREFIX_MATCH_ONLY","complete_geometry_qualification":"NOT_EVALUATED","keys":int(get("--keys")),
       "sources":{m:{"commit":get("--"+m+"-commit")} for m in ("baseline","candidate")},
       "baseline":{"status":"BASELINE_PREFIX_ONLY","source_commit":get("--baseline-commit"),"keys":int(get("--keys"))},
       "candidate":{"status":"EXACT_PREFIX_MATCH_ONLY","source_commit":get("--candidate-commit"),"keys":int(get("--keys"))},
       "stages":[{"name":m+"-"+s,"status":"COMPLETE","timeout_s":t,"returncode":0} for m in ("baseline","candidate") for s,t in (("prepare",300),("right",1200))]}
    if mode=="hold":d["status"]="HOLD"
    if mode=="wrong_source":d["sources"]["candidate"]["commit"]="bad"
    if mode=="wrong_keys":d["keys"]=6
    if mode=="qualified":d["complete_geometry_qualification"]="PASS"
    if mode=="failed_stage":d["stages"][1]["status"]="HOLD_TIMEOUT"
    (p/"receipt.json").write_text('{"status":"HOLD","status":"EXACT_PREFIX_MATCH_ONLY"}' if mode=="duplicate" else json.dumps(d))
print("synthetic harness fixture only")
raise SystemExit(7 if mode=="exit" else 0)
'''
class WorkflowTests(unittest.TestCase):
    def test_manual_only_exact_inputs_pins_and_upload_scope(self):
        self.assertTrue(WORKFLOW.is_file())
        trigger=TEXT.split("\non:\n",1)[1].split("\npermissions:\n",1)[0]
        self.assertEqual(re.findall(r"^  ([a-z_]+):",trigger,re.M),["workflow_dispatch"])
        self.assertIn("options: ['3', '6', '12']",trigger)
        permissions=TEXT.split("\npermissions:\n",1)[1].split("\nconcurrency:\n",1)[0].strip()
        self.assertEqual(permissions,"contents: read")
        jobs=TEXT.split("\njobs:\n",1)[1]
        self.assertEqual(re.findall(r"^  ([a-z-]+):\s*$",jobs,re.M),["prefix-ab"])
        self.assertIn("timeout-minutes: 90",jobs)
        self.assertNotRegex(jobs,r"(?m)^    strategy:")
        checkouts=[s for s in STEPS if "actions/checkout@" in s]
        refs=[re.search(r"(?m)^          ref: (.+)$",s) for s in checkouts]
        self.assertEqual([x.group(1) if x else None for x in refs],[None,BASELINE,CANDIDATE])
        self.assertTrue(all("persist-credentials: false" in s for s in checkouts))
        uses=re.findall(r"(?m)^\s*(?:- )?uses: (.+)$",TEXT)
        self.assertEqual(len(uses),5)
        for action in uses:self.assertRegex(action,r"^actions/[a-z-]+@[a-f0-9]{40}$")
        upload=next(s for s in STEPS if "actions/upload-artifact@" in s)
        self.assertIn("        if: always()",upload)
        paths=upload.split("          path: |\n",1)[1].split("          if-no-files-found:",1)[0].splitlines()
        self.assertTrue(paths and all(x.strip().endswith((".json",".log")) for x in paths))
        self.assertNotRegex("\n".join(paths),r"\.(step|brep|stl|zip|3mf)")
        self.assertIn("25b191b5762085e402e9c9842cbe199b144e672e",script("Verify exact"))
    def test_bash_scripts_parse(self):
        scripts=0
        for s in STEPS:
            if "        run: |" in s:
                title=s.splitlines()[0].removeprefix("      - name: ")
                r=subprocess.run(["bash","-n"],input=script(title),text=True,capture_output=True)
                self.assertEqual(r.returncode,0,r.stderr);scripts+=1
        self.assertEqual(scripts,4)
    def fixture(self,mode=None,outcome_override=None):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);w=root/"workspace";w.mkdir();b=w/"cad/v22/benchmark-ci";b.mkdir(parents=True)
            (b/"prefix_ab.py").write_text(FAKE)
            env=dict(os.environ,RUNNER_TEMP=str(root),GITHUB_WORKSPACE=str(w),GITHUB_SHA="a"*40,
                     BASELINE_COMMIT=BASELINE,CANDIDATE_COMMIT=CANDIDATE,KEYS="3",FIXTURE_MODE=mode or "match")
            def run(pref):
                return subprocess.run(["bash","-c",script(pref)],env=env,text=True,capture_output=True)
            init=run("Initialize independent");self.assertEqual(init.returncode,0,init.stderr)
            initial=json.loads((root/"prefix-ab-control/workflow-receipt.json").read_text())
            self.assertEqual(initial["status"],"HOLD")
            r=run("Run bounded") if mode is not None else None
            env["PREFIX_OUTCOME"]=outcome_override or ("success" if r and r.returncode==0 else "failure" if r else "skipped")
            end=run("Finalize independent")
            summary=json.loads((root/"prefix-ab-control/workflow-receipt.json").read_text())
            actual=root/"prefix-ab-run/receipt.json"
            return r.returncode if r else None,end.returncode,summary,actual.read_text() if actual.is_file() else None
    def test_exact_match_requires_process_and_harness_status(self):
        rc,end,s,actual=self.fixture("match")
        self.assertEqual((rc,end),(0,0));self.assertEqual(s["status"],"EXACT_PREFIX_MATCH_ONLY")
        self.assertEqual(s["harness_status"],"EXACT_PREFIX_MATCH_ONLY")
        self.assertEqual(json.loads(actual)["status"],"EXACT_PREFIX_MATCH_ONLY")
    def test_process_failure_does_not_promote_match_receipt(self):
        rc,end,s,actual=self.fixture("exit")
        self.assertNotEqual(rc,0);self.assertEqual(end,0);self.assertEqual(s["status"],"HOLD")
        self.assertEqual(s["harness_status"],"EXACT_PREFIX_MATCH_ONLY") # original stays unchanged
    def test_held_or_bad_or_missing_harness_receipts(self):
        for mode in ("hold","missing","duplicate","wrong_source","wrong_keys","qualified","failed_stage"):
            rc,end,s,_=self.fixture(mode)
            self.assertNotEqual(rc,0);self.assertEqual(end,0);self.assertEqual(s["status"],"HOLD")
    def test_skipped_or_cancelled_preserves_hold(self):
        for mode,outcome in ((None,"skipped"),("match","cancelled")):
            _,end,s,_=self.fixture(mode,outcome)
            self.assertEqual(end,0);self.assertEqual(s["status"],"HOLD")
    def test_nominal_success_but_missing_receipt_fails_finalizer(self):
        _,end,s,_=self.fixture(None,"success")
        self.assertNotEqual(end,0);self.assertEqual(s["status"],"HOLD")
if __name__=="__main__":unittest.main()

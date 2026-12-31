import json,sys,tempfile,time,threading,unittest
from pathlib import Path
from part_scheduler import Stage,run

CHILD = "import pathlib,sys,time; p=pathlib.Path(sys.argv[1]); print('start',flush=True); time.sleep(float(sys.argv[2])); p.write_text('finished'); print('end',flush=True); sys.exit(int(sys.argv[3]))"

class SchedulerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def stage(self,n,delay=.08,rc=0,timeout=2):
        d=self.root/n;d.mkdir()
        return Stage(n,(sys.executable,"-c",CHILD,str(d/"done"),str(delay),str(rc)),d,timeout)
    def validate(self,result,where):
        read=json.loads((where/"receipt.json").read_text())
        self.assertEqual(read,result)
        self.assertFalse(list(where.rglob(".receipt-*.tmp")))
        for r in read["stages"]:
            self.assertEqual(json.loads((where/r["stage"]/"receipt.json").read_text()),r)
    def test_default_serial(self):
        loc=self.root/"aggregate";r=run([self.stage("left"),self.stage("right")],loc)
        self.assertEqual(r["jobs"],1);self.assertEqual(r["max_active"],1)
        a,b=r["stages"];self.assertLessEqual(a["finished_monotonic"],b["started_monotonic"])
        self.assertEqual(r["status"],"EXECUTION_COMPLETE");self.validate(r,loc)
    def test_default_preserves_fail_fast(self):
        loc=self.root/"aggregate";r=run([self.stage("right",rc=3),self.stage("center")],loc)
        self.assertEqual([v["status"] for v in r["stages"]],["HOLD_EXIT","NOT_RUN_AFTER_HOLD"])
        self.assertFalse((self.root/"center"/"done").exists());self.assertEqual(r["status"],"HOLD")
        self.validate(r,loc)
    def test_parallel_failure_and_sibling_completion_atomic(self):
        loc=self.root/"aggregate";children=[self.stage("left",.20,5),self.stage("right",.40),self.stage("center",.12)]
        errors=[];count=[0];done=threading.Event()
        def reader():
            while not done.is_set():
                p=loc/"receipt.json"
                if p.exists():
                    try:
                        v=json.loads(p.read_text());assert len(v["stages"])==3;count[0]+=1
                    except Exception as e:errors.append(repr(e))
                time.sleep(.002)
        thread=threading.Thread(target=reader);thread.start()
        try:r=run(children,loc,jobs=2)
        finally:done.set();thread.join()
        self.assertGreater(count[0],0);self.assertEqual(errors,[])
        a,b,c=r["stages"];self.assertEqual(r["max_active"],2)
        self.assertLess(b["started_monotonic"],a["finished_monotonic"])
        self.assertEqual([x["status"] for x in (a,b,c)],["HOLD_EXIT","EXIT_ZERO","EXIT_ZERO"])
        self.assertGreaterEqual(c["started_monotonic"],a["finished_monotonic"])
        self.assertEqual(r["status"],"HOLD")
        self.assertTrue((self.root/"right/done").is_file());self.assertTrue((self.root/"center/done").is_file())
        self.validate(r,loc)
    def test_parallel_timeout_sibling_success(self):
        loc=self.root/"aggregate";r=run([self.stage("left",2,timeout=.10),self.stage("right",.30)],loc,jobs=2)
        a,b=r["stages"];self.assertEqual(a["status"],"HOLD_TIMEOUT")
        self.assertLess(a["returncode"],0);self.assertEqual(b["status"],"EXIT_ZERO")
        self.assertFalse((self.root/"left/done").exists());self.assertTrue((self.root/"right/done").is_file())
        self.assertEqual(r["status"],"HOLD");self.validate(r,loc)
    def test_timeout_kills_nested_process_group(self):
        loc=self.root/"aggregate"
        flag=self.root/"grandchild-done"
        grand="import pathlib,time,sys; time.sleep(.50); pathlib.Path(sys.argv[1]).write_text('leaked')"
        child="import subprocess,sys,time; subprocess.Popen([sys.executable,'-c',sys.argv[1],sys.argv[2]]); print('spawned',flush=True); time.sleep(2)"
        bad=Stage("left",(sys.executable,"-c",child,grand,str(flag)),self.root,.15)
        r=run([bad,self.stage("center",.10)],loc,jobs=2)
        self.assertEqual([x["status"] for x in r["stages"]],["HOLD_TIMEOUT","EXIT_ZERO"])
        self.assertIn("spawned",(loc/"left/stage.log").read_text())
        time.sleep(.55);self.assertFalse(flag.exists());self.validate(r,loc)
    def test_leader_zero_with_live_descendant_holds(self):
        loc=self.root/"aggregate";flag=self.root/"grandchild-leak"
        grand="import pathlib,time,sys; time.sleep(.50); pathlib.Path(sys.argv[1]).write_text('leaked')"
        child="import subprocess,sys; subprocess.Popen([sys.executable,'-c',sys.argv[1],sys.argv[2]]); print('spawned',flush=True)"
        bad=Stage("left",(sys.executable,"-c",child,grand,str(flag)),self.root,2)
        r=run([bad,self.stage("right",.10)],loc,jobs=2)
        self.assertEqual([x["status"] for x in r["stages"]],["HOLD_DESCENDANT","EXIT_ZERO"])
        time.sleep(.55);self.assertFalse(flag.exists());self.validate(r,loc)
    def test_receipt_failure_kills_all_groups_before_logging(self):
        loc=self.root/"aggregate";children=[self.stage("left",1),self.stage("right",1)]
        def fail(state):
            if state["max_active"]==2:raise OSError("fixture disk failure")
        with self.assertRaises(OSError):run(children,loc,jobs=2,on_update=fail)
        time.sleep(1.1)
        self.assertFalse((self.root/"left/done").exists());self.assertFalse((self.root/"right/done").exists())
        state=json.loads((loc/"receipt.json").read_text())
        self.assertEqual(state["status"],"HOLD")
        self.assertEqual([x["status"] for x in state["stages"]],["HOLD_CANCELLED","HOLD_CANCELLED"])
    def test_conservative_deadline_observed_late(self):
        loc=self.root/"aggregate"
        # Delay parent observation past deadline while leader exits promptly.
        def delay(state):
            if state["max_active"]==1 and state["stages"][0]["status"]=="RUNNING":time.sleep(.15)
        r=run([self.stage("left",.01,timeout=.10)],loc,on_update=delay)
        self.assertEqual(r["stages"][0]["status"],"HOLD_TIMEOUT")
    def test_parallel_spawn_failure_does_not_abort_sibling(self):
        loc=self.root/"aggregate";bad=Stage("left",("/path/that/does/not/exist",),self.root,2)
        r=run([bad,self.stage("center")],loc,jobs=2)
        self.assertEqual([x["status"] for x in r["stages"]],["HOLD_START","EXIT_ZERO"])
        self.assertEqual(r["status"],"HOLD");self.validate(r,loc)
    def test_max_jobs_and_fresh_dir(self):
        s=self.stage("left");loc=self.root/"aggregate";with_invalid=self.root/"no-created"
        with self.assertRaises(ValueError):run([s],with_invalid,jobs=3)
        self.assertFalse(with_invalid.exists())
        with self.assertRaises(ValueError):run([s,s],with_invalid,jobs=2)
        self.assertFalse(with_invalid.exists())
        run([s],loc)
        with self.assertRaises(FileExistsError):run([s],loc)
        self.assertEqual(json.loads((loc/"receipt.json").read_text())["status"],"EXECUTION_COMPLETE")

if __name__=="__main__":unittest.main()

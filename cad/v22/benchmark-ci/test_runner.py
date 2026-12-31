import hashlib,json,os,sys,tempfile,unittest
from pathlib import Path
from runner import checked_copy,run_stage,write,new_dir,require,PREFIXES,mesh_diagnostic_status,key_request
class RunnerTests(unittest.TestCase):
    def test_source_digest_and_traversal(self):
        with tempfile.TemporaryDirectory()as d:
            p=Path(d);src=p/"src";src.mkdir();(src/"test.py").write_text("print(1)")
            dst=p/"dst";dst.mkdir();s=hashlib.sha256((src/"test.py").read_bytes()).hexdigest()
            checked_copy(src,dst,[{"path":"test.py","sha256":s}]);self.assertEqual((dst/"test.py").read_bytes(),(src/"test.py").read_bytes())
            with self.assertRaises(ValueError):checked_copy(src,dst,[{"path":"test.py","sha256":"0"*64}])
            with self.assertRaises(ValueError):checked_copy(src,dst,[{"path":"../test.py","sha256":s}])
    def test_fail_closed_stage_records(self):
        with tempfile.TemporaryDirectory()as d:
            p=Path(d);r={"stages":[]}
            run_stage("ok",[sys.executable,"-c","print('ok')"],p,5,r,p,os.environ)
            with self.assertRaises(RuntimeError):run_stage("fail",[sys.executable,"-c","raise SystemExit(3)"],p,5,r,p,os.environ)
            with self.assertRaises(RuntimeError):run_stage("timeout",[sys.executable,"-c","import time; time.sleep(10)"],p,.1,r,p,os.environ)
            x=json.loads((p/"receipt.json").read_text())
            self.assertEqual([z["status"]for z in x["stages"]],["PASS","HOLD_EXIT","HOLD_TIMEOUT"])
            self.assertEqual(x["stages"][1]["returncode"],3)
            self.assertTrue((p/"timeout.log").exists())
    def test_mesh_gate_rejects_uncut_stock_and_missing_void(self):
        hit=[{"passed":True}];filled=[{"passed":False}]
        self.assertEqual(mesh_diagnostic_status(True,0,hit,hit),"HOLD_BOUNDS_OR_WITNESS")
        self.assertEqual(mesh_diagnostic_status(True,10,hit,filled),"HOLD_BOUNDS_OR_WITNESS")
        self.assertEqual(mesh_diagnostic_status(True,10,hit,[]),"HOLD_BOUNDS_OR_WITNESS")
        self.assertEqual(mesh_diagnostic_status(False,10,hit,hit),"HOLD_BOUNDS_OR_WITNESS")
        self.assertEqual(mesh_diagnostic_status(True,10,hit,hit),"MESH_DIAGNOSTIC_PASS")
    def test_lane_specific_key_request(self):
        self.assertEqual(key_request("historical","extended54","center",6),{"requested_keys":6})
        for preset,n in (("narrow36",18),("wide36",18),("extended54",27)):
            for parts in ("right","left","right,center","left,right,center"):
                self.assertEqual(key_request("joined",preset,parts,21),{"requested_keys_per_side":n})
            self.assertEqual(key_request("joined",preset,"center",21),{"requested_keys_per_side":None})
        self.assertEqual(key_request("compact","extended54","right",21),{"requested_keys_per_side":18})
        self.assertEqual(key_request("compact","extended54","center",21),{"requested_keys_per_side":None})
        for lane in ("synthetic","mesh"):
            self.assertEqual(key_request(lane,"extended54","right",21),{})
    def test_fresh_and_prefix(self):
        with tempfile.TemporaryDirectory()as d:
            p=Path(d)/"fresh";new_dir(p)
            with self.assertRaises(FileExistsError):new_dir(p)
        self.assertEqual(PREFIXES,(3,6,12,18,21))
        with self.assertRaises(ValueError):require(False,"HOLD")
if __name__=="__main__":unittest.main()

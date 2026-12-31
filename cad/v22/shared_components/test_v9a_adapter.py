from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import v9a_adapter as adapter

class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        self.root=Path(self.t.name)
    @patch.object(adapter,"load_manifest",return_value={})
    @patch.object(adapter,"verify",return_value={"passed":False})
    @patch.object(adapter.subprocess,"run")
    def test_drift_refuses_before_output(self,run,verify,lock):
        out=self.root/"never"
        with self.assertRaises(ValueError):adapter.build(self.root,out)
        self.assertFalse(out.exists());run.assert_not_called()
    @patch.object(adapter,"load_manifest",return_value={})
    @patch.object(adapter,"verify",return_value={"passed":True})
    @patch.object(adapter.subprocess,"run")
    def test_existing_output_not_overwritten(self,run,verify,lock):
        out=self.root/"existing";out.mkdir();p=out/"keep";p.write_text("unchanged")
        with self.assertRaises(FileExistsError):adapter.build(self.root,out)
        self.assertEqual(p.read_text(),"unchanged");run.assert_not_called()
    @patch.object(adapter,"load_manifest",return_value={})
    @patch.object(adapter,"verify",return_value={"passed":True})
    @patch.dict(os.environ,{"PYTHONPATH":"/wrong/variant"})
    def test_child_isolated_and_no_parent_import_mutation(self,verify,lock):
        rows=[]
        def fake_run(cmd,**kw):
            self.assertEqual(cmd[:3],[sys.executable,"-I","-B"])
            self.assertNotIn("PYTHONPATH",kw["env"])
            self.assertEqual(kw["cwd"],Path(cmd[-2]))
            rows.append(cmd[-1])
            d=Path(cmd[-2]);(d/"receipt.json").write_text(json.dumps({
            "marker_diameter_mm":.05,"volume_mm3":1.0,"solid_count":1,"bounds_mm":[0]*6,
            "brep_sha256":"a"*64,"raw_mesh_sha256":"b"*64}))
        before=sys.path[:]
        with patch.object(adapter.subprocess,"run",side_effect=fake_run):
            proof=adapter.build(self.root,self.root/"new",compare_joined=True)
        self.assertTrue(proof["passed"]);self.assertEqual(rows,["canonical","joined_reference"]);self.assertEqual(sys.path,before)

    @patch.object(adapter,"load_manifest",return_value={})
    @patch.object(adapter,"verify",return_value={"passed":True})
    @patch.object(adapter.subprocess,"run")
    def test_driver_rejects_dangling_output_symlink(self,run,verify,lock):
        out=self.root/"link";target=self.root/"target"
        out.symlink_to(target,target_is_directory=True)
        with self.assertRaises(ValueError):adapter.build(self.root,out)
        self.assertFalse(target.exists());run.assert_not_called()

class DirectWorkerTests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        self.root=Path(self.t.name).resolve()
        self.out=self.root/"canonical";self.out.mkdir()
        self.worker=Path(adapter.__file__).resolve().parent/"v9a_worker.py"
    def run_worker(self, *, flags=("-I","-B"), cwd=None, out=None, mode="canonical"):
        result=subprocess.run([sys.executable,*flags,str(self.worker),str(self.root),
                               str(out if out is not None else self.out),mode],
                              cwd=cwd if cwd is not None else self.out,
                              capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        return result.stderr
    def test_optimized_direct_worker_rejected_before_files(self):
        err=self.run_worker(flags=("-O","-I","-B"))
        self.assertIn("refuses optimized Python",err)
        self.assertEqual(list(self.out.iterdir()),[])
    def test_occupied_direct_worker_preserves_every_output(self):
        for n in ("V9a-ISOLATED-ENGINEERING-NOT-PRINT.brep","V9a-ISOLATED-ENGINEERING-NOT-PRINT.stl","receipt.json"):
            with self.subTest(n=n):
                p=self.out/n;p.write_bytes(b"keep")
                self.assertIn("occupied or unsafe",self.run_worker())
                self.assertEqual(p.read_bytes(),b"keep")
                p.unlink()
    def test_wrong_cwd_or_mode_directory(self):
        self.assertIn("current fresh mode directory",self.run_worker(cwd=self.root))
        self.assertIn("current fresh mode directory",self.run_worker(mode="joined_reference"))
    def test_symlink_output_and_symlink_log_rejected(self):
        alias=self.root/"linked";alias.symlink_to(self.out,target_is_directory=True)
        self.assertIn("not a symlink",self.run_worker(out=alias))
        target=self.root/"not-created"
        s=self.out/"V9a-ISOLATED-ENGINEERING-NOT-PRINT.stl";s.symlink_to(target)
        self.assertIn("occupied or unsafe",self.run_worker())
        self.assertTrue(s.is_symlink());self.assertFalse(target.exists());s.unlink()
        log=self.out/"build.log";log.symlink_to(target)
        self.assertIn("occupied or unsafe",self.run_worker())
        self.assertFalse(target.exists())
    def test_parent_log_allowed_but_not_source_authority(self):
        log=self.out/"build.log";log.write_text("untouched")
        self.assertIn("source identity mismatch",self.run_worker())
        self.assertEqual(log.read_text(),"untouched")
        self.assertEqual(list(self.out.iterdir()),[log])

if __name__=="__main__":unittest.main()

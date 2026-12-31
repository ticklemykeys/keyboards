import builtins,json,subprocess
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch
import compare_layout_adapter as compare
from layout_adapter import layout_module, COMPONENT
from verify import SCHEMA,git_blob_sha1

FIXTURE=b"""from dataclasses import dataclass
@dataclass(frozen=True)
class Layout:
    pitch: float=19
def build(p=Layout()): return [p.pitch]
def rotate(x,y,degrees): return x,y
"""
class LayoutAdapterTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name).resolve()
        self.c="cad/v22/joined/layout_exact.py";self.a="cad/v22/compact/layout_exact.py"
        for f in (self.c,self.a):
            p=self.root/f;p.parent.mkdir(parents=True);p.write_bytes(FIXTURE)
        self.manifest=self.root/"manifest.json"
        self.manifest.write_text(json.dumps({"schema":SCHEMA,"reference_commit":"a"*40,
          "components":[{"id":COMPONENT,"canonical":self.c,"aliases":[self.a],"git_blob_sha1":git_blob_sha1(FIXTURE)}]}))
    def test_qualified_import_keeps_legacy_module_and_path(self):
        fake=types.ModuleType("layout_exact");before=sys.path[:]
        with patch.dict(sys.modules,{"layout_exact":fake}):
            m=layout_module(self.root,self.manifest)
            self.assertEqual(m.build(m.Layout(pitch=18)),[18])
            self.assertIs(layout_module(self.root,self.manifest),m)
            self.assertIs(sys.modules["layout_exact"],fake)
            self.assertEqual(sys.path,before)
            self.assertNotEqual(m.__name__,"layout_exact")
            self.assertFalse(list(self.root.rglob("*.pyc")))
    def test_drift_refuses_before_reusing_cache(self):
        m=layout_module(self.root,self.manifest)
        (self.root/self.a).write_bytes(b"changed")
        with self.assertRaises(ValueError):layout_module(self.root,self.manifest)
        self.assertEqual(m.build(),[19])
    def test_canonical_bytes_need_exact_hash(self):
        (self.root/self.c).write_bytes(b"raise RuntimeError('must not execute')")
        with self.assertRaises(ValueError):layout_module(self.root,self.manifest)

class CompareSafetyTests(unittest.TestCase):
    setUp=LayoutAdapterTests.setUp
    def test_optimized_direct_rejected_before_arguments_or_receipt(self):
        receipt=self.root/"new.json"
        run=subprocess.run([sys.executable,"-O","-B",str(Path(compare.__file__)),
                            "--root",str(self.root),"--receipt",str(receipt)],capture_output=True,text=True)
        self.assertNotEqual(run.returncode,0)
        self.assertIn("unoptimized Python",run.stderr)
        self.assertFalse(receipt.exists())
    def test_existing_and_dangling_receipts_refused(self):
        keep=self.root/"old.json";keep.write_text("keep")
        dangling=self.root/"dangling.json";dangling.symlink_to(self.root/"missing")
        for p in (keep,dangling):
            with self.assertRaises(RuntimeError):compare.write_receipt(p,{"pass":True})
        self.assertEqual(keep.read_text(),"keep")
        self.assertTrue(dangling.is_symlink())
        self.assertFalse((self.root/"missing").exists())
    def test_symlink_parent_and_traversal_refused(self):
        d=self.root/"real";d.mkdir()
        link=self.root/"link";link.symlink_to(d,target_is_directory=True)
        for p in (link/"new.json",d/".."/"new.json"):
            with self.assertRaises(RuntimeError):compare.write_receipt(p,{"pass":True})
        self.assertFalse(list(d.iterdir()))
    def test_exclusive_creation_protects_late_existing_file(self):
        p=self.root/"late.json"
        with patch.object(compare,"validate_receipt",return_value=p):
            p.write_text("late")
            with self.assertRaises(FileExistsError):compare.write_receipt(p,{"pass":True})
        self.assertEqual(p.read_text(),"late")
    def test_missing_legacy_family_import_restores_path(self):
        # Pure fake 21-row layout, not CAD. Enter the family branch then
        # force the import itself to fail after insertion.
        data=b"""from dataclasses import dataclass
@dataclass(frozen=True)
class Layout:
    pitch: float=19
    shoulder_gap: float=140
    cluster_yaw: float=6
def build(p=Layout()): return [p.pitch]*21
def rotate(x,y,degrees): return x,y
"""
        for f in (self.c,self.a):(self.root/f).write_bytes(data)
        lock=json.loads(self.manifest.read_text());lock["components"][0]["git_blob_sha1"]=git_blob_sha1(data)
        self.manifest.write_text(json.dumps(lock))
        canonical=layout_module(self.root,self.manifest)
        before=sys.path[:];receipt=self.root/"failed.json"
        original_import=builtins.__import__
        def fail_family(name,*args,**kwargs):
            if name=="family":
                self.assertEqual(sys.path[0],str((self.root/self.c).parent))
                raise ImportError("fixture family failure")
            return original_import(name,*args,**kwargs)
        with patch.object(compare,"load_manifest",return_value=lock),patch.object(compare,"layout_module",return_value=canonical),patch.object(sys,"argv",["compare","--root",str(self.root),"--receipt",str(receipt)]),patch("builtins.__import__",side_effect=fail_family):
            with self.assertRaisesRegex(ImportError,"fixture family failure"):compare.main()
        self.assertEqual(sys.path,before)
        self.assertFalse(receipt.exists())

if __name__=="__main__":unittest.main()

import json
from pathlib import Path
import sys,tempfile,types,unittest
from unittest.mock import patch
from outer_stock_adapter import outer_module,COMPONENT
from verify import SCHEMA,git_blob_sha1

FIXTURE=b"""from dataclasses import dataclass
@dataclass(frozen=True)
class Outer:
    half_width: float=180
def outline(p):return [p.half_width]
def wrist_tool(p):return p
def build(p=Outer()):return p
def outer_perimeter(s):return s
"""
class OuterAdapterTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve()
        self.c="cad/v22/joined/case_outer.py";self.a="cad/v22/compact/case_outer.py"
        for f in (self.c,self.a):
            p=self.root/f;p.parent.mkdir(parents=True);p.write_bytes(FIXTURE)
        self.manifest=self.root/"manifest.json"
        self.manifest.write_text(json.dumps({"schema":SCHEMA,"reference_commit":"a"*40,
            "components":[{"id":COMPONENT,"canonical":self.c,"aliases":[self.a],"git_blob_sha1":git_blob_sha1(FIXTURE)}]}))
    def test_qualified_identity(self):
        old=types.ModuleType("case_outer");before=sys.path[:]
        with patch.dict(sys.modules,{"case_outer":old}):
            m=outer_module(self.root,self.manifest)
            self.assertEqual(m.outline(m.Outer()),[180])
            self.assertIs(outer_module(self.root,self.manifest),m)
            self.assertIs(sys.modules["case_outer"],old)
            self.assertEqual(sys.path,before)
            self.assertFalse(list(self.root.rglob("*.pyc")))
    def test_alias_drift_refused_before_cached_return(self):
        outer_module(self.root,self.manifest)
        (self.root/self.a).write_bytes(b"drift")
        with self.assertRaises(ValueError):outer_module(self.root,self.manifest)
    def test_canonical_drift(self):
        (self.root/self.c).write_bytes(b"raise RuntimeError('must not execute')")
        with self.assertRaises(ValueError):outer_module(self.root,self.manifest)
if __name__=="__main__":unittest.main()

import json
from pathlib import Path
import tempfile
import unittest
from verify import load_manifest, verify, canonical_path, git_blob_sha1, SCHEMA

class LockTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.data = b"marker_diameter = .05\n"
        self.c = "cad/v22/a/seat_upper.py"
        self.a = "cad/v22/b/seat_upper.py"
        for p in [self.c, self.a]:
            q = self.root / p
            q.parent.mkdir(parents=True, exist_ok=True)
            q.write_bytes(self.data)
        self.manifest = {"schema": SCHEMA, "reference_commit": "a"*40,
                         "components": [{"id": "mx_v9a.seat_upper", "canonical": self.c,
                                         "aliases": [self.a], "git_blob_sha1": git_blob_sha1(self.data)}]}
    def manifest_path(self):
        p = self.root / "manifest.json"
        p.write_text(json.dumps(self.manifest))
        return p
    def test_known_git_blob(self):
        self.assertEqual(git_blob_sha1(b"hello\n"), "ce013625030ba8dba906f756967f9e9ca394464a")
    def test_verify_and_resolve(self):
        m = load_manifest(self.manifest_path())
        self.assertTrue(verify(self.root, m)["passed"])
        self.assertEqual(canonical_path(self.root,m,"mx_v9a.seat_upper"), self.root / self.c)
    def test_mutated_alias_fails(self):
        (self.root / self.a).write_bytes(b"marker_diameter = .25\n")
        m = load_manifest(self.manifest_path())
        self.assertFalse(verify(self.root,m)["passed"])
        with self.assertRaises(ValueError):
            canonical_path(self.root,m,"mx_v9a.seat_upper")
    def test_missing_or_mutated_canonical_fails(self):
        (self.root/self.c).unlink()
        self.assertFalse(verify(self.root,load_manifest(self.manifest_path()))["passed"])
        (self.root/self.c).write_bytes(b"bad\n")
        self.assertFalse(verify(self.root,load_manifest(self.manifest_path()))["passed"])
    def test_path_escape_and_duplicate_rejected(self):
        self.manifest["components"][0]["aliases"] = ["cad/v22/../../outside.py"]
        with self.assertRaises(ValueError): load_manifest(self.manifest_path())
        self.manifest["components"][0]["aliases"] = [self.c]
        with self.assertRaises(ValueError): load_manifest(self.manifest_path())
    def test_same_basename_distinct_component(self):
        other = "cad/v22/c/seat_upper.py"
        alias = "cad/v22/d/seat_upper.py"
        for p in (other,alias):
            (self.root/p).parent.mkdir(parents=True, exist_ok=True)
            (self.root/p).write_bytes(b"another module\n")
        self.manifest["components"].append({"id": "joined_common.seat_upper",
          "canonical": other, "aliases":[alias], "git_blob_sha1":git_blob_sha1(b"another module\n")})
        m=load_manifest(self.manifest_path())
        self.assertTrue(verify(self.root,m)["passed"])
        self.assertEqual(canonical_path(self.root,m,"joined_common.seat_upper"),self.root/other)

if __name__ == "__main__":
    unittest.main()

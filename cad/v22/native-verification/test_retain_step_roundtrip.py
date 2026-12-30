import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import cadquery as cq

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "swarm-validation"))
import step_check


class RetainRoundtrip(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.step = self.root / "box.step"
        cq.exporters.export(cq.Workplane("XY").box(11, 13, 17), str(self.step))
        self.sha = hashlib.sha256(self.step.read_bytes()).hexdigest()
        self.out = self.root / "proof"

    def run_cli(self, inp=None, digest=None):
        result = subprocess.run([sys.executable, str(ROOT / "retain_step_roundtrip.py"),
            str(inp or self.step), "--sha256", digest or self.sha,
            "--retain-roundtrip", str(self.out)], capture_output=True, text=True, timeout=30)
        return result.returncode, json.loads(result.stdout)

    def test_exact_legacy_decision_and_hash(self):
        code, report = self.run_cli()
        self.assertEqual(code, 0, report)
        self.assertEqual(report, json.loads((self.out / "receipt.json").read_text()))
        old = step_check.audit(self.step, 1, report["tolerances"])
        for key in ("original", "roundtrip", "comparison", "passed"):
            self.assertEqual(report[key], json.loads(json.dumps(old[key])))
        checkpoint = json.loads((self.out / "second-export.json").read_text())
        self.assertFalse(checkpoint["passed"])
        self.assertIsNone(checkpoint["roundtrip"])
        self.assertEqual(checkpoint["retained_roundtrip"], report["retained_roundtrip"])
        record = report["retained_roundtrip"]
        self.assertEqual(record["sha256"], hashlib.sha256((self.out / record["path"]).read_bytes()).hexdigest())
        self.assertEqual(self.sha, hashlib.sha256(self.step.read_bytes()).hexdigest())
        self.assertTrue(all(t >= 0 for t in report["timings_seconds"].values()))
        old_receipt = (self.out / "receipt.json").read_bytes()
        code, _ = self.run_cli()
        self.assertEqual(code, 2)
        self.assertEqual(old_receipt, (self.out / "receipt.json").read_bytes())

    def test_existing_empty_directory_refuses(self):
        self.out.mkdir()
        code, _ = self.run_cli()
        self.assertEqual(code, 2)
        self.assertEqual(list(self.out.iterdir()), [])

    def test_wrong_input_hash_retains_failure_only(self):
        code, report = self.run_cli(digest="0" * 64)
        self.assertEqual(code, 2)
        self.assertFalse(report["passed"])
        self.assertEqual(set(x.name for x in self.out.iterdir()), {"receipt.json"})

    def test_multisolid_rejected_before_roundtrip(self):
        a = cq.Workplane("XY").box(3, 4, 5).val()
        b = a.translate((20, 0, 0))
        cq.exporters.export(cq.Compound.makeCompound([a, b]), str(self.step))
        code, report = self.run_cli(digest=hashlib.sha256(self.step.read_bytes()).hexdigest())
        self.assertEqual(code, 1)
        self.assertFalse(report["original"]["passed"])
        self.assertEqual(report["original"]["solid_count"], 2)
        self.assertIsNone(report["retained_roundtrip"])
        self.assertEqual(set(x.name for x in self.out.iterdir()), {"receipt.json"})

    def test_invalid_input_retains_failure_only(self):
        self.step.write_text("not a STEP")
        code, report = self.run_cli(digest=hashlib.sha256(self.step.read_bytes()).hexdigest())
        self.assertEqual(code, 2)
        self.assertFalse(report["passed"])
        self.assertEqual(set(x.name for x in self.out.iterdir()), {"receipt.json"})


if __name__ == "__main__":
    unittest.main()

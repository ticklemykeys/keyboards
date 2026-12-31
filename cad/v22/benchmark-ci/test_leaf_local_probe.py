"""Pure diagnostic boundary fixtures; do not execute CAD."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import leaf_local_probe as m


class ProbeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()

    def tearDown(self):
        self.tmp.cleanup()

    def step(self, *, header=b"A", data=b"#1=CARTESIAN_POINT('',(0.,0.,0.));", end=True):
        return (b"ISO-10303-21;\nHEADER;\n" + header + b";\nENDSEC;\nDATA;\n" + data +
                b"\nENDSEC;\n" + (b"END-ISO-10303-21;\n" if end else b""))

    def test_step_data_exact_excludes_only_header(self):
        a = self.root / "a.step";b = self.root / "b.step"
        a.write_bytes(self.step(header=b"A"))
        b.write_bytes(self.step(header=b"B"))
        self.assertEqual(m.step_data(a), m.step_data(b))
        b.write_bytes(self.step(header=b"B", data=b"#1=CARTESIAN_POINT('',(1.,0.,0.));"))
        self.assertNotEqual(m.step_data(a), m.step_data(b))

    def test_step_data_ambiguous_or_truncated_refused(self):
        p = self.root / "bad.step"
        for raw in (self.step(end=False), self.step(data=b"DATA;"),
                    self.step(data=b"ENDSEC;"), b"ISO-10303-21;\n"):
            p.write_bytes(raw)
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                m.step_data(p)

    def test_unknown_or_changed_observed_path_refused(self):
        p = self.root / "runtime-file";p.write_bytes(b"fixture")
        manifest = {"actual_file_bytes": [m.sha_path(p)]}
        with mock.patch.object(m, "imported_paths", return_value={p}), mock.patch.object(m, "mapped_paths", return_value=set()):
            self.assertEqual(m.check_observed_paths(manifest, []), 1)
            p.write_bytes(b"different bytes")
            with self.assertRaises(ValueError):
                m.check_observed_paths(manifest, [])
            with self.assertRaises(ValueError):
                m.check_observed_paths({"actual_file_bytes": []}, [])

    def test_producer_hold_never_emits_completed_receipt(self):
        out = self.root / "fresh"
        with mock.patch.object(m.leaf, "source_scope", side_effect=ValueError("fixture source rejected")), contextlib.redirect_stdout(io.StringIO()):
            rc = m.produce(self.root, out, self.root/"runtime.json", "0"*64, self.root/"environment.json")
        self.assertEqual(rc, 1)
        report = json.loads((out/"diagnostic.json").read_text())
        self.assertEqual(report["status"], "HOLD")
        self.assertFalse(report["cache_admitted"])
        self.assertFalse(report["release_authorized"])
        self.assertFalse((out/"receipt.json").exists())


if __name__ == "__main__":
    unittest.main()

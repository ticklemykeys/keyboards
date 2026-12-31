"""Pure adversarial byte and Git fixtures; no valid geometry is implied."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

import leaf_identity as m
import prepared_identity as p


def sha(b):
    return hashlib.sha256(b).hexdigest()


class LeafTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Fixture")
        for path in m.CLIP_PATHS | {m.LOCK, "docs/unrelated.md"}:
            file = self.repo / path
            file.parent.mkdir(exist_ok=True, parents=True)
            file.write_text("# fixture only " + path + "\n")
        self.git("add", ".")
        self.git("commit", "-qm", "reviewed fixture")
        self.review = self.git("rev-parse", "HEAD").strip()
        self.runtime = dict(backend="cadquery-ocp", python="fixture-python", platform="fixture-linux",
                            machine="fixture-machine", packages=dict(p.PACKAGES),
                            thread_policy=dict(m.THREADS), resolved_distributions=dict(p.PACKAGES),
                            native_backend_binary_sha256="a"*64, python_executable_sha256="b"*64,
                            environment_manifest_sha256="c"*64)
        self.full = self.scope(m.FULL)
        self.clip = self.scope(m.CLIP)
        self.full_ctx = m.context(self.full, self.runtime)
        self.art = self.root / "artifact"
        self.art.mkdir()
        self.file = self.art / m.ROLE_PATH[m.FULL]
        self.file.write_bytes(b"fixture full artifact; not geometry")
        self.r = dict(schema=m.RECEIPT_SCHEMA, status="ADVISORY_LEAF_COMPLETE",
                      producer_revision=self.review, context=copy.deepcopy(self.full_ctx),
                      leaf_key=m.key(self.full_ctx), checks=dict(m.CHECKS),
                      artifact=dict(path=self.file.name, role=p.ROLES[self.file.name], kind="native-step",
                                    sha256=sha(self.file.read_bytes()), bytes=self.file.stat().st_size))
        self.rpath = self.root / "receipt.json"
        self.pin = self.write_receipt()

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], stderr=subprocess.PIPE).decode()

    def scope(self, leaf):
        return m.source_scope(self.repo, leaf, review=self.review)

    def write_receipt(self):
        b = p.canon(self.r)
        self.rpath.write_bytes(b)
        return sha(b)

    def verify(self, *, pin=None, ctx=None):
        return m.validate_receipt(self.rpath, self.pin if pin is None else pin, self.art,
                                  self.full_ctx if ctx is None else ctx)

    def clip_context(self, **kwargs):
        base = dict(full_scope=self.scope(m.FULL), full_receipt=self.rpath,
                    full_expected_sha=self.pin, full_artifact_root=self.art)
        base.update(kwargs)
        return m.context(self.scope(m.CLIP), self.runtime, **base)

    def test_exact_full_and_clip_dependency(self):
        result = self.verify()
        self.assertEqual(result["status"], "ADVISORY_LEAF_IDENTITY_ONLY")
        self.assertFalse(result["cache_admitted"])
        self.assertFalse(result["release_authorized"])
        clip = self.clip_context()
        self.assertEqual(clip["dependency"]["artifact"], self.r["artifact"])
        self.assertEqual(clip["dependency"]["receipt_sha256"], self.pin)
        self.assertNotEqual(m.key(clip), self.r["leaf_key"])
        a = self.root / "clip-art";a.mkdir()
        f = a / m.ROLE_PATH[m.CLIP];f.write_bytes(b"fixture clipped bytes")
        r = dict(schema=m.RECEIPT_SCHEMA, status="ADVISORY_LEAF_COMPLETE", producer_revision=self.review,
                 context=clip, leaf_key=m.key(clip), checks=dict(m.CHECKS),
                 artifact=dict(path=f.name, role=p.ROLES[f.name], kind="native-step",
                               sha256=sha(f.read_bytes()), bytes=f.stat().st_size))
        q = self.root / "clip.json";q.write_bytes(p.canon(r))
        self.assertEqual(m.validate_receipt(q, sha(q.read_bytes()), a, clip)["leaf"], m.CLIP)

    def test_unrelated_tracked_commit_preserves_full_and_clip_key(self):
        old_clip = m.key(self.clip_context())
        (self.repo / "docs/unrelated.md").write_text("unrelated edit\n")
        self.git("add", ".")
        self.git("commit", "-qm", "unrelated fixture")
        new = self.scope(m.FULL)
        self.assertNotEqual(new["current_revision"], self.full["current_revision"])
        ctx = m.context(new, self.runtime)
        self.assertEqual(m.key(ctx), m.key(self.full_ctx))
        self.assertEqual(self.verify(ctx=ctx)["producer_revision"], self.review)
        self.assertEqual(m.key(self.clip_context()), old_clip)

    def test_unrelated_native_layout_edit_preserves_verified_full_only(self):
        file = self.repo / m.NATIVE / "layout_exact.py"
        file.write_text("# independent layout edit\n")
        ctx = m.context(self.scope(m.FULL), self.runtime)
        self.assertEqual(m.key(ctx), m.key(self.full_ctx))
        self.assertEqual(self.verify(ctx=ctx)["status"], "ADVISORY_LEAF_IDENTITY_ONLY")
        with self.assertRaises(ValueError):
            self.scope(m.CLIP)

    def test_transitive_lower_module_change_fails_closed(self):
        (self.repo / m.LOWER / "pin_tools.py").write_text("# modified lower source\n")
        for leaf in m.LEAVES:
            with self.subTest(leaf=leaf), self.assertRaises(ValueError):
                self.scope(leaf)

    def test_transitive_module_rename_or_delete(self):
        file = self.repo / m.LOWER / "socket_profile.py"
        file.rename(file.with_name("renamed.py"))
        self.git("add", "-A")
        with self.assertRaises((ValueError, RuntimeError)):
            self.scope(m.FULL)
        self.git("reset", "--hard", self.review)
        file.unlink()
        with self.assertRaises((ValueError, RuntimeError)):
            self.scope(m.FULL)

    def test_unknown_dependency_and_empty_dir(self):
        file = self.repo / m.LOWER / "unknown.py"
        file.write_text("# unknown file\n")
        with self.assertRaises((ValueError, RuntimeError)):
            self.scope(m.FULL)
        self.git("add", "-A")
        with self.assertRaises(ValueError):
            self.scope(m.FULL)
        self.git("reset", "--hard", self.review)
        (self.repo / m.LOWER / "unknown_dir").mkdir()
        with self.assertRaises(ValueError):
            self.scope(m.FULL)

    def test_staged_relevant_edit_even_when_working_bytes_restored(self):
        file = self.repo / m.LOWER / "wire_exit.py"
        orig = file.read_bytes()
        file.write_text("# changed staged bytes\n")
        self.git("add", "-A")
        file.write_bytes(orig)
        with self.assertRaises(ValueError):
            self.scope(m.FULL)

    def test_changed_requirements_and_source_link(self):
        file = self.repo / m.LOCK
        file.write_text("# changed runtime lock\n")
        with self.assertRaises(ValueError):
            self.scope(m.FULL)
        self.git("reset", "--hard", self.review)
        native = self.repo / m.LOWER / "wire_exit.py"
        native.unlink()
        native.symlink_to(file)
        with self.assertRaises((ValueError, RuntimeError)):
            self.scope(m.FULL)

    def test_runtime_and_operation_mismatch_recomputed_key(self):
        for key in ("native_backend_binary_sha256", "environment_manifest_sha256",
                    "python_executable_sha256"):
            rt = copy.deepcopy(self.runtime)
            rt[key] = "d"*64
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.verify(ctx=m.context(self.full, rt))
        self.r["context"]["operation"]["marker_diameter_mm"] = "0.06"
        self.r["leaf_key"] = m.key(self.r["context"])
        with self.assertRaises(ValueError):
            self.verify(pin=self.write_receipt())

    def test_runtime_policy_and_packages_invalid(self):
        for key, val in (("thread_policy", {}), ("packages", {}), ("resolved_distributions", {}),
                         ("environment_manifest_sha256", "not-a-pin")):
            rt = copy.deepcopy(self.runtime);rt[key] = val
            with self.subTest(key=key), self.assertRaises(ValueError):
                m.context(self.full, rt)

    def test_clip_requires_independent_full_receipt(self):
        with self.assertRaises(ValueError):
            m.context(self.clip, self.runtime)
        with self.assertRaises(ValueError):
            self.clip_context(full_expected_sha="f"*64)
        self.file.write_bytes(b"altered full leaf")
        with self.assertRaises(ValueError):
            self.clip_context()

    def test_clip_key_changes_for_different_valid_full_artifact(self):
        old = m.key(self.clip_context())
        self.file.write_bytes(b"new independently completed fixture")
        self.r["artifact"]["sha256"] = sha(self.file.read_bytes())
        self.r["artifact"]["bytes"] = self.file.stat().st_size
        # This stand-in pin is independently supplied by this fixture's trusted
        # caller, not recaptured from untrusted receipt in production.
        new = self.write_receipt()
        self.assertNotEqual(old, m.key(self.clip_context(full_expected_sha=new)))
        with self.assertRaises(ValueError):
            self.clip_context()  # old pin cannot silently follow new receipt

    def test_tampered_data_and_even_coordinated_receipt_rekey_fails(self):
        self.file.write_bytes(b"new data")
        with self.assertRaises(ValueError):
            self.verify()
        self.r["artifact"]["sha256"] = sha(self.file.read_bytes())
        self.r["artifact"]["bytes"] = self.file.stat().st_size
        self.write_receipt()
        with self.assertRaises(ValueError):
            self.verify()

    def test_incomplete_or_wrong_receipt_even_with_new_independent_pin(self):
        orig = copy.deepcopy(self.r)
        for field, replacement in (("status", "HOLD"), ("checks", {}), ("leaf_key", "0"*64),
                                   ("producer_revision", "unknown")):
            self.r = copy.deepcopy(orig);self.r[field] = replacement
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.verify(pin=self.write_receipt())
        self.r = copy.deepcopy(orig);del self.r["context"]
        with self.assertRaises(ValueError):
            self.verify(pin=self.write_receipt())

    def test_role_path_kind_and_size_refusals(self):
        orig = copy.deepcopy(self.r)
        for field, replacement in (("path", "../lower-native-full.step"), ("role", "mx-v9a-clipped-negative"),
                                   ("kind", "STL"), ("bytes", m.MAX_BYTES+1), ("bytes", 0),
                                   ("bytes", self.file.stat().st_size+1)):
            self.r = copy.deepcopy(orig);self.r["artifact"][field] = replacement
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.verify(pin=self.write_receipt())

    def test_artifact_symlink_extra_and_missing_files(self):
        (self.art / "extra.step").write_text("unexpected")
        with self.assertRaises(ValueError):
            self.verify()
        (self.art / "extra.step").unlink()
        copy_file = self.root / "same-bytes.step"
        copy_file.write_bytes(self.file.read_bytes())
        self.file.unlink()
        with self.assertRaises(ValueError):
            self.verify()
        self.file.symlink_to(copy_file)
        with self.assertRaises(ValueError):
            self.verify()

    def test_actual_oversized_artifact_rejected(self):
        with self.file.open("wb") as stream:
            stream.truncate(m.MAX_BYTES+1)
        self.r["artifact"]["bytes"] = 1  # attempted size lie still refused on actual read
        with self.assertRaises(ValueError):
            self.verify(pin=self.write_receipt())

    def test_duplicate_nonfinite_and_linked_receipt_rejected(self):
        for data in (b'{"x":1,"x":2}', b'{"x":NaN}', b'{"x":-0.0}'):
            self.rpath.write_bytes(data)
            with self.assertRaises(ValueError):
                self.verify(pin=sha(data))
        other = self.root / "other.json"
        other.write_bytes(p.canon(self.r))
        self.rpath.unlink();self.rpath.symlink_to(other)
        with self.assertRaises((RuntimeError, ValueError)):
            self.verify(pin=sha(other.read_bytes()))


if __name__ == "__main__":
    unittest.main()

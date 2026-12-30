#!/usr/bin/env python3
"""Opt-in STEP diagnostic: preserve the same historical checker's roundtrip bytes.

This does not replace the pinned legacy validator or prove signed equivalence.
Output is always a new directory; a failed audit never overwrites prior evidence.
"""
import argparse
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import re
import sys
import time

CHECKER_BLOB = "6b0c78ea14816da4e87a2f6f3ea42b791193f6b1"
TOL = {"bounds_mm": 1e-4, "volume_abs_mm3": 1e-3, "volume_rel": 1e-6}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def checker():
    path = Path(__file__).resolve().parents[1] / "swarm-validation" / "step_check.py"
    b = path.read_bytes()
    if hashlib.sha1(b"blob " + str(len(b)).encode() + bytes([0]) + b).hexdigest() != CHECKER_BLOB:
        raise ValueError("historical STEP checker blob mismatch")
    sys.path.insert(0, str(path.parent))
    import step_check
    if Path(step_check.__file__).resolve() != path:
        raise ValueError("historical STEP checker import path mismatch")
    return step_check


def audit(input_path, expected_sha, output):
    """Run the legacy scalar/topology procedure with persistent evidence."""
    # New directory is the sole write boundary. It must not exist, even empty.
    output.mkdir(exist_ok=False)
    report = {"schema": 1, "scope": "STEP roundtrip scalar/topology diagnostic only",
              "checker_git_blob": CHECKER_BLOB, "tolerances": dict(TOL),
              "input_sha256_expected": expected_sha, "passed": False,
              "original": None, "roundtrip": None, "comparison": None,
              "retained_roundtrip": None, "timings_seconds": {}}
    start = time.perf_counter()
    try:
        before = digest(input_path)
        report["input_sha256"] = before
        if before != expected_sha:
            raise ValueError("input STEP hash mismatch")
        c = checker()
        report["ocp_version"] = version("cadquery-ocp")
        c.Message.DefaultMessenger_s().RemovePrinters(
            c.Message_PrinterOStream.get_type_descriptor_s())
        t = time.perf_counter()
        shape, roots = c.read_step(input_path)
        original = c.inspect(shape, roots, 1)
        report["original"] = original
        report["timings_seconds"]["first_read_inspect"] = time.perf_counter() - t
        if original["passed"]:
            # If writer raises, leave its bytes explicitly identified as partial.
            partial = output / "roundtrip.partial.step"
            retained = output / "roundtrip.step"
            t = time.perf_counter()
            c.write_step(shape, partial)
            partial.rename(retained)
            report["retained_roundtrip"] = {"path": retained.name, "sha256": digest(retained),
                                            "bytes": retained.stat().st_size}
            report["timings_seconds"]["second_export"] = time.perf_counter() - t
            # Persist input identity, first measurement and second-file hash
            # before a potentially long second import. This is NOT a pass.
            with (output / "second-export.json").open("x") as fh:
                json.dump(report, fh, indent=2, allow_nan=False)
                fh.write("\n")
            del shape
            t = time.perf_counter()
            reopened, roots = c.read_step(retained)
            roundtrip = c.inspect(reopened, roots, original["solid_count"])
            report["roundtrip"] = roundtrip
            report["timings_seconds"]["second_read_inspect"] = time.perf_counter() - t
            if roundtrip["passed"]:
                comparison = c.delta(original, roundtrip, TOL)
                matches = c.match_solids(original["solids"], roundtrip["solids"], TOL)
                report["comparison"] = {**comparison, "solid_matches": matches,
                                        "passed": comparison["passed"] and matches is not None}
                report["passed"] = report["comparison"]["passed"]
            if digest(retained) != report["retained_roundtrip"]["sha256"]:
                raise ValueError("retained STEP changed during audit")
        if digest(input_path) != before:
            raise ValueError("input STEP changed during audit")
    except (ImportError, MemoryError, OSError, OverflowError, RuntimeError, ValueError) as error:
        report.update(passed=False, error=str(error) or type(error).__name__)
    finally:
        partial = output / "roundtrip.partial.step"
        if partial.exists():
            report["partial_roundtrip_not_qualified"] = {"path": partial.name,
                "sha256": digest(partial), "bytes": partial.stat().st_size}
        report["timings_seconds"]["total"] = time.perf_counter() - start
        # Exclusive receipt creation, even on audit errors.
        with (output / "receipt.json").open("x") as fh:
            json.dump(report, fh, indent=2, allow_nan=False)
            fh.write("\n")
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("--sha256", required=True)
    p.add_argument("--retain-roundtrip", type=Path, required=True,
                   help="fresh output directory for second STEP and receipt.json")
    a = p.parse_args()
    if not re.fullmatch(r"[a-fA-F0-9]{64}", a.sha256):
        p.error("--sha256 must be a 64-digit hexadecimal digest")
    try:
        result = audit(a.input, a.sha256.lower(), a.retain_roundtrip)
    except (OSError, ValueError) as error:
        print(json.dumps({"passed": False, "error": str(error)}, indent=2))
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0 if result["passed"] else 2 if "error" in result else 1


if __name__ == "__main__":
    raise SystemExit(main())

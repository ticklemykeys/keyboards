"""Read-only shared authored-component lock. No CAD imports, generation or path mutation."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys

SCHEMA = "tmk.shared_component_lock.v1"
HERE = Path(__file__).resolve().parent

def git_blob_sha1(data: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()

def _relative_path(raw: str) -> PurePosixPath:
    p = PurePosixPath(raw)
    if not raw or p.is_absolute() or ".." in p.parts or p.as_posix() != raw or "\\" in raw:
        raise ValueError(f"noncanonical component path: {raw!r}")
    if p.parts[:2] != ("cad", "v22"):
        raise ValueError(f"component path outside cad/v22: {raw!r}")
    return p

def load_manifest(path: Path) -> dict:
    d = json.loads(path.read_text(encoding="utf-8"))
    if d.get("schema") != SCHEMA:
        raise ValueError("unsupported lock schema")
    if not re.fullmatch("[0-9a-f]{40}", d.get("reference_commit", "")):
        raise ValueError("invalid reference commit")
    ids, paths = set(), set()
    components = d.get("components")
    if not isinstance(components, list) or not components:
        raise ValueError("empty component lock")
    for c in components:
        key, sha = c.get("id", ""), c.get("git_blob_sha1", "")
        if not re.fullmatch(r"[a-z0-9_]+\.[a-z0-9_]+", key) or key in ids:
            raise ValueError(f"invalid/duplicate component id {key!r}")
        ids.add(key)
        if not re.fullmatch("[0-9a-f]{40}", sha):
            raise ValueError(f"invalid Git blob for {key}")
        aliases = c.get("aliases")
        if not isinstance(aliases, list) or not aliases:
            raise ValueError(f"missing aliases for {key}")
        for raw in [c["canonical"], *aliases]:
            p = _relative_path(raw)
            if p in paths:
                raise ValueError(f"path appears twice: {raw}")
            paths.add(p)
    return d

def verify(root: Path, manifest: dict) -> dict:
    root = root.resolve(strict=True)
    rows = []
    for c in manifest["components"]:
        for raw in [c["canonical"], *c["aliases"]]:
            p = root / _relative_path(raw)
            row = {"id": c["id"], "path": raw, "expected": c["git_blob_sha1"]}
            try:
                # Refuse symlink aliases; source bytes should be actual checkout files.
                if p.resolve(strict=True) != p or not p.is_file():
                    raise ValueError("symlink or non-regular file")
                row["actual"] = git_blob_sha1(p.read_bytes())
                row["pass"] = row["actual"] == row["expected"]
            except (OSError, ValueError) as ex:
                row["pass"] = False
                row["error"] = str(ex)
            rows.append(row)
    return {"schema": SCHEMA, "reference_commit": manifest["reference_commit"],
            "component_count": len(manifest["components"]), "file_count": len(rows),
            "passed": all(x["pass"] for x in rows), "files": rows}

def canonical_path(root: Path, manifest: dict, component_id: str) -> Path:
    """Resolve a verified existing canonical source path, not a Python import.
    For the first migration tranche all aliases must still byte-match.
    """
    report = verify(root, manifest)
    if not report["passed"]:
        raise ValueError("component source lock mismatch; resolve refused")
    row = next((c for c in manifest["components"] if c["id"] == component_id), None)
    if row is None:
        raise ValueError(f"unknown component id {component_id!r}")
    return root.resolve(strict=True) / _relative_path(row["canonical"])

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=HERE.parents[2])
    parser.add_argument("--manifest", type=Path, default=HERE / "manifest.json")
    parser.add_argument("--resolve", metavar="COMPONENT_ID", help="resolve a canonical path only after full lock verification")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        manifest = load_manifest(args.manifest)
        if args.resolve:
            print(canonical_path(args.root, manifest, args.resolve))
            return 0
        report = verify(args.root, manifest)
    except (OSError, ValueError, KeyError, TypeError) as ex:
        print(f"ERROR {ex}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        for row in report["files"]:
            if not row["pass"]:
                print(f"FAIL {row['path']}: {row.get('actual', row.get('error'))} != {row['expected']}", file=sys.stderr)
        print(f"{'PASS' if report['passed'] else 'FAIL'}: {report['component_count']} components / {report['file_count']} source occurrences")
    return 0 if report["passed"] else 1

if __name__ == "__main__":
    sys.exit(main())

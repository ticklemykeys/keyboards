"""Private, local-test-only single lower-negative producer/consumer diagnostic.

Never reuse a cached imported STEP as a fresh source-native tool. No production,
release, full-board, public artifact or PR authority. Keep outputs private.
"""
import argparse
import hashlib
import importlib
import importlib.metadata as metadata
import json
import math
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import sysconfig
import time

# Explicitly trusted sibling prototype source when run under -I.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import leaf_identity as leaf
import prepared_identity as prepared
import native_boolean_sanity as strict
import dev_preview as preview

SCOPE = "LOCAL TEST ONLY: one source V9a negative; no cache admission, PR, manufacturing or release"
ROOT_PACKAGES = tuple(sorted(prepared.PACKAGES))
MAX_RUNTIME_BYTES = 3 * 1024**3
MAX_RUNTIME_FILE = 512 * 1024**2
MAX_RUNTIME_FILES = 30_000
APPROVED_AUDIT = ("cad/v22/dec26-joined-family-full-source-ci/audit_raw_stl.py",
                  "cad/v22/swarm-validation/raw_check.py",
                  "cad/v22/overnight-mesh-qa/audit_stl.py")
THREADS = leaf.THREADS


def need(ok, msg):
    prepared.need(ok, msg)


def name(s):
    return re.sub(r"[-_.]+", "-", s).lower()


def sha_path(path):
    path = Path(path).resolve(strict=True)
    size = path.stat().st_size
    need(path.is_file() and 0 <= size <= MAX_RUNTIME_FILE, "unexpected runtime file")
    sha, n, _ = prepared.regular_bytes(path)
    need(n == size, "runtime file changed")
    return {"path": str(path), "sha256": sha, "bytes": n}


def write_new(path, value):
    with Path(path).open("xb") as f:
        f.write(prepared.canon(value))


def update_report(path, value):
    tmp = path.with_suffix(".tmp")
    write_new(tmp, value)
    os.replace(tmp, path)


def observed_distributions():
    resolved = {}
    for d in metadata.distributions():
        k = name(d.metadata["Name"])
        need(k not in resolved, "ambiguous runtime distribution: " + k)
        resolved[k] = d.version
    return resolved


def imported_paths():
    paths = set()
    for mod in tuple(sys.modules.values()):
        loc = getattr(mod, "__file__", None)
        if loc and not str(loc).startswith("<"):
            p = Path(loc)
            need(p.is_file(), "imported file unavailable: " + str(p))
            paths.add(p.resolve(strict=True))
        pyc = getattr(mod, "__cached__", None)
        if pyc and Path(pyc).is_file():
            paths.add(Path(pyc).resolve(strict=True))
    return paths


def mapped_paths():
    """Actual file-backed mappings in this Linux process, not all possible dlopen."""
    result = set()
    for line in Path("/proc/self/maps").read_text().splitlines():
        parts = line.split(maxsplit=5)
        if len(parts) != 6 or not parts[-1].startswith("/"):
            continue
        p = Path(parts[-1])
        need(not parts[-1].endswith(" (deleted)") and p.is_file(), "unavailable mapped file")
        result.add(p.resolve(strict=True))
    return result


def inventory(out):
    """Independently observe this local runtime, not a hermetic attestation."""
    out = preview.clean(out)
    need(not out.exists() and out.parent.is_dir(), "fresh private inventory directory required")
    out.mkdir(mode=0o700)
    need(prepared.same(preview.runtime()["packages"], prepared.PACKAGES), "pinned package mismatch")
    need(all(os.environ.get(k) == v for k, v in THREADS.items()), "single-thread environment required")
    # Use the standard dependency metadata graph and inventory actual bytes,
    # including installed bytecode. Also observe the live import/map paths.
    from packaging.requirements import Requirement
    for module in ("cadquery", "OCP", "numpy", "scipy", "scipy.sparse.csgraph", "vtk",
                   "OCP.BOPAlgo", "OCP.BRepCheck", "OCP.BRepGProp", "OCP.BRepClass3d"):
        importlib.import_module(module)
    queue = list(ROOT_PACKAGES)
    closure = {}
    paths = set()
    aliases = []
    while queue:
        k = name(queue.pop(0))
        if k in closure:
            continue
        dist = metadata.distribution(k)
        closure[k] = dist.version
        need(dist.files is not None, "missing wheel file inventory: " + k)
        for f in dist.files:
            q = Path(dist.locate_file(f))
            need(q.is_file(), "missing wheel file: " + k + ":" + str(f))
            canonical = q.resolve(strict=True)
            paths.add(canonical)
            if q.is_symlink():
                aliases.append({"distribution": k, "record_path": str(f), "target": str(canonical)})
        for raw in dist.requires or []:
            req = Requirement(raw)
            if req.marker is None or req.marker.evaluate({"extra": ""}):
                target = metadata.distribution(req.name)
                need(not req.specifier or req.specifier.contains(target.version, prereleases=True),
                     "resolved dependency outside required range: " + req.name)
                queue.append(req.name)
    stdlib = Path(sysconfig.get_path("stdlib")).resolve(strict=True)
    for d, dirs, fs in os.walk(stdlib, followlinks=False):
        dirs[:] = sorted(x for x in dirs if x not in ("site-packages", "dist-packages"))
        for dirname in dirs:
            need(not (Path(d) / dirname).is_symlink(), "unreviewed stdlib directory link")
        for f in fs:
            q = Path(d) / f
            need(q.is_file(), "unexpected stdlib member")
            paths.add(q.resolve(strict=True))
            if q.is_symlink():
                aliases.append({"stdlib_path": str(q), "target": str(q.resolve(strict=True))})
    loaded = imported_paths()
    maps = mapped_paths()
    exe = Path(sys.executable).resolve(strict=True)
    paths |= loaded | maps | {exe}
    need(len(paths) <= MAX_RUNTIME_FILES and sum(p.stat().st_size for p in paths) <= MAX_RUNTIME_BYTES,
         "runtime inventory budget exceeded")
    files = [sha_path(p) for p in sorted(paths)]
    manifest = {"schema": "tmk.cad.local-runtime-inventory.v1", "scope": SCOPE,
                "runtime_inventory_limit": "declared non-extra wheel dependency closure, stdlib, live initial modules/maps; not complete hermetic proof",
                "root_packages": list(ROOT_PACKAGES), "closure_distributions": closure,
                "all_resolved": observed_distributions(), "actual_file_bytes": files,
                "aliases": sorted(aliases, key=lambda x: prepared.canon(x)),
                "initial_import_paths": sorted(map(str, loaded)),
                "initial_mapped_paths": sorted(map(str, maps)),
                "environment": {k: os.environ.get(k) for k in (*THREADS, "LD_LIBRARY_PATH", "LD_PRELOAD")}}
    need(manifest["environment"]["LD_PRELOAD"] in (None, ""), "unreviewed LD_PRELOAD")
    mp = out / "environment.json"
    write_new(mp, manifest)
    need(mp.stat().st_size <= leaf.MAX_BYTES, "manifest exceeds leaf reader budget")
    dist = metadata.distribution("cadquery-ocp")
    files = [f for f in dist.files if re.fullmatch(r"OCP/OCP[^/]*\.so", str(f))]
    need(len(files) == 1, "native binary ambiguity")
    runtime = dict(backend="cadquery-ocp", **preview.runtime(), platform=platform.platform(),
                   machine=platform.machine(), thread_policy=dict(THREADS),
                   resolved_distributions=observed_distributions(),
                   native_backend_binary_sha256=sha_path(dist.locate_file(files[0]))["sha256"],
                   python_executable_sha256=sha_path(exe)["sha256"],
                   environment_manifest_sha256=prepared.regular_bytes(mp)[0])
    leaf.validate_runtime(runtime)
    write_new(out / "runtime.json", runtime)
    print(json.dumps({"status": "LOCAL_RUNTIME_OBSERVED_ONLY", "scope": SCOPE,
                      "closure_distributions": len(closure), "files": len(paths),
                      "total_bytes": sum(p.stat().st_size for p in paths),
                      "manifest_bytes": mp.stat().st_size}))


def step_data(path):
    """Return exact DATA section bytes; reject ambiguous/truncated files."""
    data, _ = leaf.read_bounded(Path(path).parent, Path(path).name)
    lines = data.splitlines(keepends=True)
    starts = [i for i, line in enumerate(lines) if line.strip() == b"DATA;"]
    need(len(starts) == 1, "STEP DATA marker missing or ambiguous")
    ends = [i for i in range(starts[0]+1, len(lines)) if lines[i].strip() == b"ENDSEC;"]
    need(ends and lines[-1].strip() == b"END-ISO-10303-21;", "STEP truncated")
    need(len(ends) == 1, "ambiguous STEP section end")
    return b"".join(lines[starts[0]:ends[0]+1])


def exact_public_source(repo, path):
    oid = leaf.git_bytes(repo, "rev-parse", leaf.REVIEW + ":" + path).decode().strip()
    expected = leaf.git_bytes(repo, "cat-file", "blob", oid)
    data, digest = leaf.read_bounded(repo, path, hashlib.sha256(expected).hexdigest())
    need(data == expected, "unreviewed audit source")
    return {"path": str((repo / path).resolve()), "sha256": digest, "bytes": len(data)}


def check_observed_paths(manifest, allowed_source):
    """Require observed loaded bytes to be in independent recorded scope."""
    rows = {x["path"]: x for x in manifest["actual_file_bytes"]}
    need(len(rows) == len(manifest["actual_file_bytes"]), "duplicate runtime file")
    rows.update({x["path"]: x for x in allowed_source})
    actual = imported_paths() | mapped_paths()
    for x in sorted(actual):
        key = str(x)
        need(key in rows, "unobserved file in local runtime inventory: " + key)
        need(sha_path(x) == rows[key], "observed runtime/source bytes drift: " + key)
    return len(actual)


def volume(wrapped):
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    g = GProp_GProps()
    BRepGProp.VolumeProperties_s(wrapped, g, True, False, False)
    v = float(g.Mass())
    need(math.isfinite(v) and v > 0, "invalid signed mass")
    return v


def single(s):
    leaves = strict.valid_solid_leaves(s.wrapped)
    need(s.isValid() and len(leaves) == len(s.Solids()) == 1, "native whole single solid required")
    return volume(leaves[0])


def read_step(path, cq):
    roots = cq.importers.importStep(str(path)).vals()
    need(len(roots) == 1, "expected exactly one STEP root")
    obj = roots[0]
    single(obj)
    return obj


def strict_material(a, b, operation, row):
    """Fresh arguments; original defaults, explicit non-destructive and serial."""
    from OCP.BOPAlgo import BOPAlgo_BOP, BOPAlgo_Operation
    op = BOPAlgo_BOP()
    op.SetOperation({"CUT": BOPAlgo_Operation.BOPAlgo_CUT,
                     "COMMON": BOPAlgo_Operation.BOPAlgo_COMMON}[operation])
    op.SetNonDestructive(True)
    op.SetRunParallel(False)
    row["flags"] = dict(fuzzy_mm=op.FuzzyValue(), run_parallel=op.RunParallel(),
                        non_destructive=op.NonDestructive(), use_obb=op.UseOBB(),
                        check_inverted=op.CheckInverted(), glue=str(op.Glue()))
    op.AddArgument(a.wrapped)
    op.AddTool(b.wrapped)
    op.Perform()
    row.update(strict.diagnostic_report(op))
    need(not row["errors"] and not row["warnings"], "strict native Boolean warnings/errors")
    leaves = strict.valid_solid_leaves(op.Shape())
    row["signed_volume_mm3"] = sum(volume(s) for s in leaves)
    row["solid_leaves"] = len(leaves)
    return row["signed_volume_mm3"]


def run_original(repo, task_dir, dst, log):
    # Original standalone CLI, source directory supplies its nine reviewed
    # local modules. Never replace it with the imported candidate artifact.
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    env.update(PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1", **THREADS)
    t = time.perf_counter()
    with log.open("xb") as stream:
        subprocess.run([sys.executable, "-B", str(repo / leaf.LOWER / "assemble_negative_v9.py"), str(dst)],
                       cwd=task_dir, env=env, stdout=stream, stderr=subprocess.STDOUT,
                       check=True, timeout=60)
    return time.perf_counter()-t


def produce(repo, out, runtime_path, runtime_pin, manifest_path):
    out = preview.clean(out)
    repo = preview.clean(repo)
    need(not out.exists() and out.parent.is_dir(), "fresh private output required")
    out.mkdir(mode=0o700)
    art = out / "artifact"
    diag = out / "diagnostics"
    art.mkdir();diag.mkdir()
    receipt_path = out / "receipt.json"
    report_path = out / "diagnostic.json"
    report = {"status": "HOLD", "scope": SCOPE, "phase": "started", "timings": {},
              "source": None, "cache_admitted": False, "release_authorized": False}
    write_new(report_path, report)
    start = time.perf_counter()

    def phase(name):
        report["phase"] = name
        update_report(report_path, report)

    def elapsed(name, t):
        report["timings"][name] = time.perf_counter()-t

    try:
        scope = leaf.source_scope(repo, leaf.FULL)
        need(scope["current_revision"] == leaf.REVIEW, "expected exact reviewed source checkout")
        report["source"] = scope
        runtime = leaf.pinned_json(runtime_path, runtime_pin)
        leaf.validate_runtime(runtime)
        manifest = leaf.pinned_json(manifest_path, runtime["environment_manifest_sha256"])
        need(manifest["schema"] == "tmk.cad.local-runtime-inventory.v1" and manifest["scope"] == SCOPE,
             "unrecognized local environment manifest")
        leaf.check_observed_runtime(runtime)
        need(manifest["all_resolved"] == runtime["resolved_distributions"] and
             manifest["environment"] == {k: os.environ.get(k) for k in (*THREADS, "LD_LIBRARY_PATH", "LD_PRELOAD")},
             "runtime inventory mismatch")
        ctx = leaf.context(scope, runtime)
        reviewed_source = [{"path": str(repo / x["path"]), "sha256": x["sha256"], "bytes": x["bytes"]}
                           for x in scope["source_files"]]
        reviewed_source += [exact_public_source(repo, p) for p in APPROVED_AUDIT]
        phase("original standalone CLI")
        dst = art / leaf.ROLE_PATH[leaf.FULL]
        report["timings"]["original_cli_s"] = run_original(repo, diag, dst, diag/"standalone.log")
        report["original_data_sha256"] = hashlib.sha256(step_data(dst)).hexdigest()
        phase("fresh independent source-native build")
        import cadquery as cq
        for f in leaf.FULL_PATHS:
            need(Path(f).stem not in sys.modules, "ambiguous local lower import")
        sys.path.insert(0, str(repo / leaf.LOWER))
        builder = importlib.import_module("assemble_negative_v9")
        for f in leaf.FULL_PATHS:
            mod = sys.modules.get(Path(f).stem)
            need(mod is not None and Path(mod.__file__).resolve() == repo / f, "lower source import provenance")
        t = time.perf_counter()
        native = builder.build()
        elapsed("independent_native_build_s", t)
        t = time.perf_counter()
        native_volume = single(native)
        elapsed("native_validity_s", t)
        report["native_signed_volume_mm3"] = native_volume
        # Two fresh independent native copies from the same source native
        # shape, made before STEP export. Not roundtrip copies from STEP.
        a = native.copy()
        b = native.copy()
        marker_native = native.copy()
        need(single(a) == native_volume and single(b) == native_volume, "native copy mass differs")
        t = time.perf_counter()
        rebuilt = diag / "independent-export.step"
        cq.exporters.export(native, str(rebuilt))
        elapsed("independent_export_s", t)
        report["independent_data_sha256"] = hashlib.sha256(step_data(rebuilt)).hexdigest()
        need(step_data(rebuilt) == step_data(dst), "independent original source STEP DATA mismatch")
        phase("independent STEP material check")
        parsed1 = read_step(dst, cq)
        parsed2 = read_step(dst, cq)
        parsed_vol = single(parsed1)
        report["parsed_signed_volume_mm3"] = parsed_vol
        report["material"] = {"missing": {}, "added": {}}
        absolute = abs(native_volume-parsed_vol)
        relative = absolute/max(abs(native_volume), 1.)
        report["material"].update(absolute_mm3=absolute, relative=relative)
        need(absolute < 1e-4 and relative < 1e-9, "STEP signed mass mismatch")
        t = time.perf_counter()
        missing = strict_material(a, parsed1, "CUT", report["material"]["missing"])
        elapsed("missing_diff_s", t)
        phase("first independent direction completed")
        need(missing < 1e-5, "STEP missing material")
        t = time.perf_counter()
        added = strict_material(parsed2, b, "CUT", report["material"]["added"])
        elapsed("added_diff_s", t)
        need(added < 1e-5, "STEP added material")
        phase("marker witnesses")
        report["marker"] = {"native": {}, "step": {}}
        from cadquery import Vector as V
        def witness():
            return cq.Solid.makeCylinder(.025, .25, V(-.635, 3.81, 2.35))
        report["marker"]["expected_positive_mm3"] = single(witness())
        t = time.perf_counter()
        native_marker = strict_material(marker_native, witness(), "COMMON", report["marker"]["native"])
        step_marker = strict_material(read_step(dst, cq), witness(), "COMMON", report["marker"]["step"])
        elapsed("marker_checks_s", t)
        need(max(native_marker, step_marker) < 1e-7, "negative does not preserve original marker void")
        phase("raw export and original audits")
        raw = diag / "original-step-raw.stl"
        t = time.perf_counter()
        need(read_step(dst, cq).exportStl(str(raw), .025, .1, relative=False), "raw cutter export failed")
        elapsed("raw_export_s", t)
        t = time.perf_counter()
        raw_result = subprocess.run([sys.executable, "-I", "-B", str(repo/APPROVED_AUDIT[0]), str(raw)],
                                    cwd=diag, capture_output=True, text=True, timeout=45, check=True)
        (diag/"original-raw.json").write_text(raw_result.stdout)
        sys.path.insert(0, str(repo / "cad/v22/swarm-validation"))
        from raw_check import audit
        report["raw"] = audit(raw, 1)
        elapsed("raw_audits_s", t)
        need(report["raw"]["passed"], "independent raw/link audit failed")
        phase("runtime, source and artifact recheck")
        report["observed_runtime_source_paths"] = check_observed_paths(manifest, reviewed_source)
        need(prepared.same(leaf.source_scope(repo, leaf.FULL), scope), "current leaf source changed during diagnostic")
        data, artifact_sha = leaf.read_bounded(art, dst.name)
        artifact = dict(path=dst.name, role=prepared.ROLES[dst.name], kind="native-step",
                        bytes=len(data), sha256=artifact_sha)
        row = dict(schema=leaf.RECEIPT_SCHEMA, status="ADVISORY_LEAF_COMPLETE", producer_revision=leaf.REVIEW,
                   context=ctx, leaf_key=leaf.key(ctx), artifact=artifact, checks=dict(leaf.CHECKS))
        report.update(status="LOCAL_SINGLE_NEGATIVE_CHECKS_PASS", phase="complete", artifact=artifact,
                      leaf_key=row["leaf_key"], complete_geometry_qualification="NOT_EVALUATED")
        report["timings"]["producer_wall_s"] = time.perf_counter()-start
        # A separately trusted local supervisor may pin receipt bytes only
        # after inspecting the completed diagnostic and exact artifact.
        write_new(receipt_path, row)
        os.chmod(dst, 0o444);os.chmod(art, 0o555);os.chmod(receipt_path, 0o444)
        update_report(report_path, report)
        print(json.dumps({"status": report["status"], "scope": SCOPE, "timings": report["timings"]}))
        return 0
    except BaseException as exc:
        report.update(status="HOLD", error=type(exc).__name__ + ": " + str(exc))
        report["timings"]["producer_wall_s"] = time.perf_counter()-start
        if receipt_path.exists():
            receipt_path.unlink()  # fresh owned output only; never leave a false PASS
        update_report(report_path, report)
        print(json.dumps({"status": "HOLD", "phase": report["phase"], "error": report["error"]}))
        return 1


def main():
    preview.execution_check()
    p = argparse.ArgumentParser(description=SCOPE)
    sub = p.add_subparsers(dest="mode", required=True)
    a = sub.add_parser("inventory");a.add_argument("--out", type=Path, required=True)
    a = sub.add_parser("produce")
    for arg in ("repo", "out", "runtime", "environment-manifest"):
        a.add_argument("--"+arg, type=Path, required=True)
    a.add_argument("--runtime-sha256", required=True)
    args = p.parse_args()
    if args.mode == "inventory":
        inventory(args.out)
        return 0
    return produce(args.repo, args.out, args.runtime, args.runtime_sha256, args.environment_manifest)


if __name__ == "__main__":
    sys.exit(main())

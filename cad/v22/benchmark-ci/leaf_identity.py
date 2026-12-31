"""Read-only, advisory identities for two V9a preparation leaves.

No CAD execution, cache writes/admission, geometry substitution or release proof.
The exact reviewed source revision and independent producer/runtime pins are
the trust anchors. A changed relevant source needs a new closure review.
"""
import argparse
import hashlib
import importlib.metadata as metadata
import importlib.util
import os
from pathlib import Path
import platform
import re
import stat
import subprocess
import sys

import dev_preview as preview
import prepared_identity as prepared

# Reuse the tier planner's bounded, no-follow, same-descriptor byte reader.
_spec = importlib.util.spec_from_file_location(
    "_tmk_leaf_read_checked", Path(__file__).resolve().parent / "validation-tier/tier_policy.py")
_tier = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_tier)

REVIEW = "33750eab8f9f8cc8c12551d653d302fc6343481c"
NATIVE = preview.SUB
LOWER = NATIVE + "/lower_v9"
LOCK = "cad/v22/dec26-dfm-qa/requirements.txt"
FULL = "lower-full"
CLIP = "lower-clip"
LEAVES = (FULL, CLIP)
SCHEMA = "tmk.cad.leaf-context.v1"
RECEIPT_SCHEMA = "tmk.cad.leaf-advisory-receipt.v1"
SCOPE = "ADVISORY ONLY; verified byte identity, not cache admission, material equivalence, PR or release proof"
# The full leaf has a reviewed standalone source CLI and nine module files.
# The clip imports family_proof (which imports family). Until narrower native
# independence is proven, include the entire reviewed joined native source tree.
FULL_PATHS = {NATIVE + "/" + x for x in prepared.REQUIRED_SOURCE if x.startswith("lower_v9/")}
CLIP_PATHS = {NATIVE + "/" + x for x in prepared.REQUIRED_SOURCE | {"README.md"}}
ROLE_PATH = {FULL: "lower-native-full.step", CLIP: "lower-native-clipped.step"}
RUNTIME_FIELDS = {"backend", "python", "python_executable_sha256", "platform", "machine",
                  "packages", "thread_policy", "resolved_distributions",
                  "native_backend_binary_sha256", "environment_manifest_sha256"}
THREADS = {"OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"}
MAX_BYTES = _tier.JSON_LIMIT
CHECKS = {"source_generated": True, "native_export_completed": True, "native_valid_single_solid": True}


def need(ok, message):
    prepared.need(ok, message)


def revision(value):
    need(prepared.h(value, 40), "expected exact Git revision")
    return value


def git_bytes(repo, *args):
    # Avoid caller-controlled alternate Git dirs, replacement refs or object DB.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return subprocess.check_output(
        ["git", "--no-replace-objects", "-C", str(repo), *args],
        env=env, timeout=30, stderr=subprocess.PIPE)


def git_entries(raw, *, tree):
    result = {}
    for entry in raw.split(b"\0"):
        if not entry:
            continue
        header, name = entry.split(b"\t", 1)
        mode, middle, last = header.decode("ascii").split()
        name = name.decode("utf-8")
        prepared.safe_rel(name)
        oid, valid = (last, middle == "blob") if tree else (middle, last == "0")
        need(valid and mode in ("100644", "100755") and prepared.h(oid, 40) and name not in result,
             "unreviewed, unmerged, duplicate or nonregular source entry")
        result[name] = (mode, oid)
    return result


def read_bounded(root, path, expected=None):
    data, sha = _tier.read_checked(root, path, expected, capture=True)
    need(0 < len(data) <= MAX_BYTES, "empty or oversized input")
    return data, sha


def source_scope(repo, leaf, *, review=REVIEW):
    """Derive expected SHA256 rows from exact separately reviewed Git bytes.

    A current arbitrary manifest is never accepted as the expected closure.
    The internal review argument is for test fixtures / a new reviewed policy;
    command-line callers cannot override the pinned review revision.
    """
    need(leaf in LEAVES, "unsupported leaf")
    root = preview.clean(repo)
    review = revision(review)
    # Reuse preview's canonical-path contract but deliberately avoid hashing
    # its whole native tree: unrelated files are not leaf inputs. Read only
    # selected verified rows, with a distinct exact scope for each leaf.
    need(git_bytes(root, "rev-parse", "--show-toplevel").decode().strip() == str(root),
         "independent Git root mismatch")
    current = revision(git_bytes(root, "rev-parse", "HEAD").decode().strip())
    need(git_bytes(root, "cat-file", "-t", review).strip() == b"commit", "review ref is not a commit")
    source_dir = LOWER if leaf == FULL else NATIVE
    members = (FULL_PATHS if leaf == FULL else CLIP_PATHS) | {LOCK}
    reviewed = git_entries(git_bytes(root, "ls-tree", "-r", "-z", review, "--", source_dir, LOCK), tree=True)
    tracked = git_entries(git_bytes(root, "ls-files", "--stage", "-z", "--", source_dir, LOCK), tree=False)
    need(set(reviewed) == set(tracked) == members, "unknown, renamed, missing or extra dependency in reviewed scope")
    # Check actual lower/whole native directory membership, including empty
    # directories and ignored material that git ls-files alone cannot see.
    scope_root = preview.clean(root / source_dir)
    _, files, dirs = prepared.tree(scope_root)
    selected = {x.removeprefix(source_dir + "/") for x in members - {LOCK}}
    expected_dirs = {str(p) for x in selected for p in Path(x).parents if str(p) != "."}
    need(files == selected and dirs == expected_dirs, "unexpected native scope directory or file")
    rows = []
    for path in sorted(members):
        mode, oid = reviewed[path]
        expected = git_bytes(root, "cat-file", "blob", oid)
        need(0 < len(expected) <= MAX_BYTES, "oversized reviewed source")
        expected_sha = hashlib.sha256(expected).hexdigest()
        data, sha = read_bounded(root, path)
        need(tracked[path][0] == mode and
             bool((root / path).stat().st_mode & stat.S_IXUSR) == (mode == "100755"),
             "source mode differs from reviewed closure: " + path)
        need(sha == expected_sha and len(data) == len(expected),
             "source changed since independent closure review: " + path)
        # Check Git index bytes too: a staged dependency edit that has been
        # restored only in the working tree must not look like a safe hit.
        need(tracked[path][1] == oid, "staged dependency differs from reviewed closure: " + path)
        rows.append(dict(path=path, mode=mode, sha256=sha, bytes=len(data)))
    # Recheck actual bytes, file membership, index and revision after all rows
    # were read. No unbounded hash of unrelated source or symlink following.
    _, files_after, dirs_after = prepared.tree(scope_root)
    need(files_after == files and dirs_after == dirs and
         git_bytes(root, "rev-parse", "HEAD").decode().strip() == current and
         git_entries(git_bytes(root, "ls-files", "--stage", "-z", "--", source_dir, LOCK), tree=False) == tracked,
         "source changed during identity inspection")
    for row in rows:
        data, _ = read_bounded(root, row["path"], row["sha256"])
        need(len(data) == row["bytes"] and
             bool((root / row["path"]).stat().st_mode & stat.S_IXUSR) == (row["mode"] == "100755"),
             "source changed during identity inspection")
    lock = next(r["sha256"] for r in rows if r["path"] == LOCK)
    return dict(leaf=leaf, review_revision=review, source_files=rows,
                dependency_lock_sha256=lock, current_revision=current)


def validate_runtime(runtime):
    prepared.fields(runtime, RUNTIME_FIELDS)
    need(runtime["backend"] == "cadquery-ocp" and prepared.same(runtime["packages"], prepared.PACKAGES),
         "unexpected CAD runtime packages")
    need(prepared.same(runtime["thread_policy"], THREADS), "thread policy mismatch")
    need(all(type(runtime[k]) is str and runtime[k] for k in ("python", "platform", "machine")),
         "missing runtime identity")
    for k in ("python_executable_sha256", "native_backend_binary_sha256", "environment_manifest_sha256"):
        need(prepared.h(runtime[k]), "missing independently pinned runtime digest: " + k)
    resolved = runtime["resolved_distributions"]
    need(type(resolved) is dict and all(type(k) is str and k and type(v) is str and v for k, v in resolved.items())
         and all(resolved.get(k) == v for k, v in prepared.PACKAGES.items()), "resolved runtime mismatch")
    return runtime


def check_observed_runtime(runtime):
    """Match local observable inventory against independent runtime record.

    environment_manifest_sha256 must come from a trusted environment inventory,
    not from this process. No claim that distribution versions and one native
    binary constitute a complete runtime closure.
    """
    validate_runtime(runtime)
    observed = preview.runtime()
    resolved = {}
    for dist in metadata.distributions():
        k = re.sub(r"[-_.]+", "-", dist.metadata["Name"]).lower()
        need(k not in resolved, "ambiguous installed distribution: " + k)
        resolved[k] = dist.version
    dist = metadata.distribution("cadquery-ocp")
    files = [f for f in dist.files or [] if re.fullmatch(r"OCP/OCP[^/]*\.so", str(f))]
    need(len(files) == 1, "native backend binary not uniquely identified")
    binary = Path(dist.locate_file(files[0])).resolve(strict=True)
    py = Path(sys.executable).resolve(strict=True)
    observed.update(backend="cadquery-ocp", platform=platform.platform(), machine=platform.machine(),
                    resolved_distributions=resolved,
                    native_backend_binary_sha256=prepared.regular_bytes(binary)[0],
                    python_executable_sha256=prepared.regular_bytes(py)[0],
                    thread_policy={k: os.environ.get(k) for k in THREADS})
    need(prepared.same(observed, {k: v for k, v in runtime.items() if k != "environment_manifest_sha256"}),
         "actual observable runtime differs from independently supplied inventory")


def operation(leaf):
    if leaf == FULL:
        return {"command": "lower_v9/assemble_negative_v9.py <output>",
                "marker_diameter_mm": prepared.OPS["marker_diameter_mm"],
                "boolean": "lower_v9/serial_ops native serial defaults; no tolerance override",
                "unit": "mm", "representation": "source-native STEP"}
    need(leaf == CLIP, "unsupported leaf")
    return {"command": "joined_full_ci.py prepare: load lower-native-full.step, common with clip box, save_shape",
            "marker_diameter_mm": prepared.OPS["marker_diameter_mm"],
            "clip_box_mm": prepared.OPS["clip_box_mm"], "clip_origin_mm": prepared.OPS["clip_origin_mm"],
            "boolean": prepared.OPS["boolean"], "unit": "mm", "representation": "source-native STEP"}


def context(scope, runtime, *, full_scope=None, full_receipt=None, full_expected_sha=None, full_artifact_root=None):
    validate_runtime(runtime)
    leaf = scope["leaf"]
    need(leaf in LEAVES, "unsupported context")
    dependency = None
    if leaf == CLIP:
        need(type(full_scope) is dict and full_scope.get("leaf") == FULL
             and full_scope.get("review_revision") == scope["review_revision"]
             and full_scope.get("dependency_lock_sha256") == scope["dependency_lock_sha256"]
             and all(x is not None for x in (full_receipt, full_expected_sha, full_artifact_root)),
             "clip requires independently verified full-leaf receipt")
        full_ctx = context(full_scope, runtime)
        full_identity = validate_receipt(full_receipt, full_expected_sha, full_artifact_root, full_ctx)
        dependency = {k: full_identity[k] for k in ("leaf_key", "receipt_sha256", "artifact")}
    else:
        need(all(x is None for x in (full_scope, full_receipt, full_expected_sha, full_artifact_root)),
             "full leaf has no lower dependency")
    # Current producer checkout/commit is provenance, not an invalidation key.
    return dict(schema=SCHEMA, leaf=leaf, review_revision=scope["review_revision"],
                source_files=scope["source_files"], dependency_lock_sha256=scope["dependency_lock_sha256"],
                runtime=runtime, operation=operation(leaf), dependency=dependency)


def key(ctx):
    return prepared.digest({"domain": SCHEMA, "context": ctx})


def pinned_json(path, expected):
    need(prepared.h(expected), "independent SHA256 pin required")
    path = preview.clean(path)
    data, _ = read_bounded(path.parent, path.name, expected)
    return prepared.strict_load(data)


def validate_receipt(path, expected_sha, artifact_root, expected_context):
    """Return advisory identity; only an independently trusted receipt pin counts.

    The caller must supply the separately verified current context and trusted
    completed producer receipt hash. Hash/shape assertions are not independent
    CAD proof. No native bytes are executed, imported, copied or promoted.
    """
    r = pinned_json(path, expected_sha)
    prepared.fields(r, {"schema", "status", "producer_revision", "context", "leaf_key", "artifact", "checks"})
    need(r["schema"] == RECEIPT_SCHEMA and r["status"] == "ADVISORY_LEAF_COMPLETE", "incomplete or held leaf receipt")
    revision(r["producer_revision"])
    need(prepared.same(r["context"], expected_context) and r["leaf_key"] == key(expected_context),
         "leaf key, operation, dependency, runtime or source mismatch")
    need(prepared.same(r["checks"], CHECKS), "missing completed producer checks")
    rows = prepared.rows_index([r["artifact"]], artifact=True)
    name = ROLE_PATH[expected_context["leaf"]]
    need(set(rows) == {name} and 0 < rows[name]["bytes"] <= MAX_BYTES, "wrong leaf role or artifact size")
    root = preview.clean(artifact_root)
    _, files, dirs = prepared.tree(root)
    need(files == {name} and not dirs, "leaf artifact snapshot must contain exactly one declared STEP")
    data, _ = read_bounded(root, name, rows[name]["sha256"])
    need(len(data) == rows[name]["bytes"], "artifact length mismatch")
    _, files_after, dirs_after = prepared.tree(root)
    need(files_after == files and dirs_after == dirs, "leaf artifact snapshot changed during inspection")
    return dict(status="ADVISORY_LEAF_IDENTITY_ONLY", scope=SCOPE, leaf=expected_context["leaf"],
                leaf_key=r["leaf_key"], receipt_sha256=expected_sha, artifact=rows[name],
                producer_revision=r["producer_revision"], cache_admitted=False, release_authorized=False)


def inspect(args):
    scope = source_scope(args.repo, args.leaf)
    result = dict(status="SOURCE_CLOSURE_ONLY", scope=SCOPE, source=scope,
                  cache_admitted=False, release_authorized=False)
    pairs = ((args.runtime, args.runtime_sha256, args.environment_manifest),
             (args.receipt, args.receipt_sha256, args.artifact_root),
             (args.full_receipt, args.full_receipt_sha256, args.full_artifact_root))
    need(all(not any(x is not None for x in p) or all(x is not None for x in p) for p in pairs),
         "all paths and independent pins required together")
    if args.runtime is None:
        need(args.receipt is None and args.full_receipt is None, "receipt inspection requires independent runtime")
        return result
    runtime = pinned_json(args.runtime, args.runtime_sha256)
    validate_runtime(runtime)
    manifest = preview.clean(args.environment_manifest)
    read_bounded(manifest.parent, manifest.name, runtime["environment_manifest_sha256"])
    check_observed_runtime(runtime)
    full_args = {}
    if args.leaf == CLIP:
        need(args.full_receipt is not None, "clip requires independently verified full-leaf receipt")
        full_args = dict(full_scope=source_scope(args.repo, FULL), full_receipt=args.full_receipt,
                         full_expected_sha=args.full_receipt_sha256, full_artifact_root=args.full_artifact_root)
    else:
        need(args.full_receipt is None, "unexpected full-leaf dependency")
    ctx = context(scope, runtime, **full_args)
    result.update(status="ADVISORY_LEAF_KEY_ONLY", context=ctx, leaf_key=key(ctx))
    if args.receipt:
        result.update(validate_receipt(args.receipt, args.receipt_sha256, args.artifact_root, ctx))
    # Repeat read-only source scope (including current producer revision) to
    # catch edits during receipt/actual-artifact validation.
    need(prepared.same(source_scope(args.repo, args.leaf), scope), "source changed during inspection")
    if full_args:
        need(prepared.same(source_scope(args.repo, FULL), full_args["full_scope"])
             and prepared.same(context(scope, runtime, **full_args), ctx), "full dependency changed during inspection")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=SCOPE)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--leaf", choices=LEAVES, required=True)
    for name in ("runtime", "environment-manifest", "receipt", "artifact-root", "full-receipt", "full-artifact-root"):
        parser.add_argument("--" + name, type=Path)
    for name in ("runtime", "receipt", "full-receipt"):
        parser.add_argument("--" + name + "-sha256")
    a = parser.parse_args(argv)
    try:
        result = inspect(a)
    except (OSError, ValueError, RuntimeError, TypeError, KeyError, RecursionError, OverflowError, subprocess.SubprocessError) as e:
        print(prepared.canon(dict(status="HOLD", scope=SCOPE, error=type(e).__name__ + ": " + str(e),
                                  cache_admitted=False, release_authorized=False)).decode())
        return 1
    print(prepared.canon(result).decode())
    return 0


if __name__ == "__main__":
    sys.exit(main())

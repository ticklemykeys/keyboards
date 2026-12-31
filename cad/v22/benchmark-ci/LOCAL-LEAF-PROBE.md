# Single lower-negative local diagnostic, never a cache producer in production

This isolated test harness helps investigate whether a reuse opportunity is
worth pursuing. It is **test-only** and has no permission to alter preview
modeling, promote an imported STEP tool, qualify geometry or authorize PR,
manufacturing or release. Keep *all* generated artifacts, logs, runtime
manifests, receipts and engineering measurements in a private directory.
Do not dispatch this against a full board. An actual HOLD terminates the
probe; no tolerance relaxation, silent fallback or repeated held run.

## Runtime inventory

Run against pinned Python/CAD requirements in a reviewed local environment.
The separate inventory mode observes the exact installed distributions,
hashes actual wheel files of the pinned packages' declared non-extra
transitive dependency closure (including bytecode), Python/stdlib, and live
module/library mapping paths. It verifies package version requirements.
Actual bytes are recorded within explicit resource limits. It is **not**
full hermetic environment provenance: undeclared startup/import/external
behavior may require a stronger sandbox and independently authenticated
runtime before production reuse. The later producer checks its observed
loaded runtime/source paths against that independently inventoried content
and fails closed on unlisted or changed bytes.

Example in Bash, using an isolated public source worktree at the exact
reference from LEAF-IDENTITY.md:

    export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
    umask 077
    PRIVATE="$(mktemp -d)"
    # This first independent process creates a test-only runtime inventory.
    timeout 100 python -I -B cad/v22/benchmark-ci/leaf_local_probe.py inventory \
      --out "$PRIVATE/runtime"
    RUNTIME_SHA="$(sha256sum "$PRIVATE/runtime/runtime.json" | cut -d' ' -f1)"
    chmod 0444 "$PRIVATE/runtime/"*.json
    chmod 0555 "$PRIVATE/runtime"

The local supervisor supplies that independent runtime pin to the leaf
inspector and the diagnostic. It is not production cache authority.

    python -I -B cad/v22/benchmark-ci/dev_preview.py leaf-inspect \
      --repo "$EXACT_SOURCE_WORKTREE" --leaf lower-full \
      --runtime "$PRIVATE/runtime/runtime.json" --runtime-sha256 "$RUNTIME_SHA" \
      --environment-manifest "$PRIVATE/runtime/environment.json"

## Bounded actual single-tool probe

Only run this after the source/runtime inspection succeeds. The standalone
source CLI executes unchanged in a fresh isolated child with external timeout;
the diagnostic then separately constructs the authored native negative and
compares its exported STEP DATA with the original standalone output. It
requires strict exact whole native validity first, strict signed material
comparison with independent copied native and freshly loaded STEP operands
with default Boolean tolerance, separate marker void evidence, and untouched
raw export plus original native and independent strict topology/link checks.
It also rechecks observed runtime and reviewed source bytes. Native warnings,
mixed residuals, unsupported topology and any failed gate are HOLD.

    timeout 150 python -I -B cad/v22/benchmark-ci/leaf_local_probe.py produce \
      --repo "$EXACT_SOURCE_WORKTREE" --out "$PRIVATE/producer" \
      --runtime "$PRIVATE/runtime/runtime.json" --runtime-sha256 "$RUNTIME_SHA" \
      --environment-manifest "$PRIVATE/runtime/environment.json"

The original CLI and independently rebuilt native result are distinct
computations. Matching STEP DATA is a deterministic representation check,
not a substitute for the subsequent directional material checks. No cached
artifact is used in native modeling. Inspect the private diagnostic JSON;
an outer runtime timeout also leaves a nonpassing diagnostic rather than
an invented success.

Only a fully completed local diagnostic writes a test-only advisory leaf
receipt and seals the actual standalone output. An independent local
supervisor must verify diagnostic scope, status, receipt and artifact before
pinning the receipt for inspection; a candidate must never self-appoint
its trusted receipt pin. Any early HOLD has no completed receipt. Never
manufacture one from an original CLI output alone. A valid advisory byte
inspection is still not an authorized cache hit.

After a successful first native diagnostic, a separate fresh diagnostic on
one unrelated source edit could establish actual repeatability. If the
first one holds, do not run another native producer; only source/key
invalidation controls remain safe. Restore temporary source edits. Reuse of
a freshly exported native STEP in an actual preview consumer remains an
unimplemented, independently reviewable future experiment.

The probe currently does not retain the in-memory independent native root
on a validity-stage failure. Do not recreate it to inspect statuses after
a HOLD; do not treat the retained original CLI STEP as the held native root.
A future separately reviewed diagnostic may collect exact invalid-subshape
statuses during initial native inspection.

## Tests

    python -B -m unittest discover -s cad/v22/benchmark-ci -p 'test_leaf_local_probe.py'

Pure boundary fixtures verify deterministic DATA extraction, malformed
representation refusal, observed runtime file scope, and no completed
receipt on an early diagnostic HOLD. No fixture represents valid geometry.

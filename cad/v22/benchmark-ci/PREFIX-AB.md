# Manual right Extended54 bounded prefix A/B — workflow proposal only

No push/PR trigger, no dispatch, no production qualification. The workflow
is designed for the reviewed source-only prefix_ab.py harness when it becomes
available on the dispatch-selected ref. Exact baseline and candidate source
commits are fixed, not supplied by user input. Only 3, 6 or 12 lower key cuts
on the right Extended54 body. One hosted Linux runner, sequential A/B;
separate preparation and prefix work for baseline and candidate, each with
the original harness timeout bounds (300 seconds preparation, 1200 seconds
prefix). The 70-minute step and 90-minute job leave time for diagnostic
artifact upload after a soft failure. A hard job cancellation or worker loss
can prevent any upload; no guarantee of surviving host loss. Outer workflow
receipt is HOLD before native work and cannot substitute for original harness
receipts; exact-prefix-match-only requires successful workload, zero pipeline
exit codes and the original harness match status. Actual native STEP is
scratch only; uploaded JSON and log files do not carry native shapes.

GitHub workflow_dispatch is generally available only once the workflow file
exists on the default branch; then select the reviewed ref with the harness.
This proposal does not change the default branch or dispatch anything. Use
the local command below meanwhile.

## Exact local trial (after obtaining the reviewed harness source)

Python 3.12 required. Run in the reviewed ticklemykeys/keyboards harness
checkout. Shell below is Bash; no existing checkout is edited.

    set -euo pipefail
    H="$(git rev-parse --show-toplevel)"
    test -f "$H/cad/v22/benchmark-ci/prefix_ab.py"
    W="$(mktemp -d)"
    B=13dc184721562b0ea7f195352a041e7435eea66d
    C=749f920792b809ad32c7882d674deffbabcb25ee
    for side in baseline candidate; do
      case "$side" in baseline) rev="$B";; candidate) rev="$C";; esac
      git init "$W/$side"
      git -C "$W/$side" fetch --depth=1 https://github.com/ticklemykeys/keyboards.git "$rev"
      git -C "$W/$side" checkout --detach FETCH_HEAD
      test "$(git -C "$W/$side" rev-parse HEAD)" = "$rev" || exit 1
      test -z "$(git -C "$W/$side" status --porcelain)" || exit 1
    done
    R=cad/v22/dec26-dfm-qa/requirements.txt
    test "$(git hash-object "$W/baseline/$R")" = 25b191b5762085e402e9c9842cbe199b144e672e || exit 1
    test "$(git hash-object "$W/candidate/$R")" = 25b191b5762085e402e9c9842cbe199b144e672e || exit 1
    cmp "$W/baseline/$R" "$W/candidate/$R" || exit 1
    python3.12 -m venv "$W/venv"
    "$W/venv/bin/python" -m pip install -r "$W/baseline/$R"
    export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
    set -o pipefail
    "$W/venv/bin/python" -I -B "$H/cad/v22/benchmark-ci/prefix_ab.py" run \
      --baseline "$W/baseline" --baseline-commit "$B" \
      --candidate "$W/candidate" --candidate-commit "$C" \
      --keys 3 --out "$W/prefix-ab-run" 2>&1 | tee "$W/harness-run.log"
    # Keep the exact outcome, including nonzero exit/HOLD; do not overwrite the run dir.

Change only --keys to 6 or 12 after the preceding bounded result is reviewed;
use a fresh run output directory. No native geometry result is uploaded by
this workflow. Exact match is the prefix result only, not complete-board raw,
signed STEP exchange, assembly, safety, strength or physical qualification.
Top-level runtime requirements are pinned. The harness compares its actual
Python executable/version, Linux x86_64 platform and five pinned package
versions across each child. This is not a complete transitive lock or proof of
identical machines. The workflow does not infer full-case status from a prefix
match; outer success also requires exact source/count and all four completed
stage identities in the original top-level receipt.

Marker-only A/B remains a separate local diagnostic on actual retained native
checkpoint bytes and trusted same-run source/proof pins. This workflow does not
run it and the receipt-only upload cannot supply its native STEP operand.

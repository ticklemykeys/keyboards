# Local CAD developer quickstart

This is a staging/tooling lane, not a production or manufacturing release.
Use a bounded visual preview for editing, a plan to see what checks are
needed, and the existing full native checks for engineering qualification.

## Set up once

From your existing public `ticklemykeys/keyboards` clone, run in Bash:

```bash
set -eu
W=$(realpath "$(mktemp -d)")
git fetch origin dot/cad-benchmark-ci-20261230
git worktree add --detach "$W/keyboards" 5e35904127957fe8888b90ec82fe70b8dfa9f606
cd "$W/keyboards"
test "$(git rev-parse HEAD)" = 5e35904127957fe8888b90ec82fe70b8dfa9f606
# The local advisory reads a separately pinned public main graph.
git cat-file -e 'de4b448d85098906a2c27c49f44d09f434846ec9^{commit}'

python3.12 -m venv "$W/venv"
PY="$W/venv/bin/python"
"$PY" -m pip install -r cad/v22/dec26-dfm-qa/requirements.txt
```

If the graph commit is absent in a shallow clone, fetch the exact public
commit from the repository first; do not substitute a different revision.
Keep the virtual environment and generated files outside the worktree.
Use a fresh working directory for each output; do not overwrite failed runs.

## 1. Actual local shape preview

Joined family only: `narrow36`, `wide36` or `extended54`, either hand,
zero, one, three or six lower-key cuts. The actual source-native preparation
and limited cuts run; this is not the final case.

```bash
"$PY" -I -B cad/v22/benchmark-ci/dev_preview.py \
  --repo "$PWD" --preset narrow36 --hand right --keys 1 \
  --out "$W/dev-preview-cold" --ack-preview
```

Only after exit zero and `PREVIEW_ONLY` in `preview-receipt.json`, open
the local `DEV-PREVIEW-NOT-FOR-PRINT-*.stl` in your viewer. It is a coarse,
unaudited visual preview. Source input hashes and native validity are checked;
the marker, final signed STEP exchange, strict raw-STL audit, rim, other side,
center, hardware, routes, assembly and print/fit/release checks are **NOT_RUN**.

For a larger preview without repeating preparation, use the same exact tracked
source bytes, commit, preset and runtime:

```bash
"$PY" -I -B cad/v22/benchmark-ci/dev_preview.py \
  --repo "$PWD" --preset narrow36 --hand right --keys 3 \
  --prepared "$W/dev-preview-cold/preview-preparation" \
  --out "$W/dev-preview-warm" --ack-preview
```

Tracked edits to the native source are fingerprinted. After an edit that
changes source bytes, use a new output directory and omit `--prepared`.
Untracked/ignored files or bytecode inside the native source closure are refused.
Do not disable assertions or use `-O`. A failure is a HOLD; do not use partial
or pending files as a successful preview. Keep preview preparation and output
local, never place them in the product asset directory.

## 2. Plan checks locally (does not execute CAD)

```bash
"$PY" -B cad/v22/benchmark-ci/validation-tier/local_advisory.py \
  --repo "$PWD" --tier edit --out "$W/edit-plan"
"$PY" -B cad/v22/benchmark-ci/validation-tier/local_advisory.py \
  --repo "$PWD" --tier pr --out "$W/pr-plan"
```

Read each `plan.json` and `LOCAL-ONLY.json`. Edit plans advisory checks;
PR plans existing full component checks for all known nodes. The current
local source graph is pinned to an earlier reviewed public main snapshot,
intentionally incomplete, and not a diff of your working tree. There are no
trusted geometry/runtime contexts or qualified receipts; nothing is reused.
The local pins are byte identities only, not independently trusted evidence.
This is not an executing PR workflow, required check or qualification. No
release mode exists here. The separate
[validation tier policy](validation-tier/README.md) describes the future
independently pinned input/receipt contract, including full release-check
planning without authorization.

## 3. Tests and existing full checks

```bash
"$PY" -B -m unittest discover -s cad/v22/benchmark-ci -p 'test_*.py'
"$PY" -B -m unittest discover -s cad/v22/benchmark-ci/validation-tier -p 'test_*.py'
```

These source/fixture tests do not qualify complete board geometry.
For the full original source-native checks, use the existing
[joined generator](../dec26-joined-family-full-source-ci/joined_full_ci.py)
or [compact generator](../dec26-compact-full-source-ci/README.md) with their
original preparation/component commands and checks. See the
[benchmark README](README.md) for the separate opt-in full diagnostic lanes
and [bounded A/B procedure](PREFIX-AB.md) for the fixed source pair.
Do not substitute a preview, advisory plan, or prefix match for any
existing full engineering, physical or release check. No tool here publishes.

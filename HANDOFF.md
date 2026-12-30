# Native CAD verification handoff

Branch `astra/native-cad-integrity-20261229` starts at keyboards
`de4b448d85098906a2c27c49f44d09f434846ec9`. Read-only historical
WaylonWalker/zmk-config-42block `bf9752d5bef156a7949d22b23ef2f683c586fcc8`.
All upstream paths below are relative to cad/v22.

- Standalone stock, layout, placement, marker and 4 mm wall guards come from
  dec26-split-full-source-ci, tree `f1639fe5fe4d1d02e4624645abf16ff33794e4d1`,
  Python source digest `0114ef866fce02d0d7aff636c6b6ff380fb9fa4ac74318eff362749de0c2260c`.
  Its nine lower_v9 Python blobs match MIGRATION-V9A.md. Preserve the
  Ø0.05 mm shoulder connection, the handed placement and source cut order.
- dec26-split-durable-source-resume checks STEP checkpoints every three
  keys. Intermediate STEP parsing can change later tessellation. Prefer a
  checked native BRep restart and keep release independent of any restart.
- dec26-tmk9006-r03-measured6 contains the isolated V3 station, measured
  envelope and offset guards. No approved placement into a split case here.
- Keep independent swarm-validation STEP and untouched raw mesh checks.
  native-gallery-ci requires verified scope, provenance and raw evidence.
  Rendering is separate. Do not publish or replace previous proofs.

## Initial baseline

Python 3.12.13, pinned dec26-dfm-qa requirements, OPENBLAS_NUM_THREADS=1,
OMP_NUM_THREADS=1. At the pin above, split_full_ci.py prepare split36 took
14.774 s wall including Python startup. Both wells valid, V9a volume
9998.614783565328 mm³. Left component under cProfile in progress.
No fresh final proof. Split54's reported 0.0010163 mm³ discrepancy remains
HOLD at 0.0001 mm³. No original failing pair examined.

Reproduce from a fresh ignored directory. No binaries belong in Git.

```sh
uv venv --python 3.12
uv pip install -r cad/v22/dec26-dfm-qa/requirements.txt
export GITHUB_SHA=bf9752d5bef156a7949d22b23ef2f683c586fcc8 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
src=cad/v22/dec26-split-full-source-ci
out=$(mktemp -d)
git -C ~/git/zmk-config-42block archive "$GITHUB_SHA" "$src" | tar -x -C "$out"
time .venv/bin/python -B "$out/$src/split_full_ci.py" prepare split36 --output "$out/run"
time .venv/bin/python -B -m cProfile -o "$out/left.prof" "$out/$src/split_full_ci.py" left split36 --output "$out/run"
```

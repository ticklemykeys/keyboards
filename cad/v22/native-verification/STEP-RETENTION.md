# Retained STEP roundtrip diagnostic (source-only addition)

The standalone diagnostic and its tests are under `cad/v22/native-verification/`. No changes to the historical pinned `swarm-validation/step_check.py`, `validate.py`, or `native_verify.py` are required; the historical independent checker blob must be `6b0c78ea14816da4e87a2f6f3ea42b791193f6b1`.

Usage (one solid, unchanged historical STEP limits):

    python cad/v22/native-verification/retain_step_roundtrip.py part.step \
      --sha256 <expected-input-sha256> --retain-roundtrip new-evidence-directory

The output directory must not already exist. The command uses the same historical reader, inspector, writer, scalar delta, matching, and default bounds/volume criteria. It retains the second STEP (if export succeeds), SHA-256, bytes, original and second audit observations and timings. Before second readback it writes a non-passing `second-export.json` checkpoint; a final `receipt.json` records the result. If native write fails leaving bytes, `roundtrip.partial.step` is named as **not qualified**. Exit 0 means historical scalar/topology check passed, 1 means it did not pass, 2 means an input/output or audit error. An interrupted run may have a checkpoint but no final receipt; it must remain unverified. This standalone diagnostic does not impose a runtime limit; use an external bounded timeout for long running tasks. Existing evidence is never overwritten.

This is strictly opt-in diagnostic output, not a new release gate, and does not prove signed material equivalence. Do not use it to relax a historical HOLD.

Test using the same installed CadQuery/OCP versions as the pinned checker:

    cd cad/v22/native-verification
    python -m unittest -v test_retain_step_roundtrip.py

The test uses only synthetic boxes and invalid bytes, checks exact historical report parity, hashes and exclusive path behavior; it does not process product CAD.

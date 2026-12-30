# Native CAD verification

An independent, opt-in checkpoint verifier for the current native CadQuery / OpenCascade
workflow. It does not replace the source generators, alter CAD, or authorize manufacturing.
Use the pinned environment already specified in
[`../dec26-dfm-qa/requirements.txt`](../dec26-dfm-qa/requirements.txt).

Run from the repository root. The direct Python entry point is intentionally usable without a
task runner. Use a fresh receipt filename and a verified immutable source archive, not a
working checkout or previously generated CAD. Record the source and preparation digests
independently of the run; an arbitrary caller-supplied commit or digest is not authenticated
by the verifier.

```sh
# Inventory every source file, including non-Python inputs.
python -B cad/v22/native-verification/native_verify.py source-manifest /verified/source

# A fast topology checkpoint (all native leaves; one closed solid).
python -B cad/v22/native-verification/native_verify.py fast part.brep \
  --sha256 <input-sha256> --source-root /verified/source \
  --source-commit <40-hex-commit> --source-digest <trusted-inventory-sha256> \
  --receipt fast.json

# Exact supplied pre/post/cutter material check. Explicitly distinguish local and full.
python -B cad/v22/native-verification/native_verify.py assembly \
  --before before.brep --before-sha256 <sha256> \
  --after after.brep --after-sha256 <sha256> \
  --tool cutter.brep --tool-sha256 <sha256> --extent local \
  --source-root /verified/source --source-commit <40-hex-commit> \
  --source-digest <trusted-inventory-sha256> --receipt assembly.json

# Recheck exact known preparation bytes without automatically regenerating or caching.
python -B cad/v22/native-verification/prepare_check.py \
  --source-root /verified/source --source-commit <40-hex-commit> \
  --source-digest <trusted-inventory-sha256> --prepare /out/prepare \
  --prepare-sha256 <externally-recorded-manifest-sha256> --preset split36

# Independent exchange/raw audit only, not a release approval.
python -B cad/v22/native-verification/native_verify.py release \
  --step part.step --step-sha256 <sha256> --stl part.stl --stl-sha256 <sha256> \
  --historical-verdict HOLD --source-root /verified/source \
  --source-commit <40-hex-commit> --source-digest <trusted-inventory-sha256> \
  --receipt exchange.json

# Direct synthetic native and metadata tests.
python -B cad/v22/native-verification/test_native_verify.py
python -B cad/v22/native-verification/test_prepare_check.py
```

## Scope and gates

- **fast:** exact input hash, actual native topology, all leaves inspected. Not a material or
  assembly test. Single closed shell is deliberately conservative for these checkpoint bodies.
- **assembly:** before/after/tool are hash-bound. Preserve the 0.0001 mm³ default cut balance
  gate, then use independent directed missing/added native material checks under 0.00001 mm³.
  An explicit local extent never claims whole-body equivalence. Optional
  `--adaptive-diagnostic` measures eps 1e-9 and 1e-10 only after a default scalar HOLD; it
  cannot override that gate. Invalid native results, timeouts and failed comparisons HOLD.
- **prepare:** metadata verification only; exact historical Python source digest, full
  source inventory, external manifest SHA, preset/count, all eight expected artifact roles,
  sizes and hashes. No geometry, checkpoint equivalence, or cache-admission claim.
- **release:** invokes the unchanged independent STEP exchange and raw binary-STL gates.
  Its positive status is `EXCHANGE_AUDIT_PASS`, with `exchange_only: true` and
  `release_authorized: false`. This intentionally does not link geometry between STEP and
  STL, authenticate caller-supplied historical verdict, verify design-reference fidelity,
  or certify all required product gates. Existing HOLD/RED/UNVERIFIED cannot pass.

Execution is bounded by `--timeout-seconds` (default 120). A separate native worker cannot
replace the parent-owned receipt; optimized Python is refused. Exit 0 means the requested
scope passed, 1 means completed HOLD, 2 means input/execution/timeout HOLD. The receipt
records source and artifact digests, exact validator pins, runtime and stage evidence.
There is no automatic cache or release admission from a receipt.

The historical generator still requires actual final all-marker checks, native wall/stock/
mate/route guards, raw mesh, STEP exchange, reference fidelity where applicable, registry
provenance and physical print tests. The verifier is a separate gateway, not a change to
these checks. Future source-integrated checkpoint reuse must preserve every one of them.

## Independent validators

The canonical upstream validators remain available at their original paths:

```sh
python -B cad/v22/swarm-validation/validate.py step part.step --expected-solids 1
python -B cad/v22/swarm-validation/validate.py stl part.stl --expected-components 1
python -B cad/v22/swarm-validation/validate.py closure delivery.zip SHA256SUMS
```

Historical STEP limits remain 0.0001 mm bounds and max(0.001 mm³, 1e-6 relative volume).
These differ from the stricter default cut-integration scalar and directed-material gates.
See [NOTICE.md](NOTICE.md) for exact provenance.

## Measured scope

On the engineering environment, the exact historical Split36 preparation entry point
completed cold in 28.442 s and reproduced the expected native V9a volume
9998.614783565328 mm³. The staged repository-root native CLI tests passed 11/11 (33.875 s); the
metadata-only preparation checker passed 7/7 synthetic byte fixtures (1.106 s).

An experimental BRep cache retained identical default bounds and volume, but serialized
bytes changed on re-export and an independent signed-material diagnostic was interrupted.
The cache was not qualified or shipped. No speedup, cache integrity, final native part,
or physical fabrication claim follows from this measurement.

# Proposed adaptive STEP volume screen

Status: source-only, opt-in engineering proposal. The existing STEP validator, CI, release rules and historical RED receipts are unchanged. This is not an approval of any existing transport or a manufacturing release.

## Rationale

OCCT's ordinary volume overload uses nonadaptive numerical integration. In a complex trimmed-surface exchange, a tiny change to representation can alter its numerical integration error even when the actual material volume is effectively unchanged. The adaptive overload accepts a relative *numerical integration* target; it does not change CAD/STEP modeling tolerances. Gauss–Kronrod provides a second numerical method. Neither its estimate nor the spread between methods is a rigorous volume-error certificate.

References: [OCCT 7.8.1 BRepGProp declarations](https://github.com/Open-Cascade-SAS/OCCT/blob/V7_8_1/src/BRepGProp/BRepGProp.hxx), [OCCT 7.8.1 implementation](https://github.com/Open-Cascade-SAS/OCCT/blob/V7_8_1/src/BRepGProp/BRepGProp.cxx).

## Contract

- Caller uses unchanged default topology/bounds inspection and immutable geometry bytes; this first implementation handles exactly one valid solid with one closed shell and no non-solid leaves. Multiple-solid matching requires a separately reviewed extension.
- Freeze the physical volume limit from the original inspected reference once: max(0.001 mm³, 1 ppm × abs(reference default volume)). Bounds remain 0.0001 mm. Never increase the limit based on an adaptive value, failed result, or estimate.
- At eps 1e-8 evaluate Gauss and Gauss–Kronrod (native exact surfaces, no triangulation or healing), each once for each operand. For each operand the numerical screen margin is method spread plus the maximum reported absolute integration-error estimate. If both method deltas, conservatively enlarged by both margins, are within the frozen limit, return a volume-screen pass.
- Otherwise refine once at eps 1e-10 using both methods, adding the previous-to-current numerical drift to the margin. With the fixed final resolution, return pass if the upper screen is within the same physical limit, RED if the lower screen exceeds it, otherwise inconclusive. Stop on invalid or failed measurements without retrying, changing eps, or altering the model.
- Persist original ordinary-volume delta as a diagnostic, not a new pass/fail override under this prospective policy. The numerical margin is a conservative engineering heuristic based on estimates, not a mathematical interval bound. A pass is narrowly an adaptive volume comparison; it never proves full geometric equivalence.
- Run A (native vs delivered), then B (delivered vs roundtrip) through separate comparisons. A caller must retain exact artifact hashes, the original default validator receipt and each integration row (the callback supports this). Cache measurements *only* against exact immutable artifact hash, kernel/runtime pin, method, eps and policy version; do not cache geometry by filename. Never enter B on A RED/inconclusive. Stage C and manufacturing release remain separate and are not authorized by this module.

## Test and use

From this directory:

    python -B -m unittest -v test_adaptive_step_policy

All eight tests use synthetic inspections and measurements; no native or STEP reader is invoked. The tests cover clear/ambiguous/RED refinement, original-reference tolerance freeze, invalid topology and bounds, bad numerical estimates, the absolute floor, and a default-volume false alarm with a wide adaptive screen margin. The production adapter is lazy and unexecuted in this proposal. Before integration, independently review this branch and the native adapter on a bounded analytic fixture plus real exchange, then require the normal source-specific marker, seat, inside-wall, raw-mesh and physical-fit gates. Never reinterpret a recorded RED as a global pass from this policy alone.

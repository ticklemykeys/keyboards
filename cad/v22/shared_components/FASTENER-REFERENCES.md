# Opt-in common fastener reference sources

The source-only alias lock remains unchanged. Its original 21 groups and 52
source occurrences still have mandatory matching aliases. The new canonical-only
references are a separate lock because there are no current variant consumers
to register as aliases. No existing entrypoint, registry ID, product CAD,
mount, physical tolerance or release changes are made.

```sh
python -B cad/v22/shared_components/fastener_lock.py --root .
python -B cad/v22/shared_components/fastener_lock.py --root . --json
python -B cad/v22/shared_components/fastener_lock.py --root . --resolve hardware_reference.m4_shcs_nominal
python -B -m unittest discover -s cad/v22/shared_components -p 'test_fastener_lock.py'
```

The explicit verifier checks the existing alias lock as well as the two
canonical-only source files. Their immutable historical Git blob, SHA256 and
byte-length anchors are fixed in the verifier; coordinated source plus manifest
changes are rejected rather than silently repinning a historical reference. It returns a source path only, not an import or
CAD qualification. The local reference package independently checks exact
historical file bytes before compiling ordinary unoptimized source into
qualified modules; no vendor bytecode loading or existing variant path mutation.
Use a fresh isolated interpreter without preloaded reference modules. Trusted
wrapper, interpreter and dependency environment assumed.

- Nominal M4×8 screw: local bearing plane Z0, shank +Z. Original native visual
  with chamfers/socket is separate from two full nominal head/shank guard
  cylinders. No actual fastener tolerance is certified.
- Measured6 insert: original sampled 6.01 mm OD ×6.00 mm axial envelope.
  Maximum measured-sample reference only, not a pilot or tolerance specification.
- Historical legacy4 insert OD6.3 ×4 nominal is explicit **metadata only**.
  A native resolution or factory request rejects; measured6 never substitutes.

A caller's receiver, plate boss/recess, seating/lip, stop, installation heater,
driver, physical thread engagement, pose, and complete guard checks remain
variant-owned. No current CAD consumer is migrated. No private case or printed
test evidence is part of this lock; original historical file provenance is
pinned in the source manifest. Physical fit, independent native/mesh/STEP and
release remain separate gates. The reference definitions are not purchased
hardware part numbers.

This example illustrates the opt-in local reference role only; it is not a
production mounting position:

```python
from fastener_reference import (
    verify_source_pins, nominal_screw_guard_parts, insert_envelope, MEASURED6,
)
verify_source_pins()
screw = nominal_screw_guard_parts()
insert = insert_envelope(reference=MEASURED6)
```

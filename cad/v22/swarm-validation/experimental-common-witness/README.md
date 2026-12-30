# Native common witness diagnostic (experimental opt-in)
`common_witness.py` is additive, not a new acceptance gate. Run only after caller has already completed the existing strict non-destructive native common and recorded its complete warning/error report. For local exact frozen operands, invoke `check_native_common(a,b,result,known_points,warnings=...,errors=...)` with booleans that include any warning/error/alert found by the existing caller. Keep original volume and signed checks unchanged. Restrict to a small local proof (not automatically a whole-body pass). Caller should pin immutable operand file hashes, operation and source witness coordinates, and record observed result counts and all native report alerts alongside returned diagnostic. No replay on failure, no threshold relaxation, no automatic manufacturing approval.

* `CONTRADICTION_HOLD`: zero-solid common conflicts with independently classified IN/IN point whose computed distances to operand boundary face compounds are both >0.0001mm. The existing classifier tolerance is 1e−7mm. The 0.0001mm point-confidence margin is **not** a new tolerance for CAD Boolean/result acceptance and is not a rigorous numerical error bound. Classifier and distance algorithms are still kernel calculations; a positive diagnostic rejects apparent emptiness, not a replacement for valid signed material proof.
* `UNKNOWN_HOLD`: invalid operand, ambiguous/near-boundary point, kernel validation issue or recorded warnings/errors. Preserve original HOLD.
* `NO_CONTRADICTION_FOUND_NOT_DISJOINT`: no confirmed common interior among supplied bounded landmarks. Never proves disjointness; never turn an existing HOLD into PASS.
* `NONEMPTY_NOT_EVALUATED`: original operation yielded solid(s); continue original gates, never certify result here.

One actual immutable solid per operand, allowing pure compound wrappers only after recursively inspecting all leaves (no discarded free faces/edges/multiple solids/empty branches), native closed shells, valid, finite positive volume and infinite point OUT. At most 64 explicitly chosen point triples. Distances are to boundary faces rather than solid material; a positive distance excludes surface coincidence under this diagnostic. Stops after first confirmed witness. No common, cut, fuse, healing, mesh repair or fuzzy operation executed by checker itself. Existing source/marker/stock/STEP/STL/physical gates stay independent.

## Synthetic validation only
Run with Python and CadQuery/OCP in the existing native CAD environment:

```sh
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python test_common_witness.py -v
```

The tests use real native boxes and deliberately inject an empty result from a disjoint operation into known-overlap operands. They also cover invalid wrappers, malformed observations, missing or malformed result shapes and inspection exceptions. The adapter returns UNKNOWN_HOLD for failed shape inspection before any witness analysis. No product geometry, archived receipts, or release authorization are included. This is a local diagnostic experiment, not a replacement for existing checks, and no automatic caller is wired in.

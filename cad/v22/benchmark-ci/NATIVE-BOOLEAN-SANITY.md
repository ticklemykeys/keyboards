# Native OCCT Boolean sanity controls
Generic synthetic diagnostic, no user CAD, no uploaded geometry, no STEP/mesh,
no production admission. Run one fresh process:
```sh
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  timeout 20s python native_boolean_sanity.py > result.json
```
Exact tested Python bindings CadQuery 2.7.0, OCP 7.8.1.1. No dependencies
installed. One OCCT internal thread, serial safe mode, default additional
tolerance 1e-7 mm, glue off, OBB disabled, inverted solid check active,
history enabled. Explicitly hold on warnings/errors, malformed values,
unexpected classification, location, signed volume or topology.

Three independent 10×8×4 mm box pairs. B is moved using a TopLoc placement.
All have signed volume320 mm³, exact closed solid validity and infinite OUT.
Expected directed CUT (A-B/B-A), COMMON values are 0/0/320 (identical),
64/64/256 (2mm placement), 320/320/0 (100mm placement). These are finite
synthetic checks for diagnostic instrumentation, NOT a replacement material
equivalence test. World extent, COM, orientation, location matrix and
determinant, predetermined in/out points, argument-analyzer modes and reports
are recorded. The OCP analyzer OperationType is read-only and UNKNOWN, so the
selected argument checks do not establish CUT-specific pair suitability.
Each Boolean direction uses fresh independent inputs. No repair or tolerance
change. Any real geometry failure remains HOLD; never use these control
results to clear it.

Official pinned source:
- https://github.com/Open-Cascade-SAS/OCCT/blob/V7_8_1/src/BOPAlgo/BOPAlgo_ArgumentAnalyzer.hxx
- https://github.com/Open-Cascade-SAS/OCCT/blob/V7_8_1/src/BRepCheck/BRepCheck_Analyzer.hxx
- https://github.com/Open-Cascade-SAS/OCCT/blob/V7_8_1/src/BRepClass3d/BRepClass3d_SolidClassifier.hxx
- https://github.com/Open-Cascade-SAS/OCCT/blob/V7_8_1/src/BRepGProp/BRepGProp.hxx
- https://github.com/Open-Cascade-SAS/OCCT/blob/V7_8_1/src/BRepBndLib/BRepBndLib.hxx

Observed all three controls PASS. This supports the diagnostic distinction
that valid equal-mass solids may still be disjoint in world space. It does not
identify a cause for any unseen or held real CAD file.

Review v2: the entire result must be non-null and exact-valid before recursively
walking terminal topology with TopoDS_Iterator (cumulative location/orientation).
Only unique valid solids are allowed; an actually empty root compound is the
only empty result, nested empty compounds and non-solid leaves are HOLD. IsSame
rejects duplicate TShape+location independently of orientation. Mass is evaluated
only after that preflight. Six actual mixed controls, cube + outlying face/edge/
vertex both direct and nested, were valid whole compounds with one solid and
were rejected specifically for non-solid leaves. Nested solid positive and
duplicate-solid negative controls passed. All original analytic controls and
five pure helper tests still pass. Current receipt: result-v2.json.

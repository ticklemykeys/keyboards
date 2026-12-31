# Dedicated standalone Split42 native source candidate

Source-only migration of the [exact historical standalone split closure](https://github.com/WaylonWalker/zmk-config-42block/tree/484d37e57f3d0302bd72400d0db6d11a02182f05/cad/v22/dec26-split-full-source-ci)
from Git tree `f1639fe5fe4d1d02e4624645abf16ff33794e4d1` into the same
repository-relative path. It is original TMK parametric design source covered
by the existing [CAD license notice](cad/LICENSE.md); no third-party model,
private archive, generated shape or binary donor copied. The source
migration does not release manufacturing geometry or change the part registry.

All 23 original blobs were fetched and individually checked against their
Git object IDs. 21 Python geometry/helper files and archival README remain
byte-identical; only `split_full_ci.py` changes. The original entrypoint blob
was ba16e61d919a29f3e9cd1caadbae1ed7bd749225. The original README is retained
for provenance, not a new qualification claim. Nested lower_v9 subtree
remains `3cd48daeebbb874b85c005dbc8f458bbd9f9339b` exactly. In contrast,
using migrated joined or compact helpers would replace four nonidentical
files and the dedicated split script. This candidate intentionally does not.

## New proof boundary, unchanged design cuts

Preserve source-native split stock, accepted contour and rigid layout tool
paths, independent left/right stock, wells, actual lower cutter and exact
source Ø0.05 marker before/after each cut, checkpoints, rim disjoint-Z guard,
final inside-wall added/removed-volume guard and raw audit. No cut geometry,
tolerance, marker, seam or wall change. Require exact source commit, aggregate
source Python digest, complete pinned preparation members, safe filenames,
strict one-solid STEP loads and no overwritten delivered outputs. After
native full hand proof, export STEP, read it back, measure both exact
directional material differences and volume difference using the same
thresholds as the migrated joined-family exporter. Fail closed for invalid
shape or mismatched material. Only after this passes tessellate actual
delivered STEP at the original .035 mm/.12 rad absolute tolerance. Verify
raw log, topology, mesh SHA, exact binary triangle count and source proof.
New split preparation/proof v2 schema explicitly geometry_release:false,
keeps split preset and hand (not permanent PN).

Existing R01 TMK-1061/1062 remains HOLD; no R02 allocated or source mapping
changed. This is a dedicated source-review candidate, not an automatically
admitted website/CI registration. The private worker must gain separately
reviewed Split42 adapter and authoritative revision binding after native
proof/registry review. No full native board was run.

## Actual bounded local evidence

CadQuery 2.7.0. Run:
```
PYTHONDONTWRITEBYTECODE=1 timeout 90 python -m unittest discover -s tests -p test_split42_native_port.py -v
```

Five tests passed (~0.70–0.83 s test execution, imports extra): actual split
layout 18/21/27 locations, unique key positions, real marker volume,
delivered STEP and independent raw topology on an actual placed synthetic
one-key cut (not the full lower negative), no-overwrite, wrong material
and multiple solids rejected, and exact preparation members fail closed.

Additionally built **actual original V9a lower tool** in 4.123 s and placed it
at the actual first original42 right key pose on synthetic local 24x24x13
mm stock. Native result valid one solid; marker .0004908738521234632 before,
.000490873852123466 after; removal 1466.4637072307132 mm³.
Delivered native STEP and parsed solid valid, one solid, source and parsed
volumes 6021.536292769287 and 6021.5362911336715 mm³; delta
1.6356152627849951e-6 mm³, relative 2.716275686570313e-10.
But exact directional missing 6021.536290968896 and added
6021.536289341592 mm³, gate **HOLD**. No STL emitted. Total 17.3109 s.
This is the same near-whole-volume directional comparator symptom seen in
prior joined studies, not evidence that solids match or differ materially.
Do not waive from matching volumes. No full board claim or artifact released.

Reproduce separately, expected to HOLD on this environment:
```
PYTHONDONTWRITEBYTECODE=1 timeout 75 python tests/split42_lower_fixture_diagnostic.py
```
No retained geometry. Failures return nonzero; never promote based on this
synthetic test. Production next: conservative STEP equivalence investigation,
then one actual full hand build under bounded CI and independent review before
part-revision registration. Current branch contains only source/tests/docs,
not full CI workflow enablement, geometry or registry changes.

A later exact diagnostic replay (21.7956 s) also compared BRep structure,
placement and sparse inclusion: source/parsed 155 faces, 429 edges, 275
vertices, one solid each; identical face types (63 plane, 2 extrusion,
59 cylinder, 25 B-spline, 5 cone, 1 torus). Both global FORWARD and exact
identity 3x4 placement. Bounds differ by approximately 1.1e-13 mm maximum;
centers within 2e-9 mm. Local face-orientation counts forward/reversed
64/91 to 61/94, edge orientation 216/213 to 219/210. A deterministic 7x7x7
bbox cell-center OCCT point classifier at tolerance 1e-7 mm agrees on all
343 samples (264 IN, 79 OUT, zero mismatch). These weak diagnostics argue
against gross placement/global orientation mismatch, but do NOT establish
material equivalence; local STEP representation, tolerances/orientation
and directional Boolean behavior merit investigation. Both directional
whole-volume comparison failures persist on replay; no STL. The diagnostic
script reports these non-certifying fields separately from the actual gate.

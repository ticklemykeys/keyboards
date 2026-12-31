# One-root validity and residual topology experiments

Research-only source, not installed in the family pipeline, not a production
or release gate. No persisted analyzer, no shared mutable shape across
requests, no repair. Reference predicate is
`cad/v22/dec26-joined-family-full-source-ci/family_proof.py::valid`
at commit 749f920792b809ad32c7882d674deffbabcb25ee. This preserves original
CadQuery Solids() cardinality semantics, not a stronger occurrence count.
An original valid verdict does not imply a pure result, material equality,
or STEP transport fidelity.

The candidate uses one default BRepCheck_Analyzer for the unchanged root,
checks root validity then queries each constituent from the analyzer's
populated map. It does one solid enumeration instead of the original two.
Do not reuse across mutation, Boolean, import, transformation, topology
context, different configuration, or threads. The prototype does not alter
any tolerance or claim broad equivalence beyond tested fixtures.

The separate residual classifier traverses occurrences, refuses null or
non-solid residuals, repeated occurrence, nested empties, open/inverted
solids, invalid exact-mode checks and nonpositive/nonfinite signed volume.
It also refuses multiple distinct solids because disjointness is unproven.
Its clean-report argument must come from actual verified native reports.
The classifier cannot establish report provenance itself. Unknown report,
transfer or closure stays HOLD. EMPTY and SINGLE_SOLID are observations, not
an exchange PASS. Tested nonfinite volume is an injected scalar control,
not a constructed invalid native geometry. Geometric internals are not
universally audited for nonfinite values.

## Run restricted native experiments

Using Linux CPython 3.12 and existing pinned runtime:
cadquery==2.7.0, cadquery-ocp==7.8.1.1.post1.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python -B test_probe.py -v
python -B test_probe.py --bench
```

Synthetic fixture runs only; no full board, STEP delivery, final exchange,
production model or physical print is tested. Benchmark arms read a fresh
independent in-memory BRep snapshot each repetition and verify snapshots
remain byte-identical after analysis. Timings exclude snapshot acquisition
and validation, report alternating paired medians of total, initialization,
root and constituent query stages. Keep benchmark output private unless
explicitly approved.

Primary reference:
https://github.com/Open-Cascade-SAS/OCCT/blob/V7_8_1/src/BRepCheck/BRepCheck_Analyzer.cxx

## Expanded contextual qualification

Run on the clean public source checkout with exact reference files:

```sh
python -B qualify_context.py
```

One fresh subprocess per fixture, a 25-second cap per child, stop at the
first failure or timeout. The source fixture functions are the current public
M4 flat-roof tool, rounded switch seat, and lower center pin annulus at
33750eab8f9f8cc8c12551d653d302fc6343481c. This is not a replay of the earlier
common6 recess experiment. The synthetic adversaries include nonidentity
placement, shared TShape at distinct locations, actual shared split face in
ordinary/nested compounds, tangent compound, valid raw degenerate polar
edges and an invalid open solid.

The original reference is imported directly from the pinned source and its
verdict compared against the candidate on independently acquired native
binary copies. Source fixtures must first validate with the original.
Each alternating timing pair uses a fresh copy and checks the entire native
binary representation before and after, excluding snapshot time from
validation timing. Keep receipts and timing output private. No board model,
STEP delivery, production validity policy or raw mesh is qualified here.

## Independent direction scheduling (synthetic only)

```sh
python -B test_schedule.py -v
python -B directional_schedule.py
```

Both arms launch fresh independent interpreters for the two directions.
One arm launches serially, the other concurrently using two supervisory
threads. Each process verifies exact operand bytes, independently reads
both binary native solids, uses the pinned diagnostic low-level BOP
configuration with non-destructive processing, and captures its actual
kernel report. The candidate is compared against the serial arm's exact
residual class and result serialization. Failed/missing receipts, nonzero
exit, timeout, duplicate worker identity, operand mutation or unexpected
classification remain HOLD. Each worker has a 25-second cap. The only
actual geometry controls are tiny independently constructed equal boxes
and partially overlapping equal-volume boxes; the latter are expected to
be non-equivalent.

The low-level diagnostic BOP is not a replay of the production CadQuery
wrapper. This tests scheduling mechanics, not STEP fidelity or curved
material equivalence. Process startup dominates these tiny preliminary
cases; do not extrapolate timing to a full CAD component. Do not run the
held full-board STEP comparison. No prior failure is waived. Keep receipts,
hashes and timing logs private.

### Isolated STEP scheduler diagnostic (stop on first uncertainty)

`step_schedule.py box` is the bounded first fixture; the public source-pinned
`m4_roof` fixture must not be invoked until the box passes. This is a diagnostic,
not release authority. Use an external total timeout, e.g.
`timeout 60 python -B step_schedule.py box` in the pinned runtime. Each child
also has a 30-second timeout. An independent process writes the exact STEP
with the normal AsIs/pcurves/precision-0 settings, and another reads the
verified file hash using the normal OCCT transfer defaults. Actual writer,
complete load, and reader transfer check iterators are required and warnings
or failures refuse the run. No explicit post-transfer shape normalization or
repair is performed. Intrinsic processing in stock OCCT transfer is not
independently excluded. The exact-mode operand check, source snapshot,
original numeric wrapper comparison (native report not exposed by the old
wrapper), strict actual native-reported serial low-level BOP directions and
strict parallel directions are separate requirements. Any discrepancy
stops advancement; a pre-export/post-export byte mismatch is a refusal even
if native write status and reported transfer checks are clean. This is not
proof that a mismatch changes material. An independently thawed sacrificial
export operand could be separately qualified without mutating the frozen
source proof operand.

`python -B -m unittest test_step_schedule` exercises the report-policy
helpers without geometry exchange. No receipt, file hash, measured timings,
or generated STEP/BRep data belongs in source control.

A separate explicitly named `box_sacrificial` diagnostic uses a different
native root reconstructed from the exact pre-export bytes as writer input.
The original proof root remains untouched and must serialize to the same
bytes after transfer. Writer-input mutations are separately recorded but
never interpreted as proven harmless. The STEP reader is still a fresh
process and the comparison is still against the frozen proof bytes, not
against whatever the writer changed. The original shared-object diagnostic
remains available unchanged in its refusal policy. Each invocation has
the same external time cap and all other gates remain mandatory.

The separately bounded `m4_roof_sacrificial` case uses the pinned public
`hardware/m4_roof_flat.py:rear_tool()` exactly; no whole model or reconstructed
surrogate. The rehydrated native proof input must serialize to identical bytes
before any writer runs. A mismatch here stops acquisition, regardless of
native exact-analyzer validity. Do not normalize the snapshot or proceed to
reader/CUT on that result without a separately qualified identity method.
All subprocesses pin OMP/BLAS/MKL thread environment to one; low-level
kernel parallelism remains explicitly disabled per process.

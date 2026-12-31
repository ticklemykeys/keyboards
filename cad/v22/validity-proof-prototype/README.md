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

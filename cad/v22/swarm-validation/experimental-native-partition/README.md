# Native three-input membership diagnostic (synthetic only)
Run: OPENBLAS_NUM_THREADS=1 timeout 90s python -B -u check.py
Use fresh output; script refuses existing proof folder and optimized Python.

A = before stock, T = exact cutter, C = candidate. Expected retained
material is A ∩ not(T). A single non-destructive BOPAlgo_CellsBuilder
partition of A,T,C has seven possible occupied membership classes (some may be empty). For each bit
triple in {0,1}³ other than 000, select native cells by AddToResult(take,
avoid). Missing expected volume is class 100; unexpected candidate
volume is the sum of 001, 011,111. This is the exact set identity when
the partition and its classification are correct. No expected-retained
intermediate is separately constructed and subtracted from candidate.

Every original input is required to be exactly one valid closed positive-volume solid. Every native result leaf must be a closed valid solid with finite strictly positive volume (empty result allowed), no warnings/errors, each partition cell must appear in exactly
one membership class by native topological identity, and each original
operand volume must reconstruct within the existing 0.0001 mm³ scalar
limit. Missing and extra are each assessed under existing 1e-5 mm³
threshold; physical marker remains independently intersected with C,
retaining existing 1e-7 limit. Existing source, feature, clearance,
marker, raw mesh, exchange and physical gates must remain independent.

Nine actual synthetic checks, including exact retained, omitted material,
uncut tool material, equal-volume shifted cut, equal-volume remote edit,
near-coincident 2 nm shift, removed protected marker, and separate outside-stock outside-cutter (001) and outside-stock inside-cutter (011) additions. The 001 control is exactly 1 mm³; the 011 control is .25 mm³ outside-stock inside-cutter plus .25 mm³ retained in the cutter inside stock. Both are deliberately rejected. No held model,
no precision changes, no existing gate edits. Each operand was frozen
before the test and the original bytes checked afterward. All fixture generation and independent marker intersections use BOPAlgo_BOP with explicit non-destructive mode and warning/error checks; the receipt pins CadQuery 2.7.0 and OCP 7.8.1.1 and records Python runtime. The prior v1 archive remains historical.

This is evidence that the set formulation and OCCT API work on simple
valid solids with known analytic volumes; it is not evidence that complex
real geometry partitions will be valid or accurate. Shared kernel error
or a partition failing to classify a real shape remains a common-mode
risk. A passing candidate would still need independent numerical
conservation/marker/feature guards, source provenance, and acceptance
review. Do not treat invalid partition, omitted cell, unexpected warning,
non-solid leaf, or failed reconstruction as zero material. No replacement
of existing directed gate or promotion of prior HOLD is authorized.

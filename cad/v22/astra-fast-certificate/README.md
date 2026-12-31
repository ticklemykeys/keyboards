# Exact orthogonal material experiment

Research only. Does not change any release, import or repair procedure. Authority extends to the represented regular closed sets of two trusted OCCT solids in memory. A binary reader or STEP translator can lose information before comparison. This code cannot prove fidelity to the original file, intended dimensions, or physical part. Missing output, native crashes, timeouts and unverified units or transfer provenance must remain HOLD.

Use a fresh Linux x86-64 CPython 3.12.16 environment with the pinned packages in requirements.txt. Install dependencies in a virtual environment. Run in this directory with a new writable output location. The benchmark creates private geometry on disk. Keep it outside version control.

```bash
set -euo pipefail
umask 077
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m pip install -r requirements.txt
python -B test_certificate.py -v
python -B topology_tests.py -v
python -B bounds.py
work=$(mktemp -d)
timeout 900 python -B bench.py "$work/trials"
timeout 120 python -B paired.py "$work/trials" > "$work/pairs.jsonl"
timeout 30 python -B certificate.py "$work/trials/scale3/a" mm "$work/trials/scale3/b" mm
```

The CLI reads two OCCT BinTools single solids independently. The caller must verify both unit labels externally. Exit 0 CERTIFIED means exact regular-set identity. Exit 1 DIFFERENT supplies an open rectangular cell in mm with opposite occupancy. Even a nonzero difference below a volume tolerance is a difference. Exit 2 HOLD covers refusals and caught exceptions. Treat all other failures as HOLD. Never apply this CLI to untrusted data. The Python API requires independently acquired operands without shared mutable subshapes. A root partner check alone cannot prove independence.

## Why the certificate works

* Require a forward solid with one forward closed shell and only the prescribed hierarchy, identity locations throughout, positive raw tolerances at most 1e-7 mm and geometric BRepCheck with exact mode. This cap is a refusal criterion. No coordinate snapping, tolerance adjustment or repair occurs. Exact mode in OCCT alone is not a mathematical proof.
* Require coordinate-axis plane frames and bounded straight axis-parallel 3D and UV lines with identical ranges. A planar pcurve may be produced on demand by BRep_Tool. Both affine maps agree with both exact vertices at the same parameters, so they coincide over the whole interval. Binary floats become exact integers or rational numbers. Nonfinite values fail closed.
* Accumulate orientation through the topology. Derive the signed normal from the plane derivatives and face sense. Rebuild each directed rectangle independently of enumeration, enforce one positive outer loop, strictly contained disjoint negative holes, shared vertex identity and two opposite uses of every shared edge on distinct faces. Reject every other wire class.
* Subdivide on the union of exact vertex coordinates. No admitted boundary can cross the interior of an open grid cell. A planar rectangle contributes four signed corner impulses. Two prefix sums recover its mask on the support plane. Subtract hole masks. Reject overlapping sheets even if their normals cancel. A third prefix sum of negative outward normals recovers material occupancy from the empty exterior. Check binary values, empty far side and identical fields from all three directions. At most 10000 loops and four impulses each fit signed int32 including intermediate sums. Limit the joint grid to one million entries and each solid to 4096 faces.
* For bounded regular closed sets the closure of occupied open cells recovers all material. Equality of every cell therefore suffices, including compatible face partitions. The proof concerns material, not topology equivalence. No isolated lower-dimensional remnants are admitted. It assumes faithful OCCT evaluations and valid solid semantics. Arbitrary self-intersecting or malicious kernel structures are outside the contract.

## Measurements

bench.py saves native inputs before STEP writing and freezes imported solids once for round trips. Other controls use two independent constructions. Metadata hashes bind the frozen inputs. Each arm uses a separate child with three fresh reads per arm, one read per repetition of each operand. The two directions each call the serial CadQuery _bool_op wrapper with BRepAlgoAPI_Cut. Reported cut time excludes operand checks, result checks and I/O. Certificate time includes both validity checks. Result snapshots precede result validation. A failed trial stops the suite. Inspect retained files before proceeding. Invalid orientation and inconsistent unit controls have no cut baseline. Internal kernel alerts and all STEP transfer diagnostics are not exposed by this harness.

paired.py alternates arm order on the five equal scaling controls for six pairs. Add the baseline validation column once per pair to compare with certificate time. Fresh reverse operands are read from the same hashed files. RSS is process high water in KiB, including libraries. No timing here predicts general curved model performance.

bounds.py runs separate exact sphere controls. The octree charges all independently unresolved cells to the discrepancy budget. The shell uses an upper bound on pi. For a convex inscribed approximation containing the ball of radius R-e, each facet projects onto at most a spherical cap of area 2 pi R e on the outer sphere. Covering the sphere thus requires at least 2R/e facets. This example is not a general lower bound for analytic matching.

## Primary references

* [OCCT BRep_Tool](https://dev.opencascade.org/doc/refman/html/class_b_rep___tool.html) for planar pcurves and ranges.
* [CGAL arrangements](https://doc.cgal.org/latest/Arrangement_on_surface_2/index.html) for exact subdivision and overlays.
* [CGAL polygon mesh distance](https://doc.cgal.org/latest/Polygon_mesh_processing/group__PMP__distance__grp.html) for the scope of bounded Hausdorff error.
* [Hart, Sphere tracing](https://graphics.stanford.edu/courses/cs348b-20-spring-content/uploads/hart.pdf) for derivative bounds and safe distance steps.

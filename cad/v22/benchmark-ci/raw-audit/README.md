# Experimental scalable raw STL auditor (separate opt-in workflow)

This separate candidate never edits the existing 1,000,000-face production validator or the other benchmark workflow. Exact root-authored Rust source SHA256 e4a5d3fe662b430b787a5b6b085771dd80303fef28c617b5a8aa4a179871e571 is compiled in disposable runner scratch. Official Rust1.99.0 distribution archives were verified against manifest SHA ce6dddc886364f8d786514771212cebe9b731ba82d6b859951c6b0ccc516b6a2; exact hashes pinned in workflow. Manifold 4.0.0 wheel SHA independently matches official PyPI metadata, a254da59383757433c932aada68a3b016495678eeb86d428f287189fefbc6db4. No global install when using existing scratch compiler locally; no hosted or personal toolchain modifications. Artifact JSON only, no generated meshes/private assets.

Runs 15 known small adversarial malformed/topological fixtures with expected return codes (0 valid, 1 invalid topology, 2 refused malformed/bounds). Existing validator outputs recorded for comparison. Then rebuilds current exact native-authored V9a cutter and raw mesh without repair; original gate and experimental audit must both pass on same bytes, equal face count and signed-volume delta <1e-6 mm³. Two actual-cutter generic-stock Manifold mesh tests D3 and D15 exercise growing input size. Exact equality indexing, no approximate mesh welding/repair. This is not BREP equivalence or complete board.

Optional manual above_limit flag also creates two larger source-cutter generic-stock meshes (D21, D42). Their old checker must explicitly refuse at >1M facets; that is HOLD_ORIGINAL_1M_LIMIT even if experimental auditor passes. Candidate benchmark pass is not a release decision. Original cap remains binding. No routine PR triggers or release changes. Parent's independent earlier above-limit D21/D42 experiment is distinct; this workflow's optional larger cases not locally executed and have no claimed geometry match to prior output.

Local test of this follow-up before final receipt-code hardening: all15 adversarial outcomes and exact return codes matched. Actual current source 40,414 facets prior audit .606s vs Rust .0377s, signed volume delta0. D3 106,634 facets prior1.214s vs Rust.0896s, delta0; D15 802,620 facets prior11.317s vs Rust.686s delta−1.46e−11. Single observations under local contention, not robust median. Local actual result PASS_EXPERIMENT_ONLY. Final assertions were tightened to require the actual matching expected exit codes and package pins, using unchanged observed baseline values; no geometry changes. Workflow has not been dispatched.

Local: using an already verified Rust1.99 compiler and isolated Python environment with existing native requirements + exact approved Manifold wheel:

    rustc --edition=2024 -O cad/v22/benchmark-ci/raw-audit/scalable_raw_stl.rs -o /tmp/scalable_raw_stl
    timeout 900s python -B cad/v22/benchmark-ci/raw-audit/run.py --repo "$PWD" --binary /tmp/scalable_raw_stl --work /tmp/raw-audit-geometry-new --out /tmp/raw-audit-receipts-new

Every failed or missing gate holds the benchmark. Neither workflow nor old source has been modified outside this private package.

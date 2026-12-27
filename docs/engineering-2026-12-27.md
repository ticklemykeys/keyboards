# Engineering checkpoint — 2026-12-27

**Engineering evidence only. No manufacturing release, print files or product approval.** This checkpoint records reviewed results from separate historical working builds; the migrated source on the new repository's main is not represented as generating these exact results. Artifact hashes identify reviewed objects, not public downloads.

## Original42 split: native working geometry

Left and right each passed the 21-station native geometry checks. The right was independently reviewed, including all 1,008 seat witnesses, its native rim operation and a clean single-component raw mesh. The right's 4 mm inner wall was preserved (zero volume added or removed from that protected wall); the rim operation removed 226.217426283 mm³.

| Evidence | Left | Right |
| --- | --- | --- |
| Native stations | 21/21 | 21/21 |
| Raw mesh triangles | 564,046 | 563,518 |
| Raw mesh SHA-256 | `1189d136878496b3bcf026a28d86120f95909997178ec0506048d21aa872cf0a` | `5ef197978ddcadee9c863e1b56148fd3f156f3a1b55d3e81e2f9c9a16d032f29` |

Historical run source commit: [bf9752d5bef156a7949d22b23ef2f683c586fcc8](https://github.com/WaylonWalker/zmk-config-42block/commit/bf9752d5bef156a7949d22b23ef2f683c586fcc8). Reported source digest (SHA-256): `0114ef866fce02d0d7aff636c6b6ff380fb9fa4ac74318eff362749de0c2260c`. These references identify the working run's provenance, not the migration commit or a released source/build pair.

**STEP exchange is not qualified.** The left default STEP A/B reimport comparison recorded volume deltas of 0.155 mm³ (A: pass) and 0.321 mm³ (B: fail), against the same 0.307 mm³ limit. A single passing direction/check does not clear B or qualify either delivered split-side STEP. Native working validity and mesh health are not interchangeable with independent exchange validation. The previously reported independent compact/narrow joined right-side STEP RED also remains separate and open.

## Joined-family seam and packaging

The joined-family edge8 study evaluated nine actual placements; none passed. Seven failed thumb-wire clearance; two failed battery reserve. This is a packaging constraint, not permission to trim functional wire paths or battery space. No joint placement from this study is approved.

An alternative mechanically re-engineered joint concept is in development. Its fit and assembly behavior require physical coupon evidence and proper final-case clearance checks. A good earlier coupon is useful history but does not qualify the changed concept, a complete keyboard joint or the family.

## Next gates

1. Complete independent STEP export/reimport checks for both split sides, including both directions/volume criteria. Keep native fit and protected geometry unchanged while investigating the B failure. Record exact export/import versions, configuration, tolerances and raw results.
2. Screen alternative joined joint placements against thumb wire routes, battery reserve, driver access, insert backing, shell wall and neighboring components; reject any collision rather than hiding it in a render.
3. Build and inspect a revision-identified physical joint coupon in the intended print orientation; record fit, seam closure/alignment, screw access, insert seating and repeated assembly behavior. Inspect unsupported surfaces and print quality. Do not infer a torque or life rating without measured results.
4. Validate final full case, including actual components, underside electrical routes, fasteners, battery and cover. Document support-free slicing/physical print evidence and dimensional observations before a manufacturing or print-ready release.

The migrated source and its narrower CI scope are documented in [repository README](../README.md), [joined generator migration](../MIGRATION-JOINED.md) and [compact generator migration](../MIGRATION-COMPACT.md). Only source-level notes are added here. Raw geometry, private reference data, personal firmware and generated proof files are not transferred.

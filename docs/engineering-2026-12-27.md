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

### Subsequent left STEP numerical diagnostic

An immutable read-only diagnostic of the **existing** left native and two exchanged files completed all 18 Gauss/Gauss–Kronrod integrations (three shapes, two methods, three integration settings). The worst tight pairwise volume delta plus numerical spread was approximately 0.000871 mm³, below the unchanged approximately 0.307632 mm³ criterion. All three tightened comparisons were within their original limits. This indicates the older default volume result was likely a numerical integration issue rather than detected material loss; geometric equivalence is not established. The original default B RED is preserved, and independent shape-equivalence/Stage C and portable STEP release remain unapproved.

### Split plate and hardware necessary screens

- **Plate screen clear, scoped only:** a native 2 mm plate skin derived from the original source outer wire, plus three provisional common M4 mounting stations, completed 17 reported native operations and 273 guards with all three station checks clear. The right working body was not recut; screw sockets, physical mounting and final plate assembly remain unproved.
- **Initial hardware screen RED (historical):** the 10 native operations / 198 candidate guard checks found two actual material conflicts and one stock-coverage failure: power holder/cut versus battery clearance, 118.257239 mm³; third mounting station versus battery clearance, 5.598620 mm³; reset positive holder outside stock, 0.007953 mm³. These conflicts were retained in the historical evidence rather than hidden by changes to the working case.
- **Corrected right plate necessary screen clear:** the exact 2 mm source-wire plate and three nominal M4 station locations, (120, −30), (174, −98), (130, −59) mm in the source coordinate system, passed 17 reported non-destructive native operations and 273 guards. Each mount backing and plate-foot check was zero missing material. The known right working body was unchanged, with no installed sockets or body cutting.
- **Corrected right hardware necessary screen clear:** the subsequent run passed 16 reported non-destructive native operations and 198 guards; all eight stock-coverage checks reported zero material outside stock. Seven source-native candidate components were generated: controller board, headers and sled, power holder and external grip, reset holder, and battery envelope. The earlier power/battery, mount/battery and reset-outside-stock clashes were absent in this bounded pose screen. This is not an integrated right-case build. In particular, plate fit against the external grip through its operating motion, final body sockets/cuts, doors, connectors, service and wire routes, and physical/slicer qualification remain open. No architecture or print release.

- **Corrected left separate plate and hardware necessary screens clear:** the independently handed left hardware and 2 mm plate each completed their bounded native screens. These and the right-side screens are necessary component-level evidence, not proof of final assembled clearance. The first right integration attempt had no completed native result after a workspace rollback. A later bounded first receiver checkpoint was durably retained, together with a reset diagnostic. Neither establishes completed native hardware integration or clearance through the controls' operating motion. Do not claim that either case contains all installed sockets/cuts.
- **Battery reference:** a standalone photo-informed model of the EEMB LP653042 cell, including foil pouch, taped terminal end, separately modeled leads, keyed two-position connector and contact representations, produced seven valid native reference components. The observed 29.92 × 43.50 × 6.46 mm pack measurements inform its main envelope; its 78.04 mm extended caliper span is not an installed wire reach or developed wire length. Small housing features, wire bend and relief are representative, not dimensionally qualified; connector series/pitch and polarity are not confirmed. Existing conservative battery clearance remains unchanged. No new installed-fit, electrical or physical qualification is implied.

## Macro9 compact wired pilot

The exact [source candidate](https://github.com/ticklemykeys/keyboards/tree/2bf244e648d6aa3041e983991f8b86fb84062b3f/cad/v22/macro9-wired-pilot) targets a 92 × 84 × 20 mm assembly including the 2 mm cover. A separate actual native necessary preflight of the source stock, nine parametric cutter placements, well, controller bay and single front-left USB clip completed 21 clean non-destructive native operations; all 20 local clearance guards reported zero material and zero contact. Subsequently, one source-pinned working build reused those 20 earlier witnesses and completed the actual nine-switch case cuts, USB/bay, four M4×8 stations and 2 mm cover. All 61 report-aware native operations and 32 working witnesses passed their scoped checks; all nine preserved V9a source-marker volumes agreed with expectation. The four M4 backing checks, body/cover and conservative screw envelopes had zero overlap/missing stock in their respective checks. Native nRF reference13 positive groups were screened against the case and cover (zero material/contact); these are representative source models, not fitted purchased electronics.

Three triangle-free native BREP checkpoints (post-bay, mounted body and recessed cover) were recorded. Independent direct raw topology audits following successful native gates reported:

| Working mesh | Triangles | Components | Degenerate/boundary/nonmanifold/winding failures |
| --- | ---: | ---: | ---: |
| Body | 324,938 | 1 | 0 / 0 / 0 / 0 |
| Cover | 8,100 | 1 | 0 / 0 / 0 / 0 |

This validates the native working geometry and raw review topology only. Nothing was designated for printing; detachable controller sled/header, actual purchased reset/USB plug, cable/diode fit, routing, support/bridge and slicer, identity labels, independent STEP exchange and physical assembly remain open. No part number or release has been assigned.

### Peaked USB opening and hatch concept

A subsequent full-containing peaked USB port revision completed 33 native operations and 28 checked witnesses; the modeled removal was exactly 120.35 mm³. This is scoped native geometry evidence, not a qualified support-free print or USB component installation. The hatch remains a design concept pending actual integration and clearance checks. A subsequent combined native Macro9 raw review passed its scoped checks; physical fit, slicing and approved print identity remain open. The battery hatch host passed its static screen only. Dynamic latch/door motion, service, retention and print evidence are not established. Neither the port revision nor hatch has a released part identity or approved print.

## Joined-family seam and packaging

The joined-family edge8 study evaluated nine actual placements; none passed. Seven failed thumb-wire clearance; two failed battery reserve. This is a packaging constraint, not permission to trim functional wire paths or battery space. No joint placement from this study is approved.

A revised asymmetric rib concept preserves the M4 fastening arrangement and uses a raised shorter shoulder on the wire side and full reach on the structural side. The isolated native coupon comparison completed 48 non-destructive operations and achieved local locating rank six, but the overall screen is not a manufacturing pass. A separate ideal heater access check found zero modeled interference on the separated side before assembly; 9.837368 mm³ intersects the assembled center, so assembled heater service is deliberately excluded. The modeled 6.11 mm-diameter heater requires up to 11.676 mm exposed axial length by the conservative approach bound; real tool dimensions and thermal behavior are unmeasured. Validate the actual tool and physical coupon before changing the complete case or publishing print advice. A local fit and access screen does not prove a completed keyboard joint.

## Native purchased-part reference source

[Reference library](../cad/reference/purchased/README.md) now contains the standalone photo-informed battery model, nominal screw source and separate measured-long and nominal-short insert visual models. These are source-only display geometry; the separately validated battery reference is not installed-fit proof. The screw candidates require individual native trial qualification. Pure metadata tests passed three checks, with no CAD import or geometry execution. Existing operative guards remain authoritative.

## Subsequent local hardware diagnostics

- **Hatch:** the 0.25 mm side bevel candidate passed its local native static screen and direct raw review. A later fixed-motion replay on that changed host completed 19 sampled poses without measured material interference against the screened mechanical and inert component guards, and the two separately audited engineering meshes were clean. Those samples are not a continuous swept-motion proof or real-cell/service/print qualification. Actual slicing, dry fit, retention, identity and release remain open.
- **Battery access:** independent local cap/side-rail necessary screens advanced the conservative clearance envelope, while global conservation and whole-operand warning issues remained unresolved. Local body applications are provisional, not a completed family-wide case integration. Earlier REDs remain retained. Do not infer an installed battery, power/reset or complete wire-route pass from a local clearance screen.
- **Cover anti-rattle:** an independent [local coupon source proposal](../cad/experiments/anti-rattle/README.md) compares individual 20/25/30% pad preload settings under a common 2 mm nominal cover with rigid seating bosses. The three examples use assumed dimensions, not measurements of an installed assembly. Four pure tests passed; no native run, STL, physical print, selected part identity or release. Pad selection and a quiet flush cover require physical review; no change to existing production case or cover.
- **Controller service:** a stationary socket capture concept without a removable sled is under review. Independent PCB and USB alignment, contact compatibility, insertion/extraction force, protected wire service and battery safety must be qualified before actual case integration. No installed or printable fixture claim.

## Next gates

1. Complete independent geometric-equivalence/STEP checks, retaining the old default B RED and frozen volume limits. Keep native fit and protected geometry unchanged; record exact export/import versions, tolerances and raw results.
2. Complete the integrated split plate/hardware run on retained exact native source, including external grip motion, service and real installed socket/cover geometry while protecting each verified body. Mirror no electronics blindly; retain the separately screened handed parts. Screen alternative joined joint placements against thumb wire routes, battery reserve, driver access, insert backing, shell wall and neighboring components; reject any collision rather than hiding it in a render.
3. Build and inspect a revision-identified physical joint coupon in the intended print orientation; record fit, seam closure/alignment, screw access, insert seating and repeated assembly behavior. Inspect unsupported surfaces and print quality. Do not infer a torque or life rating without measured results.
4. Complete Macro9 installed sled, reset, connector/route, hatch integration, actual peaked-port printability and assembly qualification. Validate final full cases, including actual components, underside electrical routes, fasteners, battery and cover. Document support-free slicing/physical print evidence and dimensional observations before a manufacturing or print-ready release.

The migrated source and its narrower CI scope are documented in [repository README](../README.md), [joined generator migration](../MIGRATION-JOINED.md) and [compact generator migration](../MIGRATION-COMPACT.md). Only source-level notes are added here. Raw geometry, private reference data, personal firmware and generated proof files are not transferred.

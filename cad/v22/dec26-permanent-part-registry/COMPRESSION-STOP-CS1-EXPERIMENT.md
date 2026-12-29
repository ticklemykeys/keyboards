# CS1 — compression-stop coupon traceability (engineering experiment only)

No TMK part number, no product revision, no allocation, no catalog delta/release. These are comparative test specimens, not a printable product release. The coupon geometry belongs to the PortaFamily engineering work; this document and record template do not change it or duplicate CAD.

## Integral experimental code

Actual authored specimen is 18 × 18 mm, corners R1.5, 0.2 mm outer chamfer; 2 mm plate skin, 17 mm body, functional station land inside r5.3. The available exterior strip is approximately 3.7 mm wide. Label land is x0, y−7.15 on plate underside (bed-facing in the translated print orientation) and body top (upward-facing). Keep the existing nonfunctional exterior location only; do not add a giant tag or remove material from the mating land, screw seat, crown, insert bore or relief.

Proposed versioned marks are intentionally short. P = plate, B = body, 1 = experiment version CS1, C = control with no compression stop, final two digits = nominal modeled stop gap in hundredths of a millimetre. They do not encode a canonical part ID or measured joint clearance.

| Pair | Nominal modeled stop gap | Plate mark | Body mark |
|---|---:|---|---|
| Control | None: no stop | P1C | B1C |
| 0.10 | 0.10 mm | P110 | B110 |
| 0.20 | 0.20 mm | P120 | B120 |
| 0.30 | 0.30 mm | P130 | B130 |

If an already-generated specimen instead has existing P00/B00, P10/B10, P20/B20 or P30/B30, preserve and record the literal observed mark; the export manifest and filename identify that exact artifact as experiment CS1. Do not retrospectively relabel the artifact or imply that P00 means a real zero-gap compression stop. Do not mix versions or pairs.

Keep the original 2.6 mm DejaVu Sans bold recessed mark depth approximately 0.4 mm, no extra protrusions, subject to actual glyph-tool footprint/guard check. Four glyphs may fit the length; the actual native mark footprint must demonstrate that, not assumed text width. Text is intentionally smaller than the proven generic manufacturing mark policy (4 mm minimum actual label height, 0.8 mm stroke/counter target and 1 mm edge land); this is an engineering test exception, not qualification of future catalog marks. Check sliced text on both print orientations. The recessed plate underside is especially susceptible to first-layer fill/elephant-foot, while body top should be easier to read. Photograph the physical codes and record observed readability. If unclear, preserve source/artifact hash mapping and mark readability HOLD; do not call it a durable product label.

## Record one specimen pair per result

Use `compression-stop-test-record.template.json`. Copy it once per matched plate/body pair and keep it with the photos and exact output manifest. Set source commit/path/SHA and each actual STL SHA-256 from the producer, not an assumed file name. Set `nominal_stop_gap_mm` to null for control, else .10/.20/.30; it is the modeled stop gap, **not** the measured assembled seam or a torque rating. `plate_mark` and `body_mark` must be the actual visible inscription. A null measurement means not measured, never zero.

1. Record printer/material/nozzle/layer/walls, slicer and print orientation; inspect glyph readability, underside first-layer fill, roof/bridge sag and screw seat/insert tool access.
2. Verify actual insert/tool fit with plate removed; measure screw actual under-head length (nominal M4×8) and insert seating depth if available. Ensure screw has clearance and does not bottom out; record observed obstruction rather than applying additional force.
3. Assemble matched parts without forcing. Record caliper zero and units, free/initial seam at four edges, and after full seating. If seam doesn't close or screw bottoms early, record HOLD and stop.
4. Record each incremental observed tightening step, actual torque in N·m only when measured with a suitable tool (otherwise null and description), four-edge seam in mm, whether stop contact is observed/unknown, plate lift or localized nub damage. Stop at cracking, abnormal torque, bottoming out, visible plate deformation or surprising resistance. No prescribed torque target or load rating; experimental result only.
5. Photograph actual marks, seated seam and any failure or deformation; record `result` as PASS (comparative observation completed, no issue), HOLD (unknown/abnormal/missing measurement), or FAIL (damage or measured nonclosure). This does not certify production strength, printability or fit. Compare all four variants using the same printer setup, hardware and observation protocol, not a single uncontrolled best result.

The record preserves a complete physical lineage for later comparison while canonical TMK numbers remain untouched. If a geometric change is intentionally made to any CS1 variant, give that experiment a distinct version/code and source hashes rather than overwrite old measurements.

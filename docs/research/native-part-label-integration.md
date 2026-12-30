# Native identity marking: integration guide

**Engineering only.** Existing permanent IDs are not updated by this guide. No
part allocation, geometry change, release, physical legibility or new mark
qualification is asserted. Start with the source-native helper, not a second
font pipeline or a giant tag.

## Reuse the existing code

The immutable historical source includes [part_label.py](https://github.com/WaylonWalker/zmk-config-42block/blob/bf9752d5bef156a7949d22b23ef2f683c586fcc8/cad/v22/dec26-native-part-labels/part_label.py)
(blob `fe55e9e6ed560824bd4e158fc980ef69b76cebcb`),
[usage and proof](https://github.com/WaylonWalker/zmk-config-42block/blob/bf9752d5bef156a7949d22b23ef2f683c586fcc8/cad/v22/dec26-native-part-labels/README.md),
[example spec](https://github.com/WaylonWalker/zmk-config-42block/blob/bf9752d5bef156a7949d22b23ef2f683c586fcc8/cad/v22/dec26-native-part-labels/generic-label-spec.json),
[tests](https://github.com/WaylonWalker/zmk-config-42block/blob/bf9752d5bef156a7949d22b23ef2f683c586fcc8/cad/v22/dec26-native-part-labels/test_part_label.py),
and the [proposed DFM standard](https://github.com/WaylonWalker/zmk-config-42block/blob/bf9752d5bef156a7949d22b23ef2f683c586fcc8/cad/v22/dec26-dfm-part-marking-standard/DFM-PART-MARKING.md).
Use the exact pinned source, CadQuery 2.7, native glyph outlines and explicit
static TTF hash; no automatic font fallback. The reusable sequence is
`LabelSpec` → `apply_label(original, spec, original_planar_face, safe_region,
guards, font_path)` → `export_verified(...)`. The six guard names are
`marker, seat, mate, fastener, wire, route`; each needs actual native volume
coverage or a justified not-applicable reason. Never waive an existing feature.

The default 0.4 mm nozzle code gates actual glyph line height ≥4 mm, 0.8 mm
projected stroke/counter screen, tracking ≥0.8 mm, and ≥1 mm edge land. These
are geometric screening targets, not nozzle/slicer guarantees. The validated
generic engineering fixture used DejaVu Sans Bold (TTF SHA256
`a4c5bc453ca281d90ea079e596da7ae0dfeb5777497c29ec254e76d97ff6f890`),
6.4 mm nominal font size, 4.84 mm actual line height, 0.45 mm engraving.
The .8 mm screen rejected the smaller 6.0 mm nominal setting on digit 9.
The generic engraved fixture passed exact native directed differences, STEP
reload and raw mesh; native embossed full coupon was not yet qualified there.
Choose larger actual text on ample land, not a smaller nominal font to force fit.
Do not invent part IDs for tests: generic fixture identity is reserved, actual
noncanonical geometry studies remain visibly unnumbered.

## What historical marks prove (and don't)

Canonical [historical-labels.json](../../cad/v22/dec26-permanent-part-registry/historical-labels.json)
records exact proof/source pins for five existing coupon revisions, physical
status pending, release false. The frozen catalog has two selected rows with
`native_verified_engineering`, not current certified native downloads.

| Existing identity | Actual historical glyphs | Scope |
|---|---|---|
| TMK-9005 R01 | TMK-9005 / R01 NOM .25 C | Outboard tag; old revision preserved |
| TMK-9005 R02 | 9005 / R02 / N25 | Tagless center; nominal receiver clearance .25 mm |
| TMK-9006 R03 | TMK-9006 / R03 NOM .25 S | Superseded outboard tag candidate |
| TMK-9006 R04 | 9006 / R04 | Tagless shared side, only exact nominal pair context |
| TMK-9006 R05 | 9006 / R05 | Edge trial, not catalog-selected |

R02/R04 use native monoline stroke primitives with 4.4 mm cap height, 0.86 mm
stroke, 0.9 mm gap, 0.5 mm engraving. Their exact
[historical compact policy](https://github.com/WaylonWalker/zmk-config-42block/blob/bf9752d5bef156a7949d22b23ef2f683c586fcc8/cad/v22/dec26-compact-label-policy/README.md)
documents independent native section and raw proof, and explicitly rejects
promotion under the existing general label gate. The abbreviated format is
**not** a general authorization to omit TMK, signed delta, actual dimension or
units, nor to claim physical readability. R05 is not permission to replace
selected R04. The existing helper's full/stacked format remains preferred.

## Placement by actual print orientation

Use the original source model and its approved native print transform. The
helper checks a proper rigid transform and transformed outward normal
`z >= 0.70`; it **rejects vertical/down-facing labels**. Do not bypass that
test, mirror text or change print pose just to fit a mark.

- **Cases, lids, doors:** nominate a flat up-facing, noncontact region with
  adequate material and free operational clearance. Reject interference
  with battery pouch, PCB, wiring, fasteners, datum/pad and removal paths.
- **Thin split plates:** first complete the final body/mount/route geometry;
  the representative plate blank is not an assembly clearance witness.
  For nominal 2 mm plate stock, a .4 mm recessed mark consumes material and
  leaves nominal 1.6 mm only at an undeformed full-thickness land. This is a
  proposed trial, **not** sufficient if local loaded ligament requires more
  or the actual depth/thickness differs. Do not cut a compression stop,
  fastener rail, contact pad or other protected region. Up-facing emboss
  is an alternative only where the raised volume is wholly inside actual
  free clearance. Bed-facing exterior must not acquire protrusions;
  unsupported first-layer recess is not covered by the current helper.
  If no good up-facing land exists, mark placement remains blocked until
  a separate underside method/pose is independently qualified; no label
  shrink or unsupported tag shortcut.
- **Tiny parts/coupons:** use stacked full ID/rev before reducing actual
  character size. Fit-specific data must be explicit: dimension, signed
  delta, absolute value, units and matching reference. Shared geometry
  must not be marked as a dimension controlled by its mate. Use a removable
  packaging note only as supplemental identification, never as an integral mark.

Before applying the helper, draw a true safe-volume witness (including cutter
overshoot), actual complete tolerant functional guards and choose explicit
orthonormal baseline/outward normal. Check actual label bounds/edge land and
residual local wall. Do not nominate a mark position merely from a picture.

## Acceptance and traceability

1. For already registered but unmarked geometry, keep R01 and older source
   files unchanged. Proposed native labeling changes material; use the
   separately approved revision policy/identity and reviewed immutable source
   before generating the actual permanent label. For new unallocated split
   plate skins keep the label plan as an unnumbered engineering candidate:
   neither a guessed TMK number nor a borrowed case/plate ID.
2. Record approved identity, exact source/parameter/font hashes, native CAD
   placement, original and marked material directed difference, protected
   guard clearance, residual wall and actual print orientation. Run strict
   untouched raw STL and STEP reload on each individual body. Render directly
   from that exact marked build in inspection and print poses.
3. Inspect slicer layers at the actual A1 profile (0.4 nozzle, 0.2 mm layer
   baseline). Verify all strokes, counters and depth; bridge/first-layer
   surface, overhang and support changes; no mirrored inspection view.
4. Print the exact approved traceable revision/profile/filament. Two independent
   readers should recognize all identity/revision/fit text at ordinary
   inspection distance after normal support removal. Check fit, seam and
   stiffness unchanged. Record failures rather than waiving them.

Native geometry passing its checks is not a physical print rating. Source
history and present disabled allocation/release authority stay intact.

# Sliced extrusion-path QA (shadow diagnostics only)

This is a separate, read-only companion to layer_support_qa.py. It does NOT replace
raw topology, native CAD, assembly fit, manufacturing, or physical print gates.
It never changes G-code, repairs meshes, connects to a printer, or grants release
authority. A passing geometry screen alone cannot detect the actual slicer's missing
or unsupported extrusion paths.

## Run

    python3 -B cad/v22/dec26-dfm-qa/sliced_path_qa.py sample.gcode.3mf \
      --printer-xy-mm --orca-2.5.5-metadata \
      --effective-settings effective-settings.json --result-json result.json

The operator must assert that the G-code is in a conventional printer XY-mm frame;
there is no guessed CAD-to-printer transform. The parser accepts linear G0/G1
extrusion only, explicit XYZ G90/G91 and E M82/M83 modes, G92 E resets and known
extrusion positions. This prototype uses the independent XYZ and E-mode convention
observed in the pinned Orca workflow. It is not a general firmware interpreter.
Extruding arcs, nonplanar deposition, tool changes, firmware retraction, and
coordinate-system resets return UNKNOWN. Nonextruding arcs (including helical
Z-hop arcs) are recorded as unmeasured travel; travel totals then show PARTIAL_UNKNOWN.

By default, width/role metadata is conservatively invalidated on a new role/layer.
Only opt into the explicit pinned Orca mode for a matching exact 2.5.5 generator
header. The 2.5.5 source emits FEATURE, LINE_WIDTH and effective LAYER_HEIGHT
when they change; reuse of an explicitly emitted state is therefore intentional
in this mode, not an inferred width. See
https://github.com/OrcaSlicer/OrcaSlicer/blob/v2.5.5/src/libslic3r/GCode.cpp
(lines near m_last_width and m_last_processor_extrusion_role).
G-code comments remain untrusted metadata, not physical measurements.
A tiny commanded E rounding residual <=0.0001 mm of filament in the pinned mode
is represented by clipping that linear move at its synchronized E fraction and
counted explicitly. Larger mixed unretraction/XY deposition is unknown.

## Receipt sections

- first_prior: width-metadata swept capsule overlap; first-deposited-layer connected
  components, later layers without prior footprint overlap, and exact closed-chain
  candidates. Missing/non-adjacent layer information is UNKNOWN; broad first/previous
  layer comparisons have explicit resource limits.
- ordered_rings: near-closed same-role wall/perimeter chains in actual order, using
  fixed-grid conservative AABB indexing and exact segment-distance candidates.
  Checks prior-layer and earlier same-layer paths ONLY; it does not rely on future
  bridges or perimeters. Reports how many segments and what centerline length have
  no footprint-overlap witness. A positive overlap is NOT adequate-support proof.
- labeled Bridge path: both endpoint contacts with a midpoint noncontact are a
  candidate two-ended anchor pattern, not an experimentally verified bridge.
- travel: linear travel distances, retraction state/transition, distance away from
  last deposition Z. Sampled XY centerline outside earlier deposited footprints on
  the last deposition plane is merely a descriptive exposed-travel risk proxy,
  NOT a prediction of hair/string count, air exposure, sag or machine execution.
  Missing widths or budget exhaustion yield UNKNOWN. Arc travel is not silently
  included as straight-line distance.
- gap: commanded vertical separation and same-layer nominal bead-capsule spacing
  require independently supplied printer-frame support, roof and optional side
  selectors and explicit width/height. No assumption about CAD nominal gap.
- slicer_evidence: independently inspect the 3MF Metadata/slice_info.config
  warning list for the selected plate, statistics schema/units, and embedded
  project settings. A separately supplied CLI result.json (including strict mode)
  and external effective settings are additional evidence, never auto-associated.
  HOLD if either warning channel reports a warning/error; unknown schema or missing
  information never becomes proof. Settings values differing between embedded and
  external file are reported by key name without opaque normalization. Even all
  reported sources without warning are not manufacturing qualification.

A support/roof/side region file is optional JSON in the **actual sliced printer
frame**, e.g. independently checked by reviewing the 3MF model transforms and
toolpath positions:

    {
      "support": {"xy": [124,127,132,129], "z": [0.2,3.0]},
      "roof": {"xy": [123,120,133,136], "z": [3.4,3.4], "roles": ["Bridge"]},
      "side": {"xy": [124,132,132,135], "z": [0.2,3.0]}
    }

Coordinates are a fictional illustration, NOT TMK geometry or a calibrated
gap. Explicit selectors must contain complete matching path centerlines or the
calculation returns UNKNOWN; selectors cannot overlap the same deposited path.
Report only in the asserted matched print frame, and do not infer printed part
identity from generic Inner wall/Outer wall roles. A modeled sacrificial support
may share those roles with the final part.

For focused diagnostics supply a scope rectangle and Z interval in the same JSON:
"scope": {"xy":[xmin,ymin,xmax,ymax],"z":[minZ,maxZ],"roles":["Outer wall"]}.
Role filters are optional; they must be exact labels when used. A region can
exclude necessary anchors, so scope-limited negative findings must be interpreted
together with the declared scope. Without scope, first-layer components describe
the entire noncustom path set, not a particular object. For independent required
solid overlay, import parse() and PathMove; these expose line, a/b print-frame
XY endpoints, z, height, width, role and deposited commanded E. The caller must
independently bind pose, profile, G-code hash, region and complete supported paths;
do not treat slicer width as physically bounded extrusion.

## Reproducible offline slicer trial

Use the actual owner-exported Orca printer, process and filament JSONs, preserving
their version and effective settings. The source has no verified owner profile.
For a public synthetic experiment only, an official OrcaSlicer 2.5.5 AppImage
can be pinned from https://github.com/OrcaSlicer/OrcaSlicer/releases/tag/v2.5.5
(x86_64 Ubuntu 24.04 asset SHA256:
9b54233d2d9bea7f670a5a80db4b4c27c8368e9f07950832caf476ea811586d6).
Verify the release digest, isolate HOME/datadir, then extract/run AppRun.
Stock A1 profiles from the same tagged source have inheritance/includes and may
need properly resolved effective JSON. Do not infer that stock equals the owner.
Keep diagnostics independent of all production profiles and printer connectivity.

    orca-slicer --load-settings "machine.json;process.json" \
      --load-filaments filament.json \
      --arrange 1 --allow-rotations=0 --align-to-y-axis=0 --orient 0 \
      --outputdir out --strict --export-statistics \
      --export-settings out/effective-settings.json --slice 0 \
      --export-3mf fixture.gcode.3mf fixture.stl

Use a filename (not a duplicated absolute path) for --export-3mf with --outputdir.
Record exit, stdout/stderr, result.json, actual saved model transform, embedded
slice-info warnings and effective/project settings; do not treat strict exit zero
as sufficient (separate embedded warnings exist). An explicit no-arc diagnostic
profile can make the analyzer applicable to curved outlines whose STL is sliced
as linear segments; keep stock arc-enabled runs as UNKNOWN, never silently switch
the user's actual profile. Record any no-arc diagnostic override. Do not connect
or send any trial to a printer.
Official CLI docs: https://github.com/OrcaSlicer/OrcaSlicer/wiki/cli_mode

## Tests and shadow CI

    python3 -B -m unittest discover -s cad/v22/dec26-dfm-qa -p test_sliced_path_qa.py
    python3 -B cad/v22/dec26-dfm-qa/sliced_path_qa.py \
      cad/v22/dec26-dfm-qa/fixtures/public-path-smoke.gcode --printer-xy-mm

The committed fixture is independently hand-authored synthetic command text, not
real sliced output or a part file; CI emits only its advisory receipt. The actual
headless trial is separate, with pinned inputs and report kept locally. No private
models, settings, or detailed print logs are included in this source-only prototype.


First/previous layer connectivity uses a conservative nominal bead AABB grid
with exact capsule overlap after candidate retrieval. It counts candidate visits
and exact comparisons instead of rejecting on a hypothetical all-pairs cost.
The explicit finite budgets still return UNKNOWN, never a physical pass.

The grid clips a segment to each radius-expanded horizontal row before
inflating its X span, so long diagonal infill does not populate its entire
rectangle. On explicitly verified Orca 2.5.5 only, wall-ring review compares
each wall bead height against adjacent Z with 0.000002 mm formatting tolerance.
A genuinely different wall height stays UNKNOWN; thicker internal bridges are
not silently normalized. Whole-layer topology and roof-gap proof remain strict.

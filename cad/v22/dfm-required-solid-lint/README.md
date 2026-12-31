# Required-solid planned coverage (advisory prototype)

This is a **read-only, local** diagnostic for detecting omitted *planned*
material in explicitly declared functional-solid cross-sections. It does not
parse G-code, infer part orientation, recognize design intent, repair models,
select profiles, or claim to predict real deposited material. It has **no
print-release authority**. It is separate from the existing raw STL/native DFM
checks and from the OrcaSlicer path parser.

## Run

In the reviewed project environment (Python 3.12 tested):
    
    python -m pip install -r requirements.txt
    python -B -m unittest -v
    python -B required_solid_lint.py example_omitted_path.json
    python -B required_solid_lint.py example_omitted_path.json --output report.json --svg report.svg

Output files must be new, distinct from the input and each other (no silent
overwrite, including on a failure). Exit 0 means a diagnostic report was
computed, **not that a model passed**; read its status and every transect.
Exit 2 and/or absence of a valid report means UNKNOWN. No STL, native CAD or
G-code file is modified. The optional local SVG represents the declared
required solid in grey, uncertain region in amber, robust uncovered area in
red. It can contain proprietary geometry if used with proprietary inputs:
do not publish or upload by default.

## Input contract `tmk-required-solid-sections/1`

See `input.schema.json` and the synthetic example. The two independent
providers must establish the same print-bed coordinate system in mm, exact
layer identity, and profile/pose before calling this module. This prototype
checks *declared* SHA256 metadata equality, not its origin or trust. Bind these
hashes to independently materialized, immutable source and sliced artifacts in
the caller; an arbitrary matching string does not certify registration.

- `section`: an explicit planar section of the immutable CAD body in the print
  pose at the independently matched slicer section height, including original
  holes. Declare `solid` as polygons with outer ring and zero or more holes.
  `required_rois` is the **intended-solid-only region** to inspect, not the
  entire CAD body with its nominal interior. Supply native section/profile
  provenance separately. The checked target is the intersection of the solid
  section and required ROIs. A designed hole or sparse-infill void must not be
  included as material required to fill.
- `planned`: only the complete explicitly identified permanent-part material
  extrusions for that layer. Supply exact linear centerlines and independently
  documented planned bead width bounds (min <= nominal <= max). Identical
  bounds are valid for a known **nominal planned width**, not measured physical
  extrusion. Split variable-width paths into segments with justified width
  bounds. If the source doesn't expose a width, coordinate or extrusion
  classification, return UNKNOWN upstream. Do not infer width from nozzle size,
  fill an unknown role, guess arc approximations, or quietly drop unknown
  extrusion lines. `coverage_scope:"part-only"` and
  `complete_linear_paths:true` must be determined by the caller, not fabricated.
  A modelled breakaway support may have the same slicer wall labels as the part;
  independent component/region selection is necessary. The role list deliberately
  refuses unknown, custom, support/skirt/brim/purge/travel/retract categories.
- `geometry_tolerance_mm`: declared geometric/registration/width positioning
  allowance, finite 0..2 mm. It is an engineering review input rather than a
  printer capability assertion. Match section and deposition Z to 1e-6 mm
  after establishing that the CAD section location and slicer deposition layer
  actually correspond; do not use deposition Z as a guessed slicing plane.
- Optional `transects`: deliberate transverse segments crossing one continuous
  functional ligament, with a minimum required number of distinct planned
  centerline crossings. This is a **count diagnostic**, not an inference of
  deposited tracks, fusion, continuous structural path across the full part,
  or strength. Collinear, endpoint-touching, nearly tangent, uncertain-edge,
  close indistinct and multiple-region crossings return UNKNOWN for that
  transect. Count split, coincident crossing points once.

### Geometry and limitations

Using pinned Shapely 2.1.2 for local planar overlays, we intersect the section
solid with the required ROI. Every admitted linear segment is buffered as a
capsule and unioned with other selected segments. Nominal, contracted and
expanded footprints use the declared width interval and positioning allowance.
With q=16 segments per quadrant, a circle polygon is inscribed; an outward
radius factor of sec(pi/(4q)) circumscribes the ideal circle. The target's
boundary is also eroded by the inflated geometric allowance. A small numerical
margin guards ordinary floating rounding. These are only engineering
conservative approximations in floating-point GEOS, **not** certified exact
arithmetic or actual nozzle/material physics.

- `robust_uncovered_mm2`: tolerance-eroded required material minus expanded
  footprints. Connected components carry area, XY bounds, an approximate
  inscribed-circle diameter and center (search tolerance 0.001 mm).
- `nominal_uncovered_mm2`: nominal target minus nominal polygonal footprint.
- `possible_uncovered_mm2`: **within the nominal target**, minus contracted
  footprint. It includes uncertainty near boundaries, not a statistically
  measured upper bound on physical voids. A nonzero value with no robust
  omission remains uncertain, not a hard defect. Tiny numerical components
  below 1e-10 mm² remain in the reported total, but do not trigger standalone
  robust component warnings.
- A hard localized omission in the modelled footprints yields
  `ADVISORY_REVIEW`. Ambiguous details yield `ADVISORY_UNKNOWN_DETAIL`,
  unresolved footprint tolerance yields `ADVISORY_UNCERTAIN`; an empty
  detected-omission screen may yield `ADVISORY_NO_DETECTED_OMISSION`.
  `manufacturing_release` is always false. A status with review plus unknown
  transects retains each unknown detail in its row.
- No target, no tolerance-surviving core, invalid polygons, unsupported
  geometry/roles, incompatible hashes or Z, absent/incomplete path metadata,
  nonfinite input or structural ambiguity produce UNKNOWN, without repair.
  Strict JSON rejects duplicate object keys and nonfinite values.
- Inputs and geometry counts are bounded; the caller should additionally run
  this as a subprocess with time/RSS caps on complex production geometries.
  Topological output size is capped per component report. The optional SVG may
  contain detailed local closed paths.

This tests **planned coverage**, detecting missing paths or too-thin declared
functional ligaments only. It cannot see actual under-extrusion, moisture,
temperature, clogging, filament flow, sag, strand fusion, print adhesion,
material anisotropy or actual voids after printing. Keep actual Orca warnings,
existing native/raw/layer-support checks and physical coupon observations as
separate evidence.

### Suggested adapter and future qualification

The independent Orca parser owns complete path identification, actual linear
extrusion endpoints, exact commanded E and Z, role and width metadata, and
returns UNKNOWN for unsupported arcs/missing metadata. It must not silently
reinterpret unknown profiles or disable arc fitting in production. If using a
separately labelled no-arc diagnostic slice, compare settings and retain warnings.

The native section producer owns exact CAD-to-print-pose transform and the
functional-solid ROI (including design holes and excluding sparse-infill voids
and breakaway supports). It must know the actual corresponding slicing plane.
The orchestrator binds model/hash/pose/profile/slice identity and mandatory
roles; this module should not manufacture that trust. Adopt shadow reports on
known-good and known-bad same-profile controls before adding any release
criteria. No production source or gating is changed by this prototype.

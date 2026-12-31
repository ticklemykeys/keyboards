# Archive feature diagnostics (source only; no geometry delivered)

Reproducibility depends on independently supplied, authorized original engineering archive and exact source checkout. Never upload archived shapes, screenshots, actual section JSON, or printer output as part of this checkpoint. Verified native archive source commit: `495f77f626d4ac7e5c917e2de34312b7db6b0be7`. Runtime: CadQuery 2.7.0, Shapely 2.1.2. Each program validates source checkout and exact generator digest against proof, then native STEP bytes hash and validity, and refuses overwrite. Keep report private.

From the lint directory:
```bash
PYTHONPATH="$PWD" python feature_probes/archive_probe.py /authorized/engineering.zip /verified/source /private/bore.json
PYTHONPATH="$PWD" python feature_probes/archive_first_layer_probe.py /authorized/engineering.zip /verified/source /private/first-layer.json
PYTHONPATH="$PWD" python feature_probes/archive_contact_probe.py /authorized/engineering.zip /verified/source /private/contact.json
```

* Rear M4 bore/roof: source `hardware/m4_roof_flat.py:Roof` owns the radial geometry and world pose. Native sections (not mesh-only estimates) and independent native material membership verify the declared void. Proposal: only an explicitly approved wall ring should be a required-solid ROI, not the whole case or sparse infill. The .84 mm annulus is a hypothetical two-bead target. Extrusions are synthetic controls, and trace hash is NOT original slicer G-code. Approximate polygons are validated against native planar face areas; not an exact material certificate. The original actual Orca G-code is unavailable.
* First layer: actual complete planar center section, synthetic correctly offset and deliberately shifted footprints; scope is automatically selected local exterior edge ONLY, not an approved critical clearance. The source bore is engulfed by the real cavity near the bed, so isolated circular floor comparison is UNKNOWN. Planned excess cannot predict physical elephant-foot.
* Contact relief: source `family.locations` and `lower_v9/socket_junctions_v5.py:build_pad`, intentional .1 mm relief, actual native material sample before/within/above it. Neighboring voids can merge; no implied missing material. Actual slicer retention remains UNKNOWN.
* All diagnostics are proof-of-concept advisory only. No print/release verdict. No automatic repair. Do not infer actual deposition, dimensional accuracy, layer-to-layer adhesion or print strength from synthetic paths or section evidence.

# Jost Bold for future native part labels (optional preflight)

Jost Bold is the preferred visual direction for **new, independently approved**
marks. Do not rewrite existing revisions or switch the historical default.
The source-native helper already supports explicit fonts and vector
normalization; this preflight is only an easy, pinned entry point to that
same implementation. No new label syntax, font engine or registry authority.

## Obtain exact inputs

Use the immutable [native label helper and normalizer](https://github.com/WaylonWalker/zmk-config-42block/tree/bf9752d5bef156a7949d22b23ef2f683c586fcc8/cad/v22/dec26-native-part-labels).
The checker verifies the exact source bytes of both files, not merely their
filenames. Use the already selected static `Jost_700Bold.ttf`
(SHA256 `91be837d35c480fed6cf2eeab95f78f5d868dbce9bdfcbfcc065bd053be47f1b`),
the same source as the [native Jost keycap work](https://github.com/WaylonWalker/zmk-config-42block/tree/bf9752d5bef156a7949d22b23ef2f683c586fcc8/cad/v22/dec26-jost-native-legend).
The locally installed original is accompanied by SIL OFL 1.1 copyright
2020 The Jost Project Authors. Original or normalized font binaries are
deliberately not bundled or distributed here. Do not use a variable font,
download an approximate substitute, or silently fall back to DejaVu.
Raw Jost has overlapping outline contours rejected by the native helper;
the existing fontTools/Skia vector union is needed for actual glyphs.

Tested environment: CadQuery 2.7.0, fontTools 4.61.1, skia-pathops 0.9.2,
numpy 2.3.5, scipy 1.17.0, Pillow 13.0.0. Use an isolated CAD environment.
The preflight verifies original/derived hashes and Unicode mapping; its
result records actual dependency versions.

## Run the diagnostic before using the profile

From this repository root, point to a separate exact historical checkout
and a private output directory that does not yet exist:

```sh
python -B tools/cad/jost_label_preflight.py \
  --helper-dir /path/to/pinned/cad/v22/dec26-native-part-labels \
  --font /path/to/Jost_700Bold.ttf \
  --out /path/to/private/new-jost-diagnostic
```

This generates a local derivative `labels.ttf`, its `labels.json`
normalization manifest, and `preflight.json` only. No part or STL is
generated. Expected fixture results in the tested environment:

| Noncanonical test text | Nominal font | Actual line height | Actual T cap reference | Minimum rectangular land incl. 1 mm each side | Screen |
| --- | ---: | ---: | ---: | ---: | --- |
| TEST 69 | 6.55913 mm | 4.84063 mm | 4.59139 mm | 28.609 × 6.841 mm | pass |
| J04 | 8.2 mm | 7.80642 mm | 5.74000 mm | 17.081 × 9.806 mm | pass |

The diagnostic is reproducible; J04 at 6.8 mm must fail the .8 mm
counter/stroke screen, and a down-facing print normal must fail. The exact
diagnostic font derivative is `3cf817d86f1845f8389c2fc0d21696bb93261d73ae719ae91fdacf7a46e0578f`
in the environment above, matching the controlled LC01 comparison. A
wrong font, unsupported pose, missing glyph or undersized mark is not
a pass. This is a per-glyph geometric screen, not physical legibility
or evidence that bed-facing recesses print.

## Use actual caller-authored label specs

For an independently approved identity, revision and actual native face,
set `font_family: "Jost"` explicitly in the existing LabelSpec JSON.
For this .4 mm nozzle profile use `nozzle_mm: 0.4`, `stroke_mm: 0.8`,
`tracking_mm: 0.8`, `edge_land_mm: 1.0` or greater. 6.8 mm nominal
is a possible starting size for some labels, not a guarantee; some glyphs
require larger actual sizes. Actual cap and line height must both reach
4 mm. Increase size or choose another actual safe land when the
screen fails; do not reduce the target.

Run the same command with `--spec /path/to/caller-approved-label.json`
(or multiple exact specs). The existing helper validates identity syntax,
fit metadata, lines, orientations, spacing, and native glyphs. This tool
does **not** authorize the identity, verify its registry allocation, or
choose the face. It never creates IDs.

Only after the independent shape/assembly fit and a passing preflight
should the CAD caller use the original `apply_label` and
`export_verified`:

```python
new_part, audit = apply_label(
    source_part, spec, selected_original_face, explicit_safe_region,
    guards, private_directory / "labels.ttf",
    font_original_path=original_jost_bold,
    font_normalization_manifest=private_directory / "labels.json",
)
export_verified(new_part, source_part, audit, private_new_output_dir, validator_dir)
```

Use the entire true safe-region witness, required marker/seat/mate/fastener/
wire/route guards, remaining local wall, approved print transform and actual
physical/slicer checks. Keep new evidence linked to the exact model, source,
revision and fit. The unchanged helper rejects transformed outward print
normal below z=0.70, mirrored transforms, and sideways/down-facing labels.
Do not repurpose the separate experimental LC01 underside coupon as a
production bypass. No blanket Jost qualification or release.

Neither the historical DejaVu helper default nor any existing catalog,
revision, geometry, mark or allocation is changed by this proposal.

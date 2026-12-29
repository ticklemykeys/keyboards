# Catalog preview consumer contract (source-only)

The standalone `render_catalog_preview.py` consumes only verified replay results, and writes HTML or JSON to stdout. No registry write, number selection, authority activation, native asset certification, or site deployment.

Generate the actual disabled catalog from an exact reviewed checkout and pinned historical object store:

```sh
python -B cad/v22/dec26-permanent-part-registry/render_catalog_preview.py \
  --upstream-repo /path/to/pinned/upstream \
  --current-repo . --expected-git-head "$(git rev-parse HEAD)" \
  --isolated-review-branch --format json > catalog-preview.json
```

Use `--format html` for a standalone searchable table. `--isolated-review-branch` is mandatory for a draft checkout, never a production authority assertion. **Never consume `fixture_only` as public data.** The mixed-policy test constructs a temporary 156th row and three events in memory only. The actual disabled catalog has exactly 155 rows, four fit families, 170 frozen events; the current delta is empty.

## JSON v1

- `schema`: literal `tmk.catalog.read-only-preview.v1`.
- `scope`: `isolated_review` (this draft), `disabled_authority` (exact current main gate), or `fixture_only` (test-only; refuse publication).
- `allocation_enabled`, `release`: always false in this preview. A different value is a validation failure, not a feature.
- `parts`: one entry per verified part identity, sorted by part number. Keep selected revision and high-water separate.
  - `part_number`: permanent `TMK-NNNN`; `selected_revision`: current catalog selection, `latest_reserved_revision`: replayed high-water, `next_revision`: advisory next value or null; not an allocation.
  - `name`, `category`, `variant`, `active`: catalog metadata; inactive rows are preserved rather than reused.
  - `label_text`, `label_status`: catalog record, **not proof of printable mark**.
  - `source_url`: exact immutable public source URL resolved with per-record repository provenance; historical source remains in upstream, independently approved current records point to current repository. Do not rewrite historical links to current root.
  - `fits`: zero or more signed-fit memberships. Each has `family`, `profile`, `display`, `label`, `dimension`, `absolute_mm`, `signed_delta_mm`, `nominal_mm`, `calibration_coupon_ids`. Display exact nominal and +/- delta with dimensions, then absolute clearance. No fit membership is nonfit, not COMMON. Shared COMMON parts legitimately have multiple memberships; don't duplicate geometry.
  - `release`: false. `native_assets`: literal `not_certified_by_catalog_preview`; no download, render, or manufacturing claim. Native proof/render assets must be admitted independently before adding them to the site.
- `fit_groups`: family, interface, selection instruction, and profiles with the same fields as fits. Show coupon IDs and signed fit values; do not guess tolerances.
- `reserved_part_numbers`: permanent reserved numbers from replay (not available for reuse).

## Website integration

Consume the generated JSON as data, not a second editable catalog. Preserve revision/geometry authority in keyboards. A site can provide search, category/variant/active filters, part detail and coupon selection, using source URLs as read-only links. Show a clear preview/unreleased state and omit nonexistent printable downloads/images. No raw original STL, private media, unpublished evidence or guessed part numbers are supplied. Public publication remains a separate reviewed decision.

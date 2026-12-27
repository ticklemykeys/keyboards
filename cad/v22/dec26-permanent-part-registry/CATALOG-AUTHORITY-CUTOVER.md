# Proposed catalog authority cutover (no allocation)

**Decision:** make `ticklemykeys/keyboards` main the only future registry/catalog writer. Keep the original repository as historical verification input, never a second mutable catalog. Do not delete old source or rewrite any historical print identity. This branch is a read-only proposal, not a freeze, a new authoritative record or a live allocation.

## What stays

- Exact original repository stop candidate: WaylonWalker/zmk-config-42block `7d41bfa1a30cb1c0920a73f3ab609a0f640efb90`. Before cutover, verify actual remote authority has not advanced; freeze the existing legacy branch by approved policy and communicate it to all agents. If it advanced, audit the delta before proceeding, never overwrite or fork the authority.
- Immutable source genesis `bf9752d5bef156a7949d22b23ef2f683c586fcc8`, 168 entries, head `e68b3c83d00d8bbc07dcdaa93b8f3ebfa07ff2d2052039d087a92107948c396d`, canonical ledger SHA-256 `fffec371f72e3975937f3977bf5a70289b2197cb17d8f02992c55ae99372e255`.
- Exact two already committed 9010 reservations, live historical count 170, head `6d48a865868da8cef0446af559f8513db5a980b059dab13ee0f21a8d0d939794`, full SHA-256 `c025e86fef132194ddd949ec12800f69a6ad34626e2262a90ee9e17251c971db`. Preserve the original R02/R03 failed attempts and all reserved/high-water identities. The two-event asymmetric dryrun is not live and must not be imported as an allocation.
- Historical base and successor catalog blobs `f93529939ee46368d425ffab2db993c6e3f121bc` / `e9533e32009dc13b1de5143e227b1dce7ad64554` (155 canonical rows, including inactive). Preserve every old ID, geometry key, fit identity and history. Reconstruct from immutable old public Git objects via the already staged registry workflow; do not copy generated catalog files or raw assets into new main.
- New source migration anchor `d30066475b90034cddf382000b87ff5a10328a88`. The two-repository prospective resolver in proposal/asymmetric-rib-registry-dual-policy `7b4906e5610bba1736aa6b56d134a5a67d12586a` validates existing IDs against old catalog; it cannot mint new IDs. Retain that logic for historical/existing identity verification, not as a competing future writer.

## Minimal new source records

The provided `catalog_cutover_plan.py` validates an unnumbered authored intent document. It does **not** choose IDs, assign a revision, append or write a ledger, select a release, or alter any existing source. Format:

```json
{"schema":"tmk.catalog.proposed-delta.v1","legacy_head":"6d48a865868da8cef0446af559f8513db5a980b059dab13ee0f21a8d0d939794","proposals":[]}
```

A future proposal row holds a stable `geometry_key`, variant, category, name, full typed `fit` (exact registry FIT_FIELDS), exact immutable current feature source pin (commit/path/object SHA/bytes SHA-256), and explicit mark policy. It has **no** part number or revision while unapproved. The old frozen head is a provenance anchor only; after actual cutover the live CAS uses the latest reviewed registry head, not this historical value. The preview rejects duplicate/old geometry keys, malformed source and fit, numeric identity selection, and stale legacy anchors. It is not a distributed lock or fully reviewed allocator.

Future implementation: commit compact authored catalog deltas by stable identity with exact source/parameter pins and full typed signed fit membership; use the existing pinned catalog/fit validator for the reconstructed merged catalog including new groups, not only the individual fit-code check here. The single reviewed authority commit must atomically bind each allocated ID/revision to its exact reviewed delta and canonical appended event, with a new explicit versioned current-catalog attestation. Never accept two independently editable part-number tables. Keep metadata source small; generate catalog JSON/HTML and images/download manifest from the replayed catalog and admitted build records in CI/artifact storage. Existing immutable historical records stay discoverable, even when current parts supersede them. Historical artifact URLs and filenames remain historical.

## Approve and label first

1. Approve freezing old registry authority and the new single-writer path; separately ensure branch protection/serialization and no outstanding agent writes. Run exact read-only 170-event replay and verify old ref/head plus the staged dual proposal, then independently review the compact delta schema and one new-current-catalog event validator. No new ID chosen beforehand.
2. Commit the exact native coupon producer and unnumbered source delta prerequisite. Atomically allocate under one approved writer from live current Git ref **and** ledger head compare-and-swap; append-only predecessor/hash validation; no reuse of failed, inactive, reserved or historical gaps. If either expected ref/head is stale, stop and re-read/re-review, do not automatically retry under another ID. New designs start R01; revisions advance from highest allocated, not selected release; no self-referential source commit.
3. The existing generic support fixture 9011–9016 R01 (three gap variants, roof and separate rail) already consumes those identities. The new actual Macro9 local roof is not that geometry merely because the rail gap is also .20. One roof identity should serve baseline-alone and same roof co-printed with optional rail, provided the actual roof geometry is unchanged. That rail receives its own identity, with explicit gap dimension/fit membership if varied; distinct geometries need new identities. Do not choose numbers here. Hatch door, cover and any separately printed latch likewise each get a stable identity; integral feature geometry is not an additional printed part.
4. Use the canonical filename computed by the registry `mark_and_filename()` from full identity/fit, with `-COMMON` retained on canonical files where typed shared memberships require it. Full native engraving is default. A reviewed compact COMMON two-line physical mark can show numeric part ID / revision while intentionally omitting literal COMMON and numeric fit; the canonical record/filename still say COMMON. A nonfit part has explicit null fit fields, not fake COMMON or invented gap; revision/ID still appears physically. Keep each separate printable body marked (including both on a combined build plate). The existing historical compact mark facts are not blanket approval for new marks.
5. After identity allocation, prove actual native integral marks on nonfunctional accessible land in print orientation; validate glyph source/stroke/spacing/depth/nozzle and guard functional geometry. Independent native validity, raw/STEP, same-build render and real slicer/physical readability tests remain distinct. Unmarked diagnostics never sent as print files; a reviewed marked engineering coupon may be printed for evaluation, not marketed as a qualified released component. Keep output and registry identity distinct from physical release. No large outboard tags by default.

## Run without writes

```
python -B -m unittest -v test_catalog_cutover_plan
python -B catalog_cutover_plan.py --upstream-repo /path/to/frozen-old-worktree --current-repo /path/to/new-worktree
```

The first command runs synthetic pure tests (no CAD, no live allocation). The second requires both verified Git object stores and the exact two existing migrated append files beside this code; it reconstructs bytes and verifies only the historic prefix in memory. It does not freeze any remote or write anything. Do not claim full actual replay if old Git objects were unavailable. Future live allocator and actual native label qualification are intentionally not included.

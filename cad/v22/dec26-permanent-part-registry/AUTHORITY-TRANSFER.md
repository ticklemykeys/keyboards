# Permanent registry authority — active, allocation paused pending reviewed writer

The owner approved moving the permanent part identity registry and catalog authority to `ticklemykeys/keyboards` main. Original ZMK feature branch is explicitly frozen historical-only at 9c658a1bc4ade9d714977b14f1501441811b3e01, following unchanged historical snapshot 7d41bfa1a30cb1c0920a73f3ab609a0f640efb90. Exact 168-event genesis and two existing append events remain byte-for-byte: 170 events, head 6d48a865868da8cef0446af559f8513db5a980b059dab13ee0f21a8d0d939794. No numbers selected/reallocated or events appended. Existing catalog rows and reserved IDs remain irrevocable. The prior asymmetric dryrun is not an allocation.

This commit switches canonical ownership and enables a read-only catalog view from the immutable, pinned public historical source and the authoritative current delta record (initially empty). It intentionally disables the legacy CLI allocator; original pure temporary-ledger helper tests remain for historical behavior, not a legitimate current allocation path. The future versioned current-catalog writer requires independent review before any production reservation. Do not use old clones or the historical repository for allocation. A stale old copy is not authority even if its software can still mutate a local file. This is a repository policy/canonical-branch code gate, not distributed lock enforcement of every clone.

Run the read-only verification with the frozen upstream checkout; full prior Git objects must be available:

```
python -B cad/v22/dec26-permanent-part-registry/registry_authority.py --upstream-repo /path/to/frozen-upstream --current-repo .
# Add --catalog to print a compact view of existing identities, without generated artifacts.
```

Future authored proposals are unnumbered; [cutover plan](CATALOG-AUTHORITY-CUTOVER.md) and `catalog_cutover_plan.py` document the schema and rejection tests. Current authority state is `authority.json`, authored delta source is `catalog-deltas.json`. A future approved commit must validate exact catalog and fit membership, all historical IDs/gaps, source/parameters and CAS of latest ref/head; no automatic retries on stale authority. No printable build or release is implied. Preserve historical original filenames and COMMON physical compact-mark exceptions; never invent a numerical fit.

# Shared component source lock — first migration tranche

This additive, read-only contract pins the **already byte-identical** source module copies at `ticklemykeys/keyboards@de4b448d85098906a2c27c49f44d09f434846ec9`. It provides a stable component ID and canonical source path, checks every original alias against its actual Git blob hash, and refuses resolution if the lock is broken. It does **not** alter existing imports, geometry, source receipts, registry records or layouts. No CAD build or product-release claim.

Run from the repository root:
```sh
python3 cad/v22/shared_components/verify.py
python3 cad/v22/shared_components/verify.py --json
python3 cad/v22/shared_components/verify.py --resolve mx_v9a.assemble_negative_v9
python3 -m unittest discover -s cad/v22/shared_components -p 'test_*.py'
```

The 21 groups cover 52 paths (10 V9a/QA blobs ×3 plus 11 joined/compact authored blobs ×2). Canonical locations deliberately use already verified paths instead of creating a fourth copy. Variant-local files remain authoritative for today's historical builds. The exact V9a .05 mm marker is preserved by the original source hash; no default parameters edited.

## Migration ordering

1. Land lock and tests independently; keep existing five foundation CI jobs.
2. A deliberate follow-up can make the MX V9a entrypoint consume a single canonical path from a dedicated subprocess/isolated module package. Current modules use unqualified sibling imports such as `seat_upper` / `serial_ops`. `mx_v9a.seat_upper` and `joined_common.seat_upper` are **distinct** sources; never put both directories on a global sys.path or assume identical basenames imply identical geometry. Lock resolution is not Python importing.
3. Re-run original V9a smoke, then compare canonical source tool against the exact prior shape/marker/raw proof (including native signed material equivalence and raw topology, original independent STEP gate). Use one bounded variant preparation at a time; verify source manifest, existing presets and key counts, stock/well/seam paths and source guard identities. The currently held compact/narrow right STEP checks remain HOLD.
4. Migrate joined/compact common stock/rim/well/route adapter modules only after dependency closure and unchanged output proof. Keep variant hardware, compact route policy, layout parameter values, standalone split placements, and evidence identities local to each preset. Some equal source blobs still have caller-local dependencies; equality is dedup evidence, not interchangeability.
5. Add dedicated manifest entries for actual common6 M4 hardware, measured battery, controller, ports, stabilizer/print tools and plate mount/joint interfaces only once their source and applicable variant tests are audited. Do not use local clearance screens or unmerged experimental 2U print-support tool as automatic production qualification. Physical fit, slicing and registry release remain separate gates.

Before changing a locked component, make an explicit reviewed revision/new source hash. Never silently update the lock to suppress unexpected drift. Retain historical original path/source pins for proof replay.

## Opt-in common hardware reference lock

See [fastener references](FASTENER-REFERENCES.md). Canonical-only reference sources are verified separately; existing alias requirements and variant consumers are unchanged.

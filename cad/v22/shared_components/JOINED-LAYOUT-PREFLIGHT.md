# Opt-in canonical Joined layout preparation dry-run

Run in a new process, with a real checkout containing the reviewed canonical
layout adapter and manifest:

    python -I -B cad/v22/shared_components/joined_layout_preflight.py --root . --mode canonical
    python -I -B cad/v22/shared_components/joined_layout_preflight.py --root . --mode legacy

This is an additive **layout-only** preparation entry. It calls the actual
joined_full_ci entry's build_layout and family_spec, the same computations
used to select KEYS and build the preparation report, without invoking
main(), prepare(), component(), or any CAD generation. All four family presets
are available including original42 (a family fixture, not currently offered by
the joined_full_ci CLI). No source/variant aliases or production entry files
are changed, no firmware association or site/display export is implemented,
and stdout is the only output. family_spec is hashed rather than replicated
or exported here.

The worker requires isolated, no-bytecode, unoptimized Python. It verifies
the existing complete lock and stamps the unchanged joined entry Git blob
da43d8bf5927a5b51d7256e7519ea61e6d7904e8. A narrowly scoped finder executes
the verified joined source bytes directly, not existing pyc files or source
resolved through global paths. A private process-only compatibility binding
allows old 'from layout_exact' imports to consume the qualified canonical
module identity; the bare aliases of historical files are never edited.
The joined and lower-V9a root are never added to sys.path. All consumer
function/class identities are checked, then original preparation computations
are compared against an independent legacy mode in another process.

The scope is a preparatory layout dry-run, not a full CAD preparation
replacement. A future real canonical preparation must bind source-lock and
adapter identity into its preparation manifest and every consumer proof,
with authorization for the source migration, and separately address the
existing signed lower-tool HOLD. No geometry gate is weakened.

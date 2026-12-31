# Local-only CAD plan example

Put local_advisory.py next to the reviewed source_graph.py and tier_policy.py (and their respective tests). No native packages or CAD required.

    python -B local_advisory.py --repo /path/to/keyboards --tier edit --out ./cad-plan-edit

Or change tier to pr and choose a fresh output directory. There is deliberately no release mode. The checkout must contain the exact public snapshot pinned by source_graph.py, currently de4b448d85098906a2c27c49f44d09f434846ec9; this script does not fetch it, change HEAD, inspect dirty files, or claim a complete dependency graph for the current checkout.

The builder generates graph.json, changes.json, contexts.json, receipt-index.json, LOCAL-PINS.json, LOCAL-ONLY.json and plan.json. The graph must remain complete=false, changes.complete=false, and the receipt index is empty. Every known node is therefore an advisory edit check or a full component rerun in PR mode. No check is actually executed, no receipt is reused, and release_authorized is false. The current public graph covers 29 known Joined/Compact/DFM/V9a nodes; it is not an exhaustive product inventory.

The known transitive source path/Git blob list is hashed as an advisory source inventory, not a complete source closure. All other context hashes are explicitly domain-separated synthetic/unverified identifiers required by the planner schema. LOCAL-PINS is a byte identity list, not an externally trusted receipt or geometry/runtime/backend/tolerance attestation. LOCAL-ONLY and plan.json record those limits. Keep this directory local and do not promote these inputs into trusted CI. Actual release always uses the existing full native gates.

Tests use synthetic source inventory; actual standalone entry was also tested with the exact reviewed public Git snapshot, creating 29 edit advisory actions and 29 PR rerun actions. No CAD or release.

    python -B -m unittest -v test_local_advisory.py

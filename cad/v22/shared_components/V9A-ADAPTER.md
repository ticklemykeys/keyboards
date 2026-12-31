# Isolated canonical V9a runner (private follow-up candidate)

This additive adapter depends on the reviewed first-tranche component lock. It runs the existing exact original V9a cutter in a **dedicated Python -I -B subprocess** and checks every loaded sibling module's actual path and Git blob. It does not alter the original V9a, the historical component aliases, the production variant import graph, default cutter parameters, board geometry or registry IDs. It is not a replacement manufacturing release.

Local engineering invocation, from the repository root:
```sh
python3 cad/v22/shared_components/v9a_adapter.py --out /tmp/tmk-v9a-new-check --compare-joined
```
Choose a new scratch output path (no overwrite). `--compare-joined` is a one-representative diagnostic mode, not a variant runtime switch. Without it, only canonical source is built. Outputs stay in the chosen scratch location. Use the original pinned DFM requirements. The lock must first verify every historical alias, then the child verifies the independent raw audit and its dependency. The worker may not be run in a variant's interpreter; the two unrelated `seat_upper` modules retain their separate exact hashes.

Current pinned public main de4b448d… exact native smoke ran using CadQuery 2.7.0 / OCP7.8.1.1.post1 / Python3.12.16 and pinned NumPy/SciPy. Canonical output and actual joined's byte-identical source copy match native BREP and raw mesh hashes, volume, bounds, and marker default exactly. This is the original source cutter only, not a full joined or split case. Raw smoke checks the exact existing independent audit from main and leaves existing acceptance gates untouched.

A first joined comparison stopped before import because the shared raw audit file is located at that variant's root, not a lower-module sibling; excluded that audit file from the import-path set (still source-locked and original independent raw auditor retained), reused completed canonical output and ran only one joined-reference build. Exact receipts included. No duplicated CAD rerun to obtain a fresh same result.

Next review: use the isolated canonical output as a versioned tool input in **one** selected variant preparation, pin source and generated tool SHA, compare against existing output/custom pose and key guard proofs. Keep the legacy source alias for immutable replay. Do not redirect all variant imports at once or promote currently held whole-case STEP and assembly states.

## Worker invocation safety follow-up

The child explicitly rejects optimized Python (even if isolated), a symlink or
nonmatching current/mode output directory, and any occupied output directory
except the parent's normal build.log. Unknown or stale BREP/STL/receipt paths
are rejected before source loading; dangling symlinks are not followed.
The safety and CAD export checks no longer rely on assertions, and the receipt
uses exclusive creation. Parent scratch output symlink paths are refused.
Direct optimized, occupied-output, wrong-cwd/mode, dangling/symlink and regular
parent-log cases are tested without invoking CAD. The previous actual
bit-identical cutter/raw proof is historical evidence from the unchanged
geometry-producing statements before this narrow safety fix; not a re-run of
CAD under the revised worker.

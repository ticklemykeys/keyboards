# Opt-in CAD validation tier policy (research planner only)

Keep the existing release source and gates untouched. This planner emits actions; it does not execute CAD, verify native geometry, authorize manufacturing, change branch protection, or grant release approval.

## Proposed behavior
- Edit: seconds-scale target for source/layout/interface and selected local feature/short native prefix smoke. Advisory result only, with unexecuted marker/full native/STEP/raw/assembly checks explicitly NOT_RUN. No cache promotion. Work in preview-only directory, not delivered geometry.
- PR: validate only affected components and any others missing exact qualified receipts. Existing full component checks remain the default for changed components; graph closure propagates changed or unresolved upstream inputs. Unknown changes, incomplete dependency maps, malformed/untrusted receipt indices, missing artifacts/evidence, or distinct contexts cannot skip checks.
- Release: always invoke full existing native/STEP/signed material/marker/raw/assembly checks for all required target components. No receipt shortcut. Physical print, torque, service and electrical gates remain separate. A previously held component such as Extended54 is still held; exact-context HOLD/FAIL blocks reuse even if a competing PASS exists. Never turn advisory/preview/partial/unknown into PASS.

## Implementation wiring (not implemented in production)
1. Build an explicit versioned node graph per model/hand/part: shared authored stock and cutter preparation, independent left/right/center, plate/mount/hardware, final assembly and release mesh where applicable. Record **all** geometry input and transitive source/data/requirements/policy dependencies. Do not declare paths nongeometry except an independently reviewed explicit allowlist. Existing joined/split/legacy CAD entrypoints remain the authoritative full component tasks; local preview is a separate developer entrypoint.
2. Trusted CI producer captures exact git diff base/head (rename both old/new paths, deletions, unknown changes fail closed), complete graph, exact per-node context digests, and trusted receipt index. The context includes source closure content paths+hashes, geometry recipe/input artifact identity, backend implementation/version, actual runtime/dependency identity, tolerance/policy and transitive dependency-input artifacts. Context is node-scoped; producer commit is provenance, not the cache key. Cross-commit reuse is valid only if the independently verified closure and every context field are identical. If actual closure cannot be proven, rerun.
3. Prior receipt admission requires an authentic independently pinned index and receipt bytes, PR/full-engineering or release tier, exact context, all currently required gates PASS and exact artifact roles, plus rehashed actual gate-evidence and artifact bytes. No caller-generated declaration of PASS is sufficient. Conflicting exact-context artifact hashes or known HOLD/FAIL force revalidation. This code does not authenticate the index or compute source closure from native inputs: those are trust prerequisites for the eventual runner. Keep native source/control material local unless separately authorized.
4. CLI/wrapper uses this planner only for advisory edit or changed-only PR scheduling; a release request calls the existing complete verification commands regardless of planner receipts. Never replace existing required release checks, numerical thresholds, or raw/signed gates. If a new source check is added, change validation policy digest and required gates.

## Standalone prototype
Run from a safe working directory containing graph.json, changes.json, contexts.json, receipt-index.json and locally available immutable receipt/evidence/output files. The independent caller supplies an externally trusted pins JSON with schema cad-tier-pins.v1 and exact SHA256 values for those four inputs. Graph and source contexts must be independently reviewed/derived; this is not a dependency discovery engine.

    python -B tier_policy.py --tier edit|pr|release --root /path/to/frozen/inputs --pins pins.json --out fresh-plan.json

CLI requires a fresh output; an invalid optional PR receipt index schedules all checks rather than reuse. A malformed graph/context/changes input exits nonzero. Output release_authorized is always false. Pure fixtures deliberately use synthetic text bytes, not CAD.

    python -B -m unittest -v test_tier_policy.py

# Opt-in CAD performance lane (engineering, never release)

The expensive benchmark should answer which real source stage consumes the runtime, not just which kernel can cut rectangles quickly. This workflow uses only manual dispatch. It is not a required PR check, release gate, publisher, or periodic resource drain. No geometry is uploaded by it, only JSON timing/check receipts and logs; generate geometry in a separate temporary directory. A HOLD fails the job yet keeps its diagnostic artifacts. There is no tolerance/mesh repair fallback, silent skip or retry. Already-written partial current proof JSON is retained on failed/timeout stages; incomplete JSON is not represented as a passed proof.

## Lanes and workload meaning

- **historical:** exact old Joined42 source from WaylonWalker/zmk-config-42block commit **0989d33044b78c8971b11deb6ee480182a7f092d**. Verify checkout identity, 26 file hashes plus exact lower script git blob80ffbe7a0059cba2db029d9b53d2f844a4c02d7a. Copy scripts only to a fresh isolated directory. Run original seam, selected hand upper seats (all21), rounded cap well, then original stage order for actual regenerated/clipped V9a lower negatives at true key poses. Prefix milestones 3/6/12/18/21 retain per-key placement/cut/one-solid check/marker, cap guard, source checkpoint export, snapshot, STEP export/reload, STL tessellation, raw topology and independent vertex-link audit. At full21 run source original all-neighbor marker guard on byte-identical final prefix STEP. Historical raw export uses original defaults at .025/.1, never a modified mesh. Added milestone exports/audits and checkpoint instrumentation affect runtime: report per-stage/per-key wall times, not claim the sum exactly equals a historical 27-min CI job. Routing, hardware, later rim and center crossovers are not in this historical side source. The original source's upper stage and prefix final stage both preserve their original validity gates.
- **joined:** current checkout exact SHA. The reviewed joined full source runs its own native prepare, then selected actual component(s) for narrow36/wide36 (18 per side) or extended54 (27). Observer wraps actual named functions and logs their caller/line/stage context; no edits to CAD source or operation behavior. The existing TMK_NATIVE_TIMING logs remain on. Source proof requires actual full source-native delivered STEP equivalence and raw topology. Current joined rim, center crossover timings separate; routing is not integrated in that source.
- **compact:** current compact289 full-native code, 18 per side. Runs actual stock/well/rim, source hardware, actual route network and all existing clearance guards, side and center crossovers. Logs route creation, source trunks, side/center cut calls with source context and preserves source route/proof JSON. This particular route is only the compact source scope, not general board wiring.
- **synthetic:** small A/B/C analytic native controls, three repeated warm builds ×4 cases (single cutter, 15 serial, 15 batch, two overlapping cutters). Exact volumes 8424,26460,24124 mm³, native valid one solid, independent own STEP signed change <1e-6 mm³, raw topology and mesh scalar check. Separate build, exchange, signed checks, tessellation and raw audit.
- **mesh:** regenerate the current source-native V9a cutter (not a stale downloaded STL), raw gate at .025mm/.1rad absolute. Pinned Sculta0.6.0 release archive SHA60230f… and executable SHA91d11f…; real-negative generic stock 3, 4, 6, 15 placements including real pitch/overlap, disjoint controls and two-row staged grouping. Each case 25s timeout, records refusal/timeout/failed raw topology/finite marker and source-derived void witnesses, unchanged stock bounds and positive removed volume as HOLD. Continues through distinct planned cases to capture scaling boundary, then lane fails if any held. This is a mesh diagnostic only, not BREP STEP equivalence or raw sub-chord marker volume proof. No CAD output persisted in artifacts.

## Run safely

GitHub workflow: choose lane and inputs; start historical 3 or 6 for quick sanity, then 21 for actual long phase. Current source right and center separately is useful before all three. Default job is opt-in only; no schedule. Once measured budget is understood, a limited nightly notification **could** be added separately with explicit approval. Existing release CI stays unchanged.

Historical workflow requires repository checkout access to the pinned WaylonWalker project. If private/not accessible from GitHub Actions' ordinary read token, preflight fails closed; no extra credential is read, no user secret asked for or automatic fallback. Use a separately authorized local exact Git checkout, or parent-reviewed read-only CI access if needed.

Local (use source-native Python requirements and actual pinned Git checkout):
```sh
python -m pip install -r cad/v22/dec26-dfm-qa/requirements.txt  # inside isolated venv
python -B -m unittest discover -s cad/v22/benchmark-ci -p 'test_*.py'
python -B cad/v22/benchmark-ci/runner.py --repo "$PWD" --lane historical \
 --historical /absolute/zmk-config-42block-exact-0989d330 \
 --side right --keys 6 --output /tmp/tmk-bench-receipts-new --work /tmp/tmk-bench-geometry-new
# Other lanes: --lane joined --preset extended54 --parts right,center
# --lane compact --parts center
# --lane synthetic
# --lane mesh --sculta /absolute/sha256-verified-sculta
```
Receipt key counts: historical `requested_keys` is the actual `--keys` prefix limit; current joined/compact records `requested_keys_per_side` (18 or 27, null for center-only); synthetic/mesh have no native side count. The reporter can read older v1 current receipts with the historical `requested_keys` value and explicitly labels that value as unused legacy metadata, deriving the side count from the exact lane/preset/parts instead. No current geometry, placement count or historical gate is changed. Manual benchmark workflows render receipt-only report.json after the preflight-HOLD fallback, even for failed workloads when the runner remains available. Reporter failure writes an explicit HOLD_REPORTER_ERROR and exits nonzero; it never clears a failed workload or uploads geometry. Job/runner cancellation can still prevent report upload.

Output/work paths must be separate fresh directories. Source checkout must be tracked-clean and assertion checks enabled. The runner records exact Git commit, Python/kernel/package versions and system metadata; no environment secrets or private photos. Fixed thread env, bounded subprocess group timeouts (historical lower45min; prepare20min, current per component45min; job180min). Times are inclusive nested observers, **do not sum nested child timers**. To calculate critical path, use process wall and per-stage result; per-function measurements locate hotspots. Repeated runs on same runner class with identical fixture and tolerances required before comparing performance; CPU contention and cache temperature can differ. Pinned action versions, no external manual deploy.

## Validation of this source candidate

Four unit tests exercise source hash/path mismatch, stage success/nonzero/timeout (failure receipt and group kill), fresh output and prefix limit, plus rejection of uncut stock or missing/filled source-void witnesses. All Python parsed. Workflow parsed dispatch-only and contents-read. All26 historical file hashes matched the exact retained historical source copy. Final local synthetic lane 12/12 PASS in 6.876 seconds at source9f68af3f1993d6f026354768219b6b73d6d37b2a with CQ2.7/OCP7.8.1.1.post1; each strict signed check/raw audit passed. **Historical and current full workflow have not been executed by this package's author**; root's separate historical profiling is a distinct receipt. The mesh workflow was not dispatched. This is a candidate for independent code review and an opt-in first run, not production/release qualification.

### Optional two independent current-part child processes (engineering only)

The default `--part-jobs 1` preserves the existing sequential fail-fast
workload. Only `joined` and `compact` may explicitly use `--part-jobs 2`
(or the current-lane dispatch choice `part_jobs: '2'`). Prepare once, then at
most two independent complete-part subprocesses share the same prepared,
verified read-only inputs while writing only their own fresh component
directories. This is not parallel native operations on the same solid.
A timeout, failed process, live same-group descendant, or failed proof
remains HOLD; independent siblings may finish. The parent owns a deterministic
atomic aggregate receipt and validates each finished process's original
engineering proof, exact preparation/part identity and delivered artifact
digests. Subreceipt `EXIT_ZERO` means process execution only, never geometry
PASS. On any preparation change no child is accepted. Nested per-child logs
and execution receipts are uploaded with the parent aggregate. Geometry scratch
is not published. Original native/marker/raw/signed exchange checks are unchanged.

Report distinguishes concurrent call/wall measurements and scheduler wall
(elapsed launch-through-exit and orchestration, excluding parent proof
adjudication) from sequential measurements. Do not sum inclusive call timers
or compare pooled runs; measure identical workload/environment and note CPU/RAM
contention. This is an opt-in engineering benchmark, not release qualification.

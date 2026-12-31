# TMK CAD performance: actual evidence, not release

Scope: source-native and mesh diagnostic engineering observations. These results are not physical print, assembled-board, or production release qualification. Do not infer a passing result from a process that disappeared.

## Actual historical Joined42

[CI run 51986096880](https://github.com/WaylonWalker/zmk-config-42block/actions/runs/51986096880), [exact source 0989d330](https://github.com/WaylonWalker/zmk-config-42block/tree/0989d33044b78c8971b11deb6ee480182a7f092d). The old 26m56.5s model/evidence step includes package setup (26m31.4s after install), sequential left/right/center models, wiring and center features, rendering, native/raw checks, and packaging. Its top-level log cannot attribute individual operations.

Local actual right21 lower prefix 3/6/12/18/21 and final original all-neighbor 21/21 marker checks passed. Prep seam 27.425s + upper 60.350s + rounded 16.141s = 103.916s. Instrumented lower-prefix phases total 323.257s, excluding uninstrumented work: cuts 68.14s, validity+mass 55.33s, marker 21.41s, added cap proof 60.22s, STEP checkpoints/export/reload 48.13s, tessellation 16.18s, raw audit 14.96s, vertex-link audit 29.79s. Final original marker 16.872s; rim 74.542s, regular wiring 85.112s, thumb 63.255s, final raw 6.927s + vertex links 11.267s. Final 757,622 triangles, both raw gates PASS.

Local actual left21 original native stages total 741.822s, excluding shared seam: upper 69.356s, rounded 15.503s, lower 294.998s, final marker 15.633s, added lower raw 6.487s + links 10.778s, rim 70.256s, regular wiring 176.694s, thumb 60.922s, final raw 7.637s + links 13.559s. Final 775,898 triangles, both raw gates PASS. Added checks and distinct side instrumentation differ from the old CI job; these observations do not constitute an exact replay of its 27-minute total.

Historical center and current Extended54 first attempts were interrupted by the cloud reset at 22:19 and restarted. No completed-pass claim for either attempt. Completed observations are retained in this index; original scratch receipts lost where not separately retained in committed source or Library are not linked as durable artifacts.

## Direct construction and mesh

- **Direct Rust, synthetic 54:** exact axis-aligned through and stepped pockets. Native boundary 1.31ms + STL encode .34ms versus Python approximately 16ms + 20ms. Same raw base and edited bytes; 35/35 strict raw checks. Orthogonal-only specialized backend, not general rotated or curved CAD.
- **Process-local cache, synthetic 54:** exact source/runtime/tolerance-keyed unchanged result hit 1.01ms versus empty in-memory cache 801.07ms (already loaded runtime); one changed cavity 715.31ms, repeat edited 1.10ms. Reused 53 local negative definitions, but changed full mesh, audit and render still required. No cold/warm pooling or persistent-cache performance claim.
- **Manifold 4.0:** generic stock with actual source V9a cutter, D15 model 1.89s, 802,620 triangles, old strict audit 9.78s, 450 marker rays passed. D18 963,116 triangles old audit 17.698s vs experimental Rust .6866s. Generic D21 1,123,632 triangles and D42 2,247,022 exceed existing 1M production gate. D42 model 6.516s, experimental Rust audit 1.719s; original gate HOLD despite mesh API success. Actual Joined42 stock first three strict HOLD: 46 zero-area, 36 nonmanifold, 15 winding, 44 repeated-vertex defects. No whole-case substitution or relaxed weld.

## Experimental raw audit

[Source-only experimental audit commit 608fbbb](https://github.com/ticklemykeys/keyboards/commit/608fbbb536d0cc8a6a6a4a40346abc66f326cf70): official Rust 1.99; 15 adversarial outcomes correct. Separate actual V9a 40,414 faces prior audit .606s vs Rust .0377s; generic D3 106,634 faces 1.214s vs .0896s; D15 802,620 faces 11.317s vs .686s, signed volume matched within recorded roundoff. These are distinct single observations, not medians. Experimental 3M ceiling only; old 1M production gate unchanged and binding. Exact vertex identity, edge and vertex-link topology do not certify arbitrary triangle intersections or slicer behavior.

## Native alternatives and targeted optimization

Springrep synthetic A/B/C 12/12 passed; B batch build 12.112ms vs CadQuery 138.02ms in that test. Rounded wrist strict analytic/STEP PASS. Both common6 source primitive and 1/3/6/12 station tests had exact signed native material checks; local tested features only. Actual seat_upper/ellipse STEP section gates HOLD; composite seam full sweep unsupported. SMLib actual common6 signed exact, but slower tessellation and V9a strict STEP gap HOLD. Cadr CLI simple native and independent STEP checks passed, R2 unsupported, strict own pipeline unverified. These are scoped backend experiments, not interchangeable production authorities; no automatic fallback or volume-only equivalence.

Historical first12 body-volume reuse baseline 201.597s → 155.189s (23.0%, one sequential pair): STEP DATA and complete raw bytes identical at 3/6/12, and all marker/remaining-volume receipts exact. Current joined/compact candidate is source-only pending independent native parity; no current54 or hosted CI speed claim. Carry only scalar mass for the same unmutated shape; invalidate at reload/replacement. The existing native Boolean API does not explicitly request non-destructive mode, so actual current-family checkpoint/material parity remains necessary.

## Next tests

- Existing manual-only [benchmark lane a1b9f725](https://github.com/ticklemykeys/keyboards/commit/a1b9f72597e2afe95bb6f24e02ab01a094e605a9) and [experimental audit 608fbbb](https://github.com/ticklemykeys/keyboards/commit/608fbbb536d0cc8a6a6a4a40346abc66f326cf70) are receipt-only, retain HOLD, and bind source/runtime. Do not alter release gates or transparently substitute mesh for native.
- Complete restarted current54/center. A failed actual operation retains HOLD; no automatic repeat or reduced tolerance.
- After passing baseline, fresh isolated candidate prepare from the candidate's own exact source and then compare actual geometry checkpoint/marker/material/STEP/raw receipts, including exact STEP entity data and raw bytes when deterministic. Report process wall separately from nested inclusive observers; don't sum nested timers. Keep exact source/runtime/host and temperature separate, repeat on controlled hosts before claiming a median speedup.
- Retain native authority for unsupported/general curved geometry. Promote no experimental backend or scalable-audit result until separately qualified for that exact use.

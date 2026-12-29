# Joined36 right STEP exchange: retained-pair follow-up

**RED / diagnostic-only.** No real case exchange passed here. Original independently checked run [51990844666](https://github.com/WaylonWalker/zmk-config-42block/actions/runs/51990844666), source `a3aa6aeae28826c1612ba841fed81b34b90f6c67`. Verified upstream [read-only diagnosis](https://github.com/WaylonWalker/zmk-config-42block/blob/7d41bfa1a30cb1c0920a73f3ab609a0f640efb90/cad/v22/dec26-joined36-roundtrip-readonly-diagnosis/README.md) and [preserved report extracts](https://github.com/WaylonWalker/zmk-config-42block/blob/7d41bfa1a30cb1c0920a73f3ab609a0f640efb90/cad/v22/dec26-joined36-roundtrip-readonly-diagnosis/diagnostic-evidence.json).

| Right model | Initial STEP mass | Export/read mass | Delta | Unchanged limit |
|---|---:|---:|---:|---:|
| narrow36 | 258456.499156645 | 258456.762026410 | 0.262869765 | 0.258456499 |
| compact289 | 258251.394600303 | 258251.658104227 | 0.263503924 | 0.258251395 |

Volumes in mm³. Both remained valid one-solid one-closed-shell BReps, identical bounds, and raw STL passed. This is not proof of changed material. Their original producer mass agrees first STEP parse; drift is at the **independent** export/reimport. The archived artifact reports do not contain the matching STEP byte pairs. Do not attempt to reverse engineer them from reported masses, rerender replacements as originals or relax the gate. Compact-only route is unlikely to be the single explanation because narrow fails without it; shared right-side asymmetric cutter intersections (9/14/thumb18) and rim are possible localization candidates only.

## Resume with the exact pair

At the next authorized delivery attempt, retain *the actual input STEP and exact independent export/reimport STEP* before temporary cleanup, along with both hashes, source commit/digest and preparation manifest, variant and side, dependency versions and the original failed checker JSON. Preserve historical RED even if adaptive diagnostics later converge. No need to rerun every case or all checkpoints. First select a single right-hand failing variant. No reason to change geometry until the evidence supports it.

```bash
python cad/v22/dec29-joined-step-diagnostic/diagnose_pair.py original.step roundtrip.step \
  --original-sha256 EXACT_HASH --roundtrip-sha256 EXACT_HASH
# Optionally add --signed-material for two native Boolean differences, once.
```

This does not write STEP, change source, modify the independent validator, or return a release decision. It checks hash-bound inputs, one closed valid solid without extra geometry, reports the default overload and explicit native adaptive integration eps 1e-6, 1e-8 and 1e-10, estimated error, volumes and unchanged limit. Optional directed differences are separate; a same-volume translation is a required negative control. If both adaptive convergence and directed differences establish actual material equivalence, consider a measurement-accuracy correction with independent regression, not a threshold change. If material really changes, only then localize right well, checkpoints 3/6/9/12/15/18 or rim and compact route using exact native source evidence.

Bounded CadQuery 2.7.0 fixture: a 7×8×6 mm source box with 1 mm radius bore was exported, imported, and independently exported. Default and all three adaptive mass differences were zero; native directed missing/added volumes both zero. An equal-volume translated pair retained essentially zero integration delta, but directed differences correctly reported 59.47933773 mm³ each. Wrong hash rejected. This only tests diagnostic behavior, not historical OCCT 7.8.1.1.post1 case data. Use the original dependency pin for future case diagnosis.

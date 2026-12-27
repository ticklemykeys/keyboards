# Staged source migration — DFM core

Upstream source: WaylonWalker/zmk-config-42block, exact commit `7d41bfa1a30cb1c0920a73f3ab609a0f640efb90`, source tree `31d87229ce6607e8fb6fd90272f9cae54357b803`. All migrated source paths are unchanged. See original [CAD license notice](cad/LICENSE.md) and original license text. The original full source remains at the upstream pinned commit.

This is the first dependency-closed DFM analysis tranche: core layer-support checker, finer ROI replay, independent binary STL topology/raw geometry audit, pinned requirements and synthetic test fixtures. The copied original DFM README documents additional upstream co-print replay/evidence not yet migrated; those are outside the runnable core staged here. No native CAD production model, physical coupon, firmware, generated media, source proof, Mac design, or private archives were migrated. No manufacturing approval. The current engineering review remains RED for independent STEP validation of joined36 compact and narrow right models; other CI scopes at the pinned commit were green.

## Exact original Git blobs

- `cad/LICENSE.md`: `2033082e4c8194beb54fc7726f756ef52782bebc`
- `LICENSES/CERN-OHL-S-2.0.txt`: `114486fd9446c39da1b69101597e25e33877fca6`
- `cad/v22/dec26-dfm-qa/README.md`: `bb9232d95bcd6903d44e2b6879da1d680d7573f7`
- `cad/v22/dec26-dfm-qa/requirements.txt`: `25b191b5762085e402e9c9842cbe199b144e672e`
- `cad/v22/dec26-dfm-qa/layer_support_qa.py`: `9dce01b5e7725caa8f96623e4d07fdb468e48365`
- `cad/v22/dec26-dfm-qa/test_layer_support_qa.py`: `7b6f42e16432dc58ebe33c3a8f28405df97fd914`
- `cad/v22/dec26-dfm-qa/focus_island_replay.py`: `e868f0e2466a886193be9bce88377d88c645325a`
- `cad/v22/swarm-validation/raw_check.py`: `931b985989381b57e732ea77d63ee644ba498735`
- `cad/v22/overnight-mesh-qa/audit_stl.py`: `2f33c3ba774035b45761afb7b8de262d076a4323`

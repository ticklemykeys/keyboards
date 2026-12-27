# Permanent part identity — migration tranche

Exact source-only registry, immutable reservation records and failure outcomes copied from upstream `WaylonWalker/zmk-config-42block` commit `7d41bfa1a30cb1c0920a73f3ab609a0f640efb90`. No new allocation, no registry replay event, no release. Existing registry verification requires original Git objects for historical provenance. The staging CI checks out the upstream pinned public repository separately in a temporary job checkout; it is not copied or published into this repository. Only CAD is materialized in the upstream worktree.

The original source remains available by pinned commit. Do not repoint historical commits to the new repository or rewrite them; future source/registry migration needs deliberate dual-repository verification. The previous R02/R03 failures are immutable and R03 cannot be reused. Authoritative event count 170, head `6d48a865868da8cef0446af559f8513db5a980b059dab13ee0f21a8d0d939794`.

## Exact original Git blob map

- `cad/v22/dec26-9010-r03-tagless/TMK-9010-R02-failed-attempt.json`: `5a7518a7cdac4e47639fad8c038e16b36b5b66f9`
- `cad/v22/dec26-9010-r03-tagless/TMK-9010-R03-failed-attempt.json`: `981f64d03bf8f1e12c8c91ec4d451c484fbef222`
- `cad/v22/dec26-permanent-part-registry/README.md`: `383b58e418e55378b6431b8ccea7679e38e2bc61`
- `cad/v22/dec26-permanent-part-registry/genesis-lock.json`: `401982f422d3fcca0b3b68e3a4b6e4334f7780e7`
- `cad/v22/dec26-permanent-part-registry/historical-labels.json`: `94007b4ee66e7c547ab846bb694c4407dcf5f6bd`
- `cad/v22/dec26-permanent-part-registry/registry.py`: `c6a2ac315466f75d699fd7826fe3a9809dbb450f`
- `cad/v22/dec26-permanent-part-registry/reservations/000168-TMK-9010-R02.json`: `6a1b174bdf5bce2d5135ac2778260a35f084e6e1`
- `cad/v22/dec26-permanent-part-registry/reservations/000169-TMK-9010-R03.json`: `07d57c84137f6d493bded4fe1298bef35ba88998`
- `cad/v22/dec26-permanent-part-registry/reservations/head-lock.json`: `e101e96ec47853cbb7a3a1a329fdc36fdb6fd58d`
- `cad/v22/dec26-permanent-part-registry/test_registry.py`: `b72199dd97df31a49052b3dad9c998198fd43a1c`

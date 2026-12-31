# Fast/deep DFM receipt merger (shadow diagnostic only)

No CAD, STL, slicing, model repair, print command, physical pass or manufacturing release authority. This combines previously generated scoped diagnostics; it does not replace native geometry, manufacturing or physical qualification gates. No production CI integration.

## Use
```bash
python -B dfm_lint_merge.py --tier fast bundle.json --out fast-report.json
python -B dfm_lint_merge.py --tier deep bundle.json --out deep-report.json
python -B -m unittest -v
```

A bundle is `tmk-dfm-lint-bundle/1`; see input.schema.json for structure. The program validates cross-field semantics in addition to structural schema. Output is `tmk-dfm-lint-report/1`. Exit 0 means CLEAR **of the declared diagnostic stage only**; 2 UNKNOWN, 3 REVIEW, 4 HOLD. Always inspect status, evidence mode and completeness. Fast CLEAR with deferred regions is incomplete and does **not** pass deep. All modes set release authority false. No result or existing file is overwritten.

Fast: reuse actual sliced metadata warnings + ordered wall-loop footprint diagnostics for explicit scoped checks. Any whole unsupported candidate is REVIEW; partial unsupported centerline is REVIEW above the owner-declared threshold (no implicit threshold). Prior/earlier overlap is only a witness, not adequate anchor proof. Missing wall candidates, scope/pose or warning channels remain UNKNOWN. Embedded 3MF warning/error or CLI warning overrides an otherwise clear parser; settings differences HOLD except metadata-only version difference remains UNKNOWN. Other unqualified diagnostics (travel, whole-layer overlap, arbitrary overhang checks, sharp corners, physical sag) are **not** silently cleared.

Deep: add per-ROI per-layer required-solid receipts with exact declared region spec. Required solid is an explicit functional material intent only, not entire CAD or sparse infill. Missing or uncertain required coverage is UNKNOWN; robust omissions or transect failures REVIEW. Archive probes contain actual native section observations but synthetic deposition controls: information only, never satisfy actual toolpath evidence. Signed first-layer and corner probes remain separately scoped experiments, not automatically approved production checks.

Precedence on matched evidence: HOLD > REVIEW > UNKNOWN > CLEAR. Supplied deep findings remain visible on fast. A matched warning remains HOLD even if a companion warning channel or other region is missing. Unmatched/stale receipt is UNKNOWN; its status cannot be trusted for the selected input. A clearance or synthetic-control result is not owner qualification.

## Identity and evidence
- Policy mode `owner_profile` requires explicit owner-export provenance and effective settings digest; `synthetic_control` accepted only for explicitly synthetic receipts. Do not relabel synthetic evidence as actual.
- Context binds source commit, native model digest, exact sliced model digest, independently verified CAD-to-bed pose digest, effective profile digest, selected G-code bytes digest. Both model digests are deliberate: STEP native section and emitted STL sliced may differ. Validate their material association outside this merger.
- The exact profile export (machine/process/filament input manifest), effective settings, actual model assignment, region selectors and G-code association must be verified by caller. The sliced producer does not authenticate cross-file association and has no native model/pose identity; the envelope declarations bind a separately checked placement. No convenient inference from matching names or dimensions.
- Owner policy declares wall scope digest, minimum expected loop candidates, and partial risk threshold. Use enough current/prior layer and earlier paths around a selector to retain anchors. A scope that excludes anchors or model part identity is unresolved (`scope_complete:false`).
- Required regions expose stable ID, spec digest, exact selected layer Z list: map actual native section and nozzle layer Z explicitly. Preserve intentional holes and designed support exclusions. The linter report's model/G-code/pose/profile digest and print-bed frame must match. Caller binds region ID/spec; native required-solid producer itself does not emit region ID.
- Receipt wraps the exact original producer report, producer commit, same identity, scope digest, explicit scope completeness and evidence basis. Hash is SHA-256 of UTF-8 canonical JSON (`json.dumps(report,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)`), not arbitrary pretty-printed bytes. This catches accidental mismatch, not malicious authorship. No cryptographic attestations or automatic trust in user-supplied status.
- Pinned producers: sliced 140190a8065a5bceb3256df1a4e22257d91fc2a8 (actual report fields), required-solid b89b58f29f5ac1a0305e2f81d6d71b1d3dcd2d81, archive main report e70da560a86f6598ee361e1165636622b857c5cb. Unknown versions require an independently reviewed adapter. Archive first-layer/contact helper receipts are not automatically promoted into this gate.

## Tests
The stdlib unit fixtures are wholly synthetic reports, not actual print evidence. For exact provider interoperability, supply source files from respective pinned commits:
```bash
python -B provider_smoke.py /verified/sliced_path_qa.py /verified/required_solid_lint.py
```
Requires Shapely 2.1.2 for the latter producer. The smoke verifies exact Git blob bytes, makes an independent synthetic mini G-code 3MF and metadata, parses first-layer paths with the exact parser, and tests clear, unsupported wall, embedded warning, and missing required-solid ROI. No actual model file is read and no printer is contacted. These controls validate wiring/schemas and conservative evidence handling, not slicing or an actual owner printer profile.

A future `tmk lint` orchestrator can cache prior receipts by full identity/scope/producer key and run deep only for requested/affected feature layers. Do not skip unresolved cases or blanket-recompute all boards on each edit; actual invalidation policy should be separately reviewed.

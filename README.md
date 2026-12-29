# TickleMyKeys keyboards

Native CAD, part identification and engineering tools for repairable, 3D-printed MX keyboards.

**Engineering source, not a manufacturing release.** This repository is being migrated from the original [pinned recovery source](https://github.com/WaylonWalker/zmk-config-42block/tree/7d41bfa1a30cb1c0920a73f3ab609a0f640efb90). Personal firmware, private designs and generated evidence are not transferred.

## Migrated and tested foundations

- [DFM and independent mesh QA](MIGRATION.md)
- [Permanent part identity and registry replay](MIGRATION-REGISTRY.md)
- [Native V9a switch cutter](MIGRATION-V9A.md)
- [Joined 42, 36 wide/narrow and 54 family source](MIGRATION-JOINED.md)
- [Compact289 generator](MIGRATION-COMPACT.md)

## Assembly reference

- [RMK matrix wiring and continuity checklist](docs/assembly/rmk-wiring-crosswalk.md) for Shortblock / PortaJohn, Wyatt Macro15 and SAM Rev 1. Includes exact source-derived GPIOs and a warning that the historical Macro15 calibration-guide endpoints do not match Wyatt firmware.

The migration checks verify source preparation, the native cutter, synthetic DFM and the exact historical registry chain. They are not full-case fit, support-free printing or STEP exchange approvals. The independent compact and narrow right-side STEP checks remain RED in the pinned upstream engineering review. Remaining source modules, isolated firmware templates and complete assembly/physical proof are separate work.

Hardware source license and exceptions: [CAD notice](cad/LICENSE.md), [CERN-OHL-S-2.0](LICENSES/CERN-OHL-S-2.0.txt).

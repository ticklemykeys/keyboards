# Macro15 hatchless service plate — native equivalence receipt

**Engineering only · UNMARKED-NOT-PRINT.** The source-only bridge committed at
`aef23916dc9fa308c44e393f03434e2b4bf459c1` has now been independently rebuilt.
The earlier source module remains byte-identical; its former replay-pending
note describes the state at that checkpoint.

- Source: `macro15_hatchless_plate.py`, Git blob
  `7f6f12c15b25e71b1beef0ba19bd235fedd0688f`, SHA-256
  `8944f43bbd51a394ae88cf6d191b15d5fe6eed7f30c4b23a1f26005f149f1278`.
- CadQuery 2.7.0 / cadquery-ocp 7.8.1.1.post1. One bounded operation
  sequence: boss fuse, recess cut, own-recess common, rebuilt-minus-original
  cut, original-minus-rebuilt cut. All five completed with no warnings,
  errors or alarms, unchanged default fuzzy value (10^{-7}) mm, and
  non-destructive mode throughout. Both directional differences and the
  recess residual had zero material solids, contact leaves and volume.
- Both actual closed single-solid BReps have exactly equal bounds
  `[-59, -91, -2, 57, 57, 3.5]` mm and native volume
  34455.93057008088 mm³. Independent readback confirmed their complete
  24,173-byte contents are identical, SHA-256
  `6647a99fd10a800a50f06a88415191b1431e2ee5e30d01a8d280509dff91921d`.
- Native-equivalence receipt SHA-256:
  `67edc77dc31cee4a5d6f1bd57ac08a1ac07d8f8b7eacb7febde955e45dd4e530`.
  Original static proof SHA-256:
  `e7288e7af00d1e19c423c434008bdac2401a135cab904d4fde98f5a292bcf081`.

This verifies the exact source-generated plate against the prior local native
engineering plate. It does **not** rebuild or alter the case, add integral
marking, establish torque/stiffness, anti-rattle, service withdrawal, tilt fit,
support-free printing, or grant physical/release qualification. The original
proof records and native comparison remain the authority; this is a
source-only evidence note, not an artifact distribution or canonical registry
transaction. No part number or revision is selected.

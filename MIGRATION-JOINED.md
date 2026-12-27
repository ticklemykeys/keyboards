# Joined keyboard family — source generator migration

Exact 23-file native source closure imported from upstream `7d41bfa1a30cb1c0920a73f3ab609a0f640efb90`. Presets original42, wide36, narrow36, extended54; compact is a separate generator and not yet imported. Full source-native family proof entry point and modules preserve original relative paths and intentional V9a marker. No output artifacts or private CAD were moved. The historical thumb-cleanup script's example CLI requires archived upstream proof inputs, not included; its source functions used by the family entrypoint are included.

The staging smoke checks the four authored layout counts/unique key centers and runs the original narrow36 *preparation* (actual native stock, seams, wells, rims, V9a tools). It deliberately does not claim full lower-cut, independent delivered STEP, current hardware/wiring, or print release. Existing upstream engineering review RED for compact/narrow right STEP remains open; migration must not hide it. Original full-source generator is available here for engineering continuation.

- `cad/v22/dec26-joined-family-full-source-ci/README.md`: `79df31641a9a6a0b487a194a334e80a7a9831b8f`
- `cad/v22/dec26-joined-family-full-source-ci/audit_raw_stl.py`: `336df54aa9029ce9736aea76ff7dfc27629074a5`
- `cad/v22/dec26-joined-family-full-source-ci/cap_well_round.py`: `741df13f3b3e7cbc5923d1b447afe4fd1689000e`
- `cad/v22/dec26-joined-family-full-source-ci/case_outer.py`: `8a7497916971fbcae16a5a0d852fef599fadf363`
- `cad/v22/dec26-joined-family-full-source-ci/family.py`: `4e4e2783da942fafb6c828feaeef2f41244c21c0`
- `cad/v22/dec26-joined-family-full-source-ci/family_proof.py`: `d16b295dcef627ef5dba3f082d9ba62e14f11c2e`
- `cad/v22/dec26-joined-family-full-source-ci/family_rim.py`: `d9e18aa9f9e6ab1183294e8838ba054a15b64fdc`
- `cad/v22/dec26-joined-family-full-source-ci/joined_full_ci.py`: `693559b0dfd126b450e2b119a9b8f34b4d3f14e1`
- `cad/v22/dec26-joined-family-full-source-ci/layout_exact.py`: `2c06c6daef03d4635fbb85d3e6b5a3937b15d140`
- `cad/v22/dec26-joined-family-full-source-ci/lower_v9/assemble_negative_v9.py`: `9652781a81be7ae435d32bcf4072916f1b3fd830`
- `cad/v22/dec26-joined-family-full-source-ci/lower_v9/pin_tools.py`: `35f1a713446e9b16a75bef5183c1a9dfb5e0b4f3`
- `cad/v22/dec26-joined-family-full-source-ci/lower_v9/rail_web_v9.py`: `6b70a1cb4c3a0078c16f9f8c02a88d7fef389ab8`
- `cad/v22/dec26-joined-family-full-source-ci/lower_v9/seat_upper.py`: `9905bb7ccf527f3a49b8f617766e242e0bacf38c`
- `cad/v22/dec26-joined-family-full-source-ci/lower_v9/serial_ops.py`: `a5fccfb5b9729f5ddbb10a993c03f3c467d5a4c4`
- `cad/v22/dec26-joined-family-full-source-ci/lower_v9/socket_base.py`: `2c27827077870da1dfb14637fd97d99327e2380b`
- `cad/v22/dec26-joined-family-full-source-ci/lower_v9/socket_junctions_v5.py`: `c7f4058bc92138b6ce7b8c451b8040b2dde0fc05`
- `cad/v22/dec26-joined-family-full-source-ci/lower_v9/socket_profile.py`: `a050a0fa792b3e3c3f5974fcb82badecb844bcc0`
- `cad/v22/dec26-joined-family-full-source-ci/lower_v9/wire_exit.py`: `e93d50f856a1f813ea4af8b11fb8fc4b69c778bb`
- `cad/v22/dec26-joined-family-full-source-ci/print_geometry.py`: `91057cad677da136810fbbf1710a3e3f2bd7b927`
- `cad/v22/dec26-joined-family-full-source-ci/seam_native.py`: `008d50df1d1639666997015a70c99ce9c7b8f00a`
- `cad/v22/dec26-joined-family-full-source-ci/seat_upper.py`: `f5acd92f67a51a7d7017a534e99c575b1a620b15`
- `cad/v22/dec26-joined-family-full-source-ci/split_stock.py`: `81de8c87b876550002d61179937fbea7fe9f52ab`
- `cad/v22/dec26-joined-family-full-source-ci/thumb_cleanup.py`: `0634572e035f0bcc7203684a6a111a65d9472f4e`

# Native V9a MX cutter — migration tranche

Exact source-only working native MX negative components from upstream `7d41bfa1a30cb1c0920a73f3ab609a0f640efb90`. Original V9a cutter and intentional 0.05 mm marker are retained unchanged. No original/donor STEP or generated binary geometry is transferred. Staging CI executes the original current source with the existing pinned runtime requirements, verifies actual native positive one-solid validity and independently audits the untouched raw tessellation. No complete product or manufacturing release. The original complete reference/fixture comparison and physical evidence remain distinct in upstream history.

- `cad/v22/dec25-swarm/case-full-42/lower-v9a/assemble_negative_v9.py`: `9652781a81be7ae435d32bcf4072916f1b3fd830`
- `cad/v22/dec25-swarm/case-full-42/lower-v9a/audit_raw_stl.py`: `336df54aa9029ce9736aea76ff7dfc27629074a5`
- `cad/v22/dec25-swarm/case-full-42/lower-v9a/pin_tools.py`: `35f1a713446e9b16a75bef5183c1a9dfb5e0b4f3`
- `cad/v22/dec25-swarm/case-full-42/lower-v9a/rail_web_v9.py`: `6b70a1cb4c3a0078c16f9f8c02a88d7fef389ab8`
- `cad/v22/dec25-swarm/case-full-42/lower-v9a/seat_upper.py`: `9905bb7ccf527f3a49b8f617766e242e0bacf38c`
- `cad/v22/dec25-swarm/case-full-42/lower-v9a/serial_ops.py`: `a5fccfb5b9729f5ddbb10a993c03f3c467d5a4c4`
- `cad/v22/dec25-swarm/case-full-42/lower-v9a/socket_base.py`: `2c27827077870da1dfb14637fd97d99327e2380b`
- `cad/v22/dec25-swarm/case-full-42/lower-v9a/socket_junctions_v5.py`: `c7f4058bc92138b6ce7b8c451b8040b2dde0fc05`
- `cad/v22/dec25-swarm/case-full-42/lower-v9a/socket_profile.py`: `a050a0fa792b3e3c3f5974fcb82badecb844bcc0`
- `cad/v22/dec25-swarm/case-full-42/lower-v9a/wire_exit.py`: `e93d50f856a1f813ea4af8b11fb8fc4b69c778bb`

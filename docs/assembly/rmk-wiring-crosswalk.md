# RMK handwiring quick reference: 42-key, Wyatt Macro15 and SAM Rev 1

Source-pinned electrical crosswalk, not a production-certified harness. Firmware main commit `cc3cbf5afe8882e3327595b1a185615b19165164`; CAD main `2b5417b44b8065dd610d82d55d6beb96600059aa`. Physical continuity of each actual keyboard, clone PCB header identity, battery/charging circuit and final mechanical wire routing remain to be checked. Do not use this guide to rewire a working board unnecessarily.

## Visual one-wire reference sheets

Each source-derived SVG shows the top and mirrored underside, numbered/color-coded rows and columns, individual wire order, GPIO names and diode orientation. These are printable electrical schematics, not scale case or harness drawings.

- [Shortblock / PortaJohn 42-key diagram](diagrams/42-key.svg)
- [Wyatt Macro15 diagram](diagrams/wyatt-macro15.svg) (use this electrical reference instead of the old calibration shield wiring)
- [TMK SAM Rev 1 diagram](diagrams/tmk-sam-rev1.svg) (21 intended positions; verify actual keyboard)
- [Machine-readable matrix reference](diagrams/matrix-reference.json) contains the exact source commit/blob for each matrix, occupied coordinates and wire sequence. Per-wire cells are derived from the corresponding row/column net; underneath view reverses columns only. No guessed PCB footprints, harness leads or battery pin labels.

### Regenerate / verify the reference sheets

The dependency-free [generator](diagrams/generate.mjs) reads the exact pinned firmware and original ZMK-overlay blobs from an existing local clone of `WaylonWalker/rmk-config-42block`. It does not fetch or modify that clone. With Node.js installed, verify all three SVGs and the JSON byte-for-byte from the keyboards repository root:

```sh
node docs/assembly/diagrams/generate.mjs --firmware-repo /path/to/rmk-config-42block --check
```

Omit `--check` to regenerate the four assets. If the clone lacks the pinned commit, fetch that commit explicitly in the firmware repo first. New firmware revisions must update the generator's exact source/blob pins and review the resulting electrical mapping and diagrams together; do not hand-edit generated SVG or JSON. The check verifies the source contract and deterministic artwork, not physical hardware.

## Before soldering

1. Disconnect USB and battery; remove the controller from the harness if removable. Verify controller GPIO pad names against the actual PCB documentation, not bare-chip pin numbers or clone silkscreen alone.
2. Face the keyboard as you type. R0 is the rear/top key row; increasing R moves toward the palm. C0 is on your left; increasing C moves toward your right. Put a temporary R0/C0 mark on the actual part. To work underneath, flip **left-to-right, keeping rear edge up**; columns now appear in reverse order. Do not renumber them.
3. A switch plus its diode is one series path. All three RMK targets below use `row2col=false` and require forward conduction **column to row**:

       Cn ─ switch ─ diode ANODE (unbanded) ─ diode CATHODE (banded) ─ Rn

   Switch position in this series path can be exchanged, diode direction cannot. Verify diode type and switch terminal on an actual unpowered sample. Neither free diode anode nor switch terminal may accidentally bridge another net. No matrix net is a battery/ground wire.

## 42-key Shortblock / PortaJohn

[Current firmware matrix and physical map](https://github.com/WaylonWalker/rmk-config-42block/blob/cc3cbf5afe8882e3327595b1a185615b19165164/keyboard.toml) and [original overlay](https://github.com/WaylonWalker/rmk-config-42block/blob/cc3cbf5afe8882e3327595b1a185615b19165164/source/42block.overlay) agree exactly. The [named build generator](https://github.com/WaylonWalker/rmk-config-42block/blob/cc3cbf5afe8882e3327595b1a185615b19165164/scripts/variant.py) confirms Shortblock and PortaJohn only change identity, not wiring. This is one controller/one electrical matrix across the body sections, not two independent wireless halves. Use the existing [42-key handwiring guide](https://github.com/WaylonWalker/zmk-config-42block/blob/bf9752d5bef156a7949d22b23ef2f683c586fcc8/HANDWIRING_GUIDE.md) for the full mirrored diagram and conventional Pro Micro labels. It has the identical GPIO mapping. Do not use the Ironhorse reversed transform for Shortblock. For that separate experimental target, see the [Ironhorse standalone raw-column crosswalk](ironhorse-standalone-wiring.md), which preserves the GPIO arrays but reverses the logical/visual column order; it does not include View.

Typing-side position map (schematic; actual curves, thumb gaps and rotations are in the CAD-derived firmware layout):

       R0  C0  C1  C2  C3  C4  C5 | C6  C7  C8  C9  C10 C11
       R1  C0  C1  C2  C3  C4  C5 | C6  C7  C8  C9  C10 C11
       R2  C0  C1  C2  C3  C4  C5 | C6  C7  C8  C9  C10 C11
       R3              C3  C4  C5 | C6  C7  C8

One wire per net, in this order:

| Step | Net | nRF GPIO | Switch/diode sites |
|---:|---|---|---|
| 1 | R0 | P0.10 | 12 cathodes |
| 2 | R1 | P0.09 | 12 cathodes |
| 3 | R2 | P1.04 | 12 cathodes |
| 4 | R3 | P1.06 | 6 cathodes, C3–8 only |
| 5 | C0 | P1.11 | R0–2 |
| 6 | C1 | P1.13 | R0–2 |
| 7 | C2 | P1.15 | R0–2 |
| 8 | C3 | P0.02 | R0–3 |
| 9 | C4 | P0.29 | R0–3 |
| 10 | C5 | P0.31 | R0–3 |
| 11 | C6 | P0.17 | R0–3 |
| 12 | C7 | P0.20 | R0–3 |
| 13 | C8 | P0.22 | R0–3 |
| 14 | C9 | P0.24 | R0–2 |
| 15 | C10 | P1.00 | R0–2 |
| 16 | C11 | P0.11 | R0–2 |

42 switches, 42 diodes, 16 independent nets. Leave R3/C0–2 and R3/C9–11 unpopulated. A detachable left/right body harness needs six local column nets each if the controller is on the center section, **plus whatever row net connections cross that particular physical seam**. Source establishes four shared rows; it does not establish that each seam needs only six contacts. Mechanical boundaries and common row wiring determine the actual cut set. The [old physical grouping](https://github.com/WaylonWalker/zmk-config-42block/blob/bf9752d5bef156a7949d22b23ef2f683c586fcc8/cad/keyboards/layout/physical-matrix-v7.json) explicitly is not a firmware netlist.

## Wyatt Macro15 (3×5, 15 switches)

[Current variant](https://github.com/WaylonWalker/rmk-config-42block/blob/cc3cbf5afe8882e3327595b1a185615b19165164/variants/wyatt-macro15.toml), [original GPIO overlay](https://github.com/WaylonWalker/rmk-config-42block/blob/cc3cbf5afe8882e3327595b1a185615b19165164/source/wyatt-macro15.overlay) and [source validation](https://github.com/WaylonWalker/rmk-config-42block/blob/cc3cbf5afe8882e3327595b1a185615b19165164/scripts/validate_macro15.py) agree; the original overlay is col2row with active-high outputs.

       R0 rear    C0 C1 C2 C3 C4
       R1         C0 C1 C2 C3 C4
       R2 palm    C0 C1 C2 C3 C4

Default tap behavior is Escape/Q/W/layer-toggle/Backspace; Shift/A/S/D/F; Ctrl/Z/X/C/Space. The layer-toggle key need not emit a character; use a matrix test/diagnostic instead of typing text as the only check.

| Step | Net | nRF GPIO | Sites |
|---:|---|---|---|
| 1 | R0 | P1.06 | 5 cathodes |
| 2 | R1 | P1.04 | 5 cathodes |
| 3 | R2 | P0.11 | 5 cathodes |
| 4 | C0 | P0.09 | R0–2 |
| 5 | C1 | P0.10 | R0–2 |
| 6 | C2 | P1.11 | R0–2 |
| 7 | C3 | P1.13 | R0–2 |
| 8 | C4 | P1.15 | R0–2 |

**Important mismatch:** the [historical Macro15 CAD wiring guide](https://github.com/WaylonWalker/zmk-config-42block/blob/bf9752d5bef156a7949d22b23ef2f683c586fcc8/cad/v22/dec26-macro15-wire-guide/GUIDE.md) was a different proposed calibration shield. Its three row wires P0.10/P0.09/P1.04 are ordered **front to rear**; its column wires P0.17/P0.20/P0.22/P0.24/P1.00 do not match Wyatt at all. Its lovely one-wire diagrams are useful examples of mechanical technique, not Wyatt pin directions or cut lengths. Use this table when repairing the existing Wyatt board. Do not swap firmware/build targets based on the similar 3×5 visible layout. Before making a new printed harness, regenerate actual endpoint routes against the correct firmware matrix and check clearance, wire lengths and stationary tail locations. No such regenerated route has been approved here.

## TMK SAM Rev 1 (21 intended switch positions)

[Current variant](https://github.com/WaylonWalker/rmk-config-42block/blob/cc3cbf5afe8882e3327595b1a185615b19165164/variants/tmk-sam.toml), [original overlay](https://github.com/WaylonWalker/rmk-config-42block/blob/cc3cbf5afe8882e3327595b1a185615b19165164/source/tmk-sam.overlay), [source audit](https://github.com/WaylonWalker/rmk-config-42block/blob/cc3cbf5afe8882e3327595b1a185615b19165164/source/tmk-sam-port-audit.json) and [validator](https://github.com/WaylonWalker/rmk-config-42block/blob/cc3cbf5afe8882e3327595b1a185615b19165164/scripts/validate_tmk_sam.py) establish intended coordinates. Source ZMK calls its scanner row2col, but drove active-low rows with columns pulled up; therefore physical diode conduction is **column to row**. The pinned RMK uses active-high columns/pulldown rows, `row2col=false`, preserving physical diode polarity. Do not reverse diodes solely because the setting name changed.

       R0 rear    C0 C1 C2 C3 C4 C5
       R1         C0 C1 C2 C3 C4 C5
       R2         C0 C1 C2 C3 C4 C5
       R3 thumb            C3 C4 C5

Firmware geometry source describes 19 mm ortholinear key pitch and three +11° thumb centers, left to right R3C3/C4/C5. Source UI Space width 1.5u is not a verified keycap dimension, and actual physical population is unverified. The 21-position map is *not* an 18-key 3×5-plus-thumbs model. If the actual sample has 18 keys or a different thumb layout, stop and establish actual socket population and matrix before soldering or flashing. This board is Rev 1; do not infer a new layout from marketing name.

| Step | Net | nRF GPIO | Sites |
|---:|---|---|---|
| 1 | R0 | P0.10 | 6 cathodes |
| 2 | R1 | P0.09 | 6 cathodes |
| 3 | R2 | P1.04 | 6 cathodes |
| 4 | R3 | P1.06 | 3 cathodes, C3–5 |
| 5 | C0 | P1.11 | R0–2 |
| 6 | C1 | P1.13 | R0–2 |
| 7 | C2 | P1.15 | R0–2 |
| 8 | C3 | P0.02 | R0–3 |
| 9 | C4 | P0.29 | R0–3 |
| 10 | C5 | P0.31 | R0–3 |

## One-wire checklist; repeat each row/column step

- Label both ends of the conductor. Dry-fit socket, diode and wire; keep service slack and solder outside moving controller path, and insulate crossings. Complete one row or column at a time, then test with controller disconnected.
- On a passive harness with all switches open, check uninterrupted end-to-end continuity of each intended individual net and no cross-net continuity. In diode mode, red probe on Cn, black probe on Rn, press only the corresponding switch; expect a forward diode reading. Reverse probes and verify blocking; release the switch and verify no path. Repeat every populated position; deliberate empty positions must remain open. Never apply a meter's test current to a powered board. A continuity beep alone does not prove diode direction.
- Record board identity, physical top-view coordinate, expected GPIO, observed pad/connector pin, forward/reverse result and pass/fail. If an entire column fails, inspect that one common conductor and its connector/PCB pad before altering firmware. If one key fails, check its individual switch, diode and two solder joints first.
- With battery still disconnected, connect only the verified controller and USB. Check the correct firmware target and all matrix positions in a non-destructive diagnostic. Live keymaps can change output while coordinates remain fixed; distinguish firmware layout mismatch from a failed conductor. Check no wire pinches, board slides without pulling wires and closed cover leaves USB and service clearance.

## Power, battery, reset are separate

See the [conceptual power/reset wiring sheet and checklist](power-reset-reference.md). It is a separate controller reference with conditional battery/switch and reset paths, not a clone pinout or pack specification.

Do not use a guessed pack plug, lead color, RAW/VCC or controller pin name as a battery specification. The genuine [nice!nano getting-started guide](https://nicekeyboards.com/docs/nice-nano/getting-started/) prohibits sockets/post headers on battery pads B+/B−. Keep any supported dedicated polarized battery arrangement separate from matrix connectors. The actual clone, charging circuit, pack voltage/chemistry, plug identity and polarity must be established first. Never short or solder live cells or foil tabs. Battery connection is last, after independent electrical confirmation. Only a verified normally-open reset switch closes verified RST to GND; do not guess a momentary reset pad. With USB and battery removed, test the switch opens/releases and that the power switch isolated continuity matches ON/OFF. No PCB-specific battery/current rating claimed.

Source-only guide. Revisions or newly measured pin mappings must update the firmware/CAD crosswalk rather than silently reusing old route geometry. No physical installation or firmware modification performed.

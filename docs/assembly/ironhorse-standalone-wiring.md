# Ironhorse standalone — RMK electrical transform

**Engineering reference only.** The exact published experimental [Ironhorse firmware source](https://github.com/WaylonWalker/rmk-config-42block/tree/9ca386e2621d68d08f4c95d253207379e59290c4) is structurally compiled/checksummed, not a verified installed harness or production firmware. No dimensioned Ironhorse case/layout source exists in this baseline, and the actual installed wiring, controller clone and physical switch population must be checked.

Do not apply the normal Shortblock/PortaJohn typing-side column order to Ironhorse. The [named RMK build generator](https://github.com/WaylonWalker/rmk-config-42block/blob/9ca386e2621d68d08f4c95d253207379e59290c4/scripts/variant.py) uses the identical 42-key electrical pin arrays but reverses the visual/logical column transform. It maps the first 42 [original Ironhorse transform cells](https://github.com/WaylonWalker/rmk-config-42block/blob/9ca386e2621d68d08f4c95d253207379e59290c4/source/ironhorse_view_transform.dtsi) by `raw_c = 11 − logical_c`, keeping row unchanged. In the source, the [Ironhorse overlay](https://github.com/WaylonWalker/rmk-config-42block/blob/9ca386e2621d68d08f4c95d253207379e59290c4/source/ironhorse.overlay) includes the [42block GPIO overlay](https://github.com/WaylonWalker/rmk-config-42block/blob/9ca386e2621d68d08f4c95d253207379e59290c4/source/42block.overlay).

## Position map: raw electrical nets, schematic only

Typing view, rear edge up, reading left to right. The C numbers here are *raw GPIO-column net indices*, not keycap labels.

```
R0  C11 C10 C9  C8  C7  C6 | C5  C4  C3  C2  C1  C0
R1  C11 C10 C9  C8  C7  C6 | C5  C4  C3  C2  C1  C0
R2  C11 C10 C9  C8  C7  C6 | C5  C4  C3  C2  C1  C0
R3              C8  C7  C6 | C5  C4  C3
```

Solder-side view: flip **left-to-right**, keeping the rear edge up. Raw indices appear in the opposite visual sequence only; the nets do not change.

```
R0  C0  C1  C2  C3  C4  C5 | C6  C7  C8  C9  C10 C11
R1  C0  C1  C2  C3  C4  C5 | C6  C7  C8  C9  C10 C11
R2  C0  C1  C2  C3  C4  C5 | C6  C7  C8  C9  C10 C11
R3              C3  C4  C5 | C6  C7  C8
```

Use actual switch and loom measurements to locate these cells; schematic spacers/rows do not represent a CAD outline or wire-cut lengths. Three rows of 12 and one row of six, unique 42 occupied coordinates; raw R3/C0–2 and R3/C9–11 are absent.

## GPIO and diode: unchanged

The 16 raw GPIO nets, wire-order table and column-to-row diode orientation are **exactly the same** as [the 42-key source net table](rmk-wiring-crosswalk.md#42-key-shortblock--portajohn). Do not reverse GPIO numbers or diode polarity because the logical visual transform is reversed.

The pinned RMK [base config](https://github.com/WaylonWalker/rmk-config-42block/blob/9ca386e2621d68d08f4c95d253207379e59290c4/keyboard.toml) uses `row2col=false`: column net → switch → diode unbanded anode → banded cathode → row net. With the controller removed where possible, USB and battery disconnected, label both ends of each conductor by raw net, verify isolated continuity and each occupied switch in diode mode (red probe on C, black on R, press, then reverse and release), and ensure no adjacent shorts. Only after the actual GPIO pads/controller are independently identified, test USB alone; see the [separate conditional power/reset checklist](power-reset-reference.md). Do not use the ordinary visual grid alone to determine a raw net.

The generator translates the physical W/P Rynk challenge from base logical (0,2)/(0,10) to raw (0,9)/(0,1). These are source coordinates, not a guarantee about a real installed keycap or switch. Keep an independently verified original recovery image and confirmed bootloader.

## Standalone does not include View

The original ZMK transform has 51 positions: the first 42 central cells and nine additional View positions at logical row 0, columns 12–20. The experimental RMK Ironhorse standalone build deliberately takes only the 42 central entries, asserts no split configuration and preserves ten host profiles. Do not wire the View signals into this 4×12 target, use the old 51-cell transform as a standalone RMK physical layout, or conclude View support is present simply from the Ironhorse name. Treat optional View as a separate future firmware and physical integration task.

Published source pin `9ca386e2621d68d08f4c95d253207379e59290c4`; original transform blob `32985f7a27a0cd4843f956403f9de61fd74c8847`; base GPIO overlay `8376a4e015bd78a3668ccc40871fa37ade9bd77a`; generator `5910ef3a7558f285f9a5e7705f7606e08998daba`. No new firmware, generated drawing or physical qualification.

# Power, battery and reset — separate from the switch matrix

[Printable conceptual wiring sheet](diagrams/power-reset-reference.svg). This is a controller-level concept, not the pinout of a particular clone or a certified battery circuit. No photos, generated device proof, pack specification or mating plug dimensions are implied.

## Three independent connections

- **USB first.** Leave the battery disconnected; verify the exact board and bootloader, load the correct firmware, test every switch and confirm the USB connector is accessible. A battery disconnect switch does not necessarily remove USB power. Remove both USB and battery before service.
- **Battery.** The conceptual path is verified pack positive → approved battery disconnect → verified controller B+; verified pack negative → verified controller B−. The switch depiction is an example of an approved positive-path disconnect, not a universally correct circuit. The actual board/charging schematic must establish the battery and switch path, including charge behavior when the switch is OFF. A physical switch between battery and controller is separate from a firmware USB/BLE output setting.
- **Reset.** If the identified board's documentation confirms an RST-to-GND reset, use a normally-open momentary switch: open when released, closed only when pressed. The genuine nice!nano documentation confirms a two-tap physical reset can enter its UF2 bootloader. A clone may have different pads, bootloader, behavior or recovery procedure. Do not short unknown pads.

## Genuine nice!nano constraints, not clone assumptions

The manufacturer recommends USB testing before attaching the pack, explicitly excludes its B+ and B− pads from post-header/socket installation, and warns that physically identical-looking JST connectors can be wired in opposite polarity. It recommends a board-supported battery disconnect or separate removable battery connector rather than making a permanently hardwired battery the default. The manufacturer also warns about sharp pins protruding underneath a controller near a pouch cell. See [getting started](https://nicekeyboards.com/docs/nice-nano/getting-started/), [controller and battery connection guidance](https://nicekeyboards.com/docs/nice-nano/) and [revision-specific pinout/schematic](https://nicekeyboards.com/docs/nice-nano/pinout-schematic/).

Do not transfer any genuine-board pinout, permitted alternate supply pad, charger setting or battery specification to an unverified nice!nano-compatible clone. Do not treat RAW/VCC/GND labels, connector shell, red/black leads, seller photos or mating plug fit as proof of polarity or charging compatibility. Do not install sockets on genuine B± pads. No battery rating is specified by this guide.

## RMK is not a battery engineering specification

The [pinned RMK README](https://github.com/WaylonWalker/rmk-config-42block/blob/cc3cbf5afe8882e3327595b1a185615b19165164/README.md) assumes an Adafruit-compatible UF2 bootloader and explicitly does not guess a battery ADC connection or charging circuitry. The three [matrix targets](rmk-wiring-crosswalk.md) establish electrical scan positions, not pack data. A USB/BLE output preference, BLE connection or battery indicator does not establish that charging, current or power switching is safe. Physical reset is separate from keymap bootloader actions.

## Before battery connection or controller removal

1. Identify the exact controller manufacturer, model and PCB revision; obtain the applicable schematic and battery/charging instructions. Record the approved pack chemistry, specification and compatibility from the actual board and pack documentation (not from this guide). If charger compatibility cannot be verified, keep the battery disconnected.
2. Remove USB and disconnect the pack. With the switches and harness electrically isolated from the controller and pack, check reset switch continuity (normally open, closed while pressed) and battery switch continuity (closed in intended ON, open in OFF). Check intended harness conductors end to end, isolated adjacent nets not shorted. Never put a meter in resistance/continuity mode across live battery terminals or charger, and do not bridge battery contacts with probes.
3. Confirm the two actual connector mating contact assignments and actual polarity from reliable documentation and an appropriate safely conducted verification; a shell or wire color is not proof. If the polarity is unclear or safe measurement access is unavailable, stop. A removable battery connector must not be interchangeable with a matrix connection. Do not connect battery packs together or transfer battery power through these keyboard matrix links.
4. Fit and remove the unpowered controller without stressing its USB shell, wiring, pads or battery connector. Verify lead length/slack, strain relief, wire OD and bend clearance with the actual pack and its connector, cover and switch. Check no wire can be pinched and no protruding contact or sharp fastener can puncture the pack. Do not solder a live pack or its cell foil tabs.
5. Initially use USB alone with the verified firmware and test all key matrix positions. Only then connect the verified, compatible battery arrangement. If any step fails, stop and resolve the actual hardware facts; the conceptual drawing is not permission to proceed.

**Missing measurements for a production harness:** actual controller identification and schematic, verified battery connector/contact assignments and polarity, pack/charger compatibility, switch type and terminals, wire OD and free service motion, physical USB/access and cover clearance. The prior CAD witness for battery wire routes is mechanical only; this guide makes no claims about charging, physical fit or endurance.

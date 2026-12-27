# Purchased part visuals

Native parametric render-only references for the matching purchased parts. None is a case cutter, a purchase specification, a tolerance gauge, printable substitute hardware, or proof of assembled fit.

## Battery

`battery_reference.build()` returns seven named native solids with material labels: foil pouch, taped terminal exit, separately modeled red and black leads, keyed housing and two representative contacts. The standalone reference passed a native validity check for seven closed individual components; that does not validate an installed battery.

Measured external pack dimensions: 29.92 × 43.50 × 6.46 mm; observed marking EEMB LP653042, 3.7 V, 820 mAh. The 78.04 mm extended caliper span includes the connector and is **not** a lead-length or installed routing specification. Coordinate floor Z=.35 mm is a local modeling datum. Small apparent details, tape shape, lead diameter, bend and connector housing/pitch are explicit visual estimates. Connector identity, exact pitch, mating, polarity and strain-relief rating are unverified.

Use this detailed reference for matching battery renders, preserving each component/material. The model's free lead pose is not an installed wire path. Show it detached or explicitly label it illustrative until the actual lead route is established. In installed previews, place rigid parts using their verified positions, and sweep a separate route matching actual available reach and geometry. Keep the existing conservative battery and connector collision envelopes unchanged; never hide or erase collisions to make a render work.

## M4 fasteners

`fasteners.screw(detailed=True)` specifies a nominal M4×8 socket cap screw with 7 mm head diameter, 4 mm head height, 3 mm AF blind hex socket, 2 mm socket depth and 0.7 mm pitch. Chamfer, minor diameter and swept thread profile are illustrative; no gauged thread or exact batch dimension is claimed. `detailed=False` keeps the actual head/socket geometry with a smooth shaft for economical previews. Reuse a verified native tessellation per physical specification for all matching screws, with actual installation axis and under-head seating datum. Do not use either visual as a clearance tool.

Vendor dimensional references: [Würth exact M4×8 ISO 4762/DIN 912](https://eshop.wuerth.de/Hexagon-Socket-Head-Cap-Screw-ISO-4762-DIN-912-steel-88-plain-SCR-CYL-ISO4762-88-HS3-M4X8/00824%20%208.sku/en/US/EUR/), [Bossard dimension table](https://media.distrelec.com/Web/Downloads/_t/ds/1003763_eng_tds.pdf#page=1), and [Würth M4×8 pitch](https://eshop.wuerth.com.mt/cheese-head-screw-with-hexagon-socket-80). These are dimensional sources, not confirmation of a specific supplied fastener batch.

The existing owner-measured native insert source is retained unchanged. `measured_insert_visual()` is an observed Ø6.01 × 6.00 mm insert; the two principal dimensions are observed, not production tolerances. Other band diameters, knurl count/depth/twist, separator and bore relief are indicative. `short_insert_visual()` is a separate nominal Ø6.3 × 4 mm option with estimated features. Do not substitute one for the other. Select the actual joint BOM variant; never use either appearance positive as the pilot or acceptance envelope. The blind hex and threaded screw candidate remain separately qualified only after a native trial.

## Source use

Run from this directory: `python -B -m unittest -v test_reference_metadata`. The three tests check dimensions, scope, source syntax and distinct insert options without importing CAD or executing geometry. To import the legacy `measured_insert.py` or execute `build()`/fastener functions, use the project's matching native CadQuery/OCP runtime and a deliberate native review workflow. Do not run the legacy module's standalone exporter as a normal CI task. No automatic CAD exports, raw meshes or private images are included here.

Exact source SHA-256 for reproducibility:

- `battery_reference.py`: `330e4c920e1426baed64b762edf629079d20eb3f4f701874cbe9b45461f59ef9`
- `fasteners.py`: `6bc285adfc902c9a1acca36cd4d589f01a4eba787e85d59e1437a73e7148f14d`
- `measured_insert.py`: `4155c896b1b585a8757e08a0e3ed0e142469aa37e0c0811bfbbb3f40301cbf0e`

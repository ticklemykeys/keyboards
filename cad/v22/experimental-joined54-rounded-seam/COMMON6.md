# Experimental Joined54 common6 plate tools

This is an explicit opt-in source-only generator for a local positive plate boss and negative M4 screw recess. It neither applies a boolean to a plate or case nor generates a complete assembly or artifact. Existing legacy source defaults remain unchanged.

Use only the named front-center or rear profiles in common6_plate_profiles.py, with the matching source-specific stock and receiver architecture. The two profiles preserve the exact previously used source calls: 2 mm plate; seat z=2.35 mm; boss height=3.75 mm; top radius 4.25 mm at front/center or 4.40 mm rear; D7.5 head bore, D4.5 shaft bore, 0.4 mm entry chamfer. Nominal associated M4x8 screw, insert OD6.01 x 6 mm; nominal engagement 5.0 or 4.25 mm. The insert/engagement metadata does not generate a receiver or insert bore. The old nominal4mm mount plate cannot be converted by extending a body hole alone.

Example (unqualified native tools at XY origin, not an assembly):

    from common6_plate_profiles import make_common6_plate_tools
    boss, recess = make_common6_plate_tools("front-center")

The complete private experimental pair reused these same primitive source calls and passed bounded local signed and raw mesh checks, but the new small wrapper has not independently built geometry. Production source selection, complete plate/host integration and whole signed geometry, independent STEP/raw, fastening, physical fit/torque/strength, manufacturing and official part identification remain HOLD. No release permission. The two future optional mount centers are guards only, not additional cuts.

## Provenance and scope

Original TickleMyKeys plate-design source by Waylon Walker under the repository's existing CERN-OHL-S-2.0 notice (cad/LICENSE.md); existing third-party dependencies retain their licenses. No historical files overwritten.

The nine selected function/class fragments are exact source text from the archived station_source.py (SHA256 eac0349835785440e302bd7ad5970282fc727c7a32812f133fa43011a0174357) and plate_boss-original.py (SHA256 4d66a78d7dc0b5ff8c98b4c39c04acac0fce3176ed2e33963596db12e8d53d37); the latter matches historical broad plate boss source git blob a64153fb8c230ed5e843f87de0bdcea252c43954 in WaylonWalker/zmk-config-42block at bf9752d5bef156a7949d22b23ef2f683c586fcc8, cad/v22/dec26-broad-m4/plate_boss.py. The source fragments valid/norm/unit/vec/revolve/Boss/PlateRecess/plate_m4_recess come from station_source.py; positive comes from plate_boss-original.py. The explicit selector and wrapper are new source glue, not a change to historical geometry or default. The original full experiment called those same primitives in its frozen source/input driver, which is deliberately not copied here.

The existing rounded seam profile source stays separate and unchanged. The exact legacy full driver uses frozen generated operands and prior proof receipts, not a standalone source-only closure. This module is independent of those operands. Use compatible historical CadQuery 2.7.0/OCP 7.8.1.1.post1/NumPy 2.3.5, ordinary nonoptimized Python. No private media, generated proofs, or model artifacts are included.

## Source contract checks

    python -B -m unittest -v test_common6_plate_profiles

Tests are mocked calls only: both explicit profiles and exact historical primitive arguments, unknown profile rejection before generation. The source extraction was checked against exact archived fragments and syntax parsed. The opt-in tool function refuses optimized Python before any geometry call. No native geometry was regenerated or claimed in these tests.

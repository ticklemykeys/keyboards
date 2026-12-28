# Independent battery cavity roof (engineering source)

The extended cavity's rounded plan and its roof fillet are separate
parameters. On a convex plan corner, the flat-top radius is the plan
radius minus the roof fillet radius. R4/R4 collapses that corner to a
point; R4/R3.6 retains a finite R0.4 arc. This deliberate geometry
revision leaves the authored plan, lower extension and total height
unchanged, but changes the upper cavity. It is not numerically identical
to the historical cavity.

Use `extended_cavity_with_roof(Battery(), roof_radius=3.6)` from
`battery_roof_revision.py` to create the unpositioned native cutter.
The existing `battery.py`, `roof_native.py`, and compact hardware
pipeline remain unchanged; selecting this new tool is explicit.

From this hardware directory, run the quick parameter check with
`python -B -m unittest -v test_battery_roof_revision.ParameterTests`.
Run the isolated native corner regression with
`python -B -m unittest -v test_battery_roof_revision.NativeRoofTests`.

Before incorporating any revised cutter in a product, check native
clearance and retained walls/roof, matching access and hardware
interfaces, and direct raw mesh topology at the unchanged export
settings. These source/shape checks alone do not qualify a case, STL,
physical print, or manufacturing release.

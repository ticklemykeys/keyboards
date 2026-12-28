"""Independent native roof fillet for the extended battery cavity.

A convex round-plan corner retains radius (plan radius - roof radius)
at the flat roof. Matching radii collapse that corner to a point. Select
a strictly smaller roof radius to avoid this particular degeneracy.
This is a deliberate design revision, not a historical-equivalence claim
or a replacement for the pinned transverse-roof hardware build.
"""
import math

from battery import Battery, basic_chamber, extension_outline, valid, cq, V


def convex_cap_radius(plan_radius, roof_radius, available_depth):
    """Validate the intentionally nondegenerate roof parameter."""
    if not all(math.isfinite(v) for v in (plan_radius, roof_radius, available_depth)):
        raise ValueError("roof parameters must be finite")
    if not 0 < roof_radius < min(plan_radius, available_depth):
        raise ValueError("roof radius must be positive and less than plan radius and available depth")
    return plan_radius - roof_radius


def extended_cavity_with_roof(p=Battery(), *, roof_radius):
    """Generate a native extended cavity with an independent roof radius.

    The authored outline and lower extension connection are unchanged.
    For the standard plan R4, specify roof_radius=3.6 for a nominal R0.4
    convex top arc. Do not alter the edge selection, body placement, or
    mesh tolerances to compensate for a degenerate roof.
    """
    convex_cap_radius(p.radius, roof_radius, p.depth - p.extension_bottom)
    upper = valid(
        cq.Solid.extrudeLinear(
            extension_outline(p, p.extension_bottom),
            [],
            V(0, 0, p.depth - p.extension_bottom),
        ),
        "extended chamber",
    )
    edges = [
        e for e in upper.Edges()
        if abs(e.BoundingBox().zmin - p.depth) < 1e-6
        and abs(e.BoundingBox().zmax - p.depth) < 1e-6
    ]
    if not edges:
        raise ValueError("no native roof edges")
    upper = valid(upper.fillet(roof_radius, edges), "independent roof fillet")
    base = basic_chamber(p).intersect(
        cq.Solid.makeBox(
            p.width + 2,
            p.length + 2,
            p.extension_bottom + .05,
            V(-p.width / 2 - 1, -p.length / 2 - 1, 0),
        )
    )
    return valid(upper.fuse(base).clean(), "core and extension union")

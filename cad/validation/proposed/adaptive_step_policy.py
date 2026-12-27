"""Prospective single-solid STEP volume policy; no changes to historical step_check.

This module is deliberately opt-in and does not publish, write, heal, or release
geometry. Existing validator inspections supply topology/bounds and the frozen
reference physical tolerance. Integration eps is not a geometry tolerance.
"""
from dataclasses import dataclass
from math import isfinite

BOUNDS_MM = 1e-4
VOLUME_ABS_MM3 = 1e-3
VOLUME_REL = 1e-6
EPS_LADDER = (1e-8, 1e-10)
METHODS = ("gauss", "gk")


@dataclass(frozen=True)
class Measurement:
    method: str
    eps: float
    mass_mm3: float
    estimated_relative_error: float

    def checked(self, method, eps):
        if (
            self.method != method or self.eps != eps
            or not isfinite(self.mass_mm3) or self.mass_mm3 <= 0
            or not isfinite(self.estimated_relative_error)
            or self.estimated_relative_error < 0
            or not isfinite(self.mass_mm3 * self.estimated_relative_error)
        ):
            raise ValueError("invalid, failed, or mismatched quadrature measurement")
        return self

    def record(self):
        return {
            "method": self.method, "eps": self.eps,
            "mass_mm3": self.mass_mm3,
            "estimated_relative_error": self.estimated_relative_error,
        }


def _gate(inspection):
    """Same default one-solid/one-closed-shell gate; no model edits."""
    if not (
        inspection["passed"] is True and inspection["brep_valid"] is True
        and inspection["solid_count"] == 1
        and len(inspection["solids"]) == 1
        and inspection["solids"][0]["shells"] == 1
        and inspection["solids"][0]["nonclosed_shells"] == 0
        and not inspection["other_leaf_types"]
    ):
        return False
    bounds = inspection["bounds_mm"]
    solid = inspection["solids"][0]
    return (
        len(bounds) == 6 and all(isfinite(x) for x in bounds)
        and all(bounds[i] <= bounds[i+3] for i in range(3))
        and tuple(solid["bounds_mm"]) == tuple(bounds)
        and isfinite(inspection["volume_mm3"]) and inspection["volume_mm3"] > 0
        and solid["volume_mm3"] == inspection["volume_mm3"]
    )


def _margin(current, previous=None):
    """Conservative numerical screen, not a rigorous mathematical error bound."""
    spread = abs(current[0].mass_mm3 - current[1].mass_mm3)
    estimated = max(x.mass_mm3 * x.estimated_relative_error for x in current)
    refinement = 0 if previous is None else max(
        abs(x.mass_mm3 - y.mass_mm3) for x, y in zip(current, previous)
    )
    return spread + estimated + refinement


def audit_pair(reference, candidate, measure, on_record=None):
    """Evaluate immutable inspected shapes through a provided measurement one-shot.

    measure(side, method, eps) -> Measurement, side in ('reference','candidate').
    on_record(receipt) may persist each completed measurement and level; no
    fallback/retry on native failure. The physical limit is frozen *before* any
    adaptive measurements, using the exact original default reference formula.
    This is not Stage C, full equivalence, or release approval.
    """
    report = {
        "policy": "prospective-adaptive-step-volume-v1",
        "physical_tolerances": {
            "bounds_mm": BOUNDS_MM, "volume_abs_mm3": VOLUME_ABS_MM3,
            "volume_rel": VOLUME_REL,
        },
        "passed": False, "release": False, "stage_C": False,
        "geometry_equivalence": "not established",
        "levels": [], "measurements": [],
        "status": "inconclusive",
    }

    def save():
        if on_record is not None:
            on_record(report)

    try:
        if not (_gate(reference) and _gate(candidate)):
            report["status"] = "invalid_topology_or_bounds"
            save()
            return report

        rv, cv = reference["volume_mm3"], candidate["volume_mm3"]
        limit = max(VOLUME_ABS_MM3, VOLUME_REL * abs(rv))
        bounds = max(abs(a-b) for a,b in zip(reference["bounds_mm"], candidate["bounds_mm"]))
        report.update(
            frozen_volume_limit_mm3=limit, max_bounds_delta_mm=bounds,
            default_volume_delta_mm3=abs(rv-cv),
            default_volume_within_limit=abs(rv-cv) <= limit,
        )
        if not isfinite(bounds) or bounds > BOUNDS_MM:
            report["status"] = "bounds_RED"
            save()
            return report

        def once(side, eps):
            rows = []
            for method in METHODS:
                x = measure(side, method, eps).checked(method, eps)
                rows.append(x)
                report["measurements"].append({"side": side, **x.record()})
                save()
            return tuple(rows)

        previous = None
        for eps in EPS_LADDER:
            pairs = (once("reference", eps), once("candidate", eps))
            margins = [_margin(x, None if previous is None else previous[i])
                       for i, x in enumerate(pairs)]
            deltas = [abs(a.mass_mm3-b.mass_mm3) for a,b in zip(*pairs)]
            lower = max(0., min(deltas) - sum(margins))
            upper = max(deltas) + sum(margins)
            level = {
                "eps": eps, "method_deltas_mm3": deltas,
                "numerical_margin_estimates_mm3": margins,
                "screen_lower_mm3": lower, "screen_upper_mm3": upper,
                "frozen_volume_limit_mm3": limit,
            }
            if not all(isfinite(x) for x in [*margins, *deltas, lower, upper]):
                raise ValueError("numerical screen overflow")
            report["levels"].append(level)
            save()
            if upper <= limit:
                report.update(passed=True, status="adaptive_volume_screen_PASS")
                save()
                return report
            previous = pairs

        report["status"] = ("adaptive_volume_screen_RED" if lower > limit
                            else "adaptive_volume_screen_INCONCLUSIVE")
        save()
        return report
    except Exception as exc:
        report.update(passed=False, status="measurement_or_record_error",
                      failure=repr(exc))
        save()
        return report


def occt_measurement(solid_by_side):
    """Optional live adapter. No import until explicitly called; no writes.

    Caller provides immutable validated native TopoDS solids after unchanged
    default inspection and retains separately the exact byte/provenance receipt.
    """
    def measure(side, method, eps):
        from OCP.BRepGProp import BRepGProp
        from OCP.GProp import GProp_GProps

        solid = solid_by_side[side]
        props = GProp_GProps()
        if method == "gauss":
            error = BRepGProp.VolumeProperties_s(
                solid, props, Eps=eps, OnlyClosed=True, SkipShared=False
            )
        elif method == "gk":
            error = BRepGProp.VolumePropertiesGK_s(
                solid, props, Eps=eps, OnlyClosed=True, IsUseSpan=True,
                CGFlag=False, IFlag=False, SkipShared=False
            )
        else:
            raise ValueError("unrecognized method")
        return Measurement(method, eps, props.Mass(), error)
    return measure

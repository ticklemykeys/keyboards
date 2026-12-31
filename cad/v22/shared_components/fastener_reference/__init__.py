"""Opt-in source-locked fastener references. No case, BOM, or registry authority."""
import sys as _sys
# Reject optimized/native assert-stripping and ambiguous preloads at package entry.
if _sys.flags.optimize != 0 or not __debug__:
    raise RuntimeError("fastener reference requires non-optimized Python")
if __name__ != "fastener_reference":
    raise RuntimeError("unexpected fastener reference package origin")
if any(n in _sys.modules for n in (
    "fastener_reference.refs","fastener_reference.m4_shcs","fastener_reference.measured_insert",
    "m4_shcs","measured_insert")):
    raise RuntimeError("ambiguous/preloaded fastener reference modules")
from .refs import (
    verify_source_pins, NOMINAL_M4X8, MEASURED6, LEGACY4,
    nominal_screw_visual, nominal_screw_guard_parts,
    measured6_envelope, measured6_indicative_visual,
    screw_pose, measured6_pose, ReferenceOnlyError, insert_envelope,
)

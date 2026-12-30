"""Opt-in ARC_LOCAL_TRIAL source profile. No full native partition/export authorization."""
from __future__ import annotations
MODE="ARC_LOCAL_TRIAL"
SOURCE_SHA256="9c52a6dbad1279b1eaa0c3277f19af455740a2acb99f11f0debc7441943010e2"
BASE_SHA256="bad9b502a1a5f464267d5f37d8d94d3cb98b6d4c714bf09e1b5688f5f0572fd4"
LEGACY_AXIS_X=-35.005
LEGACY_GAP=.01
FULL_TOOL_Y=(-200.,200.)
STATION_AXES=((-165.,-93.),(165.,-93.),(-162.891461131602,86.),(162.891461131602,86.),(0.,-4.))
OPTIONAL_CENTER_STATIONS=((-45.005,30.),(-25.005,30.))
def plan():
    return {"seam_mode":MODE,"source_only":True,"status":"HOLD_FULL_NATIVE_PARTITION",
            "release_authorized":False,"native_export_authorized":False,
            "legacy_builder_sha256":BASE_SHA256,"exact_local_arc_source_sha256":SOURCE_SHA256,
            "profile":{"kind":"tangent circles and lines","axis_x_mm":LEGACY_AXIS_X,
                       "plate_thickness_mm":2.,"core_gap_mm":.20,"legacy_slit_mm":LEGACY_GAP,
                       "legacy_slit_physical_qualified":False,"lobe_radius_mm":2.,
                       "lobe_depth_mm":5.5,"centers_y_mm":[22.5,37.5],
                       "taper_y_mm":[[15.,18.],[42.,45.]],"full_tool_y_mm":FULL_TOOL_Y},
            "legacy_station_axes_unchanged":STATION_AXES,
            "optional_station_centers_xy_mm":OPTIONAL_CENTER_STATIONS,
            "optional_station_body_ownership":"both center body; no new mount openings or bosses",
            "optional_station_plate_ownership":["left","right"],
            "optional_6mm_inserts_qualified":False,
            "local_evidence":{"planar_partition":"PASS","closed_constant_extrusions":"PASS",
                              "complete_3d_signed_stock_and_immutable_gate":"HOLD",
                              "projected_guard_radius_mm":7.45,
                              "projected_guard_clearance_mm":[2.45,.3747166206396018]},
            "prior_cubic_profile":"HOLD_UNCHANGED",
            "next_gate":"explicit independent signed local 3D stock/guard and extraction proof; then actual full stock/legacy perimeter and native release checks"}
def require_full_partition():
    # Intentionally no bypass switch or output directory. A new reviewed change
    # must replace this gate after actual signed 3D qualification.
    raise RuntimeError("ARC_LOCAL_TRIAL is source-only; full partition/export held")
def full_gap_face_source():
    """Unexecuted candidate tool source, not called by builder or plan.

    Exact validated arc generator remains byte-identical. Extend only the two
    legacy straight ends from Y10/50 to -200/200; no second baseline through lobes.
    This is not approved native geometry or a full plate partition.
    """
    from pathlib import Path
    import hashlib
    import arc_seam as a
    if hashlib.sha256(Path(a.__file__).read_bytes()).hexdigest()!=SOURCE_SHA256:
        raise ValueError("trial source pin mismatch")
    lo,hi=FULL_TOOL_Y
    def side(s):
        x=s*LEGACY_GAP/2
        return [a.line((x,lo),(x,10)),*a.side(s),a.line((x,50),(x,hi))]
    return a.face_from(side(+1)+[a.line((.005,hi),(-.005,hi))]+side(-1)+[a.line((-.005,lo),(.005,lo))])

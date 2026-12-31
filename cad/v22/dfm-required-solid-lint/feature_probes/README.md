# Generic diagnostic experiments (not production lint)
These self-contained synthetic controls supplement the required-solid advisory.
Run `python probe_first_layer_excess.py` (Shapely 2.1.2) and `python probe_corners.py` (CadQuery 2.7.0).
They assert simple known synthetic controls, not printer qualification or an actual model.
* Signed excess: the conservative contracted planned capsule outside the expanded **full intended CAD section**, including designed holes. A correctly relieved lower section is not a fault; an outward shifted bead or hole-rim intrusion is detected. A future production rule intersects this result with declared critical clearance ROIs and reports the first layer index and pose, profile, model and G-code hashes. Actual elephant-foot needs measured squish/calibration, not this planned geometry.
* Corners: sampled unsigned normal discontinuity at three points of edges with two adjacent faces, on generic boxes, fillets and chamfers. CAD face-normal projection is suitable here for simple analytic faces; arbitrary trimmed/curved geometry needs matching shared-edge pcurves and adaptive samples. No general fillet radius or stress proof. Use declared ergonomic/load/datum regions and explicit exemptions; singular or ambiguous adjacency is UNKNOWN, never auto-fix.
Neither script consumes STL, G-code, or actual design files. Neither should gate release.

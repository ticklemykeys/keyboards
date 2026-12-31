"""Native first-layer section and synthetic contour controls, no actual G-code."""
import argparse, math, json, tempfile, zipfile
from pathlib import Path
import cadquery as cq
from shapely.geometry import LineString
from archive_probe import verify_source, actual_shape, polygonize

def evaluate(s):
    z=.10
    g=polygonize(s.intersect(cq.Face.makePlane(basePnt=(0,0,z))))
    p=max([g] if g.geom_type=="Polygon" else g.geoms,key=lambda q:q.area)
    a=list(p.exterior.coords)
    seg=max((LineString([u,v]) for u,v in zip(a,a[1:])),key=lambda x:x.length)
    assert seg.length>2
    mid=seg.interpolate(.5,normalized=True)
    # Candidate local exterior edge; not a declared hardware clearance.
    mask=mid.buffer(min(.4*seg.length,2.0),quad_segs=48)
    rows={}
    for name,offset in [('nominal',.21),('excess',.07)]:
        line=g.buffer(-offset,quad_segs=32).boundary.intersection(mask)
        assert not line.is_empty
        lower=line.buffer(.21-.05-1e-5,quad_segs=16)
        outer=g.buffer((.05+1e-5)/math.cos(math.pi/64),quad_segs=16)
        excess=lower.difference(outer).intersection(mask)
        assert (excess.area>.001)==(name=="excess")
        rows[name]={"robust_excess_mm2":excess.area,"cad_bbox_xy_mm":list(excess.bounds) if excess.area>1e-10 else None}
    return rows

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("archive",type=Path);ap.add_argument("source",type=Path);ap.add_argument("report",type=Path)
    a=ap.parse_args();assert not a.report.exists()
    with zipfile.ZipFile(a.archive) as ar,tempfile.TemporaryDirectory() as t:
        commit,_=verify_source(a.source.resolve(),ar,"center")
        shape,sha,proof=actual_shape(ar,"center",commit,Path(t))
        out=dict(manufacturing_release=False,actual_orca_evidence=False,physical_squish_measured=False,
            source_commit=commit,source_step_sha256=sha,source_digest=proof["source_digest"],cad_z_mm=.1,
            scope="actual native exterior section; synthetic bead offsets only",synthetic_controls=evaluate(shape))
        with a.report.open("x") as f:json.dump(out,f,indent=2);f.write("\n")
if __name__=="__main__":main()

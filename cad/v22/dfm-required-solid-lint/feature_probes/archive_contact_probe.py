"""Check source-declared contact void against archived right native geometry."""
import argparse, json, math, sys, tempfile, zipfile
from pathlib import Path
import cadquery as cq
from archive_probe import verify_source, actual_shape

def evaluate(s,src):
    sys.path.insert(0,str(src))
    from compact_full_ci import FAMILY
    from family import locations
    k=next(x for x in locations(FAMILY) if x["hand"]=="right" and x["source_id"]=="r2c4")
    sys.path.insert(0,str(src/"lower_v9"))
    from socket_junctions_v5 import build_pad,Junctions
    from pin_tools import Pins
    j=Junctions();p=Pins();theta=math.radians(k["rotation"]); c=math.cos(theta);d=math.sin(theta)
    world=lambda x,y,z:cq.Vector(k["x"]+x*c-y*d,k["y"]+x*d+y*c,z)
    rows=[]
    for name,x,y,direction in [('left',-3.81,2.54,-1),('right',2.54,5.08,1)]:
        pad=build_pad(x,y,direction); probes=[]
        for dx in [1.75,2.25,2.75,3.25,3.75,4.]:
            for dy in [-.5,0,.5]:
                u=x+direction*dx;v=y+dy;z=p.pin_bottom+j.contact_pad_height/2
                if not pad.isInside(cq.Vector(u,v,z)):continue
                state=[s.isInside(world(u,v,w)) for w in [2.50,2.60,2.70]]
                probes.append(dict(native_xyz_mm=world(u,v,z).toTuple(),material_at_z_2_5_2_6_2_7=state))
        assert len(probes)==18 and all(not q["material_at_z_2_5_2_6_2_7"][1] for q in probes)
        rows.append(dict(feature_id=f"right/{k['source_id']}/contact-{name}",source_z=[p.pin_bottom,p.pin_bottom+j.contact_pad_height],
                         intent="intentional contact relief void; merged cavity excluded as well",native_samples=probes))
    return rows

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("archive",type=Path);ap.add_argument("source",type=Path);ap.add_argument("report",type=Path)
    a=ap.parse_args();assert not a.report.exists()
    with zipfile.ZipFile(a.archive) as ar,tempfile.TemporaryDirectory() as t:
        commit,src=verify_source(a.source.resolve(),ar,"right")
        shape,sha,proof=actual_shape(ar,"right",commit,Path(t))
        out=dict(manufacturing_release=False,actual_orca_evidence=False,source_commit=commit,source_digest=proof["source_digest"],
            source_step_sha256=sha,source_scope="lower_v9/socket_junctions_v5.py:build_pad",native_contact_relief=evaluate(shape,src))
        with a.report.open("x") as f:json.dump(out,f,indent=2);f.write("\n")
if __name__=="__main__":main()

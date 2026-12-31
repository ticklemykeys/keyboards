"""Interoperate with exact source producer files; synthetic 3MF metadata only."""
import argparse, hashlib, json, subprocess, sys, tempfile, importlib.util
from copy import deepcopy
from pathlib import Path
from zipfile import ZipFile
import dfm_lint_merge as m
from test_dfm_lint_merge import case,env,refresh

def git_blob(path):
    data=Path(path).read_bytes()
    return hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()
def sha(data):return hashlib.sha256(data).hexdigest()
def rectangle(a,b,c,d):return [{"outer":[[a,b],[c,b],[c,d],[a,d]],"holes":[]}]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("sliced",type=Path);p.add_argument("solid",type=Path)
    args=p.parse_args()
    assert git_blob(args.sliced)=="6ef82801576dd49354d64b31becbd77004106fe4"
    assert git_blob(args.solid)=="93bc1b6a7fac07180bcc211e86517748ae689c91"
    spec=importlib.util.spec_from_file_location("pinned_sliced_producer",args.sliced.resolve())
    qa=importlib.util.module_from_spec(spec);sys.modules[spec.name]=qa;spec.loader.exec_module(qa)
    with tempfile.TemporaryDirectory() as t:
        t=Path(t);config=t/"scope.json";settings=t/"effective.json";result=t/"result.json"
        config.write_text(json.dumps({"scope":{"xy":[0,0,30,30],"z":[.2,.4]}}));settings.write_text(json.dumps({"layer_height":".2","wall_loops":"2"}))
        result.write_text(json.dumps({"return_code":0,"warnings":[],"strict_mode":True,"sliced_plates":[]}))
        start="G21\nG90\nM83\nG92 E0\nG1 X1 Y1 Z0.2\n"
        def loop(x,y,z):
            return f"; Z_HEIGHT: {z}\n; LAYER_HEIGHT: 0.2\nG1 Z{z}\n; FEATURE: Outer wall\n; LINE_WIDTH: 0.42\nG1 X{x} Y{y}\nG1 X{x+2} Y{y} E1\nG1 X{x+2} Y{y+2} E1\nG1 X{x} Y{y+2} E1\nG1 X{x} Y{y} E1\n"
        for mode,want in [("clear","ADVISORY_CLEAR"),("wall-defect","ADVISORY_REVIEW"),("slicer-warning","ADVISORY_HOLD"),("solid-defect","ADVISORY_REVIEW")]:
            a=10 if mode=="solid-defect" else 1
            b=10 if mode in ("wall-defect","solid-defect") else 1
            gcode=(start+loop(a,a,.2)+loop(b,b,.4)).encode()
            warning=mode=="slicer-warning"
            f=t/"synthetic.gcode.3mf"
            with ZipFile(f,"w") as ar:
                ar.writestr("Metadata/plate_1.gcode",gcode)
                ar.writestr("Metadata/slice_info.config",'<config><plate><metadata key="index" value="1"/>'+('<warning msg="synthetic warning"/>' if warning else '')+'</plate></config>')
                ar.writestr("Metadata/plate_1.statistics.json",json.dumps({"version":1,"units":{"time":"s","length":"mm","volume":"mm3","weight":"g"},"summary":{}}))
                ar.writestr("Metadata/project_settings.config",settings.read_bytes())
            result_path=subprocess.run([sys.executable,str(args.sliced.resolve()),str(f),"--printer-xy-mm","--regions",str(config),"--profile-id","test","--effective-settings",str(settings),"--result-json",str(result)],check=True,capture_output=True)
            rep=json.loads(result_path.stdout)
            x=case();policy=x["policy"];identity=policy["identity"]
            identity["gcode_sha256"]=sha(gcode);identity["profile_sha256"]=sha(settings.read_bytes())
            policy["owner_profile"]["effective_settings_sha256"]=identity["profile_sha256"]
            policy["wall_loop_scope_sha256"]=sha(config.read_bytes())
            meta=dict(frame="print-bed-mm",z_mm=.2,pose_sha256=identity["pose_sha256"],profile_sha256=identity["profile_sha256"])
            moves,_=qa.parse(gcode.decode())
            paths=[dict(id=str(q.line),role=q.role,points=[list(q.a),list(q.b)],
                        width_mm=dict(min=q.width,nominal=q.width,max=q.width)) for q in moves if q.z==.2]
            inputs=dict(schema="tmk-required-solid-sections/1",geometry_tolerance_mm=.05,
                section=dict(**meta,model_sha256=identity["model_sha256"],solid=rectangle(0,0,30,30),required_rois=rectangle(1.3,.89,2.7,1.11)),
                planned=dict(**meta,gcode_sha256=identity["gcode_sha256"],coverage_scope="part-only",complete_linear_paths=True,paths=paths))
            # Same actual synthetic toolpath bytes and parsed first layer.
            # Independently declared part-only scope and ROI fixture;
            # real owner association remains untested.
            ip=t/"solid.json";ip.write_text(json.dumps(inputs))
            proc=subprocess.run([sys.executable,str(args.solid.resolve()),str(ip)],capture_output=True,check=True)
            sr=json.loads(proc.stdout)
            x["receipts"]=[env("sliced",rep,identity=deepcopy(identity),scope_sha256=policy["wall_loop_scope_sha256"]),
                           env("required_solid",sr,identity=deepcopy(identity),scope_sha256=policy["required_regions"][0]["spec_sha256"],
                               region_id="boss/roof",region_spec_sha256=policy["required_regions"][0]["spec_sha256"])]
            r=m.merge(x,"deep");assert r["status"]==want,r
            print("producer interop",mode,r["status"],"robust missing",sr["robust_uncovered_mm2"],flush=True)
if __name__=="__main__":main()

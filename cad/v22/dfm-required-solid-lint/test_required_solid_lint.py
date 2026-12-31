from copy import deepcopy
import json, math, pathlib, subprocess, sys, tempfile, unittest
from unittest.mock import patch

from required_solid_lint import SCHEMA, REPORT_SCHEMA, FRAME, safe_analyze

A="a"*64; B="b"*64; C="c"*64; D="d"*64

def box(x0,y0,x1,y1,holes=()):
    return {"outer":[[x0,y0],[x1,y0],[x1,y1],[x0,y1]],"holes":list(holes)}

def path(i,a,b,width=.42, role="Outer wall"):
    return {"id":str(i),"role":role,"points":[a,b],
            "width_mm":{"min":width,"nominal":width,"max":width}}

def fixture():
    metadata={"frame":FRAME,"z_mm":.2,"pose_sha256":A,"profile_sha256":B}
    return {"schema":SCHEMA,"geometry_tolerance_mm":.05,
            "section":dict(metadata,model_sha256=C,
                          solid=[box(1,.2,11,1.04)],required_rois=[box(.5,0,11.5,2)]),
            "planned":dict(metadata,gcode_sha256=D,coverage_scope="part-only",
                           complete_linear_paths=True,paths=[
                            path(1,[1,.41],[11,.41]),path(2,[1,.83],[11,.83])]),
            "transects":[{"id":"ligament","a":[7,0],"b":[7,1.25],"min_crossings":2}]}

def report(x):
    r,_=safe_analyze(x)
    assert r["manufacturing_release"] is False
    return r

class TestCoverage(unittest.TestCase):
    def test_two_paths(self):
        r=report(fixture())
        self.assertAlmostEqual(r["required_area_mm2"],8.4,places=8)
        self.assertAlmostEqual(r["robust_uncovered_mm2"],0,places=8)
        self.assertEqual(r["transects"][0]["crossing_count"],2)
        self.assertEqual(r["transects"][0]["status"],"ADVISORY_COUNT_MET")
        self.assertEqual(r["status"],"ADVISORY_UNCERTAIN") # width/edge uncertainty is explicit
        self.assertFalse(r["component_report_truncated"])

    def test_omitted_path_warning_and_coordinate(self):
        x=fixture();x["planned"]["paths"].pop()
        r=report(x)
        self.assertEqual(r["status"],"ADVISORY_REVIEW")
        self.assertEqual(r["transects"][0]["crossing_count"],1)
        self.assertEqual(r["transects"][0]["status"],"ADVISORY_REVIEW")
        self.assertGreater(r["robust_uncovered_mm2"],2.5)
        self.assertEqual(r["robust_component_count"],1)
        row = r["robust_components"][0]
        self.assertGreater(row["bbox_xy_mm"][1],.5)
        self.assertGreater(row["inscribed_diameter_est_mm"],.2)
        self.assertLess(row["inscribed_diameter_est_mm"],.5)
        self.assertEqual(r["z_mm"],.2)

    def test_local_break(self):
        x=fixture()
        x["planned"]["paths"]=[path(1,[1,.41],[5,.41]),path(3,[6,.41],[11,.41]),path(2,[1,.83],[11,.83])]
        r=report(x)
        self.assertEqual(r["status"],"ADVISORY_REVIEW")
        self.assertEqual(r["robust_component_count"],1)
        x0,y0,x1,y1=r["robust_components"][0]["bbox_xy_mm"]
        self.assertGreaterEqual(x0,5);self.assertLessEqual(x1,6)
        self.assertGreaterEqual(y0,.2);self.assertLessEqual(y1,.8)

    def test_intentional_hole_not_a_missing_wall(self):
        x=fixture();x["transects"]=[]
        hole=[[5.5,2.5],[6.5,2.5],[6.5,3.5],[5.5,3.5]]
        x["section"]["solid"]=[box(4,1.5,8,4.5,[hole])]
        x["section"]["required_rois"]=[box(3,1,9,5)]
        p=[]
        for j,yy in enumerate([1.7,2.1,2.5,2.9,3.3,3.7,4.1,4.5]):
            if 2.5<=yy<=3.5:
                p.extend([path(f"{j}a",[4,yy],[5.5,yy]),path(f"{j}b",[6.5,yy],[8,yy])])
            else: p.append(path(j,[4,yy],[8,yy]))
        p.extend([path("h1",[5.29,2.29],[6.71,2.29]),path("h2",[5.29,3.71],[6.71,3.71]),
                  path("h3",[5.29,2.29],[5.29,3.71]),path("h4",[6.71,2.29],[6.71,3.71])])
        x["planned"]["paths"]=p
        r=report(x)
        self.assertAlmostEqual(r["required_area_mm2"],11)
        self.assertLess(r["robust_uncovered_mm2"],1e-8)
        x["section"]["solid"][0]["holes"]=[]
        bad=report(x)
        self.assertGreater(bad["robust_uncovered_mm2"],.2)

    def test_roi_excludes_intentional_sparse_infill(self):
        x=fixture();x["section"]["solid"]=[box(1,.2,11,4.5)]
        x["section"]["required_rois"]=[box(1,.2,11,1.04)]
        self.assertAlmostEqual(report(x)["robust_uncovered_mm2"],0,places=8)

    def test_disjoint_paths_or_explicit_empty_paths(self):
        for paths in ([path(1,[20,20],[50,20])],[]):
            x=fixture();x["planned"]["paths"]=paths
            r=report(x)
            self.assertEqual(r["status"],"ADVISORY_REVIEW")
            self.assertAlmostEqual(r["robust_uncovered_mm2"],r["required_core_area_mm2"],places=7)
            self.assertEqual(r["transects"][0]["crossing_count"],0)

    def test_near_tolerance_is_not_hard_warning(self):
        x=fixture();x["transects"]=[];x["planned"]["paths"]=[
            path(1,[1,.4],[11,.4]),path(2,[1,.86],[11,.86])]
        r=report(x)
        self.assertGreater(r["nominal_uncovered_mm2"],0)
        self.assertEqual(r["robust_uncovered_mm2"],0)
        self.assertEqual(r["status"],"ADVISORY_UNCERTAIN")

    def test_width_bounds(self):
        x=fixture();x["planned"]["paths"][0]["width_mm"]={"min":.35,"nominal":.42,"max":.45}
        r=report(x)
        self.assertLessEqual(r["robust_uncovered_mm2"],r["nominal_uncovered_mm2"]+1e-8)
        self.assertLessEqual(r["nominal_uncovered_mm2"],r["possible_uncovered_mm2"]+1e-8)
        x["planned"]["paths"][0]["width_mm"]={"min":.45,"nominal":.42,"max":.5}
        self.assertEqual(report(x)["status"],"UNKNOWN")

    def test_transect_collinear_endpoint_tangent_multiple_regions_unknown(self):
        cases=[]
        x=fixture();x["planned"]["paths"].append(path(3,[7,.3],[7,.9]));cases.append(x)
        x=fixture();x["planned"]["paths"][0]["points"][-1]=[7,.41];cases.append(x)
        x=fixture();x["planned"]["paths"].append(path(3,[6.995,.3],[7.005,.6]));cases.append(x)
        x=fixture();x["section"]["solid"]=[box(1,.2,11,.6),box(1,.8,11,1.04)];cases.append(x)
        for x in cases:
            with self.subTest(x=x):
                self.assertEqual(report(x)["transects"][0]["status"],"UNKNOWN")

    def test_duplicate_crossing_not_overcounted(self):
        x=fixture();x["planned"]["paths"].append(path(3,[2,.41],[10,.41]))
        r=report(x)
        self.assertEqual(r["transects"][0]["crossing_count"],2)

    def test_pose_layer_profile_scope_mismatch_unknown(self):
        for key,value in [("pose_sha256",C),("z_mm",.22),("profile_sha256",C),("frame","native"),("coverage_scope","all"),("complete_linear_paths",False)]:
            with self.subTest(key=key):
                x=fixture();x["planned"][key]=value
                self.assertEqual(report(x)["status"],"UNKNOWN")

    def test_nonfinite_missing_unknown_invalid_adversarial(self):
        for key,value in [("min",float("nan")),("nominal",float("inf")),("max",None),("max",True),("max",10**500)]:
            x=fixture();x["planned"]["paths"][0]["width_mm"][key]=value
            self.assertEqual(report(x)["status"],"UNKNOWN")
        for role in ["unknown","Support","Travel","Custom","Prime tower","brim","nonsense_role",""]:
            x=fixture();x["planned"]["paths"][0]["role"]=role
            self.assertEqual(report(x)["status"],"UNKNOWN")
        x=fixture();del x["planned"]["paths"][0]["width_mm"];self.assertEqual(report(x)["status"],"UNKNOWN")
        x=fixture();del x["section"]["required_rois"];self.assertEqual(report(x)["status"],"UNKNOWN")
        x=fixture();x["planned"]["paths"][0]["points"][0]=[1,float("inf")];self.assertEqual(report(x)["status"],"UNKNOWN")
        x=fixture();x["planned"]["paths"][0]["points"][1]=x["planned"]["paths"][0]["points"][0];self.assertEqual(report(x)["status"],"UNKNOWN")
        x=fixture();x["planned"]["paths"][0]["curve"]="arc";self.assertEqual(report(x)["status"],"UNKNOWN")
        x=fixture();x["planned"]["paths"][1]["id"]="1";self.assertEqual(report(x)["status"],"UNKNOWN")
        x=fixture();x["section"]["solid"]=[{"outer":[[0,0],[2,2],[0,2],[2,0]],"holes":[]}];self.assertEqual(report(x)["status"],"UNKNOWN")
        x=fixture();x["section"]["required_rois"]=[box(20,20,40,40)];self.assertEqual(report(x)["status"],"UNKNOWN")
        x=fixture();x["geometry_tolerance_mm"]=2;self.assertEqual(report(x)["status"],"UNKNOWN")
        x=fixture();x["planned"]["gcode_sha256"]="bad";self.assertEqual(report(x)["status"],"UNKNOWN")

    def test_spatial_index_exact_equivalence_to_all_candidates(self):
        class AllIndices:
            def __init__(self, lines): self.n=len(lines)
            def query(self, geom): return list(range(self.n))
        cases=[fixture()]
        x=fixture();x["planned"]["paths"].pop();cases.append(x)
        x=fixture();x["planned"]["paths"].append(path(3,[7,.3],[7,.9]));cases.append(x)
        x=fixture();x["planned"]["paths"].append(path(3,[7,.3],[10,.31]));cases.append(x)
        x=fixture();x["planned"]["paths"].append(path(3,[20,20],[40,20]));cases.append(x)
        for x in cases:
            with self.subTest(x=x):
                indexed=report(x)
                with patch("required_solid_lint.shapely.STRtree",side_effect=AllIndices):
                    all_candidates=report(x)
                self.assertEqual(indexed,all_candidates)

    def test_cli_actual_entry_and_svg_no_overwrite(self):
        script=pathlib.Path(__file__).with_name("required_solid_lint.py")
        with tempfile.TemporaryDirectory() as tmp:
            src=pathlib.Path(tmp)/"control.json"; out=pathlib.Path(tmp)/"report.json"; svg=pathlib.Path(tmp)/"report.svg"
            x=fixture();x["planned"]["paths"].pop(); src.write_text(json.dumps(x))
            invoke=lambda *args: subprocess.run([sys.executable,"-B",str(script),str(src),*map(str,args)],capture_output=True,text=True)
            run=invoke("--output",out,"--svg",svg)
            self.assertEqual(run.returncode,0,run.stderr+run.stdout)
            r=json.loads(out.read_text());self.assertEqual(r["schema"],REPORT_SCHEMA);self.assertEqual(r["status"],"ADVISORY_REVIEW")
            self.assertIn("#dc2626",svg.read_text());self.assertEqual(len(r["input_sha256"]),64)
            before=out.read_bytes()
            r=invoke("--output",out);self.assertEqual(r.returncode,2);self.assertEqual(before,out.read_bytes())
            src.write_text('{"schema":"x","schema":"y"}');r=invoke()
            self.assertEqual(r.returncode,2);self.assertEqual(json.loads(r.stdout)["status"],"UNKNOWN")
            src.write_text('{"x":NaN}');r=invoke();self.assertEqual(r.returncode,2)
            src.write_text(json.dumps(fixture()));r=invoke("--output",src)
            self.assertEqual(r.returncode,2)
            x=fixture();x["planned"]["complete_linear_paths"]=False;src.write_text(json.dumps(x))
            r=invoke();self.assertEqual(r.returncode,2)
            self.assertEqual(json.loads(r.stdout)["status"],"UNKNOWN")

if __name__=="__main__": unittest.main()

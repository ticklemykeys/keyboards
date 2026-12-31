import copy, json, subprocess, sys, tempfile, unittest
from pathlib import Path
import dfm_lint_merge as m
D=lambda c:c*64
I=dict(source_commit="a"*40,model_sha256=D("b"),sliced_model_sha256=D("c"),pose_sha256=D("d"),
       profile_sha256=D("e"),gcode_sha256=D("f"))
SCOPE=D("1");REG=D("2")
def env(kind,report,**extras):
    r=dict(kind=kind,producer_commit=m.PRODUCERS[kind],basis="native_geometry" if kind=="archive_region" else "synthetic_controls",
           identity=copy.deepcopy(I),scope_complete=True,scope_sha256=SCOPE,report_sha256=m.report_hash(report),report=report)
    r.update(extras);return r
def refresh(r):r["report_sha256"]=m.report_hash(r["report"]);return r
def path_report():
    return dict(status="DIAGNOSTIC_ONLY",release_authority=False,input_gcode_sha256=I["gcode_sha256"],
        effective_settings_sha256=I["profile_sha256"],profile_id_operator_assertion="test",
        regions_sha256=SCOPE,metadata_policy="generic-conservative",
        slicer_evidence=dict(status="NO_WARNINGS_REPORTED_NOT_QUALIFIED",embedded=dict(status="NO_WARNINGS_REPORTED",
            slice_info=dict(status="NO_WARNINGS_REPORTED",warnings=[],sha256=D("3")),
            statistics=dict(status="DIAGNOSTIC",sha256=D("4")),
            embedded_project_settings_sha256=D("5"),embedded_settings=dict(status="DIAGNOSTIC",different_keys=[],external_value_comparison="EQUAL_VALUES")),
            external_cli=dict(status="NO_WARNINGS_REPORTED",warnings=[],plate_warning_messages=[],return_code=0,strict_mode_reported=True,sha256=D("6"))),
        ordered_rings=dict(status="DIAGNOSTIC",wall_loop_candidates_checked=1,risk_candidates=[],
            unknown_nonadjacent_layers=[],unknown_wall_runs=[]))
def solid_report():
    return dict(schema="tmk-required-solid-report/1",manufacturing_release=False,status="ADVISORY_NO_DETECTED_OMISSION",
                frame="print-bed-mm",z_mm=.2,model_sha256=I["model_sha256"],pose_sha256=I["pose_sha256"],
                profile_sha256=I["profile_sha256"],gcode_sha256=I["gcode_sha256"],
                required_area_mm2=1.,required_core_area_mm2=.9,robust_uncovered_mm2=0.,nominal_uncovered_mm2=0.,possible_uncovered_mm2=0.,
                numeric_component_reporting_floor_mm2=1e-10,component_report_truncated=False,robust_components=[],transects=[])
def case():
    return dict(schema=m.SCHEMA,policy=dict(mode="synthetic_control",identity=copy.deepcopy(I),
        owner_profile=dict(id="test",export_sha256=D("7"),effective_settings_sha256=I["profile_sha256"],basis="synthetic_control"),
        wall_loop_scope_sha256=SCOPE,wall_loop_min_checked=1,unsupported_partial_length_mm=.5,
        required_regions=[dict(id="boss/roof",spec_sha256=REG,intent="required_solid",layer_z_mm=[.2])]),
        receipts=[env("sliced",path_report()),env("required_solid",solid_report(),scope_sha256=REG,region_id="boss/roof",region_spec_sha256=REG)])
def status(x,tier="deep"):return m.safe_merge(x,tier)["status"]
class MergeTest(unittest.TestCase):
    def test_clear_synthetic_only(self):
        r=m.merge(case(),"deep")
        self.assertEqual(r["status"],"ADVISORY_CLEAR")
        self.assertEqual(r["evidence_mode"],"synthetic_control")
        self.assertTrue(r["complete"])
        self.assertFalse(r["manufacturing_release"]);self.assertFalse(r["release_authority"])
    def test_fast_defer_deep_missing(self):
        x=case();x["receipts"].pop()
        r=m.merge(x,"fast")
        self.assertEqual(r["status"],"ADVISORY_CLEAR")
        self.assertFalse(r["complete"]);self.assertEqual(r["deferred_regions"],[dict(id="boss/roof",z_mm=.2)])
        self.assertEqual(status(x),"ADVISORY_UNKNOWN")
    def test_whole_loop_partial_and_threshold(self):
        for whole,n,total,want in [(True,.1,.1,"ADVISORY_REVIEW"),(False,.7,1,"ADVISORY_REVIEW"),(False,.5,1,"ADVISORY_CLEAR")]:
            with self.subTest(whole=whole,n=n):
                x=case();r=x["receipts"][0]
                r["report"]["ordered_rings"]["risk_candidates"]=[dict(z_mm=.4,line_range=[10,20],
                    whole_loop_without_prior_or_earlier_overlap=whole,length_without_prior_or_earlier_same_layer_overlap_mm=n,total_centerline_length_mm=total)]
                refresh(r);self.assertEqual(status(x),want)
    def test_partial_unknown_with_and_without_known_defect(self):
        x=case();r=x["receipts"][0];rings=r["report"]["ordered_rings"]
        rings["status"]="PARTIAL_UNKNOWN";rings["unknown_wall_runs"]=[{}];refresh(r)
        self.assertEqual(status(x),"ADVISORY_UNKNOWN")
        rings["risk_candidates"]=[dict(z_mm=.4,line_range=[2,3],whole_loop_without_prior_or_earlier_overlap=True,
            total_centerline_length_mm=1,length_without_prior_or_earlier_same_layer_overlap_mm=1)]
        refresh(r);self.assertEqual(status(x),"ADVISORY_REVIEW")
    def test_embedded_hold_over_unknown_and_review(self):
        x=case();r=x["receipts"][0]
        r["report"]["slicer_evidence"]["embedded"]["slice_info"]["warnings"]=[dict(msg="floating wall")]
        # Contradictory no-warning producer status must not conceal raw warning.
        r["report"]["status"]="UNKNOWN";refresh(r)
        x["receipts"].pop()
        self.assertEqual(status(x),"ADVISORY_HOLD")
        del r["report"]["slicer_evidence"]["external_cli"];refresh(r)
        self.assertEqual(status(x),"ADVISORY_HOLD")
    def test_cli_hold_and_setting_difference(self):
        for key in ("warning","return","different"):
            x=case();r=x["receipts"][0];ev=r["report"]["slicer_evidence"]
            if key=="warning":ev["external_cli"]["warnings"]=["x"]
            elif key=="return":ev["external_cli"]["return_code"]=5
            else:ev["embedded"]["embedded_settings"]["different_keys"]=["wall_loops"]
            refresh(r);self.assertEqual(status(x),"ADVISORY_HOLD")
    def test_missing_warnings_or_configuration(self):
        for key in ("embedded","external_cli","project_digest","different_keys","comparison"):
            x=case();r=x["receipts"][0];ev=r["report"]["slicer_evidence"]
            if key in ("embedded","external_cli"):del ev[key]
            elif key=="project_digest":del ev["embedded"]["embedded_project_settings_sha256"]
            elif key=="different_keys":del ev["embedded"]["embedded_settings"]["different_keys"]
            else:del ev["embedded"]["embedded_settings"]["external_value_comparison"]
            refresh(r);self.assertEqual(status(x),"ADVISORY_UNKNOWN")
    def test_unknown_wall_candidates(self):
        x=case();r=x["receipts"][0];r["report"]["ordered_rings"]["wall_loop_candidates_checked"]=0;refresh(r)
        self.assertEqual(status(x),"ADVISORY_UNKNOWN")
    def test_missing_or_uncertain_required_solid(self):
        x=case();r=x["receipts"][1];r["report"]["possible_uncovered_mm2"]=.1;r["report"]["status"]="ADVISORY_UNCERTAIN";refresh(r)
        self.assertEqual(status(x),"ADVISORY_UNKNOWN")
        r["report"]["robust_uncovered_mm2"]=.1;r["report"]["status"]="ADVISORY_REVIEW";refresh(r)
        self.assertEqual(status(x),"ADVISORY_REVIEW")
        self.assertEqual(status(x,"fast"),"ADVISORY_REVIEW")
    def test_mismatched_profile_pose_region_model_producer(self):
        for key in ("profile_sha256","pose_sha256","model_sha256","gcode_sha256","z_mm","frame"):
            x=case();r=x["receipts"][1];r["report"][key]=.3 if key=="z_mm" else D("0");refresh(r)
            self.assertEqual(status(x),"ADVISORY_UNKNOWN")
        for key in ("profile_sha256","pose_sha256","sliced_model_sha256","source_commit"):
            x=case();x["receipts"][0]["identity"][key]="0"*len(I[key]);self.assertEqual(status(x),"ADVISORY_UNKNOWN")
        x=case();x["receipts"][1]["producer_commit"]="0"*40;self.assertEqual(status(x),"ADVISORY_UNKNOWN")
        x=case();x["receipts"][1]["region_spec_sha256"]=D("0");self.assertEqual(status(x),"ADVISORY_UNKNOWN")
    def test_duplicate_receipt_or_region(self):
        x=case();x["receipts"].append(copy.deepcopy(x["receipts"][1]));self.assertEqual(status(x),"ADVISORY_UNKNOWN")
        x=case();x["policy"]["required_regions"]*=2;self.assertEqual(status(x),"ADVISORY_UNKNOWN")
    def test_archive_never_clears_missing_region(self):
        x=case();x["receipts"].pop()
        d=dict(schema="tmk-archived-native-region-advisory/1",manufacturing_release=False,actual_orca_evidence=False,
               source_commit=I["source_commit"],source_step_sha256=I["model_sha256"],source_stl_sha256=I["sliced_model_sha256"])
        x["receipts"].append(env("archive_region",d))
        r=m.merge(x,"deep");self.assertEqual(r["status"],"ADVISORY_UNKNOWN")
        self.assertTrue(any(f["state"]=="INFO" for f in r["findings"]))
    def test_synthetic_cannot_clear_owner(self):
        x=case();x["policy"]["mode"]="owner_profile";x["policy"]["owner_profile"]["basis"]="owner_export"
        self.assertEqual(status(x),"ADVISORY_UNKNOWN")
    def test_hash_tamper_ambiguous_scope_nonfinite(self):
        x=case();x["receipts"][0]["report"]["ordered_rings"]["wall_loop_candidates_checked"]=2
        self.assertEqual(status(x),"ADVISORY_UNKNOWN")
        x=case();x["receipts"][0]["scope_complete"]=False;self.assertEqual(status(x),"ADVISORY_UNKNOWN")
        x=case();x["policy"]["unsupported_partial_length_mm"]=float("nan");self.assertEqual(status(x),"ADVISORY_UNKNOWN")
        self.assertRaises(m.Unknown,m.parse,'{"a":1,"a":2}')
        self.assertRaises(m.Unknown,m.parse,'{"a":NaN}')
        x=case();x["policy"]["unsupported_partial_length_mm"]=10**1000
        self.assertEqual(status(x),"ADVISORY_UNKNOWN")
    def test_cli_json_and_exclusive_output(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"x.json";o=Path(d)/"out.json";p.write_text(json.dumps(case()))
            cli=[sys.executable,str(Path(m.__file__)),"--tier","deep",str(p),"--out",str(o)]
            r=subprocess.run(cli,capture_output=True)
            self.assertEqual(r.returncode,0);self.assertEqual(json.loads(o.read_text())["status"],"ADVISORY_CLEAR")
            r=subprocess.run(cli,capture_output=True)
            self.assertEqual(r.returncode,2);self.assertEqual(json.loads(o.read_text())["status"],"ADVISORY_CLEAR")
if __name__=="__main__":unittest.main()

import unittest,sys
from unittest.mock import patch
from pathlib import Path
import reporter as b
class Report(unittest.TestCase):
    def fixture(self,source="a"*40):
        def row(case,n,above=False):
            q={"case":case,"sha256":"b"*64,"bytes":84+50*n,"status":"BENCHMARK_PASS","generation_s":8.,"prior_s":.5,"rust_s":.1,"returncode":0,"rust":{"faces":n,"pass":True,"signed_volume_mm3":40.},"production_gate":"HOLD_ORIGINAL_1M_LIMIT" if above else "UNCHANGED_PRIOR_AUDIT_PASS; no release claim"}
            if above:q["prior_error"]="refused 1,000,000"
            else:q["prior"]={"passed":True,"faces":n,"signed_volume_mm3":40.,"sha256":q["sha256"]}
            return q
        return {"status":"PASS_EXPERIMENT_ONLY","source_commit":source,"runtime":{"cadquery":"2.7.0"},"auditor_source_sha256":"c"*64,"binary_sha256":"d"*64,"adversarial":[{"case":k,"returncode":v,"expected":v==0,"rust":v==0} for k,v in {"tetra":0,"flip-one":1,"missing":1,"duplicate":1,"repeat-vertex":1,"collinear":1,"nonfinite-normal":2,"nonfinite-coord":2,"trailing":2,"truncated":2,"signed-zero":0,"bowtie":1,"disjoint":0,"inward-component":1,"huge-count":2}.items()],"generated":[row("actual source V9a cutter",50),row("D3",100),row("D15",300),row("D21",1_100_000,True),row("D42",2_200_000,True)]}
    def test_raw_limit_preserved(self):
        with patch.object(b,"data",return_value=self.fixture()):
            r=b.analyze(Path("/fixture"))
        held=[x for x in r["rows"] if x["case"]=="D21" and x["phase"]=="prior-audit"][0]
        self.assertEqual(held["status"],"HOLD_ORIGINAL_1M_LIMIT")
        self.assertIsNone(r["host"]["key"]);self.assertTrue(r["no_cross_run_pooling"])
        summaries=[x for x in r["summary"] if x["case"]=="D21" and x["phase"]=="experimental-rust-audit"]
        self.assertEqual(summaries[0]["input_ratio"],11000)
    def test_different_sha(self):
        with patch.object(b,"data",return_value=self.fixture("a"*40)):a=b.analyze(Path("/fixture-a"))
        with patch.object(b,"data",return_value=self.fixture("e"*40)):c=b.analyze(Path("/fixture-b"))
        self.assertNotEqual(a["provenance_key"],c["provenance_key"])
    def test_invalid_receipt(self):
        for mutant in ("bytes","cap","digest"):
            r=self.fixture()
            if mutant=="bytes":r["generated"][0]["bytes"]+=1
            elif mutant=="cap":r["generated"][-1]["prior_error"]="unrelated"
            else:r["binary_sha256"]="not-sha"
            with patch.object(b,"data",return_value=r),self.assertRaises(ValueError):b.analyze(Path("/fixture"))
        for raw in ('{"x":1,"x":2}','{"x":NaN}'):
            with self.assertRaises(ValueError):b.decode(raw)
    def test_prefix_partial(self):
        e=[{"event":"start","phase":"serial-native-cut","keys":1}]
        rows=[];b.events(rows,e,3,"HOLD")
        self.assertTrue(any(x["status"]=="HOLD_INCOMPLETE" for x in rows));self.assertTrue(any(x["status"]=="MISSING" for x in rows))
        with self.assertRaises(ValueError):b.events([],e,3,"PASS")
    def test_no_warm_cold_pool(self):
        rows=[]
        for t,temp in [(10,"initial-replicate"),(2,"subsequent-warm"),(4,"subsequent-warm")]:b.sample(rows,"build_s","A:serial",time=t,status="PASS",cuts=1,temperature=temp)
        b.sample(rows,"build_s","A:serial",time=400,status="HOLD",cuts=1,temperature="subsequent-warm")
        q=b.summarize(rows);self.assertEqual({x["temperature"]:x["median_s"] for x in q},{"initial-replicate":10,"subsequent-warm":3})
    def test_running_snapshot_preserves_original_status(self):
        receipt={"schema":"tmk.cad.bench.v1","lane":"joined","status":"HOLD","source_commit":"a"*40,"runtime":{},"parts":"right","preset":"extended54","stages":[{"stage":"current-prepare","log":"current-prepare.log","status":"RUNNING"}]}
        with patch.object(b,"data",return_value=receipt),patch.object(Path,"exists",return_value=False):
            r=b.analyze(Path("fixture"))
        self.assertEqual(r["status"],"HOLD")
        self.assertEqual(r["source_status"],"HOLD")
        self.assertEqual(r["run_state"],"RUNNING_SNAPSHOT")
        self.assertTrue(any(x["status"]=="HOLD_INCOMPLETE" for x in r["rows"]))

    def test_raw_required_identity_set(self):
        for kind in ("empty","missing-base","half-large"):
            r=self.fixture()
            if kind=="empty":r["generated"]=[]
            elif kind=="missing-base":r["generated"].pop(0)
            else:r["generated"].pop()
            with patch.object(b,"data",return_value=r),self.assertRaises(ValueError):b.analyze(Path("fixture"))
    def test_parent_stage_and_child_consistency(self):
        p={"schema":"tmk.cad.bench.v1","lane":"synthetic","status":"PASS","source_commit":"a"*40,"runtime":{"cadquery":"2.7.0"},"stages":[]}
        with patch.object(b,"data",return_value=p),self.assertRaises(ValueError):b.analyze(Path("fixture"))
        p["stages"]=[{"stage":"synthetic","log":"synthetic.log","status":"PASS","returncode":0,"wall_s":1.}]
        with patch.object(b,"data",side_effect=[p,{"status":"HOLD","rows":[]}]),patch.object(Path,"exists",return_value=True),self.assertRaises(ValueError):b.analyze(Path("fixture"))
    def test_synthetic_identity_exact(self):
        r={"status":"HOLD","rows":[{"case":"A","grouping":"batch","rep":0,"status":"HOLD"}]}
        with self.assertRaises(ValueError):b.field_rows([],r,"synthetic")
    def test_mesh_fixture_and_bounds_removal(self):
        q={"case":"real-three","places":[[-19.05,0,0],[0,0,0],[19.05,0,0]],"stock":[80,40,18],"source_sha256":"a"*64,"status":"MESH_DIAGNOSTIC_PASS","returncode":0,"raw":{"passed":True,"signed_volume_mm3":57500.},"wall_s":1.}
        q["groups"]=[q["places"]]
        vpoints=[[0.,0.,4.],[0.,0.,6.],[0.,0.,8.]]
        markers=[{"point":[x-.635+dx,y+3.81+dy,z],"passed":True,"rays":[1,1,1]} for x,y,_ in q["places"] for dx,dy in ((0,0),(.01,0),(-.01,0),(0,.01),(0,-.01)) for z in (2.40,2.55)]
        voids=[{"point":[x+p[0],y+p[1],p[2]],"source_point":p,"passed":True,"rays":[0,0,0]} for x,y,_ in q["places"] for p in vpoints]
        q.update(stock_bounds=[-40,-20,0,40,20,18],expected_stock_bounds=[-40,-20,0,40,20,18],raw_removed_mm3=100.,marker_witnesses=markers,void_witnesses=voids)
        d={"status":"HOLD","rows":[q],"native_void_witnesses":vpoints}
        b.field_rows([],d,"mesh")
        for k,v in (("case","arbitrary"),("stock_bounds",[0]*6),("raw_removed_mm3",0.),("void_witnesses",[]),("marker_witnesses",[markers[0]]*len(markers)),("void_witnesses",[voids[0]]*len(voids)),("void_witnesses",[dict(voids[0],source_point=vpoints[1])]+voids[1:])):
            bad=dict(q,**{k:v})
            with self.assertRaises(ValueError):b.field_rows([],dict(d,rows=[bad]),"mesh")
        wrong_places=[[-18,0,0],[0,0,0],[18,0,0]]
        with self.assertRaises(ValueError):b.field_rows([],dict(d,rows=[dict(q,places=wrong_places,groups=[wrong_places])]),"mesh")
        with self.assertRaises(ValueError):b.field_rows([],dict(d,native_void_witnesses=[vpoints[0]]*3),"mesh")
        for mass in (0.,-1.,float("nan")):
            altered=dict(q,raw={"passed":True,"signed_volume_mm3":mass},raw_removed_mm3=80*40*18-mass)
            with self.assertRaises(ValueError):b.field_rows([],dict(d,rows=[altered]),"mesh")
    def test_mesh_exact_row_grouping(self):
        places=[[round((i-1)*19.05,5),round((j-.5)*19.05,5),0] for j in range(2) for i in range(3)]
        q={"case":"real-six-rows","places":places,"groups":[places[:3],places[3:]],"stock":[90,90,18],"source_sha256":"a"*64,"status":"HOLD"}
        d={"status":"HOLD","rows":[q]};b.field_rows([],d,"mesh")
        with self.assertRaises(ValueError):b.field_rows([],dict(d,rows=[dict(q,groups=[places[:1],places[1:]])]),"mesh")
    def test_raw_3m_cap_positive_mass_and_prior_digest(self):
        for kind in ("too-many","zero-mass","negative-mass","nonfinite-mass","prior-digest"):
            r=self.fixture()
            if kind=="too-many":
                x=r["generated"][-1];x["rust"]["faces"]=3_000_001;x["bytes"]=84+50*3_000_001
            elif kind=="prior-digest":r["generated"][0]["prior"]["sha256"]="f"*64
            else:r["generated"][-1]["rust"]["signed_volume_mm3"]={"zero-mass":0.,"negative-mass":-2.,"nonfinite-mass":float("nan")}[kind]
            with patch.object(b,"data",return_value=r),self.assertRaises(ValueError):b.analyze(Path("fixture"))
    def test_historical_cut_event_required_and_duration_not_divided(self):
        import itertools
        e=[]
        for phase,n in itertools.chain(((p,n) for n in (1,2,3) for p in b.CUT_PHASES),((p,3) for p in b.HIST_PHASES),((p,0) for p in ("load-rounded-native-stock","regenerate-and-clip-V9a","original-cap-common")),[("historical-checkpoint-step",1),("historical-checkpoint-step",3),("historical-first-stl",1)]):
            e.extend([{"event":"start","phase":phase,"keys":n},{"event":"end","phase":phase,"keys":n,"wall_s":6.}])
        e.append({"event":"prefix-receipt","keys":3,"pass_":True,"raw":{"triangles":123,"topology_pass":True},"vertex_links":{"passed":True},"step_sha":"a"*64,"stl_sha":"b"*64})
        with self.assertRaises(ValueError):b.events([],e,3,"PASS")
        e.extend({"event":"cut","keys":n,"center":[1,2,3],"retained_marker_mm3":.01,"remaining_volume_mm3":500.} for n in (1,2,3))
        r=[];b.events(r,e,3,"PASS")
        later=next(x for x in b.summarize(r) if x["phase"]=="serial-native-cut" and x["cuts"]==3)
        self.assertEqual(later["seconds_per_cut"],6.);self.assertEqual(later["normalization_cut_count"],1)
    def test_safe_fd_rejects_nonregular_size_and_mutation(self):
        import os,stat
        from types import SimpleNamespace
        base=dict(st_mode=stat.S_IFREG|0o600,st_size=2,st_dev=1,st_ino=2,st_mtime_ns=3,st_ctime_ns=4)
        for first,second in ((dict(base,st_mode=stat.S_IFIFO),base),(dict(base,st_size=b.MAX_BYTES+1),base),(base,dict(base,st_ino=9))):
            with patch.object(os,"open",return_value=9) as opened,patch.object(os,"fstat",side_effect=[SimpleNamespace(**first),SimpleNamespace(**second)]),patch.object(os,"read",side_effect=[b"ok",b""]),patch.object(os,"close") as closed,self.assertRaises(ValueError):
                b.read(Path("fixture"))
            self.assertTrue(opened.call_args.args[1] & os.O_NOFOLLOW)
            self.assertTrue(opened.call_args.args[1] & os.O_NONBLOCK)
            closed.assert_called_once_with(9)

    def test_workflow_preflight_hold(self):
        for receipt in ({"schema":"tmk.cad.bench.v1","status":"HOLD","scope":"preflight failed before native workload"},{"status":"HOLD","scope":"preflight or source setup failed"}):
            with patch.object(b,"data",return_value=receipt):r=b.analyze(Path("fixture"))
            self.assertEqual(r["status"],"HOLD");self.assertEqual(r["rows"],[]);self.assertEqual(r["summary"],[])
    def test_lane_key_provenance(self):
        self.assertEqual(b.key_provenance({"requested_keys":6},"historical"),{"requested_keys":6,"key_request_source":"historical-prefix"})
        for lane,preset,parts,expected in (("joined","extended54","right",27),("joined","narrow36","left,right,center",18),("joined","wide36","center",None),("compact","extended54","right",18),("compact","narrow36","center",None)):
            legacy={"preset":preset,"parts":parts,"requested_keys":21}
            new={"preset":preset,"parts":parts,"requested_keys_per_side":expected}
            self.assertEqual(b.key_provenance(legacy,lane)["requested_keys_per_side"],expected)
            self.assertEqual(b.key_provenance(legacy,lane)["legacy_requested_keys_not_used"],21)
            self.assertEqual(b.key_provenance(new,lane)["requested_keys_per_side"],expected)
            self.assertEqual(b.key_provenance(new,lane)["key_request_source"],"explicit-current-receipt")
            with self.assertRaises(ValueError):b.key_provenance(dict(new,requested_keys_per_side=21),lane)
            with self.assertRaises(ValueError):b.key_provenance(dict(new,requested_keys=21),lane)
        with self.assertRaises(ValueError):b.key_provenance({"requested_keys":6,"requested_keys_per_side":18},"historical")
        self.assertEqual(b.key_provenance({"requested_keys":21},"mesh"),{"legacy_requested_keys_not_used":21})
    def test_current_nested(self):
        k={"event":"stage_call","function":"cut","caller":"component","line":71,"context":{"i":1}}
        rows=[]
        with patch.object(b,"log_events",return_value=[dict(k,state="START"),dict(k,state="RETURN",wall_s=2.)]):self.assertFalse(b.current(rows,Path("/fake"),"current-right"))
        self.assertTrue(rows[0]["extra"]["inclusive"])
        with patch.object(b,"log_events",return_value=[dict(k,state="RETURN",wall_s=2.)]),self.assertRaises(ValueError):b.current([],Path("/fake"),"current-right")
if __name__=="__main__":unittest.main()

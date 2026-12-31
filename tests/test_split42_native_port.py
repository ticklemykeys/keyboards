"""Bounded source migration smoke, not a full standalone model or print release."""
import json,os,pathlib,subprocess,sys,tempfile,unittest
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parent.parent/"cad/v22/dec26-split-full-source-ci"
sys.path.insert(0,str(ROOT))
import split_full_ci as s
import cadquery as cq

class NativePortTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.p=pathlib.Path(self.tmp.name)
    def test_all_standalone_layouts_and_real_marker(self):
        for name,n in (("split36",18),("original42",21),("extended54",27)):
            keys=s.build_split_layout(name)
            self.assertEqual(len(keys),n)
            self.assertEqual(len({(round(k["x"],6),round(k["y"],6)) for k in keys}),n)
            for hand in ("left","right"):
                m=s.marker(keys[0],hand)
                self.assertTrue(s.valid(m));self.assertAlmostEqual(m.Volume(),3.141592653589793*.025**2*.25,places=10)
    def test_bounded_native_placed_cut_and_exact_readback(self):
        # Actual Split42 key pose+retention marker on a deliberately synthetic
        # single-key box, not the full board stock nor full lower negative.
        k=s.build_split_layout("original42")[0];h="right"
        base=s.placed(cq.Solid.makeBox(18,18,4,cq.Vector(-9,-9,0)),k,h)
        tool=s.placed(cq.Solid.makeCylinder(1.,4.,cq.Vector(0,0,0)),k,h)
        marker=s.marker(k,h);before=s.overlap(base,marker)
        cut=s.cut(base,tool);after=s.overlap(cut,marker)
        self.assertTrue(s.valid(cut));self.assertAlmostEqual(before,marker.Volume(),places=8)
        self.assertAlmostEqual(after,before,places=8);self.assertGreater(base.Volume()-cut.Volume(),1)
        report={};step=self.p/"one.step";mesh=self.p/"one.stl";proof=self.p/"proof.json"
        s.export_delivered_mesh(cut,step,mesh,report,proof)
        self.assertTrue(report["delivered_STEP_material_equivalence"]["passed"])
        self.assertEqual(report["raw_mesh_source"]["delivered_STEP_sha256"],s.sha(step))
        self.assertEqual(report["mesh_sha256"],s.sha(mesh))
        self.assertFalse(report["geometry_release"])
        raw=s.audit_delivered_mesh(mesh,report,proof)
        self.assertEqual(raw["components"],1);self.assertEqual(raw["boundary"],0)
        self.assertEqual(report["raw_audit_sha256"],s.sha(self.p/"raw-audit-run.log"))
        self.assertEqual(report["status"],"native generated raw pending independent audit") # final full-component proof never made here
        with self.assertRaises(ValueError):s.export_delivered_mesh(cut,step,mesh,report,proof)
        with self.assertRaises(ValueError):s.audit_delivered_mesh(mesh,report,proof)
    def test_wrong_step_shape_or_multiple_solids_hold(self):
        a=cq.Solid.makeBox(4,4,4);b=cq.Solid.makeBox(4,4,4,cq.Vector(1,0,0));step=self.p/"wrong.step"
        s.save_shape(b,step);_,e=s.exchange_report(a,step)
        self.assertFalse(e["passed"]);self.assertGreater(e["whole_exact_missing_mm3"],0);self.assertGreater(e["whole_exact_added_mm3"],0)
        multi=cq.Compound.makeCompound([a,b.translate((20,0,0))]);mp=self.p/"multi.step"
        cq.exporters.export(multi,str(mp))
        with self.assertRaises(ValueError):s.load(mp)
    def test_fail_before_tessellation_and_no_stale_proof(self):
        base=cq.Solid.makeBox(3,3,3);step=self.p/"hold.step";mesh=self.p/"hold.stl";proof=self.p/"proof.json"
        with patch.object(s,"exchange_report",return_value=(base,{"passed":False})):
            with self.assertRaises(ValueError):s.export_delivered_mesh(base,step,mesh,{},proof)
        self.assertTrue(step.exists());self.assertFalse(mesh.exists());self.assertFalse(json.loads(proof.read_text())["delivered_STEP_material_equivalence"]["passed"])
    def test_manifest_requires_all_exact_source_outputs(self):
        setup=self.p/"prepare";setup.mkdir()
        expected={'well-tool.step','rim-tool.step','left-stock.step','right-stock.step','left-well.step','right-well.step','lower-native-full.step','lower-native-clipped.step'}
        for name in expected:(setup/name).write_bytes(name.encode())
        rows=[{"path":name,"bytes":len(name),"sha256":s.sha(setup/name)} for name in sorted(expected)]
        with patch.dict(os.environ,{"GITHUB_SHA":"a"*40}):
            r={"schema":"tmk.native.split-preparation.v2","geometry_release":False,"source_only":True,"source_digest":s.source_digest(),"source_commit":"a"*40,"preset":"original42","status":"prepared","generated_inputs":rows}
            mp=setup/"manifest.json";mp.write_text(json.dumps(r));s.verify(self.p,"original42")
            r["generated_inputs"]=rows+rows[:1];mp.write_text(json.dumps(r))
            with self.assertRaises(ValueError):s.verify(self.p,"original42")
            r["generated_inputs"]=rows;mp.write_text(json.dumps(r));(setup/"left-stock.step").write_bytes(b"changed")
            with self.assertRaises(ValueError):s.verify(self.p,"original42")
        with patch.dict(os.environ,{"GITHUB_SHA":""}):
            with self.assertRaises(ValueError):s.source_commit()
if __name__=="__main__":unittest.main()

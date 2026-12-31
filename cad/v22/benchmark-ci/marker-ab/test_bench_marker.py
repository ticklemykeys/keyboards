"""Pure source/receipt precondition tests. No CAD kernel."""
import copy, json, tempfile, unittest, subprocess
from pathlib import Path
from bench_marker import admit_rows, classify, read_json, checked_file, global_status, sha, check_milestone, verify_source, source_digest, LANE, verify_runtime, RUNTIME_PINS, checked_leaf_mass

def row(key=1):
    return dict(stage="native key cut", hand="right", key=key, valid=True, solids=1,
                removed_mm3=1., marker_before_mm3=.00049087, marker_after_mm3=.00049087,
                marker_expected_mm3=.00049087)

class TestPreconditions(unittest.TestCase):
    def test_positive(self):
        self.assertEqual(len(admit_rows({"rows":[row(),row(2)]},"right",2)),2)
    def test_missing_or_wrong_order(self):
        for rows in ([row()], [row(2),row()]):
            with self.assertRaises(ValueError): admit_rows({"rows":rows},"right",2)
    def test_invalid_row(self):
        for field,value in (("valid",False),("solids",True),("hand","left"),("removed_mm3",0),
                            ("marker_after_mm3",0.),("marker_before_mm3",float("nan")),
                            ("marker_expected_mm3",True),("marker_expected_mm3",0.)):
            x=row();x[field]=value
            with self.subTest(field=field),self.assertRaises(ValueError): admit_rows({"rows":[x]},"right",1)
    def test_positive_threshold(self):
        self.assertTrue(classify(.00049087,.00049087))
        for v in (0.,True,float("inf"),float("nan"),.00049107):
            self.assertFalse(classify(v,.00049087))
    def test_hold_retained(self):
        gate={"passed":False,"whole_exact_missing_mm3":100.}
        self.assertEqual(global_status({"delivered_STEP_material_equivalence":gate}),("GLOBAL_HOLD_OR_UNFINISHED_EXCHANGE",gate))
        self.assertEqual(global_status({})[0],"GLOBAL_UNVERIFIED")
    def test_milestone_identity(self):
        pins={"count":3,"side":"right","source_commit":"a"*40,"source_digest":"b"*64,"variant":"extended54","files":{"right/checkpoint-03.step":"c"*64,"right/proof.json":"d"*64}}
        rows=[row(i) for i in (1,2,3)]
        m={"schema":"tmk.cad.prefix-ab.v1","status":"BASELINE_PREFIX_ONLY","source_commit":pins["source_commit"],"source_digest":pins["source_digest"],"variant":"extended54","part":"right","keys":3,"step_sha256":"c"*64,"proof_sha256_at_checkpoint":"d"*64,"rows":rows}
        check_milestone(m,pins,rows,3)
        for field,value in (("step_sha256","x"*64),("proof_sha256_at_checkpoint","e"*64),("keys",True),("part","left")):
            q=dict(m);q[field]=value
            with self.assertRaises(ValueError):check_milestone(q,pins,rows,3)
        q=dict(m);q["proof_sha256_at_checkpoint"]="e"*64
        check_milestone(q,pins,rows,6) # Exact pinned later proof rows prefix, not point-in-time identity.
    def test_json_refusal(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"x"
            for s in ('{"x":1,"x":2}','{"x":NaN}'):
                p.write_text(s)
                with self.assertRaises(ValueError):read_json(p)
    def test_leaf_tree_policy(self):
        def node(kind="solid", mass=1., children=(), valid=True, null=False):
            return dict(kind=kind,mass=mass,children=list(children),valid=valid,null=null)
        def measure(q):
            return checked_leaf_mass(q,kind=lambda s:s["kind"],children=lambda s:s["children"],
                is_valid=lambda s:s["valid"],is_null=lambda s:s["null"],same=lambda a,b:a is b,mass=lambda s:s["mass"])
        a=node();b=node(mass=2.)
        self.assertEqual(measure(node("compound",children=[a,b])),(3.,2))
        self.assertEqual(measure(node("compound")),(0.,0))
        for q in (node("compound",children=[a,a]),node("compound",children=[node("compound")]),
                  node("compsolid"),node("face"),node("solid",mass=0.),node("solid",mass=float("nan")),
                  node("solid",mass=float("inf")),node("solid",mass=-1.),node("solid",valid=False),
                  node("compound",children=[a,node("solid",null=True)]),node("solid",null=True)):
            with self.subTest(q=q), self.assertRaises(ValueError):measure(q)
    def test_runtime_pins(self):
        r={"platform":"Linux","machine":"x86_64","python":"3.12.16","packages":dict(RUNTIME_PINS)}
        verify_runtime(r)
        for field,value in (("platform","Windows"),("machine","aarch64"),("python","3.13.0"),("packages",{"cadquery":"2.7.1"})):
            q=dict(r);q[field]=value
            with self.assertRaises(ValueError):verify_runtime(q)
    def test_ignored_stale_bytecode_refused(self):
        with tempfile.TemporaryDirectory() as t:
            source=Path(t).resolve();lane=source/LANE;lane.mkdir(parents=True)
            (lane/"joined_full_ci.py").write_text("x=1\n")
            (source/".gitignore").write_text("__pycache__/\n*.pyc\n*.so\n")
            def git(*args):
                return subprocess.check_output(["git","-C",str(source),*args],text=True,stderr=subprocess.DEVNULL).strip()
            git("init");git("add",".");git("-c","user.name=test","-c","user.email=test@example.com","commit","-m","fixture")
            rev=git("rev-parse","HEAD");digest=source_digest(lane)
            self.assertEqual(verify_source(source,rev,digest),lane)
            for name in ("stale.pyc","shadow.so","__pycache__"):
                p=lane/name
                if name=="__pycache__":p.mkdir()
                else:p.write_bytes(b"stale")
                self.assertEqual(git("status","--porcelain","--untracked-files=all"),"")
                with self.subTest(name=name),self.assertRaises(ValueError):verify_source(source,rev,digest)
                if p.is_dir():p.rmdir()
                else:p.unlink()
    def test_pin_and_link(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();p=root/"x";p.write_text("a");h=sha(p)
            self.assertEqual(checked_file(root,"x",h),p)
            p.write_text("b")
            with self.assertRaises(ValueError):checked_file(root,"x",h)
            (root/"y").symlink_to(p)
            with self.assertRaises(ValueError):checked_file(root,"y",sha(p))

if __name__=="__main__":unittest.main()

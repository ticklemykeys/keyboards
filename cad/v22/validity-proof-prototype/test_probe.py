import sys, json, statistics, unittest, io
from unittest.mock import patch
import cadquery as cq
import OCP
from OCP.TopoDS import TopoDS_Shape
from OCP.BinTools import BinTools
from OCP.BOPAlgo import BOPAlgo_BOP, BOPAlgo_CUT
from validity_probe import original_valid, one_valid, timed_reference, timed_one
from residual_classifier import classify_result

box = lambda: cq.Solid.makeBox(10,10,10)
clean = dict(errors=False, warnings=False)
def compound(*shapes):
    return cq.Compound.makeCompound(shapes)
def fixtures():
    a = box()
    b = box().translate((20,0,0))
    face = a.Faces()[0]
    shell = cq.Shell.makeShell(a.Faces()[:-1])
    invalid_open_solid = cq.Solid.makeSolid(shell)
    inverted = cq.Shape.cast(a.wrapped.Reversed())
    pocket = a.cut(cq.Solid.makeCylinder(2,12,cq.Vector(5,5,-1)))
    return {
        "box": (a,1),
        "pocket": (pocket,1),
        "disjoint": (compound(a,b),2),
        "wrong_count": (compound(a,b),1),
        "same_alias_twice": (compound(a,a),1),
        "nested_empty": (compound(a,compound()),1),
        "empty": (compound(),0),
        "loose_face": (face,0),
        "loose_edge": (face.Edges()[0],0),
        "mixed": (compound(a,face),1),
        "open_shell": (shell,0),
        "open_solid": (invalid_open_solid,1),
        "inverted": (inverted,1),
    }
def snapshot(s):
    stream=io.BytesIO()
    BinTools.Write_s(s.wrapped,stream)
    return stream.getvalue()
def thaw(blob):
    raw=TopoDS_Shape()
    BinTools.Read_s(raw,io.BytesIO(blob))
    return cq.Shape.cast(raw)

def observed_cut(a,b):
    op=BOPAlgo_BOP()
    op.AddArgument(a.wrapped)
    op.AddTool(b.wrapped)
    op.SetOperation(BOPAlgo_CUT)
    op.SetNonDestructive(True)
    op.SetRunParallel(False)
    op.Perform()
    return op.Shape(),dict(errors=op.HasErrors(),warnings=op.HasWarnings())

class ProbeTests(unittest.TestCase):
    def test_reference_parity(self):
        for name,(shape,n) in fixtures().items():
            with self.subTest(name=name):
                original=original_valid(shape,n)
                self.assertEqual(original,one_valid(shape,n))
                self.assertEqual(original,timed_reference(shape,n)["valid"])
                self.assertEqual(original,timed_one(shape,n)["valid"])
    def test_independent_native_snapshots(self):
        for name in ("box","pocket","disjoint","mixed","open_solid","inverted"):
            with self.subTest(name=name):
                shape,n=fixtures()[name]
                blob=snapshot(shape)
                a,b=thaw(blob),thaw(blob)
                self.assertFalse(a.wrapped.IsPartner(b.wrapped))
                self.assertEqual(snapshot(a),snapshot(b))
                before=snapshot(a)
                self.assertEqual(original_valid(a,n),one_valid(b,n))
                self.assertEqual(before,snapshot(a))
                self.assertEqual(before,snapshot(b))
    def test_known_invalid_open_solid(self):
        shape,n=fixtures()["open_solid"]
        self.assertFalse(original_valid(shape,n))
        self.assertFalse(one_valid(shape,n))
    def test_actual_cut_controls(self):
        a,b=box(),box()
        s,report=observed_cut(a,b)
        self.assertEqual("EMPTY",classify_result(s,native_report=report)["status"])
        s,report=observed_cut(box(),box().translate((4,0,0)))
        row=classify_result(s,native_report=report)
        self.assertEqual("SINGLE_SOLID",row["status"])
        self.assertAlmostEqual(400.0,row["signed_mm3"],places=7)
        s,report=observed_cut(box(),box().translate((20,0,0)))
        row=classify_result(s,native_report=report)
        self.assertEqual("SINGLE_SOLID",row["status"])
        self.assertAlmostEqual(1000.0,row["signed_mm3"],places=7)
    def test_hold_receipts(self):
        for report in (None,{},dict(errors=False),dict(errors=True,warnings=False),
                       dict(errors=False,warnings=True),dict(errors=0,warnings=0)):
            self.assertEqual("HOLD",classify_result(box().wrapped,native_report=report)["status"])
    def test_rejected_shapes(self):
        f=fixtures()
        for name in ("disjoint","same_alias_twice","nested_empty","loose_face","loose_edge",
                     "mixed","open_shell","open_solid","inverted"):
            with self.subTest(name=name):
                self.assertEqual("HOLD",classify_result(f[name][0].wrapped,native_report=clean)["status"])
        self.assertEqual("HOLD",classify_result(TopoDS_Shape(),native_report=clean)["status"])
    def test_nonfinite_volume(self):
        for value in (float("nan"),float("inf"),-float("inf"),0.0,-1.0):
            with patch.object(cq.Shape,"Volume",return_value=value):
                self.assertEqual("HOLD",classify_result(box().wrapped,native_report=clean)["status"])
    def test_budget(self):
        for budget in (0,-1,True,1,4097):
            self.assertEqual("HOLD",classify_result(compound(box()).wrapped,
                native_report=clean,occurrence_limit=budget)["status"])
    def test_fresh_analyzer(self):
        a=box()
        self.assertTrue(one_valid(a,1))
        b=fixtures()["open_solid"][0]
        self.assertFalse(one_valid(b,1))
        self.assertTrue(one_valid(a,1))

def bench():
    for n in (1,6,12):
        cutters=[cq.Solid.makeCylinder(1,4,cq.Vector(3+4*i,5,-1)) for i in range(n)]
        shape=cq.Solid.makeBox(4*n+4,10,3).cut(*cutters)
        assert original_valid(shape)
        blob=snapshot(shape)
        a,b=[],[]
        for i in range(7):
            for fn,out in ((timed_reference,a),(timed_one,b))[::(-1 if i%2 else 1)]:
                fresh=thaw(blob)
                before=snapshot(fresh)
                row=fn(fresh)
                assert row["valid"] and before==snapshot(fresh)
                out.append(row)
        def med(rows): return {k:statistics.median(x[k] for x in rows)
                 for k in rows[0] if k.endswith("_s")}
        print(json.dumps(dict(cylinder_cuts=n,faces=len(shape.Faces()),
              reference=med(a),one=med(b),runtime=[cq.__version__,OCP.__version__,sys.version])))
if __name__=="__main__":
    if sys.argv[1:] == ["--bench"]:
        bench()
    else:
        unittest.main()

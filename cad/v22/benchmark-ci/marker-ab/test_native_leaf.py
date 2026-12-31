"""Tiny synthetic OCP result containers only; no real board or Boolean replay."""
import unittest
from bench_marker import native_result_mass
try:
    import cadquery as cq
    from OCP.BRep import BRep_Builder
    from OCP.TopoDS import TopoDS_Compound,TopoDS_Shape
except ImportError:
    cq=None

@unittest.skipIf(cq is None,"native dependencies unavailable")
class TestNativeLeaf(unittest.TestCase):
    def compound(self,*shapes):
        b=BRep_Builder();q=TopoDS_Compound();b.MakeCompound(q)
        for s in shapes:b.Add(q,s)
        return q
    def test_positive_and_empty_root(self):
        a=cq.Solid.makeBox(1,1,1).wrapped
        b=cq.Solid.makeBox(1,1,1,cq.Vector(3,0,0)).wrapped
        self.assertEqual(native_result_mass(self.compound()),(0.,0))
        v,n=native_result_mass(self.compound(a,b))
        self.assertEqual(n,2);self.assertAlmostEqual(v,2.)
    def test_duplicate_empty_mixed_null_refused(self):
        a=cq.Solid.makeBox(1,1,1)
        aa=a.wrapped
        for q in (self.compound(aa,aa),self.compound(aa,self.compound()),self.compound(aa,a.Faces()[0].wrapped),TopoDS_Shape()):
            with self.subTest(shape=q),self.assertRaises(ValueError):native_result_mass(q)
if __name__=="__main__":unittest.main()

"""Intentionally malformed negative controls never reach a Boolean."""

import unittest
from OCP.BRep import BRep_Builder, BRep_Tool
from OCP.TopoDS import TopoDS_Shell, TopoDS_Solid
from OCP.gp import gp_Vec2d, gp_Vec
from bench import box, cq
from test_certificate import result


def rebuild(flip=False):
    a = box(8, 6, 4)
    shell = TopoDS_Shell()
    s = TopoDS_Solid()
    tool = BRep_Builder()
    tool.MakeShell(shell)
    tool.MakeSolid(s)
    for i, f in enumerate(reversed(a.Faces())):
        tool.Add(shell, f.wrapped.Reversed() if flip and i == 2 else f.wrapped)
    shell.Closed(True)
    tool.Add(s, shell)
    return cq.Shape.cast(s)


class Topology(unittest.TestCase):
    def test_reorder(self):
        self.assertEqual(result(box(8, 6, 4), rebuild())["status"], "CERTIFIED")

    def test_flip(self):
        self.assertEqual(result(box(8, 6, 4), rebuild(True))["status"], "HOLD")

    def test_subtolerance_curve_offset(self):
        for planar in (True, False):
            a = box(8, 6, 4)
            face = a.Faces()[0]
            f = face.wrapped
            e = face.Edges()[0].wrapped
            if planar:
                c = BRep_Tool.CurveOnSurface_s(e, f, 0.0, 0.0).Copy()
                c.Translate(gp_Vec2d(2**-28, 0))
                BRep_Builder().UpdateEdge(e, c, f, 1e-7)
            else:
                c = BRep_Tool.Curve_s(e, 0.0, 0.0).Copy()
                c.Translate(gp_Vec(2**-28, 0, 0))
                BRep_Builder().UpdateEdge(e, c, 1e-7)
            self.assertEqual(
                result(a, box(8, 6, 4)), dict(status="HOLD", reason="inexact trim")
            )


if __name__ == "__main__":
    unittest.main()

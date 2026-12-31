"""Exact regular-set comparison on a restricted class of in-memory OCCT solids."""

import math, sys, json
from fractions import Fraction as Q
from collections import defaultdict
import numpy as np
from OCP.BRep import BRep_Tool as T
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.Geom import Geom_Plane, Geom_Line
from OCP.Geom2d import Geom2d_Line
from OCP.TopAbs import (
    TopAbs_SOLID,
    TopAbs_SHELL,
    TopAbs_FACE,
    TopAbs_WIRE,
    TopAbs_EDGE,
    TopAbs_VERTEX,
    TopAbs_FORWARD as F,
    TopAbs_REVERSED as R,
)
from OCP.TopoDS import TopoDS, TopoDS_Iterator


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def sense(s):
    need(s.Location().IsIdentity(), "nonidentity placement")
    need(s.Orientation() in (F, R), "orientation")
    return 1 if s.Orientation() == F else -1


def children(s, kind, cast):
    it = TopoDS_Iterator(s, True, True)
    out = []
    while it.More():
        v = it.Value()
        need(v.ShapeType() == kind, "unexpected topology")
        sense(v)
        if kind in (TopAbs_VERTEX, TopAbs_EDGE, TopAbs_FACE):
            need(0 < v.TShape().Tolerance() <= 1e-7, "raw tolerance")
        out.append(cast(v))
        it.Next()
    need(out, "empty topology")
    return out


def exact(x):
    # Lossless fast case. Never round a noninteger.
    return int(x) if x.is_integer() else Q(x)


def vec(v):
    return tuple(map(exact, v.Coord()))


def axis(v):
    need(
        sum(abs(x) for x in v) == 1 and all(x in (-1, 0, 1) for x in v),
        "nonaxial frame",
    )
    return next(i for i, x in enumerate(v) if x)


def point(line, t):
    p = line.Position()
    a, d = vec(p.Location()), vec(p.Direction())
    axis(d)
    return tuple(x + t * y for x, y in zip(a, d))


def extract(s):
    need(s.ShapeType() == TopAbs_SOLID and sense(s) == 1, "solid orientation/type")
    shells = children(s, TopAbs_SHELL, TopoDS.Shell_s)
    need(len(shells) == 1 and sense(shells[0]) == 1 and shells[0].Closed(), "shell")
    faces = children(shells[0], TopAbs_FACE, TopoDS.Face_s)
    need(len(faces) <= 4096, "face budget")
    vertices = {}
    edges = defaultdict(list)
    patches = []
    for fi, f in enumerate(faces):
        plane = T.Surface_s(f)
        need(type(plane) is Geom_Plane, "surface")
        frame = plane.Position()
        o, x, y, z = map(
            vec,
            (
                frame.Location(),
                frame.XDirection(),
                frame.YDirection(),
                frame.Direction(),
            ),
        )
        k = axis(z)
        i, j = (k + 1) % 3, (k + 2) % 3
        need(len({axis(x), axis(y), k}) == 3, "plane frame")
        normal = sense(f) * (x[i] * y[j] - x[j] * y[i])
        loops = []
        for w in children(f, TopAbs_WIRE, TopoDS.Wire_s):
            links = {}
            for e in children(w, TopAbs_EDGE, TopoDS.Edge_s):
                need(
                    not T.Degenerated_s(e)
                    and T.SameRange_s(e)
                    and T.SameParameter_s(e)
                    and not T.IsClosed_s(e, f),
                    "edge flags/seam",
                )
                line = T.Curve_s(e, 0.0, 0.0)
                uv = T.CurveOnSurface_s(e, f, 0.0, 0.0)
                need(type(line) is Geom_Line and type(uv) is Geom2d_Line, "curve")
                ab = T.Range_s(e)
                need(ab == T.Range_s(e, f) and ab[0] < ab[1], "ranges")
                vs = children(e, TopAbs_VERTEX, TopoDS.Vertex_s)
                need(len(vs) == 2 and sum(map(sense, vs)) == 0, "endpoints")
                ends = []
                for v in sorted(vs, key=sense, reverse=True):
                    t = exact(ab[0 if sense(v) == sense(e) else 1])
                    p = vec(T.Pnt_s(v))
                    u, b = point(uv, t)
                    need(
                        p
                        == point(line, t)
                        == tuple(o[h] + x[h] * u + y[h] * b for h in range(3)),
                        "inexact trim",
                    )
                    need(exact(T.Parameter_s(v, e)) == t, "vertex parameter")
                    need(vertices.setdefault(p, v).IsSame(v), "unshared vertex")
                    ends.append(p)
                a, b = ends
                need(a != b and a not in links, "wire branching")
                links[a] = b
                edges[tuple(sorted(ends))].append((e, fi))
            need(
                len(links) == 4 and set(links) == set(links.values()),
                "nonrectangular wire",
            )
            a = min(links)
            order = []
            for _ in range(4):
                order.append(a)
                a = links[a]
            need(len(set(order)) == 4 and a == order[0], "wire cycle")
            u, v = [sorted({p[h] for p in order}) for h in (i, j)]
            need(len(u) == len(v) == 2, "rectangle")
            area = sum(p[i] * q[j] - p[j] * q[i] for p, q in links.items())
            need(abs(area) == 2 * (u[1] - u[0]) * (v[1] - v[0]), "winding")
            loops.append((1 if area * normal > 0 else -1, *u, *v))
        outside = [r for r in loops if r[0] == 1]
        need(len(outside) == 1, "outer wire")
        _, l, h, d, t = outside[0]
        holes = sorted(r for r in loops if r[0] < 0)
        active = []
        for _, left, right, bottom, top in holes:
            active = [(end, low, high) for end, low, high in active if end >= left]
            need(
                all(high < bottom or low > top for _, low, high in active),
                "touching holes",
            )
            active.append((right, bottom, top))
        for r in loops:
            sign, a, b, c, g = r
            need(sign == 1 or l < a < b < h and d < c < g < t, "hole containment")
            patches.append((k, o[k], int(normal), r))
            need(len(patches) <= 10000, "loop budget")
    for uses in edges.values():
        need(len(uses) == 2, "edge incidence")
        (a, m), (b, n) = uses
        need(m != n and a.IsSame(b) and sense(a) == -sense(b), "edge adjacency")
    need(BRepCheck_Analyzer(s, True, False, True).IsValid(), "invalid BRep")
    return patches, vertices.keys()


def occupied(patches, index, shape):
    # Each planar rectangle contributes four impulses to its two-dimensional
    # difference array. Integrate the signed jumps from minus infinity.
    reference = None
    for k in range(3):
        i, j = (k + 1) % 3, (k + 2) % 3
        jump = np.zeros(shape, dtype=np.int32)
        count = np.zeros_like(jump)
        for axis_id, level, n, (sign, a, b, c, d) in patches:
            if axis_id != k:
                continue
            pos = [0] * 3
            pos[k] = index[k][level]
            for u, v, w in ((a, c, 1), (a, d, -1), (b, c, -1), (b, d, 1)):
                pos[i], pos[j] = index[i][u], index[j][v]
                jump[tuple(pos)] -= w * sign * n
                count[tuple(pos)] += w * sign
        for arr in (count, jump):
            for h in (i, j):
                arr.cumsum(axis=h, out=arr)
        need(
            count.min() >= 0 and count.max() <= 1 and np.array_equal(count, abs(jump)),
            "overlap",
        )
        jump.cumsum(axis=k, out=jump)
        need(
            jump.min() == 0 and jump.max() == 1 and not jump.take(-1, axis=k).any(),
            "unbounded or inverted",
        )
        if reference is None:
            reference = jump
        else:
            need(np.array_equal(reference, jump), "inconsistent occupancy")
    return reference


def compare(a, b, unit_a, unit_b):
    try:
        need(unit_a == unit_b == "mm", "require verified millimetres")
        need(not a.IsPartner(b), "aliased operands")
        left, p = extract(a)
        right, q = extract(b)
        grid = [sorted(set(d)) for d in zip(*p, *q)]
        dims = tuple(map(len, grid))
        need(math.prod(dims) <= 1000000, "grid budget")
        index = [{v: h for h, v in enumerate(d)} for d in grid]
        x, y = [occupied(model, index, dims) for model in (left, right)]
        if np.array_equal(x, y):
            return dict(status="CERTIFIED", grid=dims)
        cell = np.unravel_index((x != y).argmax(), dims)
        return dict(
            status="DIFFERENT",
            open_mm=[[str(d[h]), str(d[h + 1])] for d, h in zip(grid, cell)],
            inside=[int(x[cell]), int(y[cell])],
        )
    except Exception as err:
        return dict(status="HOLD", reason=str(err) or type(err).__name__)


if __name__ == "__main__":
    try:
        from OCP.BinTools import BinTools
        from OCP.TopoDS import TopoDS_Shape

        def read(path):
            s = TopoDS_Shape()
            BinTools.Read_s(s, path)
            need(not s.IsNull(), "null shape")
            return s

        _, a, ua, b, ub = sys.argv
        result = compare(read(a), read(b), ua, ub)
    except Exception as exc:
        result = dict(status="HOLD", reason=str(exc))
    print(json.dumps(result))
    sys.exit({"CERTIFIED": 0, "DIFFERENT": 1, "HOLD": 2}[result["status"]])

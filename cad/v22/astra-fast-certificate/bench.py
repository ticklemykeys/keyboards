"""Linux. Run only on generated trusted fixtures. Each arm runs in a fresh process."""

import os, sys, resource, time, json, subprocess, hashlib, platform
from pathlib import Path
from importlib.metadata import version
import cadquery as cq
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.BinTools import BinTools
from OCP.TopoDS import TopoDS_Shape, TopoDS_Iterator
from OCP.TopAbs import TopAbs_COMPOUND, TopAbs_SOLID
from certificate import compare, need

box = cq.Solid.makeBox


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def freeze(a, path):
    need(BinTools.Write_s(a.wrapped, str(path)) != False, "write")


def thaw(p):
    s = TopoDS_Shape()
    BinTools.Read_s(s, str(p))
    need(not s.IsNull(), "read")
    return cq.Shape.cast(s)


def plate(n=1, reverse=False, shift=0, size=2):
    cuts = [box(size, 2, 4, (2 + 5 * h + shift, 2, 0)) for h in range(n)]
    return box(140, 10, 4).cut(*(cuts[::-1] if reverse else cuts)).Solids()[0]


def step(a, d):
    freeze(a, d / "a")
    a.exportStep(str(d / "delivery.step"))
    return cq.importers.importStep(str(d / "delivery.step")).val()


def stats(a):
    bb = a.BoundingBox()
    return [
        a.Volume(),
        a.Area(),
        *[getattr(bb, k) for k in ("xmin", "ymin", "zmin", "xmax", "ymax", "zmax")],
    ]


def fixtures(name, d):
    a = box(10, 8, 4)
    if name.startswith("scale"):
        a = plate(int(name[5:]))
    elif name == "order":
        return plate(6), plate(6, True)
    elif name == "move":
        return plate(), plate(shift=1)
    elif name == "swap":
        return (
            plate(size=1).cut(box(3, 2, 4, (8, 2, 0))).Solids()[0],
            plate(size=3).cut(box(1, 2, 4, (8, 2, 0))).Solids()[0],
        )
    elif name == "pocket":
        return a, a.cut(box(1, 1, 1 / 1024, (2, 2, 4 - 1 / 1024))).Solids()[0]
    elif name == "tiny":
        return plate(size=1 / 1024), box(140, 10, 4)
    elif name == "split":
        return a, box(5, 8, 4).fuse(box(5, 8, 4, (5, 0, 0))).Solids()[0]
    elif name == "placement":
        return a, a.moved(cq.Location((1, 0, 0)))
    elif name == "rotated":
        return a, box(8, 10, 4)
    elif name == "seam":
        a = cq.Solid.makeCylinder(3, 5)
    elif name == "sphere":
        a = cq.Solid.makeSphere(3, angleDegrees1=-90)
    elif name == "spline":
        a = (
            cq.Workplane()
            .moveTo(0, 0)
            .spline([(2, 1), (4, 0), (6, 1)], includeCurrent=True)
            .lineTo(6, 5)
            .lineTo(0, 5)
            .close()
            .extrude(2)
            .val()
        )
    elif name == "overrun":
        a = a.cut(box(2, 2, 6, (2, 2, -1))).Solids()[0]
    elif name == "inverted":
        return a, cq.Shape.cast(a.wrapped.Reversed())
    elif name == "units":
        return a, box(10, 8, 4)
    elif name != "plain":
        raise ValueError(name)
    return a, step(a, d)


def valid(a):
    return a.isValid() and len(a.Solids()) == 1 and a.Volume() > 0


def leaves(s):
    if s.ShapeType() == TopAbs_SOLID:
        return 1
    need(s.ShapeType() == TopAbs_COMPOUND, "loose result")
    it = TopoDS_Iterator(s)
    n = 0
    while it.More():
        n += leaves(it.Value())
        it.Next()
    return n


def run(d, arm, reps):
    meta = json.loads((d / "meta").read_text())
    rows = []
    for rep in range(reps):
        need(all(sha(d / k) == v for k, v in meta["files"].items()), "input drift")
        a, b = [thaw(d / k) for k in "ab"]
        if arm == "cert":
            t = time.perf_counter()
            row = compare(a.wrapped, b.wrapped, "mm", meta["unit"])
            row["ms"] = 1000 * (time.perf_counter() - t)
            need(row["status"] == meta["expect"], str(row))
        else:
            if arm == "ba":
                a, b = b, a
            need(valid(a) and valid(b), "invalid operand")
            op = BRepAlgoAPI_Cut()
            t = time.perf_counter()
            r = a._bool_op((a,), (b,), op, parallel=False)
            ms = 1000 * (time.perf_counter() - t)
            freeze(r, d / (arm + str(rep)))
            need(op.IsDone() and r.isValid(), "invalid result")
            n = leaves(r.wrapped)
            v = r.Volume() if n else 0.0
            need(0 <= v < float("inf") and (not n or v > 0), "invalid mass")
            row = dict(ms=ms, solids=n, mm3=v)
        rows.append(row)
        print(
            json.dumps(
                dict(
                    arm=arm,
                    row=row,
                    rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                )
            ),
            flush=True,
        )


def trial(name, d, expect, reps=3, custom=None):
    d.mkdir()
    a, b = fixtures(name, d) if custom is None else custom(d)
    if not (d / "a").exists():
        freeze(a, d / "a")
    freeze(b, d / "b")
    meta = dict(
        expect=expect,
        unit="in" if name == "units" else "mm",
        files={p.name: sha(p) for p in d.iterdir()},
        stats=[stats(thaw(d / k)) for k in "ab"],
    )
    (d / "meta").write_text(json.dumps(meta))
    results = {}
    for arm in (["cert"] if name in ("inverted", "units") else ["cert", "ab", "ba"]):
        log = d / (arm + ".jsonl")
        with log.open("x") as out:
            subprocess.run(
                [sys.executable, "-B", __file__, str(d), arm, str(reps)],
                stdout=out,
                stderr=subprocess.STDOUT,
                timeout=90,
                check=True,
            )
        results[arm] = [json.loads(s) for s in log.read_text().splitlines()]
        if arm != "cert" and expect == "CERTIFIED":
            need(all(r["row"]["solids"] == 0 for r in results[arm]), "contradiction")
    if expect == "DIFFERENT":
        need(
            all(
                results["ab"][h]["row"]["mm3"] + results["ba"][h]["row"]["mm3"] > 0
                for h in range(reps)
            ),
            "missing witness",
        )
    print(
        name,
        [
            (
                k,
                round(v[0]["row"]["ms"], 2),
                v[0]["row"].get("reason", v[0]["row"].get("mm3")),
            )
            for k, v in results.items()
        ],
        flush=True,
    )


if __name__ == "__main__":
    if len(sys.argv) == 4:
        run(Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]))
    else:
        dest = Path(sys.argv[1])
        dest.mkdir()
        (dest / "runtime").write_text(
            json.dumps(
                [
                    sys.version,
                    platform.platform(),
                    {
                        k: version(k)
                        for k in ["cadquery", "cadquery-ocp", "numpy", "scipy", "vtk"]
                    },
                    {p.name: sha(p) for p in Path(__file__).parent.glob("*.py")},
                ]
            )
        )
        cases = {
            "CERTIFIED": "plain scale1 scale3 scale6 scale12 scale27 order split",
            "DIFFERENT": "move swap pocket tiny rotated",
            "HOLD": "units inverted placement overrun seam sphere spline",
        }
        for outcome, names in cases.items():
            for name in names.split():
                if not os.getenv("CASE") or name in os.environ["CASE"].split():
                    trial(name, dest / name, outcome)

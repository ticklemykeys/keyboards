"""Paired comparison including exactly one geometric validation per input."""

import json, sys, time, resource
from pathlib import Path
from bench import thaw, sha, need, compare, BRepAlgoAPI_Cut, leaves
from certificate import BRepCheck_Analyzer


def benchmark(d):
    meta = json.loads((d / "meta").read_text())
    need(
        meta["expect"] == "CERTIFIED" and meta["unit"] == "mm",
        "requires equal mm control",
    )
    for rep in range(6):
        row = {"case": d.name, "rep": rep}
        for arm in (["cut", "cert"] if rep % 2 else ["cert", "cut"]):
            need(all(sha(d / k) == v for k, v in meta["files"].items()), "input drift")
            a, b = [thaw(d / k) for k in "ab"]
            if arm == "cert":
                start = time.perf_counter()
                result = compare(a.wrapped, b.wrapped, "mm", "mm")
                row["certificate"] = 1000 * (time.perf_counter() - start)
                need(result["status"] == "CERTIFIED", str(result))
            else:
                start = time.perf_counter()
                need(
                    all(
                        BRepCheck_Analyzer(s.wrapped, True, False, True).IsValid()
                        for s in (a, b)
                    ),
                    "invalid input",
                )
                row["validation"] = 1000 * (time.perf_counter() - start)
                for k in ("ab", "ba"):
                    if k == "ba":
                        b, a = [thaw(d / key) for key in "ab"]
                    op = BRepAlgoAPI_Cut()
                    start = time.perf_counter()
                    out = a._bool_op((a,), (b,), op, parallel=False)
                    row[k] = 1000 * (time.perf_counter() - start)
                    need(
                        op.IsDone() and out.isValid() and leaves(out.wrapped) == 0,
                        "nonempty or invalid cut",
                    )
        row["rss_kib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        print(json.dumps(row), flush=True)


if __name__ == "__main__":
    for n in [1, 3, 6, 12, 27]:
        benchmark(Path(sys.argv[1]) / f"scale{n}")

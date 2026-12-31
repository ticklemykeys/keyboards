"""Isolated advisory experiment: reuse one analyzer for one unchanged root.

Original reference is family_proof.valid at keyboards commit 749f92079.
This is not a production gate. Callers must exclude concurrent mutation.
No analyzer is returned or retained between calls.
"""
from time import perf_counter
from OCP.BRepCheck import BRepCheck_Analyzer

def original_valid(s, n=1):
    # Exact family_proof.valid predicate, not a stricter material classifier.
    return s.isValid() and len(s.Solids()) == n and all(x.isValid() for x in s.Solids())

def _analyze_once(s, n, clock):
    t = clock()
    analyzer = BRepCheck_Analyzer(s.wrapped)
    init = clock() - t
    t = clock()
    root = analyzer.IsValid()
    root_seconds = clock() - t
    solids_seconds = 0.0
    query_seconds = 0.0
    count = None
    result = False
    if root:
        t = clock()
        solids = s.Solids()
        count = len(solids)
        solids_seconds = clock() - t
        if count == n:
            t = clock()
            result = all(analyzer.IsValid(x.wrapped) for x in solids)
            query_seconds = clock() - t
    return dict(valid=bool(result), root_valid=bool(root),
                solid_count=count, init_s=init, root_query_s=root_seconds,
                enumerate_s=solids_seconds, solid_query_s=query_seconds)

def one_valid(s, n=1):
    return _analyze_once(s, n, perf_counter)["valid"]

def timed_one(s, n=1):
    t = perf_counter()
    r = _analyze_once(s, n, perf_counter)
    r["total_s"] = perf_counter()-t
    return r

def timed_reference(s, n=1):
    # Keep reference construction order, two Solids() calls, and short circuit.
    t = perf_counter()
    start = perf_counter()
    analyzer = BRepCheck_Analyzer(s.wrapped)
    init = perf_counter()-start
    start = perf_counter()
    root = analyzer.IsValid()
    root_seconds = perf_counter()-start
    count = None
    enumeration = 0.0
    solid_init = 0.0
    solid_query = 0.0
    result = False
    if root:
        start = perf_counter()
        count = len(s.Solids())
        enumeration += perf_counter()-start
        if count == n:
            start = perf_counter()
            solids = s.Solids()
            enumeration += perf_counter()-start
            result = True
            for x in solids:
                start = perf_counter()
                independent = BRepCheck_Analyzer(x.wrapped)
                solid_init += perf_counter()-start
                start = perf_counter()
                ok = independent.IsValid()
                solid_query += perf_counter()-start
                if not ok:
                    result = False
                    break
    return dict(valid=bool(result), root_valid=bool(root),
                solid_count=count, init_s=init, root_query_s=root_seconds,
                enumerate_s=enumeration, solid_init_s=solid_init,
                solid_query_s=solid_query, total_s=perf_counter()-t)

"""Read-only review gate: pinned catalog schema and repository-aware source link.
Never allocates, reads user media, changes a Git ref, or promotes print artifacts.
The schema check is not a substitute for independent full ledger replay.
"""
from copy import deepcopy
from pathlib import Path
from urllib.parse import quote
import argparse
import catalog_cutover_plan as P
import current_catalog_proposal as C
import current_catalog_writer as N
import registry as R

def source_url(row, heritage):
    """For use only on rows returned by verified merged catalog replay.

    The historical renderer uses a global source_repository. Explicitly
    discriminate exact historical rows from the sole reviewed v2 addition.
    A row matching a known ID but differing in any metadata fails closed.
    """
    R.need(heritage['source_repository']==P.UPSTREAM,'unexpected historical repository')
    old={r['part_number']:r for r in heritage['parts']}
    R.need(len(old)==len(heritage['parts']),'duplicate historical IDs')
    existing=old.get(row['part_number'])
    if existing is not None:
        R.need(row==existing,'historical catalog identity must not be relabeled')
        repo=P.UPSTREAM
    else:
        R.need(row==N.catalog_row(row['part_number'],C.BRIDGE_INTENT),
               'unknown or changed current source row')
        R.need(row['part_number'] not in {r['part_number'] for r in heritage.get('reserved_provisional_ids',[])},
               'historical reserved ID')
        repo=P.CURRENT
    src=row['source']
    path=R.path_safe(src['path']).as_posix()
    R.need(path.startswith('cad/') and R.hash40(src['commit']),'invalid source link')
    kind='blob' if '.' in Path(path).name else 'tree'
    return f'https://github.com/{repo}/{kind}/{src["commit"]}/{quote(path,safe="/")}'

def verify_historical_schema(upstream):
    """Exact immutable data and validators; no expensive CAD/genesis bootstrap."""
    P.origin(upstream,P.UPSTREAM)
    src=R.Source(upstream,upstream,P.BASE)
    for path,expected in P.PINS.items():
        raw,pin=src.immutable(path)
        R.need(pin['object_sha']==expected and R.blob(raw)==expected,'immutable historical pin mismatch')
    legacy=R.parse(src.immutable(R.CAT)[0])
    heritage=R.parse(src.immutable(R.SUCCESSOR)[0])
    catalog=src.module(R.TOOLS)
    fit=src.module(R.FIT)
    for doc in (legacy,heritage):
        catalog.validate(doc)
        groups,row_errors,group_errors=fit.fit_contract(doc)
        # The base catalog predates signed fit metadata: only the successor
        # is subjected to full signed fit validation.
        if doc is heritage:
            R.need(not row_errors and not group_errors,'historical signed-fit catalog mismatch')
        R.need(len(doc['parts'])==155 and len({r['part_number'] for r in doc['parts']})==155,
               'unexpected historical catalog cardinality')
    historical_ids={r['part_number'] for r in heritage['parts']}
    reserved={r['part_number'] for r in heritage.get('reserved_provisional_ids',[])}
    # Synthetic test row, never proposed or reserved. This is not an ID finder.
    synthetic='TMK-2999'
    R.need(synthetic not in historical_ids|reserved,'fixture ID occupied; choose separate reviewed fixture')
    row=N.catalog_row(synthetic,C.BRIDGE_INTENT)
    merged=deepcopy(heritage);merged['parts'].append(row)
    catalog.validate(merged)
    groups,row_errors,group_errors=fit.fit_contract(merged)
    R.need(not row_errors and not group_errors,'merged signed fit invalid')
    R.need(R.fit_record(row)==C.BRIDGE_INTENT['fit'] and row['label']['status']=='required_unimplemented'
           and row['release'] is False,'fixture row contains false release/fit claim')
    R.need(all(source_url(r,heritage).startswith('https://github.com/'+P.UPSTREAM+'/')
               for r in heritage['parts']),'legacy links mismatch')
    R.need(source_url(row,heritage)==f'https://github.com/{P.CURRENT}/blob/{C.BRIDGE["commit"]}/{C.BRIDGE["path"]}',
           'current source link mismatch')
    for forged in (row|{'source':heritage['parts'][0]['source']},
                   heritage['parts'][0]|{'revision':'R99'}):
        try: source_url(forged,heritage)
        except ValueError: pass
        else: raise ValueError('forged catalog source/revision accepted')
    # Independent real catalog validator must reject duplicate identity.
    dup=deepcopy(merged);dup['parts'].append(row)
    try: catalog.validate(dup)
    except AssertionError: pass
    else: raise ValueError('duplicate catalog identity passed')
    return {'historical_rows':155,'fixture_rows':156,'fit_groups':len(heritage['fit_groups']),
            'schema':'PASS','links':'PASS','full_ledger_replay':'NOT_RUN',
            'allocation':False,'release':False}

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--upstream-repo',type=Path,required=True)
    print(verify_historical_schema(ap.parse_args().upstream_repo.resolve()))

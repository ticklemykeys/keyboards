"""Read-only verification of the sole canonical authority and historic catalog.
No ID allocation, writer, artifact export or native CAD."""
from pathlib import Path
import argparse,json
import registry as R
import catalog_cutover_plan as P
ROOT=Path(__file__).resolve().parent
def verify(upstream,current):
    P.origin(upstream,P.UPSTREAM);P.origin(current,P.CURRENT)
    P.need(ROOT==current.resolve()/P.REG.rstrip('/'),'run from actual current authority checkout')
    # Marker and delta are source records already committed in this checkout.
    def committed(name):
        raw=(ROOT/name).read_bytes();obj=P.git(current,'rev-parse','HEAD:'+P.REG+name)
        P.need(R.blob(raw)==obj,'uncommitted authority data '+name);return R.parse(raw)
    a=committed('authority.json');d=committed('catalog-deltas.json')
    P.need(a['state']=='SOLE_CANONICAL_AUTHORITY' and a['authoritative_repository']==P.CURRENT and a['authoritative_branch']=='main' and a['legacy_repository']==P.UPSTREAM and a['legacy_branch']=='feat/portajohn-v22-native' and a['legacy_snapshot']==P.OLD_STOP and a['legacy_genesis_source']==P.BASE and a['ledger_event_count']==P.STOP_COUNT and a['ledger_head_sha256']==P.STOP_HEAD and a['ledger_bytes_sha256']==P.STOP_BYTES and a['catalog_deltas']=='catalog-deltas.json' and a['allocation_enabled'] is False and a['release'] is False,'unexpected authority state')
    freeze=a['legacy_frozen_commit']
    P.need(R.hash40(freeze) and P.git(upstream,'rev-parse',freeze+'^')==P.OLD_STOP,'frozen legacy commit lineage')
    frozen=R.Source(upstream,upstream,freeze)
    raw,_=frozen.immutable(P.REG+'authority.json');old=R.parse(raw)
    P.need(old['state']=='HISTORICAL_ONLY' and old['legacy_snapshot']==P.OLD_STOP and old['authoritative_repository']==P.CURRENT and old['authoritative_branch']=='main' and old['ledger_event_count']==P.STOP_COUNT and old['ledger_head_sha256']==P.STOP_HEAD and old['ledger_bytes_sha256']==P.STOP_BYTES and old['allocation_enabled'] is False,'legacy freeze mismatch')
    raw,_=frozen.immutable(P.REG+'registry.py')
    import ast
    node=next(n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name=='allocate')
    P.need(len(node.body)==2 and isinstance(node.body[-1],ast.Raise),'legacy allocator is not fail closed')
    P.need(d=={'schema':'tmk.catalog.authoritative-deltas.v1','historical_head':P.STOP_HEAD,'records':[]},'new ledger event policy not yet enabled')
    state=P.historical(upstream)
    src=R.Source(upstream,upstream,P.BASE)
    catalog=R.parse(src.immutable(R.SUCCESSOR)[0])
    # Historical user-facing index only. No private proof or generated asset bytes copied.
    rows=[]
    for x in catalog['parts']:
        part=x['part_number']
        rows.append({'part_number':part,'selected_revision':x['revision'],
                     'latest_reserved_revision':state['current_reservations'][part].split()[-1],
                     'next_revision':state['next_revision'].get(part),'name':x['name'],
                     'category':x['category'],'fit_profile':x.get('fit_display_profile'),
                     'geometry_key':x['geometry_key'],'active':x['active']})
    P.need(len(rows)==155 and len({x['part_number']for x in rows})==155,'historical catalog count mismatch')
    return {'state':a['state'],'authoritative_repository':P.CURRENT,'legacy_frozen_commit':freeze,'historical_event_count':P.STOP_COUNT,'historical_head':P.STOP_HEAD,'catalog_rows':len(rows),'reserved_ids':state['reserved_ids'],'allocation_enabled':False,'release':False},rows
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--upstream-repo',type=Path,required=True);p.add_argument('--current-repo',type=Path,required=True);p.add_argument('--catalog',action='store_true');q=p.parse_args()
    report,rows=verify(q.upstream_repo.resolve(),q.current_repo.resolve())
    print(json.dumps(report|({'parts':rows}if q.catalog else {}),indent=2))
if __name__=='__main__':main()

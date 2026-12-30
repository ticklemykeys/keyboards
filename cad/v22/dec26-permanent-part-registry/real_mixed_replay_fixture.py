"""Actual frozen-history mixed-policy REPLAY fixture, not an allocation.

Requires locally available exact upstream and current Git objects. All
hypothetical post-migration events, catalog row and lock exist only in RAM.
No native build, generated ID selection, source relabel or Git writes.
"""
from copy import deepcopy
from pathlib import Path
import argparse,json
import canonical_replay as U
import catalog_cutover_plan as P
import registry as R
import registry_dual as D
import authority_writer as W
import current_catalog_proposal as C
import current_catalog_writer as N
from render_catalog_preview import view_data,render

FEATURE_PATH='cad/v22/dec26-compact-full-source-ci/case_outer.py'
FIXTURE_EXISTING='TMK-1031'
FIXTURE_NEW='TMK-2999' # synthetic only, never offered as real part number

def qualify(loaded):
    resolver=loaded['resolver'];legacy=loaded['historical_rows'];heritage=loaded['heritage']
    delta=deepcopy(loaded['delta']);lock=deepcopy(loaded['lock']);files={}
    rows=list(legacy)
    frozen=(W.raw_rows(legacy),R.digest(heritage),R.digest(loaded['delta']),R.digest(loaded['lock']))
    historic=next(r for r in heritage['parts'] if r['part_number']==FIXTURE_EXISTING)
    R.need(FIXTURE_NEW not in loaded['state']['current_reservations']
           and FIXTURE_NEW not in loaded['state']['reserved_ids'],'synthetic fixture ID occupied')
    feature=resolver.current(loaded['head'])
    data,pin=feature.immutable(FEATURE_PATH)
    R.feature_source(R.path_safe(FEATURE_PATH),data)
    R.need(C.qualify_equivalence(resolver,C.BRIDGE)==C.EQUIVALENCE,'actual pinned native receipt failed')
    C.attest_source(resolver,C.BRIDGE)
    def v1_data(rev,ordinal):
        params={'scope':'mixed-replay-fixture-only','ordinal':ordinal}
        d={'part_number':FIXTURE_EXISTING,'revision':rev,
           **{k:historic[k] for k in ('geometry_key','variant','category')},
           'source':pin,'parameters':params,'parameters_sha256':R.digest(params),
           'fit':R.fit_record(historic),'historical_import':False,'release':False}
        d['catalog_attestation']=resolver.catalog(d)
        return d
    def append(data):
        nonlocal rows,lock
        e=R.event(rows[-1],'reserve_revision',data)
        path,raw,lock=W.append_lock(lock,rows,e)
        files[path]=raw;rows=rows+[e]
        obs,state,cat=U.replay(resolver,legacy,lock,heritage,delta,files)
        R.need(obs==rows,'replayed fixture bytes differ')
        return state,cat
    rev=loaded['state']['next_revision'][FIXTURE_EXISTING]
    state,_=append(v1_data(rev,1))
    R.need(state['current_reservations'][FIXTURE_EXISTING]==R.idkey(FIXTURE_EXISTING,rev),'v1 next revision mismatch')
    row=N.catalog_row(FIXTURE_NEW,C.BRIDGE_INTENT)
    delta['records'].append(row)
    state,cat=append(N.event_data(row))
    R.need(state['current_reservations'][FIXTURE_NEW]==R.idkey(FIXTURE_NEW,'R01')
           and len(cat['parts'])==156,'v2 catalog/event not bound')
    next_rev=state['next_revision'][FIXTURE_EXISTING]
    state,cat=append(v1_data(next_rev,3))
    R.need(state['current_reservations'][FIXTURE_EXISTING]==R.idkey(FIXTURE_EXISTING,next_rev),'v1 after v2 failed')
    # The actual catalog consumer must render correct links and cannot claim release.
    historic_view=view_data(loaded['catalog'],loaded['state'],heritage,scope='isolated_review')
    preview=view_data(cat,state,heritage,scope='fixture_only')
    html=render(preview)
    fixture_row=next(r for r in preview['parts'] if r['part_number']==FIXTURE_NEW)
    R.need(len(historic_view['parts'])==155 and len(preview['parts'])==156
           and len(preview['fit_groups'])==4
           and fixture_row['source_url'].startswith('https://github.com/'+P.CURRENT+'/blob/')
           and all(r['source_url'].startswith('https://github.com/'+P.UPSTREAM+'/')
                   for r in historic_view['parts'])
           and fixture_row['label_status']=='required_unimplemented'
           and fixture_row['release'] is False
           and len([r for r in preview['parts'] if r['release']])==0
           and fixture_row['source_url'] in html
           and 'FIXTURE ONLY' in html,'catalog preview source/fit/release mismatch')
    rejected=[]
    def refusal(name,check):
        try: check()
        except (ValueError,AssertionError): rejected.append(name)
        else: raise AssertionError('fixture tamper accepted: '+name)
    def verify(**changes):
        args={'resolver':resolver,'historical_rows':legacy,'lock':lock,
              'heritage':heritage,'delta':delta,'event_bytes':files}
        args.update(changes);return U.replay(**args)
    first,second,third=list(files)
    refusal('missing-event',lambda:verify(event_bytes={p:b for p,b in files.items() if p!=second}))
    refusal('extra-event',lambda:verify(event_bytes=files|{'current/unlisted.json':b'{}'}))
    refusal('changed-event-file',lambda:verify(event_bytes=files|{second:files[second]+b'\n'}))
    refusal('stale-head',lambda:verify(lock=lock|{'head_sha256':P.STOP_HEAD}))
    refusal('stale-ledger-bytes',lambda:verify(lock=lock|{'full_ledger_sha256':P.STOP_BYTES}))
    refusal('reordered-events',lambda:verify(lock=lock|{'ordered_appends':list(reversed(lock['ordered_appends']))}))
    refusal('missing-catalog-row',lambda:verify(delta=delta|{'records':[]}))
    refusal('relabelled-catalog-row',lambda:verify(delta=delta|{'records':[row|{'name':'forged'}]}))
    refusal('fake-release',lambda:verify(delta=delta|{'records':[row|{'release':True}]}))
    refusal('duplicate-existing-identity',lambda:verify(delta=delta|{'records':[row|{'part_number':FIXTURE_EXISTING}]}))
    refusal('reserved-identity',lambda:verify(delta=delta|{'records':[row|{'part_number':'TMK-9061'}]}))
    # Fully rechain malicious revisions through the last event to ensure failure
    # is typed policy, not just the first file hash.
    def rechain_bad(last_data):
        base_rows=rows[:-1];base_lock=deepcopy(loaded['lock']);base_files={}
        for index,e in enumerate(base_rows[P.STOP_COUNT:]):
            path,raw,base_lock=W.append_lock(base_lock,base_rows[:P.STOP_COUNT+index],e)
            base_files[path]=raw
        e=R.event(base_rows[-1],'reserve_revision',last_data)
        path,raw,bad_lock=W.append_lock(base_lock,base_rows,e)
        return verify(lock=bad_lock,event_bytes=base_files|{path:raw})
    refusal('revision-reuse',lambda:rechain_bad(v1_data(rev,3)))
    changed=v1_data(next_rev,3);changed['catalog_attestation']['provenance_policy']='unrecognized'
    refusal('unknown-policy',lambda:rechain_bad(changed))
    changed=v1_data(next_rev,3);changed['source']=C.BRIDGE
    refusal('wrong-v1-source-path',lambda:rechain_bad(changed))
    R.need(frozen==(W.raw_rows(legacy),R.digest(heritage),R.digest(loaded['delta']),R.digest(loaded['lock'])),
           'fixture modified frozen input')
    return {'history_events':len(legacy),'fixture_events':len(rows),
            'fixture_catalog_rows':len(cat['parts']),'mixed_policy_order':['v1','v2','v1'],
            'actual_native_equivalence_receipt':'PASS','catalog_preview':'PASS','refused':rejected,'history_unchanged':True,
            'canonical_allocations':0,'release':False}

def readiness_fixture(loaded,current):
    """Receipt over actual frozen history, plus fail-closed in-memory attacks."""
    from catalog_readiness_receipt import receipt
    from unittest.mock import patch
    from collections import Counter
    before=R.digest(loaded['catalog'])
    result=receipt(loaded,current)
    totals=result['catalog']
    R.need(result['scope']=='isolated_review'
           and result['provenance']['verified_main'] is False
           and result['provenance']['ledger_events']==170
           and result['provenance']['ledger_bytes_sha256']==P.STOP_BYTES
           and result['provenance']['historical_catalog']['git_blob']==P.PINS[R.SUCCESSOR]
           and totals=={'rows':155,'active':149,'retired':6,
                        'engineering_status':{'prototype_verified':47,'representative_only':9,
                                              'source_defined':93,'retired':6},
                        'physical_status':{'pending':155},
                        'label_status':{'native_verified_engineering':2,'required_unimplemented':153},
                        'native_asset_record_present':0,'release_count':0}
           and result['purchased_component_candidates']=={
               'rows':8,'vendor_field_present':6,'sku_field_present':2,
               'quantity_field_present':0,'verified_bom':False}
           and result['product_family']=={'status':'unknown_not_explicitly_recorded'}
           and {k:v['rows'] for k,v in result['by_source_variant'].items()}
               ==dict(Counter(r['variant'] for r in loaded['catalog']['parts']))
           and result['allocation_enabled'] is False and result['release'] is False,
           'frozen receipt totals/provenance mismatch')
    rejected=[]
    def refuse(name,check):
        try: check()
        except (ValueError,AssertionError): rejected.append(name)
        else: raise AssertionError('readiness tamper accepted: '+name)
    refuse('fixture-scope',lambda:receipt(loaded|{'verified_main':None},current))
    refuse('current-event',lambda:receipt(loaded|{'event_bytes':{'fixture':b'{}'}},current))
    refuse('nonempty-delta',lambda:receipt(loaded|{'delta':loaded['delta']|{'records':[{}]}},current))
    refuse('stale-checkout',lambda:receipt(loaded|{'head':'0'*40},current))
    refuse('enabled-allocation',lambda:receipt(loaded|{'allocation_enabled':True},current))
    fake=deepcopy(loaded['catalog']);fake['parts'][0]['physical_status']='verified'
    refuse('invented-physical-status',lambda:receipt(loaded|{'catalog':fake},current))
    original=W.read_committed
    def enabled(repo,rel):
        data=original(repo,rel)
        if rel==P.REG+'authority.json':
            return R.canonical(R.parse(data)|{'allocation_enabled':True})
        return data
    with patch.object(W,'read_committed',side_effect=enabled):
        refuse('enabled-committed-marker',lambda:receipt(loaded,current))
    R.need(R.digest(loaded['catalog'])==before,'receipt modified frozen data')
    return {'catalog':totals,'purchased_component_candidates':result['purchased_component_candidates'],
            'scope':result['scope'],'historical_catalog':result['provenance']['historical_catalog'],
            'refused':rejected,'allocation_enabled':False,'release':False}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--upstream-repo',type=Path,required=True);ap.add_argument('--current-repo',type=Path,required=True)
    ap.add_argument('--expected-git-head',required=True);q=ap.parse_args()
    loaded=U.load_disabled_checkout(q.upstream_repo,q.current_repo,q.expected_git_head,require_main=False)
    print(json.dumps(qualify(loaded)|{'readiness_receipt':readiness_fixture(loaded,q.current_repo)},indent=2))

if __name__=='__main__':main()

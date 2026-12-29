"""Proposed deterministic current-catalog append composer; no Git writes.

One reviewed Macro15 new-identity intent, no ID selection or live CLI.
Caller must independently verify immutable main policy/checkout before using.
Canonical authority is disabled; this code only composes a review payload.
"""
from copy import deepcopy
import registry as R
import registry_dual as D
import catalog_cutover_plan as P
import authority_writer as W
import current_catalog_proposal as C

POLICY = 'tmk.registry.current-catalog-new-identity.v2'
DELTA_SCHEMA = 'tmk.catalog.authoritative-deltas.v1'
TOKEN_SCOPE = 'tmk.registry.new-identity-proposal-once.v2'

def expected_token(head, lock, delta, doc, candidate):
    return {'scope': TOKEN_SCOPE, 'expected_git_head': head,
            'expected_ledger_head': lock['head_sha256'],
            'expected_ledger_bytes_sha256': lock['full_ledger_sha256'],
            'expected_delta_sha256': R.digest(delta), 'intent_sha256': R.digest(doc),
            'candidate_id': candidate, 'revision': 'R01', 'source': C.BRIDGE,
            'native_equivalence': C.EQUIVALENCE,
            'max_events': 1, 'proposal_only': True, 'release': False}

def require_policy(authority):
    # Future caller must read the exact committed authority marker from
    # independently refreshed main. No exposed CLI accepts arbitrary policy.
    R.need(authority.get('state')=='SOLE_CANONICAL_AUTHORITY'
           and authority.get('authoritative_repository')==P.CURRENT
           and authority.get('authoritative_branch')=='main'
           and authority.get('legacy_snapshot')==P.OLD_STOP
           and authority.get('ledger_event_count')==P.STOP_COUNT
           and authority.get('ledger_head_sha256')==P.STOP_HEAD
           and authority.get('ledger_bytes_sha256')==P.STOP_BYTES
           and authority.get('catalog_deltas')=='catalog-deltas.json'
           and authority.get('allocation_enabled') is True
           and authority.get('allocation_policy')==POLICY
           and authority.get('release') is False,
           'current-catalog allocation policy not activated')

def catalog_row(candidate, intent):
    C.validate_bridge_intent(intent)
    R.need(intent==C.BRIDGE_INTENT, 'only exact reviewed Macro15 intent supported')
    R.idkey(candidate,'R01')
    R.need(candidate.startswith(C.CATEGORY_PREFIX[intent['category']]),'current catalog identity category mismatch')
    # No fit_memberships key: pinned historical fit_contract treats omitted
    # membership as [], registry fit_record reads explicit nonfit null.
    row={k:v for k,v in intent['fit'].items() if k!='fit_memberships'}
    row.update(part_number=candidate,revision='R01',geometry_key=intent['geometry_key'],
               variant=intent['variant'],category=intent['category'],name=intent['name'],
               source=deepcopy(intent['source']),native_equivalence=deepcopy(C.EQUIVALENCE),
               mark_policy=intent['mark_policy'],active=True,release=False,
               label={'text':R.idkey(candidate,'R01'),'status':'required_unimplemented','placement':None},
               evidence=[],current_native_assets=None,physical_status='pending',
               status='source_native_equivalent_unmarked',calibration_coupon_ids=[],
               matched_interface=None,hand=None)
    R.need(R.fit_record(row)==intent['fit'], 'catalog nonfit intent changed')
    return row

def event_data(row):
    part=row['part_number']
    source=row['source']
    params={'intent_sha256':R.digest(C.BRIDGE_INTENT),
            'native_equivalence':C.EQUIVALENCE,
            'mark_policy':row['mark_policy'],'status':'unmarked_not_print'}
    cp={'provenance_policy':POLICY,'row_sha256':R.digest(row),
        'catalog_revision':'R01','catalog_source':source,
        'native_equivalence':C.EQUIVALENCE}
    return {'part_number':part,'revision':'R01','geometry_key':row['geometry_key'],
            'variant':row['variant'],'category':row['category'],'source':source,
            'fit':R.fit_record(row),'parameters':params,'parameters_sha256':R.digest(params),
            'catalog_attestation':cp,'historical_import':False,'release':False}

def merged_catalog(resolver, heritage, delta):
    R.need(set(delta)=={'schema','historical_head','records'} and
           delta['schema']==DELTA_SCHEMA and delta['historical_head']==P.STOP_HEAD
           and isinstance(delta['records'],list), 'invalid current-catalog delta')
    R.need(len(delta['records'])<=1, 'unreviewed current-catalog entries')
    if delta['records']:
        row=delta['records'][0]
        R.need(row==catalog_row(row['part_number'],C.BRIDGE_INTENT),'invalid current catalog row')
        R.need(row['part_number'] not in {r['part_number'] for r in heritage.get('reserved_provisional_ids',[])},
               'current catalog ID conflicts with historical reserved identity')
        R.need(C.qualify_equivalence(resolver,C.BRIDGE)==C.EQUIVALENCE,'exact native receipt missing')
        C.attest_source(resolver,C.BRIDGE)
    doc=deepcopy(heritage)
    doc['parts']+=deepcopy(delta['records'])
    catalog=resolver.upstream.module(R.TOOLS)
    fit=resolver.upstream.module(R.FIT)
    catalog.validate(doc)
    _,row_errors,group_errors=fit.fit_contract(doc)
    R.need(not row_errors and not group_errors,'invalid merged signed fit catalog')
    return doc

def verify_rows(resolver, rows, expected_head, heritage, delta):
    doc=merged_catalog(resolver,heritage,delta)
    records={R.idkey(r['part_number'],r['revision']):r for r in delta['records']}
    used=set()
    R.need(len(rows)>=P.STOP_COUNT,'missing immutable migrated history')
    for i,h in D.LEGACY_MIGRATED_EVENTS.items():
        R.need(rows[i]['seq']==i and rows[i]['event_sha256']==h,'migrated legacy reservation differs')
    for e in rows[P.STOP_COUNT:]:
        cp=e['data'].get('catalog_attestation',{})
        R.need(e['kind']=='reserve_revision' and
               (set(cp)==D.DUAL_KEYS or cp.get('provenance_policy')==POLICY),
               'unknown post-migration reservation policy')
    def verify_future(d,legacy):
        cp=d.get('catalog_attestation',{})
        if cp.get('provenance_policy')!=POLICY:
            return resolver.verify_future(d,legacy)
        identity=R.idkey(d['part_number'],d['revision'])
        R.need(identity in records and identity not in used,'current catalog/event missing or duplicated')
        R.need(d==event_data(records[identity]),'current event does not bind exact catalog row')
        used.add(identity)
    state=R.verify(rows,resolver.seed,source=resolver.upstream,
                   expected_head=expected_head,verify_future_fn=verify_future)
    R.need(used==set(records),'unrecorded current catalog row')
    C.validate_identity_state(state,doc['parts'])
    return state,doc

def compose(resolver, rows, lock, head, expected_git, expected_ledger,
            authority, heritage, delta, doc, token, candidate):
    """Deterministic three-file tree proposal only; never creates a commit/ref.

    Actual invocation requires separate activation and immutable checkout
    loading; fixture tests use synthetic policy and identity. No live caller.
    """
    require_policy(authority)
    W.verify_expected(head,lock,expected_git,expected_ledger)
    R.need(token==expected_token(expected_git,lock,delta,doc,candidate),
           'exact one-event review token mismatch')
    R.need(len(rows)==lock['event_count'] and R.sha(W.raw_rows(rows))==lock['full_ledger_sha256'],
           'stale canonical ledger bytes')
    before,cat=verify_rows(resolver,rows,expected_ledger,heritage,delta)
    geometry,_=C.validate_identity_state(before,cat['parts'])
    P.validate_delta(doc,geometry,lambda pin:C.attest_source(resolver,pin))
    R.need(doc['proposals']==[C.BRIDGE_INTENT], 'exact one reviewed unnumbered intent required')
    R.need(C.qualify_equivalence(resolver,C.BRIDGE)==C.EQUIVALENCE,'actual native receipt absent')
    C.review_number_candidate(before,cat['parts'],cat.get('reserved_provisional_ids',[]),
                              'service_plate',candidate)
    R.need(not delta['records'],'reviewed Macro15 new identity already recorded')
    row=catalog_row(candidate,C.BRIDGE_INTENT)
    new_delta=deepcopy(delta);new_delta['records'].append(row)
    e=R.event(rows[-1],'reserve_revision',event_data(row))
    prospective=list(rows)+[e]
    after,merged=verify_rows(resolver,prospective,e['event_sha256'],heritage,new_delta)
    R.need(after['current_reservations'][candidate]==R.idkey(candidate,'R01')
           and len(merged['parts'])==len(cat['parts'])+1,
           'prospective catalog/ledger row not exact one append')
    path,raw,newlock=W.append_lock(lock,rows,e)
    return {'scope':'ATOMIC_TREE_PROPOSAL_ONLY_NOT_ALLOCATED',
            'base_git_sha':expected_git,'base_ledger_sha':expected_ledger,
            'base_delta_sha256':R.digest(delta),'candidate_event_sha':e['event_sha256'],
            'new_ledger_sha':newlock['head_sha256'],'allocated':False,'release':False,
            'tree_updates':{P.REG+'catalog-deltas.json':R.canonical(new_delta).decode()+'\n',
                            P.REG+'reservations/'+path:raw.decode(),
                            P.REG+'reservations/current-head.json':R.canonical(newlock).decode()+'\n'}}

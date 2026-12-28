"""Current-catalog v2 PREVIEW only. No allocation, activation, event/tree
writes, remote calls or native admission. Existing v1 ledger replay is reused.
A future separately reviewed writer must atomically bind catalog row, event,
head lock and expected main ref. This module cannot perform that transaction.
"""
from pathlib import Path
import subprocess
import registry as R
import registry_dual as D
import catalog_cutover_plan as P
import authority_writer as W
import registry_authority as A

POLICY = 'tmk.catalog.current-proposal.v2'
# Deliberately exact, no Dec28 prefix whitelist, no rewriting a source path.
# This is source qualification only, NOT native equivalence or release.
BRIDGE = {
    'commit': 'aef23916dc9fa308c44e393f03434e2b4bf459c1',
    'path': 'cad/v22/dec28-macro15-hatchless-plate/macro15_hatchless_plate.py',
    'object_sha': '7f6f12c15b25e71b1beef0ba19bd235fedd0688f',
    'sha256': '8944f43bbd51a394ae88cf6d191b15d5fe6eed7f30c4b23a1f26005f149f1278',
}
# Exact actual native receipt; independently review this immutable evidence
# before activating anything. This is not a caller-supplied Boolean.
EQUIVALENCE = {
    'commit': 'e7f3ab6f2f57494804d28d5424958b0e4fab043d',
    'path': 'cad/v22/dec26-permanent-part-registry/evidence/macro15-standalone-native-equivalence.json',
    'object_sha': '982a78e8e5856be3b27870bb921b2627d191f268',
    'sha256': '67edc77dc31cee4a5d6f1bd57ac08a1ac07d8f8b7eacb7febde955e45dd4e530',
}
HISTORIC_BREP = '6647a99fd10a800a50f06a88415191b1431e2ee5e30d01a8d280509dff91921d'
# Existing historical README fixes these families; only plate/door mapping
# needed for this proposal. Do not guess allocations in unused categories.
CATEGORY_PREFIX = {'service_plate': 'TMK-2', 'door': 'TMK-2'}

# Native evidence qualifies precisely this unnumbered geometry/fit/mark intent.
# A new intent using the same geometry or source must be separately reviewed.
BRIDGE_INTENT = {
    'geometry_key': 'macro15:service-plate',
    'variant': 'macro15',
    'category': 'service_plate',
    'name': 'Macro15 continuous hatchless service plate',
    'mark_policy': 'full-native',
    'fit': {k: None for k in R.FIT_FIELDS},
    'source': BRIDGE,
}

def validate_bridge_intent(item):
    if item.get('source') == BRIDGE or item.get('geometry_key') == BRIDGE_INTENT['geometry_key']:
        R.need(item == BRIDGE_INTENT,
               'Macro15 exact native evidence belongs only to its reviewed unnumbered intent')

def qualify_equivalence(resolver, source):
    if source != BRIDGE:
        return None
    raw = resolver.current(EQUIVALENCE['commit']).attest(EQUIVALENCE)
    R.need(R.sha(raw)==EQUIVALENCE['sha256'], 'native receipt bytes mismatch')
    q = R.parse(raw)
    R.need(q['source_commit']==source['commit'] and q['source_blob']==source['object_sha']
           and q['source_sha256']==source['sha256'], 'native receipt source mismatch')
    R.need(q['status']=='NATIVE_EQUIVALENCE_CLEAR' and q['native_equivalence'] is True
           and q['historical_brep_sha256']==HISTORIC_BREP
           and q['rebuilt']['brep_sha256']==HISTORIC_BREP
           and q['mass_difference_mm3']==0 and q['bounds_delta_mm']==[0]*6
           and all(q[k] is False for k in ('allocation','release','label','body_cut')),
           'native equivalence contract mismatch')
    R.need(q['historical_brep_sha256']==q['rebuilt']['brep_sha256'] and
           q['historic']['valid_closed_solids']==q['rebuilt']['valid_closed_solids']==1
           and q['historic']['mass_mm3']==q['rebuilt']['mass_mm3']
           and q['historic']['bounds']==q['rebuilt']['bounds'],
           'native solid geometry differs')
    ops=q['native_ops'];R.need(len(ops)==5 and
         [o['operation'] for o in ops]==['fuse','cut','common','cut','cut'],
         'unexpected native operation scope')
    for op in ops:
        R.need(op['completed'] is True and not op['has_errors'] and not op['has_warnings']
               and all(op[k]==0 for k in ('failures','warnings','alarms'))
               and op['non_destructive_before'] is True and op['non_destructive_after'] is True
               and op['fuzzy_before']==op['fuzzy_after'], 'native operation not strict')
    R.need(set(q['directional_material_differences'])==
           {'rebuilt_minus_historic','historic_minus_rebuilt'} and all(
               v=={'solids':0,'contact_types':[],'volume_mm3':0.0}
               for v in q['directional_material_differences'].values()),
           'native difference is not exactly empty')
    return EQUIVALENCE.copy()

def review_number_candidate(state, catalog_rows, reserved_catalog, category, candidate):
    """Review explicit hypothetical candidate only; no choosing or writing an ID."""
    _,occupied = validate_identity_state(state,catalog_rows)
    occupied |= {r['part_number'] for r in reserved_catalog}
    R.idkey(candidate,'R01')
    R.need(category in CATEGORY_PREFIX and candidate.startswith(CATEGORY_PREFIX[category]),
           'candidate violates reviewed historical category group')
    R.need(candidate not in occupied, 'candidate already assigned, retired or reserved')
    return {'candidate_only':candidate,'revision_if_approved':'R01','allocated':False}

def attest_source(resolver, pin):
    current = resolver.current(pin['commit'])
    b = current.attest(pin)
    path = R.path_safe(pin['path'])
    if pin == BRIDGE:
        R.native_feature_bytes(path, b)
    else:
        R.feature_source(path, b)
    return b

def validate_identity_state(state, catalog_rows):
    """Verify catalog/ledger consistency before testing an unnumbered delta."""
    ids = state['current_reservations']
    reserved = state['reserved_ids']
    revisions = state['revisions']
    R.need(not set(ids).intersection(reserved), 'assigned/reserved ID collision')
    geometry_to_id = {}
    for p, k in ids.items():
        d = revisions[k]
        R.need(p == d['part_number'] and k == R.idkey(p, d['revision']),
               'current ledger identity mismatch')
        g = d['geometry_key']
        R.need(g not in geometry_to_id, 'duplicate current geometry')
        geometry_to_id[g] = p
    seen_ids, seen_geo = set(), set()
    for r in catalog_rows:
        p, g = r['part_number'], r['geometry_key']
        R.need(p not in seen_ids and g not in seen_geo, 'duplicate catalog identity')
        R.need(geometry_to_id.get(g) == p and p not in reserved,
               'catalog geometry/ID disagrees with ledger')
        seen_ids.add(p)
        seen_geo.add(g)
    return set(geometry_to_id) | seen_geo, set(ids) | set(reserved) | seen_ids

def preview(resolver, rows, lock, head, expected_git, expected_ledger,
            catalog_rows, doc):
    W.verify_expected(head, lock, expected_git, expected_ledger)
    R.need(len(rows) == lock['event_count'] and
           R.sha(W.raw_rows(rows)) == lock['full_ledger_sha256'],
           'stale ledger bytes')
    state = resolver.verify(rows, expected_ledger)
    geometries, occupied = validate_identity_state(state, catalog_rows)
    P.validate_delta(doc, geometries, lambda pin: attest_source(resolver, pin))
    R.need(len(doc['proposals']) == 1, 'one review proposal at a time')
    item = doc['proposals'][0]
    validate_bridge_intent(item)
    proof = qualify_equivalence(resolver,item['source'])
    return {'schema': POLICY, 'scope': 'UNNUMBERED_SOURCE_PREVIEW_ONLY',
            'base_git_sha': expected_git, 'base_ledger_sha': expected_ledger,
            'base_ledger_bytes_sha256': lock['full_ledger_sha256'],
            'proposal_sha256': R.digest(doc), 'geometry_key': item['geometry_key'],
            'exact_source': item['source'], 'occupied_id_count': len(occupied),
            'source_attested': True, 'native_equivalence_attested': proof is not None,
            'native_equivalence_pin': proof,
            'status': 'HOLD_ALLOCATION_POLICY' if proof else 'HOLD_NATIVE_EQUIVALENCE_AND_ALLOCATION_POLICY',
            'allocated': False, 'release': False, 'tree_updates': {}}

def prepare(upstream, current, expected_git, expected_ledger, doc):
    """Read committed current authority and historical replay; no writes.
    Use after the v1 and v2 proposal code is reviewed into the authority
    checkout. An isolated proposal branch is not the authoritative main ref.
    """
    A.verify(upstream, current)
    head = P.git(current, 'rev-parse', 'HEAD')
    R.need(P.git(current, 'rev-parse', 'refs/remotes/origin/main') == head,
           'checkout must equal independently refreshed origin/main')
    R.need(not P.git(current, 'status', '--porcelain'), 'dirty authority checkout')
    lock = R.parse(W.read_committed(current, P.REG+'reservations/current-head.json'))
    W.verify_expected(head, lock, expected_git, expected_ledger)
    resolver = D.Resolver(upstream, upstream, current, current)
    stop = R.Source(upstream, upstream, P.OLD_STOP)
    legacy = P.replay_bytes(resolver.seed, [
        stop.immutable(P.REG+'reservations/'+name)[0] for name, _, _ in P.APPENDS])
    def read_event(path):
        R.need(path.startswith('current/') and '/' not in path[len('current/'):],
               'unsafe current event path')
        return W.read_committed(current, P.REG+'reservations/'+path)
    rows = W.replay_current(lock, legacy, read_event)
    current_dir = current/P.REG/'reservations/current'
    observed = {'current/'+p.name for p in current_dir.iterdir()} if current_dir.exists() else set()
    R.need(observed == {r['path'] for r in lock['ordered_appends']},
           'unlisted current event file')
    # Current policy is frozen at empty catalog delta; A.verify enforces this.
    # Never silently load a newer/unsigned catalog or ignore live additions.
    cat = R.parse(resolver.upstream.immutable(R.SUCCESSOR)[0])
    return preview(resolver, rows, lock, head, expected_git, expected_ledger,
                   cat['parts'], doc)

"""Fixture-only atomic tree composition; no actual ledger, ID or Git writes."""
import unittest
from unittest.mock import patch
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from contextlib import ExitStack
import registry as R
import registry_dual as D
import catalog_cutover_plan as P
import authority_writer as W
import current_catalog_proposal as C
import current_catalog_writer as N

SOURCE=b'import cadquery as cq\nshape=cq.Solid.makeBox(1,2,3)\n'
class Source:
    def attest(self,pin):
        if pin==C.BRIDGE:return SOURCE
        if pin==C.EQUIVALENCE:return (Path(__file__).parent/'evidence/macro15-standalone-native-equivalence.json').read_bytes()
        raise ValueError('fixture pin mismatch')
    def module(self,path):
        if path==R.TOOLS:
            def validate(doc):
                R.need(len({r['part_number']for r in doc['parts']})==len(doc['parts']),'duplicate IDs')
                return doc
            return SimpleNamespace(validate=validate)
        if path==R.FIT:return SimpleNamespace(fit_contract=lambda doc:({}, {}, []))
        raise ValueError('fixture module')
class Resolver:
    def __init__(self,rows):self.seed=rows;self.upstream=Source()
    def current(self,ref):return Source()
    def verify_future(self,d,legacy):raise ValueError('unexpected fixture future policy')
class T(unittest.TestCase):
    def setUp(self):
        self.rows=[R.event(None,'genesis',{'fixture_only':True,'release':False})]
        old={'part_number':'TMK-2997','revision':'R01','geometry_key':'fixture:retired',
             'historical_import':True,'release':False,'fit':{k:None for k in R.FIT_FIELDS}}
        R.append(self.rows,'reserve_revision',old)
        R.append(self.rows,'reserve_id',{'part_number':'TMK-2998','revision':'R01','release':False})
        self.head=self.rows[-1]['event_sha256'];self.sha=R.sha(W.raw_rows(self.rows));self.git='1'*40
        self.stack=ExitStack();self.addCleanup(self.stack.close)
        for mod,name,value in [(R,'GENESIS_COUNT',3),(R,'GENESIS_HEAD',self.head),
                               (P,'STOP_COUNT',3),(P,'STOP_HEAD',self.head),(P,'STOP_BYTES',self.sha),
                               (D,'LEGACY_MIGRATED_EVENTS',{})]:
            self.stack.enter_context(patch.object(mod,name,value))
        self.lock=W.initial_head()
        self.delta={'schema':N.DELTA_SCHEMA,'historical_head':self.head,'records':[]}
        self.doc={'schema':P.SCHEMA,'legacy_head':self.head,'proposals':[deepcopy(C.BRIDGE_INTENT)]}
        self.heritage={'parts':[{'part_number':'TMK-2997','revision':'R01','geometry_key':'fixture:retired','active':False}],
                       'reserved_provisional_ids':[{'part_number':'TMK-2996'}]}
        self.policy={'state':'SOLE_CANONICAL_AUTHORITY','authoritative_repository':P.CURRENT,
                     'authoritative_branch':'main','legacy_snapshot':P.OLD_STOP,
                     'ledger_event_count':P.STOP_COUNT,'ledger_head_sha256':P.STOP_HEAD,
                     'ledger_bytes_sha256':P.STOP_BYTES,'catalog_deltas':'catalog-deltas.json',
                     'allocation_enabled':True,'allocation_policy':N.POLICY,'release':False}
        self.candidate='TMK-2999'
        self.token=N.expected_token(self.git,self.lock,self.delta,self.doc,self.candidate)
        self.resolver=Resolver(self.rows)
    def compose(self,**mods):
        args=dict(resolver=self.resolver,rows=self.rows,lock=self.lock,head=self.git,
                  expected_git=self.git,expected_ledger=self.head,authority=self.policy,
                  heritage=self.heritage,delta=self.delta,doc=self.doc,token=self.token,
                  candidate=self.candidate)
        args.update(mods);return N.compose(**args)
    def test_exact_three_tree_entries_and_chain(self):
        before=deepcopy((self.rows,self.lock,self.delta,self.doc,self.heritage,self.token))
        a=self.compose();b=self.compose()
        self.assertEqual(a,b);self.assertEqual(len(a['tree_updates']),3)
        self.assertFalse(a['allocated']);self.assertFalse(a['release'])
        self.assertEqual(before,(self.rows,self.lock,self.delta,self.doc,self.heritage,self.token))
        updates=a['tree_updates'];paths=list(updates)
        catalog=R.parse(updates[P.REG+'catalog-deltas.json']);row=catalog['records'][0]
        event=R.parse(updates[next(p for p in paths if '/current/'in p)])
        lock=R.parse(updates[P.REG+'reservations/current-head.json'])
        self.assertEqual(row['part_number'],self.candidate);self.assertEqual(row['revision'],'R01')
        self.assertEqual(row['label']['status'],'required_unimplemented')
        self.assertFalse(row['release']);self.assertEqual(event['previous_sha256'],self.head)
        self.assertEqual(event['data']['catalog_attestation']['row_sha256'],R.digest(row))
        self.assertEqual(event['data']['source'],C.BRIDGE)
        self.assertEqual(lock['head_sha256'],event['event_sha256'])
        self.assertEqual(lock['event_count'],4)
        self.assertEqual(lock['full_ledger_sha256'],R.sha(W.raw_rows(self.rows+[event])))
        for bad in ([],[row|{'name':'forged'}],[row|{'part_number':'TMK-9999'}],
                    [row|{'part_number':'TMK-2996'}]):
            with self.assertRaises(ValueError):
                N.verify_rows(self.resolver,self.rows+[event],event['event_sha256'],
                              self.heritage,catalog|{'records':bad})
    def test_disabled_policy_and_stale_heads(self):
        for mods in ({'authority':self.policy|{'allocation_enabled':False}},
                     {'head':'2'*40},{'expected_ledger':'3'*64},
                     {'lock':self.lock|{'full_ledger_sha256':'0'*64}},
                     {'token':self.token|{'revision':'R02'}},
                     {'token':self.token|{'expected_delta_sha256':'0'*64}}):
            with self.assertRaises(ValueError):self.compose(**mods)
    def test_refuse_assigned_retired_reserved_and_wrong_category(self):
        for candidate in ('TMK-2996','TMK-2997','TMK-2998','TMK-9999'):
            with self.assertRaises(ValueError):
                self.compose(candidate=candidate,token=N.expected_token(
                    self.git,self.lock,self.delta,self.doc,candidate))
    def test_source_geometry_mutation(self):
        doc=deepcopy(self.doc);doc['proposals'][0]['geometry_key']='fixture:wrong'
        with self.assertRaises(ValueError):
            self.compose(doc=doc,token=N.expected_token(self.git,self.lock,self.delta,doc,self.candidate))
if __name__=='__main__':unittest.main()

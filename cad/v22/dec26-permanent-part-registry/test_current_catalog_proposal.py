"""Synthetic fixtures only; no actual ledger writes, numbers or remote calls."""
import copy
import unittest
import registry as R
import authority_writer as W
import current_catalog_proposal as C
import catalog_cutover_plan as P

SOURCE = b'import cadquery as cq\nshape = cq.Solid.makeBox(1, 2, 3)\n'
PIN = {'commit':'1'*40, 'path':'cad/v22/dec26-fixture/shape.py',
       'object_sha':R.blob(SOURCE), 'sha256':R.sha(SOURCE)}
FIT = {k:None for k in R.FIT_FIELDS}
class FakeSource:
    def attest(self, pin):
        R.need(pin == PIN, 'fixture pin mismatch')
        return SOURCE
class FakeResolver:
    def __init__(self,state): self.state=state
    def verify(self,rows,head):
        R.need(rows[-1]['event_sha256']==head,'fixture head mismatch')
        return self.state
    def current(self,ref):
        R.need(ref==PIN['commit'],'fixture source ref mismatch')
        return FakeSource()

class T(unittest.TestCase):
    def setUp(self):
        self.part='TMK-9999'; self.key=self.part+' R01'
        d={'part_number':self.part,'revision':'R01','geometry_key':'fixture:old'}
        self.state={'current_reservations':{self.part:self.key},
                    'reserved_ids':{'TMK-9998':1},
                    'revisions':{self.key:d}}
        self.catalog=[d]
        self.rows=[R.event(None,'genesis',{'fixture_only':True,'release':False})]
        self.lock=W.initial_head()|{'event_count':1,
            'head_sha256':self.rows[-1]['event_sha256'],
            'full_ledger_sha256':R.sha(W.raw_rows(self.rows))}
        self.doc={'schema':P.SCHEMA,'legacy_head':P.STOP_HEAD,'proposals':[
            {'geometry_key':'fixture:new','variant':'fixture','category':'fixture',
             'name':'Fixture only','fit':FIT,'source':PIN,'mark_policy':'full-native'}]}
    def preview(self,**mods):
        args=dict(resolver=FakeResolver(self.state),rows=self.rows,lock=self.lock,
            head='2'*40,expected_git='2'*40,expected_ledger=self.lock['head_sha256'],
            catalog_rows=self.catalog,doc=self.doc)
        args.update(mods)
        return C.preview(**args)
    def test_no_number_no_write(self):
        before=copy.deepcopy((self.rows,self.lock,self.doc,self.state))
        p=self.preview()
        self.assertEqual(p['tree_updates'],{})
        self.assertFalse(p['allocated']); self.assertFalse(p['release'])
        self.assertFalse(p['native_equivalence_attested'])
        self.assertEqual(before,(self.rows,self.lock,self.doc,self.state))
    def test_stale_ref_and_bytes(self):
        for mods in ({'expected_git':'3'*40},{'expected_ledger':'4'*64},
                     {'lock':self.lock|{'full_ledger_sha256':'0'*64}}):
            with self.assertRaises(ValueError): self.preview(**mods)
    def test_existing_or_duplicate_geometry_and_injected_id(self):
        for change in ({'geometry_key':'fixture:old'},{'part_number':'TMK-9997'},
                       {'revision':'R01'}):
            doc=copy.deepcopy(self.doc); doc['proposals'][0].update(change)
            with self.assertRaises(ValueError): self.preview(doc=doc)
        doc=copy.deepcopy(self.doc);doc['proposals']*=2
        with self.assertRaises(ValueError): self.preview(doc=doc)
    def test_occupied_reserved_duplicate_id(self):
        self.state['reserved_ids'][self.part]=1
        with self.assertRaises(ValueError): self.preview()
    def test_duplicate_catalog_geometry_or_id(self):
        with self.assertRaises(ValueError): self.preview(catalog_rows=self.catalog*2)
    def test_bad_source_pin_and_fit(self):
        doc=copy.deepcopy(self.doc);doc['proposals'][0]['source']['sha256']='0'*64
        with self.assertRaises(ValueError): self.preview(doc=doc)
        doc=copy.deepcopy(self.doc);doc['proposals'][0]['fit']['fit_profile']='tight'
        with self.assertRaises(ValueError): self.preview(doc=doc)
    def test_dec28_still_fails_legacy_and_not_general(self):
        with self.assertRaises(ValueError):R.feature_source(R.P(C.BRIDGE['path']),SOURCE)
        R.native_feature_bytes(R.P(C.BRIDGE['path']),SOURCE)
        with self.assertRaises(ValueError):R.native_feature_bytes(R.P(C.BRIDGE['path']),b'pass')
        with self.assertRaises(ValueError):R.native_feature_bytes(R.P(C.BRIDGE['path']),SOURCE+b'\n# /workspace/private')
    def test_exact_only_adapter_mutations(self):
        # Test dispatch, not immutable Git attestation (Source.attest owns that).
        # A fake current source deliberately returns CAD bytes for every pin,
        # so the exact tuple must be the only special dispatch.
        class Store:
            def attest(self,pin): return SOURCE
        class Resolver:
            def current(self,ref): return Store()
        self.assertEqual(C.attest_source(Resolver(),C.BRIDGE),SOURCE)
        for field,value in (('commit','3'*40),('path',C.BRIDGE['path'].replace('macro15_hatchless_plate.py','other.py')),
                            ('object_sha','4'*40),('sha256','5'*64)):
            with self.assertRaises(ValueError):
                C.attest_source(Resolver(),C.BRIDGE|{field:value})
    def test_exact_native_receipt_and_mutated_bytes(self):
        from pathlib import Path
        raw=(Path(__file__).parent/'evidence/macro15-standalone-native-equivalence.json').read_bytes()
        class Store:
            def __init__(self,raw): self.raw=raw
            def attest(self,pin):
                R.need(pin==C.EQUIVALENCE,'fixture expected exact evidence pin')
                return self.raw
        class Resolver:
            def __init__(self,raw): self.raw=raw
            def current(self,ref):
                R.need(ref==C.EQUIVALENCE['commit'],'fixture expected exact evidence ref')
                return Store(self.raw)
        self.assertEqual(C.qualify_equivalence(Resolver(raw),C.BRIDGE),C.EQUIVALENCE)
        with self.assertRaises(ValueError):
            C.qualify_equivalence(Resolver(raw+b' '),C.BRIDGE)
        self.assertIsNone(C.qualify_equivalence(Resolver(raw),PIN))
    def test_candidate_category_and_reserved_collision(self):
        # Fixtures only; no actual catalog selection.
        self.assertEqual(C.review_number_candidate(self.state,self.catalog,[],'service_plate','TMK-2999'),
                         {'candidate_only':'TMK-2999','revision_if_approved':'R01','allocated':False})
        state=copy.deepcopy(self.state)
        state['reserved_ids']['TMK-2998']=1
        retired={'part_number':'TMK-2997','revision':'R01','geometry_key':'fixture:retired','active':False}
        state['revisions']['TMK-2997 R01']=retired
        state['current_reservations']['TMK-2997']='TMK-2997 R01'
        for cat,num,res in [('service_plate','TMK-9997',[]),('service_plate','TMK-2997',[]),
                            ('service_plate','TMK-2998',[]),
                            ('service_plate','TMK-2999',[{'part_number':'TMK-2999'}]),
                            ('unknown','TMK-2999',[])]:
            with self.assertRaises(ValueError):
                C.review_number_candidate(state,self.catalog+[retired],res,cat,num)
    def test_exact_bridge_intent_mutations(self):
        # Preview path itself must reject a reused exact source under any other
        # geometry, category, variant, identity name, fit or mark policy.
        from pathlib import Path
        raw=(Path(__file__).parent/'evidence/macro15-standalone-native-equivalence.json').read_bytes()
        state=self.state
        class Store:
            def attest(self,pin):
                if pin==C.BRIDGE: return SOURCE
                if pin==C.EQUIVALENCE: return raw
                raise ValueError('fixture pin mismatch')
        class Resolver(FakeResolver):
            def current(self,ref): return Store()
        doc=copy.deepcopy(self.doc);doc['proposals']=[copy.deepcopy(C.BRIDGE_INTENT)]
        result=self.preview(resolver=Resolver(state),doc=doc)
        self.assertTrue(result['native_equivalence_attested'])
        self.assertEqual(result['tree_updates'],{})
        self.assertFalse(result['allocated'])
        for mutation in ({'geometry_key':'fixture:wrong'},{'variant':'wrong'},
                         {'category':'door'},{'name':'Wrong name'},{'mark_policy':'compact-native'},
                         {'fit':FIT|{'fit_memberships':[]}},{'source':PIN}):
            bad=copy.deepcopy(doc);bad['proposals'][0].update(mutation)
            with self.assertRaises(ValueError):self.preview(resolver=Resolver(state),doc=bad)
if __name__=='__main__':unittest.main()

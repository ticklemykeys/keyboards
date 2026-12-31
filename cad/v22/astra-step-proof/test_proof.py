"""Offline guards and acquisition tests. No Boolean evaluation."""
import tempfile, unittest, json, runpy
from pathlib import Path
p=runpy.run_path(str(Path(__file__).with_name('proof.py')))
cq=p['cq']
class Proof(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
    def test_kinds(self):
        s=cq.Solid.makeBox(1,1,1)
        f=s.Faces()[0]
        for items,kind in [([], 'empty'),([s],'solid'),([f],'lower'),
                           ([s,cq.Compound.makeCompound([f])],'mixed')]:
            self.assertEqual(p['profile'](cq.Compound.makeCompound(items))['kind'],kind)
    def test_inversion(self):
        s=cq.Solid.makeBox(1,1,1)
        with self.assertRaises(RuntimeError):
            p['check_input'](p['detail'](cq.Shape.cast(s.wrapped.Reversed())))
    def test_frozen_pair(self):
        ref=p['freeze']('same',self.root/'pair')
        for i in range(2):
            d=self.root/str(i)
            p['run'](d,'same','acquisition',bool(i),ref)
            r=json.loads((d/'receipt.json').read_text())
            self.assertEqual(r['status'],'ACQUISITION_ONLY')
        for f in ('native.bin','parsed.bin'):
            self.assertEqual((self.root/'0'/f).read_bytes(),(self.root/'1'/f).read_bytes())
    def test_tamper(self):
        ref=p['freeze']('same',self.root/'pair')
        ref[0].write_bytes(ref[0].read_bytes()+b' ')
        with self.assertRaisesRegex(RuntimeError,'drift'):
            p['run'](self.root/'bad','same','acquisition',False,ref)
        self.assertEqual(json.loads((self.root/'bad/receipt.json').read_text())['status'],'HOLD')
if __name__=='__main__': unittest.main()

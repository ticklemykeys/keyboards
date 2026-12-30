import pathlib, subprocess, sys, tempfile, types, unittest
from stabilizer_print_tool import PrintTool, make_tool

class SourceOnly(unittest.TestCase):
    def test_two_u_negative_and_independent_positive_supports(self):
        t=make_tool()
        self.assertEqual(len(t['negative_tools']),7)
        self.assertEqual(len(t['support_positives']),2)
        for s in t['negative_tools']+t['support_positives']:
            self.assertTrue(s.isValid())
            self.assertEqual(len(s.Solids()),1)
        for cx,s in zip((-11.9,11.9),t['support_positives']):
            self.assertAlmostEqual(s.Volume(),951.9651545834197,places=6)
            bb=s.BoundingBox()
            self.assertAlmostEqual(bb.xmin,cx-4.45)
            self.assertAlmostEqual(bb.xmax,cx+4.45)
            self.assertAlmostEqual(bb.ymin,-8.55)
            self.assertAlmostEqual(bb.ymax,7.55)
            self.assertAlmostEqual(bb.zmin,0)
            self.assertAlmostEqual(bb.zmax,6.65)
        self.assertGreater(t['support_positives'][0].distance(t['support_positives'][1]),0)
    def test_unsupported_mode_retains_negative_primitive_counts(self):
        t=make_tool(with_supports=False)
        self.assertEqual(len(t['negative_tools']),7)
        self.assertEqual(t['support_positives'],[])
    def test_unverified_parameter_sets_fail_closed(self):
        for p in [PrintTool(units=6.25),PrintTool(units=2.25),PrintTool(support_gap=.15),PrintTool(housing_clearance_total=.2)]:
            with self.assertRaises(ValueError):make_tool(p)

    def test_ambient_module_cannot_replace_pinned_source(self):
        intruder=types.ModuleType('stabilizer_native')
        intruder.Stabilizer=lambda **kwargs: self.fail('ambient source unexpectedly invoked')
        sentinel=object();previous=sys.modules.get('stabilizer_native',sentinel)
        sys.modules['stabilizer_native']=intruder
        try:
            self.assertEqual(len(make_tool(with_supports=False)['negative_tools']),7)
        finally:
            if previous is sentinel:sys.modules.pop('stabilizer_native',None)
            else:sys.modules['stabilizer_native']=previous

    def test_tampered_source_is_rejected_before_execution(self):
        root=pathlib.Path(__file__).parent
        with tempfile.TemporaryDirectory() as d:
            d=pathlib.Path(d)
            (d/'stabilizer_print_tool.py').write_bytes((root/'stabilizer_print_tool.py').read_bytes())
            (d/'stabilizer_native.py').write_text("from pathlib import Path\nPath('executed').write_text('tampered')\n")
            q=subprocess.run([sys.executable,'-B','-c',"from stabilizer_print_tool import make_tool; make_tool()"],cwd=d,capture_output=True,text=True,timeout=30)
            self.assertNotEqual(q.returncode,0)
            self.assertIn('exact source fingerprint changed',q.stderr)
            self.assertFalse((d/'executed').exists())

if __name__=='__main__':unittest.main()

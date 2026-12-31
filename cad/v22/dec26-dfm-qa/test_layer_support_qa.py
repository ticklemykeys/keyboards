"""Tiny, known native geometry fixtures. No fixture is a product model."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import cadquery as cq
import layer_support_qa as qa

HERE=Path(__file__).resolve().parent
VALIDATION=Path(os.environ.get('DFM_VALIDATION_DIR',HERE.parent/'swarm-validation')).resolve()
V=cq.Vector

def box(x,y,z,w,d,h):return cq.Solid.makeBox(w,d,h,V(x,y,z))

class TestScreen(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='dfm-qa-test-')
        self.r=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def mesh(self,name,shape):
        p=self.r/(name+'.stl');assert shape.isValid();assert shape.exportStl(str(p),.01,.1,relative=False);return p
    def check(self,p,components=1,**kw):
        before=hashlib.sha256(p.read_bytes()).hexdigest()
        # A few tiny chunks force the streaming path on the fixtures.
        report=qa.investigate(p,validation_dir=VALIDATION,expected_components=components,
               **dict({'xy':.1,'layers':(.2,), 'chunk_cells':10000},**kw))
        self.assertEqual(before,hashlib.sha256(p.read_bytes()).hexdigest())
        self.assertTrue(report['raw_mesh_validation']['passed'])
        return report
    def test_flat_block_no_risk(self):
        q=self.mesh('flat',box(0,0,0,4,3,2))
        r=self.check(q);s=r['profiles'][0]['summary']
        self.assertEqual(r['status'],'screen_no_detected_risk')
        self.assertEqual(s['nominal_risk_layers'],0)
        self.assertEqual(s['robust_section_island_layer_count'],0)
        self.assertEqual(s['occupied_layers'],10)
        self.assertAlmostEqual(s['first_layer_sampled_area_mm2'],12.)
        self.assertFalse(r['manufacturing_release'])
    def test_streaming_matches_larger_chunk(self):
        p=self.mesh('chunk',box(0,0,0,4,3,2))
        a=self.check(p,chunk_cells=1500);b=self.check(p,chunk_cells=200000)
        self.assertEqual(a['profiles'][0]['summary'],b['profiles'][0]['summary'])
        self.assertNotEqual(a['profiles'][0]['grid']['max_chunk_depth'],b['profiles'][0]['grid']['max_chunk_depth'])
    def test_45deg_ramp_is_grid_tolerance_not_robust_risk(self):
        q=cq.Workplane('XZ').polyline([(0,0),(2,0),(4,2),(0,2)]).close().extrude(3).val()
        p=self.mesh('ramp45',q)
        r=self.check(p,xy=.05);s=r['profiles'][0]['summary']
        self.assertAlmostEqual(s['max_finite_previous_layer_growth_mm'],.2,delta=.051)
        self.assertEqual(s['robust_risk_layers'],0)
        self.assertEqual(s['robust_section_island_layer_count'],0)
    def test_two_sided_bridge_has_candidate_not_release(self):
        q=box(0,0,0,2,4,4).fuse(box(10,0,0,2,4,4),box(0,0,4,12,4,1)).clean()
        p=self.mesh('bridge',q)
        r=self.check(p);s=r['profiles'][0]['summary']
        self.assertEqual(r['status'],'geometry_review_required')
        self.assertEqual(s['robust_section_island_layer_count'],0)
        self.assertAlmostEqual(s['max_candidate_anchored_gap_span_mm'],8.0,delta=.11)
        row=max(r['profiles'][0]['risk_layers'],key=lambda x:x['xy_bridge_candidate_area_mm2'])
        self.assertGreater(row['xy_bridge_candidate_area_mm2'],.75*row['nominal_risk_area_mm2'])
        # True long bridge is a candidate only, never a support-free pass.
        self.assertFalse(r['manufacturing_release'])
    def test_cantilever_not_two_sided_bridge(self):
        q=box(0,0,0,2,4,4).fuse(box(0,0,4,8,4,1)).clean();p=self.mesh('cantilever',q)
        r=self.check(p);s=r['profiles'][0]['summary']
        self.assertEqual(s['max_candidate_anchored_gap_span_mm'],0.)
        self.assertGreater(s['max_robust_unresolved_area_mm2'],18.)
        self.assertEqual(s['robust_section_island_layer_count'],0)
    def test_floating_island_blocked_even_with_expected_components(self):
        q=cq.Compound.makeCompound([box(0,0,0,3,3,4),box(8,0,2,2,2,2)])
        p=self.mesh('floating',q);r=self.check(p,components=2);s=r['profiles'][0]['summary']
        self.assertEqual(r['status'],'blocked_sampled_island')
        self.assertGreater(s['robust_section_island_layer_count'],0)
    def test_thin_witness_not_sufficient_structural_anchor(self):
        base=box(0,0,0,2,3,4);elevated=box(6,0,2,2,3,2)
        connector=box(1.95,1.475,2.0,4.1,.05,.05)
        q=base.fuse(connector,elevated).clean();self.assertEqual(len(q.Solids()),1)
        p=self.mesh('tiny-witness-link',q);r=self.check(p,xy=.025,layers=(.05,),chunk_cells=64000)
        s=r['profiles'][0]['summary']
        self.assertEqual(r['raw_mesh_validation']['edge_face_components'],1)
        self.assertEqual(s['robust_section_island_layer_count'],0)
        self.assertGreater(s['robust_thin_core_island_layer_count_diagnostic'],0)
        self.assertEqual(r['status'],'geometry_review_required')
    def test_no_previous_layer_is_not_silently_skipped(self):
        q=cq.Compound.makeCompound([box(0,0,0,2,2,1),box(0,0,2,2,2,1)])
        r=self.check(self.mesh('separated_z',q),components=2);s=r['profiles'][0]['summary']
        self.assertTrue(s['any_noninitial_occupied_layer_without_previous_occupied_layer'])
        self.assertEqual(r['status'],'blocked_sampled_island')
        rows=[p for p in r['profiles'][0]['risk_layers'] if p['no_previous_occupied_layer']]
        self.assertTrue(rows);self.assertIsNone(rows[0]['max_growth_mm'])
    def test_bed_size_and_z_declaration(self):
        p=self.mesh('oversize',box(-129,0,0,258,2,1));r=self.check(p)
        self.assertEqual(r['status'],'blocked_declared_bed_or_orientation');self.assertFalse(r['bed']['xy_fit_with_translation_only'])
        p=self.mesh('not-zero',box(0,0,.2,2,2,1));r=self.check(p)
        self.assertEqual(r['status'],'blocked_declared_bed_or_orientation');self.assertFalse(r['bed']['zmin_on_declared_build_plane'])
    def test_resource_gate(self):
        p=self.mesh('bounded',box(0,0,0,4,3,2))
        with self.assertRaisesRegex(ValueError,'resource limit'):
            self.check(p,max_layer_cells=5)
    def test_cli_exit_policy(self):
        p=self.mesh('cli',box(0,0,0,2,3,2).fuse(box(0,0,2,7,3,1)).clean())
        out=self.r/'report.json'
        args=[sys.executable,'-B',str(HERE/'layer_support_qa.py'),str(p),'--validation-dir',str(VALIDATION),
              '--orientation','z-up','--expected-components','1','--output',str(out)]
        a=subprocess.run(args,capture_output=True,text=True);self.assertEqual(a.returncode,0,a.stderr)
        self.assertTrue(out.is_file())
        b=subprocess.run(args+['--fail-on-review'],capture_output=True,text=True);self.assertEqual(b.returncode,1,b.stderr)

class TestDesignedSupportGapRaster(unittest.TestCase):
    """Synthetic sampled occupancy only; not a CAD part or print qualification."""
    def profile(self, support_reaches_preceding_layer):
        from unittest.mock import patch
        import numpy as np
        # The existing .2mm/.1mm screen defaults, not new design dimensions.
        # Broad side walls and a separate central support with two-cell
        # lateral spaces. In the gap trial the support terminates a whole
        # sampled layer below the first roof; walls remain occupied.
        walls=np.zeros((12,40),dtype=bool)
        walls[:,:8]=True;walls[:,32:]=True
        support=np.zeros_like(walls);support[:,10:30]=True
        base=walls|support
        predecessor=base if support_reaches_preceding_layer else walls
        roof=np.ones_like(walls)
        grid={'origin_xyz_mm':[.05,.05,.1], 'dimensions_xyz':[40,12,3],
              'total_sample_count':1440,'max_chunk_depth':1}
        samples=iter(enumerate((base,predecessor,roof)))
        with patch.object(qa,'section_stream',return_value=(grid,samples)):
            return qa.profile_screen(None,([0,0,0],[4,1.2,.6]),.1,.2,45.,.42,20.,.42,
                                     6_000_000,600_000_000,8_000_000)

    def test_intentional_support_release_layer_not_bonded_predecessor(self):
        gap=self.profile(False)
        contact=self.profile(True)
        # Both cases retain anchored side walls; this is not the generic
        # empty-predecessor/floating-island case.
        self.assertFalse(gap['summary']['any_noninitial_occupied_layer_without_previous_occupied_layer'])
        self.assertEqual(gap['summary']['robust_section_island_layer_count'],0)
        roof=next(r for r in gap['risk_layers'] if r['layer_index']==2)
        self.assertGreater(roof['robust_risk_area_mm2'],0.)
        self.assertGreater(roof['xy_bridge_candidate_area_mm2'],0.)
        # A straight bridge candidate must span the full 24-cell void;
        # earlier support must not silently shorten it. Some roof risk
        # remains unresolved even where there is a candidate elsewhere.
        self.assertAlmostEqual(roof['max_candidate_anchored_gap_span_mm'],24*.1,places=6)
        self.assertGreater(roof['robust_unresolved_area_mm2'],0.)
        # Hypothetical contact projection control: the central support is
        # present immediately below the roof, retaining lateral spaces.
        # This is a numerical contrast, not physical contact/removal proof.
        self.assertEqual(contact['summary']['nominal_risk_layers'],0)
        self.assertEqual(contact['summary']['max_candidate_anchored_gap_span_mm'],0.)


if __name__=='__main__':unittest.main()

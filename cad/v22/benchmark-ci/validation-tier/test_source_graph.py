"""Pure graph tests; no CAD, no native dependencies, no network."""
import copy
import unittest
from source_graph import *
from tier_policy import graph_index, plan_changes

def fixture():
    base={"audit_raw_stl.py","cap_well_round.py","case_outer.py","family.py",
          "family_proof.py","family_rim.py","layout_exact.py","print_geometry.py",
          "seam_native.py","seat_upper.py","split_stock.py","thumb_cleanup.py"}
    hardware={"battery.py","build_hardware.py","center_tools.py","door_m4.py",
              "latch.py","latch_transverse.py","m4_roof_flat.py","measured_eemb.py",
              "mesh_audit.py","power.py","roof_native.py"}
    files={JOINED+"joined_full_ci.py", COMPACT+"compact_full_ci.py",
           COMPACT+"compact_route_native.py", V9A+"audit_raw_stl.py",
           DFM+"focus_island_replay.py",DFM+"layer_support_qa.py",DFM+"test_layer_support_qa.py",
           REQ,RAW,RAW_TOPOLOGY,"tests/test_joined_step_exchange.py",
           *(WORKFLOWS+v+"-migration.yml" for v in
             ("joined-prepare","compact-prepare","v9a","dfm-core"))}
    files |= {r+p for r in (JOINED,COMPACT) for p in base}
    files |= {r+p for r in (JOINED+"lower_v9/",COMPACT+"lower_v9/",V9A)
              for p in NEGATIVE_NAMES}
    files |= {COMPACT+"hardware/"+p for p in hardware}
    return {p:"a"*40 for p in files}

def changes(path, complete=True):
    return {"schema":"cad-tier-changes.v1","complete":complete,
            "base_revision":"a"*40,"head_revision":"b"*40,"paths":[path]}

class TestSourceGraph(unittest.TestCase):
    def setUp(self):
        self.files=fixture()
        self.g=build_graph(self.files)
        self.nodes,_=graph_index(self.g)
    def simulated(self,path,complete=True):
        # Logical scope test only: no production graph can set complete here.
        scoped=copy.deepcopy(self.g)
        scoped["complete"]=True
        return plan_changes(scoped,changes(path,complete))[0]
    def test_default_never_narrows(self):
        self.assertFalse(self.g["complete"])
        self.assertEqual(len(self.nodes),29)
        self.assertEqual(set(self.nodes),plan_changes(self.g,changes(DFM+"layer_support_qa.py"))[0])
        self.assertTrue(all(set(n["source_paths"])<=set(self.files) for n in self.nodes.values()))
    def test_shared_negative_copies(self):
        for r in (V9A,JOINED+"lower_v9/",COMPACT+"lower_v9/"):
            self.assertEqual(set(self.nodes),self.simulated(r+"pin_tools.py"))
    def test_family_specific_and_downstream(self):
        self.assertEqual(21,len(self.simulated(JOINED+"layout_exact.py")))
        self.assertEqual(7,len(self.simulated(COMPACT+"hardware/door_m4.py")))
        dfm=self.simulated(DFM+"layer_support_qa.py")
        self.assertEqual(12,len(dfm))
        self.assertTrue(all(n.endswith(".dfm") for n in dfm))
        self.assertEqual(set(self.nodes),self.simulated(REQ))
    def test_transitive_raw_validation_imports(self):
        expected={"v9a.smoke"}|{n for n in self.nodes if n.endswith(".dfm")}
        for p in (RAW,RAW_TOPOLOGY):
            self.assertEqual(expected,self.simulated(p))
            self.assertEqual(set(self.nodes),plan_changes(self.g,changes(p))[0])
            f=fixture(); del f[p]
            with self.assertRaises(ValueError):build_graph(f)
    def test_unknown_or_incomplete(self):
        self.assertEqual(set(self.nodes),self.simulated("new-path.py"))
        self.assertEqual(set(self.nodes),self.simulated(DFM+"layer_support_qa.py",False))
    def test_required_members_and_extra_recipe_source(self):
        for p in (JOINED+"family.py",COMPACT+"hardware/door_m4.py",REQ):
            f=fixture()
            del f[p]
            with self.assertRaises(ValueError):build_graph(f)
        f=fixture(); f[JOINED+"new.py"]="a"*40
        with self.assertRaises(ValueError):build_graph(f)
    def test_prepare_roles_are_actual_distinct_files(self):
        self.assertEqual(len(self.nodes["narrow36.prepare"]["artifact_roles"]),11)
        self.assertEqual(len(self.nodes["compact289.prepare"]["artifact_roles"]),24)
        self.assertNotIn("prepared-step-set",self.nodes["compact289.prepare"]["artifact_roles"])
    def test_tree_inventory_rejects_unsafe_ambiguous(self):
        h=b"100644 blob "+b"a"*40+b"\t"
        self.assertEqual(inventory(h+b"foo/bar.py\0"),{"foo/bar.py":"a"*40})
        for d in (h+b"foo.py",h+b"../foo.py\0",h+b"foo.py\0"+h+b"foo.py\0",
                  b"120000 blob "+b"a"*40+b"\tlink.py\0"):
            with self.assertRaises(ValueError):inventory(d)

if __name__=="__main__":
    unittest.main()


"""Source-only exact historical reference and synthetic alias lock tests; no CadQuery import."""
from pathlib import Path
import hashlib
import json
import tempfile
import unittest
from fastener_lock import BASE,MANIFEST,SCHEMA,ORIGIN,COMMIT,NATIVE,LEGACY,ROLES,NATIVE_PINS,load_reference_lock,verify_references,verify_opt_in,resolve_reference
from verify import git_blob_sha1,SCHEMA as ALIAS_SCHEMA,load_manifest

class FastenerLockTests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.root=Path(self.t.name).resolve()
        data=b"alias source\n";self.c="cad/v22/a/example.py";self.a="cad/v22/b/example.py"
        for path in (self.c,self.a):self.write(path,data)
        self.alias={"schema":ALIAS_SCHEMA,"reference_commit":"a"*40,
            "components":[{"id":"sample.alias","canonical":self.c,"aliases":[self.a],"git_blob_sha1":git_blob_sha1(data)}]}
        self.write("cad/v22/shared_components/manifest.json",json.dumps(self.alias).encode())
        rows=[]
        for ident,(name,path) in NATIVE.items():
            payload=(Path(__file__).resolve().parent/"fastener_reference"/name).read_bytes();canonical=BASE+"/"+name;self.write(canonical,payload)
            self.assertEqual((git_blob_sha1(payload),hashlib.sha256(payload).hexdigest(),len(payload)),NATIVE_PINS[ident])
            rows.append({"component_id":ident,"local_name":name,"upstream_path":path,"canonical":canonical,
                         "git_blob_sha1":git_blob_sha1(payload),"sha256":hashlib.sha256(payload).hexdigest(),"bytes":len(payload)})
        self.manifest={"schema":SCHEMA,"repo":ORIGIN,"commit":COMMIT,"files":rows,"roles":json.loads(json.dumps(ROLES))}
        self.manifest_write()
    def write(self,p,b):
        q=self.root/p;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(b);return q
    def manifest_write(self):
        self.write(MANIFEST,json.dumps(self.manifest).encode())
    def test_opt_in_and_resolve(self):
        x=verify_opt_in(self.root);self.assertTrue(x["passed"]);self.assertEqual(x["alias_lock"]["file_count"],2);self.assertEqual(x["reference_lock"]["native_reference_count"],2)
        for ident,(name,_) in NATIVE.items():self.assertEqual(resolve_reference(self.root,ident),self.root/BASE/name)
        with self.assertRaisesRegex(ValueError,"metadata only"):resolve_reference(self.root,LEGACY)
        with self.assertRaises(ValueError):resolve_reference(self.root,"hardware_reference.wrong")
    def test_existing_alias_drift_still_blocks(self):
        self.write(self.a,b"altered alias")
        self.assertFalse(verify_opt_in(self.root)["passed"])
        with self.assertRaises(ValueError):resolve_reference(self.root,next(iter(NATIVE)))
    def test_existing_alias_requirement_not_weakened(self):
        self.alias["components"][0]["aliases"]=[];self.write("cad/v22/shared_components/manifest.json",json.dumps(self.alias).encode())
        with self.assertRaisesRegex(ValueError,"missing aliases"):load_manifest(self.root/"cad/v22/shared_components/manifest.json")
    def test_native_drift_blocks_both_resolutions(self):
        self.write(self.manifest["files"][0]["canonical"],b"changed reference text")
        self.assertFalse(verify_opt_in(self.root)["passed"])
        for ident in NATIVE:
            with self.assertRaises(ValueError):resolve_reference(self.root,ident)
    def test_coordinated_source_and_manifest_repin_rejected(self):
        for row in self.manifest["files"]:
            with self.subTest(component=row["component_id"]):
                old=row.copy();canonical=row["canonical"];original=(self.root/canonical).read_bytes()
                changed=original+b"\n# altered historical source with coordinated pin update\n"
                self.write(canonical,changed)
                row.update(git_blob_sha1=git_blob_sha1(changed),sha256=hashlib.sha256(changed).hexdigest(),bytes=len(changed))
                self.manifest_write()
                for call in (lambda:load_reference_lock(self.root),lambda:verify_references(self.root,self.manifest),lambda:verify_opt_in(self.root)):
                    with self.assertRaisesRegex(ValueError,"immutable historical reference pin mismatch"):call()
                for ident in NATIVE:
                    with self.assertRaisesRegex(ValueError,"immutable historical reference pin mismatch"):resolve_reference(self.root,ident)
                row.clear();row.update(old);self.write(canonical,original);self.manifest_write()
        self.assertTrue(verify_opt_in(self.root)["passed"])
    def test_legacy4_cannot_become_native_via_manifest(self):
        self.manifest["roles"][2]["native_source_admitted"]=True;self.manifest_write()
        with self.assertRaisesRegex(ValueError,"role distinction"):load_reference_lock(self.root)
    def test_canonical_singletons_not_alias_overrides(self):
        self.manifest["files"][0]["aliases"]=[self.c];self.manifest_write()
        with self.assertRaises(ValueError):load_reference_lock(self.root)
    def test_component_path_escape(self):
        self.manifest["files"][0]["canonical"]="cad/v22/../../outside.py";self.manifest_write()
        with self.assertRaises(ValueError):load_reference_lock(self.root)
    def test_duplicate_reference_or_key_rejected(self):
        old=self.manifest["files"][1];self.manifest["files"][1]=self.manifest["files"][0];self.manifest_write()
        with self.assertRaises(ValueError):load_reference_lock(self.root)
        self.manifest["files"][1]=old;self.manifest_write()
        p=self.root/MANIFEST;p.write_text(p.read_text().replace("{",'{ "schema": "duplicate",',1))
        with self.assertRaisesRegex(ValueError,"duplicate"):load_reference_lock(self.root)
    def test_same_bytes_native_symlink_rejected(self):
        q=self.root/self.manifest["files"][0]["canonical"];b=q.read_bytes();q.unlink();target=self.write("cad/v22/elsewhere.py",b);q.symlink_to(target)
        self.assertFalse(verify_opt_in(self.root)["passed"])
    def test_same_bytes_manifest_symlink_rejected(self):
        q=self.root/MANIFEST;b=q.read_bytes();q.unlink();target=self.write("cad/v22/elsewhere.json",b);q.symlink_to(target)
        with self.assertRaises(ValueError):load_reference_lock(self.root)

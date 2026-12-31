"""Pure synthetic byte fixtures, not CAD files or geometry proofs."""
import os
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import free_flag as f

def fake_suffix(free=1,dim=2,tail_marker=42,first_prefix=b"\nOpen CASCADE Topology V4\nsynthetic test only"):
    return (first_prefix+bytes([42,dim,free,1,0,0,0,0,0])+
            struct.pack("<Bii",0,2,0)+bytes([tail_marker])+struct.pack("<Bii",0,1,0))
def call(a,b,version=f.KNOWN_RUNTIME,dist=f.KNOWN_DISTRIBUTION):
    return f.classify(a,b,occt_version=version,distribution_version=dist)
class TestPureClassifier(unittest.TestCase):
    def test_identity_never_material_or_release(self):
        r=call(b"generic",b"generic")
        self.assertEqual(r["classification"],"IDENTICAL_BYTES")
        self.assertEqual(r["byte_identity_gate"],"MATCH")
        self.assertEqual(r["material_equivalence"],"NOT_EVALUATED")
        self.assertEqual(r["cache_or_release_admission"],"NOT_EVALUATED")
        self.assertFalse(r["known_synthetic_input"])
    def test_suffix_alone_cannot_classify_known(self):
        a,b=fake_suffix(1),fake_suffix(0)
        self.assertEqual(call(a,b)["classification"],"UNKNOWN_MUTATION")
        self.assertEqual(call(a,b)["byte_identity_gate"],"HOLD")
    def test_exact_pinned_pair_branch_pure(self):
        # Mock ONLY contract constants for manufactured byte-control fixture.
        # Real CLI constants cannot be supplied by the caller; no CAD success.
        a,b=fake_suffix(1),fake_suffix(0)
        with patch.multiple(f,KNOWN_BEFORE=f.sha(a),KNOWN_AFTER=f.sha(b),KNOWN_SIZE=len(a),KNOWN_FREE_OFFSET=len(a)-26):
            r=call(a,b)
            self.assertEqual(r["classification"],"KNOWN_SYNTHETIC_ROOT_FREE_ONLY")
            self.assertEqual(r["byte_identity_gate"],"HOLD")
            self.assertEqual(r["cache_or_release_admission"],"HOLD")
            self.assertEqual(r["material_equivalence"],"NOT_EVALUATED")
            for other in (b+b" ", b[:-1]+b"\x01", fake_suffix(0,dim=3), fake_suffix(0,tail_marker=0)):
                self.assertEqual(call(a,other)["classification"],"UNKNOWN_MUTATION")
            self.assertEqual(call(a,b,version="8.0")["classification"],"UNKNOWN_MUTATION")
            self.assertEqual(call(a,b,dist="changed")["classification"],"UNKNOWN_MUTATION")
            self.assertEqual(call(b,a)["classification"],"UNKNOWN_MUTATION")
    def test_wrong_prefix_or_topology_rejected(self):
        for b in (fake_suffix(1,dim=1),fake_suffix(1,tail_marker=0),fake_suffix(1,first_prefix=b"bad"), fake_suffix(2)):
            with self.assertRaises(ValueError):f.decode_known_single_shell_suffix(b)
    def test_unknown_byte_mutation_holds(self):
        for a,b in ((b"foo",b"bar"),(b"foo",b"fooo")):
            r=call(a,b)
            self.assertEqual(r["classification"],"UNKNOWN_MUTATION")
            self.assertEqual(r["byte_identity_gate"],"HOLD")
    def test_empty_oversized_refused(self):
        for a,b in ((b"",b""),(b"a",b"x"*(f.MAX_BYTES+1))):
            with self.assertRaises(ValueError):call(a,b)
class TestBoundedAcquisition(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
    def test_regular_size_cap_and_empty(self):
        p=self.root/"a";p.write_bytes(b"x"*f.MAX_BYTES)
        self.assertEqual(f.read_bounded(p),b"x"*f.MAX_BYTES)
        for data in (b"",b"x"*(f.MAX_BYTES+1)):
            p.write_bytes(data)
            with self.assertRaises((ValueError,OSError)):f.read_bounded(p)
    def test_symlink_and_fifo_rejected_without_blocking(self):
        target=self.root/"target";target.write_bytes(b"test")
        link=self.root/"link";link.symlink_to(target)
        fifo=self.root/"fifo";os.mkfifo(fifo)
        for p in (link,fifo,self.root):
            with self.assertRaises((ValueError,OSError)):f.read_bounded(p)
    def test_replaced_path_refused_even_with_same_bytes(self):
        p=self.root/"a";p.write_bytes(b"test")
        replacement=self.root/"b";replacement.write_bytes(b"test")
        original_read=os.read;changed=False
        def read(fd,n):
            nonlocal changed
            data=original_read(fd,n)
            if data and not changed:
                changed=True;os.replace(replacement,p)
            return data
        with patch.object(f.os,"read",side_effect=read):
            with self.assertRaisesRegex(ValueError,"changed"):f.read_bounded(p)
    def test_same_length_content_change_refused(self):
        p=self.root/"a";p.write_bytes(b"test")
        original_read=os.read;changed=False
        def read(fd,n):
            nonlocal changed
            data=original_read(fd,n)
            if data and not changed:
                changed=True;p.write_bytes(b"abcd")
            return data
        with patch.object(f.os,"read",side_effect=read):
            with self.assertRaisesRegex(ValueError,"changed"):f.read_bounded(p)
if __name__=="__main__":unittest.main()

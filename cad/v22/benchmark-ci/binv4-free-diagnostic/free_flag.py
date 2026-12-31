#!/usr/bin/env python3
"""Tiny pure-byte diagnostic; deliberately no general BREP parser or CAD engine.
Known scope: observed standalone 10mm synthetic cube, BinTools V4, OCCT 7.8.1.1.
Never normalize bytes. Never certify material, cache reuse or release."""
import argparse
import hashlib
import json
import os
import stat
import struct
import sys
from pathlib import Path

FORMAT=b"\nOpen CASCADE Topology V4"
MAX_BYTES=65536
KNOWN_RUNTIME="7.8.1.1"
KNOWN_DISTRIBUTION="7.8.1.1.post1"
# Exact, independently observed synthetic compound-add pair. No user CAD or
# private keyboard checkpoint. General files remain UNKNOWN.
KNOWN_BEFORE="49ab7674a00b2c1d3e286c8a33bc34fe0cc4def9be6fc13083d5b115c718407b"
KNOWN_AFTER="8048a80cf70ea9f0365acc48c581de4869ffdc9dd48eab781fbd0b83b9c2f84a"
KNOWN_SIZE=4494
KNOWN_FREE_OFFSET=4468
FLAG_NAMES=("Free","Modified","Checked","Orientable","Closed","Infinite","Convex")

def sha(x):
    return hashlib.sha256(x).hexdigest()

def decode_known_single_shell_suffix(data):
    """Recognize the last record layout of our pinned synthetic fixture only.
    A matching suffix is NOT sufficient to identify any other BREP's record.
    Caller must first verify the complete known fixture byte digest.
    """
    if not data.startswith(FORMAT) or len(data)<27:
        raise ValueError("not expected version")
    i=len(data)-27
    if i==0 or data[i-1]!=42 or data[i]!=2:
        raise ValueError("not expected final SOLID record")
    values=list(data[i+1:i+8])
    if len(values)!=7 or any(v not in (0,1) for v in values):
        raise ValueError("bad flag byte")
    child=struct.unpack("<Bii",data[i+8:i+17])
    root=struct.unpack("<Bii",data[i+18:i+27])
    if data[i+17]!=42 or child!=(0,2,0) or root!=(0,1,0):
        raise ValueError("unexpected synthetic references")
    return dict(free_offset=i+1,flags=dict(zip(FLAG_NAMES,values)),
                child_shell_ref=child,root_ref=root)

def classify(before,after,*,occt_version,distribution_version):
    if not (isinstance(before,bytes) and isinstance(after,bytes)):
        raise TypeError("bytes only")
    if not (0<len(before)<=MAX_BYTES and 0<len(after)<=MAX_BYTES):
        raise ValueError("empty or oversized diagnostic input")
    hb,ha=sha(before),sha(after)
    identity=before==after
    pinned_runtime=(occt_version==KNOWN_RUNTIME and distribution_version==KNOWN_DISTRIBUTION)
    known_input=pinned_runtime and len(before)==KNOWN_SIZE and hb==KNOWN_BEFORE
    report=dict(classification="IDENTICAL_BYTES" if identity else "UNKNOWN_MUTATION",
                byte_identity=identity,
                byte_identity_gate="MATCH" if identity else "HOLD",
                material_equivalence="NOT_EVALUATED",
                cache_or_release_admission="NOT_EVALUATED",
                declared_runtime_scope_matches=pinned_runtime,
                known_synthetic_input=known_input,
                before_sha256=hb,after_sha256=ha,before_bytes=len(before),after_bytes=len(after))
    if identity:
        return report
    report["cache_or_release_admission"]="HOLD"
    if not known_input or len(after)!=KNOWN_SIZE or ha!=KNOWN_AFTER:
        return report
    # Full pair is pinned before parsing. Do not generalize by byte offsets,
    # matching suffix alone, or a caller-supplied "trusted" offset.
    try:
        a,b=decode_known_single_shell_suffix(before),decode_known_single_shell_suffix(after)
    except ValueError:
        return report
    diff=[(i,x,y) for i,(x,y) in enumerate(zip(before,after))if x!=y]
    other=all(a["flags"][k]==b["flags"][k] for k in FLAG_NAMES if k!="Free")
    if (a["free_offset"]==b["free_offset"]==KNOWN_FREE_OFFSET
            and diff==[(KNOWN_FREE_OFFSET,1,0)]
            and a["flags"]["Free"]==1 and b["flags"]["Free"]==0 and other
            and a["root_ref"]==b["root_ref"] and a["child_shell_ref"]==b["child_shell_ref"]):
        report.update(classification="KNOWN_SYNTHETIC_ROOT_FREE_ONLY",
                      observed_byte_offset=KNOWN_FREE_OFFSET,before_free=True,after_free=False)
    return report

def read_bounded(path):
    """Linux regular-file-only read; never follow a terminal symlink or wait on FIFO.
    Compare path/descriptor identity and metadata before/after, and re-read
    the bounded descriptor to detect changing content. No claim against
    malicious concurrent mutation outside this finite acquisition.
    """
    def identity(st):
        if not stat.S_ISREG(st.st_mode) or not 0<st.st_size<=MAX_BYTES:
            raise ValueError("not a bounded regular file")
        return (st.st_dev,st.st_ino,st.st_mode,st.st_nlink,st.st_size,
                st.st_mtime_ns,st.st_ctime_ns)

    def read_fd(fd,expected):
        buf=bytearray()
        while len(buf)<=MAX_BYTES:
            chunk=os.read(fd,MAX_BYTES+1-len(buf))
            if not chunk:break
            buf.extend(chunk)
        if len(buf)!=expected or not 0<len(buf)<=MAX_BYTES:
            raise ValueError("file size drift")
        return bytes(buf)

    if not hasattr(os,"O_NOFOLLOW") or not hasattr(os,"O_NONBLOCK"):
        raise OSError("required no-follow/non-blocking flags unavailable")
    before=identity(path.lstat())
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|getattr(os,"O_CLOEXEC",0))
    try:
        if identity(os.fstat(fd))!=before:
            raise ValueError("file identity changed during open")
        first=read_fd(fd,before[4])
        if identity(os.fstat(fd))!=before:
            raise ValueError("file metadata changed during read")
        os.lseek(fd,0,os.SEEK_SET)
        second=read_fd(fd,before[4])
        if first!=second or identity(os.fstat(fd))!=before or identity(path.lstat())!=before:
            raise ValueError("file identity/content changed during acquisition")
        return first
    finally:
        os.close(fd)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("before",type=Path);p.add_argument("after",type=Path)
    p.add_argument("--occt-version",required=True)
    p.add_argument("--distribution-version",required=True)
    a=p.parse_args()
    try:
        report=classify(read_bounded(a.before),read_bounded(a.after),occt_version=a.occt_version,distribution_version=a.distribution_version)
    except (OSError,ValueError,TypeError) as e:
        report=dict(classification="UNREADABLE_INPUT",byte_identity=None,byte_identity_gate="HOLD",material_equivalence="NOT_EVALUATED",cache_or_release_admission="HOLD",error=type(e).__name__)
    print(json.dumps(report,indent=2))
    return 0 if report["byte_identity_gate"]=="MATCH" else 1
if __name__=="__main__":sys.exit(main())

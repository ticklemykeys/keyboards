# Synthetic BinTools V4 Free-flag diagnostic

Pure Python byte comparison. No CAD engine, no BREP import, no Boolean,
no normalization, no actual keyboard geometry, no release admission. A
positive classification recognizes only one exact previously observed generic
10mm synthetic cube pair, with complete pinned SHA-256 identities and explicit
declared OCCT 7.8.1.1 / cadquery-ocp 7.8.1.1.post1. It is not a general BinTools
parser or a method for ignoring different geometry bytes.

The V4 terminal solid record for the exact known fixture contains a shape type,
seven boolean flags in a fixed sequence (including Free first), and unchanged
single-shell/root references. The known pair changed precisely byte4468
(indexed from zero) from 1 to 0. Unknown versions, unknown pairs, a suffix match
alone, reverse changes and any other byte changes cannot be classified as this
known mutation. A declared version is context supplied by the caller, not an
independent runtime attestation.

The diagnostic reports byte identity independently from material and artifact
admission. Even the known Free-only change remains HOLD, exit 1. Exact byte
identity is a byte-only MATCH, not validity or material equivalence.
Use fresh isolated disposable operands for geometry comparisons; retain original
frozen artifact and trusted proof identity. Never alter a flag or clear a HOLD
using this classifier.

Pinned primary sources:
- [BinTools writer](https://github.com/Open-Cascade-SAS/OCCT/blob/V7_8_1/src/BinTools/BinTools.cxx)
- [V4 ShapeSet serialization](https://github.com/Open-Cascade-SAS/OCCT/blob/V7_8_1/src/BinTools/BinTools_ShapeSet.cxx)
- [TopoDS builder child freezing](https://github.com/Open-Cascade-SAS/OCCT/blob/V7_8_1/src/TopoDS/TopoDS_Builder.cxx)
- [Topology flag meaning](https://github.com/Open-Cascade-SAS/OCCT/blob/V7_8_1/src/TopoDS/TopoDS_TShape.hxx)

```sh
python -m unittest -v test_free_flag.py
python free_flag.py BEFORE.bin AFTER.bin --occt-version 7.8.1.1 --distribution-version 7.8.1.1.post1
```

CLI uses Linux O_NOFOLLOW/O_NONBLOCK and permits only nonempty regular files up to 64 KiB. It verifies descriptor/path identity and metadata before/after and reads bounded content twice. Terminal symlinks, FIFOs, non-regular files, replacement and content drift are HOLD. It is not a general filesystem attestation.

Test suite uses small manufactured byte fixtures and mocks only the exact hash
contract for one branch-coverage test; no fabricated bytes are admitted by the
actual command-line classifier. Ten pure byte/file tests passed, including symlink, FIFO, path replacement and content-drift refusal. Exact previously observed
generic synthetic pair was classified KNOWN_SYNTHETIC_ROOT_FREE_ONLY and held.
No binary fixture, CAD files, logs or other outputs need be distributed with
this source candidate.

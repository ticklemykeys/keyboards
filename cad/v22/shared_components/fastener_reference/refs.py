"""Local reference/guard roles only; no receiver, pilot, driver, plate or fit policy.

The two historical source files are copied verbatim.  Their native operations
are not replaced.  Source bytes are checked before either vendored module imports. Call the explicit verifier again when preparing a diagnostic.
No geometry creation, worktree mutation or imports from variant directories
during import of this module.
"""
from dataclasses import dataclass
from pathlib import Path
import hashlib
import json
import math
import os
import stat
import sys
import types
from importlib.machinery import ModuleSpec

if sys.flags.optimize != 0 or not __debug__:
    raise RuntimeError("fastener reference requires non-optimized Python")

@dataclass(frozen=True)
class Reference:
    name: str
    evidence: str
    axial_mm: float
    outside_diameter_mm: float

# Internal *reference-role* strings, not registry or purchased part identifiers.
NOMINAL_M4X8 = Reference("m4x8-shcs-nominal", "owner-preferred nominal, physical screw unmeasured", 8.0, 4.0)
MEASURED6 = Reference("m4-insert-measured6", "owner sample OD and axial measurement; no tolerance certification", 6.0, 6.01)
LEGACY4 = Reference("m4-insert-legacy4", "historical catalogue nominal only; no measured6 substitution", 4.0, 6.3)

class ReferenceOnlyError(ValueError):
    """A role has evidence metadata but no admitted native reference factory."""

def _no_symlink_absolute(path):
    # Never resolve (and thereby erase) a link before checking the actual path.
    p=Path(path)
    if not p.is_absolute() or ".." in p.parts or any(x.is_symlink() for x in (p,*p.parents)):
        raise ReferenceOnlyError(f"symlink or ambiguous reference path: {p}")
    if p.resolve(strict=True)!=p:
        raise ReferenceOnlyError(f"non-canonical reference path: {p}")
    return p

def _source_directory():
    if __package__!="fastener_reference" or __name__!="fastener_reference.refs":
        raise ReferenceOnlyError("unexpected qualified source loader")
    package=sys.modules.get(__package__)
    here=_no_symlink_absolute(Path(__file__)).parent
    if package is None or list(getattr(package,"__path__",[]))!=[str(here)]:
        raise ReferenceOnlyError("ambiguous package search path")
    if _no_symlink_absolute(Path(package.__file__)).parent!=here or \
       getattr(__spec__,"origin",None)!=__file__ or \
       getattr(package.__spec__,"origin",None)!=package.__file__:
        raise ReferenceOnlyError("package/module origin mismatch")
    return here

def _read_at(dirfd,name):
    # Static symlinks and nonregular entries rejected before reading bytes.
    if type(name)is not str or name not in {"source-pins.json","m4_shcs.py","measured_insert.py"}:
        raise ReferenceOnlyError("unexpected source file name")
    try:
        fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=dirfd)
        with os.fdopen(fd,"rb") as f:
            if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
                raise ReferenceOnlyError(f"nonregular source file: {name}")
            return f.read()
    except OSError as exc:
        raise ReferenceOnlyError(f"cannot read exact non-symlink source file: {name}") from exc

def _no_duplicate_keys(pairs):
    obj={}
    for key,value in pairs:
        if key in obj:
            raise ReferenceOnlyError(f"duplicate manifest key: {key}")
        obj[key]=value
    return obj

def _verified_bytes():
    if sys.flags.optimize != 0 or not __debug__:
        raise ReferenceOnlyError("optimized Python forbidden")
    here=_source_directory()
    expected={
        "m4_shcs.py": ("cad/v22/dec26-common-native-m4/m4_shcs.py","6777af71b201bb5cd06940ceadcb9aa15f3998e5","f9872425abcc471cc0c3d725b8db6b0d08c573987420533ea7a4aa166b0e937b"),
        "measured_insert.py": ("cad/v22/dec26-measured-insert6-source/measured_insert.py","637c3713045a30214b8f29fd644415756e21512d","8cbf6c21ba57b76fe33a63f900638ff0304621b751513a1b2347dca32093279b"),
    }
    dirfd=os.open(here,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        manifest=json.loads(_read_at(dirfd,"source-pins.json"),object_pairs_hook=_no_duplicate_keys)
        if manifest["repo"]!="WaylonWalker/zmk-config-42block" or manifest["commit"]!="bf9752d5bef156a7949d22b23ef2f683c586fcc8":
            raise ReferenceOnlyError("historical source anchor mismatch")
        rows=manifest["files"]
        if len(rows)!=2 or {r["local_name"] for r in rows}!=set(expected):
            raise ReferenceOnlyError("unexpected source pin set")
        payloads={}
        for row in rows:
            name=row["local_name"];b=_read_at(dirfd,name)
            path,g,h=expected[name]
            actual=(hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest(),hashlib.sha256(b).hexdigest())
            if row["upstream_path"]!=path or actual!=(g,h) or actual!=(row["git_blob_sha1"],row["sha256"]) or len(b)!=row["bytes"]:
                raise ReferenceOnlyError(f"historical source byte mismatch: {name}")
            payloads[name]=b
        return here,manifest,payloads
    finally:
        os.close(dirfd)

def verify_source_pins():
    """Explicit read-only check; no native or bytecode import."""
    return _verified_bytes()[1]

def _load_exact_sources():
    """Compile the exact verified in-memory bytes, never use a SourceFileLoader/pyc.
    Both files validated before either executes. Reject preloaded qualified or
    ambiguous unqualified names, including names without real module objects.
    """
    here,manifest,payloads=_verified_bytes()
    stems=("m4_shcs","measured_insert")
    names=[f"{__package__}.{stem}" for stem in stems]
    package=sys.modules[__package__]
    if any(name in sys.modules for name in (*stems,*names)) or any(stem in vars(package) for stem in stems):
        raise ReferenceOnlyError("ambiguous/preloaded fastener reference module")
    # Both immutable byte strings compiled before runtime side effects.
    code=[compile(payloads[stem+".py"],str(here/(stem+".py")),"exec",dont_inherit=True,optimize=0) for stem in stems]
    loaded=[]
    try:
        for stem,name,c in zip(stems,names,code):
            module=types.ModuleType(name)
            module.__file__=str(here/(stem+".py"))
            module.__package__=__package__
            module.__spec__=ModuleSpec(name,loader=None,origin=module.__file__)
            module.__cached__=None
            sys.modules[name]=module
            loaded.append((stem,name,module))
            exec(c,module.__dict__)
            if sys.modules.get(name)is not module:
                raise ReferenceOnlyError("source mutated qualified module binding")
        for stem,name,module in loaded:
            setattr(package,stem,module)
        return tuple(m for _,_,m in loaded)
    except BaseException:
        for stem,name,module in loaded:
            if sys.modules.get(name)is module:
                del sys.modules[name]
            if vars(package).get(stem)is module:
                delattr(package,stem)
        raise

# No normal vendored module import: exact byte strings above are the inputs.
m4_shcs,measured_insert=_load_exact_sources()
import cadquery as cq

def nominal_screw_visual(*, illustrative_thread=False):
    """Exact historical native positive. Not a clearance or certified thread model."""
    return m4_shcs.positive(m4_shcs.M4(),detailed=illustrative_thread)

def nominal_screw_guard_parts():
    """Two separate full nominal cylinders (head−Z, shank+Z).
    Closed nominal volumes touch only at bearing plane; caller may query each
    separately. No destructive union or inferred dimensional tolerance.
    The visual positive's recess/chamfers are deliberately absent here.
    """
    p=m4_shcs.M4();v=cq.Vector
    return {
        "head_nominal_full":cq.Solid.makeCylinder(p.head_d/2,p.head_h,v(0,0,-p.head_h)),
        "shank_nominal_full":cq.Solid.makeCylinder(p.major_d/2,p.length,v(0,0,0)),
    }

def measured6_envelope():
    """Exact source measured-sample maximum outer cylinder, NOT a pilot tool."""
    return measured_insert.conservative_envelope(measured_insert.MeasuredInsert())

def measured6_indicative_visual():
    """Historical uncertain smooth stepped positive; no thread/knurl fit claim."""
    return measured_insert.indicative_positive(measured_insert.MeasuredInsert())

def insert_envelope(*, reference: Reference):
    """Require explicit choice; legacy4 never silently gives a measured6 solid."""
    if reference is MEASURED6:
        return measured6_envelope()
    if reference is LEGACY4:
        raise ReferenceOnlyError("legacy4 historical nominal only; supply separately pinned native legacy source")
    raise ReferenceOnlyError("unsupported measured-insert reference; no fallback")

def _vector(value):
    v=value if isinstance(value,cq.Vector) else cq.Vector(*value)
    if not all(math.isfinite(u) for u in (v.x,v.y,v.z)):
        raise ValueError("non-finite pose")
    return v

def _pose_vectors(origin,axis):
    origin,axis=_vector(origin),_vector(axis)
    if axis.Length<=1e-12:
        raise ValueError("zero pose direction")
    return origin,axis

def screw_pose(shape, *, bearing_origin, shank_axis):
    """Exact original rigid pose: source bearing Z0, shank +Z."""
    p,d=_pose_vectors(bearing_origin,shank_axis)
    return m4_shcs.pose(shape,p,d)

def measured6_pose(shape, *, local_z0_origin, axial_direction):
    """Exact original measured insert rigid pose: local Z0 at large-end reference.
    Variant owns actual setting plane and heater/driver/removal orientation.
    """
    p,d=_pose_vectors(local_z0_origin,axial_direction)
    return measured_insert.placed(shape,p,d)

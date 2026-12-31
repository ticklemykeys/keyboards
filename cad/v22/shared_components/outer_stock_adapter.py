"""Canonical source-native outer stock primitive import; no historical sibling import."""
from __future__ import annotations
import hashlib
import importlib.util
from pathlib import Path
import sys

# Also works as a namespace-package import from cad/v22.
if __package__:
    from .verify import load_manifest, canonical_path, git_blob_sha1
else:
    from verify import load_manifest, canonical_path, git_blob_sha1

HERE = Path(__file__).resolve().parent
COMPONENT = "joined_common.case_outer"

def outer_module(root: Path, manifest_path: Path = HERE / "manifest.json"):
    """Return the exact locked outer stock source module, under its own qualified name.

    Verifies the whole current source lock before resolving. Executes the
    canonical source bytes directly (no bytecode cache or global import-path
    mutation). This adapter is deliberately scoped to one source-local module with only CadQuery/stdlib dependencies;
    not a general loader for historical bare sibling imports.
    """
    lock=load_manifest(manifest_path)
    path=canonical_path(Path(root),lock,COMPONENT)
    row=next(x for x in lock["components"] if x["id"]==COMPONENT)
    data=path.read_bytes()
    sha=git_blob_sha1(data)
    if sha!=row["git_blob_sha1"]:
        raise ValueError("canonical outer stock bytes changed after lock verification")
    # Path-qualified identity prevents two different checkouts from reusing
    # a module accidentally while retaining the same class identity within a checkout.
    path_digest=hashlib.sha256(str(path).encode("utf-8")).hexdigest()[:20]
    name=f"_tmk_shared_case_outer_{sha}_{path_digest}"
    cached=sys.modules.get(name)
    if cached is not None:
        if Path(cached.__file__)!=path or getattr(cached,"_tmk_source_blob",None)!=sha:
            raise RuntimeError("unexpected canonical outer stock cache identity")
        return cached
    spec=importlib.util.spec_from_file_location(name,path)
    if spec is None:
        raise RuntimeError("unable to construct qualified outer stock source spec")
    module=importlib.util.module_from_spec(spec)
    module._tmk_source_blob=sha
    # dataclass processing requires the canonical qualified module in sys.modules.
    sys.modules[name]=module
    try:
        exec(compile(data,str(path),"exec",dont_inherit=True,optimize=0),module.__dict__)
        if not all(hasattr(module,n) for n in ("Outer","outline","wrist_tool","build","outer_perimeter")):
            raise RuntimeError("locked outer stock source interface changed")
    except BaseException:
        if sys.modules.get(name) is module:del sys.modules[name]
        raise
    return module

# Canonical pure layout-transform adapter (private candidate)

Additive import adapter for the already locked joined_common.layout_exact component,
Git blob 2c06c6daef03d4635fbb85d3e6b5a3937b15d140. Existing original joined
and compact alias source files remain unchanged; the adapter is not an
automatic redirect of either production generator.

For a future caller with cad/v22 on its import path:
    from shared_components.layout_adapter import layout_module
    generator = layout_module(repository_root)
    positions = generator.build(generator.Layout())
    rotate = generator.rotate

The adapter verifies the entire source lock, resolves the verified existing
canonical source, rehashes the source bytes before execution, and loads it
under a path-and-content-qualified module identity. It does not modify
sys.path, import bare layout_exact, write bytecode, import CadQuery, rewrite
any source formula, or duplicate display/firmware matrix association.
The returned object is the actual source module, with the original Layout
dataclass/build/rotate API. This is an ordinary trusted Python module in the
caller process, not a sandbox for untrusted code, and its cached module should
not be monkeypatched by production callers.

Actual parity test:
    python3 -B cad/v22/shared_components/compare_layout_adapter.py --root . --receipt /tmp/new-layout-parity.json

Run this diagnostic in a fresh separate Python process, not by importing its main
into another running CAD application. It rejects optimized Python, an existing
receipt (including dangling symlinks), and noncanonical/symlink receipt parent
directories. It exclusively creates the receipt after passing every explicit
check. Temporary sys.path insertion and bindings are restored on import/check
failure. The original actual parity receipt predates this safety-only revision.

This diagnostic loads the exact canonical and legacy joined/compact source
aliases under distinct names. Source-default original 21 positions and
one explicitly nonproduction parameter fixture match exactly, including
rotation. It also calls the actual existing family's pure build_layout
function before and after temporarily binding its two imported pure functions
to the canonical component in the diagnostic process. All four existing
family presets match exactly: original42 (21 per right hand), wide36 (18),
narrow36 (18), extended54 (27). Family itself imports CadQuery, but this
test performs no geometry generation or Boolean. No board source or layout
parameters changed; no site export, hand/matrix binding, or product release.

Run unit tests as in the existing shared lock README. Next migration can
replace only the layout import in a separately reviewed consumer, compare
exact source parameter/preset outputs against a pinned fixture, and rerun
the relevant existing preparation smoke. Keep immutable historical paths
for replay. This does not waive any signed native or assembly HOLD.

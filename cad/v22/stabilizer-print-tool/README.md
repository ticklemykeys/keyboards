# Experimental reusable stabilizer print tool

This is a source-native geometry utility, not a finished keyboard or manufacturing approval. It exposes only the reviewed 2U stabilizer settings. Other sizes or parameter combinations require their own review; 6.25U is not enabled. The exact dependency `stabilizer_native.py` is pinned by SHA256 and the wrapper verifies and executes the adjacent source bytes without importing any cached or ambient same-named module. If the source changes, the wrapper refuses instead of falling back.

## Reusable API

```python
from stabilizer_print_tool import make_tool
geometry = make_tool()
negatives = geometry["negative_tools"]      # seven native stabilizer tools
supports = geometry["support_positives"]    # two independent removable plugs
```

Use `make_tool(with_supports=False)` for negative primitives only. The existing MX core and separate cap-well operations are not included. Do not fuse independently removable supports with the host, each other, or the retained MX core. There is deliberately no support in the shared wire raceway. The reviewed plugs are 8.9×16.1 mm, 0.4 mm corner radius, top Z6.65 mm. The generic lower tool constructs 9.3×16.5 mm at the default clearance (clearance increases width, not depth); the reviewed isolated coupon pocket was 16.5 mm deep. Keep the plugs unchanged and verify actual host clearance, static interference and complete extraction path independently. Nominal dimensions alone do not prove the host gap. Actual stabilizer hardware, slicer behavior and physical print/removal still require qualification. No release claim follows from this API or test.

## Runtime and tests

Python 3.12 and CadQuery 2.7.0 were used for the source-only checks. Run with normal (non-optimized) Python:

```sh
python -m pip install -r requirements.txt
python -m unittest -v
python stabilizer_print_tool.py
```

Tests cover seven valid one-solid negatives, two independently removable positive shapes with exact reviewed volume/bounds, no-support mode, unsupported settings, cached-module substitution and modified-source refusal before execution. They do not build an actual host or prove hardware fit. The unchanged dependency contains legacy coupon/export code that optionally needs the original separate native MX and serial-operations source and raw-audit dependencies; those legacy CLI modes are not supported by this minimal package. Use the wrapper API only.

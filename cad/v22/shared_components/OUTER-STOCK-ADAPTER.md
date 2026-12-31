# Source-native outer-stock adapter (private)
Additive adapter for joined_common.case_outer, source Git blob
8a7497916971fbcae16a5a0d852fef599fadf363. Both original joined and compact
source paths stay unchanged. Exact source uses CadQuery and stdlib only, no
bare project sibling dependency. The adapter checks the full lock and rehashes
the canonical source before executing it under a qualified path/content module
identity. It never changes sys.path or the legacy case_outer binding. Source
is executed without loading/writing bytecode. Source module may be cached,
but never bypasses the lock on a later call.

    from shared_components.outer_stock_adapter import outer_module
    stock = outer_module(repository_root)
    outline = stock.outline(stock.Outer())

The independent local witness is run in a clean process:
    python -I -B cad/v22/shared_components/compare_outer_stock.py --root .

It uses the actual unchanged native wrist_tool(Outer()) primitive from
canonical joined source and exact compact alias; compares source parameter
defaults, original outline, valid one-solid native BREP, boundary and volume,
and exact serialized native BREP bytes in memory. No stock builds or case
cuts, no source geometry change, no signed Boolean comparator, no assembly
or manufacturing promotion. The frozen receipt records native BREP hash,
not a printable mesh or downloadable native shape. The source-level adapter
is usable by future consumers only after separate review and explicit proof;
existing production paths stay intact.

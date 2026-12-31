# Read-only marker A/B

Separate bounded diagnostic of a required-positive own marker on already generated joined-side pre-rim checkpoints. Never builds a case, cuts a body, exports geometry or claims global qualification. Prior final exchange HOLD is preserved.

Run only after a generating job has frozen its checkpoint/proof. The pin JSON must come from a trusted same-run producer/receipt (not merely be computed from arbitrary files). Its exact fields are:

    {"source_commit":"<full git revision>","source_digest":"<prepared digest>","variant":"extended54","side":"right","count":3,"files":{"prepare/manifest.json":"<sha256>","right/proof.json":"<sha256>","right/checkpoint-03.step":"<sha256>","milestone-03.json":"<sha256 if hosted milestone available>"}}

The milestone is optional for older runs; hosted prefix producers should provide it. It must bind exact source commit/digest, variant/part/count, STEP hash, and exact prior rows. On a later frozen proof with more rows, the exact shared prefix is checked and the point-in-time proof hash is only recorded by the trusted milestone, not reconstructed. For a proof frozen exactly at the checkpoint the point-in-time proof hash must equal the current proof pin. The source lane's complete file inventory and blob hashes are also checked against the immutable Git commit; any ignored stale __pycache__, bytecode, compiled module or linked file is refused. No pin is deemed trustworthy merely because it matches supplied bytes.

One fresh bounded process per checkpoint:

    OPENBLAS_NUM_THREADS=1 timeout 120s python -I -B bench_marker.py --source /path/to/checkout --root /path/to/frozen/run --pins pins.json --out marker-receipt.json --warm-repeats 3

No -O, no overwrite. Isolated -I excludes untrusted working directory, user site and PYTHONPATH; -B prevents new bytecode while the explicit lane scan rejects stale caches. Required hosted runtime: Linux x86_64, Python 3.12 (actual patch recorded), CadQuery 2.7.0, cadquery-ocp 7.8.1.1.post1, NumPy 2.3.5, SciPy 1.17.0, VTK 9.3.1; packages loaded before trusted source path. First pair on one freshly parsed shape is separately recorded (not independently process-cold arms), warm order alternates. Separate timings: body/marker bounds, exact serial Common, original aggregate volume, additional native result validity and independently checked leaf masses. Only a genuinely empty valid root compound or unique individually valid finite-positive solids are admitted; nested empty, duplicate IsSame, mixed, or null results fail. Both arms retain the same original aggregate timing and require agreement with the independent leaf sum at 1e-7. Original 1e-7 required-positive marker gate unchanged, no fuzzy or approximation. Original Common binding lacks report warning API; no claim those warnings are checked. Native disjoint/disconnected/nonfinite controls run only on actual marker benchmark execution; separate tests cover pure admission/receipt and leaf-policy controls plus actual tiny synthetic OCP containers (no board or Boolean replay).

    python -B -m unittest -v test_bench_marker.py test_native_leaf.py

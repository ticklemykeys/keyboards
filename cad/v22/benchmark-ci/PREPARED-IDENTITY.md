# Joined prepared artifact identity / source-only trial

This has no producer, CAD import, artifact cache, native operation, release or
registry changes. Unit tests use text/byte fixtures that are not valid CAD.
The prior public shared source lock verified 21 groups / 52 paths.
This prototype uses only the actual public Joined family preparation role list.

Source reference c5290e5a1576fdb3f2200d7c6caab0de6a9b316b:
- joined_full_ci.py prepare: stock, seam partition -> three stock pieces,
  well/rim, side well stocks, full and clipped V9a (ten STEP instances).
- family_proof.py serial native OCP cut/common (no new fuzzy tolerance);
  original .05 marker and exact authored lower clip box unchanged.
- family.py preset explicit narrow36/wide36/extended54, full family_spec
  including layout, actual stock, USB/pointing intent, not hardware integration.
- requirements.txt five top-level pinned packages; this does not lock
  every resolved dependency or kernel binary. The candidate therefore also
  requires a separately measured exact resolved-distribution version inventory
  and the backend binary hash, and actual current runtime identity matching the
  original trusted recipe. Existing historical timing receipts recording only
  the top five packages cannot independently establish this stronger identity.

The trusted caller supplies:
1. Immutable expected recipe sourced independently from reviewed commit,
   complete clean source snapshot (the public joined source directory,
   including its two distinct seat_upper paths and all dependency/source
   files; no untracked files or pycache), explicit full family_spec, operation
   policy, actual measured runtime + dependency lock/binary hash, and the
   statement hardware not integrated. The expected recipe must not be parsed
   from the candidate manifest itself. The validator does not ascertain Git
   history or reconstruct original source; authoritative preparation/source
   evidence and environment attestation are prerequisites.
2. Independently pinned original completed preparation manifest SHA from the
   existing exact artifact creation receipt. The original JSON must be
   status prepared, source-only, correct source/variant/family_spec, all four
   native stage validity flags and .05 marker, ten correct generated inputs.
3. Separate immutable staged artifact directory containing precisely the ten
   named STEP files. The original prepare directory includes metadata and
   may contain other files; stage exact bytes into a clean directory only in
   a future review. Nothing is copied or written by this validator.

Candidate recipe key and artifact-set key are canonical JSON SHA256; every
artifact's role/kind/path/hashes/bytes are compared against the independently
pinned original receipt, not merely candidate self-assertions. All source
and artifact exact membership/hashes are checked, with symlink/nonregular,
duplicate paths, untracked drift, missing/extra artifacts, source/variant/
hardware/tolerance/runtime mismatch, and HOLD/partial rejection. The source
digest implements original sorted source .py hashing on top of the stricter
complete sealed source membership. Coordinates use mm, no mixed role/mesh.

Successful IDENTITY_ONLY_PASS establishes identity only within the trusted
snapshot boundary; not native/STEP/material/physical/release/production
qualification or permission to bypass the existing run. Do not consume a
HOLD or partial prepared artifact. Runtime inventory is supplied independently,
not trusted if self-reported by a candidate. No authenticity claim under
concurrent hostile directory mutation or privileged attacker; use sealed,
owner-controlled immutable staging before a real integration review. Compact
route/hardware, Mac/Split, final exchange/mesh and variant-mounted hardware
are out of scope and must not silently inherit this identity contract.

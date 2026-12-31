# Advisory V9a leaf identity prototype

**No cache admission, no actual material comparison, no native substitution,
no PR or release authority.** This command checks source and artifact byte
identity only. It cannot create a trusted producer, reuse native files in the
current preview, prove a STEP is valid, or qualify a release. No artifact bytes
are copied/imported/exported.

## Scope and reviewed closure

Exact independent reference `33750eab8f9f8cc8c12551d653d302fc6343481c`.
The `lower-full` leaf is the fixed, original
`lower_v9/assemble_negative_v9.py <output>` standalone source command,
with its nine reviewed authored Python files, explicit .05 mm marker, native
serial Boolean defaults and dependency lock. The local module closure is
fixed; source bytes and membership are independently rederived from the
pinned Git commit, not from a candidate receipt. Current tracked files,
working bytes, Git index identities, scope paths and reference are checked.
Unknown, added, removed, renamed, untracked or modified relevant dependencies
require a fresh independent review. Arbitrary edited Python is not claimed
hermetic.

The full leaf is independent of stock, layout, well and rim **for that fixed
standalone command only**. A different preview driver invoking other code,
parameters or environment is not this leaf. The `lower-clip` leaf uses the
current joined native recipe, where `family_proof` imports `family`. Its
conservative reviewed closure therefore includes the entire joined native
source directory and dependency lock (24 files). It binds the exact *validated*
full leaf's context key, independent completed receipt SHA256, role, artifact
SHA256 and byte length, plus fixed native clip box and origin. The clip leaf
cannot yet survive unrelated native source edits. A proof of its narrower
native producer is a separate exercise.

Other stock/layout/well/rim and assembled outputs cannot inherit these
identities. Importing a prepared STEP instead of producing a fresh native tool
may change downstream behavior; it is not silently done here.

## Inspect through the preview CLI

In a reviewed candidate checkout that contains the exact reference Git
commit (fetch it first if necessary):

    python -I -B cad/v22/benchmark-ci/dev_preview.py leaf-inspect \
      --repo "$PWD" --leaf lower-full
    python -I -B cad/v22/benchmark-ci/dev_preview.py leaf-inspect \
      --repo "$PWD" --leaf lower-clip

Only `SOURCE_CLOSURE_ONLY` results are possible with no independent runtime
record. That is intentional, not a cache hit. A HOLD returns nonzero; the
existing preview invocation and production geometry are unchanged.

The next tier takes an already independently pinned actual runtime JSON
(`--runtime PATH --runtime-sha256 HEX`) and its independently inventoried
environment manifest bytes (`--environment-manifest PATH`, matched against
`environment_manifest_sha256` in that runtime record). Match actual current
Python version/executable digest, platform and machine, exact locked CAD
package versions, full resolved distribution inventory, installed OCCT Python
native binary SHA256 and explicit single-thread environment. Runtime
environment inventory itself is an external trust prerequisite: observed
package versions and one binary hash do not attest all wheel/system-library
bytes or Python startup/import effects. The prototype never invents a trusted
environment manifest. No runtime/producer pin is learned from a candidate.

With an independently pinned runtime record (this example is a template,
not something the prototype can currently produce):

    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
    python -I -B cad/v22/benchmark-ci/dev_preview.py leaf-inspect \
      --repo "$PWD" --leaf lower-full \
      --runtime /trusted/runtime.json --runtime-sha256 "$TRUSTED_RUNTIME_SHA" \
      --environment-manifest /trusted/environment-manifest.json

This emits `ADVISORY_LEAF_KEY_ONLY` derived from the reviewed current leaf
scope and runtime, not from the candidate. Producer commit is provenance,
not the leaf key. A commit touching only unrelated tracked content can keep
the same key. No native command is executed.

To inspect an independently trusted completed *leaf producer* receipt, add
`--receipt PATH --receipt-sha256 HEX --artifact-root DIR`. The three paths for
the full dependency (`--full-receipt`, `--full-receipt-sha256`,
`--full-artifact-root`) are mandatory when a clip key is requested.

The exact `tmk.cad.leaf-advisory-receipt.v1` schema has fields
`schema`, `status`, `producer_revision`, `context`, `leaf_key`,
`artifact`, `checks`. The artifact is one canonical native-STEP role
from the existing preparation identity policy; no alternate name/path,
mixed representation or extra file is admitted. The completed expected
producer assertions are explicit (source generated, native export completed,
valid single native solid). **Those assertions remain the responsibility of
the independently trusted producer; this byte checker does not verify them
as geometry.** A legacy preparation manifest, partial/held receipt, or a
caller-produced self-hash cannot manufacture trust.

Receipts/source/artifacts are bounded (8,000,000 bytes per input), regular,
no-follow and hashed using a stable descriptor. Receipt JSON rejects
duplicates and nonfinite values; exact role, count, path, byte size and hash
must match. Artifact root must contain only that declared STEP. Runtime and
tolerance changes, different full dependency, altered bytes and coordinated
untrusted receipt rekeying invalidate inspection. Future consumers must
rehash at use from a sealed artifact snapshot.

The prototype deliberately has **no producer or preview cache consumer**.
An independent isolated producer, complete environment provenance and actual
native A/B comparison are required before any reuse experiment. Original
prepare and component calls remain the authority; even a successful
`ADVISORY_LEAF_IDENTITY_ONLY` yields false for both cache admission and
release authorization.

Run pure synthetic byte/Git adversarial fixtures:

    python -B -m unittest discover -s cad/v22/benchmark-ci -p 'test_leaf_identity.py'

No synthetic fixture is a valid native model.

# Provenance / reproduction pack (media 第12弾, 2026-12-24)

Synthetic pack, `scripts/provenance_pack.py pack.csv`
(key,value rows; artifact file beside the csv):

```
artifact clip_v8 grade=REPRODUCIBLE_CANDIDATE claim=reproducible pack_fp=8bee36a983b42c1d
verdict: PASS grade=REPRODUCIBLE_CANDIDATE fail=0 pending=0 review=0   (exit 0)
```

That pack pinned everything: artifact sha256 verified against the
file, plan fingerprint, full prompt text, hashed reference pack,
pinned local model version, seed + explicit settings (no auto),
tool version, parent id + edit list, AI label, approval pass.

Other cases run the same day:

- Hosted model, `model.version=latest`, claim still `reproducible`
  -> FAIL OVERCLAIM + REVIEW unpinned, exit 1. The seed maps to
  different weights after the provider rolls the model forward;
  "same prompt + seed" is not a reproduction promise.
- Same pack with `claim.level=documented` -> PASS grade=DOCUMENTED
  with a NOTE about the unpinned version, exit 0. A complete pack
  at documented grade is a pass: the archived file + hash is the
  truth, the recipe is supporting documentation.
- Artifact bytes changed after packing -> FAIL sha256 MISMATCH,
  exit 1. Re-earn the verdicts; never edit the hash to match.
- Approval/disclosure missing and prompt recorded as hash only ->
  PENDING x3 + REVIEW (hash proves which prompt, cannot re-run
  it), exit 1.
- Seed unavailable with a stated reason, hosted, claim documented
  -> PASS grade=DOCUMENTED with NOTE, exit 0. Seed missing with
  no reason is REVIEW instead.
- Duplicate key -> input error, exit 2 (not last-one-wins).

Plan-time rows to write before generating: which grade will be
claimed (reproducible only if the model is pinned/local and the
seed is exposed), and where the pack will live beside the artifact.
After: one pack per delivered artifact, hash verified at delivery.

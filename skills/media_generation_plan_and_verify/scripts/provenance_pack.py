#!/usr/bin/env python3
"""Close a delivered artifact's provenance / reproduction pack.

Usage: provenance_pack.py pack.csv [--base-dir DIR]

CSV columns: key,value   (one row per fact; duplicate keys are an
input error, not last-one-wins)

Required keys:
  artifact.id, artifact.path, artifact.sha256
  plan.fingerprint            (from plan_version_diff, or plan id)
  prompt.text                 (full text; prompt.sha256 alone only
                               proves identity, it cannot re-run)
  references.pack_sha256      (hash of the ordered reference pack,
                               reference_pack_acceptance) or
  references.declared=none
  model.name, model.version, model.hosting=local|hosted
  settings.seed               or settings.seed_unavailable=<reason>
  settings.summary            (size/aspect, sampler, steps, guidance;
                               explicit values, no "auto")
  tool.name, tool.version     (generator / editor / renderer)
  lineage.parent_id           (previous artifact id, or none)
  lineage.edits               (post steps in order, or none)
  disclosure.ai_label         (e.g. caption required wording)
  approval.by, approval.verdict=pass
  claim.level=reproducible|documented

Grades: a complete pack is DOCUMENTED (the archived file + hash is
the truth, the recipe is supporting documentation). It may claim
REPRODUCIBLE only when the model version is pinned (not
latest/main/auto), hosting is local, prompt text and hashed
references are present, a seed is recorded, and no setting is
"auto"/"default". A seed alone never reproduces: model weights,
scheduler, library versions and hardware are part of the function,
and hosted models roll forward under the same name. Claiming
reproducible without those conditions is FAIL (overclaim), not a
wording issue. Artifact hash mismatch / missing file is FAIL.
Missing approval/disclosure is PENDING. Unpinned version, hash-only
prompt, unhashed references, seed unavailable, edits without tool
version: REVIEW (documented at best).
Exit 0 clean pack, 1 fail/pending/review, 2 input error.
"""
import argparse, csv, hashlib, os, re, sys

UNPINNED = {"", "latest", "main", "auto", "current", "default", "unknown"}
HEX64 = re.compile(r"^[0-9a-fA-F]{64}$")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--base-dir", default=None,
                    help="resolve artifact.path against this dir "
                         "(default: the csv file's directory)")
    a = ap.parse_args()
    with open(a.csv, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    pack = {}
    for r in rows:
        k = (r.get("key") or "").strip()
        v = (r.get("value") or "").strip()
        if not k:
            continue
        if k in pack:
            print(f"input error: duplicate key {k}"); return 2
        pack[k] = v
    if not pack:
        print("input error: empty pack"); return 2

    fails, reviews, pendings, notes = [], [], [], []
    claim_early = pack.get('claim.level','').lower()
    def need(key, bucket, msg):
        if not pack.get(key):
            bucket.append(msg)
            return False
        return True

    # Artifact identity: the file itself is the portable truth.
    need("artifact.id", fails, "artifact.id missing")
    need("artifact.sha256", fails, "artifact.sha256 missing: "
         "nothing binds this pack to exact bytes")
    if pack.get("artifact.sha256") and not HEX64.match(pack["artifact.sha256"]):
        fails.append("artifact.sha256 is not a sha256 hex digest")
    if pack.get("artifact.path"):
        base = a.base_dir or os.path.dirname(os.path.abspath(a.csv))
        path = pack["artifact.path"]
        full = path if os.path.isabs(path) else os.path.join(base, path)
        if not os.path.isfile(full):
            fails.append(f"artifact.path not found: {path} "
                         "(pack describes a file that is not delivered)")
        elif pack.get("artifact.sha256") and HEX64.match(pack["artifact.sha256"]):
            h = hashlib.sha256()
            with open(full, "rb") as fh:
                for chunk in iter(lambda: fh.read(1 << 20), b""):
                    h.update(chunk)
            if h.hexdigest().lower() != pack["artifact.sha256"].lower():
                fails.append("artifact.sha256 MISMATCH: file changed "
                             "after the pack was written; re-earn "
                             "verdicts, do not edit the hash to match")
    else:
        pendings.append("artifact.path missing: hash cannot be verified")

    need("plan.fingerprint", reviews,
         "plan.fingerprint missing: which plan version earned the "
         "verdicts is unanswerable after the fact")

    # Prompt: text re-runs, hash only identifies.
    if not pack.get("prompt.text"):
        if pack.get("prompt.sha256"):
            reviews.append("prompt recorded as hash only: proves which "
                           "prompt, cannot re-run it")
        else:
            fails.append("prompt.text missing")

    # References: hashed pack, or an explicit none.
    if pack.get("references.declared", "").lower() == "none":
        pass
    elif pack.get("references.pack_sha256"):
        if not HEX64.match(pack["references.pack_sha256"]):
            reviews.append("references.pack_sha256 is not a sha256 digest")
    elif pack.get("references.list"):
        reviews.append("references listed by name without pack hash: "
                       "same filename, different bytes, later")
    else:
        fails.append("references undeclared: pack_sha256 or "
                     "references.declared=none required")

    # Model / settings / seed: the reproducibility function.
    need("model.name", fails, "model.name missing")
    version = pack.get("model.version", "")
    pinned = version.lower() not in UNPINNED
    if not pinned:
        msg = (f"model.version unpinned ({version or 'empty'}): "
               "hosted names roll forward; seed maps to "
               "different weights later")
        (notes if claim_early == "documented" else reviews).append(msg)
    hosting = pack.get("model.hosting", "").lower()
    if hosting not in ("local", "hosted"):
        reviews.append("model.hosting missing (local|hosted): "
                       "reproducibility grade cannot be judged")
    seed = pack.get("settings.seed", "")
    if not seed:
        if pack.get("settings.seed_unavailable"):
            msg = ("seed unavailable ("
                   + pack["settings.seed_unavailable"]
                   + "): documented grade at best")
            (notes if claim_early == "documented" else reviews).append(msg)
        else:
            reviews.append("settings.seed missing with no "
                           "seed_unavailable reason")
    summary = pack.get("settings.summary", "")
    if not summary:
        reviews.append("settings.summary missing (size, sampler, "
                       "steps, guidance): seed without settings "
                       "reproduces nothing")
    auto_settings = [w for w in re.split(r"[;,\s]+", summary.lower())
                     if w in ("auto", "default")]
    if auto_settings:
        reviews.append("settings contain auto/default: the value that "
                       "ran is not the value recorded")

    need("tool.name", reviews, "tool.name missing")
    edits = pack.get("lineage.edits", "")
    if not edits:
        reviews.append("lineage.edits missing (list post steps, or none)")
    elif edits.lower() != "none" and not pack.get("tool.version"):
        reviews.append("edits recorded but tool.version missing: "
                       "the edit step cannot be re-run or audited")
    elif not pack.get("tool.version"):
        reviews.append("tool.version missing")

    parent = pack.get("lineage.parent_id", "")
    if not parent:
        reviews.append("lineage.parent_id missing (previous artifact "
                       "id, or none): version chain breaks here")
    elif parent == pack.get("artifact.id"):
        fails.append("lineage.parent_id is the artifact itself")

    need("disclosure.ai_label", pendings,
         "disclosure.ai_label missing (required wording / AI label)")
    need("approval.by", pendings, "approval.by missing")
    verdict = pack.get("approval.verdict", "").lower()
    if not verdict:
        pendings.append("approval.verdict missing")
    elif verdict != "pass":
        reviews.append(f"approval.verdict={verdict}: pack ships an "
                       "artifact that did not pass acceptance")

    reproducible = bool(pinned and hosting == "local"
                        and pack.get("prompt.text")
                        and (pack.get("references.pack_sha256")
                             or pack.get("references.declared", "").lower() == "none")
                        and seed and summary and not auto_settings
                        and pack.get("tool.version"))
    grade = "REPRODUCIBLE_CANDIDATE" if reproducible else "DOCUMENTED"
    claim = pack.get("claim.level", "").lower()
    if claim not in ("reproducible", "documented"):
        reviews.append("claim.level missing (reproducible|documented): "
                       "state the grade instead of implying it")
    elif claim == "reproducible" and not reproducible:
        fails.append("OVERCLAIM: claim.level=reproducible but pack is "
                     "DOCUMENTED grade (unpinned/hosted model, missing "
                     "seed/prompt/refs, or auto settings); archive "
                     "the file as truth and downgrade the claim")

    fingerprint = hashlib.sha256("\n".join(
        f"{k}={pack[k]}" for k in sorted(pack)).encode()).hexdigest()[:16]
    print(f"artifact {pack.get('artifact.id', '?')} "
          f"grade={grade} claim={claim or '?'} pack_fp={fingerprint}")
    for label, items in (("FAIL", fails), ("PENDING", pendings),
                         ("REVIEW", reviews), ("NOTE", notes)):
        for msg in items:
            print(f"{label}: {msg}")
    if fails:
        verdict_out = "FAIL"
    elif pendings:
        verdict_out = "PENDING"
    elif reviews:
        verdict_out = "REVIEW"
    else:
        verdict_out = "PASS"
    print(f"verdict: {verdict_out} grade={grade} "
          f"fail={len(fails)} pending={len(pendings)} review={len(reviews)}")
    return 0 if verdict_out == "PASS" else 1

if __name__ == "__main__":
    sys.exit(main())

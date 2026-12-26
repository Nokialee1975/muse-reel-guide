#!/usr/bin/env python3
"""Proper-noun spelling-variant ledger acceptance (transcribe 第21弾).

One entity, one canonical spelling, every observed variant accounted
for -- and, just as important, near-names that are NOT the same entity
kept apart. Distinct from 第5弾 allowlist_score.py (same-sound spelling
tolerance when scoring against a script), 第11弾 correction_ledger.py
(promoting repeated corrections), and 第7弾 normalize_score.py
(format-only normalization): this closes identity -- which spellings
may be folded into which canonical form, on what evidence, and which
must stay distinct.

A false merge (two people/brands folded into one) is costlier and
harder to undo than a false split (one entity left in two spellings),
so similarity or frequency alone never justifies a merge: the most
frequent ASR spelling of a rare name is often the wrong one, and
edit-distance neighbours (Elisa/Elias) are frequently both real names.
Canonical spelling comes from what the person/brand uses (official /
self / script), not from memory or majority vote. Replacements are
whole-token and scoped; a short or common-word variant replaced
globally will corrupt unrelated text.

Input entities.csv columns:
  entity_id,canonical,kind,reading,source,source_type,do_not_change,
  distinct_from,checked
  kind: person|brand|product|place|work|coined|acronym|other
  source_type: official|self|script|reference|memory|guess
  checked: ok|ng| (human confirmed canonical + identity)
Input variants.csv columns:
  id,entity_id,variant,relation,evidence,occurrences,applied,
  replace_scope,word_boundary,expanded_first,period,note
  relation: asr_error|spelling_variant|abbreviation|former_name|
            alias|distinct_entity|common_word
  evidence: authoritative|context|ear|similarity_only|frequency|none
  replace_scope: global|this_job|manual
Usage:
  name_variant_ledger.py entities.csv variants.csv
      [--transcript FILE] [--no-proper-nouns]
Exit 0 = all PASS/NOTE, 1 = any FAIL/REVIEW/PENDING, 2 = input error.
REVIEW closes only with checked=ok on the entity; checked never
closes FAIL or a missing declaration (PENDING).
"""
import argparse, csv, re, sys, unicodedata
from collections import Counter, defaultdict

STRONG_SOURCE = {"official", "self", "script"}
WEAK_SOURCE = {"memory", "guess"}
MERGE_REL = {"asr_error", "spelling_variant", "abbreviation",
             "former_name", "alias"}
KEEP_REL = {"distinct_entity", "common_word"}

def norm(s):
    s = unicodedata.normalize("NFKC", s or "").lower()
    # katakana -> hiragana so ノキア/のきあ collide as one reading
    s = "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in s)
    return re.sub(r"[\s\-・_.,'’/()（）「」]", "", s)

def read_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entities"); ap.add_argument("variants")
    ap.add_argument("--transcript", default="")
    ap.add_argument("--no-proper-nouns", action="store_true",
                    help="declare the job contains no proper nouns")
    a = ap.parse_args()
    try:
        ents, vars_ = read_csv(a.entities), read_csv(a.variants)
        transcript = open(a.transcript, encoding="utf-8").read() if a.transcript else None
    except OSError as e:
        print(f"error: {e}"); return 2
    eids = [(r.get("entity_id") or "").strip() for r in ents]
    vids = [(r.get("id") or "").strip() for r in vars_]
    if len(eids) != len(set(eids)) or "" in eids:
        print("error: duplicate or empty entity_id"); return 2
    if len(vids) != len(set(vids)) or "" in vids:
        print("error: duplicate or empty variant id"); return 2
    if not ents and not vars_:
        if a.no_proper_nouns:
            print("NOTE no proper nouns (declared)"); return 0
        print("PENDING empty ledger: absence of names is a claim; "
              "declare --no-proper-nouns if the job has none"); return 1

    ent = {r["entity_id"].strip(): r for r in ents}
    canon_norm = {}
    for eid, r in ent.items():
        c = (r.get("canonical") or "").strip()
        if c: canon_norm.setdefault(norm(c), []).append(eid)
    variant_owner = defaultdict(list)
    for r in vars_:
        variant_owner[norm(r.get("variant"))].append(
            ((r.get("entity_id") or "").strip(), (r.get("id") or "").strip()))

    counts = Counter(); results = []
    def emit(label, fail, review, pending, note, checked_ok=False):
        if fail: v = "FAIL"
        elif pending: v = "PENDING"
        elif review and not checked_ok: v = "REVIEW"
        elif review: v = "PASS"; note = note + [f"review closed by checked=ok: {m}" for m in review]
        else: v = "PASS" if not note or fail else "NOTE"
        if v == "PASS" and not (fail or review or pending) and note and label.startswith("variant"):
            pass  # keep PASS; notes are explanatory
        counts[v] += 1
        msgs = fail + pending + (review if v == "REVIEW" else []) + note
        results.append(f"{v} {label}" + (": " + "; ".join(msgs) if msgs else ""))

    # ---- entities ----
    for eid, r in ent.items():
        g = lambda k: (r.get(k) or "").strip()
        gl = lambda k: g(k).lower()
        fail, review, pending, note = [], [], [], []
        canon, kind, st = g("canonical"), gl("kind"), gl("source_type")
        if not canon:
            fail.append("no canonical spelling: variants have nothing to fold into")
        if not kind:
            pending.append("kind undeclared (person/brand/coined/...): "
                           "identity rules differ by kind")
        if not g("source") or not st:
            pending.append("canonical source undeclared: spelling must come from "
                           "what the person/brand uses, not memory")
        elif st in WEAK_SOURCE:
            review.append(f"source_type={st}: confirm against official/self/script "
                          "spelling before folding variants into it")
        elif st not in STRONG_SOURCE | {"reference"}:
            review.append(f"unknown source_type {st!r}")
        if kind in ("person", "coined") and not g("reading"):
            review.append("no reading recorded: same-kanji/different-reading and "
                          "same-reading/different-kanji names cannot be told apart")
        if gl("do_not_change") in ("yes", "true") and st not in STRONG_SOURCE:
            review.append("do_not_change without a strong source: exactness is "
                          "claimed but not anchored")
        others = [e for e in canon_norm.get(norm(canon), []) if e != eid]
        if others and not g("distinct_from"):
            review.append(f"canonical collides with {others} (homonym?): declare "
                          "distinct_from with the disambiguating context, or merge")
        if gl("checked") == "ng":
            fail.append("checked ng: human says canonical/identity is wrong")
        emit(f"entity {eid} {canon}", fail, review, pending, note,
             checked_ok=gl("checked") == "ok")

    # ---- variants ----
    for r in vars_:
        g = lambda k: (r.get(k) or "").strip()
        gl = lambda k: g(k).lower()
        vid, eid, var = g("id"), g("entity_id"), g("variant")
        rel, ev = gl("relation"), gl("evidence")
        applied = gl("applied") in ("yes", "true")
        fail, review, pending, note = [], [], [], []
        if eid not in ent:
            fail.append(f"entity_id {eid!r} not in entities.csv (dangling variant)")
            emit(f"variant {vid} {var}", fail, review, pending, note); continue
        er = ent[eid]; canon = (er.get("canonical") or "").strip()
        checked_ok = (er.get("checked") or "").strip().lower() == "ok"
        if not var:
            fail.append("empty variant")
        if rel not in MERGE_REL | KEEP_REL:
            pending.append(f"relation {rel or '(empty)'} undeclared: merge or "
                           "keep-distinct must be decided, not implied")
        if rel in MERGE_REL:
            if ev in ("", "none"):
                pending.append("merge with no evidence recorded")
            elif ev == "similarity_only":
                review.append("merged on spelling similarity alone: near-names are "
                              "often both real (false merge); need context/ear/"
                              "authoritative evidence")
            elif ev == "frequency":
                review.append("merged on frequency alone: the commonest ASR "
                              "spelling of a rare name is often the wrong one")
            if not applied:
                try: occ = int(g("occurrences") or 0)
                except ValueError: occ = 0
                if occ > 0:
                    review.append(f"variant occurs {occ}x but not folded: transcript "
                                  "still carries two spellings of one entity")
                else:
                    note.append("registered, not yet observed/applied")
            kana = lambda x: "".join(chr(ord(c)-0x60) if "ァ" <= c <= "ヶ" else c for c in x)
            if var != canon and (var.casefold() == canon.casefold()
                                 or kana(var) == kana(canon)):
                review.append("differs from canonical only in case/kana: declare "
                              "the exact form (do_not_change?) instead of "
                              "silently normalising")
        if rel in KEEP_REL:
            if applied:
                fail.append(f"{rel} folded into {canon}: distinct entity/common "
                            "word must stay distinct (false merge)")
            else:
                note.append(f"kept distinct from {canon} (registered so it is "
                            "not merged later by similarity)")
        # collision with another entity's canonical / variant
        for other in canon_norm.get(norm(var), []):
            if other != eid and rel in MERGE_REL:
                fail.append(f"variant is the canonical spelling of {other}: "
                            "folding it here steals that entity's mentions")
        owners = {e for e, _ in variant_owner[norm(var)]}
        if len(owners) > 1 and rel in MERGE_REL:
            fail.append(f"same variant claimed by entities {sorted(owners)}: "
                        "ambiguous mentions cannot fold both ways; split by context")
        if applied and rel in MERGE_REL:
            scope, wb = gl("replace_scope"), gl("word_boundary")
            if scope == "global" and (len(norm(var)) <= 2 or rel == "common_word"):
                fail.append("global replace of a short/common variant: will corrupt "
                            "unrelated words; scope to this job / manual")
            elif scope == "global":
                review.append("global replace: safe only with whole-token matching "
                              "and a variant that cannot be another word")
            if wb in ("no", "false"):
                review.append("replace without word boundaries: partial-word "
                              "matches create new errors")
            elif not wb:
                pending.append("word_boundary undeclared for an applied replace")
            if not scope:
                pending.append("replace_scope undeclared for an applied replace")
        if rel == "abbreviation" and applied and gl("expanded_first") not in ("yes", "true"):
            review.append("abbreviation folded without a recorded first expansion: "
                          "readers meet the short form before knowing what it is")
        if rel == "former_name" and not g("period"):
            review.append("former name without a period: folding it into the "
                          "current name rewrites history in dated material")
        if transcript is not None and var:
            scrubbed = transcript
            for c in sorted({(x.get("canonical") or "").strip() for x in ent.values()},
                            key=len, reverse=True):
                if c: scrubbed = scrubbed.replace(c, "")
            n = scrubbed.count(var)
            if applied and rel in MERGE_REL and n:
                fail.append(f"variant still in transcript {n}x after applied=yes: "
                            "the fold did not land (or new mentions arrived)")
            elif not applied and rel in MERGE_REL and n:
                review.append(f"variant in transcript {n}x, not folded")
            elif rel in KEEP_REL and n and not applied:
                note.append(f"distinct form present {n}x, correctly left alone")
        emit(f"variant {vid} {var} -> {canon}", fail, review, pending, note,
             checked_ok=checked_ok)

    for line in results: print(line)
    print("summary: " + " ".join(f"{k}={counts[k]}" for k in
          ("PASS", "NOTE", "REVIEW", "PENDING", "FAIL") if counts[k]))
    return 1 if counts["FAIL"] or counts["REVIEW"] or counts["PENDING"] else 0

if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Two-layer transcript check: verbatim master vs readable edited layer.

The verbatim layer is the record; the edited (clean-verbatim / edited)
layer is derived from it and must never replace it. Editing may remove
fillers, repetitions and abandoned false starts and may add punctuation,
but it must not change what was claimed. This script closes the derived
layer against the master by diff:

- FAIL: digit sequences change (multiset), a --watch term (proper noun /
  coined word) changes count, an edited layer is claimed as a quotation,
  eye=ng.
- REVIEW: negation markers change count (a dropped "ない / not" flips
  the claim; a dropped false start can do this legitimately, so a human
  must confirm which), certainty hedges disappear (たぶん / くらい /
  maybe / about ... — hesitation removed reads as confidence added),
  question marks disappear, content is inserted that is not in the
  master, or more than --max-delete-ratio of the master was deleted
  (that is a summary wearing a transcript's clothes).
- PENDING: style undeclared, or REVIEW items exist and no eye check
  (--eye ok) has closed them. An unchecked edit layer is not proof.

Numbers written as kanji/kana words are NOT compared here (第7弾
normalisation owns format); declare digit form in both layers or check
those by eye. Negation/hedge lists are screens, not parsers: Japanese
"ない" inside other words and English double negatives will flag, and
that is the point — flagged means a human looks, not that it is wrong.
"""
import argparse, difflib, re, sys
from collections import Counter

FILLERS = ["えーと", "えっと", "あのー", "あの", "そのー", "まあ", "なんか",
           "um", "uh", "er", "you know", "i mean"]
NEGATIONS = ["なかった", "ありません", "ません", "ない", "なかったです",
             "not", "never", "no ", "n't", "cannot", "can't"]
HEDGES = ["たぶん", "かもしれない", "かも", "くらい", "ぐらい", "ほど",
          "約", "おそらく", "maybe", "probably", "about", "around",
          "i think", "sort of", "kind of"]
PUNCT = set("。、,.!?！？「」『』（）()…・:：;；-—~〜 \t\r\n　")

def norm_digits(text):
    t = text.translate(str.maketrans("０１２３４５６７８９，．", "0123456789,."))
    return Counter(re.findall(r"\d+(?:\.\d+)?", t.replace(",", "")))

def count_terms(text, terms):
    low = text.lower()
    return {t: low.count(t.lower()) for t in terms}

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("verbatim")
    ap.add_argument("edited")
    ap.add_argument("--style", choices=["clean", "edited"], default=None,
                    help="declared edit style; undeclared is PENDING")
    ap.add_argument("--claim", choices=["transcript", "quote", "summary"],
                    default="transcript")
    ap.add_argument("--watch", action="append", default=[],
                    help="proper noun / coined word whose count must not change (repeatable)")
    ap.add_argument("--eye", choices=["ok", "ng"], default=None)
    ap.add_argument("--max-delete-ratio", type=float, default=0.30)
    a = ap.parse_args()
    try:
        verb = open(a.verbatim, encoding="utf-8").read()
        edit = open(a.edited, encoding="utf-8").read()
    except OSError as e:
        print(f"error: {e}", file=sys.stderr); return 2
    if not verb.strip() or not edit.strip():
        print("error: empty layer", file=sys.stderr); return 2

    fails, reviews, pendings, notes = [], [], [], []

    if a.style is None:
        pendings.append("style undeclared: declare clean vs edited before "
                        "anyone quotes or scores this layer")
    if a.claim == "quote" and a.style == "edited":
        fails.append("edited layer claimed as quotation: edited text is a "
                     "legitimate document and an illegitimate quote")
    elif a.claim == "quote" and a.style == "clean":
        reviews.append("clean layer claimed as quotation: fillers/false "
                       "starts were removed; quote the verbatim layer or "
                       "mark the edits")

    dv, de = norm_digits(verb), norm_digits(edit)
    if dv != de:
        fails.append(f"digit sequences changed: verbatim {dict(dv)} -> "
                     f"edited {dict(de)}")
    for term in a.watch:
        cv, ce = verb.count(term), edit.count(term)
        if cv != ce:
            fails.append(f"watch term {term!r} count {cv} -> {ce}")

    nv, ne = count_terms(verb, NEGATIONS), count_terms(edit, NEGATIONS)
    tv, te = sum(nv.values()), sum(ne.values())
    if tv != te:
        reviews.append(f"negation markers {tv} -> {te} "
                       f"({ {k: (nv[k], ne[k]) for k in NEGATIONS if nv[k] != ne[k]} }): "
                       "confirm a dropped false start, not a flipped claim")
    hv, he = count_terms(verb, HEDGES), count_terms(edit, HEDGES)
    for k in HEDGES:
        if he[k] < hv[k]:
            reviews.append(f"hedge {k!r} {hv[k]} -> {he[k]}: removing "
                           "uncertainty reads as adding confidence")
    qv = verb.count("?") + verb.count("？")
    qe = edit.count("?") + edit.count("？")
    if qe < qv:
        reviews.append(f"question marks {qv} -> {qe}: a question edited "
                       "into a statement changes the speech act")

    # Diff shape: clean editing mostly deletes; inserted content is new claims.
    sm = difflib.SequenceMatcher(a=verb, b=edit, autojunk=False)
    deleted = inserted = 0
    inserted_spans = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag in ("delete", "replace"):
            deleted += i2 - i1
        if tag in ("insert", "replace"):
            span = edit[j1:j2]
            content = "".join(c for c in span if c not in PUNCT)
            inserted += len(content)
            if len(content) >= 2:
                inserted_spans.append(span.strip())
    ratio = deleted / max(len(verb), 1)
    notes.append(f"chars verbatim={len(verb)} edited={len(edit)} "
                 f"deleted={deleted} ({ratio:.0%}) inserted-content={inserted}")
    if a.claim != "summary" and ratio > a.max_delete_ratio:
        reviews.append(f"deleted {ratio:.0%} of the master "
                       f"(> {a.max_delete_ratio:.0%}): summary territory; "
                       "label it summary or restore content")
    if inserted_spans:
        reviews.append(f"inserted content not in master: {inserted_spans[:5]}"
                       " — new words are new claims unless grammar-only "
                       "and eye-confirmed")
    fv = sum(count_terms(verb, FILLERS).values())
    fe = sum(count_terms(edit, FILLERS).values())
    notes.append(f"fillers {fv} -> {fe} (removal is the point of the layer; "
                 "the master keeps them)")

    if a.eye == "ng":
        fails.append("eye=ng")
    if reviews and a.eye is None:
        pendings.append("REVIEW items unchecked: read edited against "
                        "verbatim (or listen) and pass --eye ok")
    elif reviews and a.eye == "ok":
        notes.append("REVIEW items closed by eye check")

    for label, items in (("FAIL", fails), ("REVIEW", reviews),
                         ("PENDING", pendings), ("NOTE", notes)):
        for it in items:
            print(f"{label}: {it}")
    if fails:
        verdict = "FAIL"
    elif pendings:
        verdict = "PENDING"
    elif reviews and a.eye != "ok":
        verdict = "REVIEW"
    else:
        verdict = "PASS"
    print(f"verdict: {verdict} (style={a.style} claim={a.claim} eye={a.eye})")
    return 0 if verdict == "PASS" else 1

if __name__ == "__main__":
    sys.exit(main())

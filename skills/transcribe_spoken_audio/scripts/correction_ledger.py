#!/usr/bin/env python3
"""Mine human corrections into next-run allowlist / hotwords / watch terms.

A correction is evidence about the recognizer only if a human confirmed
by ear (or against the approved script) that the audio really said the
corrected text. Not every edit is a correction: people also revise
intent, fix style, or rewrite a line they wish had been said, and
learning from those teaches the wrong vocabulary. So each ledger row
declares its kind, and only ear-confirmed corrections can be promoted.

Promotion needs repetition across distinct clips (correcting the same
word twice is the signal; one clip repeated, or one occurrence, is a
candidate to watch, not a rule). Promoted same-sound pairs become
allowlist proposals for the NEXT scoring run -- they must still be
registered before that run (第5弾), never applied retroactively to the
score that produced them. Different-sound pairs become hotwords/watch
terms only: bias the next decode and queue ears, do not forgive the
diff at scoring.

Never auto-learned, always REVIEW: the same heard form corrected to
different terms (global replacement would pick one and corrupt the
other), a short/common heard form (replacing it everywhere eats real
speech), digit-bearing corrections (amounts are entities, 第7弾), and
large rewrites (revision-shaped, not a misrecognition).

Ledger TSV, header row required:
  clip_id  heard  corrected  same_sound(yes/no/?)  ear_confirmed(yes/no)
  kind(correction/revision/unknown)  [date]
Exit 1 if any REVIEW row, 0 if clean, 2 on malformed input.
"""
import argparse
import csv
import re
import sys
from collections import defaultdict

COMMON = {"です", "ます", "した", "して", "こと", "もの", "これ", "それ",
          "あれ", "ここ", "そこ", "さん", "ちゃん", "くん", "先生",
          "今日", "明日", "昨日", "私", "僕", "あなた", "はい", "うん"}
DIGIT = re.compile(r"[0-9０-９]")


def yes(v):
    return v.strip().lower() in ("yes", "y", "true")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("ledger", help="corrections TSV (see docstring)")
    ap.add_argument("--min-clips", type=int, default=2,
                    help="distinct clips needed to promote (default 2)")
    args = ap.parse_args()
    if args.min_clips < 1:
        print("error: --min-clips must be >= 1", file=sys.stderr)
        return 2

    with open(args.ledger, encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    need = {"clip_id", "heard", "corrected", "same_sound",
            "ear_confirmed", "kind"}
    if not rows or not need <= set(rows[0]):
        print(f"error: header must contain {sorted(need)}", file=sys.stderr)
        return 2

    pairs = defaultdict(list)          # (heard, corrected) -> rows
    heard_to = defaultdict(set)        # heard -> corrected terms
    seen = set()
    dup = noop = 0
    for i, r in enumerate(rows, 2):
        key = tuple((r[k] or "").strip() for k in
                    ("clip_id", "heard", "corrected"))
        if key in seen:
            dup += 1
            continue
        seen.add(key)
        heard, corrected = key[1], key[2]
        if not heard or not corrected:
            print(f"error: line {i}: heard/corrected empty", file=sys.stderr)
            return 2
        if heard == corrected:
            noop += 1
            continue
        pairs[(heard, corrected)].append(r)
        heard_to[heard].add(corrected)

    allow, hot, watch, review = [], [], [], []
    for (heard, corrected), rs in sorted(pairs.items()):
        clips = {r["clip_id"].strip() for r in rs}
        reasons = []
        if len(heard_to[heard]) > 1:
            reasons.append("conflicting corrections "
                           f"{sorted(heard_to[heard])}: global replace "
                           "would corrupt one of them")
        if len(heard) <= 2 or heard in COMMON:
            reasons.append("short/common heard form: replacing it "
                           "everywhere eats real speech")
        if DIGIT.search(heard) or DIGIT.search(corrected):
            reasons.append("digit-bearing: amounts/dates are entities, "
                           "verify per clip, never learn as a rule")
        if max(len(heard), len(corrected)) >= 3 * min(len(heard),
                                                      len(corrected)):
            reasons.append("large rewrite: revision-shaped, not a "
                           "misrecognition")
        if any(r["kind"].strip().lower() != "correction" for r in rs):
            reasons.append("kind is revision/unknown: an edit is not "
                           "evidence the audio said this")
        if not all(yes(r["ear_confirmed"]) for r in rs):
            reasons.append("not ear/script confirmed: corrected text "
                           "is not yet gold data")
        label = f"「{heard}」->「{corrected}」 clips={len(clips)}"
        if reasons:
            review.append((label, reasons))
        elif len(clips) >= args.min_clips:
            if all(yes(r["same_sound"]) for r in rs):
                allow.append((corrected, heard, len(clips)))
            else:
                hot.append((corrected, heard, len(clips)))
        else:
            watch.append((corrected, heard, len(clips)))

    print(f"pairs={len(pairs)} allowlist={len(allow)} hotwords_only="
          f"{len(hot)} watch={len(watch)} review={len(review)} "
          f"duplicates_dropped={dup} noop_dropped={noop}")
    for label, reasons in review:
        print(f"[REVIEW] {label}: " + "; ".join(reasons))
    if allow:
        print("\n# allowlist proposals for NEXT run (register before "
              "scoring, 第5弾): term<TAB>variant<TAB>same_sound<TAB>note")
        for term, variant, n in sorted(allow, key=lambda x: x[2]):
            print(f"{term}\t{variant}\tyes\tcorrection ledger x{n} clips")
    hot_terms = [t for t, _, _ in sorted(hot + allow, key=lambda x: x[2])]
    if hot_terms:
        print("\n# hotwords/initial_prompt (most frequent last; hint, "
              "not a constraint, ~224-token slot):")
        print(", ".join(dict.fromkeys(hot_terms)))
    if watch or hot:
        terms = [t for t, _, _ in watch + hot]
        print("\n# review_queue watch terms (single occurrence or "
              "different sound: queue ears, do not forgive):")
        print(" ".join(f"--watch {t}" for t in dict.fromkeys(terms)))
    print("\nnote: proposals apply to the next transcription/scoring "
          "run only; they never re-score the clips that produced them.")
    return 1 if review else 0


if __name__ == "__main__":
    raise SystemExit(main())

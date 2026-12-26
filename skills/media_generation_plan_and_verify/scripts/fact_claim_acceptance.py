#!/usr/bin/env python3
"""Acceptance check for factual claims in a script (pre-generation).

Usage: fact_claim_acceptance.py claims.csv [--script script.txt]
       [--today YYYY-MM-DD] [--no-factual-claims]

This is the judging side of the team's fact-check rule (the procedure
itself lives in the reelkit skill): every factual claim extracted from
the script carries a source table row, and generation does not start
until each row closes. A citation existing is not a citation supporting
the sentence, so the row records both.

claims.csv columns:
  id,claim,kind,source_url,source_type,checked_date,source_date,
  support,counterexample_search,counterexample_found,volatile
  kind: fact | universal | nonexistence | superlative | opinion |
        prediction
  source_type: primary | official | secondary | tertiary | social |
               unknown
  support: supports | partial | contradicts | unchecked
        (a human read the source and compared the exact wording:
         number, unit, date, scope, exceptions)
  counterexample_search: done | none
  counterexample_found: yes | no | unknown
  volatile: yes for prices / service coverage / rankings / anything
        that changes under the same wording

Verdicts:
- FAIL: support=contradicts; a counterexample was found for a
  universal/nonexistence/superlative claim (weaken the wording or
  drop it, then re-row it -- never generate past it); a universal
  claim with neither source nor counterexample search (an unsourced
  absolute assertion); checked_date in the future; non-URL source.
- PENDING: no source yet; support unchecked (nobody read whether the
  source actually says this); no checked_date; universal-class claim
  without a recorded counterexample search, or search result unknown;
  script lines carrying universal markers / figures with no claim id
  tag (extraction completeness was never declared); zero rows without
  --no-factual-claims.
- REVIEW: weak source (tertiary/social/unknown, or source_type
  undeclared); http (not https) source; partial support (the source
  says something narrower than the script -- narrow the script);
  stale check (volatile: checked >30 days ago or source >180 days
  old; otherwise checked >365 days ago); opinion/prediction rows that
  embed a figure or year (a fact hiding inside an opinion still needs
  a row of its own); a fact row whose text carries universal markers
  but was not classed universal (reclassify so the counterexample
  rule applies).
- opinion/prediction rows with no embedded figure are NOTE: not
  checkable as fact, only who said it is. They never block, and they
  never launder an embedded fact.
- Duplicate ids are an input error (exit 2), not last-one-wins.

--script: each script line containing a universal marker
(全部/すべて/全員/唯一/必ず/絶対/一切/誰も/存在しない) or a figure
(digit + 年/%/円/人/曲/位 etc.) must carry a claim id tag like [c1]
referring to a row; untagged lines are PENDING. This is a screen for
extraction completeness, not proof: paraphrased claims with no marker
or figure still need a human extraction pass.

Exit 0 pass, 1 fail/pending/review, 2 input error.
"""
import argparse, csv, re, sys
from datetime import date

UNIVERSAL_MARKERS = ["全部", "すべて", "全て", "全員", "唯一", "必ず",
                     "絶対", "一切", "誰も", "どこにも", "存在しない",
                     "all ", "every ", "never", "always", "only one",
                     "no one"]
FIGURE_RE = re.compile(r"\d[\d,]*\.?\d*\s*(年|%|％|円|人|曲|位|倍|万|億|"
                       r"seconds?|minutes?|yen|%)")
UNIVERSAL_KINDS = {"universal", "nonexistence", "superlative"}
KINDS = UNIVERSAL_KINDS | {"fact", "opinion", "prediction"}

def parse_date(s):
    try:
        return date.fromisoformat(s.strip())
    except (ValueError, AttributeError):
        return None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("claims")
    ap.add_argument("--script")
    ap.add_argument("--today", default=date.today().isoformat())
    ap.add_argument("--no-factual-claims", action="store_true",
                    help="declare the script contains no factual claims")
    a = ap.parse_args()
    today = parse_date(a.today)
    if today is None:
        print("INPUT ERROR: --today not YYYY-MM-DD"); return 2
    try:
        with open(a.claims, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
    except OSError as e:
        print(f"INPUT ERROR: {e}"); return 2
    ids = [ (r.get("id") or "").strip() for r in rows ]
    if len(ids) != len(set(ids)) or "" in ids:
        print("INPUT ERROR: duplicate or empty claim id"); return 2

    verdicts = []  # (id, verdict, reasons)
    if not rows:
        if a.no_factual_claims:
            print("NOTE no factual claims declared; extraction pass is "
                  "the declarer's responsibility")
            print("PASS=0 NOTE=1"); return 0
        print("PENDING zero claim rows and no --no-factual-claims: "
              "extraction not declared")
        print("PENDING=1"); return 1

    for r in rows:
        cid = r["id"].strip()
        claim = (r.get("claim") or "").strip()
        kind = (r.get("kind") or "").strip().lower()
        url = (r.get("source_url") or "").strip()
        stype = (r.get("source_type") or "").strip().lower()
        support = (r.get("support") or "").strip().lower()
        ce_search = (r.get("counterexample_search") or "").strip().lower()
        ce_found = (r.get("counterexample_found") or "").strip().lower()
        volatile = (r.get("volatile") or "").strip().lower() == "yes"
        checked = parse_date(r.get("checked_date") or "")
        sourced = parse_date(r.get("source_date") or "")
        reasons, level = [], "PASS"
        def bump(lv, why):
            nonlocal level
            order = {"PASS": 0, "NOTE": 0, "REVIEW": 1,
                     "PENDING": 2, "FAIL": 3}
            if order[lv] > order[level]:
                level = lv
            reasons.append(why)

        if kind not in KINDS:
            bump("PENDING", f"kind '{kind or '(blank)'}' not declared/"
                            "recognised; classify before judging")
            kind = "fact"
        markers = [m for m in UNIVERSAL_MARKERS
                   if m in claim.lower() or m in claim]
        if kind in ("opinion", "prediction"):
            if FIGURE_RE.search(claim):
                bump("REVIEW", "opinion/prediction embeds a figure/year; "
                               "split the embedded fact into its own row")
            else:
                reasons.append("not checkable as fact; only attribution is")
                level = "NOTE"
            verdicts.append((cid, level, reasons))
            continue
        if kind == "fact" and markers:
            bump("REVIEW", f"text carries universal marker(s) {markers} "
                           "but kind=fact; reclassify so the "
                           "counterexample rule applies")
        # source presence / shape
        if not url:
            if kind in UNIVERSAL_KINDS and ce_search != "done":
                bump("FAIL", "universal-class assertion with neither "
                             "source nor counterexample search")
            else:
                bump("PENDING", "no source_url yet")
        elif not re.match(r"https?://\S+\.\S+", url):
            bump("FAIL", f"source_url is not a URL: {url!r}")
        elif url.startswith("http://"):
            bump("REVIEW", "source is http, not https")
        if url:
            if stype in ("tertiary", "social", "unknown"):
                bump("REVIEW", f"weak source_type={stype}; find the "
                               "primary/official record or corroborate")
            elif stype not in ("primary", "official", "secondary"):
                bump("REVIEW", "source_type undeclared; primary/official/"
                               "secondary must be stated")
            if support == "contradicts":
                bump("FAIL", "source contradicts the claim as worded")
            elif support == "partial":
                bump("REVIEW", "source supports something narrower than "
                               "the script; narrow the wording")
            elif support != "supports":
                bump("PENDING", "support unchecked: nobody recorded that "
                                "the source actually says this")
            if checked is None:
                bump("PENDING", "no checked_date; a source table without "
                                "a check date cannot be re-audited")
            elif checked > today:
                bump("FAIL", f"checked_date {checked} is in the future")
            else:
                age = (today - checked).days
                limit = 30 if volatile else 365
                if age > limit:
                    bump("REVIEW", f"checked {age} days ago "
                                   f"({'volatile' if volatile else 'general'}"
                                   f" limit {limit}); re-check before "
                                   "generating")
            if volatile and sourced and (today - sourced).days > 180:
                bump("REVIEW", f"volatile claim on a source dated "
                               f"{sourced}; coverage/prices move")
        # counterexample rule for universal-class claims
        if kind in UNIVERSAL_KINDS:
            if ce_found == "yes":
                bump("FAIL", "counterexample found; weaken the wording "
                             "or drop the claim, then re-row it")
            elif ce_search != "done":
                bump("PENDING", "no recorded counterexample search; "
                                "confirming examples cannot close an "
                                "all/none/only claim")
            elif ce_found != "no":
                bump("PENDING", "counterexample search recorded but its "
                                "result is unknown")
        verdicts.append((cid, level, reasons))

    if a.script:
        try:
            lines = open(a.script, encoding="utf-8").read().splitlines()
        except OSError as e:
            print(f"INPUT ERROR: {e}"); return 2
        known = set(ids)
        for n, line in enumerate(lines, 1):
            tags = re.findall(r"\[([A-Za-z0-9_-]+)\]", line)
            flagged = (any(m in line for m in UNIVERSAL_MARKERS)
                       or FIGURE_RE.search(line))
            if flagged and not (set(tags) & known):
                verdicts.append((f"script:{n}", "PENDING",
                                 [f"line carries a universal marker or "
                                  f"figure but no claim id tag: "
                                  f"{line.strip()[:60]}"]))

    counts = {}
    for cid, lv, reasons in verdicts:
        counts[lv] = counts.get(lv, 0) + 1
        print(f"{lv:7s} {cid}" + (": " + "; ".join(reasons)
                                  if reasons else ""))
    print(" ".join(f"{k}={counts[k]}" for k in
                   ("PASS", "NOTE", "REVIEW", "PENDING", "FAIL")
                   if k in counts))
    return 0 if set(counts) <= {"PASS", "NOTE"} else 1

if __name__ == "__main__":
    sys.exit(main())

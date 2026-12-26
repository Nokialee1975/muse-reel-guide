#!/usr/bin/env python3
"""Acceptance check for factual claims as actually spoken, plus the
correction ledger for claims corrected after posting.

Usage: spoken_claim_acceptance.py spoken.csv
       [--script-claims claims.csv] [--corrections corrections.csv]
       [--transcript transcript.txt] [--today YYYY-MM-DD]
       [--no-spoken-claims]

media 第18弾 closes the script's source table before generation. This
closes the other end: what the generated voice actually said. A
transcript proves wording only after someone listened (ASR invents
plausible words over music/silence), and wording being accurate does
not make the claim true -- truth was the source table's job. Here we
check that every factual claim in the delivered speech traces to a
script claim row, that delivery did not strengthen it (多くの -> 全部,
3000 -> 8000), and that no claim was added in generation. This is
distinct from 第1弾 CER (did the words match the script, character by
character) and 第15弾 edit layers (did cleanup change meaning): a
low CER can still hide one added absolute claim.

spoken.csv columns:
  id,spoken_text,timestamp_sec,script_claim_id,origin,heard
  origin: script | added | improvised | unknown
          (added/improvised = not in the approved script)
  heard: yes once a human listened at timestamp_sec and confirmed
         these exact words; anything else is unconfirmed

--script-claims: the media 第18弾 claims.csv (id,claim,kind,...).
  Without it, script_claim_id linkage cannot be checked (PENDING if
  any row names one).
--transcript: lines carrying universal markers / figures must tag a
  spoken row id like [s1]; untagged is PENDING (extraction screen,
  not proof -- paraphrased claims still need a human pass).

corrections.csv columns (post-posting correction ledger):
  id,reported_date,original_claim,correct_fact,source_url,kind,
  action,public_note,status,spoken_claim_id
  kind: correction | clarification | update
        (correction = it was wrong; clarification = it was accurate
         but ambiguous; update = new information arrived. Calling a
         correction a clarification is euphemism, not a label choice)
  action: correction_posted | caption_fixed | video_remade |
          deleted | none | pending
  public_note: yes if a dated note stating what was wrong and what
          is correct is visible where the audience saw the claim
  status: open | closed

Verdicts:
- FAIL: added/improvised factual claim (universal marker or figure)
  with no script claim row -- generation added an unsourced assertion;
  script_claim_id naming a row that does not exist; spoken figures
  that do not match the script claim's figures (number drift in
  delivery); negative timestamp; a correction closed while missing
  reported_date / original_claim / correct_fact / source_url / a real
  action / public note (premature closure); correction source that is
  not a URL; reported_date in the future.
- PENDING: heard not confirmed; origin unknown/undeclared; origin=
  script but no script_claim_id; linkage named but no
  --script-claims supplied to check it; no timestamp; untagged
  marker/figure transcript lines; zero spoken rows without
  --no-spoken-claims; a correction still open (it closes only when
  the ledger row is complete and the action landed).
- REVIEW: spoken universal markers stronger than the script claim's
  kind (wording strengthened in delivery); added/improvised claim
  with no marker/figure but no row (extraction judgment call);
  http correction source; deleted with no public note (silent
  deletion erases the trail -- the audience who saw it never learns);
  clarification whose figures differ from the original (that is a
  correction); correct_fact identical to original_claim (no-op row);
  correction naming a spoken_claim_id that does not exist.
- Duplicate ids in any file are an input error (exit 2).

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
NUMBER_RE = re.compile(r"\d[\d,]*\.?\d*")
UNIVERSAL_KINDS = {"universal", "nonexistence", "superlative"}

def parse_date(s):
    try:
        return date.fromisoformat((s or "").strip())
    except ValueError:
        return None

def numbers(text):
    return [n.replace(",", "") for n in NUMBER_RE.findall(text or "")]

def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def check_ids(rows, what):
    ids = [(r.get("id") or "").strip() for r in rows]
    if len(ids) != len(set(ids)) or "" in ids:
        print(f"INPUT ERROR: duplicate or empty id in {what}")
        return None
    return ids

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spoken")
    ap.add_argument("--script-claims")
    ap.add_argument("--corrections")
    ap.add_argument("--transcript")
    ap.add_argument("--today", default=date.today().isoformat())
    ap.add_argument("--no-spoken-claims", action="store_true",
                    help="declare the speech contains no factual claims")
    a = ap.parse_args()
    today = parse_date(a.today)
    if today is None:
        print("INPUT ERROR: --today not YYYY-MM-DD"); return 2
    try:
        rows = read_csv(a.spoken)
        script_rows = read_csv(a.script_claims) if a.script_claims else None
        corr_rows = read_csv(a.corrections) if a.corrections else []
    except OSError as e:
        print(f"INPUT ERROR: {e}"); return 2
    ids = check_ids(rows, "spoken")
    if ids is None: return 2
    script_by_id = {}
    if script_rows is not None:
        if check_ids(script_rows, "script-claims") is None: return 2
        script_by_id = {(r.get("id") or "").strip(): r
                        for r in script_rows}
    if corr_rows and check_ids(corr_rows, "corrections") is None:
        return 2

    verdicts = []
    def emit(cid, level, reasons):
        verdicts.append((cid, level, reasons))

    if not rows:
        if a.no_spoken_claims:
            emit("spoken", "NOTE",
                 ["no spoken factual claims declared; extraction pass "
                  "is the declarer's responsibility"])
        else:
            emit("spoken", "PENDING",
                 ["zero spoken rows and no --no-spoken-claims: "
                  "extraction not declared"])

    for r in rows:
        sid = r["id"].strip()
        text = (r.get("spoken_text") or "").strip()
        origin = (r.get("origin") or "").strip().lower()
        heard = (r.get("heard") or "").strip().lower()
        link = (r.get("script_claim_id") or "").strip()
        ts_raw = (r.get("timestamp_sec") or "").strip()
        reasons, level = [], "PASS"
        def bump(lv, why):
            nonlocal level
            order = {"PASS": 0, "NOTE": 0, "REVIEW": 1,
                     "PENDING": 2, "FAIL": 3}
            if order[lv] > order[level]:
                level = lv
            reasons.append(why)

        markers = [m for m in UNIVERSAL_MARKERS
                   if m in text.lower() or m in text]
        factual = bool(markers or FIGURE_RE.search(text))
        if heard != "yes":
            bump("PENDING", "heard not confirmed: a transcript is an "
                            "index, not proof of wording, until "
                            "someone listens at the timestamp")
        if not ts_raw:
            bump("PENDING", "no timestamp_sec; the claim cannot be "
                            "re-listened to or corrected in place")
        else:
            try:
                if float(ts_raw) < 0:
                    bump("FAIL", f"negative timestamp_sec {ts_raw}")
            except ValueError:
                bump("PENDING", f"timestamp_sec {ts_raw!r} not a number")
        if origin in ("added", "improvised"):
            if factual and not link:
                bump("FAIL", f"origin={origin} factual claim with no "
                             "script claim row: generation added an "
                             "unsourced assertion; source it through "
                             "the source table or cut the line")
            elif not link:
                bump("REVIEW", f"origin={origin} claim with no script "
                               "claim row; confirm it carries no fact")
        elif origin == "script":
            if not link:
                bump("PENDING", "origin=script but no script_claim_id; "
                                "traceability to the source table is "
                                "the whole point")
        else:
            bump("PENDING", f"origin '{origin or '(blank)'}' not "
                            "declared/recognised")
        if link:
            if script_rows is None:
                bump("PENDING", f"script_claim_id {link} named but no "
                                "--script-claims supplied to check it")
            elif link not in script_by_id:
                bump("FAIL", f"script_claim_id {link} not in the "
                             "script source table (dangling link)")
            else:
                srow = script_by_id[link]
                skind = (srow.get("kind") or "").strip().lower()
                if markers and skind not in UNIVERSAL_KINDS:
                    bump("REVIEW", f"spoken text carries universal "
                                   f"marker(s) {markers} but script "
                                   f"claim kind={skind or '(blank)'}; "
                                   "delivery strengthened the wording "
                                   "past what was sourced")
                snums, tnums = numbers(srow.get("claim")), numbers(text)
                if tnums and tnums != snums:
                    bump("FAIL", f"spoken figures {tnums} do not match "
                                 f"script claim figures {snums}; "
                                 "number drift in delivery is a new, "
                                 "unsourced claim")
        emit(sid, level, reasons)

    if a.transcript:
        try:
            lines = open(a.transcript, encoding="utf-8").read().splitlines()
        except OSError as e:
            print(f"INPUT ERROR: {e}"); return 2
        known = set(ids)
        for n, line in enumerate(lines, 1):
            tags = re.findall(r"\[([A-Za-z0-9_-]+)\]", line)
            flagged = (any(m in line for m in UNIVERSAL_MARKERS)
                       or FIGURE_RE.search(line))
            if flagged and not (set(tags) & known):
                emit(f"transcript:{n}", "PENDING",
                     [f"line carries a universal marker or figure but "
                      f"no spoken id tag: {line.strip()[:60]}"])

    for r in corr_rows:
        cid = "corr:" + r["id"].strip()
        reported = parse_date(r.get("reported_date"))
        original = (r.get("original_claim") or "").strip()
        correct = (r.get("correct_fact") or "").strip()
        url = (r.get("source_url") or "").strip()
        kind = (r.get("kind") or "").strip().lower()
        action = (r.get("action") or "").strip().lower()
        note = (r.get("public_note") or "").strip().lower()
        status = (r.get("status") or "").strip().lower()
        link = (r.get("spoken_claim_id") or "").strip()
        reasons, level = [], "PASS"
        def bump(lv, why):
            nonlocal level
            order = {"PASS": 0, "NOTE": 0, "REVIEW": 1,
                     "PENDING": 2, "FAIL": 3}
            if order[lv] > order[level]:
                level = lv
            reasons.append(why)

        missing = [name for name, val in
                   (("reported_date", reported), ("original_claim", original),
                    ("correct_fact", correct), ("source_url", url))
                   if not val]
        if action in ("", "none", "pending"):
            missing.append("action")
        if note != "yes":
            missing.append("public_note")
        if status == "closed" and missing:
            bump("FAIL", "closed with ledger incomplete, missing "
                         + "/".join(missing) + ": a correction closes "
                         "only when what was wrong, what is correct, "
                         "the source and the landed action are all "
                         "recorded")
        elif status != "closed":
            bump("PENDING", "correction still open"
                            + ("; missing " + "/".join(missing)
                               if missing else
                               "; ledger complete, close it or say why not"))
        if reported and reported > today:
            bump("FAIL", f"reported_date {reported} is in the future")
        if url and not re.match(r"https?://\S+\.\S+", url):
            bump("FAIL", f"source_url is not a URL: {url!r}")
        elif url.startswith("http://"):
            bump("REVIEW", "source is http, not https")
        if action == "deleted" and note != "yes":
            bump("REVIEW", "deleted with no public note: silent "
                           "deletion erases the trail for everyone "
                           "who already saw the claim")
        if kind == "clarification" and numbers(original) != numbers(correct):
            bump("REVIEW", "labelled clarification but the figures "
                           "changed; that is a correction, and the "
                           "label must say so")
        if original and original == correct:
            bump("REVIEW", "correct_fact identical to original_claim; "
                           "no-op ledger row")
        if link and link not in set(ids):
            bump("REVIEW", f"spoken_claim_id {link} not among spoken "
                           "rows (dangling link)")
        emit(cid, level, reasons)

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

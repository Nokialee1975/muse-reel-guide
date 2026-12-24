#!/usr/bin/env python3
"""Build a human-review / re-decode queue from low-confidence segments.

Input: JSON from transcribe_audio.py (or any {"segments": [...]} with
start/end/text and, where available, no_speech_prob, avg_logprob,
compression_ratio, temperature, words[{word,probability}]).

Confidence is triage, not a verdict: it is uncalibrated (0.9 does not
mean 90% correct), deletions produce no word to score, and confidently
wrong words (digits, rare names replaced by common ones, fluent
hallucinations) pass every threshold. So this queue only decides where
to listen first; an empty queue is not proof the transcript is right,
and the script says so in its summary.

Per segment:
  LISTEN  text with no_speech_prob > 0.6 (hallucination shape),
          avg_logprob < -1.0, compression_ratio > 2.4 (repetition
          loop), temperature > 0 (fallback retry was needed), any
          word probability < 0.35, or >=30% of words < 0.5.
  REVIEW  avg_logprob in [-1.0, -0.7), no_speech_prob in (0.4, 0.6],
          compression_ratio in (2.0, 2.4], any word probability
          in [0.35, 0.75), a digit-bearing word, or a --watch term
          (digits and rare names are wrong at high confidence, so
          they are queued regardless of score).
  OK      none of the above on the signals present. Missing signals
          are listed per segment; OK on partial signals is weaker.

Queued segments closer than --merge-gap (default 1.0s) merge into one
listen window padded by --pad (default 0.5s), so the reviewer hears
context instead of fragments. If queued audio exceeds 60% of the
total, spot-checking has stopped saving time: re-decode the whole
clip (bigger model / fixed settings) or listen to all of it.

Exit 1 if any LISTEN segment, else 0.
"""
import argparse
import json
import re
import sys

DIGIT = re.compile(r"[0-9０-９]")


def classify(seg, watch):
    reasons, level = [], "OK"
    text = (seg.get("text") or "").strip()
    nsp, alp = seg.get("no_speech_prob"), seg.get("avg_logprob")
    comp, temp = seg.get("compression_ratio"), seg.get("temperature")
    words = seg.get("words") or []
    probs = [w["probability"] for w in words
             if isinstance(w.get("probability"), (int, float))]

    def bump(new, why):
        nonlocal level
        if new == "LISTEN" or level == "OK":
            level = new
        reasons.append(why)

    if text and nsp is not None and nsp > 0.6:
        bump("LISTEN", f"no_speech_prob={nsp:.2f}>0.6 with text: "
                       "hallucination shape, listen / check silence")
    elif text and nsp is not None and nsp > 0.4:
        bump("REVIEW", f"no_speech_prob={nsp:.2f} in (0.4,0.6]")
    if alp is not None and alp < -1.0:
        bump("LISTEN", f"avg_logprob={alp:.2f}<-1.0: re-decode "
                       "(bigger model / hotwords) or listen")
    elif alp is not None and alp < -0.7:
        bump("REVIEW", f"avg_logprob={alp:.2f} in [-1.0,-0.7)")
    if comp is not None and comp > 2.4:
        bump("LISTEN", f"compression_ratio={comp:.2f}>2.4: repetition "
                       "loop, re-decode condition_on_previous_text=False")
    elif comp is not None and comp > 2.0:
        bump("REVIEW", f"compression_ratio={comp:.2f} in (2.0,2.4]")
    if temp is not None and temp > 0:
        bump("LISTEN", f"temperature={temp}: fallback retry was needed")
    if probs:
        low = [p for p in probs if p < 0.5]
        if min(probs) < 0.35:
            bump("LISTEN", f"min word prob={min(probs):.2f}<0.35")
        elif len(low) / len(probs) >= 0.3:
            bump("LISTEN", f"{len(low)}/{len(probs)} words prob<0.5")
        elif min(probs) < 0.75:
            bump("REVIEW", f"min word prob={min(probs):.2f} in [0.35,0.75)")
    if text and DIGIT.search(text):
        bump("REVIEW", "digit-bearing text: digits are wrong at high "
                       "confidence, verify by ear / entity check")
    for term in watch:
        if term and term in text:
            bump("REVIEW", f"watch term {term!r}: rare names get "
                           "replaced by common words at high confidence")
    missing = [k for k in ("no_speech_prob", "avg_logprob")
               if seg.get(k) is None]
    if not probs:
        missing.append("word probabilities")
    if level == "OK" and len(missing) == 3:
        level = "REVIEW"
        reasons.append("no confidence signals at all: cannot triage, "
                       "listen or re-run with signals recorded")
    return level, reasons, missing


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("json_file")
    ap.add_argument("--watch", action="append", default=[],
                    help="term to always queue (repeatable)")
    ap.add_argument("--merge-gap", type=float, default=1.0)
    ap.add_argument("--pad", type=float, default=0.5)
    a = ap.parse_args()

    with open(a.json_file, encoding="utf-8") as f:
        data = json.load(f)
    segs = data.get("segments", data if isinstance(data, list) else [])
    if not segs:
        print("no segments in input", file=sys.stderr)
        return 2

    rows = []
    for i, s in enumerate(segs):
        level, reasons, missing = classify(s, a.watch)
        rows.append({**s, "idx": i, "level": level,
                     "reasons": reasons, "missing": missing})
    counts = {k: sum(r["level"] == k for r in rows)
              for k in ("LISTEN", "REVIEW", "OK")}
    total = max(r["end"] for r in rows) - min(r["start"] for r in rows)

    queued = [r for r in rows if r["level"] != "OK"]
    windows = []
    for r in sorted(queued, key=lambda r: r["start"]):
        if windows and r["start"] - windows[-1]["end"] <= a.merge_gap:
            w = windows[-1]
            w["end"] = max(w["end"], r["end"])
            w["segs"].append(r)
            if r["level"] == "LISTEN":
                w["level"] = "LISTEN"
        else:
            windows.append({"start": r["start"], "end": r["end"],
                            "level": r["level"], "segs": [r]})
    listen_s = min(total, sum((w["end"] + a.pad) - max(0.0, w["start"] - a.pad)
                   for w in windows))
    # Priority: LISTEN windows first, then chronological.
    windows.sort(key=lambda w: (w["level"] != "LISTEN", w["start"]))

    print(f"segments={len(rows)} LISTEN={counts['LISTEN']} "
          f"REVIEW={counts['REVIEW']} OK={counts['OK']} "
          f"windows={len(windows)} listen~{listen_s:.1f}s "
          f"of {total:.1f}s ({100*listen_s/total if total else 0:.0f}%)")
    for w in windows:
        print(f"\n[{w['level']}] listen "
              f"{max(0.0, w['start']-a.pad):.2f}-{w['end']+a.pad:.2f}s")
        for r in w["segs"]:
            print(f"  #{r['idx']} {r['start']:.2f}-{r['end']:.2f} "
                  f"{r['level']}: {(r.get('text') or '').strip()!r}")
            for why in r["reasons"]:
                print(f"    - {why}")
            if r["missing"]:
                print(f"    - missing signals: {', '.join(r['missing'])}")
    if total and listen_s / total > 0.6:
        print("\nWARNING: queue covers >60% of audio; spot-checking "
              "saves nothing. Re-decode whole clip or listen to all.")
    print("\nNote: empty/short queue is triage, not proof. Confidence "
          "is uncalibrated, deletions have no score, and confidently "
          "wrong words pass. Script comparison / listening decides.")
    return 1 if counts["LISTEN"] else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Verify telop/subtitle cue timing against word-level timestamps.

Cues TSV columns: id, cue_start, cue_end, text
Words TSV columns: start, end, word[, probability]
  (from transcribe_audio.py --word-timestamps, flattened)

Word timestamps are estimates (cross-attention DTW), not acoustic
measurement: onset error of 100-300ms is normal and Whisper tends to
fire early. So this checker never FAILs inside that noise band; it
closes gross desync (cue spoiling the line, arriving late, cutting
speech off, lingering stale) and flags the rest REVIEW. It also
diagnoses a systematic offset / drift across cues, which is fixed by
shifting/stretching all cues, not by nudging one.

Cue text is matched to the word stream in order (punctuation and
whitespace ignored). Words between matched cues are extra speech
(insertions / hallucination suspects); a cue that cannot be matched
is PENDING, never silently passed.
"""
import argparse, re, statistics, sys

PUNCT = re.compile(r"[\s、。,.!?！？「」『』・…ー~〜:：;；()（）\[\]]")

def norm(s):
    return PUNCT.sub("", s)

def load_cues(path):
    cues = []
    for line in open(path, encoding="utf-8"):
        line = line.rstrip("\n")
        if not line or line.startswith("#"):
            continue
        p = line.split("\t")
        cues.append(dict(id=p[0], start=float(p[1]), end=float(p[2]), text=p[3]))
    return cues

def load_words(path):
    words = []
    for line in open(path, encoding="utf-8"):
        line = line.rstrip("\n")
        if not line or line.startswith("#"):
            continue
        p = line.split("\t")
        words.append(dict(start=float(p[0]), end=float(p[1]), word=p[2],
                          prob=float(p[3]) if len(p) > 3 and p[3] else None))
    return words

def match(cues, words):
    """Sequential exact match of normalized cue text over word stream."""
    ptr = 0
    for cue in cues:
        target = norm(cue["text"])
        found = None
        # search a small window ahead for the cue start (extra words)
        for skip in range(0, 6):
            i = ptr + skip
            acc, j = "", i
            while j < len(words) and len(acc) < len(target):
                acc += norm(words[j]["word"]); j += 1
            if acc == target:
                found = (i, j); break
        if found:
            cue["extra_before"] = words[ptr:found[0]]
            cue["words"] = words[found[0]:found[1]]
            ptr = found[1]
        else:
            cue["extra_before"] = []
            cue["words"] = None
    return words[ptr:]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cues"); ap.add_argument("words")
    ap.add_argument("--noise", type=float, default=0.25,
                    help="word-timestamp noise band seconds (default 0.25)")
    ap.add_argument("--fail", type=float, default=0.50,
                    help="gross desync threshold seconds (default 0.50)")
    ap.add_argument("--linger", type=float, default=1.5,
                    help="cue may outlast speech this long for reading")
    a = ap.parse_args()
    cues, words = load_cues(a.cues), load_words(a.words)
    trailing = match(cues, words)
    counts = dict(PASS=0, REVIEW=0, PENDING=0, FAIL=0)
    leads = []
    for cue in cues:
        notes, verdict = [], "PASS"
        def bump(v, msg):
            nonlocal verdict
            order = ["PASS", "REVIEW", "PENDING", "FAIL"]
            if order.index(v) > order.index(verdict):
                verdict = v
            notes.append(msg)
        if cue["extra_before"]:
            bump("REVIEW", "extra speech before cue: " +
                 "".join(w["word"] for w in cue["extra_before"]))
        if not cue["words"]:
            bump("PENDING", "cue text not found in word stream; "
                            "sync unverifiable (mismatch or hallucination?)")
        else:
            s0, s1 = cue["words"][0]["start"], cue["words"][-1]["end"]
            lead = round(s0 - cue["start"], 3)      # >0 cue appears before speech
            tail = round(cue["end"] - s1, 3)        # >0 cue outlasts speech
            leads.append(lead)
            if lead > a.fail:
                bump("FAIL", f"cue {lead:.2f}s before speech (spoiler)")
            elif lead > a.noise:
                bump("REVIEW", f"cue {lead:.2f}s before speech")
            elif lead < -a.fail:
                bump("FAIL", f"cue {-lead:.2f}s after speech onset (late)")
            elif lead < -a.noise:
                bump("REVIEW", f"cue {-lead:.2f}s after speech onset")
            if tail < -a.fail:
                bump("FAIL", f"cue ends {-tail:.2f}s before speech ends (cut off)")
            elif tail < -a.noise:
                bump("REVIEW", f"cue ends {-tail:.2f}s before speech ends")
            elif tail > a.linger:
                bump("REVIEW", f"cue lingers {tail:.2f}s after speech (stale)")
            for w in {id(cue["words"][0]): cue["words"][0], id(cue["words"][-1]): cue["words"][-1]}.values():
                if w["prob"] is not None and w["prob"] < 0.5:
                    bump("REVIEW", f"boundary word '{w['word']}' prob "
                                   f"{w['prob']:.2f}; timestamp untrustworthy")
            cue["lead"] = lead
        counts[verdict] += 1
        print(f"{cue['id']}\t{verdict}\t" + ("; ".join(notes) or "in sync"))
    if trailing:
        print("TRAILING\tREVIEW\textra speech after last cue: " +
              "".join(w["word"] for w in trailing))
        counts["REVIEW"] += 1
    if len(leads) >= 3:
        med = statistics.median(leads)
        if abs(med) > a.noise:
            print(f"GLOBAL\tREVIEW\tmedian lead {med:+.2f}s: systematic "
                  f"offset; shift all cues by {med:+.2f}s, do not nudge singly")
        drift = leads[-1] - leads[0]
        if abs(drift) > 0.30:
            print(f"GLOBAL\tREVIEW\tlead drift {drift:+.2f}s first->last: "
                  "stretch/fps mismatch suspect, not a fixed offset")
    print("SUMMARY " + " ".join(f"{k}={v}" for k, v in counts.items()) +
          f" noise=±{a.noise:.2f}s fail={a.fail:.2f}s")
    return 1 if counts["FAIL"] or counts["PENDING"] else 0

if __name__ == "__main__":
    sys.exit(main())

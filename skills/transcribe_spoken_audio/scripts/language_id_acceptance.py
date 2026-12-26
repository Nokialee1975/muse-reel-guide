#!/usr/bin/env python3
"""Language-identification acceptance (transcribe 第20弾).

Decide, per span, whether a language label may be trusted, must be
pinned from outside the audio, or must be inherited -- before decoding
conditions everything on that one token.

Distinct from 第6弾 segment_plan.py (which plans runs once languages
are known/planned): this closes the evidence for the label itself.
Whisper-style detection reads one ~30s window (often the first, which
may be music/greeting/silence), a forced language produces no
probability to check afterwards, and short / closely-related /
code-switched speech is exactly where detection fails. A wrong label
does not add a few errors; it produces fluent nonsense in the wrong
language.

Input CSV columns (header required):
  id,start,end,speech_sec,scope,mode,decision_lang,detected_lang,prob,
  second_lang,second_prob,expected_lang,pin_source,ear,text
  scope: segment|file ; mode: auto|pinned|inherited
  pin_source: script|speaker|plan|context|guess (pinned/inherited)
  ear: ok|ng| (listened at this span and the label is right/wrong)
  text: optional decoded text, used only as a script screen

Usage:
  language_id_acceptance.py spans.csv --candidates ja,en,ko
      [--mixed-expected] [--no-language-decision]

Exit 0 = all PASS/NOTE, 1 = any FAIL/REVIEW/PENDING, 2 = input error.
REVIEW closes only with ear=ok (listening is the evidence detection
lacked); ear=ok never closes FAIL or a missing declaration (PENDING).
"""
import argparse, csv, sys, unicodedata
from collections import Counter

CLOSE_PAIRS = {frozenset(p) for p in [
    ("es", "pt"), ("hi", "ur"), ("da", "no"), ("cs", "sk"),
    ("nl", "de"), ("sv", "no"), ("id", "ms"), ("zh", "ja"),
    ("ru", "uk"), ("sr", "hr"),
]}
# Script families a decoded text should mostly live in. Han is shared
# by ja/zh, so it never convicts either; kana convicts non-ja, hangul
# convicts non-ko, and kana/hangul majority convicts Latin languages.
LATIN = {"en", "es", "pt", "id", "ms", "fr", "de", "nl", "it", "vi"}

def script_of(ch):
    o = ord(ch)
    if 0x3040 <= o <= 0x30FF: return "kana"
    if 0xAC00 <= o <= 0xD7A3: return "hangul"
    if 0x4E00 <= o <= 0x9FFF: return "han"
    if ch.isalpha() and o < 0x250: return "latin"
    return None

def fnum(row, key):
    v = (row.get(key) or "").strip()
    if not v: return None
    try: return float(v)
    except ValueError: raise ValueError(f"{row.get('id')}: {key}={v!r} not a number")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--candidates", default="",
                    help="comma list of languages this job can contain, e.g. ja,en,ko")
    ap.add_argument("--mixed-expected", action="store_true",
                    help="the audio is expected to switch languages")
    ap.add_argument("--no-language-decision", action="store_true",
                    help="declare there is no speech / no label to accept")
    a = ap.parse_args()
    candidates = {c.strip().lower() for c in a.candidates.split(",") if c.strip()}
    try:
        with open(a.csv, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
    except OSError as e:
        print(f"error: {e}"); return 2
    ids = [ (r.get("id") or "").strip() for r in rows ]
    if len(ids) != len(set(ids)) or "" in ids:
        print("error: duplicate or empty id"); return 2
    if not rows:
        if a.no_language_decision:
            print("NOTE no language decision (declared)"); return 0
        print("PENDING zero spans: absence of a label is a claim; "
              "declare --no-language-decision if there is no speech")
        return 1

    counts = Counter()
    for r in rows:
        rid = r["id"].strip()
        g = lambda k: (r.get(k) or "").strip().lower()
        mode, decision, detected = g("mode"), g("decision_lang"), g("detected_lang")
        second, expected, pin_source, ear = g("second_lang"), g("expected_lang"), g("pin_source"), g("ear")
        scope = g("scope") or "segment"
        try:
            speech, prob, second_prob = fnum(r, "speech_sec"), fnum(r, "prob"), fnum(r, "second_prob")
            start, end = fnum(r, "start"), fnum(r, "end")
        except ValueError as e:
            print(f"error: {e}"); return 2
        if speech is None and start is not None and end is not None:
            speech = end - start
        fail, review, pending, note = [], [], [], []

        if mode not in ("auto", "pinned", "inherited"):
            pending.append(f"mode {mode or '(empty)'} undeclared: auto/pinned/inherited "
                           "are different evidence, say which")
        if not decision:
            pending.append("no decision_lang: nothing to accept")
        if candidates and decision and decision not in candidates:
            fail.append(f"decision {decision} outside declared candidates "
                        f"{sorted(candidates)}: restrict the set or fix the declaration")
        if not candidates:
            pending.append("candidate set undeclared (--candidates): restricting to the "
                           "languages this job can contain is the cheapest LID fix")
        if prob is not None and not 0 <= prob <= 1:
            fail.append(f"prob {prob} outside 0..1")
        if prob is not None and second_prob is not None and second_prob > prob:
            fail.append(f"second_prob {second_prob} > prob {prob}: probabilities are not "
                        "from one distribution / rows were merged wrongly")
        if ear == "ng":
            fail.append("ear ng: listened and the label is wrong")

        if mode == "auto":
            if not detected:
                pending.append("auto with no detected_lang recorded")
            elif decision and decision != detected:
                fail.append(f"claimed auto but decision {decision} != detected {detected}: "
                            "that is an undocumented override, record it as pinned")
            if prob is None:
                pending.append("auto with no prob: a label with no confidence cannot be "
                               "accepted (forced decoding leaves no prob to check later)")
            else:
                if prob < 0.60:
                    review.append(f"prob {prob:.2f} < 0.60: detection is guessing; pin from "
                                  "script/speaker or detect on a longer span")
                elif prob < 0.80:
                    review.append(f"prob {prob:.2f} < 0.80: usable only with ear confirmation")
                if second and second_prob is not None:
                    margin = prob - second_prob
                    if margin < 0.20:
                        review.append(f"margin over {second} only {margin:.2f}: top-2 are "
                                      "competing, the argmax is noise-sensitive")
                    if frozenset((detected, second)) in CLOSE_PAIRS and margin < 0.40:
                        review.append(f"{detected}/{second} are a closely-related pair and "
                                      f"margin is {margin:.2f}: needs more speech or a pin")
            if speech is None:
                pending.append("speech_sec unknown: duration is half the evidence")
            elif speech < 1.0:
                review.append(f"only {speech:.1f}s of speech: under ~1s even a good detector "
                              "guesses; inherit from context or pin, do not auto-label")
            elif speech < 3.0 and not (prob is not None and prob >= 0.90):
                review.append(f"{speech:.1f}s of speech: 1-3s is the unreliable band "
                              "unless prob >= 0.90")
            if expected and detected and expected != detected:
                review.append(f"detected {detected} != expected {expected}: either the plan "
                              "or the detector is wrong; ear decides, then fix the loser")
            if detected and candidates and detected not in candidates:
                review.append(f"detected {detected} outside candidates: detector wandered "
                              "outside the served set (music/silence/short span?)")
            if scope == "file" and speech is not None and speech > 30:
                review.append("one auto label for a whole >30s file: detection read one "
                              "window (often the first); the rest is unchecked")
            if scope == "file" and a.mixed_expected:
                fail.append("mixed-language audio with one file-level label: a single "
                            "label cannot represent a switch; decide per segment/run")
        elif mode in ("pinned", "inherited"):
            if not pin_source:
                pending.append(f"{mode} with no pin_source: a pin is only as good as "
                               "where it came from (script/speaker/plan/context)")
            elif pin_source == "guess":
                review.append("pin_source=guess: that is auto-detection with extra steps")
            if expected and decision and expected != decision:
                fail.append(f"{mode} {decision} contradicts expected {expected}: "
                            "declarations disagree before any audio is heard")
            if detected and decision and detected != decision:
                strong = (prob is not None and prob >= 0.70
                          and speech is not None and speech >= 3.0)
                if strong:
                    review.append(f"detection says {detected} (prob {prob:.2f}, "
                                  f"{speech:.0f}s) against the {mode} {decision}: "
                                  "the pin may be wrong; ear decides")
                else:
                    note.append(f"detection said {detected} but weakly/short: "
                                f"{mode} {decision} stands")
            if mode == "inherited" and speech is not None and speech >= 3.0:
                review.append(f"inherited label on {speech:.0f}s of speech: long enough "
                              "to detect or pin on its own evidence")
            if mode == "pinned" and scope == "file" and a.mixed_expected:
                fail.append("mixed-language audio pinned to one file-level language: "
                            "force-decoding masks the other language entirely")

        text = (r.get("text") or "").strip()
        if text and decision:
            scripts = Counter(s for s in (script_of(c) for c in text) if s)
            total = sum(scripts.values())
            if total >= 8:
                kana, hangul = scripts["kana"] / total, scripts["hangul"] / total
                if decision != "ja" and kana > 0.5:
                    review.append(f"decoded text is {kana:.0%} kana but label is {decision}: "
                                  "script screen disagrees with the label")
                if decision != "ko" and hangul > 0.5:
                    review.append(f"decoded text is {hangul:.0%} hangul but label is {decision}")
                if decision in LATIN and kana <= 0.5 and hangul <= 0.5 and (kana + hangul) > 0.5:
                    review.append(f"decoded text is mostly kana/hangul but label is {decision}")

        if fail: verdict = "FAIL"
        elif pending: verdict = "PENDING"
        elif review and ear != "ok": verdict = "REVIEW"
        elif review: verdict = "PASS"; note += [f"ear-confirmed: {x}" for x in review]
        elif note: verdict = "NOTE"
        else: verdict = "PASS"
        counts[verdict] += 1
        msgs = fail + pending + (review if verdict == "REVIEW" else []) + note
        print(f"{verdict:7s} {rid} mode={mode or '?'} decision={decision or '?'}"
              + (f" detected={detected}" if detected else "")
              + (f" prob={prob:.2f}" if prob is not None else "")
              + (f" speech={speech:.1f}s" if speech is not None else ""))
        for m in msgs: print(f"        - {m}")
    print("summary: " + " ".join(f"{k}={counts[k]}" for k in
          ("PASS", "NOTE", "REVIEW", "PENDING", "FAIL") if counts[k]))
    return 1 if any(counts[k] for k in ("FAIL", "REVIEW", "PENDING")) else 0

if __name__ == "__main__":
    sys.exit(main())

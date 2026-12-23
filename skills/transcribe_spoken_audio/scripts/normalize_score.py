#!/usr/bin/env python3
"""Score with a versioned normalization profile fixed BEFORE scoring.

Punctuation, digit style, and unit symbols are formatting choices the
recognizer makes, not speech differences: script「三千円です。」heard as
「3000円です」was spoken correctly. But normalization tuned after seeing
the transcript can forgive anything, and a normalizer that also rewrites
meaning (午後3時 -> 15時, キロ -> キログラム) hides real errors.

Guardrails:
- The profile is named and versioned (ja-v1) and printed with the score;
  changing a rule means a new version, never a silent edit. Declare the
  profile before transcribing; --declared-before marks that, otherwise
  the normalized score is exploratory, not a pass.
- Raw CER (NFKC + whitespace only) is always printed next to the
  normalized CER, with every transformation counted per side.
- Only same-reading formatting is unified: punctuation/whitespace
  removal, katakana->hiragana, kanji/Arabic numerals to one digit form,
  ¥3000->3000円, %->パーセント, kg->キログラム, cm->センチメートル.
  Kanji-vs-kana readings are NOT guessed (no dictionary): they stay as
  diffs for the allowlist (第5弾) or listening.
- Numbers are also checked as entities: the canonical number sequence
  must match exactly. A wrong amount/date/time fails that check however
  low the CER is; normalization must never merge different values.
- Fillers (えー, あのー) are kept by default: they may be generator
  speech. --drop-fillers is an explicit, counted, declared choice.
- Ambiguous forms are flagged REVIEW, not rewritten: 午後/午前 times
  (12h vs 24h is a reading difference), bare キロ (kg or km), 1万 vs
  10000 is fine (same value) but 一人/ひとり-type counters are not
  converted.
"""
import argparse
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compare_transcript import align  # noqa: E402

PROFILE = "ja-v1"
PUNCT = "、。,.!！?？「」『』()（）・…〜~:：;；\"'“”‘’"
KANJI_DIGIT = {"〇": 0, "零": 0, "一": 1, "二": 2, "三": 3, "四": 4,
               "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
KANJI_UNIT = {"十": 10, "百": 100, "千": 1000}
KANJI_BIG = {"万": 10**4, "億": 10**8, "兆": 10**12}
UNITS = [("キログラム", "kg"), ("センチメートル", "cm"),
         ("ミリメートル", "mm"), ("ミリリットル", "ml"),
         ("メートル", "m"), ("リットル", "l"), ("グラム", "g"),
         ("パーセント", "%")]
FILLERS = ["えーと", "えー", "あのー", "あの", "うーん", "まあ"]


def kanji_to_int(s: str):
    total, section, num = 0, 0, None
    for ch in s:
        if ch in KANJI_DIGIT:
            num = KANJI_DIGIT[ch]
        elif ch in KANJI_UNIT:
            section += (num if num is not None else 1) * KANJI_UNIT[ch]
            num = None
        elif ch in KANJI_BIG:
            section = (section + (num or 0)) or 1
            total += section * KANJI_BIG[ch]
            section, num = 0, None
        else:
            return None
    return total + section + (num or 0)


def kata_to_hira(text: str) -> str:
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c
                   for c in text)


def normalize(text: str, drop_fillers: bool, counts: dict) -> str:
    text = unicodedata.normalize("NFKC", text)
    # ¥3000 / $5 prefix currency -> amount + unit word
    text, n = re.subn(r"¥\s*([\d,]+)", r"\1円", text)
    counts["currency-prefix"] = counts.get("currency-prefix", 0) + n
    # Arabic numerals: drop thousands separators, canonical int form
    def arabic(m):
        counts["arabic-number"] = counts.get("arabic-number", 0) + 1
        s = m.group(0).replace(",", "")
        # Keep the decimal point: 1.5 must never collapse to 15.
        return s if "." in s else str(int(s))
    text = re.sub(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?",
                  arabic, text)
    # Kanji numerals (only runs containing a unit/big or 2+ digits, so
    # 一人/三つ-type counters and 一緒 are not rewritten as numbers)
    def kanji(m):
        s = m.group(0)
        if not (any(c in KANJI_UNIT or c in KANJI_BIG for c in s)
                or len(s) >= 2):
            return s
        v = kanji_to_int(s)
        if v is None:
            return s
        counts["kanji-number"] = counts.get("kanji-number", 0) + 1
        return str(v)
    text = re.sub(r"[〇零一二三四五六七八九十百千万億兆]+", kanji, text)
    # Unit symbols <-> words: canonical symbol form on both sides
    for word, sym in UNITS:
        text, n = re.subn(re.escape(word), sym, text)
        if n:
            counts[f"unit:{word}->{sym}"] = counts.get(
                f"unit:{word}->{sym}", 0) + n
    text, n = re.subn(r"(?<=\d)\s*%", "%", text)
    counts["unit:%"] = counts.get("unit:%", 0) + n
    if drop_fillers:
        for f in FILLERS:
            text, n = re.subn(re.escape(f) + r"[、,]?", "", text)
            if n:
                counts[f"filler:{f}"] = counts.get(f"filler:{f}", 0) + n
    before = text
    text = kata_to_hira(text)
    if text != before:
        counts["katakana->hiragana"] = counts.get(
            "katakana->hiragana", 0) + sum(
                1 for a, b in zip(before, text) if a != b)
    # Punctuation goes, except a decimal point between digits.
    text, n = re.subn(r"(?<!\d)[,.](?!\d)|[、。!！?？「」『』()（）・…〜~:：;；\"'“”‘’]",
                      "", text)
    counts["punctuation-removed"] = counts.get("punctuation-removed", 0) + n
    text = re.sub(r"\s+", "", text).lower()
    return text


def raw_norm(text: str) -> str:
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", text)).lower()


def numbers_of(norm_text: str):
    return re.findall(r"\d+(?:\.\d+)?", norm_text)


def cer(ref: str, hyp: str):
    ops = align(ref, hyp)
    s = sum(1 for op, _, _ in ops if op == "S")
    d = sum(1 for op, _, _ in ops if op == "D")
    ins = sum(1 for op, _, _ in ops if op == "I")
    return s, d, ins, (s + d + ins) / len(ref) if ref else 0.0, ops


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--script", required=True)
    ap.add_argument("--transcript", required=True)
    ap.add_argument("--profile", default=PROFILE, choices=[PROFILE])
    ap.add_argument("--declared-before", action="store_true",
                    help="profile was fixed before transcribing/scoring")
    ap.add_argument("--drop-fillers", action="store_true",
                    help="explicitly drop fillers (counted, declared)")
    args = ap.parse_args()

    rc, hc = {}, {}
    ref = normalize(args.script, args.drop_fillers, rc)
    hyp = normalize(args.transcript, args.drop_fillers, hc)
    if not ref:
        print("error: script empty after normalization", file=sys.stderr)
        return 2
    r_s, r_d, r_i, r_cer, _ = cer(raw_norm(args.script),
                                  raw_norm(args.transcript))
    s, d, ins, rate, ops = cer(ref, hyp)

    print(f"profile: {args.profile}"
          f"{'' if args.declared_before else ' (NOT declared before: exploratory)'}"
          f"{', fillers dropped' if args.drop_fillers else ', fillers kept'}")
    print(f"transformations script: {rc or '{}'}")
    print(f"transformations transcript: {hc or '{}'}")
    print(f"reference ({len(ref)} chars): {ref}")
    print(f"hypothesis ({len(hyp)} chars): {hyp}")
    print(f"raw CER: S={r_s} D={r_d} I={r_i} = {r_cer:.1%}")
    print(f"normalized CER: S={s} D={d} I={ins} = {rate:.1%}"
          f"{'' if args.declared_before else '*'}")
    for op, r, h in ops:
        if op == "S":
            print(f"  S script「{r}」-> heard「{h}」")
        elif op == "D":
            print(f"  D script「{r}」not heard")
        elif op == "I":
            print(f"  I extra「{h}」heard")

    verdict = "PASS" if s + d + ins == 0 else "REVIEW"
    ref_nums, hyp_nums = numbers_of(ref), numbers_of(hyp)
    if ref_nums != hyp_nums:
        verdict = "FAIL"
        print(f"entity check FAIL: numbers script={ref_nums} "
              f"transcript={hyp_nums} (wrong value fails at any CER)")
    elif ref_nums:
        print(f"entity check ok: numbers {ref_nums}")
    for label, raw in (("script", args.script),
                       ("transcript", args.transcript)):
        if re.search(r"(午前|午後)\s*[0-9０-９一二三四五六七八九十]+時", raw):
            print(f"REVIEW: {label} has 午前/午後 time; 12h vs 24h is a "
                  "reading difference, not normalized away")
            if verdict == "PASS":
                verdict = "REVIEW"
        if re.search(r"\d\s*キロ(?!グラム|メートル)", raw):
            print(f"REVIEW: {label} bare キロ is ambiguous (kg/km), "
                  "not rewritten")
            if verdict == "PASS":
                verdict = "REVIEW"
    if not args.declared_before and verdict == "PASS":
        verdict = "REVIEW"
        print("note: profile not declared before scoring; normalized "
              "0% is exploratory, not a pass")
    print(f"verdict: {verdict}")
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())

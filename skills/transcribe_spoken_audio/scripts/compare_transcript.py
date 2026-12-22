#!/usr/bin/env python3
"""Compare a generated-audio transcript against the intended script.

Character-level (CER) alignment for Japanese, which has no word spaces.
Reports substitutions / deletions / insertions and a diff listing.
Normalization is decided before scoring and printed with the result:
punctuation and whitespace are removed, full/half width unified (NFKC).
"""
import argparse
import difflib
import re
import sys
import unicodedata

PUNCT = "、。,.!！?？「」『』()（）・…ー〜~:：;；\"'“”‘’"


def normalize(text: str, keep_long_vowel: bool = False) -> str:
    text = unicodedata.normalize("NFKC", text)
    punct = PUNCT.replace("ー", "") if keep_long_vowel else PUNCT
    text = "".join(ch for ch in text if ch not in punct)
    text = re.sub(r"\s+", "", text)
    return text.lower()


def align(ref: str, hyp: str):
    """Levenshtein alignment; returns list of (op, ref_char, hyp_char)."""
    n, m = len(ref), len(hyp)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        dp[i][0] = i
    for j in range(m + 1):
        dp[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            cost = 0 if ref[i - 1] == hyp[j - 1] else 1
            dp[i][j] = min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + cost)
    ops = []
    i, j = n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0 and dp[i][j] == dp[i - 1][j - 1] + (0 if ref[i - 1] == hyp[j - 1] else 1):
            ops.append(("=" if ref[i - 1] == hyp[j - 1] else "S", ref[i - 1], hyp[j - 1]))
            i, j = i - 1, j - 1
        elif i > 0 and dp[i][j] == dp[i - 1][j] + 1:
            ops.append(("D", ref[i - 1], ""))
            i -= 1
        else:
            ops.append(("I", "", hyp[j - 1]))
            j -= 1
    return list(reversed(ops))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--script", required=True, help="intended script text")
    ap.add_argument("--transcript", required=True, help="transcribed text from generated audio")
    ap.add_argument("--keep-long-vowel", action="store_true",
                    help="treat ー as a scored character (default: punctuation, removed)")
    args = ap.parse_args()

    ref = normalize(args.script, args.keep_long_vowel)
    hyp = normalize(args.transcript, args.keep_long_vowel)
    if not ref:
        print("error: script is empty after normalization", file=sys.stderr)
        return 2
    ops = align(ref, hyp)
    s = sum(1 for op, _, _ in ops if op == "S")
    d = sum(1 for op, _, _ in ops if op == "D")
    ins = sum(1 for op, _, _ in ops if op == "I")
    cer = (s + d + ins) / len(ref)

    print(f"normalization: NFKC, whitespace/punctuation removed"
          f"{', long-vowel kept' if args.keep_long_vowel else ''}")
    print(f"reference ({len(ref)} chars): {ref}")
    print(f"hypothesis ({len(hyp)} chars): {hyp}")
    print(f"S={s} D={d} I={ins}  CER={(s + d + ins)}/{len(ref)} = {cer:.1%}")
    if s + d + ins == 0:
        print("diff: none — transcript matches script")
    else:
        print("diff (S=substituted, D=missing from audio, I=extra in audio):")
        for op, r, h in ops:
            if op == "S":
                print(f"  S script「{r}」-> heard「{h}」")
            elif op == "D":
                print(f"  D script「{r}」not heard")
            elif op == "I":
                print(f"  I extra「{h}」heard")
    # Trailing insertions are the classic "generator kept talking" signal.
    trailing = 0
    for op, _, _ in reversed(ops):
        if op == "I":
            trailing += 1
        else:
            break
    if trailing:
        print(f"note: {trailing} extra char(s) after the script ends — "
              "check for added speech and cut at the silence boundary")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

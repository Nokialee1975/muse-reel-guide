#!/usr/bin/env python3
"""Score with a pre-registered coined-word / proper-noun allowlist.

An allowlist entry says: the script term X is known to be heard by the
recognizer as the orthographic variant Y, with the SAME pronunciation
(e.g. script「あべし」heard as「安倍し」). Such a variant is a spelling
difference, not a speech difference, so it may be forgiven at scoring.

Guardrails, so the list cannot flatter a bad take:
- Entries must be registered BEFORE seeing the transcript
  (--registered-before). A list built after the fact is reported as
  exploratory and its adjusted score is not a pass.
- Only same-sound entries are applied. A different-sound pair
  (「知ろう」heard as「しろ」) is a real diff: listen, do not forgive.
- An entry whose script term is absent from the script is never
  applied; if the variant still appears in the transcript that is a
  possible false insertion (hotwords can tempt the decoder to write a
  listed word nobody said) and is flagged, not masked.
- Raw CER is always printed next to the adjusted CER, with every
  applied entry and its count. Nothing is replaced silently.
- --emit-hotwords prints the script terms as a faster-whisper
  `hotwords` / Whisper `initial_prompt` string for the transcription
  step itself: a hint, not a constraint, capped near 224 tokens with
  only the tail surviving, so keep it short and put the terms that
  matter most last.

Allowlist file: TSV, one entry per line, '#' comments allowed:
  script_term <TAB> heard_variant <TAB> same_sound(yes/no) <TAB> note
Inline entries: --allow SCRIPT_TERM=HEARD_VARIANT (same sound assumed
only when --registered-before is also given; prefer the file form).
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compare_transcript import align, normalize  # noqa: E402


def cer(ref: str, hyp: str):
    ops = align(ref, hyp)
    s = sum(1 for op, _, _ in ops if op == "S")
    d = sum(1 for op, _, _ in ops if op == "D")
    ins = sum(1 for op, _, _ in ops if op == "I")
    return s, d, ins, (s + d + ins) / len(ref)


def load_entries(args):
    entries = []  # (term, variant, same_sound, note)
    if args.allow_file:
        with open(args.allow_file, encoding="utf-8") as fh:
            for lineno, line in enumerate(fh, 1):
                line = line.rstrip("\n")
                if not line.strip() or line.lstrip().startswith("#"):
                    continue
                parts = line.split("\t")
                if len(parts) < 3:
                    print(f"error: {args.allow_file}:{lineno}: need "
                          "term<TAB>variant<TAB>same_sound", file=sys.stderr)
                    raise SystemExit(2)
                term, variant, same = (p.strip() for p in parts[:3])
                note = parts[3].strip() if len(parts) > 3 else ""
                entries.append((term, variant, same.lower() in ("yes", "y", "true"), note))
    for raw in args.allow or []:
        if "=" not in raw:
            print(f"error: --allow expects TERM=VARIANT, got {raw!r}", file=sys.stderr)
            raise SystemExit(2)
        term, variant = (p.strip() for p in raw.split("=", 1))
        entries.append((term, variant, True, "inline"))
    return entries


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--script", required=True)
    ap.add_argument("--transcript", required=True)
    ap.add_argument("--allow-file", help="TSV allowlist (see docstring)")
    ap.add_argument("--allow", action="append",
                    help="inline entry TERM=VARIANT, repeatable")
    ap.add_argument("--registered-before", action="store_true",
                    help="the list was written before seeing this transcript")
    ap.add_argument("--emit-hotwords", action="store_true",
                    help="also print script terms as a hotwords/initial_prompt string")
    args = ap.parse_args()

    entries = load_entries(args)
    if not entries:
        print("error: no allowlist entries (--allow-file or --allow)", file=sys.stderr)
        return 2
    ref = normalize(args.script)
    hyp = normalize(args.transcript)
    if not ref:
        print("error: script is empty after normalization", file=sys.stderr)
        return 2

    s, d, ins, raw = cer(ref, hyp)
    print(f"raw:      S={s} D={d} I={ins}  CER={s + d + ins}/{len(ref)} = {raw:.1%}")

    # Longest variant first, so overlapping entries cannot half-match.
    adjusted = hyp
    applied, warnings = [], []
    for term, variant, same_sound, note in sorted(
            entries, key=lambda e: -len(normalize(e[1]))):
        nterm, nvariant = normalize(term), normalize(variant)
        if not same_sound:
            warnings.append(f"not applied (different sound, real diff): "
                            f"「{term}」/「{variant}」{note}")
            continue
        if nterm not in ref:
            if nvariant in adjusted:
                warnings.append(f"FLAGGED possible false insertion: variant "
                                f"「{variant}」heard but script term「{term}」"
                                "is not in the script — not masked")
            else:
                warnings.append(f"unused (script term absent): 「{term}」")
            continue
        count = adjusted.count(nvariant)
        if count == 0:
            warnings.append(f"unused (variant not heard): 「{term}」/「{variant}」")
            continue
        adjusted = adjusted.replace(nvariant, nterm)
        applied.append((term, variant, count))

    s, d, ins, adj = cer(ref, adjusted)
    label = "adjusted" if args.registered_before else "adjusted*"
    print(f"{label}: S={s} D={d} I={ins}  CER={s + d + ins}/{len(ref)} = {adj:.1%}")
    for term, variant, count in applied:
        print(f"  applied x{count}: heard「{variant}」for script「{term}」")
    for w in warnings:
        print(f"  warning: {w}")
    if not args.registered_before:
        print("* list not registered before scoring: adjusted CER is "
              "exploratory only, not a pass. Register the list first "
              "next time, or listen and judge the raw diff.")
    if args.emit_hotwords:
        terms = [t for t, _, same, _ in entries if same]
        hot = ", ".join(terms)
        print(f"hotwords/initial_prompt ({len(terms)} terms, most "
              f"important last): {hot}")
        if len(terms) > 70:
            print("  warning: prompt slot holds ~224 tokens (~70 rare "
                  "words) and only the tail survives — trim the list")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

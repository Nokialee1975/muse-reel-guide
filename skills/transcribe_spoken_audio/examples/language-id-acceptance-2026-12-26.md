# Language-ID acceptance — synthetic worked runs (2026-12-26, transcribe 第20弾)

Script: `scripts/language_id_acceptance.py spans.csv --candidates ja,en,ko,es,pt`
Columns: id, start, end, speech_sec, scope, mode, decision_lang,
detected_lang, prob, second_lang, second_prob, expected_lang,
pin_source, ear, text.

## Mixed spans (synthetic)

| id | shape | verdict | why |
|---|---|---|---|
| s1 | auto ja, prob 0.97, 8s, kana text | PASS | long, confident, wide margin, script agrees |
| s2 | auto ko, prob 0.55, 0.6s, ja second at 0.40 | REVIEW | guessing: low prob, margin 0.15, under 1s — inherit or pin |
| s3 | auto es, prob 0.62, pt second at 0.35 | REVIEW | closely-related pair, margin 0.27 |
| s4 | pinned ja (script) but detection en 0.91 over 6s | REVIEW | strong detection against the pin; ear decides which is wrong |
| s5 | inherited ja, 2s, source=context | PASS | short span borrowing a neighbour's label is the intended shape |
| s6 | claimed auto, decision en, detected hi | FAIL | undocumented override; record it as pinned with a source |
| s7 | pinned ko, no pin_source | PENDING | a pin is only as good as where it came from |
| s8 | auto en 0.95 but decoded text 100% hangul | REVIEW | script screen disagrees with the label |

Summary: `PASS=2 REVIEW=4 PENDING=1 FAIL=1`, exit 1. REVIEW closes
only with ear=ok on that span; ear=ok never closes FAIL or PENDING.

## Other cases checked

- Clean single auto ja (0.99, 10s, candidates declared): PASS, exit 0.
- Duplicate id: exit 2.
- Zero spans: PENDING; with `--no-language-decision`: NOTE, exit 0.
- One file-level auto label over 120s with `--mixed-expected`: FAIL —
  a single label cannot represent a switch, however confident (0.99).
  Without `--mixed-expected` the same shape is REVIEW: detection read
  one ~30s window and the rest of the file is unchecked.
- First test run double-reported the hangul script screen for a Latin
  label (hangul-majority + kana/hangul-majority); fixed so the combined
  message fires only when neither script alone is a majority, re-tested.

## Reading the verdicts

- auto is a claim about evidence (duration × prob × margin × candidate
  set), not a default. Short answers, greetings and one-word replies
  should be inherited or pinned, never auto-labelled on their own.
- pinned is the reliable shape when the language is known before the
  audio arrives (script, speaker, plan) — but record the source, and
  if a detection pre-check strongly disagrees, listen before decoding:
  forced decoding produces no probability to check afterwards and
  masks the other language entirely.
- The fix for a REVIEW is rarely "detect again on the same span":
  lengthen the detection span, restrict `--candidates`, pin from
  outside the audio, or listen. Re-running the same window returns
  the same guess with the same confidence.

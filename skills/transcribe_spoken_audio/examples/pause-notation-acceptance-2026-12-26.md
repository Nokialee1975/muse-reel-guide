# Silence / pause notation acceptance — synthetic worked runs (2026-12-26, transcribe 第22弾)

Script: `scripts/pause_notation_acceptance.py pauses.csv --style
jefferson|dresing_pehl|sdh|plain [--annotate-from 1.0] [--duration SEC]
[--segments segments.csv] [--transcript FILE] [--no-pauses]`
Pauses: id, start_sec, end_sec, position
(within_turn|between_turns|leading|trailing|within_word), kind
(silence|pause|inaudible|omitted|music|unknown), notation (exactly as
written, or empty), measured_by (waveform|vad|ear|asr_gap|guess),
ear (ok|ng|), note. Segments: start_sec, end_sec, text.

## Mixed ledger, Jefferson style (synthetic)

| row | shape | verdict | why |
|---|---|---|---|
| p8 0.0–1.5s | leading gap called a speaker pause, (1.5) | REVIEW | lead-in silence; trim it or mark it as such, do not attribute it to the speaker |
| p1 0.15s | (.) measured on waveform | PASS | Jefferson micropause is <0.2s |
| p2 1.24s | (1.2) measured | PASS | tenths, rounded to nearest |
| p3 4.60s | written (2) | FAIL | a long pause truncated into a short one on the page |
| p4 12.0s | no notation | FAIL | reads as continuous speech or missing text |
| p5 3.5s | kind=inaudible written [silence] | FAIL | the reader is told nothing was said; something was |
| p6 1.80s | (1.8) from asr_gap only | REVIEW | an ASR gap is equally dropped quiet speech; tenths without a measurement are false precision |
| p7 0.90s | unmarked, below the 1.0s threshold | PASS | one declared threshold, applied to every gap |
| threshold | p4 unannotated while a 1.24s gap is annotated | REVIEW | inconsistent threshold: the pause count means nothing |

Summary: `PASS=3 REVIEW=3 FAIL=3`, exit 1.

## Other cases checked

- Clean Jefferson pair ((.) + (4.2), transcript screen matching):
  PASS=2, exit 0. No `--style`: PENDING (style is a declaration, not
  a default), exit 1.
- SDH style: bare [silence] over 15s FAIL (give duration or
  start–end), [silence 00:00:30-00:00:34] over a measured 4s gap
  PASS, [silence] for 0.40s REVIEW (overstates it).
- Same rows, two styles: (.) over 1.10s + (12) over 12s PASS under
  Dresing & Pehl ((.) ≈ 1s, digits over 3s) and FAIL under Jefferson
  ((.) is <0.2s; write (1.1)). The symbol has no meaning outside its
  declared style.
- Empty ledger: PENDING; with `--no-pauses`: NOTE, exit 0.
  Duplicate ids / missing file: exit 2.
- First test run compared the annotation threshold against an
  annotated 0.15s micropause; sub-threshold style marks are not
  threshold evidence, so the consistency check now compares only
  threshold-driven marks. Fixed and re-tested.

## Reading the verdicts

- Silence, inaudible speech, and edited-out time are three different
  facts and never share a notation: [silence] over inaudible speech
  tells the reader nothing was said; a pause mark over an edit claims
  the recording contained silence it never contained.
- Round displayed durations to nearest at the style's unit
  (Jefferson tenths, Dresing & Pehl whole seconds over 3s), never
  truncate, and print tenths only when the gap was measured
  (waveform/VAD/ear). A gap read off ASR segment boundaries is a
  hypothesis — quiet speech dropped by the decoder looks identical —
  until waveform, VAD, or an ear confirms it.
- Bare [silence]/[pause] is enough only for a short, bounded absence:
  from ~3s add duration or start–end (full-verbatim marks both ends),
  and over ~10s a bare mark FAILs because the reader cannot tell
  10 seconds from 10 minutes. An ellipsis hides both a short pause
  and trailing off; over 3s it hides the gap itself.
- Position is part of the claim: a between-turns gap is neither
  speaker's hesitation, leading/trailing silence is lead-in/tail (trim
  or mark, do not attribute), and a pause mark inside a word is a
  cut-off or lengthening misfiled.
- REVIEW closes only by listening across that gap (ear=ok); ear never
  closes FAIL (wrong symbol, wrong number, unannotated long gap) or a
  missing declaration.

# Non-speech event acceptance — synthetic worked runs (2026-12-24)

`scripts/non_speech_event_acceptance.py events.tsv [--duration SEC]
[--segments result.json] [--expect-events] [--ear ok|ng]`

Input TSV: `start  end  label  [source ear|detector|asr]
[confidence] [ear ok|ng]`.

## Clean: PASS

```
0.0  2.0  laughter  ear       0.9   ok
2.5  8.0  music     detector  0.92
8.0  10.0 applause  ear
```
`--duration 12` → `PASS 3 event(s) ... SUMMARY PASS=3`, exit 0.
Overlap with speech would not have been a finding: laughter/music
over dialogue is normal polyphony, not an error.

## Mixed faults: FAIL=4 PENDING=9, exit 1

- `[laughter] source=asr` → PENDING. A tag the decoder emitted is
  caption-vocabulary guessing (Whisper learned `[music]`,
  `(dramatic music)` from subtitles), not a detection. Ear-check it;
  do not silently delete it — deletion destroys the evidence.
- `[noise] confidence 0.30` → PENDING twice (generic label: name the
  source; low detector confidence).
- 0.05s `[laughter]` → PENDING (below reliable onset/offset marking;
  a cough that short would pass).
- `[dramatic music] source=asr` → PENDING (subjective modifier is
  interpretation, plus asr source). Not a closed-list FAIL: the base
  label is known, the modifier is the problem.
- `[thank you for watching]` filed as an event → FAIL. That is
  hallucinated outro text, not an annotation.
- `[guitar-solo]` → FAIL closed list. Add it deliberately or file
  `other:guitar-solo`; free-text labels drift into four spellings.
- `[applause]` twice with a 0.20s gap → PENDING gap-merge rule
  (one applause, not two; declare the rule before annotating).
- `end == start` cough → FAIL. Music ending 1s past `--duration 12`
  → FAIL (annotated against another cut?).
- With `--ear ok` the 9 PENDING close as PASS(ear); the 4 FAIL stay.

## Speech inside a music span: hallucination suspect

Events `0.0-10.0 music ear`, segments JSON containing
`2.0-4.0 "Thank you for watching"` → FAIL: the words lie wholly
inside a span annotated as nobody speaking, and it is a stock
phrase. A non-stock line there is REVIEW/PENDING instead — real
speech over music exists; ear-check or declare the overlap.
Laughter/applause spans are never used this way.

## Absence is a claim

Empty file + `--expect-events` → PENDING exit 1: "no laughter or
music in this clip" needs the same confirmation as an event.
Clean file without `--duration` → PENDING (bounds unchecked).
Missing file → exit 2.

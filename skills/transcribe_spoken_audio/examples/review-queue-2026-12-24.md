# Review queue worked runs (2026-12-24, synthetic)

`scripts/review_queue.py transcript.json --watch ノキア` on 6 synthetic
segments (clean / hallucination shape / low word prob / digits at
0.99 / repetition loop with temperature fallback / watch term at
0.97):

```
segments=6 LISTEN=3 REVIEW=2 OK=1 windows=2 listen~17.5s of 22.0s (80%)
[LISTEN] listen 3.00-9.50s   # hallucination shape + low-prob merged
[LISTEN] listen 11.50-22.50s # digits REVIEW + loop LISTEN + watch REVIEW
WARNING: queue covers >60% of audio; spot-checking saves nothing.
exit 1
```

Points the run demonstrates:

- 「3000円です」at word prob 0.99 and 「ノキアです」at 0.97 are still
  queued REVIEW: digits and rare names are the confidently-wrong
  class, so score alone must not clear them.
- Adjacent queued segments merge into padded listen windows; the
  queue reports estimated listening time and coverage, and warns
  past 60% that re-decoding the whole clip beats spot-checking.
- A clean single segment: `LISTEN=0 REVIEW=0 OK=1`, exit 0 — with
  the printed caveat that an empty queue is triage, not proof
  (uncalibrated confidence, deletions have no score).
- A segment with no confidence signals at all is REVIEW, not OK:
  absence of evidence is not evidence of correctness. First test
  round caught it passing as OK and the >100% coverage figure
  (padding vs segment-sum denominator); both fixed and re-tested.

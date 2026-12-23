# Per-cut face stability in video (第4弾, 2026-12-22)

第2弾 closes one still/set. Video adds time: a face can start as the
person and drift into someone else inside one cut, or hold inside
each cut and still change between cuts (別人化). So the acceptance
list carries one face row per cut, written at plan time:

| cut | anchor (master/cell, never previous cut alone) | sample frames | def4 diff start/mid/end | eye | verdict |
|---|---|---|---|---|---|
| S1 | cell: nearest expression×angle | 0.2s / 2.5s / 4.8s | | | |

Rules that make the row mean something:

- Sample at least start / mid / end of every cut (first stable frame,
  not a transition frame; add frames at head turns and occlusions).
  Both sides of each cut boundary are sampled by construction: the
  previous cut's end and this cut's start.
- The worst sampled frame governs, never the mean. A cut averaging
  diff +0.020 can end at -0.034: the mean says fine, the last second
  is already someone else.
- Start->end drop and within-cut range are drift signals (review
  triggers, default 0.10 / 0.15), not identity thresholds. The eye
  still decides; numbers only decide where to look.
- A sample with no detected face / no diff is PENDING, not passed:
  small or profile faces are exactly where measurement goes blind.
  Judge that frame by eye or resample a measurable frame; record
  which.
- Anchor every cut to the master/cell. Generating cut N+1 from cut N
  (copy-of-copy) compounds drift even when each step looks small;
  a previous-cut anchor is REVIEW however good its numbers are.
- Regenerate only the failed cut, from the master/cell anchor, then
  re-sample that cut. Do not re-roll the whole piece.

Worked rows (synthetic test data, run 2026-12-22 — shape of the
report, not measured team footage):

```
PASS    S1 n=3 measured=3 min=+0.057 max=+0.081 range=0.024 eye=似てるかわいい
REVIEW  S2 n=3 measured=3 min=-0.034 max=+0.072 range=0.106 eye=似てる許容範囲
        -- worst frame diff -0.034 <= 0; start->end drop 0.106 >= 0.1
PENDING S3 n=2 measured=2 min=+0.060 max=+0.066 eye=- -- missing mid; no eye
REVIEW  S4 ... eye=似てる最高 -- anchor=previous_cut (copy-of-copy)
FAIL    S5 ... eye=ダメ -- eye is final, diff ignored
PENDING S6 measured=2/3 -- 1 sample unmeasured; unmeasured is not passed
summary: PASS=1 REVIEW=2 FAIL=1 PENDING=2 cuts=6   (exit 1)
```

Run: `python3 scripts/cut_face_stability.py frames.csv`
(columns cut,position,t_sec,diff,eye,anchor; `--drop` / `--range`
adjust the review triggers). Exit 1 on any FAIL, 2 on
REVIEW/PENDING only, 0 when every cut PASSes.

Where this bites in practice: scene-split narration (each scene a
fresh generation) — the plan row per scene names its anchor cell,
and close-out samples each scene's start/mid/end before joining, so
a scene that became someone else is caught while it is still one
scene to regenerate, not after the join.

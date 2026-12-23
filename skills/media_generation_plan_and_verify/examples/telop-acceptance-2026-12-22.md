# Telop/subtitle acceptance, worked rows (2026-12-22, 第6弾)

Synthetic 7-cue CSV (no generation, no posting), default limits
(lines<=2, 13 weighted chars/line, 4 cps — Netflix Japanese subtitle
figures as a stated starting point):

```
cue,start,end,text,speech_start,speech_end,eye,bbox
c1,0.00,2.50,静かな夜が好きなの,0.10,2.20,ok,"0.15,0.66,0.70,0.09"
c2,2.60,2.90,あべし,2.60,2.90,ok,"0.40,0.66,0.20,0.09"
c3,3.00,5.00,業者に使う時間など|あべし,3.10,4.80,ok,"0.10,0.82,0.80,0.12"
c4,5.50,7.50,まず知ろう見抜こう愛を取り戻せ,5.60,7.40,ok,"0.10,0.66,0.80,0.09"
c5,8.00,10.50,全部AIです,,,,"0.30,0.66,0.40,0.09"
c6,11.00,13.00,顔に被っている,,,ng,"0.20,0.30,0.60,0.09"
c7,13.02,15.50,次の行です,13.10,15.20,ok,"0.30,0.66,0.40,0.09"
```

`python3 scripts/telop_acceptance.py cues.csv` → exit 1:

- c1 PASS: 9 chars / 2.50 s = 3.6 cps, sync_in -0.10 s, bbox bottom 0.75.
- c2 FAIL: 0.30 s flicker (< 0.5 s) and 10.0 cps. Fix is extend into
  the pause or merge, never shrink type.
- c3 REVIEW: 6.0 cps over the subtitle default and bbox bottom 0.94,
  inside the platform UI zone (> 0.78 on vertical). As punchy telop
  the cps may be a planned override; the UI-zone placement is not.
- c4 FAIL: one 15-char line > 13 and 7.5 cps; split at a meaning
  boundary (まず知ろう。/ 見抜こう。) instead of one long line.
- c5 PENDING: text arithmetic is clean but no measured speech window
  and no eye check, so sync and face-cover are unverified.
- c6 FAIL: eye ng (covers face) whatever the numbers say.
- c7 REVIEW: 0.020 s gap after c6 (< 2 frames at 24 fps) reads as a
  flash; chain to exactly 2 frames or leave >= 0.5 s.

Summary: PASS=1 FAIL=3 REVIEW=2 PENDING=1 of 7.

Telop override is explicit, not silent: the same 3-line cue that
fails the subtitle defaults passes only when the plan states it —
`--max-lines 3 --max-cps 8` → PASS, and the summary line prints the
limits used so the override is visible beside the verdict.

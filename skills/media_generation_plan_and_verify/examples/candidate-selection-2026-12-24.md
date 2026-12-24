# Candidate selection (media 第11弾, 2026-12-24)

Synthetic batch, `scripts/candidate_selection.py candidates.csv`
(defaults `--min-score 0.70 --tie-band 0.05`):

```
c1: ELIGIBLE score=0.91 PICKED
c2: ELIGIBLE score=0.80
c3: REJECT score=0.97; hard gate fail; score 0.97 does not rescue a reject
c4: REJECT score=0.88; eye ng; score 0.88 does not rescue a reject
c5: HOLD score=0.85; gate not yet judged; no eye judgement
c6: HOLD; no soft score
batch N=6 eligible=2 hold=2 reject=2
margin top-2nd = 0.110
verdict: WINNER c1        (exit 0)
```

The prettiest candidate (c3, 0.97) lost on a hard gate; that is the
point of separating gates from soft scores before the batch exists.

Other cases run the same day:

- Tie: 0.91 vs 0.89 (margin 0.020 < tie band 0.05) -> TIE, exit 1,
  plus a near-duplicate note when both share a `dup_group` (effective
  N is smaller than the batch size). Adding a declared `tiebreak`
  column (0.7 vs 0.9) separates them -> WINNER c2, exit 0.
- All-but-one rejected, best eligible 0.55 < min-score 0.70, and the
  recorded pick was a rejected candidate -> NO_WINNER, exit 1, with
  SYSTEMATIC flag: reject reason `strap missing` x3. Fix the
  prompt/reference (strap must be specified) instead of re-rolling.
- Picked candidate is not the winner (0.80 picked over 0.92) ->
  problem flagged, exit 1: record the override reason or re-pick.
- Duplicate candidate id -> input error, exit 2.

Plan-time rows to write before generating: hard gates, soft-score
criteria, min-score, tie band + tiebreak, batch size N and its cap.
After: one row per candidate incl. every rejection reason; report
N / eligible / hold / reject and the margin, never only the winner.

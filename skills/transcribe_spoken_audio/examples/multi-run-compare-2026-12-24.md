# Multi-run comparison (transcribe 第12弾, 2026-12-24)

Synthetic runs of one clip (TSV: run_id, family, text):

```
small	whisper	あべし、業者に使う時間などない。まず知ろう。3000円だ。
large	whisper	安倍し、業者に使う時間などない。まずしろ。8000円だ。
turbo	whisper	あべし、業者に使う時間などない。まず知ろう。3000円だ。
other	other	あべし、業者に使う時間などない。まず知ろう。3000円だ。
```

`python3 scripts/multi_run_compare.py runs.tsv --watch あべし` →
pivot=small (medoid), agreement coverage 22/29 chars, 2 regions,
both LISTEN, exit 1: あべし/安倍し is 3/4 majority but a watch term,
and 知ろう/しろ merges with the adjacent 3000/8000 digit split —
digits are entities (第7弾), majority does not clear them.

Other synthetic checks:

- Majority only (知ろう x2 vs しろ x1, mixed families): MAJORITY
  2/3 provisional, exit 0.
- Two runs disagreeing (知ろう vs しろ): top 1/2 is a tie, not a
  majority → LISTEN, exit 1. With 2 runs every disagreement is a tie.
- Identical same-family runs: UNANIMOUS but REVIEW correlated,
  exit 1 — agreement between near-identical systems is weak evidence
  and shared errors stay invisible.
- Duplicate run_id: input error, exit 2.

Ear time goes to LISTEN regions only; MAJORITY readings are
provisional picks, and unanimous text still needs the 第9弾
digits/names check.

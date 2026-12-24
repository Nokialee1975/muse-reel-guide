# Correction ledger worked runs (2026-12-24, synthetic)

`scripts/correction_ledger.py ledger.tsv` on 15 synthetic rows
(8 distinct heard->corrected pairs, 1 exact duplicate, 1 no-op):

```
pairs=8 allowlist=1 hotwords_only=1 watch=1 review=5 duplicates_dropped=1 noop_dropped=1
[REVIEW] 「3000円」->「8000円」 clips=2: digit-bearing ...
[REVIEW] 「あれ」->「あべし」 clips=2: short/common heard form ...
[REVIEW] 「リーさん」->「リー」 clips=2: conflicting corrections ...
[REVIEW] 「リーさん」->「リーちゃん」 clips=1: conflicting corrections ...
[REVIEW] 「静かな夜」->「静かな夜が好きなの」 clips=1: kind is revision/unknown ...; not ear/script confirmed ...
# allowlist proposals: あべし<TAB>安倍し<TAB>yes<TAB>correction ledger x2 clips
# hotwords: ノキア・リー, あべし
# watch: --watch シェア --watch ノキア・リー
exit 1
```

Points the run demonstrates:

- 「安倍し」->「あべし」corrected on 2 distinct clips, ear-confirmed,
  same sound: promoted to an allowlist proposal for the NEXT run
  (still to be registered before that run's scoring, 第5弾). The same
  pair twice in one clip only stays watch: repetition must be across
  clips, and exact duplicate rows are dropped, not counted.
- 「ノキアリー」->「ノキア・リー」on 2 clips but different sound:
  hotwords + watch only. It biases the next decode and queues ears;
  it never forgives the diff at scoring.
- Single occurrence (「シェアさん」->「シェア」) is watch, not a rule:
  correcting the same word twice is the promotion signal.
- Never auto-learned even when repeated: 3000円->8000円 (digits are
  entities), 「あれ」->「あべし」(short/common heard form; global
  replace would eat real speech), 「リーさん」corrected two different
  ways (conflict), and a revision-shaped edit that was not
  ear-confirmed (an edit is not evidence the audio said it; only
  ear/script-confirmed corrections are gold data).
- Clean ledger (only the promoted pair): `allowlist=1 review=0`,
  exit 0. A large rewrite (「夜」->「静かな夜が好きなの」x2 clips) is
  REVIEW as revision-shaped, exit 1.

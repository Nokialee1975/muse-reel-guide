# 話者分離の受け入れ 実例（transcribe第14弾、2026-12-24）

合成ターンで `scripts/diarization_acceptance.py` を確認した記録。
入力は TSV（start / end / speaker / eye）。eye は耳確認 ok/ng/空欄。

## ケース1: 参照あり、短い相づちと重なり

hyp: SPEAKER_00 0–10、SPEAKER_01 10.0–10.3（eye空欄）、
SPEAKER_00 10.3–20、SPEAKER_01 20–30、SPEAKER_00 29.5–35。
ref: alice/bob がほぼ同じ区間（境界が0.2秒ずれ、重なりなし）。

```
DER[strict collar=0, overlap scored] = 2.6% (miss 0.0s + false-alarm 0.5s + confusion 0.4s) / ref 35.0s
DER[collar=0.25s, overlap scored] = 1.4% (miss 0.0s + false-alarm 0.5s + confusion 0.0s) / ref 34.5s
ear queue: 1 window(s), ~2s listening
PENDING: 10.0-10.3 SPEAKER_01: short turn 0.30s ... rapid flip
NOTE: 20.0-30.0 SPEAKER_01: overlap 0.50s with SPEAKER_00
exit 1
```

DERが低くても、0.3秒の相づちは耳確認なしでは閉じない（時間重みでは
小さくても「誰が言ったか」は反転しうる）。collar付きDERは境界の
ずれ0.4秒を免除するので下がる。2つの数字は別物で、引用時は
collarと重なり採点の有無を必ず併記する。

## ケース2: クリーン

境界ずれ0.1秒のみ。strict DER 0.7%、collar付き0.0%、PASS、exit 0。
参照なしでも全話者交代にeye=okが付いていればPASS。

## ケース3: 2人を1ラベルに統合

ref は x 0–10 / y 10–20、hyp は A 0–20 のみ、`--expect-speakers 2`。

```
DER[strict] = 50.0% (confusion 10.0s)
REVIEW: speaker count 1 != expected 2 (too few: merged)
FAIL: strict DER 50.0% > planned ceiling 15%
exit 1
```

成分が confusion 主体なら直すのはVADではなくクラスタリング／
話者数の指定。既知の人数は最初から diarizer に渡すのが一番効く。

## ケース4: 参照なし

話者交代4回のうちeye未確認が1回あると、その境界がPENDINGになり
±1秒の聞き取り窓が出る。参照が無い状態で「話者が合っている」とは
言えず、言えるのは「危ない場所を耳で閉じた」まで。

## その他確認

- eye=ng のターンはFAIL。
- 壊れたTSVはエラー終了（exit 1、行番号付き）。
- 初回テストで、eye=ok済みターンの重なりまで聞き取り窓に入り
  12秒の窓になっていたため、確認済みは窓から外すよう修正・再テスト。

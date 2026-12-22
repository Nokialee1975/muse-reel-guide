# 実例: Google Flow試し生成の聞き取り照合（2026-12-21）

- 音声: `~/workspace/proactivity/google-flow-test-2026-12-21/christmas-flow.mp4`（8.0秒、Veo 3.1 Lite）
- 台本（reference）: 静かな夜が、好きなの。
- 自動文字起こし（hypothesis）: 静かな夜がね、好きなのです
- 当時の記録: 指定文との一致は未断定。

## 照合結果（2026-12-22実行）

```
$ python3 scripts/compare_transcript.py \
    --script "静かな夜が、好きなの。" \
    --transcript "静かな夜がね、好きなのです"
normalization: NFKC, whitespace/punctuation removed
reference (9 chars): 静かな夜が好きなの
hypothesis (12 chars): 静かな夜がね好きなのです
S=0 D=0 I=3  CER=3/9 = 33.3%
diff (S=substituted, D=missing from audio, I=extra in audio):
  I extra「ね」heard
  I extra「で」heard
  I extra「す」heard
note: 2 extra char(s) after the script ends
```

読み取り: 置換・脱落はなく、増えたのは助詞「ね」と語尾「です」。
短い台本ではCERが大きく出る（3/9=33.3%）が、問題は率ではなく
「です」で語調が変わる点。採用するか作り直すかは人の判断。

## 無音区間の実測（同じファイル）

```
$ ffmpeg -i christmas-flow.mp4 -af silencedetect=noise=-35dB:d=0.25 -f null -
silence_start: 2.629458  silence_end: 2.917812 (0.288s)
silence_start: 3.058375  silence_end: 3.363146 (0.305s)
```

台本後の余計な発話を切る場合は、この無音区間が切り位置の候補になる。

## 対照テスト

- 一致ケース: 台本と文字起こしが同一 → S=0 D=0 I=0 CER 0.0%
- 末尾追加ケース: "This is the generic reel." に
  "Thank you for watching." が続く文字起こし → I=19、末尾追加として検出

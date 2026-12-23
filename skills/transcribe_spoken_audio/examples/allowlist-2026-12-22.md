# Pre-registered allowlist example, 2026-12-22 (transcribe 第5弾)

Origin: the 業者デトックス CM v7 transcription (第3弾) heard the coined
catchphrase「あべし」as「安倍し」and「知ろう」as「しろ」. The first is the
same sound in different spelling — forgivable if registered in advance.
The second drops a mora — a real difference to listen to, not forgive.

Allowlist (`allow.tsv`, written before scoring):

```
あべし	安倍し	yes	造語キャッチコピー、同音の表記違い
知ろう	しろ	no	モーラ数が違う、実差分
ノキア	のきあ	yes	固有名詞
```

Case 1 — registered before, same-sound forgiven, different-sound kept:

```
$ python3 scripts/allowlist_score.py \
    --script '業者に使う時間など、あべし。まず知ろう。' \
    --transcript '業者に使う時間など、安倍し。まずしろ。' \
    --allow-file allow.tsv --registered-before --emit-hotwords
raw:      S=3 D=1 I=0  CER=4/17 = 23.5%
adjusted: S=1 D=1 I=0  CER=2/17 = 11.8%
  applied x1: heard「安倍し」for script「あべし」
  warning: unused (script term absent): 「ノキア」
  warning: not applied (different sound, real diff): 「知ろう」/「しろ」モーラ数が違う、実差分
hotwords/initial_prompt (2 terms, most important last): あべし, ノキア
```

Case 2 — list built after seeing the transcript: adjusted 0.0% is
labelled exploratory (`adjusted*`), not a pass. Register first, or
judge the raw diff by listening.

Case 3 — variant heard where the script has no such term: flagged as a
possible false insertion (the hotwords risk) and not masked; CER stays
33.3%.

Rules this encodes: register before scoring; forgive only
same-pronunciation spelling variants; always report raw and adjusted
CER together with each applied entry; an unused or absent entry is a
warning to trim the list, since every hotword is also a false-insertion
temptation for the decoder.

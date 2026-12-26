# 文字の読み切り時間受け入れ 実例（media第22弾、2026-12-26）

字幕キューの同期・字幕速度（第6弾）でも、最後のカード単体
（第20弾）でもなく、作品全体の画面内テキスト（タイトル・
コールアウト・パネル・ラベル・CTA）を、同時表示の合計負荷まで
含めて閉じる受け入れ。目は順番にしか読めないので、単体で合格
する文字が2つ重なると合計で落ちる。

## 入力（合成7件、尺22秒）

```csv
text_id,kind,text,start_sec,end_sec,entrance_sec,exit_sec,reveal_sec,language,relation,context,load,eye
t1,title,音で選ぶつもりが|見た目で即決してた,0,4.2,0.3,0.2,0,ja,new_info,over_motion,familiar,ok
t2,callout,サブスクは全部カバー,4.3,5.2,0.2,0.1,0,ja,new_info,over_both,familiar,ok
t3,panel,まず知ろう。見抜こう。愛を取り戻せ。,6,7.2,0.4,0.2,0.9,ja,new_info,static,unfamiliar,
t4,callout,まず知ろう。見抜こう。,8,10.6,0.2,0.2,0,ja,new_info,static,familiar,ok
t5,callout,愛を取り戻せ。全部AI,8,10.6,0.2,0.2,0,ja,new_info,over_motion,familiar,ok
t6,title,Check the source before you post it,11,12.5,0.3,0.2,0,en,new_info,over_speech,familiar,ng
t7,label,NL_GT002,13,22,0.2,0.2,0,ja,none,static,numbers,
```

## 実行

```
python3 scripts/reading_time_acceptance.py texts.csv --duration 22
```

結果（要旨）: PASS=3（t1・t4・t5）FAIL=4（t2・t3・t6・
t4+t5クラスタ）REVIEW=1（全体負荷）PENDING=1（t7、目視なし）、
exit 1。

- t1: stable 3.70秒 ≥ required 3.45秒でPASS。requiredは
  方向付け0.4秒＋18字÷8字/秒×新規情報1.25×動きの上1.15。
  日本語の既定8字/秒は大きなテロップ前提の計画時宣言で、
  字幕速度4字/秒（第6弾）とも、競合のない静止カード12字/秒
  （第20弾）とも違う。根拠なく速い側へ上書きしない。
- t2: stable 0.60秒に対しrequired 2.43秒でFAIL。直し方は
  算術で出す: 1.83秒延ばす／約2字まで切る／5分割して順に出す。
  文字を小さくして収めるのは直し方に入れない。
- t3: パネル18字がstable 0.60秒でFAIL。さらにreveal 0.9秒が
  stable全体を食い、最後の部分は一度も読める状態にならない
  （単語・行ごとの逐次表示は、最後に出た部分の残り時間で見る）。
  目視も未確認でPENDING。
- t4・t5: どちらも単体ではPASS（required 2.12／2.20秒、
  stable 2.20秒）。しかし同じ窓に重なっており、合計required
  4.32秒 ＞ 窓2.20秒でクラスタFAIL。単体チェックだけでは
  拾えない形で、ずらす・切る・延ばすのどれかが必要。
- t6: 英語7語は3語/秒（BBC字幕上限180語/分）＋新規情報・
  発話の上の倍率でrequired 3.75秒、stable 1.00秒でFAIL。
  目視ngもFAIL。
- t7: ラベルが8.6秒残り続け、required 1.20秒に対して陳腐
  （読み直し・画面が死ぬ）REVIEW。reference／cta種別なら
  残ること自体が目的としてNOTEになる。目視未確認でPENDING。
- 全体: required合計18.67秒／尺22秒＝85%で、60%超REVIEW。
  視聴者は絵ではなく文字を見ている状態。

クリーン1件（「静かな夜が、好きなの。」stable 2.50秒 ≥
required 2.12秒、尺20秒）はPASS exit 0。重複idはexit 2、
0件は `--no-on-screen-text` 宣言なしでPENDING、宣言ありで
NOTE exit 0、ファイルなしはexit 2。

## 運用メモ

- relation（発話の繰り返しか、文字だけが運ぶ新規情報か）と
  context（静止／動きの上／発話の上／両方）を計画時に宣言する。
  新規情報×1.25、動き・発話の上×1.15、両方×1.3、固有名詞・
  数字は+0.3秒。未宣言はPENDINGで、速い側に倒して通さない。
- 入場・退場のアニメーション中は読める時間に数えない
  （stable = 表示 − entrance − exit）。下限は0.83秒
  （字幕のフリッカー下限5/6秒）、パネル・referenceは1.5秒。
- 発話を繰り返す文字と新規情報の文字が同時に出ると、読む
  労力は2倍で学ぶことは1つ、としてREVIEW。どちらか落とすか
  ずらす。
- 間隔0.2秒未満で3件以上続く文字は、目のリセットがない
  チェーンとしてREVIEW（字幕行は第6弾担当で除外、ただし
  同時負荷には数える）。
- eye ok（スマホサイズで一時停止なしに1回見る）はREVIEW
  だけを閉じ、FAIL／PENDINGは閉じない。

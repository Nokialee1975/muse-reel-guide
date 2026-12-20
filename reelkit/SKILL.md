# reelkit — 9:16リール用モーショングラフィックス素材集

既存37パターン＋モーショングラフィックス3パターンの動きと、生成済み動画へ日本語テロップ・転換・CTA・音楽を
組み込む production レンダラ。私的素材は含まれない。人物・背景・CTAバッジは
ユーザーがプロンプトで生成し（`PROMPTS.md` 参照）、`assets/` に置く。

## セットアップ（Museが実行する手順）

```bash
git clone https://github.com/Nokialee1975/muse-reel-guide.git
cd muse-reel-guide/reelkit
python3 -m pip install Pillow numpy   # ffmpeg と Noto Sans CJK JP も必要
python3 -m unittest discover -s tests -q   # 18件通ることを確認
```

## 実制作

1. `PROMPTS.md` のプロンプトで素材を生成し `assets/` に置く
   （scene1.mp4 / scene2.mp4 / scene3.mp4 / cta_badge.png / music.wav）。
2. `examples/recipe.json` をコピーし、文言・ハンドル・尺を自分のものに書き換える。
3. 書き出す:

```bash
python3 -m reelkit.production examples/recipe.json \
  --out out.mp4 --contact-sheet contact.jpg --report report.json
```

4. レポートの警告（ビートずれ・文字あふれ）とコンタクトシートを必ず確認する。

## ルール

- 転換・テロップは「開始」ではなく「完了／入り切る時刻」をビートに合わせる。
- 矢印の向きは進行方向に合わせる（右→左なら「<」）。
- シェブロンは両端まで不透明な `reelkit/designs/chevron_bands.svg` を使う。
  両端透過は素材失敗に見える。
- 文字・パネル・CTAは顔に被せない。配置前に `reelkit/face_guard.py` で
  顔範囲を検出し（InsightFace buffalo_l、動画は代表フレームの和集合）、
  マージン込みの顔範囲と重ならない位置に置く。`safe_text_zone()` の
  範囲内に収め、`overlaps_face()` で重なりがないことを確認してから書き出す。
  顔が検出できない場合は下部30%の帯に置く。
- CTAは5秒、暗転1回（0.5秒アウト＋0.5秒イン）、顔に重ねない、不透明度92%。
  黒髪と明るい服の両方にかかる場合は `blend: "auto"`。
- 日本語フォントは6択（2026-12-19決定、`assets/fonts/`に同梱）。
  デフォルトは1。レシピの `"font"` に番号かキー名で指定する。
  1 zen_maru_black（Zen Maru Gothic Black・丸ゴ太）/
  2 rocknroll（RocknRoll One・ポップ太）/
  3 yusei_magic（Yusei Magic・手書きポップ）/
  4 kaisei_decol（Kaisei Decol Bold・明朝装飾）/
  5 shippori_mincho（Shippori Mincho Bold・しっぽり明朝）/
  6 zen_kurenaido（Zen Kurenaido・手書き）
- ナレーション付きは先にナレーションを作り、発話タイミングにシーン尺を
  合わせる（2026-12-19、あるの提案）。動画を後からスロー／早回しして
  尺を合わせない。`reelkit/narration.py` が台本を文に分け、文ごとに
  Muse TTS（`tts speak --language ja`）で生成して発話秒数を測り、
  シーン尺＝発話＋前0.2秒・後0.35秒のパッドでレシピの duration と
  テロップ（box_caption、文言はナレーションと同一）を割り当て、
  ナレーション音声を1本に混ぜる。1シーン1文でそろえる。
  `python3 -m reelkit.narration apply recipe.json --text '文1。文2。'
  --out recipe_narrated.json --audio narration.mp3`
- サンプル文言・色は必ずユーザーのものに置き換える。
- パターンの仕分け: A12（優先）/ B16（必要時）/ C9（保管）。
  実制作の核P0は box_caption、slide_in_title、chevron_wipe、slide_panel、
  chevron_sweep、triangle_rise（CTA上昇）、end_card。
- 効果の速さは意味を持たせる（2026-12-20 本人）。一律にゆっくり／速く
  しない。早く切り替えた方がかっこいいところは速く（操作の流れ、
  テンポのいい列挙、驚き・ツッコミの瞬間）、ゆっくりの方がかっこいい
  ところはゆっくり（余韻、まとめ、エンドページへの入り）。シーンごとに
  転換時間を決め、レシピに理由が読める形で残す。
- 制作の一般原則（2026-12-20 反省から）:
  - 使う前に実物を見る。候補は見せて確認し、測れるものは測る。
    名前やサムネイルだけで選ばない。
  - 指示は字面ではなく意図で受ける。数値や例えは体感の表現として、
    適切な形に翻訳する。
  - 素材は終わりまで確認する。使わない部分（CTA等）が混ざって
    いないか最後まで見る。
  - 判断してもらうものは1つずつ出す。まとめて出すと、どれへの
    判断か分からなくなる。
  - 修正版は新しい名前で出す。同じ名前は古い表示と混ざる。
  - 入れるものには意図と根拠を持つ。装飾や効果は、何のために効く
    のか説明できるものだけ入れる。フックは検索して根拠を持つ
    （最初の3秒、最初のフレームの文字、動き、無音視聴）。
  - 重要度で扱いを変える。前面に出すものと注釈は、長さも声も変える。
  - 見せる前に点検する。文字の切れ、顔の切り取り、縮尺、
    吹き出しのしっぽ（話者の口を指す、1つだけ）。完成フレームを
    自分の目で見る。
  - 作る前に理解を確認する。シナリオ、意図、どこをどう切るかを
    先に共有する。
  - 速さや動きには意味を持たせる。一律ではなく場面ごとに理由を決める。
    文字は入ってきたら残し、フレームアウトさせない。
  - 読みや表記は確認する。分からない言葉は勝手に読まない。

## モーショングラフィックス（2026-12-21追加）

元ネタは Muse Video 2.0 にリファレンス画像1枚＋プロンプトで音込み一発生成した
約12秒の縦型モーショングラフィックス（生成り背景に紺・オレンジの大きな文字）。
生成AI任せだと日本語テキストが崩れることがあるため、同じ型を
`reelkit/motion_graphics.py` に文字ごとの透明レイヤー合成で取り込んだ。
「こういうのをどんどん取り込んでいきたい」（あきのり）ので、新しい型を見たら
同じ形でパターン化してここへ追記していく。

- `bounce_lines(out, lines=[...])` — 大きな文字が1行ずつ弾んで登場。
  最終行はアクセント色（`accent_last=False` で無効）。
- `word_switch_icon(out, words=[...], icons=[...])` — 言葉が順に切り替わり、
  アイコン（circle/check/arrow/heart/star/spark/music）が線で描かれる。
  進捗ドット付き。
- `logo_gather(out, words=[...], logo_text=..., sub_text=...)` — 文字が
  中央に集まってロゴ風に静止して終わる。ロゴ文字は既定フォント4
  （Kaisei Decol、エンドページの焼き込み文字に限る既存ルール通り）。
- `motion_graphics_reel(out, lines=..., words=..., logo_text=...)` — 上記
  3シーンの完成形（既定 4+4+4=12秒）。

使い方の要点:

```python
from reelkit import motion_graphics_reel
motion_graphics_reel(
    "out.mp4",
    lines=("まだ知らない私に、", "会いに来て。"),
    words=("考える。", "作る。", "届ける。"),
    icons=("spark", "check", "arrow"),
    logo_text="Nokia Lee", sub_text="ちなみに、全部AIです。",
    theme="kinari_navy_orange", font=1,
    bgm={"source": "music.wav", "volume": 0.35, "fade_out": 0.8},
    cue_sheet_path="cues.json",
)
```

- 配色テーマは `theme` で指定: `kinari_navy_orange`（生成り×紺×オレンジ、
  元ネタの配色）/ `navy_kinari_gold` / `white_ink_sakura` /
  `black_white_lime`。dict で bg/ink/accent/sub を部分上書きもできる。
- フォントは日本語6択（`font` に番号かキー名、既定1）。行・言葉ごとに
  `{"text": ..., "color": ..., "font": ..., "size": ...}` で個別指定できる。
- 効果音は `sfx="auto"` で登場・切替・ロゴ静止に pop/whoosh/chime を自動配置。
  `sfx=[{"at": 秒, "kind": "pop"|"whoosh"|"chime", "volume": 0-1}]` で明示指定、
  `sfx=None` でも明示的な無音トラックは必ず敷く（無音と無音の音声は違う）。
  `cue_sheet()` / `cue_sheet_path` でキューの時刻一覧が取れるので、
  BGM のビートは「入り切る時刻」に合わせる。
- 背景画像に顔がある場合は `bg_path` と `face_box`
  （`face_guard.detect_face_box` の正規化ボックス）を渡す。文字ブロックは
  安全ゾーンへ移り、顔範囲と重ならないことを確認してから描く。
- ナレーション付きは先に `narration.py` で発話秒数を測り、その尺を
  `scene_durations` に渡す（1シーン1文）。尺合わせに動画をスローしない。
- 速さの意味: 登場・切替は速く弾ませ（`stagger` で行間隔）、ロゴの静止は
  ゆっくり余韻を持たせる。一律にしない。

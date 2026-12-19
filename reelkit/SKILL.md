# reelkit — 9:16リール用モーショングラフィックス素材集

37パターンの動きと、生成済み動画へ日本語テロップ・転換・CTA・音楽を
組み込む production レンダラ。私的素材は含まれない。人物・背景・CTAバッジは
ユーザーがプロンプトで生成し（`PROMPTS.md` 参照）、`assets/` に置く。

## セットアップ（Museが実行する手順）

```bash
git clone https://github.com/Nokialee1975/muse-reel-guide.git
cd muse-reel-guide/reelkit
python3 -m pip install Pillow numpy   # ffmpeg と Noto Sans CJK JP も必要
python3 assets/fonts/fetch_fonts.py   # 日本語フォント6書体を取得（各SIL OFL 1.1）
python3 -m unittest discover -s tests -q   # 12件通ることを確認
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
- 日本語フォントは6択（2026-12-19決定）。ttf本体は同梱していないので、
  セットアップで `assets/fonts/fetch_fonts.py` を実行して取得する。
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

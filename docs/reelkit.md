# reelkit 手順書

9:16リール用モーショングラフィックス素材集（37パターン）と、生成済み動画へ
日本語テロップ・転換・CTA・音楽を組み込む production レンダラ。
本体は本リポジトリの `reelkit/` フォルダ。私的素材は含まれない。
人物・背景・CTAバッジはユーザーがプロンプトで生成する。

## Museへの渡し方

> この手順書と `reelkit/SKILL.md` を読んで、私の素材でリールを1本作って。
> 素材は `reelkit/PROMPTS.md` のプロンプトで生成して `reelkit/assets/` に置いて。

## セットアップ

```bash
git clone https://github.com/Nokialee1975/muse-reel-guide.git
cd muse-reel-guide/reelkit
python3 -m pip install Pillow numpy   # ffmpeg と Noto Sans CJK JP も必要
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
- CTAは5秒、暗転1回（0.5秒アウト＋0.5秒イン）、顔に重ねない、不透明度92%。
  黒髪と明るい服の両方にかかる場合は `blend: "auto"`。
- サンプル文言・色は必ずユーザーのものに置き換える。
- パターン仕分け: A12（優先）/ B16（必要時）/ C9（保管）。
  実制作の核P0は box_caption、slide_in_title、chevron_wipe、slide_panel、
  chevron_sweep、triangle_rise（CTA上昇）、end_card。

## シーンの型（8型）

素材生成のシーンプロンプトは `reelkit/PROMPTS.md` の8型から選ぶ：
POV振り向き／近接微動作／自撮り往復／衣装チェンジ遷移／手振りビート同期／
絵コンテ5ショット分割／年代小物1点／感情締め。
勝ち筋は「顔近接＋視線＋髪の動き＋手持ち感＋秒割り」。
画像参照は顔マスター関連のみ（4枚セット＋一番近いセル、セル最後）、
髪型・服装・小物は文章指定でセルから引き継がない、そばかす最小限、9:16。
音は音楽なし・実音のみ。

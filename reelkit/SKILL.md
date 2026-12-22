# reelkit — 9:16リール用モーショングラフィックス素材集

既存37パターン＋モーショングラフィックス17パターン＋表紙の動きと、生成済み動画へ日本語テロップ・転換・CTA・音楽を
組み込む production レンダラ。私的素材は含まれない。人物・背景・CTAバッジは
ユーザーがプロンプトで生成し（`PROMPTS.md` 参照）、`assets/` に置く。

## セットアップ（Museが実行する手順）

```bash
git clone https://github.com/Nokialee1975/muse-reel-guide.git
cd muse-reel-guide/reelkit
python3 -m pip install Pillow numpy   # ffmpeg と Noto Sans CJK JP も必要
python3 assets/fonts/fetch_fonts.py    # 日本語フォント6書体を取得（未取得だとテスト19件がエラーになる）
python3 -m unittest discover -s tests -q   # 全件通ることを確認
```

安全確認対策（2026-12-22）：外部（GitHub等）から取得したコードを直接実行すると
安全確認に引っかかりやすい。ローカルに取り込み済みの版を正とし、更新は
差分確認＋テスト全通過を済ませてから取り込む。実行するのは確認済みの版だけ。
安全確認が出たら、止めて代替で組み立てるのではなく、確認済み版であることを
示して進めるか、ユーザーに一言確認する。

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
- 日本語フォントは6択（2026-12-19決定、`assets/fonts/fetch_fonts.py`で取得）。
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
- 転換（xfade等）の重なり分は尺計算に必ず入れる（2026-12-22、
  クリスマス・エクスプレス フックリールv5の反省）。xfadeは重なった分だけ
  映像タイムラインを縮めるが、ナレーションは縮まらない。セクション尺を
  「発話＋パッド」だけで決めると、文末が次の文に重なって切れて聞こえる
  （v5では4箇所、最大1.75秒重なった）。各セクション尺に、そのセクションで
  始まる転換の重なり分を足して静止画カット等で確保し、完成後に全ての文の
  開始・終了を突き合わせて重なりゼロと文末後の無音を確認してから見せる。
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

## ウェブ収集ノウハウの取り込み（2026-12-21 第1弾）

出典と要点、見送り理由は `docs/motion_graphics_sources_2026-12-21.md`。
新しい型を見つけたら出典をそこへ追記し、同じ形でパターン化する。

追加パターン:

- `mask_rise_lines(out, lines=[...])` — 行がマスクの下からせり上がる。
  bounce_lines の遊びに対して編集的で上品な登場。ぼけが収束する。
- `tracking_in(out, text=..., sub_text=...)` — 字間が広い状態から
  締まって収まるタイトルカード。短い言葉・ロゴ向け。
- `count_up(out, end_value=..., suffix=..., label=...)` — 数字が
  数え上がって止まる。数字は大きく、説明は小さく。
- `hook_title(out, lines=[...])` — 冒頭フック。1フレーム目から文字が
  あり、予備動作で沈んでからパンチズームで寄って止まる。

原則（出典は上記メモ）:

- イージングは用途で選ぶ。登場=`enter`（速く入って収まる）、
  退出=`exit`（加速して去る）、画面内移動=`move`、遊び=`pop`/`bounce`、
  等速=`linear` はループ専用。`get_easing` は名前・関数・
  cubic-bezier 4数値を受け付ける（Material の standard 等も名前あり）。
  既存パターンも `easing=` で差し替えられる。
- 文字は「どう止まるか」が本番。静止状態を先に完成させ、登場は短く、
  残りは読む時間にする。保持秒数の目安は `reading_hold_seconds(全文)`。
  動き続ける文字は読みにくい（登場→静止→退出）。
- stagger は行0.08〜0.15秒／言葉0.04〜0.08秒／文字0.02〜0.04秒が目安で、
  群全体は約0.8秒で頭打ち（`stagger_delay`）。全部同時は平らに見える。
  逆に reveal の系統は1作品に1つ、多くて2つ。混ぜすぎが素人っぽさになる。
- 余白が文字を強くする。画面いっぱいに並べず、重要な言葉だけを動かす。
  動きは意味に合わせる（上がる言葉は上へ、広がる言葉は字間を広げる）。
- フックは最初の2〜3秒。1フレーム目から文字、すぐ動く、ロゴや挨拶を
  前に置かない。無音でも伝わる形にして、音は喜ばせる側に回す。
- 重要な文字・ロゴはプラットフォームUIの安全ゾーン内
  （`platform_safe_zone`、Reels 目安は上14%・下35%・左右6%を空ける。
  1080×1920では x65〜1015・y269〜1248。Meta広告ガイド由来の数値）。
  **安全域は顔回避より優先する**（2026-12-21本人指示）。両方満たせない
  場合は安全域を守り、顔に少し被る方を選ぶ。右下のアクション列
  （いいね・コメント・シェア）は6%より内側まで来るので、下半分の
  文字は右端をさらに空ける（目安 x≦880）。年表示・アイコン・ロゴも
  同じ安全域内。完成前に全シーン静止画へ危険ゾーン（上・右列・下）を
  赤く重ねて自動点検し、文字が入っていたら配置を直してから出す。
  透明PNGオーバーレイを最上位レイヤーに置いて合わせるのが定石
  （出典: blablascribe.ai / reelxo.tech のReels安全域ガイド、2026-12-21確認）。
- テロップ文字はあざといぐらいでかく（2026-12-21本人指示）。
  1080×1920で本文64pxは小さい。安全域の幅（x65〜880）いっぱいまで
  使って1行を大きく、キーワードはさらに大きくする。行数が増えるなら
  文字を小さくする前に文を短く分ける。
  コントラストは `contrast_ratio` で確認（大きな文字でも3以上目安）。
- 音は動きのピークに合わせる。whoosh は切替の少し前に始めて尾を合わせ、
  impact は着地フレーム、riser は出現前に育てて出現で止める。
  1転換に効果音は1つ。カットや「入り切る時刻」は `beat_grid(bpm, 尺)`
  のビートに置く。ナレーション中は音楽を下げる（先にナレーション、
  の既存ルールとセット）。
- 重さで動きを変える。軽いものは速く弾み、重いものはゆっくりで
  弾みも小さい。全部が同じフレームで止まらない（付随要素は
  少し遅れて収まる）。

## ウェブ収集ノウハウの取り込み（2026-12-21 第2弾）

出典と要点、見送り理由は `docs/motion_graphics_sources_2026-12-21.md`
の第2弾の節。

追加パターン:

- `keyword_caption(out, text=..., keywords=[...])` — 発話に合わせて
  言葉を追い、キーワードだけ色・大きさ・下線で強調する。
  形式は `style`: karaoke（未読は薄く今の言葉が濃い）/ pop（話すのに
  合わせて現れる）/ highlight（全文読めてキーワードが色づいて残る）。
  ナレーション付きは narration.py の plan から
  `caption_tokens_from_narration_scene(scene, keywords)` でトークンを
  作って渡す（1シーン1文のまま、文の内側を言葉単位で追う）。
  時刻は文字数比例の推定で、単語タイミングが取れたら
  `{"text","keyword","at","dur"}` で明示する。
- `exit_lines(out, lines=[...], style=...)` — 静止して読ませた行が
  標準化した退出の型で去る。型は `EXIT_STYLES`（fade / rise_out /
  sink_out / mask_sink / slide_left / slide_right / scale_down /
  blur_out / zoom_through）。
- `scene_handoff(out, lines_a, lines_b, style=...)` — 前シーンの退出と
  次シーンの登場を重ねて受け渡す（rise / slide_left / zoom / fade_blur）。
- bounce_lines / mask_rise_lines / keyword_caption にも
  `exit_style=` で同じ退出を付けられる。

原則（出典は上記メモ）:

- 静止した字幕は話すより速く読み終わって飾りになる。言葉単位で
  追わせると読む速さが話す速さにそろい、無音でもリズムが伝わる。
  強調は1文に1〜2語、名詞と数字。全部強調すると何も強調していない。
  `caption_emphasis_check()` で点検する（強調は全文の40%以下）。
- 動かすのはキーワードだけ、周りの言葉は止める。弾みは0.25秒ほどで
  止まった強調色が本番。文字は1フレームほど先に出すと自然で、
  最後の言葉は音が終わっても短く保持する。
- 退出は登場の0.6〜0.8倍の速さ（`exit_duration`、既定0.7倍）で、
  加速して去る。登場の曲線を退出に使わない。退出は「去った」確認
  だけなので、登場と同じ速さだと粘って見える。
- シーンの継ぎ目は、前シーンの退出が次シーンの登場を決める。
  軸・方向・速度をそろえ、次の要素は前の退出が3〜5割進んだ所で
  入れる（`scene_handoff` の overlap、既定0.4）。静止→静止の
  継ぎ目は勢いが死ぬ。支配的な方向は1作品に1つ、変えるのは
  意味がある時だけ（reveal 系統1〜2つの既存ルールと同じ考え方）。

## ウェブ収集ノウハウの取り込み（2026-12-21 第3弾）

出典と要点、見送り理由は `docs/motion_graphics_sources_2026-12-21.md`
の第3弾の節。

土台の追加:

- `plan_scene_timing(text_or_lines, entrance=..., exit_style=...)` —
  登場→静止→退出の配分を自動計算する全パターン共通の尺設計。
  登場は0.25〜0.5秒の目安に収め、退出は登場以下（既定0.7倍）、
  静止は文字量からの読書目安で確保する。登場・退出時間は読書時間に
  含めない。stagger がある場合は最後の要素が入り切ってから静止を
  数える。尺が固定（ナレーションのシーン尺など）の場合は静止が
  読書目安に足りるか点検して warnings に残す（尺は変えない。
  動画をスローして合わせない既存ルール通り）。発話秒数を渡すと
  前0.2秒・後0.35秒パッドでシーン尺を作る。
- bounce_lines / mask_rise_lines / hook_title は duration 省略時に
  この配分で尺を決める。exit_lines の exit_at、scene_handoff の
  switch_at 省略時も静止＝読書目安から決める。
- `caption_safe_placement(size, box_w, box_h, face_box=...)` —
  Reels安全ゾーン（上14%・下35%・左右各6%を空ける）の内側で、
  キャプション箱の中心を画面上から約62.5%に置く。箱が大きい場合は
  安全帯の下端を優先する。face_box があれば顔ガードと両方満たす
  位置へずらす。
- production の box_caption は既定で安全ゾーン配置
  （anchor="safe_caption"、最大2行目安、超えたら警告）。
  レシピに `"face_box": [x0,y0,x1,y1]`（正規化、face_guard の
  検出結果）を渡すと顔を避ける。`"timing": "auto"` で
  plan_scene_timing の配分（登場0.25〜0.5秒・退出は登場以下・
  静止は読書目安）になり、尺指定済みなら不足を点検する。
  従来配置が要る場合は anchor に lower / upper / center を明示する。

原則（出典は上記メモ）:

- 視覚変化は意味の切れ目に合わせる。数秒ごとに切る・動かす作法は
  目安にすぎず、速いカット自体を目標化しない。切り替え時刻は
  固定間隔ではなく、読めたか・話の切れ目かで決める
  （「速さは意味を持たせる」既存ルールと同じ）。
- キャプションは安全帯の下寄り・最大2行。長ければ文を分けて
  シーンを分ける（1シーン1文の既存ルールとセット）。

## ウェブ収集ノウハウの取り込み（2026-12-21 第4弾）

出典と要点、見送り理由は `docs/motion_graphics_sources_2026-12-21.md`
の第4弾の節。

追加パターン:

- `annotation_marks(out, lines=[...], mark=...)` — 注釈マーク
  （underline / circle / arrow / check）が手書き風に描かれて要点を指す。
  文字は静止し、マークだけが0.3〜0.6秒で描かれて保持される。
  注釈色はテーマ accent の1色だけ。30秒に3〜4個まで、意味の切れ目に
  1つずつ。写真の上では bg_path＋face_box で顔を避ける。
- `photo_drift(out, photo_path=..., direction=...)` — 写真を小さく
  寄る／引く／流す（Ken Burns型）。zoom は1.08〜1.15目安（顔は
  115%まで）、pan は画面幅の3〜8%目安、ease-in-out で両端を柔らかく。
  方向は意味に合わせ被写体へ寄る。連続する写真は `drift_direction(i)`
  で同じ動きを繰り返さない。縦横比は決して伸ばさず、合わない写真は
  fit="blur_pad"（ぼかした拡大コピーで余白を埋める）。
  `photo_drift_plan` で素材解像度の余裕を事前に点検する。
  lines を渡すと安全ゾーン配置＋顔ガードのキャプションが重なる。
- `seamless_loop(out, lines=[...], style=...)` — 終わりが始まりに
  つながるループ。文字は静止して読み続けられ、図形だけが周期運動する
  （orbit / wrap / pulse / morph）。先頭フレームを末尾に重複させない
  （重複は引っかかりになる）。音も継ぎ目で切れるので既定は効果音なし＋
  明示的無音トラック、BGM は fade_out=0 で周期に合う曲を選ぶ。
  `seam_difference` で先頭・末尾フレームの差を測れる。
- `cover_frame(out, lines=[...], photo_path=...)` — 表紙画像。
  顔と文字は中央3:4帯（グリッド切り取り）と Reels 安全ゾーンの
  両方に収める。文字は2行・16文字目安で大きく（`cover_text_check`）、
  アクセント帯は1本。動画の1フレーム目と同じ絵柄・同じ約束にする。
  収まらなければ顔に被せるより文字を縮める。

音の設計:

- bgm dict に `"voice_windows": [(開始, 終了), ...]` と
  `"duck_db": 15` を渡すと、声の区間だけ音楽を下げる
  （目安12〜18dB、ナレーション plan の発話区間を渡す）。
  `"normalize": True` で -14 LUFS / -1 dBTP 目安へ寄せる。
  層の目安は `mix_levels()`。声の下に歌詞入りの曲を置かない。
- `silence_before_payoff(cues, payoff_at, gap=0.35)` — 山場直前の
  効果音を取り除いて意図的な無音を作る。無音は明示的な無音トラックの
  上で作る（音声トラック自体は消さない既存ルール通り）。

## ウェブ収集ノウハウの取り込み（2026-12-21 第5弾）

出典と要点、見送り理由は `docs/motion_graphics_sources_2026-12-21.md`
の第5弾の節。第4弾の候補2件（注釈のproduction接続、ループの
エンドページ接続）を実装した。

productionレシピへの接続:

- オーバーレイ `{"type": "annotation", "mark": "circle",
  "target": [x0,y0,x1,y1], "start": 秒, "duration": 秒,
  "draw_duration": 0.45}` — 注釈マーク（underline / circle / arrow /
  check）が対象矩形（正規化）へ手書き風に描かれる。対象は静止し、
  マークだけが描かれて保持され、最後に薄れて消える
  （`fade_duration` 既定0.25秒）。`color` 省略時はオレンジ1色。
  `face_box` を渡すと対象が顔範囲と重なる場合に警告し、対象が
  Reels安全ゾーン外でも警告する。描画の完了時刻が言葉・ビートに
  来るよう start を置く（ビート点検も完了時刻で見る）。
- `annotation_plan_check(recipe)` / `annotation_timing_check(marks)` —
  注釈の置き方の点検。描画0.3〜0.8秒、描き終わってから保持0.5秒以上、
  同時に複数を競わせない、30秒に3〜4個まで、注釈色は1色。
  render_recipe のレポート warnings に自動で入る。
- セグメント `{"type": "loop_end_card", "duration": 4.0,
  "title": "Nokia Lee", "subtitle": "...", "handle": "@nokia_lee_",
  "loop_period": 4.0, "loop_style": "orbit"}` — ループする
  エンドページ。ロゴ（フォント4）・一言・ハンドルは静止して読め、
  周りの図形だけが周期運動する（orbit / wrap / pulse / morph）。
  尺がループ周期で割り切れないと継ぎ目で跳ねるので警告する。
  単体クリップは `looping_end_page(out, ...)`（カタログ58）。

原則（出典は上記メモ）:

- 注釈は1ショットに1つの仕事。描画は言葉・ビート・カットの切れ目に
  合わせ、描き終わりがその言葉の言い終わりより前（句読点のように
  閉じる）。対象が動くショットではマークが置いていかれるので、
  静止した対象か、対象と一緒に動く場合だけ使う。
- 終わりは2つ目のフック。静止ロゴ＋暗転で止めず、最後の絵が
  最初の絵へ戻る形にする。最後の言葉が最初の言葉へ戻る
  コールバックにすると、継ぎ目が意味でも閉じる。終わりの仕事は
  1つに絞る（ループ・フォロー誘導・次回予告を全部やらない）。
  ループは視聴体験の設計で、再生回数の小細工ではない。

## ウェブ収集ノウハウの取り込み（2026-12-21 第6弾）

出典と要点、見送り理由は `docs/motion_graphics_sources_2026-12-21.md`
の第6弾の節。第5弾の候補2件（注釈対象の実配置取得、loop_end_card の
既定への寄せ方）を実装し、章プログレスを追加した。

注釈の対象を実配置から取る:

- annotation オーバーレイは `target`（正規化矩形）の代わりに
  `target_from` で、同じセグメント内の先行する box_caption /
  slide_in_title の実配置から対象を取れる。指定は `"previous"` /
  番号 / `{"type": "box_caption"}`（直近のその型）/
  `{"index": n}`。`target_text: "218セル"` で部分文字列だけ、
  `target_part: "text"|"box"|"line"`（既定 text）と
  `target_line`、`target_pad`（ピクセル）も使える。折り返しで
  キーワードが割れても断片の和集合を対象にする。
- `overlay_layout(size, overlay)` で実配置（箱・文字・行ごとの矩形、
  ピクセル）が取れ、`annotation_target_from_layout(layout, size,
  text=...)` で正規化矩形へ直せる。対象は静止した文字なので
  マークが置いていかれない。動く対象への追跡は見送りのまま。

エンドカードの統一（既定は変えていない）:

- end_card セグメントに `"style": "loop"` を付けると
  loop_end_card と同じ描画になる。レシピ全体で寄せたい場合は
  top-level の `"end_card_style": "loop"`。既定は従来通り static で、
  既存レシピの絵は変わらない。影響範囲は明示したレシピだけ。
- `end_card_plan_check(recipe)` で点検する。エンドカードは1枚・
  最後・一言が読める尺。loop に暗転や CTA 上昇を重ねると警告する
  （継ぎ目と「終わりの仕事は1つ」の両方が壊れる。CTA は既存ルール
  通り5秒・暗転1回・不透明度92%で、ループとは別に設計する）。
  暗転・CTA の警告は render_recipe のレポートにも自動で入る。

章プログレス（新パターン、カタログ59）:

- オーバーレイ `{"type": "progress_segments",
  "chapters": [{"label": "顔", "duration": 3}, ...], "label": true}` —
  章ごとに分かれた進捗バー。全体時刻に対する割合で等速に進む
  （進捗は事実なのでイージングで嘘をつけない）。セグメントを
  またいで同じ chapters を置く。配置は安全ゾーン上端のすぐ内側で、
  プレイヤー操作部やキャプション帯には置かない。`face_box` を
  渡すと顔重なりを警告する。単体クリップは `progress_segments(out)`。
- chapters は `until`（割合、最後は1）/ `duration`（重み）/
  ラベル文字列の列（等分）。`progress_plan_check` で点検する
  （章2〜5個、ラベル8文字まで、1章1.5秒以上目安）。
- 原則: 進捗バーは手順・章があることを伝える情報であって装飾では
  ない。章が無い作品には入れない。保持率が上がる根拠は確認できて
  いないので、入れるかどうかは自分の投稿で比べる。

## ウェブ収集ノウハウの取り込み（2026-12-21 第7弾）

出典と要点、見送り理由は `docs/motion_graphics_sources_2026-12-21.md`
の第7弾の節。第6弾の候補2件（章の自動生成、注釈対象を
keyword_caption のキーワード位置へ広げる）を実装し、
名前・出典の札 lower_third を追加した。

章プログレスの自動生成:

- セグメントに `"chapter": "顔"` の印を置くとそこが章の始まりに
  なり、印の無い後続セグメントは同じ章へ入る。印がどこにも
  無ければ各セグメントを章とし、隣り合う同名ラベルはまとめる。
  エンドカードは印が無くても「終わり」として分ける。
  ラベルは chapter / label / title / 先頭テロップから8文字まで。
- オーバーレイは `"chapters": "auto"`（または
  `"chapters_from_segments": true`）で自動生成になる。
  境界は転換の重なりを差し引いた全体時刻で測る。
  `"include_end_card": false` ならエンドカードを章にせず、
  最後の章が終わりまで伸びる。
- レシピ全体に `"progress_segments": {"label": true}` と書くと、
  全セグメントへ同じバーを自動配置する（既にバーがある
  セグメントと `"progress_segments": false` のセグメントは除く）。
  既定は無効のまま。手順・章がある作品でだけ opt-in する。
- `chapters_from_segments(segments)` で生成結果だけも取れる。

keyword_caption の production 接続と注釈同期:

- オーバーレイ `{"type": "keyword_caption", "text": "...",
  "keywords": ["218セル"], "style": "highlight", "start": 0,
  "duration": 3.0}` — 言葉単位キャプションを production でも使う。
  `tokens` 明示や `narration_scene`（narration.py の plan の
  1シーン）でも受け付ける。配置は安全ゾーン内・中心約62.5%で、
  `face_box` があれば顔ガードと両立させる。強調は1文1〜2語の
  点検が入る。形式は karaoke / pop / highlight。
- 注釈の `target_from` は keyword_caption / lower_third も
  参照先にできる。`target_part: "keyword"` でキーワードの
  実配置矩形を直接指し、`target_text` と `target_occurrence` で
  対象を選べる。
- `target_from: {"type": "keyword_caption", "sync": true}`
  （または `sync_to_keyword: true`）で、注釈の描画完了が
  キーワードの発話開始に合うよう start を自動で置く。
  start を明示した場合はそちらを優先する。原則は
  「注釈は声が名指す言葉の瞬間に合わせる」。

名前・出典の札 lower_third（新パターン、カタログ60）:

- オーバーレイ `{"type": "lower_third", "name": "ノキア・リー",
  "sub": "AIキャラクター", "start": 0.2, "duration": 2.4}` —
  左のアクセント帯＋名前＋肩書き／出典。安全ゾーン下寄り・
  左寄せで、`face_box` があれば顔を避ける。左から入り、
  静止して読ませ、薄れて去る。単体クリップは
  `lower_third(out, name=..., sub=...)`、`lower_third_check` で点検。
- 原則: 誰／どこから、だけが札の仕事。本文テロップと混ぜない。
  同じ位置・同じ入り方を繰り返すと札の意味を覚えてもらえる。

## ウェブ収集ノウハウの取り込み（2026-12-21 第8弾）

出典と要点、見送り理由は `docs/motion_graphics_sources_2026-12-21.md`
の第8弾の節。第7弾の候補2件（章タイトル札の自動表示、
keyword_caption のキーワード時刻への効果音キュー）を実装した。

章タイトル札（新パターン、カタログ61）:

- top-level の `"chapter_titles": true`（または dict）か、
  progress_segments の `"titles": true` で、章の印
  （`"chapter": "顔"`）に合わせて章の先頭セグメントへ札を
  自動配置する。番号・総数・ラベルは章バーと同じ
  chapters_from_segments から取るので、バーと札が同じ話をする。
  補助行はセグメントの `"chapter_sub"`、題字の上書きは
  `"chapter_title_text"`。エンドカードの章には既定で出さない
  （エンドページ自体が題字）。セグメント単位の無効化は
  `"chapter_title": false`。既定は無効のまま。
- オーバーレイ `{"type": "chapter_title", "title": "顔を直す",
  "number": 1, "total": 3, "sub": "..."}` でも手で置ける。
  配置は安全ゾーン内・左寄せ・画面上から約19%（バー併用時は
  ラベル札と重ならないよう自動で少し下げる）。face_box が
  あれば顔を避ける。単体クリップは `chapter_title(out, ...)`、
  `chapter_title_check` で点検。
- 原則: 見出しは構造（Part 2）ではなく内容（何をする章か）を
  書く。同じ位置・同じ入り方を全章で繰り返し、番号と言葉だけ
  変える。札の仕事は「今どの部分か」だけで、本文テロップや
  名前札（lower_third）と混ぜない。

キーワード効果音キュー:

- top-level の `"sfx": "auto"` で、全 keyword_caption の
  キーワード時刻へ pop を自動配置する。オーバーレイ側の
  `"sfx": true` / 種類名 / `{"kind", "volume", "lead", "min_gap"}`
  でも個別に有効化でき、`"sfx": false` でそのキャプションだけ
  無効にできる。明示キューは `"sfx": [{"at": 秒, "kind": ...}]`
  か dict の `cues` で置き、明示と0.15秒以内で重なる自動
  キューは落とす（1転換に効果音1つ）。既定は無効。
- `keyword_sfx_cues(tokens, offset=...)` /
  `sfx_cues_from_recipe(recipe, starts)` でキューだけも取れ、
  render のレポートに `sfx_cues` として残る。
  `sfx_plan_check` で点検する（個数の目安、間隔0.35秒以上、
  volume 0.35以下）。合成は `synth_sfx_wav`。
- 原則: 効果音は見える変化にだけ置く。全単語に pop を付けると
  時計の針のような音になるので、鳴らすのはキーワード
  （1文1〜2語の既存ルールがそのまま個数上限になる）だけ。
  声より小さく（既定 volume 0.16）、開始は動きの1〜3フレーム前
  （既定0.04秒先行、ピークを動きに合わせる）。無音区間も
  明示的な音声トラックの上で作る既存ルール通り。

## ウェブ収集ノウハウの取り込み（2026-12-21 第9弾）

出典と要点、見送り理由は `docs/motion_graphics_sources_2026-12-21.md`
の第9弾の節。第8弾の候補2件（章札の登場に合わせた明示キューの
作例、転換whooshのproduction転換への接続）を実装した。

転換whoosh:

- 転換に `"sfx": true` / 種類名 / `{"kind", "volume", "peak",
  "length"}` を付けると、その転換に効果音が付く。全体で付ける
  場合は top-level の `"transition_sfx": {...}` か sfx dict の
  `"transitions"`。転換ごとの `"sfx": false` が全体指定より優先。
  既定は無効で、`"sfx": "auto"` だけでは転換は鳴らない
  （全カットに付けると耳が疲れる。意味のある転換だけ opt-in）。
- whooshは開始ではなくピークを合わせる。既定はワイプ中央
  （apex、`peak: "midpoint"`）にピークを置き、長さは転換尺に
  寄せて0.3〜0.9秒、接近が長い非対称形（peak_ratio 0.62）。
  `peak: "end"` は次場面が現れ切る時刻、`"start"` は動き始め。
  impact指定時は立ち上がりをその時刻に合わせる。
  音量既定0.22（声・音楽の下）。連続する転換は音量を少し
  ずらして同じ音の繰り返しにしない。
- `transition_sfx_cues(recipe, starts)` でキューだけも取れる。
  合成側は cue の `length` / `peak_ratio` を受ける。

章札の登場音と統合:

- 章タイトル札（手書き・自動配置とも）に `"sfx": true` / 種類名 /
  dict を付けると、登場が入り切る時刻に小さいpop（既定
  volume 0.14）が付く。top-level
  `"chapter_titles": {"sfx": {...}}` で自動配置の全札に付く。
- `chapter_title_sfx_cues(recipe, starts)` でキューだけも取れる。
- `sfx_cues_from_recipe` の優先順位は明示＞転換＞章札＞
  キーワード。ピーク同士が0.35秒未満の近い下位キューは落とす
  （1転換に効果音1つ、キーワードpopと転換whooshを重ねない）。
- 作例は `examples/recipe_chapter_transition_sfx.json`
  （章札pop＋転換whoosh＋キーワードpop＋明示chime、素材不要の
  solid構成。そのまま render して音の置き方を確認できる）。

原則（出典は上記メモ）:

- whooshは動きそのものの音なので、速く動く画（ワイプ・スライド・
  ズーム）にだけ付ける。静止→静止の継ぎ目や緩い転換には付けない。
- 音のピークを画の変化に合わせ、開始はその前に置く。
  「入り切る時刻をビートに合わせる」既存ルールと同じ考え方で、
  転換の完了時刻に合わせたい場合は peak: "end" を使う。

## ウェブ収集ノウハウの取り込み（2026-12-21 第10弾）

出典と要点、見送り理由は `docs/motion_graphics_sources_2026-12-21.md`
の第10弾の節。第9弾の候補2件（whooshピークのビート点検、
転換の種類ごとの既定値）を実装した。

転換の種類ごとのwhoosh既定（`TRANSITION_SFX_DEFAULTS`）:

- chevron_wipe: 長さは転換尺そのまま（0.35〜0.9秒）、volume 0.22、
  peak_ratio 0.62。画面全体を覆う幕なので中程度のエネルギー。
- slide_panel: 長さは転換尺の0.8倍（0.3〜0.7秒）、volume 0.17、
  peak_ratio 0.55。パネルが入って抜ける柔らかいswipe寄りで、
  ピークはパネルが画面を覆う中央に置く。
- chevron_sweep: 長さは転換尺の0.9倍（0.3〜0.8秒）、volume 0.20、
  peak_ratio 0.58。横へ速く流れる帯なのでやや短く。
- 明示指定（全体・転換ごとの volume / length / peak_ratio）が
  常に優先する。音は画のエネルギーに合わせ、静かな画に強い
  impactを付けない。

ピークのビート点検と吸着:

- `transition_beat_check(recipe)` — whooshのピークがビートに
  乗っているか点検する。bpmは music.bpm / beat_offset か、
  音楽素材が無い場合の top-level `"beat": {"bpm": 120,
  "offset": 0}`。ずれが0.06秒（30fpsで約2フレーム）を超えたら、
  寄せる量と直し方を警告する。完了時刻がビートに乗っている
  場合は peak: "end" を提案する（転換完了時刻のビート点検と
  音のピークを同じ話にする）。renderのレポート warnings に
  自動で入り、beat_alignment にも `transitionN_sfx_peak` が並ぶ。
- `"snap_to_beat": true`（transition_sfx 全体か転換ごと）で、
  ピークを最寄りビートへ寄せる。寄せ幅は既定0.1秒まで
  （`max_snap` で変更可）。それ以上は画のピークと離れるので
  寄せず、警告で転換自体の移動を促す。寄せた量はキューの
  `beat_snap_sec` に残る。
- `beat_offset_seconds(when, bpm, offset)` で符号付きのずれが
  取れる（カットを1〜2フレーム前に置く勢いの付け方も判断できる）。
- 原則: 強いビートだけ強調し、全ビート・全カットに音を付けない。
  点検と吸着は音を増やす仕組みではなく、置いた音のピークを
  画と音楽の両方に合わせるためのもの。作例は
  `examples/recipe_transition_beat_sfx.json`。

## ウェブ収集ノウハウの取り込み（2026-12-21 第11弾）

出典と要点、見送り理由は `docs/motion_graphics_sources_2026-12-21.md`
の第11弾の節。第10弾の候補2件（popピークのビート点検、
slide_panel方向別のwhoosh既定）を実装し、動き密度レポートを足した。

popのビート報告（キーワードは発話が正）:

- `sfx_beat_report(recipe)` — 転換whoosh・キーワードpop・章札pop・
  明示キューの全ピークについて、ビートずれ（符号付き）・
  乗っているか・動かせるか・扱いの提案を返す。renderの
  レポート `sfx_beat_report` にも残る（bpmがある時だけ）。
- キーワードpopは発話時刻が正なので、ビートへ吸着して
  発話からずらさない。ずれていても警告にせず、寄せるなら
  音楽のbeat_offset/BPM側か発話前の間（パッド）で調整する
  提案だけ返す。尺はナレーション・読書時間で決まる既存
  ルール通りで、音の点検が発話を動かすことはない。
- `pop_beat_check(recipe)` — 章札popだけ警告する。札の
  入り切りはstart/entranceの小さな調整で寄せられるためで、
  章の開始意味は動かさない範囲に留める。renderのwarningsに
  自動で入る。

slide_panel方向別のwhoosh既定（`SLIDE_PANEL_SFX_DEFAULTS`）:

- 横（from_left/from_right）: 長さは転換尺の0.8倍（0.3〜0.7秒）、
  volume 0.17、peak_ratio 0.55。柔らかいswipe寄り。
- 縦（from_top/from_bottom）: 長さは転換尺の1.05倍（0.35〜0.85秒）、
  volume 0.19、peak_ratio 0.58。9:16では縦移動の距離が長く
  同じ尺でも速く・大きく感じるため、少し長く・大きくする。
- `transition_sfx_defaults(transition)` / `slide_panel_axis(direction)`
  で既定だけも取れる。キューには direction / axis が残る。
  明示指定が常に優先する。作例は
  `examples/recipe_pop_beat_slide_panel.json`。

動き密度レポート:

- `motion_density_report(recipe)` — 転換・章札・キーワード強調・
  注釈・名前札の入り切りを主な動きとして数え、密度
  （秒/動き）・最長/最短間隔・最後の15%の動き数を返す。
  renderのレポート `motion_density` にも残る。警告にはしない。
- 原則: 主な動きは1.5〜2.5秒に1つが目安で、reveal→hold→reveal。
  holdなしにrevealを3つ続けない。最後の15%は動きを減らす。
  ただし意味の切れ目が正で、密度合わせに動きを増やさない
  （視覚変化は意味の切れ目、の既存ルールが優先）。

## ウェブ収集ノウハウの取り込み（2026-12-21 第12弾）

出典と要点、見送り理由は `docs/motion_graphics_sources_2026-12-21.md`
の第12弾の節。第11弾の候補2件（動き密度の極端な連鎖だけ警告、
縦slide_panelのピッチ方向分け）を実装した。

holdなしrevealの連鎖だけ警告:

- `motion_density_report` が、同じ意味の切れ目で重なる入り切り
  （0.35秒以内。章札＋転換＋キャプション等）を1つの主な動きに
  束ねた `primary_moves` と、主な動きが0.6秒未満の間隔で3つ
  以上続く `crowded_chains` を返す。
- `motion_density_check(recipe)` はその連鎖だけを警告し、
  renderのwarningsにも自動で入る。密度そのもの・単発の短い
  間隔・終わり側の動き数は警告にしない（意味の切れ目が正で、
  密度合わせに動きを増減させない既存ルール通り）。
- 根拠: holdは入り切ってから次の登場が始まるまでの分で、
  目安は登場の1.2倍以上。間隔0.6秒未満ではholdが0.25秒程度
  以下になり、読む前に次の発見が来る。直し方は全体を遅くする
  ことではなく、発見を分けるか、どれか1つの前にholdを置く。

縦slide_panelのピッチ方向分け:

- from_bottom（パネルが上へ動く）は上昇、from_top（下へ動く）は
  下降のグライドが既定で付く（`slide_panel_pitch_glide`、
  ±8半音）。横は中立のまま。明示指定
  `"pitch_glide_semitones"` が優先し、0で無効化できる。
  明示キューにも同じフィールドで付けられる。
- 合成はパンではなく明るさ（スペクトルの重心）のグライド。
  パンはモノラル・スマホの小さいスピーカーで消えるが、
  明るさの上下はモノラルでも残る。音量は変えず、声・音楽の
  下に置く既存ルール通り。作例は
  `examples/recipe_motion_density_pitch.json`。

## ウェブ収集ノウハウの取り込み（2026-12-21 第13弾）

出典と要点、見送り理由は `docs/motion_graphics_sources_2026-12-21.md`
の第13弾の節。第12弾の候補2件（hold候補の提案、chevron系への
明るさグライドの拡大）を実装した。

hold候補の提案:

- `motion_hold_suggestions(recipe)` — holdなし連鎖が出た時、
  連鎖内の主な動きの境界ごとに「どの動きの前に、何秒のholdを、
  どう置くか」の候補を順位付きで返す。候補時刻は前の動きが
  入り切った時刻で、追加量は次の登場開始までの静止が0.5秒
  以上になる分（0.05秒刻み）。順位は発見を前後に分ける
  真ん中寄りの境界が上位。
- 発話に縛られた動き（keyword_caption）の前は最下位で、
  「発話は動かさない。文の前の間を伸ばすか、発見を次の文へ
  分ける。尺が固定なら別の動きを1つ減らす／束ねる」と明示する。
  転換の前は転換自体を遅くせず転換前の静止、オーバーレイの
  前はstartをずらす、と置き方を分ける。尺は自動で書き換えない
  （ナレーション・読書時間で決まる既存ルール通り）。
  `motion_density_check` の警告文にも1位候補の時刻と秒数が入る。
  レポートの crowded_chains にも hold_suggestions が残る。

chevron系の明るさグライド:

- `transition_pitch_glide(transition)` — 縦移動の転換だけに
  方向グライドが付く。slide_panel from_bottom +8／from_top -8
  （第12弾）、chevron_wipe up（幕が上へ）+8／down（下へ）-8
  （±6では下降側の明るさ変化が実測で弱かったため同量）。
- 横移動（chevron_sweep右→左、slide_panel横）は中立のまま。
  横は本来パンの軸で、明るさの上下では左右を表せず、上／下や
  接近／離脱を誤って伝える。パンはスマホ・モノラルで消える
  ため、方向は画の矢印（「<」）で示す既存ルール通り。
  明示指定 `"pitch_glide_semitones"` が常に優先し、0で無効化。
  キューには direction / axis が残る。作例は
  `examples/recipe_hold_chevron_pitch.json`。

## ウェブ収集ノウハウの取り込み（2026-12-21 第14弾）

出典と要点、見送り理由は `docs/motion_graphics_sources_2026-12-21.md`
の第14弾の節。第13弾の候補2件（hold候補を手で適用した後の
再点検を1コマンドで回す、明るさグライドを方向を持つ札の登場へ
広げる）を実装した。

再点検の1コマンド化:

- `python3 -m reelkit.production recipe.json --check` —
  レンダリングせずに既存の点検を全部回す。renderの警告に集める
  点検（注釈・効果音・ビート・動き密度）に加え、文字オーバーレイの
  実配置（あふれ・顔・安全ゾーン）、章バーの置き方、エンドカードの
  全点検も回す。警告があれば終了コード1、無ければ0。
  `--report check.json` でJSONも残せる。
- `recipe_check_report(recipe)` で同じ結果が取れる
  （ok / warnings / sfx_cues / sfx_beat_report / motion_density /
  hold_suggestions）。尺やstartは書き換えず、音も動きも増やさない。
  hold候補を手で適用したら、まずこれで再点検してからレンダリング
  する（安い点検を先に、レンダリングは後）。

札の縦入りと明るさグライド:

- chapter_title / lower_third オーバーレイに
  `"entrance_direction": "from_bottom"`（下から上へ）/
  `"from_top"`（上から下へ）/ `"from_right"` を指定できる。
  既定は従来通り `"from_left"` で、既存レシピの絵は変わらない。
  縦入りは短い距離（画面高の16%）で寄せる。単体クリップ
  `chapter_title(...)` / `lower_third(...)` も同じ引数を持つ。
  自動配置の章札は `"chapter_titles": {"entrance_direction":
  "from_bottom", "sfx": true}` のように全体で指定できる。
  同じ位置・同じ入り方を繰り返す既存ルール通り、方向は札の種類
  ごとにそろえる（章ごとに変えない）。
- 縦入りの札に `"sfx": true` を付けると、種類の指定が無ければ
  短く小さいwhoosh（volume 0.12、ピークは入り切る時刻＝札が
  止まるフレーム）になり、移動方向へ明るさグライドが付く
  （from_bottom +6半音 / from_top -6半音、`card_pitch_glide`）。
  横入りは従来通りpop・volume 0.14で、明るさの上下は付けない
  （横はパンの軸で、明るさでは左右を表せない第13弾のルール通り）。
  明示指定（kind / volume / length / pitch_glide_semitones）が
  常に優先し、0でグライドを無効化できる。pop指定時はグライドを
  付けない。`card_sfx_cues` / `chapter_title_sfx_cues` /
  `lower_third_sfx_cues` でキューだけも取れる。効果音の優先順位は
  明示＞転換＞章札＞名前札＞キーワード。
- 原則: 大きい動きほど音を稼ぐ。札は転換より小さい動きなので
  音も転換（volume 0.17〜0.22・グライド±8半音）より小さく・短く
  する。小さい要素に大きい音を付けると、どれも重みを持たない。
  作例は `examples/recipe_recheck_card_glide.json`
  （`--check` で警告なしを確認できる）。

## ウェブ収集ノウハウの取り込み（2026-12-21 第15弾）

出典と要点、見送り理由は `docs/motion_graphics_sources_2026-12-21.md`
の第15弾の節。第14弾の候補2件（再点検レポート同士の差分、
札の退出方向に合わせた柔らかいswish）を実装した。

再点検の差分:

- `recipe_check_diff(before, after)` — 直す前と直した後の
  recipe_check_report を比べ、警告を「直った（fixed）／残った
  （remaining）／新たに出た（new_regressions）」に分ける。
  警告の同一性は数字を伏せた指紋で見るので、hold候補を適用して
  時刻や秒数がずれただけの警告を「直った＋新たに出た」と
  誤って数えない。尺・効果音数・主な動き数・連鎖数・hold候補数の
  増減も metrics に残る。
- `verified` は直した後が警告なしで、新たな警告も出ていない時
  だけ True。警告が減っていても残っていれば verified にはしない
  （直した所が通ったことと、全体が通ったことは別）。
- CLI は直す前に `--check --report before.json` で残し、直した後に
  `--check --compare before.json` とすると report の `diff` に
  差分が入る。同じ手順・同じ点検で前後を比べるのが前提で、
  点検は検証であって批評ではない（最後はフレームを目で見る）。

札の退出swish:

- chapter_title / lower_third オーバーレイに
  `"exit_direction": "to_bottom"`（下へ）/ `"to_top"`（上へ）/
  `"to_left"` / `"to_right"` を指定すると、登場より短く
  （`exit_duration` 明示が正、既定は登場の0.7倍目安）・小さい
  距離（縦は画面高12%、横は画面幅55%）で加速して滑って去る。
  既定は従来通り `"fade"`（薄れて去るだけ）で、既存レシピの
  絵は変わらない。単体クリップ `chapter_title(...)` /
  `lower_third(...)` も同じ引数を持つ。自動配置の章札は
  `"chapter_titles": {"exit_direction": "to_bottom",
  "exit_sfx": true}` のように全体で指定できる。
- `"exit_sfx": true` / 種類名 / dict を付けた札だけ、登場より
  小さく・短い swish（whoosh合成、volume 0.08、長さ0.22〜0.38秒）
  が付く。ピークは加速して去る動きの後半（退出開始＋退出尺の
  65%）で、尾が次の場面へ長くはみ出さない。方向の指定が
  無ければ入ってきた側へ戻る（from_bottom→to_bottom等）ので、
  音だけ付けて画が薄れるだけ、という食い違いは作らない。
  縦退出だけ移動方向へ明るさグライド（to_top +4半音 /
  to_bottom -4半音、`card_exit_pitch_glide`。登場の±6より小さい）。
  横退出は明るさの上下を付けない（横はパンの軸、第13弾の
  ルール通り）。明示指定が常に優先し、0でグライドを無効化できる。
  キューには `phase: "exit"` が残り、優先順位は従来通り
  明示＞転換＞章札＞名前札＞キーワード（近い下位キューは落ちる）。
- 原則: 退出は登場より短く・静かでよい。読ませた後の確認だけ
  なので主張させず、音も登場より小さい。退出を全部に付けると
  毎回鳴って重みが無くなるので、明示した札だけ鳴らす
  （音は見える変化にだけ置く既存ルール通り）。作例は
  `examples/recipe_check_diff_card_exit.json`
  （`--check` で警告なし、登場音と退出音の大小を比べられる）。

## ウェブ収集ノウハウの取り込み（2026-12-21 第16弾）

出典と要点、見送り理由は `docs/motion_graphics_sources_2026-12-21.md`
の第16弾の節。第15弾の候補2件（再点検差分をレンダリング後の
report同士にも広げる、退出swishを注釈マークの消え方へ広げる）を
実装した。

レンダリング後reportの差分:

- `render_report_diff(before, after)` — 直す前と直した後の
  render report を比べ、警告の差分（第15弾の recipe_check_diff）に
  実測の比較を足す。比べるのは想定尺・実測尺・尺の誤差
  （実測−想定）、解像度、映像／音声コーデック、音声ストリームの
  有無、サンプルレート、チャンネル数、セグメント数。
  render report には `ok` / `warning_count` / `total_duration` も
  入るようになった。
- `measured_regressions` は直す前は無かった実測の壊れだけ:
  音声ストリームが消えた、実測尺が想定から0.15秒超ずれた
  （render の警告と同じ目安）、解像度が変わった。コーデックや
  サンプルレートの変化は `measured_changes` に残すだけにする
  （意図した変更の可能性があり、壊れと断定しない）。
- `verified` は警告が無く新たな警告も無く、実測の壊れも無い時
  だけ True。直した所だけが変わり、他が触られていないかを
  確かめるためのもので、点数は作らない。
- CLI はレンダリング時も `--compare 前回のreport.json` が使え、
  report の `diff` に入る。`--check --compare` で直す前が
  レンダリング後reportなら実測も比べる。最後はフレームを
  目で見る既存ルール通りで、差分は検証であって批評ではない。

注釈マークのerase退出:

- annotation オーバーレイに `"exit_style": "erase"` を指定すると、
  薄れて消えるのではなく描いた線を逆向きに消していく
  （下線は右から左へ、丸は描いた逆順に、矢印は先端から戻る）。
  退出尺は `exit_duration` 明示が正、既定は描画の0.7倍
  （0.22〜0.38秒）で、加速して消え最後の3割だけ薄れる。
  既定は従来通り `"fade"`（fade_duration）で、既存レシピの
  絵は変わらない。単体クリップ `annotation_marks(...)` も
  `exit_style` / `exit_dur` / `exit_sfx` を持つ。
- `"exit_sfx": true` / 種類名 / dict を付けた注釈だけ、札の退出
  （volume 0.08）より小さい退出swish（whoosh合成、volume 0.06、
  長さ0.18〜0.32秒）が付く。型の指定が無ければ erase が既定に
  なる（音だけ付けて画が薄れるだけ、という食い違いを作らない）。
  ピークは線が加速して消える後半（退出開始＋退出尺の65%）で、
  尾が次の場面へ長くはみ出さない。erase は線の逆再生で縦移動
  ではないため、明るさグライドは既定では付けない（横移動に
  付けない既存ルール通り。明示指定では付けられる）。
  `annotation_exit_sfx_cues` / `annotation_exit_style` /
  `annotation_exit_duration` でキューと型だけも取れる。
  効果音の優先順位は明示＞転換＞章札＞名前札＞注釈退出＞
  キーワード。keyword_caption への同期注釈は、実開始・実尺を
  解決してから退出音と点検を計算する（実際の消え方と音を
  ずらさない）。退出が描画以上なら注釈点検で警告する。
- 原則: 注釈は小さい要素なので、退出も音も札より小さい。
  全部の注釈に退出音を付けると毎回鳴って重みが無くなるので、
  明示した注釈だけ鳴らす（音は見える変化にだけ置く既存
  ルール通り）。作例は
  `examples/recipe_render_diff_annotation_exit.json`
  （`--check` で警告なし、レンダリング後に `--compare` で
  前回reportと比べられる）。

## ウェブ収集ノウハウの取り込み（2026-12-21 第17弾）

出典と要点、見送り理由は `docs/motion_graphics_sources_2026-12-21.md`
の第17弾の節。第16弾の見送り2件（画・音の差分範囲検出、
注釈の登場音）を、申告付きの形で実装した。

注釈マークの登場音:

- annotation オーバーレイに `"sfx": true` / 種類名 / dict を
  付けると、線が描かれる動きに短く小さいwhoosh（volume 0.07、
  長さは描画尺寄り0.28〜0.55秒）が付く。ピークは描き終わる
  時刻で、sync注釈ではキーワード発話開始に来る。登場は退出
  （0.06）よりわずかに大きく、札の登場（0.12〜0.14）より
  小さい。線の描画は縦移動ではないため明るさグライドは
  既定では付けない（明示指定では付けられる）。
  `annotation_entrance_sfx_cues` でキューだけも取れる。
  効果音の優先順位は明示＞転換＞章札＞名前札＞注釈登場＞
  注釈退出＞キーワードで、sync注釈の登場音とキーワードpopが
  同じ瞬間に重なればpop側が落ちる（1転換に効果音1つ）。
- 単体クリップ `annotation_marks(..., entrance_sfx=True)` も
  同じ音になり、従来の auto pop の代わりになる。明示しない
  注釈は従来通り無音（音は見える変化にだけ置く既存ルール）。

申告した変更範囲の外の画差分:

- `video_frame_diff(before, after, times, expected_windows)` —
  直す前と直した後の動画から意味のある時刻（登場の途中・
  入り切った後・静止・終わり。全部のフレームは見ない）で
  フレームを取り比べる。意図した変更は
  `expected_windows=[(開始, 終了), ...]` で先に申告し、
  申告の外で変わった画素割合が既定0.2%を超えた時刻が
  `unexpected_changes` になる。`verified` はそれが無い時だけ。
  申告したのに変わっていない窓は `expected_but_unchanged` に
  残す（直し忘れの手がかりだが壊れと断定しない）。
- `frame_pixel_diff(a, b, channel_tolerance=12)` — 閾値は
  2つに分ける。「1画素がどれだけ違えば変わったと数えるか」
  （channel_tolerance、符号化の揺れを吸収）と「変わった画素が
  どれだけあれば問題か」（max_changed_ratio）。変わった画素の
  外接矩形（正規化bbox）も返し、どこが変わったか目で確かめる
  手がかりにする。点数は作らない。最後はフレームを目で見る
  既存ルール通りで、差分は検証であって批評ではない。
- 作例は `examples/recipe_annotation_entrance_frame_diff.json`
  （`--check` で警告なし。音だけ変えた前版と比べると画差分0を
  確認できる）。

## ウェブ収集ノウハウの取り込み（2026-12-21 第18弾）

出典と要点、見送り理由は `docs/motion_graphics_sources_2026-12-21.md`
の第18弾の節。第17弾の見送り2件（音の差分範囲検出、筆記音の
専用合成）を実装した。

注釈のscratch描画音:

- 効果音の種類に `"scratch"`（鉛筆・ペンの摩擦音）が増えた。
  annotation の `"sfx": {"kind": "scratch"}` /
  `"exit_sfx": {"kind": "scratch"}` で明示した注釈だけ鳴る。
  既定は従来通り whoosh で、既存レシピの音は変わらない。
  単体クリップは `annotation_marks(..., entrance_sfx={"kind":
  "scratch"})`。
- 摩擦音は描く速さで聞こえ方が決まるので、音量は線の速度
  （始まりと終わりで遅く、途中が速い）に従い、ピークは
  描き終わり（登場 peak_ratio 0.85）／消え終わり寄り
  （退出0.7）に置く。紙の粒は帯域の狭いノイズ＋細かい
  音量の揺らぎで作る。音量の既定は登場0.07・退出0.06の
  まま（札より小さい既存の大小関係を維持）。線の描画は
  縦移動ではないため明るさグライドは既定では付けない。

申告した変更範囲の外の音差分:

- `audio_window_diff(before, after, expected_windows)` —
  video_frame_diff の音版。音を0.25秒ごとの窓に分け、窓ごとに
  RMS（dBFS）と残差（サンプル同士の差のRMS）を測る。
  全体の音量が同じでも時刻がずれた音は残差に出る。
  意図した変更は expected_windows で先に申告し、申告の外で
  RMSが1dB超変わり、かつ残差が-48dBFSより大きい窓が
  unexpected_changes になる（閾値を2つに分けるのは画差分と
  同じ理由）。申告したのに変わっていない窓は
  expected_but_unchanged に残す。音声ストリームが読めない
  場合は verified にしない（明示的な無音トラックがあるはず
  なので、読めないこと自体が所見）。点数は作らない。
  最後は耳で聞く既存ルール通りで、差分は検証であって
  批評ではない。
- 作例は `examples/recipe_annotation_scratch_audio_diff.json`
  （`--check` で警告なし。whoosh版と比べると、申告窓の外で
  音が変わっていないことを確認できる）。

## ウェブ収集ノウハウの取り込み（2026-12-21 第19弾）

出典と要点、見送り理由は `docs/motion_graphics_sources_2026-12-21.md`
の第19弾の節。第18弾の見送り2件（ラウドネスの窓比較、scratchの
面・圧力パラメータ）を実装した。

scratchの面・圧力:

- annotation の `"sfx": {"kind": "scratch", "surface": "marker",
  "pressure": 0.8}` / `"exit_sfx": {...}` で面と圧力を分けられる。
  面は paper（鉛筆・紙、既定で従来通り）/ marker（フェルト芯。
  滑らかで中高域寄り、弱い squeak）/ eraser（ゴム。柔らかく
  低域寄り、粒はゆっくり）。pressure 0〜1（既定0.5）が高いほど
  粒が深く明るくなる。`scratch_surface_params(surface, pressure)`
  で合成パラメータだけも取れる。明示キューにも同じフィールドで
  付けられる。
- RMS は volume 側でそろえるので、圧力を上げても大小関係
  （登場0.07・退出0.06、札より小さい）は崩れない。圧力は
  大きさではなく質感の指定。既定 paper・0.5 は従来の合成と同一で、
  既存レシピの音は変わらない。

ラウドネスの窓比較:

- `loudness_report(path)` — BS.1770 の K重み付け（約1.7kHz以上の
  +4dB棚＋約38Hzのハイパス）で、統合（400msブロック・絶対
  ゲート-70 LUFS・相対ゲート-10 LU）・モーメンタリ最大
  （400ms）・短期最大（3秒）を LUFS で返す。-14 LUFS 目安との
  差も残す。音声が読めない場合は ok=False（明示的な無音
  トラックがあるはずなので所見）。
- `audio_window_diff` の窓ごとに loudness_before/after_lufs と
  loudness_delta_lu が入り、全体の loudness_before/after
  （統合・モーメンタリ最大・短期最大）も残る。申告範囲外の
  判定は RMS差・残差に加えてラウドネス差（既定1 LU超）でも
  見る。RMSが同じでも高域寄り・低域寄りの入れ替えは聞こえ方が
  変わるため。点数は作らない。最後は耳で聞く既存ルール通り。
- 作例は `examples/recipe_scratch_surface_loudness.json`
  （`--check` で警告なし。marker登場・paper登場・eraser退出の
  面の違いと、レンダリング後の loudness_report を比べられる）。

## ウェブ収集ノウハウの取り込み（2026-12-21 第20弾・最終）

出典と要点、見送り理由は `docs/motion_graphics_sources_2026-12-21.md`
の第20弾の節。第19弾の見送り2件（トゥルーピークの実測、
ラウドネスレンジ（LRA）の窓比較）を実装した。
あきのりの指示により取り込みは第20弾で止める。

トゥルーピークとLRA:

- `loudness_report(path)` が、統合・モーメンタリ・短期に加えて
  `sample_peak_dbfs` / `true_peak_dbtp`（4倍オーバーサンプリングの
  窓付き sinc 補間でサンプル間の山を推定、BS.1770 Annex 2 の
  考え方）/ `headroom_to_minus1_dbtp` / `exceeds_minus1_dbtp` /
  `peak_to_loudness_db`（PLR）を返す。サンプルが0 dBFS以下でも
  波形の山は超えることがあり、変換・符号化で割れる。
  4倍補間は高域で最大0.7dBほど低く読むことがある推定なので、
  -1 dBTP の余白（normalize の既存ルール）とセットで見る。
  端64サンプルの補間値は使わずサンプルピークで見る。
- `lra_lu` / `lra_low_lufs` / `lra_high_lufs`（EBU Tech 3342）—
  3秒窓の短期ラウドネスを絶対ゲート-70 LUFS・相対ゲート
  -20 LU（統合の-10 LUとは違う）で絞り、95百分位−10百分位。
  単発の大音量やフェードに支配されない。LRAは1分未満では
  安定しない（EBU R 128）ため `lra_stable` で明示し、
  リール尺では参考値として扱う。点数は作らない。
- `audio_window_diff` の `loudness_before` / `loudness_after`
  にも同じ値が入るので、直す前後でピークの余白と起伏の
  変化を比べられる。申告範囲外の判定は従来通り
  RMS・残差・ラウドネス差で、ピークやLRAの変化自体は
  壊れと断定しない（意図した変更の可能性があるため）。
- 作例は `examples/recipe_true_peak_lra.json`
  （`--check` で警告なし。レンダリング後に loudness_report で
  -1 dBTP の余白とLRAを見る）。

## テロップ改行位置の最適化（2026-12-21）
- 改行は文字数で機械的に切らず、文節の境界で切る。助詞・助動詞の直後が第一候補で、名詞と助詞、動詞と送り仮名、固有名詞・英数字の語を割らない。
- 禁則は制約にする: 行頭に 、。」）？！ーっゃゅょ を置かない、行末に「（ を置かない。
- 2行は文字数差3文字以内に揃え、揃わない時は上の行をやや長くする。行末・行頭に1〜2文字だけ残さない。
- 縦型は1行9〜13字、最大2行が目安。3行以上になりそうなら改行で粘らず、テロップを2枚に分けるか文を分ける。
- 自動化は形態素解析（Janome等）で各位置にコストを付ける: 。！？直後0、、直後2、助詞直後6（の9）、接続詞直前8、語頭10、語内部・付属語直前100。これに均衡項0.6×|位置−中点|を足して最小コスト位置で切る。禁則と英数字はコストでなく禁止（∞）にする。
- 出典: https://vst-consulting.co.jp/video-subtitle-design/ 、 https://qiita.com/yosuga-sugita/items/f4b358b7d2f7d3c88d48

## rainbow_lyric正式型（2026-12-22、スキル毎日育成・ゴー担当）

B判定だった rainbow_lyric（単体関数、黒背景＋グレイン）を
productionオーバーレイとして正式型化した。1語ずつ左から増える
虹色グラデーションの1行を、箱なし・傾き-3度・影付きで写真／
動画の上に重ねる。keyword_caption（箱＋キーワード強調・
ナレーション連動）とは役割を分け、こちらは歌詞・フレーズの
見せ場用。

- レシピ: `"overlays": [{"type": "rainbow_lyric",
  "words": ["静かな", "夜が、", "好きなの。"], "start": 0.2,
  "duration": 3.4, "face_box": [0.3, 0.35, 0.7, 0.62]}]`。
  text（空白区切り）でも可。
- 既定: word_interval 0.55秒、tilt -3度、hue_period 4秒、
  font Zen Maru Gothic Black、position top（bottom可）。
- 短いフレーズは文字を縮めて1行に収め（下限40px相当）、それでも
  安全ゾーン幅（88%）を超える長い行は左へスクロールして最新語を
  見せる。配置は安全ゾーン内で face_box の顔ガードと両立させる。
- 単体関数（lyrics.rainbow_lyric）は黒背景のリリックビデオ素材
  として残す。作例は `examples/recipe_rainbow_lyric.json`。

## spin_frame / stack_frames正式型（2026-12-22、スキル毎日育成・ゴー担当）

B判定だった spin_frame / stack_frames を production 転換として
正式型化した。どちらも「次場面の写真カードが回転・拡大して画面を
覆う」転換で、違いは枠の形と開始スケール・背景色だけなので
共通実装で2型にした（冒頭導入にも場面転換にも使える）。

- レシピ: `"transition": {"type": "spin_frame"}` /
  `{"type": "stack_frames"}`。省略可の既定は単体関数の実測寄り
  （傾き angle_start -28度、spin: 尺1.0秒・開始0.55倍・桃+白枠・
  白背景、stack: 尺0.9秒・開始0.12倍・オレンジ/青/白の重ね枠・
  赤背景）。bg_color / frame_colors（色リスト）で差し替え可。
  転換尺だけ単体の回転時間（2.0/1.5秒）から縮めている。
- 背景色は冒頭で前場面から溶け込み、カードが画面を覆ったあと
  最後に素の次場面へ溶ける。カード内の写真は次場面そのもの。
- 文字は持たない。日本語テロップは box_caption / slide_in_title を
  併用し、顔ガードはそちらの face_box で効かせる。転換中は顔が
  カードと一緒に回るので、テロップは転換の前後に置くのが安全。
- 転換whoosh既定は着地ピーク（peak_ratio 0.65、volume 0.18/0.20）。
  回転は横でも縦でもないので明るさグライドは付けない。
- 作例は `examples/recipe_spin_stack_frames.json`。

## color_wash正式型（2026-12-22、スキル毎日育成・ゴー担当）

B判定だった color_wash を production 転換として正式型化した。
あるさんのクリスマスリール12本の実績値（色付け45%・幕移動1.1秒・
写真表示1.5〜2秒・等倍固定）を既定にする。

- レシピ: `"transition": {"type": "color_wash", "duration": 1.1,
  "color": "#e96ea8", "tint": 0.45, "direction": "from_left"}`。
  duration / tint / direction は省略可（既定 1.1秒 / 0.45 /
  from_left）。direction は from_right / from_bottom / from_top も可。
- 前半で色の幕が前場面を tint だけ染め、後半でもう一度なめて
  次場面を現す。次場面の色付けは幕の進行で薄れ、完了時は素に戻る。
- 文字は持たない。日本語テロップは box_caption / slide_in_title を
  併用し、顔ガードはそちらの face_box で効かせる。
- 写真の表示尺はセグメント duration から幕の重なりを引いた分。
  1.5〜2秒見せるなら duration = 表示尺 + 1.1秒。
- 転換whoosh既定は柔らかく小さめ（volume 0.15、ピークは幕の中央）。
  縦方向は明るさグライド付き（from_bottom +8 / from_top -8半音）。
- 単体関数 color_wash の tint 既定も0.45、サンプル文言は日本語化。
- 作例は `examples/recipe_color_wash.json`。

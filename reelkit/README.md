# reelkit — モーショングラフィックス・パターン素材集

Lee専用のパターン集。Boosted風リールの再現で作ったタイポグラフィや
トランジションを、名前で呼べる関数にしたもの。全部 9:16 (720x1280)・
30fps のリール動画として書き出せる。

元ネタ: Reel Factory / インスタ過去作の4本目のリール
(Boostedで作られた34秒の動画)と、Reel Factory / Boosted フォルダの
Boostedテンプレート動画 (ネイルサロン "Mani Pedi" 10.5秒、
メイクブラシ "LUCY MAKEUP STUDIO" 15秒、
ポップアップショップ "Destiny" 13.8秒、
ファッション "#FashionFriday" 12秒、
ファッション "NEW COLLECTION" 12秒、
ポップアップショップ "Pop-Up Shop" 12秒、
ファッション "Fashion Week Ready" 12秒、
ボクシングジム "Arena Gym" 13.8秒、
オーガニックビューティ "Organic Beauty" 10.9秒、
バー/カクテル "#FRIDAY MOOD" 12秒、
ファッション "Sunnies" 10秒)。
テンプレートの文言・色はサンプルなので、使うときは自分のものに置き換えること。

## 使い方

```python
from reelkit import title_card, chevron_wipe, flow_field_animated

# タイトルカード (細字+巨大セリフ)
title_card("out.mp4", line="Processing", word="FAKE")

# シェブロンワイプ
chevron_wipe("out.mp4")

# フローフィールド動画
flow_field_animated("out.mp4", duration=5.0)
```

背景素材はリポジトリに含まれない。ユーザーがプロンプトで生成し、`bg_path=` で渡すか環境変数 `REELKIT_BG` に置く。未指定時は生成プレースホルダで動く。
どの関数も `bg_path="自分の写真.jpg"` のように任意の画像パスを渡せる。
`scene_a=` / `scene_b=` には画像パスでも PIL 画像でも渡せる。

## パターン一覧

### タイトル系 (`reelkit.titles`)

| 関数 | 見た目 | 主な引数 |
|---|---|---|
| `title_card(out, line, word)` | 細字ラインが上がり、巨大セリフがポンと出る | `line`, `word`, `duration`, `line_size`, `word_size`, `line_color`, `word_color`, `bg_path` |
| `box_caption(out, text)` | 白ボックスが左からスライドイン、紺文字 | `text`, `duration`, `text_size`, `bg_path` |
| `white_card(out, line, word)` | 白カードに紺細字と金セリフが上がる | `line`, `word`, `duration`, `line_size`, `word_size`, `bg_path` |

静止シーンだけ作る関数もある: `photo_scene(...)`,
`white_card_scene(...)`, `box_scene(...)`。ワイプの前後シーンに使える。

### ワイプ系 (`reelkit.wipes`)

| 関数 | 見た目 | 主な引数 |
|---|---|---|
| `chevron_wipe(out, scene_a, scene_b)` | 紺・金・白のシェブロン帯が上から下へなだれる。`direction="up"` で下から上へ上がる (帯の色は繰り返し現れる) | `colors`, `dip` (尖りの深さ), `fade_edges` (両端透過の幅), `direction` ('down' / 'up'), `wipe_dur` (速さ), `scene_a`, `scene_b` |
| `triangle_rise(out, scene_a, scene_b)` | 白・紺・金の三角が形として右下から上がる。周りは透過 | `colors`, `wipe_dur`, `scene_a`, `scene_b` |

`bokeh_scene(question, handle)` は玉ボケ背景+質問文のシーンを作る。
`chevron_wipe` の既定シーンは「You got dream / With Fake」→
「Does it Need to be real?」、`triangle_rise` の既定シーンは
「Making / CUTE」→「Just / Not fact」。

### Boosted系 (`reelkit.boosted`)

2026-12-08 に Reel Factory / Boosted フォルダに入った13本から抜き出したもの。
詳しい分析は `../boosted_new_2026-12-08.md` にあるよ。

| 関数 | 見た目 | 主な引数 |
|---|---|---|
| `color_wash(out, colors, texts, directions)` | 半透明の色パネルが写真の上をなめる。パネルごとに方向を変えられる | `colors` (色の列), `texts` (文言・太字か), `directions` ('from_left' / 'from_right' / 'from_bottom' / 'from_top'), `tint` (染めの濃さ), `duration` |
| `end_card(out, name_thin, name_bold, address)` | 無地パネルが右からスライドイン。店名(細字+太字)と住所のエンドカード | `bg_color`, `text_color`, `name_thin`, `name_bold`, `address`, `slide_from`, `slide_dur`, `scene_a` (下に見える写真) |
| `spin_frame(out, bg_path, scene_b)` | 桃色と白の枠が回転しながら写真を運んでくる | `spin_dur`, `duration`, `scene_b` |
| `neon_pulse(out, line1, line2)` | ネオンハートが鼓動で増殖する。黒背景にピンクの光るハートと太字の文言 | `color` (ハートの色), `beat` (鼓動の間隔), `echoes` (残像の数), `line2_small` (数字の右上の小文字) |
| `slide_panel(out, scene_a, scene_b)` | 無地パネルが横からスライドインして場面を切り替える | `panel_color`, `direction` ('from_right' / 'from_left' / 'from_bottom' / 'from_top'), `slide_dur`, `card_text` (パネル後のカードの文言), `card_text_color` |
| `brush_swipe(out, top_text, bottom_text)` | 筆跡バンドが写真の上をなめ、オレンジ↔紫に交互に変わるループ | `colors` (色A, 色B), `period` (色が一周する時間), `duration` (既定5.0秒でちょうど1周期) |
| `arrow_doodle(out, words, accent)` | 黒背景の中央写真のまわりに手書き風の矢印。線の上にすき間が走るループ | `words` (左上・右上・左中・右下の4語), `accent` (文字色), `period` (すき間が一周する時間), `duration` (既定4.0秒でちょうど1周期) |
| `frame_breathe(out, title_lines, time_text, date_text, address)` | 2枚の写真カードの後ろの淡ピンクの枠が、約6秒周期で写真の裏に引っ込みまた戻る「呼吸」。アウトライン見出し+縦書き+住所のポスター | `bg_path` (上のカードの写真), `bg_path2` (下のカードの写真), `bg_color` (背景色), `frame_color` (枠の色), `period` (枠が一周する時間), `duration` (既定6.0秒でちょうど1周期) |
| `stripe_flip(out, lines)` | 横縞のバーの色が、継ぎ目から広がるワイプで反転する。文言は静止したまま色だけが変わる。4秒周期で4回反転して元に戻る | `lines` (3行の文言), `colors` (黄・黒の2色), `period` (1周期の時間), `flip_interval` (反転の間隔), `flip_dur` (1回の反転時間), `flips` (1周期の反転回数), `duration` (既定4.0秒でちょうど1周期) |
| `disc_flip(out, colors)` | 上下半分で色の違う円が、コインのように縦に1回転して上下の色が入れ替わる。4秒周期で1回転 | `colors` (上半分・下半分の色), `radius` (円の半径), `centers` (2つの円の中心), `period` (1周期の時間), `flip_dur` (1回転の時間), `duration` (既定4.0秒でちょうど1周期) |
| `text_photo_fill(out, words)` | 太字の文字が写真で埋まっていく。文字がマスクになり、写真が斜めの境目で左上から右下へ染み込む | `words` (3行の文言), `bg_color` (背景色), `text_color` (ベタ文字の色), `hold_solid` (ベタ文字の時間), `fill_dur` (埋まる時間), `duration` |
| `chevron_swipe(out, scene_a, scene_b)` | ">" の形の境目が左から右へ抜け、前の場面を押し出す。去る場面は同時にズームアップする | `band_color`, `hold_a` (ワイプ開始までの待ち時間), `wipe_dur` (ワイプ時間), `zoom` (去る場面の最終倍率), `dip` (シェブロンの食い違い), `duration` |
| `slide_in_title(out, lines)` | 太字の文言が横からスライドインして写真に乗る。`direction` で左/右から選べる | `lines` (行のタプル), `color` (文字色), `x0` / `y0` / `pitch` (配置), `slide_dur` (スライドインの時間), `direction` ('left' / 'right'), `font_query` (フォント指定), `duration` |
| `mask_text(out, line, word)` | 色パネルが写真の上を右から左へ横切るあいだ、パネルに覆われた部分だけ文字が写真の窓 (マスク) になる | `line` (細字ライン), `word` (太字ワード), `panel_color` (パネルの色), `hold_solid` (パネルが入るまでの時間), `wipe_in` / `wipe_out` (パネルが出入りする時間), `hold_mask` (パネルが覆っている時間), `duration` |
| `panel_squeeze(out, line, word)` | 全画面パネルが上下から写真に押されて中央の帯まで絞り込まれる。帯に残るのは上のラインだけ | `line` (細字ライン), `word` (太字ワード), `panel_color` (パネルの色), `line_color` / `word_color` (文字色), `band_top` / `band_bot` (残る帯の上下端), `hold` (絞り込み開始までの時間), `squeeze_dur` (絞り込む時間), `duration` |
| `corner_orbit(out, lines)` | 白いL字ブラケット2つが対角の角にあって、写真の周長に沿って時計回りに巡回する。ゆっくり動いて途中で0.5秒ほど速くスナップし、またゆっくり戻る6秒周期。緑のホイル背景+写真+左上の白太字2行 | `lines` (左上の2行), `arm` (ブラケットの1辺の長さ), `bar` (枠の太さ), `period` (巡回1周の時間), `duration` (既定6.0秒でちょうど1周期) |
| `hatch_frame(out, text)` | 写真の周りの斜線 (ハッチ) の矩形枠が、約1秒周期で白↔黄を繰り返す。白→黄はパッと切り替わり、黄→白は上→左→右→下の順に斜めにスイープして戻る。太字文言は枠と逆相で黄↔白 | `text` (中央の文言), `sub_text` (下レイアウトの副文言), `layout` ('center' / 'lower'), `flash` (点滅するか), `period` (点滅1周期の時間), `in_dur` (枠が出るまでの時間), `duration` |
| `hatch_sweep(out, text)` | 画面全体を斜線の帯が左上から右下へなめるワイプ。文言は帯がかかっている間だけ黄色になる | `text` (中央の文言), `line_alpha` (斜線の不透明度), `sweep_start` (帯が入り始める時間), `sweep_dur` (帯が通り抜ける時間), `band_w` (帯の幅), `duration` |
| `stack_frames(out, bg_path, scene_b)` | 色枠を重ねた写真カードが回転しながら大きくなって画面を覆う。赤背景の上でオレンジ・青・白の枠が左下へ段々に覗く | `bg_color` (背景色), `frame_colors` (外側から順の枠の色), `spin_dur` (回転・拡大の時間), `angle_start` (始まりの傾き), `scale_start` / `scale_end` (始まりと終わりの大きさ), `scene_b` (後に現れる場面), `duration` |
| `color_cycle(out, lines)` | 太字の文言の色が一定間隔で切り替わる (赤→青→白→オレンジの巡回)。枠も連動して色が変わる | `lines` (太字の行), `sub_text` (上の細字の小さい文言), `colors` (切り替わる色の並び), `period` (1色あたりの時間), `border` (枠を出すか), `border_phase` (枠の色のずれ), `duration` |
| `chevron_sweep(out, scene_a, scene_b)` | "<" の形の色帯 (赤・オレンジ・青・白) が右から左へなめて場面を切り替える。帯が通り過ぎた右側から次の場面が現れる | `colors` (先頭から順の帯の色), `sweep_start` (帯が入り始める時間), `sweep_dur` (1本の帯が通り抜ける時間), `stagger` (帯ごとの遅れ), `band_w` (帯の太さ), `dip` (尖りの深さ), `scene_a` / `scene_b`, `duration` |
| `text_fill_flip(out)` | 太字ワード+細字サブラインのフィルがベタ色と写真で切り替わる | `word` / `sub` (2行の文言), `solid_color` (ベタ時の文字色), `bg_color` (フィル時の背景色), `flip_period` (切り替え1周期の時間), `duration` |
| `band_shrink(out)` | 写真の上の紺の帯が横にしぼんで消える | `text` (帯の中の文言), `band_color` / `text_color`, `band_y` / `band_h` (帯の位置と高さ), `shrink_dur` (しぼむ時間), `hold` (細い帯のままの時間), `duration` |
| `frame_flash(out)` | 写真の周りの枠が一瞬だけ現れて消える | `lines` (2行の文言), `text_color` / `frame_color`, `inset` (枠の内側の距離), `thick` (枠の太さ), `flash_start` (枠が出始める時間), `duration` |

`color_wash` の使い方:

```python
from reelkit import color_wash
from reelkit.boosted import PINK, LAVENDER, SKY

# 元ネタ1本目の方向そのまま: 右から・左から・下から
# サンプル文言は必ず自分のものに置き換える
color_wash("out.mp4",
           colors=(PINK, LAVENDER, SKY),
           texts=(("静かな夜が、", False),
                  ("好きなの。", False),
                  ("全部AI", True)),
           directions=("from_right", "from_left", "from_bottom"),
           duration=3.0)
```

写真同士の転換として使う正式型は production レシピの転換
`color_wash`（2026-12-22 追加）。あるさんのクリスマスリール12本の
実績値（色付け45%・幕移動1.1秒・写真表示1.5〜2秒・等倍固定）を
既定にしている。前半で色の幕が前場面を染め、後半でもう一度なめて
次場面を現す。文字は持たないので、日本語テロップは `box_caption` /
`slide_in_title` を併用し、顔ガードはそちらの `face_box` で効かせる。

```json
{"source": "photo1.jpg", "type": "image", "duration": 2.6,
 "overlays": [{"type": "box_caption", "text": "静かな夜が、好きなの。",
               "start": 0.2, "duration": 1.6}],
 "transition": {"type": "color_wash", "duration": 1.1,
                "color": "#e96ea8", "tint": 0.45,
                "direction": "from_left"}}
```

- `duration` 省略時は1.1秒、`tint` 省略時は0.45、`direction` は
  `from_left`（既定）/ `from_right` / `from_bottom` / `from_top`。
- 写真の表示尺はセグメント `duration` から転換の重なりを引いた分。
  1.5〜2秒見せたいときは `duration` を表示尺+1.1秒にする。
- 転換whooshを有効にすると、柔らかい小さめの音が幕の中央に付く。
  縦方向（`from_bottom` / `from_top`）は明るさグライド付き。

写真・動画の上に歌詞・ナレーションの言葉を逐次出す正式型は
production オーバーレイ `rainbow_lyric`（2026-12-22 追加）。
単体関数 `rainbow_lyric`（黒背景＋グレイン）の「1語ずつ増える
虹色グラデーション行」を、箱なし・傾き・影付きで場面の上に重ねる。
短いフレーズは文字を縮めて1行に収め、それでも超える長い行は
左へスクロールして最新語を見せる。
箱＋キーワード強調の `keyword_caption` とは役割が違う
（こちらは歌詞行の見せ場用）。

```json
{"type": "image", "source": "photo1.jpg", "duration": 4.0,
 "overlays": [{"type": "rainbow_lyric",
               "words": ["静かな", "夜が、", "好きなの。"],
               "start": 0.2, "duration": 3.4, "word_interval": 0.55,
               "face_box": [0.3, 0.35, 0.7, 0.62]}]}
```

- 言葉は `words`（配列）か `text`（空白区切り。日本語は空白で
  区切って渡す）。`word_interval` 省略時0.55秒、`tilt` 省略時-3度、
  `hue_period`（虹1周）省略時4秒。
- 配置は安全ゾーン内・上寄り（`position: "bottom"` で下寄り）。
  `face_box` を渡すと顔ガードと両立する位置を探す。
- フォント既定は Zen Maru Gothic Black（`font` で6択から変更可）。

写真カードの回転・拡大で場面を切り替える正式型は production
レシピの転換 `spin_frame` / `stack_frames`（2026-12-22 追加）。
次場面の写真カードが傾き-28度から回転しつつ拡大して画面を覆い、
最後に素の次場面へ溶ける。spin_frame は桃+白の二重枠・白背景・
開始0.55倍・尺1.0秒、stack_frames はオレンジ/青/白の重ね枠・
赤背景・開始0.12倍・尺0.9秒が既定（単体関数の実測寄り、転換尺
だけ縮めた）。`angle_start` / `scale_start` / `bg_color` /
`frame_colors` で調整可。文字は持たないのでテロップは
`box_caption` 等を併用し、顔ガードはそちらの `face_box` で効かせる
（転換中は顔がカードと一緒に回るため、テロップは前後が安全）。
作例は `examples/recipe_spin_stack_frames.json`。

斜線（ハッチ）の枠と帯の正式型は production オーバーレイ
`hatch_frame` とレシピの転換 `hatch_sweep`（2026-12-22 追加）。
元ネタは Boosted "Sunnies" の斜線枠・斜線ワイプで、単体関数
`hatch_frame` / `hatch_sweep` の実測値（周期1.0秒、黄 `#fdd610`、
線間隔39・線幅11（720換算px）、枠の内側 x63/720・y71/1280）を
既定にしている。

`hatch_frame` は画面端の斜線矩形枠が白↔黄で点滅する
オーバーレイ。文言は任意で、枠と逆相（枠が白いとき黄、枠が
黄色いとき白）になる。文言の配置は `position`（`lower` 既定 /
`upper` / `center`）を優先し、`face_box` を渡すと顔ガードと
安全ゾーンの両方に収まる位置を探す。収まらなければ文言なしで
枠だけ描き、警告する。枠自体は画面端なので通常は顔に被らない。

```json
{"type": "image", "source": "photo1.jpg", "duration": 3.4,
 "overlays": [{"type": "hatch_frame", "text": "新作、きたよ",
               "start": 0.2, "duration": 3.0, "period": 1.0,
               "face_box": [0.3, 0.2, 0.7, 0.45]}],
 "transition": {"type": "hatch_sweep"}}
```

- `period` 省略時1.0秒、`flash: false` で枠は白・文言は黄で固定。
  `color`（アクセント色）/ `base_color`、`inset_x` / `inset_y`
  （画面に対する比率）、`line_period` / `line_width`（720換算px）
  で調整可。`sub_text` で小さい副文言を下に付けられる。
- フォント既定は Zen Maru Gothic Black（`font` で6択から変更可）。

`hatch_sweep` は斜線の帯が左上→右下へなめ、帯の中央を境に
次場面へ切り替える転換。帯の線は白半透明（既定 不透明度
160/255）で、隙間から場面が見える。不透明なシェブロン帯が
右→左へ進む `chevron_sweep` とは質感も方向も違う。文字は
持たないので、テロップは `box_caption` 等を併用し、顔ガードは
そちらの `face_box` で効かせる。

- `duration` 省略時1.2秒、`line_alpha` 省略時160/255、
  `band_width`（幅+高さに対する比率）省略時0.6、`color` で
  線の色を変更可。単体関数の帯は全面カバー用に広い（1.3倍）が、
  転換では切替境界を見せるため絞っている。
- 転換whooshを有効にすると、柔らかい小さめの音が帯の中央に付き、
  左上→右下の縦成分ぶん下降グライド（-4半音）が記録される。
- 作例は `examples/recipe_hatch.json`。

`end_card` の使い方:

```python
from reelkit import end_card
from reelkit.boosted import WHITE, HOT_PINK

end_card("out.mp4", name_thin="Mani Pedi", name_bold="Nail Salon",
         address="240 East 28th St., New York, NY")

# Destiny風: 白パネルにピンク文字のエンドカード
end_card("out.mp4", bg_color=WHITE, text_color=HOT_PINK,
         name_thin="Destiny", name_bold="Make Up & Accessories",
         address="6 Monroe St. Brooklyn, NY")
```

`neon_pulse` / `slide_panel` の使い方:

```python
from reelkit import neon_pulse, slide_panel

neon_pulse("out.mp4", line1="January", line2="10", line2_small="th",
           beat=0.9, echoes=3)
slide_panel("out.mp4", card_text="Pop Up\nShop", direction="from_right")
```

`brush_swipe` の使い方:

```python
from reelkit import brush_swipe
from reelkit.boosted import ORANGE_BRUSH, PURPLE_BRUSH

# 元ネタ4本目そのまま: 上 "#FashionFriday"、下 "Swipe Up"
brush_swipe("out.mp4", duration=5.0)

# 文言と色を変える
brush_swipe("out.mp4", top_text="#Sale", bottom_text="Check It Out",
            colors=(ORANGE_BRUSH, PURPLE_BRUSH), period=4.0)
```

`arrow_doodle` の使い方:

```python
from reelkit import arrow_doodle

# 元ネタ5本目そのまま: NEW / COLLECTION / COMING / SOON
arrow_doodle("out.mp4", duration=4.0)

# 文言と色を変える
arrow_doodle("out.mp4", words=("SALE", "STARTS", "THIS", "WEEK"),
             accent=(255, 98, 0), period=4.0)
```

`frame_breathe` の使い方:

```python
from reelkit import frame_breathe

# 元ネタ6本目そのまま: Pop-Up Shop / 10.00-7.00 / 4/2 - 4/6
frame_breathe("out.mp4", duration=6.0)

# 文言と写真を変える (上下のカードで別の写真も可)
frame_breathe("out.mp4",
              title_lines=("Spring", "Sale"),
              time_text="11.00-8.00", date_text="5/1 - 5/7",
              address="1 Main St., Tokyo",
              bg_path="photo_a.jpg", bg_path2="photo_b.jpg")
```

`stripe_flip` / `disc_flip` の使い方:

```python
from reelkit import stripe_flip, disc_flip

# 元ネタ7本目そのまま: FASHION / WEEK / READY の縞フリップ
stripe_flip("out.mp4", duration=4.0)

# 文言と色を変える
stripe_flip("out.mp4", lines=("SALE", "STARTS", "TODAY"),
            colors=((255, 120, 0), (20, 20, 20)), duration=4.0)

# 元ネタ7本目そのまま: 水色と黒の半円がコインのように1回転
disc_flip("out.mp4", duration=4.0)

# 色と円の大きさ・位置を変える
disc_flip("out.mp4", colors=((255, 80, 120), (30, 30, 30)),
          radius=200, centers=((360, 360), (360, 920)), duration=4.0)
```

`text_photo_fill` / `chevron_swipe` / `slide_in_title` の使い方:

```python
from reelkit import text_photo_fill, chevron_swipe, slide_in_title, end_card
from reelkit.boosted import GYM_YELLOW, GYM_NAVY

# 元ネタ8本目そのまま: 黄背景に紺の "NEW / BOXING / CLASSES" が写真で埋まる
text_photo_fill("out.mp4", duration=3.0)

# 文言と色を変える
text_photo_fill("out.mp4", words=("SALE", "STARTS", "NOW"),
                bg_color=(30, 30, 30), text_color=(255, 255, 255),
                duration=3.0)

# ">" の境目で文字画面が右へ抜ける (去る場面はズームアップ)
chevron_swipe("out.mp4", duration=3.0)

# 太字コンデンス体の文言が左からスライドイン
slide_in_title("out.mp4", duration=3.0)
slide_in_title("out.mp4", lines=("SIGN", "UP", "NOW"), duration=3.0)

# Arena Gym版エンドカード (黄背景・紺文字)
end_card("out.mp4", bg_color=GYM_YELLOW, name_thin="",
         name_bold="Arena Gym",
         sub_text="arena.com /// @arena on Instagram",
         address="31 Rose Drive, Los Angeles, CA",
         text_color=GYM_NAVY, duration=3.0)
```

`mask_text` / `panel_squeeze` / `chevron_wipe` (上向き) の使い方:

```python
from reelkit import mask_text, panel_squeeze, chevron_wipe
from reelkit.boosted import GLOW_TAN, GLOW_TEAL, GLOW_YELLOW, panel_scene

# 元ネタ9本目そのまま: タンパネルが横切り、文字が写真の窓になる
mask_text("out.mp4", duration=3.0)

# 全画面パネルが中央の帯まで絞り込まれる
panel_squeeze("out.mp4", duration=3.0)

# シェブロン帯が下から上へ上がる (色はタン/ティール/黄が繰り返し現れる)
chevron_wipe("out.mp4", colors=(GLOW_TAN, GLOW_TEAL, GLOW_YELLOW),
             direction="up", wipe_start=1.0, wipe_dur=0.8,
             scene_b=panel_scene(), duration=3.0)
```

`corner_orbit` の使い方:

```python
from reelkit import corner_orbit

# 元ネタ10本目そのまま: 緑ホイル背景+写真+「#FRIDAY / MOOD」、
# 白いL字ブラケットが写真の周りを6秒で1周する
corner_orbit("out.mp4", duration=6.0)

# 文言とブラケットの腕の長さを変える
corner_orbit("out.mp4", lines=("#SATURDAY", "NIGHT"), arm=300,
             duration=6.0)
```

`hatch_frame` / `hatch_sweep` の使い方:

```python
from reelkit import hatch_frame, hatch_sweep

# 元ネタ11本目そのまま: 斜線枠が白↔黄で点滅、文言は逆相で黄↔白
hatch_frame("out.mp4", text="New", duration=3.0)

# 終盤の場面: 枠はずっと白、文言はずっと黄、下レイアウト
hatch_frame("out.mp4", text="Sunnies", sub_text="Shop Now",
            layout="lower", flash=False, duration=3.0)

# 斜線の帯が左上から右下へなめるワイプ、文言は帯の間だけ黄色
hatch_sweep("out.mp4", text="Collection", duration=3.0)
```

`stack_frames` / `color_cycle` / `chevron_sweep` の使い方:

```python
from reelkit import stack_frames, color_cycle, chevron_sweep

# 元ネタ12本目そのまま: 赤背景で色枠のカードが回転しながら拡大
stack_frames("out.mp4", duration=3.0)

# 太字の文言が赤→青→白→オレンジと0.5秒ごとに切り替わる、枠つき
color_cycle("out.mp4", lines=("Prepare", "yourself"), border=True,
            duration=3.0)

# ">" の色帯が右から左へなめて場面を切り替える
chevron_sweep("out.mp4", duration=3.0)
```

`text_fill_flip` / `band_shrink` / `frame_flash` の使い方:

```python
from reelkit import text_fill_flip, band_shrink, frame_flash, slide_in_title

# 元ネタ13本目そのまま: "Dance / your way" がベタと写真フィルで切り替わる
text_fill_flip("out.mp4", duration=3.0)

# 文言を変える
text_fill_flip("out.mp4", word="Move", sub="your body", duration=3.0)

# 写真の上の紺の帯が横にしぼんで消える
band_shrink("out.mp4", text="success.", duration=3.0)

# 細字テキストのあと写真の周りに枠が一瞬だけ現れる
frame_flash("out.mp4", duration=3.0)

# "success." が右からスライドイン (slide_in_title の direction 指定)
slide_in_title("out.mp4", lines=("success.",), color=(255, 255, 255),
               x0=87, y0=687, direction="right",
               font_query="Liberation Sans:style=Bold", duration=3.0)

# 上向きシェブロンワイプを Yeti色で (紺・淡・青)
from reelkit import chevron_wipe
from reelkit.boosted import YETI_NAVY, YETI_LIGHT, YETI_CHEVRON_BLUE
chevron_wipe("out.mp4", colors=(YETI_NAVY, YETI_LIGHT, YETI_CHEVRON_BLUE),
             direction="up", duration=3.0)
```

### リリックビデオ系 (`reelkit.lyrics`)

2026-12-09 に分析した The Rolling Stones "Gimme Shelter" (Official
Lyric Video, 4分31秒) から抜き出したもの。黒い紙テクスチャの上に
筆文字の歌詞が1語ずつ出る。色は実測値 (背景の黒 (16,14,11)、
血のような赤 (120,8,8)、赤いインクのシミ (87,17,15)、破れた紙の
白 (216,214,210))。詳しい分析は `../boosted_new_2026-12-08.md` にあるよ。
歌詞そのものは使わず、効果の再現だけ。プレビューはサンプル文言。

| 関数 | 見た目 | 主な引数 |
|---|---|---|
| `rainbow_lyric(out, words)` | 1語ずつ増える歌詞行。文字は虹色グラデーションで色が流れ続け、行がはみ出すと左へスクロールする。全面にフィルムグレイン付き | `words` (行の単語), `word_interval` (1語ごとの間隔), `font_size`, `line_y` (行の上端), `tilt` (行の傾き), `hue_period` (虹色が1周する時間), `duration` |
| `brush_word(out, words)` | 画面いっぱいの丸い筆文字が1語ずつ出る。赤と白で交互に変わり、文字はドライブラシでかすれている | `words` (単語), `colors` (交互に使う色), `word_size`, `word_y` (単語の上端), `tilt`, `word_dur` (1語の表示時間), `reveal` ('pop' / 'wipe'), `duration` |
| `ink_bleed(out, scene_a, scene_b)` | インクのシミが荒いエッジで広がり、場面が切り替わる。赤や白のインクが画面を覆う | `blot_color` (シミの色), `direction` ('right' / 'left'), `bleed_dur` (にじむ時間), `hold` (覆ったままの時間), `scene_a` / `scene_b` (場面の写真), `duration` |
| `ink_clouds(out)` | マゼンタ・紫・青・緑の柔らかいインクの雲が暗い背景の上でゆっくり漂い、色合いが時間をかけて変わる | `palette` (雲の色), `n_blobs` (雲の数), `hue_period` (色が1周する時間), `drift` (漂いの振幅), `duration` |
| `film_grain(out)` | フィルムグレイン・傷・ホコリ・ヴィネットの質感クリップ。ほかの映像の上に重ねる素材として使う | `grain` (グレインの強さ), `vignette` (周辺の暗さ), `duration` |

`rainbow_lyric` / `brush_word` / `ink_bleed` / `ink_clouds` /
`film_grain` の使い方:

```python
from reelkit import rainbow_lyric, brush_word, ink_bleed, ink_clouds, film_grain
from reelkit.lyrics import LYRIC_RED, LYRIC_WHITE, LYRIC_PAPER

# 1語ずつ増える虹色の歌詞行
rainbow_lyric("out.mp4",
              words=("WHEN", "THE", "NIGHT", "FALLS", "WE", "DANCE"),
              duration=3.0)

# 巨大な筆文字が赤と白で交互に出る
brush_word("out.mp4", words=("LOUD", "BRIGHT", "WILD", "FREE"), duration=3.0)

# タイトル風: 2行の筆文字が左から右へ拭うように出る
brush_word("out.mp4", words=("GIMME", "SHELTER"), reveal="wipe",
           word_size=300, word_dur=1.5, duration=3.0)

# 赤いインクが右からにじんで場面を覆う
ink_bleed("out.mp4", duration=3.0)

# 破れた紙の白いインクで場面を切り替える
ink_bleed("out.mp4", blot_color=LYRIC_PAPER, duration=3.0)

# インクの雲が漂う背景
ink_clouds("out.mp4", duration=3.0)

# グレインだけの質感クリップ
film_grain("out.mp4", duration=3.0)
```

### フローフィールド系 (`reelkit.fields`)

| 関数 | 見た目 | 主な引数 |
|---|---|---|
| `flow_field(out, width, height)` | 静止画。粒子が角度場に沿って線を引く | `seed`, `n_particles`, `steps`, `stops` (配色) |
| `flow_field_animated(out, width, height, duration)` | 残像トレイル付き動画。角度場が時間で変わる | `duration`, `n_particles`, `fade` (残像の長さ), `seed` |

`flow_field_animated` の既定は横長 (1280x720)。縦長リールに
したいときは `width=720, height=1280` を渡す。

## ショーリール

全パターンのプレビュー (2〜3秒ずつ) と、それをつなげたショーリール:

```bash
cd ~/workspace/generative_art
python3 -m reelkit.catalog
```

- プレビュー: `reelkit/previews/01_*.mp4` 〜 `43_*.mp4`
- ショーリール: `reelkit/catalog_showreel.mp4` (次回実行時に更新される)

## 共通部品 (`reelkit.core`)

- `ease_out_cubic`, `ease_out_back`, `ease_in_out` — イージング
- `load_bg(path, darken)` — 画像をカバー方式でリサイズ+暗くする
- `draw_tracked` — 文字間トラッキング描画
- `with_alpha`, `shifted`, `scaled`, `fade_sides` — レイヤー操作
- `render_video(frame_fn, n_frames, out_path)` — フレーム関数→mp4
- `concat_videos(paths, out_path)` — mp4連結
- `NAVY`, `GOLD`, `WHITE` — 既定パレット

## SVG入出力 — 動きはプログラム、デザインはSVG

パターンの図形はSVGで書き出し・読み込みできる (`reelkit.svg_io`)。
動きのプログラムはそのままに、動かす図形だけSVGで差し替えると
バリエーションが増える、という作り。

```python
from reelkit import triangle_rise, neon_pulse
from reelkit import load_svg_layer, export_default_designs

# 今のパターンの図形をデフォルトデザインとしてSVGに書き出す
export_default_designs()  # reelkit/designs/ に8ファイル

# 三角の代わりに星のSVGを上げてみる (動きは triangle_rise のまま)
triangle_rise("out.mp4", design="svg_designs/star.svg")

# ハートの代わりに花のSVGを鼓動させてみる
neon_pulse("out.mp4", design="svg_designs/flower.svg")
```

デフォルトデザイン (`reelkit/designs/`、形・色は各パターンのコードと同じ値):

| ファイル | 元のパターン |
|---|---|
| `triangles.svg` | triangle_rise の三角3つ (白・紺・金) |
| `chevron_bands.svg` | chevron_wipe のシェブロン帯3つ (紺・金・白) |
| `heart_outline.svg` | neon_pulse のネオンハート (アウトライン) |
| `spin_frames.svg` | spin_frame の桃枠+白枠 |
| `disc.svg` | disc_flip の2色円 (上シアン・下ダーク) |
| `stripes.svg` | stripe_flip の横縞バー4本 (黄・黒) |
| `brackets.svg` | corner_orbit のL字ブラケット2つ |
| `frame.svg` | frame_breathe の淡ピンク枠 |

読み込みは `load_svg_layer(path, size)` がSVGを透過RGBA画像に変換する。
対応するSVGの部分集合: polygon / polyline / rect (角丸 `rx` 対応) /
circle / ellipse / path (M L H V C S Q T Z) / text (font-size /
font-family / font-weight / text-anchor) / g の入れ子 / transform /
fill / stroke / fill-opacity。ベジェは直線で近似する。Figmaや
Illustratorで描いたSVGも、この部分集合の範囲ならそのまま使える。
CTAのボタン (角丸の枠+文言) もSVGのまま差し込める。
サンプルは `svg_designs/cta_follow.svg`。

`design` 引数に対応しているパターン: `triangle_rise`、`neon_pulse`。
他のパターンへの対応は今後追加する。

`design` にはSVGのほか、透過PNGのPIL画像も渡せる (本物のCTAバッジ等)。
縦横比は保って収めるので、横長のバッジが引き伸ばされることはない。
白文字のバッジは暗い背景の上で使う。デモは `cta_demos/` にある。

```python
from PIL import Image
from reelkit import triangle_rise

badge = Image.open("assets/cta_badge.png")  # ユーザーがプロンプトで生成した透過PNG
triangle_rise("out.mp4", design=badge)
```

## 実制作タイムライン (`reelkit.production`, v0.16.0)

37パターンの実践向け仕分けでA判定になった核を、生成済み動画へ組み込む
制作基盤。P0は `box_caption`、`slide_in_title`、`chevron_wipe`（両端透過変種を含む）、`slide_panel`、`chevron_sweep`、
`triangle_rise` のCTA上昇、`end_card`。

- 入力は動画・静止画・単色・日本語エンドカード。動画は指定範囲を
  720x1280・30fpsへそろえ、元音声を保持する。
- 転換は前セグメント末尾と次セグメント先頭を重ね、音声もその区間で
  フェードする。カード区間は無音。
- 日本語はNoto Sans CJK JPで自動改行・自動フィットする。サンプル文言の
  初期値は使わず、レシピに文言を必ず書く。
- CTAは透過PNGバッジを下から上げ、不透明度・位置・上昇時間をレシピで
  指定する。黒文字バッジは `blend: "multiply"`、白文字バッジは
  `blend: "screen"` を使い、素材の地色を消す。黒髪と白い服の両方に
  かかる場合は `blend: "auto"` で、背景輝度から画素ごとに自動判定し、
  暗い部分は反転した同形状バッジをスクリーン合成する。同形状なので
  境界で柄が途切れず、輝度を先にぼかして判定ノイズを消す。5秒CTAと暗転は
  セグメント側で指定する。
- `chevron_wipe` は両端まで不透明なSVG素材
  `designs/chevron_bands.svg` を使う。両端透過は素材失敗に見えるため
  実制作の既定では使わない。
- 出力後に尺・解像度・音声ストリームを検査し、レポートJSONと
  コンタクトシートを出せる。

```bash
cd ~/workspace/generative_art
python3 -m reelkit.production reelkit/examples/pilot_azato.json \
  --out /tmp/reelkit_pilot.mp4 \
  --contact-sheet /tmp/reelkit_pilot_contact.jpg \
  --report /tmp/reelkit_pilot_report.json
```

レシピの実例は `reelkit/examples/pilot_azato.json`。パスはレシピファイル
からの相対パスで解決する。テストは `tests/test_production.py`。

## manim について

manim のスクリプト (`manim_circle_to_sine.py`,
`manim_title.py`) は別系統なのでこのライブラリには含めていない。
数式アニメーションや文字の書き出しは manim、リール用の
タイポグラフィやトランジションは reelkit、という使い分け。

## ファイル構成

```
reelkit/
├── __init__.py      公開API
├── core.py          共通部品
├── titles.py        タイトル系3種
├── wipes.py         ワイプ系2種
├── boosted.py       Boosted系24種 (color_wash / end_card / spin_frame / neon_pulse / slide_panel / brush_swipe / arrow_doodle / frame_breathe / stripe_flip / disc_flip / text_photo_fill / chevron_swipe / slide_in_title / mask_text / panel_squeeze / corner_orbit / hatch_frame / hatch_sweep / stack_frames / color_cycle / chevron_sweep / text_fill_flip / band_shrink / frame_flash)
├── lyrics.py        リリックビデオ系5種 (rainbow_lyric / brush_word / ink_bleed / ink_clouds / film_grain)
├── fields.py        フローフィールド2種
├── svg_io.py        SVG入出力 (読み込み+デフォルトデザイン書き出し)
├── production.py    実制作タイムライン (P0パターン+音声+検査)
├── examples/        制作レシピの実例
├── designs/         デフォルトデザインSVG 8種
├── catalog.py       プレビュー+ショーリール生成
├── previews/        カタログのプレビュー動画
├── catalog_showreel.mp4
└── README.md        このファイル
```

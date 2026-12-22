# 出典詳細：注釈・写真・ループ・表紙・章・札（2026-12-21収集）

`motion_graphics_sources_2026-12-21.md` の主題別詳細。出典URL・要点・reelkitへの落とし込みを原文のまま保持する。当時の出典・落とし込みの記録であり、後段で変わった判断・数値は本編を正とする。

## 注釈マーク（図形・線の動き）

- Cursa「Shape Animation Techniques」
  https://cursa.app/en/page/shape-animation-techniques-reveals-morphs-and-trim-paths-style-motion
  要点: 図形アニメーションは reveal / morph / 線の draw-on の3型。
  線は Trim Paths 式に表示割合を0→100%へ動かす。下線・軌道の点・
  パルスリングは主動作を支える二次要素で、主動作より単純にする。
  → `annotation_marks` の下線・丸・矢印・チェックの draw-on。
- Vox Style「Vox-Style Motion Graphics」
  https://vox.style/blog/vox-style-motion-graphics
  要点: 丸・矢印・下線・括弧が写真の上に描かれて顔・細部・数字を指す。
  注釈の描画は8〜15フレーム目安、アクセント色は1本に1色。
  動く要素はナレーションの説明のためにあり、装飾ではない。
  → mark_dur 既定0.45秒、注釈色はテーマ accent 1色、文字は静止。
- FrameNotion「Handwritten Annotation Effects」
  https://framenotion.com/blog/motion-design-ideas-for-handwritten-annotation-effects
  要点: 手書き注釈は実際のメモの順序で描くと手で書いているように見える。
  1つを1〜2秒保持し、30秒に3〜4個まで。色は既定の赤でなく
  ブランド配色に合わせる。
  → 決定的な小さな揺らぎ（wobble）、保持は読書目安、テーマ色使用。

## 写真の扱い（Ken Burns）

- Hiroska「Ken Burns effect」
  https://hiroska.com/blog/ken-burns-without-the-slideshow-look
  要点: 大きな動きはスライドショーに見える。5〜6秒で10〜20%の
  寄りが目安。方向には意味を持たせ、被写体を横切らない。
  連続する写真では寄る・引く・流すを交互にする。
  → `photo_drift` の zoom 目安と `drift_direction` ローテーション。
- TimelapsePhoto「Ken Burns Effect」
  https://timelapsephoto.art/blog/ken-burns-effect-guide
  要点: 顔は108〜115%、風景は115〜125%まで。1枚4〜7秒、
  pan は画面幅の3〜8%。ease-in-out 必須で、等速は素人っぽさの元。
  素材解像度を超えて寄ると甘くなる。
  → zoom/pan の検証範囲、easing="move"、`photo_drift_plan` の警告。
- Akilima「photo-slideshow」
  https://www.akilima.tech/skills/iart-ai/ecommerce-video-skills/photo-slideshow
  要点: 縦横比の違う写真は決して伸ばさない。ぼかした拡大コピーで
  余白を埋める blurred pad が既定。pan で空の縁を出さないよう
  開始倍率に余裕を持たせる。
  → fit="blur_pad"、cover 切り取りで縦横比を維持。

## ループ設計

- Deus Video「How to Make a Seamless Video Loop」
  https://deus.video/resources/how-to-make-a-seamless-video-loop/
  要点: 最後のフレームが最初へ自然につながること。構図・被写体位置・
  動きの方向と速度・明るさ・色が継ぎ目で一致しないと跳ねる。
  一致フレームを末尾に重複させると一瞬止まって見える。
  → `seamless_loop` は位相 t/duration で描き、末尾は先頭の1つ手前。
  `seam_difference` で先頭・末尾の差を測れる。
- Domer「Seamless Loop Videos for Shorts and Reels」
  https://domer.io/blog/seamless-loop-videos-shorts-reels-ai-workflow
  要点: 継ぎ目を破るのは動き・明るさ・音・物語の期待の4つ。
  音の残響や拍の途中での切断は再開を告げる。ループは後付けでなく
  最初から設計する。
  → 既定は効果音なし＋明示的無音トラック、BGM は fade_out=0 で
  周期に合う曲を選ぶ注意書き。
- FlipAnimation「Looping Animation」
  https://flipanimation.app/guides/looping-animation/
  要点: ループの型は定位置の周期・wrap-around・往復・リセット隠し・
  morph。壊れる原因の多くはフレーム計算で、先頭フレームの重複と
  継ぎ目での歩幅の不均一。
  → style=orbit / wrap / pulse / morph。wrap は間隔が周期を割り切る。

## 表紙／カバー

- FrameMotive「Shorts, Reels & TikTok Thumbnails」
  https://framemotive.com/guides/video-thumbnails
  要点: フィードでは1フレーム目が表紙。カバーはプロフィールグリッド等で
  効く。1080×1920で作り、顔と文字は中央3:4帯（1080×1440）に収めると
  グリッド切り取りで切れない。1被写体1メッセージ、大きな数語、
  シリーズで同じ型を使う。
  → `cover_frame` は中央3:4帯と Reels 安全ゾーンの両方に収め、
  `cover_text_check` は2行・16文字目安を点検。
- Orelon「Designing Cover Frames for Shorts and Reels」
  https://orelon.ai/blog/cover-frames-shorts-reels-design-workflow
  要点: 表紙文字は画像が持っていない情報を足す。3〜5語、画面高の
  8〜10%程度の大きさ、太く高コントラスト、忙しい背景には帯を敷く。
  画像の繰り返し（ピザの絵に PIZZA）は情報を足さない。
  → 大きな文字＋アクセント帯1本、写真上では暗くして白文字。

## 注釈オーバーレイのタイミング

- FrameNotion「Motion Design Ideas for Handwritten Annotation Overlays」
  https://framenotion.com/blog/motion-design-ideas-for-handwritten-annotation-overlays
  要点: 手書き注釈は実時間で描く手の動きを真似る。描画0.3〜0.8秒、
  消える前に0.5秒以上保持、小さな揺らぎを残す。1ショットに
  オーバーレイ1つ・仕事1つ。描画の着地はビート・カット・
  ナレーションの言葉に合わせ、無音でも伝わるか確認する。
  → production の annotation オーバーレイと
  `annotation_timing_check`（描画・保持・同時重なり・個数・1色）。
- Zella「How to Animate a Text Highlight in a Video」
  https://zellahq.com/blog/animated-text-highlight-effect-video/
  要点: 描かれていく強調は手の動きを真似、目が動く端を追う。
  1行あたり約0.55秒、始める前に短い静止を置いてタイトルの登場と
  競わせない。強調は言い終わりより前に描き終わると句読点のように
  閉じる。形で意味が変わる（帯=覚えてほしい節、下線=用語の定義、
  枠=行動してほしいもの）。
  → draw_duration 既定0.45秒、対象の登場後に start を置く原則。
- Woven Video「How to Draw on a Video」
  https://www.woven.video/guides/draw-on-video
  要点: 描画は対象を名指す言葉で始め、1秒ほどで終え、見えるだけ
  保持してから消す。同じ仕事には同じ筆・同じ色を使い続けると
  意味を覚えてもらえる。動くショットではマークが対象から外れる。
  安全ゾーンの内側に置く。
  → 注釈色1色・安全ゾーン警告・顔範囲警告、fade で消す既定。

## 終わりを最初へ戻す（ループするエンドページ）

- Asendify「How do I loop a Short so the end flows back to the start?」
  https://www.asendify.co/blog/how-do-i-loop-a-short-so-the-end-flows-back-to-the-start/
  要点: 最後の絵を最初の絵に合わせ、音の継ぎ目をきれいにし、
  最後の言葉が最初の言葉へ戻るようにする。1フレーム目は最後でも
  あるので2回働く必要がある。ループは視聴体験を良くするが
  視聴時間の倍増を保証する小細工ではない。
  → `looping_end_page` / production の loop_end_card。
  尺が周期で割り切れない場合の警告。
- AutoAIShorts「How to End a Short So It Loops or Converts」
  https://www.autoaishorts.com/blog/shorts-ending-techniques
  要点: 終わりは2つ目のフック。仕事は1つに絞る（ループ・
  フォロー・次回予告を全部やらない）。暗転、静止ロゴのエンド
  カード、要約、盛りだくさんのCTAは終わりを浪費する。
  最初の絵を最後に複製するのが継ぎ目を消す一番簡単な方法。
  → 静止ロゴで止めず周期運動を続けるエンドページ。
  コールバックの言葉で意味でも閉じる原則。
- ShortsFire「How To Push Average View Duration Above 100%」
  https://shortsfire.com/blog/how-to-push-average-view-duration-above-100
  要点: 直線ではなく円として設計する。途中で入っても分かるフック、
  最初へ戻す終わり、継ぎ目を隠す絵と音の連続性。最後と最初の
  フレームを一致させる、終わりに暗転を置かない。
  → 同上。先頭フレームを末尾に重複させない既存ルールと接続。

## 注釈は対象の実測矩形に錨を打つ

- CutbackVideo「VOX-STYLE-CHARACTERISTICS」
  https://github.com/cutbackvideo/automate-video-editing-distribution/blob/HEAD/vox-video/references/VOX-STYLE-CHARACTERISTICS.md
  要点: 動きは情報を運ぶ時だけ。1つの瞬間に新しい考えは1つ。
  注釈（gesture）は言葉がその細部を名指す時に、具体的な細部へ
  描く。入る順序＝読む順序＝ナレーションの順序。
  → 注釈対象を手書き矩形ではなく、実際に描かれた文字の実配置
  （行・部分文字列の実測矩形）から取る target_from。
- SkillMD「Video Annotations」
  https://skillmd.com/skills/isaac-flath/video-annotations
  要点: 注釈は話者のメッセージを補強するもので装飾ではない。
  強調の下線・丸は文中の1つのキーワードへ。座標は実物から検出
  するが、何を注釈するかは編集判断で、自動化しない。
  30秒に3〜6個まで、ゼロが正しいこともある。
  → target_text でキーワードだけを対象にする形。何を指すかは
  レシピに明示し、自動選定はしない。個数の既存点検は維持。

## 終わりは最初へ戻す。ただし既定は変えない

- Hiroska「How to end a video: outros, end cards and loops」
  https://hiroska.com/blog/how-to-end-a-video
  要点: 終わりは約束を果たす場所。コールバック（最初の絵・言葉へ
  戻る）とループが効く。エンドカードは1メッセージ。縦型ショートは
  カード自体が要らないことも多い。暗転は重みが要る作品向け。
  最後のフレームを静止画として確認する。
- Viralari「What Is a Looping Video?」
  https://viralari.com/glossary/looping-video
  要点: 最後の瞬間が最初へつながる編集。継ぎ目は撮影前に計画し、
  絵と音の両方を合わせる。エンドカードや長いサインオフは
  ループを壊す。CTA が要るなら本編の中に置く。
  → end_card に style="loop" を統合し、レシピ全体の既定は
  end_card_style で明示的に寄せられる形にした。既定そのものは
  static のまま変えていない（既存レシピの絵を黙って変えないため。
  影響範囲は明示したレシピだけ）。loop への暗転・CTA 重ねは
  end_card_plan_check で警告する。CTA 5秒・暗転1回の既存ルールは
  ループとは別設計として維持。

## 章プログレス

- Asendify「How do I make an animated progress bar in After Effects
  to keep viewers watching?」
  https://www.asendify.co/blog/how-do-i-make-an-animated-progress-bar-in-after-effects-to-keep-viewers-watching/
  要点: バーは全体・章・手順のどれを伝えるか先に決める。章ごとに
  分け、等速（linear）で進める。プレイヤー操作部の近くに置かない。
  進捗バーが保持率を上げるという根拠は確認できていないので、
  自分のグラフで比べる。
  → progress_segments オーバーレイ／単体クリップ。等速、安全ゾーン
  上端のすぐ内側、章2〜5個の点検。根拠が無いことは原則として明記。
- Asendify「How do I structure a how-to video so viewers stay for
  step 5?」
  https://www.asendify.co/blog/how-do-i-structure-a-how-to-video-so-viewers-stay-for-step-5/
  要点: 手順の数を先に伝え、章と進捗表示で現在地を示すと、
  次へ進む理由になる（segmenting / signalling 原則）。
  → 章ラベル「2/3 マスター」の札。手順・章がある作品でだけ使う。

## 章はセグメントの機械的な列ではなく、意味のまとまり

- The Bullseye「12 Explainer Video Techniques Backed by Research」
  https://thebullseye.sg/explainer-video-techniques-research
  要点: signalling（声が名指す要素をその瞬間に指す）と
  segmenting（1章1つの考えに分ける）が、保持・転移を上げる
  研究の裏付けがある。章は意味の切れ目で分け、同じ設計を
  繰り返す。
  → セグメントに chapter の印を置くとそこが章の始まりになり、
  印の無い後続は同じ章へ入る chapters_from_segments。
  印が無ければ各セグメントを章とし、同名の隣接はまとめる。
  境界は転換の重なりを差し引いた全体時刻で測る。
- Machino AI「Designing Multimodal Video Chaptering with
  Constrained Temporal Segmentation」
  https://www.machinoai.in/concepts/ml-system-design/designing-multimodal-video-chaptering-with-constrained-temporal-segmentation
  要点: 章はショット変化の列ではなく、再生時間全体を順序付きに
  分割したもの。カメラカットが自動で章になるわけではなく、
  話題の切れ目が章になる。章は重ならず連続し、最初は0、
  最後は全体尺。
  → 自動生成でも章は連続分割にし、エンドカードは印が無くても
  「終わり」として分ける。何が章かは chapter の印で人が決め、
  話題判定の自動化はしない。
- Motion Parcel「Chapter Title Animations」
  https://motionparcel.com/categories/chapters
  要点: 章タイトルは実構造がある動画向け。位置・文字サイズ・
  登場・退出を一度決めて全章で再利用し、番号と言葉だけ変える。
  画面上の章と進捗バーは同じ話をする。
  → top-level の progress_segments で全セグメントへ同じバーを
  自動配置し、ラベルは章の印／テロップから導く。既定は無効のまま
  （手順・章がある作品でだけ opt-in）。

## 注釈は、声が名指す言葉の瞬間に合わせる

- Teaching@Sydney「Some design considerations for videos:
  Segmentation, synchronicity and signaling」
  https://educational-innovation.sydney.edu.au/teaching@sydney/design-considerations-videos-segmentation-synchronicity-signaling/
  要点: 矢印・ハイライト・注釈などの視覚キューは、ナレーションと
  同期した時に効く。話者が「ここ」と言う瞬間に要素を丸で囲む。
  → keyword_caption を production オーバーレイ化し、注釈の
  target_from でキーワードの実配置矩形を指せるようにした。
  sync 指定では注釈の描画完了がキーワードの発話開始に合うよう
  start を自動で置く。
- SubtitlesFast「Animated karaoke subtitles editor」
  https://subtitlesfast.com/blog/animated-karaoke-subtitles-editor-make-word-by-word-highlights
  要点: ハイライトは発話より1〜2フレーム先に着地すると
  反応が良く見える。塊は小さく、長い文は自然な切れ目で分ける。
  弾みは105〜112%程度を要所だけ。
  → 既存の1フレーム先行とキーワード弾みを production 側でも維持。
  強調は1文1〜2語の点検もそのまま入る。
- IMG.LY「Word-by-Word Captions and Video Reframing in CE.SDK」
  https://img.ly/blog/word-by-word-captions-crops-follow-speaker/
  要点: キャプションは言葉ごとの時刻を持ち、今話している言葉・
  過去・未来で見た目を分ける。キーワードの強調はその言葉に
  付いたまま残る。
  → layout["tokens"] に言葉ごとの矩形・at・dur・keyword を持ち、
  注釈対象と同期の両方に使う。

## 名前・出典の札（lower_third）

- Shot Tempo「Motion Graphics for YouTube: A Scene-by-Scene Guide」
  https://shottempo.com/blog/motion-graphics-for-youtube/
  要点: 誰が話しているかは lower third で名指し、引用は出典の
  要所をハイライトして示す。タイトル・章・lower third の設計は
  動画をまたいで再利用する。
  → lower_third パターン（カタログ60）と production
  オーバーレイ。左のアクセント帯＋名前＋肩書き／出典。
  安全ゾーン下寄り・左寄せ、face_box があれば顔を避ける。
  注釈の target_from でも指せる。

## 章タイトル札は、バーと同じ話をする

- LowerThirds「Video title cards and chapter headings: what to write」
  https://lowerthirds.app/blog/video-title-cards-chapter-headings
  要点: 題字の仕事は視聴者の問いへの答えで分ける（何の動画か＝
  冒頭タイトル、今何をしているか＝章見出し、誰か＝lower third）。
  見出しは構造（Part Two）ではなく内容（何をする章か）を書き、
  関連する見出しは同じ文型でそろえる。登場アニメーションが
  終わった後に読めることが大事で、尺に万能の答えはない。
  → chapter_title パターン（カタログ61）と production の自動配置。
  番号・ラベルは章バーと同じ chapters_from_segments から取り、
  バーと札で同じ話をさせる。エンドカードには既定で出さない。
- reelcn「Chapter Title」
  https://www.reelcn.dev/docs/components/chapter-title
  要点: 番号付き章カードが映像の上にワイプで入って去る型。
  使い所は節の切れ目と「次に何を見るか」の名指しで、話者の
  名前には使わない（lower-third の仕事）。
  → 番号（01 / 03）＋タイトル＋補助行の札にし、名前札とは
  仕事を分けた。同じ位置・同じ入り方を全章で繰り返す。
- Cursa「Titles and Simple Graphics」
  https://cursa.app/en/page/titles-and-simple-graphics-readable-text-that-supports-the-video
  要点: 題字の役割は orient / label / emphasize / guide。
  章カードは orient、lower-third は label。短く、読める時間を
  置く（title card 2〜4秒、lower-third 3〜5秒が目安）。
  → 札の既定尺2.4秒＋読書目安の点検（chapter_title_check）。

## 注釈マークは描いた逆向きに消す

- Apple Motion「Write On behavior」
  https://support.apple.com/en-bw/guide/motion/motn173b4e98/mac
  要点: 線の描画には Draw / Erase / Draw and Erase があり、
  Erase は描き終わった線を時間の中で消していく。方向も
  Forward / Reverse を選べる。
  → annotation の exit_style: "erase" は描画 progress を
  逆向きに戻す形にした。下線は右から左へ、丸は描いた逆順に、
  矢印は先端から戻る。既定は従来通り fade で、明示した時だけ
  erase にする（既存レシピの絵を変えない）。
- whiteboard-animation（MCP Field）
  https://mcpfield.com/en/skills/whiteboard-animation
  要点: 区切りの消し方は wipe か reverse-draw（線を逆に
  消していく）。消し方の文法をそろえると画面が散らからない。
  → 注釈の退出は erase 1型にそろえ、wipe のような別系統は
  増やさなかった（reveal 系統1〜2つの既存ルールと同じ考え方）。

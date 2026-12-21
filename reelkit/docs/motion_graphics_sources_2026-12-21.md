# モーショングラフィックス ノウハウ収集メモ（2026-12-21）

あきのり指示「ウェブ上に転がってるいろんなノウハウをモーショングラフィックに
関するノウハウを収集して、スキルにどんどん入れていきたい」への第1弾。
Google検索・公開ページ中心（SNS直接調査なし）。出典の要点と、
reelkit への落とし込み先を記録する。数値は出典の目安であり、
場面の意味で調整する（速さに意味を持たせる既存ルールが優先）。

## 出典と要点

### 動きの原則（イージング・タイミング・予備動作）

- Adobe「12 animation principles with examples」
  https://www.adobe.com/in/creativecloud/roc/blog/video/animation-principles.html
  要点: Disney の12原則。anticipation（予備動作で読みやすく）、
  follow through / overlapping（全部が同時には止まらない）、
  slow in/out、arc（直線より曲線）。
  → `hook_title` の予備動作、`count_up` の着地の余韻、
  イージング体系の根拠。
- Material Design「Customization」
  https://material.io/design/motion/customization.html#sequencing
  要点: 速さは duration と easing で決まる。stagger は群に短い遅延を
  付けて注意を順に集める。overshoot（行き過ぎて戻る）も選択肢。
  → `EASINGS` の standard / emphasized トークン、`stagger_delay`。
- Paraplex「Motion fundamentals」 https://app.paraplex.ai/skills/motion-fundamentals
  要点: 登場=ease-out、退出=ease-in、画面内移動=ease-in-out、
  linear はループ専用。stagger は30〜50msで一つの身振り、
  60〜100msで数える感じ、全体は約0.8秒で頭打ち。
  タイトルは最後の文字が着いてから1.5〜2秒読めること。
  → `get_easing` の用途名（enter/exit/move）、`stagger_delay` の cap、
  `reading_hold_seconds`。
- Verified Skill「motion-graphics-for-video」
  https://verified-skill.com/skills/2boysfromtown/2bft-video-editor/motion-graphics-for-video/versions/1.0.0
  要点: timing と spacing が最初。overshoot は約110%が目安。
  軽いものは弾み、重いものはゆっくり。二次アニメーション
  （カードが着くとアイコンが弾む）。
  → 既存 bounce/word_switch の確認材料。重さの考え方は SKILL.md へ。

### 文字アニメーションの型

- Paraplex「Typography in motion」 https://app.paraplex.ai/skills/typography-in-motion
  要点: 階層を先に決める。分割は読むもの=言葉、質感=文字、段落=行。
  行80〜150ms、言葉40〜80ms、文字15〜35msの stagger。
  reveal の型ごとに意味が違う（mask=編集的、tracking-in=高級、
  pop=遊び、blur=静か）。1作品に reveal は1系統、多くて2系統。
  退出は登場の0.6〜0.8倍の速さ。
  → `mask_rise_lines` / `tracking_in` の追加と stagger 目安。
- GitHub「AE_TRENDS_CATALOG」
  https://github.com/IWanttoRest/video-factory/blob/HEAD/docs/AE_TRENDS_CATALOG.md
  要点: Mask Line Reveal（行がマスクからせり上がり、3〜6フレームずらし、
  任意でぼけ4〜8pxが収束）。Tracking-In（字間0.3em→0.02em）。
  Count-Up Number、Punch Zoom（1→1.12→1.09）。
  → `mask_rise_lines`（blur 付き）、`tracking_in`、`count_up`、
  `hook_title` のパンチズーム量。
- ARTSTECH「DaVinci Resolveでプラグインを活用してハイクオリティな
  タイポグラフィを作る方法」 https://www.artstech.net/column/12025
  要点: 余白が文字を強くする。文字は「どう動くか」より「どう止まるか」。
  静止状態を100%完成させてから登場を考える。数字は大きく説明は小さく。
  意味に合った動き（UPは上へ、EXPANDは字間）。2〜4フレームずらしで
  リズムと視線誘導。動き続ける文字は読みにくい（登場→静止→退出）。
  → SKILL.md の原則追記、`count_up` の大小設計。

### 縦型ショートの作法（フック・安全ゾーン・無音）

- Opcode「The 15 rules of an effective social media video ad」
  https://opcodevideo.com/the-15-rules-of-an-effective-social-media-video-ad/
  要点: 最初の3秒で提示。1フレーム目から文字、すぐ動く、長い導入や
  ロゴアニメーションを前に置かない。無音前提で設計し、音で喜ばせる。
  字幕は1〜2行、大きく高コントラスト。
  → `hook_title`（1フレーム目から文字）、SKILL.md のフック原則。
- Solid Labs「Social Media Safe Zones (2026)」
  https://www.solidlabs.com/social-safe-zones
  要点: Meta の Reels 広告ガイドは上14%・下35%・左右6%を
  文字・ロゴ・重要要素から空けるよう案内（広告向け数値だが、
  通常投稿にも同じUIが重なる）。文字の端で測る。
  → `platform_safe_zone` / `rect_in_safe_zone`。
- DataField「Chapter 23 — Key Takeaways」
  https://datafield.dev/video-production/part-05/chapter-23/key-takeaways.html
  要点: フックは最初の約2秒。視覚・言葉・文字・未解決の問いを点検。
  最良の瞬間を前に持ってくる。中央の柱を守る。
  → SKILL.md のフック点検項目。

### 音との同期

- SkillMD「Sound And Music Sync」
  https://skillmd.com/skills/skillmedev/sound-and-music-sync
  要点: BPMからビートグリッドを作り、カットをビートに置く。
  whoosh は切替の3〜5フレーム前に始めて尾をカットに合わせ、
  impact は着地フレーム、riser は出現前の10〜20フレームで育てて
  出現で解消。1転換に効果音は1つ。ナレーション中は音楽を下げる。
  → `beat_grid`、効果音 `riser` / `impact` の追加と配置目安。
- Infinite Creation「Sound Design for Video: Whooshes, Risers, and Impacts」
  https://infinitecreation.io/tutorial-sound-design-video
  要点: whoosh=移動、riser=予備、impact=到達の重さ。
  効果音の transient（立ち上がり）をカット・着地に正確に合わせる。
  → `impact` の合成（低い唸り＋破裂）と SKILL.md の音の原則。

## 今回見送ったもの（理由）

- Variable font のウェイトアニメーション: 日本語6択フォントは
  可変フォントでないため。フォント追加の判断が要る。
- 3Dカメラ風テキスト移動・2.5Dパララックス: PIL合成では質が
  出にくく、生成動画側の領分。必要になったら別途。
- グリッチ／RGBずれ: 出現の数フレームだけなら有効だが、
  ノキアの世界観に合う場面が限られる。型としては未実装。
- チャート描画（棒・折れ線）: 数字提示は count_up で足りる間は保留。
  データを見せる企画が出たら追加する。
- 音声波形からの自動ビート検出: まず beat_grid（BPM手入力）で運用し、
  必要性が見えたら検出を足す。

## 第2弾（2026-12-21 言葉単位キャプション強調・退出の標準化）

### 言葉単位キャプション強調

- Zella「Word-by-Word Captions for Reels and TikTok」
  https://zellahq.com/blog/word-by-word-captions-that-retain/
  要点: 静止した字幕は話すより速く読み終わって飾りになる。言葉単位だと
  数百msごとの小さな動きが続き、読む速さが話す速さにそろい、
  今話している語の強調で無音でもリズムが伝わる。強調は1行に1〜2語、
  名詞と数字。絵文字は1行に1つまで。
  → `keyword_caption`（karaoke/pop/highlight）、
  `caption_emphasis_check`（1文1〜2語・強調40%以下）。
- Asendify「How do I use text animation to emphasise key lines」
  https://www.asendify.co/blog/how-do-i-use-text-animation-to-emphasise-key-lines-without-slowing-the-edit/
  要点: 動かすのは要点を担う語だけ、周りは止める。動きは声に合わせ、
  数フレームの短い登場＋読める保持。外しても失うものが無ければ外す。
  → キーワードだけ弾ませ周りは静止、弾み0.25秒。
- VALORAE Arc「Short-form captions: styling and timing」
  https://www.valoraearc.com/blog/captions-for-short-form-video
  要点: 1〜3語ずつ発話のリズムで切り替える。少し早い方が少し遅いより
  自然。最後の塊は音が終わっても短く保持する。強調は要点の2〜3語。
  → トークン時刻の1フレーム先行（lead）、文末の保持。
- CutFast「Short-Video Subtitle Emphasis Styling 2026」
  https://cutfa.st/en/blog/subtitle-emphasis-styling-cutfast-method-2026
  要点: 強調の型はキーワード色替え／弾む語（1.2〜1.5倍、0.25秒）／
  語単位の拡大。1本に使う型は2つまで。強調文字数は文の40%以下。
  → 弾み倍率と時間、強調比率の上限。

### 退出の標準化・シーン受け渡し

- anymotion「motion-graphics SKILL.md」
  https://github.com/mushfiqp/anymotion/blob/HEAD/skills/motion-graphics/SKILL.md
  要点: 退出は登場の60〜80%。登場は「どこに住むか」を教えるが、
  退出は「去った」確認だけなので速くてよい。同じ速さだと粘って見える。
  退出は ease-in（加速）、登場は ease-out。
  → `exit_duration`（既定0.7倍）、`exit_transform` の型一覧。
- SkillMD「Motion Design」
  https://skillmd.com/skills/yogvidwankhede/motion-design
  要点: 退出120〜180ms・加速、登場200〜300ms・減速。登場の曲線を
  退出に使うのが一番多い失敗。退出は登場の60〜70%。
  → 退出イージングは exit 固定。
- motion-doctrine（HyperFrames）
  https://dokki.one/skills/heygen-com/hyperframes/.agents/skills/motion-doctrine
  要点: 前シーンの退出が次シーンの登場を決める。軸・方向・速度をそろえ、
  両側とも動きの途中で切る。静止してから切ると勢いが死ぬ。
  支配的な方向は1つに決め、変えるのは意味がある時だけ。
  → `scene_handoff`（rise/slide_left/zoom/fade_blur、overlap既定0.4）。
- HyperFrames「motion.md」
  https://shahbazac.com/skills/hyperframes/f/bcf955c0d522.html
  要点: 退出は登場より40〜50%短い。次の要素は前の30〜50%で始める
  （完全な順番待ちは機械的、全同時は安っぽい）。読む行は静止保持の
  あと、ぼけ＋フェードで語ごとに去るのも型。
  → overlap の目安0.3〜0.5、blur_out。

### 第2弾で見送ったもの（理由）

- 単語タイミングの自動取得（強制アライメント）: TTS生成側は文単位の
  尺しか返さないため、まず文字数比例の推定＋明示 at の上書きで運用。
  ずれが気になる企画が出たらアライメントを足す。
- グラデーションのキーワード: 背景次第でコントラストが落ちやすく、
  単色アクセント＋下線で足りる間は保留。
- 絵文字の強調: 1行1つまでという目安はあるが、フォント6択で絵文字が
  描けない環境があるため型には入れない。
- 一語だけ巨大表示（Beast型）: word_switch_icon で既に近い形ができる。

## 第3弾（2026-12-21）シーン尺自動配分・キャプション安全ゾーン

- SkillMD「Kinetic Typography」
  https://skillmd.com/skills/skillmedev/kinetic-typography-2
  要点: 登場・静止・退出を分けて尺を配分し、登場／退出時間を読書時間に
  含めない。登場は目安0.25〜0.5秒、退出は登場以下にし、静止時間は
  文字量から確保する。
  → `plan_scene_timing`（entranceを0.25〜0.5秒に収め、stagger込みの
  入り切り時刻から静止＝読書目安を数え、退出は登場以下）。
  bounce_lines / mask_rise_lines / hook_title / exit_lines /
  scene_handoff の duration・exit_at・switch_at 省略時に自動配分。
  production の box_caption は `timing="auto"` で同じ計算を使う。
- ZynoClip「Caption Safe Zones」
  https://zynoclip.com/learn/caption-safe-zones
  要点: Reelsの安全ゾーンは上14%・下35%・左右各6%を空ける目安。
  キャプションは安全帯の下寄り、画面上から約60〜65%付近に置き、
  最大2行程度にする。
  → `caption_safe_placement`（中心62.5%目標、箱が大きい場合は
  安全帯下端を優先して上げる）と、production box_caption の既定
  anchor="safe_caption"。face_box があれば顔ガードと両方満たす位置へ
  ずらし、2行超え・安全ゾーン外・顔重なりは警告する。
- SkillMD「Video Shorts」
  https://skillmd.com/skills/ericrisco/video-shorts
  要点: 視覚変化は意味の切れ目に合わせる。数秒ごとの変化は目安に
  すぎず、速いカット自体を目標化しない。
  → SKILL.md の原則へ。scene_handoff の切り替え時刻も固定間隔では
  なくAの読書目安から決める。
- Nagel Labs「Cut Every 1-4 Seconds: Pacing Science or Folklore」
  https://libi.nagellabs.com/blog/cut-every-1-4-seconds-pacing-science-folklore
  要点: 固定間隔で切る作法は根拠が弱く、変化は内容の切れ目に
  合わせる方がよい。目安の間隔を機械的に守らない。
  → 同上。「速さは意味を持たせる」既存ルールの裏付けとして記録。

### 第3弾で見送ったもの（理由）

- 安全ゾーンのプラットフォーム別数値の追加（TikTok / Shorts 個別）:
  投稿先は主にInstagramで、Reels目安で足りる間は保留。
  platform_safe_zone に足す形で拡張できる。
- 顔位置の自動検出をproductionレシピへ組み込むこと: 検出は
  face_guard 側の仕事で、レシピには face_box を渡す形にした
  （素材ごとに代表フレームが違うため、自動化は誤検出の点検が要る）。
- 尺不足時の自動短縮（文の自動分割）: 文を分ける判断は台本側。
  plan_scene_timing は警告を出すところまで。

## 第4弾（2026-12-21）注釈・写真・ループ・表紙・音

### 注釈マーク（図形・線の動き）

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

### 写真の扱い（Ken Burns）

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

### ループ設計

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

### 表紙／カバー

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

### 音の設計

- MyFacelessReels「Music and Sound Design for Faceless Reels」
  https://myfacelessreels.com/blog/faceless-reels-music-and-sound-design
  要点: 声の間は音楽を12〜18dB下げる。統合ラウドネスは約-14 LUFS、
  トゥルーピーク-1 dBTP目安。山場の前に意図的な無音を1つ置く。
  声の下に歌詞入りの曲を置かない。
  → bgm の voice_windows / duck_db、`mix_levels`、
  `silence_before_payoff`、normalize オプション。
- Domer「Viral Video Sound Design」
  https://domer.io/blog/viral-video-sound-design-ai-music-workflow
  要点: 音は声・効果音・音楽の三層で、声が最優先。山場前の
  0.5秒の無音が効く。-14 LUFS / -1 dBTP目安、スマホスピーカーで確認。
  → 同上。無音は明示的な無音トラックの上で作る既存ルールと接続。

### 第4弾で見送ったもの（理由）

- 2.5Dパララックス（写真の前景・背景分離）: 第1弾でも見送り。
  切り抜き品質に依存し、PIL合成では縁が荒れやすい。生成動画側の領分。
- 色・背景の全面アニメーション（グラデーション移動等）: 既存の
  color_wash / color_cycle / flow_field で足りる間は保留。
  文字の可読性を落とす背景の動きは入れない。
- ラウドネスの2パス測定: まず1パスの loudnorm（normalize=True）で
  運用し、ずれが問題になったら測定パスを足す。
- 表紙の自動生成（動画から最良フレーム選定）: フレーム選定は
  目視が正の既存ルール通り人が選ぶ。cover_frame は選んだ絵に
  文字を置くところまで。

## 第5弾（2026-12-21）注釈のproduction接続とループするエンドページ

### 注釈オーバーレイのタイミング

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

### 終わりを最初へ戻す（ループするエンドページ）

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

### 第5弾で見送ったもの（理由）

- 注釈対象の自動追跡（動く対象へのキーフレーム追従）: 対象検出の
  誤りがそのまま絵の誤りになる。まず静止対象への矩形指定で運用し、
  必要性が見えたら face_guard 側の検出と接続する。
- 蛍光ペン帯（highlighter）の新マーク追加: keyword_caption の
  highlight 形式と役割が重なるため、注釈は既存4種のまま。
- 逆再生ループ・隠し転換（手で覆う等）: 生成動画側の撮影・生成の
  領分で、reelkit の合成では作れない。原則としてメモに残すのみ。
- 終わりのCTA自動生成（フォロー誘導文の自動挿入）: 終わりの仕事は
  1つに絞る原則と、投稿判断は人がする既存ルールにより自動化しない。

## 第6弾（2026-12-21）

第5弾の候補2件（注釈対象を実配置から取る、loop_end_card を
end_card の既定へ寄せるか）と、章プログレスの追加収集。

### 注釈は対象の実測矩形に錨を打つ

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

### 終わりは最初へ戻す。ただし既定は変えない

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

### 章プログレス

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

### 第6弾で見送ったもの（理由）

- end_card の既定を loop に変えること: 既存レシピの絵が黙って
  変わる。style / end_card_style の明示で寄せる形にし、既定は
  static のまま。寄せるかどうかは作品ごとの判断（終わりの仕事は
  1つ。CTA が仕事の作品ではループにしない）。
- 注釈対象の自動選定（何を指すかの自動判定）: 編集判断であり、
  誤りがそのまま絵の誤りになる。対象の矩形取得だけ自動化し、
  何を指すかは target_text 等で明示する。
- 進捗バーの常時表示を既定にすること: 章が無い作品では伝える
  情報がなく、保持率の根拠も確認できていない。opt-in のまま。
- 円形プログレス（カウントダウン型）: 一目で読みにくく、
  count_up と役割が重なるため見送り。

## 第7弾（2026-12-21）

第6弾の候補2件（章プログレスの chapters をセグメント構成から
自動生成する、注釈の target_from を keyword_caption の
キーワード位置へ広げる）と、名前・出典の札の追加収集。
Google検索・公開ページ中心で、SNSは直接叩いていない。

### 章はセグメントの機械的な列ではなく、意味のまとまり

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

### 注釈は、声が名指す言葉の瞬間に合わせる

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

### 名前・出典の札（lower_third）

- Shot Tempo「Motion Graphics for YouTube: A Scene-by-Scene Guide」
  https://shottempo.com/blog/motion-graphics-for-youtube/
  要点: 誰が話しているかは lower third で名指し、引用は出典の
  要所をハイライトして示す。タイトル・章・lower third の設計は
  動画をまたいで再利用する。
  → lower_third パターン（カタログ60）と production
  オーバーレイ。左のアクセント帯＋名前＋肩書き／出典。
  安全ゾーン下寄り・左寄せ、face_box があれば顔を避ける。
  注釈の target_from でも指せる。

### 第7弾で見送ったもの（理由）

- 章境界の話題判定による自動検出（音声・意味の解析）: 何が章かは
  編集判断で、誤りがそのままバーの誤りになる。chapter の印と
  セグメント構成からの生成までに留める。
- 進捗バーの常時表示を既定にすること: 第6弾と同じ理由で
  opt-in のまま。top-level 指定で全セグメントへ置けるようにした
  のは、手で同じ chapters を繰り返し書く手間を無くすため。
- 単語タイミングの自動取得（強制アライメント）: 第2弾と同じく、
  文字数比例の推定＋明示上書きで運用する。
- lower_third の自動表示（話者検出で出す）: 誰を名指すかは
  編集判断。レシピに明示した時だけ出す。

## 第8弾（2026-12-21）

第7弾の候補2件（章タイトル札の自動表示、keyword_caption の
キーワード時刻への効果音キュー）を実装した。

### 章タイトル札は、バーと同じ話をする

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

### 効果音は、見える変化に1つ・声より小さく

- SkilledCut「Sound Effects for Reels: Match Every Sound to a Move」
  https://skilledcut.com/blog/sound-effects-for-reels/
  要点: 効果音には見える理由が要る。pop は小さな出現
  （言葉単位キャプション、キーワードの札）に付ける。開始は
  動きと同じフレームか1〜2フレーム前、声より下に置く。
  上限は視覚変化1つに1つで、15秒なら3〜6個程度。全単語が
  pop するなら音をとても小さくするか外す（時計の針になる）。
  → keyword_sfx_cues はキーワードだけに pop、既定 volume 0.16、
  0.04秒先行、min_gap 0.45秒。sfx_plan_check で個数・間隔・
  音量を点検する。
- Everpop「YouTube Shorts Sound Effects」
  https://everpop.app/blog/youtube-shorts-sound-effects-sfx-guide
  要点: 文字の pop は声の15〜20dB下、強調キーワードや数字に
  付ける。全キャプション単語に付けるのが典型的な失敗。
  45秒で3〜6発まで、声の明瞭さが優先。
  → 強調は1文1〜2語の既存ルールが効果音の個数上限になる形。
  明示キューと重なる自動キューは落とす（1転換に1つ）。
- Otomusu「How to Add Sound Effects to Video」
  https://otomusu.com/en/columns/video-sound-effects-basics/
  要点: 効果音の置き所は転換・強調・文字の出現・オチの4つ。
  音のピークを出現の瞬間に合わせ、1〜3フレーム前にずらすと
  合って聞こえる。1分で3〜6か所、声より静かに。
  → lead 既定0.04秒。production では top-level "sfx": "auto"
  かオーバーレイ単位で有効化し、既定は無効のまま。

### 第8弾で見送ったもの（理由）

- 章札の全画面カード化: 映像を止める切れ目は転換とエンド
  ページが担っている。札は映像の上に重ねる見出しに留める。
- 章の変わり目への whoosh 自動配置: 転換の効果音と重なり
  やすく、1転換に1つの原則に触れる。明示キューで置ける。
- 全単語 pop の「カラオケ音」: 時計の針になるという出典の
  警告通り入れない。鳴らすのはキーワードだけ。
- 効果音の種類の自動振り分け（数字は chime 等）: 何をどう
  強調するかは編集判断。kind 指定で変えられる形に留める。

## 第9弾（2026-12-21）

第8弾の候補2件（章札の登場に合わせた明示キューの作例、
転換whooshを明示キューで置く型のproduction転換への接続）を実装した。

### 転換whooshはピークを合わせる

- Audio Composer「How to Add Whoosh Transitions in Premiere, On the Cut」
  https://audiocomposer.io/blog/whoosh-transitions-premiere/
  要点: whooshの最も大きい瞬間をカットに置き、開始はその前にする。
  ピーク位置は音ごとに違うので開始ではなくピークでそろえる。
  尾が次の台詞にかからないよう音量を整える。
  → transition_sfx_cues はピークをワイプ中央（apex）に置き、
  開始時刻を逆算する。peak="end"/"start" も選べる。
- Stradal Audio「How to make a whoosh」
  https://stradal-audio.com/en/tutorials/sound-design/how-to-make-a-whoosh/
  要点: 接近は長く離脱は短い非対称の音量形（ピーク前2/3・後1/3）。
  速いwhooshは全体300〜600ms。ピークはカットか1フレーム前。
  全カットに付けると3カットで耳が疲れる。
  → whoosh合成に length / peak_ratio を追加し、転換では
  長さ0.3〜0.9秒・peak_ratio 0.62。既定は無効で、
  意味のある転換だけ opt-in、転換ごとに sfx:false で切れる。
- Zella「How to Add Whoosh and Impact Sounds to Video Cuts」
  https://zellahq.com/blog/sound-design-at-cuts-whoosh-impact-riser/
  要点: whooshは転換をまたいで置き、長さは転換に合わせる
  （0.5秒の動きなら400〜500ms）。声の半分以下の音量。
  重要なカットだけ鳴らす。impactはカットのフレームちょうど。
  → 長さは転換尺に寄せ、音量既定0.22。impact指定時は
  立ち上がりをピーク時刻に合わせる。
- Opus Sounds「Whoosh & transition SFX guide」
  https://opussounds.directory/blog/whoosh-and-transition-sound-effects-for-video-editing
  要点: ピークを新しい画の1フレーム目に置くため数フレーム早く始める。
  動きの方向にパンする。転換音は台詞を覆わない。
  → パンは見送り（合成はモノラル中心のまま）。方向は
  矢印・シェブロンの向きを進行方向に合わせる既存ルールで担う。
- Cotorano「Whoosh Transition Sounds」
  https://bgm.cotorano.com/blog/whoosh-transition-sounds/
  要点: 速いスワイプは3〜8フレーム、スライド／ワイプは5〜12フレームの
  先行。同じ音の繰り返しはピッチ・音量の小さな変化で避ける。
  速く動く画にだけ付ける。
  → 連続する転換whooshは音量を少しずらす。静止→静止の
  継ぎ目には付けない（opt-inのまま）。

### 章札の登場音と優先順位

- 第8弾の出典（SkilledCut / Everpop / Otomusu）の続きとして、
  章札の登場も「見える変化」なので小さいpopを1つ置ける。
  ただし転換whoosh・キーワードpopと重なると1つの変化に
  音が2つになるため、優先順位を明示＞転換＞章札＞キーワードとし、
  ピーク同士が0.35秒未満の近い下位キューは落とす。
  → chapter_title_sfx_cues と sfx_cues_from_recipe の統合。
  作例は examples/recipe_chapter_transition_sfx.json
  （章札pop＋転換whoosh＋キーワードpop＋明示chime、素材不要）。

### 第9弾で見送ったもの（理由）

- whooshのステレオパン／ドップラー: 合成はモノラル中心で、
  スマホ再生では効果が小さい。方向は画の向きで示す既存ルール通り。
- 全転換への自動whoosh: 出典通り耳が疲れる。sfx="auto" は
  キーワードだけのままで、転換は明示 opt-in。
- riser＋whoosh＋impactの3層重ね: 1転換に効果音1つの
  既存ルールと衝突する。山場は明示キューで設計する。
- 章札の登場音の既定有効化: 章札自体が opt-in なので、
  音も chapter_titles の sfx 明示時だけ。

## 第10弾（2026-12-21）

### whooshピークをビートへ合わせる

- SkillMD「Sound And Music Sync」
  https://skillmd.com/skills/skillmedev/sound-and-music-sync-2
  要点: 先にビートグリッドを作ってカットを吸着させてから効果音を
  置く。音のピークは動きのピークの瞬間に合わせ、whooshは
  スワイプの3〜5フレーム前に始めて尾をカットに着地させる。
  強調はダウンビート、通常の転換は任意のビート。1転換に1音。
  → transition_beat_check でピークのずれを点検し、
  snap_to_beat でピークを最寄りビートへ寄せる（上限0.1秒）。
- Neathue「How to Edit Video to the Beat of the Music」
  https://neathue.com/blogs/learning/how-to-edit-to-the-beat
  要点: ビートを先に刻み、カットを吸着させる。強いビートだけ
  転換・効果音で強調し、全ビートには付けない。whooshの
  最も大きい点はビートの数フレーム前に置いて新しい画で解決させる。
  カットを1〜2フレーム前に置くと勢いが出る。
  → ずれは符号付き（beat_offset_seconds）で返し、前倒しの
  判断ができる形にした。点検は音を増やさない。
- Ajapa Reporter「How to Use Transition Sounds」
  https://ajapareporter.com/how-to-use-transition-sounds-in-music-lesson-and-cover-videos/
  要点: 硬いカットは0.3〜0.6秒の短いwhoosh、話題の切り替えは
  1〜2秒のriserを新しい画で終わらせる。音量は主音声の6〜10dB下。
  120bpmなら1ビート0.5秒で、0.5秒のwhooshがちょうど収まる。
  → 長さ・音量は転換の種類と意味で分ける既定にした。
- Infinite Creation「Sound Design for Video」
  https://infinitecreation.io/tutorial-sound-design-video
  要点: 音のエネルギーを画のエネルギーに合わせる。静かな
  テキストのフェードに強いimpactは要らない。早い音は遅い音より
  気づかれやすい（ITU-R BT.1359-1の目安）。
  → 吸着の上限を0.1秒に置き、画のピークから離れる寄せはしない。

### 転換の種類ごとに音を分ける

- Woven Video「Video Transitions」
  https://www.woven.video/guides/video-transitions
  要点: wipeはグラフィックで速く、slideは手順の次へ、zoom/whipは
  動きをつなぐ。whooshは転換の中央、画が最も変わる点に
  最も大きい点を置く。素のカットには音を付けない。
  → slide_panelは短く小さく、chevron系は幕・帯の大きさに
  合わせて長さと音量を分けた。
- Porter Metrics「Video Transitions: 36 Types for Short-Form Video」
  https://portermetrics.com/en/skills/libraries/video-transitions/
  要点: pushはswish 0.35秒、brand wipeはswish 0.45秒、
  zoom-throughはrising whoosh 0.35秒など、型ごとに音と長さが
  決まっている。同じ効果を続けて使わない。
  → TRANSITION_SFX_DEFAULTS の長さ係数・音量・peak_ratio。
- Pexbell「Free Transition Sound Effects」
  https://pexbell.com/sfx/transition-sound-effects/
  要点: whooshは速いカット・whip・zoom・動く文字、swipeは
  slide・wipe・pushの柔らかい短い音。音の最も大きい点を
  転換に合わせ、声の下に置く。
  → slide_panelの既定をswipe寄り（短く・小さく）にした。

### 第10弾で見送ったもの（理由）

- 転換自体の自動移動（セグメント尺を書き換えてビートへ吸着）:
  尺はナレーション・読書時間で決まっている既存ルールと衝突する。
  音のピーク吸着（0.1秒まで）と警告までにとどめ、画を動かす
  判断は人がする。
- ダウンビート判定の警告: 通常の転換は任意のビートでよいという
  出典通り、弱いビートに乗っていることは警告しない。
- 種類ごとの音色合成（swipe専用の波形など）: まず長さ・音量・
  ピーク位置の既定で分け、音色はwhoosh合成のまま。必要性が
  見えたら分ける。
- 音楽の自動ビート検出: bpmは手入力（music.bpm / beat）のまま。
  検出誤りが点検全体を誤らせるため。

## 第11弾（2026-12-21）

### popピークのビート点検と発話優先

- VizEdits「Syncing Motion Graphics to Voiceover Timing」
  https://vizedits.com/blog/syncing-motion-graphics-to-voiceover-timing
  要点: 同期には層ごとに許容差がある。モーショングラフィックスは
  説明する言葉の上か直前に着地させ、ナレーターが次へ進んだ後に
  来ると遅れた反応に見える。声（VO）が実ペースを決め、画はそれに
  従う。単語タイミングが取れても、どの言葉に視覚ビートが要るかは
  編集判断。
  → キーワードpopは発話時刻を正とし、ビート吸着でずらさない。
  sfx_beat_report はずれの報告と、音楽側・発話前の間で寄せる
  提案まで。警告は調整できる章札popだけ（pop_beat_check）。
- SkillMD「Sound And Music Sync」（第10弾の続き）
  https://skillmd.com/skills/skillmedev/sound-and-music-sync-2
  要点: VOが実ペースを決め、画はそれに従う。文の途中で切らず、
  文と文の間に境界を置く。効果音は動きのピークに合わせ、
  1転換に1音。
  → popも同じ表（sfx_beat_report）で見るが、優先順位は
  発話＞ビート。点検は音も発話も動かさない。
- KreateFlo「Sync Captions to Beats in Premiere」
  https://kreateflo.com/blog/how-to-sync-caption-animations-to-video-beats-in-premiere
  要点: 選択的なビート合わせ（キーワードだけ）が効き、全単語を
  合わせると圧倒する。視覚は音より少し先に置くと同期して感じる。
  → 既存の「キーワードだけ鳴らす・開始は動きの少し前」を維持し、
  全単語pop・全単語ビート合わせは入れない。

### slide_panel方向でwhooshを分ける

- Violet Recording「How to Make Whoosh Sounds」
  https://violetrecording.com/how-to-make-whoosh-sounds/
  要点: 速いスワイプは短く締まったwhoosh（約0.25〜0.5秒）、
  大きくゆっくりした動きは長く重い掃引。速さと重さを画に合わせ、
  方向はピッチの上下で売る。whooshは主役ではなく下に置く。
  → 9:16で移動距離の長い縦slide_panelは、横より少し長く・
  大きくする既定にした（SLIDE_PANEL_SFX_DEFAULTS）。
- Dropmotion「Whoosh Sound Effect」
  https://dropmotion.io/sound-effects/whoosh/
  要点: 大きくゆっくりした動きはピッチを下げ長さを伸ばし、
  小さく速い動きはピッチを上げる。最も大きい点をカット／
  画を横切る瞬間に合わせる。
  → 縦は length_factor 1.05・volume 0.19、横は0.8・0.17。
  ピッチ合成の方向分けは見送り（下記）。

### 動き密度

- SkillMD「Motion Language」
  https://skillmd.com/skills/hydralune/motion-language
  要点: 動きは注意の階層。主な動きは1.5〜2.5秒に1つ、
  reveal→hold→revealでholdなしに3つ続けない。最後の15%は
  動きを減らす。静止（0.3〜0.6秒）が速さの対比を作る。
  → motion_density_report で密度・間隔・終わり側の動き数を
  報告するだけにした。警告化はしない（意味の切れ目が正）。

### 第11弾で見送ったもの（理由）

- キーワードpopのビート吸着: 発話時刻が正で、吸着は強調と
  声をずらす。報告と音楽側調整の提案まで。
- whooshのピッチ／パン方向分け: 合成はモノラル中心のまま。
  まず長さ・音量・peak_ratioの既定で分け、音色は変えない。
- 動き密度の警告化・自動追加: 密度は目安で、意味の切れ目が
  正。足りないからと動きを増やす仕組みは入れない。
- 章札popの自動吸着（start/entranceの書き換え）: 章の開始
  意味に触れるため、警告と調整量の提案まで。

## 第12弾（2026-12-21）

### holdなしrevealの連鎖だけ警告する

- OpenDesign「How to Fix a Motion Video That Feels Too Fast or Too Slow」
  https://open-design.ai/blog/motion-graphics-pacing/
  要点: 速く感じるのは全体の速度ではなく、理解が置いていかれる
  瞬間。読めるのは「入り切った時刻」から次に注意が要る時刻までで、
  その間隔が実際に理解できる時間。速い区間は全体を遅くせず、
  発見を分けるのが直し方。
  → 密度そのものは警告にせず、holdがほぼ無い連鎖だけ警告する
  形にした（motion_density_check）。警告文の直し方も
  「全体を遅くせず、発見を分けるかholdを置く」にした。
- SkillMD「Motion Language」（第11弾の続き）
  https://skillmd.com/skills/hydralune/motion-language
  要点: holdは登場の1.2倍以上。reveal→hold→revealで、
  holdなしに3つ続けない。主な動きは1.5〜2.5秒に1つ。
  → 同じ切れ目で重なる入り切り（0.35秒以内）は1つの主な動きに
  束ね、束ねた主な動きが0.6秒未満の間隔で3つ以上続く所だけ
  警告する。章札＋転換＋キャプションが同じ切れ目で重なる
  通常形は警告しない。

### 縦slide_panelのピッチ方向分け

- Violet Recording「How to Make Whoosh Sounds」（第11弾の続き）
  https://violetrecording.com/how-to-make-whoosh-sounds/
  要点: ピッチの上下が方向を売る。上がるピッチは接近・構築、
  下がるピッチは離脱・着地。速さと重さを画に合わせ、
  whooshは主役ではなく下に置く。
  → from_bottom（上向き移動）は上昇、from_top（下向き移動）は
  下降のグライドを既定にした（slide_panel_pitch_glide、±8半音）。
- Reverse Audio「How to Make a Whoosh Sound Effect」
  https://reverseaudioapp.com/blog/how-to-make-a-whoosh-transition
  要点: 横移動はパン、中央の動き（ズーム・タイトル）はモノラル／
  狭いステレオがよい。ピーク直前への少しのピッチ上昇と直後の
  下降がドップラーをまねる。数半音で十分。
  → 縦移動はパンで表せないので、明るさ（スペクトルの重心）の
  グライドで表す合成にした。モノラル・スマホ再生でも方向が
  残り、音量は変えない。横slide_panelは中立のまま
  （パンは見送りのまま、下記）。

### 第12弾で見送ったもの（理由）

- 動き密度そのものの警告化・自動調整: 密度は目安で意味の
  切れ目が正。警告はholdなし連鎖だけに絞った。
- 横slide_panelのステレオパン: スマホ再生・モノラルで消え、
  合成もモノラル中心のまま。方向は画と明るさで示す。
- whooshの大きなピッチ移動（7〜12半音の音楽的アップリフター）:
  声の下に置く転換音としては主張が強すぎる。±8半音の
  明るさグライド（中心を挟んで-4〜+4半音相当）に留めた。
- キーワードpop・章札popへのピッチ方向分け: popは発話・入り切り
  の印で、方向を持つ動きではない。付けない。

## 第13弾（2026-12-21）

### holdをどこに置くか（候補時刻の提案）

- Cursa「Timing and Spacing: Making Motion Graphics Feel Intentional」
  https://cursa.app/en/page/timing-and-spacing-making-motion-graphics-feel-intentional
  要点: holdは動きの前（予期を作る）・後（新しい状態を登録する）・
  重要情報の上に置く。重要なものほど長く止め、重要でないものは
  速く。hold-move-holdで、入り切った後の静止が理解の場所。
  → 連鎖の境界ごとに候補を出し、発見を前後に分ける真ん中寄りの
  境界を上位にした（motion_hold_suggestions）。静止の目安は
  次の登場開始まで0.5秒以上。
- TVCN Learn「Motion Graphics Systems: From One Line to a Grammar」
  https://learn.tvcn.org/en/article/deep-motion-graphics/
  要点: 数字が着地したら0.5秒以上止める。止まらないと読み
  終われない。全部が動くと何を見ればいいか分からない。
  → 追加holdは「入り切ってから次の登場開始まで0.5秒以上」に
  なる量を0.05秒刻みで提案する。足せない場合の代替は
  動きを1つ減らす／束ねる（全体を遅くしない）。
- OpenDesign（第12弾の続き）
  https://open-design.ai/blog/motion-graphics-pacing/
  要点: 読めるのは入り切った時刻から次に注意が要る時刻まで。
  混んだ画面は全部を遅くしても分かりやすくならず、動くものを
  減らす方が効くことがある。
  → 候補ごとに置き方を分け、発話に縛られた動きの前は
  「発話は動かさない。文の前の間を伸ばすか、発見を次の文へ
  分ける。尺固定なら別の動きを減らす」と明示して最下位にした。
  尺の自動書き換えはしない（ナレーション・読書時間で決まる
  既存ルール通り）。

### chevron系の方向と明るさグライド

- Stradal Audio「How to make a whoosh (swoosh)」
  https://stradal-audio.com/en/tutorials/sound-design/how-to-make-a-whoosh/
  要点: 接近・最接近・離脱は音量・明るさ・ピッチ・左右位置の
  4つで聞こえる。横移動はパンで表し、中央通過をピークに合わせる。
  明るさとピッチの上下は接近／離脱の軸。
  → 横移動（chevron_sweep右→左、slide_panel横）に明るさの
  上下を付けると上／下や接近／離脱を誤って伝えるため中立の
  ままにした。横は本来パンの軸だが、スマホ・モノラルで消える
  ため方向は画の矢印で示す既存ルール通り。
- Violet Recording／Reverse Audio（第11〜12弾の続き）
  https://violetrecording.com/how-to-make-whoosh-sounds/
  https://reverseaudioapp.com/blog/how-to-make-a-whoosh-transition
  要点: ピッチの上下が方向を売る。上がるピッチは接近・構築、
  下がるピッチは離脱・着地。数半音で十分。
  → 縦移動のchevron_wipe（up=幕が上へ、down=下へ）へ広げた
  （transition_pitch_glide、±8半音。±6では下降側の明るさ
  変化が実測で弱かったため、縦slide_panelと同量にした）。

### 第13弾で見送ったもの（理由）

- hold候補の自動適用（レシピの尺・startの書き換え）: 尺は
  ナレーション・読書時間で決まり、発話時刻が正。候補時刻と
  秒数と置き方の提案までで、適用は人が決める。
- chevron_sweep／横slide_panelへの明るさグライド: 横はパンの
  軸で、明るさの上下では左右を表せず、接近／離脱や上下を
  誤って伝える。明示指定では付けられる。
- 横移動のステレオパン: スマホ再生・モノラルで消えるため
  見送りのまま（第12弾と同じ判断）。
- 長い静止（vacant hold）の警告: 意味のあるholdと空のholdは
  中身で決まり、長さだけでは判定できない。密度合わせに
  動きを増やす仕組みは入れない既存ルール通り。

## 第14弾（2026-12-21）

### 直した後の再点検を1コマンドで回す

- SkillMD「Remotion Video Check」
  https://skillmd.com/skills/felipe3052/remotion-video-check
  要点: レンダリングは点検を通るまで完成ではない。部分だけ変えた
  場合は、フルレンダリングの前に静止画・安い事前点検で確かめる。
  コードやレンダリングログだけで良いと判断せず、フレームを見る。
  → hold候補を手で適用した後の再点検を、レンダリングなしで
  既存の点検全部（実配置・注釈・効果音・ビート・動き密度・
  エンドカード）を回す `--check` にした（recipe_check_report）。
  警告があれば終了コード1。ただし点検は数値の話で、最後は
  コンタクトシートを目で見る既存ルールはそのまま。
- SkillMD「Motion Film QA」
  https://skillmd.com/skills/arhen/motion-film-qa
  要点: 批評（良いか）と検証（正しいか）は別の仕事。読みの
  hold・1つの主役の動き・意味のある動きかを、キーフレームと
  動きの帯で確認する。
  → 再点検は「検証」側だけを自動化した。批評は人がフレームを
  見て行う（密度合わせに動きを増やさない既存ルール通り）。

### 札の登場音と方向グライド

- CinematicSFX「Cinematic Sound Design in After Effects」
  https://cinematicsfx.com/cinematic-sound-design-after-effects
  要点: 小さいモーショングラフィックスには軽い音。名前札が
  滑り込む動きに大きい音は要らず、短く柔らかいwhooshを十分
  下の音量で置くのが通常。大きい動きほど音を稼ぐ。要素が
  飛び込んで止まる場合は、音の最も大きい点を止まるフレームに
  合わせる。
  → 縦入りの札のwhooshはvolume 0.12・長さは登場尺寄り
  （0.3〜0.5秒）で、ピークは入り切る時刻に置いた。転換
  （volume 0.17〜0.22）より小さくしたのはこの原則による。
- Sonus Gear Flow「Transitions Design for Motion Graphics」
  https://sonusgearflow.com/musicproduction/transitions-design-for-motion-graphics
  要点: 上がるピッチは上向き・前向きのエネルギー、下がる
  ピッチは下向き・後ろ向きの動きと結び付く。上向きワイプは
  +3〜+7半音、下向き・落下は-3〜-7半音が目安。控えめな
  動きは±2半音とEQの動きに留める。
  → 札の縦入りグライドは±6半音にした（転換の±8より小さく、
  出典の目安の範囲内）。横入りには付けない（横はパンの軸で、
  明るさの上下では左右を表せない第13弾の判断を維持）。

### 第14弾で見送ったもの（理由）

- hold候補の自動適用と再点検の自動修正: 尺はナレーション・
  読書時間で決まり発話時刻が正。適用は人が決め、再点検は
  結果の確認だけにした（第13弾の判断を維持）。
- 横入りの札への明るさグライド／ステレオパン: 横はパンの軸で、
  パンはスマホ・モノラルで消える。横入りは従来通りpopのまま。
- 札の登場音の既定有効化: 音は見える変化にだけ置く既存ルール
  通り、"sfx" を明示した札だけ鳴らす。縦入りでも勝手に鳴らさない。
- 静止区間（static stretches）の自動警告: 意味のあるholdと
  空のholdは中身で決まり、長さだけでは判定できない
  （第13弾で見送った長い静止の警告と同じ理由）。

## 第15弾（2026-12-21）

### 直した前後を同じ点検で比べる（再点検の差分）

- Rill「How to verify a bug fix with before and after recordings」
  https://userill.dev/blog/verify-bug-fix-before-after-recordings
  要点: 修正の確認は、直す前と直した後で同じ手順を繰り返し、
  明示した確認項目と比べ、近くの振る舞いの退行も見る。
  期待する結果を先に決め、前後の記録には版を付ける。
  → recipe_check_diff は同じ --check のレポート同士だけを比べ、
  警告を直った／残った／新たに出たに分ける。verified は
  「直した後が警告なし＋新たな警告なし」の時だけにした。
- ghost-qa（Regression Diffing）
  https://glama.ai/mcp/servers/avivgerz-hue/ghost-qa
  要点: before/after のJSONを安定した指紋で突き合わせ、
  直った所・新たな退行・残った所と点数の差分を出す。
  → 警告文の数字（時刻・秒数）を伏せた指紋で同一性を見た。
  hold候補を適用すると警告文の時刻が変わるため、文面そのままの
  比較では「直った＋新たに出た」と誤って数えてしまう。
  点数（スコア）は作らず、警告の件数と尺・効果音数・主な動き数・
  連鎖数の増減だけを metrics に残した（密度や警告数を
  目標化しない既存ルール通り）。

### 札の退出は登場より短く・静かに

- Remotion Motion Graphics Skill（fernandokaraka）
  https://github.com/fernandokaraka/remotion-motion-graphics-skill/blob/main/skills/remotion-motion-graphics/SKILL.md
  要点: 登場→保持→退出を尺の内側で完結させる。音は登場に
  柔らかいwhoosh、退出にswish。音源の先頭の無音を切らないと
  置いた時刻より遅れて聞こえる。
  → 退出音は exit_sfx 明示時だけの swish（whoosh合成）にし、
  ピークを加速して去る動きの後半へ置いて尾を短くした。
  合成音は先頭無音が無いので、時刻はそのまま使える。
- Charles Ux Animation Agent Skill
  https://www.mcpinstall.com/skills/lemonface0309/charles-skills/charles-ux-animation
  要点: 退出は登場より20〜30%短く・静かで、薄れ＋小さい移動まで。
  行き先自体が意味を持つ場合だけ、来た道を戻る。消し去る
  （display: none）のは行き先が分からなくなるので避ける。
  → 退出尺の既定は登場の0.7倍、距離は登場より小さく
  （縦12%＜16%、横55%＜72%）した。exit_sfx だけ明示した場合は
  入ってきた側へ戻る方向を既定にした。既定は従来通り fade で、
  既存レシピの絵は変えていない。
- RF Tracks「Whooshes & Transitions Sound Effects」
  https://rftracks.com/sound-effects/whooshes-transitions
  要点: swishは小さいグラフィックス・文字・名前札向けの軽く
  速い音。whooshの最も大きい点は切替・最速の動きに合わせ、
  尾が次の場面へはみ出さないよう切る。音楽と声の下に置く。
  → 退出swishは volume 0.08（登場0.12〜0.14より小さい）、
  長さ0.22〜0.38秒、ピークは退出尺の65%地点、peak_ratio 0.7で
  尾を短くした。縦退出の明るさグライドは±4半音
  （登場の±6より小さい）。横退出には付けない（横はパンの軸）。

### 第15弾で見送ったもの（理由）

- 再点検差分のスコア化（健康度0〜100等）: 警告の種類で重みが
  違い、点数を目標化すると密度合わせに動きを増やすのと同じ
  歪みが出る。件数と差分の内訳だけにした。
- 退出音の既定有効化: 音は見える変化にだけ置く既存ルール通り、
  exit_sfx を明示した札だけ鳴らす。全部の札が毎回鳴ると
  どれも重みを持たない。
- 退出方向の既定を「入ってきた側への戻り」にすること:
  既存レシピの絵（薄れて去る）を変えてしまうため、既定は
  fade のまま。戻り方向は exit_direction / exit_sfx の
  明示時にだけ効く。
- 横退出のステレオパン: スマホ再生・モノラルで消えるため
  見送りのまま（第12〜14弾と同じ判断）。

## 第16弾（2026-12-21）

### レンダリング後の実測も前後で比べる

- Video QA（exotica0122、SkillMD）
  https://skillmd.com/skills/exotica0122/video-qa
  要点: レンダリング後のファイルを測る。映像／音声ストリームの
  有無、尺の変化、前回レンダリングとの差分（画・音・尺）を見て、
  意図していない変化範囲がそのまま所見になる。数字を報告し、
  判定だけを言わない。
  → render_report_diff は警告の差分に実測（想定尺・実測尺・
  尺の誤差・解像度・コーデック・音声ストリームの有無・
  サンプルレート・チャンネル数・セグメント数）の比較を足した。
  音声が消えた／尺が0.15秒超ずれた／解像度が変わった、だけを
  実測の壊れとし、コーデック等の変化は変化として残すだけにした
  （意図した変更と壊れを混ぜない）。
- Remotion Video QA
  https://raw.githubusercontent.com/NeverSight/skills_feed/main/data/skills-md/gang-of-beads/remotion-killer-skill/remotion-video-qa/SKILL.md
  要点: 判定するのはプレビューではなくレンダリング済みファイル。
  メタデータ（寸法・尺・コーデック）と音声の有無・レベルを
  証拠として取り、変更時は前回との回帰を見る。
  → --compare をレンダリング時にも使えるようにし、report の
  diff に実測比較を入れた。verified は警告なし＋新たな警告なし＋
  実測の壊れなしの時だけにした（第15弾の verified を実測まで
  広げた形）。フレームを目で見る既存ルールはそのまま。

### 注釈マークは描いた逆向きに消す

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
- Videohead「Motion Graphics Sound Effects」
  https://www.videohead.io/resources/motion-sfx-for-overlays
  要点: 音のエネルギーは動きのエネルギーに合わせる。退出や
  転換の whoosh は動きの少し前に始めてよいが、着地・最速の
  瞬間にピークを合わせる。1拍に主役の音は1つ。
  → 注釈の退出swishは札の退出（volume 0.08）より小さい
  volume 0.06・長さ0.18〜0.32秒にし、ピークは線が加速して
  消える後半（退出尺の65%）に置いた。優先順位でも札より
  下に置き、近い上位キューがあれば落とす。
- RF Tracks「Swipes for Graphics and Slides」
  https://rftracks.com/sound-effects/swipes-for-graphics
  要点: 小さいグラフィックスの swipe は0.1〜0.33秒ほどで、
  要素の重さで選ぶ。細い線にはほぼ聞こえない程度、大きい
  パネルには丸く低い音。声の下に置く。
  → 注釈は線1本の小さい要素なので、退出音は全効果音の中で
  一番小さい既定にした。erase は線の逆再生で縦移動ではない
  ため、明るさグライドは既定では付けていない。

### 第16弾で見送ったもの（理由）

- レンダリング同士の画・音の差分範囲検出（フレーム比較・
  RMS比較）: 意図した変更範囲の申告が無いと、変わった所を
  全部並べるだけになる。まずは report の実測比較までにし、
  画はコンタクトシートを目で見る既存ルール通り。
- 注釈退出の wipe 型・手の消しゴム演出: 消し方の系統を
  増やすと散らかる。erase 1型にそろえた。
- 注釈の登場音の新設: 今回の候補は退出側で、登場は描画完了の
  言葉・ビート合わせが既にある。音を増やす前に、退出だけを
  明示時に鳴らす形にした。
- 退出音の既定有効化: 音は見える変化にだけ置く既存ルール通り、
  exit_sfx を明示した注釈だけ鳴らす。

## 第17弾（2026-12-21）

第16弾の見送り2件（レンダリング同士の画・音の差分範囲検出、
注釈の登場音の新設）を、申告付きの形で実装した。

### 注釈の描画には、描く音を小さく

- Sascha Ende「250 Free Explainer Video Sound Effects」
  https://ende.app/en/song/13876-250-free-explainer-video-sound-effects-clicks-pops-whooshes-more
  要点: 描画・筆記の音は手書きの見た目用で、単一の下線ストロークは
  ナレーターが言葉を強調する瞬間に使う。音は声の下に置き、
  小さい動きにはフルwhooshではなく、ほぼ聞こえない程度の
  swipeを合わせる。登場と退出で方向・速さをそろえると
  一貫して聞こえる。
  → 注釈の登場音は volume 0.07 の短いwhooshにし、ピークを
  描き終わり（sync注釈ではキーワード発話開始）に置いた。
  登場0.07＞退出0.06で、札の登場0.12〜0.14より小さい。
- Infinite Creation／SkillMD「Sound And Music Sync」（第1・10弾の続き）
  https://infinitecreation.io/tutorial-sound-design-video
  https://skillmd.com/skills/skillmedev/sound-and-music-sync
  要点: 音のエネルギーは画のエネルギーに合わせ、ピークは
  動きのピークの瞬間に置く。1転換に効果音は1つで、重ねると
  句読点ではなく騒音になる。
  → 優先順位に注釈登場を入れ、sync注釈の登場音とキーワードpopが
  同じ瞬間に重なればpop側を落とす形にした。明示しない注釈は
  無音のまま（音は見える変化にだけ置く既存ルール通り）。

### 画差分は、意図した変更を先に申告してから見る

- RenderComp「Pixel-Diff Thresholds for Visual Regression
  Testing in Remotion」
  https://rendercomp.com/blog/visual-regression-testing-remotion/
  要点: 閾値は2つに分ける。1画素がどれだけ違えば変わったと
  数えるかと、変わった画素がどれだけあれば失敗か。混ぜると
  アンチエイリアスの揺れと小さい配置ずれを区別できない。
  見るフレームは意味で選ぶ（登場の途中は曲線の退行を拾い、
  入り切った後は配置を拾う）。
  → frame_pixel_diff は channel_tolerance（既定12）と
  max_changed_ratio（既定0.2%）を分け、変わった画素の
  外接矩形も返す。video_frame_diff は時刻を人が意味で選ぶ形。
- RenderComp「Catching Visual Regressions in Remotion with
  Frame Diffing」
  https://rendercomp.com/blog/remotion-frame-diff-ci-testing/
  要点: 全部のフレームではなく、意味のある数フレームを
  基準と比べる。変わったこと自体は退行ではなく、意図して
  いない変化が退行。
  → 意図した変更は expected_windows で先に申告し、申告の外の
  変化だけを unexpected_changes にした。申告したのに
  変わっていない窓は直し忘れの手がかりとして残すが、
  壊れとは断定しない。点数は作らない（第15弾と同じ判断）。

### 第17弾で見送ったもの（理由）

- 音の差分範囲検出（RMS・波形比較）: 音だけ変えた変更では
  画差分0が確認でき、音はキューの一覧（sfx_cues）と
  render report の実測で足りる間は保留。必要性が見えたら
  申告窓の形を音にも広げる。
- 全フレームの自動差分・基準フレームの自動保存: 見る時刻は
  意味で選ぶもので、全部見ると符号化の揺れと意図した動きで
  埋まる。時刻と申告窓は人が決める。
- 筆記音の専用合成（ペンの摩擦音など）: まずwhoosh合成の
  小さい版で運用し、音色の違いが要る企画が出たら分ける
  （第10弾の音色見送りと同じ判断）。
- 注釈登場音の既定有効化: 音は見える変化にだけ置く既存
  ルール通り、"sfx" を明示した注釈だけ鳴らす。

## 第18弾（2026-12-21）

第17弾の見送り2件（音の差分範囲検出、筆記音の専用合成）を実装した。

### 音も、申告した変更範囲の外だけを見る

- DEV Community「Regression tests for generated audio: compare
  two renders, not one」
  http://dev.to/voxclonestudio/regression-tests-for-generated-audio-compare-two-renders-not-one-368l
  要点: 音の回帰は1つを判定するのではなく2つのレンダリングを
  比べる。バイト比較は符号化の揺れで落ち続けるので、許容差を
  持った数値（尺・ラウドネス・ピーク・先頭の無音）で見る。
  → audio_window_diff は窓ごとのRMS差と残差RMSの2閾値で見て、
  意図した変更は expected_windows で先に申告する形にした
  （第17弾の画差分と同じ申告の形）。
- Reference-guided iterative reconstruction（sabbour.me）
  https://sabbour.me/2026/12/17/reference-guided-iterative-reconstruction.html
  要点: 全体のRMSは音量を、残差RMS（サンプル同士の差）は
  時刻ずれを捕まえる。音量が合っていても遅れて来た音は残差に
  出る。比較は同じ窓・同じ条件でそろえる。
  → 窓ごとにRMS（dBFS）と残差（dBFS）の両方を返し、申告の外で
  両方の閾値を超えた窓だけを unexpected_changes にした。

### 摩擦音は、描く速さで聞こえる

- Thoret et al.「From Shape to Sound: sonification of two
  dimensional curves by reenaction of biological movements」
  http://cmmr2012.eecs.qmul.ac.uk/sites/cmmr2012.eecs.qmul.ac.uk/files/pdf/papers/cmmr2012_submission_69.pdf
  要点: 鉛筆と紙の摩擦音は、描く身振りの速度プロファイルで
  知覚が決まる。速度・圧力・面の性質が合成の制御量になる。
  → scratch は線の速度（始まりと終わりで遅く途中が速い）に
  音量を従わせ、ピークを描き終わりに置く合成にした。
  紙の粒は帯域の狭いノイズ＋細かい音量の揺らぎ。
- media.io「Scratch-Paper Sound Effects」
  https://www.media.io/audio-effects/scratch-paper-sound-effects.html
  要点: 鉛筆の擦れは粒の細かい摩擦で、圧力と面の粗さで質感が
  変わる。短く乾いた音で、声の下に置く。
  → 音量の既定は登場0.07・退出0.06のまま（札より小さい既存の
  大小関係を維持）。明示指定した注釈だけ鳴らし、既定の
  whooshは変えていない（既存レシピの音を黙って変えない）。

### 第18弾で見送ったもの（理由）

- ラウドネス（LUFS）の窓比較: RMSと残差で変更範囲の検出は
  足りる間は保留。全体の-14 LUFS目安は既存のnormalize側。
- scratchの面・圧力パラメータ（紙／マーカー／消しゴム分け）:
  まず1種で運用し、音色の違いが要る企画が出たら分ける
  （第10弾の音色見送りと同じ判断）。
- 注釈登場音の既定をscratchに変えること: 既存レシピの音が
  黙って変わる。kind明示で選べる形にした。
- 音差分の自動申告（sfx_cuesから窓を自動生成）: 申告は
  「意図した変更」を人が先に言う形が本質で、自動生成すると
  変わった所全部が申告済みになってしまう。

## 第19弾（2026-12-21）

第18弾の見送り2件（ラウドネス（LUFS）の窓比較、scratchの
面・圧力パラメータ）を実装した。

### ラウドネスは、聞こえ方の重みで測る

- FinishViomusic「How BS.1770 LUFS and true peak are measured」
  https://finishviomusic.com/guides/how-bs1770-lufs-and-true-peak-work-for-demos
  要点: LUFS は K重み付け（約1.7kHz以上の+4dB棚＋約38Hzの
  ハイパス）を通した平均二乗をチャンネル重み付きで合計し、
  -0.691 + 10log10 で出す。統合は400msブロック（100ms刻み）に
  絶対ゲート-70 LUFSと相対ゲート-10 LUをかける。モーメンタリは
  400ms、短期は3秒（EBU Tech 3341）。
  → loudness_report と audio_window_diff の窓ごとの
  loudness_delta_lu。RMSが同じでも高域寄り・低域寄りの
  入れ替えは聞こえ方が変わるので、申告範囲外の判定に
  ラウドネス差（既定1 LU超）も加えた。ffmpeg loudnorm の
  input_i と基準音で一致を確認した。
- DVB Control「Loudness Measurement: ITU-R BS.1770, EBU R128
  and ATSC A/85」
  https://www.dvbcontrol.com/guides/loudness-measurement/
  要点: モーメンタリ／短期はゲートなし、統合だけゲート付き。
  1 LU = 1 dB。モノラルは同じ音をステレオ両chに入れた場合より
  約3 LU低く出る。
  → ラウドネスはステレオでデコードしてチャンネル和で測る
  （モノラル化しない）。-14 LUFS 目安との差も残すが、
  点数は作らない。

### 摩擦音は、面と圧力で質感が変わる

- media.io「Scratch-Paper Sound Effects」
  https://www.media.io/audio-effects/scratch-paper-sound-effects.html
  要点: 鉛筆は粒の細かい摩擦、マーカーは滑らかで中高域寄り＋
  弱い squeak、消しゴムは柔らかい摩擦で立ち上がりが緩い。
  紙の粒・道具・圧力で質感を分ける。
  → scratch の surface（paper / marker / eraser）と pressure
  （0〜1）。marker だけ弱い squeak、eraser は低域寄りで粒が
  ゆっくり、圧力が高いほど粒が深く明るい。
- Conan et al.「An Intuitive Synthesizer of Continuous-Interaction
  Sounds: Rubbing, Scratching, and Rolling」
  https://www.researchgate.net/publication/270902577_An_Intuitive_Synthesizer_of_Continuous-Interaction_Sounds_Rubbing_Scratching_and_Rolling
  要点: 摩擦音は表面の凹凸への連続した衝突として合成でき、
  表面の粗さはノイズの性質、速度は時間変化するローパスの
  カットオフで表せる。行動（速度）と対象（面）は独立に
  制御できる。
  → 速度プロファイル（第18弾）と面・圧力（第19弾）を独立した
  指定にした。RMS は volume 側でそろえ、圧力は大きさではなく
  質感だけを変える（大小関係を崩さない）。

### 第19弾で見送ったもの（理由）

- トゥルーピーク（dBTP）の実測: -1 dBTP 目安は normalize 側に
  既にある。まず統合・モーメンタリ・短期のラウドネスで運用し、
  ピークの壊れが見えたらオーバーサンプリング測定を足す。
- ラウドネスレンジ（LRA）の窓比較: 短期最大で足りる間は保留。
  作品全体の起伏を比べる企画が出たら百分位の形で足す。
- scratchの面の追加（カードストック・指など）: 注釈の線を
  描く道具は paper / marker / eraser で足りる間は保留。
- 音差分の自動申告（sfx_cuesから窓を自動生成）: 第18弾と同じ
  理由で見送りのまま。申告は人が先に言う形が本質。

## 第20弾（2026-12-21・最終）

第19弾の見送り2件（トゥルーピーク（dBTP）の実測、
ラウドネスレンジ（LRA）の窓比較）を実装した。
あきのりの指示（2026-12-21 12:46 JST）により
取り込みは第20弾で止め、第21弾以降は行わない。

### サンプルが収まっていても、波形の山は超える

- Hayterwave「True peak and inter-sample peaks above 0 dBFS」
  https://www.hayterwave.com/learn/true-peak/
  要点: トゥルーピークは連続波形の最大値で、サンプル最大値より
  高くなりうる。BS.1770 Annex 2 は48kHzで4倍オーバーサンプリング
  して低域通過で波形を描き直し、その最大値を取る。4倍でも
  ナイキスト付近で最大0.688dB低く読む誤差が残る。
  EBU R 128 の天井は-1 dBTP。
  → 窓付き sinc 補間を1/4サンプル刻みで評価する
  `_oversampled_peak`。fs/4・位相45度の正弦（サンプル±0.7、
  山約0.99）でサンプルピーク-3.1 dBFS に対し
  トゥルーピーク約-0.09 dBTP を実測し、テストに固定した。
- LOUDMETER「True Peak Explained」
  https://www.loudmeter.net/true-peak-vs-sample-peak
  要点: サンプルが0 dBFS以下でもトゥルーピークが0 dBTPを
  超え、変換やAAC/MP3符号化で割れる。配信の目安は-1 dBTP
  （大きいマスターでは-2）。
  → `headroom_to_minus1_dbtp` と `exceeds_minus1_dbtp` を
  loudness_report に入れ、normalize の-14 LUFS / -1 dBTP
  既存ルールを実測で確かめられる形にした。
- JSM Loudness「LRA, PLR, PSR」
  https://www.jsm-loudness.com/articles/lra
  要点: PLR（トゥルーピーク−統合ラウドネス）は天井をどれだけ
  使ってその音量を得ているかを示す。
  → `peak_to_loudness_db` として併記。点数にはしない。

### 起伏は百分位で測る。短い作品では安定しない

- EBU Tech 3342「Loudness Range」
  https://tech.ebu.ch/files/live/sites/tech/files/shared/tech/tech3342v2_0.pdf
  要点: LRAは3秒窓の短期ラウドネス分布の95百分位−10百分位。
  絶対ゲート-70 LUFSと相対ゲート-20 LUの二段ゲートで
  無音・背景音を除く。百分位にすることで単発の大音量や
  フェードアウトに支配されない。
  → `_loudness_range`。相対ゲートが統合の-10 LUと違う点を
  明記した。
- DVB Control「Loudness Measurement」
  https://www.dvbcontrol.com/guides/loudness-measurement/
  要点: LRAの相対ゲートは-20 LU。EBU R 128 は1分未満の
  番組ではLRAを推奨せず、最初の60秒は不安定と表示する。
  → `lra_stable`（60秒以上）で明示し、リール尺では
  参考値として扱う。audio_window_diff の前後比較にも
  同じ値を入れたが、ピーク・LRAの変化自体は壊れと
  断定しない（意図した変更の可能性があるため）。

### 第20弾で見送ったもの（理由）

- scratchの面の追加（カードストック・指など）: 第19弾と同じ
  理由で、注釈の線を描く道具は paper / marker / eraser で
  足りる間は保留。最終弾でも増やさなかった。
- 音差分の自動申告（sfx_cuesから窓を自動生成）: 第18・19弾と
  同じ理由で見送りのまま。申告は人が先に言う形が本質。
- トゥルーピーク超過時の自動リミッティング: 音量を下げるか
  リミッターをかけるかは作品の判断で、実測と余白の提示まで。
  normalize（-14 LUFS / -1 dBTP目安）の既存経路で直す。
- LRAの目標値・警告化: 起伏の正解は作品ごとに違い、
  1分未満では測定自体が不安定。参考値の提示までとし、
  点数も警告も作らない。

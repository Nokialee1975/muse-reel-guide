# 出典詳細：動き・文字・キャプション・尺（2026-12-21収集）

`motion_graphics_sources_2026-12-21.md` の主題別詳細。出典URL・要点・reelkitへの落とし込みを原文のまま保持する。当時の出典・落とし込みの記録であり、後段で変わった判断・数値は本編を正とする。採用値と出典間の差は本編を正とする。

## 動きの原則（イージング・タイミング・予備動作）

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

## 文字アニメーションの型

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

## 縦型ショートの作法（フック・安全ゾーン・無音）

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

## 言葉単位キャプション強調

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

## 退出の標準化・シーン受け渡し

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

## シーン尺自動配分・キャプション安全ゾーン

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

## 動き密度

- SkillMD「Motion Language」
  https://skillmd.com/skills/hydralune/motion-language
  要点: 動きは注意の階層。主な動きは1.5〜2.5秒に1つ、
  reveal→hold→revealでholdなしに3つ続けない。最後の15%は
  動きを減らす。静止（0.3〜0.6秒）が速さの対比を作る。
  → motion_density_report で密度・間隔・終わり側の動き数を
  報告するだけにした。警告化はしない（意味の切れ目が正）。

## holdなしrevealの連鎖だけ警告する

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

## holdをどこに置くか（候補時刻の提案）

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

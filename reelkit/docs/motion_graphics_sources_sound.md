# 出典詳細：音・効果音・ラウドネス（2026-12-21収集）

`motion_graphics_sources_2026-12-21.md` の主題別詳細。出典URL・要点・reelkitへの落とし込みを原文のまま保持する。当時の出典・落とし込みの記録であり、後段で変わった判断・数値は本編を正とする。

## 音との同期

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

## 音の設計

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

## 効果音は、見える変化に1つ・声より小さく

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

## 転換whooshはピークを合わせる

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

## 章札の登場音と優先順位

- 第8弾の出典（SkilledCut / Everpop / Otomusu）の続きとして、
  章札の登場も「見える変化」なので小さいpopを1つ置ける。
  ただし転換whoosh・キーワードpopと重なると1つの変化に
  音が2つになるため、優先順位を明示＞転換＞章札＞キーワードとし、
  ピーク同士が0.35秒未満の近い下位キューは落とす。
  → chapter_title_sfx_cues と sfx_cues_from_recipe の統合。
  作例は examples/recipe_chapter_transition_sfx.json
  （章札pop＋転換whoosh＋キーワードpop＋明示chime、素材不要）。

## whooshピークをビートへ合わせる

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

## 転換の種類ごとに音を分ける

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

## popピークのビート点検と発話優先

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

## slide_panel方向でwhooshを分ける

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

## 縦slide_panelのピッチ方向分け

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

## chevron系の方向と明るさグライド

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

## 札の登場音と方向グライド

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

## 札の退出は登場より短く・静かに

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

## 注釈の描画には、描く音を小さく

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

## 摩擦音は、描く速さで聞こえる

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

## ラウドネスは、聞こえ方の重みで測る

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

## 摩擦音は、面と圧力で質感が変わる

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

## サンプルが収まっていても、波形の山は超える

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

## 起伏は百分位で測る。短い作品では安定しない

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

## 注釈の退出音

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

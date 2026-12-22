# 出典詳細：再点検・差分・実測（2026-12-21収集）

`motion_graphics_sources_2026-12-21.md` の主題別詳細。出典URL・要点・reelkitへの落とし込みを原文のまま保持する。当時の出典・落とし込みの記録であり、後段で変わった判断・数値は本編を正とする。

## 直した後の再点検を1コマンドで回す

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

## 直した前後を同じ点検で比べる（再点検の差分）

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

## レンダリング後の実測も前後で比べる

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

## 画差分は、意図した変更を先に申告してから見る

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

## 音も、申告した変更範囲の外だけを見る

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

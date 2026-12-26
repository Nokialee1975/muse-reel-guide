# 色・露出の連続性受け入れ 実例（media第21弾、2026-12-26）

合成データ（実在の生成物ではない）。同じ部屋の6カット、c1がhero。
肌色・中立パッチは納品ファイルから顔パッチ／壁パッチの中央値を
取った想定。

```csv
cut_id,scene_id,order,hero,has_skin,skin_hex,skin_source,neutral_hex,neutral_source,skin_start_hex,skin_end_hex,luma_mean,luma_p5,luma_p95,clip_white_pct,clip_black_pct,sat_mean,wb_k,intentional_change,change_note,eye
c1,room,1,yes,yes,C89878,face_patch,B8B8B8,neutral_patch,C89878,C89878,52,8,92,1,2,0.32,5600,none,,ok
c2,room,2,no,yes,CA9A7A,face_patch,B6B6B6,neutral_patch,,,54,9,93,1,2,0.33,5600,none,,ok
c3,room,3,no,yes,D8A878,face_patch,C8B090,neutral_patch,,,62,12,96,8,3,0.40,4300,none,,ok
c4,room,4,no,yes,98B898,face_patch,90B090,neutral_patch,98B898,C89878,48,20,80,20,30,0.30,5600,none,,ng
c5,room,5,no,yes,88A8C8,face_patch,90A0B8,neutral_patch,,,40,5,70,1,2,0.28,3200,lighting,窓の夕景から夜の室内へ,ok
c6,room,6,no,yes,,,,,,,,,,,,,,none,,
```

結果（要旨）: PASS=3（c1 hero／c2 近い／c5 意図的な照明変化を
目視okで受理）PENDING=1（c6 肌も中立も未測定＋目視なし）
FAIL=2（c3／c4）、exit 1。

- c3: 肌 ΔE76 9.8（REVIEW）に対し中立パッチ ΔE76 20.0・
  キャスト移動0.32はFAIL。顔より先に壁が暖色へ跳んでいて、
  WB 4300K vs hero 5600K＝54 mired・白飛び8%・彩度差も付く。
  直し先は露出ではなくホワイトバランス（中立を先に合わせ、
  肌は最後に目視）。
- c4: 肌 ΔE76 33.2（緑寄り）・白飛び20%・黒つぶれ30%・
  カット内ドリフト ΔE76 33.2（開始は緑、終了はhero色＝
  オートWBが途中で戻った形）・目視ngでFAIL。クリッピングは
  意図宣言でも緩まない。
- c5: ΔEは一番大きいが、intentional_change=lighting＋理由
  （夕景→夜の室内）があるため色・露出のFAILはREVIEWへ下がり、
  カットを跨いで再生した目視okで受理（NOTEとして残る）。
  理由なしの同じ数字はFAILのまま。
- c6: 測っていないカットは「跳んでいない」ではなくPENDING。

クリーン2カット（hero＋肌 ΔE小・WB 5500K）は PASS=2 exit 0。
重複cut_id・ファイルなしは exit 2、0行はPENDING
（--no-cuts宣言でNOTE exit 0）。

読み方: heroとの差（少しずつのドリフト）と直前カットとの差
（カットでの跳び）の両方を見る。暖色のルックが全カットで
保たれている場合は絶対キャストはNOTE止まりで、動いたときだけ
欠陥になる。luma_mean・彩度は構図で正直に動くためREVIEW止まり、
肌・中立・クリッピングだけがFAILになる。

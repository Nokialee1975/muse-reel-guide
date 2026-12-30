# Acceptance checks: identity and continuity

Face identity in a still/set, face stability across video cuts, and colour/exposure continuity across cuts.

Paths in this file (`examples/`, `scripts/`) are relative to the skill folder `~/workspace/custom-skills/media_generation_plan_and_verify/`. Shared verdict rules and the item routing list are in `references/acceptance-item-checks.md`.

## Face/identity item: def4 + eye, neither alone (第2弾, 2026-12-22)

- Write the face item into the acceptance list at plan time: series,
  reference set/cell, def4 best/diff to measure (never mix def3
  numbers), eye judgement to record (2-axis 似てる/似てない ×
  最高/かわいい/許容範囲/ダメ, including 似てないけど可愛い).
- Close it only with both: eye 似てる + diff > 0 is PASS; eye ダメ is
  FAIL whatever the number; divergence (eye OK, diff <= 0) and
  似てないけど可愛い are REVIEW — cute is not identity, and the eye
  decides. No eye judgement yet is PENDING, however good the numbers
  (208/232 diff-positive still pending until judged).
- Batch close-out always reports: measured N, diff-positive X/N,
  diff-max series breakdown, eye judgements Y/N, divergences by id.
- Bundled check: `python3 scripts/face_acceptance.py measurements.csv`
  (id,series,best,diff,eye). Worked rows in
  `examples/face-acceptance-2026-12-22.md`; copy-ready list in
  `examples/acceptance-list-template.md` (第3弾).

Sources collected 2026-12-22 via Google search:
https://link.springer.com/article/10.1186/s13640-024-00645-0 ,
https://kahma.io/blog/choosing-an-arcface-verifier-thresholds-030-and-035.php

## Face stability across cuts in video (第4弾, 2026-12-22)

- 第2弾 closes one still/set; video adds time. Write one face row
  per cut into the acceptance list at plan time: anchor
  (master/cell), sample frames, def4 diff per sample, eye per cut.
  Sample at least start/mid/end of every cut (first stable frame,
  not a transition frame; add head turns/occlusions). That samples
  both sides of every cut boundary by construction.
- The worst sampled frame governs, never the mean: a cut averaging
  diff +0.020 can end at -0.034, and the last second is already
  someone else. Start->end drop (>= 0.10) and within-cut range
  (>= 0.15) are drift review triggers, not identity thresholds;
  the eye still decides, numbers decide where to look.
- A sample with no detected face / no diff is PENDING, not passed:
  small/profile faces are where measurement goes blind. Judge that
  frame by eye or resample, and record which. Missing start/mid/end
  or no eye judgement is likewise PENDING; eye ダメ is FAIL.
- Anchor every cut to the master/cell, never to the previous cut
  alone: copy-of-copy generation compounds drift in small steps.
  A previous-cut anchor is REVIEW however good its numbers are.
  Regenerate only the failed cut, from the anchor, then re-sample.
- Bundled check: `python3 scripts/cut_face_stability.py frames.csv`
  (cut,position,t_sec,diff,eye,anchor). Worked rows and the per-cut
  plan table in `examples/cut-face-stability-2026-12-22.md`.

Sources collected 2026-12-22 via Google search:
https://domer.io/blog/character-consistency-ai-video-multi-frame-workflow ,
https://domer.io/blog/image-to-video-consistency-multi-image-workflow ,
https://domer.io/blog/ai-avatar-character-consistency-video-workflow ,
https://deepwiki.com/talkheadai/talkhead-subnet/4.3.2-identity-preservation-(arcface) ,
https://openaccess.thecvf.com/content/CVPR2026/papers/Shen_Identity-Preserving_Image-to-Video_Generation_via_Reward-Guided_Optimization_CVPR_2026_paper.pdf

## Colour / exposure continuity across cuts (第21弾, 2026-12-26)

- Continuity is judged at the cut, not inside one frame: the same
  person, room and light must not jump in skin, neutral cast,
  exposure or clipping at the join, and must not drift from the
  scene's hero shot a little at a time (adjacent-only checks miss
  boiling-frog drift). Pick one hero cut per scene at plan time and
  match every other cut to it, never to an average; correct first
  (exposure, then white balance on something neutral, then contrast,
  saturation/hue last), apply the look only after matching. (Face
  identity across cuts is 第4弾, delivery colour tags 第7弾.)
- Anchors are measured patches from the delivered file: median skin
  colour from a face patch, median colour of something that should
  be neutral (wall/shirt/paper). A whole-frame mean labelled "skin"
  or "neutral" is REVIEW -- framing and background move it, so it
  cannot testify. has_skin with no skin patch, or a cut with neither
  anchor, is PENDING: unmeasured is not unjumped.
- Skin vs hero and vs previous cut, CIE L*a*b* DeltaE76 >6 REVIEW,
  >12 FAIL (DeltaE76 just-noticeable is ~2.3 side-by-side under
  controlled light; face patches across framings are noisier, so
  bands are looser -- but viewers forgive a wall and never a face
  turning pink/green at every cut). Neutral patch DeltaE76 >4
  REVIEW, >8 FAIL; cast vector ((R-B)/mean, (G-B)/mean) moving
  >0.08 REVIEW, >0.16 FAIL. Continuity is not correctness: a warm
  look held across every cut is a NOTE, the same cast arriving at
  one cut is the defect.
- Exposure: whole-frame luma_mean moving >8 points and contrast
  spread (p95-p5) moving >15 are REVIEW only -- framing changes
  both honestly, the eye decides. Clipping is detail deleted, not a
  look: pixels >=99% over 5% REVIEW, over 15% FAIL; <=1% over 10%
  REVIEW, over 25% FAIL. Saturation mean moving >0.08 REVIEW only
  (content confounds). White balance compares in mireds
  (1,000,000/K), not Kelvin; >20 mired from hero REVIEW, and pixels
  outrank metadata -- a Kelvin gap whose skin/neutral match stays
  REVIEW, never FAIL.
- Within-cut drift (same face patch at start/end, DeltaE76 >6
  REVIEW, >12 FAIL) is auto white balance / auto exposure hunting
  mid-shot: lock both, or state the light once in the generation
  prompt/settings instead of letting each cut re-decide it.
- An intentional lighting/look/location/time change with a written
  note downgrades colour/exposure FAILs to REVIEW for the eye to
  confirm the motivation reads on screen; without a note it is
  REVIEW itself, and it never downgrades clipping. Eye ok (played
  across the cut at phone size) closes REVIEWs, never FAIL/PENDING;
  missing eye PENDING, ng FAIL. Zero rows PENDING unless --no-cuts.
- Bundled check: `python3 scripts/color_continuity_acceptance.py
  cuts.csv` (columns in the script header). Worked rows in
  `examples/color-continuity-acceptance-2026-12-26.md`.

Sources collected 2026-12-26 via Google search:
https://nolanlabs.io/blog/match-color-between-two-cameras ,
https://sharpy.live/blog/how-to-colour-match-video-clips ,
https://academy.filmfreebies.com/video-color-grading/video-scopes/ ,
https://fixcolor.bennafi.com/delta-e-color-difference-measurement-guide/ ,
https://hamed.media/natural-light-for-video-flicker-exposure/

# Plan media generation, then verify the output against the plan

Use this as the connective workflow around generation. The go-ahead and
current-rule checks live in
[confirm_before_generating](~/workspace/custom-skills/confirm_before_generating/SKILL.md)
and the rendered-file measurement details in
[video_edit_output_verification](~/workspace/custom-skills/video_edit_output_verification/SKILL.md);
this skill adds only the hand-off between them: one acceptance list that
is written at plan time, carried through generation, and closed out with
measured values. Do not repeat those skills' rules here.

## Write the acceptance list with the plan

- With the plan, write one measurable check per promised quality:
  segment list in order with expected time windows, total duration,
  dimensions/aspect, transition and hold times, direction of arrows,
  chevrons, wipes and progress elements, scale continuity across cuts,
  which segments carry speech/music/silence, and the face/identity
  reference each cut must match.
- Name the materials and references in the plan itself (which reference
  image, cell, clip or file, in which order), not just the scene idea.
  A plan that names no material cannot be verified against material.
- State the generation count and the cap it draws on, and which cuts are
  deferred if the cap runs out. Never imply a full set from a partial one.
- Freeze the brief before judging: a clip that serves a different brief
  fails even when it looks impressive.

## Carry the list through generation

- Pass the same acceptance list to whoever or whatever generates or
  renders, and ask for measured values back, not a restatement of the
  settings that were requested.
- When a named tool or skill must be used, list in the plan which of its
  features will deliver each promised quality. If only a hand-made
  substitute ran, say so before presenting, not after being caught.
- Record defects with timecode and severity as they are found, so a
  fixed defect does not silently return in the next version.

## Close out with measured values, in passes

- Review the finished export, not the generation preview: encoding,
  resizing and the edit itself can add artifacts the preview hid.
- Pass 1, whole piece at normal speed without pausing: does it read as
  one coherent event, in the planned order?
- Pass 2, identity and continuity: face, clothing, object count, scale
  and background at start/middle/end of each cut and on both sides of
  each transition.
- Pass 3, motion and direction: frame-step the risky moments (fast
  movement, hands, occlusions, direction changes) and confirm animated
  elements point and move the way the plan said.
- Pass 4, audio per segment: speech/music present where planned, absent
  where silence was planned, lip sync within about 0.2 seconds.
- Pass 5, delivery: duration, dimensions, streams probed from the file;
  text fully inside frame; caption carries required wording (for this
  team, 「全部AI」 even in trials).
- Report each acceptance item as pass/fail with its measured value.
  A completion report that restates requested settings does not close
  the list. Regenerate only the failed cut under the same conditions.

## Worked example

業者デトックス CM v7, 2026-12-22
(`~/workspace/gdeto-cm-2026-12-22/gdeto_cm_v7_reelkit.mp4`).
Acceptance items carried from the plan: reelkit text-rich rendering,
chevron direction matching progress, keyword captions/annotations,
chapter progress, no warnings. Close-out measurement on the finished
file: duration 20.933 s, 720×1280, video+audio streams present
(ffprobe). Earlier versions are the defect log in action: v2 was too
thin, a chevron pointed against progress and was caught by eye, and
both were fixed and re-measured in later versions instead of being
reported as done from settings. Full note in
`examples/gdeto-cm-v7-2026-12-22.md`.

## Sources

Collected 2026-12-22 via Google search (no direct SNS investigation):

- Review the final export in passes, record defects with timecode and
  severity, frame-step risky moments:
  https://ruwana.studio/tag/cinematic-video/ and
  https://magichour.ai/blog/ai-video-quality-assurance-checklist
- Freeze the brief, approve the complete export not a still, continuity
  and audio-alignment checks before publishing:
  https://tryveo.ai/blog/ai-generated-video-quality-checklist-before-publishing
  and https://www.alternateaistudio.com/blog/ai-video-quality-control-checklist

## Alternatives for better results

- For a single edit's measurement mechanics, use
  [video_edit_output_verification](~/workspace/custom-skills/video_edit_output_verification/SKILL.md)
  directly; use this skill when plan, generation and verification span
  several steps or several hands.

### Face/identity item: def4 + eye, neither alone (第2弾, 2026-12-22)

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

### Face stability across cuts in video (第4弾, 2026-12-22)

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

### Audio per segment: level proves presence, ears prove identity (第5弾, 2026-12-22)

- Pass 4 (audio) gets one row per segment in the plan-time list:
  start/end, expect speech/music/silence, ear check to record.
  Close each row on the finished file with measured RMS dBFS,
  peak, active ratio (50 ms windows above a stated threshold) and
  longest quiet run — never on "audio stream present" for the
  whole file, which hides a dead segment inside a healthy total.
- Numbers and ears split the work, as def4 and eye do for faces:
  RMS can close absence (planned silence that measures silent)
  and dead air (planned speech/music that measures silent =
  FAIL), but it cannot tell speech from music or the right line
  from a wrong one. Speech/music with no ear (or transcript)
  check is PENDING however healthy the level; ear ng is FAIL
  whatever the level. Present-but-quiet/sparse and peak above
  -1 dBFS are REVIEW (audibility against neighbours; true-peak
  risk — sample peak is not true peak, re-measure the encoded
  file before delivery).
- Thresholds are not portable: a silence threshold must clear
  the noise peaks of this file, not its average, and defaults
  (ffmpeg silencedetect -60 dB / 2 s) routinely find nothing.
  State the thresholds used beside the verdicts; if the room
  floor forces wider ones, derive them from a known-quiet
  segment's measured floor and record that, instead of widening
  until the segment passes.
- Guard-trim segment edges (default 0.10 s each side) so
  transition bleed does not fail a segment for its neighbour's
  sound; a segment too short after trimming is PENDING.
  Overlapping rows or rows ending past the file duration demote
  PASS to REVIEW: the plan and the file disagree about time.
- Bundled check: `python3 scripts/audio_segment_acceptance.py
  finished.mp4 segments.csv` (segment,start,end,expect,ear;
  ffmpeg decode to mono 16 kHz). Worked rows in
  `examples/audio-segment-acceptance-2026-12-22.md`.

Sources collected 2026-12-22 via Google search:
https://nolanlabs.io/blog/how-to-remove-silences-from-video ,
https://dev.to/superfunicular/ffmpegs-silencedetect-found-nothing-at-40-db-finding-the-noises-in-a-long-recording-5ccb ,
https://neko-note.org/en/ffmpeg-silenceremove-en/ ,
https://armonai.app/en/mixing/loudness-measurement-and-broadcast-standards

### Telop/subtitles per cue: arithmetic + eye + speech window (第6弾, 2026-12-22)

- Pass 5 (delivery, text in frame) gets one row per cue in the
  plan-time list: start/end, text with explicit line breaks,
  measured speech window, bbox as frame fractions, eye check.
  Close each row on the finished file with duration, line count,
  weighted chars/line (full-width = 1, half-width = 0.5 — a
  code-point count misjudges Japanese mixed with Latin/digits),
  reading speed in chars/sec, gap to the next cue, and sync
  offsets against the speech window. "Text fully inside frame"
  for the whole file hides the one flickering or UI-covered cue.
- Defaults are a stated starting point, not a telop standard:
  Netflix Japanese subtitles allow 13 full-width chars/line,
  4 chars/sec, 0.5 s minimum, 7 s maximum, 2 lines, at least
  2 frames between cues. Punchy telop and meaning-chunk telop
  (e.g. max 3 lines) must override them in the plan and print
  the limits used beside the verdicts; an override discovered
  after a FAIL is not a plan. When a cue is too fast or too
  long, split it at a meaning boundary or extend it into the
  pause after the speech — never shrink the type to fit.
- Numbers and eye split the work, as before: arithmetic closes
  flicker (< minimum duration), over-long lines, reading speed,
  overlap, sub-2-frame gaps (read as a flash; chain to 2 frames
  or leave >= 0.5 s) and bbox in the platform UI zone (vertical:
  bottom past ~0.78 of frame height sits under app buttons/
  caption). It cannot close face/mouth cover or break
  naturalness, so no eye check is PENDING however clean the
  numbers, and eye ng is FAIL. No measured speech window is
  likewise PENDING on sync: appearing well before speech spoils
  the line, appearing > 0.5 s late or vanishing mid-speech is
  REVIEW (borrowing ~0.5 s into the following pause is fine).
- Bundled check: `python3 scripts/telop_acceptance.py cues.csv`
  (cue,start,end,text,speech_start,speech_end,eye,bbox; `|` =
  line break; --max-lines/--max-cps/etc. for planned telop
  overrides). Worked rows in
  `examples/telop-acceptance-2026-12-22.md`.

Sources collected 2026-12-22 via Google search:
https://partnerhelp.netflixstudios.com/hc/en-us/articles/215767517-Japanese-Timed-Text-Style-Guide ,
https://sobalabs.ai/blog/netflix-timed-text-rules-qc-agent/ ,
https://www.noupload.tools/guides/captions-for-short-video/ ,
https://onecraft.app/blog/video-captions-best-practices/

### Delivery spec: destination acceptance, not just size (第7弾, 2026-12-22)

- Pass 5 (delivery) gets a spec row in the plan-time list, fixed
  before rendering: filename pattern, DISPLAY dimensions, duration,
  constant fps, video/audio codecs, pixel format, colour tags,
  bitrate ceiling, container, caption file + required wording.
  check_acceptance.py (第1弾) only asks "roughly the size/duration
  asked for"; a file can pass that and still be rejected, cropped,
  squashed or washed out at the destination.
- Dimensions are display dimensions: coded width/height lie for
  rotated files (1280x720 coded + 270deg display matrix plays as
  720x1280), and SAR != 1:1 squashes in players that ignore it.
  Rotation carried only as metadata is REVIEW for delivery — some
  pipelines ignore or drop the matrix; bake orientation into pixels
  unless the plan explicitly allows metadata rotation. Attached
  pictures do not count as the video stream.
- Frame rate is a cadence, not an average: r_frame_rate vs
  avg_frame_rate diverging >2% flags VFR suspicion (REVIEW) —
  editors and caption tools assuming CFR drift out of sync.
  Destination defaults to state in the plan (Reels): 9:16
  1080x1920 (720x1280 accepted), h264/hevc progressive 4:2:0,
  23-60 fps constant, video VBR <=25 Mbps, AAC <=48 kHz
  mono/stereo, moov atom in front (faststart; moov after mdat is
  REVIEW — no progressive start).
- Colour tags are part of the spec: untagged range/matrix/
  primaries/transfer is REVIEW because each player guesses
  (limited-as-full washes out, full-as-limited crushes); tag
  bt709/tv explicitly at render. Bitrate has two ends: over the
  ceiling is FAIL, starved (<0.04 bits/pixel/frame) is REVIEW for
  blocking on motion/text. Audio/video start offset >0.1 s or
  stream durations differing >0.5 s is REVIEW (lip-sync / tail cut).
- The caption is a delivered file, checked like one: missing or
  empty is FAIL, required wording (this team: 「全部AI」 even in
  trials) absent is FAIL, and required wording with no caption
  file supplied is PENDING — never passed on intent. Filename
  pattern is checked against the plan's naming rule, not eyeballed.
- Bundled check: `python3 scripts/delivery_spec.py finished.mp4
  --width 720 --height 1280 --duration 20.93 --fps 30 --caption
  caption.txt --require-text 全部AI --filename-regex '...'`.
  Worked rows incl. real CM v7 (PASS=10, colour tags untagged
  REVIEW) in `examples/delivery-spec-2026-12-22.md`.

Sources collected 2026-12-22 via Google search:
https://publishclip.com/blog/instagram-reels-size-and-specs ,
https://genrelay.ai/blog/ai-video-api-rotation-metadata ,
https://quickveed.com/blogs/variable-frame-rate ,
https://inkslop.com/blog/why-black-isnt-black

### Reference pack: close the inputs before generating (第8弾, 2026-12-24)

- The pack handed to the generator is a plan-time list, one row
  per slot: order, path, role, borrow, eye. Order is a
  conditioning variable, not filing — whichever pattern the team
  is testing (nearest-cell first, sketch-first 4-set, …), the
  plan states it (`--expect-first`) and the rows are 1..N with no
  gaps or repeats, so the handed-over order is reconstructable
  after the fact. Count is checked against the generator's
  stated ceiling (`--max-refs`, default 14): over-ceiling packs
  get their tail dropped or blended silently.
- One image, one job. Each row declares a role (nearest-cell /
  anchor / hairstyle / outfit / composition / background / prop /
  style / sketch …) and borrow text saying what to take and what
  to ignore. Two rows with the same role are REVIEW: same-job
  references are averaged into a compromise nobody chose, and
  when they disagree (hair length, outfit) the model resolves the
  conflict silently into a hybrid. Missing borrow text is
  PENDING — role separation was never declared. Fix order when
  output drifts: remove the conflicting reference, match
  crop/light, reduce count, and only then touch weights.
- Numbers close the mechanical defects: undecodable/missing
  file, byte-identical duplicate (sha256 — a wasted slot that
  double-weights one image, whatever its label says),
  near-duplicate by dHash distance (resized/re-saved copies of
  the same picture; flat images hash unreliably and are flagged
  instead), short side under the floor (default 512px REVIEW,
  half that FAIL — below it the borrowed detail is mostly
  upscaling artefacts), EXIF orientation carried only as
  metadata (some pipelines condition on the sideways stored
  pixels; bake orientation in), alpha channel (compositing
  ground is pipeline-chosen), and composition/background/pose
  references whose aspect conflicts with the target frame
  (crop/letterbox to the target aspect before handing over).
  Display dimensions are measured after EXIF transpose, as in
  delivery spec (第7弾).
- Numbers cannot tell whether the picture matches its label —
  wrong person, wrong outfit, busy background leaking into the
  shot. No eye check is PENDING however clean the measurements;
  eye ng is FAIL. This closes the pack itself; whether to
  generate at all, and with what prompt, stays with
  confirm_before_generating.
- Bundled check: `python3 scripts/reference_pack_acceptance.py
  pack.csv --expect-first nearest-cell` (order,path,role,borrow,
  eye). Worked rows in `examples/reference-pack-2026-12-24.md`.

Sources collected 2026-12-24 via Google search:
https://dev.to/jimmy_fa_df2a6d4a40947e2a/deterministic-multi-reference-image-workflows-aspect-locks-reference-weights-and-seed-control-10b2 ,
https://domer.io/blog/photorealistic-ai-images-multi-image-composition ,
https://www.ipad-safe.com/news/character-reference-sheet-for-ai ,
https://tutes.in/near-duplicate-images-perceptual-hash-postgres/

### Plan versions: which verdicts survive a plan change (第9弾, 2026-12-24)

- A PASS is evidence against the plan version it was earned
  under, not a property of the file. When the plan changes
  mid-production (reference pack swapped, telop cap loosened,
  script line edited, music added by hand), re-earning every
  verdict wastes the checks that cannot have moved, and carrying
  every verdict approves things never checked under the new
  plan. The middle path is traceability: each acceptance item
  declares `depends_on` plan keys at plan time, and a change
  stales exactly the items tracing to changed/added/removed
  keys. A link is a reason to look, not proof of impact — but
  no link is not proof of no impact either.
- Plan identity is content, not timestamp: fingerprint the
  sorted key=value set (sha256, whitespace-normalised) and stamp
  it on the acceptance list, so "which plan was this PASS
  earned under" is answerable after the fact. Duplicate plan
  keys or duplicate items are input errors, not last-one-wins.
- Classify the change before deciding depth: behaviour change
  (value, threshold, boundary, interface) stales dependents —
  loosening a cap stales too, because the old verdict tested
  the stricter rule and carrying it approves the untested band.
  Wording-only (clarification) is REVIEW, never auto-carry: a
  human confirms the rewording changed no behaviour, and that
  confirmation is recorded. Scope change (key added/removed)
  stales dependents and, for additions, usually needs a new
  acceptance item.
- Untraced evidence cannot carry: an item with no `depends_on`,
  or depending on a key in neither plan version, is REVIEW
  until the trace is fixed. A changed key no item depends on is
  an uncovered change (REVIEW) — add an item or record why none
  is needed; silence is how a music track or a new required
  caption line ships unchecked. Non-PASS verdicts stay OPEN
  across a plan change; a change never launders an open item
  into a pass. RETIRED items stay as history, uncounted, so a
  later reader can see which evidence was re-earned and which
  was carried over.
- Bundled check: `python3 scripts/plan_version_diff.py
  plan_old.csv plan_new.csv acceptance.csv` (plan: key,value,
  class; acceptance: item,depends_on,verdict; `*` = whole plan).
  Worked rows in `examples/plan-version-diff-2026-12-24.md`.

Sources collected 2026-12-24 via Google search:
https://reqlens.com/academy/requirements-change-impact-analysis ,
https://ones.com/blog/how-to-assess-the-impact-of-changing-a-technical-requirement-across-dependent-tests-in-2026/ ,
https://ones.com/blog/how-to-manage-requirement-changes-that-affect-test-cases/ ,
https://devexamples.com/articles/how-to-implement-monorepo-build-caching/

### Defect log: recurrence is an acceptance item (第10弾, 2026-12-24)

- A closed defect ticket explains history; it does not check the
  new file. Every defect in the log (template 第3弾) gets a
  regression row in the next version's plan-time list: defect id,
  area, severity, seen count, the check that would catch
  recurrence, check_kind (measured/eye/both), result on the
  CURRENT version. Confirmation (the fix worked once, on the
  version where it was fixed) is not regression (it stayed fixed
  through later changes): clear evidence stamped with an older
  version is PENDING, not PASS.
- Uncovered is a verdict, not an omission: a critical/major or
  repeat (seen>=2) defect with no check item is FAIL; a minor
  one-off without a check is REVIEW. Waivers are REVIEW with a
  recorded reason, never silent PASS — critical waivers
  especially. Retired defects stay in the log with their reason
  (history), but a retired defect that recurs is FAIL again.
- Repeat offenders earn trust slowly: seen>=3 needs clear_streak
  >=2 consecutive versions; one clear is provisional REVIEW.
  The check must be the cheapest reliable one that catches the
  user-visible failure (measured where numbers close it, eye
  where they cannot, both where each covers the other's blind
  spot) and must look around the fix — neighbours of the changed
  thing (adjacent cuts, other roles/slots), not only the exact
  original case, or the narrow ticket-shaped check misses the
  surrounding risk.
- Defects cluster: an area holding >=3 active defects, or >=40%
  of >=5, is flagged HOTSPOT even when each row is clear. That
  area gets neighbour checks and earlier attention next version;
  quiet areas get the smoke check, not equal effort. A clean
  regression run proves only that logged defects did not recur —
  it says nothing about defects never logged.
- Bundled check: `python3 scripts/defect_regression.py
  defects.csv --current-version v8` (defect,area,severity,seen,
  check,check_kind,result,checked_version,clear_streak,
  waiver_reason,status). Worked rows in
  `examples/defect-regression-2026-12-24.md`.

Sources collected 2026-12-24 via Google search:
https://alwaysqa.com/blog/how-to-turn-bug-reports-into-regression-tests/ ,
https://sudarshantechlabs.com/blog/regression-testing-strategy ,
https://trustedinstitute.com/concept/istqb-ctal-ta/test-analyst-in-risk-based-testing/risk-based-and-history-based-regression-test-selection/ ,
https://aqua-cloud.io/defect-clustering-software-testing/

### Candidate selection: gates first, score second, no least-bad winner (第11弾, 2026-12-24)

- Selecting one keeper from a batch is an acceptance item written
  before generating: hard gates (identity, required objects/strap,
  composition, destination fit), soft-score criteria, min-score,
  tie band + declared tiebreak, batch size N and the cap it draws
  on. Review in passes — reject blockers first, score survivors
  against the same brief, inspect detail only once the field is
  small — and judge survivors side by side at delivery size, not
  one at a time in arrival order (newest/first bias is not quality).
- Gates and scores do not trade: gate fail or eye ng is REJECT at
  any soft score (the prettiest candidate with the wrong outfit
  still loses), and every rejection carries a recorded reason.
  Gate pending, no eye judgement, or no score is HOLD — unjudged
  is not eligible, however promising it looks in the grid.
- A margin inside the tie band is a TIE, not a win: judgement
  scores are noisy, and the winner of a large batch won partly on
  that noise (winner's curse — its score overstates expected
  quality, more so as N grows and as near-duplicates shrink the
  effective N). Separate ties by the plan's declared tiebreak or
  a side-by-side eye judgement; never report the winner's score
  as the batch's expected quality.
- No eligible candidate, or best eligible under min-score, is
  NO_WINNER: do not lower the gate or promote the least-bad after
  seeing the batch. Read the rejection reasons instead — the same
  reason dominating (>=3 and >=half) is systematic: fix plan,
  prompt or reference before regenerating, or the next batch
  re-rolls the same defect. A recorded pick that is rejected,
  held, or not the winner must carry an override reason.
- Report N / eligible / hold / reject, the margin, and rejection
  reasons with the winner; "picked the best one" alone hides
  whether the batch nearly failed. Keep prompt/seed/settings and
  the full candidate table for the keeper.
- Bundled check: `python3 scripts/candidate_selection.py
  candidates.csv` (candidate,gate,score,eye,reason,picked,
  dup_group,tiebreak; --min-score/--tie-band). Worked rows in
  `examples/candidate-selection-2026-12-24.md`.

Sources collected 2026-12-24 via Google search:
https://hardeststories.com/ai-image-curation/ ,
https://koox.ai/posts/ai-image-generation-workflow-review-gate-refine-regenerate/ ,
https://www.preprints.org/manuscript/202608.2051 ,
https://buildwithaitoday.com/wiki/winners-curse

### Provenance pack: documented vs reproducible, never overclaim (第12弾, 2026-12-24)

- Every delivered artifact ships with a provenance pack beside it
  (key,value rows): artifact id/path/sha256, plan fingerprint
  (第9弾), full prompt text, hashed reference pack (第8弾) or
  declared none, model name/version/hosting, seed or a stated
  seed-unavailable reason, explicit settings summary, tool
  name/version, lineage parent id + edit list, AI disclosure
  label, approval by/verdict, and claim.level. The pack binds to
  exact bytes: hash mismatch or a missing file is FAIL, and the
  fix is re-earning verdicts, never editing the hash to match.
  Duplicate keys are input errors, not last-one-wins.
- Grade the pack honestly. DOCUMENTED means the archived file +
  hash is the truth and the recipe is supporting documentation.
  REPRODUCIBLE requires all of: pinned model version (not
  latest/main/auto), local hosting, prompt text (a prompt hash
  proves which prompt, it cannot re-run it), hashed references
  (names alone drift: same filename, different bytes), a recorded
  seed, explicit settings with no auto/default, and tool version.
  A seed alone reproduces nothing: weights, scheduler, library
  versions and hardware are part of the function, and hosted
  models roll forward under the same name, so the same seed maps
  to different output later. Claiming reproducible at documented
  grade is FAIL (overclaim), not a wording issue.
- A complete pack at documented grade is a PASS, with grade
  limiters (unpinned version, seed unavailable with reason) as
  NOTEs, not perpetual REVIEWs: the team often cannot pin a
  hosted model, and acceptance should reward recording that
  plainly instead of implying a re-run guarantee. Missing
  approval/disclosure is PENDING; references undeclared or prompt
  missing is FAIL; edits without tool version, parent lineage
  missing, or an approval verdict other than pass is REVIEW.
  This is the sidecar-record half of provenance; signed in-file
  manifests (C2PA/Content Credentials: assertions, ingredients,
  content-binding hash) travel with the file where supported,
  but a credential proves who signed which statements about
  which bytes, not that the statements are true, and platforms
  can strip it — keep the sidecar pack either way.
- Bundled check: `python3 scripts/provenance_pack.py pack.csv`
  (artifact.path resolved against the csv directory, or
  --base-dir). Worked rows in
  `examples/provenance-pack-2026-12-24.md`.

Sources collected 2026-12-24 via Google search:
https://providia.app/learn/ai-image-generation/reproducibility-and-budgets ,
https://theneuralbase.com/multimodal-generation/learn/advanced/versioning-generated-assets/ ,
https://aitoolsguidebook.com/en/articles/ai-image-seed-not-reproducible/ ,
https://alan-turing-institute.github.io/tea-techniques/techniques/c2pa-content-credentials/

### Accessibility: flash, contrast, text size, loudness jumps (第13弾, 2026-12-24)

- Write the accessibility rows at plan time, not as a post-hoc
  vibe: flash limit, one row per burned-in text (role, colours,
  worst-frame background, plate, font size, eye), declared audio
  (none|speech|music — music added later by hand is a new
  version and re-opens the audio rows, cf. 第9弾), flash-eye and
  ear checks. Undeclared text/audio is PENDING, never passed:
  unchecked is not the same as absent.
- Flash is a safety item, not a style item: more than 3 flashes
  in any 1 s window (WCAG 2.3.1 shape: opposing luminance
  changes, darker state below threshold; saturated red counts
  separately) can trigger seizures. The bundled screen measures
  full-frame mean luminance + red dominance per frame and fails
  >3 candidate flashes in 1 s, reviews exactly 3, and wraps the
  series across the loop seam for looped clips. It is a screen,
  not a WCAG/Harding/PEAT certification: mean luminance is blind
  to small-area flashing, so a human flash-eye check (or a
  dedicated photosensitivity tool) is required for PASS.
- Contrast is judged on the worst frame behind the text, never
  the calmest: caption/essential text needs 4.5:1 (WCAG AA), a
  large bold hook (font >=5% of frame height) 3:1. A plate/scrim
  earns its contrast by blending over that worst frame — record
  plate colour + opacity and compute the effective ground,
  instead of hoping the footage stays dark. Decorative text is
  exempt only when declared decorative in the plan.
- Burned-in text size has a floor because the viewer cannot
  enlarge it: line height ~1.2x font must reach 3.9% of frame
  height for 9:16 (BBC subtitle floor), i.e. font >=3.25% of
  frame height (62px at 1920). Below-floor essential text is
  FAIL; the fix is splitting the cue (第6弾), never shrinking
  type to fit. Numbers still cannot see face/mouth cover or a
  busy background: no eye check is PENDING, eye ng is FAIL.
- Loudness jumps are the audio startle item: 0.4 s RMS windows
  (a proxy, explicitly not LUFS), upward jump >=24 dB FAIL,
  >=15 dB REVIEW, clipped samples FAIL, sample peak >-1 dBFS
  REVIEW (true peak unmeasured; re-encode can push it over).
  Integrated loudness (~-14 LUFS habit, no platform publishes a
  Reels/TikTok target) stays a mastering item in 第5弾's audio
  rows; this check closes only sudden change. Declared audio
  with no stream is FAIL; ear ng is FAIL whatever the numbers say.
- Bundled check: `python3 scripts/accessibility_acceptance.py
  finished.mp4 text.csv --flash-eye ok --audio music`
  (text: item,role,fg,bg,worst_bg,plate,plate_opacity,font_px,
  frame_height,bold,eye). Worked rows in
  `examples/accessibility-acceptance-2026-12-24.md`.

Sources collected 2026-12-24 via Google search:
https://www.w3.org/WAI/WCAG21/Understanding/three-flashes-or-below-threshold.html ,
https://sosyally.com/academy/on-screen-text-readability-vertical-video/ ,
https://capsai.co/blogs/subtitle-font-size-for-reels-shorts-and-tiktok ,
https://www.splycerai.com/guides/audio-loudness-lufs

### Loop playback: the seam is an unedited cut (第14弾, 2026-12-24)

- A looping player cuts last frame/sample straight back to the
  first, no transition, no interpolation. Declare intent at plan
  time (seamless vs hard-cut restart) and audio kind; undeclared
  is PENDING. Measure the delivered file, not the master:
  re-encode priming/padding alone can move the audio seam.
- Visual seam step (last->first pixel diff) is judged against the
  clip's own median adjacent-frame step, not a universal number:
  <=1.5x median passes, <=3x REVIEW, above FAIL. First==last
  exactly while the clip moves is REVIEW, not perfect: that frame
  shows twice and motion stalls one frame period — trim the
  out-point one frame BEFORE the matching frame. Frozen head/tail
  steps likewise read as "finished". Seam luminance jump >0.10
  REVIEW, >0.20 FAIL (exposure flash every cycle; the flash
  screen in 第13弾 with --looped still applies separately).
- Audio click is the unpredicted discontinuity: first sample
  minus tail-slope prediction (last + (last-prev)), NOT raw
  |first-last| — a loud sine steps that far every sample
  legitimately. >-30 dBFS FAIL, -50..-30 REVIEW. Zero-crossing
  cuts minimise the step but opposite slopes leave a derivative
  kink (thump), so match slope direction too, or micro-crossfade
  2-10 ms / cut on the beat. Head vs tail RMS (100 ms) >12 dB
  apart REVIEW, >24 FAIL; >0.3 s silence against a loud other
  side is a dead gap every cycle, REVIEW unless declared.
- Declared hard-cut makes visual seam size a NOTE for the eye,
  but audio click and luminance flash still apply. Numbers
  cannot see pose/momentum direction or text reflow: eye (watch
  >=3 consecutive loops) and ear (>=3 seams) checks are required
  for PASS, ng is FAIL. Fixes in order: re-trim to a natural
  cycle/matched pose, crossfade tail into head, split-and-swap
  halves so the seam becomes a chosen mid-clip crossfade.
- Bundled check: `python3 scripts/loop_acceptance.py finished.mp4
  --audio music --eye ok --ear ok` (add --intent hard-cut when
  declared). Worked rows in `examples/loop-acceptance-2026-12-24.md`.

Sources collected 2026-12-24 via Google search:
https://airloop.live/blog/how-to-make-a-seamless-video-loop ,
https://scriptlyai.app/blog/make-seamless-video-loop ,
https://looppoint.pro/zero-crossing-loop-benchmark ,
https://samplestack.app/learn/why-your-loop-clicks/

### Cover / thumbnail: one file, many crops (第15弾, 2026-12-24)

- A 9:16 cover is shown as a 3:4 profile-grid tile (middle
  1080x1440 of 1080x1920, ~240px lost top/bottom), a 4:5 feed
  preview (middle 1080x1350), possibly a square grid tile
  (middle 1080x1080), and full-screen under UI (top ~14%,
  bottom ~35%, sides ~6%). Judge it in those crops, never only
  at full size: a headline across the top is balanced in the
  editor and deleted by the grid. The usable title band is the
  overlap, roughly y 0.22..0.65 of height.
- Declare what must survive (items CSV: item,role,x0,y0,x1,y1
  normalised, role face/title/subject/logo, title adds font_px
  and fg). Crossing the 3:4 grid crop is FAIL (words or
  head/chin cut where the back catalogue is indexed); crossing
  only 4:5/square, kissing a crop edge (<2% inside), side
  margin <6%, or a title in the playback UI band is REVIEW;
  side margin <2% FAIL. No items declared is PENDING.
- Small-size legibility is arithmetic: a grid tile is ~131pt
  on a 393pt phone, so title type renders at
  font_px*131/width points; <11pt (91px at 1080 wide) FAIL,
  aim 104-140px. Title over ~12 full-width chars / 5 words
  REVIEW, over 20 chars FAIL — shorten the words, never shrink
  the type. Title repeating the caption verbatim is REVIEW.
  Face under 15% of tile height REVIEW, under 8% FAIL.
- Title contrast is measured against the actual pixels ringing
  the title box (quartile nearest the fg luminance), not the
  intended ground: <3:1 FAIL, <4.5:1 REVIEW; earn it with a
  plate/outline (第13弾 contrast rules still apply). File:
  off-ratio aspect FAIL (platform crops at its offset),
  width <420 FAIL / <720 REVIEW, >8MB FAIL, alpha or EXIF
  orientation REVIEW, CMYK FAIL.
- Numbers cannot read the tile or check honesty: generate
  131px grid/feed/square previews (--preview-dir), read them
  at arm's length, then --small-eye ok; --promise ok declares
  the cover's scene/face/outfit actually appears in the body.
  Missing is PENDING, ng is FAIL. Identical/near-duplicate of
  a previous cover (--previous, dHash) is FAIL/REVIEW.
- Bundled check: `python3 scripts/cover_acceptance.py cover.jpg
  items.csv --small-eye ok --promise ok --title-text "..."
  --preview-dir previews`. Worked rows in
  `examples/cover-acceptance-2026-12-24.md`.

Sources collected 2026-12-24 via Google search:
https://lainagency.com/resources/instagram-reels-covers-templates ,
https://makemoonshot.co/blog/reel-cover-size-safe-zone ,
https://ai.byteplus.com/resources/mobile-first-thumbnails-contrast-and-readability-on-small-screens ,
https://videobb.com/guides/creators/video-thumbnails-that-get-clicks

### Delivered loudness: integrated LUFS / true peak / balance (第16弾, 2026-12-24)

- Segment RMS (第5弾) and the jump screen (第13弾) never say how
  loud the delivered file plays next to the feed. Platforms
  normalise playback toward a reference (~-14 LUFS integrated
  YouTube/Spotify/Reels-class, -16 podcast, -23 EBU R128) and
  the rule is one-way: louder is turned down, quieter is NOT
  turned up. The band is therefore asymmetric: within +-1 LU
  of the planned --target PASS, 1-3 LU hot REVIEW, >3 hot FAIL
  (limiting spent on loudness the platform discards), 1-2 LU
  quiet REVIEW, >2 quiet FAIL (nothing downstream fixes it).
  Measure the delivered file itself — lossy encode moves true
  peak — via ffmpeg loudnorm's measure pass; input_i/input_tp/
  input_lra are the measurements, output_* are predictions for
  a file never written. Silence (-inf) and declared-but-absent
  audio FAIL; undeclared audio expectation PENDING.
- True peak >-1.0 dBTP FAIL (inter-sample peaks clip on AAC/
  Opus re-encode while the sample meter stays under 0),
  -1.5..-1.0 REVIEW, <=-1.5 PASS. Sample peak is not a
  substitute. Fix arithmetic is printed: gain = target - I;
  if TP + gain <= -1.0 one linear gain reaches target (two-pass
  loudnorm linear=true with measured values, re-measure the
  result, set -ar yourself); otherwise reaching target needs
  limiting/dynamic processing — a mix decision, REVIEW. One-
  pass loudnorm is dynamic, can pump, and leaks 192 kHz.
- LRA (EBU Tech 3342): speech/mixed >12 LU REVIEW, speech
  >18 FAIL — BS.1770 gating can integrate a half-inaudible
  file to exactly -14.0, LRA is what catches it. Under 60 s
  LRA is a NOTE only (EBU short-form drops it as acceptance).
  PLR = TP - I <6 LU REVIEW: loudness bought by flattening.
- Dialogue/music balance cannot be read out of a finished mix
  (a loud bed raises integrated while the voice feels quieter).
  Measure stems as mixed: music 12-18 LU under voice PASS,
  8-12 / 18-25 REVIEW, <8 FAIL (consonants 1-4 kHz masked),
  >25 REVIEW. Declared dialogue+music without stems PENDING.
  --ear ok (phone speaker, whole file) required; ng FAIL.
- Bundled check: `python3 scripts/loudness_acceptance.py
  finished.mp4 --target -14 --kind mixed --ear ok` (add
  --voice-stem/--music-stem when both exist). Worked rows in
  `examples/loudness-acceptance-2026-12-24.md`.

Sources collected 2026-12-24 via Google search:
https://www.ffmpeg-cookbook.com/en/articles/loudness-normalization/ ,
https://www.charj.it/blog/ffmpeg-loudness-normalization ,
https://umbrellacreators.com/blog/how-to-normalize-audio-for-youtube ,
https://www.loudmeter.net/what-is-lra ,
https://dialoguefirst.pages.dev/articles/mixing-dialogue-with-music

### Opening hook: first frame + first 3 seconds (第17弾, 2026-12-24)

- The swipe decision fires around 1.3-1.7 s and most feed
  playback starts muted, so judge the hook where it happens:
  frame 0 and the first 3 s of the delivered file, not the
  script's intention. Cover (第15弾) is the still that indexes
  the catalogue; the hook is the moving opening that earns the
  view. Post-publication skip rate / stayed-to-watch (first
  3 s) is the real score -- this check only refuses openings
  that cannot earn it.
- Measured from the file: first frame near-black (mean
  luminance <0.02) FAIL, dark (<0.08) or near-blank flat
  REVIEW, luminance still ramping at 0.5 s (fade-in) REVIEW.
  Dead head of identical frames >0.3 s REVIEW, >0.8 s FAIL;
  no motion in the first 1 s REVIEW, no motion and no cut in
  3 s FAIL. Declared speech/music with audio onset (first
  sample above -40 dBFS) >0.5 s REVIEW, >1.0 s FAIL, silent
  head or missing stream FAIL; undeclared audio PENDING,
  declared none is a legitimate visual-only hook (NOTE).
- Declared at plan time (the file cannot read its own text):
  hook text must be printed at frame 0 at full opacity --
  start >0.1 s REVIEW, >0.5 s FAIL; a fade/slide/typewriter
  hands the muted majority a blank frame in the decision
  window. Weighted length (full-width=1, half=0.5) >16 REVIEW,
  >24 FAIL: shorten the words, never shrink the type (第6弾/
  第15弾 floors still apply). Shown shorter than
  max(1.0 s, chars/8) REVIEW. No hook text declared PENDING;
  --hook-text none declares a deliberate text-free visual hook.
- First spoken line opening with a greeting/warm-up (hi guys,
  so today, こんにちは, 今日は, まず最初に...) REVIEW: cut to
  the first interesting clause, mid-sentence is fine, record
  the run-up and delete it. Hook text sharing no content token
  with the first line REVIEW: different messages for muted vs
  unmuted audiences (crude screen, eye decides).
- Numbers cannot tell whether the promise is interesting or
  honest: --muted-eye ok (first 3 s muted on a phone; who is
  it for, what do they get, why wait) and --payoff ok (body
  delivers the promise before the 4-8 s clickbait-whiplash
  cliff) are required for PASS, missing PENDING, ng FAIL.
- Bundled check: `python3 scripts/hook_acceptance.py
  finished.mp4 --hook-text "..." --text-start 0 --text-end 2.5
  --first-line "..." --audio speech --muted-eye ok --payoff ok`.
  Worked rows in `examples/hook-acceptance-2026-12-24.md`.

Sources collected 2026-12-24 via Google search:
https://creatorlanehq.com/blog/first-three-seconds-instagram-hook-anatomy-2026 ,
https://heduno.com/guides/creators/write-hooks-that-stop-the-scroll ,
https://www.snapreelz.com/guides/reels-hook-first-3-seconds ,
https://zellahq.com/blog/hook-editing-first-3-seconds/

### Script fact claims: source table + counterexample rule (第18弾, 2026-12-26)

- The fact-check procedure (extract claims, match each to a source,
  counterexample-search all/none/only claims, keep the source table
  with the script) lives in the reelkit skill; this is the judging
  side that closes it before generation. One row per factual claim
  in the plan-time list: claim text as worded, kind
  (fact/universal/nonexistence/superlative/opinion/prediction),
  source URL + source_type + checked_date, support verdict,
  counterexample search record, volatile flag. Split compound
  sentences first: one sentence can hold a true figure, a false
  superlative and an unchecked cause, and a single verdict hides
  which part failed. Pin scope (who/where/when/what is measured)
  before searching; a claim too vague to pin is a finding, not a pass.
- A citation existing is not a citation supporting the sentence:
  `support` is a human declaration after reading the source and
  comparing number/unit/date/scope/exceptions against the exact
  wording. Unchecked support is PENDING however official the URL
  looks; partial support is REVIEW (narrow the script to what the
  source says); contradicts is FAIL. Weak sources (tertiary/social/
  unknown) and undeclared source_type are REVIEW: find the primary/
  official record, and remember ten pages citing one press release
  are one source, not ten.
- Universal-class claims (全部/すべて/唯一/必ず/存在しない, all/
  never/only) cannot close on confirming examples: a recorded
  counterexample search is mandatory, missing is PENDING, and a
  counterexample found is FAIL until the wording is weakened or the
  claim dropped and re-rowed. A universal assertion with neither
  source nor counterexample search is FAIL outright (the
  「サブスクは全部カバー」shape). A fact row whose text carries
  universal markers but was classed fact is REVIEW: reclassify so
  the rule applies instead of routing around it.
- Dates are part of fitness: no checked_date is PENDING (the table
  cannot be re-audited), a future check date is FAIL, volatile
  claims (prices, service coverage, rankings) go REVIEW when
  checked >30 days ago or resting on a >180-day-old source, other
  claims at >365 days. A statement true of last year's data can be
  false under the same wording today.
- Opinion/prediction rows are NOTE (only attribution is checkable)
  unless they embed a figure or year, which is REVIEW: split the
  embedded fact into its own row; an opinion never launders a fact.
  Extraction completeness gets a screen, not a proof: with
  `--script`, lines carrying universal markers or figures must tag
  a claim id (`[c1]`), untagged is PENDING; zero rows is PENDING
  unless `--no-factual-claims` declares the extraction pass.
- Bundled check: `python3 scripts/fact_claim_acceptance.py
  claims.csv --script script.txt` (columns in the script header).
  Worked rows in `examples/fact-claim-acceptance-2026-12-26.md`.

Sources collected 2026-12-26 via Google search:
https://cantivia.com/guides/how-to-fact-check ,
https://androidexperto.com/how-to-fact-check-ai-research-without-relying-on-its-citations/ ,
https://jobhuntdaily.com/fact-checking-method-for-experts ,
https://edukatesingapore.com/2026/09/04/how-editorial-fact-checking-and-source-verification-work/

### Aspect-ratio variants: crop / pad / outpaint acceptance (第19弾, 2026-12-26)

- A variant (4:5 / 1:1 / 16:9 from a 9:16 master) is a new delivery,
  not a resize: crop discards pixels (9:16→1:1 keeps ~56% of the
  height, →16:9 ~32%), pad/blur-pad keeps every pixel but shows it
  smaller, outpaint/re-render invents the new edges, stretch is
  never acceptable. Decide the variant set at plan time and keep
  face/text/logo inside the intersection of the planned windows;
  a variant invented after delivery inherits whatever the master
  framing left at the edges. (One file's cover crops are 第15弾,
  its delivery spec 第7弾.)
- Per variant row: target ratio, method, file size, source_kind,
  crop window in normalised master coordinates, text_relaid,
  duration, fps, eye. File ratio off target >1% is FAIL (the
  platform crops the rest at its own offset); short side <720px
  REVIEW, <480px FAIL; odd dimensions REVIEW. Every variant is cut
  from the master, never from another variant (crop-of-crop plus a
  second lossy encode is REVIEW); undeclared method/source is
  PENDING.
- Crop geometry is arithmetic before taste: window ratio must match
  the target within 2% (else filling the frame scales
  non-uniformly), kept-area fraction is printed and <35% is REVIEW
  (pad or re-edit is usually more honest), upscale from kept pixels
  >1.25x REVIEW and >2x FAIL — a 1080-wide vertical master cannot
  fill 1920x1080 sharply whatever the exporter claims. Must-survive
  items (face/text/logo/subject boxes in master coordinates)
  crossing the window are FAIL, kissing its edge REVIEW, and no
  items declared is PENDING.
- Pad honesty: picture-area fraction is printed, <50% REVIEW (small,
  reads as made for another placement); blur fill must not fake
  content (hands, text, a second person) at the edges. Outpaint/
  re-render is always REVIEW: the edges are generated, face/text
  need re-checking in the variant (第2/4/6弾), and it is never
  presented as the original framing.
- Burned-in titles/captions are a separate layer to re-lay per
  ratio: carried-over text on crop/outpaint/rerender is REVIEW
  (cut, or under platform UI), undeclared while a text item exists
  PENDING. A variant changes the frame, never the edit: duration
  off the master >0.1s REVIEW, >0.5s FAIL (re-approve as a new
  edit), fps change REVIEW. Eye ok per variant at phone size is
  required, missing PENDING, ng FAIL; zero variants is PENDING
  unless --no-variants declares the master ratio the only delivery.
- Bundled check: `python3 scripts/aspect_variant_acceptance.py
  variants.csv items.csv --master-width 1080 --master-height 1920
  --master-duration 20 --master-fps 30`. Worked rows in
  `examples/aspect-variant-acceptance-2026-12-26.md`.

Sources collected 2026-12-26 via Google search:
https://framenotion.com/blog/how-to-edit-a-video-ad-for-multiple-aspect-ratios ,
https://post.mov/articles/resize-a-finished-edit-for-vertical-and-square ,
https://mediaoptimizationlab.com/designing-reliable-crops-and-focal-rules-for-short-form-social-video/ ,
https://crispvideo.app/learn/what-is-aspect-ratio/ ,
https://riffkit.ai/blog/crop-vs-outpaint-vs-rerender-aspect-ratio

### End card: final-frame hold, reading time, series identity (第20弾, 2026-12-26)

- The end card is the last thing read and the frame a paused /
  finished player keeps showing, so close it on its own: hold time,
  reading time inside that hold, the handover from the body, and
  series identity. (Body telop cues are 第6弾, the cover image
  第15弾, the opening hook 第17弾.) Budget the card inside the edit
  at plan time — entrance + stable reading time + exit — instead of
  appending whatever seconds remain.
- Hold arithmetic: stable hold = hold - entrance - exit; text still
  animating in or already fading out is not readable time. Hold
  <1.0s FAIL (a flicker), entrance >0.8s REVIEW, stable <1.0s FAIL.
  A card ending before the video ends is REVIEW (trailing frames),
  and final_frame_is_card=no is FAIL: the paused player shows black
  or a body frame, not the card. Check the literal last frame.
- Reading time: required stable = max(1.5, 0.8 + weighted_chars/12)
  over all lines (full-width 1, half-width 0.5). A static card with
  nothing competing reads faster than subtitles, but a name+handle
  card still needs ~2s and one carrying a notice/CTA 3s+. Stable
  under 70% of required FAIL, under required REVIEW; cut lines or
  lengthen the hold, never shrink the type to fit. >5 lines, a line
  over 20 weighted chars, or a duplicated line is REVIEW; lines
  undeclared PENDING.
- Proportion and platform window: on short-form a hold over both 5s
  and 25% of the video is REVIEW (padding). For a YouTube end
  screen the window is platform law: video <25s gets none at all
  (FAIL), elements live only in the last 5-20s (starting earlier
  FAIL, hold <5s REVIEW), at most 4 elements (more FAIL). Decide
  which platform's card this is before editing the outro.
- Handover: transition undeclared PENDING. Speech running >0.2s
  into the card REVIEW (talking over it / cut mid-sentence), speech
  ending after the card FAIL. Audio ending before the card starts
  REVIEW (the whole card is dead air), audio cut at full level with
  no fade REVIEW. Undeclared speech/audio ends are noted, never
  counted as evidence.
- Identity is exact, not taste: series label / handle against the
  expected values mismatch FAIL (the wrong series card shipped),
  missing against an expectation PENDING; across a batch, differing
  labels/handles REVIEW (series drift). A required disclosure line
  (e.g. 全部AI) missing FAIL. CTA count >2 REVIEW (choice dilution;
  one primary action), undeclared PENDING. Text bbox into the
  platform UI zone (bottom past 0.78, right past 0.94, top above
  0.04) REVIEW, undeclared PENDING. Eye ok at phone size including
  paused on the final frame, missing PENDING, ng FAIL; zero rows
  PENDING unless --no-end-card declares ending on the body.
- Bundled check: `python3 scripts/end_card_acceptance.py cards.csv
  --expected-series TEXT --expected-handle TEXT
  --require-disclosure` (columns in the script header). Worked rows
  in `examples/end-card-acceptance-2026-12-26.md`.

Sources collected 2026-12-26 via Google search:
https://www.overseeros.com/blog/how-long-should-on-screen-text-stay-youtube ,
https://viewgum.com/guides/add-your-logo-and-phone-number-to-short-videos ,
https://pacinghouse.com/guides/youtube-end-screen/ ,
https://genflick.com/blog/remotion-kinetic-typography-lower-thirds-branded-closers

### Colour / exposure continuity across cuts (第21弾, 2026-12-26)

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

### On-screen text reading time: whole-piece load (第22弾, 2026-12-26)

- Subtitle cues are 第6弾 and the closing card alone is 第20弾;
  this closes every text element in the piece -- title, callout,
  panel, lower-third, label, CTA -- including simultaneous load.
  Eyes read sequentially, so two elements that each pass alone can
  fail together; per-cue checks never see that.
- Required stable (settled, fully legible) time = 0.4s orientation
  + reading, where reading is weighted_chars/8 per second for
  Japanese large telop-style text (subtitle speed 4/s is 第6弾, a
  static card with nothing competing 12/s is 第20弾 -- three
  different contexts, three declared rates, never override toward
  faster without a stated audience reason) or words/3.0 per second
  for English (180wpm, the BBC subtitle ceiling; graphics carrying
  new information read slower than subtitles repeating speech, not
  faster). Multipliers: new_info x1.25, over motion or speech
  x1.15, over both x1.3; unfamiliar terms/names/numbers +0.3s.
  Floor 0.83s (the five-sixths flicker floor), 1.5s for a panel or
  reference the viewer must inspect. relation (repeats speech vs
  only carrier), context, and load are plan-time declarations;
  undeclared is PENDING, never assumed fast. No default rate is
  invented for an undeclared script.
- Stable = display - entrance - exit; animating text is not
  readable time. Stable under 70% of required FAIL, under required
  REVIEW, and the fix is printed as arithmetic: extend by the
  deficit, cut to the characters that fit, or split into N
  sequential chunks. Shrinking the type to fit is never the fix.
  Word/line-by-word reveal eats the hold from the front: judge the
  last revealed part by what remains after it appears.
- Stale is also a defect: stable over max(7s, 2.5x required) is
  REVIEW (re-reading, dead screen) except reference/CTA, where
  lingering is the point. A long hold never substitutes for
  splitting an overloaded element.
- Across elements: overlapping stable windows form a cluster whose
  required times sum against the cluster span (over by >30% FAIL,
  else REVIEW). Speech-repeating text simultaneous with new-info
  text is REVIEW -- read twice, learn once; drop or stagger one.
  Three or more texts back-to-back with <0.2s gaps REVIEW (no eye
  reset; subtitle rows exempt, 第6弾 owns cue gaps, but they still
  count in overlap load). Total required reading over 60% of the
  runtime REVIEW: the viewer is watching text, not the picture.
- Eye ok (watched once, phone size, no pausing) closes REVIEWs
  only, never FAIL/PENDING; missing eye PENDING, ng FAIL. Zero
  rows PENDING unless --no-on-screen-text declares a text-free
  piece.
- Bundled check: `python3 scripts/reading_time_acceptance.py
  texts.csv --duration SECONDS` (columns in the script header).
  Worked rows in `examples/reading-time-acceptance-2026-12-26.md`.

Sources collected 2026-12-26 via Google search:
https://kinofel.com/blog/how-long-should-text-stay-on-screen ,
https://takeonekit.com/guides/how-to-write-on-screen-text-and-captions/ ,
https://www.asendify.co/blog/how-do-i-time-on-screen-text-so-viewers-can-read-it-without-pausing/ ,
https://spreadkit.app/guides/subtitle-guidelines

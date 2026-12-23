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

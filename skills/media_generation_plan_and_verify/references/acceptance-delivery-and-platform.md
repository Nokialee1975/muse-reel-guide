# Acceptance checks: delivery and platform

Delivery spec, accessibility, loop seam, cover crops, opening hook and aspect-ratio variants.

Paths in this file (`examples/`, `scripts/`) are relative to the skill folder `~/workspace/custom-skills/media_generation_plan_and_verify/`. Shared verdict rules and the item routing list are in `references/acceptance-item-checks.md`.

## Delivery spec: destination acceptance, not just size (第7弾, 2026-12-22)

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

## Accessibility: flash, contrast, text size, loudness jumps (第13弾, 2026-12-24)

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
  Reels/TikTok target) is the delivered-loudness item (第16弾);
  this check closes only sudden change. Declared audio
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

## Loop playback: the seam is an unedited cut (第14弾, 2026-12-24)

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

## Cover / thumbnail: one file, many crops (第15弾, 2026-12-24)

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

## Opening hook: first frame + first 3 seconds (第17弾, 2026-12-24)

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

## Aspect-ratio variants: crop / pad / outpaint acceptance (第19弾, 2026-12-26)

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

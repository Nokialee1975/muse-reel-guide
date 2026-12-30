# Acceptance checks: text and reading time

Telop/subtitle cues, whole-piece on-screen text load, and the end card's hold and reading time.

Paths in this file (`examples/`, `scripts/`) are relative to the skill folder `~/workspace/custom-skills/media_generation_plan_and_verify/`. Shared verdict rules and the item routing list are in `references/acceptance-item-checks.md`.

## Telop/subtitles per cue: arithmetic + eye + speech window (第6弾, 2026-12-22)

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

## On-screen text reading time: whole-piece load (第22弾, 2026-12-26)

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

## End card: final-frame hold, reading time, series identity (第20弾, 2026-12-26)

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

# Acceptance checks: audio and loudness

Per-segment audio presence/identity and delivered integrated loudness, true peak and dialogue/music balance.

Paths in this file (`examples/`, `scripts/`) are relative to the skill folder `~/workspace/custom-skills/media_generation_plan_and_verify/`. Shared verdict rules and the item routing list are in `references/acceptance-item-checks.md`.

## Audio per segment: level proves presence, ears prove identity (第5弾, 2026-12-22)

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

## Delivered loudness: integrated LUFS / true peak / balance (第16弾, 2026-12-24)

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

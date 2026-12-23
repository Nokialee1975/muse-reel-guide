# Transcribe spoken audio and check it against the script

Use this after generating narration or a talking clip, to verify what was
actually said. Script-side checks before generation live in
[japanese_narration_reading_check](~/workspace/custom-skills/japanese_narration_reading_check/SKILL.md)
and [english_narration_video_check](~/workspace/custom-skills/english_narration_video_check/SKILL.md);
this skill covers only the post-generation transcript check and does not
repeat their rules.

## Transcribe the generated audio

- Transcribe the finished audio or clip, not the script you sent. The
  transcript is the hypothesis; the intended script is the reference.
- Fix the language explicitly (for example `language="ja"`) instead of
  relying on auto-detection, which fails on short clips that start with
  silence or music.
- Keep segment timestamps. You need them to locate extra speech and to
  find the cut point.
- Treat text that appears over silence, music, or noise with suspicion:
  recognizers hallucinate boilerplate ("thank you for watching",
  channel-subscribe lines) into quiet stretches. A segment with high
  `no_speech_prob` (over about 0.6) that still produced text, especially
  with low `avg_logprob` (below about -1.0), is the typical shape.
  Confirm such a segment by listening or by silence measurement before
  blaming the generator.

## Settings that stop silence hallucination (第2弾, 2026-12-22)

- `no_speech_threshold` alone does not gate silence: a segment is
  skipped only when `no_speech_prob` is high AND `avg_logprob` is low,
  so a confident hallucination ("thank you for watching") survives.
- Do not send silence to the decoder: faster-whisper `vad_filter=True`
  (Silero VAD) with `vad_parameters=dict(min_silence_duration_ms=500,
  speech_pad_ms=400)`. Padding matters — with default padding, short
  clips lose their first word.
- Set `condition_on_previous_text=False` for short generated clips, so
  one window's text is not copied into the next.
- Keep a narrow known-phrase guard: drop a boilerplate phrase only when
  its own segment `no_speech_prob > 0.5`. A broad phrase blocklist eats
  real speech.
- Every guard trades something (VAD can drop quiet real answers).
  Report which settings ran with the transcript, and listen before
  blaming the generator for a flagged segment.
- This environment has no faster-whisper installed yet; until it does,
  these settings are the recipe to apply where transcription runs, and
  the comparison below works on any transcript text.

## Compare transcript to script

- Decide normalization before scoring and state it with the result:
  punctuation and whitespace removed, full/half width unified. The same
  pair can honestly score very differently under different rules.
- For Japanese, score at character level (CER), since there are no word
  spaces. Count substitutions (wrong character), deletions (script
  character not heard), and insertions (extra character heard), divided
  by the reference length. Insertions are unbounded, so the rate can
  exceed 100%.
- Run the bundled comparison instead of eyeballing:
  `python3 scripts/compare_transcript.py --script "<intended line>" --transcript "<heard line>"`
- Read the diff, not just the rate. On a short line one extra particle
  is a large percentage but may be acceptable; a substituted content
  word at a low rate may not be. Weigh errors by what they change.
- Do not build the reference by lightly editing the transcript; that
  flatters the score. The reference is the approved script as written.

## Act on the diff

- Extra speech after the script ends (trailing insertions): measure the
  silent sections (`ffmpeg -af silencedetect=noise=-35dB:d=0.25`) and cut
  where the scripted speech ends. Keep the cut version only.
- A substituted or dropped word inside the line: fix the script text
  first (reading rules are in the narration-check skills), then
  regenerate only that scene.
- Report the result as script, transcript, diff, and rate together, and
  say plainly when the transcript alone cannot settle whether the audio
  or the recognizer was wrong. Listening is the tie-breaker; a matching
  transcript is evidence, not proof.

## Worked example

Google Flow trial, 2026-12-21. Script: 「静かな夜が、好きなの。」
Auto-transcript heard: 「静かな夜がね、好きなのです」
Comparison: S=0 D=0 I=3, CER 3/9 = 33.3% — insertions 「ね」 inside the
line and 「です」 after it. Verdict recorded at the time: match not
confirmed; the extra polite ending changes the register, so this is a
regenerate-or-accept decision for the user, not a silent pass. Full
output in `examples/flow-trial-2026-12-21.md`.

## Sources

Collected 2026-12-22 via Google search (no direct SNS investigation):

- WER/CER definitions, normalization-first scoring, insertions can push
  the rate over 100%: https://www.deluxescribe.com/how-to-measure-transcription-accuracy
  and https://book.rockyshi.dev/streaming-speech/chapters/09-measuring-streaming-asr/
- Silence hallucination in Japanese transcription, `no_speech_prob` /
  `avg_logprob` thresholds: https://claudelab.net/en/articles/api-sdk/claude-whisper-japanese-silence-hallucination-no-speech-prob-vad-field-notes
- Language fixing, `condition_on_previous_text=False`, hallucination
  suppression settings: https://tomodahinata.com/en/blog/openai-whisper-production-guide-selfhost-vs-api
  and https://www.fixdevs.com/blog/whisper-not-working/
- 第2弾 (2026-12-22): no_speech gate needs both signals, VAD filter
  with speech padding, narrow known-phrase guard, measured tradeoffs:
  https://dev.to/ji_ai/whisper-hallucinations-thanks-for-watching-in-9-of-my-transcripts-go5
  and https://dev.to/ji_ai/whisper-hallucinates-on-silence-61-of-700-pauses-became-thank-you-2182
  and https://mixpeek.com/guides/why-does-whisper-make-up-words-during-silence

## Alternatives for better results

- Use [Spoken Audio](/opt/muse/skills/spoken-audio/SKILL.md) to produce a
  voice note and [Podcast Production](/opt/muse/skills/generate_podcast/SKILL.md)
  for a researched episode; use this skill to verify either one's audio
  against its script.

### Local runtime that actually runs (第3弾, 2026-12-22)

- Install in a venv, never system Python:
  `python3 -m venv venv-whisper && venv-whisper/bin/pip install faster-whisper 'av<18'`
  The `av<18` pin is load-bearing: av 19.1.0 breaks faster-whisper
  1.2.1 (`av.open()` rejects `metadata_errors`). Verified 2026-12-22.
- Run the bundled script instead of re-deriving settings:
  `venv-whisper/bin/python scripts/transcribe_audio.py <clip> --language ja`
  It fixes model `small` (multilingual; never an `.en` model for
  Japanese), CPU int8, the 第2弾 VAD settings, and prints JSON with
  the settings that ran, segment timestamps, `no_speech_prob`,
  `avg_logprob`, and a hallucination flag (known phrase AND
  no_speech_prob > 0.5; flagged, not deleted). `--word-timestamps`
  locates insertions and the cut point.
- First run downloads the model (~464 MB cache); provision it before
  offline/batch work. Short clips transcribe in ~11 s including load.
- Coined catchphrases score substitutions even when spoken correctly
  (「あべし」heard as「安倍し」). List known coined words before scoring
  or accept them explicitly; never edit the script to match the
  recognizer. Worked runs in `examples/local-runtime-2026-12-22.md`.

Sources collected 2026-12-22 via Google search:
https://github.com/SYSTRAN/faster-whisper/tree/ae1e6d9883fdae52359e64be3c2121b5c7ab0cc1 ,
https://smartscope.blog/en/generative-ai/foundations/whisper-local-cpu-implementation/ ,
https://normanargueta.io/blog/japanese-subtitle-generator-faster-whisper/

### Resumable batch, failure isolation (第4弾, 2026-12-22)

- For many clips use `scripts/batch_transcribe.py OUT_DIR file...`
  (options before OUT_DIR; `--list files.txt` for long lists,
  `--plan-only` to preview todo/skip without loading the model).
  The model loads once for the whole batch.
- Skip rule is stronger than "output exists": skip only when
  `OUT_DIR/manifest.jsonl` has a `done` record whose input sha256 AND
  settings fingerprint match this run and the per-file JSON exists.
  A replaced clip or changed setting re-runs; existence-only skipping
  silently keeps stale transcripts.
- Crash safety: per-file JSON is written to a temp file and renamed,
  then the manifest line is appended and fsynced. A killed run leaves
  either nothing or a complete output, never a half-written one that
  a later skip would trust. A torn last manifest line is ignored and
  that file simply re-runs.
- Failure isolation: one corrupt file is recorded `failed` with its
  error and the batch continues; exit code 2 if any failed, 0 if none.
  Re-running the same command retries only failed/changed files —
  that re-run is the recovery procedure, no separate retry flag.
- Report the summary counts (done/skipped/failed) with the batch;
  "batch finished" without the failed count hides dropped clips.
- Tested 2026-12-22: silence wav done (empty transcript), corrupt mp4
  failed isolated (exit 2), re-run skipped done and retried failed,
  `--beam-size 1` plan showed "settings changed". Details in
  `examples/batch-resume-2026-12-22.md`.

Sources collected 2026-12-22 via Google search:
https://masterprompting.net/blog/whisper-local-transcription-python-batch-script ,
https://sipmedic.com/tutorials/call-transcription-faster-whisper/ ,
https://deepwiki.com/Purfview/whisper-standalone-win/4.3-batch-processing ,
https://theneuralbase.com/faster-whisper/learn/advanced/spot-instance-handling/

### Coined words and proper nouns: pre-registered allowlist (第5弾, 2026-12-22)

- Register the list BEFORE transcribing/scoring, one TSV line per term:
  script term, known heard variant, same-sound yes/no, note. A list
  built after seeing the transcript can forgive anything; its adjusted
  score is exploratory only, never a pass.
- Forgive only same-pronunciation spelling variants (script「あべし」
  heard as「安倍し」). A different-sound pair (「知ろう」heard as「しろ」,
  a dropped mora) is a real diff: listen, do not allowlist it away.
- Score with `scripts/allowlist_score.py --script ... --transcript ...
  --allow-file allow.tsv --registered-before`. It always prints raw CER
  next to adjusted CER with every applied entry and count, warns on
  unused entries, and flags a variant heard where the script has no
  such term as a possible false insertion instead of masking it.
- The same list feeds the transcription step: `--emit-hotwords` prints
  the script terms for faster-whisper `hotwords` / Whisper
  `initial_prompt`. That prompt is a hint, not a constraint: the slot
  holds ~224 tokens (~70 rare words), only the tail survives, so keep
  it short with the terms that matter most last — and every listed
  word is also a false-insertion temptation, which is why unused
  entries get trimmed rather than kept "just in case".
- Never edit the script to match the recognizer, and never report only
  the adjusted number. Worked runs in `examples/allowlist-2026-12-22.md`.

Sources collected 2026-12-22 via Google search:
https://medium.com/@komari.hannan/speech-recognitions-blind-spot-names-and-proper-nouns-and-how-to-fix-it-without-retraining-baccdcb3f636 ,
http://typilot.com/blog/whisper-custom-vocabulary-names-jargon ,
https://geeklink.dev/use-cases/fix-transcription-technical-terms/ ,
https://arxiv.org/pdf/2602.18966

### Mixed speakers/languages: segment first, pin per run (第6弾, 2026-12-22)

- Whisper commits to one language per decode window (~30s), and
  pinning `language=` disables per-segment detection: every segment
  then reports the pinned code, masking minority-language speech
  instead of transcribing it. `multilingual=True` only detects; it
  does not make one call safely multilingual.
- Segment first (script timings, VAD, or diarization), then group
  consecutive same-speaker/same-language segments into runs and decode
  each run in its own call with the language pinned and
  `condition_on_previous_text=False` at every switch, so the previous
  language's text cannot prime the next run.
- Plan it with `scripts/segment_plan.py segments.tsv` (columns:
  start, end, speaker, planned language or `?`, detected, text). It
  prints the run plan and flags, without silently fixing: overlap
  between speakers (word attribution ambiguous there), planned vs
  detected mismatch (decode pinned to planned and compare), detected
  language on a <1s segment unlike its neighbours (language ID that
  short is unreliable; inherit or listen), and an isolated detected
  run under 3s inside another language (common misdetection on
  monolingual audio). A short *planned* foreign line is not flagged:
  the guards distrust detection, not the script.
- Diarization answers who spoke when, not who they are; its turns and
  Whisper's word timestamps come from different systems, so words
  touching two turns get flagged for review rather than assigned by
  maximum overlap alone.
- Worked synthetic runs in `examples/segment-plan-2026-12-22.md`.

Sources collected 2026-12-22 via Google search:
https://theneuralbase.com/faster-whisper/learn/intermediate/per-segment-language-in-code-switching/ ,
https://theneuralbase.com/faster-whisper/learn/intermediate/multilingual-true-option/ ,
https://newreleases.io/project/github/ventura8/Whisper-Pro-ASR/release/v1.4.0 ,
https://app.skillstechtalk.com/lessons/mmai-speech-04/read

### Punctuation, numbers, units: versioned normalization profile (第7弾, 2026-12-22)

- Formatting the recognizer chooses is not a speech difference:
  script「三千円です。」heard as「3000円です」was spoken correctly, yet
  raw CER scores it as mostly wrong. But a normalizer tuned after
  seeing the transcript can forgive anything, and one that rewrites
  meaning hides real errors — so the profile is named, versioned, and
  declared before transcribing/scoring, exactly like the 第5弾
  allowlist. Changing a rule means a new profile version.
- Score with `scripts/normalize_score.py --declared-before --script ...
  --transcript ...` (profile `ja-v1`). It prints raw CER next to
  normalized CER and counts every transformation per side. Without
  `--declared-before` the normalized score is exploratory (REVIEW),
  never a pass.
- ja-v1 unifies only same-reading formatting: punctuation/whitespace
  removal (never a decimal point between digits: 1.5 must not collapse
  to 15), katakana->hiragana, kanji/Arabic numerals to one digit form
  (三千/3,000/3000), ¥3000->3000円, パーセント->%, キログラム->kg,
  センチメートル->cm and similar unit words. Kanji-vs-kana readings
  are not guessed (no dictionary) and counters are not rewritten
  (一人 stays 一人): those diffs belong to the allowlist or listening.
- Numbers are checked again as entities: the canonical number
  sequence must match exactly, and a wrong amount/date/time FAILs at
  any CER (5.6% CER with 3000->8000 is a fail, not a near-pass).
  Normalization must never merge different values.
- Fillers (えー, あのー) are kept by default — they may be generator
  speech. `--drop-fillers` is an explicit declared choice and its
  removals are counted. Ambiguous forms are flagged REVIEW, not
  rewritten: 午前/午後 times (12h vs 24h is a reading difference) and
  bare キロ (kg or km).
- Synthetic worked runs, including the 1.5->15 bug the first test
  caught and fixed, in `examples/normalize-score-2026-12-22.md`.

Sources collected 2026-12-22 via Google search:
https://www.deluxescribe.com/how-to-measure-transcription-accuracy ,
https://book.rockyshi.dev/streaming-speech/chapters/09-measuring-streaming-asr/ ,
https://sourcex.si/ai-data/audio/word-error-rate-measurement-normalization ,
https://modern-g.com/how-ai-transcription-works

### Word timestamps for telop sync: gross desync only (第8弾, 2026-12-22)

- Word timestamps are estimates, not acoustic measurement:
  faster-whisper derives them by DTW over cross-attention, and onset
  error of 100-300ms is normal (measured medians of 135-222ms early
  in one study; larger models did not fix it). Segment timestamps
  are coarser still (±0.5s). Forced alignment against known text is
  the ~50-100ms grade; do not judge frame-level sync (±2 frames)
  with Whisper word times.
- So verify telop sync at gross-desync grade with
  `scripts/word_sync_check.py cues.tsv words.tsv` (cues: id, start,
  end, text; words: start, end, word, probability — flatten
  `transcribe_audio.py --word-timestamps` output). Cue text is
  matched to the word stream in order, punctuation ignored.
- Bands (defaults, printed in the summary): within ±0.25s is noise
  (PASS); 0.25-0.50s early/late or ending before speech ends is
  REVIEW; over 0.50s is FAIL — cue spoiling the line before it is
  spoken, arriving late, or cutting speech off. A cue may outlast
  speech up to 1.5s for reading (media telop rules own that budget);
  longer is stale REVIEW. Tightening the noise band below the
  recognizer's own error manufactures failures.
- Unmatched cue text is PENDING, never a pass: the line was not
  heard as written (mismatch, dropped speech, or hallucination).
  Words between/after cues are extra speech (insertions) flagged
  REVIEW with the text shown. A boundary word with probability
  under 0.5 makes its timestamp untrustworthy: REVIEW, listen.
- Diagnose globally before nudging: median lead beyond the noise
  band means a systematic offset (shift all cues by it); lead
  drifting >0.30s first-to-last means stretch/fps mismatch. Fixing
  either cue-by-cue bakes the error in.
- This connects to media_generation_plan_and_verify telop
  acceptance: that skill owns cue readability (chars/sec, lines,
  UI zone) and takes speech intervals as input; this check supplies
  and audits those intervals from the transcript side.
- Synthetic worked runs in `examples/word-sync-2026-12-22.md`.

Sources collected 2026-12-22 via Google search:
https://blog.crisolabs.com/en/2026-09-14-whisper-timestamp-drift/ ,
https://sameralqaisi.me/speech-to-text/techniques/word-level-timestamps-and-subtitle-generation/ ,
https://theneuralbase.com/faster-whisper/learn/intermediate/dtw-alignment-under-the-hood/ ,
https://www.closed-captioning.org/broadcast-captioning-architecture-compliance/

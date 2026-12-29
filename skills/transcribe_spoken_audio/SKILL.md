# Transcribe Spoken Audio

Two uses share this skill. Pick the part that matches the job; the transcription
settings in Part B (silence hallucination, local runtime, resumable batch) also
apply to Part A batch work.

## Part A — Published podcast / reel audio to corrected transcripts

## Pick the capture route

- For a published podcast, pull the audio from its public RSS feed or a direct mp3 link. Anonymous download is enough for most feeds.

- For Instagram reels, anonymous download returns 403, so ask the user for a session cookies file in Netscape format scoped to instagram.com. Pass it to `yt-dlp` with `--cookies` and download only the user's own media.

- Treat any session credential as one time and scoped. Never print or echo the file contents, and delete the file the same day its job finishes.

- When neither route works, fall back to the user's screen recording transcribed elsewhere and format that text yourself. Never claim to read a chat history you have no connector for.

## Pilot one episode first

- Format a single episode as the pilot before batching the rest: a speaker-labeled transcript, a corrected archive entry, and a short summary. Get the user's approval on the pilot.

- Keep the episode's management unit the way the user defined it, such as episode numbers or dates. Ask once if it is not already recorded.

## Transcribe in batches

- Convert each file to 16 kHz mono wav with `ffmpeg`, then transcribe with faster-whisper using `WhisperModel("small", device="cpu", compute_type="int8")` with the language set, beam size 5, and VAD on. CPU-bound work runs serially.

- Skip any item whose output text file already exists and is non-empty, so a rerun resumes where it stopped. Log each failure with its item and continue with the next one.

- Save both a plain text transcript and an srt file per item, plus a small results file with duration, character count, and status. Delete the intermediate audio files after each item finishes.

## Format, correct, and file the results

- Write long formatted output in chunks. A single oversized write hits the output limit and aborts the run.

- Expect raw transcripts with no punctuation or speaker labels, and misheard proper nouns. Correct names against known cues such as the episode title or an in-episode correction, and say which cues you used.

- Store the full transcript in the agreed long-form archive and the short summary where the user browses. Do not invent a new storage layout each run.

## Available connectors

- [Spotify](/opt/hatch/connectors/spotify/CONNECTOR.md) for listing the user's podcast shows and checking published episodes.

- [Google Docs](/opt/hatch/connectors/google_docs/CONNECTOR.md) for reading and appending the long-form transcript archive.

- [Google Drive](/opt/hatch/connectors/google_drive/CONNECTOR.md) for the audio folders and export files.

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Websites

- [Spotify for Creators](https://creators.spotify.com/) exposes a show's public RSS feed, which gives direct audio links for published episodes. Carry the feed URL into the download step and verify each episode's audio URL before transcribing.

## Alternatives for better results

- When the user speaks new episodes regularly, offer a standing schedule that checks for new audio and transcribes it quietly, reporting only what was added.

- When the user already keeps a transcripts folder with a batch script, reuse that script and its settings instead of inventing new ones.

- For a meeting rather than a show, use [Meeting Follow Up](/opt/muse/skills/meeting-follow-up/SKILL.md), which turns recordings into decisions and action items instead of full transcripts.

## Part B — Transcribe generated narration and check it against the script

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

### Low-confidence review queue: triage, not a verdict (第9弾, 2026-12-24)

- Confidence decides where to listen first, never whether the
  transcript is right. It is uncalibrated (0.9 does not mean 90%
  correct, and scales do not transfer across models/settings),
  deletions produce no word to score, and the confidently-wrong
  class — digits, rare names replaced by common words, fluent
  hallucination — passes every threshold. An empty queue is not
  proof; script comparison and listening still decide.
- Build the queue with `scripts/review_queue.py transcript.json
  --watch <rare term>` (input: `transcribe_audio.py` JSON;
  `compression_ratio`/`temperature` used when present). LISTEN:
  text with `no_speech_prob > 0.6`, `avg_logprob < -1.0`,
  `compression_ratio > 2.4` (repetition loop; re-decode with
  `condition_on_previous_text=False`), `temperature > 0` (fallback
  retry was needed), any word prob < 0.35, or >=30% of words < 0.5.
  REVIEW: the bands just inside those (avg_logprob [-1.0,-0.7),
  no_speech (0.4,0.6], compression (2.0,2.4], word prob [0.35,0.75))
  — plus digit-bearing text and `--watch` terms regardless of
  score, and segments with no confidence signals at all (absence
  of evidence is not OK; re-run recording the signals).
- Word probability is a mean over subword tokens, so one uncertain
  token can hide inside a respectable word score; that is why the
  queue also uses segment-level avg_logprob/no_speech/compression
  instead of word prob alone. Do not delete low-confidence text on
  score alone either: filtering at decode time loses quiet real
  speech (第2弾); queue it for ears instead.
- Adjacent queued segments merge into padded listen windows
  (gap 1.0s, pad 0.5s) with estimated listening time and coverage.
  Past 60% coverage spot-checking saves nothing: re-decode the
  whole clip (bigger model / fixed settings) or listen to all.
  Exit 1 when any LISTEN segment exists.
- Synthetic worked runs, including digits/watch-term at 0.99/0.97
  still queued and the no-signals segment the first test caught
  passing as OK, in `examples/review-queue-2026-12-24.md`.

Sources collected 2026-12-24 via Google search:
https://memozero.io/en/glossary/confidence-speech-recognition/ ,
https://reson8.live/wiki/asr-confidence-scores ,
https://soniox.com/wiki/confidence-scores ,
https://www.bigiron.cc/guides/whisper-repeating-the-same-sentence-vad-and-previous-text-conditioning

### Transcript versions: which verdicts survive a re-transcription (第10弾, 2026-12-24)

- 第4弾 decides whether to re-run a file; this decides what a
  re-run does to verdicts already earned. A verdict is a function
  of specific derived artifacts, not of the whole provenance blob,
  and invalidation follows the function: cer/allowlist/normalize =
  f(text, script, profile), word_sync = f(text, timings),
  review_queue = f(text, confidence signals), ear_listen =
  f(input audio), model_claim ("small scores Y") = f(input, model,
  settings, library, text). Stamp each verdict with the script hash
  and profile it was earned under, and each transcript with input
  sha256, full settings (defaults included — a default that drifts
  underneath changes output while the passed value stays put),
  library version, and model/quantization identity: same input
  produces different output when checkpoint, compute_type, beam,
  temperature or hotwords change, and none of that is visible from
  the filename.
- So a model upgrade whose text, timings and signals come out
  identical carries the score/sync/queue verdicts (they never
  depended on the model) but stales model_claim; a timing-only
  shift stales word_sync and carries CER; a signals-only shift
  stales review_queue alone; a text change stales everything
  transcript-derived but carries ear_listen — ears heard the clip,
  not the transcript. A changed input hash stales everything, ear
  included. A changed script or normalization/allowlist profile
  stales the score verdicts even with an identical transcript.
- Untraced provenance cannot carry: missing input hash, missing
  settings, or a settings key present on only one side is REVIEW,
  never assumed unchanged. Non-PASS verdicts stay OPEN across a
  re-transcription; RETIRED rows stay as history so a reader can
  see which evidence was re-earned and which was carried.
- Bundled check: `python3 scripts/transcript_version_diff.py
  old.json new.json verdicts.csv --new-script-sha256 HEX
  --new-profile ja-v1` (verdicts: item,kind,verdict,script_sha256,
  profile). Synthetic worked runs in
  `examples/transcript-version-2026-12-24.md`.

Sources collected 2026-12-24 via Google search:
https://theneuralbase.com/faster-whisper/learn/advanced/versioning-fine-tuned-models/ ,
https://aipu.my/en/guides/audio-cache-and-versioning ,
https://insightful-data-lab.com/2024/11/23/aip-artifact-versioning/ ,
https://www.bigiron.cc/guides/faster-whisper-batched-pipeline-speed-vs-accuracy-measured

### Human corrections: gold data that feeds the next run (第11弾, 2026-12-24)

- A corrected transcript is gold data only when a human confirmed by
  ear (or against the approved script) that the audio really said it.
  Not every edit is a correction: people revise intent and style too,
  and learning from those teaches vocabulary nobody said. Record each
  correction in a ledger (clip_id, heard, corrected, same_sound,
  ear_confirmed, kind=correction/revision/unknown) at fix time; an
  unlabelled edit pile cannot be mined safely later.
- Mine it with `scripts/correction_ledger.py ledger.tsv`. Promotion
  needs the same pair on >=2 distinct clips (correcting the same word
  twice is the signal; one clip twice, or one occurrence, is a watch
  candidate for 第9弾 `--watch`, not a rule). Promoted same-sound
  pairs print as allowlist TSV proposals and all promoted terms as a
  hotwords string (most frequent last) — for the NEXT transcription /
  scoring run, registered before it (第5弾). A proposal never
  re-scores the clips that produced it: that is the post-hoc list
  flattering its own evidence. Different-sound pairs are hotwords +
  watch only; they bias the next decode, they do not forgive a diff.
- Never auto-learn, however often repeated (REVIEW): the same heard
  form corrected to different terms (a global replacement picks one
  and corrupts the other — post-correction dictionaries have no
  context), a short/common heard form (replacing it everywhere eats
  real speech), digit-bearing corrections (amounts/dates are
  entities, 第7弾, verified per clip), and large rewrites
  (revision-shaped). Exact duplicate rows and no-ops are dropped and
  counted, not silently merged into the evidence.
- Keep the ledger small and current like the allowlist: every learned
  term is also a false-insertion temptation at decode time, so terms
  that stop recurring get pruned rather than kept "just in case".
- Synthetic worked runs in `examples/correction-ledger-2026-12-24.md`.

Sources collected 2026-12-24 via Google search:
https://storage.googleapis.com/arxiv-dataset/arxiv/arxiv/pdf/2310/2310.00141v2.pdf ,
https://www.microsoft.com/en-us/research/wp-content/uploads/2004/10/2004-dongyu-icslp.pdf ,
https://openvoiceflow.vercel.app/blog/personal-dictionary-dictation.html ,
https://deepwiki.com/rpdrewes/whisper-websocket-server/6.3-text-corrections

### Multiple runs: disagreement regions are the ear queue (第12弾, 2026-12-24)

- Running the same clip through several models/settings buys a
  reference-free triage signal: where diverse systems disagree,
  errors concentrate; where they agree, most text is right. It is
  not proof — agreement is not accuracy, related models share
  systematic errors, and a unanimous transcript can be unanimously
  wrong (digits and rare names especially, 第9弾). Diversity is
  what makes the signal: same model, same settings, new seed is
  one vote wearing several hats.
- Compare with `scripts/multi_run_compare.py runs.tsv --watch <term>`
  (TSV: run_id, family, text). It picks the medoid run as alignment
  pivot (closest to all others; a pivot, not an authority), aligns
  every run to it character-wise, merges mismatch intervals into
  disagreement regions, and votes per region ROVER-style. A strict
  majority (>half; 2 of 5 is only a plurality, and with 2 runs every
  disagreement is a tie) is a provisional pick. No strict majority
  is LISTEN. Regions containing digits or `--watch` terms are
  LISTEN regardless of the vote: entities are verified per clip
  (第7弾), never by ballot.
- All runs from one family prints REVIEW correlated and exits 1
  even when unanimous. Pairwise disagreement rates and agreement
  coverage are reported so the ear budget is visible: spend it on
  LISTEN regions (plus the 第9弾 queue), not on re-listening to
  agreed text — and do not report the majority transcript's
  agreement rate as its accuracy.
- Synthetic worked runs in `examples/multi-run-compare-2026-12-24.md`.

Sources collected 2026-12-24 via Google search:
https://people.csail.mit.edu/joe/sctk-1.2/doc/rover/rover.htm ,
https://mrhunsaker.github.io/whisper-obs-pipeline/guide/fusion/ ,
https://mrhunsaker.github.io/whisper-obs-pipeline/guide/comparing/ ,
https://www.arunbaby.com/speech-tech/0014-multi-model-speech-ensemble/

### Input audio: fix / no-fix decision before decoding (第13弾, 2026-12-24)

- Run `scripts/input_audio_acceptance.py original.wav
  [--expect-speech]` on the ORIGINAL before any conversion:
  converting to mono 16 kHz first hides exactly what the check
  exists to find (dead channel, phase-inverted pair that downmixes
  to silence, true sample rate, clipping headroom). It measures
  only; it never modifies audio. Non-WAV containers: convert
  keeping channels/rate (`ffmpeg -i in -c:a pcm_s16le out.wav`),
  check, then prep.
- Fixable in prep (REVIEW): quiet-but-clean level (loudness-
  normalise, e.g. loudnorm I=-16 TP=-1.5; a distant/quiet passage
  is the genuine accuracy win), >16 kHz / stereo format (decoder
  resamples/downmixes anyway — converting is speed and
  reproducibility, not accuracy), leading/trailing/internal dead
  air (trim or VAD, 第2弾, keeping an offset note for word
  timings 第8弾), DC offset, channel imbalance (pick/balance
  before downmix).
- Not fixable by prep (FAIL): clipping (full-scale runs; the
  waveform past 0 dBFS was destroyed at capture and normalising
  cannot restore it — re-record lower or ear-check loud parts,
  第9弾), phase-cancelled channels (decode one channel, never
  average), <=8 kHz bandwidth (consonant band already missing;
  upsampling invents nothing), no active frames when speech is
  expected (silence/music-only input hallucinates stock phrases).
- Denoising is never a default fix: Whisper was trained on noisy
  web audio and has not seen denoiser artefacts (spectral holes,
  musical noise), so aggressive cleanup can transcribe worse.
  High-pass ~80 Hz for rumble is cheap; anything stronger needs
  an A/B CER check on hand-verified clips before adoption. The
  noise-floor finding is estimated from quiet-decile frames only
  when pauses exist; continuous audio gets no floor verdict
  rather than a guessed one.
- Synthetic worked runs in
  `examples/input-audio-acceptance-2026-12-24.md`.

Sources collected 2026-12-24 via Google search:
https://sameralqaisi.me/speech-to-text/techniques/audio-preprocessing-cleaning-input-before-transcription/ ,
https://aipoint.online/guides/transcription-accuracy-tips/ ,
https://www.meetmindai.co.in/blog/speech-to-text-audio-preprocessing-guide ,
https://codezup.com/real-world-applications-of-deep-learning-a-case-study-on-speech-recognition-for-voice-assistants/

### Speaker diarization: DER with its protocol, ear queue without a reference (第14弾, 2026-12-24)

- Diarization answers "who spoke when" with anonymous, recording-local
  labels; naming them is a separate step, and `SPEAKER_00` in one file
  means nothing in another. The clustering has to guess the speaker
  count, and that guess is the root of most errors: too few merges two
  people into one label, too many splits one person (mic distance,
  quiet voice). If attendance is known, pass the count
  (num_speakers / min-max) to the diarizer — it removes the guess.
  Separate channels per speaker beat all of this when available.
- Check with `scripts/diarization_acceptance.py hyp.tsv
  [--ref ref.tsv] [--expect-speakers N] [--max-der 0.15]`
  (TSV start/end/speaker[/eye]). With a reference it computes
  DER = (missed + false alarm + confusion) / reference speech after
  the optimal one-to-one label mapping, printed strict (collar=0) and
  with a 0.25s boundary collar, overlap scored in both. A DER quoted
  without collar/overlap protocol is not comparable to any other DER:
  the collar alone can move it several points, and excluding overlap
  hides exactly where systems fail. The largest component picks the
  fix: miss/false-alarm is VAD, confusion is clustering/speaker count.
- DER is time-weighted, so it under-weights what a transcript reader
  notices: a 0.3s back-channel given to the wrong speaker flips who
  said it and barely moves DER, and wrong-speaker words concentrate
  at turn boundaries (first/last words) and short interjections,
  where embeddings are unreliable. Keep the ear queue even when DER
  passes: short turns (<0.5s), rapid A-B-A flips, overlaps in
  supposedly exclusive output, a minor label totalling <2s/<2%
  (brief speaker vs split vs noise), and count mismatch vs known
  attendance are flagged; unchecked flags are PENDING, ear ng FAIL.
- Without a reference nothing proves the labels: every speaker
  change needs an ear check (merged ±1s windows are printed) before
  the result is trusted, and the honest claim is "the risky spots
  were closed by ear", not "speakers are correct". Assign speakers
  per word, not per Whisper segment — a segment can span a speaker
  change and a majority-overlap join gives the whole segment to one
  side (word timings, 第8弾).
- Synthetic worked runs in
  `examples/diarization-acceptance-2026-12-24.md`.

Sources collected 2026-12-24 via Google search:
https://sourcex.si/ai-data/audio/diarization-error-rate-evaluation-test-set ,
https://memozero.io/en/glossary/diarization-error-rate-der/ ,
https://sameralqaisi.me/speech-to-text/techniques/speaker-diarization-who-said-what/ ,
https://docs.pyannote.ai/tutorials/how-to-diarize-audio

### Verbatim master vs edited layer: close the derived layer by diff (第15弾, 2026-12-24)

- Keep two layers and never let the readable one replace the record:
  full verbatim (fillers, false starts, repetitions, non-speech tags)
  is the master; clean verbatim (disfluencies removed, wording and
  grammar as spoken) and edited (grammar tidied for a reader) are
  derived. The edited layer can always be rebuilt from the master;
  the reverse is impossible, and the disfluencies it deletes are
  often the uncertainty signal itself. Declare the style before
  anyone quotes or scores a layer — the same audio scored against
  the three layers gives three different error rates, and scoring
  against a cleaned layer flatters the model by exactly the fillers
  removed. An edited transcript is a legitimate document and an
  illegitimate quotation.
- Close the derived layer against the master with
  `scripts/edit_layer_check.py verbatim.txt edited.txt
  --style clean|edited [--claim transcript|quote|summary]
  [--watch TERM ...] [--eye ok|ng]`. FAIL: digit sequences change
  (multiset, commas/full-width normalised), a watch term (proper
  noun / coined word, 第5・11弾 lists) changes count, edited layer
  claimed as a quote, eye=ng. REVIEW: negation markers change count
  (a dropped ない/not flips the claim; a dropped false start or
  repetition can do it legitimately — a human decides which),
  certainty hedges disappear (たぶん/くらい/maybe/about: removing
  hesitation reads as adding confidence), question marks disappear,
  content is inserted that is not in the master (new words are new
  claims), or >30% of the master was deleted (summary territory —
  label it summary). Undeclared style or unchecked REVIEW items are
  PENDING; eye=ok closes REVIEWs but never a FAIL.
- The marker lists are screens, not parsers: ない inside other words
  and double negatives will flag, and flagged means a human looks.
  Kanji/kana numerals are not compared here (第7弾 normalisation
  owns format) — use digit form in both layers or close by eye.
  Self-corrections deserve a deliberate choice, not a default: clean
  practice keeps only the repaired version, which silently discards
  the abandoned first answer; when the repair itself is the
  information, keep both in the master and note it in the layer.
- Synthetic worked runs in `examples/edit-layer-2026-12-24.md`.

Sources collected 2026-12-24 via Google search:
https://www.audiomoo.com/en/glossary/verbatim-transcription/ ,
https://montage.app/blog/verbatim-vs-clean-verbatim ,
https://www.speechdata.ai/blog/verbatim-vs-clean-verbatim-transcription ,
https://www.assemblyai.com/blog/verbatim-transcription-api

### Subtitle file delivery: SRT/WebVTT format acceptance (第16弾, 2026-12-24)

- Content and format are separate gates: reading speed / lines / safe
  area are media telop acceptance (media第6弾) and sync against word
  timings is 第8弾; this layer closes whether the delivered file
  parses at the destination at all. Renaming is not converting: SRT
  has no header, always writes HH:MM:SS,mmm with a comma, and numbers
  cues from 1; WebVTT requires the WEBVTT signature on line 1, uses a
  dot, may omit hours, and alone supports cue settings, NOTE/STYLE/
  REGION blocks and voice/class tags (all dropped or shown literally
  in SRT). A tolerant local player accepting a file proves nothing
  about a strict upload parser — that gap is where these faults hide.
- Check with `scripts/subtitle_file_acceptance.py file.srt|file.vtt
  [--duration SEC] [--expect-cues N] [--allow-overlap]
  [--player ok|ng]`. FAIL: invalid UTF-8 / UTF-16 / U+FFFD / NUL
  (SRT declares no encoding, so the player guesses and Japanese
  becomes mojibake), format-vs-extension mismatch, missing WEBVTT
  header, wrong millisecond separator, missing SRT hours,
  minutes/seconds >= 60, missing cue index, no cues, empty cue text,
  end <= start, starts out of order, a timing line inside cue text
  (missing blank line merged two cues), "-->" in text, last cue
  ending after the media duration (timings made against another cut
  or frame rate), player ng. REVIEW: UTF-8 BOM (can eat cue 1 / the
  header in strict parsers; "only the first subtitle is missing"),
  mixed or lone-CR line endings, SRT index gaps/duplicates,
  non-standard SRT coordinates, unknown VTT settings, duplicate VTT
  identifiers, unclosed tags, bare "&" in VTT, undeclared overlaps
  (declare --allow-overlap for intended two-speaker overlap),
  inter-cue gap under two frames, exact duplicate cues, no trailing
  blank line, last cue ending before half the media duration.
- Undeclared --duration is PENDING: the last cue's end is known but
  unchecked against the media. REVIEW items close only with a
  target-player/upload check (--player ok), never with "it opened
  here". Save UTF-8 without BOM as the default delivery form.
- Synthetic worked runs in
  `examples/subtitle-file-acceptance-2026-12-24.md`.

Sources collected 2026-12-24 via Google search:
https://localsrt.com/guides/srt-vs-vtt-format-comparison ,
https://www.audiomoo.com/en/blog/srt-file-format/ ,
https://subtitling.net/guides/srt-file-errors ,
https://fixsubtitles.com/guides/srt-format/

### Segment timestamp integrity acceptance (第17弾, 2026-12-24)

- Segment times are decoder predictions, not measurements: Whisper
  emits timestamp tokens alongside text, so a plausible transcript can
  sit on a displaced time axis. Drift concentrates after long
  non-speech spans (the decoder loses the axis while the text stays
  plausible), inside the 30s window, and on hallucinated segments,
  which receive plausible-looking times. Tidy, monotonic times are
  therefore necessary and nowhere near sufficient; subtitle-grade
  timing still needs word sync (第8弾) or forced alignment, and any
  axis claim needs ear spot-checks at the boundaries.
- Close the structural layer with
  `scripts/segment_timestamp_acceptance.py result.json
  [--duration SEC] [--expect-speech] [--min-coverage 0.5]
  [--allow-overlap] [--ear ok|ng]` on transcribe_audio.py JSON.
  FAIL: negative start, end <= start, starts out of order, ending
  >0.5s past the media duration (other cut, or a hallucinated tail
  placed after the audio), overlap >1s, word times backwards or
  >0.3s outside their segment, >25 chars/sec (text compressed onto
  time it cannot be spoken in), empty result or coverage under half
  the declared floor under --expect-speech, ear ng. REVIEW: smaller
  overlaps (chunk-merge duplicates; declare --allow-overlap only for
  a schema that really keeps overlapping speech), ending slightly
  past duration, segments over the 30s window (they span pauses and
  their inner timing is fiction), 15-25 chars/sec, empty-text spans,
  exact duplicates, word times slightly outside, and head/tail gaps
  or low coverage under --expect-speech (missing head/tail, or the
  axis drifted). No known duration is PENDING: bounds and coverage
  are unchecked.
- Never repair by sorting, clamping or de-overlapping until the
  numbers look tidy: that destroys the evidence of which run or merge
  produced them. REVIEW closes only with --ear ok after listening at
  the flagged windows; ear ok never closes a FAIL, and if listening
  shows the declaration (--expect-speech, --min-coverage) was wrong,
  fix the declaration in the plan, not the verdict.
- Synthetic worked runs in
  `examples/segment-timestamp-acceptance-2026-12-24.md`.

Sources collected 2026-12-24 via Google search:
https://sameralqaisi.me/speech-to-text/techniques/word-level-timestamps-and-subtitle-generation/ ,
https://deepwiki.com/SYSTRAN/faster-whisper/6.2-advanced-features ,
https://sumguy.com/faster-whisper-vs-whisperx/ ,
https://ar5iv.labs.arxiv.org/html/2307.15493

### Non-speech event annotation acceptance (第18弾, 2026-12-24)

- Laughter, applause and music are meaning a word transcript drops,
  and also where ASR invents text: Whisper learned caption vocabulary
  ([music], (dramatic music), *laughs*) from subtitled web audio, so
  over silence/music it emits those tags or outro stock phrases
  ("thank you for watching") at ordinary confidence, and its
  no-speech skip fires only when no_speech_prob is high AND
  avg_logprob is low — a fluent stock phrase cancels the skip. The
  event layer therefore keeps real events with times and stops
  hallucinated text/tags entering the record as if heard. This is
  distinct from 第2弾 (decode settings that prevent hallucination)
  and 第9弾 (which segments to re-listen to): here the annotation
  itself is the deliverable being accepted.
- Decide before annotating: a closed label list (free text drifts —
  laugh/laughs/laughter/audience laughing become four classes; new
  labels enter deliberately or as other:<name>), the offset rule
  (sound stops vs falls below background), and a gap-merge rule for
  burst sounds (claps <0.4s apart are one applause). Events are
  polyphonic — laughter/music overlapping speech is normal and never
  a FAIL by itself. Wording follows SDH practice: square brackets,
  lowercase, name the source ([dog barking], not [noise]), present
  tense, only sounds that change understanding; subjective modifiers
  ([dramatic music]) are interpretation, not observation. Singing
  carries lyrics = speech: transcribe the words, do not file as
  music. Music under 5s is kept in annotation but usually omitted
  at the SDH caption layer — decide there, not by deleting here.
- Close with `scripts/non_speech_event_acceptance.py events.tsv
  [--duration SEC] [--segments result.json] [--expect-events]
  [--ear ok|ng]` (TSV: start, end, label, source ear|detector|asr,
  confidence, ear). FAIL: end <= start, negative start, ending
  >0.5s past duration, label outside the closed list, exact
  duplicate, confidence outside 0..1, ear ng, a stock outro phrase
  filed as an event, and — with --segments — stock-phrase speech
  lying wholly inside a music/silence span. REVIEW: source=asr (a
  decoder-emitted tag is guessing, not detection), confidence <0.5,
  undeclared source, generic label, subjective modifier, event
  <0.1s (coughs excepted), same-label overlap or <0.4s gap,
  short music, singing, non-stock speech wholly inside music/
  silence. PENDING: no duration, REVIEW/asr/low-confidence without
  ear confirmation, --expect-events with an empty list (absence of
  events is itself a claim).
- REVIEW closes only by listening at the flagged windows (--ear ok);
  ear ok never closes a FAIL. Do not silently delete asr tags:
  keep them flagged, then decide — deletion destroys the evidence
  of what the decoder did over non-speech (same principle as 第17弾).
- Synthetic worked runs in
  `examples/non-speech-event-acceptance-2026-12-24.md`.

Sources collected 2026-12-24 via Google search:
https://tsvinc.dev/posts/whisper-hallucinates-on-silence/ ,
https://soniox.com/wiki/asr-hallucinations ,
https://accord-eyes.ai/guides/audio-annotation ,
https://captioai.app/blog/what-are-sound-descriptions-in-captions

### Spoken fact claims + correction ledger acceptance (第19弾, 2026-12-26)

- Media 第18弾 closes the script's source table before generation;
  this closes the delivered end: what the generated voice actually
  said. A transcript proves wording only after someone listened at
  the timestamp (ASR invents plausible words over music/silence,
  第18弾), and accurate wording does not make a claim true — truth
  was the source table's job. Here every factual claim in the speech
  must trace to a script claim row, delivery must not strengthen it
  (多くの spoken as 全部, 980円 spoken as 1980円), and generation
  must not add claims. Distinct from 第1弾 CER (character fidelity:
  one added absolute sentence is a small CER and the only false
  claim in the piece) and 第15弾 edit layers (cleanup changing
  meaning): this is claim traceability of the spoken text.
- Close with `scripts/spoken_claim_acceptance.py spoken.csv
  --script-claims claims.csv [--corrections corrections.csv]
  [--transcript transcript.txt]` (columns in the script header;
  spoken rows carry timestamp, script_claim_id, origin
  script/added/improvised, heard). FAIL: added/improvised factual
  claim (universal marker or figure) with no script row, dangling
  script_claim_id, spoken figures not matching the script claim's
  figures. REVIEW: universal markers stronger than the script
  claim's kind, added non-factual line with no row. PENDING: heard
  unconfirmed, origin undeclared, origin=script without a link,
  link named but no --script-claims supplied, no timestamp,
  untagged marker/figure transcript lines (extraction screen, not
  proof), zero rows without --no-spoken-claims.
- Post-posting corrections live in a ledger, one row per reported
  error: reported_date, original_claim as published, correct_fact,
  source_url, kind (correction = it was wrong / clarification = it
  was accurate but ambiguous / update = new information; calling a
  correction a clarification is euphemism), action
  (correction_posted/caption_fixed/video_remade/deleted), a dated
  public note where the audience encountered the claim, and status.
  A row closes only when the ledger is complete and the action
  landed; closing early is FAIL, still-open is PENDING. Fixing the
  caption quietly or deleting the post without a public note leaves
  everyone who already saw it with the wrong fact — silent deletion
  is REVIEW and never closes a row by itself. A clarification whose
  figures changed is a correction; a correct_fact identical to the
  original is a no-op row. Keep the original wording in the ledger:
  a correction nobody can compare against the original cannot be
  audited, and repeated rows of the same shape are the pattern that
  says which part of the pipeline keeps producing the error.
- Synthetic worked runs in
  `examples/spoken-claim-acceptance-2026-12-26.md`.

Sources collected 2026-12-26 via Google search:
https://convertaudiototext.com/blog/fact-checking-from-transcripts ,
https://voicecut.alphabit.vision/en/blog/journalist-transcript-verification-checklist ,
https://newscod.blog/corrections-transparency-newsroom-standards-guide ,
https://dispatch.kilnwp.com/digital-news-corrections-and-updates-policy/

### Language-identification acceptance (第20弾, 2026-12-26)

- The language label conditions everything decoded after it, and a
  wrong label yields fluent nonsense in the wrong language, not a few
  errors. Whisper-style detection reads one ~30s window (often the
  first — music, greeting or silence can decide the whole file), a
  forced/pinned language produces no probability to check afterwards
  and masks any other language present, and detection is weakest
  exactly on short spans (<1s guesswork, 1-3s unreliable), closely
  related pairs (es/pt, hi/ur, id/ms, da/no…), proper nouns/digits,
  and code-switched speech, where one label cannot represent the span.
  第6弾 segment_plan.py plans runs once languages are known; this
  closes the evidence for each label before decoding trusts it.
- Declare the candidate set first (--candidates ja,en,ko): restricting
  to the languages the job can contain is the cheapest accuracy fix,
  and a detection outside the set is a symptom (music/silence/short
  span), not a discovery. Then close each span with
  `scripts/language_id_acceptance.py spans.csv --candidates ...
  [--mixed-expected]` (mode auto|pinned|inherited, decision vs
  detected, prob, second_lang/second_prob, speech_sec, expected,
  pin_source, ear, optional decoded text as a script screen).
  FAIL: decision outside candidates, claimed-auto override
  (decision != detected — record it as pinned), pinned contradicting
  expected, one file-level label for mixed-expected audio, prob
  outside 0..1 or second_prob > prob, ear ng. REVIEW: auto prob
  <0.80 (<0.60 is guessing), top-2 margin <0.20, close pair with
  margin <0.40, speech <1s (inherit/pin instead) or 1-3s without
  prob >=0.90, detected != expected, detected outside candidates,
  one auto label over a >30s file (rest unchecked), strong detection
  (>=0.70 over >=3s) against a pin, pin_source=guess, inherited label
  on >=3s, decoded-text script majority contradicting the label
  (kana/hangul screens; Han never convicts ja/zh). PENDING: no
  candidate set, mode/decision undeclared, auto without prob or
  speech_sec, pinned/inherited without pin_source, zero spans
  without --no-language-decision.
- REVIEW closes only by listening at that span (ear=ok); ear never
  closes FAIL or a missing declaration. The fix for a weak detection
  is not re-detecting the same window (same guess, same confidence):
  lengthen the detection span, restrict candidates, pin from script/
  speaker/plan, inherit for short replies, or listen. Pin before
  decoding whenever the language is known outside the audio — and
  run/record a detection pre-check first if you want any chance to
  catch a wrong pin, because afterwards there is nothing to check.
- Synthetic worked runs in
  `examples/language-id-acceptance-2026-12-26.md`.

Sources collected 2026-12-26 via Google search:
https://www.sonexlabs.com/blog/whisper-wrong-language-short-clips ,
https://reson8.live/wiki/spoken-language-id ,
https://soniox.com/wiki/language-identification ,
https://gigagpu.com/fix-whisper-language-detection/

### Proper-noun spelling-variant ledger (第21弾, 2026-12-26)

- One entity, one canonical spelling, every observed variant accounted
  for — and near-names that are not the same entity kept apart. 第5弾
  allowlist tolerates same-sound spellings when scoring, 第11弾
  correction ledger promotes repeated corrections, 第7弾 normalises
  format; this closes identity: which spellings may fold into which
  canonical form, on what evidence, and which must stay distinct. A
  false merge (two people/brands folded into one) is costlier and
  harder to undo than a false split, so similarity and frequency are
  candidate generators, never merge evidence: the commonest ASR
  spelling of a rare name is often the wrong one, and edit-distance
  neighbours (Elisa/Elias) are frequently both real names.
- Close with `scripts/name_variant_ledger.py entities.csv variants.csv
  [--transcript FILE]` (entity: canonical/kind/reading/source +
  source_type official|self|script|reference|memory|guess/
  do_not_change/distinct_from/checked; variant: relation
  asr_error|spelling_variant|abbreviation|former_name|alias|
  distinct_entity|common_word, evidence, occurrences, applied,
  replace_scope, word_boundary, expanded_first, period). FAIL:
  distinct_entity/common_word folded in, variant that is another
  entity's canonical, same variant claimed by two entities, dangling
  entity_id, global replace of a short/common variant, applied variant
  still present in the transcript (canonical mentions scrubbed first,
  so a substring name inside its canonical is not a false hit),
  checked=ng. REVIEW: canonical from memory/guess, person/coined
  without a reading, do_not_change without a strong source, homonym
  canonicals without distinct_from, merge on similarity_only or
  frequency, case/kana-only difference silently normalised, variant
  occurring but not folded, global replace, no word boundaries,
  abbreviation without first expansion, former name without a period.
  PENDING: kind/source/relation/evidence/replace declarations missing,
  empty ledger without --no-proper-nouns.
- Register keep-distinct rows even though nothing is replaced: the
  ledger also stops a future similarity cleanup from merging them.
  Canonical spelling is what the person/brand uses, not a majority
  vote; replacements are whole-token and scoped to this job/manual.
  REVIEW closes only with checked=ok on the entity; checked never
  closes FAIL or a missing declaration.
- Synthetic worked runs in
  `examples/name-variant-ledger-2026-12-26.md`.

Sources collected 2026-12-26 via Google search:
https://gotranscript.com/en/blog/fix-names-acronyms-brand-terms-ai-transcripts ,
https://support.rev.com/hc/en-us/articles/39516207669517-Style-Guide-References ,
https://digitalrelics.uk/posts/named-entity-history/entity-resolution-records ,
https://qbzz.org/knowledge-graphs/entity-resolution/

### Silence / pause notation acceptance (第22弾, 2026-12-26)

- A gap in a transcript is ambiguous: a real pause, quiet speech the
  ASR dropped, inaudible speech, music, or an edit that removed time.
  Unmarked, a long silence reads as continuous speech or missing
  text; marked with the wrong symbol it claims something false.
  第2弾 prevents hallucination over silence, 第17弾 checks segment
  timestamps, 第18弾 annotates non-speech events; this closes the
  notation layer: each measured gap written down truthfully and
  consistently. Silence (heard nothing), inaudible (something said,
  cannot make it out) and omitted (time edited out) are three
  different facts and never share a notation.
- Symbols are style-relative and collide: Jefferson (.) is a
  micropause <0.2s and (1.2) is timed to tenths; Dresing & Pehl
  (.)/(..)/(...) are ~1/2/3s with digits over 3s; SDH/caption style
  uses [silence] for extended absence of audio and an ellipsis for a
  short pause or trailing off. Declare one style per transcript
  (--style jefferson|dresing_pehl|sdh|plain; undeclared is PENDING)
  and one annotation threshold (--annotate-from, default 1.0s),
  applied to every gap or the pause count means nothing.
- Close with `scripts/pause_notation_acceptance.py pauses.csv
  --style ... [--duration SEC] [--segments segments.csv]
  [--transcript FILE]` (position within_turn|between_turns|leading|
  trailing|within_word, kind, notation as written, measured_by
  waveform|vad|ear|asr_gap|guess, ear). FAIL: unannotated gap >=3s,
  written duration not the measured one rounded to nearest at the
  style's unit (truncating 4.6s to (2)), (.) over a non-micropause,
  inaudible/omitted/music written as silence, bare [silence] over
  10s, ellipsis hiding >=3s, pause overlapping declared speech,
  ear ng. REVIEW: asr_gap-only or guessed durations (an ASR gap is
  equally dropped quiet speech), tenths without a measurement, bare
  [silence] at 3-10s or under 0.8s, style-foreign symbols, leading/
  trailing silence attributed to the speaker, within-word pause
  marks, threshold inconsistency, transcript notation not in the
  ledger or vice versa. PENDING: style/position/kind/measured_by
  undeclared, kind=unknown, unannotated gap at/above threshold,
  empty ledger without --no-pauses.
- Displayed durations round to nearest, never truncate, and tenths
  are claimed only for measured gaps. Position is part of the claim:
  a between-turns gap is neither speaker's hesitation, lead-in/tail
  silence is trimmed or marked as such. REVIEW closes only by
  listening across that gap (ear=ok); ear never closes FAIL or a
  missing declaration.
- Synthetic worked runs in
  `examples/pause-notation-acceptance-2026-12-26.md`.

Sources collected 2026-12-26 via Google search:
https://helpdesk.amberscript.com/en/transcription-rules-dresing-pehl-full-verbatim ,
https://helpdesk.amberscript.com/en/new-transcription-guidelines-full-verbatim-2025 ,
https://sltinfo.com/transcribing-conversation/ ,
https://www.colorado.edu/digital-accessibility/captioning-service/captioning-quality ,
https://aiusecases.dev/guides/whisper-hallucinations-on-silence/

### Quote / speaker-attribution acceptance (第23弾, 2026-12-26)

- Every word right, wrong person attached, is still wrong; so is
  quotation marks around words nobody said in that order. 第14弾
  closes diarization quality, 第15弾 verbatim-vs-edited layers,
  第19弾 factual claims against the script source table; this
  closes attribution. Keep three questions separate: words (what
  was said), grouping (which voice — diarization's Speaker N is a
  cluster, not a name), identity (which person — needs self-id, an
  isolated track/roster mapping, a checked introduction). Content
  ("Morgan will send it" names a colleague, not the speaker), a
  meeting display name (a connection, not every voice on it) and
  voice resemblance alone are not identity evidence. Unattributed
  is a valid end state: "Unknown speaker" / "speaker uncertain"
  kept visible beats a plausible name.
- Close with `scripts/quote_attribution_acceptance.py quotes.csv
  [--claims claims.csv] [--transcript FILE]` (form
  direct|paraphrase|summary|inference, quote_marks, edits
  none|ellipsis|brackets|both, source_segments, attributed_to,
  speaker_label, identity_status, presented_as, attribution_basis,
  overlap, nested/inner_attributed_to, reporting_verb,
  context_checked, claim_id, checked). FAIL: paraphrase/summary/
  inference wearing quotation marks, direct wording not found in
  source_text in order outside […] / [brackets], edits=none but
  quote != source, composite quote from several segments presented
  as one utterance, numbers changed in paraphrase, a name carried
  by diarization_only/content_guess/display_name/none, probable/
  uncertain/unknown presented as definite, unknown-plus-name,
  verified on weak basis, dangling claim_id, checked=ng. REVIEW:
  voice_match or introduction identity, overlap attributed
  definitely to one speaker, hedge dropped in paraphrase,
  negation lost, strong reporting verb (confirmed/proved/admitted/
  断言) over paraphrase or uncertain attribution, context
  unchecked, factual claim with uncertain attribution. PENDING:
  form/edits/status/basis undeclared, direct quote without
  source_text, no name and no explicit Unknown label, nested
  quote without inner owner, claim quoted without context check,
  quoted transcript lines without a [qN] ledger tag, empty ledger
  without --no-quotes.
- Quotation marks promise wording, not truth: omissions take […],
  insertions [brackets], splices show the join; a paraphrase keeps
  figures, negation and hedge, and "said" is not upgraded to
  "confirmed" on the way out. A factual quote links by claim_id to
  the 第19弾 spoken-claim ledger — the source table proves the
  fact, this ledger proves who said it and in what words, and an
  uncertain attribution keeps both uncertainties visible. REVIEW
  closes only with checked=ok; checked never closes FAIL or a
  missing declaration.
- Synthetic worked runs in
  `examples/quote-attribution-acceptance-2026-12-26.md`.

Sources collected 2026-12-26 via Google search:
https://paraspeech.com/blog/speaker-diarization-explained ,
https://www.ollasync.com/blog/how-can-we-verify-speaker-attribution-in-ai-meeting-transcripts/ ,
https://ecampusontario.pressbooks.pub/academicwritingsuccess/chapter/making-your-quotes-fit/ ,
https://funfluen.com/learn/guides/attributing-claims-in-english-report-what-someone-said-in-the-morning-show/

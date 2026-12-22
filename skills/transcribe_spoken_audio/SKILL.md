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

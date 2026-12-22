# Transcribe Spoken Audio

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

## Check generated speech against the script (ある第1・2弾, 2026-12-22)

After generating narration or a talking clip, verify what was actually
said. The transcript is the hypothesis; the approved script is the
reference.

- Fix the language explicitly (for example `language="ja"`) instead of
  relying on auto-detection, which fails on short clips that start with
  silence or music. Keep segment timestamps to locate extra speech and
  the cut point.
- Decide normalization before scoring and state it with the result:
  punctuation and whitespace removed, full/half width unified.
- For Japanese, score at character level (CER). Count substitutions,
  deletions, and insertions separately, divided by the reference length;
  insertions are unbounded, so the rate can exceed 100%. Read the diff,
  not just the rate, and weigh errors by what they change.
- Run the bundled comparison instead of eyeballing:
  `python3 scripts/compare_transcript.py --script "<intended line>" --transcript "<heard line>"`
- Extra speech after the script ends: measure silent sections
  (`ffmpeg -af silencedetect=noise=-35dB:d=0.25`) and cut where the
  scripted speech ends. A substituted or dropped word inside the line:
  fix the script text first, then regenerate only that scene.
- Report script, transcript, diff, and rate together. Listening is the
  tie-breaker; a matching transcript is evidence, not proof.

### Settings that stop silence hallucination

- `no_speech_threshold` alone does not gate silence: a segment is
  skipped only when `no_speech_prob` is high AND `avg_logprob` is low,
  so a confident hallucination ("thank you for watching") survives.
- Do not send silence to the decoder: faster-whisper `vad_filter=True`
  with `vad_parameters=dict(min_silence_duration_ms=500,
  speech_pad_ms=400)`. Padding matters — with default padding, short
  clips lose their first word.
- Set `condition_on_previous_text=False` for short generated clips.
- Keep a narrow known-phrase guard: drop a boilerplate phrase only when
  its own segment `no_speech_prob > 0.5`. Report which settings ran
  with the transcript.

Worked example: Google Flow trial, 2026-12-21. Script
「静かな夜が、好きなの。」, auto-transcript 「静かな夜がね、好きなのです」.
Comparison S=0 D=0 I=3, CER 33.3% — the extra polite ending changes
the register, so it is a regenerate-or-accept decision for the user,
not a silent pass. Full output in `examples/flow-trial-2026-12-21.md`.

Sources collected 2026-12-22 via Google search:
https://www.deluxescribe.com/how-to-measure-transcription-accuracy ,
https://claudelab.net/en/articles/api-sdk/claude-whisper-japanese-silence-hallucination-no-speech-prob-vad-field-notes ,
https://dev.to/ji_ai/whisper-hallucinations-thanks-for-watching-in-9-of-my-transcripts-go5 ,
https://mixpeek.com/guides/why-does-whisper-make-up-words-during-silence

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

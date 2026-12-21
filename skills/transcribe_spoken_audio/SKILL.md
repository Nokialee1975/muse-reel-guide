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

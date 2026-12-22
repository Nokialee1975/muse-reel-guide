# Local transcription runtime, verified 2026-12-22 (第3弾)

Environment: venv with faster-whisper 1.2.1, `av` pinned `<18`
(av 19.1.0 breaks faster-whisper 1.2.1: `av.open()` rejects the
`metadata_errors` argument). Model `small`, CPU, int8. First run
downloads the model (~464 MB cache); venv itself ~393 MB.

## Flow trial clip (8.0 s), language ja, VAD on

Transcript: 「静かな夜がね、好きなのです。」
Segment 0.88–4.64 s, no_speech_prob 0.0385, avg_logprob -0.3558.
This reproduces the platform auto-transcript from 2026-12-21 exactly,
so the script check (S=0 D=0 I=3, CER 33.3% against
「静かな夜が、好きなの。」) can now run end to end locally.
Runtime ~11 s including model load.

Word timestamps locate the insertions: 「ね、」2.28–2.48 s inside the
line, 「です。」3.92–4.20 s after the scripted ending — the cut point
if the trailing polite ending is removed.

## Silence fixture (6 s of generated silence)

VAD on: transcript empty, 0 segments. VAD off: also empty on pure
digital silence. Hallucination needs near-silence/music, not zeros;
the narrow known-phrase guard stays as the second line.

## 業者デトックス CM v7 (20.93 s narration)

Heard: 「そのdm 誰とやり取りしてるつもり 業者に使う時間など安倍し
まずしろ 見抜こう … 愛を取り戻せ 業者デトックス」
Mishearings 「あべし→安倍し」「知ろう→しろ」 are recognizer errors on
coined/emphatic words, not proof the narration said them. This is why
the diff is weighed by what it changes and listening is the tie-breaker:
a coined catchphrase will score substitutions even when spoken right.
Add such words to a known-coined-word list before scoring, or accept
them explicitly in the report — never silently "fix" the script to match.

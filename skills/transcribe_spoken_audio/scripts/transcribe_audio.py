#!/usr/bin/env python3
"""Transcribe a finished clip locally with faster-whisper (第3弾).

Setup (once, in a venv -- do not install into the system Python):
  python3 -m venv venv-whisper
  venv-whisper/bin/pip install faster-whisper
  venv-whisper/bin/python scripts/transcribe_audio.py clip.mp4 --language ja

Defaults encode the 第2弾 silence-hallucination settings: CPU int8,
small multilingual model, language fixed, Silero VAD with 400 ms speech
padding, condition_on_previous_text=False. Output is JSON with the
settings that ran, per-segment timestamps, no_speech_prob and
avg_logprob, plus a flag on boilerplate segments that look hallucinated
(known phrase AND no_speech_prob > 0.5). Flagged is not deleted:
listening decides.
"""
import argparse
import json
import sys

BOILERPLATE = (
    "thank you for watching",
    "thanks for watching",
    "ご視聴ありがとうございました",
    "チャンネル登録",
    "please subscribe",
)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--language", default="ja")
    ap.add_argument("--model", default="small",
                    help="multilingual model; never an .en model for ja")
    ap.add_argument("--beam-size", type=int, default=5)
    ap.add_argument("--word-timestamps", action="store_true",
                    help="word-level times, for locating a cut point")
    ap.add_argument("--no-vad", action="store_true",
                    help="disable VAD (only to compare; silence hallucinates)")
    a = ap.parse_args()

    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("faster-whisper not installed; see setup in the docstring")

    settings = {
        "model": a.model, "device": "cpu", "compute_type": "int8",
        "language": a.language, "beam_size": a.beam_size,
        "vad_filter": not a.no_vad,
        "vad_parameters": {"min_silence_duration_ms": 500,
                           "speech_pad_ms": 400},
        "condition_on_previous_text": False,
        "word_timestamps": a.word_timestamps,
    }
    model = WhisperModel(a.model, device="cpu", compute_type="int8")
    segments, info = model.transcribe(
        a.file, language=a.language, beam_size=a.beam_size,
        vad_filter=not a.no_vad,
        vad_parameters=settings["vad_parameters"],
        condition_on_previous_text=False,
        word_timestamps=a.word_timestamps)

    out_segments = []
    for s in segments:  # generator: transcription runs while iterating
        text = s.text.strip()
        flagged = (s.no_speech_prob > 0.5 and any(
            phrase in text.lower() for phrase in BOILERPLATE))
        seg = {
            "start": round(s.start, 3), "end": round(s.end, 3),
            "text": text,
            "no_speech_prob": round(s.no_speech_prob, 4),
            "avg_logprob": round(s.avg_logprob, 4),
            "hallucination_flag": flagged,
        }
        if a.word_timestamps and s.words:
            seg["words"] = [{"start": round(w.start, 3),
                             "end": round(w.end, 3), "word": w.word}
                            for w in s.words]
        out_segments.append(seg)

    print(json.dumps({
        "file": a.file, "settings": settings,
        "language_probability": round(info.language_probability, 4),
        "duration": round(info.duration, 3),
        "transcript": "".join(s["text"] for s in out_segments),
        "segments": out_segments,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

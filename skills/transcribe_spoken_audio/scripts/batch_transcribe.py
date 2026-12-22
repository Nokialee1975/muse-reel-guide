#!/usr/bin/env python3
"""Resumable batch transcription with per-file failure isolation (第4弾).

Usage:
  venv-whisper/bin/python scripts/batch_transcribe.py OUT_DIR clip1.mp4 clip2.wav ...
  venv-whisper/bin/python scripts/batch_transcribe.py OUT_DIR --list files.txt
  ... --plan-only   # show todo/skip without loading the model
  (options go before OUT_DIR: argparse cannot mix them after files)

Resume rule (stronger than "output exists"): a file is skipped only when
OUT_DIR/manifest.jsonl has a `done` record whose sha256 of the input AND
settings fingerprint both match this run, and the per-file JSON still
exists. Changing the clip or the settings re-runs it; a half-written
output from a killed run never counts, because outputs are written to a
temp file and renamed into place, and the manifest line is appended
(and fsynced) only after that rename.

Failure isolation: one corrupt/unreadable file is recorded as `failed`
with the error and the batch continues; exit code is 2 if any file
failed, 0 otherwise. Re-running the same command retries only the
failed/changed files. The model is loaded once for the whole batch.
Settings are the 第2/3弾 defaults (small, CPU int8, language fixed,
VAD speech_pad_ms=400, condition_on_previous_text=False).
"""
import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

BOILERPLATE = ("thank you for watching", "thanks for watching",
               "ご視聴ありがとうございました", "チャンネル登録",
               "please subscribe")


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fingerprint(settings):
    return hashlib.sha256(json.dumps(
        settings, sort_keys=True).encode()).hexdigest()[:16]


def load_manifest(path):
    """Latest record per input path; a torn last line is ignored."""
    records = {}
    if not path.exists():
        return records
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue  # crash mid-append: that file simply re-runs
        records[rec["file"]] = rec
    return records


def append_manifest(path, rec):
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


def atomic_write_json(path, obj):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2),
                   encoding="utf-8")
    os.replace(tmp, path)  # same-dir rename: never a partial output


def plan(files, out_dir, settings, force=False):
    """Return [(file, action, reason)] without touching the model."""
    records = load_manifest(out_dir / "manifest.jsonl")
    fp = fingerprint(settings)
    todo = []
    for name in files:
        p = Path(name)
        if force:
            todo.append((name, "run", "forced"))
            continue
        rec = records.get(str(p.resolve()))
        if not rec or rec.get("status") != "done":
            todo.append((name, "run", "no done record"))
        elif rec.get("settings_fp") != fp:
            todo.append((name, "run", "settings changed"))
        elif not (out_dir / rec["output"]).exists():
            todo.append((name, "run", "output missing"))
        elif rec.get("sha256") != sha256_of(p):
            todo.append((name, "run", "input changed"))
        else:
            todo.append((name, "skip", "done, hash+settings match"))
    return todo


def transcribe_one(model, path, settings):
    segments, info = model.transcribe(
        str(path), language=settings["language"],
        beam_size=settings["beam_size"], vad_filter=True,
        vad_parameters=settings["vad_parameters"],
        condition_on_previous_text=False)
    out = []
    for s in segments:  # generator: work happens while iterating
        text = s.text.strip()
        out.append({
            "start": round(s.start, 3), "end": round(s.end, 3),
            "text": text,
            "no_speech_prob": round(s.no_speech_prob, 4),
            "avg_logprob": round(s.avg_logprob, 4),
            "hallucination_flag": s.no_speech_prob > 0.5 and any(
                ph in text.lower() for ph in BOILERPLATE)})
    return {"file": str(path), "settings": settings,
            "duration": round(info.duration, 3),
            "transcript": "".join(s["text"] for s in out),
            "segments": out}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir")
    ap.add_argument("files", nargs="*")
    ap.add_argument("--list", help="text file, one input path per line")
    ap.add_argument("--language", default="ja")
    ap.add_argument("--model", default="small")
    ap.add_argument("--beam-size", type=int, default=5)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--plan-only", action="store_true")
    a = ap.parse_args()

    files = list(a.files)
    if a.list:
        files += [ln.strip() for ln in Path(a.list).read_text(
            encoding="utf-8").splitlines() if ln.strip()]
    if not files:
        sys.exit("no input files")
    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    settings = {"model": a.model, "device": "cpu", "compute_type": "int8",
                "language": a.language, "beam_size": a.beam_size,
                "vad_filter": True,
                "vad_parameters": {"min_silence_duration_ms": 500,
                                   "speech_pad_ms": 400},
                "condition_on_previous_text": False}
    actions = plan(files, out_dir, settings, force=a.force)
    for name, action, reason in actions:
        print(f"{action}: {name} ({reason})")
    if a.plan_only:
        return 0
    runs = [n for n, act, _ in actions if act == "run"]
    if not runs:
        print("summary: done=0 skipped=%d failed=0" % len(actions))
        return 0
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("faster-whisper not installed; see transcribe_audio.py")
    model = WhisperModel(a.model, device="cpu", compute_type="int8")
    done = failed = 0
    for name in runs:
        p = Path(name)
        output = p.stem + ".json"
        started = time.time()
        try:
            result = transcribe_one(model, p, settings)
            atomic_write_json(out_dir / output, result)
            append_manifest(out_dir / "manifest.jsonl", {
                "file": str(p.resolve()), "status": "done",
                "sha256": sha256_of(p),
                "settings_fp": fingerprint(settings),
                "output": output,
                "transcript": result["transcript"],
                "seconds": round(time.time() - started, 2)})
            done += 1
            print(f"done: {name} -> {output}")
        except Exception as exc:  # isolate: record and keep going
            append_manifest(out_dir / "manifest.jsonl", {
                "file": str(p.resolve()), "status": "failed",
                "settings_fp": fingerprint(settings),
                "error": f"{type(exc).__name__}: {exc}"})
            failed += 1
            print(f"failed: {name}: {type(exc).__name__}: {exc}")
    print("summary: done=%d skipped=%d failed=%d"
          % (done, len(actions) - len(runs), failed))
    return 2 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Probe a finished media file and check it against acceptance values.

Usage:
  check_acceptance.py FILE --duration 20.93 --tol 0.5 --width 720 --height 1280 --audio

Prints one PASS/FAIL line per check with the measured value; exits 1 if
any check fails. Settings are intent; this measures the file.
"""
import argparse, json, subprocess, sys

def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration", "-show_entries",
         "stream=codec_type,width,height", "-of", "json", path],
        capture_output=True, text=True, check=True).stdout
    return json.loads(out)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--duration", type=float)
    ap.add_argument("--tol", type=float, default=0.5)
    ap.add_argument("--width", type=int)
    ap.add_argument("--height", type=int)
    ap.add_argument("--audio", action="store_true")
    a = ap.parse_args()
    info = probe(a.file)
    streams = info.get("streams", [])
    video = next((s for s in streams if s["codec_type"] == "video"), {})
    dur = float(info["format"]["duration"])
    checks = []
    if a.duration is not None:
        checks.append(("duration", abs(dur - a.duration) <= a.tol,
                       f"{dur:.3f}s (want {a.duration}±{a.tol})"))
    if a.width is not None:
        checks.append(("width", video.get("width") == a.width,
                       f"{video.get('width')} (want {a.width})"))
    if a.height is not None:
        checks.append(("height", video.get("height") == a.height,
                       f"{video.get('height')} (want {a.height})"))
    if a.audio:
        has = any(s["codec_type"] == "audio" for s in streams)
        checks.append(("audio stream", has, "present" if has else "absent"))
    ok = True
    for name, passed, detail in checks:
        print(f"{'PASS' if passed else 'FAIL'} {name}: {detail}")
        ok = ok and passed
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()

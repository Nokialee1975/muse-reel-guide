#!/usr/bin/env python3
"""Acceptance check for loop playback (the seam is a cut you did not edit).

Usage: loop_acceptance.py finished.mp4 [--intent seamless|hard-cut]
       [--eye ok|ng] [--ear ok|ng] [--audio none|music|speech|ambient]

A looping player (Reels/TikTok replay, GIF, signage) cuts from the
last frame/sample straight back to the first with no transition and
no interpolation. So acceptance measures that unedited cut directly:

- Visual seam step: mean absolute pixel difference last->first
  (64px-wide gray frames) compared with the clip's own median
  adjacent-frame step. The seam should look like one more ordinary
  frame step: <=1.5x median (or <=2/255 absolute) passes, <=3x is
  REVIEW, above is FAIL (visible jump). Judging against the clip's
  own motion, not a universal number, is the point: a still scene
  must match tightly, a fast pan may step further.
- Duplicate boundary frame: first==last exactly while the clip
  moves is REVIEW, not perfect: the viewer sees that frame twice
  and motion stalls for one frame period. The goal is last frame
  leading INTO first (out-point one frame before the match), not
  identical to it. Frozen head/tail steps (diff ~0 while median
  motion is real) are likewise REVIEW (held end card reads as
  "finished", not looping).
- Luminance jump across the seam >0.10 REVIEW, >0.20 FAIL: an
  exposure step at the join flashes every cycle. This does not
  replace the flash screen (accessibility, 第13弾, --looped);
  a short bright/dark loop can fail there while passing here.
- Audio seam: discontinuity = first sample minus the sample the
  tail slope predicts next (last + (last-prev)). Raw |first-last|
  is NOT the click: a loud sine legitimately steps that far every
  sample. The unpredicted part is the impulse. >-30 dBFS FAIL,
  -50..-30 REVIEW, below that inaudible as a step.
  Zero-crossing cuts minimise the step but opposite slopes across
  the seam still leave a derivative kink (thump/tick), so slope
  sign mismatch with audible level is REVIEW: match slope, or use
  a 2-10 ms micro-crossfade / cut on the beat. Head vs tail RMS
  (100 ms) differing >12 dB is REVIEW, >24 dB FAIL (level lurch);
  >0.3 s silence at head or tail while the other side is loud is
  REVIEW (dead gap every cycle) unless the plan declares it.
  Declared audio with no stream FAIL; undeclared audio PENDING.
- Numbers cannot see pose/momentum direction, text reflow, or
  whether the restart reads as intentional: --eye ok (watched at
  least 3 consecutive loops, ideally slowed at the seam) and, with
  audio, --ear ok are required for PASS. Missing is PENDING,
  ng is FAIL whatever the numbers say.
- --intent hard-cut declares the restart is meant to be seen
  (punchline restart, end-card loop): visual seam size is then a
  NOTE judged by eye only, but audio click and luminance flash
  still apply -- intentional picture does not excuse a click.

Exit 0 pass, 1 fail/pending/review, 2 input error.
"""
import argparse, math, subprocess, sys

def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,width,height,avg_frame_rate,duration",
         "-of", "csv=p=0", path], capture_output=True, text=True)
    if out.returncode != 0:
        return None
    streams = []
    for line in out.stdout.strip().splitlines():
        p = line.split(",")
        if p:
            streams.append(p)
    return streams

def gray_frames(path, w=64):
    # height from aspect: scale=w:-2 then probe via first frame size
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height", "-of", "csv=p=0", path],
        capture_output=True, text=True)
    if out.returncode != 0 or "," not in out.stdout:
        return None, 0, 0
    W, H = (int(x) for x in out.stdout.strip().split(",")[:2])
    h = max(2, round(w * H / W / 2) * 2)
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={w}:{h}",
         "-pix_fmt", "gray", "-f", "rawvideo", "-"],
        capture_output=True).stdout
    n = w * h
    frames = [raw[i:i+n] for i in range(0, len(raw) - n + 1, n)]
    return frames, w, h

def mae(a, b):
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)

def mean(a):
    return sum(a) / len(a) / 255.0

def audio_samples(path):
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1",
         "-ar", "48000", "-f", "s16le", "-"], capture_output=True).stdout
    return [int.from_bytes(raw[i:i+2], "little", signed=True) / 32768.0
            for i in range(0, len(raw) - 1, 2)]

def db(x):
    return 20 * math.log10(x) if x > 0 else -999.0

def rms(xs):
    return math.sqrt(sum(x * x for x in xs) / len(xs)) if xs else 0.0

def silence_len(xs, from_start, thresh=0.001):
    n = 0
    seq = xs if from_start else xs[::-1]
    for x in seq:
        if abs(x) >= thresh:
            break
        n += 1
    return n / 48000.0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--intent", choices=["seamless", "hard-cut"],
                    default="seamless")
    ap.add_argument("--eye", choices=["ok", "ng"])
    ap.add_argument("--ear", choices=["ok", "ng"])
    ap.add_argument("--audio", choices=["none", "music", "speech",
                                        "ambient"])
    a = ap.parse_args()

    streams = probe(a.video)
    if streams is None:
        print(f"ERROR: cannot probe {a.video}"); return 2
    has_audio = any(s[0] == "audio" for s in streams)
    frames, w, h = gray_frames(a.video)
    if not frames or len(frames) < 3:
        print("ERROR: fewer than 3 video frames decoded"); return 2

    verdicts = []  # (level, msg) level PASS/REVIEW/PENDING/FAIL/NOTE
    steps = [mae(frames[i], frames[i+1]) for i in range(len(frames) - 1)]
    srt = sorted(steps)
    median = srt[len(srt) // 2]
    seam = mae(frames[-1], frames[0])
    print(f"frames={len(frames)} median_step={median:.2f}/255 "
          f"seam_step={seam:.2f}/255 intent={a.intent}")

    if seam < 0.05 and median > 1.0:
        verdicts.append(("REVIEW",
            "first==last frame while clip moves: duplicate boundary "
            "frame stalls motion one frame period; trim out-point "
            "one frame before the match"))
    elif a.intent == "hard-cut":
        verdicts.append(("NOTE",
            f"visual seam {seam:.1f}/255 declared hard-cut; eye decides"))
    elif seam <= max(2.0, 1.5 * median):
        verdicts.append(("PASS", "visual seam within ordinary frame step"))
    elif seam <= max(6.0, 3.0 * median):
        verdicts.append(("REVIEW",
            f"visual seam {seam:.1f} vs median step {median:.1f}: "
            "small jump; micro-dissolve 3-6 frames or re-trim"))
    else:
        verdicts.append(("FAIL",
            f"visual seam {seam:.1f} vs median step {median:.1f}: "
            "visible jump every loop; match pose/lighting or crossfade "
            "tail into head"))

    if median > 1.0 and (steps[0] < 0.05 or steps[-1] < 0.05):
        which = "head" if steps[0] < 0.05 else "tail"
        verdicts.append(("REVIEW",
            f"frozen {which} step while clip moves: held frame reads "
            "as finished, not looping"))

    lum = abs(mean(frames[0]) - mean(frames[-1]))
    if lum > 0.20:
        verdicts.append(("FAIL", f"seam luminance jump {lum:.2f}: "
                                 "exposure flash every cycle"))
    elif lum > 0.10:
        verdicts.append(("REVIEW", f"seam luminance jump {lum:.2f}"))
    else:
        verdicts.append(("PASS", f"seam luminance jump {lum:.2f}"))

    if a.audio is None:
        verdicts.append(("PENDING", "audio undeclared: declare "
                        "--audio none|music|speech|ambient"))
    elif a.audio == "none":
        if has_audio:
            verdicts.append(("REVIEW", "audio stream present but "
                                       "declared none"))
        else:
            verdicts.append(("PASS", "no audio, as declared"))
    elif not has_audio:
        verdicts.append(("FAIL", f"audio declared {a.audio} but no stream"))
    else:
        xs = audio_samples(a.video)
        if len(xs) < 4800:
            verdicts.append(("FAIL", "audio stream too short to judge"))
        else:
            step = abs(xs[0] - (xs[-1] + (xs[-1] - xs[-2])))
            print(f"audio seam_discontinuity={db(step):.1f}dBFS "
                  f"head_rms={db(rms(xs[:4800])):.1f}dB "
                  f"tail_rms={db(rms(xs[-4800:])):.1f}dB")
            if db(step) > -30:
                verdicts.append(("FAIL",
                    f"audio seam discontinuity {db(step):.1f}dBFS: click every "
                    "loop; zero-crossing/same-slope cut or micro-crossfade"))
            elif db(step) > -50:
                verdicts.append(("REVIEW",
                    f"audio seam discontinuity {db(step):.1f}dBFS: possible tick"))
            else:
                verdicts.append(("PASS",
                    f"audio seam discontinuity {db(step):.1f}dBFS"))
            slope_head = xs[1] - xs[0]
            slope_tail = xs[-1] - xs[-2]
            if (slope_head * slope_tail < 0
                    and max(abs(slope_head), abs(slope_tail)) > 0.001
                    and db(step) <= -30):
                verdicts.append(("REVIEW",
                    "zero-crossing but opposite slopes: derivative kink "
                    "(thump); match slope direction or crossfade"))
            hr, tr = rms(xs[:4800]), rms(xs[-4800:])
            if hr > 0 and tr > 0:
                gap = abs(db(hr) - db(tr))
                if gap > 24:
                    verdicts.append(("FAIL",
                        f"head/tail RMS differ {gap:.0f}dB: level lurch"))
                elif gap > 12:
                    verdicts.append(("REVIEW",
                        f"head/tail RMS differ {gap:.0f}dB"))
            hs, ts = silence_len(xs, True), silence_len(xs, False)
            if (hs > 0.3 and db(tr) > -40) or (ts > 0.3 and db(hr) > -40):
                verdicts.append(("REVIEW",
                    f"silence head={hs:.2f}s tail={ts:.2f}s against loud "
                    "other side: dead gap every cycle (declare if intended)"))
        if a.ear == "ng":
            verdicts.append(("FAIL", "ear check ng"))
        elif a.ear != "ok":
            verdicts.append(("PENDING",
                "no ear check: listen across at least 3 seams"))

    if a.eye == "ng":
        verdicts.append(("FAIL", "eye check ng"))
    elif a.eye != "ok":
        verdicts.append(("PENDING",
            "no eye check: watch at least 3 consecutive loops "
            "(pose/momentum/text reflow are not in the numbers)"))

    counts = {}
    for lvl, msg in verdicts:
        counts[lvl] = counts.get(lvl, 0) + 1
        print(f"{lvl}: {msg}")
    print("summary " + " ".join(f"{k}={counts[k]}" for k in
          ["PASS", "REVIEW", "PENDING", "FAIL", "NOTE"] if k in counts))
    bad = any(l in ("FAIL", "REVIEW", "PENDING") for l, _ in verdicts)
    return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main())

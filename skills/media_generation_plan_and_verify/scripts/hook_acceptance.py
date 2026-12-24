#!/usr/bin/env python3
"""Acceptance check for the opening hook (first frame + first 3 s).

Usage: hook_acceptance.py finished.mp4
       [--hook-text "..."] [--text-start S] [--text-end S]
       [--first-line "..."] [--audio speech|music|none]
       [--muted-eye ok|ng] [--payoff ok|ng]

The swipe decision fires around 1.3-1.7 s and most feed playback
starts muted, so the hook is judged where it actually happens:
frame 0 and the first 3 seconds of the delivered file, not the
script's intention. Numbers close the mechanical layer; whether
the promise is understood muted, and whether the body pays it
off, are human declarations.

Measured from the file (first 4 s, 10 fps gray frames + PCM):
- First frame: near-black (mean luminance <0.02) FAIL, dark
  (<0.08) REVIEW, near-blank flat frame (std <0.01) REVIEW:
  a fade-from-black / blank / logo-card open spends the whole
  decision window on nothing. Luminance still ramping at 0.5 s
  (fade-in) REVIEW.
- Dead head: frames identical to frame 0 for >0.3 s REVIEW,
  >0.8 s FAIL (warm-up / held still). No measurable motion in
  the first 1 s REVIEW; no motion and no cut in 3 s FAIL --
  unless the stillness itself is the declared hook, which is
  then the muted-eye check's job, not a silent pass.
- Audio head (when --audio speech|music): first sample above
  -40 dBFS later than 0.5 s REVIEW, later than 1.0 s FAIL;
  declared audio with no stream FAIL; undeclared PENDING.
  --audio none is a legitimate visual-only hook, NOTE only.

Declared at plan time (the file cannot read its own text):
- --hook-text with --text-start/--text-end. Text not on screen
  at frame 0: start >0.1 s REVIEW, >0.5 s FAIL (a fade/slide-in
  hands the muted majority a blank frame in the decision
  window). Weighted length (full-width=1, half=0.5) >16 REVIEW,
  >24 FAIL -- shorten the words, never shrink the type
  (cover 第15弾 / telop 第6弾 floors still apply). Display
  shorter than max(1.0 s, chars/8) REVIEW: unreadable is absent.
  No hook text declared is PENDING, not a pass: declare
  --hook-text none only for a deliberate text-free visual hook.
- --first-line: a greeting/warm-up opening (hi guys, so today,
  こんにちは, 今日は, まず, etc.) REVIEW -- cut to the first
  interesting clause, mid-sentence is fine. Hook text sharing
  no content token with the first line REVIEW: text and voice
  carrying different messages split the muted and unmuted
  audiences. (Token overlap is a crude screen; eye decides.)

Human declarations required for PASS:
- --muted-eye ok: watched the first 3 s muted, on a phone, and
  can say who it is for / what they get / why wait. ng FAIL.
- --payoff ok: the body delivers what the hook promised, early
  enough that the 4-8 s retention cliff is not clickbait
  whiplash. ng FAIL. Missing either is PENDING.
Post-publication skip/stayed-to-watch rate is the real score;
this check only refuses openings that cannot earn it.

Exit 0 pass, 1 fail/pending/review, 2 input error.
"""
import argparse, math, re, subprocess, sys

GREETINGS = ["hi guys", "hey guys", "hello everyone", "so today",
             "in this video", "welcome back", "こんにちは", "こんばんは",
             "おはようございます", "今日は", "きょうは", "まず最初に",
             "それでは", "ということで"]

def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,width,height,duration",
         "-of", "csv=p=0", path], capture_output=True, text=True)
    if out.returncode != 0 or not out.stdout.strip():
        return None
    return [l.split(",") for l in out.stdout.strip().splitlines()]

def gray_frames(path, seconds=4.0, fps=10, w=180):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height",
         "-of", "csv=p=0", path], capture_output=True, text=True)
    if out.returncode != 0 or "," not in out.stdout:
        return [], 0, 0
    W, H = (int(x) for x in out.stdout.strip().split(",")[:2])
    h = max(2, round(w * H / W / 2) * 2)
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-t", str(seconds),
         "-vf", f"fps={fps},scale={w}:{h}", "-f", "rawvideo",
         "-pix_fmt", "gray", "-"], capture_output=True)
    size = w * h
    frames = [raw.stdout[i:i + size]
              for i in range(0, len(raw.stdout) - size + 1, size)]
    return frames, w, h

def audio_head(path, seconds=4.0, sr=16000):
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-t", str(seconds),
         "-vn", "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"],
        capture_output=True)
    data = raw.stdout
    n = len(data) // 2
    if n == 0:
        return None
    import struct
    samples = struct.unpack(f"<{n}h", data[:n * 2])
    thresh = 32768 * 10 ** (-40 / 20)
    for i, s in enumerate(samples):
        if abs(s) > thresh:
            return i / sr
    return float("inf")

def weighted_len(text):
    return sum(0.5 if ord(c) < 0x1100 else 1.0 for c in text if not c.isspace())

def tokens(text):
    text = text.lower()
    toks = set(re.findall(r"[a-z0-9]{3,}", text))
    # crude CJK bigrams so Japanese hook/line overlap can register
    cjk = re.findall(r"[぀-ヿ一-鿿]{2,}", text)
    for run in cjk:
        toks.update(run[i:i + 2] for i in range(len(run) - 1))
    return toks

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--hook-text")
    ap.add_argument("--text-start", type=float)
    ap.add_argument("--text-end", type=float)
    ap.add_argument("--first-line")
    ap.add_argument("--audio", choices=["speech", "music", "none"])
    ap.add_argument("--muted-eye", choices=["ok", "ng"])
    ap.add_argument("--payoff", choices=["ok", "ng"])
    a = ap.parse_args()

    streams = probe(a.file)
    if streams is None:
        print(f"error: cannot probe {a.file}", file=sys.stderr)
        return 2
    frames, w, h = gray_frames(a.file)
    if not frames:
        print(f"error: no video frames in {a.file}", file=sys.stderr)
        return 2
    has_audio = any(s and s[0] == "audio" for s in streams)

    results = []  # (level, message)
    def add(level, msg):
        results.append((level, msg))

    fps = 10
    def mean_std(f):
        m = sum(f) / len(f)
        var = sum((x - m) ** 2 for x in f) / len(f)
        return m / 255, math.sqrt(var) / 255
    lum0, std0 = mean_std(frames[0])
    print(f"frames={len(frames)} first_lum={lum0:.3f} first_std={std0:.3f}")
    if lum0 < 0.02:
        add("FAIL", f"first frame near-black (lum {lum0:.3f}): fade/logo open spends the decision window")
    elif lum0 < 0.08:
        add("REVIEW", f"first frame dark (lum {lum0:.3f}): reads as not worth waiting for")
    else:
        add("PASS", f"first frame luminance {lum0:.3f}")
    if std0 < 0.01 and lum0 >= 0.02:
        add("REVIEW", f"first frame near-blank flat (std {std0:.3f})")
    # fade-in ramp: luminance at 0.5s much higher than frame 0
    if len(frames) > 5:
        lum5, _ = mean_std(frames[5])
        if lum0 < 0.08 and lum5 > lum0 + 0.15:
            add("REVIEW", f"fade-in still ramping at 0.5s (lum {lum0:.3f}->{lum5:.3f})")

    # frame steps
    steps = []
    for i in range(1, len(frames)):
        d = sum(abs(x - y) for x, y in zip(frames[i], frames[i - 1])) / len(frames[i]) / 255
        steps.append(d)
    dead = 0
    for s in steps:
        if s < 0.0005:
            dead += 1
        else:
            break
    dead_s = dead / fps
    motion1 = max(steps[:10]) if steps else 0
    motion3 = max(steps[:30]) if steps else 0
    cut3 = any(s > 0.15 for s in steps[:30])
    print(f"dead_head={dead_s:.1f}s motion_1s={motion1:.4f} motion_3s={motion3:.4f} cut_3s={cut3}")
    if dead_s > 0.8:
        add("FAIL", f"dead head {dead_s:.1f}s of identical frames: warm-up before anything happens")
    elif dead_s > 0.3:
        add("REVIEW", f"dead head {dead_s:.1f}s of identical frames")
    if motion1 < 0.001:
        add("REVIEW", "no measurable motion in first 1s: static open")
    if motion3 < 0.001 and not cut3:
        add("FAIL", "no motion and no cut in first 3s")
    elif motion1 >= 0.001:
        add("PASS", "motion present in first 1s")

    # audio head
    if a.audio is None:
        add("PENDING", "audio expectation undeclared (--audio speech|music|none)")
    elif a.audio == "none":
        add("NOTE", "declared text/visual-only hook, no audio expected")
    elif not has_audio:
        add("FAIL", f"declared --audio {a.audio} but file has no audio stream")
    else:
        onset = audio_head(a.file)
        if onset is None or onset == float("inf"):
            add("FAIL", "declared audio but silent through first 4s")
        else:
            print(f"audio_onset={onset:.2f}s")
            if onset > 1.0:
                add("FAIL", f"audio onset {onset:.2f}s: silent head past the swipe decision")
            elif onset > 0.5:
                add("REVIEW", f"audio onset {onset:.2f}s: dead air at head")
            else:
                add("PASS", f"audio onset {onset:.2f}s")

    # hook text declaration
    if a.hook_text is None:
        add("PENDING", "hook text undeclared (--hook-text \"...\" or none)")
    elif a.hook_text.strip().lower() == "none":
        add("NOTE", "declared text-free visual hook; muted-eye carries it")
    else:
        chars = weighted_len(a.hook_text)
        if chars > 24:
            add("FAIL", f"hook text {chars:.0f} weighted chars: unreadable in the window, shorten words")
        elif chars > 16:
            add("REVIEW", f"hook text {chars:.0f} weighted chars: aim <=16")
        else:
            add("PASS", f"hook text {chars:.0f} weighted chars")
        if a.text_start is None or a.text_end is None:
            add("PENDING", "hook text timing undeclared (--text-start/--text-end)")
        else:
            if a.text_start > 0.5:
                add("FAIL", f"hook text starts {a.text_start:.2f}s: muted majority sees blank frame")
            elif a.text_start > 0.1:
                add("REVIEW", f"hook text starts {a.text_start:.2f}s: print it at frame 0, no fade/slide")
            else:
                add("PASS", f"hook text on screen from {a.text_start:.2f}s")
            need = max(1.0, chars / 8)
            if a.text_end - a.text_start < need:
                add("REVIEW", f"hook text shown {a.text_end - a.text_start:.2f}s < {need:.2f}s needed to read")

    # first spoken line
    if a.audio == "speech" and not a.first_line:
        add("PENDING", "first spoken line undeclared (--first-line)")
    if a.first_line:
        low = a.first_line.strip().lower()
        hit = next((g for g in GREETINGS if low.startswith(g)), None)
        if hit:
            add("REVIEW", f"first line opens with warm-up {hit!r}: cut to first interesting clause")
        if a.hook_text and a.hook_text.strip().lower() != "none":
            if not (tokens(a.hook_text) & tokens(a.first_line)):
                add("REVIEW", "hook text and first line share no content token: different messages muted vs unmuted")

    # human declarations
    if a.muted_eye is None:
        add("PENDING", "no muted-eye check (first 3s muted, promise understood)")
    elif a.muted_eye == "ng":
        add("FAIL", "muted-eye ng: promise does not land muted")
    else:
        add("PASS", "muted-eye ok")
    if a.payoff is None:
        add("PENDING", "no payoff declaration (body delivers the hook promise)")
    elif a.payoff == "ng":
        add("FAIL", "payoff ng: hook promises what body does not deliver")
    else:
        add("PASS", "payoff ok")

    counts = {}
    for level, msg in results:
        print(f"{level}: {msg}")
        counts[level] = counts.get(level, 0) + 1
    print("summary " + " ".join(f"{k}={counts[k]}" for k in
          ["PASS", "REVIEW", "PENDING", "FAIL", "NOTE"] if k in counts))
    return 0 if set(counts) <= {"PASS", "NOTE"} else 1

if __name__ == "__main__":
    sys.exit(main())

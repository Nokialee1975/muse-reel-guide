#!/usr/bin/env python3
"""Screen a finished video for accessibility acceptance items.

Usage: accessibility_acceptance.py finished.mp4 [text.csv]
       [--flash-eye ok|ng] [--ear ok|ng] [--no-text]
       [--audio none|speech|music] [--looped]

text.csv columns: item,role,fg,bg,worst_bg,plate,plate_opacity,
                  font_px,frame_height,bold,eye
  role=caption|hook|essential|decorative. Colours are #rrggbb.
  bg is the declared ground; worst_bg is the background sampled on
  the worst (brightest/busiest) frame behind the text. With a plate
  (plate colour + opacity 0..1) the effective ground is the plate
  blended over worst_bg, which is how a scrim earns its contrast.

What is measured, and what is NOT:
- Flash: full-frame mean luminance (and saturated-red dominance)
  per frame via ffmpeg. A candidate flash is a pair of opposing
  luminance changes >=0.10 with the darker state <0.80 (the shape
  of the WCAG general-flash threshold). >3 candidate flashes in
  any 1 s window is FAIL; exactly 3 is REVIEW (at the limit).
  This is a SCREEN, not a WCAG/Harding/PEAT certification: mean
  luminance is blind to small-area flashing, so --flash-eye ok
  (a human watched for localised/red flashing) is required for
  PASS; missing eye is PENDING, eye ng is FAIL. --looped wraps
  the series, because a looped short clip flashes across the seam.
- Text: WCAG contrast ratio from relative luminance, judged on
  the WORST frame background, never the calmest. Caption/essential
  text needs 4.5:1; a large bold hook (font >=5% of frame height)
  needs 3:1. Font floor: line height ~1.2x font must reach 3.9%
  of frame height (BBC 9:16 subtitle floor), i.e. font >=3.25%
  of frame height; burned-in text cannot be enlarged by the
  viewer, so below-floor essential text is FAIL, not a style
  choice. Decorative text is exempt but must be declared as such.
  No eye check is PENDING (numbers cannot see face/mouth cover
  or a busy background); eye ng is FAIL. No text.csv and no
  --no-text declaration is PENDING: undeclared text is unchecked.
- Loudness jumps: 0.4 s RMS windows (a proxy, NOT LUFS/K-weighted
  loudness; integrated target ~-14 LUFS is a mastering item, not
  judged here). Adjacent-window jump >=24 dB, or silence-to-loud
  onset above -14 dBFS RMS, is FAIL (startle); >=15 dB jump is
  REVIEW. Sample peak >-1 dBFS is REVIEW (true peak unmeasured,
  re-encode can push it over); clipped samples are FAIL.
  Declared audio with no stream is FAIL; a stream where none was
  declared is REVIEW. Ear ng is FAIL whatever the numbers say.

Exit 0 pass, 1 fail/pending/review, 2 input error.
"""
import argparse, csv, math, re, subprocess, sys

HEX = re.compile(r"^#?[0-9a-fA-F]{6}$")

def parse_hex(s):
    s = (s or "").strip()
    if not HEX.match(s):
        return None
    s = s.lstrip("#")
    return tuple(int(s[i:i+2], 16) / 255.0 for i in (0, 2, 4))

def rel_lum(rgb):
    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b

def contrast(fg, bg):
    l1, l2 = sorted((rel_lum(fg), rel_lum(bg)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)

def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,r_frame_rate,avg_frame_rate",
         "-of", "csv=p=0", path],
        capture_output=True, text=True)
    if out.returncode != 0:
        return None
    streams = []
    for line in out.stdout.strip().splitlines():
        parts = line.split(",")
        if parts:
            streams.append(parts)
    return streams

def frame_series(path):
    """Per-frame (mean relative luminance, red dominance, fps)."""
    streams = probe(path)
    if streams is None:
        return None
    fps = 30.0
    for p in streams:
        if p[0] == "video" and len(p) >= 3:
            for cand in (p[2], p[1]):
                try:
                    n, d = cand.split("/")
                    if float(d):
                        fps = float(n) / float(d)
                        break
                except Exception:
                    pass
    w, h = 48, 48
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-map", "0:v:0",
         "-vf", f"scale={w}:{h}", "-f", "rawvideo",
         "-pix_fmt", "rgb24", "-"],
        capture_output=True)
    if proc.returncode != 0 or not proc.stdout:
        return None
    frame = w * h * 3
    series = []
    data = proc.stdout
    for i in range(0, len(data) - frame + 1, frame):
        chunk = data[i:i + frame]
        r = sum(chunk[0::3]) / (w * h) / 255.0
        g = sum(chunk[1::3]) / (w * h) / 255.0
        b = sum(chunk[2::3]) / (w * h) / 255.0
        total = r + g + b
        red_dom = r / total if total > 0.01 else 0.0
        series.append((rel_lum((r, g, b)), red_dom))
    return series, fps

def count_flashes(values, fps, delta=0.10, darker_max=0.80):
    """Candidate flashes: opposing significant changes, paired.

    Returns (max flashes completing in any 1 s window, total)."""
    # Significant transitions between consecutive extrema-ish steps:
    # walk frames, record direction when cumulative move >= delta.
    transitions = []  # (time, direction, darker_state)
    anchor = values[0]
    direction = 0
    for i, v in enumerate(values[1:], 1):
        move = v - anchor
        if abs(move) >= delta:
            d = 1 if move > 0 else -1
            transitions.append((i / fps, d, min(anchor, v)))
            anchor = v
            direction = d
    flash_times = []
    pending = None
    for t, d, darker in transitions:
        if darker >= darker_max:
            continue
        if pending is None:
            pending = (t, d)
        elif d == -pending[1]:
            flash_times.append(t)
            pending = None
        else:
            pending = (t, d)
    worst = 0
    for t in flash_times:
        worst = max(worst, sum(1 for u in flash_times
                                if t - 1.0 < u <= t))
    return worst, len(flash_times)

def audio_windows(path):
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-map", "0:a:0",
         "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
        capture_output=True)
    if proc.returncode != 0 or not proc.stdout:
        return None
    import struct
    n = len(proc.stdout) // 2
    samples = struct.unpack(f"<{n}h", proc.stdout[:n * 2])
    peak = max((abs(s) for s in samples), default=0) / 32768.0
    clipped = sum(1 for s in samples if abs(s) >= 32767)
    win = int(16000 * 0.4)
    rms_db = []
    for i in range(0, max(0, n - win + 1), win):
        seg = samples[i:i + win]
        rms = math.sqrt(sum(s * s for s in seg) / len(seg)) / 32768.0
        rms_db.append(20 * math.log10(rms) if rms > 0 else -120.0)
    return rms_db, peak, clipped

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("text_csv", nargs="?")
    ap.add_argument("--flash-eye", choices=["ok", "ng"], default=None)
    ap.add_argument("--ear", choices=["ok", "ng"], default=None)
    ap.add_argument("--no-text", action="store_true")
    ap.add_argument("--audio", choices=["none", "speech", "music"],
                    default=None)
    ap.add_argument("--looped", action="store_true")
    a = ap.parse_args()

    fails, reviews, pendings, notes = [], [], [], []
    streams = probe(a.video)
    if streams is None:
        print(f"input error: cannot probe {a.video}")
        return 2
    has_audio = any(p[0] == "audio" for p in streams)
    has_video = any(p[0] == "video" for p in streams)
    if not has_video:
        print("input error: no video stream")
        return 2

    # --- Flash screen ---
    got = frame_series(a.video)
    if got is None:
        pendings.append("flash: frames could not be decoded")
    else:
        series, fps = got
        lums = [s[0] for s in series]
        reds = [s[1] for s in series]
        if a.looped and len(lums) > 2:
            lums = lums + lums[:int(fps) + 1]
            reds = reds + reds[:int(fps) + 1]
        worst, total = count_flashes(lums, fps)
        red_worst, red_total = count_flashes(
            reds, fps, delta=0.35, darker_max=2.0)
        print(f"flash screen: {len(series)} frames @ {fps:.2f} fps, "
              f"candidate flashes={total}, worst 1s window={worst}, "
              f"red-dominance flashes={red_total} worst={red_worst}"
              + (" (loop seam included)" if a.looped else ""))
        if worst > 3 or red_worst > 3:
            fails.append(
                f"flash: {max(worst, red_worst)} candidate flashes "
                "in 1 s (>3): photosensitive-seizure risk; slow it, "
                "shrink the flashing area, or cut the contrast swing")
        elif worst == 3 or red_worst == 3:
            reviews.append(
                "flash: exactly 3 candidate flashes in 1 s, at the "
                "limit; localised/red flashing is outside this "
                "screen, confirm with a dedicated check")
        if a.flash_eye == "ng":
            fails.append("flash eye ng: localised/red flashing seen")
        elif a.flash_eye is None and worst <= 3:
            pendings.append(
                "flash eye missing: mean-luminance screen is blind "
                "to small-area flashing; watch it or run a "
                "dedicated photosensitivity check")
        notes.append("flash screen is not a WCAG/Harding/PEAT "
                     "certification")

    # --- Text contrast / size ---
    if a.text_csv:
        with open(a.text_csv, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        seen = set()
        for r in rows:
            item = (r.get("item") or "").strip()
            if not item:
                continue
            if item in seen:
                print(f"input error: duplicate text item {item}")
                return 2
            seen.add(item)
            role = (r.get("role") or "essential").strip().lower()
            if role == "decorative":
                notes.append(f"text {item}: declared decorative, "
                             "contrast/size exempt")
                continue
            fg = parse_hex(r.get("fg"))
            bg = parse_hex(r.get("worst_bg") or r.get("bg"))
            if fg is None or bg is None:
                pendings.append(
                    f"text {item}: fg/worst_bg missing or not "
                    "#rrggbb; contrast unmeasured (sample the "
                    "worst frame, not the calmest)")
                continue
            plate = parse_hex(r.get("plate"))
            try:
                opacity = float(r.get("plate_opacity") or 0)
            except ValueError:
                opacity = 0.0
            if plate is not None and opacity > 0:
                bg = tuple(plate[i] * opacity + bg[i] * (1 - opacity)
                           for i in range(3))
            ratio = contrast(fg, bg)
            try:
                font = float(r.get("font_px") or 0)
                frame_h = float(r.get("frame_height") or 0)
            except ValueError:
                font = frame_h = 0.0
            frac = font / frame_h if frame_h else 0.0
            bold = (r.get("bold") or "").strip().lower() in (
                "1", "yes", "true", "bold")
            large = role == "hook" and bold and frac >= 0.05
            need = 3.0 if large else 4.5
            print(f"text {item}: role={role} contrast={ratio:.2f}:1 "
                  f"(need {need}:1) font={font:.0f}px "
                  f"({frac * 100:.2f}% of frame height)")
            if ratio < need:
                fails.append(
                    f"text {item}: contrast {ratio:.2f}:1 < {need}:1 "
                    "on the worst frame; add/strengthen a plate or "
                    "scrim, or change the text colour")
            if not frame_h or not font:
                pendings.append(
                    f"text {item}: font_px/frame_height missing; "
                    "size unmeasured")
            elif frac < 0.0325:
                fails.append(
                    f"text {item}: font {frac * 100:.2f}% of frame "
                    "height is below the 3.25% floor (line height "
                    "3.9%); burned-in text cannot be enlarged by "
                    "the viewer, split the cue instead of shrinking")
            eye = (r.get("eye") or "").strip().lower()
            if eye == "ng":
                fails.append(f"text {item}: eye ng")
            elif eye != "ok":
                pendings.append(
                    f"text {item}: eye check missing (face/mouth "
                    "cover and busy background are not in the numbers)")
        if not seen:
            pendings.append("text.csv has no items")
    elif not a.no_text:
        pendings.append(
            "text undeclared: supply text.csv or declare --no-text; "
            "undeclared text is unchecked text")

    # --- Loudness jumps ---
    if a.audio in ("speech", "music") and not has_audio:
        fails.append(f"audio declared {a.audio} but no audio stream")
    elif a.audio == "none" and has_audio:
        reviews.append("audio stream present where none was declared")
    if has_audio:
        got = audio_windows(a.video)
        if got is None:
            pendings.append("audio: could not decode for jump check")
        else:
            rms_db, peak, clipped = got
            peak_db = 20 * math.log10(peak) if peak > 0 else -120.0
            worst_jump, worst_at = 0.0, None
            for i in range(1, len(rms_db)):
                jump = rms_db[i] - rms_db[i - 1]
                if jump > worst_jump:
                    worst_jump, worst_at = jump, i * 0.4
            print(f"audio: {len(rms_db)}x0.4s RMS windows, "
                  f"peak={peak_db:.1f} dBFS, worst upward jump="
                  f"{worst_jump:.1f} dB at {worst_at}s "
                  "(RMS proxy, not LUFS)")
            if clipped:
                fails.append(
                    f"audio: {clipped} clipped samples; distortion "
                    "is baked in, re-render with headroom")
            if worst_jump >= 24:
                fails.append(
                    f"audio: {worst_jump:.1f} dB upward jump at "
                    f"{worst_at}s: startle; ramp, duck, or warn")
            elif worst_jump >= 15:
                reviews.append(
                    f"audio: {worst_jump:.1f} dB upward jump at "
                    f"{worst_at}s; check it is intended emphasis, "
                    "not an unlevelled segment")
            if peak_db > -1.0 and not clipped:
                reviews.append(
                    f"audio: sample peak {peak_db:.1f} dBFS > -1; "
                    "true peak unmeasured, re-encode can clip")
        if a.ear == "ng":
            fails.append("ear ng")
    elif a.audio is None:
        pendings.append(
            "audio undeclared: declare --audio none|speech|music "
            "(music added later by hand is a new version: re-check)")

    for label, items in (("FAIL", fails), ("PENDING", pendings),
                         ("REVIEW", reviews), ("NOTE", notes)):
        for msg in items:
            print(f"{label}: {msg}")
    verdict = ("FAIL" if fails else "PENDING" if pendings else
               "REVIEW" if reviews else "PASS")
    print(f"verdict: {verdict} fail={len(fails)} "
          f"pending={len(pendings)} review={len(reviews)}")
    return 0 if verdict == "PASS" else 1

if __name__ == "__main__":
    sys.exit(main())

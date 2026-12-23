#!/usr/bin/env python3
"""Close Pass 5 (delivery) against a plan-time spec, from the file itself.

Usage:
  delivery_spec.py finished.mp4 --width 720 --height 1280 --duration 20.93 \
      --fps 30 --caption caption.txt --require-text 全部AI \
      --filename-regex '^\\d+_N1-.*\\.mp4$'

check_acceptance.py (第1弾) answers "is it roughly the size/duration I
asked for". This answers "will the destination accept and display it as
planned": display dimensions after rotation/SAR (coded width/height lie
for rotated files), codec/pix_fmt, fps and VFR suspicion, colour tags,
audio codec/rate/channels, bitrate ceiling and starvation, moov position
(faststart), stream start/duration agreement, filename pattern, and the
caption file's required wording. Every expectation is a plan-time flag;
nothing is inferred from the file and then declared correct.

Verdicts per check: PASS / FAIL (destination rejects or displays wrong) /
REVIEW (plays, but a named risk) / PENDING (planned item not supplied,
e.g. required caption text with no caption file). Exit 1 on any FAIL.
"""
import argparse, json, os, re, struct, subprocess, sys
from fractions import Fraction

def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_format", "-show_streams",
         "-of", "json", path], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)

def rate(s):
    try:
        f = Fraction(s or "0/0")
        return float(f) if f.denominator else 0.0
    except (ValueError, ZeroDivisionError):
        return 0.0

def rotation_of(v):
    for sd in v.get("side_data_list", []):
        if sd.get("side_data_type") == "Display Matrix" and "rotation" in sd:
            return int(round(float(sd["rotation"]))) % 360
    tag = (v.get("tags") or {}).get("rotate")
    return int(tag) % 360 if tag and str(tag).lstrip("-").isdigit() else 0

def moov_before_mdat(path):
    """Top-level MP4 box order; None if not box-structured."""
    try:
        with open(path, "rb") as fh:
            order = []
            while True:
                head = fh.read(8)
                if len(head) < 8:
                    break
                size, kind = struct.unpack(">I4s", head)
                kind = kind.decode("latin1")
                if size == 1:
                    size = struct.unpack(">Q", fh.read(8))[0]
                elif size == 0:
                    break
                order.append(kind)
                if kind in ("moov", "mdat"):
                    return kind == "moov"  # first of the pair decides
                fh.seek(size - 8, 1)
            return None
    except OSError:
        return None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--width", type=int, help="expected DISPLAY width")
    ap.add_argument("--height", type=int, help="expected DISPLAY height")
    ap.add_argument("--duration", type=float)
    ap.add_argument("--duration-tol", type=float, default=0.5)
    ap.add_argument("--fps", type=float, help="expected constant fps")
    ap.add_argument("--fps-tol", type=float, default=0.6)
    ap.add_argument("--video-codecs", default="h264,hevc")
    ap.add_argument("--audio-codecs", default="aac")
    ap.add_argument("--max-video-mbps", type=float, default=25.0)
    ap.add_argument("--max-file-mb", type=float)
    ap.add_argument("--allow-rotation", action="store_true",
                    help="rotation metadata planned (default: bake into pixels)")
    ap.add_argument("--caption", help="caption text file delivered with it")
    ap.add_argument("--require-text", action="append", default=[],
                    help="string the caption must contain (repeatable)")
    ap.add_argument("--filename-regex")
    ap.add_argument("--no-audio", action="store_true",
                    help="silence planned: an audio stream is then REVIEW")
    a = ap.parse_args()

    info = probe(a.file)
    streams, fmt = info.get("streams", []), info.get("format", {})
    videos = [s for s in streams if s["codec_type"] == "video"
              and not (s.get("disposition") or {}).get("attached_pic")]
    audios = [s for s in streams if s["codec_type"] == "audio"]
    checks = []  # (name, verdict, detail)
    def add(name, verdict, detail):
        checks.append((name, verdict, detail))

    name = os.path.basename(a.file)
    if a.filename_regex:
        ok = re.search(a.filename_regex, name) is not None
        add("filename", "PASS" if ok else "FAIL",
            f"{name} vs /{a.filename_regex}/")
    size_mb = os.path.getsize(a.file) / 1e6
    if a.max_file_mb:
        add("file size", "PASS" if size_mb <= a.max_file_mb else "FAIL",
            f"{size_mb:.1f}MB (max {a.max_file_mb})")
    fast = moov_before_mdat(a.file)
    if fast is not None:
        add("moov/faststart", "PASS" if fast else "REVIEW",
            "moov before mdat" if fast else
            "moov after mdat: no progressive start; re-mux with faststart")
    if not videos:
        add("video stream", "FAIL", "none (attached pics do not count)")
        v = {}
    else:
        v = videos[0]
        if len(videos) > 1:
            add("video streams", "REVIEW", f"{len(videos)} video streams")
    if v:
        rot = rotation_of(v)
        sar = rate(v.get("sample_aspect_ratio", "1:1").replace(":", "/")) or 1.0
        dw, dh = round(v["width"] * sar), v["height"]
        if rot in (90, 270):
            dw, dh = dh, dw
        if a.width or a.height:
            ok = (a.width in (None, dw)) and (a.height in (None, dh))
            add("display dimensions", "PASS" if ok else "FAIL",
                f"display {dw}x{dh} (coded {v['width']}x{v['height']}, "
                f"rotation {rot}, SAR {v.get('sample_aspect_ratio')}; "
                f"want {a.width}x{a.height})")
        if rot and not a.allow_rotation:
            add("rotation metadata", "REVIEW",
                f"{rot}deg in display matrix: some pipelines ignore/drop it; "
                "bake orientation into pixels for delivery")
        if abs(sar - 1.0) > 0.01:
            add("square pixels", "REVIEW",
                f"SAR {v.get('sample_aspect_ratio')}: anamorphic; players that "
                "ignore SAR squash the frame")
        codecs = a.video_codecs.split(",")
        add("video codec", "PASS" if v["codec_name"] in codecs else "FAIL",
            f"{v['codec_name']} {v.get('profile','')} (want {'/'.join(codecs)})")
        pix = v.get("pix_fmt", "?")
        add("pixel format", "PASS" if pix == "yuv420p" else "REVIEW",
            f"{pix}" + ("" if pix == "yuv420p" else
                        ": not 8-bit 4:2:0; re-encode may shift colour/compat"))
        if v.get("field_order") not in (None, "progressive", "unknown"):
            add("scan", "REVIEW", f"field_order={v['field_order']} (want progressive)")
        avg, r = rate(v.get("avg_frame_rate")), rate(v.get("r_frame_rate"))
        if a.fps:
            add("fps", "PASS" if abs(avg - a.fps) <= a.fps_tol else "FAIL",
                f"avg {avg:.3f} (want {a.fps}±{a.fps_tol})")
        if r and avg and abs(r - avg) / max(r, avg) > 0.02:
            add("constant frame rate", "REVIEW",
                f"r_frame_rate {r:.3f} vs avg {avg:.3f}: VFR suspected; "
                "editors/caption tools assuming CFR drift — convert to CFR")
        tags = {k: v.get(k, "unknown") for k in
                ("color_range", "color_space", "color_primaries", "color_transfer")}
        unknown = [k for k, val in tags.items() if val in ("unknown", None)]
        if unknown:
            add("colour tags", "REVIEW",
                f"untagged {','.join(unknown)}: each player guesses "
                "(washed-out/crushed risk); tag bt709/tv explicitly")
        elif tags["color_space"] != "bt709" or tags["color_range"] not in ("tv", "mpeg"):
            add("colour tags", "REVIEW",
                f"{tags}: not bt709 limited; confirm the destination expects it")
        else:
            add("colour tags", "PASS", f"{tags}")
        vbr = int(v.get("bit_rate") or 0) / 1e6
        if vbr:
            if vbr > a.max_video_mbps:
                add("video bitrate", "FAIL",
                    f"{vbr:.1f}Mbps > max {a.max_video_mbps}")
            else:
                bpp = vbr * 1e6 / max(dw * dh * (avg or 30), 1)
                add("video bitrate", "REVIEW" if bpp < 0.04 else "PASS",
                    f"{vbr:.2f}Mbps, {bpp:.3f} bits/pixel/frame"
                    + (" (starved: blocking on motion/text)" if bpp < 0.04 else ""))
    dur = float(fmt.get("duration") or 0)
    if a.duration is not None:
        add("duration", "PASS" if abs(dur - a.duration) <= a.duration_tol else "FAIL",
            f"{dur:.3f}s (want {a.duration}±{a.duration_tol})")
    if a.no_audio:
        if audios:
            add("audio stream", "REVIEW", "present but silence was planned")
        else:
            add("audio stream", "PASS", "absent as planned")
    elif not audios:
        add("audio stream", "FAIL", "absent but audio was planned")
    else:
        au = audios[0]
        codecs = a.audio_codecs.split(",")
        add("audio codec", "PASS" if au["codec_name"] in codecs else "FAIL",
            f"{au['codec_name']} (want {'/'.join(codecs)})")
        sr, ch = int(au.get("sample_rate") or 0), au.get("channels") or 0
        add("audio rate/channels",
            "PASS" if 0 < sr <= 48000 and ch in (1, 2) else "REVIEW",
            f"{sr}Hz {ch}ch (destination: <=48kHz, mono/stereo)")
        if v:
            off = abs(float(au.get("start_time") or 0) - float(v.get("start_time") or 0))
            if off > 0.1:
                add("stream start offset", "REVIEW",
                    f"audio/video start differ by {off:.3f}s: lip-sync risk")
            vd, ad = float(v.get("duration") or 0), float(au.get("duration") or 0)
            if vd and ad and abs(vd - ad) > 0.5:
                add("stream durations", "REVIEW",
                    f"video {vd:.2f}s vs audio {ad:.2f}s")
    if a.caption:
        if not os.path.isfile(a.caption):
            add("caption file", "FAIL", f"{a.caption} not found")
        else:
            text = open(a.caption, encoding="utf-8", errors="replace").read()
            if not text.strip():
                add("caption file", "FAIL", f"{a.caption} is empty")
            else:
                missing = [t for t in a.require_text if t not in text]
                add("caption wording", "FAIL" if missing else "PASS",
                    f"{a.caption} {len(text)} chars"
                    + (f"; missing {missing}" if missing else
                       f"; required {a.require_text} present"))
    elif a.require_text:
        add("caption wording", "PENDING",
            f"required {a.require_text} but no --caption file supplied")

    counts = {}
    for nm, verdict, detail in checks:
        counts[verdict] = counts.get(verdict, 0) + 1
        print(f"{verdict:<7} {nm}: {detail}")
    print("summary:", " ".join(f"{k}={counts.get(k,0)}"
          for k in ("PASS", "FAIL", "REVIEW", "PENDING")),
          f"of {len(checks)} [spec width={a.width} height={a.height} "
          f"fps={a.fps} duration={a.duration}]")
    return 1 if counts.get("FAIL") else 0

if __name__ == "__main__":
    sys.exit(main())

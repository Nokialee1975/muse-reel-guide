#!/usr/bin/env python3
"""Acceptance check for delivered loudness (integrated LUFS / true peak).

Usage: loudness_acceptance.py finished.mp4 [--target -14] [--kind speech|music|mixed]
       [--voice-stem voice.wav --music-stem music.wav]
       [--declare-dialogue-music] [--ear ok|ng]

Segment RMS (第5弾) closes absence/dead air per segment and the
jump screen (第13弾) closes sudden steps; neither says how loud
the delivered file plays next to everything else in the feed.
Platforms normalise playback toward a reference (about -14 LUFS
integrated for YouTube/Spotify/Reels-class feeds, -16 podcast,
-23 EBU R128 broadcast) and the rule is one-way: louder is turned
down, quieter is NOT turned up. So the acceptance band is
asymmetric -- a file 6 LU hot merely wastes its peaks, a file
6 LU quiet plays weak forever. Measure the delivered file itself
(lossy encode moves true peak), with ffmpeg loudnorm's measure
pass (input_i / input_tp / input_lra are the measurements;
output_* are predictions for a file that was never written).

- Integrated vs --target (default -14, declare another in the
  plan): within +-1 LU PASS; 1..3 LU hot REVIEW (turned down,
  dynamics spent for nothing); >3 LU hot FAIL as a plan miss
  (limiting bought loudness the platform discards); 1..2 LU
  quiet REVIEW; >2 LU quiet FAIL (nothing downstream fixes it).
  Silence / no audio stream where audio is declared is FAIL;
  undeclared audio expectation is PENDING.
- True peak: >-1.0 dBTP FAIL (inter-sample peaks clip on lossy
  re-encode even when the sample meter never hit 0); -1.5..-1.0
  REVIEW (thin margin for AAC/Opus overshoot); <=-1.5 PASS.
  Sample peak is not a substitute and is not reported as one.
- Fix arithmetic is printed, not guessed: gain = target - I.
  If TP + gain <= -1.0 a single linear gain reaches target
  (two-pass loudnorm linear=true, then re-measure the result);
  otherwise reaching target needs limiting/dynamic processing,
  which is a mix decision, not a volume knob -- REVIEW note.
  One-pass loudnorm is dynamic and also leaks 192 kHz into the
  output; never accept its output_* numbers as the measurement.
- LRA (EBU Tech 3342, 3 s short-term, P95-P10): speech/mixed
  over 12 LU REVIEW (quiet lines lost on a phone / in transit,
  viewers ride the volume), over 18 LU FAIL for speech kind.
  Under 60 s LRA is statistically thin (EBU short-form guidance
  drops it as an acceptance measure): report as NOTE only.
  PLR = TP - I under 6 LU REVIEW: heavily limited, loudness was
  bought by flattening; check the ear before shipping.
- Dialogue vs music balance cannot be read out of a finished
  mix. With --voice-stem and --music-stem (the stems as mixed,
  same timeline) the gap is measured: music 12..18 LU under
  voice PASS, 8..12 or 18..25 REVIEW, under 8 FAIL (masking:
  consonants 1-4 kHz buried), over 25 REVIEW (bed inaudible,
  why is it there). --declare-dialogue-music without stems is
  PENDING, never inferred from integrated loudness -- a loud
  bed raises integrated while the voice feels quieter.
- Numbers cannot hear masking, pumping or a buried first word:
  --ear ok (phone speaker, normal volume, whole file) required
  for PASS; missing PENDING, ng FAIL.

Exit 0 = PASS (NOTEs allowed), 1 = any FAIL/REVIEW/PENDING,
2 = input error.
"""
import argparse
import json
import math
import re
import subprocess
import sys


def measure(path):
    """Return dict(input_i, input_tp, input_lra, duration) or None."""
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type:format=duration", "-of", "json", path],
        capture_output=True, text=True)
    if probe.returncode != 0:
        return None
    try:
        info = json.loads(probe.stdout)
    except json.JSONDecodeError:
        return None
    has_audio = any(s.get("codec_type") == "audio"
                    for s in info.get("streams", []))
    duration = float(info.get("format", {}).get("duration") or 0)
    if not has_audio:
        return {"has_audio": False, "duration": duration}
    run = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", path, "-vn", "-af",
         "loudnorm=I=-14:TP=-1:LRA=11:print_format=json",
         "-f", "null", "-"],
        capture_output=True, text=True)
    blocks = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", run.stderr, re.S)
    if not blocks:
        return None
    data = json.loads(blocks[-1])
    def num(key):
        v = float(data[key])
        return v
    return {"has_audio": True, "duration": duration,
            "i": num("input_i"), "tp": num("input_tp"),
            "lra": num("input_lra")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--target", type=float, default=-14.0)
    ap.add_argument("--kind", choices=["speech", "music", "mixed"],
                    default="mixed")
    ap.add_argument("--voice-stem")
    ap.add_argument("--music-stem")
    ap.add_argument("--declare-dialogue-music", action="store_true")
    ap.add_argument("--declare-audio", action="store_true",
                    help="plan says this delivery has audio")
    ap.add_argument("--ear", choices=["ok", "ng"])
    args = ap.parse_args()

    m = measure(args.file)
    if m is None:
        print(f"ERROR cannot measure {args.file} (missing/corrupt?)")
        return 2

    rows = []  # (verdict, label, detail)

    if not m["has_audio"]:
        if args.declare_audio or args.declare_dialogue_music:
            rows.append(("FAIL", "audio", "declared but no audio stream"))
        else:
            rows.append(("PENDING", "audio",
                         "no audio stream and none declared; "
                         "declare --declare-audio or accept silent"))
        return report(rows)

    i, tp, lra, dur = m["i"], m["tp"], m["lra"], m["duration"]
    if not math.isfinite(i):
        rows.append(("FAIL", "integrated",
                     "silence (integrated -inf); nothing to normalise"))
        return report(rows)

    delta = i - args.target
    if abs(delta) <= 1.0:
        rows.append(("PASS", "integrated",
                     f"{i:.1f} LUFS vs target {args.target:.1f} "
                     f"({delta:+.1f} LU)"))
    elif delta > 3.0:
        rows.append(("FAIL", "integrated",
                     f"{i:.1f} LUFS is {delta:+.1f} LU over target "
                     f"{args.target:.1f}: platform turns it down, "
                     "limiting was spent for nothing"))
    elif delta > 1.0:
        rows.append(("REVIEW", "integrated",
                     f"{i:.1f} LUFS is {delta:+.1f} LU over target "
                     f"{args.target:.1f}: turned down on playback"))
    elif delta < -2.0:
        rows.append(("FAIL", "integrated",
                     f"{i:.1f} LUFS is {delta:+.1f} LU under target "
                     f"{args.target:.1f}: quieter is not turned up, "
                     "plays weak next to the feed"))
    else:
        rows.append(("REVIEW", "integrated",
                     f"{i:.1f} LUFS is {delta:+.1f} LU under target "
                     f"{args.target:.1f}"))

    if tp > -1.0:
        rows.append(("FAIL", "true-peak",
                     f"{tp:.1f} dBTP > -1.0: inter-sample peaks clip "
                     "on lossy re-encode"))
    elif tp > -1.5:
        rows.append(("REVIEW", "true-peak",
                     f"{tp:.1f} dBTP: thin margin for AAC/Opus overshoot"))
    else:
        rows.append(("PASS", "true-peak", f"{tp:.1f} dBTP"))

    gain = args.target - i
    if abs(gain) > 1.0:
        if tp + gain <= -1.0:
            rows.append(("NOTE", "fix",
                         f"linear gain {gain:+.1f} dB reaches target "
                         f"(TP would be {tp + gain:.1f} dBTP); two-pass "
                         "loudnorm linear=true, then re-measure"))
        else:
            rows.append(("REVIEW", "fix",
                         f"gain {gain:+.1f} dB would put TP at "
                         f"{tp + gain:.1f} dBTP: reaching target needs "
                         "limiting/dynamic processing, a mix decision"))

    if dur < 60:
        rows.append(("NOTE", "lra",
                     f"LRA {lra:.1f} LU on {dur:.0f}s: too short to "
                     "accept/reject on (EBU short-form drops LRA)"))
    elif args.kind in ("speech", "mixed") and lra > 18:
        rows.append(("FAIL" if args.kind == "speech" else "REVIEW",
                     "lra", f"LRA {lra:.1f} LU: quiet lines lost on "
                     "phone/transit, viewers ride the volume"))
    elif args.kind in ("speech", "mixed") and lra > 12:
        rows.append(("REVIEW", "lra",
                     f"LRA {lra:.1f} LU is wide for {args.kind}"))
    else:
        rows.append(("PASS", "lra", f"LRA {lra:.1f} LU ({dur:.0f}s)"))

    plr = tp - i
    if plr < 6:
        rows.append(("REVIEW", "plr",
                     f"PLR {plr:.1f} LU: heavily limited, loudness "
                     "bought by flattening"))
    else:
        rows.append(("NOTE", "plr", f"PLR {plr:.1f} LU"))

    if args.voice_stem or args.music_stem:
        if not (args.voice_stem and args.music_stem):
            rows.append(("PENDING", "balance",
                         "only one stem given; gap needs both"))
        else:
            v, mu = measure(args.voice_stem), measure(args.music_stem)
            if not v or not mu or not v.get("has_audio") \
                    or not mu.get("has_audio") \
                    or not math.isfinite(v["i"]) \
                    or not math.isfinite(mu["i"]):
                print("ERROR cannot measure stems")
                return 2
            gap = v["i"] - mu["i"]
            detail = (f"voice {v['i']:.1f} LUFS, music {mu['i']:.1f} "
                      f"LUFS, gap {gap:.1f} LU")
            if gap < 8:
                rows.append(("FAIL", "balance",
                             detail + ": bed masks consonants (1-4 kHz)"))
            elif 12 <= gap <= 18:
                rows.append(("PASS", "balance", detail))
            elif gap > 25:
                rows.append(("REVIEW", "balance",
                             detail + ": bed inaudible, why is it there"))
            else:
                rows.append(("REVIEW", "balance",
                             detail + ": outside 12-18 LU under voice"))
    elif args.declare_dialogue_music:
        rows.append(("PENDING", "balance",
                     "dialogue+music declared but no stems: balance "
                     "cannot be read out of the finished mix"))

    if args.ear == "ng":
        rows.append(("FAIL", "ear", "human listen ng"))
    elif args.ear == "ok":
        rows.append(("PASS", "ear", "phone-speaker listen ok"))
    else:
        rows.append(("PENDING", "ear",
                     "no --ear ok: masking/pumping/buried words "
                     "are not in the numbers"))

    return report(rows)


def report(rows):
    counts = {}
    for verdict, label, detail in rows:
        counts[verdict] = counts.get(verdict, 0) + 1
        print(f"{verdict:7s} {label}: {detail}")
    summary = " ".join(f"{k}={counts[k]}" for k in
                       ("PASS", "REVIEW", "PENDING", "FAIL", "NOTE")
                       if k in counts)
    print(summary)
    bad = any(v in counts for v in ("FAIL", "REVIEW", "PENDING"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Close per-cue subtitle/telop acceptance items with measured timing/text.

Plan-time list (CSV): cue,start,end,text,speech_start,speech_end,eye,bbox
  text         = cue text; use | for an explicit line break
  speech_start/end = measured speech window for this cue (blank = unknown)
  eye          = ok | ng | (blank = placement/face-cover not looked at)
  bbox         = x,y,w,h as frame fractions 0-1 (blank = not measured)

Numbers close readability arithmetic (lines, weighted chars/line,
chars/sec, duration, gap, sync offset, safe-area box); they cannot
close "does it cover the face / is the break natural / is the wording
right". So a cue with no bbox and no eye check is PENDING, and a cue
with no speech window is PENDING on sync, however clean its text is
(same shape as face def4 + eye, audio level + ear). Eye ng is FAIL.

Defaults are the Netflix Japanese subtitle figures (13 full-width
chars/line, 4 chars/sec, 0.5 s minimum, 7 s maximum, 2 lines) as a
stated starting point, NOT a telop standard: punchy telop / meaning-
chunk telop plans must override them in the plan (e.g. --max-lines 3
--max-cps 8) and record the override beside the verdicts. Never
shrink the type to fit a line; split the cue or extend it into the
pause after the speech instead.

Weighted chars: full/wide = 1, half-width (incl. space) = 0.5, so a
code-point count does not misjudge Japanese mixed with Latin/digits.

Verdicts: PASS / FAIL / REVIEW / PENDING (FAIL > PENDING > REVIEW).
Exit 1 if any FAIL, 2 on usage error, else 0.
"""
import argparse, csv, sys, unicodedata

def weighted(s):
    return sum(1.0 if unicodedata.east_asian_width(c) in "WF" else 0.5
               for c in s)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cues_csv")
    ap.add_argument("--max-lines", type=int, default=2)
    ap.add_argument("--max-chars-per-line", type=float, default=13)
    ap.add_argument("--max-cps", type=float, default=4.0)
    ap.add_argument("--min-duration", type=float, default=0.5)
    ap.add_argument("--max-duration", type=float, default=7.0)
    ap.add_argument("--fps", type=float, default=24.0)
    ap.add_argument("--sync-tolerance", type=float, default=0.5)
    ap.add_argument("--safe-bottom", type=float, default=0.78,
                    help="bbox bottom past this frame fraction = platform UI zone (vertical)")
    a = ap.parse_args()
    rows = list(csv.DictReader(open(a.cues_csv, newline="")))
    counts, prev_end = {}, None
    for i, r in enumerate(rows):
        start, end = float(r["start"]), float(r["end"])
        text = (r.get("text") or "").strip()
        eye = (r.get("eye") or "").strip()
        issues = []  # (severity, note)
        dur = end - start
        lines = text.split("|") if text else []
        chars = weighted(text.replace("|", ""))
        cps = chars / dur if dur > 0 else float("inf")
        if not text:
            issues.append(("FAIL", "empty cue text"))
        if dur <= 0:
            issues.append(("FAIL", "end <= start"))
        elif dur < a.min_duration:
            issues.append(("FAIL", f"duration {dur:.2f}s < {a.min_duration}s: flicker, unreadable"))
        elif dur < 5 / 6:
            issues.append(("REVIEW", f"duration {dur:.2f}s under general 5/6s minimum"))
        if dur > a.max_duration:
            issues.append(("REVIEW", f"duration {dur:.2f}s > {a.max_duration}s: stuck, viewers re-read; split at a pause"))
        if len(lines) > a.max_lines:
            issues.append(("FAIL", f"{len(lines)} lines > plan max {a.max_lines}: covers subject"))
        for ln in lines:
            w = weighted(ln)
            if w > a.max_chars_per_line:
                issues.append(("FAIL", f"line {w:.1f} weighted chars > {a.max_chars_per_line}: split, do not shrink type"))
        if dur > 0 and cps > a.max_cps * 1.5:
            issues.append(("FAIL", f"reading speed {cps:.1f} cps >> {a.max_cps}: split or extend into pause"))
        elif dur > 0 and cps > a.max_cps:
            issues.append(("REVIEW", f"reading speed {cps:.1f} cps > {a.max_cps}: split or extend into pause"))
        if prev_end is not None:
            gap = start - prev_end
            if gap < 0:
                issues.append(("FAIL", f"overlaps previous cue by {-gap:.2f}s"))
            elif 0 < gap < 2 / a.fps:
                issues.append(("REVIEW", f"gap {gap:.3f}s < 2 frames: reads as flash; chain to 2 frames or >=0.5s"))
        prev_end = end
        ss, se = (r.get("speech_start") or "").strip(), (r.get("speech_end") or "").strip()
        sync = "sync=n/a"
        if ss and se:
            off_in, off_out = start - float(ss), end - float(se)
            sync = f"sync_in={off_in:+.2f}s sync_out={off_out:+.2f}s"
            if off_in < -a.sync_tolerance:
                issues.append(("REVIEW", "cue appears well before speech: spoils the line"))
            if off_in > a.sync_tolerance:
                issues.append(("REVIEW" if off_in <= 1.0 else "FAIL",
                               "cue appears late after speech starts"))
            if off_out < -a.sync_tolerance:
                issues.append(("REVIEW", "cue vanishes while speech continues"))
        else:
            issues.append(("PENDING", "no measured speech window: sync unverified"))
        bbox = (r.get("bbox") or "").strip()
        if bbox:
            x, y, w, h = (float(v) for v in bbox.split(","))
            if x < 0 or y < 0 or x + w > 1 or y + h > 1:
                issues.append(("FAIL", "bbox outside frame"))
            elif x < 0.05 or x + w > 0.95 or y < 0.05:
                issues.append(("REVIEW", "bbox near frame edge: check safe width / status bar"))
            if y + h > a.safe_bottom:
                issues.append(("REVIEW", f"bbox bottom {y+h:.2f} in platform UI zone (>{a.safe_bottom})"))
        if eye not in ("ok", "ng"):
            issues.append(("PENDING", "no eye check: face/mouth cover and break naturalness unverified (bbox alone cannot close them)"))
        if eye == "ng":
            issues.append(("FAIL", "eye check ng (covers face/mouth/text or unnatural break), numbers do not override"))
        sev = [s for s, _ in issues]
        verdict = ("FAIL" if "FAIL" in sev else "PENDING" if "PENDING" in sev
                   else "REVIEW" if "REVIEW" in sev else "PASS")
        counts[verdict] = counts.get(verdict, 0) + 1
        print(f"{r['cue']:>8} {start:6.2f}-{end:6.2f} {verdict:<7} "
              f"dur={dur:.2f}s lines={len(lines)} chars={chars:.1f} cps={cps:.1f} {sync}"
              + ("" if not issues else "  " + "; ".join(n for _, n in issues)))
    print("summary:", " ".join(f"{k}={counts.get(k,0)}"
          for k in ("PASS", "FAIL", "REVIEW", "PENDING")), f"of {len(rows)}",
          f"[limits lines<={a.max_lines} chars/line<={a.max_chars_per_line} cps<={a.max_cps}]")
    return 1 if counts.get("FAIL") else 0

if __name__ == "__main__":
    sys.exit(main())

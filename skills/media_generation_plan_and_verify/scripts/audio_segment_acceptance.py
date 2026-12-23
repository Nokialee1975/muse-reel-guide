#!/usr/bin/env python3
"""Close per-segment audio acceptance items with measured levels.

Plan-time list (CSV): segment,start,end,expect,ear
  expect = speech | music | silence
  ear    = ok | ng | (blank = not listened yet)

RMS/peak can prove presence vs dead air; they cannot tell speech from
music, nor good speech from the wrong line. So a speech/music segment
with no ear check is PENDING, never PASS on numbers alone (same shape
as face def4 + eye). Silence is the reverse: numbers can close it,
because the promise was absence.

Thresholds are starting points, not constants of nature: a silence
threshold must clear the noise peaks of the actual file. Record the
measured RMS/peak beside every verdict so the threshold can be argued.
Edges are guarded (--guard seconds trimmed each side) so a transition
bleed does not fail a segment for its neighbour's sound.

Verdicts: PASS / FAIL / REVIEW / PENDING. Exit 1 if any FAIL,
2 on usage/decode error, else 0.
"""
import argparse, csv, math, struct, subprocess, sys

SR = 16000
WIN = int(SR * 0.05)  # 50 ms windows for active ratio / quiet runs

def decode(path):
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-vn",
           "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"]
    p = subprocess.run(cmd, capture_output=True)
    if p.returncode != 0 or not p.stdout:
        sys.exit(f"decode failed (no audio stream?): {path}\n"
                 + p.stderr.decode(errors="replace")[:500])
    n = len(p.stdout) // 2
    return struct.unpack(f"<{n}h", p.stdout[: n * 2])

def measure(samples, start, end, active_db):
    seg = samples[int(start * SR): int(end * SR)]
    if not seg:
        return None
    peak = max(abs(s) for s in seg) / 32768.0
    rms = math.sqrt(sum(s * s for s in seg) / len(seg)) / 32768.0
    db = lambda x: 20 * math.log10(x) if x > 0 else -999.0
    wins = [seg[i:i + WIN] for i in range(0, len(seg) - WIN + 1, WIN)] or [seg]
    active, quiet_run, longest = 0, 0.0, 0.0
    for w in wins:
        wrms = math.sqrt(sum(s * s for s in w) / len(w)) / 32768.0
        if db(wrms) > active_db:
            active += 1; quiet_run = 0.0
        else:
            quiet_run += len(w) / SR; longest = max(longest, quiet_run)
    return dict(rms_db=db(rms), peak_db=db(peak),
                active_ratio=active / len(wins), longest_quiet=longest)

def judge(expect, ear, m, a):
    if m is None:
        return "PENDING", "no samples in window (outside file?)"
    if ear == "ng":
        return "FAIL", "ear check ng, numbers do not override"
    if expect == "silence":
        if m["rms_db"] > a.silence_fail_db or m["active_ratio"] > 0.20:
            return "FAIL", "sound where silence was planned"
        if m["rms_db"] > a.silence_pass_db or m["peak_db"] > -40:
            return "REVIEW", "not clean silence: check noise floor / bleed"
        return "PASS", "absence measured"
    # speech / music: presence first, identity by ear
    if m["rms_db"] <= a.silence_pass_db or m["active_ratio"] < 0.10:
        return "FAIL", "dead air where sound was planned"
    if ear != "ok":
        return "PENDING", "level present, but speech-vs-music / right line needs an ear check"
    if m["rms_db"] < a.quiet_review_db or m["active_ratio"] < 0.40:
        return "REVIEW", "present but quiet/sparse: check audibility"
    if m["peak_db"] > -1.0:
        return "REVIEW", "peak above -1 dBFS: true-peak/clipping risk, re-measure encoded file"
    return "PASS", "level + ear agree"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("media"); ap.add_argument("segments_csv")
    ap.add_argument("--guard", type=float, default=0.10)
    ap.add_argument("--active-db", type=float, default=-45.0)
    ap.add_argument("--silence-pass-db", type=float, default=-50.0)
    ap.add_argument("--silence-fail-db", type=float, default=-40.0)
    ap.add_argument("--quiet-review-db", type=float, default=-35.0)
    a = ap.parse_args()
    samples = decode(a.media)
    dur = len(samples) / SR
    rows = list(csv.DictReader(open(a.segments_csv, newline="")))
    counts, prev_end = {}, None
    for r in rows:
        start, end = float(r["start"]), float(r["end"])
        expect, ear = r["expect"].strip(), (r.get("ear") or "").strip()
        notes = []
        if prev_end is not None and start < prev_end:
            notes.append("overlaps previous segment")
        if end > dur + 0.05:
            notes.append(f"ends past file duration {dur:.2f}s")
        prev_end = end
        gs, ge = start + a.guard, end - a.guard
        if ge - gs < 0.10:
            verdict, why = "PENDING", "too short after guard trim to measure"
            m = measure(samples, start, end, a.active_db)
        else:
            m = measure(samples, gs, ge, a.active_db)
            verdict, why = judge(expect, ear, m, a)
        if notes and verdict == "PASS":
            verdict = "REVIEW"
        counts[verdict] = counts.get(verdict, 0) + 1
        fmt = lambda x: "-inf" if x < -120 else f"{x:.1f}"
        meas = ("rms=n/a" if m is None else
                f"rms={fmt(m['rms_db'])}dB peak={fmt(m['peak_db'])}dB "
                f"active={m['active_ratio']:.2f} quiet_run={m['longest_quiet']:.2f}s")
        print(f"{r['segment']:>8} {start:6.2f}-{end:6.2f} {expect:<7} "
              f"{verdict:<7} {meas}  {why}" + (f" [{'; '.join(notes)}]" if notes else ""))
    print("summary:", " ".join(f"{k}={counts.get(k,0)}"
          for k in ("PASS", "FAIL", "REVIEW", "PENDING")), f"of {len(rows)}")
    return 1 if counts.get("FAIL") else 0

if __name__ == "__main__":
    sys.exit(main())

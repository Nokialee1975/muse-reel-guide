#!/usr/bin/env python3
"""Per-cut face stability close-out for video (media 第4弾, 2026-12-22).

Extends face_acceptance.py (one still/set) to time: identity drift
inside a cut and 別人化 between cuts. Input CSV, one row per sampled
frame:

  cut,position,t_sec,diff,eye,anchor
  S1,start,0.2,0.081,似てるかわいい,master
  S1,mid,2.5,0.064,,master
  S1,end,4.8,0.057,,master

  position: start / mid / end (extra sampled frames may repeat a label)
  diff:     def4 diff for that frame (never mix def3); empty = face
            not detected / not measurable on that frame
  eye:      2-axis judgement for the cut (any one row may carry it)
  anchor:   what the cut was generated from: master / cell /
            previous_cut / other

Per-cut verdicts (eye is final, as in 第2弾):
  FAIL    eye ダメ, whatever the numbers say.
  PENDING fewer than start+mid+end samples, a sample with no diff
          (unmeasured is not passed), or no eye judgement yet.
  REVIEW  any diff <= 0, eye 似てない系, start->end drop >= 0.10 or
          within-cut range >= 0.15 (drift signals, not identity
          thresholds), or anchor=previous_cut (copy-of-copy drift:
          regenerate from the master/cell, not from the last cut).
  PASS    start/mid/end all measured, all diff > 0, no drift signal,
          eye 似てる系.

The worst sampled frame governs, never the mean: a mean hides the
end-of-cut frame that already became someone else. Thresholds are
configurable review triggers (--drop, --range), not pass/fail lines.

Usage: cut_face_stability.py frames.csv [--drop 0.10] [--range 0.15]
Exits 1 if any FAIL, 2 if any REVIEW/PENDING and no FAIL, else 0.
"""
import argparse
import csv
import sys
from collections import OrderedDict

EYE_PASS = {"似てる最高", "似てるかわいい", "似てる許容範囲"}
EYE_REVIEW = {"似てないけど可愛い", "似てない許容範囲"}


def judge(rows, drop_thr, range_thr):
    reasons = []
    eye = next((r["eye"].strip() for r in rows if r.get("eye", "").strip()), "")
    anchors = {r.get("anchor", "").strip() for r in rows if r.get("anchor", "").strip()}
    positions = [r.get("position", "").strip() for r in rows]
    diffs = []
    unmeasured = 0
    for r in rows:
        d = (r.get("diff") or "").strip()
        if d:
            diffs.append((r.get("position", "").strip(), float(d)))
        else:
            unmeasured += 1

    if eye == "ダメ":
        return "FAIL", eye, diffs, ["eye says ダメ (eye is final)"]

    verdict = "PASS"
    for need in ("start", "mid", "end"):
        if need not in positions:
            verdict = "PENDING"
            reasons.append(f"missing {need} sample")
    if unmeasured:
        verdict = "PENDING"
        reasons.append(f"{unmeasured} sample(s) unmeasured (no face/diff); "
                       "unmeasured is not passed, judge by eye or resample")
    if not eye:
        verdict = "PENDING"
        reasons.append("no eye judgement yet")

    if diffs:
        vals = [d for _, d in diffs]
        if min(vals) <= 0:
            reasons.append(f"worst frame diff {min(vals):+.3f} <= 0")
            if verdict == "PASS":
                verdict = "REVIEW"
        rng = max(vals) - min(vals)
        if rng >= range_thr:
            reasons.append(f"within-cut range {rng:.3f} >= {range_thr} (drift signal)")
            if verdict == "PASS":
                verdict = "REVIEW"
        start = [d for p, d in diffs if p == "start"]
        end = [d for p, d in diffs if p == "end"]
        if start and end:
            drop = start[0] - end[-1]
            if drop >= drop_thr:
                reasons.append(f"start->end drop {drop:.3f} >= {drop_thr} (drift signal)")
                if verdict == "PASS":
                    verdict = "REVIEW"
    if "previous_cut" in anchors:
        reasons.append("anchor=previous_cut: copy-of-copy drift risk; "
                       "regenerate from master/cell")
        if verdict == "PASS":
            verdict = "REVIEW"
    if eye in EYE_REVIEW:
        reasons.append("eye: not identity (cute/acceptable is not a pass)")
        if verdict == "PASS":
            verdict = "REVIEW"
    elif eye and eye not in EYE_PASS:
        reasons.append(f"unknown eye label {eye!r}")
        if verdict == "PASS":
            verdict = "REVIEW"
    return verdict, eye, diffs, reasons


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--drop", type=float, default=0.10)
    ap.add_argument("--range", type=float, default=0.15, dest="rng")
    a = ap.parse_args()

    cuts = OrderedDict()
    with open(a.csv, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            cuts.setdefault(row["cut"], []).append(row)

    counts = {"PASS": 0, "REVIEW": 0, "FAIL": 0, "PENDING": 0}
    for cut, rows in cuts.items():
        verdict, eye, diffs, reasons = judge(rows, a.drop, a.rng)
        counts[verdict] += 1
        vals = [d for _, d in diffs]
        stats = (f"n={len(rows)} measured={len(vals)} "
                 f"min={min(vals):+.3f} max={max(vals):+.3f} "
                 f"range={max(vals) - min(vals):.3f}") if vals else f"n={len(rows)} measured=0"
        print(f"{verdict} {cut} {stats} eye={eye or '-'}"
              + ((" -- " + "; ".join(reasons)) if reasons else ""))
    print("summary:", " ".join(f"{k}={n}" for k, n in counts.items()),
          f"cuts={len(cuts)}")
    sys.exit(1 if counts["FAIL"] else 2 if counts["REVIEW"] or counts["PENDING"] else 0)


if __name__ == "__main__":
    main()

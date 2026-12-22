#!/usr/bin/env python3
"""Close the face/identity acceptance item from def4 + eye judgement (第2弾).

Input CSV columns: id,series,best,diff,eye
  best/diff: def4 measurement (never mix def3 numbers in).
             diff > 0 means the own series wins; diff <= 0 it does not.
  eye:       似てる最高 / 似てるかわいい / 似てる許容範囲 /
             似てないけど可愛い / 似てない許容範囲 / ダメ
             (the 2-axis judgement; the eye is final)

Verdicts:
  PASS    eye says 似てる and diff > 0 -- number and eye agree.
  REVIEW  eye and number diverge, or 似てないけど可愛い (cute is not
          identity). Report both; the eye decides, never auto-pass.
  FAIL    eye says ダメ, whatever the number says.
  PENDING no eye judgement yet -- measurement alone never passes a face.

Usage: face_acceptance.py measurements.csv
Exits 1 if any FAIL, 2 if any REVIEW/PENDING and no FAIL, else 0.
"""
import argparse
import csv
import sys

EYE_PASS = {"似てる最高", "似てるかわいい", "似てる許容範囲"}
EYE_REVIEW = {"似てないけど可愛い", "似てない許容範囲"}


def verdict(diff, eye):
    eye = (eye or "").strip()
    if not eye:
        return "PENDING", "no eye judgement; measurement alone cannot pass"
    if eye == "ダメ":
        return "FAIL", "eye says ダメ (eye is final, diff ignored)"
    if eye in EYE_REVIEW:
        return "REVIEW", "not identity by eye; cute/acceptable is not a pass"
    if eye in EYE_PASS:
        if diff is not None and diff > 0:
            return "PASS", "eye and def4 diff agree"
        return "REVIEW", "divergence: eye OK but diff <= 0; eye decides"
    return "REVIEW", f"unknown eye label {eye!r}; check the 2-axis labels"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    a = ap.parse_args()
    counts = {"PASS": 0, "REVIEW": 0, "FAIL": 0, "PENDING": 0}
    with open(a.csv, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            diff = float(row["diff"]) if row.get("diff") else None
            v, why = verdict(diff, row.get("eye"))
            counts[v] += 1
            print(f"{v} {row['id']} series={row.get('series','?')} "
                  f"best={row.get('best','?')} diff={row.get('diff','?')} "
                  f"eye={row.get('eye','') or '-'} -- {why}")
    print("summary:", " ".join(f"{k}={n}" for k, n in counts.items()))
    sys.exit(1 if counts["FAIL"] else 2 if counts["REVIEW"] or counts["PENDING"] else 0)


if __name__ == "__main__":
    main()

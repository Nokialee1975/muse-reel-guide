#!/usr/bin/env python3
"""Defect-log regression acceptance: past defects must not recur silently.

Input CSV columns:
  defect,area,severity,seen,check,check_kind,result,checked_version,clear_streak,waiver_reason,status
severity: critical|major|minor. seen: times observed (>=1).
check: the regression acceptance item that would catch recurrence (empty = none).
check_kind: measured|eye|both.
result: clear|recurred|pending|waived (empty = pending).
checked_version: version the clear evidence was earned on.
clear_streak: consecutive versions clear (default 1 when clear).
status: active|retired (retired needs waiver_reason as retirement reason).

Verdicts: PASS / REVIEW / PENDING / FAIL per defect.
Exit 0 = all PASS, 1 = any REVIEW/PENDING/FAIL or hotspot, 2 = input error.
"""
import argparse, csv, sys
from collections import Counter

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--current-version", default="")
    a = ap.parse_args()
    with open(a.csv, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        print("INPUT ERROR: no rows"); return 2
    seen_ids = set(); counts = Counter(); areas = Counter(); hotspot_review = 0
    for r in rows:
        d = (r.get("defect") or "").strip()
        if not d or d in seen_ids:
            print(f"INPUT ERROR: duplicate/empty defect id {d!r}"); return 2
        seen_ids.add(d)
        area = (r.get("area") or "?").strip() or "?"
        sev = (r.get("severity") or "").strip().lower()
        if sev not in ("critical", "major", "minor"):
            print(f"INPUT ERROR: {d} severity {sev!r}"); return 2
        try:
            seen = int(r.get("seen") or 1)
            streak = int(r.get("clear_streak") or (1 if (r.get("result") or "").strip().lower() == "clear" else 0))
        except ValueError:
            print(f"INPUT ERROR: {d} seen/clear_streak not int"); return 2
        if seen < 1:
            print(f"INPUT ERROR: {d} seen<1"); return 2
        check = (r.get("check") or "").strip()
        kind = (r.get("check_kind") or "").strip().lower()
        result = (r.get("result") or "").strip().lower() or "pending"
        if result not in ("clear", "recurred", "pending", "waived"):
            print(f"INPUT ERROR: {d} result {result!r}"); return 2
        status = (r.get("status") or "active").strip().lower()
        waiver = (r.get("waiver_reason") or "").strip()
        checked = (r.get("checked_version") or "").strip()
        notes = []
        if status == "retired":
            if result == "recurred":
                verdict = "FAIL"; notes.append("retired defect recurred")
            elif not waiver:
                verdict = "REVIEW"; notes.append("retired without reason")
            else:
                verdict = "RETIRED"; notes.append(f"retired: {waiver}")
            counts[verdict] += 1
            print(f"{verdict:7} {d} [{area}/{sev} x{seen}] " + "; ".join(notes))
            continue
        areas[area] += 1
        if result == "recurred":
            verdict = "FAIL"; notes.append("RECURRED in current version")
        elif not check:
            # No regression item: a closed ticket, not a check.
            verdict = "FAIL" if (sev in ("critical", "major") or seen >= 2) else "REVIEW"
            notes.append("no regression check item (uncovered)")
        elif result == "waived":
            verdict = "REVIEW"
            notes.append("waived" + (f": {waiver}" if waiver else " without reason")
                         + ("; critical waiver never passes silently" if sev == "critical" else ""))
        elif result == "pending":
            verdict = "PENDING"; notes.append(f"check not run on current version: {check}")
        else:  # clear
            if a.current_version and checked != a.current_version:
                verdict = "PENDING"
                notes.append(f"clear evidence is for {checked or 'unknown version'}, "
                             f"not {a.current_version} (confirmation != regression)")
            elif seen >= 3 and streak < 2:
                verdict = "REVIEW"
                notes.append(f"repeat offender x{seen}: one clear is provisional, need streak>=2 (now {streak})")
            elif kind not in ("measured", "eye", "both"):
                verdict = "REVIEW"; notes.append("check_kind undeclared (measured/eye/both)")
            else:
                verdict = "PASS"; notes.append(f"clear via {check} ({kind}, streak {streak})")
        counts[verdict] += 1
        print(f"{verdict:7} {d} [{area}/{sev} x{seen}] " + "; ".join(notes))
    total_active = sum(areas.values())
    for area, n in areas.most_common():
        if n >= 3 or (total_active >= 5 and n / total_active >= 0.4):
            hotspot_review += 1
            print(f"HOTSPOT {area}: {n}/{total_active} active defects "
                  f"({n/total_active:.0%}) - defect clustering: check neighbours of the fix, not only the ticket")
    print("SUMMARY " + " ".join(f"{k}={counts[k]}" for k in
          ("PASS", "REVIEW", "PENDING", "FAIL", "RETIRED") if counts[k])
          + (f" HOTSPOT={hotspot_review}" if hotspot_review else ""))
    bad = counts["FAIL"] + counts["PENDING"] + counts["REVIEW"] + hotspot_review
    return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main())

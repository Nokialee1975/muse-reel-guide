#!/usr/bin/env python3
"""Plan version diff: which acceptance verdicts survive a plan change?

Usage:
  plan_version_diff.py plan_old.csv plan_new.csv acceptance.csv

Plan CSV columns: key,value[,class]
  class = behavior (default) | wording   (wording = words changed,
          behaviour claimed unchanged; still needs a human confirm)
Acceptance CSV columns: item,depends_on,verdict[,note]
  depends_on = ';'-separated plan keys, or '*' for the whole plan.
  verdict    = PASS | FAIL | REVIEW | PENDING | RETIRED

A PASS is evidence against the plan version it was earned under.
When the plan changes, a verdict carries over only if every plan key
it depends on is unchanged (content, not timestamp). Changed,
added or removed dependencies make it STALE (re-verify); a
wording-only change makes it REVIEW (a human confirms the
clarification really changes no behaviour); an item with no
declared dependencies, or a dependency on a key in neither plan,
is REVIEW -- untraced evidence cannot be carried by default.
Non-PASS verdicts stay OPEN: a plan change never launders an open
item into a pass. A changed plan key no item depends on is an
uncovered change (REVIEW): the change has no acceptance item.
RETIRED items are history, excluded from the count.

Exit 0 = every live item CARRY and no uncovered change.
Exit 1 = something STALE / REVIEW / OPEN. Exit 2 = bad input.
"""
import csv
import hashlib
import sys


def read_plan(path):
    plan = {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            key = (row.get("key") or "").strip()
            if not key:
                continue
            if key in plan:
                raise ValueError(f"{path}: duplicate plan key {key!r}")
            plan[key] = {
                "value": " ".join((row.get("value") or "").split()),
                "class": (row.get("class") or "behavior").strip().lower()
                or "behavior",
            }
    if not plan:
        raise ValueError(f"{path}: no plan keys")
    return plan


def fingerprint(plan):
    h = hashlib.sha256()
    for key in sorted(plan):
        h.update(f"{key}={plan[key]['value']}\n".encode("utf-8"))
    return h.hexdigest()[:12]


def main(argv):
    if len(argv) != 4:
        print(__doc__)
        return 2
    try:
        old, new = read_plan(argv[1]), read_plan(argv[2])
        with open(argv[3], newline="", encoding="utf-8") as f:
            items = list(csv.DictReader(f))
    except (OSError, ValueError) as e:
        print(f"ERROR {e}")
        return 2

    changed, added, removed = {}, [], []
    for key in sorted(set(old) | set(new)):
        if key not in old:
            added.append(key)
        elif key not in new:
            removed.append(key)
        elif old[key]["value"] != new[key]["value"]:
            changed[key] = new[key]["class"]
    touched = set(changed) | set(added) | set(removed)
    wording_only = {k for k, c in changed.items() if c == "wording"}

    print(f"plan fingerprint old={fingerprint(old)} new={fingerprint(new)}")
    for key in sorted(changed):
        print(f"CHANGED {key} [{changed[key]}]: "
              f"{old[key]['value']!r} -> {new[key]['value']!r}")
    for key in added:
        print(f"ADDED   {key}: {new[key]['value']!r}")
    for key in removed:
        print(f"REMOVED {key}: was {old[key]['value']!r}")
    if not touched:
        print("plan unchanged (content-identical)")

    counts = {"CARRY": 0, "STALE": 0, "REVIEW": 0, "OPEN": 0, "RETIRED": 0}
    covered = set()
    seen_items = set()
    for row in items:
        item = (row.get("item") or "").strip()
        if not item:
            continue
        if item in seen_items:
            print(f"ERROR duplicate acceptance item {item!r}")
            return 2
        seen_items.add(item)
        verdict = (row.get("verdict") or "").strip().upper()
        deps = [d.strip() for d in (row.get("depends_on") or "").split(";")
                if d.strip()]
        if verdict == "RETIRED":
            counts["RETIRED"] += 1
            print(f"RETIRED {item}: history only, not counted")
            continue
        if "*" in deps:
            covered |= touched
            deps_hit = sorted(touched)
            dangling = []
        else:
            covered |= set(deps) & touched
            deps_hit = sorted(set(deps) & touched)
            dangling = sorted(d for d in deps
                              if d not in old and d not in new)
        hard_hit = [d for d in deps_hit if d not in wording_only]
        if hard_hit:
            state = "STALE"
            why = f"depends on changed/added/removed {hard_hit}; re-verify"
        elif deps_hit:
            state = "REVIEW"
            why = (f"wording-only change {deps_hit}; human confirms "
                   "no behaviour change before carrying")
        elif not deps:
            state = "REVIEW"
            why = "no depends_on declared; untraced verdict cannot carry"
        elif dangling:
            state = "REVIEW"
            why = f"depends on key(s) in neither plan {dangling}; fix trace"
        elif verdict != "PASS":
            state = "OPEN"
            why = f"verdict {verdict or '(blank)'} under old plan; still open"
        else:
            state = "CARRY"
            why = "all dependencies unchanged"
        counts[state] += 1
        print(f"{state:6s} {item} (was {verdict or '?'}) - {why}")

    uncovered = sorted(touched - covered)
    for key in uncovered:
        counts["REVIEW"] += 1
        print(f"REVIEW uncovered change {key}: no acceptance item "
              "depends on it; add an item or record why none is needed")

    print(" ".join(f"{k}={v}" for k, v in counts.items()))
    bad = counts["STALE"] + counts["REVIEW"] + counts["OPEN"]
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

#!/usr/bin/env python3
"""Close candidate selection (best-of-N) as an acceptance item.

Usage: candidate_selection.py candidates.csv [--min-score 0.70]
       [--tie-band 0.05]

CSV columns: candidate,gate,score,eye,reason,picked,dup_group,tiebreak
  gate     pass|fail|pending   hard gates from the plan (identity,
           composition, required objects, destination fit)
  score    soft score 0..1 (brief fit etc.), survivors only matter
  eye      ok|ng|              human judgement; ng rejects at any score
  reason   rejection reason (required for every rejected candidate)
  picked   yes|                the candidate actually taken, if recorded
  dup_group                    near-duplicate cluster id, if known
  tiebreak secondary score used only inside the tie band

Rules:
  gate fail or eye ng  -> REJECT, whatever the soft score says.
  gate pending / no eye / no score -> HOLD, cannot be picked yet.
  winner = highest score among eligible; margin under the tie band
  is a TIE (REVIEW) unless a declared tiebreak separates them.
  winner under --min-score, or no eligible candidate, is NO_WINNER:
  the least-bad candidate is not silently promoted and the gate is
  not lowered after seeing the batch.
  a recorded pick that is rejected/held/not the winner is FAIL.
Exit 0 clean winner, 1 tie/no-winner/bad pick/incomplete record,
2 input error.
"""
import argparse, csv, sys
from collections import Counter

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--min-score", type=float, default=0.70)
    ap.add_argument("--tie-band", type=float, default=0.05)
    a = ap.parse_args()
    with open(a.csv, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        print("input error: no candidates"); return 2
    ids = [r["candidate"].strip() for r in rows]
    if len(set(ids)) != len(ids) or "" in ids:
        print("input error: duplicate/empty candidate id"); return 2

    def num(r, k):
        v = (r.get(k) or "").strip()
        if not v: return None
        try: return float(v)
        except ValueError: return "bad"

    state, notes = {}, {}
    for r in rows:
        cid = r["candidate"].strip()
        gate = (r.get("gate") or "").strip().lower()
        eye = (r.get("eye") or "").strip().lower()
        score = num(r, "score")
        if gate not in ("pass", "fail", "pending") or eye not in ("ok", "ng", "") \
           or score == "bad" or (score is not None and not 0 <= score <= 1):
            print(f"input error: {cid} gate/eye/score"); return 2
        n = []
        if gate == "fail" or eye == "ng":
            state[cid] = "REJECT"
            n.append("hard gate fail" if gate == "fail" else "eye ng")
            if score is not None:
                n.append(f"score {score:.2f} does not rescue a reject")
            if not (r.get("reason") or "").strip():
                n.append("MISSING rejection reason (record incomplete)")
        elif gate == "pending" or not eye or score is None:
            state[cid] = "HOLD"
            if gate == "pending": n.append("gate not yet judged")
            if not eye: n.append("no eye judgement")
            if score is None: n.append("no soft score")
        else:
            state[cid] = "ELIGIBLE"
        notes[cid] = n

    eligible = sorted((r for r in rows if state[r["candidate"].strip()] == "ELIGIBLE"),
                      key=lambda r: -num(r, "score"))
    picked = [r["candidate"].strip() for r in rows
              if (r.get("picked") or "").strip().lower() == "yes"]
    problems = []
    winner = None
    if not eligible:
        verdict = "NO_WINNER"
        problems.append("no eligible candidate: do not lower the gate "
                        "after seeing the batch; fix plan/prompt/refs "
                        "and regenerate, or record a plan change")
    else:
        top = num(eligible[0], "score")
        tied = [r for r in eligible if top - num(r, "score") < a.tie_band]
        if top < a.min_score:
            verdict = "NO_WINNER"
            problems.append(f"best eligible {eligible[0]['candidate']} "
                            f"{top:.2f} < min-score {a.min_score:.2f}: "
                            "least-bad is not a winner")
        elif len(tied) > 1:
            tb = [(num(r, "tiebreak"), r["candidate"].strip()) for r in tied]
            if all(v is not None and v != "bad" for v, _ in tb) \
               and len({v for v, _ in tb}) == len(tb):
                winner = max(tb)[1]; verdict = "WINNER"
                notes[winner].append("tie band separated by declared tiebreak")
            else:
                verdict = "TIE"
                problems.append("margin inside tie band "
                                f"({a.tie_band:.2f}) among "
                                + ", ".join(r["candidate"] for r in tied)
                                + ": judge side by side at delivery size "
                                  "or apply a tiebreak declared in the plan; "
                                  "score noise is not a decision")
        else:
            winner = eligible[0]["candidate"].strip(); verdict = "WINNER"

    if len(picked) > 1:
        problems.append(f"multiple picked: {', '.join(picked)}")
    elif picked:
        p = picked[0]
        if state[p] != "ELIGIBLE":
            problems.append(f"picked {p} is {state[p]}, not eligible")
        elif winner and p != winner:
            problems.append(f"picked {p} but winner is {winner}: "
                            "record the override reason or re-pick")
        elif not winner:
            problems.append(f"picked {p} but verdict is {verdict}")

    reasons = Counter((r.get("reason") or "").strip().lower() for r in rows
                      if state[r["candidate"].strip()] == "REJECT"
                      and (r.get("reason") or "").strip())
    for reason, c in reasons.items():
        if c >= 3 and c >= 0.5 * max(1, sum(reasons.values())):
            problems.append(f"SYSTEMATIC reject reason '{reason}' x{c}: "
                            "fix the plan/prompt/reference, regenerating "
                            "the same batch re-rolls the same defect")
    groups = Counter((r.get("dup_group") or "").strip() for r in eligible
                     if (r.get("dup_group") or "").strip())
    dup_note = [f"near-duplicate group {g} x{c} among eligible: effective "
                "N is smaller than the batch size" for g, c in groups.items() if c > 1]
    missing_reason = any("MISSING" in " ".join(notes[c]) for c in ids)

    for r in rows:
        cid = r["candidate"].strip()
        s = num(r, "score")
        print(f"{cid}: {state[cid]}"
              + (f" score={s:.2f}" if s is not None else "")
              + (" PICKED" if cid in picked else "")
              + ("; " + "; ".join(notes[cid]) if notes[cid] else ""))
    counts = Counter(state.values())
    print(f"batch N={len(rows)} eligible={counts['ELIGIBLE']} "
          f"hold={counts['HOLD']} reject={counts['REJECT']} "
          f"min-score={a.min_score:.2f} tie-band={a.tie_band:.2f}")
    if len(eligible) >= 2:
        print(f"margin top-2nd = {num(eligible[0],'score')-num(eligible[1],'score'):.3f}"
              " (winner's score is selection-inflated: it won partly on "
              "judgement noise, do not report it as expected quality)")
    for d in dup_note: print("note:", d)
    print("verdict:", verdict, winner or "")
    for p in problems: print("problem:", p)
    return 0 if verdict == "WINNER" and not problems and not missing_reason else 1

if __name__ == "__main__":
    sys.exit(main())

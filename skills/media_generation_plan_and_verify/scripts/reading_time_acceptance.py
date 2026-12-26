#!/usr/bin/env python3
"""Acceptance check for on-screen text reading time (all elements).

Usage: reading_time_acceptance.py texts.csv
       [--ja-cps 8] [--en-wps 3.0] [--no-on-screen-text]

Subtitle cues are 第6弾 (speech sync + subtitle CPS) and the closing
card alone is 第20弾. This closes the whole piece's reading load:
every title / callout / panel / lower-third / label / CTA a viewer
must finish reading while the picture keeps moving, including the
case each element passes alone but two shown together do not --
eyes read sequentially, so simultaneous text sums.

texts.csv columns: text_id,kind,text,start_sec,end_sec,entrance_sec,
  exit_sec,reveal_sec,language,relation,context,load,eye
  kind title|callout|panel|lower_third|label|cta|reference|subtitle
  text: as rendered, lines separated by |.
  reveal_sec: word/line-by-word reveal span inside the stable hold
    (0 or blank = whole text present from the start).
  language ja|en|other. relation repeats_speech|new_info|none
    (does the speech already say this, or is the text the only
    carrier?). context static|over_motion|over_speech|over_both.
  load familiar|unfamiliar|numbers (names/terms/figures the eye
    cannot predict). eye ok|ng (watched once, phone size, no pause).

Required stable (fully legible, settled) time:
  orientation 0.4s + reading, where reading is weighted_chars/ja_cps
  for Japanese (full-width 1, half-width 0.5; default 8/s for large
  telop-style text -- subtitle speed 4/s is 第6弾, a static card
  with nothing competing is 第20弾 at 12/s) or words/en_wps for
  English (default 3.0 words/s = 180wpm, the BBC subtitle ceiling;
  on-screen graphics carrying new information read slower, not
  faster, than subtitles repeating speech). Multipliers on the
  reading part: new_info x1.25, over_motion/over_speech x1.15,
  over_both x1.3; load unfamiliar/numbers adds 0.3s. Floor 0.83s
  (five-sixths, the subtitle flicker floor) for any text, 1.5s for
  a panel/reference the viewer must inspect, not glance at.
  Rates are plan-time declarations: override --ja-cps/--en-wps only
  with a stated audience reason, printed in the summary.

Checks per element:
- stable = (end-start) - entrance - exit; animating text is not
  readable time. stable <= 0 FAIL, entrance >0.8s REVIEW.
- stable < 70% of required FAIL, < required REVIEW, with the fix
  printed as arithmetic: extend by the deficit, cut to the weighted
  chars that fit, or split into N sequential chunks. Shrinking the
  type to fit more characters is never the fix (第6/13弾 floors).
- reveal_sec eats the hold from the front: the last revealed part
  gets stable-reveal_sec; if that alone is under half the required
  time REVIEW (the ending flashes), reveal >= stable FAIL.
- stale: stable > max(7s, 2.5x required) REVIEW (re-reading, dead
  screen) except kind reference/cta, where lingering is the point
  (NOTE). A long hold is not a substitute for splitting.
- undeclared text/timing/language/relation/context/load PENDING;
  language other without an overridden rate PENDING (no default
  reading speed is invented for a script not declared).

Checks across elements (the part per-cue checks miss):
- Overlap clusters: elements whose stable windows overlap are read
  one after another. Sum of required times vs the cluster's stable
  span: sum > span FAIL if over by >30%, else REVIEW -- even when
  every element passes alone. repeats_speech text duplicating a
  simultaneous new_info element is REVIEW (read twice, learn once).
- Back-to-back: a new element starting <0.2s after the previous
  ends, three or more in a chain, is REVIEW (no eye reset; the
  viewer is still finishing the last one). Declared subtitle rows
  are exempt from the chain rule (第6弾 owns cue gaps) but still
  count in overlap load.
- Total reading load vs runtime (--duration): required reading
  over 60% of the piece REVIEW (the viewer watches text, not the
  picture). Undeclared duration is a NOTE, not evidence.

eye ok closes REVIEWs only, never FAIL/PENDING; missing eye
PENDING, ng FAIL. Duplicate text_id exit 2. Zero rows PENDING
unless --no-on-screen-text declares a text-free piece.
Exit 0 = all PASS/NOTE, 1 = any FAIL/REVIEW/PENDING, 2 = bad input.
"""
import argparse
import csv
import math
import re
import sys
import unicodedata


def weighted(s):
    return sum(1.0 if unicodedata.east_asian_width(c) in "WF" else 0.5
               for c in s if not c.isspace())


def num(row, key):
    v = (row.get(key) or "").strip()
    if not v:
        return None
    try:
        return float(v)
    except ValueError:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--ja-cps", type=float, default=8.0)
    ap.add_argument("--en-wps", type=float, default=3.0)
    ap.add_argument("--duration", type=float)
    ap.add_argument("--no-on-screen-text", action="store_true")
    args = ap.parse_args()

    try:
        with open(args.csv, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
    except OSError as e:
        print(f"ERROR: {e}")
        return 2

    print(f"rates: ja {args.ja_cps:g} weighted-chars/s, "
          f"en {args.en_wps:g} words/s (plan-time declarations)")
    if not rows:
        if args.no_on_screen_text:
            print("NOTE no on-screen text, declared text-free piece")
            print("summary PASS=0 NOTE=1 REVIEW=0 PENDING=0 FAIL=0")
            return 0
        print("PENDING zero rows: declare --no-on-screen-text if the "
              "piece intentionally carries no text")
        print("summary PASS=0 NOTE=0 REVIEW=0 PENDING=1 FAIL=0")
        return 1

    ids = [(r.get("text_id") or "").strip() for r in rows]
    if len(set(ids)) != len(ids) or "" in ids:
        print("ERROR: duplicate or empty text_id")
        return 2

    counts = {"PASS": 0, "NOTE": 0, "REVIEW": 0, "PENDING": 0, "FAIL": 0}
    elems = []

    for r in rows:
        tid = (r.get("text_id") or "").strip()
        kind = (r.get("kind") or "").strip()
        text = (r.get("text") or "").strip()
        lang = (r.get("language") or "").strip()
        relation = (r.get("relation") or "").strip()
        context = (r.get("context") or "").strip()
        load = (r.get("load") or "").strip()
        eye = (r.get("eye") or "").strip()
        start, end = num(r, "start_sec"), num(r, "end_sec")
        entrance = num(r, "entrance_sec") or 0.0
        exit_ = num(r, "exit_sec") or 0.0
        reveal = num(r, "reveal_sec") or 0.0
        issues = []  # (level, msg)

        if not text:
            issues.append(("PENDING", "text undeclared"))
        if start is None or end is None:
            issues.append(("PENDING", "start/end undeclared"))
        if lang not in ("ja", "en", "other"):
            issues.append(("PENDING", "language undeclared"))
        if relation not in ("repeats_speech", "new_info", "none"):
            issues.append(("PENDING", "relation undeclared "
                           "(repeats speech, or only carrier?)"))
        if context not in ("static", "over_motion", "over_speech",
                           "over_both"):
            issues.append(("PENDING", "context undeclared"))
        if load not in ("familiar", "unfamiliar", "numbers"):
            issues.append(("PENDING", "load undeclared"))
        if kind not in ("title", "callout", "panel", "lower_third",
                        "label", "cta", "reference", "subtitle"):
            issues.append(("PENDING", f"kind {kind or '(blank)'} "
                           "undeclared/unknown"))

        stable = None
        required = None
        if start is not None and end is not None:
            stable = (end - start) - entrance - exit_
            if end <= start:
                issues.append(("FAIL", "end <= start"))
            if stable <= 0:
                issues.append(("FAIL", f"stable {stable:.2f}s: text is "
                               "animating for its whole slot"))
            if entrance > 0.8:
                issues.append(("REVIEW", f"entrance {entrance:.2f}s "
                               "spends the slot arriving"))

        plain = text.replace("|", "")
        wc = weighted(plain)
        words = len(re.findall(r"[A-Za-z0-9']+", plain))
        if text and lang in ("ja", "en"):
            if lang == "ja":
                reading = wc / args.ja_cps
                unit = f"{wc:g} weighted chars"
            else:
                reading = words / args.en_wps
                unit = f"{words} words"
            mult = 1.0
            if relation == "new_info":
                mult *= 1.25
            mult *= {"over_motion": 1.15, "over_speech": 1.15,
                     "over_both": 1.3}.get(context, 1.0)
            required = 0.4 + reading * mult
            if load in ("unfamiliar", "numbers"):
                required += 0.3
            floor = 1.5 if kind in ("panel", "reference") else 0.83
            required = max(required, floor)
        elif text and lang == "other":
            issues.append(("PENDING", "language=other: no default "
                           "reading speed invented; declare a rate "
                           "for this script at plan time"))

        if stable is not None and required is not None and stable > 0:
            if stable < 0.7 * required:
                level = "FAIL"
            elif stable < required:
                level = "REVIEW"
            else:
                level = None
            if level:
                deficit = required - stable
                chunks = math.ceil(required / stable) if stable > 0 else 0
                fit = ""
                if lang == "ja":
                    fit = (f", or cut to ~{max(0, (stable - 0.4) * args.ja_cps):.0f} "
                           "weighted chars")
                issues.append((level,
                               f"stable {stable:.2f}s < required "
                               f"{required:.2f}s ({unit}): extend "
                               f"{deficit:.2f}s{fit}, or split into "
                               f"{chunks} sequential chunks; never "
                               "shrink the type"))
            if reveal >= stable and reveal > 0:
                issues.append(("FAIL", f"reveal {reveal:.2f}s consumes "
                               "the whole stable hold; the last part "
                               "is never readable"))
            elif reveal > 0 and stable - reveal < 0.5 * required:
                issues.append(("REVIEW", f"reveal {reveal:.2f}s leaves "
                               f"the last part {stable - reveal:.2f}s "
                               f"(< half of required {required:.2f}s)"))
            if stable > max(7.0, 2.5 * required):
                if kind in ("reference", "cta"):
                    issues.append(("NOTE", f"stable {stable:.2f}s vs "
                                   f"required {required:.2f}s: "
                                   "lingering declared by kind"))
                else:
                    issues.append(("REVIEW", f"stable {stable:.2f}s >> "
                                   f"required {required:.2f}s: stale, "
                                   "viewers re-read or stop watching "
                                   "the picture"))

        if eye == "ng":
            issues.append(("FAIL", "eye ng (watched once, no pause)"))
        elif eye != "ok":
            issues.append(("PENDING", "eye unconfirmed (watch once at "
                           "phone size without pausing)"))
        elif any(l == "REVIEW" for l, _ in issues):
            issues = [(l, m) for l, m in issues if l != "REVIEW"]
            issues.append(("NOTE", "REVIEW(s) closed by eye ok"))

        elems.append({"id": tid, "kind": kind, "start": start,
                      "end": end, "stable": stable,
                      "required": required, "relation": relation,
                      "entrance": entrance, "exit": exit_})
        if not issues:
            counts["PASS"] += 1
            print(f"PASS {tid} stable={stable:.2f}s "
                  f"required={required:.2f}s")
        else:
            worst = max((l for l, _ in issues),
                        key=lambda l: ["NOTE", "REVIEW", "PENDING",
                                       "FAIL"].index(l))
            counts[worst] += 1
            for level, msg in issues:
                print(f"{level} {tid}: {msg}")

    # ---- across elements: simultaneous load sums ----
    timed = [e for e in elems if e["start"] is not None
             and e["end"] is not None and e["required"] is not None
             and e["stable"] and e["stable"] > 0]
    timed.sort(key=lambda e: e["start"])
    clusters, cur = [], []
    cur_end = None
    for e in timed:
        s_stable = e["start"] + e["entrance"]
        e_stable = e["end"] - e["exit"]
        e["_ss"], e["_se"] = s_stable, e_stable
        if cur and s_stable < cur_end:
            cur.append(e)
            cur_end = max(cur_end, e_stable)
        else:
            if len(cur) > 1:
                clusters.append(cur)
            cur, cur_end = [e], e_stable
    if len(cur) > 1:
        clusters.append(cur)

    for cl in clusters:
        span = max(e["_se"] for e in cl) - min(e["_ss"] for e in cl)
        total = sum(e["required"] for e in cl)
        names = "+".join(e["id"] for e in cl)
        if total > span:
            level = "FAIL" if total > 1.3 * span else "REVIEW"
            counts[level] += 1
            print(f"{level} cluster {names}: simultaneous required "
                  f"{total:.2f}s > stable span {span:.2f}s -- eyes "
                  "read sequentially; stagger, cut, or extend")
        rels = {e["relation"] for e in cl}
        if "repeats_speech" in rels and "new_info" in rels:
            counts["REVIEW"] += 1
            print(f"REVIEW cluster {names}: speech-repeating text "
                  "competes with new-info text; the viewer reads "
                  "twice and learns once -- drop or stagger one")

    # ---- back-to-back chains (subtitle rows exempt) ----
    chain = []
    for e in timed:
        if e["kind"] == "subtitle":
            continue
        if chain and e["start"] - chain[-1]["end"] < 0.2:
            chain.append(e)
        else:
            if len(chain) >= 3:
                counts["REVIEW"] += 1
                print("REVIEW chain " + "+".join(x["id"] for x in chain)
                      + ": 3+ texts back-to-back with <0.2s gaps, no "
                      "eye reset")
            chain = [e]
    if len(chain) >= 3:
        counts["REVIEW"] += 1
        print("REVIEW chain " + "+".join(x["id"] for x in chain)
              + ": 3+ texts back-to-back with <0.2s gaps, no eye reset")

    total_required = sum(e["required"] for e in timed)
    if args.duration:
        frac = total_required / args.duration
        print(f"total required reading {total_required:.2f}s / "
              f"duration {args.duration:g}s = {frac:.0%}")
        if frac > 0.6:
            counts["REVIEW"] += 1
            print("REVIEW total: reading load over 60% of the piece; "
                  "the viewer watches text, not the picture")
    else:
        print(f"total required reading {total_required:.2f}s "
              "(duration undeclared: NOTE, not evidence)")

    print("summary " + " ".join(f"{k}={counts[k]}" for k in
                                ("PASS", "NOTE", "REVIEW", "PENDING",
                                 "FAIL")))
    return 1 if counts["FAIL"] or counts["REVIEW"] or counts["PENDING"] else 0


if __name__ == "__main__":
    sys.exit(main())

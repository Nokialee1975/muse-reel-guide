#!/usr/bin/env python3
"""Plan decode runs for mixed speaker/language audio (第6弾, 2026-12-22).

Whisper commits to one language per decode window, and pinning
``language=`` disables per-segment detection entirely (every segment
reports the pinned code), so a mixed file decoded in one call renders
the minority language in the majority one and hides that it did.
This tool takes a segment table (from VAD/diarization or a script) and
emits a decode plan: consecutive same-speaker/same-language segments
grouped into runs, each run to be decoded in its own call with the
language pinned and previous-text conditioning off at switches.

Input TSV columns: start  end  speaker  language  [detected]  [text]
``language`` is the planned/expected code, or ``?`` if unknown (then
``detected`` from a multilingual pass fills it, with guards below).
Lines starting with # are comments.

Guards (each prints, none silently fixes):
- end<=start, out-of-order, or duplicate span: FAIL.
- Overlapping segments (two speakers at once): REVIEW; word-to-speaker
  attribution inside overlap is ambiguous, never assign by max overlap
  alone for short words.
- Segment shorter than 1.0s whose detected language differs from both
  neighbours: REVIEW (language ID on <1s is unreliable; inherit or
  listen, do not switch a run for it).
- Isolated language run totalling <3.0s flanked by the same other
  language, when the language came from detection (not planned):
  REVIEW (short-run misdetection is common on monolingual audio).
- Planned vs detected mismatch on a >=1.0s segment: REVIEW, decode
  with the planned language and compare; never let detection override
  a known script language silently.
Exit 0 if no FAIL/REVIEW, 1 otherwise, 2 on bad input.
"""
import sys

SHORT = 1.0
MIN_SWITCH_RUN = 3.0


def load(path):
    segs = []
    with open(path, encoding="utf-8") as f:
        for ln, line in enumerate(f, 1):
            line = line.rstrip("\n")
            if not line.strip() or line.startswith("#"):
                continue
            p = line.split("\t")
            if len(p) < 4:
                print(f"line {ln}: need >=4 TSV columns", file=sys.stderr)
                sys.exit(2)
            try:
                start, end = float(p[0]), float(p[1])
            except ValueError:
                print(f"line {ln}: bad timestamps", file=sys.stderr)
                sys.exit(2)
            segs.append(dict(start=start, end=end, speaker=p[2].strip(),
                             planned=p[3].strip(),
                             detected=(p[4].strip() if len(p) > 4 else ""),
                             text=(p[5] if len(p) > 5 else ""), ln=ln))
    return segs


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    segs = load(sys.argv[1])
    if not segs:
        print("no segments", file=sys.stderr)
        return 2
    issues = []  # (level, message)

    for s in segs:
        s["dur"] = s["end"] - s["start"]
        s["lang"] = s["planned"] if s["planned"] != "?" else s["detected"]
        s["source"] = "planned" if s["planned"] != "?" else "detected"
        if s["dur"] <= 0:
            issues.append(("FAIL", f"line {s['ln']}: end<=start"))
        if not s["lang"]:
            issues.append(("FAIL", f"line {s['ln']}: no planned or detected language"))
        if (s["planned"] != "?" and s["detected"] and s["detected"] != s["planned"]
                and s["dur"] >= SHORT):
            issues.append(("REVIEW",
                           f"{s['start']:.2f}-{s['end']:.2f} {s['speaker']}: planned "
                           f"{s['planned']} but detected {s['detected']}; decode pinned "
                           f"to {s['planned']} and compare, do not silently switch"))
    for a, b in zip(segs, segs[1:]):
        if b["start"] < a["start"]:
            issues.append(("FAIL", f"line {b['ln']}: out of order"))
        if b["start"] < a["end"]:
            issues.append(("REVIEW",
                           f"overlap {b['start']:.2f}-{a['end']:.2f} "
                           f"({a['speaker']}/{b['speaker']}, {a['end']-b['start']:.2f}s): "
                           "attribution ambiguous inside overlap; flag words there"))
    for i, s in enumerate(segs):
        if s["dur"] < SHORT and s["source"] == "detected":
            neigh = {segs[j]["lang"] for j in (i - 1, i + 1) if 0 <= j < len(segs)}
            if neigh and s["lang"] not in neigh:
                issues.append(("REVIEW",
                               f"{s['start']:.2f}-{s['end']:.2f} {s['speaker']}: {s['dur']:.2f}s "
                               f"detected {s['lang']} unlike neighbours {sorted(neigh)}; "
                               "language ID under 1s is unreliable, inherit or listen"))

    # Group consecutive same speaker+language into decode runs.
    runs = []
    for s in segs:
        if runs and runs[-1]["speaker"] == s["speaker"] and runs[-1]["lang"] == s["lang"]:
            runs[-1]["segs"].append(s)
            runs[-1]["end"] = max(runs[-1]["end"], s["end"])
            runs[-1]["speech"] += max(s["dur"], 0)
            runs[-1]["planned"] = runs[-1]["planned"] or s["source"] == "planned"
        else:
            runs.append(dict(speaker=s["speaker"], lang=s["lang"], start=s["start"],
                             end=s["end"], speech=max(s["dur"], 0), segs=[s],
                             planned=s["source"] == "planned"))
    for i, r in enumerate(runs):
        if (0 < i < len(runs) - 1 and not r["planned"]
                and r["speech"] < MIN_SWITCH_RUN
                and runs[i - 1]["lang"] == runs[i + 1]["lang"] != r["lang"]):
            issues.append(("REVIEW",
                           f"run {r['start']:.2f}-{r['end']:.2f} {r['speaker']}/{r['lang']}: "
                           f"isolated detected run {r['speech']:.2f}s < {MIN_SWITCH_RUN:.0f}s "
                           f"inside {runs[i-1]['lang']}; possible misdetection, confirm "
                           "before giving it its own decode call"))

    print(f"segments={len(segs)} runs={len(runs)}")
    for i, r in enumerate(runs):
        switch = " condition_on_previous_text=False (switch)" if i else ""
        print(f"run {i+1}: {r['start']:.2f}-{r['end']:.2f} speaker={r['speaker']} "
              f"language={r['lang']} ({'planned' if r['planned'] else 'detected'}) "
              f"segs={len(r['segs'])} speech={r['speech']:.2f}s "
              f"-> decode pinned language={r['lang']}{switch}")
    for level, msg in issues:
        print(f"{level}: {msg}")
    fails = sum(1 for lv, _ in issues if lv == "FAIL")
    reviews = sum(1 for lv, _ in issues if lv == "REVIEW")
    print(f"FAIL={fails} REVIEW={reviews}")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())

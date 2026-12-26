#!/usr/bin/env python3
"""Acceptance check for colour / exposure continuity across cuts.

Usage: color_continuity_acceptance.py cuts.csv [--no-cuts]

Continuity is judged at the cut, not inside one frame: the same
person, room and light must not jump in skin colour, neutral cast,
exposure or clipping when the edit moves to the next shot, and must
not drift away from the scene's hero shot a little at a time
(adjacent-only checks miss boiling-frog drift). A single beautiful
frame proves nothing about the join. (Face identity across cuts is
第4弾, one file's delivery colour tags 第7弾, cover crops 第15弾;
this is only whether colour/exposure survives the cut.)

cuts.csv columns: cut_id,scene_id,order,hero,has_skin,skin_hex,
  skin_source,neutral_hex,neutral_source,skin_start_hex,
  skin_end_hex,luma_mean,luma_p5,luma_p95,clip_white_pct,
  clip_black_pct,sat_mean,wb_k,intentional_change,change_note,eye
  hero yes on exactly one cut per scene: the shot every other cut
  in that scene is matched to (match to the hero, never to an
  average). skin_hex / neutral_hex: median colour of a face patch /
  of something that should be neutral (wall, shirt, paper), as
  RRGGBB or #RRGGBB, sampled from the delivered file. skin_source
  face_patch|frame_mean; neutral_source neutral_patch|frame_mean.
  skin_start_hex / skin_end_hex: same face patch at cut start/end
  (within-cut drift: auto white balance / auto exposure breathing).
  luma_* on a 0-100 waveform scale; clip_*_pct: percent of pixels
  at/above 99% / at/below 1%; sat_mean 0-1; wb_k: white-balance
  Kelvin if known. intentional_change none|lighting|look|location|
  time, with change_note saying what the viewer is meant to read
  from the change. eye ok|ng (played across the cut at phone size,
  not stills side by side only).

Checks:
- Anchors first: has_skin=yes with no skin_hex is PENDING; a cut
  with neither skin nor neutral anchor is PENDING (nothing measured
  can jump or hold). A frame_mean "skin"/"neutral" is REVIEW: the
  whole-frame average moves with framing and background, so it
  cannot testify about the face or the cast. No hero, or two heroes,
  in a scene is PENDING/REVIEW: pick the hero before matching.
- Skin vs hero and vs previous cut in the scene, in CIE L*a*b*
  DeltaE76: >6 REVIEW, >12 FAIL. (DeltaE76's just-noticeable
  difference is ~2.3 under controlled side-by-side viewing; a face
  patch across two framings is noisier than paint chips, so the
  bands are looser -- but a viewer forgives a wall and never a face
  turning pink/green at every cut.) Neutral patch DeltaE76 >4
  REVIEW, >8 FAIL; neutral cast vector ((R-B)/mean, (G-B)/mean)
  moving >0.08 from the hero REVIEW, >0.16 FAIL. Continuity is not
  correctness: a warm look held across every cut passes here; the
  absolute cast is only a NOTE unless it moves.
- Exposure: skin L* is already inside DeltaE; whole-frame
  luma_mean moving >8 points from hero/previous is REVIEW only
  (framing changes the average honestly), contrast spread
  (p95-p5) moving >15 points REVIEW. Clipping is detail deleted,
  not a look: clip_white_pct >5 REVIEW, >15 FAIL; clip_black_pct
  >10 REVIEW, >25 FAIL (a night scene still needs its blacks to
  hold something; if the crush is the look, declare it and let the
  eye carry the REVIEW, the FAIL stands).
- Saturation mean moving >0.08 from the hero REVIEW (content
  confounds it, so never FAIL alone). White balance: compare in
  mireds (1,000,000/K), not Kelvin -- equal Kelvin gaps are not
  equal colour gaps. >20 mired from hero REVIEW; pixels outrank
  metadata, so a Kelvin gap whose skin/neutral already match stays
  REVIEW, never FAIL.
- Within-cut drift: skin_start -> skin_end DeltaE76 >6 REVIEW,
  >12 FAIL (auto WB/exposure hunting mid-shot; lock both, or fix
  the generation prompt/settings so the light is stated once).
- An intentional change (lighting/look/location/time) with a
  change_note downgrades skin/neutral/exposure FAILs to REVIEW for
  the eye to confirm the motivation reads on screen; without a
  note it is REVIEW itself (an unexplained jump and an intentional
  one look identical in the numbers). Intentional never downgrades
  clipping FAILs.
- eye ok required per cut; missing PENDING, ng FAIL. eye ok closes
  REVIEWs (the notes stay printed as accepted); it never closes
  FAIL or PENDING. Duplicate cut_id, or duplicate order inside a
  scene, is an input error (exit 2). Zero rows PENDING unless
  --no-cuts declares a single uncut shot.

Exit 0 = all PASS/NOTE, 1 = any FAIL/REVIEW/PENDING, 2 = bad input.
"""
import argparse
import csv
import math
import sys

RANK = {"PASS": 0, "NOTE": 0, "REVIEW": 1, "PENDING": 2, "FAIL": 3}


def parse_hex(s):
    s = (s or "").strip().lstrip("#")
    if not s:
        return None
    if len(s) != 6:
        raise ValueError(f"bad hex colour: {s!r}")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def rgb_to_lab(rgb):
    def lin(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in rgb)
    x = (r * 0.4124 + g * 0.3576 + b * 0.1805) / 0.95047
    y = r * 0.2126 + g * 0.7152 + b * 0.0722
    z = (r * 0.0193 + g * 0.1192 + b * 0.9505) / 1.08883

    def f(t):
        return t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    fx, fy, fz = f(x), f(y), f(z)
    return (116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz))


def delta_e(rgb1, rgb2):
    l1, l2 = rgb_to_lab(rgb1), rgb_to_lab(rgb2)
    return math.sqrt(sum((a - b) ** 2 for a, b in zip(l1, l2)))


def cast_vector(rgb):
    mean = sum(rgb) / 3.0
    if mean <= 0:
        return (0.0, 0.0)
    return ((rgb[0] - rgb[2]) / mean, (rgb[1] - rgb[2]) / mean)


def fnum(row, key):
    s = (row.get(key) or "").strip()
    return float(s) if s else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cuts")
    ap.add_argument("--no-cuts", action="store_true")
    args = ap.parse_args()

    try:
        with open(args.cuts, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
    except OSError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    if not rows:
        if args.no_cuts:
            print("NOTE no cuts declared: single uncut shot, continuity vacuous")
            return 0
        print("PENDING zero cut rows (declare --no-cuts for a single shot)")
        return 1

    seen_ids, seen_order = set(), set()
    cuts = []
    try:
        for row in rows:
            cid = (row.get("cut_id") or "").strip()
            scene = (row.get("scene_id") or "").strip() or "scene1"
            order = fnum(row, "order")
            if not cid or cid in seen_ids:
                print(f"error: duplicate/empty cut_id {cid!r}", file=sys.stderr)
                return 2
            seen_ids.add(cid)
            if order is not None:
                if (scene, order) in seen_order:
                    print(f"error: duplicate order {order} in {scene}",
                          file=sys.stderr)
                    return 2
                seen_order.add((scene, order))
            cuts.append({
                "id": cid, "scene": scene, "order": order if order is not None else 0,
                "hero": (row.get("hero") or "").strip().lower() == "yes",
                "has_skin": (row.get("has_skin") or "").strip().lower(),
                "skin": parse_hex(row.get("skin_hex")),
                "skin_source": (row.get("skin_source") or "").strip().lower(),
                "neutral": parse_hex(row.get("neutral_hex")),
                "neutral_source": (row.get("neutral_source") or "").strip().lower(),
                "skin_start": parse_hex(row.get("skin_start_hex")),
                "skin_end": parse_hex(row.get("skin_end_hex")),
                "luma_mean": fnum(row, "luma_mean"),
                "luma_p5": fnum(row, "luma_p5"),
                "luma_p95": fnum(row, "luma_p95"),
                "clip_w": fnum(row, "clip_white_pct"),
                "clip_b": fnum(row, "clip_black_pct"),
                "sat": fnum(row, "sat_mean"),
                "wb_k": fnum(row, "wb_k"),
                "intentional": (row.get("intentional_change") or "").strip().lower(),
                "change_note": (row.get("change_note") or "").strip(),
                "eye": (row.get("eye") or "").strip().lower(),
            })
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    scenes = {}
    for c in cuts:
        scenes.setdefault(c["scene"], []).append(c)
    for scene_cuts in scenes.values():
        scene_cuts.sort(key=lambda c: c["order"])

    counts = {"PASS": 0, "REVIEW": 0, "PENDING": 0, "FAIL": 0}
    for scene, scene_cuts in scenes.items():
        heroes = [c for c in scene_cuts if c["hero"]]
        hero = heroes[0] if heroes else None
        prev = None
        for c in scene_cuts:
            notes = []  # (level, text)

            def add(level, text):
                notes.append((level, text))

            intentional = c["intentional"] in ("lighting", "look",
                                               "location", "time")
            if c["intentional"] and c["intentional"] != "none" and not intentional:
                add("REVIEW", f"unknown intentional_change {c['intentional']!r}")
            if intentional and not c["change_note"]:
                add("REVIEW", "intentional change declared with no note: "
                              "unexplained and intentional jumps look identical")
            if intentional and c["change_note"]:
                add("NOTE", f"intentional {c['intentional']}: {c['change_note']}")

            def soft(level):
                # Intentional, explained change: colour/exposure FAIL
                # becomes REVIEW for the eye. Clipping never softens.
                if level == "FAIL" and intentional and c["change_note"]:
                    return "REVIEW"
                return level

            if len(scene_cuts) > 1 and hero is None:
                add("PENDING", f"scene {scene} has no hero cut to match to")
            if len(heroes) > 1 and c["hero"]:
                add("REVIEW", f"scene {scene} has {len(heroes)} heroes: "
                              "match to one shot, not an average")

            if c["has_skin"] == "yes" and c["skin"] is None:
                add("PENDING", "has_skin=yes but no skin_hex measured")
            if c["skin"] is None and c["neutral"] is None:
                add("PENDING", "neither skin nor neutral anchor measured")
            if c["skin"] is not None and c["skin_source"] == "frame_mean":
                add("REVIEW", "skin_hex is a frame mean: framing/background "
                              "move it, sample a face patch")
            if c["skin"] is not None and not c["skin_source"]:
                add("REVIEW", "skin_source undeclared (face_patch expected)")
            if c["neutral"] is not None and c["neutral_source"] == "frame_mean":
                add("REVIEW", "neutral_hex is a frame mean, not a neutral patch")
            if c["neutral"] is not None:
                cv = cast_vector(c["neutral"])
                if max(abs(cv[0]), abs(cv[1])) > 0.15:
                    add("NOTE", f"neutral patch carries a cast "
                                f"(R-B {cv[0]:+.2f}, G-B {cv[1]:+.2f}); "
                                "held across cuts this is a look, moving "
                                "is the defect")

            refs = []
            if hero is not None and c is not hero:
                refs.append(("hero", hero))
            if prev is not None and prev is not hero:
                refs.append(("previous cut", prev))
            elif prev is not None and hero is not None and c is not hero \
                    and prev is hero:
                pass  # hero comparison already covers the adjacent join

            for label, ref in refs:
                if c["skin"] and ref["skin"]:
                    de = delta_e(c["skin"], ref["skin"])
                    if de > 12:
                        add(soft("FAIL"), f"skin DeltaE76 {de:.1f} vs {label} "
                                          f"{ref['id']} (>12: face jumps at the cut)")
                    elif de > 6:
                        add("REVIEW", f"skin DeltaE76 {de:.1f} vs {label} {ref['id']} (>6)")
                if c["neutral"] and ref["neutral"]:
                    de = delta_e(c["neutral"], ref["neutral"])
                    if de > 8:
                        add(soft("FAIL"), f"neutral DeltaE76 {de:.1f} vs {label} {ref['id']} (>8)")
                    elif de > 4:
                        add("REVIEW", f"neutral DeltaE76 {de:.1f} vs {label} {ref['id']} (>4)")
                    cv, rv = cast_vector(c["neutral"]), cast_vector(ref["neutral"])
                    move = max(abs(cv[0] - rv[0]), abs(cv[1] - rv[1]))
                    if move > 0.16:
                        add(soft("FAIL"), f"cast vector moves {move:.2f} vs {label} {ref['id']} (>0.16)")
                    elif move > 0.08:
                        add("REVIEW", f"cast vector moves {move:.2f} vs {label} {ref['id']} (>0.08)")
                if c["luma_mean"] is not None and ref["luma_mean"] is not None:
                    d = abs(c["luma_mean"] - ref["luma_mean"])
                    if d > 8:
                        add("REVIEW", f"luma_mean moves {d:.0f} points vs {label} "
                                      f"{ref['id']} (framing confounds: eye decides)")
                if None not in (c["luma_p5"], c["luma_p95"],
                                ref["luma_p5"], ref["luma_p95"]):
                    spread = c["luma_p95"] - c["luma_p5"]
                    rspread = ref["luma_p95"] - ref["luma_p5"]
                    if abs(spread - rspread) > 15:
                        add("REVIEW", f"contrast spread {spread:.0f} vs {label} "
                                      f"{rspread:.0f} (black/white points moved)")

            if hero is not None and c is not hero:
                if c["sat"] is not None and hero["sat"] is not None \
                        and abs(c["sat"] - hero["sat"]) > 0.08:
                    add("REVIEW", f"sat_mean {c['sat']:.2f} vs hero "
                                  f"{hero['sat']:.2f} (content confounds)")
                if c["wb_k"] and hero["wb_k"]:
                    mired = abs(1_000_000 / c["wb_k"] - 1_000_000 / hero["wb_k"])
                    if mired > 20:
                        add("REVIEW", f"white balance {c['wb_k']:.0f}K vs hero "
                                      f"{hero['wb_k']:.0f}K = {mired:.0f} mired "
                                      "(pixels outrank metadata)")

            if c["clip_w"] is not None:
                if c["clip_w"] > 15:
                    add("FAIL", f"clip_white {c['clip_w']:.0f}% (>15: highlight detail deleted)")
                elif c["clip_w"] > 5:
                    add("REVIEW", f"clip_white {c['clip_w']:.0f}% (>5)")
            if c["clip_b"] is not None:
                if c["clip_b"] > 25:
                    add("FAIL", f"clip_black {c['clip_b']:.0f}% (>25: blacks crushed)")
                elif c["clip_b"] > 10:
                    add("REVIEW", f"clip_black {c['clip_b']:.0f}% (>10)")

            if c["skin_start"] and c["skin_end"]:
                de = delta_e(c["skin_start"], c["skin_end"])
                if de > 12:
                    add("FAIL", f"within-cut skin drift DeltaE76 {de:.1f} "
                                "(auto WB/exposure hunting mid-shot)")
                elif de > 6:
                    add("REVIEW", f"within-cut skin drift DeltaE76 {de:.1f} (>6)")

            if c["eye"] == "ng":
                add("FAIL", "eye ng across the cut")
            elif c["eye"] != "ok":
                add("PENDING", "eye not confirmed (play across the cut)")

            verdict = "PASS"
            for level, _ in notes:
                if RANK[level] > RANK[verdict]:
                    verdict = level
            if verdict == "REVIEW" and c["eye"] == "ok":
                verdict = "PASS"
                notes.append(("NOTE", "REVIEWs accepted by eye ok"))
            counts[verdict] += 1
            detail = "; ".join(f"{lvl}: {txt}" for lvl, txt in notes)
            print(f"{verdict} {c['id']} ({scene}#{c['order']:g}"
                  f"{', hero' if c['hero'] else ''})"
                  + (f" -- {detail}" if detail else ""))
            prev = c

    print("summary: " + " ".join(f"{k}={v}" for k, v in counts.items()))
    return 0 if counts["FAIL"] == counts["REVIEW"] == counts["PENDING"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

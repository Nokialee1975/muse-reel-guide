#!/usr/bin/env python3
"""Acceptance check for aspect-ratio variants derived from one master.

Usage: aspect_variant_acceptance.py variants.csv [items.csv]
       --master-width 1080 --master-height 1920
       [--master-duration 20.0] [--master-fps 30] [--no-variants]

A variant is a new delivery, not a resize of the master: changing
9:16 to 4:5 / 1:1 / 16:9 always trades something away. Crop discards
pixels (9:16 -> 1:1 keeps a 9:9 slice, roughly half the picture;
-> 16:9 keeps ~32% of the height), pad/blur-pad keeps every pixel
but shows it smaller, outpaint/re-render invents the new edges, and
stretch is never acceptable. This check closes each variant against
the plan instead of trusting the export preset. (Cover crops of one
file are 第15弾; delivery spec of one file is 第7弾.)

variants.csv columns: variant_id,target_ratio,method,width,height,
  source_kind,crop_x0,crop_y0,crop_x1,crop_y1,text_relaid,
  duration_sec,fps,eye
  target_ratio like 4:5. method crop|pad|blur_pad|outpaint|rerender|
  stretch. source_kind master|variant. crop_* are the kept window in
  normalised master coordinates (crop only). text_relaid yes|no|na:
  were burned-in titles/captions re-laid for this frame, or carried
  over from the master? eye ok|ng.
items.csv columns: item,role,x0,y0,x1,y1 -- what must survive, in
  normalised master coordinates; role face|text|logo|subject.

Checks:
- File shape: width/height must match target_ratio within 1% (FAIL:
  the platform will crop the rest at its own offset). Short side
  <720px REVIEW, <480px FAIL. Odd dimensions REVIEW (many codecs /
  players want even). method=stretch FAIL outright; undeclared
  method or source_kind PENDING.
- Provenance: every variant is cut from the master, never from
  another variant (source_kind=variant REVIEW: crop-of-crop plus a
  second lossy encode, and the first variant's discards are gone).
- Crop geometry: the crop window's own ratio must match the target
  within 2% (FAIL: filling the frame would scale non-uniformly).
  Window outside the master FAIL. Kept-area fraction is printed;
  under 35% REVIEW (most of the composition is being discarded --
  pad or re-edit is usually the honest answer). Upscale factor from
  kept pixels to delivery pixels >1.25x REVIEW, >2x FAIL: a 1080
  wide 9:16 master cannot fill 1920x1080 sharply, whatever the
  exporter claims.
- Item survival (crop): a must-survive item crossing or outside the
  crop window is FAIL (half a face, cut telop, missing logo);
  kissing the window edge (<2% of window size inside) REVIEW.
  No items declared is PENDING: survival cannot be verified from
  the variant alone. Pad keeps items by construction, so items only
  gate crop/outpaint/rerender framing declarations there.
- Pad honesty: picture area fraction is printed; under 50% of the
  frame REVIEW (the content renders small and reads as made for
  another placement). Blur-pad is pad with invented-looking fill:
  same fraction rule, and eye must confirm the fill does not fake
  content (hands, text, a second person) at the edges.
- Outpaint / re-render: the new edges are generated, not recovered.
  REVIEW note always (invented pixels), eye required, and face/text
  items need re-checking in the variant (identity 第2/4弾, telop
  第6弾) because recomposition can move them. Never present an
  outpainted variant as the original framing.
- Text: burned-in titles/captions are a separate layer to re-lay per
  ratio. text_relaid=no with method crop/outpaint/rerender REVIEW
  (master-position text gets cut or lands under platform UI);
  undeclared while a text item exists PENDING; na only when the
  master carries no burned text.
- Edit lock: a variant changes the frame, never the edit. Duration
  differing from the master by >0.1s REVIEW, >0.5s FAIL (shots were
  re-cut, re-time and re-approve as a new edit); fps differing from
  the master REVIEW (motion cadence / telop timing shift).
- eye ok is required per variant (watched on a phone-sized view:
  subject whole, text readable, no fake edges); missing PENDING,
  ng FAIL. Duplicate variant_id is an input error (exit 2); the same
  target_ratio+method twice is REVIEW (which file ships?).
- Zero variants is PENDING unless --no-variants declares the master
  ratio is the only delivery.

Exit 0 = all PASS/NOTE, 1 = any FAIL/REVIEW/PENDING, 2 = bad input.
"""
import argparse
import csv
import sys

VERDICTS = ("FAIL", "PENDING", "REVIEW", "PASS", "NOTE")
METHODS = {"crop", "pad", "blur_pad", "outpaint", "rerender", "stretch"}


def parse_ratio(s):
    try:
        a, b = s.strip().split(":")
        a, b = float(a), float(b)
        if a <= 0 or b <= 0:
            raise ValueError
        return a / b
    except (ValueError, AttributeError):
        return None


def fnum(row, key):
    v = (row.get(key) or "").strip()
    if not v:
        return None
    try:
        return float(v)
    except ValueError:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("variants")
    ap.add_argument("items", nargs="?")
    ap.add_argument("--master-width", type=float, required=True)
    ap.add_argument("--master-height", type=float, required=True)
    ap.add_argument("--master-duration", type=float)
    ap.add_argument("--master-fps", type=float)
    ap.add_argument("--no-variants", action="store_true")
    args = ap.parse_args()

    try:
        with open(args.variants, newline="", encoding="utf-8") as fh:
            variants = list(csv.DictReader(fh))
    except OSError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    items = []
    if args.items:
        try:
            with open(args.items, newline="", encoding="utf-8") as fh:
                items = list(csv.DictReader(fh))
        except OSError as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
    for it in items:
        it["_box"] = [fnum(it, k) for k in ("x0", "y0", "x1", "y1")]
        if any(v is None for v in it["_box"]):
            print(f"error: item {it.get('item')} missing box", file=sys.stderr)
            return 2
    has_text = any((it.get("role") or "").strip() == "text" for it in items)

    ids = [(v.get("variant_id") or "").strip() for v in variants]
    if len(ids) != len(set(ids)) or "" in ids:
        print("error: duplicate or empty variant_id", file=sys.stderr)
        return 2

    mw, mh = args.master_width, args.master_height
    results = []  # (verdict, label, notes)

    if not variants:
        if args.no_variants:
            results.append(("NOTE", "(none)", ["master ratio declared the only delivery"]))
        else:
            results.append(("PENDING", "(none)",
                            ["no variants declared; pass --no-variants if the master "
                             "ratio is the only delivery"]))

    seen_shape = {}
    for v in variants:
        vid = (v.get("variant_id") or "").strip()
        notes, verdict = [], "PASS"

        def flag(level, msg):
            nonlocal verdict
            notes.append(msg)
            if VERDICTS.index(level) < VERDICTS.index(verdict):
                verdict = level

        target = parse_ratio(v.get("target_ratio") or "")
        method = (v.get("method") or "").strip().lower()
        w, h = fnum(v, "width"), fnum(v, "height")
        if target is None or not w or not h:
            print(f"error: {vid} missing target_ratio/width/height", file=sys.stderr)
            return 2
        shape = ((v.get("target_ratio") or "").strip(), method)
        if shape in seen_shape:
            flag("REVIEW", f"same target+method as {seen_shape[shape]}; which file ships?")
        seen_shape[shape] = vid

        if abs(w / h - target) / target > 0.01:
            flag("FAIL", f"file {int(w)}x{int(h)} is {w/h:.3f}, target "
                         f"{v.get('target_ratio')} is {target:.3f}; platform crops the rest")
        short = min(w, h)
        if short < 480:
            flag("FAIL", f"short side {int(short)}px < 480")
        elif short < 720:
            flag("REVIEW", f"short side {int(short)}px < 720 (soft at full screen)")
        if int(w) % 2 or int(h) % 2:
            flag("REVIEW", "odd dimension; many codecs/players want even")

        if not method:
            flag("PENDING", "method undeclared (crop/pad/blur_pad/outpaint/rerender)")
        elif method not in METHODS:
            flag("FAIL", f"unknown method {method!r}")
        elif method == "stretch":
            flag("FAIL", "stretch distorts proportions; crop, pad or re-render instead")

        source = (v.get("source_kind") or "").strip().lower()
        if not source:
            flag("PENDING", "source_kind undeclared; variants are cut from the master")
        elif source == "variant":
            flag("REVIEW", "derived from another variant: crop-of-crop + second "
                           "lossy encode; re-cut from the master")
        elif source != "master":
            flag("REVIEW", f"source_kind {source!r} not master/variant")

        if method == "crop":
            box = [fnum(v, k) for k in ("crop_x0", "crop_y0", "crop_x1", "crop_y1")]
            if any(b is None for b in box):
                flag("PENDING", "crop window undeclared; item survival cannot be checked")
            else:
                cx0, cy0, cx1, cy1 = box
                if not (0 <= cx0 < cx1 <= 1 and 0 <= cy0 < cy1 <= 1):
                    flag("FAIL", f"crop window {box} outside the master")
                else:
                    win_ratio = ((cx1 - cx0) * mw) / ((cy1 - cy0) * mh)
                    if abs(win_ratio - target) / target > 0.02:
                        flag("FAIL", f"crop window ratio {win_ratio:.3f} != target "
                                     f"{target:.3f}; filling the frame scales non-uniformly")
                    kept = (cx1 - cx0) * (cy1 - cy0)
                    notes.append(f"keeps {kept:.0%} of master area")
                    if kept < 0.35:
                        flag("REVIEW", "keeps <35% of the master; pad or re-edit "
                                       "is usually more honest than this crop")
                    scale = w / ((cx1 - cx0) * mw)
                    if scale > 2:
                        flag("FAIL", f"upscale {scale:.2f}x from kept pixels")
                    elif scale > 1.25:
                        flag("REVIEW", f"upscale {scale:.2f}x from kept pixels (soft)")
                    if not items:
                        flag("PENDING", "no must-survive items declared")
                    for it in items:
                        x0, y0, x1, y1 = it["_box"]
                        name = (it.get("item") or "?").strip()
                        if x0 < cx0 or y0 < cy0 or x1 > cx1 or y1 > cy1:
                            flag("FAIL", f"item {name} ({it.get('role')}) crosses/outside "
                                         f"the crop window")
                        else:
                            margin = min((x0 - cx0) / (cx1 - cx0),
                                         (cx1 - x1) / (cx1 - cx0),
                                         (y0 - cy0) / (cy1 - cy0),
                                         (cy1 - y1) / (cy1 - cy0))
                            if margin < 0.02:
                                flag("REVIEW", f"item {name} kisses the crop edge "
                                               f"({margin:.1%} inside)")
        elif method in ("pad", "blur_pad"):
            master_ratio = mw / mh
            frac = (master_ratio / target) if master_ratio < target else (target / master_ratio)
            notes.append(f"picture fills {frac:.0%} of the frame")
            if frac < 0.5:
                flag("REVIEW", "picture fills <50% of the frame; renders small, "
                               "reads as made for another placement")
            if method == "blur_pad":
                notes.append("blur fill must not fake content at the edges (eye check)")
        elif method in ("outpaint", "rerender"):
            flag("REVIEW", "new edges are generated, not recovered; do not present "
                           "as original framing, re-check face/text in the variant")

        relaid = (v.get("text_relaid") or "").strip().lower()
        if relaid == "no" and method in ("crop", "outpaint", "rerender"):
            flag("REVIEW", "burned-in text carried over, not re-laid for this frame "
                           "(cut or under platform UI)")
        elif not relaid and has_text:
            flag("PENDING", "text_relaid undeclared while a text item exists")
        elif relaid == "na" and has_text:
            flag("REVIEW", "text_relaid=na but a text item is declared")

        dur = fnum(v, "duration_sec")
        if args.master_duration is not None:
            if dur is None:
                flag("PENDING", "duration undeclared; edit lock cannot be checked")
            elif abs(dur - args.master_duration) > 0.5:
                flag("FAIL", f"duration {dur}s vs master {args.master_duration}s: "
                             f"the edit changed, re-approve as a new edit")
            elif abs(dur - args.master_duration) > 0.1:
                flag("REVIEW", f"duration {dur}s vs master {args.master_duration}s")
        fps = fnum(v, "fps")
        if args.master_fps is not None and fps is not None and abs(fps - args.master_fps) > 0.01:
            flag("REVIEW", f"fps {fps} vs master {args.master_fps}")

        eye = (v.get("eye") or "").strip().lower()
        if eye == "ng":
            flag("FAIL", "eye ng")
        elif eye != "ok":
            flag("PENDING", "eye unconfirmed (phone-sized view: subject whole, "
                            "text readable, no fake edges)")

        results.append((verdict, vid, notes))

    counts = {k: 0 for k in VERDICTS}
    for verdict, label, notes in results:
        counts[verdict] += 1
        print(f"{verdict:7s} {label}" + (": " + "; ".join(notes) if notes else ""))
    print(" ".join(f"{k}={counts[k]}" for k in VERDICTS if counts[k]))
    return 0 if counts["FAIL"] == counts["REVIEW"] == counts["PENDING"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

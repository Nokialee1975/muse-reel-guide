#!/usr/bin/env python3
"""Reference-pack acceptance: close the pack BEFORE generation.

A reference pack is a plan-time list, one row per slot:
  order,path,role,borrow,eye
  order : 1..N, the exact order handed to the generator
          (order is a conditioning variable, not filing)
  role  : the ONE job of this image (identity / nearest-cell /
          anchor / hairstyle / outfit / composition / background /
          prop / style / sketch ...)
  borrow: what to take from it, in words ("face only; ignore
          background"). No borrow text = role separation was
          never declared = PENDING.
  eye   : ok / ng / blank. Numbers cannot tell whether the
          labelled role is what the picture actually shows
          (wrong person, wrong outfit, busy background leaking),
          so no eye check is PENDING and eye ng is FAIL.

Measured here: slot order contiguity, role duplication (two
images with the same job get averaged by the model into a
compromise nobody chose), file existence/decodability, display
dimensions after EXIF transpose, short-side floor, aspect vs
the target frame for composition/background roles, EXIF
orientation carried only as metadata, alpha channel, exact
duplicates (sha256: a wasted slot), near-duplicates (dHash
Hamming distance: same information twice, and if the two
disagree slightly the model averages the disagreement).

Verdicts: PASS / REVIEW / PENDING / FAIL per row; exit 0 only
when every row PASSes, 1 otherwise, 2 on usage errors.
"""
import argparse
import csv
import hashlib
import sys
from pathlib import Path

try:
    from PIL import Image, ImageOps, ImageStat
except ImportError:
    sys.exit("Pillow required: pip install Pillow")

KNOWN_ROLES = {
    "identity", "nearest-cell", "anchor", "hairstyle", "outfit",
    "composition", "background", "prop", "style", "sketch",
    "lighting", "pose",
}
ASPECT_ROLES = {"composition", "background", "pose"}


def dhash(img):
    """64-bit difference hash on the EXIF-transposed greyscale."""
    g = img.convert("L").resize((9, 8))
    px = list(g.getdata())
    bits = 0
    for r in range(8):
        for c in range(8):
            bits = (bits << 1) | (1 if px[r * 9 + c] > px[r * 9 + c + 1] else 0)
    return bits


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("pack_csv")
    ap.add_argument("--max-refs", type=int, default=14,
                    help="generator's reference ceiling (state it in the plan)")
    ap.add_argument("--min-short-side", type=int, default=512)
    ap.add_argument("--target-aspect", default="9:16",
                    help="W:H of the output frame")
    ap.add_argument("--expect-first", default="",
                    help="role that must occupy slot 1 (e.g. nearest-cell)")
    ap.add_argument("--near-dup-distance", type=int, default=5)
    args = ap.parse_args()

    try:
        tw, th = (float(x) for x in args.target_aspect.split(":"))
        target_ar = tw / th
    except ValueError:
        sys.exit(f"bad --target-aspect {args.target_aspect!r}, want W:H")

    rows = list(csv.DictReader(open(args.pack_csv, newline="", encoding="utf-8")))
    if not rows:
        sys.exit("empty pack")
    base = Path(args.pack_csv).resolve().parent

    verdicts = []  # (order_label, verdict, [notes])
    orders = []
    roles = {}
    hashes = {}   # sha256 -> order
    dhashes = []  # (order, bits, flat)

    for i, row in enumerate(rows, 1):
        notes, verdict = [], "PASS"

        def bump(v, msg):
            nonlocal verdict
            rank = {"PASS": 0, "REVIEW": 1, "PENDING": 2, "FAIL": 3}
            if rank[v] > rank[verdict]:
                verdict = v
            notes.append(msg)

        raw_order = (row.get("order") or "").strip()
        try:
            order = int(raw_order)
        except ValueError:
            order = None
            bump("FAIL", f"order {raw_order!r} is not an integer")
        if order is not None:
            if order in orders:
                bump("FAIL", f"order {order} used twice; slot order is ambiguous")
            orders.append(order)
        label = f"slot {raw_order or i}"

        role = (row.get("role") or "").strip().lower()
        if not role:
            bump("FAIL", "no role: an unlabelled reference leaks everything in it")
        else:
            if role not in KNOWN_ROLES:
                bump("REVIEW", f"unknown role {role!r}; declare it in the plan or use a known role")
            if role in roles:
                bump("REVIEW",
                     f"role {role!r} already in slot {roles[role]}; same-job references "
                     "are averaged, not added — keep one or split the jobs in borrow text")
            else:
                roles[role] = order
            if args.expect_first and order == 1 and role != args.expect_first:
                bump("REVIEW",
                     f"slot 1 is {role!r}, plan expects {args.expect_first!r} first")

        if not (row.get("borrow") or "").strip():
            bump("PENDING", "no borrow text: what to take / ignore was never declared")

        eye = (row.get("eye") or "").strip().lower()
        if eye == "ng":
            bump("FAIL", "eye ng")
        elif eye != "ok":
            bump("PENDING", "no eye check: numbers cannot tell the picture matches its role")

        path_s = (row.get("path") or "").strip()
        path = Path(path_s)
        if not path.is_absolute():
            path = base / path
        if not path_s or not path.is_file():
            bump("FAIL", f"file not found: {path_s!r}")
            verdicts.append((label, verdict, notes))
            continue

        sha = hashlib.sha256(path.read_bytes()).hexdigest()
        if sha in hashes:
            bump("FAIL", f"byte-identical to slot {hashes[sha]}: a wasted slot that "
                         "double-weights one image")
        else:
            hashes[sha] = order

        try:
            with Image.open(path) as im:
                exif = im.getexif()
                orient = exif.get(274, 1) if exif else 1
                has_alpha = im.mode in ("RGBA", "LA") or (
                    im.mode == "P" and "transparency" in im.info)
                disp = ImageOps.exif_transpose(im)
                w, h = disp.size
                bits = dhash(disp)
                std = ImageStat.Stat(disp.convert("L")).stddev[0]
        except Exception as e:  # undecodable is a pack defect, not a crash
            bump("FAIL", f"undecodable image: {e}")
            verdicts.append((label, verdict, notes))
            continue

        notes.append(f"{w}x{h} display, role={role or '?'}")
        if orient != 1:
            bump("REVIEW", f"EXIF orientation {orient}: some pipelines ignore it and "
                           "condition on a sideways image; bake orientation into pixels")
        if has_alpha:
            bump("REVIEW", "alpha channel: compositing background (black/white) is "
                           "pipeline-chosen; flatten on the intended ground")
        short = min(w, h)
        if short < args.min_short_side // 2:
            bump("FAIL", f"short side {short}px < {args.min_short_side // 2}px floor: "
                         "identity/detail signal is mostly upscaling artefacts")
        elif short < args.min_short_side:
            bump("REVIEW", f"short side {short}px < {args.min_short_side}px: "
                           "usable only if the borrowed detail is coarse")
        if role in ASPECT_ROLES:
            ar = w / h
            if abs(ar - target_ar) / target_ar > 0.10:
                bump("REVIEW", f"aspect {ar:.2f} vs target {target_ar:.2f} "
                               f"({args.target_aspect}): {role} references with a "
                               "conflicting frame warp geometry; crop/letterbox first")
        flat = std < 5.0
        if flat:
            bump("REVIEW", "near-flat image: dHash is unreliable and the reference "
                           "carries almost no conditioning signal")
        for prev_order, prev_bits, prev_flat in dhashes:
            if flat or prev_flat:
                continue
            dist = bin(bits ^ prev_bits).count("1")
            if dist <= args.near_dup_distance:
                bump("REVIEW", f"near-duplicate of slot {prev_order} (dHash distance "
                               f"{dist}): same information twice; if they disagree "
                               "slightly the model averages the disagreement")
        dhashes.append((order, bits, flat))
        verdicts.append((label, verdict, notes))

    pack_notes = []
    if sorted(orders) != list(range(1, len(rows) + 1)):
        pack_notes.append(
            f"FAIL pack: orders {sorted(orders)} are not 1..{len(rows)}; "
            "the handed-over order cannot be reconstructed from the plan")
    if len(rows) > args.max_refs:
        pack_notes.append(
            f"FAIL pack: {len(rows)} references > ceiling {args.max_refs}; "
            "the generator will drop or blend the tail silently")

    counts = {"PASS": 0, "REVIEW": 0, "PENDING": 0, "FAIL": 0}
    for label, verdict, notes in verdicts:
        counts[verdict] += 1
        print(f"{verdict:7s} {label}: " + "; ".join(notes))
    for n in pack_notes:
        print(n)
        counts["FAIL"] += 1
    print(f"pack: {len(rows)} slots, max-refs={args.max_refs}, "
          f"min-short-side={args.min_short_side}, target={args.target_aspect}"
          + (f", expect-first={args.expect_first}" if args.expect_first else ""))
    print(" ".join(f"{k}={v}" for k, v in counts.items()))
    return 0 if counts["PASS"] == len(rows) and not pack_notes else 1


if __name__ == "__main__":
    sys.exit(main())

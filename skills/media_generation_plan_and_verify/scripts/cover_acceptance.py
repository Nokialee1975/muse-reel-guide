#!/usr/bin/env python3
"""Acceptance check for a cover / thumbnail image (one file, many crops).

Usage: cover_acceptance.py cover.jpg [items.csv] [--small-eye ok|ng]
       [--promise ok|ng] [--title-text TEXT] [--caption-text TEXT]
       [--preview-dir DIR] [--previous cover2.jpg ...]

A 9:16 cover is never shown only at 9:16. On a 1080x1920 file the
profile grid centre-crops to 3:4 (middle 1080x1440, ~240px lost top
and bottom), the feed preview to 4:5 (middle 1080x1350), some grids
still square (middle 1080x1080), and full-screen playback draws UI
over roughly the top 14%, bottom 35% and 6% at each side. Judging
the cover at full size on a monitor therefore approves a layout
nobody sees. This check closes the cover against the crops:

- File: aspect must be the declared canvas (default 9:16) within
  2% -- an off-ratio cover is cropped by the platform at an offset
  you did not choose. Width <720px REVIEW (soft at full screen),
  <420px FAIL. >8MB FAIL (API cover limit), alpha REVIEW (flatten
  it yourself, on your ground), EXIF orientation REVIEW (bake the
  pixels), CMYK FAIL.
- Items CSV declares what must survive: item,role,x0,y0,x1,y1 with
  role face|title|subject|logo and normalised 0..1 coordinates,
  plus optional font_px (title) and fg (title colour, #RRGGBB).
  No items declared is PENDING: placement cannot be verified from
  pixels alone, and an undeclared cover is an unchecked cover.
- Crop survival: an item crossing the 3:4 grid crop is FAIL (words
  or a head/chin cut in the grid, the surface that indexes the
  back catalogue). Crossing only the 4:5 feed crop is REVIEW,
  crossing only the square crop is REVIEW (some grids). Kissing a
  crop edge (<2% of height inside) is REVIEW: a one-pixel platform
  shift turns it into a cut. Side margin <6% of width REVIEW
  (UI column / edge clip), <2% FAIL.
- Playback UI: a title inside the bottom 35% or top 14% band is
  REVIEW even when it survives every crop -- it is readable in the
  grid and covered in the player (and vice versa at the top).
- Small-size legibility is arithmetic before it is taste: a grid
  tile is ~131pt wide on a 393pt phone, so title font renders at
  font_px * 131 / width points. Under 11pt (91px at 1080 wide)
  FAIL, under ~13pt (104px) REVIEW; aim 104-140px at 1080. Title
  text over ~12 full-width chars / 5 words REVIEW, over 20 chars
  FAIL -- shrink the words, never the type. Title repeating the
  caption verbatim is REVIEW (the pair should make one pitch).
- Face size at tile scale: face height under 15% of the grid tile
  height REVIEW, under 8% FAIL -- a full-body figure in a room is
  nobody at 131pt. (Face identity/likeness stays 第2/4弾.)
- Title contrast is measured against the actual pixels ringing
  the title box (median and the quartile nearest the fg luminance),
  not the declared ground: <3:1 FAIL, <4.5:1 REVIEW. A plate or
  outline is how you earn it; busy photo directly behind type is
  how you lose it at tile size first.
- Numbers cannot read the tile: --small-eye ok means a human read
  the generated previews (grid/feed/square crops at ~131px wide,
  --preview-dir) at arm's length and could tell subject and title.
  --promise ok means the cover's content actually appears in the
  body (a cover promising a scene/face/outfit the video never
  shows is FAIL however pretty). Missing either is PENDING,
  ng is FAIL. Identical/near-duplicate of a --previous cover is
  FAIL/REVIEW: a grid of repeats reads as one video reposted.

Exit 0 pass, 1 fail/pending/review, 2 input error.
"""
import argparse, csv, hashlib, os, sys

try:
    from PIL import Image
except ImportError:
    print("Pillow required: pip install pillow"); sys.exit(2)

# centre crops of a 9:16 canvas, as (top, bottom) fractions of height
CROPS = {  # name: (keep_top, keep_bottom, severity_if_crossed)
    "grid 3:4": (240 / 1920, 1 - 240 / 1920, "FAIL"),
    "feed 4:5": (285 / 1920, 1 - 285 / 1920, "REVIEW"),
    "square 1:1": (420 / 1920, 1 - 420 / 1920, "REVIEW"),
}
UI_TOP, UI_BOTTOM, UI_SIDE = 0.14, 0.65, 0.06  # playback bands
TILE_PT = 131.0  # ~393pt phone / 3 columns


def lum(rgb):
    def lin(c):
        c /= 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb[:3]
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast(l1, l2):
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def dhash(im):
    g = im.convert("L").resize((9, 8))
    px = list(g.getdata())
    bits = 0
    for r in range(8):
        for c in range(8):
            bits = (bits << 1) | (px[r * 9 + c] > px[r * 9 + c + 1])
    return bits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cover")
    ap.add_argument("items", nargs="?")
    ap.add_argument("--small-eye", choices=["ok", "ng"])
    ap.add_argument("--promise", choices=["ok", "ng"])
    ap.add_argument("--title-text", default="")
    ap.add_argument("--caption-text", default="")
    ap.add_argument("--preview-dir")
    ap.add_argument("--previous", nargs="*", default=[])
    ap.add_argument("--aspect", default="9:16")
    a = ap.parse_args()

    try:
        im = Image.open(a.cover); im.load()
    except Exception as e:
        print(f"input error: cannot open cover: {e}"); return 2
    W, H = im.size
    rows = []  # (status, item, message)

    def add(status, item, msg):
        rows.append((status, item, msg))

    # ---- file level ----
    try:
        aw, ah = (float(x) for x in a.aspect.split(":"))
    except Exception:
        print("input error: --aspect like 9:16"); return 2
    want = aw / ah
    if abs(W / H - want) / want > 0.02:
        add("FAIL", "file", f"aspect {W}x{H} != declared {a.aspect}: platform crops at its own offset")
    else:
        add("PASS", "file", f"{W}x{H} matches {a.aspect}")
    if W < 420:
        add("FAIL", "file", f"width {W}px < 420: soft everywhere, not just the tile")
    elif W < 720:
        add("REVIEW", "file", f"width {W}px < 720: soft full-screen")
    size = os.path.getsize(a.cover)
    if size > 8 * 1024 * 1024:
        add("FAIL", "file", f"{size/1e6:.1f}MB > 8MB cover limit")
    if im.mode in ("RGBA", "LA", "PA") or (im.mode == "P" and "transparency" in im.info):
        add("REVIEW", "file", "alpha channel: flatten on your chosen ground, not the platform's")
    if im.mode == "CMYK":
        add("FAIL", "file", "CMYK: convert to sRGB yourself")
    exif = im.getexif()
    if exif and exif.get(274, 1) not in (1, None):
        add("REVIEW", "file", f"EXIF orientation {exif.get(274)}: bake rotation into pixels")

    # ---- declared items ----
    items = []
    if a.items:
        try:
            with open(a.items, newline="", encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    items.append(r)
        except Exception as e:
            print(f"input error: items csv: {e}"); return 2
    if not items:
        add("PENDING", "items", "no items declared: face/title placement unverified")
    seen = set()
    for r in items:
        name = (r.get("item") or "?").strip()
        role = (r.get("role") or "").strip().lower()
        if name in seen:
            print(f"input error: duplicate item {name}"); return 2
        seen.add(name)
        try:
            x0, y0, x1, y1 = (float(r[k]) for k in ("x0", "y0", "x1", "y1"))
        except Exception:
            print(f"input error: {name} needs numeric x0,y0,x1,y1 (0..1)"); return 2
        if not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1):
            add("FAIL", name, f"box ({x0},{y0})-({x1},{y1}) outside canvas or empty"); continue
        worst = "PASS"; notes = []
        for crop, (top, bot, sev) in CROPS.items():
            if y0 < top or y1 > bot:
                notes.append(f"crosses {crop} crop (keeps y {top:.3f}..{bot:.3f})")
                if sev == "FAIL" or worst == "PASS":
                    worst = sev
            elif min(y0 - top, bot - y1) < 0.02:
                notes.append(f"kisses {crop} crop edge (<2% inside)")
                if worst == "PASS":
                    worst = "REVIEW"
        side = min(x0, 1 - x1)
        if side < 0.02:
            notes.append(f"side margin {side:.1%} < 2%"); worst = "FAIL"
        elif side < UI_SIDE:
            notes.append(f"side margin {side:.1%} < 6% UI band")
            if worst == "PASS":
                worst = "REVIEW"
        if role == "title" and (y0 < UI_TOP or y1 > UI_BOTTOM):
            notes.append("title in playback UI band (top 14% / bottom 35%)")
            if worst == "PASS":
                worst = "REVIEW"
        if role == "face":
            tile_h = CROPS["grid 3:4"][1] - CROPS["grid 3:4"][0]
            frac = (y1 - y0) / tile_h
            if frac < 0.08:
                notes.append(f"face {frac:.0%} of tile height < 8%: nobody at tile size"); worst = "FAIL"
            elif frac < 0.15:
                notes.append(f"face {frac:.0%} of tile height < 15%: small at tile size")
                if worst == "PASS":
                    worst = "REVIEW"
            else:
                notes.append(f"face {frac:.0%} of tile height")
        if role == "title":
            fp = (r.get("font_px") or "").strip()
            if fp:
                try:
                    pt = float(fp) * TILE_PT / W
                except ValueError:
                    print(f"input error: {name} font_px not numeric"); return 2
                if pt < 11:
                    notes.append(f"font renders {pt:.1f}pt on tile < 11pt floor"); worst = "FAIL"
                elif pt < 13:
                    notes.append(f"font renders {pt:.1f}pt on tile, aim >=13pt")
                    if worst == "PASS":
                        worst = "REVIEW"
                else:
                    notes.append(f"font renders {pt:.1f}pt on tile")
            else:
                notes.append("font_px undeclared: small-size legibility unverified")
                if worst == "PASS":
                    worst = "PENDING"
            fg = (r.get("fg") or "").strip()
            if fg.startswith("#") and len(fg) == 7:
                try:
                    fg_rgb = tuple(int(fg[i:i+2], 16) for i in (1, 3, 5))
                except ValueError:
                    fg_rgb = None
                if fg_rgb:
                    ring = []
                    rgb = im.convert("RGB")
                    bx0, by0, bx1, by1 = int(x0*W), int(y0*H), int(x1*W), int(y1*H)
                    pad = max(4, int(0.01 * W))
                    for x in range(max(0, bx0-pad), min(W, bx1+pad), 7):
                        for y in (max(0, by0-pad), min(H-1, by1+pad)):
                            ring.append(lum(rgb.getpixel((x, y))))
                    for y in range(max(0, by0-pad), min(H, by1+pad), 7):
                        for x in (max(0, bx0-pad), min(W-1, bx1+pad)):
                            ring.append(lum(rgb.getpixel((x, y))))
                    ring.sort()
                    med = ring[len(ring)//2]
                    # quartile of background luminance nearest the fg: the
                    # part of the ground where letters disappear first
                    near = ring[len(ring)*3//4] if lum(fg_rgb) > med else ring[len(ring)//4]
                    c_med, c_near = contrast(lum(fg_rgb), med), contrast(lum(fg_rgb), near)
                    if c_near < 3:
                        notes.append(f"title contrast vs ring quartile {c_near:.1f}:1 < 3:1 (median {c_med:.1f}:1)")
                        worst = "FAIL"
                    elif c_near < 4.5:
                        notes.append(f"title contrast vs ring quartile {c_near:.1f}:1 < 4.5:1 (median {c_med:.1f}:1)")
                        if worst == "PASS":
                            worst = "REVIEW"
                    else:
                        notes.append(f"title contrast {c_near:.1f}:1 vs ring quartile")
        add(worst, name, f"[{role or '?'}] " + ("; ".join(notes) if notes else "inside every crop"))

    # ---- title text ----
    if a.title_text:
        t = a.title_text.strip()
        wide = sum(1 if ord(c) > 0x2E7F else 0.5 for c in t if not c.isspace())
        words = len(t.split())
        if wide > 20:
            add("FAIL", "title-text", f"~{wide:.0f} full-width chars: a sentence, not a cover title")
        elif wide > 12 or words > 5:
            add("REVIEW", "title-text", f"~{wide:.0f} full-width chars / {words} words: shorten, do not shrink type")
        else:
            add("PASS", "title-text", f"~{wide:.0f} full-width chars")
        if a.caption_text and t == a.caption_text.strip():
            add("REVIEW", "title-text", "repeats caption verbatim: cover+caption should make one pitch")

    # ---- previous covers: grid repeats ----
    if a.previous:
        h0 = dhash(im)
        sha0 = hashlib.sha256(open(a.cover, "rb").read()).hexdigest()
        for p in a.previous:
            try:
                pim = Image.open(p); pim.load()
            except Exception as e:
                print(f"input error: previous {p}: {e}"); return 2
            if hashlib.sha256(open(p, "rb").read()).hexdigest() == sha0:
                add("FAIL", "previous", f"identical to {os.path.basename(p)}: grid repeat")
            else:
                d = bin(h0 ^ dhash(pim)).count("1")
                if d <= 6:
                    add("REVIEW", "previous", f"near-duplicate of {os.path.basename(p)} (dHash {d}/64)")

    # ---- previews for the small-eye check ----
    if a.preview_dir:
        os.makedirs(a.preview_dir, exist_ok=True)
        rgb = im.convert("RGB")
        for crop, (top, bot, _) in CROPS.items():
            tile = rgb.crop((0, int(top*H), W, int(bot*H)))
            tile.resize((131, max(1, round(131 * tile.height / tile.width)))).save(
                os.path.join(a.preview_dir, crop.split()[0] + "-131px.png"))
        add("NOTE", "preview", f"tile previews written to {a.preview_dir} (read them before --small-eye ok)")

    # ---- human checks ----
    if a.small_eye == "ng":
        add("FAIL", "small-eye", "tile previews unreadable at arm's length")
    elif a.small_eye == "ok":
        add("PASS", "small-eye", "tile previews read at ~131px")
    else:
        add("PENDING", "small-eye", "no small-size eye check (use --preview-dir, then declare)")
    if a.promise == "ng":
        add("FAIL", "promise", "cover promises content the body does not show")
    elif a.promise == "ok":
        add("PASS", "promise", "cover content appears in body")
    else:
        add("PENDING", "promise", "cover-vs-body promise undeclared")

    order = {"FAIL": 0, "PENDING": 1, "REVIEW": 2, "PASS": 3, "NOTE": 4}
    for status, item, msg in sorted(rows, key=lambda r: order[r[0]]):
        print(f"{status:7s} {item}: {msg}")
    counts = {s: sum(1 for r in rows if r[0] == s) for s in order}
    print(" ".join(f"{s}={counts[s]}" for s in ("PASS", "REVIEW", "PENDING", "FAIL")))
    return 0 if counts["FAIL"] == counts["PENDING"] == counts["REVIEW"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

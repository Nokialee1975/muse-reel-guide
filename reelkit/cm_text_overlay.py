#!/usr/bin/env python3
"""Render CM telop text as transparent PNG overlays, one config entry per text.

Each text entry can independently set font, size, position, anchor, colours,
box padding, line spacing, letter spacing and display timing. Rendering with
Pillow (instead of ffmpeg drawtext) keeps Japanese glyphs intact for every
font and makes the exact pixels previewable before compositing.
"""
import argparse
import json
import os
from PIL import Image, ImageDraw, ImageFont

FONT_FILES = {
    1: "ZenMaruGothic-Black.ttf",
    "zen_maru_black": "ZenMaruGothic-Black.ttf",
    2: "RocknRollOne-Regular.ttf",
    "rocknroll": "RocknRollOne-Regular.ttf",
    3: "YuseiMagic-Regular.ttf",
    "yusei_magic": "YuseiMagic-Regular.ttf",
    4: "KaiseiDecol-Bold.ttf",
    "kaisei_decol": "KaiseiDecol-Bold.ttf",
    5: "ShipporiMincho-Bold.ttf",
    "shippori_mincho": "ShipporiMincho-Bold.ttf",
    6: "ZenKurenaido-Regular.ttf",
    "zen_kurenaido": "ZenKurenaido-Regular.ttf",
}
FONT_DIRS = [
    os.path.expanduser("~/workspace/fonts/free_fonts_100_20261218/files/google"),
    os.path.expanduser("~/workspace/custom-skills/reelkit/assets/fonts"),
]


def resolve_font(spec, size):
    if isinstance(spec, str) and os.path.isfile(os.path.expanduser(spec)):
        path = os.path.expanduser(spec)
    else:
        name = FONT_FILES.get(spec) or FONT_FILES.get(str(spec))
        if not name:
            raise ValueError(f"unknown font: {spec!r}")
        path = next((os.path.join(d, name) for d in FONT_DIRS
                     if os.path.isfile(os.path.join(d, name))), None)
        if not path:
            raise FileNotFoundError(f"font file not found: {name}")
    return ImageFont.truetype(path, size)


def text_size(draw, text, font, letter_spacing):
    lines = text.split("\n")
    widths = []
    for line in lines:
        w = sum(draw.textlength(ch, font=font) for ch in line)
        if len(line) > 1:
            w += letter_spacing * (len(line) - 1)
        widths.append(w)
    ascent, descent = font.getmetrics()
    return max(widths or [0]), ascent + descent, lines


def draw_spaced(draw, xy, line, font, fill, letter_spacing):
    x, y = xy
    for ch in line:
        draw.text((x, y), ch, font=font, fill=fill)
        x += draw.textlength(ch, font=font) + letter_spacing


def render_entry(entry, canvas_size):
    """entry keys: text, font, font_size, x, y, anchor (tl/tc/tr/ml/mc/mr/bl/bc/br),
    color, box_color, box_opacity, pad_x, pad_y, line_spacing, letter_spacing,
    max_width (auto-shrink font_size until the widest line fits)."""
    width, height = canvas_size
    size = int(entry.get("font_size", 58))
    letter_spacing = float(entry.get("letter_spacing", 0))
    probe = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    while True:
        font = resolve_font(entry.get("font", 1), size)
        tw, line_h, lines = text_size(probe, entry["text"], font, letter_spacing)
        if not entry.get("max_width") or tw <= entry["max_width"] or size <= 12:
            break
        size -= 2
    line_spacing = float(entry.get("line_spacing", 1.15))
    block_h = line_h + (len(lines) - 1) * line_h * line_spacing
    pad_x = float(entry.get("pad_x", 20))
    pad_y = float(entry.get("pad_y", 14))
    box_w, box_h = tw + pad_x * 2, block_h + pad_y * 2
    anchor = entry.get("anchor", "tl")
    x, y = float(entry.get("x", 54)), float(entry.get("y", 1620))
    left = x - (box_w / 2 if anchor[1] == "c" else box_w if anchor[1] == "r" else 0)
    top = y - (box_h / 2 if anchor[0] == "m" else box_h if anchor[0] == "b" else 0)
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    if entry.get("box_color", "white"):
        r, g, b = Image.new("RGB", (1, 1), entry.get("box_color", "white")).getpixel((0, 0))
        alpha = int(255 * float(entry.get("box_opacity", 0.85)))
        draw.rounded_rectangle([left, top, left + box_w, top + box_h],
                               radius=float(entry.get("box_radius", 10)),
                               fill=(r, g, b, alpha))
    color = entry.get("color", "black")
    ty = top + pad_y
    for line in lines:
        lw = sum(draw.textlength(ch, font=font) for ch in line)
        if len(line) > 1:
            lw += letter_spacing * (len(line) - 1)
        align = entry.get("align", "left")
        tx = left + pad_x + ((tw - lw) / 2 if align == "center"
                             else tw - lw if align == "right" else 0)
        draw_spaced(draw, (tx, ty), line, font, color, letter_spacing)
        ty += line_h * line_spacing
    return img, {"id": entry.get("id"), "font_size_used": size,
                 "box": [round(left), round(top), round(box_w), round(box_h)],
                 "start": entry.get("start"), "end": entry.get("end")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--preview", help="optional preview PNG over a grey canvas")
    args = ap.parse_args()
    cfg = json.load(open(args.config, encoding="utf-8"))
    canvas = (cfg.get("width", 1080), cfg.get("height", 1920))
    os.makedirs(args.out_dir, exist_ok=True)
    preview = Image.new("RGBA", canvas, (90, 90, 90, 255))
    report = []
    for i, entry in enumerate(cfg["texts"]):
        img, info = render_entry(entry, canvas)
        name = f"{entry.get('id', f'text_{i+1}')}.png"
        img.save(os.path.join(args.out_dir, name))
        info["file"] = name
        report.append(info)
        preview.alpha_composite(img)
    if args.preview:
        preview.convert("RGB").save(args.preview)
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

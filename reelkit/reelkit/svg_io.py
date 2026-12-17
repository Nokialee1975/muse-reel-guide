"""SVG入出力: reelkitの図形をSVGで書き出し、SVGを図形として読み込む。

- 入力: load_svg_layer(path, size) — SVGファイルを透過RGBA画像に変換する。
  対応するSVGの部分集合: polygon / polyline / rect / circle / ellipse /
  path(M L H V C S Q T Z, 絶対・相対) / g の入れ子 / transform /
  fill / stroke / fill-opacity / style属性。ベジェは直線で近似して描く。
- 出力: export_default_designs() — 今のパターンがコード内で描いている
  図形を、そのままの形・色でSVGファイルに書き出す。書き出したSVGが
  各パターンのデフォルトデザインになる。
- 動きはプログラム、デザインはSVG、という分離の土台。
  パターンへの組み込み (design / svg_path 引数) は別途行う。
"""
import math
import os
import re
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
DESIGNS_DIR = os.path.join(HERE, "designs")

# パターンの色 (core.py / boosted.py と同じ値)
NAVY = (22, 33, 62)
GOLD = (184, 147, 63)
WHITE = (255, 255, 255)
NEON_PINK = (255, 43, 166)
PEACH = (252, 196, 128)
PEACH_LIGHT = (253, 220, 170)
FRAME_PINK = (255, 214, 210)
STRIPE_YELLOW = (247, 179, 0)
STRIPE_DARK = (33, 33, 33)
DISC_CYAN = (0, 180, 246)
DISC_DARK = (33, 33, 33)


def _hex(rgb):
    return "#%02x%02x%02x" % rgb


# ---------------------------------------------------------------- SVG 入力
NAMED = {
    "none": None, "white": (255, 255, 255), "black": (0, 0, 0),
    "red": (255, 0, 0), "navy": (22, 33, 62), "gold": (184, 147, 63),
}


def parse_color(s):
    if s is None:
        return None
    s = s.strip().lower()
    if s in NAMED:
        return NAMED[s]
    m = re.match(r"#([0-9a-f]{3})$", s)
    if m:
        h = m.group(1)
        return tuple(int(c * 2, 16) for c in h)
    m = re.match(r"#([0-9a-f]{6})$", s)
    if m:
        h = m.group(1)
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    m = re.match(r"rgb\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)", s)
    if m:
        return tuple(int(v) for v in m.groups())
    return None


def parse_style(el):
    style = {}
    raw = el.get("style", "")
    for part in raw.split(";"):
        if ":" in part:
            k, v = part.split(":", 1)
            style[k.strip()] = v.strip()
    return style


def mat_identity():
    return (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


def mat_mul(a, b):
    a1, b1, c1, d1, e1, f1 = a
    a2, b2, c2, d2, e2, f2 = b
    return (a1 * a2 + c1 * b2, b1 * a2 + d1 * b2,
            a1 * c2 + c1 * d2, b1 * c2 + d1 * d2,
            a1 * e2 + c1 * f2 + e1, b1 * e2 + d1 * f2 + f1)


def mat_apply(m, x, y):
    a, b, c, d, e, f = m
    return (a * x + c * y + e, b * x + d * y + f)


def parse_transform(s):
    m = mat_identity()
    if not s:
        return m
    for name, args in re.findall(r"(\w+)\s*\(([^)]*)\)", s):
        vals = [float(v) for v in re.split(r"[\s,]+", args.strip()) if v]
        if name == "translate":
            tx = vals[0]
            ty = vals[1] if len(vals) > 1 else 0.0
            t = (1, 0, 0, 1, tx, ty)
        elif name == "scale":
            sx = vals[0]
            sy = vals[1] if len(vals) > 1 else sx
            t = (sx, 0, 0, sy, 0, 0)
        elif name == "rotate":
            a = math.radians(vals[0])
            cos_a, sin_a = math.cos(a), math.sin(a)
            if len(vals) >= 3:
                cx, cy = vals[1], vals[2]
                t = mat_mul(mat_mul((1, 0, 0, 1, cx, cy),
                                    (cos_a, sin_a, -sin_a, cos_a, 0, 0)),
                            (1, 0, 0, 1, -cx, -cy))
            else:
                t = (cos_a, sin_a, -sin_a, cos_a, 0, 0)
        elif name == "matrix" and len(vals) == 6:
            t = tuple(vals)
        else:
            continue
        m = mat_mul(m, t)
    return m


def cubic(p0, p1, p2, p3, n=24):
    pts = []
    for i in range(n + 1):
        t = i / n
        mt = 1 - t
        x = (mt ** 3 * p0[0] + 3 * mt * mt * t * p1[0]
             + 3 * mt * t * t * p2[0] + t ** 3 * p3[0])
        y = (mt ** 3 * p0[1] + 3 * mt * mt * t * p1[1]
             + 3 * mt * t * t * p2[1] + t ** 3 * p3[1])
        pts.append((x, y))
    return pts


def quad(p0, p1, p2, n=16):
    pts = []
    for i in range(n + 1):
        t = i / n
        mt = 1 - t
        x = mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0]
        y = mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]
        pts.append((x, y))
    return pts


def flatten_path(d):
    """SVG path の d属性をポリラインのリストにほどく。"""
    tokens = re.findall(r"[MmLlHhVvCcSsQqTtZzAa]|-?\d*\.?\d+(?:e[-+]?\d+)?",
                        d)
    polylines = []
    cur = []
    x = y = 0.0
    sx = sy = 0.0
    cmd = None
    i = 0
    prev_cubic_ctrl = None
    prev_quad_ctrl = None

    def flush():
        nonlocal cur
        if len(cur) >= 2:
            polylines.append(cur)
        cur = []

    def num():
        nonlocal i
        v = float(tokens[i])
        i += 1
        return v

    while i < len(tokens):
        tok = tokens[i]
        if tok.isalpha():
            cmd = tok
            i += 1
            if cmd in "Zz":
                if cur:
                    cur.append((sx, sy))
                flush()
                x, y = sx, sy
                prev_cubic_ctrl = prev_quad_ctrl = None
            continue
        if cmd is None:
            i += 1
            continue
        rel = cmd.islower()
        c = cmd.upper()
        if c == "M":
            nx, ny = num(), num()
            if rel:
                nx, ny = x + nx, y + ny
            flush()
            cur = [(nx, ny)]
            x, y, sx, sy = nx, ny, nx, ny
            cmd = "l" if rel else "L"
            prev_cubic_ctrl = prev_quad_ctrl = None
        elif c == "L":
            nx, ny = num(), num()
            if rel:
                nx, ny = x + nx, y + ny
            cur.append((nx, ny))
            x, y = nx, ny
            prev_cubic_ctrl = prev_quad_ctrl = None
        elif c == "H":
            nx = num()
            if rel:
                nx = x + nx
            cur.append((nx, y))
            x = nx
            prev_cubic_ctrl = prev_quad_ctrl = None
        elif c == "V":
            ny = num()
            if rel:
                ny = y + ny
            cur.append((x, ny))
            y = ny
            prev_cubic_ctrl = prev_quad_ctrl = None
        elif c == "C":
            x1, y1, x2, y2, nx, ny = (num(), num(), num(),
                                      num(), num(), num())
            if rel:
                x1, y1, x2, y2, nx, ny = (x + x1, y + y1, x + x2,
                                          y + y2, x + nx, y + ny)
            pts = cubic((x, y), (x1, y1), (x2, y2), (nx, ny))
            cur.extend(pts[1:])
            prev_cubic_ctrl = (x2, y2)
            prev_quad_ctrl = None
            x, y = nx, ny
        elif c == "S":
            x2, y2, nx, ny = num(), num(), num(), num()
            if rel:
                x2, y2, nx, ny = x + x2, y + y2, x + nx, y + ny
            if prev_cubic_ctrl is not None:
                x1 = 2 * x - prev_cubic_ctrl[0]
                y1 = 2 * y - prev_cubic_ctrl[1]
            else:
                x1, y1 = x, y
            pts = cubic((x, y), (x1, y1), (x2, y2), (nx, ny))
            cur.extend(pts[1:])
            prev_cubic_ctrl = (x2, y2)
            prev_quad_ctrl = None
            x, y = nx, ny
        elif c == "Q":
            x1, y1, nx, ny = num(), num(), num(), num()
            if rel:
                x1, y1, nx, ny = x + x1, y + y1, x + nx, y + ny
            pts = quad((x, y), (x1, y1), (nx, ny))
            cur.extend(pts[1:])
            prev_quad_ctrl = (x1, y1)
            prev_cubic_ctrl = None
            x, y = nx, ny
        elif c == "T":
            nx, ny = num(), num()
            if rel:
                nx, ny = x + nx, y + ny
            if prev_quad_ctrl is not None:
                x1 = 2 * x - prev_quad_ctrl[0]
                y1 = 2 * y - prev_quad_ctrl[1]
            else:
                x1, y1 = x, y
            pts = quad((x, y), (x1, y1), (nx, ny))
            cur.extend(pts[1:])
            prev_quad_ctrl = (x1, y1)
            prev_cubic_ctrl = None
            x, y = nx, ny
        elif c == "A":
            rx, ry, rot, large, sweep, nx, ny = (num(), num(), num(),
                                                  num(), num(), num(), num())
            if rel:
                nx, ny = x + nx, y + ny
            cur.append((nx, ny))
            x, y = nx, ny
            prev_cubic_ctrl = prev_quad_ctrl = None
        else:
            i += 1
    flush()
    return polylines


def tag_local(tag):
    return tag.rsplit("}", 1)[-1]


def draw_element(draw, el, matrix, fill_inherited, scale):
    style = parse_style(el)
    fill = el.get("fill", style.get("fill", fill_inherited))
    stroke = el.get("stroke", style.get("stroke"))
    try:
        sw = float(el.get("stroke-width", style.get("stroke-width", "1")))
    except ValueError:
        sw = 1.0
    opacity = el.get("fill-opacity", style.get("fill-opacity", "1"))
    try:
        alpha = int(255 * float(opacity))
    except ValueError:
        alpha = 255
    color = parse_color(fill)
    stroke_color = parse_color(stroke) if stroke else None
    m = mat_mul(matrix, parse_transform(el.get("transform", "")))
    t = tag_local(el.tag)

    def tx(pts):
        return [tuple(mat_apply(m, px * scale, py * scale)) for px, py in pts]

    if t in ("g", "svg"):
        for child in el:
            draw_element(draw, child, m, fill, scale)
        return

    if t == "text":
        # SVGテキスト (CTAの文言など)。x/y はベースライン、text-anchor で寄せ。
        from .core import load_font, SANS_QUERY, SERIF_BOLD_QUERY
        text = "".join(el.itertext())
        if not text:
            return
        size_px = float(el.get("font-size", style.get("font-size", "48")))
        fam = (el.get("font-family", style.get("font-family", "")) or ""
               ).lower()
        weight = (el.get("font-weight", style.get("font-weight", "")) or ""
                  ).lower()
        bold = weight in ("bold", "700", "800", "900")
        if ("sans" in fam or "arial" in fam or "helvetica" in fam
                or fam == ""):
            # sans-serif (既定もこちら)。"sans-serif" は "serif" を含むので
            # 先に判定すること。
            query = ("Liberation Sans:style=Bold" if bold else SANS_QUERY)
        elif "serif" in fam:
            query = (SERIF_BOLD_QUERY if bold
                     else "Liberation Serif:style=Regular")
        else:
            query = ("Liberation Sans:style=Bold" if bold else SANS_QUERY)
        mat_scale = math.hypot(m[0], m[1])
        font = load_font(query, max(8, int(size_px * scale * mat_scale)))
        px, py = mat_apply(m, float(el.get("x", 0)) * scale,
                           float(el.get("y", 0)) * scale)
        anchor_x = {"start": "l", "middle": "m", "end": "r"}.get(
            el.get("text-anchor", style.get("text-anchor", "start")), "l")
        if color is not None:
            draw.text((px, py), text, font=font, fill=color + (alpha,),
                      anchor=anchor_x + "s")
        return

    if color is not None:
        rgba = color + (alpha,)
        if t == "polygon":
            pts = [(float(a), float(b)) for a, b in
                   re.findall(r"(-?\d*\.?\d+)[,\s]+(-?\d*\.?\d+)",
                              el.get("points", ""))]
            if len(pts) >= 3:
                draw.polygon(tx(pts), fill=rgba)
        elif t == "polyline":
            pts = [(float(a), float(b)) for a, b in
                   re.findall(r"(-?\d*\.?\d+)[,\s]+(-?\d*\.?\d+)",
                              el.get("points", ""))]
            if len(pts) >= 2:
                draw.line(tx(pts), fill=rgba, width=max(1, int(sw * scale)))
        elif t == "rect":
            x, y = float(el.get("x", 0)), float(el.get("y", 0))
            w, h = float(el.get("width", 0)), float(el.get("height", 0))
            rx = float(el.get("rx", el.get("ry", 0) or 0))
            x0, y0 = mat_apply(m, x * scale, y * scale)
            x1, y1 = mat_apply(m, (x + w) * scale, (y + h) * scale)
            if rx > 0 and m[1] == 0 and m[2] == 0:
                # 角丸 (回転なしの場合のみ)
                draw.rounded_rectangle(
                    [x0, y0, x1, y1], radius=rx * scale * math.hypot(m[0], m[3]),
                    fill=rgba)
            else:
                pts = tx([(x, y), (x + w, y), (x + w, y + h), (x, y + h)])
                draw.polygon(pts, fill=rgba)
        elif t == "circle":
            cx, cy, r = (float(el.get("cx", 0)), float(el.get("cy", 0)),
                         float(el.get("r", 0)))
            x0, y0 = mat_apply(m, (cx - r) * scale, (cy - r) * scale)
            x1, y1 = mat_apply(m, (cx + r) * scale, (cy + r) * scale)
            draw.ellipse([x0, y0, x1, y1], fill=rgba)
        elif t == "ellipse":
            cx, cy = float(el.get("cx", 0)), float(el.get("cy", 0))
            rx, ry = float(el.get("rx", 0)), float(el.get("ry", 0))
            pts = []
            for k in range(49):
                a = 2 * math.pi * k / 48
                pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
            draw.polygon(tx(pts), fill=rgba)
        elif t == "path":
            for line in flatten_path(el.get("d", "")):
                if len(line) >= 3:
                    draw.polygon(tx(line), fill=rgba)

    if stroke_color is not None and sw > 0:
        rgba = stroke_color + (alpha,)
        width = max(1, int(sw * scale))
        if t == "polygon":
            pts = [(float(a), float(b)) for a, b in
                   re.findall(r"(-?\d*\.?\d+)[,\s]+(-?\d*\.?\d+)",
                              el.get("points", ""))]
            if len(pts) >= 3:
                closed = tx(pts) + [tx(pts)[0]]
                draw.line(closed, fill=rgba, width=width, joint="curve")
        elif t == "path":
            for line in flatten_path(el.get("d", "")):
                if len(line) >= 2:
                    draw.line(tx(line), fill=rgba, width=width,
                              joint="curve")
        elif t == "rect":
            x, y = float(el.get("x", 0)), float(el.get("y", 0))
            w, h = float(el.get("width", 0)), float(el.get("height", 0))
            rx = float(el.get("rx", el.get("ry", 0) or 0))
            x0, y0 = mat_apply(m, x * scale, y * scale)
            x1, y1 = mat_apply(m, (x + w) * scale, (y + h) * scale)
            if rx > 0 and m[1] == 0 and m[2] == 0:
                draw.rounded_rectangle(
                    [x0, y0, x1, y1],
                    radius=rx * scale * math.hypot(m[0], m[3]),
                    outline=rgba, width=width)
            else:
                pts = tx([(x, y), (x + w, y), (x + w, y + h), (x, y + h),
                          (x, y)])
                draw.line(pts, fill=rgba, width=width, joint="curve")
        elif t == "circle":
            cx, cy, r = (float(el.get("cx", 0)), float(el.get("cy", 0)),
                         float(el.get("r", 0)))
            x0, y0 = mat_apply(m, (cx - r) * scale, (cy - r) * scale)
            x1, y1 = mat_apply(m, (cx + r) * scale, (cy + r) * scale)
            draw.ellipse([x0, y0, x1, y1], outline=rgba, width=width)


def load_svg_layer(path, size=(720, 720)):
    """SVGファイルを透過RGBA画像として読み込む。viewBoxに合わせて拡縮。"""
    tree = ET.parse(path)
    root = tree.getroot()
    vb = root.get("viewBox")
    if vb:
        _, _, vw, vh = [float(v) for v in vb.split()]
    else:
        vw = float(root.get("width", size[0]))
        vh = float(root.get("height", size[1]))
    scale = min(size[0] / vw, size[1] / vh)
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    base = mat_identity()
    ox = (size[0] - vw * scale) / 2
    oy = (size[1] - vh * scale) / 2
    base = mat_mul((1, 0, 0, 1, ox, oy), base)
    for child in root:
        draw_element(draw, child, base, "black", scale)
    return img


# ---------------------------------------------------------------- SVG 出力
def _svg_doc(viewBox, body, title=""):
    t = f'  <title>{title}</title>\n' if title else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" '
            f'viewBox="{viewBox}">\n{t}{body}</svg>\n')


def _polygon(points, fill):
    pts = " ".join(f"{x:.0f},{y:.0f}" for x, y in points)
    return f'  <polygon points="{pts}" fill="{_hex(fill)}"/>\n'


def _rect(x, y, w, h, fill):
    return (f'  <rect x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" '
            f'height="{h:.0f}" fill="{_hex(fill)}"/>\n')


def _heart_path_d(cx=360, cy=540, width=560, height=500, n=120):
    """neon_pulse と同じパラメトリックハート曲線を path の d属性にする。"""
    xs, ys = [], []
    for k in range(n):
        t = 2 * math.pi * k / n
        xs.append(16 * math.sin(t) ** 3)
        ys.append(13 * math.cos(t) - 5 * math.cos(2 * t)
                  - 2 * math.cos(3 * t) - math.cos(4 * t))
    xmin, xmax = min(xs), max(xs)
    ymin, ymax = min(ys), max(ys)
    d = []
    for x, y in zip(xs, ys):
        px = cx - width / 2 + (x - xmin) / (xmax - xmin) * width
        py = cy + height / 2 - (y - ymin) / (ymax - ymin) * height
        d.append(f"{'M' if not d else 'L'}{px:.1f},{py:.1f}")
    return " ".join(d) + " Z"


def export_default_designs(out_dir=DESIGNS_DIR):
    """今のパターンの図形をデフォルトデザインSVGとして書き出す。

    形・色は各パターンのコードと同じ値。戻り値は {名前: パス}。
    """
    os.makedirs(out_dir, exist_ok=True)
    made = {}

    # triangle_rise の三角3つ (wipes.py: apex_y=i*0.45, base_y=i*0.45+0.62,
    # 幅 0.95W)。720x1280。
    tris = []
    for i, col in enumerate((WHITE, NAVY, GOLD)):
        apex_y, base_y = i * 0.45 * 1280, (i * 0.45 + 0.62) * 1280
        hw = 0.95 * 720
        tris.append(_polygon([(360, apex_y), (360 + hw, base_y),
                              (360 - hw, base_y)], col))
    made["triangles"] = _write(
        out_dir, "triangles.svg", "0 0 720 1280", "".join(tris),
        "triangle_rise の三角3つ (白・紺・金)")

    # chevron_wipe のシェブロン帯3つ (wipes.py: _chevron_band, dip=100,
    # 帯の高さは curtain_h/3、curtain_h=1.05*1280)。720x1344。
    bands = []
    bounds = [0, 448, 896, 1344]
    for j, col in enumerate((NAVY, GOLD, WHITE)):
        top, bot = bounds[j], bounds[j + 1]
        if j == 0:
            pts = [(0, top), (720, top)]
        else:
            pts = [(0, top), (360, top + 100), (720, top)]
        pts += [(720, bot), (360, bot + 100), (0, bot)]
        bands.append(_polygon(pts, col))
    made["chevron_bands"] = _write(
        out_dir, "chevron_bands.svg", "0 0 720 1444", "".join(bands),
        "chevron_wipe のシェブロン帯3つ (紺・金・白)")

    # 両端透過版: 透過は動き側のマスクではなくSVG素材側に持たせる。
    # 縦ストリップの fill-opacity で左右150pxをなめらかに透かす
    # (読み込み側が mask / linearGradient 未対応のため)。
    fade_bands = []
    for j, col in enumerate((NAVY, GOLD, WHITE)):
        top, bot = bounds[j], bounds[j + 1]
        for x0 in range(0, 720, 10):
            x1 = x0 + 10
            xc = (x0 + x1) / 2
            dist = min(xc, 720 - xc)
            if dist >= 150:
                op = 1.0
            else:
                op = 0.5 - 0.5 * math.cos(math.pi * dist / 150)
            if op <= 0.001:
                continue
            def _ty(x, top=top, j=j):
                return top if j == 0 else top + 100 * (1 - abs(x - 360) / 360)
            def _by(x, bot=bot):
                return bot + 100 * (1 - abs(x - 360) / 360)
            pts = [(x0, _ty(x0)), (x1, _ty(x1)), (x1, _by(x1)), (x0, _by(x0))]
            pts_s = " ".join(f"{x:.0f},{y:.0f}" for x, y in pts)
            fade_bands.append(
                f'  <polygon points="{pts_s}" fill="{_hex(col)}" '
                f'fill-opacity="{op:.3f}"/>\n')
    made["chevron_bands_fade"] = _write(
        out_dir, "chevron_bands_fade.svg", "0 0 720 1444",
        "".join(fade_bands),
        "chevron_wipe 両端透過シェブロン帯3つ (紺・金・白)")

    # neon_pulse のハート (boosted.py: _heart_points と同じ曲線)。
    # アウトラインなので stroke で書き出す。
    d = _heart_path_d()
    body = (f'  <path d="{d}" fill="none" stroke="{_hex(NEON_PINK)}" '
            f'stroke-width="12"/>\n')
    made["heart_outline"] = _write(
        out_dir, "heart_outline.svg", "0 0 720 1280", body,
        "neon_pulse のネオンハート (アウトライン)")

    # spin_frame の枠 (boosted.py: _spin_card。620x1020、桃の外枠+
    # 白の内枠。内側は写真が入るので透明に抜くため、枠は4本の辺で描く)。
    body = _rect(50, 130, 620, 1020, PEACH)
    body += _rect(76, 156, 568, 41, WHITE)
    body += _rect(76, 1083, 568, 41, WHITE)
    body += _rect(76, 197, 41, 886, WHITE)
    body += _rect(603, 197, 41, 886, WHITE)
    made["spin_frames"] = _write(
        out_dir, "spin_frames.svg", "0 0 720 1280", body,
        "spin_frame の桃枠+白枠")

    # disc_flip の2色円 (boosted.py: 上半分シアン・下半分ダーク、r=180)。
    # 円弧は多角形にほどいて書く (読み込み側の arc 近似に頼らないため)。
    def _half(cx, cy, r, top):
        pts = []
        steps = 48
        for k in range(steps + 1):
            a = math.pi * (1 - k / steps) if top else math.pi * (k / steps)
            pts.append((cx + r * math.cos(a), cy - r * math.sin(a)
                        if top else cy + r * math.sin(a)))
        return pts

    body = _polygon(_half(360, 360, 180, True), DISC_CYAN)
    body += _polygon(_half(360, 360, 180, False), DISC_DARK)
    made["disc"] = _write(
        out_dir, "disc.svg", "0 0 720 720", body,
        "disc_flip の2色円 (上シアン・下ダーク)")

    # stripe_flip の横縞バー4本 (boosted.py: 黄・黒の交互)。
    body = ""
    for j, col in enumerate((STRIPE_YELLOW, STRIPE_DARK,
                             STRIPE_YELLOW, STRIPE_DARK)):
        body += _rect(0, j * 130, 720, 130, col)
    made["stripes"] = _write(
        out_dir, "stripes.svg", "0 0 720 520", body,
        "stripe_flip の横縞バー4本 (黄・黒)")

    # corner_orbit のL字ブラケット2つ (boosted.py: bar=37, arm=387)。
    body = _polygon([(333, 0), (720, 0), (720, 387), (683, 387),
                     (683, 37), (333, 37)], WHITE)
    body += _polygon([(0, 893), (37, 893), (37, 1243), (387, 1243),
                      (387, 1280), (0, 1280)], WHITE)
    made["brackets"] = _write(
        out_dir, "brackets.svg", "0 0 720 1280", body,
        "corner_orbit のL字ブラケット2つ")

    # frame_breathe の淡ピンク枠 (boosted.py: FRAME_PINK)。
    # 写真の後ろに敷く枠なので、縁だけの形で書き出す (4本の辺)。
    body = (_rect(0, 0, 720, 40, FRAME_PINK)
            + _rect(0, 1240, 720, 40, FRAME_PINK)
            + _rect(0, 40, 40, 1200, FRAME_PINK)
            + _rect(680, 40, 40, 1200, FRAME_PINK))
    made["frame"] = _write(
        out_dir, "frame.svg", "0 0 720 1280", body,
        "frame_breathe の淡ピンク枠")

    return made


def _write(out_dir, name, viewBox, body, title):
    path = os.path.join(out_dir, name)
    with open(path, "w") as f:
        f.write(_svg_doc(viewBox, body, title))
    return path


# パターン名 -> デフォルトデザイン
DESIGN_DEFAULTS = {
    "triangle_rise": "triangles.svg",
    "chevron_wipe": "chevron_bands.svg",
    "neon_pulse": "heart_outline.svg",
    "spin_frame": "spin_frames.svg",
    "disc_flip": "disc.svg",
    "stripe_flip": "stripes.svg",
    "corner_orbit": "brackets.svg",
    "frame_breathe": "frame.svg",
}


def default_design_path(pattern_name):
    name = DESIGN_DEFAULTS.get(pattern_name)
    if name is None:
        return None
    return os.path.join(DESIGNS_DIR, name)


if __name__ == "__main__":
    for name, path in export_default_designs().items():
        print(name, "->", path)

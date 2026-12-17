"""reelkit.wipes -- ワイプ系パターン

Boosted風リールの三角トランジション2種。
シーンは PIL 画像(RGBA, 720x1280)または画像パスで渡す。
"""
import numpy as np
from PIL import Image, ImageDraw

from .core import (
    W, H, FPS, NAVY, GOLD, WHITE,
    SANS_QUERY, SERIF_BOLD_QUERY,
    load_font, fit_font, draw_centered,
    clamp01, ease_in_out,
    load_bg, bokeh_background, edge_fade_gradient,
    fade_sides, render_video,
)
from .titles import photo_scene, white_card_scene
from .svg_io import load_svg_layer


def _as_scene(img_or_path, darken=1.0):
    """画像パス or PIL 画像 -> RGBA (W,H)。"""
    if isinstance(img_or_path, Image.Image):
        img = img_or_path.convert("RGBA")
        if img.size != (W, H):
            img = img.resize((W, H), Image.LANCZOS)
        return img
    return load_bg(img_or_path, (W, H), darken)


def bokeh_scene(question="Does it Need to be real?", handle="@NOKIA_LEE_",
                seed=11, letterbox=True, q_size=62, handle_size=40,
                size=(W, H)):
    """玉ボケ背景 + 太字セリフの質問 + ハンドルの静止画 (RGBA)。"""
    w, h = size
    scene = bokeh_background(seed, size)
    d = ImageDraw.Draw(scene)
    if letterbox:
        d.rectangle([0, 0, w, 110], fill=(0, 0, 0, 255))
        d.rectangle([0, h - 110, w, h], fill=(0, 0, 0, 255))
    if question:
        f = fit_font(question, SERIF_BOLD_QUERY, w - 60, q_size)
        draw_centered(d, w // 2, 620, question, f, WHITE)
    if handle:
        f = load_font(SANS_QUERY, handle_size)
        draw_centered(d, w // 2, 1020, handle, f, WHITE)
    return scene


def _chevron_band(draw, top, bot, color, dip, top_chevron=None):
    """帯: 上端は直線 or 前の帯のシェブロン、下端は下向きシェブロン。"""
    if top_chevron is None:
        pts = [(0, top), (W, top)]
    else:
        y0, dp = top_chevron
        pts = [(0, y0), (W // 2, y0 + dp), (W, y0)]
    pts += [(W, bot), (W // 2, bot + dip), (0, bot)]
    draw.polygon(pts, fill=color)


def _chevron_band_up(draw, top, bot, color, dip, bot_chevron=None):
    """帯: 上端は上向きシェブロン、下端は直線 or 次の帯のシェブロン。"""
    pts = [(0, top), (W // 2, top - dip), (W, top)]
    if bot_chevron is None:
        pts += [(W, bot), (0, bot)]
    else:
        y0, dp = bot_chevron
        pts += [(W, y0), (W // 2, y0 - dp), (0, y0)]
    draw.polygon(pts, fill=color)


def chevron_wipe(out_path, scene_a=None, scene_b=None,
                 colors=(NAVY, GOLD, WHITE), dip=100, fade_edges=0,
                 direction="down",
                 duration=3.0, wipe_start=1.0, wipe_dur=1.2, fps=FPS,
                 fade_out=True):
    """シェブロンの帯がなだれ、新シーンをめくる。

    元ネタ: Boosted リール 25秒あたりのトランジション (下向き)。
    9本目の Boosted 動画では同じ帯が下から上へ上がる (上向き、
    色はタン/ティール/黄が繰り返し現れる)。
    colors: 帯の色(上から順)。dip: シェブロンの尖りの深さ(px)。
    fade_edges>0: 帯の左右両端を透過させる幅(px)。
    direction: "down" (上から下へ) / "up" (下から上へ)。
    """
    if scene_a is None:
        scene_a = photo_scene(line="You got dream", word="With Fake",
                              line_size=58, word_size=165,
                              line_y=600, word_y=660)
    else:
        scene_a = _as_scene(scene_a)
    if scene_b is None:
        scene_b = bokeh_scene()
    else:
        scene_b = _as_scene(scene_b)

    n_bands = len(colors)
    bounds = [i / n_bands for i in range(n_bands + 1)]
    curtain_h = int(1.05 * H)
    grad = edge_fade_gradient(W, fade_edges) if fade_edges > 0 else None
    n = int(duration * fps)
    end_fade_start = duration - 0.4

    def frame_fn(i, t):
        frame = scene_a.copy()
        p = ease_in_out((t - wipe_start) / wipe_dur)
        if direction == "up":
            return _chevron_frame_up(frame, p, t)
        cy = -curtain_h + (H + curtain_h) * p

        if 0 < cy < H or p >= 1:
            # Bの出現マスクは不透明。透過はカーテン素材側だけに持たせる。
            mask = Image.new("L", (W, H), 0)
            dm = ImageDraw.Draw(mask)
            dm.rectangle([0, 0, W, max(0, int(cy))], fill=255)
            frame.paste(scene_b, (0, 0), mask)

        if -curtain_h < cy < H:
            curtain = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(curtain)
            edges = [cy + int(b * curtain_h) for b in bounds]
            for j, col in enumerate(colors):
                top, bot = edges[j], edges[j + 1]
                top_ch = None if j == 0 else (edges[j], dip)
                _chevron_band(d, top, bot, col, dip, top_chevron=top_ch)
            if grad is not None:
                curtain = fade_sides(curtain, fade_edges)
            frame.alpha_composite(curtain)

        if fade_out:
            end = clamp01((t - end_fade_start) / 0.4)
            if end > 0:
                frame.alpha_composite(
                    Image.new("RGBA", (W, H), (0, 0, 0, int(255 * end))))
        return frame

    def _chevron_frame_up(frame, p, t):
        """下から上へ上がるシェブロン帯 (元ネタ: 9本目の 2.9-3.4秒)。"""
        band_h = H // 3
        n_up = 6
        curtain_up = band_h * n_up
        cy = (H + curtain_up) - (H + 2 * curtain_up) * p
        if cy < H or p >= 1:
            mask = Image.new("L", (W, H), 0)
            dm = ImageDraw.Draw(mask)
            dm.rectangle([0, max(0, int(cy)), W, H], fill=255)
            frame.paste(scene_b, (0, 0), mask)
        if 0 < cy < H + curtain_up:
            curtain = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(curtain)
            edges = [cy - curtain_up + j * band_h for j in range(n_up + 1)]
            for j in range(n_up):
                col = colors[j % len(colors)]
                top, bot = edges[j], edges[j + 1]
                bot_ch = None if j == n_up - 1 else (edges[j + 1], dip)
                _chevron_band_up(d, top, bot, col, dip, bot_chevron=bot_ch)
            if grad is not None:
                curtain = fade_sides(curtain, fade_edges)
            frame.alpha_composite(curtain)
        if fade_out:
            end = clamp01((t - end_fade_start) / 0.4)
            if end > 0:
                frame.alpha_composite(
                    Image.new("RGBA", (W, H), (0, 0, 0, int(255 * end))))
        return frame

    return render_video(frame_fn, n, out_path, fps=fps)


def triangle_rise(out_path, scene_a=None, scene_b=None,
                  colors=(WHITE, NAVY, GOLD), design=None, duration=3.0,
                  wipe_start=1.0, wipe_dur=1.0, fps=FPS, fade_out=True):
    """三角が形として右下から上がり、周りは透過のまま残る。

    元ネタ: Boosted リール 11秒あたりのトランジション。
    三角は上向きで、白→紺→金の順に重なる。colors で色を変えられる。
    design: SVGファイルのパス (またはPIL画像)。指定すると三角の代わりに
    そのデザインが下から上がって中央に落ち着く。動きは同じで、
    図形だけ差し替えられる。既定は designs/triangles.svg 相当の三角。
    """
    if scene_a is None:
        scene_a = photo_scene(line="Making", word="CUTE",
                              line_size=62, word_size=200,
                              line_y=600, word_y=660)
    else:
        scene_a = _as_scene(scene_a)
    if scene_b is None:
        scene_b = white_card_scene(line="Just", word="Not fact",
                                   line_size=58, word_size=130,
                                   line_y=600, word_y=660)
    else:
        scene_b = _as_scene(scene_b)

    # 三角の形 (上向き、apex_y/base_y は H の割合、間隔 0.45H)
    tris = [(i * 0.45, i * 0.45 + 0.62, 0.95, col)
            for i, col in enumerate(colors)]
    design_layer = None
    if design is not None:
        if isinstance(design, Image.Image):
            design_layer = design.convert("RGBA")
        else:
            design_layer = load_svg_layer(design, (720, 720))
    n = int(duration * fps)
    end_fade_start = duration - 0.4

    def frame_fn(i, t):
        frame = scene_a.copy()
        p = ease_in_out((t - wipe_start) / wipe_dur)
        if 0 < p < 1 or (wipe_start <= t < wipe_start + wipe_dur + 0.3):
            if design_layer is not None:
                # SVGデザインが下から上がって中央に落ち着く
                # 縦横比を保って 720*s の枠に収める (横長PNGのCTA等が伸びないように)
                s = 0.55 + 0.45 * p
                box = 720 * s
                dw0, dh0 = design_layer.size
                if dw0 >= dh0:
                    dw, dh = int(box), max(1, int(box * dh0 / dw0))
                else:
                    dw, dh = max(1, int(box * dw0 / dh0)), int(box)
                small = design_layer.resize((dw, dh), Image.LANCZOS)
                cy = int(H * (1.10 - 0.60 * p))
                frame.alpha_composite(small, ((W - dw) // 2, cy - dh // 2))
                return _finish(frame, t)
            cx = W * (0.5 + 0.35 * (1 - p))   # 右寄りから中央へ
            off = H * (1.02 - 1.95 * p)        # 下から上がる
            s = 0.55 + 1.25 * p                # 上がりながら大きく
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            dl = ImageDraw.Draw(layer)
            for apex_y, base_y, hw, col in tris:
                ax = cx
                ay = off + apex_y * H * s
                by = off + base_y * H * s
                hw_px = hw * W * s
                dl.polygon([(ax, ay), (ax + hw_px, by), (ax - hw_px, by)],
                           fill=col)
            frame.alpha_composite(layer)

        return _finish(frame, t)

    def _finish(frame, t):
        if t >= wipe_start + wipe_dur:
            a = clamp01((t - (wipe_start + wipe_dur)) / 0.3)
            frame = Image.blend(frame.convert("RGB"),
                                scene_b.convert("RGB"), a).convert("RGBA")

        if fade_out:
            end = clamp01((t - end_fade_start) / 0.4)
            if end > 0:
                frame.alpha_composite(
                    Image.new("RGBA", (W, H), (0, 0, 0, int(255 * end))))
        return frame

    return render_video(frame_fn, n, out_path, fps=fps)

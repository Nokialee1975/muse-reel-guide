"""reelkit.fields -- フローフィールド系パターン

滑らかな角度場に沿って粒子が線を引くジェネレーティブアート。
静止画版と、残像トレイル付き動画版。
"""
import numpy as np
from PIL import Image, ImageDraw

from .core import render_video

# ---- 夕焼けパレット (0.0-1.0 -> RGB) ----
SUNSET_STOPS = [
    (0.00, (45, 27, 105)),
    (0.25, (124, 58, 168)),
    (0.50, (231, 90, 124)),
    (0.75, (255, 159, 91)),
    (1.00, (255, 221, 138)),
]


def palette(t, stops=SUNSET_STOPS):
    """0.0-1.0 をパレット色 (R, G, B) に変える。"""
    for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
        if t0 <= t <= t1:
            f = (t - t0) / (t1 - t0)
            return tuple(int(c0[i] + (c1[i] - c0[i]) * f) for i in range(3))
    return stops[-1][1]


def angle_field(x, y, t=0.0):
    """sin波を重ねた滑らかな角度場 (ラジアン)。t で時間変化する。"""
    return (
        2.2 * np.sin(x * 0.004 + 1.7 + 0.35 * t)
        + 1.8 * np.sin(y * 0.005 - 0.6 - 0.25 * t)
        + 1.2 * np.sin((x + y) * 0.002 + 2.3 + 0.15 * t)
    )


def flow_field(out_path=None, width=1600, height=1200, seed=7,
               n_particles=900, steps=140, step_len=3.0,
               stops=SUNSET_STOPS, bg=(12, 10, 24), alpha=26):
    """フローフィールドの静止画を作る。PIL Image を返す。

    out_path を渡すと PNG として保存する。
    """
    rng = np.random.default_rng(seed)
    img = Image.new("RGB", (width, height), bg)
    draw = ImageDraw.Draw(img, "RGBA")
    for _ in range(n_particles):
        x = rng.uniform(0, width)
        y = rng.uniform(0, height)
        col = palette(rng.uniform(0, 1), stops)
        for _ in range(steps):
            a = angle_field(x, y)
            nx = x + np.cos(a) * step_len
            ny = y + np.sin(a) * step_len
            if not (0 <= nx < width and 0 <= ny < height):
                break
            draw.line([(x, y), (nx, ny)], fill=col + (alpha,), width=1)
            x, y = nx, ny
    if out_path:
        img.save(out_path)
    return img


def flow_field_animated(out_path, width=1280, height=720, duration=5.0,
                        fps=30, seed=7, n_particles=700, fade=14,
                        step_len=3.0, stops=SUNSET_STOPS,
                        bg=(12, 10, 24), alpha=110):
    """フローフィールドの動画を作る。残像トレイル付き。

    角度場が時間で変わり、毎フレーム少しだけフェードするので
    粒子の軌跡が光って残る。out_path (mp4) を返す。
    """
    rng = np.random.default_rng(seed)
    canvas = Image.new("RGB", (width, height), bg)
    fade_layer = Image.new("RGBA", (width, height), bg + (fade,))
    xs = rng.uniform(0, width, n_particles)
    ys = rng.uniform(0, height, n_particles)
    hues = rng.uniform(0, 1, n_particles)
    cols = [palette(h, stops) for h in hues]
    n_frames = int(duration * fps)
    state = {"canvas": canvas, "xs": xs, "ys": ys}

    def frame_fn(i, t):
        c = state["canvas"]
        c = Image.alpha_composite(c.convert("RGBA"), fade_layer).convert("RGB")
        draw = ImageDraw.Draw(c, "RGBA")
        a = angle_field(state["xs"], state["ys"], t)
        nx = state["xs"] + np.cos(a) * step_len
        ny = state["ys"] + np.sin(a) * step_len
        for x0, y0, x1, y1, col in zip(state["xs"], state["ys"], nx, ny, cols):
            draw.line([(x0, y0), (x1, y1)], fill=col + (alpha,), width=1)
        xs2, ys2 = nx, ny
        out = (xs2 < 0) | (xs2 >= width) | (ys2 < 0) | (ys2 >= height)
        if out.any():
            xs2[out] = rng.uniform(0, width, out.sum())
            ys2[out] = rng.uniform(0, height, out.sum())
        state["canvas"] = c
        state["xs"], state["ys"] = xs2, ys2
        return c

    return render_video(frame_fn, n_frames, out_path, fps=fps)

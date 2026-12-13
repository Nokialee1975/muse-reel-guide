"""reelkit.lyrics -- リリックビデオ風パターン

元ネタ: The Rolling Stones "Gimme Shelter" (Official Lyric Video)
(2026-12-09 分析)。黒い紙テクスチャの上に、筆文字の歌詞が
1語ずつ出る。実測値:
- 背景の黒: (16, 14, 11)
- タイトル/コーラスの血のような赤: (79, 0, 0) 平均、ピーク約 (130, 10, 10)
- 白い筆文字はドライブラシでかすれて灰色がかる: 平均 (123, 122, 121)
- 赤いインクのシミ: (87, 17, 15)
- 破れた紙の白: (216, 214, 210)
- インク雲のパレット: マゼンタ (163, 75, 78) / 紫 (161, 84, 125) /
  ラベンダー (190, 120, 188) / ティール (68, 111, 138) / 菫 (168, 129, 200)
歌詞そのものは使わず、効果の再現だけ。プレビューはサンプル文言。
"""
import colorsys
import math
import os
import shutil

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .core import (
    W, H, FPS,
    clamp01, ease_out_cubic, ease_in_out,
    load_font, fit_font, draw_centered,
    load_bg, render_video,
)

LYRIC_BG = (16, 14, 11)          # 背景の黒 (実測値)
LYRIC_RED = (120, 8, 8)          # 血のような赤 (実測値)
LYRIC_WHITE = (240, 240, 240)    # 白い筆文字
LYRIC_PAPER = (216, 214, 210)    # 破れた紙の白 (実測値)
LYRIC_BLOT = (87, 17, 15)        # 赤いインクのシミ (実測値)
LYRIC_INK = (
    (200, 60, 110), (140, 80, 200), (220, 120, 190),
    (70, 130, 160), (90, 200, 140),
)                                # インク雲のパレット (実測値に近い色)

BRUSH_QUERY = "DejaVu Sans:style=Bold"   # 丸くて太い、筆文字に一番近い手持ちフォント


def _render(frame_fn, n, out_path, fps=FPS):
    """render_video を workspace の作業場で回す (/tmp 512MB 回避)。"""
    workdir = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           ".render_tmp")
    os.makedirs(workdir, exist_ok=True)
    try:
        return render_video(frame_fn, n, out_path, fps=fps,
                            workdir=workdir, keep_frames=True)
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


# ---- フィルムグレイン (全パターン共通の質感) ----

def _vignette(size=(W, H), strength=0.35):
    """周辺を暗くする係数 (H, W) を返す。"""
    w, h = size
    xs = np.linspace(-1, 1, w)[None, :]
    ys = np.linspace(-1, 1, h)[:, None]
    r2 = xs ** 2 + ys ** 2
    return (1.0 - strength * np.clip(r2 - 0.4, 0, 1) ** 1.5).astype(np.float32)


_VIGNETTE = _vignette()


def _grain_frame(arr, rng, amount=16, vig=None):
    """RGB float配列にグレイン・傷・ホコリ・ヴィネットをのせる。

    arr: (H, W, 3) float32 (0-255)。元動画は全面にグレインと
    傷・ホコリがあり、周辺が暗い。vig: ヴィネット係数 (None なら既定)。
    """
    h, w, _ = arr.shape
    noise = rng.normal(0, amount, (h, w, 1)).astype(np.float32)
    arr += noise
    # 傷: 細い縦線が数本、フレームごとに位置が変わる
    for _ in range(rng.integers(1, 4)):
        x = int(rng.integers(0, w))
        ln = int(rng.integers(200, h))
        y0 = int(rng.integers(0, max(1, h - ln)))
        arr[y0:y0 + ln, x:x + 1, :] += rng.uniform(18, 45)
    # ホコリ: 小さな白点
    for _ in range(int(rng.integers(10, 30))):
        x, y = int(rng.integers(0, w)), int(rng.integers(0, h))
        r = int(rng.integers(1, 3))
        arr[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1, :] += 30
    arr *= (vig if vig is not None else _VIGNETTE)[..., None]
    return np.clip(arr, 0, 255)


def _black_bg():
    """粒状の黒背景 (H, W, 3) float32。"""
    return np.zeros((H, W, 3), dtype=np.float32) + np.array(
        LYRIC_BG, dtype=np.float32)


# ---- 筆文字の質感 ----

def _dry_brush_mask(text, font, size=(W, H), seed=3, streak=0.42):
    """文字マスクにドライブラシのかすれを付けた (H, W) float32 (0-1)。

    元動画の筆文字はベタ塗りではなく、筆の筋が残ってかすれている。
    横方向に伸びたノイズでマスクを削る。
    """
    mask_img = Image.new("L", size, 0)
    d = ImageDraw.Draw(mask_img)
    draw_centered(d, size[0] // 2, size[1] // 2, text, font, 255)
    m = np.asarray(mask_img).astype(np.float32) / 255.0
    rng = np.random.default_rng(seed)
    # 横に伸びた筋: 縦に細かいノイズを横に引き伸ばす
    h, w = size[1], size[0]
    noise = rng.random((max(2, h // 6), w)).astype(np.float32)
    noise = np.asarray(
        Image.fromarray((noise * 255).astype(np.uint8)).resize(
            (w, h), Image.BICUBIC)).astype(np.float32) / 255.0
    m *= (1.0 - streak + streak * noise)
    # 細かい粒も混ぜる
    fine = rng.random((h, w)).astype(np.float32)
    m *= (0.85 + 0.15 * fine)
    return np.clip(m, 0, 1)


def _rainbow_strip(width, height, phase):
    """左→右に虹色が流れる (height, width, 3) uint8。"""
    xs = (np.linspace(0, 1, width) + phase) % 1.0
    rgb = np.zeros((width, 3), dtype=np.uint8)
    for i, hue in enumerate(xs):
        r, g, b = colorsys.hsv_to_rgb(float(hue), 0.85, 0.95)
        rgb[i] = (int(r * 255), int(g * 255), int(b * 255))
    return np.repeat(rgb[None, :, :], height, axis=0)


# ---- 1. 虹色グラデーション歌詞 ----

def rainbow_lyric(out_path,
                  words=("WHEN", "THE", "NIGHT", "FALLS", "WE", "DANCE"),
                  word_interval=0.55, font_size=64, line_y=200, tilt=-3,
                  hue_period=4.0, duration=3.0, fps=FPS, fade_out=True):
    """1語ずつ出る歌詞行。文字は虹色グラデーションで色が流れ続ける。

    元ネタ: "Gimme Shelter" リリックビデオのヴァース (約52-62秒ほか)。
    手書き風の1行が1語ずつ左から増え、行全体の色が虹色にゆっくり
    変わる。行が画面からはみ出すと左へスクロールして最新語が見える。
    words: 行の単語。word_interval: 1語ごとの間隔 (秒)。
    font_size: 文字サイズ。line_y: 行の上端。tilt: 行の傾き (度)。
    hue_period: 虹色が1周する時間 (秒)。
    """
    n = int(duration * fps)
    rng = np.random.default_rng(7)
    end_fade_start = duration - 0.4
    f = load_font(BRUSH_QUERY, font_size)
    probe = Image.new("RGB", (10, 10))
    dd = ImageDraw.Draw(probe)
    # 単語ごとの幅と、累積行の幅を先に測る
    widths = [dd.textlength(w, font=f) for w in words]
    gap = int(font_size * 0.45)
    cum_w = []
    tot = 0
    for wd in widths:
        tot += wd + gap
        cum_w.append(tot - gap)
    max_w = W - 60

    def frame_fn(i, t):
        shown = 0
        for k in range(len(words)):
            if t >= k * word_interval:
                shown = k + 1
        frame = _black_bg()
        if shown:
            line = " ".join(words[:shown])
            lw = cum_w[shown - 1]
            # はみ出したら左へスクロール (最新語が見える)
            x0 = (W - lw) / 2
            if lw > max_w:
                x0 = W - 30 - lw
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            dl = ImageDraw.Draw(layer)
            dl.text((x0, line_y), line, font=f, fill=(255, 255, 255, 255))
            layer = layer.rotate(tilt, center=(W // 2, line_y + font_size // 2),
                                 resample=Image.BICUBIC)
            m = np.asarray(layer.split()[3]).astype(np.float32) / 255.0
            strip = _rainbow_strip(W, H, t / hue_period)
            colored = strip.astype(np.float32) * m[..., None]
            frame = frame * (1 - m[..., None]) + colored
        arr = frame
        arr = _grain_frame(arr, rng, amount=14)
        if fade_out:
            end = clamp01((t - end_fade_start) / 0.4)
            if end > 0:
                arr *= (1 - end)
        return Image.fromarray(arr.astype(np.uint8), "RGB")

    return _render(frame_fn, n, out_path, fps=fps)


# ---- 2. 巨大ブラシ単語 ----

def brush_word(out_path,
               words=("LOUD", "BRIGHT", "WILD", "FREE"),
               colors=(LYRIC_RED, LYRIC_WHITE),
               word_size=300, word_y=480, tilt=-3,
               word_dur=0.75, reveal="pop",
               duration=3.0, fps=FPS, fade_out=True):
    """巨大な筆文字の単語が1語ずつ出る。

    元ネタ: "Gimme Shelter" リリックビデオのコーラス (約66-78秒ほか)。
    "WAR" "CHILDREN" のように、画面いっぱいの丸い筆文字が1語ずつ
    出て、赤と白で交互に変わる。文字はドライブラシでかすれている。
    reveal="pop": パッと出てゆっくり消える。reveal="wipe": 左から
    右へ荒いエッジで拭うように出る (タイトル "GIMME SHELTER" 風)。
    words: 単語。colors: 交互に使う色。word_size: 文字サイズ。
    word_y: 単語の上端。word_dur: 1語の表示時間。
    """
    n = int(duration * fps)
    rng = np.random.default_rng(11)
    end_fade_start = duration - 0.4
    # 各単語のマスクを先に作る (画面いっぱいに収まるサイズに調整)
    masks = []
    for k, word in enumerate(words):
        f = fit_font(word, BRUSH_QUERY, 660, word_size)
        m = _dry_brush_mask(word, f, seed=3 + k)
        masks.append(m)
    # ワイプ用の荒いエッジ (行ごとのノイズ)
    wipe_noise = np.random.default_rng(5).random((H, 1)).astype(np.float32)
    wipe_noise = np.asarray(
        Image.fromarray((wipe_noise * 255).astype(np.uint8)).resize(
            (1, H), Image.BICUBIC)).astype(np.float32) / 255.0
    wipe_noise = np.repeat(wipe_noise, W, axis=1)

    def frame_fn(i, t):
        frame = _black_bg()
        k = int(t // word_dur) % len(words)
        local = t % word_dur
        m = masks[k]
        color = np.array(colors[k % len(colors)], dtype=np.float32)
        if reveal == "wipe":
            p = ease_out_cubic(clamp01(local / 0.6))
            edge = p * (W + 120) - 60
            # 荒いエッジ: 行ごとにばらつく
            a = np.clip((edge - np.arange(W)[None, :] +
                         (wipe_noise - 0.5) * 90) / 40.0, 0, 1)
            m_eff = m * a
        else:
            # pop: 少し大きめから収まる + 速いフェードイン
            pop = 1.0 + 0.06 * (1 - ease_out_cubic(clamp01(local / 0.18)))
            if pop != 1.0:
                small = Image.fromarray((m * 255).astype(np.uint8))
                nw, nh = int(W * pop), int(H * pop)
                small = small.resize((nw, nh), Image.LANCZOS)
                big = Image.new("L", (W, H), 0)
                big.paste(small, ((W - nw) // 2, (H - nh) // 2))
                m = np.asarray(big).astype(np.float32) / 255.0
            fade_in = clamp01(local / 0.15)
            fade_out_w = 1.0 - clamp01((local - (word_dur - 0.25)) / 0.25)
            m_eff = m * fade_in * fade_out_w
        if tilt:
            layer = Image.fromarray((m_eff * 255).astype(np.uint8))
            layer = layer.rotate(tilt, center=(W // 2, word_y + word_size // 2),
                                 resample=Image.BICUBIC)
            m_eff = np.asarray(layer).astype(np.float32) / 255.0
        frame = frame * (1 - m_eff[..., None]) + color * m_eff[..., None]
        arr = _grain_frame(frame, rng, amount=14)
        if fade_out:
            end = clamp01((t - end_fade_start) / 0.4)
            if end > 0:
                arr *= (1 - end)
        return Image.fromarray(arr.astype(np.uint8), "RGB")

    return _render(frame_fn, n, out_path, fps=fps)


# ---- 3. インクにじみ転換 ----

def _fractal_field(seed=9, gw=36, gh=64, blur=18):
    """にじみ用のブロブ状ノイズ場 (H, W) 0-1。"""
    rng = np.random.default_rng(seed)
    small = rng.random((gh, gw)).astype(np.float32)
    img = Image.fromarray((small * 255).astype(np.uint8)).resize(
        (W, H), Image.BICUBIC)
    img = img.filter(ImageFilter.GaussianBlur(blur))
    return np.asarray(img).astype(np.float32) / 255.0


def ink_bleed(out_path, scene_a=None, scene_b=None,
              blot_color=LYRIC_BLOT, direction="right",
              bleed_dur=1.2, hold=0.8, duration=3.0, fps=FPS,
              fade_out=True):
    """インクのシミがにじんで広がり、場面が切り替わる。

    元ネタ: "Gimme Shelter" リリックビデオの場面転換 (約8.4秒ほか)。
    赤や白のインクが破れたような荒いエッジで広がり、画面を覆う。
    scene_a: 最初の場面 (None なら既定の背景写真)。
    scene_b: 次の場面 (None なら blot_color のベタ)。
    blot_color: シミの色 (scene_b が None のとき)。
    direction: シミが広がる向き。"right" は右端から左へ広がる。
    bleed_dur: にじむ時間。hold: 覆ったままの時間。
    """
    photo_a = np.asarray(
        load_bg(scene_a, (W, H), 1.0).convert("RGB")).astype(np.float32)
    if scene_b is not None:
        photo_b = np.asarray(
            load_bg(scene_b, (W, H), 1.0).convert("RGB")).astype(np.float32)
    else:
        photo_b = np.zeros((H, W, 3), dtype=np.float32)
        photo_b[:, :] = blot_color
    field = _fractal_field()
    xs = np.linspace(0, 1, W)[None, :].astype(np.float32)
    if direction == "right":
        grad = 1.0 - xs  # 右端から広がる
    else:
        grad = xs
    field = np.clip(field * 0.65 + grad * 0.55, 0, 1)
    n = int(duration * fps)
    rng = np.random.default_rng(13)
    end_fade_start = duration - 0.4

    def frame_fn(i, t):
        p = ease_in_out(clamp01(t / bleed_dur))
        # field が p より小さい所がシミで覆われる (端は0.08の幅で柔らかく)
        a = np.clip((p - field) / 0.08, 0, 1).astype(np.float32)
        out = photo_a * (1 - a[..., None]) + photo_b * a[..., None]
        out = _grain_frame(out, rng, amount=12)
        if fade_out:
            end = clamp01((t - end_fade_start) / 0.4)
            if end > 0:
                out *= (1 - end)
        return Image.fromarray(out.astype(np.uint8), "RGB")

    return _render(frame_fn, n, out_path, fps=fps)


# ---- 4. インク雲背景 ----

def _blob_sprite(r, seed, feather=7):
    """羽のような縁の柔らかい円スプライト (2r, 2r) alpha 0-1。

    縁は低周波のうねりでいびつにする (星形にならないよう高周波は
    使わない)。最後にぼかしてさらに柔らかくする。
    """
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:2 * r, 0:2 * r].astype(np.float32)
    cx = (xx - r) / r
    cy = (yy - r) / r
    rad = np.sqrt(cx ** 2 + cy ** 2)
    ang = np.arctan2(cy, cx)
    p1, p2, p3 = rng.uniform(0, 6.28, 3)
    edge = (1.0 + 0.14 * np.sin(2 * ang + p1)
            + 0.09 * np.sin(3 * ang + p2)
            + 0.05 * np.sin(5 * ang + p3))
    a = np.clip((1.0 - rad / edge), 0, 1) ** 1.3
    img = Image.fromarray((a * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(max(2, r // 12)))
    return np.asarray(img).astype(np.float32) / 255.0


def ink_clouds(out_path, palette=LYRIC_INK, n_blobs=14,
               hue_period=12.0, drift=26.0, duration=3.0, fps=FPS,
               fade_out=True):
    """インクの雲がゆっくり漂い、色が移り変わる背景。

    元ネタ: "Gimme Shelter" リリックビデオの間奏 (約124-168秒ほか)。
    マゼンタ・紫・青・緑の柔らかいインクの塊が暗い背景の上で
    ゆっくり動き、色合いが時間をかけて変わる。フィルムグレイン付き。
    palette: 雲の色。n_blobs: 雲の数。hue_period: 色が1周する時間。
    drift: 漂いの振幅 (px)。
    """
    rng = np.random.default_rng(17)
    blobs = []
    for b in range(n_blobs):
        r = int(rng.integers(140, 340))
        x = float(rng.uniform(0, W))
        y = float(rng.uniform(0, H))
        hue = float(rng.uniform(0, 1))
        sat = float(rng.uniform(0.55, 0.85))
        val = float(rng.uniform(0.55, 0.95))
        sp = float(rng.uniform(0.2, 0.6))
        ph = float(rng.uniform(0, 6.28))
        blobs.append((r, x, y, hue, sat, val, sp, ph,
                      _blob_sprite(r, seed=100 + b)))
    n = int(duration * fps)
    grng = np.random.default_rng(19)
    end_fade_start = duration - 0.4

    def frame_fn(i, t):
        frame = _black_bg()
        for (r, x0, y0, hue, sat, val, sp, ph, sprite) in blobs:
            x = x0 + drift * math.sin(t * sp + ph)
            y = y0 + drift * 0.7 * math.cos(t * sp * 0.8 + ph)
            h = (hue + t / hue_period) % 1.0
            cr, cg, cb = colorsys.hsv_to_rgb(h, sat, val)
            col = np.array([cr * 255, cg * 255, cb * 255], dtype=np.float32)
            xi, yi = int(x - r), int(y - r)
            x0c, y0c = max(0, xi), max(0, yi)
            x1c, y1c = min(W, xi + 2 * r), min(H, yi + 2 * r)
            if x1c <= x0c or y1c <= y0c:
                continue
            a = sprite[y0c - yi:y1c - yi, x0c - xi:x1c - xi][..., None] * 0.55
            patch = frame[y0c:y1c, x0c:x1c]
            # スクリーン合成に近い明るい重ね
            frame[y0c:y1c, x0c:x1c] = patch * (1 - a) + (
                255 - (255 - patch) * (255 - col) / 255.0) * a
        frame = _grain_frame(frame, grng, amount=12)
        if fade_out:
            end = clamp01((t - end_fade_start) / 0.4)
            if end > 0:
                frame *= (1 - end)
        return Image.fromarray(frame.astype(np.uint8), "RGB")

    return _render(frame_fn, n, out_path, fps=fps)


# ---- 5. フィルムグレイン ----

def film_grain(out_path, duration=3.0, grain=18, vignette=0.35,
               fps=FPS, fade_out=True):
    """フィルムグレイン・傷・ホコリ・ヴィネットの質感クリップ。

    元ネタ: "Gimme Shelter" リリックビデオ全体にかかる質感。
    黒い背景に、フレームごとに変わるグレイン、細い縦の傷、
    白いホコリ、周辺の暗転がある。ほかの映像の上に重ねる素材として
    使う。grain: グレインの強さ。vignette: 周辺の暗さ (0-1)。
    """
    n = int(duration * fps)
    rng = np.random.default_rng(23)
    end_fade_start = duration - 0.4
    vig = _vignette(strength=vignette)

    def frame_fn(i, t):
        arr = _black_bg()
        arr = _grain_frame(arr, rng, amount=grain, vig=vig)
        if fade_out:
            end = clamp01((t - end_fade_start) / 0.4)
            if end > 0:
                arr *= (1 - end)
        return Image.fromarray(arr.astype(np.uint8), "RGB")

    return _render(frame_fn, n, out_path, fps=fps)

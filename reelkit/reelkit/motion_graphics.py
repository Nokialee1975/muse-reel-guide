"""reelkit.motion_graphics -- フラット背景＋大きな文字のモーショングラフィックス

元ネタ: Muse Video 2.0 にリファレンス画像1枚＋プロンプトで音込み一発生成した
約12秒の縦型モーショングラフィックス（生成り背景に紺・オレンジの大きな文字。
「得意な作業を／得意なAIへ」→言葉の切り替え→ロゴ風に静止して終わる型）。
生成AI任せだと日本語テキストが崩れることがあるため、同じ型を
文字ごとの透明レイヤー合成で正確に再現できるパターンとして取り込んだ
（2026-12-21、あきのり指示「リールキットにこういうのをどんどん取り込んでいきたい」）。

パターン:
- bounce_lines     大きな文字が1行ずつ弾んで登場する
- word_switch_icon 言葉が順に切り替わり、アイコンが線で描かれる
- logo_gather      文字が中央に集まってロゴ風に静止して終わる
- motion_graphics_reel  上記3シーンをつないだ完成形（約12秒）。
  BGM・効果音のタイミング指定つき。音が無い場合も明示的な無音トラックを敷く。

既存ルールとの関係:
- 文字は要素ごとに透明レイヤーで作って合成する（ffmpeg直接描画しない）。
- 日本語フォントは6択（core.jp_font_path、番号かキー名、デフォルト1）。
  行・言葉ごとに font / size / color を個別指定できる。
- 背景画像に顔がある場合は face_box（正規化、face_guard.detect_face_box の
  結果）を渡すと、文字ブロックを safe_text_zone 内へ移し、
  overlaps_face で重なりが無いことを確認してから描く。
- ナレーション付きは narration.py で先に発話秒数を測り、その尺を
  scene_durations に渡す（1シーン1文。動画をスローして尺を合わせない）。
- 効果の速さは場面の意味で決める: 登場は速く弾ませ、ロゴの静止は
  ゆっくり余韻を持たせる。stagger / duration で調整する。
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageOps

from .core import (
    W, H, FPS, clamp01, ease_out_cubic, ease_out_back, ease_in_out,
    fit_font, jp_font_path, load_font, render_video, with_alpha,
)
from .face_guard import overlaps_face, safe_text_zone

# ---- 配色テーマ -------------------------------------------------------------
# bg: 背景 / ink: 主文字 / accent: 強調文字・アイコン / sub: 補助文字
THEMES = {
    # 元ネタの配色。生成り×紺×オレンジ
    "kinari_navy_orange": {
        "bg": (247, 243, 233, 255), "ink": (27, 42, 82, 255),
        "accent": (240, 116, 36, 255), "sub": (110, 108, 100, 255),
    },
    # 紺地に生成り×金（エンドページ寄り）
    "navy_kinari_gold": {
        "bg": (22, 33, 62, 255), "ink": (247, 243, 233, 255),
        "accent": (216, 178, 90, 255), "sub": (168, 176, 200, 255),
    },
    # 白地に墨×桜ピンク
    "white_ink_sakura": {
        "bg": (255, 255, 255, 255), "ink": (38, 36, 40, 255),
        "accent": (232, 116, 152, 255), "sub": (130, 128, 134, 255),
    },
    # 黒地に白×蛍光グリーン（テンポのいい列挙向け）
    "black_white_lime": {
        "bg": (16, 16, 18, 255), "ink": (245, 245, 245, 255),
        "accent": (168, 230, 60, 255), "sub": (150, 150, 155, 255),
    },
}
DEFAULT_THEME = "kinari_navy_orange"


def get_theme(theme=None):
    """テーマ名か dict を受けて配色 dict を返す。"""
    if theme is None:
        return dict(THEMES[DEFAULT_THEME])
    if isinstance(theme, dict):
        base = dict(THEMES[DEFAULT_THEME])
        base.update(theme)
        return base
    if theme not in THEMES:
        raise ValueError(f"未知のテーマ: {theme!r}（選択肢: {list(THEMES)}）")
    return dict(THEMES[theme])


# ---- 文字要素（要素ごとに透明レイヤー） --------------------------------------
def _element(spec, default_color, default_font, default_size, max_width):
    """str か dict {text,color,font,size} を描画用 dict に正規化する。"""
    if isinstance(spec, str):
        spec = {"text": spec}
    text = str(spec["text"])
    font_name = spec.get("font", default_font)
    size = int(spec.get("size", default_size))
    font = fit_font(text, jp_font_path(font_name), max_width, size, min_size=18)
    return {"text": text, "color": tuple(spec.get("color", default_color)),
            "font": font, "size": font.size}


def _text_layer(el, size):
    """要素1つ分の透明レイヤーと、その文字の bbox を返す。"""
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    w = d.textlength(el["text"], font=el["font"])
    bbox = d.textbbox((0, 0), el["text"], font=el["font"])
    th = bbox[3] - bbox[1]
    d.text(((size[0] - w) / 2, (size[1] - th) / 2 - bbox[1]),
           el["text"], font=el["font"], fill=el["color"])
    return layer, (int(w), int(th))


def _place(frame, layer, center, scale=1.0, alpha=1.0, angle=0.0):
    """透明レイヤーの中身を center 中心に scale/angle/alpha で合成する。"""
    if alpha <= 0:
        return
    bbox = layer.getbbox()
    if bbox is None:
        return
    crop = layer.crop(bbox)
    if angle:
        crop = crop.rotate(angle, resample=Image.BICUBIC, expand=True)
    if scale != 1.0:
        nw = max(1, int(crop.size[0] * scale))
        nh = max(1, int(crop.size[1] * scale))
        crop = crop.resize((nw, nh), Image.LANCZOS)
    if alpha < 1.0:
        crop = with_alpha(crop, alpha)
    frame.alpha_composite(
        crop, (int(center[0] - crop.size[0] / 2),
               int(center[1] - crop.size[1] / 2)))


def _background(theme, size, bg_path=None, darken=0.0):
    if bg_path and os.path.exists(str(bg_path)):
        img = ImageOps.fit(Image.open(bg_path).convert("RGB"), size,
                           Image.LANCZOS)
        if darken:
            arr = (np.asarray(img).astype(np.float32) * (1 - darken))
            img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
        return img.convert("RGBA")
    return Image.new("RGBA", size, theme["bg"])


def _block_center_y(face_box, size, block_h, default_ratio=0.46):
    """文字ブロック中心 y と縮小率。顔がある場合は安全ゾーン内へ寄せる。

    顔ガード: ブロック矩形がマージン込み顔範囲と重なる配置は使わない。
    ゾーンに収まらない高さなら縮小率を返し、呼び出し側で文字を小さくする。
    """
    w, h = size
    cy = h * default_ratio
    if face_box is None:
        return cy, 1.0
    rect = (w * 0.06, cy - block_h / 2, w * 0.94, cy + block_h / 2)
    if not overlaps_face(rect, face_box, size):
        return cy, 1.0
    zone = safe_text_zone(face_box, size)
    zone_h = zone[3] - zone[1]
    scale = min(1.0, zone_h / max(block_h, 1))
    cy = (zone[1] + zone[3]) / 2
    rect = (zone[0], cy - block_h * scale / 2, zone[2],
            cy + block_h * scale / 2)
    assert not overlaps_face(rect, face_box, size), "文字が顔範囲と重なっています"
    return cy, scale


# ---- アイコン（線が描かれる） -------------------------------------------------
def _partial_polyline(points, p):
    """折れ線の先頭 p 割分までの点列を返す。"""
    if p >= 1.0:
        return points
    segs = [math.dist(points[i], points[i + 1]) for i in range(len(points) - 1)]
    target = sum(segs) * clamp01(p)
    out = [points[0]]
    for i, seg in enumerate(segs):
        if target >= seg:
            out.append(points[i + 1])
            target -= seg
        else:
            r = target / seg if seg else 0
            out.append((points[i][0] + (points[i + 1][0] - points[i][0]) * r,
                        points[i][1] + (points[i + 1][1] - points[i][1]) * r))
            break
    return out


def _icon_points(name, cx, cy, r):
    if name == "check":
        return [(cx - r, cy), (cx - r * 0.3, cy + r * 0.7), (cx + r, cy - r * 0.8)]
    if name == "arrow":
        return [(cx - r, cy), (cx + r * 0.55, cy), (cx + r * 0.1, cy - r * 0.55),
                (cx + r * 0.55, cy), (cx + r * 0.1, cy + r * 0.55)]
    if name == "heart":
        pts = []
        for i in range(41):
            t = i / 40 * 2 * math.pi
            x = 16 * math.sin(t) ** 3
            y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) \
                - math.cos(4 * t)
            pts.append((cx + x / 17 * r, cy - y / 17 * r))
        return pts
    if name == "star":
        pts = []
        for i in range(11):
            ang = -math.pi / 2 + i * math.pi / 5
            rad = r if i % 2 == 0 else r * 0.45
            pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
        return pts
    if name == "music":
        return [(cx - r * 0.5, cy + r * 0.7), (cx - r * 0.5, cy - r * 0.7),
                (cx + r * 0.6, cy - r * 0.95), (cx + r * 0.6, cy + r * 0.45)]
    raise ValueError(f"未知のアイコン: {name!r}"
                     "（circle/check/arrow/heart/star/spark/music）")


ICONS = ("circle", "check", "arrow", "heart", "star", "spark", "music")


def _draw_icon(frame, name, center, r, color, p, width=9):
    """アイコンを p (0-1) まで描く。線が引かれていく動きになる。"""
    if p <= 0:
        return
    layer = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    cx, cy = center
    if name == "circle":
        d.arc([cx - r, cy - r, cx + r, cy + r], start=-90,
              end=-90 + 360 * clamp01(p), fill=color, width=width)
    elif name == "spark":
        for ang in (-90, -30, 30, 90, 150, 210):
            a = math.radians(ang)
            r0, r1 = r * 0.35, r * (0.35 + 0.65 * clamp01(p))
            d.line([cx + r0 * math.cos(a), cy + r0 * math.sin(a),
                    cx + r1 * math.cos(a), cy + r1 * math.sin(a)],
                   fill=color, width=width)
    else:
        pts = _partial_polyline(_icon_points(name, cx, cy, r), p)
        if len(pts) >= 2:
            d.line(pts, fill=color, width=width, joint="curve")
        if name == "music" and p > 0.05:
            d.ellipse([cx - r * 0.85, cy + r * 0.5, cx - r * 0.15, cy + r * 0.95],
                      fill=color)
        if name == "music" and p > 0.95:
            d.ellipse([cx + r * 0.25, cy + r * 0.25, cx + r * 0.95, cy + r * 0.7],
                      fill=color)
    frame.alpha_composite(layer)


# ---- シーンフレーム生成 -------------------------------------------------------
# 各シーンは frame(t) を返す関数を作る。単体パターンと reel の両方で使う。

def _bounce_scene(lines, theme, font, size, bg_path=None, face_box=None,
                  stagger=0.45, start=0.25, line_size=104, accent_last=True):
    w, h = size
    bg = _background(theme, size, bg_path)
    els = []
    for i, spec in enumerate(lines):
        color = theme["accent"] if (accent_last and i == len(lines) - 1
                                    and len(lines) > 1) else theme["ink"]
        els.append(_element(spec, color, font, line_size, w - 90))
    layers = [_text_layer(el, size) for el in els]
    line_h = max(s[1] for _, s in layers) * 1.28
    block_h = line_h * len(els)
    cy, scale = _block_center_y(face_box, size, block_h)
    top = cy - block_h * scale / 2

    def frame(t):
        img = bg.copy()
        for i, (layer, (_, th)) in enumerate(layers):
            p = clamp01((t - start - i * stagger) / 0.5)
            if p <= 0:
                continue
            e = ease_out_back(p)
            y = top + (i + 0.5) * line_h * scale + (1 - e) * 90 * scale
            _place(img, layer, (w / 2, y),
                   scale=scale * (0.6 + 0.4 * e), alpha=clamp01(p * 2.5))
        return img

    cues = [start + i * stagger for i in range(len(els))]
    return frame, cues


def _word_switch_scene(words, icons, theme, font, size, bg_path=None,
                       face_box=None, word_size=118):
    w, h = size
    bg = _background(theme, size, bg_path)
    if icons is None:
        icons = ["spark", "check", "arrow", "heart", "star", "music"]
    els = [_element(spec, theme["ink"], font, word_size, w - 90)
           for spec in words]
    layers = [_text_layer(el, size) for el in els]
    block_h = h * 0.42
    cy, scale = _block_center_y(face_box, size, block_h)
    n = len(els)

    def frame(t, duration):
        img = bg.copy()
        slot = duration / n
        idx = min(n - 1, int(t / slot))
        local = t - idx * slot
        # 入り: 弾んで登場 / 出: 次の言葉の直前に上へ抜ける（最後は残す）
        p_in = ease_out_back(clamp01(local / 0.45))
        p_out = 0.0
        if idx < n - 1:
            p_out = ease_in_out(clamp01((local - (slot - 0.3)) / 0.3))
        y = cy + h * 0.06 * scale + (1 - p_in) * 70 - p_out * 90
        _place(img, layers[idx][0], (w / 2, y),
               scale=scale * (0.7 + 0.3 * p_in),
               alpha=clamp01(local / 0.2) * (1 - p_out))
        icon = icons[idx % len(icons)]
        _draw_icon(img, icon, (w / 2, cy - h * 0.13 * scale),
                   r=54 * scale, color=theme["accent"],
                   p=ease_out_cubic(clamp01((local - 0.15) / 0.6)) * (1 - p_out),
                   width=max(4, int(9 * scale)))
        # 進捗ドット
        d = ImageDraw.Draw(img)
        for i in range(n):
            x = w / 2 + (i - (n - 1) / 2) * 34
            col = theme["accent"] if i == idx else theme["sub"]
            r = 8 if i == idx else 5
            d.ellipse([x - r, cy + h * 0.17 * scale - r,
                       x + r, cy + h * 0.17 * scale + r], fill=col)
        return img

    return frame


def _logo_gather_scene(words, logo_text, sub_text, theme, font, size,
                       bg_path=None, face_box=None, logo_font=None):
    w, h = size
    bg = _background(theme, size, bg_path)
    els = [_element(spec, theme["ink"], font, 84, w - 140) for spec in words]
    layers = [_text_layer(el, size) for el in els]
    logo_el = _element({"text": logo_text, "font": logo_font or font,
                        "size": 96}, theme["ink"], font, 96, w - 120)
    logo_layer, _ = _text_layer(logo_el, size)
    sub_layer = None
    if sub_text:
        sub_el = _element(sub_text, theme["sub"], font, 40, w - 120)
        sub_layer, _ = _text_layer(sub_el, size)
    block_h = h * 0.4
    cy, scale = _block_center_y(face_box, size, block_h)
    # 散らばった開始位置（決定的）と、集まる先（ロゴの上・下に整列）
    starts = [(-0.32, -0.20, -10), (0.34, -0.14, 8), (-0.30, 0.18, 7),
              (0.32, 0.22, -8), (0.0, -0.28, 5), (0.0, 0.30, -5)]
    line_h = 104 * scale
    word_spacing = 100 * scale

    def frame(t, duration):
        img = bg.copy()
        gather = ease_in_out(clamp01((t - 0.2) / (duration * 0.45)))
        for i, (layer, _) in enumerate(layers):
            sx, sy, ang = starts[i % len(starts)]
            start_pos = (w / 2 + sx * w, cy + sy * h)
            end_pos = (w / 2,
                       cy - 30 * scale - (len(layers) - 1 - i) * word_spacing)
            pos = (start_pos[0] + (end_pos[0] - start_pos[0]) * gather,
                   start_pos[1] + (end_pos[1] - start_pos[1]) * gather)
            _place(img, layer, pos, scale=scale * (0.85 + 0.15 * gather),
                   alpha=clamp01(t / 0.3), angle=ang * (1 - gather))
        # ロゴ: 集まり切る頃に中央へ弾んで静止する（余韻はゆっくり）
        p_logo = ease_out_back(clamp01((t - duration * 0.5) / 0.7))
        if p_logo > 0:
            _place(img, logo_layer, (w / 2, cy + line_h * 0.8),
                   scale=scale * (0.7 + 0.3 * p_logo),
                   alpha=clamp01((t - duration * 0.5) / 0.3))
            # アクセントの下線が伸びる
            d = ImageDraw.Draw(img)
            uw = w * 0.34 * ease_out_cubic(clamp01((t - duration * 0.55) / 0.6))
            y = cy + line_h * 1.38
            d.rounded_rectangle([w / 2 - uw / 2, y, w / 2 + uw / 2, y + 8],
                                radius=4, fill=theme["accent"])
        if sub_layer is not None:
            p_sub = clamp01((t - duration * 0.68) / 0.5)
            if p_sub > 0:
                _place(img, sub_layer, (w / 2, cy + line_h * 1.82),
                       scale=scale, alpha=p_sub)
        return img

    return frame


# ---- 音（BGM・効果音・無音トラック） ------------------------------------------
def _synth_sfx_wav(path, duration, cues, sample_rate=48000):
    """効果音キューを合成した wav を書く。cue が無ければ明示的な無音。

    cues: [{"at": 秒, "kind": "pop"|"whoosh"|"chime", "volume": 0-1}]
    無音区間も「無音の音声」として全体に敷く（音声トラック自体は常にある）。
    """
    n = int(duration * sample_rate)
    buf = np.zeros(n, dtype=np.float32)
    rng = np.random.default_rng(7)
    for cue in cues or []:
        at = float(cue.get("at", 0))
        kind = cue.get("kind", "pop")
        vol = float(cue.get("volume", 0.5))
        start = int(at * sample_rate)
        if start >= n:
            continue
        if kind == "whoosh":
            m = int(0.35 * sample_rate)
            seg = rng.standard_normal(m).astype(np.float32)
            seg = np.convolve(seg, np.ones(240) / 240, mode="same")
            env = np.sin(np.linspace(0, math.pi, m)) ** 2
            seg = seg * env * vol * 2.2
        elif kind == "chime":
            m = int(0.9 * sample_rate)
            tt = np.arange(m) / sample_rate
            seg = (np.sin(2 * math.pi * 1318 * tt)
                   + 0.5 * np.sin(2 * math.pi * 1975 * tt)) \
                * np.exp(-tt * 4.5) * vol * 0.6
        else:  # pop
            m = int(0.18 * sample_rate)
            tt = np.arange(m) / sample_rate
            freq = 620 + 520 * np.exp(-tt * 28)
            phase = 2 * math.pi * np.cumsum(freq) / sample_rate
            seg = np.sin(phase) * np.exp(-tt * 16) * vol
        end = min(n, start + len(seg))
        buf[start:end] += seg[:end - start].astype(np.float32)
    buf = np.clip(buf, -0.95, 0.95)
    stereo = np.repeat((buf * 32767).astype(np.int16)[:, None], 2, axis=1)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(stereo.tobytes())
    return path


def _mux_audio(video_path, out_path, duration, cues, bgm=None):
    """映像に効果音 wav（無音含む）と任意の BGM を付けて out_path へ。"""
    with tempfile.TemporaryDirectory(prefix="reelkit_mg_") as tmp:
        sfx_wav = os.path.join(tmp, "sfx.wav")
        _synth_sfx_wav(sfx_wav, duration, cues)
        cmd = ["ffmpeg", "-y", "-loglevel", "error",
               "-i", video_path, "-i", sfx_wav]
        if bgm:
            bgm_path = bgm["source"] if isinstance(bgm, dict) else bgm
            volume = float(bgm.get("volume", 0.35)) if isinstance(bgm, dict) else 0.35
            fade_out = float(bgm.get("fade_out", 0.8)) if isinstance(bgm, dict) else 0.8
            cmd += ["-stream_loop", "-1", "-i", str(bgm_path)]
            chain = (f"[2:a]atrim=0:{duration},volume={volume},"
                     f"afade=t=out:st={max(0.0, duration - fade_out)}:d={fade_out}[bgm];"
                     f"[1:a][bgm]amix=inputs=2:duration=first:normalize=0[aout]")
            cmd += ["-filter_complex", chain, "-map", "0:v", "-map", "[aout]"]
        else:
            cmd += ["-map", "0:v", "-map", "1:a"]
        cmd += ["-c:v", "copy", "-c:a", "aac", "-t", str(duration), out_path]
        subprocess.run(cmd, check=True)
    return out_path


def _render_with_audio(frame_fn, duration, out_path, fps, cues, bgm):
    n = max(1, int(round(duration * fps)))
    with tempfile.TemporaryDirectory(prefix="reelkit_mg_") as tmp:
        silent = os.path.join(tmp, "silent.mp4")
        render_video(frame_fn, n, silent, fps=fps)
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        _mux_audio(silent, os.path.abspath(out_path), duration, cues, bgm)
    return out_path


# ---- 単体パターン -------------------------------------------------------------
def bounce_lines(out_path, lines=("得意な作業を", "得意なAIへ"),
                 theme=None, font=1, duration=3.0, fps=FPS, size=(W, H),
                 bg_path=None, face_box=None, stagger=0.45, line_size=104,
                 accent_last=True, sfx="auto", bgm=None):
    """大きな文字が1行ずつ弾んで登場する。

    lines は文字列か {"text","color","font","size"} のリスト。
    sfx="auto" で各行の登場に pop を置く。sfx=None で無音トラックのみ。
    """
    th = get_theme(theme)
    frame, cues = _bounce_scene(lines, th, font, size, bg_path, face_box,
                                stagger=stagger, line_size=line_size,
                                accent_last=accent_last)
    cue_list = ([{"at": c, "kind": "pop"} for c in cues]
                if sfx == "auto" else (sfx or []))
    return _render_with_audio(lambda i, t: frame(t), duration, out_path,
                              fps, cue_list, bgm)


def word_switch_icon(out_path, words=("考える。", "作る。", "届ける。"),
                     icons=None, theme=None, font=1, duration=4.0, fps=FPS,
                     size=(W, H), bg_path=None, face_box=None, word_size=118,
                     sfx="auto", bgm=None):
    """言葉が順に切り替わり、アイコンが線で描かれる。

    icons は words と同順のアイコン名（circle/check/arrow/heart/star/
    spark/music）。省略時は spark→check→arrow→… の順に回す。
    """
    th = get_theme(theme)
    frame = _word_switch_scene(words, icons, th, font, size, bg_path,
                               face_box, word_size=word_size)
    slot = duration / len(words)
    cue_list = ([{"at": i * slot, "kind": "whoosh"} for i in range(len(words))]
                if sfx == "auto" else (sfx or []))
    return _render_with_audio(lambda i, t: frame(t, duration), duration,
                              out_path, fps, cue_list, bgm)


def logo_gather(out_path, words=("考える。", "作る。", "届ける。"),
                logo_text="Nokia Lee", sub_text="ちなみに、全部AIです。",
                theme=None, font=1, logo_font=4, duration=4.0, fps=FPS,
                size=(W, H), bg_path=None, face_box=None,
                sfx="auto", bgm=None):
    """文字が中央に集まってロゴ風に静止して終わるエンドシーン。

    logo_font はロゴ文字のフォント（6択、既定4=Kaisei Decol。
    エンドページの焼き込み文字に限る既存ルールに合わせた既定）。
    """
    th = get_theme(theme)
    frame = _logo_gather_scene(words, logo_text, sub_text, th, font, size,
                               bg_path, face_box, logo_font=logo_font)
    cue_list = ([{"at": 0.2, "kind": "whoosh"},
                 {"at": duration * 0.5, "kind": "chime"}]
                if sfx == "auto" else (sfx or []))
    return _render_with_audio(lambda i, t: frame(t, duration), duration,
                              out_path, fps, cue_list, bgm)


# ---- 完成形（3シーン） ---------------------------------------------------------
def cue_sheet(scene_durations=(4.0, 4.0, 4.0), n_lines=2, n_words=3,
              stagger=0.45):
    """自動効果音キューの時刻一覧（秒）。BGM のビート合わせの目安にも使う。

    転換・テロップは「入り切る時刻」をビートに合わせる既存ルール通り、
    ここでは登場開始ではなく弾みが収まる頃（開始+0.5秒）を返す。
    """
    d1, d2, d3 = scene_durations
    cues = [{"at": round(0.25 + i * stagger + 0.5, 3), "kind": "pop",
             "scene": 1, "what": f"line{i + 1}"} for i in range(n_lines)]
    slot = d2 / n_words
    cues += [{"at": round(d1 + i * slot + 0.45, 3), "kind": "whoosh",
              "scene": 2, "what": f"word{i + 1}"} for i in range(n_words)]
    cues += [{"at": round(d1 + d2 + 0.2, 3), "kind": "whoosh",
              "scene": 3, "what": "gather"},
             {"at": round(d1 + d2 + d3 * 0.5 + 0.7, 3), "kind": "chime",
              "scene": 3, "what": "logo_settle"}]
    return cues


def motion_graphics_reel(
        out_path,
        lines=("まだ知らない私に、", "会いに来て。"),
        words=("考える。", "作る。", "届ける。"),
        icons=None,
        logo_text="Nokia Lee",
        sub_text="ちなみに、全部AIです。",
        theme=None, font=1, logo_font=4,
        scene_durations=(4.0, 4.0, 4.0), fps=FPS, size=(W, H),
        bg_path=None, face_box=None, stagger=0.45,
        sfx="auto", bgm=None, cue_sheet_path=None):
    """bounce_lines → word_switch_icon → logo_gather の完成形（既定12秒）。

    - scene_durations: ナレーション付きは narration.py で測った発話尺
      （1シーン1文）を渡す。尺合わせに動画をスローしない。
    - sfx: "auto"（登場・切替・ロゴ静止に効果音）/ None（無音トラックのみ）/
      [{"at":秒,"kind":"pop"|"whoosh"|"chime","volume":0-1}] の明示指定。
    - bgm: パスか {"source":パス,"volume":0.35,"fade_out":0.8}。
      BGM のビートは cue_sheet() の時刻に合わせると入りがそろう。
    - cue_sheet_path: 指定すると効果音キューの JSON を書き出す。
    """
    th = get_theme(theme)
    d1, d2, d3 = (float(d) for d in scene_durations)
    total = d1 + d2 + d3
    f1, _ = _bounce_scene(lines, th, font, size, bg_path, face_box,
                          stagger=stagger)
    f2 = _word_switch_scene(words, icons, th, font, size, bg_path, face_box)
    f3 = _logo_gather_scene(words, logo_text, sub_text, th, font, size,
                            bg_path, face_box, logo_font=logo_font)

    def frame_fn(i, t):
        if t < d1:
            return f1(t)
        if t < d1 + d2:
            return f2(t - d1, d2)
        return f3(t - d1 - d2, d3)

    if sfx == "auto":
        cues = cue_sheet((d1, d2, d3), n_lines=len(lines),
                         n_words=len(words), stagger=stagger)
        # 効果音は「入り切る時刻」より少し前（動きの始まり）に置く
        cue_list = [{"at": max(0.0, c["at"] - 0.45), "kind": c["kind"]}
                    for c in cues]
    else:
        cues = sfx or []
        cue_list = cues
    if cue_sheet_path:
        with open(cue_sheet_path, "w", encoding="utf-8") as f:
            json.dump({"duration": total, "scene_durations": [d1, d2, d3],
                       "cues": cues}, f, ensure_ascii=False, indent=2)
    return _render_with_audio(frame_fn, total, out_path, fps, cue_list, bgm)

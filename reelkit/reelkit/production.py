"""reelkit.production -- 実制作向けのタイムライン合成

既存パターンは静止画から単体クリップを作る素材集だった。このモジュールは
P0パターンを、生成済み動画・日本語テロップ・音声・CTAを含む1本のリールへ
組み立てるための制作基盤。

レシピはJSONで、セグメントを並べ、セグメント間に転換を置く。転換は
前セグメントの末尾と次セグメントの先頭を重ねる。音声は元動画の該当範囲を
保持し、転換区間でフェードして混ぜる。カード区間は無音になる。

最小例:
    {
      "output": {"width": 720, "height": 1280, "fps": 30},
      "segments": [
        {"source": "scene1.mp4", "source_start": 0.5, "duration": 2.5,
         "overlays": [{"type": "box_caption", "text": "今日のフック",
                       "start": 0.2, "duration": 2.0}],
         "transition": {"type": "chevron_wipe", "duration": 0.6}},
        {"source": "scene2.mp4", "duration": 2.5}
      ]
    }

CLI:
    python3 -m reelkit.production recipe.json --out reel.mp4 \
        --contact-sheet contact.jpg --report report.json
"""
from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from .core import JP_FONTS, clamp01, ease_in_out, ease_out_cubic, font_path, jp_font_path
from .svg_io import load_svg_layer

# 日本語フォント6択（core.JP_FONTS）。デフォルトは1 zen_maru_black。
JP_SANS = "zen_maru_black"
JP_SANS_BOLD = "zen_maru_black"
JP_SERIF_BOLD = "shippori_mincho"

NAVY = (22, 33, 62, 255)
GOLD = (184, 147, 63, 255)
WHITE = (255, 255, 255, 255)
BLACK = (0, 0, 0, 255)

TRANSITION_TYPES = {"chevron_wipe", "slide_panel", "chevron_sweep"}
OVERLAY_TYPES = {"box_caption", "slide_in_title", "cta_rise"}


class RecipeError(ValueError):
    """レシピが制作仕様を満たしていない。"""


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def parse_color(value: Any, default: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    if value is None:
        return default
    if isinstance(value, str):
        text = value.strip().lstrip("#")
        if len(text) == 6:
            return tuple(int(text[i:i + 2], 16) for i in (0, 2, 4)) + (255,)  # type: ignore[return-value]
        if len(text) == 8:
            return tuple(int(text[i:i + 2], 16) for i in (0, 2, 4, 6))  # type: ignore[return-value]
        raise RecipeError(f"色の形式が不正です: {value!r}")
    if isinstance(value, (list, tuple)) and len(value) in (3, 4):
        vals = [int(v) for v in value]
        if any(v < 0 or v > 255 for v in vals):
            raise RecipeError(f"色の値が範囲外です: {value!r}")
        return tuple(vals + [255] if len(vals) == 3 else vals)  # type: ignore[return-value]
    raise RecipeError(f"色の形式が不正です: {value!r}")


def resolve_path(value: str, base_dir: str | Path) -> Path:
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = Path(base_dir) / path
    return path.resolve()


def probe_media(path: str | Path) -> dict[str, Any]:
    """ffprobeの結果を辞書で返す。"""
    cmd = [
        "ffprobe", "-v", "error", "-show_streams", "-show_format",
        "-of", "json", str(path),
    ]
    try:
        out = subprocess.check_output(cmd, text=True)
    except (OSError, subprocess.CalledProcessError) as exc:
        raise RecipeError(f"メディアを確認できません: {path}") from exc
    return json.loads(out)


def _stream(probe: dict[str, Any], codec_type: str) -> dict[str, Any] | None:
    for stream in probe.get("streams", []):
        if stream.get("codec_type") == codec_type:
            return stream
    return None


def validate_recipe(recipe: dict[str, Any], base_dir: str | Path = ".") -> dict[str, Any]:
    """レシピを検査し、既定値を補ったコピーを返す。"""
    if not isinstance(recipe, dict):
        raise RecipeError("レシピはJSONオブジェクトで指定してください")
    result = json.loads(json.dumps(recipe))
    output = result.setdefault("output", {})
    output.setdefault("width", 720)
    output.setdefault("height", 1280)
    output.setdefault("fps", 30)
    for key in ("width", "height", "fps"):
        if not _is_number(output[key]) or output[key] <= 0:
            raise RecipeError(f"output.{key} は正の数で指定してください")
    if int(output["width"]) % 2 or int(output["height"]) % 2:
        raise RecipeError("output.width / height は偶数で指定してください")

    music = result.get("music")
    if music is not None:
        if not isinstance(music, dict) or not music.get("source"):
            raise RecipeError("music.source が必要です")
        music_path = resolve_path(str(music["source"]), base_dir)
        if not music_path.is_file():
            raise RecipeError(f"音楽素材が見つかりません: {music_path}")
        music["_source_path"] = str(music_path)
        for key in ("volume", "source_start", "fade_in", "fade_out", "bpm", "beat_offset"):
            if key in music and (not _is_number(music[key]) or music[key] < 0):
                raise RecipeError(f"music.{key} が不正です")
    if "source_audio_volume" in result:
        vol = result["source_audio_volume"]
        if not _is_number(vol) or vol < 0:
            raise RecipeError("source_audio_volume が不正です")

    segments = result.get("segments")
    if not isinstance(segments, list) or not segments:
        raise RecipeError("segments を1件以上指定してください")

    for i, segment in enumerate(segments):
        if not isinstance(segment, dict):
            raise RecipeError(f"segments[{i}] はオブジェクトで指定してください")
        duration = segment.get("duration")
        if not _is_number(duration) or duration <= 0:
            raise RecipeError(f"segments[{i}].duration は正の数で指定してください")
        seg_type = segment.get("type")
        if seg_type not in (None, "video", "image", "end_card", "solid"):
            raise RecipeError(f"segments[{i}].type が不正です: {seg_type!r}")
        if seg_type == "end_card":
            if not str(segment.get("title", "")).strip():
                raise RecipeError(f"segments[{i}].title が必要です")
        elif seg_type == "solid":
            parse_color(segment.get("color"), NAVY)
        else:
            source = segment.get("source")
            if not source:
                raise RecipeError(f"segments[{i}].source が必要です")
            path = resolve_path(str(source), base_dir)
            if not path.is_file():
                raise RecipeError(f"素材が見つかりません: {path}")
            segment["_source_path"] = str(path)
            source_start = segment.get("source_start", 0)
            if not _is_number(source_start) or source_start < 0:
                raise RecipeError(f"segments[{i}].source_start が不正です")
            probe = probe_media(path)
            if _stream(probe, "video") is None and seg_type != "image":
                # 静止画もffprobeではvideoストリームとして出る。ここに来るのは
                # 音声だけ、または読めない素材。
                raise RecipeError(f"映像素材として読めません: {path}")
            media_duration = float(probe.get("format", {}).get("duration") or 0)
            # 静止画はdurationが無い/短いので、動画らしい長さのときだけ範囲を見る。
            if media_duration > 1.0 and source_start + duration > media_duration + 0.05:
                raise RecipeError(
                    f"segments[{i}] が素材の長さを超えています: "
                    f"{source_start}+{duration} > {media_duration:.3f}"
                )
            segment["_has_audio"] = _stream(probe, "audio") is not None
            segment["_media_duration"] = media_duration

        overlays = segment.setdefault("overlays", [])
        if not isinstance(overlays, list):
            raise RecipeError(f"segments[{i}].overlays は配列で指定してください")
        for j, overlay in enumerate(overlays):
            if not isinstance(overlay, dict):
                raise RecipeError(f"segments[{i}].overlays[{j}] はオブジェクトで指定してください")
            otype = overlay.get("type")
            if otype not in OVERLAY_TYPES:
                raise RecipeError(f"未対応のoverlayです: {otype!r}")
            start = overlay.get("start", 0)
            odur = overlay.get("duration", duration - start)
            if not _is_number(start) or start < 0 or not _is_number(odur) or odur <= 0:
                raise RecipeError(f"segments[{i}].overlays[{j}] の時刻が不正です")
            if start + odur > duration + 0.001:
                raise RecipeError(f"segments[{i}].overlays[{j}] がセグメントを超えています")
            overlay["start"] = float(start)
            overlay["duration"] = float(odur)
            if otype in ("box_caption", "slide_in_title"):
                if not str(overlay.get("text", "")).strip():
                    raise RecipeError(f"segments[{i}].overlays[{j}].text が必要です")
            if otype == "cta_rise":
                design = overlay.get("design")
                if not design:
                    raise RecipeError(f"segments[{i}].overlays[{j}].design が必要です")
                path = resolve_path(str(design), base_dir)
                if not path.is_file():
                    raise RecipeError(f"CTAデザインが見つかりません: {path}")
                overlay["_design_path"] = str(path)
                if overlay.get("design_light"):
                    light_path = resolve_path(str(overlay["design_light"]), base_dir)
                    if not light_path.is_file():
                        raise RecipeError(f"CTA白文字デザインが見つかりません: {light_path}")
                    overlay["_design_light_path"] = str(light_path)
                blend = overlay.get("blend", "normal")
                if blend not in ("normal", "screen", "multiply", "auto"):
                    raise RecipeError(f"未対応のCTA blendです: {blend!r}")

        transition = segment.get("transition")
        if transition is not None:
            if i == len(segments) - 1:
                raise RecipeError("最後のセグメントにはtransitionを置けません")
            if not isinstance(transition, dict):
                raise RecipeError(f"segments[{i}].transition はオブジェクトで指定してください")
            ttype = transition.get("type")
            if ttype not in TRANSITION_TYPES:
                raise RecipeError(f"未対応のtransitionです: {ttype!r}")
            tdur = transition.get("duration", 0.6)
            if not _is_number(tdur) or tdur <= 0:
                raise RecipeError(f"segments[{i}].transition.duration が不正です")
            next_duration = segments[i + 1].get("duration")
            if _is_number(next_duration) and tdur >= min(duration, next_duration):
                raise RecipeError("transitionは前後のセグメントより短くしてください")
            transition["duration"] = float(tdur)
            if transition.get("design"):
                design_path = resolve_path(str(transition["design"]), base_dir)
                if not design_path.is_file():
                    raise RecipeError(f"transitionデザインが見つかりません: {design_path}")
                transition["_design_path"] = str(design_path)

    return result


def timeline_starts(recipe: dict[str, Any]) -> tuple[list[float], float]:
    starts: list[float] = []
    cursor = 0.0
    segments = recipe["segments"]
    for i, segment in enumerate(segments):
        starts.append(cursor)
        cursor += float(segment["duration"])
        transition = segment.get("transition")
        if transition and i < len(segments) - 1:
            cursor -= float(transition["duration"])
    return starts, cursor


# ---- 日本語テキスト ----

def _font(query, size: int) -> ImageFont.FreeTypeFont:
    # query は JP_FONTS のキー名・番号(1-6)、ファイルパス、fc-match クエリのいずれか
    if isinstance(query, int) or str(query) in JP_FONTS or str(query).isdigit():
        return ImageFont.truetype(jp_font_path(query), int(size))
    import os
    if os.path.exists(str(query)):
        return ImageFont.truetype(str(query), int(size))
    return ImageFont.truetype(font_path(str(query)), int(size))


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont,
              max_width: float) -> list[str]:
    """日本語を文字幅で折り返す。明示改行は保持する。"""
    lines: list[str] = []
    for paragraph in str(text).split("\n"):
        if not paragraph:
            lines.append("")
            continue
        current = ""
        for ch in paragraph:
            trial = current + ch
            if current and draw.textlength(trial, font=font) > max_width:
                # 行頭に句読点や閉じ括弧を置かない。
                if ch in "、。！？!?）)]」』・ー":
                    current = trial
                    lines.append(current)
                    current = ""
                else:
                    lines.append(current)
                    current = ch
            else:
                current = trial
        if current or not lines:
            lines.append(current)
    return lines


def fit_text_block(text: str, query: str, max_width: float, max_height: float,
                   start_size: int, min_size: int = 28,
                   line_spacing: float = 1.18) -> tuple[ImageFont.FreeTypeFont, list[str], bool]:
    probe = Image.new("RGB", (10, 10))
    draw = ImageDraw.Draw(probe)
    size = int(start_size)
    while size >= min_size:
        font = _font(query, size)
        lines = wrap_text(draw, text, font, max_width)
        height = size * line_spacing * len(lines)
        if height <= max_height:
            return font, lines, True
        size -= 2
    font = _font(query, min_size)
    return font, wrap_text(draw, text, font, max_width), False


def _draw_lines(draw: ImageDraw.ImageDraw, lines: list[str], font: ImageFont.FreeTypeFont,
                x: float, y: float, fill: tuple[int, int, int, int],
                align: str = "center", line_spacing: float = 1.18,
                stroke_width: int = 0,
                stroke_fill: tuple[int, int, int, int] | None = None) -> float:
    line_h = font.size * line_spacing
    for i, line in enumerate(lines):
        width = draw.textlength(line, font=font)
        lx = x - width / 2 if align == "center" else x
        draw.text((lx, y + i * line_h), line, font=font, fill=fill,
                  stroke_width=stroke_width, stroke_fill=stroke_fill)
    return line_h * len(lines)


def _with_alpha(layer: Image.Image, alpha: float) -> Image.Image:
    if alpha >= 0.999:
        return layer
    out = layer.copy()
    a = out.split()[3].point(lambda v: int(v * clamp01(alpha)))
    out.putalpha(a)
    return out


def _shifted(layer: Image.Image, dx: int = 0, dy: int = 0) -> Image.Image:
    out = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    out.alpha_composite(layer, (int(dx), int(dy)))
    return out


# ---- P0オーバーレイ ----

def box_caption_layer(size: tuple[int, int], overlay: dict[str, Any],
                      warnings: list[str]) -> Image.Image:
    """白ボックス＋日本語テロップの静止レイヤー。"""
    width, height = size
    anchor = overlay.get("anchor", "lower")
    box_w = int(overlay.get("box_width", min(width - 80, 560)))
    box_x = int(overlay.get("x", 40 if anchor == "lower" else (width - box_w) // 2))
    max_text_w = box_w - 48
    font, lines, fits = fit_text_block(
        str(overlay["text"]), overlay.get("font", JP_SANS_BOLD),
        max_text_w, float(overlay.get("max_height", 190)),
        int(overlay.get("font_size", 52)), int(overlay.get("min_font_size", 30)),
    )
    if not fits:
        warnings.append(f"box_captionの文字が収まりません: {overlay['text']!r}")
    line_h = font.size * 1.18
    box_h = int(line_h * len(lines) + 36)
    if "y" in overlay:
        box_y = int(overlay["y"])
    elif anchor == "upper":
        box_y = int(height * 0.12)
    elif anchor == "center":
        box_y = (height - box_h) // 2
    else:
        box_y = int(height * 0.76) - box_h // 2
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    bg = parse_color(overlay.get("box_color"), WHITE)
    fg = parse_color(overlay.get("text_color"), NAVY)
    draw.rounded_rectangle([box_x, box_y, box_x + box_w, box_y + box_h],
                           radius=int(overlay.get("radius", 14)), fill=bg)
    text_h = line_h * len(lines)
    _draw_lines(draw, lines, font, box_x + box_w / 2,
                box_y + (box_h - text_h) / 2 - font.size * 0.08, fg)
    return layer


def slide_title_layer(size: tuple[int, int], overlay: dict[str, Any],
                      warnings: list[str]) -> Image.Image:
    """横から入る日本語フックタイトルの静止レイヤー。"""
    width, height = size
    anchor = overlay.get("anchor", "lower_left")
    max_w = float(overlay.get("max_width", width - 120))
    font, lines, fits = fit_text_block(
        str(overlay["text"]), overlay.get("font", JP_SANS_BOLD),
        max_w, float(overlay.get("max_height", 300)),
        int(overlay.get("font_size", 68)), int(overlay.get("min_font_size", 34)),
        line_spacing=1.22,
    )
    if not fits:
        warnings.append(f"slide_in_titleの文字が収まりません: {overlay['text']!r}")
    line_h = font.size * 1.22
    text_h = line_h * len(lines)
    if anchor == "center":
        x, y, align = width / 2, (height - text_h) / 2, "center"
    elif anchor == "upper_left":
        x, y, align = 48, height * 0.12, "left"
    elif anchor == "lower_center":
        x, y, align = width / 2, height * 0.72 - text_h / 2, "center"
    else:
        x, y, align = 48, height * 0.72 - text_h / 2, "left"
    x = float(overlay.get("x", x))
    y = float(overlay.get("y", y))
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    color = parse_color(overlay.get("color"), WHITE)
    # 写真の上でも読めるよう、影を先に描く。
    _draw_lines(draw, lines, font, x + 3, y + 4, (0, 0, 0, 170),
                align=align, line_spacing=1.22)
    _draw_lines(draw, lines, font, x, y, color, align=align,
                line_spacing=1.22, stroke_width=1,
                stroke_fill=(0, 0, 0, 120))
    return layer


def cta_design_layer(size: tuple[int, int], overlay: dict[str, Any]):
    """CTAバッジを最終位置に置いたレイヤー。上昇はapply側で行う。

    blend="auto" のときは黒文字版と白文字版のペアを返す。背景の明るさで
    画素ごとに使い分け、黒髪の上でも白い服の上でもバッジが見えるようにする。
    白文字版が無ければ黒文字版のRGB反転で代用する。
    """
    width, height = size
    design = Image.open(overlay["_design_path"]).convert("RGBA")
    target_w = int(overlay.get("width", min(500, width - 140)))
    scale = target_w / design.width
    target_h = max(1, int(design.height * scale))
    opacity = float(overlay.get("opacity", 0.92))
    center_x = float(overlay.get("center_x", width / 2))
    center_y = float(overlay.get("center_y", height * 0.73))
    pos = (int(center_x - target_w / 2), int(center_y - target_h / 2))

    def placed(img: Image.Image) -> Image.Image:
        img = img.resize((target_w, target_h), Image.LANCZOS)
        img = _with_alpha(img, opacity)
        layer = Image.new("RGBA", size, (0, 0, 0, 0))
        layer.alpha_composite(img, pos)
        return layer

    dark_layer = placed(design)
    if overlay.get("blend") != "auto":
        return dark_layer
    if overlay.get("_design_light_path"):
        light = Image.open(overlay["_design_light_path"]).convert("RGBA")
    else:
        arr = np.asarray(design).copy()
        arr[:, :, :3] = 255 - arr[:, :, :3]
        light = Image.fromarray(arr, "RGBA")
    return {"dark": dark_layer, "light": placed(light)}


def apply_overlay(frame: Image.Image, overlay: dict[str, Any], local_t: float,
                  layer: Image.Image) -> Image.Image:
    start = float(overlay.get("start", 0))
    duration = float(overlay.get("duration", 0))
    t = local_t - start
    if t < 0 or t > duration:
        return frame
    otype = overlay["type"]
    if otype == "box_caption":
        slide = ease_out_cubic(t / 0.35)
        fade_in = clamp01(t / 0.18)
        fade_out = 1 - clamp01((t - (duration - 0.25)) / 0.25)
        dx = int((1 - slide) * -frame.width * 0.72)
        frame.alpha_composite(_with_alpha(_shifted(layer, dx=dx),
                                          min(fade_in, fade_out)))
    elif otype == "slide_in_title":
        direction = overlay.get("direction", "left")
        slide = ease_out_cubic(t / float(overlay.get("slide_duration", 0.45)))
        fade_out = 1 - clamp01((t - (duration - 0.3)) / 0.3)
        dx = int((1 - slide) * frame.width * (1 if direction == "right" else -1))
        frame.alpha_composite(_with_alpha(_shifted(layer, dx=dx), fade_out))
    elif otype == "cta_rise":
        rise_dur = float(overlay.get("rise_duration", 0.8))
        p = ease_out_cubic(t / rise_dur)
        dy = int((1 - p) * frame.height * 0.42)
        fade_in = clamp01(t / 0.25)
        blend = overlay.get("blend", "normal")
        if blend == "auto":
            # 背景輝度で自動判定: 暗い部分（黒髪など）は白文字版をスクリーン、
            # 明るい部分（白い服など）は黒文字版を乗算。境界はぼかして混ぜる。
            base = np.asarray(frame.convert("RGB")).astype(np.float32)
            lum = (0.2126 * base[:, :, 0] + 0.7152 * base[:, :, 1]
                   + 0.0722 * base[:, :, 2]) / 255.0
            # 輝度を先にぼかすと、髪の束ごとの判定ノイズが消えて
            # 境界が髪の大きな形に沿う。
            lum_blur = float(overlay.get("auto_luminance_blur", 20))
            if lum_blur > 0:
                lum_img = Image.fromarray((lum * 255).astype(np.uint8), "L")
                lum_img = lum_img.filter(ImageFilter.GaussianBlur(lum_blur))
                lum = np.asarray(lum_img).astype(np.float32) / 255.0
            low = float(overlay.get("auto_low", 0.32))
            high = float(overlay.get("auto_high", 0.58))
            w_dark = np.clip((lum - low) / max(high - low, 1e-6), 0, 1)
            w_dark = w_dark * w_dark * (3 - 2 * w_dark)  # smoothstep
            blur = float(overlay.get("auto_blur", 6))
            if blur > 0:
                mask_img = Image.fromarray((w_dark * 255).astype(np.uint8), "L")
                mask_img = mask_img.filter(ImageFilter.GaussianBlur(blur))
                w_dark = np.asarray(mask_img).astype(np.float32) / 255.0
            dark = np.asarray(_shifted(layer["dark"], dy=dy)).astype(np.float32)
            light = np.asarray(_shifted(layer["light"], dy=dy)).astype(np.float32)
            dark_result = base * dark[:, :, :3] / 255.0
            light_result = 255.0 - (255.0 - base) * (255.0 - light[:, :, :3]) / 255.0
            w = w_dark[:, :, None]
            blended = w * dark_result + (1 - w) * light_result
            alpha = (w[:, :, 0] * dark[:, :, 3]
                     + (1 - w[:, :, 0]) * light[:, :, 3]) / 255.0 * fade_in
            out = base * (1 - alpha[:, :, None]) + blended * alpha[:, :, None]
            return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
        shifted = _shifted(layer, dy=dy)
        if blend == "normal":
            frame.alpha_composite(_with_alpha(shifted, fade_in))
        else:
            # 黒文字バッジは白地を乗算で消し、白文字バッジは黒地を
            # スクリーンで消す。素材のアルファだけでは矩形が残るため。
            base = np.asarray(frame.convert("RGB")).astype(np.float32)
            design = np.asarray(shifted).astype(np.float32)
            alpha = (design[:, :, 3:4] / 255.0) * fade_in
            if blend == "multiply":
                blended = base * design[:, :, :3] / 255.0
            else:  # screen
                blended = 255.0 - (255.0 - base) * (255.0 - design[:, :, :3]) / 255.0
            out = base * (1.0 - alpha) + blended * alpha
            return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    return frame


# ---- P0転換（フレーム単位） ----

_DESIGN_CACHE: dict[tuple[str, int], Image.Image] = {}


def _transition_design_layer(transition: dict[str, Any], width: int) -> Image.Image | None:
    path = transition.get("_design_path") or transition.get("design")
    if not path:
        return None
    key = (str(path), width)
    if key not in _DESIGN_CACHE:
        # SVGのviewBox比に合わせて読み込む（chevron_bands.svg は720x1444）。
        import xml.etree.ElementTree as ET
        vb = ET.parse(path).getroot().get("viewBox", "0 0 720 1444").split()
        vw, vh = float(vb[2]), float(vb[3])
        _DESIGN_CACHE[key] = load_svg_layer(path, (width, round(width * vh / vw)))
    return _DESIGN_CACHE[key]


def chevron_wipe_frame(a: Image.Image, b: Image.Image, p: float,
                       transition: dict[str, Any]) -> Image.Image:
    width, height = a.size
    p = ease_in_out(p)
    colors = [parse_color(c, NAVY) for c in transition.get(
        "colors", [NAVY, GOLD, WHITE])]
    dip = int(transition.get("dip", 100))
    fade_edges = int(transition.get("fade_edges", 0))
    direction = transition.get("direction", "down")
    frame = a.copy()

    if direction == "up":
        curtain_h = height * 2
        cy = height + curtain_h - (height + 2 * curtain_h) * p
        mask = Image.new("L", (width, height), 0)
        ImageDraw.Draw(mask).rectangle([0, max(0, int(cy)), width, height], fill=255)
        grad = None
        if fade_edges > 0:
            # 透過はカーテン素材側だけ。Bの出現マスクまで透かすと
            # 両端にAが残って素材失敗に見える。
            xs = np.linspace(0, 1, width)
            e = fade_edges / width
            grad = np.ones(width, dtype=np.float32)
            left = xs < e
            grad[left] = 0.5 - 0.5 * np.cos(np.pi * xs[left] / e)
            right = xs > 1 - e
            grad[right] = 0.5 - 0.5 * np.cos(np.pi * (1 - xs[right]) / e)
        frame.paste(b, (0, 0), mask)
        curtain = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(curtain)
        band_h = height // 3
        for j in range(6):
            top = cy - curtain_h + j * band_h
            bot = top + band_h
            pts = [(0, top), (width // 2, top - dip), (width, top),
                   (width, bot), (width // 2, bot - dip), (0, bot)]
            draw.polygon(pts, fill=colors[j % len(colors)])
        if fade_edges > 0:
            arr = np.asarray(curtain).astype(np.float32)
            arr[:, :, 3] *= grad[None, :]
            curtain = Image.fromarray(arr.astype(np.uint8), "RGBA")
        frame.alpha_composite(curtain)
        return frame

    curtain_h = int(height * 1.05)
    cy = -curtain_h + (height + curtain_h) * p
    mask = Image.new("L", (width, height), 0)
    ImageDraw.Draw(mask).rectangle([0, 0, width, max(0, int(cy))], fill=255)
    grad = None
    if fade_edges > 0:
        xs = np.linspace(0, 1, width)
        e = fade_edges / width
        grad = np.ones(width, dtype=np.float32)
        left = xs < e
        grad[left] = 0.5 - 0.5 * np.cos(np.pi * xs[left] / e)
        right = xs > 1 - e
        grad[right] = 0.5 - 0.5 * np.cos(np.pi * (1 - xs[right]) / e)
        # Bの出現マスクは不透明のまま。透過はカーテン素材側だけ。
    frame.paste(b, (0, 0), mask)
    design_layer = _transition_design_layer(transition, width)
    if design_layer is not None:
        frame.alpha_composite(design_layer, (0, int(cy)))
        return frame
    curtain = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(curtain)
    bounds = [cy + curtain_h * j / len(colors) for j in range(len(colors) + 1)]
    for j, color in enumerate(colors):
        top, bot = bounds[j], bounds[j + 1]
        if j == 0:
            pts = [(0, top), (width, top), (width, bot),
                   (width // 2, bot + dip), (0, bot)]
        else:
            pts = [(0, top), (width // 2, top + dip), (width, top),
                   (width, bot), (width // 2, bot + dip), (0, bot)]
        draw.polygon(pts, fill=color)
    if grad is not None:
        arr = np.asarray(curtain).astype(np.float32)
        arr[:, :, 3] *= grad[None, :]
        curtain = Image.fromarray(arr.astype(np.uint8), "RGBA")
    frame.alpha_composite(curtain)
    return frame


def slide_panel_frame(a: Image.Image, b: Image.Image, p: float,
                      transition: dict[str, Any]) -> Image.Image:
    width, height = a.size
    p = clamp01(p)
    color = parse_color(transition.get("color"), WHITE)
    direction = transition.get("direction", "from_right")
    # 前半でパネルが入り、後半で抜けてBを現す。
    if p < 0.5:
        q = ease_out_cubic(p / 0.5)
        frame = a.copy()
        panel = Image.new("RGBA", (width, height), color)
        if direction == "from_left":
            offset = (-int(width * (1 - q)), 0)
        elif direction == "from_bottom":
            offset = (0, int(height * (1 - q)))
        elif direction == "from_top":
            offset = (0, -int(height * (1 - q)))
        else:
            offset = (int(width * (1 - q)), 0)
        frame.alpha_composite(panel, offset)
        return frame
    q = ease_out_cubic((p - 0.5) / 0.5)
    frame = b.copy()
    panel = Image.new("RGBA", (width, height), color)
    if direction == "from_left":
        offset = (int(width * q), 0)
    elif direction == "from_bottom":
        offset = (0, -int(height * q))
    elif direction == "from_top":
        offset = (0, int(height * q))
    else:
        offset = (-int(width * q), 0)
    frame.alpha_composite(panel, offset)
    return frame


def chevron_sweep_frame(a: Image.Image, b: Image.Image, p: float,
                        transition: dict[str, Any]) -> Image.Image:
    width, height = a.size
    colors = [parse_color(c, NAVY) for c in transition.get(
        "colors", [(252, 65, 64), (255, 189, 84), (79, 142, 255), WHITE])]
    dip = int(transition.get("dip", 260))
    band_w = int(transition.get("band_width", 120))
    stagger = float(transition.get("stagger", 0.12))
    frame = a.copy()
    travel = width + 2 * (dip + band_w)

    def tip(j: int) -> tuple[float, float]:
        local = clamp01((p - j * stagger) / max(0.01, 1 - stagger * (len(colors) - 1)))
        return width + dip + band_w - ease_in_out(local) * travel, local

    last_tip, _ = tip(len(colors) - 1)
    if last_tip + dip < width:
        mask = Image.new("L", (width, height), 0)
        ImageDraw.Draw(mask).rectangle(
            [max(0, int(last_tip + dip)), 0, width, height], fill=255)
        frame.paste(b, (0, 0), mask)
    layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    for j, color in enumerate(colors):
        x, local = tip(j)
        if local <= 0 or x + dip < 0:
            continue
        # 右から左へ進むので矢印は "<"（進行方向を向く）。
        pts = [(x, height // 2), (x + dip, 0), (x + dip - band_w, 0),
               (x - band_w, height // 2), (x + dip - band_w, height),
               (x + dip, height)]
        draw.polygon(pts, fill=color)
    frame.alpha_composite(layer)
    return frame


def transition_frame(a: Image.Image, b: Image.Image, p: float,
                     transition: dict[str, Any]) -> Image.Image:
    if p <= 0:
        return a.copy()
    if p >= 1:
        return b.copy()
    ttype = transition["type"]
    if ttype == "chevron_wipe":
        return chevron_wipe_frame(a, b, p, transition)
    if ttype == "slide_panel":
        return slide_panel_frame(a, b, p, transition)
    if ttype == "chevron_sweep":
        return chevron_sweep_frame(a, b, p, transition)
    raise RecipeError(f"未対応のtransitionです: {ttype!r}")


# ---- セグメント素材 ----

@dataclass
class SegmentRuntime:
    data: dict[str, Any]
    index: int
    size: tuple[int, int]
    fps: int
    frames: list[Path] = field(default_factory=list)
    image: Image.Image | None = None
    warnings: list[str] = field(default_factory=list)
    overlay_layers: dict[int, Image.Image] = field(default_factory=dict)

    def prepare(self, workdir: Path) -> None:
        seg_type = self.data.get("type")
        if seg_type in ("end_card", "solid"):
            pass
        elif seg_type == "image" or float(self.data.get("_media_duration") or 0) <= 1.0:
            img = Image.open(self.data["_source_path"]).convert("RGB")
            self.image = ImageOps.fit(img, self.size, Image.LANCZOS).convert("RGBA")
        else:
            out_dir = workdir / f"segment_{self.index:02d}"
            out_dir.mkdir(parents=True, exist_ok=True)
            duration = float(self.data["duration"])
            frame_count = max(1, math.ceil(duration * self.fps))
            vf = (
                f"fps={self.fps},"
                f"scale={self.size[0]}:{self.size[1]}:force_original_aspect_ratio=increase,"
                f"crop={self.size[0]}:{self.size[1]}"
            )
            cmd = [
                "ffmpeg", "-y", "-loglevel", "error",
                "-ss", str(float(self.data.get("source_start", 0))),
                "-i", self.data["_source_path"],
                "-t", str(duration), "-vf", vf,
                "-frames:v", str(frame_count), "-q:v", "3",
                str(out_dir / "frame_%05d.jpg"),
            ]
            subprocess.run(cmd, check=True)
            self.frames = sorted(out_dir.glob("frame_*.jpg"))
            if not self.frames:
                raise RecipeError(f"segments[{self.index}] のフレームを取り出せません")

        for j, overlay in enumerate(self.data.get("overlays", [])):
            if overlay["type"] == "box_caption":
                layer = box_caption_layer(self.size, overlay, self.warnings)
            elif overlay["type"] == "slide_in_title":
                layer = slide_title_layer(self.size, overlay, self.warnings)
            else:
                layer = cta_design_layer(self.size, overlay)
            self.overlay_layers[j] = layer

    def base_frame(self, local_t: float) -> Image.Image:
        seg_type = self.data.get("type")
        if seg_type == "solid":
            return Image.new("RGBA", self.size,
                             parse_color(self.data.get("color"), NAVY))
        if seg_type == "end_card":
            return self._end_card_frame(local_t)
        if self.image is not None:
            return self.image.copy()
        idx = min(len(self.frames) - 1, max(0, int(local_t * self.fps)))
        return Image.open(self.frames[idx]).convert("RGBA")

    def _end_card_frame(self, local_t: float) -> Image.Image:
        width, height = self.size
        bg = parse_color(self.data.get("bg_color"), NAVY)
        fg = parse_color(self.data.get("text_color"), WHITE)
        accent = parse_color(self.data.get("accent_color"), GOLD)
        frame = Image.new("RGBA", self.size, bg)
        layer = Image.new("RGBA", self.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(layer)
        title = str(self.data["title"])
        subtitle = str(self.data.get("subtitle", ""))
        handle = str(self.data.get("handle", ""))
        title_font, title_lines, fits = fit_text_block(
            title, self.data.get("font", JP_SANS_BOLD), width - 120, 340,
            int(self.data.get("title_size", 72)), 34, line_spacing=1.22)
        if not fits:
            self.warnings.append(f"end_cardのタイトルが収まりません: {title!r}")
        y = height * 0.36
        draw.rectangle([width / 2 - 72, y - 58, width / 2 + 72, y - 48], fill=accent)
        used = _draw_lines(draw, title_lines, title_font, width / 2, y, fg,
                           line_spacing=1.22)
        y += used + 34
        if subtitle:
            sub_font, sub_lines, _ = fit_text_block(
                subtitle, JP_SANS, width - 140, 190, 42, 28, line_spacing=1.3)
            used = _draw_lines(draw, sub_lines, sub_font, width / 2, y, fg,
                               line_spacing=1.3)
            y += used + 42
        if handle:
            handle_font = _font(JP_SANS_BOLD, 44)
            _draw_lines(draw, [handle], handle_font, width / 2, y, accent)
        p = ease_out_cubic(local_t / 0.55)
        frame.alpha_composite(_with_alpha(_shifted(layer, dy=int((1 - p) * 44)), p))
        return frame

    def frame(self, local_t: float) -> Image.Image:
        frame = self.base_frame(local_t)
        for j, overlay in enumerate(self.data.get("overlays", [])):
            frame = apply_overlay(frame, overlay, local_t, self.overlay_layers[j])
        duration = float(self.data["duration"])
        fade_in = float(self.data.get("fade_in_black", 0))
        fade_out = float(self.data.get("fade_out_black", 0))
        alpha = 0.0
        if fade_in > 0:
            alpha = max(alpha, 1 - clamp01(local_t / fade_in))
        if fade_out > 0:
            alpha = max(alpha, clamp01((local_t - (duration - fade_out)) / fade_out))
        if alpha > 0:
            frame.alpha_composite(Image.new(
                "RGBA", self.size, (0, 0, 0, int(255 * alpha))))
        return frame


# ---- 音声 ----

def _assemble_audio(recipe: dict[str, Any], starts: list[float], total: float,
                    out_wav: Path) -> None:
    segments = recipe["segments"]
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    filters: list[str] = []
    labels: list[str] = []
    input_index = 0
    for i, segment in enumerate(segments):
        duration = float(segment["duration"])
        has_audio = bool(segment.get("_has_audio")) and segment.get("audio", True)
        if has_audio:
            cmd += ["-i", segment["_source_path"]]
            source_start = float(segment.get("source_start", 0))
            chain = (
                f"[{input_index}:a]atrim=start={source_start}:end={source_start + duration},"
                "asetpts=PTS-STARTPTS,aresample=48000,"
                "aformat=sample_fmts=fltp:channel_layouts=stereo,"
                f"apad=whole_dur={duration},atrim=0:{duration}"
            )
        else:
            cmd += ["-f", "lavfi", "-i",
                    "anullsrc=channel_layout=stereo:sample_rate=48000"]
            chain = f"[{input_index}:a]atrim=0:{duration},asetpts=PTS-STARTPTS"
        if i > 0:
            prev_transition = segments[i - 1].get("transition")
            if prev_transition:
                chain += f",afade=t=in:st=0:d={float(prev_transition['duration'])}"
        transition = segment.get("transition")
        if transition:
            tdur = float(transition["duration"])
            chain += f",afade=t=out:st={max(0, duration - tdur)}:d={tdur}"
        source_vol = float(recipe.get("source_audio_volume", 1.0))
        if source_vol != 1.0:
            chain += f",volume={source_vol}"
        delay_ms = int(round(starts[i] * 1000))
        chain += f",adelay={delay_ms}|{delay_ms}[a{i}]"
        filters.append(chain)
        labels.append(f"[a{i}]")
        input_index += 1
    music = recipe.get("music")
    if music:
        cmd += ["-stream_loop", "-1", "-i", music["_source_path"]]
        mstart = float(music.get("source_start", 0))
        mchain = (
            f"[{input_index}:a]atrim=start={mstart}:end={mstart + total},"
            "asetpts=PTS-STARTPTS,aresample=48000,"
            "aformat=sample_fmts=fltp:channel_layouts=stereo,"
            f"volume={float(music.get('volume', 0.9))}"
        )
        if float(music.get("fade_in", 0)) > 0:
            mchain += f",afade=t=in:st=0:d={float(music['fade_in'])}"
        if float(music.get("fade_out", 0)) > 0:
            fout = float(music["fade_out"])
            mchain += f",afade=t=out:st={max(0, total - fout)}:d={fout}"
        mchain += "[amusic]"
        filters.append(mchain)
        labels.append("[amusic]")
    filters.append(
        "".join(labels)
        + f"amix=inputs={len(labels)}:duration=longest:normalize=0,"
        + f"alimiter=limit=0.95,atrim=0:{total},asetpts=PTS-STARTPTS[aout]"
    )
    cmd += ["-filter_complex", ";".join(filters), "-map", "[aout]",
            "-c:a", "pcm_s16le", str(out_wav)]
    subprocess.run(cmd, check=True)


# ---- レンダリング ----

def _render_silent(recipe: dict[str, Any], runtimes: list[SegmentRuntime],
                   starts: list[float], total: float, out_path: Path) -> None:
    output = recipe["output"]
    width, height, fps = int(output["width"]), int(output["height"]), int(output["fps"])
    segments = recipe["segments"]
    frame_count = max(1, round(total * fps))
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}",
        "-r", str(fps), "-i", "-",
        "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p", "-r", str(fps), str(out_path),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    try:
        for frame_index in range(frame_count):
            t = min(total - 1e-6, (frame_index + 0.5) / fps)
            frame: Image.Image | None = None
            for i, segment in enumerate(segments):
                transition = segment.get("transition")
                if not transition or i >= len(segments) - 1:
                    continue
                trans_start = starts[i + 1]
                trans_end = starts[i] + float(segment["duration"])
                if trans_start <= t < trans_end:
                    a = runtimes[i].frame(t - starts[i])
                    b = runtimes[i + 1].frame(t - starts[i + 1])
                    p = (t - trans_start) / float(transition["duration"])
                    frame = transition_frame(a, b, p, transition)
                    break
            if frame is None:
                active = len(segments) - 1
                for i, segment in enumerate(segments):
                    if starts[i] <= t < starts[i] + float(segment["duration"]):
                        active = i
                        break
                frame = runtimes[active].frame(t - starts[active])
            proc.stdin.write(frame.convert("RGB").tobytes())
    finally:
        proc.stdin.close()
    return_code = proc.wait()
    if return_code != 0:
        raise RecipeError("映像のエンコードに失敗しました")


def make_contact_sheet(video_path: str | Path, times: list[float],
                       out_path: str | Path, labels: list[str] | None = None) -> Path:
    """指定時刻のフレームを並べた確認シートを作る。"""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    labels = labels or [f"{t:.2f}s" for t in times]
    thumbs: list[Image.Image] = []
    with tempfile.TemporaryDirectory(prefix="reelkit_contact_") as tmp:
        for i, t in enumerate(times):
            frame_path = Path(tmp) / f"frame_{i:02d}.jpg"
            subprocess.run([
                "ffmpeg", "-y", "-loglevel", "error", "-ss", str(max(0, t)),
                "-i", str(video_path), "-frames:v", "1",
                "-vf", "scale=216:384", str(frame_path),
            ], check=True)
            thumbs.append(Image.open(frame_path).convert("RGB"))
    cols = min(5, len(thumbs))
    rows = math.ceil(len(thumbs) / cols)
    cell_w, cell_h = 232, 430
    sheet = Image.new("RGB", (cols * cell_w, rows * cell_h), (24, 24, 28))
    draw = ImageDraw.Draw(sheet)
    try:
        font = _font(JP_SANS_BOLD, 19)
    except Exception:
        font = ImageFont.load_default()
    for i, thumb in enumerate(thumbs):
        x = (i % cols) * cell_w + 8
        y = (i // cols) * cell_h + 8
        sheet.paste(thumb, (x, y))
        draw.text((x, y + 392), labels[i], font=font, fill=(255, 255, 255))
    sheet.save(out_path, quality=90)
    return out_path


def render_recipe(recipe: dict[str, Any], out_path: str | Path,
                  base_dir: str | Path = ".",
                  contact_sheet: str | Path | None = None,
                  report_path: str | Path | None = None) -> dict[str, Any]:
    """レシピから音声付きリールを書き出し、検査結果を返す。"""
    checked = validate_recipe(recipe, base_dir=base_dir)
    output = checked["output"]
    size = (int(output["width"]), int(output["height"]))
    fps = int(output["fps"])
    starts, total = timeline_starts(checked)
    out_path = Path(out_path).expanduser().resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="reelkit_production_") as tmp:
        workdir = Path(tmp)
        runtimes = [SegmentRuntime(segment, i, size, fps)
                    for i, segment in enumerate(checked["segments"])]
        for runtime in runtimes:
            runtime.prepare(workdir)
        silent = workdir / "silent.mp4"
        audio = workdir / "audio.wav"
        _render_silent(checked, runtimes, starts, total, silent)
        _assemble_audio(checked, starts, total, audio)
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error",
            "-i", str(silent), "-i", str(audio),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
            "-t", str(total), "-movflags", "+faststart", str(out_path),
        ], check=True)
        warnings = [w for runtime in runtimes for w in runtime.warnings]

    probe = probe_media(out_path)
    video = _stream(probe, "video") or {}
    audio_stream = _stream(probe, "audio") or {}
    actual_duration = float(probe.get("format", {}).get("duration") or 0)
    if abs(actual_duration - total) > 0.15:
        warnings.append(
            f"出力尺が想定と違います: expected={total:.3f}s actual={actual_duration:.3f}s")
    if int(video.get("width") or 0) != size[0] or int(video.get("height") or 0) != size[1]:
        warnings.append("出力解像度がレシピと違います")
    if not audio_stream:
        warnings.append("音声ストリームがありません")

    report: dict[str, Any] = {
        "output": str(out_path),
        "expected_duration": round(total, 3),
        "actual_duration": round(actual_duration, 3),
        "width": video.get("width"),
        "height": video.get("height"),
        "video_codec": video.get("codec_name"),
        "audio_codec": audio_stream.get("codec_name"),
        "audio_sample_rate": audio_stream.get("sample_rate"),
        "audio_channels": audio_stream.get("channels"),
        "segment_starts": [round(v, 3) for v in starts],
        "warnings": warnings,
    }
    music = checked.get("music")
    if music:
        report["music"] = {
            "source": music.get("source"),
            "volume": float(music.get("volume", 0.9)),
            "bpm": music.get("bpm"),
            "beat_offset": float(music.get("beat_offset", 0)),
        }
        bpm = music.get("bpm")
        if bpm:
            beat = 60.0 / float(bpm)
            offset = float(music.get("beat_offset", 0))
            events: list[tuple[str, float]] = []
            for i, segment in enumerate(checked["segments"]):
                if segment.get("transition"):
                    # 転換は開始ではなく、次場面が現れ切る完了時刻をビートに合わせる
                    events.append((f"transition{i + 1}_end",
                                   starts[i + 1] + float(segment["transition"]["duration"])))
                for overlay in segment.get("overlays", []):
                    # テロップも開始ではなく、入り切って読める時刻で判定する
                    settle = {"box_caption": 0.35,
                              "slide_in_title": float(overlay.get("slide_duration", 0.45)),
                              "cta_rise": float(overlay.get("rise_duration", 0.8))}.get(
                                  str(overlay["type"]), 0.0)
                    events.append((f"{overlay['type']}_settled",
                                   starts[i] + float(overlay.get("start", 0)) + settle))
            alignment = []
            for name, when in events:
                phase = (when - offset) % beat
                off = min(phase, beat - phase)
                alignment.append({"event": name, "time": round(when, 3),
                                  "off_beat_sec": round(off, 3)})
                if off > 0.06:
                    warnings.append(
                        f"{name} ({when:.2f}s) がビートから{off:.2f}秒ずれています")
            report["beat_alignment"] = alignment

    if contact_sheet:
        times: list[float] = []
        labels: list[str] = []
        for i, segment in enumerate(checked["segments"]):
            duration = float(segment["duration"])
            prev_t = float(checked["segments"][i - 1]["transition"]["duration"]) \
                if i > 0 and checked["segments"][i - 1].get("transition") else 0
            next_t = float(segment["transition"]["duration"]) \
                if segment.get("transition") else 0
            local = prev_t + max(0.1, (duration - prev_t - next_t) / 2)
            times.append(min(total - 0.05, starts[i] + local))
            labels.append(f"{starts[i] + local:.1f}s seg{i + 1}")
            if segment.get("transition"):
                trans_t = starts[i + 1] + float(segment["transition"]["duration"]) / 2
                times.append(trans_t)
                labels.append(f"{trans_t:.1f}s {segment['transition']['type']}")
        order = sorted(range(len(times)), key=lambda i: times[i])
        make_contact_sheet(out_path, [times[i] for i in order], contact_sheet,
                           [labels[i] for i in order])
        report["contact_sheet"] = str(Path(contact_sheet).expanduser().resolve())

    if report_path:
        report_file = Path(report_path).expanduser().resolve()
        report_file.parent.mkdir(parents=True, exist_ok=True)
        report_file.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                               encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="reelkit production recipe renderer")
    parser.add_argument("recipe", help="レシピJSON")
    parser.add_argument("--out", required=True, help="出力mp4")
    parser.add_argument("--contact-sheet", help="確認シートjpg")
    parser.add_argument("--report", help="検査レポートjson")
    args = parser.parse_args(argv)
    recipe_path = Path(args.recipe).expanduser().resolve()
    recipe = json.loads(recipe_path.read_text(encoding="utf-8"))
    report = render_recipe(
        recipe, args.out, base_dir=recipe_path.parent,
        contact_sheet=args.contact_sheet, report_path=args.report,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

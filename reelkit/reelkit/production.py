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
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from .core import (
    JP_FONTS, clamp01, ease_in_out, ease_out_back, ease_out_cubic,
    font_path, jp_font_path,
)
from .face_guard import expand_box, overlaps_face
from .motion_graphics import (
    ANNOTATION_MARKS, SCRATCH_SURFACES, SFX_KINDS,
    annotation_overlay_layer,
    annotation_timing_check, caption_emphasis_check,
    caption_safe_placement, caption_tokens_from_narration_scene,
    chapter_title_check, keyword_sfx_cues, looping_end_page_scene,
    normalize_caption_tokens, normalize_chapters, plan_scene_timing,
    progress_plan_check, progress_segments_layer, reading_hold_seconds,
    beat_grid, sfx_plan_check, split_caption_tokens, synth_sfx_wav,
)
from .svg_io import load_svg_layer

# 日本語フォント6択（core.JP_FONTS）。デフォルトは1 zen_maru_black。
JP_SANS = "zen_maru_black"
JP_SANS_BOLD = "zen_maru_black"
JP_SERIF_BOLD = "shippori_mincho"

NAVY = (22, 33, 62, 255)
GOLD = (184, 147, 63, 255)
WHITE = (255, 255, 255, 255)
BLACK = (0, 0, 0, 255)

TRANSITION_TYPES = {"chevron_wipe", "slide_panel", "chevron_sweep",
                    "color_wash", "spin_frame", "stack_frames",
                    "hatch_sweep"}

# color_wash正式型（2026-12-22）: あるさんのクリスマスリール12本の
# 実績値（色付け45%・幕移動1.1秒・写真表示1.5〜2秒・等倍固定）を
# 既定にする。写真表示の尺はセグメントdurationで指定する。
COLOR_WASH_DEFAULT_DURATION = 1.1
COLOR_WASH_DEFAULT_TINT = 0.45
COLOR_WASH_DEFAULT_COLOR = (233, 110, 168, 255)
COLOR_WASH_DIRECTIONS = ("from_left", "from_right",
                         "from_bottom", "from_top")

# spin_frame / stack_frames正式型（2026-12-22）: どちらも「次場面の
# 写真カードが回転・拡大して画面を覆う」転換で、違いは枠の形と
# 開始スケール・背景色だけ。共通実装で2型として正式化する。
# 既定値は単体関数（boosted.spin_frame / stack_frames）の実測寄り
# （傾き-28度、spin開始0.55倍・桃+白枠・白背景、stack開始0.12倍・
# オレンジ/青/白の重ね枠・赤背景）。転換尺だけは単体の回転時間
# （2.0/1.5秒）だと重なりが長すぎるため1.0/0.9秒に縮めた。
CARD_SPIN_TYPES = ("spin_frame", "stack_frames")
CARD_SPIN_DEFAULT_DURATION = {"spin_frame": 1.0, "stack_frames": 0.9}
CARD_SPIN_DEFAULT_ANGLE = -28.0
CARD_SPIN_DEFAULT_SCALE_START = {"spin_frame": 0.55, "stack_frames": 0.12}
CARD_SPIN_DEFAULT_BG = {"spin_frame": (255, 255, 255, 255),
                        "stack_frames": (252, 65, 64, 255)}
CARD_SPIN_DEFAULT_FRAMES = {
    "spin_frame": [(252, 196, 128, 255), (255, 255, 255, 255)],
    "stack_frames": [(255, 189, 84, 255), (79, 142, 255, 255),
                     (255, 255, 255, 255)],
}
OVERLAY_TYPES = {"box_caption", "slide_in_title", "cta_rise", "annotation",
                 "progress_segments", "keyword_caption", "lower_third",
                 "chapter_title", "rainbow_lyric", "hatch_frame"}

# rainbow_lyric正式型（2026-12-22）: 単体関数（lyrics.rainbow_lyric、
# 黒背景＋グレイン）の「1語ずつ増える虹色グラデーション行」を
# productionオーバーレイ化。箱なし・傾き・はみ出しスクロールで、
# keyword_caption（箱＋キーワード強調・ナレーション連動）とは
# 役割を分ける。既定値は単体関数の実測寄り（間隔0.55秒・傾き-3度・
# 虹1周4秒）。
RAINBOW_LYRIC_DEFAULT_WORD_INTERVAL = 0.55
RAINBOW_LYRIC_DEFAULT_TILT = -3.0
RAINBOW_LYRIC_DEFAULT_HUE_PERIOD = 4.0

# hatch_frame / hatch_sweep正式型（2026-12-22）: 単体関数
# （boosted.hatch_frame / hatch_sweep、元ネタ Boosted "Sunnies"）の
# 斜線（ハッチ）を production 化する。hatch_frame は画面端の斜線枠が
# 白↔黄で点滅するオーバーレイ（文言は任意で枠と逆相、face_box で
# 顔を避ける）、hatch_sweep は斜線の帯が左上→右下へなめて帯の下で
# 場面を切り替える転換（文字なし）。既定値は単体関数の実測寄り
# （周期1.0秒、黄色 #fdd610、線間隔39・線幅11（720換算px）、
# 枠の内側 x63/720・y71/1280、帯の線は白・不透明度160/255、
# 通り抜け1.2秒）。chevron_sweep（不透明なシェブロン帯が右→左）と
# 違い、こちらは半透明の斜線テクスチャで隙間から場面が見える。
HATCH_DEFAULT_PERIOD = 1.0
HATCH_DEFAULT_ACCENT = (253, 214, 16, 255)
HATCH_DEFAULT_BASE = (255, 255, 255, 255)
HATCH_DEFAULT_INSET_X = 63 / 720
HATCH_DEFAULT_INSET_Y = 71 / 1280
HATCH_DEFAULT_LINE_PERIOD = 39.0   # 720換算px
HATCH_DEFAULT_LINE_WIDTH = 11.0    # 720換算px
HATCH_FRAME_POSITIONS = ("lower", "upper", "center")
HATCH_SWEEP_DEFAULT_DURATION = 1.2
HATCH_SWEEP_DEFAULT_LINE_ALPHA = 160 / 255
# 帯幅は (幅+高さ) に対する比率。単体関数は全面カバーのホールド用に
# 1.3倍と広いが、転換では切替境界を帯の中で見せるため絞る。
HATCH_SWEEP_DEFAULT_BAND_WIDTH = 0.6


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


def _short_chapter_label(value: Any, fallback: str) -> str:
    text = str(value or "").strip().splitlines()[0] if str(value or "").strip() else ""
    text = text.strip(" 。、.!！?？:：")
    if not text:
        return fallback
    return text[:8]


def _derived_chapter_label(segment: dict[str, Any], index: int) -> str:
    for key in ("chapter", "chapter_label", "label"):
        if str(segment.get(key, "")).strip():
            return _short_chapter_label(segment[key], f"場面{index + 1}")
    if segment.get("type") in ("end_card", "loop_end_card"):
        return "終わり"
    if str(segment.get("title", "")).strip():
        return _short_chapter_label(segment["title"], f"場面{index + 1}")
    for overlay in segment.get("overlays", []) or []:
        if overlay.get("type") in ("slide_in_title", "box_caption",
                                   "keyword_caption", "lower_third"):
            text = overlay.get("text") or overlay.get("name")
            if str(text or "").strip():
                return _short_chapter_label(text, f"場面{index + 1}")
    return {
        "end_card": "終わり", "loop_end_card": "終わり",
        "solid": f"場面{index + 1}", "image": f"場面{index + 1}",
        "video": f"場面{index + 1}",
    }.get(str(segment.get("type")), f"場面{index + 1}")


def chapters_from_segments(segments: list[dict[str, Any]],
                           starts: list[float] | None = None,
                           total: float | None = None,
                           include_end_card: bool = True) -> list[dict[str, Any]]:
    """セグメント構成から章プログレス用 chapters を自動生成する（第7弾）。

    章はショット／セグメントの機械的な列ではなく、意味のまとまり。
    セグメントに ``chapter``（または ``chapter_label``）を置くとそこが
    章の始まりになり、印の無い後続セグメントは同じ章へ入る。印が
    どこにも無ければ各セグメントを章とし、隣り合う同名ラベルは
    まとめる。ラベルは chapter / label / title / 先頭テロップから
    8文字までで導く。境界は転換を差し引いた全体時刻
    （timeline_starts）で測るので、バーと実際の切れ目がずれない。

    include_end_card=False のときエンドカードは章にせず、最後の章が
    終わりまで伸びる（バー自体は最後まで進む）。
    返り値は normalize_chapters が受け付ける
    [{label,start,end,segment_indices}]（start/end は全体に対する割合）。
    """
    if not segments:
        raise RecipeError("chapters の自動生成には segments が必要です")
    if starts is None or total is None:
        starts, total = timeline_starts({"segments": segments})
    if total <= 0:
        raise RecipeError("全体尺が0以下です")
    included = [i for i, seg in enumerate(segments)
                if include_end_card
                or seg.get("type") not in ("end_card", "loop_end_card")]
    if not included:
        raise RecipeError("章にできるセグメントがありません")
    has_marker = any(
        str(segments[i].get("chapter") or
            segments[i].get("chapter_label") or "").strip()
        for i in included)
    groups: list[dict[str, Any]] = []
    for pos, i in enumerate(included):
        segment = segments[i]
        marker = str(segment.get("chapter") or
                     segment.get("chapter_label") or "").strip()
        label = _short_chapter_label(marker, _derived_chapter_label(segment, i)) \
            if marker else _derived_chapter_label(segment, i)
        starts_group = (
            not groups or bool(marker) or not has_marker
            or segment.get("type") in ("end_card", "loop_end_card"))
        if not starts_group:
            groups[-1]["segment_indices"].append(i)
            continue
        if groups and not has_marker and groups[-1]["label"] == label:
            groups[-1]["segment_indices"].append(i)
            continue
        groups.append({
            "label": label,
            "_start_time": 0.0 if pos == 0 else float(starts[i]),
            "segment_indices": [i],
        })
    chapters = []
    for pos, group in enumerate(groups):
        start_time = group["_start_time"]
        end_time = (groups[pos + 1]["_start_time"]
                    if pos + 1 < len(groups) else float(total))
        if end_time <= start_time:
            raise RecipeError("章の境界が単調に増えていません")
        chapters.append({
            "label": group["label"],
            "start": round(start_time / total, 6),
            "end": round(end_time / total, 6),
            "segment_indices": group["segment_indices"],
        })
    chapters[-1]["end"] = 1.0
    return chapters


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

    # 第8弾: 効果音。"auto" で keyword_caption のキーワード時刻へ
    # 自動配置、配列で明示キュー、dict で auto 設定＋明示キューの併用。
    # 既定は無効（音は見える変化にだけ、勝手に鳴らさない）。
    sfx_spec = result.get("sfx")
    if sfx_spec is not None and sfx_spec is not False:
        explicit = []
        if isinstance(sfx_spec, list):
            explicit = sfx_spec
        elif isinstance(sfx_spec, dict):
            explicit = sfx_spec.get("cues", [])
            if sfx_spec.get("kind", "pop") not in SFX_KINDS:
                raise RecipeError("sfx.kind が不正です")
        elif sfx_spec != "auto":
            raise RecipeError(
                'sfx は "auto" / キューの配列 / オブジェクトで指定してください')
        if not isinstance(explicit, list):
            raise RecipeError("sfx.cues は配列で指定してください")
        for cue in explicit:
            if not isinstance(cue, dict) \
                    or not _is_number(cue.get("at")) or cue["at"] < 0 \
                    or cue.get("kind", "pop") not in SFX_KINDS \
                    or not _is_number(cue.get("volume", 0.3)) \
                    or not 0 <= float(cue.get("volume", 0.3)) <= 1:
                raise RecipeError(f"sfxキューが不正です: {cue!r}")
    # 第9弾: 転換whooshの全体指定。top-level "transition_sfx" か
    # sfx dict の "transitions"。sfx="auto" だけでは転換は鳴らさない
    # （全カットに鳴らすと耳が疲れる。意味のある転換だけ opt-in）。
    for key, spec in (("transition_sfx", result.get("transition_sfx")),
                      ("sfx.transitions",
                       sfx_spec.get("transitions")
                       if isinstance(sfx_spec, dict) else None)):
        if spec is None or spec is False or spec is True:
            continue
        if isinstance(spec, str):
            spec = {"kind": spec}
            if key == "transition_sfx":
                result[key] = spec
        if not isinstance(spec, dict) \
                or spec.get("kind", "whoosh") not in SFX_KINDS \
                or spec.get("peak", "midpoint") not in (
                    "start", "midpoint", "end"):
            raise RecipeError(f"{key} が不正です")

    # 第10弾: 音楽素材なしでもビート点検・吸着ができる top-level beat。
    beat_spec = result.get("beat")
    if beat_spec is not None:
        if not isinstance(beat_spec, dict) \
                or not _is_number(beat_spec.get("bpm")) \
                or float(beat_spec["bpm"]) <= 0 \
                or not _is_number(beat_spec.get(
                    "offset", beat_spec.get("beat_offset", 0))):
            raise RecipeError(
                'beat は {"bpm": 正の数, "offset": 秒} で指定してください')
    if result.get("end_card_style", "static") not in ("static", "loop"):
        raise RecipeError("end_card_style は static / loop で指定してください")
    segments = result.get("segments")
    if not isinstance(segments, list) or not segments:
        raise RecipeError("segments を1件以上指定してください")

    # 第7弾: top-level の progress_segments で、章バーを全セグメントへ
    # 自動配置できる。既定は無効（章が無い作品へ常時出さない）。
    # True なら chapters="auto"、dict なら label / color / face_box 等を
    # そのまま各オーバーレイへ渡す。既に progress_segments がある
    # セグメントと、"progress_segments": false のセグメントには足さない。
    progress_spec = result.get("progress_segments")
    if progress_spec:
        if progress_spec is True:
            progress_spec = {}
        if not isinstance(progress_spec, dict):
            raise RecipeError("progress_segments は true かオブジェクトで"
                              "指定してください")
        only = progress_spec.get("segments")
        if only is not None and not (
                isinstance(only, list)
                and all(isinstance(v, int) and not isinstance(v, bool)
                        for v in only)):
            raise RecipeError("progress_segments.segments は番号の配列で"
                              "指定してください")
        for i, segment in enumerate(segments):
            if not isinstance(segment, dict):
                continue
            if only is not None and i not in only:
                continue
            if segment.get("progress_segments") is False:
                continue
            overlays = segment.setdefault("overlays", [])
            if not isinstance(overlays, list):
                continue
            if any(isinstance(o, dict)
                   and o.get("type") == "progress_segments"
                   for o in overlays):
                continue
            overlay = {k: v for k, v in progress_spec.items()
                       if k not in ("segments", "titles", "chapter_titles")}
            overlay.setdefault("chapters", "auto")
            overlay.update({"type": "progress_segments", "start": 0})
            if _is_number(segment.get("duration")):
                overlay["duration"] = float(segment["duration"])
            overlays.append(overlay)

    # 第8弾: 章の印に合わせて章タイトル札も自動で出す。バーが
    # 「どこまで」なら札は「今どの部分か」で、番号・ラベルは同じ章
    # （chapters_from_segments）から取るので同じ話をする。入口は
    # top-level の "chapter_titles": true / dict か、progress_segments
    # の "titles": true。既定は無効（章が無い作品へ出さない）。
    # エンドカードの章は既定で札を出さない（エンドページ自体が題字）。
    titles_spec = result.get("chapter_titles")
    if titles_spec is None and isinstance(progress_spec, dict):
        titles_spec = progress_spec.get(
            "titles", progress_spec.get("chapter_titles"))
    if titles_spec:
        if titles_spec is True:
            titles_spec = {}
        if not isinstance(titles_spec, dict):
            raise RecipeError("chapter_titles は true かオブジェクトで"
                              "指定してください")
        if all(isinstance(s, dict) and _is_number(s.get("duration"))
               and s["duration"] > 0 for s in segments):
            starts_all, total_all = timeline_starts(result)
            chapters_all = chapters_from_segments(
                segments, starts=starts_all, total=total_all,
                include_end_card=True)
            include_end = bool(titles_spec.get("include_end_card", False))
            for number, chapter in enumerate(chapters_all, start=1):
                seg_index = chapter["segment_indices"][0]
                segment = segments[seg_index]
                if segment.get("chapter_title") is False:
                    continue
                if not include_end and segment.get("type") in (
                        "end_card", "loop_end_card"):
                    continue
                overlays = segment.setdefault("overlays", [])
                if not isinstance(overlays, list) or any(
                        isinstance(o, dict)
                        and o.get("type") == "chapter_title"
                        for o in overlays):
                    continue
                prev_transition = segments[seg_index - 1].get("transition") \
                    if seg_index > 0 else None
                start = float(titles_spec.get(
                    "start",
                    float(prev_transition["duration"])
                    if isinstance(prev_transition, dict)
                    and _is_number(prev_transition.get("duration"))
                    else 0.1))
                seg_dur = float(segment["duration"])
                start = min(start, max(0.0, seg_dur - 0.3))
                duration = float(titles_spec.get("duration", 2.4))
                duration = max(0.3, min(duration, seg_dur - start))
                overlay = {k: v for k, v in titles_spec.items()
                           if k not in ("duration", "start",
                                        "include_end_card")}
                overlay.update({
                    "type": "chapter_title",
                    "title": str(segment.get("chapter_title_text")
                                 or chapter["label"]),
                    "sub": str(segment.get("chapter_sub")
                               or segment.get("chapter_title_sub")
                               or overlay.get("sub", "")),
                    "number": number,
                    "total": len(chapters_all),
                    "start": round(start, 4),
                    "duration": round(duration, 4),
                    "_auto_chapter_title": True,
                })
                # バーのラベル札（上端の下）と重ならないよう少し下げる
                if progress_spec:
                    overlay.setdefault("y_ratio", 0.215)
                overlays.insert(0, overlay)

    for i, segment in enumerate(segments):
        if not isinstance(segment, dict):
            raise RecipeError(f"segments[{i}] はオブジェクトで指定してください")
        duration = segment.get("duration")
        if not _is_number(duration) or duration <= 0:
            raise RecipeError(f"segments[{i}].duration は正の数で指定してください")
        seg_type = segment.get("type")
        if seg_type not in (None, "video", "image", "end_card", "solid",
                            "loop_end_card"):
            raise RecipeError(f"segments[{i}].type が不正です: {seg_type!r}")
        if seg_type in ("end_card", "loop_end_card"):
            if not str(segment.get("title", "")).strip():
                raise RecipeError(f"segments[{i}].title が必要です")
            # 第6弾: end_card に style="loop" を付けると loop_end_card と
            # 同じ描画になる。レシピ全体の既定は top-level の
            # "end_card_style" で寄せられる。既定は従来通り static で、
            # 既存レシピの絵は変わらない（影響範囲は明示したレシピだけ）。
            style = segment.get("style")
            if style is None and seg_type == "end_card":
                style = result.get("end_card_style", "static")
            if seg_type == "loop_end_card":
                style = "loop"
            if style not in ("static", "loop"):
                raise RecipeError(
                    f"segments[{i}].style が不正です: {style!r}"
                    "（static / loop）")
            segment["_end_style"] = style
            if style == "loop":
                # 第5弾: ループするエンドページ。周期で割り切れる尺に
                # しないと継ぎ目で図形が跳ねるので警告を残す。
                period = segment.get("loop_period", duration)
                if not _is_number(period) or period <= 0:
                    raise RecipeError(
                        f"segments[{i}].loop_period は正の数で指定してください")
                if segment.get("loop_style", "orbit") not in (
                        "orbit", "wrap", "pulse", "morph"):
                    raise RecipeError(
                        f"segments[{i}].loop_style が不正です: "
                        f"{segment.get('loop_style')!r}")
                segment["loop_period"] = float(period)
                cycles = float(duration) / float(period)
                if abs(cycles - round(cycles)) > 0.01:
                    segment.setdefault("_loop_warnings", []).append(
                        "loopするエンドカードの尺がループ周期で割り切れず、"
                        "継ぎ目で図形が跳ねます"
                        f"（duration={duration}, loop_period={period}）")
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
            had_duration = "duration" in overlay
            overlay["_start_explicit"] = "start" in overlay
            overlay["_duration_explicit"] = had_duration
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
            if otype == "box_caption":
                # 第3弾: 登場→静止→退出の自動配分と安全ゾーン配置。
                # timing="auto" なら尺が未指定のとき plan_scene_timing で
                # 決め、指定済みなら静止が読書目安に足りるか点検して残す。
                face_box = overlay.get("face_box")
                if face_box is not None and not (
                        isinstance(face_box, (list, tuple))
                        and len(face_box) == 4
                        and all(_is_number(v) for v in face_box)):
                    raise RecipeError(
                        f"segments[{i}].overlays[{j}].face_box は"
                        "正規化した4数値で指定してください")
                if overlay.get("timing") == "auto":
                    plan = plan_scene_timing(
                        str(overlay["text"]),
                        entrance=float(overlay.get("entrance", 0.35)),
                        exit_style=overlay.get("exit_style", "fade"),
                        duration=float(odur) if had_duration else None)
                    overlay["_timing"] = plan
                    if not had_duration:
                        overlay["duration"] = min(
                            plan["duration"], float(duration) - float(start))
                        if overlay["duration"] < plan["duration"]:
                            plan["warnings"].append(
                                "セグメント尺に収まらず静止が読書目安より短い")
            if otype == "annotation":
                # 第5弾: 注釈マークをproductionのオーバーレイとして使う。
                # target は正規化 [x0,y0,x1,y1]（指す対象の矩形）。
                if overlay.get("mark", "underline") not in ANNOTATION_MARKS:
                    raise RecipeError(
                        f"segments[{i}].overlays[{j}].mark が不正です: "
                        f"{overlay.get('mark')!r}")
                target = overlay.get("target")
                target_from = overlay.get("target_from")
                if target is None and target_from is None:
                    raise RecipeError(
                        f"segments[{i}].overlays[{j}] には target か"
                        " target_from のどちらかが必要です")
                if target is not None and not (
                        isinstance(target, (list, tuple))
                        and len(target) == 4
                        and all(_is_number(v) for v in target)
                        and 0 <= target[0] < target[2] <= 1
                        and 0 <= target[1] < target[3] <= 1):
                    raise RecipeError(
                        f"segments[{i}].overlays[{j}].target は正規化した"
                        "[x0,y0,x1,y1]（x0<x1, y0<y1）で指定してください")
                if target_from is not None:
                    # 第6弾: 同じセグメント内の box_caption /
                    # slide_in_title の実配置から対象矩形を取る。
                    # "previous" / 番号 / {"type": ..., "occurrence": n}
                    ok = target_from == "previous" or (
                        isinstance(target_from, int)
                        and not isinstance(target_from, bool)) or (
                        isinstance(target_from, dict) and (
                            "index" in target_from or "type" in target_from))
                    if not ok:
                        raise RecipeError(
                            f"segments[{i}].overlays[{j}].target_from が"
                            "不正です（previous / 番号 / "
                            "{index} / {type, occurrence}）")
                    part = overlay.get("target_part", "text")
                    if part not in ("text", "box", "line", "keyword"):
                        raise RecipeError(
                            f"segments[{i}].overlays[{j}].target_part は"
                            " text / box / line / keyword で指定してください")
                    occurrence = overlay.get("target_occurrence", 0)
                    if not isinstance(occurrence, int) or isinstance(
                            occurrence, bool):
                        raise RecipeError(
                            f"segments[{i}].overlays[{j}].target_occurrence"
                            " は整数で指定してください")
                draw = overlay.get("draw_duration", 0.45)
                if not _is_number(draw) or draw <= 0:
                    raise RecipeError(
                        f"segments[{i}].overlays[{j}].draw_duration が不正です")
                overlay["draw_duration"] = float(draw)
                fade = overlay.get("fade_duration", 0.25)
                if not _is_number(fade) or fade < 0:
                    raise RecipeError(
                        f"segments[{i}].overlays[{j}].fade_duration が不正です")
                overlay["fade_duration"] = float(fade)
                # 第16弾: 注釈マークの退出。既定は従来通り薄れて消える
                # （fade）で、exit_style: "erase" を明示した時だけ
                # 描いた線を逆向きに消していく（reverse draw）。
                # exit_sfx だけ明示した場合も erase を既定にする
                # （音だけ付けて画が薄れるだけ、という食い違いを
                # 作らない。札の退出と同じ考え方）。
                exit_style = overlay.get("exit_style", "fade")
                if str(exit_style) not in ANNOTATION_EXIT_STYLES:
                    raise RecipeError(
                        f"segments[{i}].overlays[{j}].exit_style が"
                        "不正です（fade / erase）")
                overlay["exit_style"] = ANNOTATION_EXIT_STYLES[
                    str(exit_style)]
                exit_duration = overlay.get("exit_duration")
                if exit_duration is not None and (
                        not _is_number(exit_duration)
                        or float(exit_duration) <= 0):
                    raise RecipeError(
                        f"segments[{i}].overlays[{j}]"
                        ".exit_duration が不正です")
                if "exit_sfx" in overlay:
                    espec = overlay["exit_sfx"]
                    if espec is not False and espec is not True:
                        if isinstance(espec, str):
                            espec = {"kind": espec}
                        if not isinstance(espec, dict) or espec.get(
                                "kind", "whoosh") not in SFX_KINDS:
                            raise RecipeError(
                                f"segments[{i}].overlays[{j}]"
                                ".exit_sfx が不正です")
                        overlay["exit_sfx"] = espec
                # 第19弾: scratch の面・圧力。面は paper/marker/eraser
                # （pencil は paper の別名）、圧力は0〜1。
                for key in ("sfx", "exit_sfx"):
                    spec = overlay.get(key)
                    if isinstance(spec, dict) and spec.get(
                            "kind") == "scratch":
                        if str(spec.get("surface", "paper")) not in (
                                *SCRATCH_SURFACES, "pencil"):
                            raise RecipeError(
                                f"segments[{i}].overlays[{j}].{key}"
                                ".surface が不正です"
                                "（paper / marker / eraser）")
                        if "pressure" in spec and (
                                not _is_number(spec["pressure"])
                                or not 0 <= float(spec["pressure"]) <= 1):
                            raise RecipeError(
                                f"segments[{i}].overlays[{j}].{key}"
                                ".pressure は0〜1で指定してください")
                parse_color(overlay.get("color"), (240, 116, 36, 255))
                face_box = overlay.get("face_box")
                if face_box is not None and not (
                        isinstance(face_box, (list, tuple))
                        and len(face_box) == 4
                        and all(_is_number(v) for v in face_box)):
                    raise RecipeError(
                        f"segments[{i}].overlays[{j}].face_box は"
                        "正規化した4数値で指定してください")
            if otype == "progress_segments":
                # 第6弾: 章プログレス。全体時刻に対する割合で進むので、
                # セグメントをまたいで同じ chapters を置くか、1セグメント
                # 作品で使う。chapters は until / duration / ラベル列。
                # 第7弾: chapters="auto"（または chapters_from_segments）
                # なら、検証の最後にセグメント構成から自動生成する。
                if overlay.get("chapters") == "auto" or overlay.get(
                        "chapters_from_segments"):
                    overlay["_chapters_auto"] = True
                else:
                    try:
                        overlay["_chapters"] = normalize_chapters(
                            overlay.get("chapters"))
                    except (ValueError, TypeError) as exc:
                        raise RecipeError(
                            f"segments[{i}].overlays[{j}].chapters が"
                            f"不正です: {exc}") from exc
                parse_color(overlay.get("color"), (240, 116, 36, 255))
                parse_color(overlay.get("track_color"),
                            (255, 255, 255, 110))
                face_box = overlay.get("face_box")
                if face_box is not None and not (
                        isinstance(face_box, (list, tuple))
                        and len(face_box) == 4
                        and all(_is_number(v) for v in face_box)):
                    raise RecipeError(
                        f"segments[{i}].overlays[{j}].face_box は"
                        "正規化した4数値で指定してください")
            if otype == "keyword_caption":
                # 第7弾: keyword_caption を production オーバーレイ化。
                # text + keywords、tokens 明示、narration_scene の
                # どれかで言葉と時刻を受ける（1シーン1文のまま）。
                if overlay.get("style", "highlight") not in (
                        "karaoke", "pop", "highlight"):
                    raise RecipeError(
                        f"segments[{i}].overlays[{j}].style が不正です: "
                        f"{overlay.get('style')!r}")
                keywords = overlay.get("keywords", [])
                if not isinstance(keywords, list) or not all(
                        isinstance(k, str) for k in keywords):
                    raise RecipeError(
                        f"segments[{i}].overlays[{j}].keywords は"
                        "文字列の配列で指定してください")
                try:
                    if overlay.get("narration_scene") is not None:
                        tokens = caption_tokens_from_narration_scene(
                            overlay["narration_scene"], keywords=keywords)
                    elif overlay.get("tokens") is not None:
                        speech = float(overlay.get(
                            "speech_duration",
                            max(0.1, float(odur)
                                - float(overlay.get("speech_start", 0.2))
                                - 0.35)))
                        tokens = normalize_caption_tokens(
                            overlay["tokens"],
                            start=float(overlay.get("speech_start", 0.2)),
                            speech_duration=speech, keywords=keywords)
                    elif str(overlay.get("text", "")).strip():
                        speech = float(overlay.get(
                            "speech_duration",
                            max(0.1, float(odur)
                                - float(overlay.get("speech_start", 0.2))
                                - 0.35)))
                        tokens = normalize_caption_tokens(
                            split_caption_tokens(
                                str(overlay["text"]), keywords=keywords),
                            start=float(overlay.get("speech_start", 0.2)),
                            speech_duration=speech, keywords=keywords)
                    else:
                        raise RecipeError(
                            f"segments[{i}].overlays[{j}] には text / "
                            "tokens / narration_scene のどれかが必要です")
                except RecipeError:
                    raise
                except (ValueError, TypeError, KeyError) as exc:
                    raise RecipeError(
                        f"segments[{i}].overlays[{j}] のトークンが"
                        f"不正です: {exc}") from exc
                overlay["_tokens"] = tokens
                for key in ("text_color", "accent_color", "dim_color",
                            "box_color"):
                    parse_color(overlay.get(key), WHITE)
                face_box = overlay.get("face_box")
                if face_box is not None and not (
                        isinstance(face_box, (list, tuple))
                        and len(face_box) == 4
                        and all(_is_number(v) for v in face_box)):
                    raise RecipeError(
                        f"segments[{i}].overlays[{j}].face_box は"
                        "正規化した4数値で指定してください")
            if otype == "rainbow_lyric":
                # 言葉は words（配列）か text（空白区切り）。日本語は
                # 空白で区切って渡す（例 "静かな 夜が、 好きなの。"）。
                words = overlay.get("words")
                if words is None and str(overlay.get("text", "")).strip():
                    words = str(overlay["text"]).split()
                if (not isinstance(words, list) or not words
                        or not all(isinstance(w, str) and w.strip()
                                   for w in words)):
                    raise RecipeError(
                        f"segments[{i}].overlays[{j}] には words（文字列の"
                        "配列）か text（空白区切り）が必要です")
                overlay["words"] = [str(w) for w in words]
                interval = overlay.get(
                    "word_interval", RAINBOW_LYRIC_DEFAULT_WORD_INTERVAL)
                if not _is_number(interval) or float(interval) <= 0:
                    raise RecipeError(
                        f"segments[{i}].overlays[{j}].word_interval は"
                        "正の秒数で指定してください")
                overlay["word_interval"] = float(interval)
                tilt = overlay.get("tilt", RAINBOW_LYRIC_DEFAULT_TILT)
                if not _is_number(tilt) or not -15 <= float(tilt) <= 15:
                    raise RecipeError(
                        f"segments[{i}].overlays[{j}].tilt は"
                        "-15〜15度で指定してください")
                overlay["tilt"] = float(tilt)
                hue_period = overlay.get(
                    "hue_period", RAINBOW_LYRIC_DEFAULT_HUE_PERIOD)
                if not _is_number(hue_period) or float(hue_period) <= 0:
                    raise RecipeError(
                        f"segments[{i}].overlays[{j}].hue_period は"
                        "正の秒数で指定してください")
                overlay["hue_period"] = float(hue_period)
                if overlay.get("position", "top") not in ("top", "bottom"):
                    raise RecipeError(
                        f"segments[{i}].overlays[{j}].position は"
                        " top / bottom で指定してください")
                face_box = overlay.get("face_box")
                if face_box is not None and not (
                        isinstance(face_box, (list, tuple))
                        and len(face_box) == 4
                        and all(_is_number(v) for v in face_box)):
                    raise RecipeError(
                        f"segments[{i}].overlays[{j}].face_box は"
                        "正規化した4数値で指定してください")
            if otype == "hatch_frame":
                # 斜線枠の点滅オーバーレイ。文言は任意（無ければ枠だけ）。
                for key in ("text", "sub_text"):
                    if overlay.get(key) is not None and not isinstance(
                            overlay[key], str):
                        raise RecipeError(
                            f"segments[{i}].overlays[{j}].{key} は"
                            "文字列で指定してください")
                period = overlay.get("period", HATCH_DEFAULT_PERIOD)
                if not _is_number(period) or float(period) <= 0:
                    raise RecipeError(
                        f"segments[{i}].overlays[{j}].period は"
                        "正の秒数で指定してください")
                overlay["period"] = float(period)
                if not isinstance(overlay.get("flash", True), bool):
                    raise RecipeError(
                        f"segments[{i}].overlays[{j}].flash は"
                        "true / false で指定してください")
                if overlay.get("position", "lower") not in \
                        HATCH_FRAME_POSITIONS:
                    raise RecipeError(
                        f"segments[{i}].overlays[{j}].position は"
                        " lower / upper / center で指定してください")
                for key, default in (
                        ("inset_x", HATCH_DEFAULT_INSET_X),
                        ("inset_y", HATCH_DEFAULT_INSET_Y)):
                    value = overlay.get(key, default)
                    if not _is_number(value) \
                            or not 0.0 <= float(value) <= 0.25:
                        raise RecipeError(
                            f"segments[{i}].overlays[{j}].{key} は"
                            "0〜0.25の比率で指定してください")
                    overlay[key] = float(value)
                line_period = overlay.get(
                    "line_period", HATCH_DEFAULT_LINE_PERIOD)
                line_width = overlay.get(
                    "line_width", HATCH_DEFAULT_LINE_WIDTH)
                if not _is_number(line_period) or float(line_period) <= 0 \
                        or not _is_number(line_width) \
                        or not 0 < float(line_width) <= float(line_period):
                    raise RecipeError(
                        f"segments[{i}].overlays[{j}].line_period / "
                        "line_width は 0 < line_width <= line_period"
                        "（720換算px）で指定してください")
                overlay["line_period"] = float(line_period)
                overlay["line_width"] = float(line_width)
                parse_color(overlay.get("color"), HATCH_DEFAULT_ACCENT)
                parse_color(overlay.get("base_color"), HATCH_DEFAULT_BASE)
                face_box = overlay.get("face_box")
                if face_box is not None and not (
                        isinstance(face_box, (list, tuple))
                        and len(face_box) == 4
                        and all(_is_number(v) for v in face_box)):
                    raise RecipeError(
                        f"segments[{i}].overlays[{j}].face_box は"
                        "正規化した4数値で指定してください")
            if otype == "lower_third":
                # 第7弾: 名前・肩書き／出典の札。顔と安全ゾーンを避け、
                # 左のアクセント帯＋名前＋補助行で出す。
                name = overlay.get("name") or overlay.get("text")
                if not str(name or "").strip():
                    raise RecipeError(
                        f"segments[{i}].overlays[{j}].name が必要です")
                overlay["name"] = str(name)
                overlay["sub"] = str(
                    overlay.get("sub") or overlay.get("subtitle")
                    or overlay.get("source") or "")
                for key in ("text_color", "sub_color", "box_color",
                            "accent_color"):
                    parse_color(overlay.get(key), WHITE)
                face_box = overlay.get("face_box")
                if face_box is not None and not (
                        isinstance(face_box, (list, tuple))
                        and len(face_box) == 4
                        and all(_is_number(v) for v in face_box)):
                    raise RecipeError(
                        f"segments[{i}].overlays[{j}].face_box は"
                        "正規化した4数値で指定してください")
            if otype == "chapter_title":
                # 第8弾: 章タイトル札。手書きでも自動配置でも同じ形。
                title = overlay.get("title") or overlay.get("text")
                if not str(title or "").strip():
                    raise RecipeError(
                        f"segments[{i}].overlays[{j}].title が必要です")
                overlay["title"] = str(title)
                overlay["sub"] = str(
                    overlay.get("sub") or overlay.get("subtitle") or "")
                for key in ("number", "total"):
                    value = overlay.get(key, 1 if key == "number" else 0)
                    if not isinstance(value, int) or isinstance(value, bool) \
                            or value < 0:
                        raise RecipeError(
                            f"segments[{i}].overlays[{j}].{key} は"
                            "0以上の整数で指定してください")
                    overlay[key] = value
                for key in ("text_color", "sub_color", "box_color",
                            "accent_color", "kicker_color"):
                    parse_color(overlay.get(key), WHITE)
                face_box = overlay.get("face_box")
                if face_box is not None and not (
                        isinstance(face_box, (list, tuple))
                        and len(face_box) == 4
                        and all(_is_number(v) for v in face_box)):
                    raise RecipeError(
                        f"segments[{i}].overlays[{j}].face_box は"
                        "正規化した4数値で指定してください")
            if otype in ("lower_third", "chapter_title"):
                # 第14弾: 札の登場方向。既定は従来通り左から。
                # 縦入りを明示した時だけ whoosh の明るさグライドが付く。
                direction = overlay.get("entrance_direction", "from_left")
                if str(direction) not in CARD_ENTRANCE_DIRECTIONS:
                    raise RecipeError(
                        f"segments[{i}].overlays[{j}]"
                        ".entrance_direction が不正です"
                        "（from_left / from_right / from_bottom /"
                        " from_top）")
                overlay["entrance_direction"] = \
                    CARD_ENTRANCE_DIRECTIONS[str(direction)]
                # 第15弾: 札の退出方向。既定は従来通り薄れて去る
                # （fade）で、明示した時だけ小さく滑って去る。
                # exit_sfx を明示した場合は、方向の指定が無ければ
                # 入ってきた側へ戻る方向を既定にする（card_exit_direction）。
                exit_direction = overlay.get("exit_direction", "fade")
                if str(exit_direction) not in CARD_EXIT_DIRECTIONS:
                    raise RecipeError(
                        f"segments[{i}].overlays[{j}]"
                        ".exit_direction が不正です"
                        "（fade / to_left / to_right / to_bottom /"
                        " to_top）")
                overlay["exit_direction"] = \
                    CARD_EXIT_DIRECTIONS[str(exit_direction)]
                exit_duration = overlay.get("exit_duration")
                if exit_duration is not None and (
                        not _is_number(exit_duration)
                        or float(exit_duration) <= 0):
                    raise RecipeError(
                        f"segments[{i}].overlays[{j}]"
                        ".exit_duration が不正です")
                if "exit_sfx" in overlay:
                    espec = overlay["exit_sfx"]
                    if espec is not False and espec is not True:
                        if isinstance(espec, str):
                            espec = {"kind": espec}
                        if not isinstance(espec, dict) or espec.get(
                                "kind", "whoosh") not in SFX_KINDS:
                            raise RecipeError(
                                f"segments[{i}].overlays[{j}]"
                                ".exit_sfx が不正です")
                        overlay["exit_sfx"] = espec
            if otype in ("keyword_caption", "chapter_title",
                         "lower_third") and "sfx" in overlay:
                # 第8弾: キーワード時刻への効果音。true / 種類名 /
                # {kind, volume, lead, min_gap} / false（無効）。
                # 第9弾: chapter_title の登場にも同じ形で付けられる。
                # 第14弾: lower_third の登場にも同じ形で付けられる。
                spec = overlay["sfx"]
                if spec is not False and spec is not True:
                    if isinstance(spec, str):
                        spec = {"kind": spec}
                    if not isinstance(spec, dict) or spec.get(
                            "kind", "pop") not in SFX_KINDS:
                        raise RecipeError(
                            f"segments[{i}].overlays[{j}].sfx が不正です")
                    overlay["sfx"] = spec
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
            tdur = transition.get(
                "duration",
                COLOR_WASH_DEFAULT_DURATION if ttype == "color_wash"
                else HATCH_SWEEP_DEFAULT_DURATION
                if ttype == "hatch_sweep"
                else CARD_SPIN_DEFAULT_DURATION.get(ttype, 0.6))
            if not _is_number(tdur) or tdur <= 0:
                raise RecipeError(f"segments[{i}].transition.duration が不正です")
            if ttype == "color_wash":
                tint = transition.get("tint", COLOR_WASH_DEFAULT_TINT)
                if not _is_number(tint) or not 0.0 <= tint <= 1.0:
                    raise RecipeError(
                        f"segments[{i}].transition.tint は0〜1で指定してください")
                transition["tint"] = float(tint)
                direction = transition.get("direction", "from_left")
                if direction not in COLOR_WASH_DIRECTIONS:
                    raise RecipeError(
                        f"segments[{i}].transition.direction が不正です: "
                        f"{direction!r}")
                transition["direction"] = direction
                # 色の形式はここで検証する（描画時に落とさない）。
                parse_color(transition.get("color"),
                            COLOR_WASH_DEFAULT_COLOR)
            if ttype in CARD_SPIN_TYPES:
                angle = transition.get("angle_start",
                                       CARD_SPIN_DEFAULT_ANGLE)
                if not _is_number(angle) or not -90 <= angle <= 90:
                    raise RecipeError(
                        f"segments[{i}].transition.angle_start は"
                        "-90〜90で指定してください")
                transition["angle_start"] = float(angle)
                scale = transition.get(
                    "scale_start", CARD_SPIN_DEFAULT_SCALE_START[ttype])
                if not _is_number(scale) or not 0.05 <= scale <= 1.0:
                    raise RecipeError(
                        f"segments[{i}].transition.scale_start は"
                        "0.05〜1.0で指定してください")
                transition["scale_start"] = float(scale)
                parse_color(transition.get("bg_color"),
                            CARD_SPIN_DEFAULT_BG[ttype])
                frames = transition.get("frame_colors")
                if frames is not None:
                    if not isinstance(frames, list) or not frames:
                        raise RecipeError(
                            f"segments[{i}].transition.frame_colors は"
                            "色のリストで指定してください")
                    for col in frames:
                        parse_color(col, WHITE)
            if ttype == "hatch_sweep":
                line_alpha = transition.get(
                    "line_alpha", HATCH_SWEEP_DEFAULT_LINE_ALPHA)
                if not _is_number(line_alpha) \
                        or not 0.0 <= float(line_alpha) <= 1.0:
                    raise RecipeError(
                        f"segments[{i}].transition.line_alpha は"
                        "0〜1で指定してください")
                transition["line_alpha"] = float(line_alpha)
                band_width = transition.get(
                    "band_width", HATCH_SWEEP_DEFAULT_BAND_WIDTH)
                if not _is_number(band_width) \
                        or not 0.05 <= float(band_width) <= 2.0:
                    raise RecipeError(
                        f"segments[{i}].transition.band_width は"
                        "0.05〜2.0（幅+高さに対する比率）で"
                        "指定してください")
                transition["band_width"] = float(band_width)
                line_period = transition.get(
                    "line_period", HATCH_DEFAULT_LINE_PERIOD)
                line_width = transition.get(
                    "line_width", HATCH_DEFAULT_LINE_WIDTH)
                if not _is_number(line_period) or float(line_period) <= 0 \
                        or not _is_number(line_width) \
                        or not 0 < float(line_width) <= float(line_period):
                    raise RecipeError(
                        f"segments[{i}].transition.line_period / "
                        "line_width は 0 < line_width <= line_period"
                        "（720換算px）で指定してください")
                transition["line_period"] = float(line_period)
                transition["line_width"] = float(line_width)
                parse_color(transition.get("color"), WHITE)
            next_duration = segments[i + 1].get("duration")
            if _is_number(next_duration) and tdur >= min(duration, next_duration):
                raise RecipeError("transitionは前後のセグメントより短くしてください")
            transition["duration"] = float(tdur)
            # 第9弾: 転換ごとの効果音。true / 種類名 /
            # {kind, volume, peak: start|midpoint|end, length} / false。
            tsfx = transition.get("sfx")
            if tsfx is not None and tsfx is not False and tsfx is not True:
                if isinstance(tsfx, str):
                    tsfx = {"kind": tsfx}
                    transition["sfx"] = tsfx
                if not isinstance(tsfx, dict) \
                        or tsfx.get("kind", "whoosh") not in SFX_KINDS \
                        or tsfx.get("peak", "midpoint") not in (
                            "start", "midpoint", "end"):
                    raise RecipeError(
                        f"segments[{i}].transition.sfx が不正です")
            if transition.get("design"):
                design_path = resolve_path(str(transition["design"]), base_dir)
                if not design_path.is_file():
                    raise RecipeError(f"transitionデザインが見つかりません: {design_path}")
                transition["_design_path"] = str(design_path)

    # 第7弾: chapters="auto" をセグメント構成から解決する。転換の
    # 重なりを差し引いた全体時刻で境界を測る。
    auto_overlays = [overlay for segment in segments
                     for overlay in segment.get("overlays", [])
                     if overlay.get("_chapters_auto")]
    if auto_overlays:
        starts, total = timeline_starts(result)
        cache: dict[bool, list[dict[str, Any]]] = {}
        for overlay in auto_overlays:
            include_end = bool(overlay.get("include_end_card", True))
            if include_end not in cache:
                cache[include_end] = chapters_from_segments(
                    segments, starts=starts, total=total,
                    include_end_card=include_end)
            generated = cache[include_end]
            overlay["chapters"] = [
                {"label": c["label"], "start": c["start"], "end": c["end"]}
                for c in generated]
            overlay["_chapters"] = normalize_chapters(generated)
            overlay["_chapter_segments"] = [
                c["segment_indices"] for c in generated]

    return result


def annotation_plan_check(recipe: dict[str, Any],
                          starts: list[float] | None = None) -> list[str]:
    """レシピ全体の注釈マークの置き方を点検する（第5弾）。

    描画0.3〜0.8秒・保持0.5秒以上・同時に出さない・30秒に3〜4個・
    注釈色は1色。時刻は全体時刻へ直してから見る。
    """
    if starts is None:
        starts, total = timeline_starts(recipe)
    else:
        _starts, total = timeline_starts(recipe)
    marks = []
    for i, segment in enumerate(recipe["segments"]):
        for j, overlay in enumerate(segment.get("overlays", [])):
            if overlay.get("type") != "annotation":
                continue
            eff_start, eff_duration = _annotation_effective_timing(
                segment, j)
            marks.append({
                "start": starts[i] + eff_start,
                "draw_duration": float(overlay.get("draw_duration", 0.45)),
                "exit_duration": annotation_exit_duration(overlay),
                # 消えていく時間（fade / erase）は保持に含めない
                "duration": eff_duration
                - annotation_exit_duration(overlay),
                "color": str(parse_color(overlay.get("color"),
                                         (240, 116, 36, 255))),
            })
    return annotation_timing_check(marks, total_duration=total)


def _sfx_spec_dict(spec: Any, default_kind: str) -> dict[str, Any] | None:
    if spec is None or spec is False:
        return None
    if spec is True:
        return {"kind": default_kind}
    if isinstance(spec, str):
        return {"kind": spec}
    if isinstance(spec, dict):
        out = dict(spec)
        out.setdefault("kind", default_kind)
        return out
    return None


# 第10弾: 転換の種類ごとのwhoosh既定値。画のエネルギーに音を合わせる:
# chevron_wipeは画面全体を覆う幕で中程度、slide_panelはパネルが
# 入って抜ける柔らかいswipe寄りで短く小さく、chevron_sweepは
# 横へ速く流れる帯でやや短く。明示指定（全体・転換ごと）が常に優先。
TRANSITION_SFX_DEFAULTS: dict[str, dict[str, float]] = {
    "chevron_wipe": {"length_factor": 1.0, "length_min": 0.35,
                     "length_max": 0.9, "volume": 0.22, "peak_ratio": 0.62},
    "slide_panel": {"length_factor": 0.8, "length_min": 0.3,
                    "length_max": 0.7, "volume": 0.17, "peak_ratio": 0.55},
    "chevron_sweep": {"length_factor": 0.9, "length_min": 0.3,
                      "length_max": 0.8, "volume": 0.20, "peak_ratio": 0.58},
    # color_washは色の幕がなめる柔らかい転換。幕尺1.1秒に対して
    # whooshは短く小さく、ピークは中央（色が最も乗る時刻）。
    "color_wash": {"length_factor": 0.7, "length_min": 0.3,
                   "length_max": 0.8, "volume": 0.15, "peak_ratio": 0.5},
    # 写真カードの回転・拡大は着地（画面を覆う時刻）がピーク。
    "spin_frame": {"length_factor": 0.8, "length_min": 0.35,
                   "length_max": 0.85, "volume": 0.18, "peak_ratio": 0.65},
    "stack_frames": {"length_factor": 0.8, "length_min": 0.35,
                     "length_max": 0.85, "volume": 0.20,
                     "peak_ratio": 0.65},
    # hatch_sweepは半透明の斜線帯がなめる柔らかい転換。尺1.2秒に
    # 対してwhooshは短く小さく、ピークは帯が画面中央を横切る時刻。
    "hatch_sweep": {"length_factor": 0.75, "length_min": 0.3,
                    "length_max": 0.85, "volume": 0.16,
                    "peak_ratio": 0.5},
}

# 第11弾: slide_panelは方向で画のエネルギーが違う。9:16では縦移動の
# 距離が横より長く、同じ転換尺でも速く・大きく感じるため、縦は
# whooshを少し長く・大きくする。横は柔らかいswipe寄りのまま。
# 明示指定（全体・転換ごと）が常に優先する。
SLIDE_PANEL_SFX_DEFAULTS: dict[str, dict[str, float]] = {
    "horizontal": {"length_factor": 0.8, "length_min": 0.3,
                   "length_max": 0.7, "volume": 0.17, "peak_ratio": 0.55,
                   "pitch_glide_semitones": 0.0},
    "vertical": {"length_factor": 1.05, "length_min": 0.35,
                 "length_max": 0.85, "volume": 0.19, "peak_ratio": 0.58,
                 "pitch_glide_semitones": 8.0},
}


def slide_panel_pitch_glide(direction: Any) -> float:
    """縦slide_panelのwhooshピッチ方向（第12弾、半音数）。

    from_bottom はパネルが上へ動くので上昇（+8半音のグライド）、
    from_top は下へ動くので下降（-8）。横は中立（0）。
    パンではなく明るさのグライドで表すため、モノラル・スマホ
    再生でも方向が残る。音量は変えず、声・音楽の下に置く。
    """
    name = str(direction or "from_right")
    if name in ("from_bottom", "bottom"):
        return SLIDE_PANEL_SFX_DEFAULTS["vertical"][
            "pitch_glide_semitones"]
    if name in ("from_top", "top"):
        return -SLIDE_PANEL_SFX_DEFAULTS["vertical"][
            "pitch_glide_semitones"]
    return 0.0


# 第13弾: chevron_wipeも縦移動（direction down=幕が下へ、up=上へ）
# なので、縦slide_panelと同じく明るさグライドで方向を示す。幕は
# ±8半音（縦slide_panelと同じ。±6では下降側の明るさ変化が
# 実測で弱かったため）。chevron_sweepは右→左の横移動で、横方向は本来パンが
# 担う軸。明るさの上下を付けると上／下や接近／離脱を誤って
# 伝えるため、横移動は中立のままにする（スマホ・モノラルで
# パンは消えるので、方向は画の矢印「<」で示す既存ルール通り）。
CHEVRON_WIPE_PITCH_GLIDE_SEMITONES = 8.0


def transition_pitch_glide(transition: dict[str, Any]) -> float:
    """転換の移動方向に応じた明るさグライド既定（第13弾、半音数）。

    縦移動だけに付ける: slide_panel from_bottom（上へ）+8、
    from_top（下へ）-8、chevron_wipe up（上へ）+8、down（下へ）-8。
    横移動（slide_panel横、chevron_sweep右→左）は0。横はパンの
    軸で、明るさの上下では左右を表せないため。明示指定
    "pitch_glide_semitones" が常に優先し、0で無効化できる。
    """
    ttype = transition.get("type")
    if ttype in ("slide_panel", "color_wash"):
        return slide_panel_pitch_glide(transition.get("direction"))
    if ttype == "chevron_wipe":
        direction = str(transition.get("direction", "down"))
        if direction == "up":
            return CHEVRON_WIPE_PITCH_GLIDE_SEMITONES
        if direction == "down":
            return -CHEVRON_WIPE_PITCH_GLIDE_SEMITONES
    if ttype == "hatch_sweep":
        # 左上→右下の斜め移動。縦成分ぶんだけ、縦転換（±8）の
        # 半分の下降グライドを付ける（横成分はパン軸で中立）。
        return -CHEVRON_WIPE_PITCH_GLIDE_SEMITONES / 2
    return 0.0


# 第14弾: 札（chapter_title / lower_third）の登場方向。既定は従来通り
# 左から（横移動）。縦入り（from_bottom=下から上へ、from_top=上から
# 下へ）を明示した時だけ、whooshに明るさグライドが付く。横移動に
# 明るさの上下を付けない既存ルール（第13弾）は札でも同じで、横は
# パンの軸だがスマホ・モノラルで消えるため中立のままにする。
# 札は転換より小さい動きなので、音も転換より小さく・短くする
# （大きい動きほど音を稼ぐ。小さい要素に大きい音を付けない）。
CARD_ENTRANCE_DIRECTIONS = {
    "from_left": "from_left", "left": "from_left",
    "from_right": "from_right", "right": "from_right",
    "from_bottom": "from_bottom", "bottom": "from_bottom",
    "from_top": "from_top", "top": "from_top",
}
CARD_PITCH_GLIDE_SEMITONES = 6.0


def card_entrance_direction(overlay: dict[str, Any]) -> str:
    """札オーバーレイの登場方向を正規化する（第14弾、既定from_left）。"""
    return CARD_ENTRANCE_DIRECTIONS.get(
        str(overlay.get("entrance_direction", "from_left")), "from_left")


def card_pitch_glide(direction: Any) -> float:
    """札の縦入りに付ける明るさグライド既定（第14弾、半音数）。

    from_bottom（上へ動く）+6、from_top（下へ動く）-6、横は0。
    転換（±8）より小さい動きなのでグライドも少し小さくする。
    明示指定 "pitch_glide_semitones" が常に優先し、0で無効化できる。
    """
    name = CARD_ENTRANCE_DIRECTIONS.get(str(direction or "from_left"),
                                        "from_left")
    if name == "from_bottom":
        return CARD_PITCH_GLIDE_SEMITONES
    if name == "from_top":
        return -CARD_PITCH_GLIDE_SEMITONES
    return 0.0


# 第15弾: 札の退出。既定は従来通り薄れて去る（fade）で、既存レシピの
# 絵は変わらない。exit_direction を明示した時だけ、登場より短く
# （登場の0.7倍目安）・小さい距離で滑って去る。退出は登場より
# 静かでよい（読ませた後の確認だけなので、主張させない）。
# exit_sfx を明示した場合も同じで、方向の指定が無ければ入ってきた
# 側へ戻る（from_bottom→to_bottom等）。音は登場より小さく・短い
# swish（whoosh合成、volume 0.08）で、縦移動だけ移動方向へ
# 明るさグライド（登場の±6より小さい±4半音）。横は中立のまま。
CARD_EXIT_DIRECTIONS = {
    "fade": "fade", "none": "fade",
    "to_left": "to_left", "left": "to_left",
    "to_right": "to_right", "right": "to_right",
    "to_bottom": "to_bottom", "bottom": "to_bottom",
    "to_top": "to_top", "top": "to_top",
}
CARD_EXIT_PITCH_GLIDE_SEMITONES = 4.0
_CARD_EXIT_FROM_ENTRANCE = {
    "from_left": "to_left", "from_right": "to_right",
    "from_bottom": "to_bottom", "from_top": "to_top",
}


def card_exit_direction(overlay: dict[str, Any]) -> str:
    """札オーバーレイの退出方向を正規化する（第15弾、既定fade）。

    exit_direction の明示が正。指定が無く exit_sfx だけ明示された
    場合は、入ってきた側へ戻る方向にする（音だけ付けて画が
    薄れるだけ、という食い違いを作らない）。どちらも無ければ
    従来通り fade。
    """
    explicit = CARD_EXIT_DIRECTIONS.get(
        str(overlay.get("exit_direction", "fade")), "fade")
    if explicit != "fade":
        return explicit
    if overlay.get("exit_sfx"):
        return _CARD_EXIT_FROM_ENTRANCE[card_entrance_direction(overlay)]
    return "fade"


def card_exit_duration(overlay: dict[str, Any]) -> float:
    """札の退出尺（第15弾）。明示が正、既定は登場の0.7倍目安。

    退出は登場の0.6〜0.8倍（第2弾の既存ルール）で、札でも同じ。
    fade のみの既存レシピでは描画側が従来の0.25秒を使うため、
    ここは滑って去る場合と退出音の時刻計算にだけ使う。
    """
    if _is_number(overlay.get("exit_duration")):
        return float(overlay["exit_duration"])
    entrance = max(0.25, min(0.5, float(overlay.get("entrance", 0.35))))
    return round(min(max(entrance * 0.7, 0.18), 0.35), 4)


def card_exit_pitch_glide(direction: Any) -> float:
    """札の縦退出に付ける明るさグライド既定（第15弾、半音数）。

    to_top（上へ動く）+4、to_bottom（下へ動く）-4、横・fadeは0。
    登場（±6）より小さい動き・小さい音なのでグライドも小さくする。
    明示指定 "pitch_glide_semitones" が常に優先し、0で無効化できる。
    """
    name = CARD_EXIT_DIRECTIONS.get(str(direction or "fade"), "fade")
    if name == "to_top":
        return CARD_EXIT_PITCH_GLIDE_SEMITONES
    if name == "to_bottom":
        return -CARD_EXIT_PITCH_GLIDE_SEMITONES
    return 0.0


# 第16弾: 注釈マークの退出。既定は従来通り薄れて消える（fade）で、
# 既存レシピの絵は変わらない。exit_style: "erase" を明示した時だけ、
# 描いた線を逆向きに消していく（描画の逆再生）。退出は登場より
# 短く・静かに（描画の0.7倍目安、札の退出と同じ既存ルール）。
# exit_sfx を明示した注釈だけ、札の退出（volume 0.08）よりさらに
# 小さい swish（volume 0.06）が付く。注釈は札より小さい要素なので
# 音も小さくする。erase は線の逆再生で縦移動ではないため、
# 明るさグライドは既定では付けない（横移動に付けない既存ルール
# 通り。明示指定では付けられる）。
ANNOTATION_EXIT_STYLES = {
    "fade": "fade", "none": "fade",
    "erase": "erase", "undraw": "erase", "reverse": "erase",
}


def annotation_exit_style(overlay: dict[str, Any]) -> str:
    """注釈オーバーレイの退出の型を正規化する（第16弾、既定fade）。

    exit_style の明示が正。指定が無く exit_sfx だけ明示された
    場合は erase にする（音だけ付けて画が薄れるだけ、という
    食い違いを作らない）。どちらも無ければ従来通り fade。
    """
    explicit = ANNOTATION_EXIT_STYLES.get(
        str(overlay.get("exit_style", "fade")), "fade")
    if explicit != "fade":
        return explicit
    if overlay.get("exit_sfx"):
        return "erase"
    return "fade"


def annotation_exit_duration(overlay: dict[str, Any]) -> float:
    """注釈の退出尺（第16弾）。明示が正、既定は描画の0.7倍目安。

    fade の既存レシピでは fade_duration（既定0.25秒）がそのまま
    退出尺になる。erase は exit_duration 明示が正で、無ければ
    描画尺の0.7倍を0.22〜0.38秒に収める（退出は登場より短く）。
    """
    if annotation_exit_style(overlay) == "fade":
        return float(overlay.get("fade_duration", 0.25))
    if _is_number(overlay.get("exit_duration")):
        return float(overlay["exit_duration"])
    draw = float(overlay.get("draw_duration", 0.45))
    return round(min(max(draw * 0.7, 0.22), 0.38), 4)


def _annotation_effective_timing(segment: dict[str, Any],
                                 overlay_index: int
                                 ) -> tuple[float, float]:
    """注釈の実開始・実尺（第16弾）。

    keyword_caption への同期（target_from sync / sync_to_keyword）
    では、描画完了がキーワード発話開始に合うよう start が実行時に
    決まり、尺もセグメント内に収まるよう短くなることがある。
    退出音や点検がレシピ上の start=0 のまま計算すると、実際の
    消え方と音がずれるため、同じ規則でここでも解決する。
    start 明示時はそちらが正（実行時と同じ）。
    """
    overlays = segment.get("overlays", [])
    overlay = overlays[overlay_index]
    start = float(overlay.get("start", 0))
    duration = float(overlay.get("duration", 0))
    spec = overlay.get("target_from")
    sync = bool(overlay.get("sync_to_keyword")
                or (isinstance(spec, dict) and spec.get("sync")))
    if not sync or overlay.get("_start_explicit"):
        return start, duration
    source = None
    for candidate in overlays[:overlay_index]:
        if candidate.get("type") == "keyword_caption":
            source = candidate
    if source is None:
        return start, duration
    tokens = source.get("_tokens") or _keyword_tokens_for_overlay(source)
    matches = [t for t in tokens if t.get("keyword")
               and (not overlay.get("target_text")
                    or overlay["target_text"] in t["text"])]
    if not matches:
        return start, duration
    occurrence = int(overlay.get("target_occurrence", 0))
    token = (matches[occurrence]
             if -len(matches) <= occurrence < len(matches)
             else matches[0])
    draw = float(overlay.get("draw_duration", 0.45))
    start = max(0.0, float(source.get("start", 0))
                + float(token["at"]) - draw)
    segment_duration = float(segment.get("duration", 0))
    if not overlay.get("_duration_explicit"):
        duration = min(
            segment_duration - start,
            max(draw + 0.85,
                float(source.get("start", 0))
                + float(source.get("duration", 0)) - start))
    elif start + duration > segment_duration:
        duration = segment_duration - start
    return round(start, 4), round(duration, 4)


def annotation_exit_sfx_cues(recipe: dict[str, Any],
                             starts: list[float] | None = None
                             ) -> list[dict[str, Any]]:
    """注釈マークの退出swishキュー（第16弾）。

    "exit_sfx": true / 種類名 / dict を付けた注釈だけ鳴らす
    （既定は無音。音は見える変化にだけ置く既存ルール通りで、
    退出の型も erase が既定になる）。札の退出（volume 0.08）より
    小さく・短い swish（whoosh合成、volume 0.06、長さ0.18〜
    0.32秒）で、ピークは線が加速して消える後半（退出開始＋
    退出尺の65%）に置き、尾が次の場面へ長くはみ出さない。
    erase は線の逆再生で縦移動ではないため、明るさグライドは
    既定では付けない。明示指定（kind / volume / length /
    pitch_glide_semitones）が常に優先し、0でグライドを
    無効化できる。キューには phase: "exit" と mark が残る。
    """
    if starts is None:
        starts, _total = timeline_starts(recipe)
    cues: list[dict[str, Any]] = []
    for i, segment in enumerate(recipe.get("segments", [])):
        for j, overlay in enumerate(segment.get("overlays", [])):
            if overlay.get("type") != "annotation":
                continue
            merged = _sfx_spec_dict(overlay.get("exit_sfx"), "whoosh")
            if not merged:
                continue
            exit_dur = annotation_exit_duration(overlay)
            eff_start, eff_duration = _annotation_effective_timing(
                segment, j)
            overlay_end = starts[i] + eff_start + eff_duration
            exit_start = overlay_end - exit_dur
            peak_at = exit_start + exit_dur * 0.65
            kind = str(merged.get("kind", "whoosh"))
            cue: dict[str, Any] = {
                "kind": kind,
                "volume": float(merged.get("volume", 0.06)),
                "source": "annotation", "phase": "exit",
                "mark": str(overlay.get("mark", "underline")),
                "exit_style": annotation_exit_style(overlay),
                "text": str(overlay.get("target_text", "")),
                "peak_at": round(peak_at, 4),
                "segment_index": i, "overlay_index": j,
            }
            if kind in ("whoosh", "scratch"):
                length = float(merged.get(
                    "length", min(max(exit_dur, 0.18), 0.32)))
                peak_ratio = float(merged.get("peak_ratio", 0.7))
                cue.update({"length": length,
                            "peak_ratio": peak_ratio,
                            "at": round(max(
                                0.0, peak_at
                                - length * peak_ratio), 4)})
                if "pitch_glide_semitones" in merged:
                    glide = float(merged["pitch_glide_semitones"])
                    if glide:
                        cue["pitch_glide_semitones"] = glide
                if kind == "scratch":
                    # 第19弾: 面・圧力は明示した時だけキューへ残す
                    # （既定 paper・0.5 は従来の音のまま）。
                    if "surface" in merged:
                        cue["surface"] = str(merged["surface"])
                    if "pressure" in merged:
                        cue["pressure"] = min(max(
                            float(merged["pressure"]), 0.0), 1.0)
            else:
                cue["at"] = round(
                    max(0.0, peak_at
                        - float(merged.get("lead", 0.04))), 4)
            cues.append(cue)
    return cues


def annotation_entrance_sfx_cues(recipe: dict[str, Any],
                                 starts: list[float] | None = None
                                 ) -> list[dict[str, Any]]:
    """注釈マークの登場音キュー（第17弾）。

    "sfx": true / 種類名 / dict を付けた注釈だけ鳴らす（既定は
    無音。音は見える変化にだけ置く既存ルール通り）。線が描かれる
    動きの音なので、短く小さい whoosh（volume 0.07、長さは描画尺
    寄り0.28〜0.55秒）で、ピークは描き終わる時刻に置く。描き終わり
    は言葉・ビートに合わせてある既存設計（sync 注釈では
    キーワード発話開始）なので、音のピークもそこに来る。
    登場（0.07）は退出（0.06）よりわずかに大きく、札の登場
    （0.12〜0.14）より小さい。線は横・円・矢印の描画で縦移動
    ではないため、明るさグライドは既定では付けない（横移動に
    付けない既存ルール通り。明示指定では付けられる）。
    明示指定（kind / volume / length / peak_ratio /
    pitch_glide_semitones）が常に優先し、0でグライドを無効化
    できる。キューには phase: "entrance" と mark が残る。
    """
    if starts is None:
        starts, _total = timeline_starts(recipe)
    cues: list[dict[str, Any]] = []
    for i, segment in enumerate(recipe.get("segments", [])):
        for j, overlay in enumerate(segment.get("overlays", [])):
            if overlay.get("type") != "annotation":
                continue
            merged = _sfx_spec_dict(overlay.get("sfx"), "whoosh")
            if not merged:
                continue
            draw = float(overlay.get("draw_duration", 0.45))
            eff_start, _eff_duration = _annotation_effective_timing(
                segment, j)
            peak_at = starts[i] + eff_start + draw
            kind = str(merged.get("kind", "whoosh"))
            cue: dict[str, Any] = {
                "kind": kind,
                "volume": float(merged.get("volume", 0.07)),
                "source": "annotation", "phase": "entrance",
                "mark": str(overlay.get("mark", "underline")),
                "text": str(overlay.get("target_text", "")),
                "peak_at": round(peak_at, 4),
                "segment_index": i, "overlay_index": j,
            }
            if kind in ("whoosh", "scratch"):
                length = float(merged.get(
                    "length", min(max(draw, 0.28), 0.55)))
                peak_ratio = float(merged.get("peak_ratio", 0.85))
                cue.update({"length": length,
                            "peak_ratio": peak_ratio,
                            "at": round(max(
                                0.0, peak_at
                                - length * peak_ratio), 4)})
                if "pitch_glide_semitones" in merged:
                    glide = float(merged["pitch_glide_semitones"])
                    if glide:
                        cue["pitch_glide_semitones"] = glide
                if kind == "scratch":
                    # 第19弾: 面・圧力は明示した時だけキューへ残す
                    # （既定 paper・0.5 は従来の音のまま）。
                    if "surface" in merged:
                        cue["surface"] = str(merged["surface"])
                    if "pressure" in merged:
                        cue["pressure"] = min(max(
                            float(merged["pressure"]), 0.0), 1.0)
            else:
                cue["at"] = round(
                    max(0.0, peak_at
                        - float(merged.get("lead", 0.04))), 4)
            cues.append(cue)
    return cues


def slide_panel_axis(direction: Any) -> str:
    """slide_panelの方向を horizontal / vertical に寄せる（第11弾）。"""
    return ("vertical" if str(direction or "from_right")
            in ("from_top", "from_bottom", "top", "bottom", "vertical")
            else "horizontal")


def transition_sfx_defaults(transition: dict[str, Any]) -> dict[str, float]:
    """転換の種類（slide_panelは方向まで）ごとのwhoosh既定（第11弾）。"""
    if transition.get("type") == "slide_panel":
        return dict(SLIDE_PANEL_SFX_DEFAULTS[
            slide_panel_axis(transition.get("direction"))])
    return dict(TRANSITION_SFX_DEFAULTS.get(
        str(transition.get("type")), {}))


def recipe_beat(recipe: dict[str, Any]) -> tuple[float, float] | None:
    """レシピのビート情報 (bpm, offset) を返す（第10弾）。

    music.bpm / music.beat_offset が正で、音楽素材が無い作例や
    事前点検用に top-level "beat": {"bpm": ..., "offset": ...} も
    受け付ける。どちらも無ければ None（点検も吸着もしない）。
    """
    music = recipe.get("music") or {}
    if _is_number(music.get("bpm")) and float(music["bpm"]) > 0:
        return float(music["bpm"]), float(music.get("beat_offset", 0))
    beat = recipe.get("beat")
    if isinstance(beat, dict) and _is_number(beat.get("bpm")) \
            and float(beat["bpm"]) > 0:
        return float(beat["bpm"]), float(
            beat.get("offset", beat.get("beat_offset", 0)))
    return None


def beat_offset_seconds(when: float, bpm: float, offset: float = 0.0) -> float:
    """時刻 when が最寄りビートから何秒ずれているか（符号付き）。

    正ならビートより後、負なら前。カットを1〜2フレーム前に置く
    勢いの付け方もあるので、符号を残して判断できるようにする。
    """
    step = 60.0 / float(bpm)
    phase = (float(when) - float(offset)) % step
    return phase - step if phase > step / 2 else phase


def transition_sfx_cues(recipe: dict[str, Any],
                        starts: list[float] | None = None
                        ) -> list[dict[str, Any]]:
    """転換whooshのキューを作る（第9弾）。

    有効化は転換ごとの "sfx": true / 種類名 / dict、または全体の
    top-level "transition_sfx" / sfx dict の "transitions"。
    転換ごとの "sfx": false が全体指定より優先する（意味のある
    転換だけ鳴らし、全カットには付けない）。
    whooshは開始ではなくピークを合わせる: 既定はワイプ中央
    （apex、peak="midpoint"）にピーク、長さは転換尺に寄せて
    0.3〜0.9秒、接近が長い非対称形（peak_ratio 0.62）。
    peak="end" は次場面が現れ切る時刻、"start" は動き始め。
    音量・長さ・peak_ratio の既定は転換の種類ごと
    （TRANSITION_SFX_DEFAULTS、明示指定が優先）。連続する転換は
    音量を少しずらして同じ音の繰り返しにしない。
    "snap_to_beat": true で、ピークを最寄りビートへ寄せる
    （music.bpm か top-level beat が必要。寄せ幅は既定0.1秒までで、
    それ以上は画のピークと離れるので寄せない。寄せた量は
    beat_snap_sec に残す）。
    """
    if starts is None:
        starts, _total = timeline_starts(recipe)
    spec = recipe.get("sfx")
    global_spec = recipe.get("transition_sfx")
    if global_spec is None and isinstance(spec, dict):
        global_spec = spec.get("transitions")
    global_dict = _sfx_spec_dict(global_spec, "whoosh")
    cues: list[dict[str, Any]] = []
    segments = recipe.get("segments", [])
    for i, segment in enumerate(segments[:-1]):
        transition = segment.get("transition")
        if not transition:
            continue
        local = transition.get("sfx")
        if local is False:
            continue
        merged = dict(global_dict or {})
        local_dict = _sfx_spec_dict(local, "whoosh")
        if local_dict is None and not merged:
            continue
        if local_dict:
            merged.update(local_dict)
        tdur = float(transition.get("duration", 0.6))
        trans_start = starts[i + 1]
        peak_at = {"start": trans_start,
                   "midpoint": trans_start + tdur / 2,
                   "end": trans_start + tdur}[merged.get("peak", "midpoint")]
        kind = str(merged.get("kind", "whoosh"))
        defaults = transition_sfx_defaults(transition)
        if "length" in merged:
            length = float(merged["length"])
        elif kind == "whoosh" and defaults:
            length = min(max(tdur * defaults["length_factor"],
                             defaults["length_min"]), defaults["length_max"])
        else:
            length = min(max(tdur, 0.3), 0.9) if kind == "whoosh" else 0.35
        peak_ratio = float(merged.get(
            "peak_ratio", defaults.get("peak_ratio", 0.62)))
        # 第10弾: ピークをビートへ寄せる（任意）。画のピークから
        # 離れすぎないよう寄せ幅に上限を置く。
        beat_snap = 0.0
        beat_info = recipe_beat(recipe)
        if merged.get("snap_to_beat") and beat_info:
            off = beat_offset_seconds(peak_at, *beat_info)
            if abs(off) <= float(merged.get("max_snap", 0.1)) + 1e-9:
                beat_snap = -off
                peak_at += beat_snap
        # impact/pop/chimeは立ち上がりがピークなので開始を合わせる
        at = peak_at - (length * peak_ratio if kind == "whoosh"
                        else float(merged.get("lead", 0.0)))
        volume = float(merged.get("volume", defaults.get("volume", 0.22)))
        if "volume" not in merged and len(cues) % 2 == 1:
            volume = round(volume * 0.88, 4)  # 同じ音の繰り返しを避ける
        cue = {
            "at": round(max(0.0, at), 4), "kind": kind,
            "volume": volume, "length": round(length, 4),
            "peak_ratio": peak_ratio, "peak_at": round(peak_at, 4),
            "source": "transition",
            "transition_type": transition.get("type"),
            "segment_index": i,
        }
        if transition.get("type") == "slide_panel":
            cue["direction"] = str(transition.get("direction", "from_right"))
            cue["axis"] = slide_panel_axis(transition.get("direction"))
        elif transition.get("type") == "chevron_wipe":
            cue["direction"] = str(transition.get("direction", "down"))
            cue["axis"] = "vertical"
        elif transition.get("type") == "chevron_sweep":
            # 右→左へ進む横移動（矢印は「<」）。方向は記録するが
            # 明るさグライドは付けない（transition_pitch_glide参照）。
            cue["direction"] = "right_to_left"
            cue["axis"] = "horizontal"
        elif transition.get("type") == "color_wash":
            cue["direction"] = str(
                transition.get("direction", "from_left"))
            cue["axis"] = slide_panel_axis(transition.get("direction"))
        elif transition.get("type") in CARD_SPIN_TYPES:
            # 回転は横でも縦でもないので明るさグライドは付けない。
            cue["axis"] = "rotation"
            cue["angle_start"] = float(transition.get(
                "angle_start", CARD_SPIN_DEFAULT_ANGLE))
        elif transition.get("type") == "hatch_sweep":
            cue["direction"] = "top_left_to_bottom_right"
            cue["axis"] = "diagonal"
        # 第12〜13弾: 縦移動の転換は移動方向へピッチ（明るさ）を
        # グライドさせる。横移動は中立。明示指定が優先し、
        # 0で無効化できる。
        if kind == "whoosh":
            if "pitch_glide_semitones" in merged:
                glide = float(merged["pitch_glide_semitones"])
            else:
                glide = transition_pitch_glide(transition)
            if glide:
                cue["pitch_glide_semitones"] = glide
        if beat_snap:
            cue["beat_snap_sec"] = round(beat_snap, 4)
        cues.append(cue)
    return cues


def transition_beat_check(recipe: dict[str, Any],
                          starts: list[float] | None = None,
                          tolerance: float = 0.06) -> list[str]:
    """転換whooshのピークがビートに乗っているか点検する（第10弾）。

    転換完了時刻のビート点検（render の beat_alignment）と同じ話で、
    見るのは音のピーク。peak="end" なら完了時刻そのものになる。
    bpm が無ければ点検しない。ずれが tolerance（既定0.06秒、
    30fpsで約2フレーム）を超えたら、寄せる量と直し方を警告する。
    強いビートだけ強調し、全ビート・全カットに音を付けない既存
    ルール通り、ここは点検だけで音は増やさない。
    """
    beat_info = recipe_beat(recipe)
    if not beat_info:
        return []
    bpm, offset = beat_info
    if starts is None:
        starts, _total = timeline_starts(recipe)
    warnings = []
    for cue in transition_sfx_cues(recipe, starts):
        peak_at = float(cue["peak_at"])
        off = beat_offset_seconds(peak_at, bpm, offset)
        if abs(off) <= tolerance:
            continue
        i = int(cue["segment_index"])
        transition = recipe["segments"][i].get("transition") or {}
        end_at = starts[i + 1] + float(transition.get("duration", 0.6))
        end_off = beat_offset_seconds(end_at, bpm, offset)
        hint = ("完了時刻はビートに乗っているので peak: \"end\" が使えます"
                if abs(end_off) <= tolerance else
                f"転換を{-off:+.2f}秒ずらすか snap_to_beat を検討")
        warnings.append(
            f"transition{i + 1}（{cue['transition_type']}）のwhooshピーク"
            f" {peak_at:.2f}s がビートから{off:+.2f}秒ずれています"
            f"（{hint}）")
    return warnings


def card_sfx_cues(recipe: dict[str, Any],
                  starts: list[float] | None = None,
                  overlay_type: str | None = None
                  ) -> list[dict[str, Any]]:
    """札（章タイトル・名前札）の登場・退出に合わせた効果音キュー。

    登場音（第14弾）: 札オーバーレイに "sfx": true / 種類名 / dict を
    付けた時だけ鳴らす。横入り（既定の左から等）は従来通り
    pop・volume 0.14 で、登場が入り切る時刻（start+entrance）の
    少し前に置く。縦入り（entrance_direction: from_bottom /
    from_top）を明示した札は、種類の指定が無ければ短く小さい
    whoosh（volume 0.12、ピークは入り切る時刻＝札が止まる
    フレーム）にし、移動方向へ明るさグライド（from_bottom +6半音 /
    from_top -6半音）を付ける。

    退出音（第15弾）: "exit_sfx": true / 種類名 / dict を付けた時
    だけ鳴らす（既定は無音。音は見える変化にだけ置く既存ルール
    通り、退出方向も入ってきた側への戻りが既定になる）。
    登場より小さく・短い swish（whoosh合成、volume 0.08、
    長さ0.22〜0.38秒）で、ピークは加速して去る動きの後半
    （退出開始＋退出尺の65%）に置き、尾が次の場面へ長く
    はみ出さないようにする。縦退出だけ移動方向へ明るさ
    グライド（to_top +4半音 / to_bottom -4半音）。

    横移動に明るさの上下は付けない（第13弾の既存ルール通り）。
    明示指定（kind / volume / length / pitch_glide_semitones）が
    常に優先し、pitch_glide_semitones: 0 でグライドを無効化できる。
    pop 指定時はグライドを付けない（popは入り切りの印で、
    方向を持つ音ではない）。キューには phase（entrance / exit）が残る。
    """
    if starts is None:
        starts, _total = timeline_starts(recipe)
    cues: list[dict[str, Any]] = []
    for i, segment in enumerate(recipe.get("segments", [])):
        for j, overlay in enumerate(segment.get("overlays", [])):
            otype = overlay.get("type")
            if otype not in ("chapter_title", "lower_third"):
                continue
            if overlay_type is not None and otype != overlay_type:
                continue
            direction = card_entrance_direction(overlay)
            vertical = direction in ("from_bottom", "from_top")
            text = str(overlay.get("title")
                       or overlay.get("name") or "")
            merged = _sfx_spec_dict(
                overlay.get("sfx"), "whoosh" if vertical else "pop")
            if merged:
                entrance = float(overlay.get("entrance", 0.35))
                settle = (starts[i] + float(overlay.get("start", 0))
                          + entrance)
                kind = str(merged.get("kind", "pop"))
                cue: dict[str, Any] = {
                    "kind": kind,
                    "volume": float(merged.get(
                        "volume", 0.12 if kind == "whoosh" else 0.14)),
                    "source": otype, "phase": "entrance",
                    "text": text,
                    "peak_at": round(settle, 4),
                    "direction": direction,
                    "axis": "vertical" if vertical else "horizontal",
                    "segment_index": i, "overlay_index": j,
                }
                if kind == "whoosh":
                    length = float(merged.get(
                        "length", min(max(entrance, 0.3), 0.5)))
                    peak_ratio = float(merged.get("peak_ratio", 0.62))
                    cue.update({"length": length,
                                "peak_ratio": peak_ratio,
                                "at": round(max(
                                    0.0, settle
                                    - length * peak_ratio), 4)})
                    if "pitch_glide_semitones" in merged:
                        glide = float(merged["pitch_glide_semitones"])
                    else:
                        glide = card_pitch_glide(direction)
                    if glide:
                        cue["pitch_glide_semitones"] = glide
                else:
                    cue["at"] = round(
                        max(0.0, settle
                            - float(merged.get("lead", 0.04))), 4)
                cues.append(cue)
            # 第15弾: 退出音。明示した札だけ、登場より小さく・短く。
            exit_merged = _sfx_spec_dict(overlay.get("exit_sfx"),
                                         "whoosh")
            if exit_merged:
                exit_direction = card_exit_direction(overlay)
                exit_vertical = exit_direction in ("to_bottom", "to_top")
                exit_dur = card_exit_duration(overlay)
                overlay_end = (starts[i]
                               + float(overlay.get("start", 0))
                               + float(overlay.get("duration", 0)))
                exit_start = overlay_end - exit_dur
                # 加速して去る動きなのでピークは後半。尾は短く切る。
                peak_at = exit_start + exit_dur * 0.65
                kind = str(exit_merged.get("kind", "whoosh"))
                cue = {
                    "kind": kind,
                    "volume": float(exit_merged.get("volume", 0.08)),
                    "source": otype, "phase": "exit",
                    "text": text,
                    "peak_at": round(peak_at, 4),
                    "direction": exit_direction,
                    "axis": ("vertical" if exit_vertical
                             else "horizontal"),
                    "segment_index": i, "overlay_index": j,
                }
                if kind == "whoosh":
                    length = float(exit_merged.get(
                        "length", min(max(exit_dur, 0.22), 0.38)))
                    peak_ratio = float(
                        exit_merged.get("peak_ratio", 0.7))
                    cue.update({"length": length,
                                "peak_ratio": peak_ratio,
                                "at": round(max(
                                    0.0, peak_at
                                    - length * peak_ratio), 4)})
                    if "pitch_glide_semitones" in exit_merged:
                        glide = float(
                            exit_merged["pitch_glide_semitones"])
                    else:
                        glide = card_exit_pitch_glide(exit_direction)
                    if glide:
                        cue["pitch_glide_semitones"] = glide
                else:
                    cue["at"] = round(
                        max(0.0, peak_at
                            - float(exit_merged.get("lead", 0.04))), 4)
                cues.append(cue)
    return cues


def chapter_title_sfx_cues(recipe: dict[str, Any],
                           starts: list[float] | None = None
                           ) -> list[dict[str, Any]]:
    """章タイトル札の登場音（第9弾、第14弾でcard_sfx_cuesへ統合）。

    top-level "chapter_titles": {"sfx": {...}} と書けば自動配置の
    全札に付く（作例は examples/ 参照）。
    """
    return card_sfx_cues(recipe, starts, overlay_type="chapter_title")


def lower_third_sfx_cues(recipe: dict[str, Any],
                         starts: list[float] | None = None
                         ) -> list[dict[str, Any]]:
    """名前・出典札（lower_third）の登場音（第14弾）。"""
    return card_sfx_cues(recipe, starts, overlay_type="lower_third")

def sfx_cues_from_recipe(recipe: dict[str, Any],
                         starts: list[float] | None = None
                         ) -> list[dict[str, Any]]:
    """レシピから効果音キューの全体時刻リストを作る（第8〜9弾）。

    top-level の "sfx": "auto"（または dict の auto）で、全
    keyword_caption のキーワード時刻へ pop を自動配置する。
    転換whoosh（transition_sfx_cues）と札の登場音
    （card_sfx_cues）もここで統合する。
    優先順位は明示キュー＞転換＞章札＞名前札＞注釈登場＞注釈退出＞キーワードで、近い
    （0.35秒未満）下位キューは落とす（1転換に効果音1つ、
    キーワードpopと転換whooshを重ねない）。
    音量既定は声の下、開始は動きの少し前（ピークを合わせる）。
    """
    if starts is None:
        starts, _total = timeline_starts(recipe)
    spec = recipe.get("sfx")
    auto_all = spec == "auto" or (
        isinstance(spec, dict) and bool(spec.get("auto")))
    defaults: dict[str, Any] = {}
    explicit: list[dict[str, Any]] = []
    if isinstance(spec, list):
        explicit = [dict(c) for c in spec]
    elif isinstance(spec, dict):
        defaults = {k: spec[k] for k in
                    ("kind", "volume", "lead", "min_gap") if k in spec}
        explicit = [dict(c) for c in spec.get("cues", [])]
    keyword_cues: list[dict[str, Any]] = []
    for i, segment in enumerate(recipe.get("segments", [])):
        for overlay in segment.get("overlays", []):
            if overlay.get("type") != "keyword_caption":
                continue
            overlay_spec = overlay.get("sfx")
            if overlay_spec is False:
                continue
            if not auto_all and not overlay_spec:
                continue
            merged = dict(defaults)
            if isinstance(overlay_spec, str):
                merged["kind"] = overlay_spec
            elif isinstance(overlay_spec, dict):
                merged.update(overlay_spec)
            tokens = overlay.get("_tokens") or _keyword_tokens_for_overlay(
                overlay)
            offset = starts[i] + float(overlay.get("start", 0))
            keyword_cues.extend(keyword_sfx_cues(
                tokens, offset=offset,
                kind=str(merged.get("kind", "pop")),
                volume=float(merged.get("volume", 0.16)),
                lead=float(merged.get("lead", 0.04)),
                min_gap=float(merged.get("min_gap", 0.45))))
    for cue in explicit:
        cue.setdefault("kind", "pop")
        cue.setdefault("volume", 0.3)
        cue.setdefault("source", "explicit")
        cue["at"] = round(float(cue["at"]), 4)
    # 優先順位順に採用し、近い下位キューを落とす。比較は開始時刻
    # ではなくピーク時刻（peak_at、無ければ at）で行う。
    def peak(cue: dict[str, Any]) -> float:
        return float(cue.get("peak_at", cue["at"]))
    accepted: list[dict[str, Any]] = list(explicit)
    for group in (transition_sfx_cues(recipe, starts),
                  chapter_title_sfx_cues(recipe, starts),
                  lower_third_sfx_cues(recipe, starts),
                  annotation_entrance_sfx_cues(recipe, starts),
                  annotation_exit_sfx_cues(recipe, starts),
                  keyword_cues):
        for cue in group:
            if all(abs(peak(cue) - peak(other)) >= 0.35
                   for other in accepted):
                accepted.append(cue)
    return sorted(accepted, key=lambda c: float(c["at"]))

def sfx_beat_report(recipe: dict[str, Any],
                    starts: list[float] | None = None,
                    tolerance: float = 0.06) -> list[dict[str, Any]]:
    """全効果音ピークのビートずれ報告（第11弾）。

    転換whooshだけでなく、キーワードpop・章札pop・明示キューも
    同じ表で見る。ただし扱いは源で分ける:
    - keyword: 発話時刻が正。ビートへ吸着して発話からずらさない。
      ずれていても警告にせず、寄せるなら音楽のoffset/BPM側か
      発話前の間（ナレーションのパッド）で調整する提案だけ返す。
    - chapter_title: 札の入り切り時刻なので、start/entranceの
      小さな調整で寄せられる（章の意味は動かさない範囲）。
    - transition / explicit: 第10弾の snap_to_beat 等で寄せられる。
    bpmが無ければ空リスト（点検しない）。
    """
    beat_info = recipe_beat(recipe)
    if not beat_info:
        return []
    bpm, offset = beat_info
    if starts is None:
        starts, _total = timeline_starts(recipe)
    report: list[dict[str, Any]] = []
    for cue in sfx_cues_from_recipe(recipe, starts):
        peak_at = float(cue.get("peak_at", cue["at"]))
        off = beat_offset_seconds(peak_at, bpm, offset)
        on_beat = abs(off) <= tolerance
        source = str(cue.get("source", "explicit"))
        if source == "keyword":
            movable = False
            advice = ("ビートに乗っています" if on_beat else
                      "発話時刻が正なのでpopは動かさない。寄せるなら"
                      "音楽のbeat_offset/BPM側か、発話前の間で調整する")
        elif source in ("chapter_title", "lower_third"):
            movable = True
            if cue.get("phase") == "exit":
                advice = ("ビートに乗っています" if on_beat else
                          f"札のduration/exit_durationを{-off:+.2f}秒"
                          "調整すると退出のピークがビートに乗ります"
                          "（読む時間は削らない範囲で）")
            else:
                advice = ("ビートに乗っています" if on_beat else
                          f"札のstart/entranceを{-off:+.2f}秒調整すると"
                          "入り切りがビートに乗ります（章・名前の開始意味は"
                          "動かさない範囲で）")
        elif source == "annotation":
            movable = True
            advice = ("ビートに乗っています" if on_beat else
                      f"注釈のduration/exit_durationを{-off:+.2f}秒"
                      "調整すると退出のピークがビートに乗ります"
                      "（保持は削らない範囲で）")
        elif source == "transition":
            movable = True
            advice = ("ビートに乗っています" if on_beat else
                      "snap_to_beat（上限0.1秒）か転換自体の移動を検討")
        else:
            movable = True
            advice = ("ビートに乗っています" if on_beat else
                      f"明示キューを{-off:+.2f}秒ずらすとビートに乗ります")
        report.append({
            "source": source, "phase": cue.get("phase"),
            "kind": cue.get("kind"),
            "text": cue.get("text"),
            "peak_at": round(peak_at, 4),
            "beat_offset_sec": round(off, 4),
            "on_beat": on_beat, "movable": movable, "advice": advice,
        })
    return report


def pop_beat_check(recipe: dict[str, Any],
                   starts: list[float] | None = None,
                   tolerance: float = 0.06) -> list[str]:
    """札の登場音ピークのビートずれだけを警告する（第11・14弾）。

    キーワードpopは発話時刻が正なので、ずれていても警告しない
    （sfx_beat_report の報告と提案まで）。章札・名前札は入り切り
    時刻を小さく調整できるので、toleranceを超えたら警告する。
    """
    warnings = []
    labels = {"chapter_title": "章札", "lower_third": "名前札"}
    for row in sfx_beat_report(recipe, starts, tolerance):
        if row["source"] not in labels or row["on_beat"]:
            continue
        phase_label = "退出" if row.get("phase") == "exit" else "登場"
        warnings.append(
            f"{labels[row['source']]}「{row['text']}」の{phase_label}"
            f"{row['kind']}ピーク {row['peak_at']:.2f}s が"
            f"ビートから{row['beat_offset_sec']:+.2f}秒ずれています"
            f"（{row['advice']}）")
    return warnings


def _hold_suggestions_for_chain(run: list[dict[str, Any]],
                                gaps: list[float],
                                run_start: int) -> list[dict[str, Any]]:
    """連鎖のどこにholdを置くかの候補（第13弾）。尺は書き換えない。

    候補は連鎖内の主な動きの境界ごと。holdは前の動きが入り切った
    時刻から始まる静止で、目安は次の登場が始まるまでに0.5秒以上
    （入り切ってから読む時間。登場の1.2倍以上の既存目安と、
    着地後0.5〜1秒の出典目安の小さい方から始める）。
    順位は、発見を前後に分ける境界（連鎖の真ん中寄り）を優先し、
    発話に縛られた動き（keyword_caption）の前は後ろへ回す。
    ナレーション・読書時間で決まる尺は自動で変えず、候補ごとに
    「尺を伸ばす必要があるか」「発話を動かさないか」を明示する。
    """
    suggestions: list[dict[str, Any]] = []
    middle = (len(run) - 1) / 2
    for k, gap in enumerate(gaps):
        prev_move, next_move = run[k], run[k + 1]
        next_events = next_move.get("events", [])
        next_entrance = max(
            (float(e.get("entrance_sec", 0.35)) for e in next_events),
            default=0.35)
        # 次の登場開始までの静止を0.5秒以上にする追加量。
        # 0.05秒刻みに切り上げ、提案として読みやすくする。
        needed = 0.5 + next_entrance - gap
        hold = max(0.3, math.ceil(needed / 0.05) * 0.05)
        speech_locked = any(e.get("speech_locked") for e in next_events)
        is_transition = any(str(e.get("kind", "")).startswith("transition:")
                            for e in next_events)
        if speech_locked:
            method = ("発話は動かさない。文の前の間（発話前パッド）を"
                      "伸ばすか、この発見を次の文へ分ける。"
                      "尺が固定なら別の動きを1つ減らす／束ねる")
            requires_duration = True
        elif is_transition:
            method = ("転換自体は遅くせず、転換前のセグメント末尾に"
                      "静止を足す（読書・発話の尺と衝突しない場合だけ）")
            requires_duration = True
        else:
            method = ("次のオーバーレイのstartを後ろへずらす。"
                      "セグメント内に収まらなければ尺を伸ばすか"
                      "発見を分ける")
            requires_duration = False
        # 真ん中寄り（発見を分ける）ほど、発話縛りでないほど上位。
        score = -abs((k + 1) - middle) - (2.0 if speech_locked else 0.0) \
            - (0.5 if is_transition else 0.0)
        suggestions.append({
            "before_move_index": run_start + k + 1,
            "insert_at_sec": prev_move["at"],
            "before_at_sec": next_move["at"],
            "before_kinds": list(next_move["kinds"]),
            "after_kinds": list(prev_move["kinds"]),
            "current_gap_sec": round(gap, 4),
            "suggested_hold_sec": round(hold, 2),
            "resulting_gap_sec": round(gap + hold, 4),
            "speech_locked": speech_locked,
            "requires_duration_change": requires_duration,
            "method": method,
            "_score": score,
        })
    suggestions.sort(key=lambda s: -s["_score"])
    for rank, suggestion in enumerate(suggestions, 1):
        suggestion["rank"] = rank
        del suggestion["_score"]
    return suggestions


def motion_hold_suggestions(recipe: dict[str, Any],
                            starts: list[float] | None = None
                            ) -> list[dict[str, Any]]:
    """holdなし連鎖へのhold候補を連鎖ごとに返す（第13弾）。

    自動で尺は書き換えない。候補時刻・追加する静止の秒数・
    置き方（オーバーレイをずらす／文の前の間を伸ばす／発見を
    分ける）と、発話・尺への影響を明示する。連鎖が無ければ空。
    """
    report = motion_density_report(recipe, starts)
    return [{
        "chain_start": chain["start"], "chain_end": chain["end"],
        "move_count": chain["move_count"], "kinds": chain["kinds"],
        "gaps_sec": chain["gaps_sec"],
        "suggestions": chain["hold_suggestions"],
        "alternative": ("holdを足せない場合は、動きを1つ減らす／"
                        "同じ切れ目へ束ねて発見を分ける"
                        "（全体を遅くしない）"),
    } for chain in report["crowded_chains"]]


def motion_density_report(recipe: dict[str, Any],
                          starts: list[float] | None = None
                          ) -> dict[str, Any]:
    """主な動きの密度レポート（第11弾）。

    目安は「主な動きは1.5〜2.5秒に1つ、reveal→hold→revealで
    holdなしに3つ続けない、最後の15%は動きを減らす」。ここでは
    転換・章札・キーワード強調・注釈・名前札の入り切り時刻を
    主な動きとして数え、密度と最長間隔、終わり側の動き数を返す
    だけにする（警告にはしない。意味の切れ目が正で、密度は
    目安にすぎない既存ルール通り）。
    """
    if starts is None:
        starts, total = timeline_starts(recipe)
    else:
        _starts, total = timeline_starts(recipe)
    events: list[dict[str, Any]] = []
    settle = {"keyword_caption": 0.18, "lower_third": 0.35,
              "chapter_title": 0.35, "annotation": 0.45}
    for i, segment in enumerate(recipe.get("segments", [])):
        for j, overlay in enumerate(segment.get("overlays", [])):
            otype = str(overlay.get("type"))
            if otype not in settle:
                continue
            entrance = float(overlay.get("entrance", settle[otype]))
            start_at = starts[i] + float(overlay.get("start", 0))
            events.append({
                "kind": otype,
                "at": round(start_at + entrance, 4),
                "start_at": round(start_at, 4),
                "entrance_sec": round(entrance, 4),
                "segment_index": i, "overlay_index": j,
                "label": str(overlay.get("title") or overlay.get("name")
                             or overlay.get("text") or "")[:24],
                # キーワード強調は発話時刻が正で動かせない。
                "speech_locked": otype == "keyword_caption",
            })
        transition = segment.get("transition")
        if transition and i < len(recipe.get("segments", [])) - 1:
            tdur = float(transition.get("duration", 0.6))
            events.append({
                "kind": f"transition:{transition.get('type')}",
                "at": round(starts[i + 1] + tdur, 4),
                "start_at": round(starts[i + 1], 4),
                "entrance_sec": round(tdur, 4),
                "segment_index": i, "overlay_index": None,
                "label": str(transition.get("type")),
                "speech_locked": False,
            })
    events.sort(key=lambda e: e["at"])
    gaps = [round(b["at"] - a["at"], 4)
            for a, b in zip(events, events[1:])]
    tail_from = total * 0.85
    # 第12弾: 同じ意味の切れ目で重なる入り切り（章札＋転換＋
    # キャプション等、0.35秒以内）は1つの主な動きに束ねる。
    # 束ねた上で、主な動きが0.6秒未満の間隔で3つ続く所だけを
    # 「holdなしrevealの連鎖」として拾う。登場0.35秒前後なら
    # holdは入り切ってから次の登場が始まるまでの分しか無く、
    # 間隔0.6秒未満ではholdが0.25秒程度以下になる（目安は
    # hold >= 登場の1.2倍）。単発の短い間隔や密度そのものは
    # 警告にしない（意味の切れ目が正）。
    moves: list[dict[str, Any]] = []
    for event in events:
        if moves and event["at"] - moves[-1]["at"] <= 0.35:
            moves[-1]["at"] = event["at"]
            moves[-1]["kinds"].append(event["kind"])
            moves[-1]["events"].append(event)
        else:
            moves.append({"at": event["at"], "kinds": [event["kind"]],
                          "events": [event]})
    move_gaps = [round(b["at"] - a["at"], 4)
                 for a, b in zip(moves, moves[1:])]
    chains: list[dict[str, Any]] = []
    run_start = 0
    for i, gap in enumerate(move_gaps + [None]):
        if gap is not None and gap < 0.6:
            continue
        if i - run_start >= 2:  # 間隔2つ以上 = 主な動き3つ以上
            run = moves[run_start:i + 1]
            chains.append({
                "start": run[0]["at"], "end": run[-1]["at"],
                "move_count": len(run),
                "kinds": [k for move in run for k in move["kinds"]],
                "gaps_sec": move_gaps[run_start:i],
                "moves": run,
                "hold_suggestions": _hold_suggestions_for_chain(
                    run, move_gaps[run_start:i], run_start),
            })
        run_start = i + 1
    return {
        "total_duration": round(total, 4),
        "event_count": len(events),
        "events": events,
        "primary_moves": moves,
        "primary_move_count": len(moves),
        "seconds_per_event": (round(total / len(events), 3)
                              if events else None),
        "longest_gap_sec": max(gaps) if gaps else None,
        "shortest_gap_sec": min(gaps) if gaps else None,
        "shortest_primary_gap_sec": min(move_gaps) if move_gaps else None,
        "crowded_chains": chains,
        "tail_event_count": sum(1 for e in events if e["at"] >= tail_from),
        "advice": ("主な動きは1.5〜2.5秒に1つが目安。holdなしに"
                   "revealを3つ続けない。最後の15%は動きを減らす。"
                   "ただし意味の切れ目が正で、密度合わせに"
                   "動きを増やさない"),
    }


def motion_density_check(recipe: dict[str, Any],
                         starts: list[float] | None = None
                         ) -> list[str]:
    """holdなしrevealの連鎖だけを警告する（第12弾）。

    密度そのもの・単発の短い間隔・終わり側の動き数は警告に
    しない（意味の切れ目が正で、密度合わせに動きを増減させない）。
    警告するのは、同じ切れ目で束ねた主な動きが0.6秒未満の
    間隔で3つ以上続く所だけ。直し方は全体を遅くすることでは
    なく、発見を分けるか、どれか1つの前にholdを置くこと。
    """
    warnings = []
    for chain in motion_density_report(recipe, starts)["crowded_chains"]:
        best = chain["hold_suggestions"][0]
        warnings.append(
            f"主な動きが{chain['start']:.2f}〜{chain['end']:.2f}sに"
            f"{chain['move_count']}つ、holdなしで続いています"
            f"（間隔{chain['gaps_sec']}秒）。"
            "全体を遅くせず、発見を分けるか、"
            f"{best['before_at_sec']:.2f}sの動き"
            f"（{'/'.join(best['before_kinds'])}）の前に"
            f"約{best['suggested_hold_sec']:.2f}秒のhold"
            "（静止して読める時間）を置いてください"
            f"（{best['method']}）")
    return warnings


def recipe_check_report(recipe: dict[str, Any],
                        base_dir: str | Path = ".") -> dict[str, Any]:
    """レンダリングせずに既存の点検を全部回す再点検（第14弾）。

    hold候補を手で適用した後など、直したレシピがまだ警告を
    持っていないかを1コマンドで確かめるための入口。render_recipe が
    警告に集める点検（注釈・効果音・ビート・動き密度）に加え、
    文字オーバーレイの実配置（あふれ・顔・安全ゾーン）、章バーの
    置き方、エンドカードの全点検も回す。尺やstartは書き換えず、
    音も動きも増やさない。警告が無ければ ok=True。

    CLI: python3 -m reelkit.production recipe.json --check
    （警告があれば終了コード1。--report でJSONも残せる）
    """
    checked = validate_recipe(recipe, base_dir=base_dir)
    starts, total = timeline_starts(checked)
    output = checked["output"]
    size = (int(output["width"]), int(output["height"]))
    warnings: list[str] = []
    # 文字オーバーレイの実配置（描く前に分かるあふれ・顔・安全ゾーン）
    for segment in checked["segments"]:
        for overlay in segment.get("overlays", []):
            otype = overlay.get("type")
            if otype in ("box_caption", "slide_in_title",
                         "keyword_caption", "lower_third",
                         "chapter_title"):
                overlay_layout(size, overlay, warnings)
            elif otype == "progress_segments":
                warnings.extend(progress_plan_check(
                    overlay.get("_chapters") or overlay.get("chapters"),
                    total_duration=total))
    cues = sfx_cues_from_recipe(checked, starts)
    warnings.extend(annotation_plan_check(checked, starts))
    warnings.extend(sfx_plan_check(cues, total_duration=total))
    warnings.extend(transition_beat_check(checked, starts))
    warnings.extend(pop_beat_check(checked, starts))
    warnings.extend(motion_density_check(checked, starts))
    warnings.extend(end_card_plan_check(checked))
    # 同じバー・同じ警告がセグメントごとに重なる分は1回だけ出す
    warnings = list(dict.fromkeys(warnings))
    return {
        "ok": not warnings,
        "warning_count": len(warnings),
        "warnings": warnings,
        "total_duration": round(total, 4),
        "segment_count": len(checked["segments"]),
        "segment_starts": [round(v, 4) for v in starts],
        "sfx_cues": cues,
        "sfx_beat_report": sfx_beat_report(checked, starts),
        "motion_density": motion_density_report(checked, starts),
        "hold_suggestions": motion_hold_suggestions(checked, starts),
    }


def _warning_fingerprint(warning: Any) -> str:
    """警告文の安定した指紋（第15弾）。

    hold候補を適用すると時刻や秒数が変わり、同じ警告でも文面が
    変わる。数字を伏せて比べることで「直った」と「新たに出た」に
    誤って分けず、残っている警告として数える。
    """
    text = re.sub(r"[0-9]+(?:\.[0-9]+)?", "#", str(warning))
    return re.sub(r"\s+", " ", text).strip()


def recipe_check_diff(before: dict[str, Any],
                      after: dict[str, Any]) -> dict[str, Any]:
    """再点検レポート同士の差分（第15弾）。

    直す前の recipe_check_report（または --check --report のJSON）と
    直した後のレポートを比べ、警告を「直った（fixed）／残った
    （remaining）／新たに出た（new_regressions）」に分ける。
    同じ手順・同じ点検で前後を比べるのが前提で、警告の同一性は
    数字を伏せた指紋で見る（時刻がずれただけの警告を、直った＋
    新たに出た、と誤って数えない）。

    verified は「直した後が警告なしで、新たな警告も出ていない」
    時だけ True。警告が減っていても残っていれば verified には
    しない（直した所が通ったことと、全体が通ったことは別）。
    尺・効果音数・主な動き数・連鎖数の増減も添える。点検は検証で
    あって批評ではないので、最後はフレームを目で見る既存ルール通り。
    """
    def indexed(report: dict[str, Any]) -> dict[str, str]:
        out: dict[str, str] = {}
        for warning in report.get("warnings", []) or []:
            out.setdefault(_warning_fingerprint(warning), str(warning))
        return out

    before_map = indexed(before)
    after_map = indexed(after)
    fixed = [before_map[k] for k in before_map if k not in after_map]
    remaining = [after_map[k] for k in after_map if k in before_map]
    new = [after_map[k] for k in after_map if k not in before_map]

    def metric(report: dict[str, Any], *keys: str) -> Any:
        value: Any = report
        for key in keys:
            if not isinstance(value, dict):
                return None
            value = value.get(key)
        return value

    def delta(*keys: str) -> dict[str, Any] | None:
        b = metric(before, *keys)
        a = metric(after, *keys)
        if not (_is_number(b) and _is_number(a)):
            return None
        return {"before": b, "after": a, "delta": round(a - b, 4)}

    metrics = {
        "warning_count": {
            "before": len(before_map), "after": len(after_map),
            "delta": len(after_map) - len(before_map)},
        "total_duration": delta("total_duration"),
        "sfx_cue_count": {
            "before": len(before.get("sfx_cues", []) or []),
            "after": len(after.get("sfx_cues", []) or []),
            "delta": (len(after.get("sfx_cues", []) or [])
                      - len(before.get("sfx_cues", []) or []))},
        "primary_move_count": delta(
            "motion_density", "primary_move_count"),
        "crowded_chain_count": {
            "before": len(metric(before, "motion_density",
                                 "crowded_chains") or []),
            "after": len(metric(after, "motion_density",
                                "crowded_chains") or []),
            "delta": (len(metric(after, "motion_density",
                                 "crowded_chains") or [])
                      - len(metric(before, "motion_density",
                                   "crowded_chains") or []))},
        "hold_suggestion_count": {
            "before": len(before.get("hold_suggestions", []) or []),
            "after": len(after.get("hold_suggestions", []) or []),
            "delta": (len(after.get("hold_suggestions", []) or [])
                      - len(before.get("hold_suggestions", []) or []))},
    }
    verified = bool(after.get("ok")) and not new
    if verified and fixed:
        summary = (f"警告{len(before_map)}件がすべて直り、"
                   "新たな警告もありません")
    elif verified:
        summary = "警告は前後ともありません"
    elif new and fixed:
        summary = (f"{len(fixed)}件直りましたが、"
                   f"新たな警告が{len(new)}件出ています")
    elif new:
        summary = f"新たな警告が{len(new)}件出ています"
    elif fixed and remaining:
        summary = (f"{len(fixed)}件直り、{len(remaining)}件"
                   "残っています")
    elif remaining:
        summary = f"警告{len(remaining)}件が残っています"
    else:
        summary = "警告の変化はありません"
    return {
        "ok": verified,
        "verified": verified,
        "improved": bool(fixed) and len(after_map) < len(before_map)
        and not new,
        "summary": summary,
        "fixed": fixed,
        "remaining": remaining,
        "new_regressions": new,
        "fixed_count": len(fixed),
        "remaining_count": len(remaining),
        "new_regression_count": len(new),
        "metrics": metrics,
        "before_ok": bool(before.get("ok")),
        "after_ok": bool(after.get("ok")),
    }


def render_report_diff(before: dict[str, Any],
                       after: dict[str, Any]) -> dict[str, Any]:
    """レンダリング後report同士の差分（第16弾）。

    recipe_check_diff（警告の直った／残った／新たに出た）に、
    レンダリングでしか分からない実測の比較を足す。比べるのは
    想定尺・実測尺・尺の誤差（実測−想定）、解像度、映像／音声
    コーデック、音声ストリームの有無、サンプルレート、チャンネル数、
    セグメント数。直した所だけが変わり、他が触られていないかを
    確かめるためのもので、点数は作らない（第15弾と同じ判断）。

    measured_regressions は「直す前は無かった実測の壊れ」だけ:
    音声ストリームが消えた、実測尺が想定から0.15秒超ずれた
    （render_recipe の警告と同じ目安）、解像度が変わった。
    コーデックやサンプルレートの変化は changes に残すだけにする
    （意図した変更の可能性があり、壊れと断定しない）。
    verified は警告が無く新たな警告も無く、実測の壊れも無い時だけ。
    最後はフレームを目で見る既存ルール通りで、差分は検証であって
    批評ではない。
    """
    base = recipe_check_diff(before, after)

    def num(report: dict[str, Any], key: str) -> float | None:
        value = report.get(key)
        return float(value) if _is_number(value) else None

    def delta(key: str) -> dict[str, Any] | None:
        b, a = num(before, key), num(after, key)
        if b is None or a is None:
            return None
        return {"before": b, "after": a, "delta": round(a - b, 4)}

    def duration_error(report: dict[str, Any]) -> float | None:
        expected = num(report, "expected_duration")
        if expected is None:
            expected = num(report, "total_duration")
        actual = num(report, "actual_duration")
        if expected is None or actual is None:
            return None
        return round(actual - expected, 4)

    def audio_present(report: dict[str, Any]) -> bool | None:
        if "audio_codec" not in report:
            return None
        return bool(report.get("audio_codec"))

    def resolution(report: dict[str, Any]) -> list[Any] | None:
        if report.get("width") is None or report.get("height") is None:
            return None
        return [report.get("width"), report.get("height")]

    def segment_count(report: dict[str, Any]) -> int | None:
        if _is_number(report.get("segment_count")):
            return int(report["segment_count"])
        starts = report.get("segment_starts")
        return len(starts) if isinstance(starts, list) else None

    before_err, after_err = duration_error(before), duration_error(after)
    measured = {
        "expected_duration": delta("expected_duration"),
        "actual_duration": delta("actual_duration"),
        "duration_error_sec": (
            {"before": before_err, "after": after_err,
             "delta": round(after_err - before_err, 4)}
            if before_err is not None and after_err is not None else None),
        "width": delta("width"),
        "height": delta("height"),
        "audio_sample_rate": delta("audio_sample_rate"),
        "audio_channels": delta("audio_channels"),
        "segment_count": (
            {"before": segment_count(before),
             "after": segment_count(after),
             "delta": segment_count(after) - segment_count(before)}
            if segment_count(before) is not None
            and segment_count(after) is not None else None),
    }
    changes: dict[str, Any] = {}
    for key in ("video_codec", "audio_codec"):
        if before.get(key) != after.get(key):
            changes[key] = {"before": before.get(key),
                            "after": after.get(key)}
    if resolution(before) != resolution(after):
        changes["resolution"] = {"before": resolution(before),
                                 "after": resolution(after)}
    if audio_present(before) != audio_present(after):
        changes["audio_present"] = {"before": audio_present(before),
                                    "after": audio_present(after)}

    regressions: list[str] = []
    if audio_present(before) and audio_present(after) is False:
        regressions.append(
            "音声ストリームが消えています"
            "（無音でも明示的な音声トラックを敷く既存ルール）")
    if after_err is not None and abs(after_err) > 0.15 and not (
            before_err is not None and abs(before_err) > 0.15):
        regressions.append(
            f"実測尺が想定から{after_err:+.3f}秒ずれています"
            "（目安0.15秒以内）")
    if (resolution(before) is not None
            and resolution(after) is not None
            and resolution(before) != resolution(after)):
        regressions.append(
            f"解像度が{resolution(before)}から"
            f"{resolution(after)}へ変わっています")

    verified = bool(base["verified"]) and not regressions
    summary = base["summary"]
    if regressions:
        summary += "。実測の壊れ: " + "／".join(regressions)
    elif changes:
        summary += "。実測の変化（壊れとは限らない）: " + "、".join(
            sorted(changes))
    return {
        **base,
        "ok": verified,
        "verified": verified,
        "summary": summary,
        "measured": measured,
        "measured_changes": changes,
        "measured_regressions": regressions,
        "audio_present": {"before": audio_present(before),
                          "after": audio_present(after)},
        "resolution": {"before": resolution(before),
                       "after": resolution(after)},
    }


def frame_pixel_diff(frame_a: Any, frame_b: Any,
                     channel_tolerance: int = 12) -> dict[str, Any]:
    """2フレームの画差分（第17弾）。

    閾値は2つに分ける: channel_tolerance は「1画素がどれだけ
    違えば変わったと数えるか」（0〜255、既定12で符号化・
    アンチエイリアスの揺れを吸収する）、変わった画素の割合は
    呼び出し側が max_changed_ratio で判定する。1つの数字に
    混ぜると、全体の薄い色ずれと小さい配置ずれを区別できない。
    frame は PIL Image か配列（RGB/RGBA）を受ける。大きさが
    違う場合は小さい方へそろえ、その旨を resized に残す
    （解像度変化そのものは render_report_diff が見る）。
    変わった画素の外接矩形（正規化 bbox）も返し、どこが
    変わったかを目で確かめる手がかりにする。点数は作らない。
    """
    def to_rgb(frame: Any) -> np.ndarray:
        if isinstance(frame, Image.Image):
            return np.asarray(frame.convert("RGB"), dtype=np.int16)
        arr = np.asarray(frame)
        if arr.ndim == 3 and arr.shape[2] >= 3:
            arr = arr[:, :, :3]
        return arr.astype(np.int16)

    a, b = to_rgb(frame_a), to_rgb(frame_b)
    resized = a.shape != b.shape
    if resized:
        h = min(a.shape[0], b.shape[0])
        w = min(a.shape[1], b.shape[1])
        a, b = a[:h, :w], b[:h, :w]
    delta = np.abs(a - b)
    changed = delta.max(axis=2) > int(channel_tolerance)
    ratio = float(changed.mean()) if changed.size else 0.0
    bbox = None
    if changed.any():
        ys, xs = np.nonzero(changed)
        h, w = changed.shape
        bbox = [round(float(xs.min()) / w, 4),
                round(float(ys.min()) / h, 4),
                round(float(xs.max() + 1) / w, 4),
                round(float(ys.max() + 1) / h, 4)]
    return {
        "changed_ratio": round(ratio, 6),
        "mean_abs_diff": round(float(delta.mean()), 4)
        if delta.size else 0.0,
        "max_channel_diff": int(delta.max()) if delta.size else 0,
        "channel_tolerance": int(channel_tolerance),
        "bbox": bbox,
        "resized": resized,
    }


def _extract_frame(video_path: str | Path, when: float,
                   tmp: Path, index: int) -> Image.Image:
    frame_path = tmp / f"diff_frame_{index:03d}.png"
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-ss", str(max(0.0, when)),
        "-i", str(video_path), "-frames:v", "1",
        "-vf", "scale=360:640", str(frame_path),
    ], check=True)
    return Image.open(frame_path).convert("RGB")


def video_frame_diff(before_path: str | Path, after_path: str | Path,
                     times: list[float],
                     expected_windows: list[Any] | None = None,
                     channel_tolerance: int = 12,
                     max_changed_ratio: float = 0.002
                     ) -> dict[str, Any]:
    """申告した変更範囲の外で画が変わっていないか見る（第17弾）。

    直す前と直した後の動画から、意味のある時刻（登場の途中・
    入り切った後・静止・終わり。全部のフレームは見ない）で
    フレームを取り、frame_pixel_diff で比べる。意図した変更は
    expected_windows=[(開始, 終了), ...] で先に申告する。
    申告の外で changed_ratio が max_changed_ratio（既定0.2%）を
    超えた時刻が unexpected_changes で、verified はそれが無い
    時だけ True。申告したのに変わっていない窓は
    expected_but_unchanged に残す（直し忘れの手がかりだが、
    壊れとは断定しない）。符号化の揺れは channel_tolerance で
    吸収する。最後はフレームを目で見る既存ルール通りで、
    差分は検証であって批評ではない。
    """
    windows: list[tuple[float, float]] = []
    for window in expected_windows or []:
        start, end = float(window[0]), float(window[1])
        windows.append((min(start, end), max(start, end)))

    def in_window(when: float) -> bool:
        return any(start <= when <= end for start, end in windows)

    frames: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory(prefix="reelkit_framediff_") as tmp:
        tmp_path = Path(tmp)
        for index, when in enumerate(times):
            before = _extract_frame(before_path, float(when),
                                    tmp_path, index * 2)
            after = _extract_frame(after_path, float(when),
                                   tmp_path, index * 2 + 1)
            diff = frame_pixel_diff(
                before, after, channel_tolerance=channel_tolerance)
            changed = diff["changed_ratio"] > max_changed_ratio
            frames.append({
                "at": round(float(when), 4),
                **diff,
                "changed": changed,
                "expected": in_window(float(when)),
                "unexpected": changed and not in_window(float(when)),
            })
    unexpected = [f for f in frames if f["unexpected"]]
    unchanged_windows = [
        [start, end] for start, end in windows
        if not any(f["changed"] and start <= f["at"] <= end
                   for f in frames)]
    verified = not unexpected
    if unexpected:
        summary = ("申告した変更範囲の外で画が変わっています: "
                   + "、".join(f"{f['at']:.2f}s"
                               f"（{f['changed_ratio']:.1%}）"
                               for f in unexpected))
    elif unchanged_windows:
        summary = ("申告範囲の外の変化はありません。"
                   "ただし申告した窓で変化が見えません: "
                   + "、".join(f"{a:.2f}〜{b:.2f}s"
                               for a, b in unchanged_windows))
    else:
        summary = "申告した変更範囲の外で画の変化はありません"
    return {
        "ok": verified,
        "verified": verified,
        "summary": summary,
        "frames": frames,
        "unexpected_changes": unexpected,
        "expected_windows": [[a, b] for a, b in windows],
        "expected_but_unchanged": unchanged_windows,
        "channel_tolerance": int(channel_tolerance),
        "max_changed_ratio": float(max_changed_ratio),
    }


def _decode_audio_mono(path: str | Path,
                       sample_rate: int = 48000) -> np.ndarray:
    """動画／音声ファイルの音をモノラル float 配列で読む（第18弾）。

    音声ストリームが無い場合は空配列を返す（明示的な無音トラックが
    あるはずの既存ルールでは、空はそれ自体が所見になる）。
    """
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-vn",
         "-ac", "1", "-ar", str(sample_rate), "-f", "f32le", "-"],
        capture_output=True)
    if proc.returncode != 0 or not proc.stdout:
        return np.zeros(0, dtype=np.float32)
    return np.frombuffer(proc.stdout, dtype=np.float32).copy()


def _dbfs(value: float) -> float:
    return round(20.0 * math.log10(max(float(value), 1e-9)), 2)


# 第19弾: ラウドネス（LUFS）。RMS は周波数によらず同じ重みだが、
# 聞こえ方は高域で感度が高く低域で低い。BS.1770 の K重み付け
# （約1.7kHz以上の+4dB棚＋約38Hzのハイパス）を通してから
# 平均二乗を取り、-0.691 + 10log10(チャンネル重み付き和) で
# LUFS にする。統合ラウドネスは400msブロック（100ms刻み）に
# 絶対ゲート-70 LUFSと相対ゲート-10 LUをかける。モーメンタリは
# 400ms、短期は3秒の窓で、ゲートはかけない（EBU Tech 3341）。
_K_WEIGHTING_48K = (
    ((1.53512485958697, -2.69169618940638, 1.19839281085285),
     (1.0, -1.69065929318241, 0.73248077421585)),
    ((1.0, -2.0, 1.0), (1.0, -1.99004745483398, 0.99007225036621)),
)


def _decode_audio_stereo(path: str | Path,
                         sample_rate: int = 48000) -> np.ndarray:
    """音をステレオ float 配列 (n, 2) で読む（第19弾）。

    ラウドネスはチャンネルごとの平均二乗の和で決まるため、
    モノラル化すると同じ音でも約3 LU低く出る。読めない場合は
    空配列（明示的な無音トラックがあるはずなので所見になる）。
    """
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-vn",
         "-ac", "2", "-ar", str(sample_rate), "-f", "f32le", "-"],
        capture_output=True)
    if proc.returncode != 0 or not proc.stdout:
        return np.zeros((0, 2), dtype=np.float32)
    data = np.frombuffer(proc.stdout, dtype=np.float32)
    return data[:len(data) // 2 * 2].reshape(-1, 2).copy()


def _k_weighted(stereo: np.ndarray,
                sample_rate: int = 48000) -> np.ndarray:
    """K重み付けフィルタを通した信号を返す（FFTで周波数応答を掛ける）。"""
    if len(stereo) == 0:
        return stereo.astype(np.float64)
    n = len(stereo)
    freqs = np.fft.rfftfreq(n, d=1.0 / sample_rate)
    z1 = np.exp(-2j * math.pi * freqs / sample_rate)
    response = np.ones(len(freqs), dtype=complex)
    for b, a in _K_WEIGHTING_48K:
        response *= ((b[0] + b[1] * z1 + b[2] * z1 ** 2)
                     / (a[0] + a[1] * z1 + a[2] * z1 ** 2))
    out = np.empty((n, stereo.shape[1]), dtype=np.float64)
    for ch in range(stereo.shape[1]):
        spectrum = np.fft.rfft(stereo[:, ch].astype(np.float64))
        out[:, ch] = np.fft.irfft(spectrum * response, n=n)
    return out


def _lufs(mean_square_sum: float) -> float | None:
    if mean_square_sum <= 0:
        return None
    return round(-0.691 + 10.0 * math.log10(mean_square_sum), 2)


def _block_loudness(weighted: np.ndarray, sample_rate: int,
                    window_sec: float, hop_sec: float) -> list[float]:
    """窓ごとの平均二乗和（LUFS化前）を返す。"""
    size = max(1, int(round(window_sec * sample_rate)))
    hop = max(1, int(round(hop_sec * sample_rate)))
    if len(weighted) == 0:
        return []
    energy = np.sum(weighted ** 2, axis=1)
    csum = np.concatenate([[0.0], np.cumsum(energy)])
    starts = list(range(0, max(1, len(weighted) - size + 1), hop))
    if not starts:
        starts = [0]
    return [float(csum[min(len(weighted), st + size)] - csum[st])
            / min(size, len(weighted) - st) for st in starts]


def _oversampled_peak(stereo: np.ndarray, factor: int = 4) -> float:
    """4倍オーバーサンプリングでサンプル間のピークを推定する（第20弾）。

    BS.1770 Annex 2 の考え方（48kHzでは4倍）で、窓付き sinc の
    帯域制限補間を 1/4 サンプル刻みで評価する。端は補間の
    根拠が弱いので前後64サンプルの補間値は使わず、サンプル
    ピークそのもので見る。推定であり、4倍では高域で最大
    0.7dBほど低く読むことがあるため、-1 dBTP の余白と
    セットで見る。
    """
    if len(stereo) == 0:
        return 0.0
    half = 64
    m = np.arange(-half, half + 1)
    peak = float(np.max(np.abs(stereo)))
    for ch in range(stereo.shape[1]):
        x = stereo[:, ch].astype(np.float64)
        padded = np.pad(x, half, mode="reflect") if len(x) > half else x
        for j in range(1, factor):
            frac = j / factor
            kernel = np.sinc(m + frac) * np.blackman(len(m))
            kernel = kernel / kernel.sum()
            # FFT畳み込み（線形畳み込み、巻き込みなし）
            size = 1 << int(np.ceil(np.log2(
                len(padded) + len(kernel) - 1)))
            conv = np.fft.irfft(
                np.fft.rfft(padded, size)
                * np.fft.rfft(kernel, size), size)
            # conv[half + n] が x[n + frac] の推定値
            interp = conv[half + half:half + half + len(x)]
            if len(interp) > 2 * half:
                interp = interp[half:-half]
            if len(interp):
                peak = max(peak, float(np.max(np.abs(interp))))
    return peak


def _loudness_range(short_blocks_ms: list[float]) -> dict[str, Any]:
    """LRA（EBU Tech 3342、第20弾）: 短期ラウドネスの分布の幅。

    3秒窓の短期値を絶対ゲート-70 LUFS、相対ゲート-20 LU
    （統合の-10 LUとは違う）で絞り、95百分位−10百分位を取る。
    単発の大音量やフェードアウトに支配されないための百分位。
    """
    values = [(ms, _lufs(ms)) for ms in short_blocks_ms]
    gated = [(ms, v) for ms, v in values if v is not None and v > -70.0]
    if not gated:
        return {"lra_lu": None, "lra_low_lufs": None,
                "lra_high_lufs": None}
    provisional = _lufs(float(np.mean([ms for ms, _ in gated])))
    threshold = (provisional if provisional is not None else -70.0) - 20.0
    kept = [v for _, v in gated if v > threshold]
    if not kept:
        return {"lra_lu": None, "lra_low_lufs": None,
                "lra_high_lufs": None}
    low = float(np.percentile(kept, 10))
    high = float(np.percentile(kept, 95))
    return {"lra_lu": round(high - low, 2),
            "lra_low_lufs": round(low, 2),
            "lra_high_lufs": round(high, 2)}


def _loudness_summary(weighted: np.ndarray,
                      sample_rate: int,
                      stereo: np.ndarray | None = None) -> dict[str, Any]:
    blocks = _block_loudness(weighted, sample_rate, 0.4, 0.1)
    gated = [ms for ms in blocks
             if (_lufs(ms) is not None and _lufs(ms) > -70.0)]
    integrated = None
    if gated:
        provisional = float(np.mean(gated))
        rel = [ms for ms in gated
               if _lufs(ms) is not None
               and _lufs(ms) > (_lufs(provisional) or -70.0) - 10.0]
        integrated = _lufs(float(np.mean(rel))) if rel else None
    momentary = [_lufs(ms) for ms in blocks]
    short_blocks = _block_loudness(weighted, sample_rate, 3.0, 0.1)
    short = [_lufs(ms) for ms in short_blocks]
    summary: dict[str, Any] = {
        "integrated_lufs": integrated,
        "momentary_max_lufs": max(
            (v for v in momentary if v is not None), default=None),
        "short_term_max_lufs": max(
            (v for v in short if v is not None), default=None),
        **_loudness_range(short_blocks),
        # LRAは1分未満では短期値が少なく安定しない（EBU R 128）。
        # リール尺では参考値として明示し、点数にはしない。
        "lra_stable": bool(len(weighted) >= 60 * sample_rate),
    }
    if stereo is not None and len(stereo):
        sample_peak = float(np.max(np.abs(stereo)))
        true_peak = max(sample_peak, _oversampled_peak(stereo))
        true_peak_dbtp = (_dbfs(true_peak) if true_peak > 0 else None)
        summary.update({
            "sample_peak_dbfs": (_dbfs(sample_peak)
                                 if sample_peak > 0 else None),
            "true_peak_dbtp": true_peak_dbtp,
            "true_peak_oversampling": 4,
            "headroom_to_minus1_dbtp": (
                round(-1.0 - true_peak_dbtp, 2)
                if true_peak_dbtp is not None else None),
            "exceeds_minus1_dbtp": bool(
                true_peak_dbtp is not None and true_peak_dbtp > -1.0),
            # PLR: ピークが統合ラウドネスの何dB上か（天井の使い方）
            "peak_to_loudness_db": (
                round(true_peak_dbtp - integrated, 2)
                if true_peak_dbtp is not None
                and integrated is not None else None),
        })
    return summary


def loudness_report(path: str | Path,
                    sample_rate: int = 48000) -> dict[str, Any]:
    """ファイルのラウドネスを測る（第19弾）。

    統合（ゲート付き）・モーメンタリ最大（400ms）・短期最大
    （3秒）・LRA を LUFS/LU で、サンプルピークと
    トゥルーピーク（4倍オーバーサンプリング、第20弾）を
    dBFS/dBTP で返す。-14 LUFS 目安（normalize の既存
    ルール）との差も残す。音声が読めない場合は ok=False で、
    明示的な無音トラックがあるはずの既存ルールでは所見になる。
    点数は作らない。最後は耳で聞く既存ルール通り。
    """
    stereo = _decode_audio_stereo(path, sample_rate)
    if len(stereo) == 0:
        return {"ok": False, "summary": "音声ストリームが読めません",
                "integrated_lufs": None, "momentary_max_lufs": None,
                "short_term_max_lufs": None, "lra_lu": None,
                "true_peak_dbtp": None, "duration": 0.0}
    summary = _loudness_summary(_k_weighted(stereo, sample_rate),
                                sample_rate, stereo=stereo)
    integrated = summary["integrated_lufs"]
    return {
        "ok": True,
        "summary": (f"統合 {integrated} LUFS / "
                    f"トゥルーピーク {summary['true_peak_dbtp']} dBTP / "
                    f"LRA {summary['lra_lu']} LU"
                    if integrated is not None else "無音です"),
        **summary,
        "delta_from_minus14_lu": (round(integrated + 14.0, 2)
                                  if integrated is not None else None),
        "duration": round(len(stereo) / sample_rate, 4),
        "sample_rate": int(sample_rate),
    }


def audio_window_diff(before_path: str | Path, after_path: str | Path,
                      expected_windows: list[Any] | None = None,
                      window_sec: float = 0.25,
                      max_rms_delta_db: float = 1.0,
                      max_loudness_delta_lu: float = 1.0,
                      residual_floor_dbfs: float = -48.0,
                      sample_rate: int = 48000) -> dict[str, Any]:
    """申告した変更範囲の外で音が変わっていないか見る（第18弾）。

    video_frame_diff（第17弾）の音版。直す前と直した後の音を
    window_sec ごとの窓に分け、窓ごとに RMS（dBFS）・
    ラウドネス（LUFS、第19弾）と残差
    （サンプル同士の差の RMS、dBFS）を測る。全体の音量が同じでも
    時刻がずれた音は残差に出る。意図した変更は expected_windows
    で先に申告し、申告の外で RMS が max_rms_delta_db を超えて
    変わり、かつ残差が residual_floor_dbfs より大きい窓が
    unexpected_changes になる（2つの閾値を分けるのは画差分と
    同じ理由で、符号化の揺れと実際の変更を混ぜないため）。
    申告したのに変わっていない窓は expected_but_unchanged に
    残す。点数は作らない。最後は耳で聞く既存ルール通りで、
    差分は検証であって批評ではない。
    """
    windows: list[tuple[float, float]] = []
    for window in expected_windows or []:
        start, end = float(window[0]), float(window[1])
        windows.append((min(start, end), max(start, end)))

    before = _decode_audio_mono(before_path, sample_rate)
    after = _decode_audio_mono(after_path, sample_rate)
    # 第19弾: 窓ごとのラウドネス（K重み付け）も比べる。RMSが
    # 同じでも高域寄り・低域寄りの入れ替えは聞こえ方が変わる。
    stereo_before = _decode_audio_stereo(before_path, sample_rate)
    stereo_after = _decode_audio_stereo(after_path, sample_rate)
    weighted_before = _k_weighted(stereo_before, sample_rate)
    weighted_after = _k_weighted(stereo_after, sample_rate)
    duration = max(len(before), len(after)) / sample_rate
    size = max(1, int(round(window_sec * sample_rate)))
    rows: list[dict[str, Any]] = []
    for index in range(int(math.ceil(duration / window_sec)) if duration
                       else 0):
        start = index * window_sec
        end = start + window_sec
        a = before[index * size:(index + 1) * size]
        b = after[index * size:(index + 1) * size]
        n = max(len(a), len(b))
        a = np.pad(a, (0, n - len(a)))
        b = np.pad(b, (0, n - len(b)))
        rms_a = float(np.sqrt(np.mean(a ** 2))) if n else 0.0
        rms_b = float(np.sqrt(np.mean(b ** 2))) if n else 0.0
        residual = float(np.sqrt(np.mean((a - b) ** 2))) if n else 0.0
        delta_db = round(_dbfs(rms_b) - _dbfs(rms_a), 2) \
            if rms_a > 1e-9 and rms_b > 1e-9 else (
                0.0 if rms_a <= 1e-9 and rms_b <= 1e-9 else None)
        def window_lufs(weighted: np.ndarray) -> float | None:
            seg = weighted[index * size:(index + 1) * size]
            if len(seg) == 0:
                return None
            return _lufs(float(np.mean(np.sum(seg ** 2, axis=1))))
        lufs_a, lufs_b = window_lufs(weighted_before), \
            window_lufs(weighted_after)
        loudness_delta = (round(lufs_b - lufs_a, 2)
                          if lufs_a is not None and lufs_b is not None
                          else (0.0 if lufs_a is None and lufs_b is None
                                else None))
        changed = residual > 10 ** (residual_floor_dbfs / 20.0) and (
            delta_db is None or abs(delta_db) > max_rms_delta_db
            or loudness_delta is None
            or abs(loudness_delta) > max_loudness_delta_lu)
        expected = any(s < end and start < e for s, e in windows)
        rows.append({
            "start": round(start, 4), "end": round(end, 4),
            "rms_before_dbfs": _dbfs(rms_a),
            "rms_after_dbfs": _dbfs(rms_b),
            "rms_delta_db": delta_db,
            "residual_dbfs": _dbfs(residual),
            "loudness_before_lufs": lufs_a,
            "loudness_after_lufs": lufs_b,
            "loudness_delta_lu": loudness_delta,
            "changed": bool(changed),
            "expected": bool(expected),
            "unexpected": bool(changed and not expected),
        })
    unexpected = [r for r in rows if r["unexpected"]]
    unchanged_windows = [
        [s, e] for s, e in windows
        if not any(r["changed"] and r["start"] < e and s < r["end"]
                   for r in rows)]
    verified = not unexpected and len(before) > 0 and len(after) > 0
    if not len(before) or not len(after):
        summary = ("音声ストリームが読めません"
                   f"（before {len(before)} samples / "
                   f"after {len(after)} samples）")
    elif unexpected:
        summary = ("申告した変更範囲の外で音が変わっています: "
                   + "、".join(
                       f"{r['start']:.2f}〜{r['end']:.2f}s"
                       f"（残差{r['residual_dbfs']:.1f}dBFS）"
                       for r in unexpected))
    elif unchanged_windows:
        summary = ("申告範囲の外の音の変化はありません。"
                   "ただし申告した窓で変化が見えません: "
                   + "、".join(f"{a:.2f}〜{b:.2f}s"
                               for a, b in unchanged_windows))
    else:
        summary = "申告した変更範囲の外で音の変化はありません"
    return {
        "ok": verified,
        "verified": verified,
        "summary": summary,
        "windows": rows,
        "unexpected_changes": unexpected,
        "expected_windows": [[a, b] for a, b in windows],
        "expected_but_unchanged": unchanged_windows,
        "window_sec": float(window_sec),
        "max_rms_delta_db": float(max_rms_delta_db),
        "max_loudness_delta_lu": float(max_loudness_delta_lu),
        "loudness_before": _loudness_summary(
            weighted_before, sample_rate, stereo=stereo_before),
        "loudness_after": _loudness_summary(
            weighted_after, sample_rate, stereo=stereo_after),
        "residual_floor_dbfs": float(residual_floor_dbfs),
        "duration_before": round(len(before) / sample_rate, 4),
        "duration_after": round(len(after) / sample_rate, 4),
    }


def end_card_plan_check(recipe: dict[str, Any]) -> list[str]:
    """エンドカードの置き方の点検（第6弾）。警告文のリストを返す。

    終わりの仕事は1つ（ループ／フォロー誘導／次回予告を全部やらない）。
    loop するエンドカードに暗転や CTA 上昇を重ねると、継ぎ目と
    仕事の両方が壊れる。CTA を置く場合は既存ルール通り5秒・
    暗転1回・不透明度92%で、ループとは別に設計する。
    既定は static のまま（第6弾でも変えていない）。loop に寄せたい
    レシピは segment の style="loop" か top-level の
    end_card_style="loop" を明示する。影響範囲は明示したレシピだけ。
    """
    warnings = []
    segments = recipe.get("segments", [])
    ends = [(i, seg) for i, seg in enumerate(segments)
            if seg.get("type") in ("end_card", "loop_end_card")]
    if len(ends) > 1:
        warnings.append(f"エンドカードが{len(ends)}枚あります"
                        "（終わりの仕事は1つに絞る）")
    for i, seg in ends:
        style = seg.get("_end_style") or (
            "loop" if seg.get("type") == "loop_end_card"
            else recipe.get("end_card_style", "static"))
        if i != len(segments) - 1:
            warnings.append("エンドカードが最後のセグメントではありません")
        # ロゴとハンドルは毎回読む文字ではないので、一言の読書目安で見る
        hold = reading_hold_seconds(str(seg.get("subtitle", "")))
        if float(seg.get("duration", 0)) < hold:
            warnings.append(
                f"エンドカードの尺{float(seg['duration']):.1f}秒が"
                f"読書目安{hold:.1f}秒より短いです")
        if style == "loop":
            if float(seg.get("fade_out_black", 0)) > 0 or \
                    float(seg.get("fade_in_black", 0)) > 0:
                warnings.append("loopするエンドカードに暗転が入っています"
                                "（継ぎ目で跳ねる。暗転はCTA側の設計）")
            for overlay in seg.get("overlays", []):
                if overlay.get("type") == "cta_rise":
                    warnings.append(
                        "loopするエンドカードにCTA上昇が重なっています"
                        "（終わりの仕事は1つ。CTAは5秒・暗転1回で別設計）")
    return warnings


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



# ---- 実配置レイアウト（第6弾: 注釈の対象を実配置から取る） ----

def _text_layout(size, otype, lines, font, line_h, line_x, text_y,
                 box_rect=None):
    """描いた文字の実配置を返す。矩形はピクセル [x0,y0,x1,y1]。

    lines ごとに実測幅で矩形を持ち、text はその和集合、box は
    box_caption の箱（slide_in_title では text と同じ）。
    _font は部分文字列の幅を測るための内部用。
    """
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    entries = []
    for i, line in enumerate(lines):
        lw = probe.textlength(line, font=font) if line else 0.0
        lx = float(line_x(lw))
        ly = float(text_y + i * line_h)
        entries.append({"text": line,
                        "rect": [lx, ly, lx + lw, ly + font.size * 1.08]})
    nonempty = [e["rect"] for e in entries if e["text"]]
    if nonempty:
        text_rect = [min(r[0] for r in nonempty), min(r[1] for r in nonempty),
                     max(r[2] for r in nonempty), max(r[3] for r in nonempty)]
    else:
        text_rect = [0.0, float(text_y), 0.0, float(text_y)]
    return {"type": otype, "size": tuple(size),
            "box": [float(v) for v in (box_rect or text_rect)],
            "text": text_rect, "lines": entries, "_font": font}


def overlay_layout(size: tuple[int, int], overlay: dict[str, Any],
                   warnings: list[str] | None = None) -> dict[str, Any]:
    """文字オーバーレイの実配置（公開用、内部キーを除く）。

    注釈の対象矩形を手で書かず、実際に描かれる位置から取るための入口。
    矩形はピクセル。annotation_target_from_layout で正規化へ直す。
    """
    warnings = warnings if warnings is not None else []
    otype = overlay.get("type")
    if otype == "box_caption":
        _layer, layout = box_caption_layout(size, overlay, warnings)
    elif otype == "slide_in_title":
        _layer, layout = slide_title_layout(size, overlay, warnings)
    elif otype == "keyword_caption":
        _layer, layout = keyword_caption_layout(size, overlay, warnings)
    elif otype == "lower_third":
        _layer, layout = lower_third_layout(size, overlay, warnings)
    elif otype == "chapter_title":
        _layer, layout = chapter_title_layout(size, overlay, warnings)
    elif otype == "rainbow_lyric":
        _layer, layout = rainbow_lyric_layout(size, overlay, warnings)
    elif otype == "hatch_frame":
        _layer, layout = hatch_frame_layout(size, overlay, warnings)
    else:
        raise RecipeError("実配置を取れるのは box_caption / "
                          "slide_in_title / keyword_caption / "
                          "lower_third / chapter_title / "
                          f"rainbow_lyric / hatch_frame です: {otype!r}")
    return {k: v for k, v in layout.items() if not k.startswith("_")}


def annotation_target_from_layout(layout: dict[str, Any],
                                  size: tuple[int, int],
                                  part: str = "text",
                                  text: str | None = None,
                                  line: int | None = None,
                                  pad: float = 0.0,
                                  occurrence: int = 0) -> list[float]:
    """実配置から注釈の対象矩形（正規化 [x0,y0,x1,y1]）を作る。

    part: "text"（文字全体）/ "box"（箱全体）/ "line"（line 番目の行）/
    "keyword"（keyword_caption のキーワード、occurrence 番目）。
    text を渡すと、その部分文字列だけの矩形になる（キーワードを丸で
    囲む・下線を引く用）。折り返しで割れた場合は断片の和集合。
    pad はピクセル単位の余白。対象は静止した文字なので、マークが
    置いていかれる心配がない（動く対象への追跡は見送りのまま）。
    """
    width, height = size
    token_rect = None
    if layout.get("tokens") and (part == "keyword" or text):
        if part == "keyword" and not text:
            matches = [t for t in layout["tokens"] if t.get("keyword")]
        else:
            matches = [t for t in layout["tokens"] if text in t["text"]]
        if matches:
            try:
                token = matches[int(occurrence)]
            except IndexError:
                raise RecipeError(
                    f"target_occurrence {occurrence} が対象"
                    f"{len(matches)}件の範囲外です") from None
            if part == "keyword" and not text:
                token_rect = list(token["rect"])
            elif token["text"] == text:
                token_rect = list(token["rect"])
            elif layout.get("_font") is not None:
                probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
                font = layout["_font"]
                pos = token["text"].find(text)
                x0 = token["rect"][0] + probe.textlength(
                    token["text"][:pos], font=font)
                x1 = x0 + probe.textlength(text, font=font)
                token_rect = [x0, token["rect"][1], x1, token["rect"][3]]
        elif part == "keyword":
            raise RecipeError("対象オーバーレイにキーワードがありません")
    if token_rect is not None:
        rect = token_rect
    elif text:
        font = layout.get("_font")
        probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
        if font is None:
            raise RecipeError("部分文字列の対象には内部レイアウトが"
                              "必要です（レシピの target_text を使う）")
        # 折り返しでキーワードが割れても、断片の和集合を対象にする。
        joined = "".join(e["text"] for e in layout["lines"])
        pos = joined.find(text)
        if pos < 0:
            raise RecipeError(
                f"target_text {text!r} が対象オーバーレイの文字に"
                "見つかりません")
        rects, cursor = [], 0
        for entry in layout["lines"]:
            start, end = cursor, cursor + len(entry["text"])
            lo, hi = max(pos, start), min(pos + len(text), end)
            if lo < hi:
                x0 = entry["rect"][0] + probe.textlength(
                    entry["text"][:lo - start], font=font)
                x1 = x0 + probe.textlength(
                    entry["text"][lo - start:hi - start], font=font)
                rects.append([x0, entry["rect"][1], x1, entry["rect"][3]])
            cursor = end
        rect = [min(r[0] for r in rects), min(r[1] for r in rects),
                max(r[2] for r in rects), max(r[3] for r in rects)]
    elif part == "box":
        rect = list(layout["box"])
    elif part == "line":
        idx = -1 if line is None else int(line)
        try:
            rect = list(layout["lines"][idx]["rect"])
        except IndexError:
            raise RecipeError(
                f"target_line {line} が行数{len(layout['lines'])}の"
                "範囲外です") from None
    elif part == "text":
        rect = list(layout["text"])
    elif part == "keyword":
        raise RecipeError("keyword の対象には keyword_caption の"
                          "実配置が必要です")
    else:
        raise RecipeError(f"target_part が不正です: {part!r}")
    rect = [rect[0] - pad, rect[1] - pad, rect[2] + pad, rect[3] + pad]
    return [max(0.0, rect[0] / width), max(0.0, rect[1] / height),
            min(1.0, rect[2] / width), min(1.0, rect[3] / height)]


# ---- P0オーバーレイ ----

def box_caption_layout(size: tuple[int, int], overlay: dict[str, Any],
                       warnings: list[str]) -> tuple[Image.Image, dict[str, Any]]:
    """白ボックス＋日本語テロップの静止レイヤー。

    既定の anchor="safe_caption" は Reels 安全ゾーン（上14%・下35%・
    左右各6%を空ける）の内側、中心が画面上から約62.5%の位置に置く
    （第3弾）。overlay["face_box"]（正規化、face_guard の検出結果）が
    あれば顔ガードと両方満たす位置へずらす。行数は既定で最大2行までを
    目安とし、超えたら警告する（文を分ける）。anchor に lower / upper /
    center を明示すれば従来配置になるが、安全ゾーン外・顔重なりは警告する。
    """
    width, height = size
    anchor = overlay.get("anchor", "safe_caption")
    safe = anchor == "safe_caption" or bool(overlay.get("safe_zone"))
    box_w = int(overlay.get("box_width", min(width - 80, 560)))
    if safe:
        box_w = min(box_w, int(width * 0.88))
    box_x = int(overlay.get("x", 40 if anchor == "lower" else (width - box_w) // 2))
    max_text_w = box_w - 48
    font, lines, fits = fit_text_block(
        str(overlay["text"]), overlay.get("font", JP_SANS_BOLD),
        max_text_w, float(overlay.get("max_height", 190)),
        int(overlay.get("font_size", 52)), int(overlay.get("min_font_size", 30)),
    )
    if not fits:
        warnings.append(f"box_captionの文字が収まりません: {overlay['text']!r}")
    max_lines = int(overlay.get("max_lines", 2 if safe else 99))
    if len(lines) > max_lines:
        warnings.append(
            f"box_captionが{len(lines)}行で目安{max_lines}行を超えています"
            f"（文を分ける）: {overlay['text']!r}")
    line_h = font.size * 1.18
    box_h = int(line_h * len(lines) + 36)
    if "y" in overlay:
        box_y = int(overlay["y"])
    elif safe:
        try:
            box_x, box_y, _rect = caption_safe_placement(
                size, box_w, box_h, face_box=overlay.get("face_box"),
                center_ratio=float(overlay.get("center_ratio", 0.625)))
        except ValueError as exc:
            warnings.append(f"box_captionの安全配置ができません: {exc}")
            box_y = int(height * 0.625) - box_h // 2
    elif anchor == "upper":
        box_y = int(height * 0.12)
    elif anchor == "center":
        box_y = (height - box_h) // 2
    else:
        box_y = int(height * 0.76) - box_h // 2
    rect = (box_x, box_y, box_x + box_w, box_y + box_h)
    if overlay.get("face_box") is not None and overlaps_face(
            rect, overlay["face_box"], size):
        warnings.append(f"box_captionが顔範囲と重なっています: {overlay['text']!r}")
    if safe and not (rect[0] >= width * 0.06 and rect[1] >= height * 0.14
                     and rect[2] <= width * 0.94 and rect[3] <= height * 0.65):
        warnings.append(
            f"box_captionがReels安全ゾーン外です: {overlay['text']!r}")
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    bg = parse_color(overlay.get("box_color"), WHITE)
    fg = parse_color(overlay.get("text_color"), NAVY)
    draw.rounded_rectangle([box_x, box_y, box_x + box_w, box_y + box_h],
                           radius=int(overlay.get("radius", 14)), fill=bg)
    text_h = line_h * len(lines)
    text_y = box_y + (box_h - text_h) / 2 - font.size * 0.08
    _draw_lines(draw, lines, font, box_x + box_w / 2, text_y, fg)
    layout = _text_layout(size, "box_caption", lines, font, line_h,
                          lambda lw: box_x + (box_w - lw) / 2, text_y,
                          box_rect=rect)
    return layer, layout


def box_caption_layer(size: tuple[int, int], overlay: dict[str, Any],
                      warnings: list[str]) -> Image.Image:
    return box_caption_layout(size, overlay, warnings)[0]


def slide_title_layout(size: tuple[int, int], overlay: dict[str, Any],
                       warnings: list[str]) -> tuple[Image.Image, dict[str, Any]]:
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
    layout = _text_layout(
        size, "slide_in_title", lines, font, line_h,
        (lambda lw: x - lw / 2) if align == "center" else (lambda lw: x), y)
    return layer, layout


def slide_title_layer(size: tuple[int, int], overlay: dict[str, Any],
                      warnings: list[str]) -> Image.Image:
    return slide_title_layout(size, overlay, warnings)[0]



def _keyword_tokens_for_overlay(overlay: dict[str, Any]) -> list[dict[str, Any]]:
    if overlay.get("_tokens"):
        return [dict(t) for t in overlay["_tokens"]]
    keywords = overlay.get("keywords", [])
    duration = float(overlay.get("duration", 3.0))
    speech_start = float(overlay.get("speech_start", 0.2))
    speech = float(overlay.get(
        "speech_duration", max(0.1, duration - speech_start - 0.35)))
    if overlay.get("narration_scene") is not None:
        return caption_tokens_from_narration_scene(
            overlay["narration_scene"], keywords=keywords)
    if overlay.get("tokens") is not None:
        return normalize_caption_tokens(
            overlay["tokens"], start=speech_start,
            speech_duration=speech, keywords=keywords)
    return normalize_caption_tokens(
        split_caption_tokens(str(overlay.get("text", "")),
                             keywords=keywords),
        start=speech_start, speech_duration=speech, keywords=keywords)


def keyword_caption_layout(size: tuple[int, int], overlay: dict[str, Any],
                           warnings: list[str]):
    """keyword_caption の透明レイヤー束と実配置（第7弾）。

    言葉ごとに透明レイヤー（通常／強調／薄色）を持ち、apply_overlay が
    発話時刻に合わせて状態を切り替える。配置は Reels 安全ゾーン内・
    中心約62.5%で、face_box があれば顔ガードと両立させる。
    layout["tokens"] に言葉ごとの矩形・at・dur・keyword が入るので、
    注釈の target_from からキーワード位置をそのまま指せる。
    """
    width, height = size
    tokens = _keyword_tokens_for_overlay(overlay)
    warnings.extend(caption_emphasis_check(tokens))
    max_lines = int(overlay.get("max_lines", 2))
    font_size = int(overlay.get(
        "line_size", overlay.get(
            "font_size", max(24, round(58 * width / 720)))))
    min_size = int(overlay.get(
        "min_font_size", max(18, round(30 * width / 720))))
    pad_x = max(18.0, width * 0.035)
    pad_y = max(12.0, height * 0.014)
    max_content_w = width * 0.88 - pad_x * 2
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    while True:
        font = _font(overlay.get("font", JP_SANS_BOLD), font_size)
        widths = [probe.textlength(t["text"], font=font) for t in tokens]
        lines_idx: list[list[int]] = []
        current: list[int] = []
        current_w = 0.0
        for idx, token_w in enumerate(widths):
            if current and current_w + token_w > max_content_w:
                lines_idx.append(current)
                current, current_w = [], 0.0
            current.append(idx)
            current_w += token_w
        if current:
            lines_idx.append(current)
        if len(lines_idx) <= max_lines or font_size <= min_size:
            break
        font_size = max(min_size, int(font_size * 0.88))
    if len(lines_idx) > max_lines:
        warnings.append(
            f"keyword_captionが{len(lines_idx)}行で目安{max_lines}行を"
            "超えています（文を分ける）")
    line_h = font.size * 1.32
    content_w = max(sum(widths[i] for i in line) for line in lines_idx)
    box_w = min(width * 0.88, content_w + pad_x * 2)
    box_h = line_h * len(lines_idx) + pad_y * 2
    if "x" in overlay or "y" in overlay:
        box_x = float(overlay.get("x", (width - box_w) / 2))
        box_y = float(overlay.get("y", height * 0.625 - box_h / 2))
    else:
        try:
            box_x, box_y, _rect = caption_safe_placement(
                size, box_w, box_h, face_box=overlay.get("face_box"),
                center_ratio=float(overlay.get("center_ratio", 0.625)))
        except ValueError as exc:
            warnings.append(f"keyword_captionの安全配置ができません: {exc}")
            box_x, box_y = (width - box_w) / 2, height * 0.625 - box_h / 2
    box_rect = [float(box_x), float(box_y),
                float(box_x + box_w), float(box_y + box_h)]
    if overlay.get("face_box") is not None and overlaps_face(
            tuple(box_rect), overlay["face_box"], size):
        warnings.append("keyword_captionが顔範囲と重なっています")
    if not (box_rect[0] >= width * 0.06 and box_rect[1] >= height * 0.14
            and box_rect[2] <= width * 0.94
            and box_rect[3] <= height * 0.65 + 1):
        warnings.append("keyword_captionがReels安全ゾーン外です")

    panel = Image.new("RGBA", size, (0, 0, 0, 0))
    if overlay.get("panel", True):
        panel_color = parse_color(overlay.get("box_color"), (22, 33, 62, 218))
        ImageDraw.Draw(panel).rounded_rectangle(
            box_rect, radius=int(overlay.get("radius", 18)), fill=panel_color)
    colors = {
        "ink": parse_color(overlay.get("text_color"), WHITE),
        "accent": parse_color(overlay.get("accent_color"),
                              (240, 116, 36, 255)),
        "dim": parse_color(overlay.get("dim_color"), (168, 176, 200, 255)),
    }
    token_entries = []
    token_layers = []
    line_entries = []
    for row, line in enumerate(lines_idx):
        line_w = sum(widths[i] for i in line)
        x = box_x + (box_w - line_w) / 2
        y = box_y + pad_y + row * line_h
        line_rects = []
        for idx in line:
            token = tokens[idx]
            rect = [float(x), float(y), float(x + widths[idx]),
                    float(y + font.size * 1.08)]
            entry = {"text": token["text"],
                     "keyword": bool(token.get("keyword")),
                     "at": float(token.get("at", 0)),
                     "dur": float(token.get("dur", 0)),
                     "rect": rect, "line": row}
            token_entries.append((idx, entry))
            variants = {}
            for variant, color in colors.items():
                layer = Image.new("RGBA", size, (0, 0, 0, 0))
                ImageDraw.Draw(layer).text(
                    (x, y - font.size * 0.04), token["text"],
                    font=font, fill=color)
                variants[variant] = layer
            token_layers.append((idx, variants))
            line_rects.append(rect)
            x += widths[idx]
        line_entries.append({
            "text": "".join(tokens[i]["text"] for i in line),
            "rect": [min(r[0] for r in line_rects),
                     min(r[1] for r in line_rects),
                     max(r[2] for r in line_rects),
                     max(r[3] for r in line_rects)],
        })
    token_entries = [entry for _idx, entry in sorted(token_entries)]
    token_layers = [variants for _idx, variants in sorted(token_layers)]
    text_rect = [min(e["rect"][0] for e in token_entries),
                 min(e["rect"][1] for e in token_entries),
                 max(e["rect"][2] for e in token_entries),
                 max(e["rect"][3] for e in token_entries)]
    layout = {"type": "keyword_caption", "size": tuple(size),
              "box": box_rect, "text": text_rect, "lines": line_entries,
              "tokens": token_entries, "_font": font}
    bundle = {"panel": panel, "tokens": token_layers, "layout": layout,
              "accent": colors["accent"]}
    return bundle, layout


def rainbow_lyric_layout(size: tuple[int, int], overlay: dict[str, Any],
                         warnings: list[str]):
    """rainbow_lyric の実配置と描画用束（2026-12-22正式型）。

    1語ずつ左から増える虹色グラデーションの1行。箱は持たず、傾きと
    影で写真の上でも読めるようにする。行が安全ゾーン幅を超えたら
    左へスクロールして最新語を見せる（単体関数と同じ挙動）。
    配置は安全ゾーン内・上寄り（position="bottom" で下寄り）で、
    face_box があれば顔ガードと両立する位置を探す。
    """
    width, height = size
    words = [str(w) for w in overlay.get("words")
             or str(overlay.get("text", "")).split()]
    font_size = int(overlay.get(
        "font_size", max(28, round(64 * width / 720))))
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    # 短いフレーズはスクロールさせず、まず文字を縮めて1行に収める
    # （下限40px相当）。それでも収まらない長い行だけスクロールする。
    min_size = int(overlay.get("min_font_size", max(20, round(40 * width / 720))))
    while True:
        font = _font(overlay.get("font", JP_SANS_BOLD), font_size)
        gap = font_size * 0.45
        widths = [probe.textlength(w, font=font) for w in words]
        total_w = sum(widths) + gap * max(0, len(words) - 1)
        if total_w <= width * 0.88 or font_size <= min_size:
            break
        font_size = max(min_size, int(font_size * 0.9))
    line_h = font_size * 1.25
    visible_w = min(total_w, width * 0.88)
    center_ratio = float(overlay.get(
        "center_ratio",
        0.60 if overlay.get("position", "top") == "bottom" else 0.24))
    if "x" in overlay or "y" in overlay:
        box_x = float(overlay.get("x", (width - visible_w) / 2))
        box_y = float(overlay.get("y", height * center_ratio - line_h / 2))
    else:
        try:
            box_x, box_y, _rect = caption_safe_placement(
                size, visible_w, line_h,
                face_box=overlay.get("face_box"),
                center_ratio=center_ratio)
        except ValueError as exc:
            warnings.append(f"rainbow_lyricの安全配置ができません: {exc}")
            box_x = (width - visible_w) / 2
            box_y = height * center_ratio - line_h / 2
    box_rect = [float(box_x), float(box_y),
                float(box_x + visible_w), float(box_y + line_h)]
    if overlay.get("face_box") is not None and overlaps_face(
            tuple(box_rect), overlay["face_box"], size):
        warnings.append("rainbow_lyricが顔範囲と重なっています")
    layout = {"type": "rainbow_lyric", "size": tuple(size),
              "box": box_rect, "text": list(box_rect),
              "lines": [{"text": " ".join(words), "rect": list(box_rect)}],
              "words": words, "_font": font}
    bundle = {"layout": layout, "words": words, "widths": widths,
              "gap": gap, "total_w": total_w, "font": font,
              "font_size": font_size}
    return bundle, layout


def _rainbow_strip(width: int, phase: float) -> np.ndarray:
    """左→右に虹色が流れる (width, 3) uint8。単体関数と同じ彩度・明度。"""
    import colorsys
    hues = (np.linspace(0, 1, width, endpoint=False) + phase) % 1.0
    rgb = np.empty((width, 3), dtype=np.uint8)
    for i, hue in enumerate(hues):
        r, g, b = colorsys.hsv_to_rgb(float(hue), 0.85, 0.95)
        rgb[i] = (int(r * 255), int(g * 255), int(b * 255))
    return rgb


def rainbow_lyric_layer(size: tuple[int, int], overlay: dict[str, Any],
                        bundle: dict[str, Any], t: float) -> Image.Image:
    """時刻 t（オーバーレイ内秒）の rainbow_lyric 透明レイヤー。"""
    width, height = size
    words = bundle["words"]
    interval = float(overlay.get(
        "word_interval", RAINBOW_LYRIC_DEFAULT_WORD_INTERVAL))
    shown = sum(1 for k in range(len(words)) if t >= k * interval)
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    if not shown:
        return layer
    font = bundle["font"]
    gap = bundle["gap"]
    widths = bundle["widths"]
    cum = []
    tot = 0.0
    for wd in widths:
        tot += wd + gap
        cum.append(tot - gap)
    line_w = cum[shown - 1]
    max_w = width * 0.88
    box = bundle["layout"]["box"]
    # 中央寄せ。はみ出したら左へスクロール（最新語を右端に残す）。
    # スクロールは語の登場に合わせて滑らかに寄せる。
    if line_w <= max_w:
        x0 = box[0] + (max_w - line_w) / 2 if bundle["total_w"] > max_w \
            else (width - line_w) / 2
    else:
        target = box[0] + max_w - line_w
        prev_w = cum[shown - 2] if shown >= 2 else line_w
        prev = box[0] + max_w - prev_w if prev_w > max_w else \
            (width - prev_w) / 2
        p = ease_out_cubic(clamp01((t - (shown - 1) * interval) / 0.3))
        x0 = prev + (target - prev) * p
    y = box[1]
    mask = Image.new("L", size, 0)
    dm = ImageDraw.Draw(mask)
    x = x0
    for k in range(shown):
        # 語ごとに短くフェードイン（登場の切れ目を見せる）
        a = int(255 * clamp01((t - k * interval) / 0.12))
        dm.text((x, y), words[k], font=font, fill=a)
        x += widths[k] + gap
    tilt = float(overlay.get("tilt", RAINBOW_LYRIC_DEFAULT_TILT))
    if tilt:
        mask = mask.rotate(
            tilt, center=(width // 2, int(y + bundle["font_size"] / 2)),
            resample=Image.BICUBIC)
    m = np.asarray(mask).astype(np.float32) / 255.0
    hue_period = float(overlay.get(
        "hue_period", RAINBOW_LYRIC_DEFAULT_HUE_PERIOD))
    strip = _rainbow_strip(width, t / hue_period)
    out = np.zeros((height, width, 4), dtype=np.uint8)
    out[..., :3] = strip[None, :, :]
    out[..., 3] = (m * 255).astype(np.uint8)
    colored = Image.fromarray(out, "RGBA")
    if overlay.get("shadow", True):
        shadow = Image.new("RGBA", size, (0, 0, 0, 0))
        sh = np.zeros((height, width, 4), dtype=np.uint8)
        sh[..., 3] = (m * 170).astype(np.uint8)
        shadow.alpha_composite(
            Image.fromarray(sh, "RGBA").filter(
                ImageFilter.GaussianBlur(3)), (2, 3))
        shadow.alpha_composite(colored)
        return shadow
    return colored


def _hatch_edge_accent(phase: float, edge_id: int) -> float:
    """枠の1辺のアクセント色量 (0.0-1.0)。単体関数の実測近似。

    phase は1周期の位相 (0-1)。前半はベース色、位相0.5でパッと
    アクセント色へ切り替わり、0.8から上→左→右→下の順に斜めに
    スイープしてベース色へ戻る（boosted._hatch_edge_yellow と同じ）。
    """
    if phase < 0.5:
        return 0.0
    if phase < 0.8:
        return 1.0
    fall_delay = (0.13, 0.08, 0.05, 0.0)  # 下・左・右・上
    return 1.0 - clamp01((phase - 0.8 - fall_delay[edge_id]) / 0.07)


def hatch_frame_layout(size: tuple[int, int], overlay: dict[str, Any],
                       warnings: list[str]):
    """hatch_frame の実配置と描画用束（2026-12-22正式型）。

    画面端の斜線（ハッチ）矩形枠が周期 period でベース色（既定白）↔
    アクセント色（既定黄）を繰り返す。文言は任意で、枠と逆相の色に
    なる（枠が白いとき黄、枠が黄色いとき白）。文言の配置は
    position（lower 既定 / upper / center）を優先し、face_box が
    あれば顔ガードと安全ゾーンの両方に収まる候補を下→上→中央の
    順に探す。どこにも収まらなければ文言なしで枠だけ描き、警告する
    （顔に文字を被せるより枠だけの方が安全）。枠自体は画面端なので
    通常は顔に被らないが、顔が端まで寄っていれば警告する。
    flash=false では枠はベース色のまま、文言はアクセント色で固定
    （元ネタ終盤の静止レイアウト）。
    """
    width, height = size
    scale = width / 720.0
    inset_x = float(overlay.get("inset_x", HATCH_DEFAULT_INSET_X)) * width
    inset_y = float(overlay.get("inset_y", HATCH_DEFAULT_INSET_Y)) * height
    line_period = float(overlay.get(
        "line_period", HATCH_DEFAULT_LINE_PERIOD)) * scale
    line_width = float(overlay.get(
        "line_width", HATCH_DEFAULT_LINE_WIDTH)) * scale
    yy, xx = np.mgrid[0:height, 0:width]
    lines = ((yy + xx) % max(line_period, 1.0)) < line_width
    band = np.zeros((height, width), dtype=bool)
    iy, ix = int(round(inset_y)), int(round(inset_x))
    band[:iy, :] = True
    band[height - iy:, :] = True
    band[iy:height - iy, :ix] = True
    band[iy:height - iy, width - ix:] = True
    edge = np.full((height, width), -1, dtype=np.int8)
    edge[:iy, :] = 3
    edge[height - iy:, :] = 0
    edge[iy:height - iy, :ix] = 1
    edge[iy:height - iy, width - ix:] = 2
    line_mask = lines & band
    face_box = overlay.get("face_box")
    if face_box is not None:
        ex0, ey0, ex1, ey1 = expand_box(
            tuple(float(v) for v in face_box))
        if ex0 * width < inset_x or ey0 * height < inset_y \
                or ex1 * width > width - inset_x \
                or ey1 * height > height - inset_y:
            warnings.append(
                "hatch_frameの枠が顔範囲にかかっています"
                "（inset_x / inset_y を小さくする）")
    text = str(overlay.get("text") or "").strip()
    sub_text = str(overlay.get("sub_text") or "").strip()
    text_mask = None
    shadow_mask = None
    text_rect = [float(inset_x), float(inset_y),
                 float(width - inset_x), float(height - inset_y)]
    line_entries: list[dict[str, Any]] = []
    chosen_position = None
    if text:
        max_text_w = min(width * 0.80, width - 2 * inset_x - 24 * scale)
        font, text_lines, fits = fit_text_block(
            text, overlay.get("font", JP_SANS_BOLD), max_text_w,
            height * 0.22,
            int(overlay.get("font_size", max(28, round(88 * scale)))),
            int(overlay.get("min_font_size", max(20, round(40 * scale)))),
            line_spacing=1.18)
        if not fits:
            warnings.append(
                f"hatch_frameの文字が収まりません: {text!r}")
        probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
        line_h = font.size * 1.18
        block_w = max(probe.textlength(ln, font=font)
                      for ln in text_lines)
        block_h = line_h * len(text_lines)
        sub_font = None
        sub_h = 0.0
        if sub_text:
            sub_font = _font(
                overlay.get("sub_font", JP_SANS_BOLD),
                int(overlay.get("sub_font_size",
                                max(18, round(44 * scale)))))
            while probe.textlength(sub_text, font=sub_font) > max_text_w \
                    and sub_font.size > max(14, round(24 * scale)):
                sub_font = _font(overlay.get("sub_font", JP_SANS_BOLD),
                                 sub_font.size - 2)
            block_w = max(block_w,
                          probe.textlength(sub_text, font=sub_font))
            sub_h = sub_font.size * 1.3
            block_h += sub_h
        if "x" in overlay or "y" in overlay:
            box_x = float(overlay.get("x", (width - block_w) / 2))
            box_y = float(overlay.get("y", height * 0.60 - block_h / 2))
            chosen_position = "explicit"
            if face_box is not None and overlaps_face(
                    (box_x, box_y, box_x + block_w, box_y + block_h),
                    face_box, size):
                warnings.append("hatch_frameの文言が顔範囲と重なっています")
        else:
            center_ratios = {"lower": 0.60, "upper": 0.24,
                             "center": 0.47}
            preferred = str(overlay.get("position", "lower"))
            order = [preferred] + [p for p in HATCH_FRAME_POSITIONS
                                   if p != preferred]
            box_x = box_y = None
            for candidate in order:
                try:
                    bx, by, _rect = caption_safe_placement(
                        size, block_w, block_h, face_box=face_box,
                        center_ratio=center_ratios[candidate])
                except ValueError:
                    continue
                box_x, box_y = float(bx), float(by)
                # caption_safe_placement は目標に近い順に安全ゾーン
                # 全体を探すので、実際に置けた中心位置で記録する
                # （下候補が顔回避で上へ逃げたら upper と記録）。
                center = (box_y + block_h / 2) / height
                chosen_position = ("lower" if center >= 0.5 else
                                   "upper" if center <= 0.38
                                   else "center")
                break
            if box_x is None:
                warnings.append(
                    "hatch_frameの文言を顔ガードと安全ゾーンの両方に"
                    "収める位置がないため、文言なしで枠だけ描画します"
                    f": {text!r}")
        if box_x is not None:
            mask = Image.new("L", size, 0)
            dm = ImageDraw.Draw(mask)
            for k, ln in enumerate(text_lines):
                lw = probe.textlength(ln, font=font)
                ly = box_y + k * line_h
                dm.text((box_x + (block_w - lw) / 2, ly), ln,
                        font=font, fill=255)
                line_entries.append({
                    "text": ln,
                    "rect": [box_x + (block_w - lw) / 2, ly,
                             box_x + (block_w + lw) / 2,
                             ly + font.size * 1.08]})
            if sub_text and sub_font is not None:
                sw = probe.textlength(sub_text, font=sub_font)
                sy = box_y + line_h * len(text_lines) \
                    + (sub_h - sub_font.size) / 2
                dm.text((box_x + (block_w - sw) / 2, sy), sub_text,
                        font=sub_font, fill=255)
                line_entries.append({
                    "text": sub_text,
                    "rect": [box_x + (block_w - sw) / 2, sy,
                             box_x + (block_w + sw) / 2,
                             sy + sub_font.size * 1.08]})
            text_mask = np.asarray(mask).astype(np.float32) / 255.0
            if overlay.get("shadow", True):
                shadow = Image.new("L", size, 0)
                shadow.paste(mask, (int(round(2 * scale)),
                                    int(round(3 * scale))))
                shadow_mask = np.asarray(
                    shadow.filter(ImageFilter.GaussianBlur(
                        max(1.0, 3 * scale)))).astype(np.float32) / 255.0
            rects = [e["rect"] for e in line_entries]
            text_rect = [min(r[0] for r in rects),
                         min(r[1] for r in rects),
                         max(r[2] for r in rects),
                         max(r[3] for r in rects)]
    layout = {"type": "hatch_frame", "size": tuple(size),
              "box": [0.0, 0.0, float(width), float(height)],
              "frame": [float(inset_x), float(inset_y),
                        float(width - inset_x), float(height - inset_y)],
              "text": text_rect, "lines": line_entries,
              "text_visible": text_mask is not None,
              "position": chosen_position}
    bundle = {"layout": layout, "line_mask": line_mask, "edge": edge,
              "text_mask": text_mask, "shadow_mask": shadow_mask}
    return bundle, layout


def hatch_frame_layer(size: tuple[int, int], overlay: dict[str, Any],
                      bundle: dict[str, Any], t: float) -> Image.Image:
    """時刻 t（オーバーレイ内秒）の hatch_frame 透明レイヤー。"""
    width, height = size
    accent = parse_color(overlay.get("color"), HATCH_DEFAULT_ACCENT)
    base = parse_color(overlay.get("base_color"), HATCH_DEFAULT_BASE)
    period = float(overlay.get("period", HATCH_DEFAULT_PERIOD))
    flash = bool(overlay.get("flash", True))
    phase = (t % period) / period if period > 0 else 0.0
    edge_amount = np.array(
        [_hatch_edge_accent(phase, e) if flash else 0.0
         for e in range(4)], dtype=np.float32)
    a_in = clamp01(t / 0.15)
    out = np.zeros((height, width, 4), dtype=np.float32)
    line_mask = bundle["line_mask"]
    if line_mask.any():
        amount = np.zeros((height, width), dtype=np.float32)
        edge = bundle["edge"]
        for e in range(4):
            amount[edge == e] = edge_amount[e]
        accent_mean = float(amount[line_mask].mean())
        for k in range(3):
            out[..., k] = np.where(
                line_mask,
                base[k] * (1.0 - amount) + accent[k] * amount,
                out[..., k])
        line_alpha = (base[3] * (1.0 - amount)
                      + accent[3] * amount) / 255.0
        out[..., 3] = np.where(line_mask, line_alpha * 255.0 * a_in,
                               out[..., 3])
    else:
        accent_mean = 0.0
    if bundle["text_mask"] is not None:
        # 文言は枠と逆相（枠がベース色のときアクセント色）。
        text_amount = 1.0 - accent_mean if flash else 1.0
        text_col = [base[k] * (1.0 - text_amount)
                    + accent[k] * text_amount for k in range(3)]
        text_alpha = (base[3] * (1.0 - text_amount)
                      + accent[3] * text_amount) / 255.0
        a_text = clamp01(t / 0.1)
        if bundle["shadow_mask"] is not None:
            sh = bundle["shadow_mask"] * 0.55 * a_text
            out[..., 3] = np.maximum(out[..., 3], sh * 255.0)
            # 影は黒。文字が乗る所は後段で上書きする。
            shadow_only = sh > (out[..., 3] / 255.0 - 1e-6)
            for k in range(3):
                out[..., k] = np.where(shadow_only, 0.0, out[..., k])
        m = bundle["text_mask"] * text_alpha * a_text
        for k in range(3):
            out[..., k] = np.where(m > 0, text_col[k], out[..., k])
        out[..., 3] = np.maximum(out[..., 3], m * 255.0)
    return Image.fromarray(
        np.clip(out, 0, 255).astype(np.uint8), "RGBA")


def lower_third_layout(size: tuple[int, int], overlay: dict[str, Any],
                       warnings: list[str]):
    """名前・肩書き／出典の札（lower_third）の静止レイヤーと実配置。

    左のアクセント帯＋名前＋補助行。配置は安全ゾーン下寄り・左寄せで、
    face_box があれば顔範囲を避ける位置を探す。名前は大きく、補助行は
    小さく。出典表示にも同じ札を使う（仕事は「誰／どこから」だけ）。
    """
    width, height = size
    name = str(overlay.get("name") or overlay.get("text") or "")
    sub = str(overlay.get("sub") or overlay.get("subtitle")
              or overlay.get("source") or "")
    if len(name) > 18:
        warnings.append(f"lower_thirdの名前が長いです（{name!r}）")
    if len(sub) > 28:
        warnings.append(f"lower_thirdの補助行が長いです（{sub!r}）")
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    max_text_w = width * 0.76
    name_font, name_lines, fits = fit_text_block(
        name, overlay.get("font", JP_SANS_BOLD), max_text_w, height * 0.12,
        int(overlay.get("font_size", max(24, round(54 * width / 720)))),
        int(overlay.get("min_font_size", max(18, round(30 * width / 720)))),
        line_spacing=1.16)
    if not fits or len(name_lines) > 1:
        warnings.append(f"lower_thirdの名前が1行に収まりません: {name!r}")
    sub_font = _font(
        overlay.get("sub_font", JP_SANS),
        int(overlay.get("sub_font_size", max(18, round(34 * width / 720)))))
    while sub and probe.textlength(sub, font=sub_font) > max_text_w \
            and sub_font.size > max(14, round(24 * width / 720)):
        sub_font = _font(overlay.get("sub_font", JP_SANS), sub_font.size - 2)
    if sub and probe.textlength(sub, font=sub_font) > max_text_w:
        warnings.append(f"lower_thirdの補助行が収まりません: {sub!r}")
    name_w = probe.textlength(name_lines[0], font=name_font) if name_lines else 0
    sub_w = probe.textlength(sub, font=sub_font) if sub else 0
    pad_x = max(20.0, width * 0.04)
    bar_w = max(7.0, width * 0.012)
    box_w = min(width * 0.88, max(name_w, sub_w) + pad_x * 2 + bar_w)
    name_h = name_font.size * 1.16
    sub_h = sub_font.size * 1.22 if sub else 0
    box_h = name_h + sub_h + max(24.0, height * 0.022)
    box_x = float(overlay.get("x", width * 0.06))
    preferred_y = height * 0.65 - box_h - height * 0.018
    box_y = float(overlay.get("y", preferred_y))
    if "y" not in overlay and overlay.get("face_box") is not None:
        candidates = [preferred_y]
        y = height * 0.14
        while y <= height * 0.65 - box_h:
            candidates.append(y)
            y += 4.0
        candidates.sort(key=lambda v: abs(v - preferred_y))
        for cand in candidates:
            rect = (box_x, cand, box_x + box_w, cand + box_h)
            if not overlaps_face(rect, overlay["face_box"], size):
                box_y = cand
                break
        else:
            warnings.append("lower_thirdを安全ゾーンと顔ガードの両方に"
                            "収める位置がありません")
    box_rect = [float(box_x), float(box_y),
                float(box_x + box_w), float(box_y + box_h)]
    if overlay.get("face_box") is not None and overlaps_face(
            tuple(box_rect), overlay["face_box"], size):
        warnings.append("lower_thirdが顔範囲と重なっています")
    if not (box_rect[0] >= width * 0.06 and box_rect[1] >= height * 0.14
            and box_rect[2] <= width * 0.94
            and box_rect[3] <= height * 0.65 + 1):
        warnings.append("lower_thirdがReels安全ゾーン外です")
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    draw.rounded_rectangle(
        box_rect, radius=int(overlay.get("radius", 14)),
        fill=parse_color(overlay.get("box_color"), (22, 33, 62, 224)))
    draw.rounded_rectangle(
        [box_x, box_y, box_x + bar_w, box_y + box_h],
        radius=bar_w / 2,
        fill=parse_color(overlay.get("accent_color"), (240, 116, 36, 255)))
    text_x = box_x + bar_w + pad_x
    name_y = box_y + (box_h - name_h - sub_h) / 2
    draw.text((text_x, name_y - name_font.size * 0.04), name_lines[0],
              font=name_font,
              fill=parse_color(overlay.get("text_color"), WHITE))
    lines = [name_lines[0]]
    if sub:
        draw.text((text_x, name_y + name_h - sub_font.size * 0.04), sub,
                  font=sub_font,
                  fill=parse_color(overlay.get("sub_color"),
                                   (198, 205, 224, 255)))
        lines.append(sub)
    layout = _text_layout(
        size, "lower_third", lines, name_font,
        name_h if not sub else (name_h + sub_h) / 2,
        lambda _lw: text_x, name_y, box_rect=box_rect)
    # 行ごとにフォントが違うので、実測矩形を上書きする。
    layout["lines"][0]["rect"] = [text_x, name_y, text_x + name_w,
                                  name_y + name_font.size * 1.08]
    if sub:
        layout["lines"][1]["rect"] = [
            text_x, name_y + name_h, text_x + sub_w,
            name_y + name_h + sub_font.size * 1.08]
    rects = [entry["rect"] for entry in layout["lines"]]
    layout["text"] = [min(r[0] for r in rects), min(r[1] for r in rects),
                      max(r[2] for r in rects), max(r[3] for r in rects)]
    return layer, layout


def chapter_title_layout(size: tuple[int, int], overlay: dict[str, Any],
                         warnings: list[str]):
    """章タイトル札の静止レイヤーと実配置（第8弾）。

    番号（01 / 03）＋章タイトル＋補助行。配置は安全ゾーン内・左寄せ、
    既定は画面上から約19%（章バーのラベル札と重ならない位置）。
    face_box があれば顔範囲を避ける位置を探す。バーと同じ番号・
    ラベルで出すと、バーと札が同じ話をする。
    """
    width, height = size
    title = str(overlay.get("title") or overlay.get("text") or "")
    sub = str(overlay.get("sub") or overlay.get("subtitle") or "")
    number = int(overlay.get("number", 1))
    total = int(overlay.get("total", 0))
    kicker = f"{number:02d} / {total:02d}" if total else f"{number:02d}"
    warnings.extend(chapter_title_check(
        title, sub, duration=float(overlay.get("duration", 0)) or None))
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    max_text_w = width * 0.76
    kicker_font = _font(
        overlay.get("kicker_font", JP_SANS_BOLD),
        int(overlay.get("kicker_font_size",
                        max(18, round(30 * width / 720)))))
    title_font, title_lines, fits = fit_text_block(
        title, overlay.get("font", JP_SANS_BOLD), max_text_w, height * 0.12,
        int(overlay.get("font_size", max(24, round(56 * width / 720)))),
        int(overlay.get("min_font_size", max(18, round(30 * width / 720)))),
        line_spacing=1.16)
    if not fits or len(title_lines) > 1:
        warnings.append(f"chapter_titleのタイトルが1行に収まりません: {title!r}")
    sub_font = _font(
        overlay.get("sub_font", JP_SANS),
        int(overlay.get("sub_font_size", max(18, round(32 * width / 720)))))
    while sub and probe.textlength(sub, font=sub_font) > max_text_w \
            and sub_font.size > max(14, round(24 * width / 720)):
        sub_font = _font(overlay.get("sub_font", JP_SANS), sub_font.size - 2)
    if sub and probe.textlength(sub, font=sub_font) > max_text_w:
        warnings.append(f"chapter_titleの補助行が収まりません: {sub!r}")
    widths = [probe.textlength(kicker, font=kicker_font),
              probe.textlength(title_lines[0], font=title_font)
              if title_lines else 0]
    if sub:
        widths.append(probe.textlength(sub, font=sub_font))
    pad_x = max(20.0, width * 0.04)
    bar_w = max(7.0, width * 0.012)
    box_w = min(width * 0.88, max(widths) + pad_x * 2 + bar_w)
    kicker_h = kicker_font.size * 1.18
    title_h = title_font.size * 1.16
    sub_h = sub_font.size * 1.22 if sub else 0
    box_h = kicker_h + title_h + sub_h + max(26.0, height * 0.024)
    box_x = float(overlay.get("x", width * 0.06))
    preferred_y = height * float(overlay.get("y_ratio", 0.19))
    box_y = float(overlay.get("y", preferred_y))
    if "y" not in overlay and overlay.get("face_box") is not None:
        candidates = [preferred_y]
        y = height * 0.14
        while y <= height * 0.65 - box_h:
            candidates.append(y)
            y += 4.0
        candidates.sort(key=lambda v: abs(v - preferred_y))
        for cand in candidates:
            rect = (box_x, cand, box_x + box_w, cand + box_h)
            if not overlaps_face(rect, overlay["face_box"], size):
                box_y = cand
                break
        else:
            warnings.append("chapter_titleを安全ゾーンと顔ガードの"
                            "両方に収める位置がありません")
    box_rect = [float(box_x), float(box_y),
                float(box_x + box_w), float(box_y + box_h)]
    if overlay.get("face_box") is not None and overlaps_face(
            tuple(box_rect), overlay["face_box"], size):
        warnings.append("chapter_titleが顔範囲と重なっています")
    if not (box_rect[0] >= width * 0.06 and box_rect[1] >= height * 0.14
            and box_rect[2] <= width * 0.94
            and box_rect[3] <= height * 0.65 + 1):
        warnings.append("chapter_titleがReels安全ゾーン外です")
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    draw.rounded_rectangle(
        box_rect, radius=int(overlay.get("radius", 14)),
        fill=parse_color(overlay.get("box_color"), (22, 33, 62, 224)))
    draw.rounded_rectangle(
        [box_x, box_y, box_x + bar_w, box_y + box_h],
        radius=bar_w / 2,
        fill=parse_color(overlay.get("accent_color"), (240, 116, 36, 255)))
    text_x = box_x + bar_w + pad_x
    y = box_y + (box_h - kicker_h - title_h - sub_h) / 2
    rows = [(kicker, kicker_font, kicker_h,
             parse_color(overlay.get("kicker_color"),
                         (240, 116, 36, 255))),
            (title_lines[0] if title_lines else "", title_font, title_h,
             parse_color(overlay.get("text_color"), WHITE))]
    if sub:
        rows.append((sub, sub_font, sub_h,
                     parse_color(overlay.get("sub_color"),
                                 (198, 205, 224, 255))))
    line_entries = []
    for text, font, row_h, color in rows:
        draw.text((text_x, y - font.size * 0.04), text, font=font,
                  fill=color)
        line_entries.append({
            "text": text,
            "rect": [text_x, y,
                     text_x + probe.textlength(text, font=font),
                     y + font.size * 1.08],
        })
        y += row_h
    rects = [entry["rect"] for entry in line_entries]
    layout = {"type": "chapter_title", "size": tuple(size),
              "box": box_rect, "lines": line_entries,
              "text": [min(r[0] for r in rects), min(r[1] for r in rects),
                       max(r[2] for r in rects), max(r[3] for r in rects)],
              "_font": title_font}
    return layer, layout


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


def _place_transparent_layer(frame: Image.Image, layer: Image.Image,
                             rect: list[float], scale: float = 1.0,
                             alpha: float = 1.0) -> None:
    bbox = layer.getbbox()
    if bbox is None or alpha <= 0:
        return
    crop = layer.crop(bbox)
    if scale != 1.0:
        crop = crop.resize(
            (max(1, int(crop.width * scale)),
             max(1, int(crop.height * scale))), Image.LANCZOS)
    if alpha < 1.0:
        crop = _with_alpha(crop, alpha)
    cx = (rect[0] + rect[2]) / 2
    cy = (rect[1] + rect[3]) / 2
    frame.alpha_composite(
        crop, (int(cx - crop.width / 2), int(cy - crop.height / 2)))


def apply_overlay(frame: Image.Image, overlay: dict[str, Any], local_t: float,
                  layer: Image.Image,
                  global_t: float | None = None,
                  total_duration: float | None = None) -> Image.Image:
    start = float(overlay.get("start", 0))
    duration = float(overlay.get("duration", 0))
    t = local_t - start
    if t < 0 or t > duration:
        return frame
    otype = overlay["type"]
    if otype == "box_caption":
        # 登場0.25〜0.5秒・退出は登場以下（plan_scene_timing と同じ目安）。
        # 静止（入り切ってから退出まで）が読む時間で、登場・退出は含めない。
        plan = overlay.get("_timing") or {}
        entrance = float(plan.get("entrance", overlay.get("entrance", 0.35)))
        entrance = max(0.25, min(0.5, entrance))
        exit_dur = float(plan.get("exit_duration", entrance * 0.7))
        slide = ease_out_cubic(t / entrance)
        fade_in = clamp01(t / min(0.18, entrance))
        fade_out = 1 - clamp01((t - (duration - exit_dur)) / exit_dur)
        dx = int((1 - slide) * -frame.width * 0.72)
        frame.alpha_composite(_with_alpha(_shifted(layer, dx=dx),
                                          min(fade_in, fade_out)))
    elif otype == "slide_in_title":
        direction = overlay.get("direction", "left")
        slide = ease_out_cubic(t / float(overlay.get("slide_duration", 0.45)))
        fade_out = 1 - clamp01((t - (duration - 0.3)) / 0.3)
        dx = int((1 - slide) * frame.width * (1 if direction == "right" else -1))
        frame.alpha_composite(_with_alpha(_shifted(layer, dx=dx), fade_out))
    elif otype == "keyword_caption":
        # 言葉は発話に合わせて状態だけが変わり、位置は止めたまま。
        # キーワードの弾みは0.25秒で、止まった強調色が本番。
        style = overlay.get("style", "highlight")
        fade_in = clamp01(t / 0.18)
        fade_out = 1 - clamp01((t - (duration - 0.25)) / 0.25)
        alpha_all = min(fade_in, fade_out)
        if alpha_all > 0:
            frame.alpha_composite(_with_alpha(layer["panel"], alpha_all))
            layout = layer["layout"]
            for entry, variants in zip(layout["tokens"], layer["tokens"]):
                at, dur = float(entry["at"]), float(entry["dur"])
                state = "past" if t >= at + dur else (
                    "active" if t >= at else "future")
                if style == "pop" and state == "future":
                    continue
                if entry["keyword"] and (
                        state == "active"
                        or (style == "highlight" and state == "past")):
                    variant = "accent"
                elif style == "karaoke" and state == "future":
                    variant = "dim"
                else:
                    variant = "ink"
                alpha = alpha_all * (
                    0.45 if style == "karaoke" and state == "future" else 1.0)
                scale = 1.0
                if state == "active":
                    local = t - at
                    if style == "pop":
                        scale *= 0.7 + 0.3 * ease_out_back(
                            clamp01(local / 0.18))
                        alpha *= clamp01(local / 0.08)
                    if entry["keyword"]:
                        import math as _math
                        scale *= 1.0 + 0.18 * _math.sin(
                            _math.pi * clamp01(local / 0.25))
                _place_transparent_layer(
                    frame, variants[variant], entry["rect"],
                    scale=scale, alpha=alpha)
                if state == "active" and entry["keyword"]:
                    rect = entry["rect"]
                    underline_w = (rect[2] - rect[0]) * clamp01(
                        (t - at) / 0.18)
                    if underline_w > 1:
                        draw = ImageDraw.Draw(frame)
                        y = rect[3] + max(3.0, frame.height * 0.004)
                        color = layer["accent"][:3] + (
                            int(layer["accent"][3] * alpha_all),)
                        draw.rounded_rectangle(
                            [int((rect[0] + rect[2] - underline_w) / 2),
                             int(y),
                             int((rect[0] + rect[2] + underline_w) / 2),
                             int(y + max(3.0, frame.height * 0.006))],
                            radius=3, fill=color)
    elif otype == "rainbow_lyric":
        fade_out = 1 - clamp01((t - (duration - 0.3)) / 0.3)
        if fade_out > 0:
            frame.alpha_composite(_with_alpha(
                rainbow_lyric_layer(frame.size, overlay, layer, t),
                fade_out))
    elif otype == "hatch_frame":
        # 枠と文言はパッと出て（登場はレイヤー側）、最後だけ薄れる。
        fade_out = 1 - clamp01((t - (duration - 0.25)) / 0.25)
        if fade_out > 0:
            frame.alpha_composite(_with_alpha(
                hatch_frame_layer(frame.size, overlay, layer, t),
                fade_out))
    elif otype in ("lower_third", "chapter_title"):
        # 札は同じ位置・同じ入り方を繰り返す（入り、静止して
        # 読ませ、薄れて去る）。章札も名前札も同じ動きでそろえる。
        # 第14弾: entrance_direction で入る方向を選べる。既定は
        # 従来通り左から。縦入りは短い距離で寄せる（画面全体を
        # 横切る転換とは違い、札は小さい動き）。
        # 第15弾: exit_direction / exit_sfx を明示した時だけ、
        # 登場より短く・小さい距離で加速して滑って去る。既定の
        # fade では従来通り薄れるだけで、既存レシピの絵は変わらない。
        entrance = max(0.25, min(0.5, float(overlay.get("entrance", 0.35))))
        slide = ease_out_cubic(t / entrance)
        fade_in = clamp01(t / min(0.18, entrance))
        direction = card_entrance_direction(overlay)
        dx = dy = 0
        if direction == "from_left":
            dx = int((1 - slide) * -frame.width * 0.72)
        elif direction == "from_right":
            dx = int((1 - slide) * frame.width * 0.72)
        elif direction == "from_bottom":
            dy = int((1 - slide) * frame.height * 0.16)
        elif direction == "from_top":
            dy = int((1 - slide) * -frame.height * 0.16)
        exit_direction = card_exit_direction(overlay)
        if exit_direction == "fade":
            fade_out = 1 - clamp01((t - (duration - 0.25)) / 0.25)
        else:
            exit_dur = card_exit_duration(overlay)
            exit_p = clamp01((t - (duration - exit_dur)) / exit_dur)
            leave = exit_p ** 3  # 加速して去る（登場の曲線を使わない）
            fade_out = 1 - clamp01(exit_p)
            if exit_direction == "to_left":
                dx += int(leave * -frame.width * 0.55)
            elif exit_direction == "to_right":
                dx += int(leave * frame.width * 0.55)
            elif exit_direction == "to_bottom":
                dy += int(leave * frame.height * 0.12)
            elif exit_direction == "to_top":
                dy += int(leave * -frame.height * 0.12)
        frame.alpha_composite(_with_alpha(
            _shifted(layer, dx=dx, dy=dy), min(fade_in, fade_out)))
    elif otype == "annotation":
        # 対象は静止し、マークだけが描かれて保持され、最後に消える。
        # 描画の完了時刻が意味の切れ目（言葉・ビート）に来るよう start を置く。
        # 第16弾: exit_style: "erase"（exit_sfx 明示時も既定）では
        # 薄れるのではなく、描いた線を逆向きに消していく。
        # 退出は描画より短く、加速して消え、最後の3割だけ薄れる。
        draw = float(overlay.get("draw_duration", 0.45))
        progress = ease_out_cubic(t / draw) if draw > 0 else 1.0
        alpha = 1.0
        exit_dur = annotation_exit_duration(overlay)
        if annotation_exit_style(overlay) == "erase" and exit_dur > 0:
            erase_p = clamp01((t - (duration - exit_dur)) / exit_dur)
            if erase_p > 0:
                progress = min(progress, 1.0 - erase_p ** 2)
                alpha = 1 - clamp01((erase_p - 0.7) / 0.3)
        elif exit_dur > 0:
            alpha = 1 - clamp01((t - (duration - exit_dur)) / exit_dur)
        if progress > 0 and alpha > 0:
            layer = annotation_overlay_layer(
                frame.size, overlay["target"],
                mark=overlay.get("mark", "underline"),
                progress=progress,
                color=parse_color(overlay.get("color"),
                                  (240, 116, 36, 255)),
                line_width=overlay.get("line_width"))
            frame.alpha_composite(_with_alpha(layer, alpha))
    elif otype == "progress_segments":
        # 全体時刻に対する割合で等速に進める（進捗は事実）。
        total = float(total_duration or overlay.get("total_duration")
                      or duration)
        gt = float(global_t if global_t is not None
                   else overlay.get("global_start", 0) + local_t)
        frame.alpha_composite(progress_segments_layer(
            frame.size, overlay.get("_chapters") or overlay["chapters"],
            gt / total if total > 0 else 0.0,
            color=parse_color(overlay.get("color"), (240, 116, 36, 255)),
            track_color=parse_color(overlay.get("track_color"),
                                    (255, 255, 255, 110)),
            label=bool(overlay.get("label")),
            font=overlay.get("font", JP_SANS_BOLD),
            y_ratio=float(overlay.get("y_ratio", 0.145))))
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
        ImageDraw.Draw(mask).rectangle(
            [0, min(height, max(0, int(cy))), width, height], fill=255)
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


def _wash_front_mask(q: float, direction: str,
                     width: int, height: int) -> np.ndarray:
    """幕の進行 q (0→1) で、幕が通り過ぎた側=1 のマスク (H,W)。

    境目は柔らかく（720幅で約40px）ぼかす。direction は幕の
    入ってくる側: from_left は境目が左→右へ進む。
    """
    soft = max(8.0, 40.0 * width / 720.0)
    if direction in ("from_bottom", "from_top"):
        ys = np.arange(height, dtype=np.float32)
        if direction == "from_bottom":
            front = 1.1 * height - 1.2 * height * q
            m = (ys - front + soft / 2) / soft
        else:
            front = -0.1 * height + 1.2 * height * q
            m = (front + soft / 2 - ys) / soft
        m = np.clip(m, 0.0, 1.0)
        m = m * m * (3 - 2 * m)
        return np.repeat(m[:, None], width, axis=1)
    xs = np.arange(width, dtype=np.float32)
    if direction == "from_right":
        front = 1.1 * width - 1.2 * width * q
        m = (xs - front + soft / 2) / soft
    else:  # from_left
        front = -0.1 * width + 1.2 * width * q
        m = (front + soft / 2 - xs) / soft
    m = np.clip(m, 0.0, 1.0)
    m = m * m * (3 - 2 * m)
    return np.repeat(m[None, :], height, axis=0)


def color_wash_frame(a: Image.Image, b: Image.Image, p: float,
                     transition: dict[str, Any]) -> Image.Image:
    """color_wash転換: 色の幕が写真をなめて次の写真へ切り替える。

    前半で幕が前場面を tint（既定0.45）だけ色に染め、後半で幕が
    もう一度なめて次場面を現す。次場面の色付けは幕の進行とともに
    薄れて、転換完了時は素の次場面になる。文字は持たせない
    （日本語テロップは box_caption / slide_in_title を併用し、
    顔ガードはそちらの face_box で効かせる）。
    既定の幕尺1.1秒・色付け45%は、あるさんのクリスマスリール
    12本の実績値。写真の表示尺（1.5〜2秒）はセグメント側で指定。
    """
    width, height = a.size
    color = parse_color(transition.get("color"),
                        COLOR_WASH_DEFAULT_COLOR)
    tint = float(transition.get("tint", COLOR_WASH_DEFAULT_TINT))
    direction = str(transition.get("direction", "from_left"))
    if direction not in COLOR_WASH_DIRECTIONS:
        direction = "from_left"
    solid = np.asarray(
        Image.new("RGB", (width, height), color[:3]), dtype=np.float32)
    a_arr = np.asarray(a.convert("RGB"), dtype=np.float32)
    tinted_a = a_arr * (1 - tint) + solid * tint
    if p < 0.5:
        q = ease_in_out(clamp01(p / 0.5))
        m = _wash_front_mask(q, direction, width, height)[:, :, None]
        arr = tinted_a * m + a_arr * (1 - m)
    else:
        q = ease_in_out(clamp01((p - 0.5) / 0.5))
        b_arr = np.asarray(b.convert("RGB"), dtype=np.float32)
        # 次場面は色付けが乗った状態で現れ、幕の終わりで素に戻る。
        tinted_b = b_arr * (1 - tint * (1 - q)) + solid * (tint * (1 - q))
        m = _wash_front_mask(q, direction, width, height)[:, :, None]
        arr = tinted_b * m + tinted_a * (1 - m)
    return Image.fromarray(
        np.clip(arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


def _card_spin_card(b: Image.Image, ttype: str,
                    frame_colors: list) -> Image.Image:
    """次場面を写真にした枠付きカード（RGBA）を作る。

    spin_frame: 桃枠+白枠の二重枠で写真を囲む。
    stack_frames: 色枠を左下へ段々にずらして重ね、写真は右上。
    """
    width, height = b.size
    card_w, card_h = int(width * 0.86), int(height * 0.80)
    if ttype == "spin_frame":
        card = Image.new("RGBA", (card_w, card_h), (0, 0, 0, 0))
        d = ImageDraw.Draw(card)
        border = max(8, int(width * 0.036))
        d.rectangle([0, 0, card_w, card_h], fill=frame_colors[0])
        inner = frame_colors[1] if len(frame_colors) > 1 else WHITE
        d.rectangle([border, border, card_w - border, card_h - border],
                    fill=inner)
        inset = border + max(6, int(width * 0.02))
        photo = ImageOps.fit(b.convert("RGB"),
                             (card_w - 2 * inset, card_h - 2 * inset),
                             Image.LANCZOS)
        card.alpha_composite(photo.convert("RGBA"), (inset, inset))
        return card
    step = max(8, int(width * 0.036))
    n = len(frame_colors)
    layer = Image.new("RGBA", (card_w + step * n, card_h + step * (n - 1)),
                      (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for j, col in enumerate(frame_colors):
        x0, y0 = step * j, step * (n - 1 - j)
        d.rectangle([x0, y0, x0 + card_w, y0 + card_h], fill=col)
    photo = ImageOps.fit(b.convert("RGB"), (card_w, card_h), Image.LANCZOS)
    layer.alpha_composite(photo.convert("RGBA"), (step * n, 0))
    return layer


def card_spin_frame(a: Image.Image, b: Image.Image, p: float,
                    transition: dict[str, Any]) -> Image.Image:
    """spin_frame / stack_frames転換: 写真カードが回転・拡大して覆う。

    背景色は冒頭で前場面から溶け込み、カードは傾き-28度・
    scale_start倍から回転しつつ拡大して画面を覆い、最後に素の
    次場面へ溶ける。文字は持たせない（テロップは box_caption 等を
    併用し、顔ガードはそちらの face_box で効かせる。カード内の
    写真は次場面そのものなので、顔はカードと一緒に動く）。
    """
    ttype = str(transition.get("type", "spin_frame"))
    width, height = a.size
    bg = parse_color(transition.get("bg_color"), CARD_SPIN_DEFAULT_BG[ttype])
    raw_frames = transition.get("frame_colors")
    if raw_frames:
        frame_colors = [parse_color(c, WHITE) for c in raw_frames]
    else:
        frame_colors = CARD_SPIN_DEFAULT_FRAMES[ttype]
    angle_start = float(transition.get("angle_start",
                                       CARD_SPIN_DEFAULT_ANGLE))
    scale_start = float(transition.get(
        "scale_start", CARD_SPIN_DEFAULT_SCALE_START[ttype]))
    # 背景色は最初の2割で前場面から溶け込む（冒頭の跳ねを防ぐ）。
    bg_in = clamp01(p / 0.2)
    frame = Image.blend(a.convert("RGB"),
                        Image.new("RGB", (width, height), bg[:3]),
                        bg_in).convert("RGBA")
    q = ease_out_cubic(clamp01(p))
    card = _card_spin_card(b, ttype, frame_colors)
    # 覆い切る倍率: カード高が画面高の1.15倍になるまで拡大する。
    scale_end = (height * 1.15) / card.size[1] / 0.80
    scale = scale_start + (scale_end - scale_start) * q
    angle = angle_start * (1 - q)
    rot = card.rotate(angle, expand=True, resample=Image.BICUBIC)
    target_h = max(1, int(card.size[1] * 0.80 * scale))
    nw = max(1, int(rot.size[0] * target_h / rot.size[1]))
    small = rot.resize((nw, target_h), Image.LANCZOS)
    frame.alpha_composite(small, ((width - nw) // 2,
                                  (height - target_h) // 2))
    # 最後の2割で素の次場面へ溶ける（枠が消えて本編に入る）。
    out = clamp01((p - 0.8) / 0.2)
    if out > 0:
        frame = Image.blend(frame.convert("RGB"), b.convert("RGB"),
                            ease_in_out(out)).convert("RGBA")
    return frame


def hatch_sweep_frame(a: Image.Image, b: Image.Image, p: float,
                      transition: dict[str, Any]) -> Image.Image:
    """hatch_sweep転換: 斜線の帯が左上→右下へなめて切り替える。

    帯（斜線テクスチャ、既定は白・不透明度160/255）が斜めに進み、
    帯の中央を境に後ろ側が次場面になる（切替は帯の下で起きる）。
    線の隙間から場面が見える半透明の質感で、不透明なシェブロン帯が
    右→左へ進む chevron_sweep とは見た目も方向も違う。文字は
    持たせない（テロップは box_caption 等を併用し、顔ガードは
    そちらの face_box で効かせる）。
    """
    width, height = a.size
    color = parse_color(transition.get("color"), WHITE)
    line_alpha = float(transition.get(
        "line_alpha", HATCH_SWEEP_DEFAULT_LINE_ALPHA)) \
        * (color[3] / 255.0)
    band_w = float(transition.get(
        "band_width", HATCH_SWEEP_DEFAULT_BAND_WIDTH)) * (width + height)
    scale = width / 720.0
    line_period = float(transition.get(
        "line_period", HATCH_DEFAULT_LINE_PERIOD)) * scale
    line_width = float(transition.get(
        "line_width", HATCH_DEFAULT_LINE_WIDTH)) * scale
    yy, xx = np.mgrid[0:height, 0:width]
    diag = xx + yy  # 左上 0 → 右下 width+height
    lines = (diag % max(line_period, 1.0)) < line_width
    # 帯の先端 c が 0→(width+height+band_w) へ進む。切替境界は
    # 帯の中央 (c - band_w/2) で、境界より左上が次場面。
    c = ease_in_out(clamp01(p)) * ((width + height) + band_w)
    band = (diag >= c - band_w) & (diag <= c)
    a_arr = np.asarray(a.convert("RGB"), dtype=np.float32)
    b_arr = np.asarray(b.convert("RGB"), dtype=np.float32)
    out = np.where((diag < c - band_w / 2)[..., None], b_arr, a_arr)
    mask = lines & band
    if mask.any() and line_alpha > 0:
        solid = np.array(color[:3], dtype=np.float32)
        out[mask] = out[mask] * (1.0 - line_alpha) + solid * line_alpha
    return Image.fromarray(
        np.clip(out, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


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
    if ttype == "color_wash":
        return color_wash_frame(a, b, p, transition)
    if ttype in CARD_SPIN_TYPES:
        return card_spin_frame(a, b, p, transition)
    if ttype == "hatch_sweep":
        return hatch_sweep_frame(a, b, p, transition)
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
    overlay_layouts: dict[int, dict[str, Any]] = field(default_factory=dict)
    loop_scene: Any = None
    global_start: float = 0.0
    total_duration: float = 0.0

    def prepare(self, workdir: Path) -> None:
        seg_type = self.data.get("type")
        self.warnings.extend(self.data.get("_loop_warnings", []))
        if seg_type == "loop_end_card" or \
                self.data.get("_end_style") == "loop":
            theme = {
                "bg": parse_color(self.data.get("bg_color"), NAVY),
                "ink": parse_color(self.data.get("text_color"), WHITE),
                "accent": parse_color(self.data.get("accent_color"), GOLD),
                "sub": parse_color(self.data.get("sub_color"),
                                   (168, 176, 200, 255)),
            }
            self.loop_scene = looping_end_page_scene(
                logo_text=str(self.data["title"]),
                sub_text=str(self.data.get("subtitle", "")),
                handle=str(self.data.get("handle", "")),
                theme=theme, font=self.data.get("font", JP_SANS_BOLD),
                size=self.size,
                style=self.data.get("loop_style", "orbit"),
                line_size=int(self.data.get("title_size", 96)))
        elif seg_type in ("end_card", "solid"):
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
                layer, layout = box_caption_layout(
                    self.size, overlay, self.warnings)
                self.overlay_layouts[j] = layout
            elif overlay["type"] == "slide_in_title":
                layer, layout = slide_title_layout(
                    self.size, overlay, self.warnings)
                self.overlay_layouts[j] = layout
            elif overlay["type"] == "keyword_caption":
                layer, layout = keyword_caption_layout(
                    self.size, overlay, self.warnings)
                self.overlay_layouts[j] = layout
            elif overlay["type"] == "lower_third":
                layer, layout = lower_third_layout(
                    self.size, overlay, self.warnings)
                self.overlay_layouts[j] = layout
            elif overlay["type"] == "chapter_title":
                layer, layout = chapter_title_layout(
                    self.size, overlay, self.warnings)
                self.overlay_layouts[j] = layout
            elif overlay["type"] == "rainbow_lyric":
                layer, layout = rainbow_lyric_layout(
                    self.size, overlay, self.warnings)
                self.overlay_layouts[j] = layout
            elif overlay["type"] == "hatch_frame":
                layer, layout = hatch_frame_layout(
                    self.size, overlay, self.warnings)
                self.overlay_layouts[j] = layout
            elif overlay["type"] == "progress_segments":
                layer = Image.new("RGBA", self.size, (0, 0, 0, 0))
                self.warnings.extend(progress_plan_check(
                    overlay.get("chapters"),
                    total_duration=self.total_duration or None))
                if overlay.get("face_box") is not None:
                    bar = (self.size[0] * 0.06, self.size[1] * 0.145,
                           self.size[0] * 0.94, self.size[1] * 0.17)
                    if overlaps_face(bar, overlay["face_box"], self.size):
                        self.warnings.append(
                            "progress_segmentsが顔範囲と重なっています")
            elif overlay["type"] == "annotation":
                layer = Image.new("RGBA", self.size, (0, 0, 0, 0))
                if overlay.get("target") is None:
                    overlay["target"] = self._resolve_annotation_target(
                        j, overlay)
                tx0, ty0, tx1, ty1 = (float(v) for v in overlay["target"])
                rect = (tx0 * self.size[0], ty0 * self.size[1],
                        tx1 * self.size[0], ty1 * self.size[1])
                if overlay.get("face_box") is not None and overlaps_face(
                        rect, overlay["face_box"], self.size):
                    self.warnings.append(
                        "annotationの対象が顔範囲と重なっています"
                        "（顔に線を被せない）")
                if not (tx0 >= 0.06 and ty0 >= 0.14
                        and tx1 <= 0.94 and ty1 <= 0.65):
                    self.warnings.append(
                        "annotationの対象がReels安全ゾーン外です"
                        "（アプリのボタン・キャプションに隠れる）")
            else:
                layer = cta_design_layer(self.size, overlay)
            self.overlay_layers[j] = layer

    def _resolve_annotation_target(self, j: int,
                                   overlay: dict[str, Any]) -> list[float]:
        """target_from を実配置レイアウトから正規化矩形へ直す。

        第7弾で keyword_caption / lower_third も参照先にできる。
        target_from={"type": "keyword_caption", "sync": true} か
        sync_to_keyword=true なら、注釈の描画完了がキーワードの
        発話開始に合うよう start を自動で置く（signalling は
        名指す言葉の瞬間に合わせる）。start 明示時はそちらを優先。
        """
        spec = overlay.get("target_from")
        overlays = self.data.get("overlays", [])
        if spec == "previous":
            candidates = [k for k in range(j)
                          if k in self.overlay_layouts]
            index = candidates[-1] if candidates else None
        elif isinstance(spec, int):
            index = spec if spec >= 0 else j + spec
        elif isinstance(spec, dict) and "index" in spec:
            index = int(spec["index"])
        elif isinstance(spec, dict):
            matches = [k for k in range(j)
                       if overlays[k].get("type") == spec.get("type")
                       and k in self.overlay_layouts]
            occurrence = int(spec.get("occurrence", -1))
            try:
                index = matches[occurrence]
            except IndexError:
                index = None
        else:
            index = None
        if index is None or index not in self.overlay_layouts:
            raise RecipeError(
                f"segments[{self.index}].overlays[{j}].target_from の"
                "参照先（先行する文字オーバーレイ）が見つかりません")
        layout = self.overlay_layouts[index]
        part = overlay.get("target_part", "text")
        if layout.get("type") == "keyword_caption" and not overlay.get(
                "target_text") and part == "text" and (
                overlay.get("sync_to_keyword")
                or (isinstance(spec, dict) and spec.get("sync"))):
            part = "keyword"
        target = annotation_target_from_layout(
            layout, self.size, part=part,
            text=overlay.get("target_text"),
            line=overlay.get("target_line"),
            pad=float(overlay.get("target_pad", 0)),
            occurrence=int(overlay.get("target_occurrence", 0)))
        overlay["_target_source"] = index
        sync = bool(overlay.get("sync_to_keyword")
                    or (isinstance(spec, dict) and spec.get("sync")))
        if sync and layout.get("type") == "keyword_caption" \
                and not overlay.get("_start_explicit"):
            matches = [t for t in layout.get("tokens", [])
                       if t.get("keyword")
                       and (not overlay.get("target_text")
                            or overlay["target_text"] in t["text"])]
            if matches:
                occurrence = int(overlay.get("target_occurrence", 0))
                token = matches[occurrence] \
                    if -len(matches) <= occurrence < len(matches) \
                    else matches[0]
                source = overlays[index]
                draw = float(overlay.get("draw_duration", 0.45))
                start = float(source.get("start", 0)) + float(token["at"]) \
                    - draw
                if start < 0:
                    self.warnings.append(
                        "annotationの同期開始がセグメント先頭より前なので"
                        "0秒に寄せました")
                    start = 0.0
                overlay["start"] = round(start, 4)
                segment_duration = float(self.data["duration"])
                if not overlay.get("_duration_explicit"):
                    overlay["duration"] = round(min(
                        segment_duration - start,
                        max(draw + 0.85,
                            float(source.get("start", 0))
                            + float(source.get("duration", 0)) - start)), 4)
                elif start + float(overlay["duration"]) > segment_duration:
                    overlay["duration"] = round(
                        segment_duration - start, 4)
                    self.warnings.append(
                        "annotationの同期で尺がセグメント内に収まるよう"
                        "短くなりました")
                overlay["_synced_keyword_at"] = round(
                    float(source.get("start", 0)) + float(token["at"]), 4)
        return target

    def base_frame(self, local_t: float) -> Image.Image:
        seg_type = self.data.get("type")
        if seg_type == "solid":
            return Image.new("RGBA", self.size,
                             parse_color(self.data.get("color"), NAVY))
        if seg_type == "loop_end_card" or \
                self.data.get("_end_style") == "loop":
            period = float(self.data.get("loop_period",
                                         self.data["duration"]))
            return self.loop_scene(local_t, period)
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
            frame = apply_overlay(
                frame, overlay, local_t, self.overlay_layers[j],
                global_t=self.global_start + local_t,
                total_duration=self.total_duration or None)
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
                    out_wav: Path,
                    sfx_cues: list[dict[str, Any]] | None = None,
                    workdir: Path | None = None) -> None:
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
    if sfx_cues:
        # 第8弾: キーワード時刻などへ置いた効果音。合成 wav は
        # 全体尺ぶんの明示的な音声で、無音区間も含めて敷く。
        sfx_wav = (workdir or out_wav.parent) / "sfx.wav"
        synth_sfx_wav(str(sfx_wav), total, sfx_cues)
        cmd += ["-i", str(sfx_wav)]
        filters.append(
            f"[{input_index}:a]aresample=48000,"
            "aformat=sample_fmts=fltp:channel_layouts=stereo[asfx]")
        labels.append("[asfx]")
        input_index += 1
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
                  report_path: str | Path | None = None,
                  compare_before: dict[str, Any] | None = None
                  ) -> dict[str, Any]:
    """レシピから音声付きリールを書き出し、検査結果を返す。

    compare_before に直す前の render report（--report のJSON）を
    渡すと、report の diff に render_report_diff（警告の差分＋
    尺・音声ストリーム・解像度の実測比較）が入る（第16弾）。
    """
    checked = validate_recipe(recipe, base_dir=base_dir)
    output = checked["output"]
    size = (int(output["width"]), int(output["height"]))
    fps = int(output["fps"])
    starts, total = timeline_starts(checked)
    out_path = Path(out_path).expanduser().resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="reelkit_production_") as tmp:
        workdir = Path(tmp)
        runtimes = [SegmentRuntime(segment, i, size, fps,
                                   global_start=starts[i],
                                   total_duration=total)
                    for i, segment in enumerate(checked["segments"])]
        for runtime in runtimes:
            runtime.prepare(workdir)
        silent = workdir / "silent.mp4"
        audio = workdir / "audio.wav"
        sfx_cues = sfx_cues_from_recipe(checked, starts)
        _render_silent(checked, runtimes, starts, total, silent)
        _assemble_audio(checked, starts, total, audio,
                        sfx_cues=sfx_cues, workdir=workdir)
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error",
            "-i", str(silent), "-i", str(audio),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
            "-t", str(total), "-movflags", "+faststart", str(out_path),
        ], check=True)
        warnings = [w for runtime in runtimes for w in runtime.warnings]
        warnings.extend(annotation_plan_check(checked, starts))
        warnings.extend(sfx_plan_check(sfx_cues, total_duration=total))
        # 第10弾: whooshピークのビート点検（bpmがある時だけ）
        warnings.extend(transition_beat_check(checked, starts))
        # 第11弾: 章札popのビート点検（キーワードpopは発話が正で
        # 警告しない。全体は sfx_beat_report に残す）
        warnings.extend(pop_beat_check(checked, starts))
        # 第12弾: holdなしrevealの連鎖だけ警告（密度そのものは
        # 警告にしない。意味の切れ目が正）
        warnings.extend(motion_density_check(checked, starts))
        # エンドカード点検のうち、既存レシピの絵を変えない警告だけ
        # 常時出す（位置・尺は end_card_plan_check で明示点検する）。
        warnings.extend(
            w for w in end_card_plan_check(checked)
            if "暗転" in w or "CTA上昇" in w)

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
        "ok": not warnings,
        "warning_count": len(warnings),
        "output": str(out_path),
        "total_duration": round(total, 3),
        "expected_duration": round(total, 3),
        "actual_duration": round(actual_duration, 3),
        "width": video.get("width"),
        "height": video.get("height"),
        "video_codec": video.get("codec_name"),
        "audio_codec": audio_stream.get("codec_name"),
        "audio_sample_rate": audio_stream.get("sample_rate"),
        "audio_channels": audio_stream.get("channels"),
        "segment_starts": [round(v, 3) for v in starts],
        "sfx_cues": sfx_cues,
        # 第11弾: 全効果音ピークのビートずれ（bpmがある時だけ中身あり）と
        # 主な動きの密度。どちらも報告用で、音や動きは増やさない。
        "sfx_beat_report": sfx_beat_report(checked, starts),
        "motion_density": motion_density_report(checked, starts),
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
            # 音のピークも同じ表で見る（警告は transition_beat_check 側）
            for cue in transition_sfx_cues(checked, starts):
                events.append(
                    (f"transition{int(cue['segment_index']) + 1}_sfx_peak",
                     float(cue["peak_at"])))
                for overlay in segment.get("overlays", []):
                    # テロップも開始ではなく、入り切って読める時刻で判定する
                    settle = {"box_caption": 0.35,
                              "slide_in_title": float(overlay.get("slide_duration", 0.45)),
                              "keyword_caption": 0.18,
                              "lower_third": float(overlay.get("entrance", 0.35)),
                              "chapter_title": float(overlay.get("entrance", 0.35)),
                              "cta_rise": float(overlay.get("rise_duration", 0.8)),
                              "annotation": float(overlay.get("draw_duration", 0.45))}.get(
                                  str(overlay["type"]), 0.0)
                    events.append((f"{overlay['type']}_settled",
                                   starts[i] + float(overlay.get("start", 0)) + settle))
            alignment = []
            for name, when in events:
                phase = (when - offset) % beat
                off = min(phase, beat - phase)
                alignment.append({"event": name, "time": round(when, 3),
                                  "off_beat_sec": round(off, 3)})
                if off > 0.06 and not name.endswith("_sfx_peak"):
                    warnings.append(
                        f"{name} ({when:.2f}s) がビートから{off:.2f}秒ずれています")
            report["beat_alignment"] = alignment

    # ビート警告が後から足された分も含めて ok をそろえる
    report["ok"] = not warnings
    report["warning_count"] = len(warnings)
    if compare_before is not None:
        report["diff"] = render_report_diff(compare_before, report)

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
    parser.add_argument("--out", help="出力mp4（--check時は不要）")
    parser.add_argument("--contact-sheet", help="確認シートjpg")
    parser.add_argument("--report", help="検査レポートjson")
    parser.add_argument("--check", action="store_true",
                        help="レンダリングせず既存の点検を全部回す"
                             "（警告があれば終了コード1）")
    parser.add_argument("--compare",
                        help="直す前のレポートJSON（第15〜16弾）。"
                             "--check 併用時は警告の差分、"
                             "レンダリング時は警告＋実測"
                             "（尺・音声ストリーム・解像度）の差分を"
                             "report の diff に入れる")
    args = parser.parse_args(argv)
    recipe_path = Path(args.recipe).expanduser().resolve()
    recipe = json.loads(recipe_path.read_text(encoding="utf-8"))
    before = None
    if args.compare:
        before_path = Path(args.compare).expanduser().resolve()
        before = json.loads(before_path.read_text(encoding="utf-8"))
        if not isinstance(before, dict) or "warnings" not in before:
            parser.error("--compare にはレポートJSONを指定してください")
    if args.check:
        report = recipe_check_report(recipe, base_dir=recipe_path.parent)
        if before is not None:
            # 直す前がレンダリング後reportなら実測も比べる
            report["diff"] = (
                render_report_diff(before, report)
                if "actual_duration" in before
                else recipe_check_diff(before, report))
        if args.report:
            report_file = Path(args.report).expanduser().resolve()
            report_file.parent.mkdir(parents=True, exist_ok=True)
            report_file.write_text(
                json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8")
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report["ok"] else 1
    if not args.out:
        parser.error("--out が必要です（点検だけなら --check）")
    report = render_recipe(
        recipe, args.out, base_dir=recipe_path.parent,
        contact_sheet=args.contact_sheet, report_path=args.report,
        compare_before=before,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

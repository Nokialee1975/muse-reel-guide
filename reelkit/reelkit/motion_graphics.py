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
- mask_rise_lines  行がマスクの下からせり上がる（編集的・上品な登場）
- tracking_in      文字間が広い状態から締まって収まる（タイトルカード）
- count_up         数字が数え上がって止まる（実績・割合の提示）
- hook_title       1フレーム目から文字があり、予備動作→パンチズームで掴む
- keyword_caption  発話に合わせて言葉を追い、キーワードだけ色・大きさで強調
- exit_lines       静止した行が標準化した退出の型で去る
- scene_handoff    前シーンの退出と次シーンの登場を方向・速度をそろえて重ねる
- annotation_marks 注釈マーク（下線・丸・矢印・チェック）が描かれて要点を指す
- photo_drift      写真を小さく寄る／引く／流す（Ken Burns型、伸ばさない）
- seamless_loop    終わりが始まりにつながる周期運動（文字は静止）
- cover_frame      表紙画像。中央3:4帯と安全ゾーンの両方に収める
- looping_end_page 終わりが始まりへ戻るエンドページ（静止ロゴ＋周期運動）
- progress_segments 章ごとに分かれた進捗バー（手順・章がある作品だけ）
- lower_third      名前・肩書き／出典の札（同じ位置・同じ入り方で繰り返す）
- chapter_title    章タイトル札（章バーと同じ番号・ラベルで今の部分を示す）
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
import re
import subprocess
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

from .core import (
    W, H, FPS, clamp01, ease_out_cubic, ease_out_back, ease_in_out,
    fit_font, get_easing, jp_font_path, load_font, render_video, with_alpha,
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


# ---- 配置・タイミングの計算 ---------------------------------------------------
# 出典と根拠は docs/motion_graphics_sources_2026-12-21.md に記録。

def platform_safe_zone(size=(W, H), platform="reels"):
    """プラットフォームUIに隠れない文字配置範囲 (x0,y0,x1,y1) を返す。

    reels: Meta の Reels 広告ガイドの目安（上14%・下35%・左右6%を空ける）。
    通常投稿にも同じUI（アカウント名・キャプション・ボタン）が重なるため、
    重要な文字・ロゴはこの内側に置く。none は全面（余白6%のみ）。
    顔ガードの安全ゾーンとは別物で、両方を満たす位置に置くこと。
    """
    w, h = size
    if platform == "reels":
        return (w * 0.06, h * 0.14, w * 0.94, h * 0.65)
    if platform == "none":
        return (w * 0.06, h * 0.06, w * 0.94, h * 0.94)
    raise ValueError(f"未知のプラットフォーム: {platform!r}（reels/none）")


def rect_in_safe_zone(rect, size=(W, H), platform="reels"):
    """矩形が安全ゾーン内に収まっているか。文字の端で測る。"""
    z = platform_safe_zone(size, platform)
    return rect[0] >= z[0] and rect[1] >= z[1] \
        and rect[2] <= z[2] and rect[3] <= z[3]


def stagger_delay(index, count, step=0.08, cap=0.8):
    """index 番目の開始遅延（秒）。全体が cap を超えたら間隔を詰める。

    行は0.08〜0.15秒、言葉は0.04〜0.08秒、文字は0.02〜0.04秒が目安。
    群全体の登場は約0.8秒以内に収めると尾を引かない。
    """
    if count <= 1:
        return 0.0
    eff = min(step, cap / (count - 1))
    return index * eff


def reading_hold_seconds(text, min_seconds=1.2):
    """文字が止まってから読めるまでの最低保持秒数の目安。

    日本語はおよそ1秒に7〜8文字で読むとして、短い文でも
    min_seconds は確保する。登場アニメーションの時間は含まない
    （「どう止まるか」が本番で、静止が読む時間）。
    """
    chars = len([c for c in str(text) if not c.isspace()])
    return max(min_seconds, chars / 7.5)


def beat_grid(bpm, duration, offset=0.0):
    """BPM からビート時刻（秒）のリストを返す。

    カット・登場の「入り切る時刻」をビートに合わせる既存ルールの
    計算用。offset は曲の最初のビート位置（秒）。
    """
    if bpm <= 0:
        raise ValueError("bpm は正の数で指定する")
    step = 60.0 / bpm
    beats, t = [], float(offset)
    while t <= duration:
        if t >= 0:
            beats.append(round(t, 4))
        t += step
    return beats


def contrast_ratio(color_a, color_b):
    """2色のコントラスト比（WCAG式）。文字は4.5以上、大きな文字は3以上が目安。"""
    def lum(c):
        vals = []
        for v in c[:3]:
            v = v / 255.0
            vals.append(v / 12.92 if v <= 0.03928
                        else ((v + 0.055) / 1.055) ** 2.4)
        return 0.2126 * vals[0] + 0.7152 * vals[1] + 0.0722 * vals[2]

    la, lb = lum(color_a), lum(color_b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


# ---- シーン尺の自動配分（第3弾） ---------------------------------------------
# 登場・静止・退出を分けて配分し、登場／退出時間を読書時間に含めない。
# 登場は0.25〜0.5秒、退出は登場以下（exit_duration、既定0.7倍）、
# 静止（hold）は文字量から reading_hold_seconds で確保する。
# 出典は docs/motion_graphics_sources_2026-12-21.md 第3弾。

def _lines_text(text_or_lines):
    if isinstance(text_or_lines, (list, tuple)):
        return "".join(str(x.get("text", "")) if isinstance(x, dict)
                       else str(x) for x in text_or_lines)
    return str(text_or_lines or "")


def plan_scene_timing(text_or_lines="", entrance=0.4, exit_style=None,
                      exit_ratio=0.7, duration=None, speech_duration=None,
                      stagger_total=0.0, min_hold=None, tail=0.0):
    """登場→静止→退出の配分を計算して dict で返す（全パターン共通）。

    - entrance: 1要素の登場秒数。0.25〜0.5秒の目安に収める（外れたら
      収めたうえで warnings に残す）。stagger_total は最後の要素が
      入り切るまでの遅延合計で、静止はその後から数える。
    - exit_style: EXIT_STYLES のいずれか。退出は登場以下になる。
      None なら退出なし（次シーンへ静止のまま渡す／エンドで止まる）。
    - duration: 尺が決まっている場合（ナレーションのシーン尺など）。
      静止 = duration - 登場合計 - 退出 - tail で、読書時間に
      足りなければ warnings に残す（尺は変えない。動画をスローしない）。
    - speech_duration: 発話秒数。duration 省略時は既存ルールの
      前0.2秒・後0.35秒パッドを足してシーン尺にする。
    - 返り値: entrance / entrance_total / settle_at（入り切る時刻）/
      hold（静止＝読む時間）/ reading_hold（目安）/ exit_at /
      exit_duration / duration / warnings。
    """
    warnings = []
    ent = float(entrance)
    if not 0.25 <= ent <= 0.5:
        clamped = max(0.25, min(0.5, ent))
        warnings.append(
            f"登場{ent:.2f}秒は目安0.25〜0.5秒の外なので{clamped:.2f}秒に収めた")
        ent = clamped
    stagger_total = max(0.0, min(0.8, float(stagger_total)))
    entrance_total = ent + stagger_total
    exit_dur = exit_duration(ent, ratio=exit_ratio) if exit_style else 0.0
    reading = reading_hold_seconds(_lines_text(text_or_lines))
    if min_hold is not None:
        reading = max(reading, float(min_hold))
    tail = max(0.0, float(tail))
    if duration is None and speech_duration is not None:
        duration = float(speech_duration) + 0.2 + 0.35
    if duration is None:
        hold = reading
        duration = entrance_total + hold + exit_dur + tail
    else:
        duration = float(duration)
        hold = duration - entrance_total - exit_dur - tail
        if hold < 0:
            raise ValueError(
                f"duration {duration:.2f}秒では登場{entrance_total:.2f}秒＋"
                f"退出{exit_dur:.2f}秒が収まらない")
        # 発話がある場合は耳でも追えるので、静止の不足判定は
        # 発話尺の8割を下回ったときだけにする（尺は変えない）。
        need = min(reading, float(speech_duration) * 0.8) \
            if speech_duration is not None else reading
        if hold < need:
            warnings.append(
                f"静止{hold:.2f}秒が読書目安{reading:.2f}秒に足りない"
                "（文を分けるか尺を延ばす。登場・退出は読書時間に含めない）")
    return {
        "entrance": round(ent, 4),
        "entrance_total": round(entrance_total, 4),
        "settle_at": round(entrance_total, 4),
        "hold": round(hold, 4),
        "reading_hold": round(reading, 4),
        "exit_at": round(entrance_total + hold, 4) if exit_style else None,
        "exit_duration": round(exit_dur, 4),
        "duration": round(duration, 4),
        "warnings": warnings,
    }


def caption_safe_placement(size, box_w, box_h, face_box=None,
                           center_ratio=0.625, platform="reels"):
    """キャプション箱の安全ゾーン内配置 (x, y, rect) を返す。

    Reels目安（上14%・下35%・左右各6%を空ける）の内側で、箱の中心を
    画面上から約60〜65%（既定62.5%）に置く。箱が大きい場合は安全帯の
    下端に収まる位置まで上げる。face_box（正規化）があれば顔ガードと
    両方満たす位置を探し、目標位置に近い順にずらす。どこにも置け
    なければ ValueError（箱を小さくするか文を分ける）。
    """
    w, h = size
    zone = platform_safe_zone(size, platform)
    box_w = min(float(box_w), zone[2] - zone[0])
    box_h = float(box_h)
    if box_h > zone[3] - zone[1]:
        raise ValueError("キャプション箱が安全ゾーンの高さを超えている"
                         "（行数を減らすか文字を小さくする）")
    x = (zone[0] + zone[2] - box_w) / 2
    target_y = h * center_ratio - box_h / 2
    lo, hi = zone[1], zone[3] - box_h
    candidates = [max(lo, min(hi, target_y))]
    step = 4.0
    y = lo
    while y <= hi:
        candidates.append(y)
        y += step
    candidates.append(hi)
    candidates.sort(key=lambda v: abs(v - target_y))
    for cand in candidates:
        rect = (x, cand, x + box_w, cand + box_h)
        if face_box is None or not overlaps_face(rect, face_box, size):
            return int(x), int(cand), rect  # 切り捨てて安全帯の下端を超えない
    raise ValueError("安全ゾーンと顔ガードを両方満たす位置がない"
                     "（箱を小さくするか文を分ける）")


# ---- 退出の標準化 -------------------------------------------------------------
# 出典は docs/motion_graphics_sources_2026-12-21.md 第2弾。
# 退出は登場より情報が少ないので、登場の0.6〜0.8倍の速さで加速して去る。
# 次シーンへ渡すときは軸・方向・速度をそろえ、動きの途中で重ねる。

EXIT_STYLES = ("fade", "rise_out", "sink_out", "mask_sink",
               "slide_left", "slide_right", "scale_down",
               "blur_out", "zoom_through")


def exit_duration(entrance_seconds, ratio=0.7, min_seconds=0.12,
                  max_seconds=0.45):
    """登場時間から退出時間の目安を返す（既定は登場の0.7倍）。"""
    if entrance_seconds <= 0:
        raise ValueError("entrance_seconds は正の数で指定する")
    if not 0.4 <= ratio <= 1.0:
        raise ValueError("ratio は0.4〜1.0で指定する（目安0.6〜0.8）")
    return max(min_seconds, min(max_seconds, entrance_seconds * ratio))


def exit_transform(style, p):
    """退出の型と進行度 p(0..1) から変形量を返す。

    dx/dy は画面幅・高さに対する比率、blur は720px幅換算のpx。
    イージングは呼び出し側で exit（加速）を通してから渡す前提で、
    ここでは p をそのまま形に写す。
    """
    if style not in EXIT_STYLES:
        raise ValueError(f"未知の退出スタイル: {style!r}（選択肢: {EXIT_STYLES}）")
    p = clamp01(p)
    out = {"dx": 0.0, "dy": 0.0, "scale": 1.0, "alpha": 1.0 - p, "blur": 0.0}
    if style == "rise_out":
        out["dy"] = -0.07 * p
    elif style in ("sink_out", "mask_sink"):
        out["dy"] = 0.055 * p
    elif style == "slide_left":
        out["dx"] = -0.14 * p
    elif style == "slide_right":
        out["dx"] = 0.14 * p
    elif style == "scale_down":
        out["scale"] = 1.0 - 0.14 * p
    elif style == "blur_out":
        out["blur"] = 10.0 * p
    elif style == "zoom_through":
        # 画面の奥へ押し込む退出。次シーンも拡大方向で受けると方向がそろう
        out["scale"] = 1.0 + 0.28 * p
    return out


def _exit_at(t, exit_at, exit_dur, style, delay=0.0):
    """時刻 t の退出変形。退出前は恒等、退出後は alpha=0。"""
    if style is None or exit_at is None:
        return {"dx": 0.0, "dy": 0.0, "scale": 1.0, "alpha": 1.0, "blur": 0.0}
    span = max(0.05, exit_dur - delay)
    p = clamp01((t - exit_at - delay) / span)
    return exit_transform(style, get_easing("exit")(p))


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
                  stagger=0.45, start=0.25, line_size=104, accent_last=True,
                  easing="pop", exit_style=None, exit_at=None,
                  exit_dur=0.35):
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
            e = get_easing(easing)(p)
            y = top + (i + 0.5) * line_h * scale + (1 - e) * 90 * scale
            ex = _exit_at(t, exit_at, exit_dur, exit_style,
                          delay=stagger_delay(i, len(layers), step=0.05))
            lay = layer
            if ex["blur"]:
                lay = layer.filter(ImageFilter.GaussianBlur(
                    ex["blur"] * scale * w / 720))
            _place(img, lay,
                   (w / 2 + ex["dx"] * w, y + ex["dy"] * h),
                   scale=scale * (0.6 + 0.4 * e) * ex["scale"],
                   alpha=clamp01(p * 2.5) * ex["alpha"])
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


def _mask_rise_scene(lines, theme, font, size, bg_path=None, face_box=None,
                     stagger=0.12, start=0.15, line_size=96,
                     accent_last=True, easing="enter", blur=6,
                     exit_style=None, exit_at=None, exit_dur=0.35):
    """行がマスク（見えない水平の窓）の下からせり上がる。

    回転も拡大もしない純粋な縦移動＋任意のぼけ収束。bounce_lines の
    遊びに対して、こちらは編集的で上品な登場。静止状態を先に完成させ、
    登場は短く、残りは読む時間にする。
    """
    w, h = size
    bg = _background(theme, size, bg_path)
    ease = get_easing(easing)
    els = []
    for i, spec in enumerate(lines):
        color = theme["accent"] if (accent_last and i == len(lines) - 1
                                    and len(lines) > 1) else theme["ink"]
        els.append(_element(spec, color, font, line_size, w - 90))
    layers = [_text_layer(el, size) for el in els]
    line_h = max(s[1] for _, s in layers) * 1.3
    block_h = line_h * len(els)
    cy, scale = _block_center_y(face_box, size, block_h)
    top = cy - block_h * scale / 2

    def frame(t):
        img = bg.copy()
        for i, (layer, (_, th)) in enumerate(layers):
            delay = stagger_delay(i, len(layers), step=stagger)
            p = clamp01((t - start - delay) / 0.55)
            if p <= 0:
                continue
            e = ease(p)
            y = top + (i + 0.5) * line_h * scale
            # マスク: 行の定位置を窓とし、文字は窓の下からせり上がる。
            # 窓の外は切り取るので、文字は定位置の行から生えて見える。
            ex = _exit_at(t, exit_at, exit_dur, exit_style,
                          delay=stagger_delay(i, len(layers), step=0.05))
            if ex["alpha"] <= 0:
                continue
            dy = (1 - e) * line_h * scale + ex["dy"] * h
            lay = layer
            total_blur = (blur * (1 - p) if blur and p < 1.0 else 0) \
                + ex["blur"] * w / 720
            if total_blur:
                lay = layer.filter(
                    ImageFilter.GaussianBlur(total_blur * scale))
            if ex["alpha"] < 1.0:
                lay = with_alpha(lay, ex["alpha"])
            bbox = lay.getbbox()
            if bbox is None:
                continue
            crop = lay.crop(bbox)
            if scale != 1.0:
                crop = crop.resize(
                    (max(1, int(crop.size[0] * scale)),
                     max(1, int(crop.size[1] * scale))), Image.LANCZOS)
            win_top = int(y - line_h * scale / 2)
            win_bottom = int(y + line_h * scale / 2)
            window = Image.new("RGBA", (w, max(1, win_bottom - win_top)),
                               (0, 0, 0, 0))
            window.alpha_composite(
                crop,
                (int(w / 2 - crop.size[0] / 2 + ex["dx"] * w),
                 int((win_bottom - win_top) / 2 - crop.size[1] / 2 + dy)))
            img.alpha_composite(window, (0, win_top))
        return img

    cues = [start + stagger_delay(i, len(layers), step=stagger)
            for i in range(len(layers))]
    return frame, cues


def _char_layers(text, theme, font, size, font_size, color=None):
    """1文字ごとの透明レイヤーと文字幅（tracking_in 用）。"""
    el = _element({"text": text}, color or theme["ink"], font,
                  font_size, size[0] - 60)
    probe = Image.new("RGBA", (10, 10))
    d = ImageDraw.Draw(probe)
    out = []
    for ch in text:
        layer = Image.new("RGBA", size, (0, 0, 0, 0))
        dd = ImageDraw.Draw(layer)
        cw = dd.textlength(ch, font=el["font"])
        bbox = dd.textbbox((0, 0), ch, font=el["font"])
        th = bbox[3] - bbox[1]
        dd.text(((size[0] - cw) / 2, (size[1] - th) / 2 - bbox[1]),
                ch, font=el["font"], fill=el["color"])
        out.append((layer, cw))
    return out, el


def _tracking_in_scene(text, sub_text, theme, font, size, bg_path=None,
                       face_box=None, font_size=110, tracking_from=0.32,
                       tracking_to=0.02, easing="enter"):
    """文字間が広い状態から締まって収まるタイトル。

    tracking はフォントサイズに対する比率（em）。広い字間から
    通常へ寄せながらフェードインする映画のタイトルカード型。
    1〜2行の短い言葉向け。長い文には使わない。
    """
    w, h = size
    bg = _background(theme, size, bg_path)
    ease = get_easing(easing)
    chars, el = _char_layers(text, theme, font, size, font_size)
    sub_layer = None
    if sub_text:
        sub_el = _element(sub_text, theme["sub"], font, 40, w - 120)
        sub_layer, _ = _text_layer(sub_el, size)
    block_h = h * 0.34
    cy, scale = _block_center_y(face_box, size, block_h)
    total_w = sum(cw for _, cw in chars)

    def frame(t, duration):
        img = bg.copy()
        p = ease(clamp01((t - 0.1) / max(0.4, duration * 0.55)))
        tracking = (tracking_from + (tracking_to - tracking_from) * p) \
            * el["size"]
        width = (total_w + tracking * max(0, len(chars) - 1)) * scale
        x = w / 2 - width / 2
        for layer, cw in chars:
            _place(img, layer, (x + cw * scale / 2, cy),
                   scale=scale, alpha=clamp01(p * 1.4))
            x += (cw + tracking) * scale
        if sub_layer is not None:
            p_sub = clamp01((t - duration * 0.55) / 0.5)
            if p_sub > 0:
                _place(img, sub_layer, (w / 2, cy + h * 0.11 * scale),
                       scale=scale, alpha=p_sub)
        return img

    return frame


def _count_up_scene(end_value, label, prefix, suffix, theme, font, size,
                    bg_path=None, face_box=None, start_value=0,
                    decimals=0, easing="enter"):
    """数字が数え上がって止まる。数字は大きく、説明は小さく。

    止まった数字が主役なので、数え上げは前半で終え、残りは静止して
    読ませる。桁区切りは3桁カンマ。
    """
    w, h = size
    bg = _background(theme, size, bg_path)
    ease = get_easing(easing)
    block_h = h * 0.4
    cy, scale = _block_center_y(face_box, size, block_h)
    label_layer = None
    if label:
        label_el = _element(label, theme["sub"], font, 44, w - 120)
        label_layer, _ = _text_layer(label_el, size)

    def fmt(v):
        if decimals:
            body = f"{v:,.{decimals}f}"
        else:
            body = f"{int(round(v)):,}"
        return f"{prefix}{body}{suffix}"

    # 最終表示でフォントを決め、途中で大きさが跳ねないようにする
    final_el = _element({"text": fmt(end_value), "color": theme["accent"]},
                        theme["accent"], font, 150, w - 90)

    def frame(t, duration):
        img = bg.copy()
        p = ease(clamp01((t - 0.15) / max(0.4, duration * 0.6)))
        value = start_value + (end_value - start_value) * p
        el = {"text": fmt(value), "color": theme["accent"],
              "font": final_el["font"], "size": final_el["size"]}
        layer, _ = _text_layer(el, size)
        # 止まる瞬間に小さく弾む（follow-through）
        settle = 1.0
        if p >= 1.0:
            q = clamp01((t - 0.15 - duration * 0.6) / 0.35)
            settle = 1.0 + 0.04 * math.sin(q * math.pi) * (1 - q)
        _place(img, layer, (w / 2, cy), scale=scale * settle,
               alpha=clamp01(t / 0.2))
        if label_layer is not None:
            p_label = clamp01((t - duration * 0.55) / 0.45)
            if p_label > 0:
                _place(img, label_layer, (w / 2, cy + h * 0.13 * scale),
                       scale=scale, alpha=p_label)
        return img

    return frame


def _hook_title_scene(lines, theme, font, size, bg_path=None, face_box=None,
                      line_size=108, accent_last=True):
    """フック用タイトル。1フレーム目から文字が見え、すぐ動く。

    最初の数秒で「何の動画か」を無音でも伝えるため、文字は最初から
    読める位置にあり、小さく沈む予備動作（anticipation）のあと
    パンチズームで寄って止まる。ロゴや挨拶を前に置かない。
    """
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
        # 0.00-0.12s 予備動作でわずかに沈み、0.12-0.45s で寄って止まる
        if t < 0.12:
            s = 1.0 - 0.03 * (t / 0.12)
        else:
            p = get_easing("enter")(clamp01((t - 0.12) / 0.33))
            s = 0.97 + 0.15 * p
            if p >= 1.0:  # 行き過ぎて戻る余韻
                q = clamp01((t - 0.45) / 0.4)
                s = 1.12 - 0.04 * get_easing("move")(q)
        for i, (layer, _) in enumerate(layers):
            y = top + (i + 0.5) * line_h * scale
            _place(img, layer, (w / 2, y), scale=scale * s, alpha=1.0)
        return img

    return frame



# ---- 言葉単位キャプション強調 -------------------------------------------------
# 出典は docs/motion_graphics_sources_2026-12-21.md 第2弾。
# 静止した字幕は話すより速く読み終わって飾りになる。言葉を発話に合わせて
# 追わせると読む速さが話す速さにそろい、無音でもリズムが伝わる。
# 強調は1文に1〜2語（名詞・数字）。全部強調すると何も強調していない。

def _chunk_japanese(text):
    """キーワード以外の部分を文節っぽい塊に割る（助詞・句読点の後で切る）。"""
    chunks, buf = [], ""
    for ch in text:
        buf += ch
        if len(buf) >= 3 and ch in "はがをにへとでも、":
            chunks.append(buf)
            buf = ""
        elif len(buf) >= 7:
            chunks.append(buf)
            buf = ""
    if buf:
        # 末尾の短い残りは前の塊へ付ける（1文字だけ浮かせない）
        if chunks and len(buf) <= 2:
            chunks[-1] += buf
        else:
            chunks.append(buf)
    return chunks


def split_caption_tokens(text, keywords=()):
    """文を言葉トークンに割る。keywords はそのまま1トークンにして印を付ける。

    返り値: [{"text": str, "keyword": bool}, ...]。時刻は付けない
    （normalize_caption_tokens / caption_tokens_from_narration_scene で付ける）。
    キーワードは名詞・数字を1文に1〜2語が目安。
    """
    text = str(text)
    keys = [k for k in dict.fromkeys(keywords) if k and k in text]
    if not keys:
        return [{"text": c, "keyword": False}
                for c in _chunk_japanese(text)]
    pattern = "(" + "|".join(re.escape(k) for k in
                               sorted(keys, key=len, reverse=True)) + ")"
    tokens = []
    for part in re.split(pattern, text):
        if not part:
            continue
        if part in keys:
            tokens.append({"text": part, "keyword": True})
        else:
            tokens += [{"text": c, "keyword": False}
                       for c in _chunk_japanese(part)]
    return tokens


def normalize_caption_tokens(tokens, start=0.2, speech_duration=2.0,
                             keywords=(), lead=1 / 30):
    """トークンに at/dur（秒）を付ける。

    at を持つトークンはそのまま使う（単語タイミングが取れた場合）。
    持たないものは文字数に比例して speech_duration へ配分する
    （ナレーション先行の文単位タイミングの内側の推定）。
    lead は発話よりわずかに先に出す量（1フレーム程度が自然に見える）。
    """
    toks = []
    for spec in tokens:
        tok = {"text": spec} if isinstance(spec, str) else dict(spec)
        tok["text"] = str(tok["text"])
        tok["keyword"] = bool(tok.get("keyword")
                              or tok["text"] in set(keywords))
        toks.append(tok)
    if not toks:
        raise ValueError("トークンが空です")
    weights = [max(1, len(t["text"])) for t in toks]
    total_w = sum(weights)
    cursor = float(start)
    for tok, weight in zip(toks, weights):
        span = speech_duration * weight / total_w
        if "at" not in tok:
            tok["at"] = round(max(0.0, cursor - lead), 3)
        tok.setdefault("dur", round(span, 3))
        cursor += span
    return toks


def caption_tokens_from_narration_scene(scene, keywords=()):
    """narration.py の plan の1シーンから、シーン内時刻付きトークンを作る。

    scene は plan["scenes"][i]（text / speech_start / speech_duration /
    scene_start）。at はシーン開始からの秒。1シーン1文の既存ルールのまま、
    文の内側を言葉単位で追わせるための受け口。
    """
    pad = float(scene.get("speech_start", 0.2)) \
        - float(scene.get("scene_start", 0.0))
    tokens = split_caption_tokens(scene["text"], keywords=keywords)
    return normalize_caption_tokens(
        tokens, start=pad,
        speech_duration=float(scene["speech_duration"]))


def caption_emphasis_check(tokens):
    """強調の付けすぎを点検し、警告文のリストを返す（空なら問題なし）。"""
    toks = [{"text": t} if isinstance(t, str) else t for t in tokens]
    keys = [t for t in toks if t.get("keyword")]
    warnings = []
    if not keys:
        warnings.append("キーワードがありません。意味を担う名詞・数字を"
                        "1〜2語だけ強調すると伝わります")
    if len(keys) > 2:
        warnings.append(f"キーワードが{len(keys)}語あります。"
                        "1文に1〜2語まで（全部強調すると何も強調していない）")
    total = sum(len(t["text"]) for t in toks) or 1
    ratio = sum(len(t["text"]) for t in keys) / total
    if ratio > 0.4:
        warnings.append(f"強調部分が全文の{ratio:.0%}です。40%以下が目安")
    return warnings


def _keyword_caption_scene(tokens, theme, font, size, bg_path=None,
                           face_box=None, style="karaoke", line_size=74,
                           exit_style=None, exit_at=None, exit_dur=0.3):
    """言葉を発話に合わせて追い、キーワードだけ色・大きさで強調する。

    style:
      karaoke   全文が見えていて、未読は薄く、今の言葉が濃くなる
      pop       言葉が話すのに合わせて現れる（先読みできない）
      highlight 全文は最初から読め、キーワードが到達時に色づいて残る
    今のキーワードは0.25秒ほど弾んで（1.0→約1.18→1.0）下線が付く。
    周りの言葉は止めたままにする（階層を壊さない）。
    """
    if style not in ("karaoke", "pop", "highlight"):
        raise ValueError(f"未知のキャプション形式: {style!r}"
                         "（karaoke/pop/highlight）")
    w, h = size
    bg = _background(theme, size, bg_path)
    # 行数3以内に収まるまで文字を小さくする
    font_size = line_size
    while True:
        probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
        font_obj = fit_font("あ", jp_font_path(font), w, font_size,
                            min_size=18)
        widths = [probe.textlength(t["text"], font=font_obj)
                  for t in tokens]
        lines, cur, cur_w = [], [], 0.0
        for i, tw in enumerate(widths):
            if cur and cur_w + tw > w - 90:
                lines.append(cur)
                cur, cur_w = [], 0.0
            cur.append(i)
            cur_w += tw
        if cur:
            lines.append(cur)
        if len(lines) <= 3 or font_size <= 34:
            break
        font_size = int(font_size * 0.88)
    # トークンごとに透明レイヤー（通常色／強調色／薄色）
    layers = []
    for tok in tokens:
        variants = {}
        for name, color in (("ink", theme["ink"]),
                            ("accent", theme["accent"]),
                            ("dim", theme["sub"])):
            el = {"text": tok["text"], "color": color,
                  "font": font_obj, "size": font_obj.size}
            variants[name] = _text_layer(el, size)
        layers.append(variants)
    line_h = font_obj.size * 1.32
    block_h = line_h * len(lines)
    cy, scale = _block_center_y(face_box, size, block_h, default_ratio=0.56)
    top = cy - block_h * scale / 2
    positions = {}
    for row, line in enumerate(lines):
        line_w = sum(widths[i] for i in line) * scale
        x = w / 2 - line_w / 2
        for i in line:
            positions[i] = (x + widths[i] * scale / 2,
                            top + (row + 0.5) * line_h * scale)
            x += widths[i] * scale

    def frame(t):
        img = bg.copy()
        ex = _exit_at(t, exit_at, exit_dur, exit_style)
        if ex["alpha"] <= 0:
            return img
        for i, tok in enumerate(tokens):
            at, dur = float(tok["at"]), float(tok["dur"])
            state = "past" if t >= at + dur else \
                ("active" if t >= at else "future")
            if style == "pop" and state == "future":
                continue
            if tok["keyword"] and (state == "active" or
                                   (style == "highlight"
                                    and state == "past")):
                variant = "accent"
            elif style == "karaoke" and state == "future":
                variant = "dim"
            else:
                variant = "ink"
            alpha = 0.45 if (style == "karaoke"
                             and state == "future") else 1.0
            s = scale
            if state == "active":
                local = t - at
                if style == "pop":
                    s *= 0.7 + 0.3 * ease_out_back(clamp01(local / 0.18))
                    alpha *= clamp01(local / 0.08)
                if tok["keyword"]:
                    # 弾みは短く。止まった強調色が本番
                    s *= 1.0 + 0.18 * math.sin(
                        math.pi * clamp01(local / 0.25))
            layer, (tw, th) = layers[i][variant]
            lay = layer
            if ex["blur"]:
                lay = layer.filter(ImageFilter.GaussianBlur(
                    ex["blur"] * scale * w / 720))
            cx, cyy = positions[i]
            _place(img, lay,
                   (cx + ex["dx"] * w, cyy + ex["dy"] * h),
                   scale=s * ex["scale"], alpha=alpha * ex["alpha"])
            if state == "active" and tok["keyword"]:
                d = ImageDraw.Draw(img)
                uw = tw * scale * clamp01((t - at) / 0.18)
                uy = cyy + th * scale * 0.62 + ex["dy"] * h
                d.rounded_rectangle(
                    [cx - uw / 2 + ex["dx"] * w, uy,
                     cx + uw / 2 + ex["dx"] * w, uy + max(3, 7 * scale)],
                    radius=3, fill=theme["accent"])
        return img

    cues = [{"at": float(tok["at"]), "kind": "pop", "volume": 0.22}
            for tok in tokens if tok["keyword"]]
    return frame, cues


# ---- 退出・受け渡し ------------------------------------------------------------
def _line_block(lines, theme, font, size, line_size=96, accent_last=True,
                face_box=None):
    """行ブロックのレイヤーと定位置（exit_lines / scene_handoff 共通）。"""
    w, h = size
    els = []
    for i, spec in enumerate(lines):
        color = theme["accent"] if (accent_last and i == len(lines) - 1
                                    and len(lines) > 1) else theme["ink"]
        els.append(_element(spec, color, font, line_size, w - 90))
    layers = [_text_layer(el, size) for el in els]
    line_h = max(s[1] for _, s in layers) * 1.3
    block_h = line_h * len(els)
    cy, scale = _block_center_y(face_box, size, block_h)
    top = cy - block_h * scale / 2
    pos = [(w / 2, top + (i + 0.5) * line_h * scale)
           for i in range(len(els))]
    return layers, pos, scale


def _exit_lines_scene(lines, theme, font, size, bg_path=None, face_box=None,
                      style="rise_out", exit_at=1.6, exit_dur=0.35,
                      stagger=0.05, reverse=False, line_size=96,
                      accent_last=True):
    """静止して読ませた行が、標準化した退出の型で去る。

    登場は済んでいる前提（静止状態から始まる）。行は少しずつずらして
    去り、全部が同じフレームで消えない。reverse で下の行から去る。
    """
    w, h = size
    bg = _background(theme, size, bg_path)
    layers, pos, scale = _line_block(lines, theme, font, size,
                                     line_size, accent_last, face_box)
    n = len(layers)

    def frame(t):
        img = bg.copy()
        for i, (layer, _) in enumerate(layers):
            order = (n - 1 - i) if reverse else i
            ex = _exit_at(t, exit_at, exit_dur, style,
                          delay=stagger_delay(order, n, step=stagger))
            if ex["alpha"] <= 0:
                continue
            lay = layer
            if ex["blur"]:
                lay = layer.filter(ImageFilter.GaussianBlur(
                    ex["blur"] * scale * w / 720))
            _place(img, lay,
                   (pos[i][0] + ex["dx"] * w, pos[i][1] + ex["dy"] * h),
                   scale=scale * ex["scale"], alpha=ex["alpha"])
        return img

    return frame


def _scene_handoff_scene(lines_a, lines_b, theme, font, size,
                         bg_path=None, face_box=None, style="rise",
                         switch_at=None, move_dur=0.5, overlap=0.4,
                         line_size=96):
    """前シーンの退出と次シーンの登場を重ねて受け渡す。

    軸・方向・速度をそろえる（rise なら A は上へ去り、B は下から
    同じ速さで上がってくる）。B は A の退出が overlap 割進んだ所で
    入り始め、動きの途中で重なる。静止→静止の継ぎ目は間延びする。
    style: rise / slide_left / zoom / fade_blur
    """
    if style not in ("rise", "slide_left", "zoom", "fade_blur"):
        raise ValueError(f"未知の受け渡し形式: {style!r}"
                         "（rise/slide_left/zoom/fade_blur）")
    if not 0.0 <= overlap <= 0.8:
        raise ValueError("overlap は0〜0.8で指定する（目安0.3〜0.5）")
    w, h = size
    bg = _background(theme, size, bg_path)
    layers_a, pos_a, scale_a = _line_block(lines_a, theme, font, size,
                                           line_size, True, face_box)
    layers_b, pos_b, scale_b = _line_block(lines_b, theme, font, size,
                                           line_size, True, face_box)
    b_start = switch_at + move_dur * overlap
    # 退出は加速、登場は減速。距離と時間をそろえると速度が引き継がれる
    exit_style = {"rise": "rise_out", "slide_left": "slide_left",
                  "zoom": "zoom_through", "fade_blur": "blur_out"}[style]

    def frame(t):
        img = bg.copy()
        for i, (layer, _) in enumerate(layers_a):
            ex = _exit_at(t, switch_at, move_dur, exit_style,
                          delay=stagger_delay(i, len(layers_a), step=0.04))
            if ex["alpha"] <= 0:
                continue
            lay = layer
            if ex["blur"]:
                lay = layer.filter(ImageFilter.GaussianBlur(
                    ex["blur"] * scale_a * w / 720))
            _place(img, lay,
                   (pos_a[i][0] + ex["dx"] * w,
                    pos_a[i][1] + ex["dy"] * h),
                   scale=scale_a * ex["scale"], alpha=ex["alpha"])
        p_b = clamp01((t - b_start) / move_dur)
        if p_b > 0:
            e = get_easing("enter")(p_b)
            for i, (layer, _) in enumerate(layers_b):
                delay = stagger_delay(i, len(layers_b), step=0.04)
                pi = get_easing("enter")(
                    clamp01((t - b_start - delay)
                            / max(0.05, move_dur - delay)))
                dx = dy = 0.0
                s = scale_b
                lay = layer
                if style == "rise":
                    dy = (1 - pi) * 0.07 * h
                elif style == "slide_left":
                    dx = (1 - pi) * 0.14 * w
                elif style == "zoom":
                    s = scale_b * (0.86 + 0.14 * pi)
                elif style == "fade_blur" and pi < 1.0:
                    lay = layer.filter(ImageFilter.GaussianBlur(
                        10 * (1 - pi) * scale_b * w / 720))
                _place(img, lay,
                       (pos_b[i][0] + dx, pos_b[i][1] + dy),
                       scale=s, alpha=clamp01(pi * 1.6))
        return img

    return frame, b_start


# ---- 音（BGM・効果音・無音トラック） ------------------------------------------
# 第19弾: scratch の面・圧力。摩擦音は「何で・何の上を・どれだけ
# 押して」描くかで質感が変わる（粗い面ほど粒が荒く、圧力が高いほど
# 粒のコントラストと明るさが上がる）。面は paper（鉛筆・紙、既定で
# 従来通り）/ marker（フェルト芯。滑らかで中高域寄り、弱い squeak）/
# eraser（ゴム。柔らかく低域寄り、粒はゆっくり）。pressure 0〜1
# （既定0.5）で粒の深さと明るさだけを変え、RMS は volume 側で
# そろえるので大小関係（札より小さい）は圧力で崩れない。
SCRATCH_SURFACES = {
    "paper": {"fine": 12, "coarse": 240, "grain": 480,
              "grain_depth": 0.7, "squeak": 0.0},
    "marker": {"fine": 6, "coarse": 160, "grain": 720,
               "grain_depth": 0.35, "squeak": 0.18},
    "eraser": {"fine": 48, "coarse": 480, "grain": 1200,
               "grain_depth": 0.5, "squeak": 0.0},
}


def scratch_surface_params(surface="paper", pressure=0.5):
    """scratch の面・圧力から合成パラメータを返す（第19弾）。

    surface は paper / marker / eraser（pencil は paper の別名）。
    pressure は0〜1に丸める。圧力が高いほど平滑化窓が狭く
    （明るく）粒が深くなる。未知の面は ValueError。
    """
    name = {"pencil": "paper"}.get(str(surface or "paper"),
                                   str(surface or "paper"))
    if name not in SCRATCH_SURFACES:
        raise ValueError(f"未知のscratch面: {surface!r}"
                         f"（{'/'.join(SCRATCH_SURFACES)}）")
    p = min(max(float(pressure), 0.0), 1.0)
    base = SCRATCH_SURFACES[name]
    bright = 1.6 - 1.2 * p  # 圧力0で窓1.6倍（暗い）、1で0.4倍（明るい）
    return {
        "surface": name, "pressure": p,
        "fine": max(2, int(round(base["fine"] * bright))),
        "coarse": max(8, int(round(base["coarse"] * bright))),
        "grain": int(base["grain"]),
        "grain_depth": base["grain_depth"] * (0.5 + p),
        "squeak": base["squeak"] * (0.4 + 0.6 * p),
    }


def _synth_sfx_wav(path, duration, cues, sample_rate=48000):
    """効果音キューを合成した wav を書く。cue が無ければ明示的な無音。

    cues: [{"at": 秒, "kind": "pop"|"whoosh"|"chime"|"riser"|"impact"
           |"scratch", "volume": 0-1, "length": 秒（riser用、既定0.8）}]
    scratch は鉛筆・ペンの摩擦音（第18弾）。線を描く速さに音量が
    従う形で、注釈マークの登場・erase退出に明示指定で使う。
    "surface": "paper"|"marker"|"eraser" と "pressure": 0-1 で
    面・圧力の質感を分けられる（第19弾、既定 paper・0.5）。
    whoosh は "pitch_glide_semitones"（符号付き半音数）で明るさの
    グライドを付けられる（第12弾。正=上昇、負=下降、0=中立）。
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
        if kind == "scratch":
            # 第18弾: 鉛筆が紙を擦る摩擦音。摩擦音は描く速さで
            # 聞こえ方が決まるので、音量は線の速度（始まりと
            # 終わりで遅く、途中が速い）に従わせ、ピークは
            # peak_ratio（注釈登場では描き終わり寄り0.85）に置く。
            # 紙の粒は帯域の狭いノイズ＋細かい音量の揺らぎで作る。
            # 声の下に置く小さい音なので、whooshより主張させない。
            length = float(cue.get("length", 0.45))
            length = min(max(length, 0.08), 2.0)
            peak_ratio = min(max(float(cue.get("peak_ratio", 0.85)),
                                 0.1), 0.95)
            m = max(2, int(length * sample_rate))
            # 第19弾: 面（paper/marker/eraser）と圧力で質感を分ける。
            # 既定 paper・pressure 0.5 は従来の合成と同一。
            sp = scratch_surface_params(cue.get("surface", "paper"),
                                        cue.get("pressure", 0.5))
            raw = rng.standard_normal(m).astype(np.float32)
            fine = np.convolve(raw, np.ones(sp["fine"]) / sp["fine"],
                               mode="same")
            coarse = np.convolve(raw,
                                 np.ones(sp["coarse"]) / sp["coarse"],
                                 mode="same")
            seg = (fine - coarse).astype(np.float32)
            grain = np.convolve(
                np.abs(rng.standard_normal(m).astype(np.float32)),
                np.ones(sp["grain"]) / sp["grain"], mode="same")
            grain = 0.65 + sp["grain_depth"] * grain / max(
                float(grain.max()), 1e-6)
            if sp["squeak"]:
                # marker の芯が紙で鳴る弱い squeak。速さに合わせて
                # 音程が少し上がり、圧力が高いほど目立つ。
                tt_sq = np.arange(m) / sample_rate
                freq = 2400 + 700 * np.linspace(0.0, 1.0, m)
                phase = 2 * math.pi * np.cumsum(freq) / sample_rate
                seg = seg + sp["squeak"] * np.sin(phase).astype(
                    np.float32) * float(np.abs(seg).mean() or 1.0) * 8
            tt = np.linspace(0.0, 1.0, m)
            env = np.where(
                tt < peak_ratio,
                np.sin(0.5 * math.pi * tt / peak_ratio) ** 1.5,
                np.cos(0.5 * math.pi
                       * (tt - peak_ratio) / (1.0 - peak_ratio)) ** 2)
            seg = seg * grain * env
            rms = float(np.sqrt(np.mean(seg ** 2))) or 1.0
            seg = seg / rms * vol * 0.22
        elif kind == "whoosh":
            # 第9弾: 長さとピーク位置を指定できる。転換ではピークを
            # ワイプ中央（apex）に置き、接近を長く・離脱を短くする
            # 非対称形（peak_ratio 既定0.5、転換では0.62目安）。
            length = float(cue.get("length", 0.35))
            length = min(max(length, 0.08), 2.0)
            peak_ratio = min(max(float(cue.get("peak_ratio", 0.5)),
                                 0.1), 0.9)
            m = max(2, int(length * sample_rate))
            seg = rng.standard_normal(m).astype(np.float32)
            # 第12弾: ピッチ方向分けはパンではなく明るさのグライドで
            # 表す。平滑化窓を時間変化させるとスペクトルの重心が
            # 上下し、モノラル・スマホ再生でも方向が残る（パンは
            # 小さいスピーカーやモノラルで消える）。音量は変えない。
            # pitch_glide_semitones は全体の移動量（正=上昇）で、
            # 中心を挟んで -glide/2 から +glide/2 へ動く。
            glide = float(cue.get("pitch_glide_semitones", 0.0))
            glide = min(max(glide, -12.0), 12.0)
            if glide:
                tt01 = np.linspace(0.0, 1.0, m)
                semi = -glide / 2 + glide * tt01
                window = 240.0 * 2.0 ** (-semi / 6.0)
                csum = np.concatenate([[0.0], np.cumsum(seg)])
                idx = np.arange(m)
                lo = np.maximum(0, (idx - window / 2).astype(int))
                hi = np.minimum(m, (idx + window / 2).astype(int) + 1)
                seg = ((csum[hi] - csum[lo]) / (hi - lo)).astype(np.float32)
            else:
                seg = np.convolve(seg, np.ones(240) / 240, mode="same")
            tt = np.linspace(0.0, 1.0, m)
            env = np.where(
                tt < peak_ratio,
                np.sin(0.5 * math.pi * tt / peak_ratio) ** 2,
                np.cos(0.5 * math.pi
                       * (tt - peak_ratio) / (1.0 - peak_ratio)) ** 2)
            seg = seg * env * vol * 2.2
        elif kind == "riser":
            # 出現の直前まで音程と音量が上がり、出現で止まる予備動作の音。
            # cue の at は開始時刻。終わり（=出現）に合わせて置くこと。
            m = int(float(cue.get("length", 0.8)) * sample_rate)
            tt = np.arange(m) / sample_rate
            freq = 300 + 900 * (tt / max(tt[-1], 1e-6)) ** 2
            phase = 2 * math.pi * np.cumsum(freq) / sample_rate
            env = np.linspace(0.05, 1.0, m) ** 2
            seg = np.sin(phase) * env * vol * 0.35
        elif kind == "impact":
            # 着地の重さ。低い唸り＋短い破裂。transient を着地フレームに合わせる。
            m = int(0.55 * sample_rate)
            tt = np.arange(m) / sample_rate
            seg = (np.sin(2 * math.pi * 72 * tt) * np.exp(-tt * 7)
                   + 0.6 * np.sin(2 * math.pi * 145 * tt) * np.exp(-tt * 12)
                   + 0.35 * rng.standard_normal(m).astype(np.float32)
                   * np.exp(-tt * 45)) * vol * 0.8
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
            # 声の区間だけ音楽を下げる（ducking）。voice_windows は
            # ナレーション plan の発話区間 [(開始, 終了), ...] を渡す。
            windows = bgm.get("voice_windows") if isinstance(bgm, dict) else None
            duck_db = float(bgm.get("duck_db", 15.0)) \
                if isinstance(bgm, dict) else 15.0
            vol_expr = bgm_ducking_expression(volume, windows, duck_db)
            vol_filter = (f"volume='{vol_expr}':eval=frame" if windows
                          else f"volume={volume}")
            fade = (f",afade=t=out:st={max(0.0, duration - fade_out)}"
                    f":d={fade_out}" if fade_out > 0 else "")
            # normalize=True で -14 LUFS / -1 dBTP 目安へ寄せる
            norm = ",loudnorm=I=-14:TP=-1:LRA=11" \
                if isinstance(bgm, dict) and bgm.get("normalize") else ""
            chain = (f"[2:a]atrim=0:{duration},{vol_filter}{fade}[bgm];"
                     f"[1:a][bgm]amix=inputs=2:duration=first:normalize=0"
                     f"{norm}[aout]")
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
                 theme=None, font=1, duration=None, fps=FPS, size=(W, H),
                 bg_path=None, face_box=None, stagger=0.45, line_size=104,
                 accent_last=True, easing="pop", exit_style=None,
                 sfx="auto", bgm=None):
    """大きな文字が1行ずつ弾んで登場する。

    lines は文字列か {"text","color","font","size"} のリスト。
    sfx="auto" で各行の登場に pop を置く。sfx=None で無音トラックのみ。
    exit_style を指定すると、最後に標準化した退出（EXIT_STYLES）で去る。
    退出時間は登場0.5秒の0.7倍。duration 省略時は plan_scene_timing で
    登場→静止（読書時間）→退出を自動配分する。
    """
    th = get_theme(theme)
    if duration is None:
        duration = plan_scene_timing(
            lines, entrance=0.5, exit_style=exit_style,
            stagger_total=stagger_delay(len(lines) - 1, len(lines),
                                         step=stagger))["duration"]
    exit_dur = exit_duration(0.5)
    frame, cues = _bounce_scene(
        lines, th, font, size, bg_path, face_box, stagger=stagger,
        line_size=line_size, accent_last=accent_last, easing=easing,
        exit_style=exit_style,
        exit_at=(duration - exit_dur) if exit_style else None,
        exit_dur=exit_dur)
    cue_list = ([{"at": c, "kind": "pop"} for c in cues]
                if sfx == "auto" else (sfx or []))
    if sfx == "auto" and exit_style:
        cue_list.append({"at": max(0.0, duration - exit_dur - 0.12),
                         "kind": "whoosh", "volume": 0.35})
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


def mask_rise_lines(out_path, lines=("まだ知らない私に、", "会いに来て。"),
                    theme=None, font=1, duration=None, fps=FPS, size=(W, H),
                    bg_path=None, face_box=None, stagger=0.12, line_size=96,
                    accent_last=True, easing="enter", blur=6,
                    exit_style=None, sfx="auto", bgm=None):
    """行がマスクの下からせり上がる登場（編集的・上品）。

    bounce_lines が遊びなら、こちらは静かな格。stagger は行間隔
    （0.08〜0.15秒目安、全体0.8秒で頭打ち）。duration 省略時は
    plan_scene_timing で登場→静止（読書時間）→退出を自動配分する。
    """
    th = get_theme(theme)
    if duration is None:
        duration = plan_scene_timing(
            lines, entrance=0.5, exit_style=exit_style,
            stagger_total=stagger_delay(len(lines) - 1, len(lines),
                                         step=stagger))["duration"]
    exit_dur = exit_duration(0.5)
    frame, cues = _mask_rise_scene(
        lines, th, font, size, bg_path, face_box, stagger=stagger,
        line_size=line_size, accent_last=accent_last, easing=easing,
        blur=blur, exit_style=exit_style,
        exit_at=(duration - exit_dur) if exit_style else None,
        exit_dur=exit_dur)
    cue_list = ([{"at": c + 0.4, "kind": "pop", "volume": 0.3}
                 for c in cues] if sfx == "auto" else (sfx or []))
    if sfx == "auto" and exit_style:
        cue_list.append({"at": max(0.0, duration - exit_dur - 0.12),
                         "kind": "whoosh", "volume": 0.35})
    return _render_with_audio(lambda i, t: frame(t), duration, out_path,
                              fps, cue_list, bgm)


def tracking_in(out_path, text="Nokia Lee", sub_text="ちなみに、全部AIです。",
                theme=None, font=1, duration=3.0, fps=FPS, size=(W, H),
                bg_path=None, face_box=None, font_size=110,
                tracking_from=0.32, tracking_to=0.02, easing="enter",
                sfx="auto", bgm=None):
    """文字間が広い状態から締まって収まるタイトルカード。

    短い言葉・ロゴ向け。sub_text は字間が収まった後に静かに出る。
    """
    th = get_theme(theme)
    frame = _tracking_in_scene(
        text, sub_text, th, font, size, bg_path, face_box,
        font_size=font_size, tracking_from=tracking_from,
        tracking_to=tracking_to, easing=easing)
    cue_list = ([{"at": max(0.0, duration * 0.55 - 0.8), "kind": "riser",
                  "length": 0.8, "volume": 0.4},
                 {"at": duration * 0.55, "kind": "chime", "volume": 0.4}]
                if sfx == "auto" else (sfx or []))
    return _render_with_audio(lambda i, t: frame(t, duration), duration,
                              out_path, fps, cue_list, bgm)


def count_up(out_path, end_value=100, label="", prefix="", suffix="",
             theme=None, font=1, duration=3.0, fps=FPS, size=(W, H),
             bg_path=None, face_box=None, start_value=0, decimals=0,
             easing="enter", sfx="auto", bgm=None):
    """数字が数え上がって止まる（実績・割合・件数の提示）。

    数字は大きくアクセント色、label は小さく下に。数え上げは
    duration の前半6割で終え、残りは静止して読ませる。
    """
    th = get_theme(theme)
    frame = _count_up_scene(
        end_value, label, prefix, suffix, th, font, size, bg_path,
        face_box, start_value=start_value, decimals=decimals,
        easing=easing)
    cue_list = ([{"at": 0.15 + duration * 0.6, "kind": "impact",
                  "volume": 0.5}] if sfx == "auto" else (sfx or []))
    return _render_with_audio(lambda i, t: frame(t, duration), duration,
                              out_path, fps, cue_list, bgm)


def hook_title(out_path, lines=("まだ知らない私に、", "会いに来て。"),
               theme=None, font=1, duration=None, fps=FPS, size=(W, H),
               bg_path=None, face_box=None, line_size=108,
               accent_last=True, sfx="auto", bgm=None):
    """冒頭フック用タイトル。1フレーム目から文字があり、すぐ動く。

    無音でも最初の数秒で内容が伝わる形。予備動作でわずかに沈んでから
    パンチズームで寄り、行き過ぎて戻って止まる。後ろに本編を続ける
    前提の短い尺（2秒前後）で使う。duration 省略時は登場0.45秒＋
    静止（読書目安、最低1.2秒）で自動配分する。
    """
    th = get_theme(theme)
    if duration is None:
        duration = plan_scene_timing(lines, entrance=0.45)["duration"]
    frame = _hook_title_scene(lines, th, font, size, bg_path, face_box,
                              line_size=line_size, accent_last=accent_last)
    cue_list = ([{"at": 0.12, "kind": "whoosh", "volume": 0.45},
                 {"at": 0.45, "kind": "impact", "volume": 0.4}]
                if sfx == "auto" else (sfx or []))
    return _render_with_audio(lambda i, t: frame(t), duration, out_path,
                              fps, cue_list, bgm)


def keyword_caption(out_path, tokens=None, text=None, keywords=(),
                    theme=None, font=1, duration=None, fps=FPS,
                    size=(W, H), bg_path=None, face_box=None,
                    style="karaoke", line_size=74, start=0.2,
                    speech_duration=None, exit_style=None,
                    sfx="auto", bgm=None):
    """発話に合わせて言葉を追い、キーワードだけ強調するキャプション。

    tokens は文字列／{"text","keyword","at","dur"} のリスト。
    text＋keywords でも渡せる（split_caption_tokens で割る）。
    at が無いトークンは start から speech_duration へ文字数比例で配分する。
    ナレーション付きは narration.py の plan から
    caption_tokens_from_narration_scene() で作ったトークンを渡す
    （1シーン1文、尺は発話に合わせる。動画をスローしない）。
    強調は1文に1〜2語（名詞・数字）。caption_emphasis_check() で点検できる。
    duration 省略時は最後の言葉の終わり＋0.7秒の保持。
    """
    if tokens is None:
        if text is None:
            raise ValueError("tokens か text のどちらかを指定する")
        tokens = split_caption_tokens(text, keywords=keywords)
    if duration is None:
        speech = speech_duration if speech_duration is not None else 2.4
        toks = normalize_caption_tokens(tokens, start=start,
                                        speech_duration=speech,
                                        keywords=keywords)
        duration = max(t["at"] + t["dur"] for t in toks) + 0.7
    else:
        speech = speech_duration if speech_duration is not None \
            else max(0.4, duration - start - 0.55)
        toks = normalize_caption_tokens(tokens, start=start,
                                        speech_duration=speech,
                                        keywords=keywords)
    th = get_theme(theme)
    exit_dur = exit_duration(0.5)
    exit_at = duration - exit_dur if exit_style else None
    frame, cues = _keyword_caption_scene(
        toks, th, font, size, bg_path, face_box, style=style,
        line_size=line_size, exit_style=exit_style, exit_at=exit_at,
        exit_dur=exit_dur)
    cue_list = cues if sfx == "auto" else (sfx or [])
    return _render_with_audio(lambda i, t: frame(t), duration, out_path,
                              fps, cue_list, bgm)


def exit_lines(out_path, lines=("まだ知らない私に、", "会いに来て。"),
               theme=None, font=1, duration=None, fps=FPS, size=(W, H),
               bg_path=None, face_box=None, style="rise_out",
               exit_at=None, entrance_seconds=0.5, exit_ratio=0.7,
               stagger=0.05, reverse=False, line_size=96,
               accent_last=True, sfx="auto", bgm=None):
    """静止して読ませた行が標準化した退出の型で去る。

    style は EXIT_STYLES（fade/rise_out/sink_out/mask_sink/slide_left/
    slide_right/scale_down/blur_out/zoom_through）。退出時間は
    entrance_seconds × exit_ratio（目安0.6〜0.8）で決まる。
    exit_at 省略時は静止＝読書目安（reading_hold_seconds）で自動配分する。
    登場は前シーンで済んでいる前提なので、ここでは静止から始まる。
    次シーンへ渡す場合は scene_handoff を使う。
    """
    if exit_at is None:
        exit_at = reading_hold_seconds(_lines_text(lines))
    exit_dur = exit_duration(entrance_seconds, ratio=exit_ratio)
    if duration is None:
        duration = exit_at + exit_dur + 0.2
    th = get_theme(theme)
    frame = _exit_lines_scene(
        lines, th, font, size, bg_path, face_box, style=style,
        exit_at=exit_at, exit_dur=exit_dur, stagger=stagger,
        reverse=reverse, line_size=line_size, accent_last=accent_last)
    cue_list = ([{"at": max(0.0, exit_at - 0.12), "kind": "whoosh",
                  "volume": 0.35}] if sfx == "auto" else (sfx or []))
    return _render_with_audio(lambda i, t: frame(t), duration, out_path,
                              fps, cue_list, bgm)


def scene_handoff(out_path, lines_a=("顔が、", "別人みたい。"),
                  lines_b=("マスターを直して、", "生成して、確かめる。"),
                  theme=None, font=1, duration=None, fps=FPS, size=(W, H),
                  bg_path=None, face_box=None, style="rise",
                  switch_at=None, move_dur=0.5, overlap=0.4,
                  line_size=96, sfx="auto", bgm=None):
    """前シーンの退出と次シーンの登場を重ねて受け渡す。

    style: rise（Aは上へ、Bは下から）/ slide_left（Aは左へ、Bは右から）/
    zoom（奥へ押し込んで次が寄る）/ fade_blur（ぼけて入れ替わる）。
    軸・方向・速度をそろえ、BはAの退出が overlap 割進んだ所で入る。
    効果音は1転換に1つ、Bの入りの少し前に whoosh を置く。
    switch_at 省略時はAの静止＝読書目安で自動配分し、duration 省略時は
    Bの登場＋静止（読書目安）まで取る。視覚変化は意味の切れ目に
    合わせるもので、固定間隔のカットを目標化しない。
    """
    th = get_theme(theme)
    if switch_at is None:
        switch_at = reading_hold_seconds(_lines_text(lines_a))
    frame, b_start = _scene_handoff_scene(
        lines_a, lines_b, th, font, size, bg_path, face_box, style=style,
        switch_at=switch_at, move_dur=move_dur, overlap=overlap,
        line_size=line_size)
    if duration is None:
        duration = b_start + move_dur + reading_hold_seconds(
            _lines_text(lines_b))
    cue_list = ([{"at": max(0.0, b_start - 0.12), "kind": "whoosh",
                  "volume": 0.4}] if sfx == "auto" else (sfx or []))
    return _render_with_audio(lambda i, t: frame(t), duration, out_path,
                              fps, cue_list, bgm)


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


# ---- 第4弾: 注釈・写真・ループ・表紙・音の設計 ------------------------------
# 出典は docs/motion_graphics_sources_2026-12-21.md 第4弾の節。

ANNOTATION_MARKS = ("underline", "circle", "arrow", "check")


def _wobbly_points(points, amp=2.0, seed=3):
    """手書き感のための小さな揺らぎ。決定的で再レンダリングしても同じ。"""
    out = []
    for i, (x, y) in enumerate(points):
        out.append((x + amp * math.sin(i * 1.7 + seed),
                    y + amp * math.cos(i * 1.3 + seed)))
    return out


def annotation_overlay_layer(size, rect, mark="underline", progress=1.0,
                             color=(240, 116, 36, 255), line_width=None):
    """対象矩形へ注釈マークだけを描く透明レイヤー（第5弾）。

    rect は正規化 [x0,y0,x1,y1]（全て1.5以下）かピクセル矩形。
    production レシピの annotation オーバーレイと annotation_marks の
    両方から使う。progress 0〜1 で手書き風に描かれていく。
    対象そのもの（文字・顔）には線を重ねず、下線は下、丸は周り、
    矢印は下から、チェックは右横に置く。
    """
    if mark not in ANNOTATION_MARKS:
        raise ValueError(f"未知の注釈マーク: {mark!r}（{ANNOTATION_MARKS}）")
    if len(rect) != 4:
        raise ValueError("rect は [x0,y0,x1,y1]")
    w, h = size
    x0, y0, x1, y1 = (float(v) for v in rect)
    if max(abs(x0), abs(y0), abs(x1), abs(y1)) <= 1.5:
        x0, x1 = x0 * w, x1 * w
        y0, y1 = y0 * h, y1 * h
    if x1 <= x0 or y1 <= y0:
        raise ValueError("rect は x0<x1、y0<y1 で指定する")
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    p = clamp01(progress)
    if p <= 0:
        return layer
    d = ImageDraw.Draw(layer)
    color = tuple(color)
    if len(color) == 3:
        color = color + (255,)
    width = int(line_width or max(5, int(9 * w / 720)))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    tw, th = x1 - x0, y1 - y0
    scale = w / 720
    if mark == "underline":
        y = y1 + max(8 * scale, th * 0.16)
        pts = [(x0 - 8 + (tw + 16) * i / 24,
                y + 3 * math.sin(i / 24 * math.pi)) for i in range(25)]
        pts = _partial_polyline(_wobbly_points(pts, 1.5), p)
        if len(pts) >= 2:
            d.line(pts, fill=color, width=width, joint="curve")
    elif mark == "circle":
        rx = tw / 2 + max(36 * scale, tw * 0.08)
        ry = th / 2 + max(30 * scale, th * 0.22)
        # 複数行の文字を囲むので楕円より四角寄り（superellipse）にする。
        # 楕円だと下の行の両端に線が食い込む。
        pts = []
        for i in range(61):
            ang = -math.pi / 2 + i / 60 * 2 * math.pi
            ca, sa = math.cos(ang), math.sin(ang)
            pts.append((cx + rx * math.copysign(abs(ca) ** 0.55, ca),
                        cy + ry * math.copysign(abs(sa) ** 0.55, sa)))
        pts = _partial_polyline(_wobbly_points(pts, 2.0), p)
        if len(pts) >= 2:
            d.line(pts, fill=color, width=width, joint="curve")
    elif mark == "check":
        r = max(32 * scale, th * 0.5)
        ccx = min(w * 0.92, x1 + r + 22 * scale)
        pts = _partial_polyline(_icon_points("check", ccx, cy, r), p)
        if len(pts) >= 2:
            d.line(pts, fill=color, width=width + 2, joint="curve")
    else:  # arrow: 下から対象の下辺を指す。文字・顔を横切らない
        tip = (cx - tw * 0.18, y1 + 10 * scale)
        start = (cx - tw * 0.42, min(h * 0.90, y1 + max(th * 1.4, h * 0.10)))
        pts = []
        for i in range(25):
            u = i / 24
            x = (1 - u) ** 2 * start[0] + 2 * (1 - u) * u * start[0] \
                + u ** 2 * tip[0]
            y = (1 - u) ** 2 * start[1] \
                + 2 * (1 - u) * u * (tip[1] + th * 0.55) \
                + u ** 2 * tip[1]
            pts.append((x, y))
        pts = _partial_polyline(_wobbly_points(pts, 1.5), p)
        if len(pts) >= 2:
            d.line(pts, fill=color, width=width, joint="curve")
        if p > 0.82 and len(pts) >= 2:
            a = math.atan2(tip[1] - pts[-2][1], tip[0] - pts[-2][0])
            arm = 28 * scale
            for da in (2.65, -2.65):
                d.line([tip, (tip[0] + arm * math.cos(a + da),
                              tip[1] + arm * math.sin(a + da))],
                       fill=color, width=width)
    return layer


def annotation_timing_check(marks, total_duration=None):
    """注釈マークの置き方の点検（第5弾）。警告文のリストを返す。

    marks は {"start","draw_duration","duration","color"} の列
    （start は全体時刻、duration は表示尺）。原則は出典メモ第5弾:
    描画0.3〜0.8秒、描き終わってから0.5秒以上保持、同時に複数を
    競わせない、30秒に3〜4個まで、注釈色は1色。
    """
    warnings = []
    items = []
    for i, m in enumerate(marks or []):
        start = float(m.get("start", 0))
        draw = float(m.get("draw_duration", 0.45))
        dur = float(m.get("duration", draw + 0.8))
        items.append((start, start + dur, m.get("color")))
        if not 0.3 <= draw <= 0.8:
            warnings.append(
                f"注釈{i + 1}の描画が{draw:.2f}秒（目安0.3〜0.8秒）")
        if dur - draw < 0.5:
            warnings.append(
                f"注釈{i + 1}の保持が{dur - draw:.2f}秒"
                "（描き終わってから0.5秒以上）")
        exit_dur = m.get("exit_duration")
        if exit_dur is not None and float(exit_dur) >= draw:
            warnings.append(
                f"注釈{i + 1}の退出が{float(exit_dur):.2f}秒で"
                f"描画{draw:.2f}秒以上です"
                "（退出は登場より短く・静かに）")
    items.sort()
    for (a0, a1, _), (b0, _b1, _c) in zip(items, items[1:]):
        if b0 < a1:
            warnings.append("注釈マークが同時に重なっています"
                            "（1ショットに1つ、順に出す）")
            break
    colors = {str(c) for _a, _b, c in items if c is not None}
    if len(colors) > 1:
        warnings.append("注釈色が複数あります（意味を覚えてもらうため1色）")
    span = float(total_duration or (items[-1][1] if items else 0))
    if span > 0 and len(items) > max(4, math.ceil(span / 30) * 4):
        warnings.append(
            f"注釈が{len(items)}個あります（30秒に3〜4個まで）")
    return warnings


def _annotation_scene(lines, theme, font, size, bg_path=None, face_box=None,
                      mark="underline", target=-1, line_size=92,
                      mark_at=0.35, mark_dur=0.45, duration=None,
                      exit_style="fade", exit_dur=None):
    if mark not in ANNOTATION_MARKS:
        raise ValueError(f"未知の注釈マーク: {mark!r}（{ANNOTATION_MARKS}）")
    bg = _background(theme, size, bg_path,
                     darken=0.35 if bg_path else 0.0)
    layers, pos, scale = _line_block(lines, theme, font, size, line_size,
                                     True, face_box)
    ti = target if target >= 0 else len(layers) + target
    if not 0 <= ti < len(layers):
        raise ValueError("target が lines の範囲外")
    tw, th = layers[ti][1]
    tw, th = tw * scale, th * scale
    cx, cy = pos[ti]
    rect = (cx - tw / 2, cy - th / 2, cx + tw / 2, cy + th / 2)

    # 第16弾: exit_style="erase" では最後に線を逆向きに消す。
    # 退出尺の既定は描画の0.7倍（0.22〜0.38秒）で、登場より短い。
    erase_dur = (float(exit_dur) if exit_dur is not None
                 else min(max(mark_dur * 0.7, 0.22), 0.38))

    def frame(t):
        img = bg.copy()
        # 文字は静止が本番。注釈だけが描かれ、周りは動かさない。
        for (layer, _), p in zip(layers, pos):
            _place(img, layer, p, scale=scale)
        p = get_easing("enter")(clamp01((t - mark_at) / mark_dur))
        alpha = 1.0
        if exit_style == "erase" and duration is not None:
            erase_p = clamp01((t - (duration - erase_dur)) / erase_dur)
            if erase_p > 0:
                p = min(p, 1.0 - erase_p ** 2)
                alpha = 1 - clamp01((erase_p - 0.7) / 0.3)
        if p > 0 and alpha > 0:
            layer = annotation_overlay_layer(
                size, rect, mark=mark, progress=p,
                color=theme["accent"])
            if alpha < 1.0:
                a = layer.getchannel("A").point(
                    lambda v: int(v * alpha))
                layer.putalpha(a)
            img.alpha_composite(layer)
        return img

    return frame


def annotation_marks(out_path, lines=("顔が、", "別人みたい。"),
                     theme=None, font=1, duration=None, fps=FPS,
                     size=(W, H), bg_path=None, face_box=None,
                     mark="underline", target=-1, line_size=92,
                     mark_at=0.35, mark_dur=0.45, sfx="auto", bgm=None,
                     exit_style="fade", exit_dur=None, exit_sfx=False,
                     entrance_sfx=False):
    """注釈マーク（下線・丸・矢印・チェック）が描かれて要点を指す。

    1作品に注釈色は1色、マークは意味の切れ目に1つずつ。文字は静止させ、
    マークだけを0.3〜0.6秒で描いて保持する。写真の上に置く場合は
    bg_path と face_box を渡し、文字ブロックは顔を避ける。

    第16弾: exit_style="erase" で最後に線を逆向きに消す
    （退出尺の既定は描画の0.7倍）。exit_sfx=True の時だけ
    小さい退出swish（volume 0.06）が付き、型の指定が無ければ
    erase が既定になる。既定は従来通り消えずに終わる。
    """
    if exit_style not in ("fade", "erase"):
        raise ValueError(f"未知の注釈退出: {exit_style!r}（fade / erase）")
    if exit_sfx and exit_style == "fade":
        exit_style = "erase"
    th = get_theme(theme)
    if duration is None:
        duration = mark_at + mark_dur + reading_hold_seconds(
            _lines_text(lines))
    frame = _annotation_scene(lines, th, font, size, bg_path, face_box,
                              mark=mark, target=target,
                              line_size=line_size, mark_at=mark_at,
                              mark_dur=mark_dur, duration=duration,
                              exit_style=exit_style, exit_dur=exit_dur)
    # 第17弾: entrance_sfx 明示時は、描画完了にピークを置く
    # 小さい whoosh（volume 0.07）が従来の auto pop の代わりになる。
    if entrance_sfx:
        spec = entrance_sfx if isinstance(entrance_sfx, dict) else {}
        peak_at = mark_at + mark_dur
        length = float(spec.get(
            "length", min(max(mark_dur, 0.28), 0.55)))
        peak_ratio = float(spec.get("peak_ratio", 0.85))
        cue_list = [{
            "kind": str(spec.get("kind", "whoosh")),
            "volume": float(spec.get("volume", 0.07)),
            "length": length, "peak_ratio": peak_ratio,
            "at": max(0.0, peak_at - length * peak_ratio),
            "peak_at": peak_at, "source": "annotation",
            "phase": "entrance", "mark": mark,
        }] + (list(sfx) if isinstance(sfx, list) else [])
    else:
        cue_list = ([{"at": mark_at + mark_dur, "kind": "pop",
                      "volume": 0.3}]
                    if sfx == "auto" else list(sfx or []))
    if exit_sfx:
        spec = exit_sfx if isinstance(exit_sfx, dict) else {}
        edur = (float(exit_dur) if exit_dur is not None
                else min(max(mark_dur * 0.7, 0.22), 0.38))
        peak_at = duration - edur + edur * 0.65
        length = float(spec.get("length", min(max(edur, 0.18), 0.32)))
        cue_list.append({
            "kind": str(spec.get("kind", "whoosh")),
            "volume": float(spec.get("volume", 0.06)),
            "length": length, "peak_ratio": 0.7,
            "at": max(0.0, peak_at - length * 0.7),
            "peak_at": peak_at, "source": "annotation",
            "phase": "exit", "mark": mark,
        })
    return _render_with_audio(lambda i, t: frame(t), duration, out_path,
                              fps, cue_list, bgm)


def photo_drift_plan(source_size, size=(W, H), zoom=1.12):
    """写真ドリフトの解像度余裕と警告を返す。

    cover で切り取る場合、必要な倍率は出力と素材の比で決まる。
    zoom が素材の余裕を超えると最後のフレームが拡大補間になって甘くなる。
    """
    sw, sh = source_size
    w, h = size
    headroom = max(sw / w, sh / h) if sw and sh else 0.0
    # cover の実効倍率: 短い辺が制約になる
    cover_scale = max(w / sw, h / sh) if sw and sh else 0.0
    effective = cover_scale * zoom
    warnings = []
    if zoom > 1.25:
        warnings.append("zoom が1.25を超えるとカメラの動き自体が目立つ")
    if effective > 1.0:
        warnings.append(
            f"素材解像度が不足し約{effective:.2f}倍の拡大になる"
            "（出力より大きい写真を使う）")
    return {"headroom": headroom, "cover_scale": cover_scale,
            "effective_scale": effective, "warnings": warnings}


def drift_direction(index):
    """連続する写真で同じ動きを繰り返さないための方向ローテーション。"""
    return ("push", "pan_right", "pull", "pan_left",
            "push", "pan_up", "pull", "pan_down")[index % 8]


def _photo_source(photo_path, size, theme):
    if photo_path and os.path.exists(str(photo_path)):
        return Image.open(photo_path).convert("RGB")
    # 素材なしでも型を確認できる抽象背景（実制作では写真に差し替える）
    w, h = size
    arr = np.zeros((h, w, 3), dtype=np.float32)
    top = np.array(theme["ink"][:3], dtype=np.float32)
    bottom = np.array(theme["accent"][:3], dtype=np.float32)
    for y in range(h):
        arr[y, :, :] = top * (1 - y / h) + bottom * (y / h)
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img, "RGBA")
    for i, r in enumerate((0.42, 0.30, 0.19)):
        cx, cy = w * (0.30 + 0.18 * i), h * (0.30 + 0.10 * i)
        d.ellipse([cx - w * r, cy - w * r, cx + w * r, cy + w * r],
                  fill=(255, 255, 255, 42))
    return img


def _cover_crop(img, size, scale, anchor, pan=(0.0, 0.0)):
    """縦横比を変えず cover で切り取る。scale>=1、pan は画面比。"""
    w, h = size
    cover = max(w / img.size[0], h / img.size[1]) * scale
    nw, nh = max(w, int(img.size[0] * cover)), max(h, int(img.size[1] * cover))
    resized = img.resize((nw, nh), Image.LANCZOS)
    max_x, max_y = nw - w, nh - h
    x = int(max_x * clamp01(anchor[0]) + pan[0] * w)
    y = int(max_y * clamp01(anchor[1]) + pan[1] * h)
    x = min(max_x, max(0, x))
    y = min(max_y, max(0, y))
    return resized.crop((x, y, x + w, y + h))


def photo_drift(out_path, photo_path=None, lines=(), theme=None, font=1,
                duration=5.0, fps=FPS, size=(W, H), direction="push",
                zoom=1.12, pan=0.05, anchor=(0.5, 0.42), fit="cover",
                face_box=None, line_size=72, sfx=None, bgm=None):
    """写真を小さく寄る／引く／流す（Ken Burns 型）。

    動きは小さく: zoom は1.08〜1.15目安、pan は画面幅の3〜8%目安、
    ease-in-out で始まりと終わりを柔らかくする。方向は意味に合わせ、
    被写体（anchor）へ寄る／視線の先へ流す。fit="blur_pad" は
    縦横比の違う写真を伸ばさず、ぼかした拡大コピーで余白を埋める。
    lines を渡すと安全ゾーン配置のキャプションを重ねる
    （face_box があれば顔も避ける）。
    """
    if direction not in ("push", "pull", "pan_left", "pan_right",
                         "pan_up", "pan_down"):
        raise ValueError(f"未知の方向: {direction!r}")
    if fit not in ("cover", "blur_pad"):
        raise ValueError(f"未知の fit: {fit!r}（cover/blur_pad）")
    if not 1.0 < zoom <= 1.30:
        raise ValueError("zoom は1.0超〜1.30（目安1.08〜1.15）")
    if not 0 <= pan <= 0.10:
        raise ValueError("pan は0〜0.10（画面比、目安0.03〜0.08）")
    th = get_theme(theme)
    src = _photo_source(photo_path, size, th)
    w, h = size
    layers, pos, scale = ([], [], 1.0)
    panel = None
    if lines:
        # 写真の上では暗いパネルに白文字。テーマの ink のままだと沈む
        caption_theme = dict(th)
        caption_theme["ink"] = (255, 255, 255, 255)
        layers, pos, scale = _line_block(lines, caption_theme, font, size,
                                         line_size, True, face_box)
        # キャプションは安全帯の下寄りへ。文字ごとに透明レイヤーのまま重ねる
        block_h = max(s[1] for _, s in layers) * 1.3 * len(layers) * scale
        block_w = max(s[0] for _, s in layers) * scale
        _, _, rect = caption_safe_placement(size, block_w + 56,
                                            block_h + 44,
                                            face_box=face_box)
        cy = (rect[1] + rect[3]) / 2
        top = cy - block_h / 2
        line_h = block_h / len(layers)
        pos = [(w / 2, top + (i + 0.5) * line_h)
               for i in range(len(layers))]
        panel = rect

    def frame(t):
        p = get_easing("move")(clamp01(t / duration)) if duration else 1.0
        if direction == "push":
            sc, pn = 1.0 + (zoom - 1.0) * p, (0.0, 0.0)
        elif direction == "pull":
            sc, pn = zoom - (zoom - 1.0) * p, (0.0, 0.0)
        else:
            sc = max(zoom, 1.06)
            d = pan * (p - 0.5)
            pn = {"pan_right": (d, 0.0), "pan_left": (-d, 0.0),
                  "pan_down": (0.0, d), "pan_up": (0.0, -d)}[direction]
        if fit == "blur_pad":
            img = _cover_crop(src, size, 1.08, anchor).filter(
                ImageFilter.GaussianBlur(28)).convert("RGBA")
            fg = ImageOps.contain(src, (int(w * 0.94), int(h * 0.94)),
                                  Image.LANCZOS)
            fg = fg.resize((max(1, int(fg.size[0] * sc)),
                            max(1, int(fg.size[1] * sc))), Image.LANCZOS)
            img.alpha_composite(
                fg.convert("RGBA"),
                (int((w - fg.size[0]) / 2 + pn[0] * w),
                 int((h - fg.size[1]) / 2 + pn[1] * h)))
        else:
            img = _cover_crop(src, size, sc, anchor, pn).convert("RGBA")
        if panel is not None:
            overlay = Image.new("RGBA", size, (0, 0, 0, 0))
            d = ImageDraw.Draw(overlay)
            d.rounded_rectangle(panel, radius=28, fill=(0, 0, 0, 118))
            img.alpha_composite(overlay)
            for (layer, _), pp in zip(layers, pos):
                _place(img, layer, pp, scale=scale)
        return img

    return _render_with_audio(lambda i, t: frame(t), duration, out_path,
                              fps, sfx or [], bgm)


def loop_phase(t, duration):
    """ループ内の位相0〜1。最後のフレームは1.0の手前で、次が先頭に戻る。"""
    if duration <= 0:
        raise ValueError("duration は正の値")
    return (t / duration) % 1.0


def seam_difference(frame_a, frame_b):
    """先頭と末尾フレームの平均絶対差（0〜255）。小さいほど継ぎ目が見えない。"""
    a = np.asarray(frame_a.convert("RGB")).astype(np.float32)
    b = np.asarray(frame_b.convert("RGB")).astype(np.float32)
    if a.shape != b.shape:
        raise ValueError("同じ大きさのフレーム同士で比べる")
    return float(np.abs(a - b).mean())


def _seamless_loop_scene(lines, theme, font, size, style, line_size=96):
    if style not in ("orbit", "wrap", "pulse", "morph"):
        raise ValueError(f"未知のループ形式: {style!r}"
                         "（orbit/wrap/pulse/morph）")
    w, h = size
    bg = _background(theme, size)
    layers, pos, scale = _line_block(lines, theme, font, size, line_size)
    block_w = max(s[0] for _, s in layers) * scale
    block_h = max(s[1] for _, s in layers) * 1.3 * len(layers) * scale
    cx, cy = w / 2, pos[0][1] + block_h / 2 - max(
        s[1] for _, s in layers) * 0.65 * scale

    def frame(t, duration):
        img = bg.copy()
        ph = loop_phase(t, duration)
        layer = Image.new("RGBA", size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        accent, ink = theme["accent"], theme["ink"]
        if style == "wrap":
            # 右へ出た要素は左から入る。間隔が周期と割り切れるので閉じる
            for row, yy in enumerate((h * 0.20, h * 0.78)):
                for i in range(5):
                    x = ((i / 5 + ph * (1 if row == 0 else -1)) % 1.0) * w
                    r = 13 + 7 * ((i + row) % 3)
                    d.ellipse([x - r, yy - r, x + r, yy + r],
                              fill=accent if i % 2 else ink)
        elif style == "pulse":
            # 終わりで透明度が0に戻るので、再開で跳ねない
            for k in range(2):
                u = (ph + k * 0.5) % 1.0
                rx = min(w * 0.44, block_w * (0.58 + 0.30 * u))
                ry = block_h * (0.72 + 0.42 * u)
                alpha = int(190 * (1 - u) ** 1.5)
                d.rounded_rectangle(
                    [cx - rx, cy - ry, cx + rx, cy + ry], radius=42,
                    outline=accent[:3] + (alpha,), width=7)
        elif style == "morph":
            # 円→角丸四角→円。前半と後半が鏡像なので閉じる
            u = 1 - abs(1 - 2 * ph)
            exp = 2.0 + 3.2 * get_easing("move")(u)
            rx, ry = min(w * 0.44, block_w * 0.66), block_h * 0.86
            pts = []
            for i in range(97):
                a = i / 96 * 2 * math.pi
                ca, sa = math.cos(a), math.sin(a)
                pts.append((cx + rx * math.copysign(abs(ca) ** (2 / exp), ca),
                            cy + ry * math.copysign(abs(sa) ** (2 / exp), sa)))
            d.line(pts, fill=accent, width=8, joint="curve")
        else:  # orbit
            rx, ry = min(w * 0.44, block_w * 0.64), max(block_h * 0.88, h * 0.10)
            d.rounded_rectangle([cx - rx, cy - ry, cx + rx, cy + ry],
                                radius=44, outline=ink[:3] + (70,), width=4)
            for trail in range(7):
                u = (ph - trail * 0.012) % 1.0
                # 角丸矩形の周を近似する楕円軌道。速度は継ぎ目でも同じ
                a = -math.pi / 2 + u * 2 * math.pi
                x, y = cx + rx * math.cos(a), cy + ry * math.sin(a)
                r = max(4, 17 - trail * 2)
                alpha = 255 - trail * 34
                d.ellipse([x - r, y - r, x + r, y + r],
                          fill=accent[:3] + (alpha,))
        img.alpha_composite(layer)
        for (lay, _), pp in zip(layers, pos):
            _place(img, lay, pp, scale=scale)
        return img

    return frame


def seamless_loop(out_path, lines=("まだ知らない私に、", "会いに来て。"),
                  theme=None, font=1, duration=4.0, fps=FPS, size=(W, H),
                  style="orbit", line_size=96, sfx=None, bgm=None):
    """終わりが始まりにそのままつながるループ。

    文字は静止して読み続けられ、図形だけが周期運動する。最後のフレームは
    先頭の1つ手前で、先頭フレームを末尾に重複させない（重複は引っかかり
    になる）。音も継ぎ目で切れるため、既定は効果音なし＋明示的な無音
    トラック。BGM を使う場合は fade_out=0 にし、周期に合う曲を選ぶ。
    """
    th = get_theme(theme)
    frame = _seamless_loop_scene(lines, th, font, size, style,
                                 line_size=line_size)
    return _render_with_audio(lambda i, t: frame(t, duration), duration,
                              out_path, fps, sfx or [], bgm)


def looping_end_page_scene(logo_text="Nokia Lee",
                           sub_text="ちなみに、全部AIです。",
                           handle="@nokia_lee_", theme=None, font=1,
                           size=(W, H), style="orbit", line_size=96):
    """ループするエンドページの frame(t, period) を返す（第5弾）。

    ロゴ・一言・ハンドルは静止して読め、周りの図形だけが周期運動する。
    静止ロゴ＋暗転で終わらせず、最後の絵がそのまま次の再生の最初へ
    戻る形にする（終わりは2つ目のフック）。ロゴ文字は既定フォント4
    （Kaisei Decol、エンドページの焼き込み文字に限る既存ルール通り）。
    production の type="loop_end_card" セグメントもこれを使う。
    """
    th = get_theme(theme)
    lines = [{"text": logo_text, "font": 4, "size": line_size,
              "color": th["ink"]}]
    if sub_text:
        lines.append({"text": sub_text, "font": font, "size": 46,
                      "color": th["sub"]})
    if handle:
        lines.append({"text": handle, "font": font, "size": 46,
                      "color": th["accent"]})
    return _seamless_loop_scene(lines, th, font, size, style,
                                line_size=line_size)


def looping_end_page(out_path, logo_text="Nokia Lee",
                     sub_text="ちなみに、全部AIです。",
                     handle="@nokia_lee_", theme=None, font=1,
                     duration=4.0, fps=FPS, size=(W, H), style="orbit",
                     line_size=96, sfx=None, bgm=None):
    """終わりが始まりにつながるエンドページ単体クリップ。

    duration がそのままループ周期。先頭フレームを末尾に重複させない。
    音も継ぎ目で切れるため既定は効果音なし＋明示的な無音トラック。
    BGM を使う場合は周期に合う曲を fade_out=0 で。最後の言葉は
    最初の言葉へ戻る言い回し（コールバック）にすると継ぎ目が意味でも閉じる。
    """
    if duration <= 0:
        raise ValueError("duration は正の値")
    frame = looping_end_page_scene(logo_text, sub_text, handle, theme,
                                   font, size, style, line_size)
    return _render_with_audio(lambda i, t: frame(t, duration), duration,
                              out_path, fps, sfx or [], bgm)


def cover_text_check(lines):
    """表紙文字の点検。表紙は見出しで、文ではない。"""
    warnings = []
    texts = [str(x.get("text", x)) if isinstance(x, dict) else str(x)
             for x in lines]
    if len(texts) > 2:
        warnings.append("表紙の文字は2行まで（グリッドでは爪の大きさになる）")
    total = sum(len(t.replace(" ", "")) for t in texts)
    if total > 16:
        warnings.append(f"表紙の文字が{total}文字ある（目安16文字以下）")
    return warnings


def cover_frame(out_path, lines=("顔が、", "別人みたい。"), theme=None,
                font=1, size=(W, H), photo_path=None, face_box=None,
                sub_text=None, line_size=118):
    """表紙／カバー画像（静止画）を書き出す。

    顔と文字は中央の3:4帯と Reels 安全ゾーンの両方に収める
    （プロフィールグリッドの3:4切り取りでも切れない）。
    文字は少なく大きく、アクセント色は1色。動画の1フレーム目と
    同じ絵柄・同じ約束にすると、タップした人が裏切られない。
    """
    th = get_theme(theme)
    w, h = size
    if photo_path:
        img = _cover_crop(_photo_source(photo_path, size, th), size, 1.0,
                          (0.5, 0.42)).convert("RGBA")
        shade = Image.new("RGBA", size, (0, 0, 0, 92))
        img.alpha_composite(shade)
        text_theme = dict(th)
        text_theme["ink"] = (255, 255, 255, 255)
        text_theme["sub"] = (240, 240, 240, 255)
    else:
        img = _background(th, size)
        text_theme = th
    layers, pos, scale = _line_block(lines, text_theme, font, size,
                                     line_size, True, face_box)
    block_h = max(s[1] for _, s in layers) * 1.3 * len(layers) * scale
    block_w = max(s[0] for _, s in layers) * scale
    # 安全ゾーン配置（顔があれば顔ガードも両立）。中央3:4帯にも収める。
    # 収まらなければ文字を縮める（顔に被せるより小さい方がよい）
    while True:
        try:
            _, _, rect = caption_safe_placement(
                size, block_w + 40, block_h + 40, face_box=face_box)
            break
        except ValueError:
            if scale <= 0.45:
                raise
            scale *= 0.88
            block_h *= 0.88
            block_w *= 0.88
    cy = (rect[1] + rect[3]) / 2
    cy = min(max(cy, h * 0.125 + block_h / 2), h * 0.875 - block_h / 2)
    line_h = block_h / len(layers)
    pos = [(w / 2, cy - block_h / 2 + (i + 0.5) * line_h)
           for i in range(len(layers))]
    # アクセントの帯を1本だけ。文字の上、3:4帯の内側に置く
    d = ImageDraw.Draw(img)
    bar_w = w * 0.16
    bar_y = cy - block_h / 2 - h * 0.035
    d.rounded_rectangle([w / 2 - bar_w / 2, bar_y, w / 2 + bar_w / 2,
                         bar_y + max(6, h * 0.008)], radius=6,
                        fill=th["accent"])
    for (layer, _), pp in zip(layers, pos):
        _place(img, layer, pp, scale=scale)
    if sub_text:
        el = _element(sub_text, text_theme["sub"], font, 44, w - 120)
        layer, _ = _text_layer(el, size)
        _place(img, layer, (w / 2, cy + block_h / 2 + h * 0.045))
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    img.convert("RGB").save(out_path)
    return out_path


def mix_levels():
    """音の三層の目安（dB）。声が最優先で、他は声を避ける。"""
    return {"voice_peak_dbtp": -3.0, "music_under_voice_db": (-18.0, -12.0),
            "sfx_db": (-24.0, -18.0), "integrated_lufs": -14.0,
            "true_peak_dbtp": -1.0}


def ducking_gain(duck_db=15.0):
    """ダッキング量(dB)を倍率へ。声の間だけ音楽を12〜18dB下げる目安。"""
    if not 0 <= duck_db <= 24:
        raise ValueError("duck_db は0〜24（目安12〜18）")
    return 10 ** (-duck_db / 20)


def silence_before_payoff(cues, payoff_at, gap=0.35):
    """山場の直前に意図的な無音を作る。

    payoff_at の gap 秒前から payoff_at までの効果音を取り除く
    （payoff 自体の impact 等は残す）。無音は明示的な無音トラックの
    上で作るもので、音声トラック自体は消さない。
    """
    if gap < 0:
        raise ValueError("gap は0以上")
    return [c for c in (cues or [])
            if not (payoff_at - gap <= float(c.get("at", 0)) < payoff_at)]


def bgm_ducking_expression(base_volume, voice_windows, duck_db=15.0):
    """ffmpeg volume 用の式。声の区間だけ音楽を下げる。"""
    gain = ducking_gain(duck_db)
    if not voice_windows:
        return str(base_volume)
    cond = "+".join(f"between(t,{float(a)},{float(b)})"
                     for a, b in voice_windows)
    return (f"if({cond},{base_volume * gain:.6f},{base_volume})")


# ---- 章プログレス（第6弾） ---------------------------------------------------

def normalize_chapters(chapters):
    """章の指定を [{label,start,end}]（全体に対する割合）へそろえる。

    各章は {"label": ..., "until": 割合} か {"label": ..., "duration": 秒}
    か、ラベル文字列だけ（等分）。until は単調増加で最後が1、
    duration は重みとして正規化する。混在は不可。
    """
    items = list(chapters or [])
    if not items:
        raise ValueError("chapters を1件以上指定する")
    if all(isinstance(c, str) for c in items):
        n = len(items)
        return [{"label": c, "start": i / n, "end": (i + 1) / n}
                for i, c in enumerate(items)]
    if not all(isinstance(c, dict) for c in items):
        raise ValueError("chapters は文字列かオブジェクトでそろえる")
    if all("start" in c and "end" in c for c in items):
        return [{"label": str(c.get("label", "")),
                 "start": float(c["start"]), "end": float(c["end"])}
                for c in items]
    if all("until" in c for c in items):
        out, prev = [], 0.0
        for c in items:
            until = float(c["until"])
            if not prev < until <= 1.0:
                raise ValueError("chapters.until は単調増加で1以下にする")
            out.append({"label": str(c.get("label", "")),
                        "start": prev, "end": until})
            prev = until
        if abs(prev - 1.0) > 1e-6:
            raise ValueError("chapters.until の最後は1にする")
        return out
    if all("duration" in c for c in items):
        weights = [float(c["duration"]) for c in items]
        if any(w <= 0 for w in weights):
            raise ValueError("chapters.duration は正の数にする")
        total = sum(weights)
        out, cursor = [], 0.0
        for c, w in zip(items, weights):
            out.append({"label": str(c.get("label", "")),
                        "start": cursor / total,
                        "end": (cursor + w) / total})
            cursor += w
        return out
    raise ValueError("chapters は until か duration のどちらかでそろえる")


def progress_plan_check(chapters, total_duration=None):
    """章プログレスの置き方の点検（第6弾）。警告文のリストを返す。

    進捗バーは「手順・章がある」ことを伝える情報であって装飾ではない。
    章は2〜5個、ラベルは短く、1章が短すぎる場合は分ける意味が薄い。
    保持率が上がるという根拠は確認できていないので、入れるかどうかは
    自分の投稿で比べる前提（出典メモ第6弾）。
    """
    warnings = []
    try:
        norm = normalize_chapters(chapters)
    except (ValueError, TypeError) as exc:
        return [f"chapters が不正です: {exc}"]
    if len(norm) < 2:
        warnings.append("章が1つだけならプログレスバーは要りません"
                        "（伝える情報がない）")
    if len(norm) > 5:
        warnings.append(f"章が{len(norm)}個あります（目安2〜5個、"
                        "多いと読めない）")
    for i, ch in enumerate(norm):
        if len(ch["label"]) > 8:
            warnings.append(f"章{i + 1}のラベルが長いです"
                            f"（{ch['label']!r}、目安8文字まで）")
        if total_duration:
            span = (ch["end"] - ch["start"]) * float(total_duration)
            if span < 1.5:
                warnings.append(f"章{i + 1}が{span:.1f}秒しかありません"
                                "（分ける意味が薄い）")
    return warnings


def progress_segments_layer(size, chapters, progress, color=(240, 116, 36, 255),
                            track_color=(255, 255, 255, 110), label=False,
                            font=1, y_ratio=0.145, height=None):
    """章ごとに分かれた進捗バーの透明レイヤー（第6弾）。

    progress は全体に対する割合0〜1で、等速に進める（進捗は事実なので
    イージングで嘘をつけない。linear はループ専用という既存原則の
    例外として、ここは等速が正しい）。配置は Reels 安全ゾーンの
    上端すぐ内側（上14%を空ける）で、プレイヤーの操作部や
    キャプション帯（下35%）には置かない。label=True で現在の章を
    「2/3 ラベル」の小さな札でバーの下に出す。
    """
    w, h = size
    norm = normalize_chapters(chapters)
    p = clamp01(progress)
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x0, x1 = w * 0.06, w * 0.94
    y = h * float(y_ratio)
    bar_h = float(height or max(5, round(h * 0.006)))
    gap = max(4.0, w * 0.008)
    color = tuple(color) + ((255,) if len(color) == 3 else ())
    track = tuple(track_color) + ((255,) if len(track_color) == 3 else ())
    for ch in norm:
        sx = x0 + (x1 - x0) * ch["start"] + (gap / 2 if ch["start"] > 0 else 0)
        ex = x0 + (x1 - x0) * ch["end"] - (gap / 2 if ch["end"] < 1 else 0)
        if ex <= sx:
            continue
        d.rounded_rectangle([sx, y, ex, y + bar_h], radius=bar_h / 2,
                            fill=track)
        fill_end = sx + (ex - sx) * clamp01(
            (p - ch["start"]) / max(ch["end"] - ch["start"], 1e-9))
        if fill_end > sx + bar_h + 2:
            d.rounded_rectangle([sx, y, fill_end, y + bar_h],
                                radius=bar_h / 2, fill=color)
        elif fill_end > sx + 1:
            d.ellipse([sx, y, sx + bar_h, y + bar_h], fill=color)
    if label:
        idx = next((i for i, ch in enumerate(norm) if p < ch["end"]),
                   len(norm) - 1)
        text = f"{idx + 1}/{len(norm)}"
        if norm[idx]["label"]:
            text += f" {norm[idx]['label']}"
        try:
            font_path_ = jp_font_path(font)
        except (ValueError, IndexError):
            font_path_ = font
        fnt = load_font(font_path_, max(20, round(30 * w / 720)))
        tw = d.textlength(text, font=fnt)
        pad_x, pad_y = 14 * w / 720, 7 * w / 720
        bx, by = x0, y + bar_h + 10 * w / 720
        d.rounded_rectangle(
            [bx, by, bx + tw + pad_x * 2, by + fnt.size + pad_y * 2],
            radius=(fnt.size + pad_y * 2) / 2, fill=(22, 33, 62, 205))
        d.text((bx + pad_x, by + pad_y - fnt.size * 0.08), text,
               font=fnt, fill=(255, 255, 255, 255))
    return layer


def progress_segments(out_path, chapters=("顔", "直す", "投稿"),
                      lines=("マスターを直して、", "生成して、確かめる。"),
                      theme=None, font=1, duration=4.0, fps=FPS,
                      size=(W, H), label=True, sfx=None, bgm=None):
    """章プログレス付きの静止文字クリップ（第6弾、カタログ59）。

    手順・章がある作品でだけ使う。バーは全体尺に対する割合で等速に
    進み、文字は静止して読める。production では
    {"type": "progress_segments", "chapters": [...]} オーバーレイとして
    セグメントをまたいで同じ chapters を置く。
    """
    th = get_theme(theme)
    bg = _background(th, size)
    layers, pos, scale = _line_block(lines, th, font, size, 92, True, None)

    def frame(t):
        img = bg.copy()
        for (layer, _), pp in zip(layers, pos):
            _place(img, layer, pp, scale=scale)
        img.alpha_composite(progress_segments_layer(
            size, chapters, t / duration if duration > 0 else 0.0,
            color=th["accent"], track_color=th["ink"][:3] + (70,),
            label=label, font=font))
        return img

    return _render_with_audio(lambda i, t: frame(t), duration, out_path,
                              fps, sfx or [], bgm)


# ---- 名前・出典の札（第7弾） -------------------------------------------------
# 誰が話しているか／どこからの引用かは、本文テロップとは別の仕事。
# 同じ位置・同じ入り方で繰り返すと、視聴者は札の意味を覚える。
# 顔と安全ゾーンを避け、名前は大きく、肩書き・出典は小さく。

def _card_entrance_offset(direction, slide, size):
    """札の登場オフセット (dx, dy)（第14弾）。

    既定 from_left は従来通り左から大きく入る。from_right は右から、
    from_bottom / from_top は短い距離で縦に寄せる（札は小さい動き）。
    production の entrance_direction と同じ指定・同じ距離。
    """
    name = str(direction or "from_left")
    if name in ("from_right", "right"):
        return int((1 - slide) * size[0] * 0.72), 0
    if name in ("from_bottom", "bottom"):
        return 0, int((1 - slide) * size[1] * 0.16)
    if name in ("from_top", "top"):
        return 0, int((1 - slide) * -size[1] * 0.16)
    return int((1 - slide) * -size[0] * 0.72), 0


def _card_exit_offset(direction, leave, size):
    """札の退出オフセット (dx, dy)（第15弾）。

    既定 fade は動かさない（従来通り薄れるだけ）。to_bottom /
    to_top は登場（画面高16%）より小さい12%で、to_left /
    to_right は登場（画面幅72%）より小さい55%で去る。
    production の exit_direction と同じ指定・同じ距離。
    """
    name = str(direction or "fade")
    if name in ("to_right", "right"):
        return int(leave * size[0] * 0.55), 0
    if name in ("to_left", "left"):
        return int(leave * -size[0] * 0.55), 0
    if name in ("to_bottom", "bottom"):
        return 0, int(leave * size[1] * 0.12)
    if name in ("to_top", "top"):
        return 0, int(leave * -size[1] * 0.12)
    return 0, 0


def _card_frame_offset(entrance_direction, exit_direction, t, duration,
                       size, entrance=0.35):
    """札1枚分の登場＋退出オフセットと不透明度（第15弾）。

    登場は入り切って止まるのが本番、退出は登場の0.7倍尺で
    加速して去る。fade の時は従来通り最後0.25秒で薄れるだけ。
    """
    slide = get_easing("enter")(clamp01(t / entrance))
    dx, dy = _card_entrance_offset(entrance_direction, slide, size)
    fade_in = clamp01(t / 0.18)
    if str(exit_direction or "fade") in ("fade", "none"):
        fade_out = 1 - clamp01((t - (duration - 0.25)) / 0.25)
    else:
        exit_dur = min(max(entrance * 0.7, 0.18), 0.35)
        exit_p = clamp01((t - (duration - exit_dur)) / exit_dur)
        ex, ey = _card_exit_offset(exit_direction, exit_p ** 3, size)
        dx, dy = dx + ex, dy + ey
        fade_out = 1 - exit_p
    return dx, dy, min(fade_in, fade_out)


def lower_third_check(name, sub="", duration=None):
    """lower_third の置き方の点検。警告文のリストを返す。"""
    warnings = []
    if not str(name or "").strip():
        warnings.append("lower_thirdには名前が必要です")
    if len(str(name or "")) > 18:
        warnings.append("lower_thirdの名前が長いです（目安18文字まで）")
    if len(str(sub or "")) > 28:
        warnings.append("lower_thirdの補助行が長いです（目安28文字まで）")
    if duration is not None:
        hold = reading_hold_seconds(f"{name}{sub}")
        if float(duration) < 0.35 + hold + 0.25:
            warnings.append(
                f"lower_thirdの尺{duration:.1f}秒では登場・静止・退出が"
                f"足りません（目安{0.35 + hold + 0.25:.1f}秒以上）")
    return warnings


def _lower_third_layer(size, name, sub, theme, font=1, face_box=None):
    w, h = size
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    name_el = _element(name, theme["bg"], font, 54, w * 0.76)
    sub_el = _element(sub, theme["sub"], font, 34, w * 0.76) if sub else None
    name_w = probe.textlength(name, font=name_el["font"])
    sub_w = probe.textlength(sub, font=sub_el["font"]) if sub_el else 0
    pad_x = max(20.0, w * 0.04)
    bar_w = max(7.0, w * 0.012)
    box_w = min(w * 0.88, max(name_w, sub_w) + pad_x * 2 + bar_w)
    name_h = name_el["size"] * 1.16
    sub_h = sub_el["size"] * 1.22 if sub_el else 0
    box_h = name_h + sub_h + max(24.0, h * 0.022)
    box_x = w * 0.06
    preferred_y = h * 0.65 - box_h - h * 0.018
    box_y = preferred_y
    if face_box is not None:
        candidates = [preferred_y]
        y = h * 0.14
        while y <= h * 0.65 - box_h:
            candidates.append(y)
            y += 4.0
        candidates.sort(key=lambda v: abs(v - preferred_y))
        for cand in candidates:
            rect = (box_x, cand, box_x + box_w, cand + box_h)
            if not overlaps_face(rect, face_box, size):
                box_y = cand
                break
        else:
            raise ValueError("lower_thirdを安全ゾーンと顔ガードの両方に"
                             "収める位置がない")
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    panel = theme["ink"][:3] + (224,)
    d.rounded_rectangle([box_x, box_y, box_x + box_w, box_y + box_h],
                        radius=14, fill=panel)
    d.rounded_rectangle([box_x, box_y, box_x + bar_w, box_y + box_h],
                        radius=bar_w / 2, fill=theme["accent"])
    text_x = box_x + bar_w + pad_x
    name_y = box_y + (box_h - name_h - sub_h) / 2
    # 文字は要素ごとの透明レイヤーで置く。
    for el, y in ((name_el, name_y), (sub_el, name_y + name_h)):
        if el is None:
            continue
        text_layer, (tw, th) = _text_layer(el, size)
        _place(layer, text_layer,
               (text_x + tw / 2, y + el["size"] * 0.54))
    return layer


def lower_third(out_path, name="ノキア・リー", sub="AIキャラクター",
                theme=None, font=1, duration=3.0, fps=FPS, size=(W, H),
                bg_path=None, face_box=None, sfx=None, bgm=None,
                entrance_direction="from_left", exit_direction="fade"):
    """名前・肩書き／出典の札（第7弾、カタログ60）。

    左から入り（entrance_direction で方向変更可、第14弾）、静止して
    読ませ、最後に薄れて去る（exit_direction 明示時は登場より
    短く・小さく滑って去る、第15弾）。production では
    {"type": "lower_third", "name": ..., "sub": ...} オーバーレイ。
    同じ位置・同じ入り方を繰り返すのが札の意味になる。
    """
    th = get_theme(theme)
    bg = _background(th, size, bg_path)
    plate = _lower_third_layer(size, name, sub, th, font, face_box)

    def frame(t):
        img = bg.copy()
        dx, dy, alpha = _card_frame_offset(
            entrance_direction, exit_direction, t, duration, size)
        shifted = Image.new("RGBA", size, (0, 0, 0, 0))
        shifted.alpha_composite(plate, (dx, dy))
        img.alpha_composite(with_alpha(shifted, alpha))
        return img

    return _render_with_audio(lambda i, t: frame(t), duration, out_path,
                              fps, sfx or [], bgm)


# ---- キーワード効果音キュー（第8弾） -----------------------------------------
# 効果音は「見える変化」にだけ置く。キーワードの弾み・下線がその変化で、
# 全単語に pop を付けると時計の針のような音になる。強調は1文1〜2語の
# 既存ルールが、そのまま効果音の個数上限になる。声より小さく、開始は
# 動きの1〜3フレーム前（ピークが動きに合う）。

SFX_KINDS = ("pop", "whoosh", "chime", "riser", "impact", "scratch")


def keyword_sfx_cues(tokens, offset=0.0, kind="pop", volume=0.16,
                     lead=0.04, min_gap=0.45):
    """キーワード時刻へ効果音キューを置く（第8弾）。

    tokens は normalize_caption_tokens の形（text/at/dur/keyword）。
    offset はセグメント開始＋オーバーレイ開始などの全体時刻への足し分。
    lead 秒だけ先行させる（既定0.04秒≒1フレーム強）。min_gap より
    近いキーワードは後のキューを落とす（1転換に効果音1つ、連打に
    しない）。volume 既定0.16 は声の下に置く目安。
    """
    if kind not in SFX_KINDS:
        raise ValueError(f"未知の効果音: {kind!r}（{'/'.join(SFX_KINDS)}）")
    cues = []
    for tok in tokens or []:
        if not tok.get("keyword"):
            continue
        at = max(0.0, float(offset) + float(tok.get("at", 0)) - float(lead))
        if cues and at - cues[-1]["at"] < float(min_gap):
            continue
        cues.append({"at": round(at, 4), "kind": kind,
                     "volume": float(volume),
                     "source": "keyword", "text": str(tok.get("text", ""))})
    return cues


def sfx_plan_check(cues, total_duration=None):
    """効果音キューの置き方の点検。警告文のリストを返す（第8弾）。

    目安: 1つの視覚変化に1つ、15秒で3〜6個程度、声より小さい
    （volume 0.35超は声を邪魔しやすい）、間隔0.35秒未満は連打。
    数値は目安で、場面の意味が優先（速さ・音の意味の既存ルール）。
    """
    warnings = []
    ordered = sorted((dict(c) for c in cues or []),
                     key=lambda c: float(c.get("at", 0)))
    for cue in ordered:
        if cue.get("kind", "pop") not in SFX_KINDS:
            warnings.append(f"未知の効果音です: {cue.get('kind')!r}")
        if float(cue.get("volume", 0.5)) > 0.35:
            warnings.append(
                f"{float(cue.get('at', 0)):.2f}秒の効果音が大きいです"
                f"（volume={float(cue['volume']):.2f}、声の下に置く目安0.35以下）")
    for prev, cue in zip(ordered, ordered[1:]):
        gap = float(cue.get("at", 0)) - float(prev.get("at", 0))
        if gap < 0.35:
            warnings.append(
                f"効果音が{gap:.2f}秒間隔で近すぎます"
                "（1転換に1つ、連打にしない）")
    if total_duration:
        ceiling = 6 if float(total_duration) <= 15 else max(
            6, int(float(total_duration) / 10) + 3)
        if len(ordered) > ceiling:
            warnings.append(
                f"効果音が{len(ordered)}個あります"
                f"（{float(total_duration):.0f}秒で目安{ceiling}個まで。"
                "毎秒鳴るとどれも重みを持たない）")
    return warnings


def synth_sfx_wav(path, duration, cues, sample_rate=48000):
    """効果音キューを合成した wav を書く公開版。cue が無ければ明示的な無音。"""
    return _synth_sfx_wav(path, duration, cues, sample_rate=sample_rate)


# ---- 章タイトル札（第8弾） ---------------------------------------------------
# 章バーが「どこまで進んだか」なら、章札は「今どの部分か」。番号と
# ラベルはバーと同じ章から取り、同じ話をさせる。見出しは構造
# （Part 2）ではなく内容（何をする章か）を書く。同じ位置・同じ
# 入り方を全章で繰り返し、番号と言葉だけ変える。

def chapter_title_check(title, sub="", duration=None):
    """章タイトル札の置き方の点検。警告文のリストを返す。"""
    warnings = []
    if not str(title or "").strip():
        warnings.append("chapter_titleにはタイトルが必要です")
    if len(str(title or "")) > 16:
        warnings.append(f"chapter_titleのタイトルが長いです"
                        f"（{title!r}、目安16文字まで。内容を短く）")
    if len(str(sub or "")) > 28:
        warnings.append(f"chapter_titleの補助行が長いです（{sub!r}）")
    if duration is not None:
        hold = reading_hold_seconds(f"{title}{sub}")
        if float(duration) < 0.35 + hold + 0.25:
            warnings.append(
                f"chapter_titleの尺{duration:.1f}秒では登場・静止・退出が"
                f"足りません（目安{0.35 + hold + 0.25:.1f}秒以上）")
    return warnings


def _chapter_title_layer(size, title, number, total, sub, theme, font=1,
                         face_box=None, y_ratio=0.19):
    w, h = size
    probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    kicker = f"{int(number):02d} / {int(total):02d}" if total else \
        f"{int(number):02d}"
    kicker_el = _element(kicker, theme["accent"], font, 30, w * 0.76)
    title_el = _element(title, theme["bg"], font, 56, w * 0.76)
    sub_el = _element(sub, theme["sub"], font, 32, w * 0.76) if sub else None
    widths = [probe.textlength(kicker, font=kicker_el["font"]),
              probe.textlength(title, font=title_el["font"])]
    if sub_el:
        widths.append(probe.textlength(sub, font=sub_el["font"]))
    pad_x = max(20.0, w * 0.04)
    bar_w = max(7.0, w * 0.012)
    box_w = min(w * 0.88, max(widths) + pad_x * 2 + bar_w)
    kicker_h = kicker_el["size"] * 1.18
    title_h = title_el["size"] * 1.16
    sub_h = sub_el["size"] * 1.22 if sub_el else 0
    box_h = kicker_h + title_h + sub_h + max(26.0, h * 0.024)
    box_x = w * 0.06
    preferred_y = h * float(y_ratio)
    box_y = preferred_y
    if face_box is not None:
        candidates = [preferred_y]
        y = h * 0.14
        while y <= h * 0.65 - box_h:
            candidates.append(y)
            y += 4.0
        candidates.sort(key=lambda v: abs(v - preferred_y))
        for cand in candidates:
            rect = (box_x, cand, box_x + box_w, cand + box_h)
            if not overlaps_face(rect, face_box, size):
                box_y = cand
                break
        else:
            raise ValueError("chapter_titleを安全ゾーンと顔ガードの"
                             "両方に収める位置がない")
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    panel = theme["ink"][:3] + (224,)
    d.rounded_rectangle([box_x, box_y, box_x + box_w, box_y + box_h],
                        radius=14, fill=panel)
    d.rounded_rectangle([box_x, box_y, box_x + bar_w, box_y + box_h],
                        radius=bar_w / 2, fill=theme["accent"])
    text_x = box_x + bar_w + pad_x
    y = box_y + (box_h - kicker_h - title_h - sub_h) / 2
    for el, text, hh in ((kicker_el, kicker, kicker_h),
                         (title_el, title, title_h),
                         (sub_el, sub, sub_h)):
        if el is None:
            continue
        text_layer, (tw, th) = _text_layer(el, size)
        _place(layer, text_layer, (text_x + tw / 2, y + el["size"] * 0.54))
        y += hh
    return layer


def chapter_title(out_path, title="顔を直す", number=1, total=3, sub="",
                  theme=None, font=1, duration=2.4, fps=FPS, size=(W, H),
                  bg_path=None, face_box=None, sfx=None, bgm=None,
                  entrance_direction="from_left", exit_direction="fade"):
    """章タイトル札の単体クリップ（第8弾、カタログ61）。

    章バー（progress_segments）と同じ番号・ラベルで出すと、バーと
    札が同じ話をする。production では top-level の
    "chapter_titles": true か progress_segments の "titles": true で、
    章の印に合わせて自動で出る。左から入り（entrance_direction で
    方向変更可、第14弾）、静止して読ませ、薄れて去る
    （exit_direction 明示時は登場より短く・小さく滑って去る、第15弾）。
    同じ位置・同じ入り方を全章で繰り返す。
    """
    th = get_theme(theme)
    bg = _background(th, size, bg_path)
    plate = _chapter_title_layer(size, title, number, total, sub, th,
                                 font, face_box)

    def frame(t):
        img = bg.copy()
        dx, dy, alpha = _card_frame_offset(
            entrance_direction, exit_direction, t, duration, size)
        shifted = Image.new("RGBA", size, (0, 0, 0, 0))
        shifted.alpha_composite(plate, (dx, dy))
        img.alpha_composite(with_alpha(shifted, alpha))
        return img

    return _render_with_audio(lambda i, t: frame(t), duration, out_path,
                              fps, sfx or [], bgm)

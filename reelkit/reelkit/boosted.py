"""reelkit.boosted -- Boostedテンプレートから抜き出した新パターン

2026-12-08 に Lee が Reel Factory / Boosted フォルダに入れた
2本の Boosted 動画から抜き出したもの。

- color_wash: 半透明の色パネルが写真の上をなめていく。パスごとに
  方向を変えられる (右から・左から・下から・上から)。
  (元ネタ: ネイルサロン "Mani Pedi" 10.5秒)
- end_card: 無地のパネルが横からスライドインして店名と住所を出す
  エンドカード。(元ネタ: 同じく "Mani Pedi" の 6.4-10.5秒)
- spin_frame: 桃色と白の枠が回転しながら写真を運んでくる
  (元ネタ: メイクブラシ "LUCY MAKEUP STUDIO" 15秒)
- neon_pulse: ネオンハートのアウトラインが鼓動で増殖する
  (元ネタ: ポップアップショップ "Destiny" 13.8秒)
- slide_panel: 無地のパネルが横からスライドインして場面を覆い、
  新しい場面に切り替える (元ネタ: 同じく "Destiny" の 2.5秒と 8.2秒)
- brush_swipe: 筆跡バンドが写真の上をなめ、色が交互に変わるループ
  (元ネタ: ファッション "#FashionFriday" 12秒)
- arrow_doodle: 黒背景の中央写真のまわりに手書き風の矢印。
  線の上にすき間が走る「描きかけ」ループ
  (元ネタ: ファッション "NEW COLLECTION" 12秒)
- frame_breathe: 2枚の写真カードの後ろの淡ピンクの枠が、
  約6秒周期で写真の裏に引っ込み、また戻ってくる「呼吸」。
  アウトラインの大見出し + 縦書きの時間・日付 + 住所の
  ポスターレイアウト付き
  (元ネタ: ポップアップショップ "Pop-Up Shop" 12秒・6本目)
- stripe_flip: 横縞のバーの色が、継ぎ目から広がるワイプで
  反転する。文言は静止したまま色だけが変わる
  (元ネタ: ファッション "Fashion Week Ready" 12秒・7本目)
- disc_flip: 上下半分で色の違う円が、コインのように縦に
  1回転して上下の色が入れ替わる
  (元ネタ: 同じく "Fashion Week Ready" の右下ブロック・7本目)
- text_photo_fill: 太字の文字が写真で埋まっていく。文字は
  マスクになり、写真が斜めの境目で上から下へ染み込んでいく
  (元ネタ: ボクシングジム "Arena Gym" 13.8秒・8本目、3.0-5.0秒)
- chevron_swipe: ">" の形の境目 (先端が進行方向) が左から右へ
  抜け、前の場面を押し出す。去る場面は同時にズームアップする
  (元ネタ: 同じく "Arena Gym" の 5.0-5.4秒)
- slide_in_title: 太字コンデンス体の文言が左からスライドイン
  して写真の上に乗る (元ネタ: 同じく "Arena Gym" の 0-0.4秒と
  5.6-6.0秒)
- mask_text: 色パネルが写真の上を右から左へ横切り、パネルに
  覆われた部分だけ文字が写真の窓 (マスク) になる
  (元ネタ: オーガニックビューティ "Organic Beauty" 10.9秒・
  9本目、1.1-1.8秒)
- panel_squeeze: 全画面パネルが上下から写真に押されて中央の
  帯まで絞り込まれる。帯に残るのは上のラインだけ
  (元ネタ: 同じく "Organic Beauty" の 5.3-6.0秒)
- panel_scene: 無地パネル + 中央揃え2行テキストの静止画
  (chevron_wipe の上向き版の scene_b などに使う)
- corner_orbit: 白いL字ブラケット2つが対角の角にあって、
  写真の周長に沿って時計回りに巡回する。ゆっくり動いて
  途中で0.5秒ほど速くスナップし、またゆっくり戻る6秒周期。
  緑のホイル背景 + 写真 + 左上の白太字2行のレイアウト付き
  (元ネタ: バー/カクテル "#FRIDAY MOOD" 12秒・10本目)
- hatch_frame: 写真の周りの斜線 (ハッチ) の矩形枠が、約1秒
  周期で白↔黄を繰り返す。白→黄はパッと切り替わり、黄→白は
  上→左→右→下の順に斜めにスイープして戻る。中央の太字文言は
  枠と逆相で黄↔白。文言はパッと出る。左下レイアウト (大見出し
  + 小さい副文言、どちらも中央揃え) も引数で可
  (元ネタ: ファッション "Sunnies" 10秒・11本目、0-2.6秒と
  5.8-10秒)
- hatch_sweep: 画面全体を斜線の帯が左上から右下へなめる
  ワイプ。写真はぼかさず、文言は帯がかかっている間だけ
  黄色になる (元ネタ: 同じく "Sunnies" の 3.2-5.0秒)
"""
import math
import random
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

from .core import (
    W, H, FPS, NAVY, GOLD, WHITE,
    SANS_QUERY, SERIF_BOLD_QUERY,
    load_font, fit_font, draw_tracked, draw_centered,
    clamp01, ease_out_cubic, ease_in_out,
    load_bg, render_video, scaled,
)
from .titles import photo_scene

# Boosted テンプレートの色
PINK = (233, 110, 168)
LAVENDER = (178, 150, 216)
SKY = (122, 158, 232)
PEACH = (252, 196, 128)
PEACH_LIGHT = (253, 220, 170)
END_LAVENDER = (198, 169, 231)  # エンドカードの無地ラベンダー (実測値)
NEON_PINK = (255, 43, 166)      # ネオンハートのピンク
HOT_PINK = (233, 30, 99)        # Pop Up Shop / Destiny の文字色
ORANGE_BRUSH = (254, 111, 76)   # 筆跡バンドのオレンジ (実測値)
PURPLE_BRUSH = (104, 100, 217)  # 筆跡バンドの紫 (実測値)
HASH_YELLOW = (255, 214, 0)     # "#FashionFriday" の "#" の黄色
DOODLE_ORANGE = (255, 98, 0)    # "NEW COLLECTION" のオレンジ文字 (実測値)
TERRACOTTA = (198, 133, 115)     # "Pop-Up Shop" の背景色 (実測値)
FRAME_PINK = (255, 214, 210)     # "Pop-Up Shop" のオフセット枠の淡ピンク (実測値)
STRIPE_YELLOW = (247, 179, 0)   # "Fashion Week Ready" のバーの黄色 (実測値)
STRIPE_DARK = (33, 33, 33)      # "Fashion Week Ready" のバーの黒 (実測値)
DISC_CYAN = (0, 180, 246)       # "Fashion Week Ready" の半円の水色 (実測値)
DISC_DARK = (33, 33, 33)        # "Fashion Week Ready" の半円の黒 (実測値)
GYM_YELLOW = (254, 220, 58)     # "Arena Gym" の黄色 (実測値)
GYM_NAVY = (42, 45, 56)         # "Arena Gym" の紺文字 (実測値)
GLOW_TAN = (231, 180, 115)      # "Organic Beauty" のタンパネル (実測値)
GLOW_TEAL = (61, 196, 181)      # "Natural Beauty Care" のティール (実測値)
GLOW_YELLOW = (254, 214, 100)   # "20% Off" の黄色 (実測値)
HATCH_YELLOW = (253, 214, 16)   # "Sunnies" の斜線枠・文言の黄色 (実測値)
HATCH_PERIOD = 39               # 斜線の間隔 (720換算 px、実測 59px/1080)
HATCH_WIDTH = 11                # 斜線の幅 (720換算 px、実測 16px/1080)
JUICE_RED = (252, 65, 64)       # フルーツ爆発広告の赤・背景の赤 (実測値)
JUICE_BLUE = (79, 142, 255)     # フルーツ爆発広告の青文字・青枠 (実測値)
JUICE_ORANGE = (255, 189, 84)   # フルーツ爆発広告の枠・シェブロンのオレンジ (実測値)
CONDENSED_BOLD = ("/usr/share/fonts/truetype/noto/"
                  "NotoSans-ExtraCondensedBold.ttf")


def _tinted(photo, color, alpha):
    """写真を color で alpha だけ染めた RGB 画像を返す。"""
    solid = Image.new("RGB", photo.size, color)
    return Image.blend(photo.convert("RGB"), solid, alpha)


def _soft_front_mask(front_x, width=720, height=1280, soft=40):
    """front_x を境に左=1・右=0 の横方向マスク (H,W) float32。"""
    xs = np.arange(width, dtype=np.float32)
    m = (front_x + soft / 2 - xs) / soft
    m = np.clip(m, 0.0, 1.0)
    m = m * m * (3 - 2 * m)  # smoothstep
    return np.repeat(m[None, :], height, axis=0)


def _wash_mask(p, direction, width=720, height=1280, soft=40):
    """ワイプ進行 p (0→1) と方向からマスク (H,W) float32 を返す。

    方向: 'from_left' (境目が左→右へ進む)、'from_right' (右→左)、
    'from_bottom' (下→上)、'from_top' (上→下)。マスク=1 の側が
    新しい色。
    """
    p = clamp01(p)
    if direction in ("from_bottom", "from_top"):
        ys = np.arange(height, dtype=np.float32)
        if direction == "from_bottom":
            # 新色は下から入る: 境目より下が1
            front = 1.1 * height - 1.2 * height * p
            m = (ys - front + soft / 2) / soft
        else:
            # 新色は上から入る: 境目より上が1
            front = -0.1 * height + 1.2 * height * p
            m = (front + soft / 2 - ys) / soft
        m = np.clip(m, 0.0, 1.0)
        m = m * m * (3 - 2 * m)
        return np.repeat(m[:, None], width, axis=1)
    if direction == "from_right":
        front = 1.1 * width - 1.2 * width * p
        xs = np.arange(width, dtype=np.float32)
        m = (xs - front + soft / 2) / soft
    else:  # from_left (既定・従来通り)
        front = -0.1 * width + 1.2 * width * p
        xs = np.arange(width, dtype=np.float32)
        m = (front + soft / 2 - xs) / soft
    m = np.clip(m, 0.0, 1.0)
    m = m * m * (3 - 2 * m)  # smoothstep
    return np.repeat(m[None, :], height, axis=0)


def color_wash(out_path, bg_path=None,
               colors=(PINK, LAVENDER, SKY),
               texts=(("静かな夜が、", False),
                      ("好きなの。", False),
                      ("全部AI", True)),
               directions=None,
               duration=4.5, tint=0.45, darken=0.9, fps=FPS,
               fade_out=True):
    """半透明の色パネルが写真の上をなめ、写真がその色に染まっていく。

    元ネタ: Boosted ネイルサロン動画。パネルが画面を横切るにつれ、
    写真が新しい色に染まる。テキストはパネルと一緒に動く。
    colors: 1パスごとの染め色。texts: (文言, 太字セリフか) の列。
    サンプル文言は必ず自分のものに置き換えること。
    directions: パスごとの方向 ('from_left' / 'from_right' /
    'from_bottom' / 'from_top')。None のときは全部 'from_left'
    (従来通り)。元ネタの1本目は右→左→下→右と方向が変わる。
    tint既定0.45は、あるさんのクリスマスリール12本の実績値
    （色付け45%）。写真同士の転換として使う正式型は
    reelkit.production の transition {"type": "color_wash"}
    （幕尺既定1.1秒、文字なし。テロップは box_caption 等を併用）。
    """
    photo = load_bg(bg_path, (W, H), darken).convert("RGB")
    n_pass = len(colors)
    if directions is None:
        directions = ["from_left"] * n_pass
    pass_dur = duration / n_pass
    # 各パス: 染め前は元の写真、染め後は colors[k]
    tinted = [_tinted(photo, c, tint) for c in colors]
    tinted_arr = [np.asarray(t, dtype=np.float32) for t in tinted]
    photo_arr = np.asarray(photo, dtype=np.float32)

    def text_for(k):
        text, bold = texts[k] if k < len(texts) else ("", False)
        if bold:
            f = fit_font(text, SERIF_BOLD_QUERY, W - 80, 96)
            y = 170
        else:
            f = load_font(SANS_QUERY, 54)
            y = 150
        return text, f, y, bold

    n = int(duration * fps)
    end_fade_start = duration - 0.4

    def frame_fn(i, t):
        k = min(int(t / pass_dur), n_pass - 1)
        p = clamp01((t - k * pass_dur) / pass_dur)
        direction = directions[k] if k < len(directions) else "from_left"
        m = _wash_mask(ease_in_out(p), direction)
        old = photo_arr if k == 0 else tinted_arr[k - 1]
        arr = tinted_arr[k] * m[:, :, None] + old * (1 - m[:, :, None])
        frame = Image.fromarray(arr.astype(np.uint8), "RGB")
        d = ImageDraw.Draw(frame)

        # テキスト: パネルと一緒に動く (方向に合わせる)
        text, f, y, bold = text_for(k)
        if text:
            pin = ease_out_cubic(clamp01(p / 0.25))
            pout = ease_in_out(clamp01((p - 0.75) / 0.25))
            if direction == "from_right":
                dx, dy = 500 * (1 - pin) - 900 * pout, 0
            elif direction == "from_bottom":
                dx, dy = 0, 400 * (1 - pin) - 700 * pout
            elif direction == "from_top":
                dx, dy = 0, -400 * (1 - pin) + 700 * pout
            else:  # from_left
                dx, dy = -500 * (1 - pin) + 900 * pout, 0
            alpha = clamp01(p / 0.1) * (1 - clamp01((p - 0.9) / 0.1))
            if alpha > 0:
                layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                dl = ImageDraw.Draw(layer)
                if bold:
                    draw_centered(dl, W // 2 + int(dx), y + int(dy),
                                  text, f, WHITE)
                else:
                    draw_tracked(dl, W // 2 + int(dx), y + int(dy),
                                 text, f, WHITE, tracking=6)
                a = layer.split()[3].point(lambda v: int(v * alpha))
                layer.putalpha(a)
                frame = Image.alpha_composite(frame.convert("RGBA"), layer)

        if fade_out:
            end = clamp01((t - end_fade_start) / 0.4)
            if end > 0:
                frame = Image.alpha_composite(
                    frame.convert("RGBA"),
                    Image.new("RGBA", (W, H), (0, 0, 0, int(255 * end))))
        return frame

    return render_video(frame_fn, n, out_path, fps=fps)


def end_card(out_path, bg_color=END_LAVENDER,
             name_thin="Mani Pedi", name_bold="Nail Salon",
             address="240 East 28th St., New York, NY",
             text_color=WHITE, sub_text=None, sub_y=800,
             slide_from="right", duration=3.0, slide_dur=0.8,
             scene_a=None, fps=FPS, fade_out=True):
    """無地のパネルが横からスライドインして店名と住所を出すエンドカード。

    元ネタ: Boosted ネイルサロン動画の 6.4-10.5秒。ラベンダーの無地
    パネルが右から入ってきて、写真を左へ押し出す。文字はパネルの
    中央に付いて動く。店名は細字+太字の2行、住所は小さめの太字1行。
    slide_from: 'right' / 'left' / 'bottom' / 'top'。
    scene_a: パネルの下に見えるシーン (画像パス or PIL 画像)。
    既定は YF マスター写真。
    text_color: 文字色。既定は白。白パネルにピンク文字の
    "Destiny" カード (Boosted 3本目) は bg_color=白 + text_color=ピンク。
    """
    from .core import load_bg
    w, h = W, H
    name_y, bold_y, addr_y = 590, 690, 1060
    f_thin = load_font(SANS_QUERY, 64)
    f_bold = fit_font(name_bold, "Liberation Sans:style=Bold", W - 80, 64)
    if scene_a is None:
        scene_a = load_bg(None, (W, H), 0.72)
    elif isinstance(scene_a, str):
        scene_a = load_bg(scene_a, (W, H), 0.72)
    else:
        scene_a = scene_a.convert("RGBA")

    def panel_layer():
        """パネル (画面いっぱいの無地) + 文字のレイヤーを作る。"""
        bc = bg_color if len(bg_color) == 4 else bg_color + (255,)
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        d.rectangle([0, 0, W, H], fill=bc)
        draw_centered(d, W // 2, name_y, name_thin, f_thin, text_color)
        draw_centered(d, W // 2, bold_y, name_bold, f_bold, text_color)
        if sub_text:
            f_s = fit_font(sub_text, SANS_QUERY, W - 80, 28)
            draw_centered(d, W // 2, sub_y, sub_text, f_s, text_color)
        f_a = fit_font(address, SANS_QUERY, W - 80, 30)
        draw_centered(d, W // 2, addr_y, address, f_a, text_color)
        return layer

    layer = panel_layer()
    n = int(duration * fps)
    end_fade_start = duration - 0.4

    def frame_fn(i, t):
        frame = scene_a.copy()
        p = ease_out_cubic(clamp01(t / slide_dur))
        if slide_from == "left":
            dx, dy = int(-W * (1 - p)), 0
        elif slide_from == "bottom":
            dx, dy = 0, int(H * (1 - p))
        elif slide_from == "top":
            dx, dy = 0, int(-H * (1 - p))
        else:  # right (既定)
            dx, dy = int(W * (1 - p)), 0
        tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        tmp.alpha_composite(layer, (dx, dy))
        frame.alpha_composite(tmp)
        if fade_out:
            end = clamp01((t - end_fade_start) / 0.4)
            if end > 0:
                frame.alpha_composite(
                    Image.new("RGBA", (W, H), (0, 0, 0, int(255 * end))))
        return frame

    return render_video(frame_fn, n, out_path, fps=fps)


# ---- 8本目: ボクシングジム "Arena Gym" ----

def _condensed_text_mask(lines, max_width=640, start_size=150):
    """コンデンス太字の複数行テキストをマスク (L 画像) で作る。

    戻り値: (mask, top, bottom, font_size, line_origins)。
    mask は文字が白・それ以外が黒。line_origins は各行の
    (左端x, 上端y) (中央揃えのときのもの)。
    """
    longest = max(lines, key=len)
    f = fit_font(longest, CONDENSED_BOLD, max_width, start_size)
    size = f.size
    pitch = int(size * 1.35)
    probe = Image.new("RGB", (10, 10))
    d0 = ImageDraw.Draw(probe)
    widths = [d0.textlength(ln, font=f) for ln in lines]
    total_h = pitch * (len(lines) - 1) + size
    top = (H - total_h) // 2
    mask = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask)
    origins = []
    for k, ln in enumerate(lines):
        x = (W - widths[k]) // 2
        y = top + k * pitch
        d.text((x, y), ln, font=f, fill=255)
        origins.append((x, y))
    return mask, top, top + total_h, size, origins


def _photo_fill_scene(bg_path, words=("NEW", "BOXING", "CLASSES"),
                     bg_color=GYM_YELLOW, text_color=GYM_NAVY,
                     fill=1.0):
    """text_photo_fill の1枚絵 (fill=1.0 で写真で完全に埋まった状態)。

    fill: 0.0=ベタ文字、1.0=写真で完全に埋まった文字。
    境目は斜め (左上が先に埋まる) で、fill の値で境目の位置が決まる。
    """
    mask, top, bottom, size, _ = _condensed_text_mask(words)
    m = np.asarray(mask).astype(np.float32) / 255.0
    photo = np.asarray(
        load_bg(bg_path, (W, H), 1.0).convert("RGB")).astype(np.float32)
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    diag = ys + 0.28 * xs
    span = (bottom - top) + 240
    front = (top - 120) + fill * span
    alpha = np.clip((front - diag) / 40.0, 0.0, 1.0)
    base = np.zeros((H, W, 3), dtype=np.float32)
    base[:, :] = bg_color
    solid = np.zeros((H, W, 3), dtype=np.float32)
    solid[:, :] = text_color
    fill_rgb = solid * (1.0 - alpha[..., None]) + photo * alpha[..., None]
    out = base * (1.0 - m[..., None]) + fill_rgb * m[..., None]
    return Image.fromarray(out.astype(np.uint8), "RGB").convert("RGBA")


def text_photo_fill(out_path, bg_path=None,
                    words=("NEW", "BOXING", "CLASSES"),
                    bg_color=GYM_YELLOW, text_color=GYM_NAVY,
                    hold_solid=0.4, fill_dur=1.6, duration=3.0,
                    fps=FPS, fade_out=True):
    """太字の文字が写真で埋まっていく。

    元ネタ: Boosted ボクシングジム動画 (8本目) の 3.0-5.0秒。
    黄色い背景に紺の太字コンデンス体で3行の文言。文字はマスクに
    なり、写真が斜めの境目で左上から右下へ染み込んでいく。
    hold_solid: ベタ文字のままの時間 (秒)。fill_dur: 写真で
    埋まっていく時間 (秒)。duration の既定 3.0秒で
    ベタ 0.4秒 + フィル 1.6秒 + 完成 1.0秒。
    """
    mask, top, bottom, size, _ = _condensed_text_mask(words)
    m = np.asarray(mask).astype(np.float32) / 255.0
    photo = np.asarray(
        load_bg(bg_path, (W, H), 1.0).convert("RGB")).astype(np.float32)
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    diag = ys + 0.28 * xs
    span = (bottom - top) + 240
    base = np.zeros((H, W, 3), dtype=np.float32)
    base[:, :] = bg_color
    solid = np.zeros((H, W, 3), dtype=np.float32)
    solid[:, :] = text_color
    n = int(duration * fps)
    end_fade_start = duration - 0.4

    def frame_fn(i, t):
        p = ease_in_out(clamp01((t - hold_solid) / fill_dur))
        front = (top - 120) + p * span
        alpha = np.clip((front - diag) / 40.0, 0.0, 1.0)
        fill_rgb = (solid * (1.0 - alpha[..., None])
                    + photo * alpha[..., None])
        out = base * (1.0 - m[..., None]) + fill_rgb * m[..., None]
        frame = Image.fromarray(out.astype(np.uint8), "RGB").convert("RGBA")
        if fade_out:
            end = clamp01((t - end_fade_start) / 0.4)
            if end > 0:
                frame.alpha_composite(
                    Image.new("RGBA", (W, H), (0, 0, 0, int(255 * end))))
        return frame

    return render_video(frame_fn, n, out_path, fps=fps)


# ---- 10本目: バー/カクテル "#FRIDAY MOOD" ----
# 写真: x 47-679, y 188-1131 (720換算)。枠の太さ 37px。
# 文言 "#FRIDAY" / "MOOD": 白の太字サンセリフ、左上 (100, 252) から
# 2行、行間 73px、フォントサイズ 50 (実測: 1080換算で1行目
# y392-445・x149-457、2行目 y502-555・x154-387)。
# ブラケット: L字2つ、1辺の腕の長さ 387px (全長 774px)。周長
# 3150px の対角 (右上角と左下角) にあって時計回りに巡回する。


def _foil_background(seed=7, size=(W, H)):
    """緑のくしゃくしゃホイル (ファセット三角形) の背景を作る。

    ジッター付き格子を三角形に割って、1枚ごとに明るさの違う緑を
    塗ることで、くしゃっとしたホイルの面を作る。暗いシワと
    明るいエメラルドの面、ときどき白っぽい光沢が混じる。
    """
    rng = random.Random(seed)
    w, h = size
    img = Image.new("RGB", size, (2, 40, 22))
    d = ImageDraw.Draw(img)
    cols, rows = 26, 46
    pts = []
    for j in range(rows + 1):
        row = []
        for i in range(cols + 1):
            x = i * w / cols + rng.uniform(-14, 14)
            y = j * h / rows + rng.uniform(-14, 14)
            row.append((x, y))
        pts.append(row)
    for j in range(rows):
        for i in range(cols):
            a, b = pts[j][i], pts[j][i + 1]
            c, d2 = pts[j + 1][i], pts[j + 1][i + 1]
            for tri in ((a, b, d2), (a, d2, c)):
                r = rng.random()
                if r < 0.06:
                    col = (rng.randint(120, 170), 255,
                           rng.randint(170, 210))
                elif r < 0.5:
                    g = rng.randint(60, 170)
                    col = (max(0, g // 4 - 10), g, max(0, g // 2))
                else:
                    g = rng.randint(8, 60)
                    col = (0, g, g // 2 + 4)
                d.polygon(tri, fill=col)
    return img.filter(ImageFilter.GaussianBlur(1.2))


def _draw_perimeter_segment(d, rect, thick, s0, length, fill):
    """写真矩形の周長に沿った区間 [s0, s0+length) を白い帯で描く。

    s は左上角を 0 として時計回りの周長座標 (px)。rect は
    (x0, y0, x1, y1)。帯は矩形の内側に寄せて、写真の辺に沿わせる。
    """
    x0, y0, x1, y1 = rect
    w, h = x1 - x0, y1 - y0
    per = 2 * (w + h)
    a = s0 % per
    b = a + length
    spans = []
    while b > per:
        spans.append((a, per))
        b -= per
        a = 0
    spans.append((a, b))
    for sa, sb in spans:
        lo, hi = max(sa, 0), min(sb, w)  # 上辺
        if hi > lo:
            d.rectangle([x0 + lo, y0, x0 + hi, y0 + thick], fill=fill)
        lo, hi = max(sa, w), min(sb, w + h)  # 右辺
        if hi > lo:
            d.rectangle([x1 - thick, y0 + (lo - w), x1, y0 + (hi - w)],
                        fill=fill)
        lo, hi = max(sa, w + h), min(sb, 2 * w + h)  # 下辺
        if hi > lo:
            d.rectangle([x1 - (hi - (w + h)), y1 - thick,
                         x1 - (lo - (w + h)), y1], fill=fill)
        lo, hi = max(sa, 2 * w + h), min(sb, per)  # 左辺
        if hi > lo:
            d.rectangle([x0, y1 - (hi - (2 * w + h)),
                         x0 + thick, y1 - (lo - (2 * w + h))], fill=fill)


def _orbit_offset(t, period=6.0):
    """ブラケット中心の周長オフセット (720換算・px)。実測アンカー
    (6秒周期): ゆっくり 0→3.25秒で +385px、3.25→3.75秒の
    0.5秒で +771px の速いスナップ、3.75→6秒でゆっくり +419px
    戻って、1周期で周長の半分 (1575px) 進む。2つのブラケットは
    対角にあって入れ替わるので、6秒で元の絵に戻る。
    Catmull-Rom 補間でアンカー間をなめらかにつなぐ。
    """
    anchors = [(-1.0, -41.0), (0.0, 0.0), (1.0, 33.0), (2.0, 100.0),
               (3.0, 310.0), (3.25, 385.0), (3.5, 651.0),
               (3.75, 1156.0), (4.0, 1352.0), (5.0, 1534.0),
               (6.0, 1575.0), (7.0, 1608.0)]
    u = (t % period) / period * 6.0
    for k in range(len(anchors) - 1):
        t0, v0 = anchors[k]
        t1, v1 = anchors[k + 1]
        if t0 <= u <= t1:
            vm = anchors[max(k - 1, 0)][1]
            vp = anchors[min(k + 2, len(anchors) - 1)][1]
            s = (u - t0) / (t1 - t0) if t1 > t0 else 0.0
            return 0.5 * ((2 * v0) + (-vm + v1) * s
                          + (2 * vm - 5 * v0 + 4 * v1 - vp) * s * s
                          + (-vm + 3 * v0 - 3 * v1 + vp) * s * s * s)
    return anchors[-1][1]


def corner_orbit(out_path, bg_path=None,
                 lines=("#FRIDAY", "MOOD"),
                 frame_color=WHITE, bar=37, arm=387,
                 period=6.0, duration=6.0, fps=FPS, fade_out=True):
    """白いL字ブラケットが写真の周りを巡回する。

    元ネタ: Boosted バー/カクテル動画 (10本目) の全編 12秒。
    緑のホイル背景の上にカクテルの写真。写真の周りの白い枠は
    2つのL字ブラケットで、対角の角 (右上と左下) にあって写真の
    周長に沿って時計回りに巡回する。ゆっくり動いて、途中で
    0.5秒ほど速くスナップし、またゆっくり戻る。6秒周期で
    2周する構成。写真も文言も静止。文言は写真の左上に白の
    太字サンセリフ2行。
    lines: 左上の2行。arm: ブラケットの1辺の腕の長さ (px)。
    bar: 枠の太さ (px)。duration の既定 6.0秒でちょうど1周期分。
    """
    rect = (47, 188, 679, 1131)
    x0, y0, x1, y1 = rect
    pw, ph = x1 - x0, y1 - y0
    per = 2 * (pw + ph)
    half = per // 2
    seg_len = 2 * arm
    fc = frame_color if len(frame_color) == 4 else frame_color + (255,)

    foil = _foil_background().convert("RGBA")
    photo = load_bg(bg_path, (pw, ph), 1.0)
    base = foil.copy()
    base.alpha_composite(photo, (x0, y0))
    f = fit_font(lines[0], "Liberation Sans:style=Bold", 500, 50)
    d = ImageDraw.Draw(base)
    d.text((100, 252), lines[0], font=f, fill=WHITE)
    if len(lines) > 1:
        d.text((100, 325), lines[1], font=f, fill=WHITE)

    n = int(duration * fps)
    end_fade_start = duration - 0.4

    def frame_fn(i, t):
        frame = base.copy()
        o = _orbit_offset(t, period)
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dl = ImageDraw.Draw(layer)
        # ブラケット1: 右上角 (周長座標 pw) を中心に巡回
        c1 = pw + o
        _draw_perimeter_segment(dl, rect, bar, c1 - seg_len / 2,
                                seg_len, fc)
        # ブラケット2: 左下角 (周長座標 pw + ph + pw) を中心に巡回
        c2 = (2 * pw + ph) + o
        _draw_perimeter_segment(dl, rect, bar, c2 - seg_len / 2,
                                seg_len, fc)
        frame.alpha_composite(layer)
        if fade_out:
            end = clamp01((t - end_fade_start) / 0.4)
            if end > 0:
                frame.alpha_composite(
                    Image.new("RGBA", (W, H), (0, 0, 0, int(255 * end))))
        return frame

    return render_video(frame_fn, n, out_path, fps=fps)


def chevron_swipe(out_path, scene_a=None, scene_b=None,
                  band_color=GYM_YELLOW, hold_a=0.5, wipe_dur=0.9,
                  zoom=1.8, dip=400, duration=3.0,
                  fps=FPS, fade_out=True):
    """">" の形の境目が左から右へ抜け、前の場面を押し出すワイプ。

    元ネタ: Boosted ボクシングジム動画 (8本目) の 5.0-5.4秒。
    黄色い文字画面が ">" の境目 (先端が進行方向=左、上下は遅れる)
    で右へ抜けていき、写真が現れる。去る場面は同時にズームアップ
    する。実測: 5.3秒の境目は中央で x≈50-180 (1080換算)、上下端で
    x≈690。dip はその食い違い (720換算で約400)。
    scene_a: 去る場面 (既定は写真で埋まった "NEW BOXING CLASSES"
    の黄画面)。scene_b: 現れる場面 (既定は YF マスター写真)。
    hold_a: ワイプ開始までの待ち時間 (秒)。wipe_dur: ワイプ時間。
    zoom: 去る場面の最終倍率。
    """
    if scene_a is None:
        scene_a = _photo_fill_scene(None)
    elif isinstance(scene_a, str):
        scene_a = load_bg(scene_a, (W, H), 1.0)
    else:
        scene_a = scene_a.convert("RGBA")
    if scene_b is None:
        scene_b = load_bg(None, (W, H), 0.72)
    elif isinstance(scene_b, str):
        scene_b = load_bg(scene_b, (W, H), 0.72)
    else:
        scene_b = scene_b.convert("RGBA")
    n = int(duration * fps)
    end_fade_start = duration - 0.4
    cy = int(H * 0.45)
    xs = np.arange(W, dtype=np.float32)
    ys = np.arange(H, dtype=np.float32)[:, None]
    edge_shape = dip * np.abs(ys - cy) / (H / 2)  # (H, 1)

    def frame_fn(i, t):
        if t < hold_a:
            return scene_a.copy()
        u = ease_in_out(clamp01((t - hold_a) / wipe_dur))
        # ">" の先端 (中央) が -dip-50 から W+dip+50 へ移動
        tip = (-dip - 50) + u * (W + 2 * dip + 100)
        a_img = scene_a
        if zoom != 1.0:
            s = 1.0 + (zoom - 1.0) * ease_out_cubic(u)
            a_img = scaled(scene_a, s)
        edge = tip + edge_shape  # (H, 1)
        # 境目の左 = scene_b、右 = scene_a。境目を 24px ぼかす
        m = np.clip((xs[None, :] - edge + 12) / 24.0, 0.0, 1.0)
        arr_a = np.asarray(a_img).astype(np.float32)
        arr_b = np.asarray(scene_b).astype(np.float32)
        out = arr_b * (1.0 - m[..., None]) + arr_a * m[..., None]
        frame = Image.fromarray(out.astype(np.uint8), "RGBA")
        if fade_out:
            end = clamp01((t - end_fade_start) / 0.4)
            if end > 0:
                frame.alpha_composite(
                    Image.new("RGBA", (W, H), (0, 0, 0, int(255 * end))))
        return frame

    return render_video(frame_fn, n, out_path, fps=fps)


def slide_in_title(out_path, bg_path=None,
                   lines=("YOU'VE", "GOT", "THE", "POWER"),
                   color=GYM_YELLOW, x0=37, y0=332, pitch=155,
                   slide_dur=0.5, direction="left", font_query=None,
                   duration=3.0,
                   fps=FPS, fade_out=True):
    """太字の文言が横からスライドインして写真に乗る。

    元ネタ: Boosted ボクシングジム動画 (8本目) の 0-0.4秒
    ("YOU'VE GOT THE POWER") と 5.6-6.0秒 ("SIGN UP NOW")。
    写真の上に黄色い太字コンデンス体が4行、左端で切れながら
    左から入ってくる。実測 (720換算): 左端 x≈37、1行目 y≈332、
    行間 ≈155、文字高 ≈100。
    lines: 行のタプル。color: 文字色。x0/y0/pitch: 配置。
    slide_dur: スライドインの時間 (秒)。
    direction: "left" (左から入る) / "right" (右から入る)。
    13本目の "success." は右から入る。font_query: フォント指定
    (既定はコンデンス太字)。
    """
    bg = load_bg(bg_path, (W, H), 0.72)
    longest = max(lines, key=len)
    f = fit_font(longest, font_query or CONDENSED_BOLD, 640, 150)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for k, ln in enumerate(lines):
        d.text((x0, y0 + k * pitch), ln, font=f, fill=_rgba(color))
    n = int(duration * fps)
    end_fade_start = duration - 0.4

    def frame_fn(i, t):
        p = ease_out_cubic(clamp01(t / slide_dur))
        if direction == "right":
            dx = int(W * (1 - p))
        else:
            dx = int(-W * (1 - p))
        frame = bg.copy()
        tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        tmp.alpha_composite(layer, (dx, 0))
        frame.alpha_composite(tmp)
        if fade_out:
            end = clamp01((t - end_fade_start) / 0.4)
            if end > 0:
                frame.alpha_composite(
                    Image.new("RGBA", (W, H), (0, 0, 0, int(255 * end))))
        return frame

    return render_video(frame_fn, n, out_path, fps=fps)


def _spin_card(bg_path, card_w=620, card_h=1020, border=26):
    """桃色の枠 + 白の枠 + 写真のカード (RGBA) を作る。"""
    card = Image.new("RGBA", (card_w, card_h), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rectangle([0, 0, card_w, card_h], fill=PEACH + (255,))
    d.rectangle([border, border, card_w - border, card_h - border],
                fill=(255, 255, 255, 255))
    from .core import load_bg as _load_bg
    photo = ImageOps.fit(_load_bg(bg_path, (card_w, card_h), 1.0).convert("RGB"),
                         (card_w - 2 * border - 30,
                          card_h - 2 * border - 30), Image.LANCZOS)
    card.alpha_composite(photo.convert("RGBA"),
                         (border + 15, border + 15))
    return card


def spin_frame(out_path, bg_path=None, scene_b=None,
               duration=3.0, spin_dur=2.0, fps=FPS, fade_out=True):
    """桃色と白の枠が回転しながら写真を運んでくる。

    元ネタ: Boosted メイクブラシ動画の冒頭と場面転換。
    白背景の上で、枠付きの写真カードが -28度から 0度へ回転しつつ
    拡大して画面いっぱいになり、最後に scene_b へクロスフェードする。
    """
    from .core import DEFAULT_BG
    bg_path = bg_path or DEFAULT_BG
    card = _spin_card(bg_path)
    back = Image.new("RGBA", (660, 1060), (0, 0, 0, 0))
    db = ImageDraw.Draw(back)
    db.rectangle([0, 0, 660, 1060], fill=PEACH_LIGHT + (255,))
    if scene_b is None:
        scene_b = photo_scene(line="Get your", word="GLAM ON",
                              line_size=58, word_size=170,
                              line_y=560, word_y=620)
    else:
        scene_b = scene_b.convert("RGBA") if isinstance(
            scene_b, Image.Image) else load_bg(scene_b, (W, H), 0.72)

    n = int(duration * fps)
    end_fade_start = duration - 0.4

    def _place(base, layer, angle, scale):
        rot = layer.rotate(angle, expand=True, resample=Image.BICUBIC)
        rw, rh = rot.size
        target_h = int(1060 * scale)
        nw = max(1, int(rw * target_h / rh))
        small = rot.resize((nw, target_h), Image.LANCZOS)
        base.alpha_composite(small, ((W - nw) // 2, (H - target_h) // 2))

    def frame_fn(i, t):
        p = ease_out_cubic(clamp01(t / spin_dur))
        angle = -28 * (1 - p)
        scale = 0.55 + 0.75 * p
        frame = Image.new("RGBA", (W, H), (255, 255, 255, 255))
        _place(frame, back, angle + 7, scale * 0.97)
        _place(frame, card, angle, scale)
        if t >= spin_dur:
            a = clamp01((t - spin_dur) / 0.5)
            frame = Image.blend(frame.convert("RGB"),
                                scene_b.convert("RGB"), a).convert("RGBA")
        if fade_out:
            end = clamp01((t - end_fade_start) / 0.4)
            if end > 0:
                frame.alpha_composite(
                    Image.new("RGBA", (W, H), (0, 0, 0, int(255 * end))))
        return frame

    return render_video(frame_fn, n, out_path, fps=fps)


def _heart_points(cx, cy, width, height, n=400):
    """パラメトリックハート曲線を (cx, cy) 中心の枠に収めた点列で返す。"""
    ts = np.linspace(0, 2 * np.pi, n, endpoint=False)
    xs = 16 * np.sin(ts) ** 3
    ys = 13 * np.cos(ts) - 5 * np.cos(2 * ts) - 2 * np.cos(3 * ts) - np.cos(4 * ts)
    xs = (xs - xs.min()) / (xs.max() - xs.min())
    ys = (ys - ys.min()) / (ys.max() - ys.min())
    px = cx - width / 2 + xs * width
    py = cy + height / 2 - ys * height  # 数学座標(y上)を画像座標(y下)に反転
    return list(zip(px.tolist(), py.tolist()))


def _neon_heart_sprite(color=NEON_PINK, width=560, height=500,
                       cx=W // 2, cy=540, stroke=12):
    """ネオンハート1個分のスプライト (RGBA, 画面サイズ) を作る。

    芯の白い線 + ピンクの線 + にじみ (ぼかし2段) の3層で
    ネオン管の光り方を再現する。
    """
    pts = _heart_points(cx, cy, width, height)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dg = ImageDraw.Draw(glow)
    dg.line(pts, fill=color + (255,), width=stroke, joint="curve")
    wide = glow.filter(ImageFilter.GaussianBlur(30))
    wa = wide.split()[3].point(lambda v: int(v * 0.45))
    wide.putalpha(wa)
    near = glow.filter(ImageFilter.GaussianBlur(12))
    sprite = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sprite.alpha_composite(wide)
    sprite.alpha_composite(near)
    sprite.alpha_composite(glow)
    core = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dc = ImageDraw.Draw(core)
    dc.line(pts, fill=(255, 255, 255, 230), width=4, joint="curve")
    sprite.alpha_composite(core)
    return sprite


def _fit_canvas(layer, size):
    """画像を縦横比を保って size の透過キャンバスに中央配置で収める。"""
    w, h = size
    iw, ih = layer.size
    sc = min(w / iw, h / ih)
    nw, nh = max(1, int(iw * sc)), max(1, int(ih * sc))
    small = layer.resize((nw, nh), Image.LANCZOS)
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    out.alpha_composite(small, ((w - nw) // 2, (h - nh) // 2))
    return out


def _scaled_about(layer, cx, cy, scale):
    """レイヤーを (cx, cy) を中心に scale 倍した画面サイズレイヤーで返す。"""
    nw, nh = max(1, int(W * scale)), max(1, int(H * scale))
    small = layer.resize((nw, nh), Image.LANCZOS)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.alpha_composite(small, (int(cx - nw / 2), int(cy - nh / 2)))
    return out


def _with_alpha(layer, alpha):
    a = layer.split()[3].point(lambda v: int(v * alpha))
    out = layer.copy()
    out.putalpha(a)
    return out


def neon_pulse(out_path, line1="January", line2="10", line2_small="th",
               color=NEON_PINK, beat=0.9, echoes=3,
               design=None, duration=3.0, fps=FPS, fade_out=True):
    """ネオンハートが鼓動で増殖するシーン。

    元ネタ: Boosted ポップアップショップ動画 (3本目) の 0-2.5秒と
    6-8秒。黒背景の上でネオンピンクのハートのアウトラインが
    鼓動ごとに外へ広がる残像 (エコー) を残しながら増えていく。
    文字は左からスライドインする太字サンセリフ。
    line1: 上段の文言。line2: 下段の大きな数字。line2_small:
    数字の右上に付く小さな文字 (例: "th")。
    beat: 鼓動の間隔 (秒)。echoes: 同時に見える残像の数。
    design: SVGファイルのパス (またはPIL画像)。指定するとハートの
    代わりにそのデザインが鼓動で増殖する。既定は
    designs/heart_outline.svg 相当のハート。
    """
    if design is not None:
        if isinstance(design, Image.Image):
            sprite = design.convert("RGBA")
            # 縦横比を保って画面に収める (横長PNGのCTA等が伸びないように)
            sprite = _fit_canvas(sprite, (W, H))
        else:
            from .svg_io import load_svg_layer
            sprite = load_svg_layer(design, (W, H))
    else:
        sprite = _neon_heart_sprite(color=color)
    f1 = fit_font(line1, "Liberation Sans:style=Bold", W - 40, 58)
    f2 = fit_font(line2, "Liberation Sans:style=Bold", W - 40, 170)
    f2s = load_font("Liberation Sans:style=Bold", 60)
    n = int(duration * fps)
    end_fade_start = duration - 0.4

    def frame_fn(i, t):
        frame = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        # エコー: 鼓動ごとに生まれ、外へ広がりながら消える残像
        for j in range(echoes):
            age = ((t / beat) + j / echoes) % 1.0
            sc = 1.0 + 0.38 * age
            al = 0.55 * (1 - age)
            frame.alpha_composite(_with_alpha(
                _scaled_about(sprite, W // 2, 540, sc), al))
        # 本体: 鼓動で少しだけ膨らむ
        bp = (t / beat) % 1.0
        thump = 1.0 + 0.05 * np.exp(-4 * bp)
        frame.alpha_composite(_scaled_about(sprite, W // 2, 540, thump))
        # 文字: 左からスライドイン
        pin = ease_out_cubic(clamp01(t / 0.5))
        dx = int(-360 * (1 - pin))
        alpha = clamp01(t / 0.3)
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        d.text((20 + dx, 380), line1, font=f1, fill=WHITE)
        d.text((20 + dx, 440), line2, font=f2, fill=WHITE)
        w2 = d.textlength(line2, font=f2)
        d.text((20 + dx + w2 + 8, 450), line2_small, font=f2s, fill=WHITE)
        frame.alpha_composite(_with_alpha(layer, alpha))
        if fade_out:
            end = clamp01((t - end_fade_start) / 0.4)
            if end > 0:
                frame.alpha_composite(
                    Image.new("RGBA", (W, H), (0, 0, 0, int(255 * end))))
        return frame

    return render_video(frame_fn, n, out_path, fps=fps)


def slide_panel(out_path, scene_a=None, scene_b=None,
                panel_color=WHITE, direction="from_right",
                duration=3.0, slide_dur=0.7,
                card_text=None, card_text_color=HOT_PINK,
                fps=FPS, fade_out=True):
    """無地のパネルが横からスライドインして場面を切り替える。

    元ネタ: Boosted ポップアップショップ動画 (3本目) の 2.5秒と
    8.2秒。白い無地パネルが右から入ってきて前の場面を覆い、
    新しい場面 (カード) に切り替わる。
    direction: 'from_right' / 'from_left' / 'from_bottom' / 'from_top'。
    scene_a: パネルの下に見える前の場面 (画像パス or PIL 画像)。
    既定は YF マスター写真。
    scene_b: パネルの後の場面。None のときは panel_color の無地に
    card_text を中央に置いたカードになる。画像パス or PIL 画像も可。
    """
    if scene_a is None:
        scene_a = load_bg(None, (W, H), 0.72)
    elif isinstance(scene_a, str):
        scene_a = load_bg(scene_a, (W, H), 0.72)
    else:
        scene_a = scene_a.convert("RGBA")
    pc = panel_color if len(panel_color) == 4 else panel_color + (255,)
    if scene_b is None:
        card = Image.new("RGBA", (W, H), pc)
        if card_text:
            d = ImageDraw.Draw(card)
            lines = card_text.split("\n")
            f = fit_font(max(lines, key=len), "Liberation Sans:style=Bold",
                         W - 80, 110)
            lh = int(110 * 1.15)
            y0 = 560 - lh * (len(lines) - 1) // 2
            for k, ln in enumerate(lines):
                draw_centered(d, W // 2, y0 + k * lh, ln, f,
                              card_text_color)
        scene_b = card
    elif isinstance(scene_b, str):
        scene_b = load_bg(scene_b, (W, H), 0.72)
    else:
        scene_b = scene_b.convert("RGBA")

    panel = Image.new("RGBA", (W, H), pc)
    n = int(duration * fps)
    end_fade_start = duration - 0.4

    def frame_fn(i, t):
        frame = scene_a.copy()
        p = ease_out_cubic(clamp01(t / slide_dur))
        if direction == "from_left":
            dx, dy = int(-W * (1 - p)), 0
        elif direction == "from_bottom":
            dx, dy = 0, int(H * (1 - p))
        elif direction == "from_top":
            dx, dy = 0, int(-H * (1 - p))
        else:  # from_right (既定)
            dx, dy = int(W * (1 - p)), 0
        tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        tmp.alpha_composite(panel, (dx, dy))
        frame.alpha_composite(tmp)
        if t >= slide_dur:
            a = clamp01((t - slide_dur) / 0.3)
            frame = Image.blend(frame.convert("RGB"),
                                scene_b.convert("RGB"), a).convert("RGBA")
        if fade_out:
            end = clamp01((t - end_fade_start) / 0.4)
            if end > 0:
                frame.alpha_composite(
                    Image.new("RGBA", (W, H), (0, 0, 0, int(255 * end))))
        return frame

    return render_video(frame_fn, n, out_path, fps=fps)


def _brush_band_layer(y_center, height, color, seed, wave=8):
    """筆跡(ブラシストローク)1本分のレイヤー (RGBA, 画面サイズ) を作る。

    重なる楕円を横に並べて帯にし、端に飛び散りの点を付けることで
    筆のギザギザした輪郭を再現する。seed 固定で再現性を保つ。
    """
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    rng = random.Random(seed)
    phase = rng.uniform(0, 6.28)
    x = -60
    while x < W + 60:
        cy = (y_center + wave * math.sin(2 * math.pi * x / 420 + phase)
              + rng.uniform(-6, 6))
        ry = height / 2 * rng.uniform(0.72, 1.28)
        rx = rng.uniform(18, 34)
        d.ellipse([x - rx, cy - ry, x + rx, cy + ry],
                  fill=color + (255,))
        x += rng.uniform(10, 18)
    # 端の飛び散り
    for _ in range(16):
        sx = rng.uniform(0, W)
        sy = y_center + rng.choice([-1, 1]) * (height / 2
                                               + rng.uniform(0, 22))
        sr = rng.uniform(2, 8)
        d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr],
                  fill=color + (255,))
    return layer


def _squiggle_layer(color, y_center=575, amp=26, span=150, width=20):
    """画面の左右端に少しだけはみ出すジグザグの筆跡 (RGBA) を作る。"""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for side in ("left", "right"):
        pts = []
        for k in range(7):
            if side == "left":
                x = -20 + k * (span / 6)
            else:
                x = W + 20 - k * (span / 6)
            y = y_center + (amp if k % 2 == 0 else -amp)
            pts.append((x, y))
        d.line(pts, fill=color + (255,), width=width, joint="curve")
    return layer


def _alt_cover(t, period, phase=0.0):
    """交互スイープの進行 (0→1): 色Aを保ち、色Bへなめ、色Bを保ち、
    色Aへ戻る。1周期: 保つ0.3 → なめる0.2 → 保つ0.3 → 戻る0.2。"""
    u = ((t / period) + phase) % 1.0
    if u < 0.3:
        return 0.0
    if u < 0.5:
        return ease_in_out((u - 0.3) / 0.2)
    if u < 0.8:
        return 1.0
    return 1.0 - ease_in_out((u - 0.8) / 0.2)


def brush_swipe(out_path, bg_path=None,
                top_text="#FashionFriday", bottom_text="Swipe Up",
                colors=(ORANGE_BRUSH, PURPLE_BRUSH),
                period=5.0, duration=5.0, fps=FPS, fade_out=True):
    """筆跡バンドが写真の上をなめ、色が交互に変わるループ。

    元ネタ: Boosted ファッション動画 (4本目) の全編 12秒。
    上下2本の筆跡 (ブラシストローク) バンドが写真の上に重なり、
    約5秒周期で色がオレンジ↔紫に交互に変わる。下のバンドは
    左から紫が入り、上のバンドは右から紫が入る (上のバンドは
    少し遅れて動く)。上のバンドの文言は紺の太字で、"#" だけ
    バンドの色に合わせて黄色↔紺に変わる。下のバンドは白の
    "Swipe Up"。両サイドの紫のジグザグ筆跡が少しだけ揺れる。
    colors: (色A, 色B)。period: 色が一周する時間 (秒)。
    duration の既定 5.0秒でちょうど1周期分。
    """
    photo = load_bg(bg_path, (W, H), 0.72).convert("RGBA")
    color_a, color_b = colors
    # 上下のバンド (色A / 色B の4枚を事前に作る)
    top_a = _brush_band_layer(193, 95, color_a, seed=11)
    top_b = _brush_band_layer(193, 95, color_b, seed=11)
    bot_a = _brush_band_layer(1150, 170, color_a, seed=23)
    bot_b = _brush_band_layer(1150, 170, color_b, seed=23)
    squig = _squiggle_layer(color_b)

    f_top = load_font("Liberation Sans:style=Bold", 64)
    f_bot = fit_font(bottom_text, "Liberation Sans:style=Bold",
                     W - 80, 48)
    n = int(duration * fps)
    end_fade_start = duration - 0.4

    def _clip_b(frame, layer_b, cover, direction):
        """色Bのレイヤーをスイープ進行分だけ切り取って重ねる。"""
        w = int(clamp01(cover) * W)
        if w <= 0:
            return
        if direction == "from_right":
            part = layer_b.crop((W - w, 0, W, H))
            frame.alpha_composite(part, (W - w, 0))
        else:  # from_left
            part = layer_b.crop((0, 0, w, H))
            frame.alpha_composite(part, (0, 0))

    def frame_fn(i, t):
        frame = photo.copy()
        # 下のバンド: 左から紫が入る (位相 0)
        frame.alpha_composite(bot_a)
        _clip_b(frame, bot_b, _alt_cover(t, period, 0.0), "from_left")
        # 上のバンド: 右から紫が入る (少し遅れて動く)
        frame.alpha_composite(top_a)
        c_top = _alt_cover(t, period, 0.1)
        _clip_b(frame, top_b, c_top, "from_right")
        # ジグザグ筆跡: 少しだけ上下に揺れる
        dy = int(6 * math.sin(2 * math.pi * t / period))
        tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        tmp.alpha_composite(squig, (0, dy))
        frame.alpha_composite(tmp)
        # 文字
        d = ImageDraw.Draw(frame)
        # 上のバンド: "#" はバンドの色に合わせて黄色↔紺
        hash_color = NAVY if c_top > 0.88 else HASH_YELLOW + (255,)
        x0, y_top = 44, 159
        if top_text.startswith("#"):
            d.text((x0, y_top), "#", font=f_top, fill=hash_color)
            x0 += int(d.textlength("#", font=f_top)) + 4
            d.text((x0, y_top), top_text[1:], font=f_top, fill=NAVY)
        else:
            d.text((x0, y_top), top_text, font=f_top, fill=NAVY)
        # 下のバンド: 白の "Swipe Up" を中央に
        draw_centered(d, W // 2, 1123, bottom_text, f_bot, WHITE)
        if fade_out:
            end = clamp01((t - end_fade_start) / 0.4)
            if end > 0:
                frame.alpha_composite(
                    Image.new("RGBA", (W, H), (0, 0, 0, int(255 * end))))
        return frame

    return render_video(frame_fn, n, out_path, fps=fps)


def _dense_polyline(pts, step=2.0):
    """折れ線を step 間隔の点列にし、累積弧長も返す。"""
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(seg / step))
        for k in range(1, n + 1):
            out.append((a[0] + (b[0] - a[0]) * k / n,
                        a[1] + (b[1] - a[1]) * k / n))
    lens = [0.0]
    for a, b in zip(out, out[1:]):
        lens.append(lens[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    return out, lens


def _draw_line_gap(draw, pts, gap_center, gap_len, fill, width):
    """折れ線を描く。gap_center が None でないときは、その前後
    gap_len の区間だけ抜いて描く (すき間が走る表現)。"""
    dense, lens = _dense_polyline(pts)
    if gap_center is None:
        draw.line(dense, fill=fill, width=width, joint="curve")
        return
    g0, g1 = gap_center - gap_len / 2, gap_center + gap_len / 2

    def flush(run):
        if len(run) >= 2:
            draw.line(run, fill=fill, width=width, joint="curve")

    run = []
    for pt, s in zip(dense, lens):
        if g0 <= s <= g1:
            flush(run)
            run = []
        else:
            run.append(pt)
    flush(run)


def _draw_circle_gap(draw, cx, cy, r, gap_angle, gap_span, fill, width):
    """円を描く。gap_angle (度・3時方向=0・時計回り) を中心に
    gap_span 度だけ抜く。"""
    bbox = [cx - r, cy - r, cx + r, cy + r]
    step = 2.0
    a = 0.0
    run_start = None
    while a < 360:
        inside = abs((a - gap_angle + 180) % 360 - 180) < gap_span / 2
        if not inside:
            if run_start is None:
                run_start = a
        else:
            if run_start is not None:
                draw.arc(bbox, start=run_start, end=a, fill=fill,
                         width=width)
                run_start = None
        a += step
    if run_start is not None:
        draw.arc(bbox, start=run_start, end=360, fill=fill, width=width)


def _spiral_points(cx, cy, r0, r1, turns, start_deg=-90):
    """渦巻きの点列。中心から外へ広がる (r0 が内側)。"""
    pts = []
    n = 60
    for k in range(n + 1):
        th = math.radians(start_deg) + 2 * math.pi * turns * k / n
        r = r0 + (r1 - r0) * k / n
        pts.append((cx + r * math.cos(th), cy + r * math.sin(th)))
    return pts


def _bezier_points(p0, p1, p2, n=40):
    """2次ベジェ曲線の点列。"""
    pts = []
    for k in range(n + 1):
        u = k / n
        x = (1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0]
        y = (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1]
        pts.append((x, y))
    return pts


def _arrow_head(draw, tip, angle_deg, arm=22, spread=155, fill=WHITE,
                width=8):
    """矢頭 (V字) を描く。angle_deg は進行方向 (度・3時=0・時計回り)。"""
    a1 = math.radians(angle_deg + spread)
    a2 = math.radians(angle_deg - spread)
    draw.line([tip, (tip[0] + arm * math.cos(a1),
                     tip[1] + arm * math.sin(a1))],
              fill=fill, width=width)
    draw.line([tip, (tip[0] + arm * math.cos(a2),
                     tip[1] + arm * math.sin(a2))],
              fill=fill, width=width)


# ---- arrow_doodle の配置 (元ネタ 1080x1920 の実測値を 720x1280 に換算) ----
# 写真: x 133-599, y 228-1057 (466x829)
# 文言 (オレンジ太字サンセリフ): NEW (129,171) / COLLECTION (352,352) /
#   COMING (41,720) / SOON (485,1027)
# 上の矢印: (278,189)->(597,189) の横線 + 下へ長い肘 (597,262) と大きな矢頭
# 左のカーブ矢印: 上部の大きな弧 (427,353)->(200,400) + 渦巻き
#   (中心187,413) -> 左下へ回って (87,620) で斜め下向き矢頭
# 右のシェブロン: 上向き "^" 3つ (x 603-670, 頂点 y 660/700/740)
# 左下の円+斜め矢印: 円の中心 (140,890) r47 / 斜め線 (170,920)->(493,1100)


def arrow_doodle(out_path, bg_path=None,
                 words=("NEW", "COLLECTION", "COMING", "SOON"),
                 accent=DOODLE_ORANGE, period=4.0,
                 duration=4.0, fps=FPS, fade_out=True):
    """黒背景の中央写真のまわりに手書き風の矢印を置く。

    元ネタ: Boosted ファッション動画 (5本目) の全編 12秒。写真も
    文言も矢印も静止していて、動くのは白い矢印の線の上に走る
    「すき間」だけ。すき間は 4秒周期のループで、上の横線と左下の
    斜め線を左→右へ走り抜ける (実測: 約294px/秒、すき間幅約33px、
    0.7秒に入り 1.8秒に抜ける)。円のすき間も同じ周期で回転する。
    カーブ矢印とシェブロンは静止 (実測で変化なし)。
    words: (左上, 右上, 左中, 右下) の4語。accent: 文字色。
    period: すき間が一周する時間 (秒)。duration の既定 4.0秒で
    ちょうど1周期分。
    """
    photo = load_bg(bg_path, (466, 829), 1.0).convert("RGBA")
    f_word = load_font("Liberation Sans:style=Bold", 52)
    f_coll = fit_font(words[1], "Liberation Sans:style=Bold", 340, 52)
    word_xy = [(129, 171), (352, 352), (41, 720), (485, 1027)]
    fonts = [f_word, f_coll, f_word, f_word]

    # 静止レイヤー (写真・文言・静止する矢印・矢頭)
    base = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    base.alpha_composite(photo, (133, 228))
    d = ImageDraw.Draw(base)
    for (x, y), f, w in zip(word_xy, fonts, words):
        d.text((x, y), w, font=f, fill=accent + (255,))
    # 左のカーブ矢印: 上部の大きな弧 + 渦巻き + 左下への回り込み
    arc = _bezier_points((427, 353), (280, 300), (200, 400))
    spiral = _spiral_points(187, 413, 10, 33, 1.25, start_deg=-45)
    sweep = _bezier_points(spiral[-1], (70, 500), (60, 553))
    d.line(arc + spiral + sweep + [(87, 620)], fill=WHITE, width=8,
           joint="curve")
    _arrow_head(d, (87, 620), 135, arm=40, fill=WHITE, width=8)
    # 右の三連シェブロン (上向き "^")
    for ay in (660, 700, 740):
        d.line([(603, ay + 25), (637, ay), (670, ay + 25)],
               fill=WHITE, width=8, joint="curve")
    # 上の矢印の肘と矢頭 (横線はすき間付きで毎フレーム描く)
    d.line([(597, 189), (597, 262)], fill=WHITE, width=8)
    _arrow_head(d, (597, 277), 90, arm=55, fill=WHITE, width=8)
    # 斜め矢印の矢頭 (線はすき間付きで毎フレーム描く)
    _arrow_head(d, (493, 1100), 29, arm=45, fill=WHITE, width=8)

    top_line = [(278, 189), (597, 189)]
    diag_line = [(170, 920), (493, 1100)]
    top_len = 319.0
    diag_len = math.hypot(493 - 170, 1100 - 920)
    gap_len = 33
    gap_speed = 294  # px/秒 (720x1280 換算の実測値)

    n = int(duration * fps)
    end_fade_start = duration - 0.4

    def frame_fn(i, t):
        frame = base.copy()
        d = ImageDraw.Draw(frame)
        phase = t % period
        # 円のすき間は周期いっぱい回転し続ける (周期開始時に左=180度)
        gap_angle = 180 + 360 * (phase / period)
        _draw_circle_gap(d, 140, 890, 47, gap_angle, 50, WHITE, 8)
        # 線のすき間は周期の 0.6秒〜1.85秒の間に線を走り抜ける
        if 0.6 <= phase <= 1.85:
            s = gap_speed * (phase - 0.7) - 11
            _draw_line_gap(d, top_line, s, gap_len, WHITE, 8)
            _draw_line_gap(d, diag_line, s / top_len * diag_len,
                           gap_len, WHITE, 8)
        else:
            d.line(top_line, fill=WHITE, width=8)
            d.line(diag_line, fill=WHITE, width=8)
        if fade_out:
            end = clamp01((t - end_fade_start) / 0.4)
            if end > 0:
                frame.alpha_composite(
                    Image.new("RGBA", (W, H), (0, 0, 0, int(255 * end))))
        return frame

    return render_video(frame_fn, n, out_path, fps=fps)


def _frame_pulse(u):
    """フレームの呼吸の進行 (0→1)。u は 0-1 の周期位置。

    0=枠が全部見える、1=枠が写真の裏に隠れる。実測 (6本目):
    0-0.6秒は全部見える → 0.6-1.6秒で引っ込む → 1.75-2.75秒は
    隠れたまま → 3.25-4.25秒で戻る → 4.25秒以降はまた全部見える。
    """
    u = u % 1.0
    if u < 0.10:
        return 0.0
    if u < 0.28:
        return ease_in_out((u - 0.10) / 0.18)
    if u < 0.45:
        return 1.0
    if u < 0.68:
        return 1.0 - ease_in_out((u - 0.45) / 0.23)
    return 0.0


def _fit_photo(path, size, centering=(0.5, 0.5)):
    """画像を size にカバー方式で切り取る (RGB)。"""
    img = Image.open(path).convert("RGB")
    return ImageOps.fit(img, size, Image.LANCZOS, centering=centering)


def _vertical_text(text, font, fill):
    """横書きの文言を 90度時計回りに回したレイヤーで返す
    (縦書きで上から下へ読む形)。"""
    tmp = Image.new("RGBA", (800, 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    d.text((0, 0), text, font=font, fill=fill)
    w = int(d.textlength(text, font=font))
    layer = tmp.crop((0, 0, w + 4, 34))
    return layer.rotate(-90, expand=True, resample=Image.BICUBIC)


# ---- frame_breathe の配置 (元ネタ 1080x1920 の実測値を 720x1280 に換算) ----
# 背景: テラコッタ (198,133,115)。枠: 淡ピンク (255,214,210)。
# 上のカード: 写真 x 290-673, y 363-913 (383x550)。
#   枠は写真より左右に大きく、左 37・右 16・上 1・下 33 はみ出す。
# 下のカード: 写真 x 44-353, y 576-1000 (309x424)。
#   枠は左 9・右 33・上 29・下 40 はみ出す (上は上のカードに隠れる)。
# 見出し "Pop-Up" / "Shop": アウトラインの太字サンセリフ、
#   左上 (31,48) から2行。縦書き "10.00-7.00" は右上、
#   "4/2 - 4/6" は右側、住所は左下の小さい文字。


def frame_breathe(out_path, bg_path=None, bg_path2=None,
                  title_lines=("Pop-Up", "Shop"),
                  time_text="10.00-7.00", date_text="4/2 - 4/6",
                  address="4118 West 13th Street, New York",
                  bg_color=TERRACOTTA, frame_color=FRAME_PINK,
                  period=6.0, duration=6.0, fps=FPS, fade_out=True):
    """2枚の写真カードの後ろの枠が呼吸するポスターレイアウト。

    元ネタ: Boosted ポップアップショップ動画 (6本目) の全編 12秒。
    写真も文言も静止していて、動くのは写真の後ろの淡ピンクの枠
    だけ。枠は約6秒周期で写真の裏に引っ込み (下と右が先に消え、
    左が最後)、2秒ほど隠れたまま、また戻ってくる。上下のカードは
    ほぼ同期していて、下のカードが少しだけ遅れる。
    見出しはアウトラインの大文字、右上に縦書きの時間、右側に
    縦書きの日付、左下に住所の小さい文字。
    bg_path: 上のカードの写真。bg_path2: 下のカードの写真。
    既定はどちらも YF マスター写真 (上下で切り取る位置を変える)。
    period: 枠が一周する時間 (秒)。duration の既定 6.0秒で
    ちょうど1周期分。
    """
    from .core import DEFAULT_BG
    bg_path = bg_path or DEFAULT_BG
    bg_path2 = bg_path2 or bg_path

    top_photo_rect = (290, 363, 383, 550)
    top_frame_rect = (253, 362, 436, 584)
    bot_photo_rect = (44, 576, 309, 424)
    bot_frame_rect = (35, 547, 351, 493)

    top_photo = _fit_photo(bg_path, (383, 550), centering=(0.5, 0.2))
    bot_photo = _fit_photo(bg_path2, (309, 424), centering=(0.5, 0.8))
    top_frame_img = Image.new("RGBA", (436, 584), frame_color + (255,))
    bot_frame_img = Image.new("RGBA", (351, 493), frame_color + (255,))

    # 静止レイヤー: 文言 (アウトライン見出し + 縦書き + 住所)
    # 見出しは元ネタが縦長のコンデンス書体なので、ExtraCondensed Bold
    # で描いてから横幅を実測値 (720換算で約250px) に絞る。
    title_layer = Image.new("RGBA", (560, 230), (0, 0, 0, 0))
    dt = ImageDraw.Draw(title_layer)
    f_title = load_font(
        "/usr/share/fonts/truetype/noto/NotoSans-ExtraCondensedBold.ttf",
        121)
    for k, ln in enumerate(title_lines):
        dt.text((0, k * 106), ln, font=f_title,
                fill=bg_color + (255,), stroke_width=3,
                stroke_fill=frame_color + (255,))
    title_w = max(int(dt.textlength(ln, font=f_title))
                  for ln in title_lines)
    title_layer = title_layer.crop((0, 0, title_w + 6, 230))
    title_layer = title_layer.resize(
        (250, title_layer.height), Image.LANCZOS)
    text_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    text_layer.alpha_composite(title_layer, (31, 48))
    d = ImageDraw.Draw(text_layer)
    f_vert = fit_font(time_text, "Liberation Sans:style=Bold", 155, 28)
    text_layer.alpha_composite(_vertical_text(
        time_text, f_vert, frame_color + (255,)), (665, 51))
    f_vert2 = fit_font(date_text, "Liberation Sans:style=Bold", 129, 24)
    text_layer.alpha_composite(_vertical_text(
        date_text, f_vert2, frame_color + (255,)), (660, 1064))
    f_addr = fit_font(address, SANS_QUERY, 330, 19)
    d.text((43, 1180), address, font=f_addr, fill=frame_color + (255,))

    bg = Image.new("RGBA", (W, H), bg_color + (255,))
    n = int(duration * fps)
    end_fade_start = duration - 0.4

    def _paste_frame(frame, img, rect, scale):
        x, y, w, h = rect
        nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
        small = img.resize((nw, nh), Image.LANCZOS)
        frame.alpha_composite(small, (x + (w - nw) // 2,
                                      y + (h - nh) // 2))

    def frame_fn(i, t):
        frame = bg.copy()
        # 下のカード (少し遅れる) → 上のカードの順に描く
        # (上のカードが下のカードの右上に重なるため)
        u_bot = (t / period - 0.05) % 1.0
        s_bot = 1.0 - 0.20 * _frame_pulse(u_bot)
        _paste_frame(frame, bot_frame_img, bot_frame_rect, s_bot)
        frame.alpha_composite(bot_photo.convert("RGBA"),
                              (bot_photo_rect[0], bot_photo_rect[1]))
        u_top = (t / period) % 1.0
        s_top = 1.0 - 0.20 * _frame_pulse(u_top)
        _paste_frame(frame, top_frame_img, top_frame_rect, s_top)
        frame.alpha_composite(top_photo.convert("RGBA"),
                              (top_photo_rect[0], top_photo_rect[1]))
        frame.alpha_composite(text_layer)
        if fade_out:
            end = clamp01((t - end_fade_start) / 0.4)
            if end > 0:
                frame.alpha_composite(
                    Image.new("RGBA", (W, H), (0, 0, 0, int(255 * end))))
        return frame

    return render_video(frame_fn, n, out_path, fps=fps)


# ---- stripe_flip / disc_flip の配置 (元ネタ 720x1280 の実測値、そのまま) ----
# バー: 4本 × 高さ130。y 0-130 (無地・黒) / 130-260 (FASHION・黄) /
#   260-390 (WEEK・黒) / 390-520 (READY・黄)。文言は白の太字サンセリフ、
#   左端 x 22-30、文字高さ約55px。バーの右端は x 379 (写真に19px重なる)。
# 円: 中心 (540,765) と (540,1108)、半径170。上半分が水色・下半分が黒。
# 周期: 4秒。0-1.0秒は静止 → 1.0-2.3秒のあいだにバーが4回反転し、
#   円は 1.0-1.6秒で1回転 → 2.3-4.0秒は静止。12秒で3周する。


def _stripe_state(u, active_start=1.0, interval=0.33, flip_dur=0.25,
                  flips=4):
    """縞フリップの状態を返す (state, p)。

    state: 0=初期配色 (黒・黄・黒・黄)、1=反転配色 (黄・黒・黄・黒)。
    p: 進行中のフリップの進行 (0→1)。フリップ中でなければ None。
    u は周期内の時刻 (0-period)。
    """
    if u < active_start:
        return 0, None
    k = int((u - active_start) / interval)
    if k >= flips:
        return flips % 2, None
    local = u - active_start - k * interval
    if local >= flip_dur:
        return (k + 1) % 2, None
    return k % 2, local / flip_dur


def stripe_flip(out_path, bg_path=None,
                lines=("FASHION", "WEEK", "READY"),
                colors=(STRIPE_YELLOW, STRIPE_DARK),
                period=4.0, duration=4.0,
                active_start=1.0, flip_interval=0.33, flip_dur=0.25,
                flips=4, fps=FPS, fade_out=True):
    """横縞のバーの色が、継ぎ目から広がるワイプで反転するポスター。

    元ネタ: Boosted ファッション動画 (7本目) の左上ブロック。
    4本の横バー (黄・黒の交互) の上に白の太字サンセリフ3行。
    文言は静止したまま、バーの色だけが反転する。反転は y=130 と
    y=390 の継ぎ目から上下へ広がるワイプで、約0.25秒。
    4秒周期で、1.0-2.3秒のあいだに4回反転して元の配色に戻る。
    下半分は写真 (既定は YF マスター)。
    lines: 2本目以降のバーに載せる文言 (3行)。colors: (黄色, 黒色)。
    period: 1周期の時間 (秒)。duration の既定 4.0秒でちょうど1周期分。
    flip_interval: 反転の間隔。flip_dur: 1回の反転にかかる時間。
    flips: 1周期あたりの反転回数 (偶数だと元の配色に戻る)。
    """
    photo = load_bg(bg_path, (W, H), 1.0).convert("RGBA")
    color_a, color_b = colors  # A=黄, B=黒
    band_h = 130
    n_bands = 4
    # 各バーの色: state 0 だと (黒・黄・黒・黄)、state 1 だとその反転。
    # ワイプは継ぎ目 (y=130 / y=390) から広がる:
    #   バー0: 下端 (130) から上へ / バー1: 上端 (130) から下へ
    #   バー2: 下端 (390) から上へ / バー3: 上端 (390) から下へ
    seam_edge = [(130, "up"), (130, "down"), (390, "up"), (390, "down")]
    fonts = [fit_font(ln, "Liberation Sans:style=Bold", W - 48, 76)
             for ln in lines]
    text_x = 24

    n = int(duration * fps)
    end_fade_start = duration - 0.4

    def _band_color(band, state):
        # state 0: 偶数バー=黒、奇数バー=黄。state 1: その反転。
        return color_a if (band + state) % 2 == 1 else color_b

    def frame_fn(i, t):
        frame = photo.copy()
        u = t % period
        state, p = _stripe_state(u, active_start, flip_interval,
                                 flip_dur, flips)
        d = ImageDraw.Draw(frame)
        for b in range(n_bands):
            y0, y1 = b * band_h, (b + 1) * band_h
            d.rectangle([0, y0, W, y1], fill=_band_color(b, state))
            if p is not None:
                # 新色が継ぎ目から広がる
                seam, direction = seam_edge[b]
                grow = int(band_h * p)
                if direction == "up":
                    d.rectangle([0, seam - grow, W, seam],
                                fill=_band_color(b, (state + 1) % 2))
                else:
                    d.rectangle([0, seam, W, seam + grow],
                                fill=_band_color(b, (state + 1) % 2))
        # 文言は静止 (バーの上に重ねる)
        for k, ln in enumerate(lines):
            d.text((text_x, (k + 1) * band_h + 40), ln, font=fonts[k],
                   fill=WHITE)
        if fade_out:
            end = clamp01((t - end_fade_start) / 0.4)
            if end > 0:
                frame.alpha_composite(
                    Image.new("RGBA", (W, H), (0, 0, 0, int(255 * end))))
        return frame

    return render_video(frame_fn, n, out_path, fps=fps)


def _half_disc_layer(cx, cy, r, ry, color_top, color_bottom):
    """半分ずつ色の違う楕円 (縦につぶれた円) のレイヤーを作る。

    pieslice の角度は3時方向=0で時計回り: 180→360度が上半分、
    0→180度が下半分。
    """
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    bbox = [cx - r, cy - ry, cx + r, cy + ry]
    d.pieslice(bbox, start=180, end=360, fill=color_top + (255,))
    d.pieslice(bbox, start=0, end=180, fill=color_bottom + (255,))
    return layer


def disc_flip(out_path, colors=(DISC_CYAN, DISC_DARK),
              radius=180, centers=((360, 400), (360, 880)),
              period=4.0, duration=4.0,
              flip_start=1.0, flip_dur=0.6,
              fps=FPS, fade_out=True):
    """上下半分で色の違う円が、コインのように縦に1回転する。

    元ネタ: Boosted ファッション動画 (7本目) の右下ブロック。
    白背景の上に2つの円 (上半分が水色・下半分が黒)。
    4秒周期で、1.0-1.6秒のあいだに水平の直径を軸に360度回転する。
    縦の長さは |cos θ| でつぶれ、途中で2回ぺしゃんこ (縦が0) になり、
    そのたびに上下の色が入れ替わる。1回転し終わると元の配色に戻る。
    colors: (上半分の色, 下半分の色)。radius: 円の半径。
    centers: 2つの円の中心。period: 1周期の時間 (秒)。
    duration の既定 4.0秒でちょうど1周期分。
    """
    color_top, color_bottom = colors
    n = int(duration * fps)
    end_fade_start = duration - 0.4

    def frame_fn(i, t):
        frame = Image.new("RGBA", (W, H), (255, 255, 255, 255))
        u = t % period
        if flip_start <= u < flip_start + flip_dur:
            theta = 2 * math.pi * (u - flip_start) / flip_dur
        else:
            theta = 0.0
        c = math.cos(theta)
        ry = max(1, int(radius * abs(c)))
        top, bottom = ((color_top, color_bottom) if c >= 0
                       else (color_bottom, color_top))
        for (cx, cy) in centers:
            frame.alpha_composite(_half_disc_layer(cx, cy, radius, ry,
                                                   top, bottom))
        if fade_out:
            end = clamp01((t - end_fade_start) / 0.4)
            if end > 0:
                frame.alpha_composite(
                    Image.new("RGBA", (W, H), (0, 0, 0, int(255 * end))))
        return frame

    return render_video(frame_fn, n, out_path, fps=fps)


# ---- 9本目: オーガニックビューティ "Organic Beauty" ----

def _draw_tracked_left(d, x, y, text, font, fill, tracking=14):
    """文字間を空けて左揃えで描く。"""
    for ch in text:
        d.text((x, y), ch, font=font, fill=fill)
        x += d.textlength(ch, font=font) + tracking


def _glow_text_mask(line="YOU GLOW", word="GIRL",
                    line_size=100, word_size=210,
                    line_y=95, word_y=195, x0=57, tracking=14):
    """2行タイトル (細字ライン + 太字ワード) のマスク (L 画像)。左揃え。

    実測 (720換算): ラインの上端 y≈95、ワードの上端 y≈195、左端 x≈57。
    """
    mask = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask)
    f_line = fit_font(line, SANS_QUERY, 560, line_size)
    _draw_tracked_left(d, x0, line_y, line, f_line, 255, tracking)
    f_word = fit_font(word, CONDENSED_BOLD, 640, word_size)
    d.text((x0, word_y), word, font=f_word, fill=255)
    return mask


def mask_text(out_path, bg_path=None,
              line="YOU GLOW", word="GIRL",
              panel_color=GLOW_TAN,
              hold_solid=0.35, wipe_in=0.35, hold_mask=1.2, wipe_out=0.35,
              duration=3.0, fps=FPS, fade_out=True):
    """色パネルが写真の上を横切り、文字が写真の窓になる。

    元ネタ: Boosted オーガニックビューティ動画 (9本目) の 1.1-1.8秒。
    写真の上に細字ライン + 太字ワード (パネルと同じ色)。タンの
    パネルが右から入って左へ抜けていくあいだ、パネルに覆われた
    部分だけ文字が写真の窓 (マスク) になり、写真が文字の中を
    ゆっくりパンする。パネルが去ると文字はまたベタ色に戻る。
    hold_solid: パネルが入るまでの時間 (秒)。wipe_in: パネルが
    入る時間。hold_mask: パネルが画面を覆っている時間。wipe_out:
    パネルが抜ける時間。残りはベタ文字のままホールド。
    duration の既定 3.0秒で ベタ 0.35秒 + 入り 0.35秒 +
    マスク 1.2秒 + 抜け 0.35秒 + ホールド 0.75秒。
    """
    photo_pil = load_bg(bg_path, (W, H), 1.0)
    m = np.asarray(_glow_text_mask(line, word)).astype(np.float32) / 255.0
    tan = np.zeros((H, W, 3), dtype=np.float32)
    tan[:, :] = panel_color
    n = int(duration * fps)
    end_fade_start = duration - 0.4
    t_in_end = hold_solid + wipe_in
    t_out_start = t_in_end + hold_mask
    t_out_end = t_out_start + wipe_out

    def frame_fn(i, t):
        s = 1.05 - 0.05 * clamp01(t / duration)
        photo = np.asarray(scaled(photo_pil, s).convert("RGB"))
        photo = photo.astype(np.float32)
        base = photo * (1.0 - m[..., None]) + tan * m[..., None]
        if t < hold_solid:
            x0, x1 = W, W
        elif t < t_in_end:
            u = ease_in_out((t - hold_solid) / wipe_in)
            x0, x1 = int(W * (1 - u)), W
        elif t < t_out_start:
            x0, x1 = 0, W
        elif t < t_out_end:
            u = ease_in_out((t - t_out_start) / wipe_out)
            x0, x1 = 0, int(W * (1 - u))
        else:
            x0, x1 = 0, 0
        out = base
        if x1 > x0:
            pm = np.zeros((H, W), dtype=np.float32)
            pm[:, x0:x1] = 1.0
            panel_region = tan * (1.0 - m[..., None]) + photo * m[..., None]
            out = base * (1.0 - pm[..., None]) + panel_region * pm[..., None]
        frame = Image.fromarray(out.astype(np.uint8), "RGB").convert("RGBA")
        if fade_out:
            end = clamp01((t - end_fade_start) / 0.4)
            if end > 0:
                frame.alpha_composite(
                    Image.new("RGBA", (W, H), (0, 0, 0, int(255 * end))))
        return frame

    return render_video(frame_fn, n, out_path, fps=fps)


def panel_text_layer(line, line_color, word, word_color,
                     line_size=84, word_size=170,
                     line_y=539, word_y=645):
    """中央揃えの2行テキスト (細字ライン + 太字ワード) の RGBA レイヤー。"""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    if line:
        f = fit_font(line, SANS_QUERY, 600, line_size)
        draw_centered(d, W // 2, line_y, line, f, line_color + (255,))
    if word:
        f = fit_font(word, CONDENSED_BOLD, 660, word_size)
        draw_centered(d, W // 2, word_y, word, f, word_color + (255,))
    return layer


def panel_scene(panel_color=GLOW_TAN,
                line="Natural Beauty Care", line_color=GLOW_TEAL,
                word="20% Off", word_color=GLOW_YELLOW,
                line_y=539, word_y=645):
    """無地パネル + 中央揃え2行テキストの静止画 (RGBA) を返す。"""
    bg = Image.new("RGBA", (W, H), panel_color + (255,))
    bg.alpha_composite(panel_text_layer(
        line, line_color, word, word_color, line_y=line_y, word_y=word_y))
    return bg


def _centered_text_mask(text, font, y):
    """中央揃えの1行テキストのマスク (H,W) float32。"""
    mask = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask)
    draw_centered(d, W // 2, y, text, font, 255)
    return np.asarray(mask).astype(np.float32) / 255.0


def panel_squeeze(out_path, bg_path=None,
                  line="Natural Beauty Care", word="20% Off",
                  panel_color=GLOW_TAN, line_color=GLOW_TEAL,
                  word_color=GLOW_YELLOW,
                  line_y=539, word_y=645,
                  band_top=465, band_bot=600,
                  hold=0.8, squeeze_dur=0.7, duration=3.0,
                  fps=FPS, fade_out=True):
    """全画面パネルが上下から写真に押されて中央の帯になる。

    元ネタ: Boosted オーガニックビューティ動画 (9本目) の 5.3-6.0秒。
    タンの全画面パネルにティールの細字ラインと黄色の太字ワード。
    写真が上下から入ってきてパネルを中央の帯まで絞り込む。
    帯に残るのは上のラインだけで、下のワードは覆われて消える。
    hold: 絞り込み開始までの時間 (秒)。squeeze_dur: 絞り込む時間。
    band_top / band_bot: 残る帯の上下端 (px)。line_y / word_y:
    2行のテキストの上端 (px)。実測 (720換算): ライン y≈539、
    ワード y≈645、帯 465-600。
    """
    photo_pil = load_bg(bg_path, (W, H), 1.0)
    f_line = fit_font(line, SANS_QUERY, 600, 84)
    m_line = _centered_text_mask(line, f_line, line_y)
    f_word = fit_font(word, CONDENSED_BOLD, 660, 170)
    m_word = _centered_text_mask(word, f_word, word_y)
    tan = np.zeros((H, W, 3), dtype=np.float32)
    tan[:, :] = panel_color
    teal = np.zeros((H, W, 3), dtype=np.float32)
    teal[:, :] = line_color
    yel = np.zeros((H, W, 3), dtype=np.float32)
    yel[:, :] = word_color
    n = int(duration * fps)
    end_fade_start = duration - 0.4

    def frame_fn(i, t):
        s = 1.05 - 0.05 * clamp01(t / duration)
        photo = np.asarray(scaled(photo_pil, s).convert("RGB"))
        photo = photo.astype(np.float32)
        u = ease_in_out(clamp01((t - hold) / squeeze_dur))
        y_top = int(band_top * u)
        y_bot = int(H - (H - band_bot) * u)
        pm = np.zeros((H, W), dtype=np.float32)
        pm[y_top:y_bot, :] = 1.0
        out = photo * (1.0 - pm[..., None]) + tan * pm[..., None]
        lm = m_line * pm
        out = out * (1.0 - lm[..., None]) + teal * lm[..., None]
        wm = m_word * pm
        out = out * (1.0 - wm[..., None]) + yel * wm[..., None]
        frame = Image.fromarray(out.astype(np.uint8), "RGB").convert("RGBA")
        if fade_out:
            end = clamp01((t - end_fade_start) / 0.4)
            if end > 0:
                frame.alpha_composite(
                    Image.new("RGBA", (W, H), (0, 0, 0, int(255 * end))))
        return frame

    return render_video(frame_fn, n, out_path, fps=fps)


def _hatch_grids(inset_x=63, inset_y=71):
    """斜線枠の座標グリッドを返す。

    lines: 斜線 (右上→左下、x + y = 一定) のマスク。
    band: 画面端の矩形帯 (外側が画面端、内側が inset 分だけ内側)。
    edge: 帯の各ピクセルの辺番号 (0=下、1=左、2=右、3=上)。
    角は上下の帯に含める (上帯・下帯は全幅、左右の帯はその間)。
    実測 (1080換算): 枠の内側 x≈95・y≈108、線間隔 59px・線幅 16px。
    枠は時間で少し動く (左の内側は 0.5秒で x≈95、5.7秒で x≈87)。
    """
    yy, xx = np.mgrid[0:H, 0:W]
    s = (yy + xx) % HATCH_PERIOD
    lines = s < HATCH_WIDTH
    band = np.zeros((H, W), dtype=bool)
    band[:inset_y, :] = True
    band[H - inset_y:, :] = True
    band[inset_y:H - inset_y, :inset_x] = True
    band[inset_y:H - inset_y, W - inset_x:] = True
    edge = np.full((H, W), -1, dtype=np.int8)
    edge[:inset_y, :] = 3
    edge[H - inset_y:, :] = 0
    edge[inset_y:H - inset_y, :inset_x] = 1
    edge[inset_y:H - inset_y, W - inset_x:] = 2
    return lines, band, edge


def _hatch_edge_yellow(phi, edge_id):
    """枠の1辺の黄色量 (0.0-1.0)。

    phi は白→黄→白の1周期 (1.0秒) の位相。実測 (30fps計測):
    白→黄は 1フレームでパッと切り替わる (0.92秒・6.67秒)。
    黄→白は 0.3秒かけて上→左→右→下の順に斜めにスイープして
    戻る (6.77-6.97秒で確認)。ここでは phi 0.5 で黄に切り替わり、
    phi 0.8 から辺ごとの遅れ付きで白に戻る形で近似する。
    """
    if phi < 0.5:
        return 0.0
    if phi < 0.8:
        return 1.0
    fall_delay = (0.13, 0.08, 0.05, 0.0)  # 下・左・右・上 (上から戻る)
    d = fall_delay[edge_id]
    return 1.0 - clamp01((phi - 0.8 - d) / 0.07)


def hatch_frame(out_path, bg_path=None, text="New", sub_text=None,
                layout="center", flash=True, period=1.0,
                in_dur=0.3, duration=3.0, fps=FPS, fade_out=True):
    """写真の周りの斜線枠が白↔黄で点滅する。

    元ネタ: Boosted ファッション動画 (11本目) "Sunnies" の
    0-2.6秒と 5.8-10秒。写真の周りに斜線 (ハッチ) の矩形枠が
    現れ、約1秒周期で白↔黄を繰り返す。白→黄はパッと切り替わり、
    黄→白は上→左→右→下の順に斜めにスイープして戻る。中央の
    太字サンセリフ文言は枠と逆相で黄↔白になり、パッと出る
    (1文字ずつではない)。写真はゆっくりズームインする。
    flash=False のときは枠はずっと白、文言はずっと黄 (元ネタの
    終盤 "Sunnies / Shop Now" の場面)。layout="lower" で
    下レイアウト (大見出し + 小さい副文言、どちらも中央揃え)
    になる。元ネタでは副文言 ("Shop Now") が先に出て 0.5秒後に
    大見出し ("Sunnies") が出る。
    text: 中央の文言 (既定 "New")。sub_text: 副文言
    (layout="lower" のとき下に表示)。period: 点滅1周期
    の時間。in_dur: 枠が出るまでの写真だけの時間。
    実測 (720換算): 枠の内側 x63・y71、文言 "New" は
    y≈603・幅247、"Sunnies" は中央揃えで y≈699・幅369、
    副文言 "Shop Now" は中央揃えで y≈810・幅243。
    """
    photo_pil = load_bg(bg_path, (W, H), 1.0)
    lines, band, edge = _hatch_grids()
    line_mask = lines & band
    white = np.array((255, 255, 255), dtype=np.float32)
    yellow = np.array(HATCH_YELLOW, dtype=np.float32)
    # 辺ごとの黄色量を入れるためのインデックスを先に作る
    edge_idx = [np.where(edge == e) for e in range(4)]

    lower = layout in ("lower", "lower-left")
    if lower:
        f_main = fit_font(text, CONDENSED_BOLD, 380, 150)
        f_sub = (fit_font(sub_text, "Liberation Sans:style=Bold", 260, 48)
                 if sub_text else None)
    else:
        f_main = fit_font(text, "Liberation Sans:style=Bold", 640, 110)
        f_sub = None
    # 描画位置はグリフの上端で合わせる (draw.text の y は em ボックス
    # の上端で、グリフはそれより下から始まるため)。
    _probe = Image.new("RGB", (10, 10))
    _pd = ImageDraw.Draw(_probe)
    off_main = _pd.textbbox((0, 0), text, font=f_main)[1]
    off_sub = (_pd.textbbox((0, 0), sub_text, font=f_sub)[1]
               if (lower and f_sub is not None and sub_text) else 0)

    n = int(duration * fps)
    end_fade_start = duration - 0.4

    def frame_fn(i, t):
        z = 1.0 + 0.03 * clamp01(t / duration)
        photo = np.asarray(scaled(photo_pil, z).convert("RGB"))
        photo = photo.astype(np.float32)
        out = photo.copy()
        a_in = clamp01((t - in_dur) / 0.15)
        if a_in > 0:
            if flash:
                phi = (t - in_dur) % period
                ymap = np.zeros((H, W), dtype=np.float32)
                for e in range(4):
                    ys, xs = edge_idx[e]
                    ymap[ys, xs] = _hatch_edge_yellow(phi, e)
                y_mean = float(ymap[line_mask].mean()) if line_mask.any() \
                    else 0.0
            else:
                ymap = np.zeros((H, W), dtype=np.float32)
                y_mean = 0.0
            line_col = (white[None, None, :]
                        * (1.0 - ymap[..., None])
                        + yellow[None, None, :] * ymap[..., None])
            out[line_mask] = (out[line_mask] * (1.0 - a_in)
                              + line_col[line_mask] * a_in)
            text_yellow = 1.0 - y_mean
        else:
            text_yellow = 1.0
        frame = Image.fromarray(out.astype(np.uint8), "RGB").convert("RGBA")
        # 文言 (枠と逆相: 枠が白いとき黄、枠が黄色いとき白)。
        # 元ネタではパッと出る (0.40秒で1フレーム目からほぼ全文)。
        col = tuple(int(round(HATCH_YELLOW[k] * text_yellow
                              + 255 * (1.0 - text_yellow)))
                    for k in range(3)) + (255,)
        a_text = clamp01((t - in_dur) / 0.1)
        d = ImageDraw.Draw(frame)
        if lower:
            # 副文言が先 (in_dur+0.1)、大見出しは 0.5秒遅れ
            if sub_text and f_sub is not None:
                a_sub = clamp01((t - in_dur - 0.1) / 0.1)
                if a_sub > 0:
                    sub_col = col[:3] + (int(255 * a_sub),)
                    draw_centered(d, W // 2, 810 - off_sub, sub_text,
                                  f_sub, sub_col)
            a_main = clamp01((t - in_dur - 0.6) / 0.1)
            if a_main > 0:
                main_col = col[:3] + (int(255 * a_main),)
                draw_centered(d, W // 2, 699 - off_main, text, f_main,
                              main_col)
        else:
            if a_text > 0:
                main_col = col[:3] + (int(255 * a_text),)
                draw_centered(d, W // 2, 603 - off_main, text, f_main,
                              main_col)
        if fade_out:
            end = clamp01((t - end_fade_start) / 0.4)
            if end > 0:
                frame.alpha_composite(
                    Image.new("RGBA", (W, H), (0, 0, 0, int(255 * end))))
        return frame

    return render_video(frame_fn, n, out_path, fps=fps)


def hatch_sweep(out_path, bg_path=None, text="Collection",
                line_alpha=160, blur=0,
                sweep_start=0.5, sweep_dur=1.2, band_w=2600,
                duration=3.0, fps=FPS, fade_out=True):
    """画面全体を斜線の帯が左上から右下へなめるワイプ。

    元ネタ: Boosted ファッション動画 (11本目) "Sunnies" の
    3.4-4.6秒。写真はぼかさない。太字サンセリフの文言が中央に
    あり、帯がかかっている間だけ黄色になり、帯がないときは白。
    実測: 帯は 3.4秒ごろ左上から入って 3.9-4.1秒ごろ全面を覆い、
    4.6秒ごろ右下へ抜ける (通り抜け約1.2秒)。線は枠と同じ
    間隔・幅・向き (右上→左下) の斜線で、白を約60%の不透明度で
    重ねたもの。帯の境界は x+y=一定の斜め線。
    sweep_start: 帯が入り始める時間。sweep_dur: 帯が通り抜ける
    時間。band_w: 帯の幅 (斜め方向の px、W+H=2000より広いと
    全面カバーのホールドができる)。blur: 写真のぼかし。
    """
    photo = load_bg(bg_path, (W, H), 1.0)
    if blur:
        photo = photo.filter(ImageFilter.GaussianBlur(blur))
    photo_np = np.asarray(photo.convert("RGB")).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    s = (yy + xx) % HATCH_PERIOD
    lines = s < HATCH_WIDTH
    diag = xx + yy  # 左上 0 → 右下 W+H
    f = fit_font(text, "Liberation Sans:style=Bold", 640, 120)
    a = line_alpha / 255.0
    n = int(duration * fps)
    end_fade_start = duration - 0.4
    _probe = Image.new("RGB", (10, 10))
    off = ImageDraw.Draw(_probe).textbbox((0, 0), text, font=f)[1]

    def frame_fn(i, t):
        u = clamp01((t - sweep_start) / sweep_dur)
        # 帯の先端 c が 0→(W+H+band_w) へ進む。帯 [c-band_w, c] が
        # 画面を覆うのは c が W+H に達したとき (全面カバー)。
        c = u * ((W + H) + band_w)
        band = (diag >= c - band_w) & (diag <= c)
        mask = lines & band
        out = photo_np.copy()
        out[mask] = out[mask] * (1.0 - a) + 255.0 * a
        band_frac = float(band.mean())
        ty = clamp01((band_frac - 0.25) / 0.3)
        col = tuple(int(round(HATCH_YELLOW[k] * ty
                              + 255 * (1.0 - ty)))
                    for k in range(3)) + (255,)
        frame = Image.fromarray(out.astype(np.uint8), "RGB").convert("RGBA")
        d = ImageDraw.Draw(frame)
        draw_centered(d, W // 2, 601 - off, text, f, col)
        if fade_out:
            end = clamp01((t - end_fade_start) / 0.4)
            if end > 0:
                frame.alpha_composite(
                    Image.new("RGBA", (W, H), (0, 0, 0, int(255 * end))))
        return frame

    return render_video(frame_fn, n, out_path, fps=fps)


def _rgba(col):
    """3要素でも4要素でも RGBA 4要素にそろえる。"""
    return tuple(col[:3]) + (255,)


def _rgba_a(col, alpha):
    """3要素でも4要素でも RGBA 4要素にそろえ、alpha を付ける。"""
    return tuple(col[:3]) + (int(255 * alpha),)


def _stack_card(bg_path, card_w=560, card_h=900,
                frame_colors=(JUICE_ORANGE, JUICE_BLUE, WHITE), step=26):
    """写真カード + 後ろに斜めにずらして重ねた色枠 (RGBA)。

    写真が右上にあり、枠が左下へ段々に覗く。j=0 (オレンジ) が一番外。
    """
    from .core import DEFAULT_BG
    bg_path = bg_path or DEFAULT_BG
    n = len(frame_colors)
    w = card_w + step * n
    h = card_h + step * (n - 1)
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for j, col in enumerate(frame_colors):
        x0 = step * j
        y0 = step * (n - 1 - j)
        d.rectangle([x0, y0, x0 + card_w, y0 + card_h], fill=_rgba(col))
    photo = ImageOps.fit(Image.open(bg_path).convert("RGB"),
                         (card_w, card_h), Image.LANCZOS)
    layer.alpha_composite(photo.convert("RGBA"), (step * n, 0))
    return layer


def stack_frames(out_path, bg_path=None, bg_color=JUICE_RED,
                 frame_colors=(JUICE_ORANGE, JUICE_BLUE, WHITE),
                 scene_b=None, duration=3.0, spin_dur=1.5,
                 angle_start=-28, scale_start=0.12, scale_end=1.35,
                 fps=FPS, fade_out=True):
    """色枠を重ねた写真カードが回転しながら大きくなって画面を覆う。

    元ネタ: Boosted フルーツ爆発ジュース広告 (12本目) の冒頭
    0-1.6秒と場面転換 8.1-8.6秒。赤背景の上で、オレンジ・青・白の
    枠を重ねた写真カードが小さく斜めの状態から回転しつつ拡大して
    画面いっぱいになり、最後に scene_b へクロスフェードする。
    spin_frame との違い: 枠が1枚ではなく色違いで3枚重なっていて、
    小さい状態 (約0.12倍) から始まる。
    frame_colors: 外側から順の枠の色。scale_start / scale_end:
    始まりと終わりの大きさ。angle_start: 始まりの傾き (度)。
    """
    from .core import DEFAULT_BG
    bg_path = bg_path or DEFAULT_BG
    stack = _stack_card(bg_path, frame_colors=frame_colors)
    sw, sh = stack.size
    if scene_b is None:
        scene_b = photo_scene(line="Prepare", word="yourself",
                              line_size=58, word_size=130,
                              line_y=560, word_y=620)
    else:
        scene_b = scene_b.convert("RGBA") if isinstance(
            scene_b, Image.Image) else load_bg(scene_b, (W, H), 0.72)

    n = int(duration * fps)
    end_fade_start = duration - 0.4

    def frame_fn(i, t):
        p = ease_out_cubic(clamp01(t / spin_dur))
        angle = angle_start * (1 - p)
        scale = scale_start + (scale_end - scale_start) * p
        frame = Image.new("RGBA", (W, H), _rgba(bg_color))
        rot = stack.rotate(angle, expand=True, resample=Image.BICUBIC)
        rw, rh = rot.size
        target_h = int(sh * scale)
        nw = max(1, int(rw * target_h / rh))
        small = rot.resize((nw, target_h), Image.LANCZOS)
        frame.alpha_composite(small, ((W - nw) // 2, (H - target_h) // 2))
        if t >= spin_dur:
            a = clamp01((t - spin_dur) / 0.5)
            frame = Image.blend(frame.convert("RGB"),
                                scene_b.convert("RGB"), a).convert("RGBA")
        if fade_out:
            end = clamp01((t - end_fade_start) / 0.4)
            if end > 0:
                frame.alpha_composite(
                    Image.new("RGBA", (W, H), (0, 0, 0, int(255 * end))))
        return frame

    return render_video(frame_fn, n, out_path, fps=fps)


def color_cycle(out_path, bg_path=None, lines=("Prepare", "yourself"),
                sub_text=None, colors=(JUICE_RED, JUICE_BLUE, WHITE,
                                       JUICE_ORANGE),
                period=0.5, border=False, border_phase=1,
                duration=3.0, fps=FPS, fade_out=True):
    """太字の文言の色が一定間隔で切り替わる (枠も連動)。

    元ネタ: Boosted フルーツ爆発ジュース広告 (12本目) の全編。
    リンゴの爆発の上で "Prepare yourself" が赤↔青に、パイナップル
    の上で "explosion of flavor" が青↔赤に、スイカの上で
    "New fusion tasting menu" が赤→白→青→黄→赤と切り替わる。
    枠も出たり消えたりしながら赤・青・白に切り替わる。
    colors: 切り替わる色の並び (順に巡回)。period: 1色あたりの
    時間 (秒)。border: 枠を出すか。border_phase: 枠の色を文言から
    何色ずらすか。sub_text: 太字の上に置く細字の小さい文言。
    """
    photo = load_bg(bg_path, (W, H), 1.0)
    f = fit_font(max(lines, key=len), "Liberation Sans:style=Bold",
                 640, 130)
    fs = load_font("Liberation Sans", 44) if sub_text else None
    n = int(duration * fps)
    end_fade_start = duration - 0.4
    line_h = int(f.size * 1.08)

    def frame_fn(i, t):
        idx = int(t / period) % len(colors)
        col = _rgba(colors[idx])
        if border:
            bcol = _rgba(colors[(idx + border_phase) % len(colors)])
            inset = 12
            inner = photo.resize((W - 2 * inset, H - 2 * inset),
                                 Image.LANCZOS)
            frame = Image.new("RGBA", (W, H), bcol)
            frame.alpha_composite(inner, (inset, inset))
        else:
            frame = photo.copy()
        d = ImageDraw.Draw(frame)
        y = 560
        if sub_text:
            d.text((40, y - 64), sub_text, font=fs, fill=col)
        for line in lines:
            d.text((40, y), line, font=f, fill=col)
            y += line_h
        if fade_out:
            end = clamp01((t - end_fade_start) / 0.4)
            if end > 0:
                frame.alpha_composite(
                    Image.new("RGBA", (W, H), (0, 0, 0, int(255 * end))))
        return frame

    return render_video(frame_fn, n, out_path, fps=fps)


def chevron_sweep(out_path, scene_a=None, scene_b=None,
                  colors=(JUICE_RED, JUICE_ORANGE, JUICE_BLUE, WHITE),
                  sweep_start=0.5, sweep_dur=0.6, stagger=0.12,
                  band_w=120, dip=260, duration=3.0,
                  fps=FPS, fade_out=True):
    """">" の形の色帯が右から左へなめて場面を切り替える。

    元ネタ: Boosted フルーツ爆発ジュース広告 (12本目) の 5.0-5.6秒。
    赤・オレンジ・青・白の ">" の帯が右端から入り、左へなめていく。
    帯が通り過ぎた右側から次の場面が現れる。
    chevron_swipe との違い: 帯が4色で、去る場面のズームはなく、
    進行方向が右→左。
    colors: 先頭から順の帯の色。sweep_start: 帯が入り始める時間。
    sweep_dur: 1本の帯が通り抜ける時間。stagger: 帯ごとの遅れ。
    band_w: 帯の太さ。dip: "<" の尖りの深さ。
    """
    if scene_a is None:
        scene_a = photo_scene(line="Prepare", word="yourself",
                              line_size=58, word_size=130,
                              line_y=560, word_y=620)
    else:
        scene_a = scene_a.convert("RGBA") if isinstance(
            scene_a, Image.Image) else load_bg(scene_a, (W, H), 0.72)
    if scene_b is None:
        scene_b = photo_scene(line="for an", word="explosion",
                              line_size=58, word_size=150,
                              line_y=560, word_y=620)
    else:
        scene_b = scene_b.convert("RGBA") if isinstance(
            scene_b, Image.Image) else load_bg(scene_b, (W, H), 0.72)

    n = int(duration * fps)
    end_fade_start = duration - 0.4
    travel = W + 2 * (dip + band_w)

    def _band_tip(j, t):
        uu = clamp01((t - sweep_start - j * stagger) / sweep_dur)
        return W + (dip + band_w) - uu * travel, uu

    def frame_fn(i, t):
        frame = scene_a.copy()
        last_tip, _ = _band_tip(len(colors) - 1, t)
        if last_tip + dip < W:
            mask = Image.new("L", (W, H), 0)
            dm = ImageDraw.Draw(mask)
            dm.rectangle([max(0, int(last_tip + dip)), 0, W, H], fill=255)
            frame.paste(scene_b, (0, 0), mask)
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dl = ImageDraw.Draw(layer)
        for j, col in enumerate(colors):
            tip, uu = _band_tip(j, t)
            if uu <= 0 or tip + dip < 0:
                continue
            pts = [(tip, H // 2), (tip + dip, 0),
                   (tip + dip - band_w, 0), (tip - band_w, H // 2),
                   (tip + dip - band_w, H), (tip + dip, H)]
            dl.polygon(pts, fill=_rgba(col))
        frame.alpha_composite(layer)
        if fade_out:
            end = clamp01((t - end_fade_start) / 0.4)
            if end > 0:
                frame.alpha_composite(
                    Image.new("RGBA", (W, H), (0, 0, 0, int(255 * end))))
        return frame

    return render_video(frame_fn, n, out_path, fps=fps)


# ---- 13本目: マーケティング代理店 "Yeti" ----
# 青い毛むくじゃらのイエティが踊る動画。紺の背景と濃いティールの
# 文字が基調。文言: "Dance your way" → "to digital marketing
# success." → "Create content worth sharing." →
# "Yeti / Marketing Agency / www.yetiviral.com"。
YETI_NAVY = (2, 20, 42)         # 背景・帯・枠の紺 (実測値)
YETI_TEAL = (10, 80, 105)       # "Dance" のベタ文字の濃ティール (実測値)
YETI_STEEL = (120, 175, 205)    # "your way" の細字スティールブルー
YETI_BLUE = (50, 90, 160)       # "to digital marketing" の細字ブルー
YETI_CHEVRON_BLUE = (5, 51, 123)  # シェブロンの青 (実測値)
YETI_LIGHT = (203, 211, 227)    # シェブロンの淡い帯 (実測値)


def text_fill_flip(out_path, bg_path=None,
                   word="Dance", sub="your way",
                   solid_color=YETI_TEAL, bg_color=YETI_NAVY,
                   word_size=180, sub_size=90,
                   word_y=620, sub_y=780,
                   flip_period=1.3, fade_in=0.4, duration=3.0,
                   fps=FPS, fade_out=True):
    """太字ワード+細字サブラインのフィルがベタ色と写真で切り替わる。

    元ネタ: Boosted マーケティング代理店動画 (13本目) の 0.5-2.9秒。
    写真の上に濃いティールのベタ文字で "Dance / your way" が出て、
    背景が紺に変わると同じ文字が写真の質感で埋まったフィル文字に
    なる。ベタとフィルが約0.65秒ごとに切り替わる。
    word / sub: 2行の文言。solid_color: ベタ時の文字色。bg_color:
    フィル時の背景色。word_size / sub_size: 文字サイズ。
    word_y / sub_y: 2行の上端 (px)。flip_period: ベタ→フィル→ベタ
    の1周期 (秒)。fade_in: 最初の文字のフェードイン時間。
    """
    photo_arr = np.asarray(
        load_bg(bg_path, (W, H), 1.0).convert("RGB")).astype(np.float32)
    mask_img = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask_img)
    f_word = fit_font(word, "Liberation Sans:style=Bold", 640, word_size)
    f_sub = fit_font(sub, SANS_QUERY, 560, sub_size)
    draw_centered(d, W // 2, word_y, word, f_word, 255)
    draw_centered(d, W // 2, sub_y, sub, f_sub, 255)
    m = np.asarray(mask_img).astype(np.float32) / 255.0
    solid = np.zeros((H, W, 3), dtype=np.float32)
    solid[:, :] = solid_color
    bg = np.zeros((H, W, 3), dtype=np.float32)
    bg[:, :] = bg_color
    n = int(duration * fps)
    end_fade_start = duration - 0.4

    def frame_fn(i, t):
        m_eff = m * clamp01(t / fade_in)
        # 0=ベタ、1=フィル。境界付近だけ短くクロスフェードする矩形波。
        s = math.sin(2 * math.pi * (t - fade_in) / flip_period)
        w = clamp01(0.5 + s * 2.0)
        out_a = photo_arr * (1.0 - m_eff[..., None]) + solid * m_eff[..., None]
        out_b = bg * (1.0 - m_eff[..., None]) + photo_arr * m_eff[..., None]
        out = out_a * (1.0 - w) + out_b * w
        frame = Image.fromarray(out.astype(np.uint8), "RGB").convert("RGBA")
        if fade_out:
            end = clamp01((t - end_fade_start) / 0.4)
            if end > 0:
                frame.alpha_composite(
                    Image.new("RGBA", (W, H), (0, 0, 0, int(255 * end))))
        return frame

    return render_video(frame_fn, n, out_path, fps=fps)


def band_shrink(out_path, bg_path=None,
                text="success.", band_color=YETI_NAVY,
                text_color=WHITE, band_y=633, band_h=100,
                shrink_start=0.5, shrink_dur=0.6, hold=0.6, fade_dur=0.3,
                duration=3.0, fps=FPS, fade_out=True):
    """写真の上の紺の帯が横にしぼんで消える。

    元ネタ: Boosted マーケティング代理店動画 (13本目) の 5.6-6.3秒。
    紺の場面が左へ抜けたあと、写真の上に残った "success." 入りの
    紺の帯が左右から中央へしぼみ、文字幅まで細くなって消える。
    text: 帯の中の文言。band_color / text_color: 帯と文字の色。
    band_y / band_h: 帯の上端と高さ (px)。shrink_start: しぼみ始め。
    shrink_dur: しぼむ時間。hold: 細い帯のままの時間。fade_dur:
    消える時間。
    """
    photo = load_bg(bg_path, (W, H), 1.0)
    f = fit_font(text, "Liberation Sans:style=Bold", 640, 130)
    probe = Image.new("RGB", (10, 10))
    dd = ImageDraw.Draw(probe)
    min_w = dd.textlength(text, font=f) + 60
    n = int(duration * fps)
    end_fade_start = duration - 0.4

    def frame_fn(i, t):
        frame = photo.copy()
        p = ease_in_out(clamp01((t - shrink_start) / shrink_dur))
        w_band = W - (W - min_w) * p
        a = 1.0
        if t >= shrink_start + shrink_dur + hold:
            a = 1.0 - clamp01(
                (t - (shrink_start + shrink_dur + hold)) / fade_dur)
        if a > 0:
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            dl = ImageDraw.Draw(layer)
            x0 = (W - w_band) / 2
            dl.rectangle([x0, band_y, x0 + w_band, band_y + band_h],
                         fill=_rgba_a(band_color, a))
            draw_centered(dl, W // 2, band_y + 5, text, f,
                          _rgba_a(text_color, a))
            frame.alpha_composite(layer)
        if fade_out:
            end = clamp01((t - end_fade_start) / 0.4)
            if end > 0:
                frame.alpha_composite(
                    Image.new("RGBA", (W, H), (0, 0, 0, int(255 * end))))
        return frame

    return render_video(frame_fn, n, out_path, fps=fps)


def frame_flash(out_path, bg_path=None,
                lines=("Create content", "worth sharing."),
                text_color=YETI_TEAL, frame_color=YETI_NAVY,
                line_y=540, pitch=95, inset=30, thick=16,
                flash_start=0.8, flash_dur=0.7, duration=3.0,
                fps=FPS, fade_out=True):
    """写真の周りの枠が一瞬だけ現れて消える。

    元ネタ: Boosted マーケティング代理店動画 (13本目) の 6.6-7.1秒。
    "Create content worth sharing." の細字テキストが出たあと、
    写真の周りに紺の枠が一瞬だけ現れて消える。
    lines: 2行の文言。line_y: 1行目の上端。pitch: 行間。
    inset: 写真端から枠までの距離。thick: 枠の太さ。
    flash_start: 枠が出始める時間。flash_dur: 枠の表示時間
    (フェードイン・ホールド・フェードアウトを含む)。
    """
    photo = load_bg(bg_path, (W, H), 1.0)
    f = fit_font(max(lines, key=len), SANS_QUERY, 600, 84)
    text_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(text_layer)
    for k, ln in enumerate(lines):
        draw_centered(d, W // 2, line_y + k * pitch, ln, f,
                      text_color + (255,))
    n = int(duration * fps)
    end_fade_start = duration - 0.4

    def frame_fn(i, t):
        frame = photo.copy()
        a_text = clamp01(t / 0.5)
        if a_text > 0:
            layer = text_layer.copy()
            alpha = layer.split()[3].point(lambda v: int(v * a_text))
            layer.putalpha(alpha)
            frame.alpha_composite(layer)
        u = (t - flash_start) / flash_dur
        if 0 < u < 1:
            a = min(u / 0.2, 1.0, (1 - u) / 0.3)
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            dl = ImageDraw.Draw(layer)
            fc = frame_color + (int(255 * a),)
            dl.rectangle([inset, inset, W - inset, inset + thick], fill=fc)
            dl.rectangle([inset, H - inset - thick, W - inset, H - inset],
                         fill=fc)
            dl.rectangle([inset, inset, inset + thick, H - inset], fill=fc)
            dl.rectangle([W - inset - thick, inset, W - inset, H - inset],
                         fill=fc)
            frame.alpha_composite(layer)
        if fade_out:
            end = clamp01((t - end_fade_start) / 0.4)
            if end > 0:
                frame.alpha_composite(
                    Image.new("RGBA", (W, H), (0, 0, 0, int(255 * end))))
        return frame

    return render_video(frame_fn, n, out_path, fps=fps)

"""reelkit.titles -- タイトル系パターン

Boosted風リールのタイポグラフィ3種。
どれも写真(既定は YF マスター画像)の上に文字を重ねる。
"""
from PIL import Image, ImageDraw

from .core import (
    W, H, FPS, DEFAULT_BG, NAVY, GOLD, WHITE,
    SANS_QUERY, SERIF_BOLD_QUERY,
    load_font, fit_font, draw_tracked, draw_centered,
    text_layer, with_alpha, shifted, scaled,
    clamp01, ease_out_cubic, ease_out_back,
    load_bg, render_video,
)


# ---- 静止シーン (ワイプの前後シーンとしても使う) ----
def photo_scene(bg_path=None, line="", word="", line_size=58, word_size=165,
                line_y=600, word_y=660, darken=0.72,
                line_color=WHITE, word_color=WHITE, tracking=12,
                size=(W, H)):
    """写真 + 細字ライン + 巨大セリフの静止画を返す (RGBA)。"""
    w, h = size
    bg = load_bg(bg_path, size, darken)
    d = ImageDraw.Draw(bg)
    if line:
        f = load_font(SANS_QUERY, line_size)
        draw_tracked(d, w // 2, line_y, line, f, line_color, tracking)
    if word:
        f = fit_font(word, SERIF_BOLD_QUERY, w - 80, word_size)
        draw_centered(d, w // 2, word_y, word, f, word_color)
    return bg


def white_card_scene(line="", word="", line_size=58, word_size=130,
                     line_y=600, word_y=660,
                     line_color=NAVY, word_color=GOLD, tracking=12,
                     size=(W, H)):
    """白カード + 紺細字 + 金セリフの静止画を返す (RGBA)。"""
    w, h = size
    bg = Image.new("RGBA", size, (255, 255, 255, 255))
    d = ImageDraw.Draw(bg)
    if line:
        f = load_font(SANS_QUERY, line_size)
        draw_tracked(d, w // 2, line_y, line, f, line_color, tracking)
    if word:
        f = fit_font(word, SERIF_BOLD_QUERY, w - 80, word_size)
        draw_centered(d, w // 2, word_y, word, f, word_color)
    return bg


def box_scene(bg_path=None, text="The source is", text_size=62,
              box_y=620, box_h=120, margin=36, darken=0.72,
              text_color=NAVY, size=(W, H)):
    """写真 + 白ボックス + 紺文字の静止画を返す (RGBA)。"""
    w, h = size
    bg = load_bg(bg_path, size, darken)
    d = ImageDraw.Draw(bg)
    d.rectangle([margin, box_y, w - margin, box_y + box_h],
                fill=(255, 255, 255, 255))
    f = load_font(SANS_QUERY, text_size)
    draw_centered(d, w // 2, box_y + (box_h - text_size) // 2 - 6,
                  text, f, text_color)
    return bg


# ---- 動画パターン ----
def title_card(out_path, bg_path=None, line="Processing", word="FAKE",
               duration=3.0, fps=FPS, line_size=66, word_size=210,
               line_y=640, word_y=700, tracking=14, darken=0.72,
               line_color=WHITE, word_color=WHITE):
    """細字ラインが上がってきて、巨大セリフがポンと出る。

    元ネタ: Boosted リールの "Processing / FAKE"。
    """
    bg = load_bg(bg_path, (W, H), darken)

    def thin_layer():
        f = load_font(SANS_QUERY, line_size)
        def d(draw):
            draw_tracked(draw, W // 2, line_y, line, f, line_color, tracking)
        return text_layer(d)

    def big_layer():
        f = fit_font(word, SERIF_BOLD_QUERY, W - 60, word_size)
        def d(draw):
            draw_centered(draw, W // 2, word_y, word, f, word_color)
        return text_layer(d)

    l_thin, l_big = thin_layer(), big_layer()
    n = int(duration * fps)
    end_fade_start = duration - 0.4

    def frame_fn(i, t):
        frame = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        frame.alpha_composite(bg)
        a_out = 1 - clamp01((t - end_fade_start) / 0.4)
        if a_out > 0:
            p = ease_out_cubic((t - 0.2) / 0.5)
            frame.alpha_composite(
                shifted(with_alpha(l_thin, p * a_out), dy=int((1 - p) * 30)))
            p2 = ease_out_back((t - 0.55) / 0.45)
            sc = 0.85 + 0.15 * p2
            frame.alpha_composite(
                scaled(with_alpha(l_big, clamp01((t - 0.55) / 0.3) * a_out), sc))
        return frame

    return render_video(frame_fn, n, out_path, fps=fps)


def box_caption(out_path, bg_path=None, text="The source is",
                duration=2.5, fps=FPS, text_size=62,
                box_y=620, box_h=120, margin=36, darken=0.72,
                text_color=NAVY):
    """白ボックスが左からスライドインして紺文字が出る。

    元ネタ: Boosted リールの "The source is"。
    """
    bg = load_bg(bg_path, (W, H), darken)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rectangle([margin, box_y, W - margin, box_y + box_h],
                fill=(255, 255, 255, 255))
    f = load_font(SANS_QUERY, text_size)
    draw_centered(d, W // 2, box_y + (box_h - text_size) // 2 - 6,
                  text, f, text_color)
    n = int(duration * fps)
    end_fade_start = duration - 0.4

    def frame_fn(i, t):
        frame = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        frame.alpha_composite(bg)
        a = clamp01((t - 0.0) / 0.4) * (1 - clamp01((t - end_fade_start) / 0.4))
        if a > 0:
            slide = ease_out_cubic(t / 0.5)
            tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            tmp.alpha_composite(layer, (int((1 - slide) * -500), 0))
            frame.alpha_composite(with_alpha(tmp, a))
        return frame

    return render_video(frame_fn, n, out_path, fps=fps)


def white_card(out_path, line="Now", word="Share me",
               duration=2.5, fps=FPS, line_size=66, word_size=150,
               line_y=640, word_y=700, tracking=14,
               line_color=NAVY, word_color=GOLD):
    """白カードに紺細字と金セリフが下から上がってくる。

    元ネタ: Boosted リールの "Now / Share me"。
    """
    def now_layer():
        f = load_font(SANS_QUERY, line_size)
        def d(draw):
            draw_tracked(draw, W // 2, line_y, line, f, line_color, tracking)
        return text_layer(d)

    def gold_layer():
        f = fit_font(word, SERIF_BOLD_QUERY, W - 80, word_size)
        def d(draw):
            draw_centered(draw, W // 2, word_y, word, f, word_color)
        return text_layer(d)

    l_now, l_gold = now_layer(), gold_layer()
    n = int(duration * fps)
    end_fade_start = duration - 0.4

    def frame_fn(i, t):
        frame = Image.new("RGBA", (W, H), (255, 255, 255, 255))
        a = 1 - clamp01((t - end_fade_start) / 0.4)
        if a > 0:
            p = ease_out_cubic((t - 0.2) / 0.4)
            frame.alpha_composite(
                shifted(with_alpha(l_now, p * a), dy=int((1 - p) * 30)))
            p2 = ease_out_cubic((t - 0.5) / 0.45)
            frame.alpha_composite(
                shifted(with_alpha(l_gold, p2 * a), dy=int((1 - p2) * 60)))
        return frame

    return render_video(frame_fn, n, out_path, fps=fps)

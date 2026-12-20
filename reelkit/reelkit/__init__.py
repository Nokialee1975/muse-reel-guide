"""reelkit -- Lee専用モーショングラフィックス・パターン素材集

Boosted風リールの再現で作ったパターンを、名前で呼べる関数集にしたもの。
使い方:
    from reelkit import title_card, chevron_wipe
    title_card("out.mp4", line="Processing", word="FAKE")
"""
from .core import (
    W, H, FPS, DEFAULT_BG, NAVY, GOLD, WHITE,
    ease_out_cubic, ease_out_back, ease_in_out,
    load_bg, render_video, concat_videos,
)
from .titles import (
    title_card, box_caption, white_card,
    photo_scene, white_card_scene, box_scene,
)
from .wipes import chevron_wipe, triangle_rise, bokeh_scene
from .boosted import color_wash, spin_frame, end_card, neon_pulse, slide_panel, brush_swipe, arrow_doodle, frame_breathe, stripe_flip, disc_flip, text_photo_fill, chevron_swipe, slide_in_title, mask_text, panel_squeeze, corner_orbit, hatch_frame, hatch_sweep, stack_frames, color_cycle, chevron_sweep, text_fill_flip, band_shrink, frame_flash
from .fields import flow_field, flow_field_animated, SUNSET_STOPS
from .lyrics import (
    rainbow_lyric, brush_word, ink_bleed, ink_clouds, film_grain,
    LYRIC_BG, LYRIC_RED, LYRIC_WHITE, LYRIC_PAPER, LYRIC_BLOT, LYRIC_INK,
)
from .motion_graphics import (
    THEMES, bounce_lines, word_switch_icon, logo_gather,
    motion_graphics_reel, cue_sheet,
)
from .svg_io import (
    load_svg_layer, export_default_designs, default_design_path,
    DESIGN_DEFAULTS,
)

__version__ = "0.17.0"

__all__ = [
    "W", "H", "FPS", "DEFAULT_BG", "NAVY", "GOLD", "WHITE",
    "ease_out_cubic", "ease_out_back", "ease_in_out",
    "load_bg", "render_video", "concat_videos",
    "title_card", "box_caption", "white_card",
    "photo_scene", "white_card_scene", "box_scene",
    "chevron_wipe", "triangle_rise", "bokeh_scene",
    "color_wash", "spin_frame", "end_card", "neon_pulse", "slide_panel",
    "brush_swipe", "arrow_doodle", "frame_breathe",
    "stripe_flip", "disc_flip",
    "text_photo_fill", "chevron_swipe", "slide_in_title",
    "mask_text", "panel_squeeze", "corner_orbit",
    "hatch_frame", "hatch_sweep",
    "stack_frames", "color_cycle", "chevron_sweep",
    "text_fill_flip", "band_shrink", "frame_flash",
    "rainbow_lyric", "brush_word", "ink_bleed", "ink_clouds", "film_grain",
    "LYRIC_BG", "LYRIC_RED", "LYRIC_WHITE", "LYRIC_PAPER", "LYRIC_BLOT",
    "LYRIC_INK",
    "flow_field", "flow_field_animated", "SUNSET_STOPS",
    "THEMES", "bounce_lines", "word_switch_icon", "logo_gather",
    "motion_graphics_reel", "cue_sheet",
    "load_svg_layer", "export_default_designs", "default_design_path",
    "DESIGN_DEFAULTS",
    "RecipeError", "render_recipe", "validate_recipe",
]


def __getattr__(name):
    # productionを遅延importし、python -m reelkit.production の警告を避ける。
    if name in {"RecipeError", "render_recipe", "validate_recipe"}:
        from . import production
        return getattr(production, name)
    raise AttributeError(name)

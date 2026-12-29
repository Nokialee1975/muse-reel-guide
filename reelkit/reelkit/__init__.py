"""reelkit -- Lee専用モーショングラフィックス・パターン素材集

Boosted風リールの再現で作ったパターンを、名前で呼べる関数集にしたもの。
使い方:
    from reelkit import title_card, chevron_wipe
    title_card("out.mp4", line="Processing", word="FAKE")
"""
from .core import (
    W, H, FPS, DEFAULT_BG, NAVY, GOLD, WHITE,
    ease_out_cubic, ease_out_back, ease_in_out, ease_in_cubic,
    ease_out_expo, ease_in_out_cubic, ease_out_bounce,
    cubic_bezier, EASINGS, get_easing,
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
    mask_rise_lines, tracking_in, count_up, hook_title,
    keyword_caption, exit_lines, scene_handoff,
    annotation_marks, photo_drift, seamless_loop, cover_frame,
    looping_end_page, looping_end_page_scene, progress_segments,
    progress_segments_layer, normalize_chapters, progress_plan_check,
    lower_third, lower_third_check, chapter_title, chapter_title_check,
    keyword_sfx_cues, sfx_plan_check, synth_sfx_wav, SFX_KINDS,
    SCRATCH_SURFACES, scratch_surface_params,
    annotation_overlay_layer, annotation_timing_check,
    ANNOTATION_MARKS, photo_drift_plan, drift_direction,
    loop_phase, seam_difference, cover_text_check,
    mix_levels, ducking_gain, silence_before_payoff,
    bgm_ducking_expression,
    EXIT_STYLES, exit_duration, exit_transform,
    split_caption_tokens, normalize_caption_tokens,
    caption_tokens_from_narration_scene, caption_emphasis_check,
    platform_safe_zone, rect_in_safe_zone, stagger_delay,
    plan_scene_timing, caption_safe_placement,
    reading_hold_seconds, beat_grid, contrast_ratio,
    motion_graphics_reel, cue_sheet,
)
from .jp_typography import (
    ALIGNMENTS, atoms as jp_atoms, balance_lines, choose_alignment,
    draw_telop, fit_size as jp_fit_size, kinsoku_violations,
    layout_check as jp_layout_check, strip_display_punctuation,
    text_width as jp_text_width, wrap_text as jp_wrap_text,
    choose_font, normalize_spaces, needs_aki, FONT_GUIDE,
)
from .svg_io import (
    load_svg_layer, export_default_designs, default_design_path,
    DESIGN_DEFAULTS,
)

__version__ = "0.38.0"

__all__ = [
    "W", "H", "FPS", "DEFAULT_BG", "NAVY", "GOLD", "WHITE",
    "ease_out_cubic", "ease_out_back", "ease_in_out", "ease_in_cubic",
    "ease_out_expo", "ease_in_out_cubic", "ease_out_bounce",
    "cubic_bezier", "EASINGS", "get_easing",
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
    "mask_rise_lines", "tracking_in", "count_up", "hook_title",
    "keyword_caption", "exit_lines", "scene_handoff",
    "annotation_marks", "photo_drift", "seamless_loop", "cover_frame",
    "looping_end_page", "looping_end_page_scene", "progress_segments",
    "progress_segments_layer", "normalize_chapters", "progress_plan_check",
    "lower_third", "lower_third_check", "chapter_title",
    "chapter_title_check", "keyword_sfx_cues", "sfx_plan_check",
    "synth_sfx_wav", "SFX_KINDS", "SCRATCH_SURFACES",
    "scratch_surface_params",
    "annotation_overlay_layer", "annotation_timing_check",
    "ANNOTATION_MARKS", "photo_drift_plan", "drift_direction",
    "loop_phase", "seam_difference", "cover_text_check",
    "mix_levels", "ducking_gain", "silence_before_payoff",
    "bgm_ducking_expression",
    "EXIT_STYLES", "exit_duration", "exit_transform",
    "split_caption_tokens", "normalize_caption_tokens",
    "caption_tokens_from_narration_scene", "caption_emphasis_check",
    "platform_safe_zone", "rect_in_safe_zone", "stagger_delay",
    "plan_scene_timing", "caption_safe_placement",
    "reading_hold_seconds", "beat_grid", "contrast_ratio",
    "motion_graphics_reel", "cue_sheet",
    "ALIGNMENTS", "jp_atoms", "balance_lines", "choose_alignment",
    "draw_telop", "jp_fit_size", "kinsoku_violations", "jp_layout_check",
    "strip_display_punctuation", "jp_text_width", "jp_wrap_text",
    "choose_font", "normalize_spaces", "needs_aki", "FONT_GUIDE",
    "load_svg_layer", "export_default_designs", "default_design_path",
    "DESIGN_DEFAULTS",
    "RecipeError", "render_recipe", "validate_recipe",
    "overlay_layout", "annotation_target_from_layout",
    "end_card_plan_check", "annotation_plan_check",
    "chapters_from_segments", "keyword_caption_layout",
    "lower_third_layout", "chapter_title_layout", "sfx_cues_from_recipe",
    "sfx_beat_report", "pop_beat_check", "motion_density_report",
    "motion_density_check", "motion_hold_suggestions",
    "transition_sfx_defaults", "transition_pitch_glide",
    "slide_panel_axis", "slide_panel_pitch_glide",
    "recipe_check_report", "recipe_check_diff",
    "render_report_diff", "card_sfx_cues",
    "chapter_title_sfx_cues", "lower_third_sfx_cues",
    "card_entrance_direction", "card_pitch_glide",
    "card_exit_direction", "card_exit_duration",
    "card_exit_pitch_glide", "annotation_exit_style",
    "annotation_exit_duration", "annotation_exit_sfx_cues",
    "annotation_entrance_sfx_cues", "frame_pixel_diff",
    "video_frame_diff", "audio_window_diff", "loudness_report",
]


def __getattr__(name):
    # productionを遅延importし、python -m reelkit.production の警告を避ける。
    if name in {"RecipeError", "render_recipe", "validate_recipe",
                "overlay_layout", "annotation_target_from_layout",
                "end_card_plan_check", "annotation_plan_check",
                "chapters_from_segments", "keyword_caption_layout",
                "lower_third_layout", "chapter_title_layout",
                "sfx_cues_from_recipe", "sfx_beat_report",
                "pop_beat_check", "motion_density_report",
                "motion_density_check", "motion_hold_suggestions",
                "transition_sfx_defaults", "transition_pitch_glide",
                "slide_panel_axis", "slide_panel_pitch_glide",
                "recipe_check_report", "recipe_check_diff",
                "render_report_diff", "card_sfx_cues", "chapter_title_sfx_cues",
                "lower_third_sfx_cues", "card_entrance_direction",
                "card_pitch_glide", "card_exit_direction",
                "card_exit_duration", "card_exit_pitch_glide",
                "annotation_exit_style", "annotation_exit_duration",
                "annotation_exit_sfx_cues",
                "annotation_entrance_sfx_cues", "frame_pixel_diff",
                "video_frame_diff", "audio_window_diff", "loudness_report"}:
        from . import production
        return getattr(production, name)
    raise AttributeError(name)

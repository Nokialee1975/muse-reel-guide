"""reelkit.catalog -- 全パターンのプレビューとショーリールを作る。

各パターンを2〜3秒ずつレンダリングして previews/ に残し、
catalog_showreel.mp4 に1本につなげる。

実行方法 (~/workspace/generative_art から):
    python3 -m reelkit.catalog
"""
import os
import time

from . import (
    W, H, FPS, WHITE,
    title_card, box_caption, white_card,
    chevron_wipe, triangle_rise,
    color_wash, spin_frame, end_card, neon_pulse, slide_panel, brush_swipe,
    arrow_doodle, frame_breathe, stripe_flip, disc_flip,
    text_photo_fill, chevron_swipe, slide_in_title,
    mask_text, panel_squeeze, corner_orbit,
    hatch_frame, hatch_sweep,
    stack_frames, color_cycle, chevron_sweep,
    text_fill_flip, band_shrink, frame_flash,
    rainbow_lyric, brush_word, ink_bleed, ink_clouds, film_grain,
    flow_field, flow_field_animated,
    bounce_lines, word_switch_icon, logo_gather,
    mask_rise_lines, tracking_in, count_up, hook_title,
    keyword_caption, exit_lines, scene_handoff,
    annotation_marks, photo_drift, seamless_loop, cover_frame,
    looping_end_page, progress_segments, lower_third, chapter_title,
)
from .boosted import (PINK, LAVENDER, SKY, GYM_YELLOW, GYM_NAVY,
                      GLOW_TAN, GLOW_TEAL, GLOW_YELLOW, panel_scene,
                      YETI_NAVY, YETI_LIGHT, YETI_CHEVRON_BLUE)
from .core import W, H, FPS, render_video, concat_videos, probe_duration

HERE = os.path.dirname(os.path.abspath(__file__))
PREVIEWS_DIR = os.path.join(HERE, "previews")
SHOWREEL = os.path.join(HERE, "catalog_showreel.mp4")


def main():
    os.makedirs(PREVIEWS_DIR, exist_ok=True)
    t0 = time.time()
    made = []

    def p(name):
        return os.path.join(PREVIEWS_DIR, name)

    # 1. タイトルカード (細字+巨大セリフ)
    print("01 title_card ...")
    title_card(p("01_title_card.mp4"), duration=3.0)
    made.append("01_title_card.mp4")

    # 2. 白ボックスキャプション
    print("02 box_caption ...")
    box_caption(p("02_box_caption.mp4"), duration=2.5)
    made.append("02_box_caption.mp4")

    # 3. 白カード
    print("03 white_card ...")
    white_card(p("03_white_card.mp4"), duration=2.5)
    made.append("03_white_card.mp4")

    # 4. シェブロンワイプ
    print("04 chevron_wipe ...")
    chevron_wipe(p("04_chevron_wipe.mp4"), duration=3.0, fade_out=False)
    made.append("04_chevron_wipe.mp4")

    # 5. シェブロンワイプ (両端透過)
    print("05 chevron_wipe_fade ...")
    chevron_wipe(p("05_chevron_wipe_fade.mp4"), duration=3.0,
                 fade_edges=150, fade_out=False)
    made.append("05_chevron_wipe_fade.mp4")

    # 6. 三角ライズ
    print("06 triangle_rise ...")
    triangle_rise(p("06_triangle_rise.mp4"), duration=3.0, fade_out=False)
    made.append("06_triangle_rise.mp4")

    # 7. フローフィールド (静止画を2秒ホールド)
    print("07 flow_field ...")
    still = flow_field(width=W, height=H, seed=7)
    still_path = p("07_flow_field.mp4")
    render_video(lambda i, t: still, int(2.0 * FPS), still_path, fps=FPS)
    made.append("07_flow_field.mp4")

    # 8. フローフィールド (動画・残像トレイル)
    print("08 flow_field_animated ...")
    flow_field_animated(p("08_flow_field_animated.mp4"),
                        width=W, height=H, duration=3.0, fps=FPS,
                        n_particles=500)
    made.append("08_flow_field_animated.mp4")

    # 9. カラーウォッシュ (色パネルがなめる・方向つき)
    print("09 color_wash ...")
    color_wash(p("09_color_wash.mp4"),
               colors=(PINK, LAVENDER, SKY),
               texts=(("Summer is here so...", False),
                      ("Kick off your shoes!", False),
                      ("30% OFF", True)),
               directions=("from_right", "from_left", "from_bottom"),
               duration=3.0, fade_out=False)
    made.append("09_color_wash.mp4")

    # 10. エンドカード (無地パネルが右からスライドイン)
    print("10 end_card ...")
    end_card(p("10_end_card.mp4"), duration=3.0, fade_out=False)
    made.append("10_end_card.mp4")

    # 11. スピンフレーム (Boosted メイクブラシ動画・2本目)
    print("11 spin_frame ...")
    spin_frame(p("11_spin_frame.mp4"), duration=3.0, fade_out=False)
    made.append("11_spin_frame.mp4")

    # 12. ネオンパルス (Boosted ポップアップショップ動画・3本目)
    print("12 neon_pulse ...")
    neon_pulse(p("12_neon_pulse.mp4"), duration=3.0, fade_out=False)
    made.append("12_neon_pulse.mp4")

    # 13. スライドパネル (Boosted ポップアップショップ動画・3本目)
    print("13 slide_panel ...")
    slide_panel(p("13_slide_panel.mp4"), duration=3.0,
                card_text="Pop Up\nShop", fade_out=False)
    made.append("13_slide_panel.mp4")

    # 14. エンドカード (Destiny風: 白パネル+ピンク文字)
    print("14 end_card_destiny ...")
    from .boosted import WHITE as _WHITE, HOT_PINK as _HOT_PINK
    end_card(p("14_end_card_destiny.mp4"), bg_color=_WHITE,
             name_thin="Destiny", name_bold="Make Up & Accessories",
             address="6 Monroe St. Brooklyn, NY",
             text_color=_HOT_PINK, duration=3.0, fade_out=False)
    made.append("14_end_card_destiny.mp4")

    # 15. 筆跡バンド (Boosted ファッション動画・4本目)
    print("15 brush_swipe ...")
    brush_swipe(p("15_brush_swipe.mp4"), duration=5.0, fade_out=False)
    made.append("15_brush_swipe.mp4")

    # 16. 手書き矢印ドゥードル (Boosted ファッション動画・5本目)
    print("16 arrow_doodle ...")
    arrow_doodle(p("16_arrow_doodle.mp4"), duration=4.0, fade_out=False)
    made.append("16_arrow_doodle.mp4")

    # 17. フレームブレス (Boosted ポップアップショップ動画・6本目)
    print("17 frame_breathe ...")
    frame_breathe(p("17_frame_breathe.mp4"), duration=6.0, fade_out=False)
    made.append("17_frame_breathe.mp4")

    # 18. 縞フリップ (Boosted ファッション動画・7本目)
    print("18 stripe_flip ...")
    stripe_flip(p("18_stripe_flip.mp4"), duration=4.0, fade_out=False)
    made.append("18_stripe_flip.mp4")

    # 19. 円フリップ (Boosted ファッション動画・7本目)
    print("19 disc_flip ...")
    disc_flip(p("19_disc_flip.mp4"), duration=4.0, fade_out=False)
    made.append("19_disc_flip.mp4")

    # 20. 文字の写真フィル
    print("20 text_photo_fill ...")
    text_photo_fill(p("20_text_photo_fill.mp4"), duration=3.0,
                    fade_out=False)
    made.append("20_text_photo_fill.mp4")

    # 21. シェブロンスワイプ
    print("21 chevron_swipe ...")
    chevron_swipe(p("21_chevron_swipe.mp4"), duration=3.0, fade_out=False)
    made.append("21_chevron_swipe.mp4")

    # 22. 左からスライドインするタイトル
    print("22 slide_in_title ...")
    slide_in_title(p("22_slide_in_title.mp4"), duration=3.0,
                   fade_out=False)
    made.append("22_slide_in_title.mp4")

    # 23. エンドカード (Arena Gym版)
    print("23 end_card_arena ...")
    end_card(p("23_end_card_arena.mp4"), bg_color=GYM_YELLOW,
             name_thin="", name_bold="Arena Gym",
             sub_text="arena.com /// @arena on Instagram",
             address="31 Rose Drive, Los Angeles, CA",
             text_color=GYM_NAVY, duration=3.0, fade_out=False)
    made.append("23_end_card_arena.mp4")

    # 24. 文字マスク (Boosted オーガニックビューティ動画・9本目)
    print("24 mask_text ...")
    mask_text(p("24_mask_text.mp4"), duration=3.0, fade_out=False)
    made.append("24_mask_text.mp4")

    # 25. パネル絞り (Boosted オーガニックビューティ動画・9本目)
    print("25 panel_squeeze ...")
    panel_squeeze(p("25_panel_squeeze.mp4"), duration=3.0, fade_out=False)
    made.append("25_panel_squeeze.mp4")

    # 26. シェブロンワイプ (上向き・Boosted オーガニックビューティ動画・9本目)
    print("26 chevron_wipe_up ...")
    chevron_wipe(p("26_chevron_wipe_up.mp4"),
                 colors=(GLOW_TAN, GLOW_TEAL, GLOW_YELLOW),
                 direction="up", wipe_start=1.0, wipe_dur=0.8,
                 scene_b=panel_scene(), duration=3.0, fade_out=False)
    made.append("26_chevron_wipe_up.mp4")

    # 27. コーナーブラケット巡回 (Boosted バー/カクテル動画・10本目)
    print("27 corner_orbit ...")
    corner_orbit(p("27_corner_orbit.mp4"), duration=6.0, fade_out=False)
    made.append("27_corner_orbit.mp4")

    # 28. ハッチフレーム (Boosted ファッション動画・11本目)
    print("28 hatch_frame ...")
    hatch_frame(p("28_hatch_frame.mp4"), duration=3.0, fade_out=False)
    made.append("28_hatch_frame.mp4")

    # 29. ハッチスイープ (Boosted ファッション動画・11本目)
    print("29 hatch_sweep ...")
    hatch_sweep(p("29_hatch_sweep.mp4"), duration=3.0, fade_out=False)
    made.append("29_hatch_sweep.mp4")

    # 30. トライアングルライズにSVGデザインを差し込む (SVG入力の実証)
    print("30 triangle_rise + star design ...")
    triangle_rise(p("30_triangle_rise_star.mp4"),
                  design=os.path.join(HERE, "..", "svg_designs", "star.svg"),
                  duration=3.0, fade_out=False)
    made.append("30_triangle_rise_star.mp4")

    # 31. 積み重ねフレーム (Boosted フルーツ爆発動画・12本目)
    print("31 stack_frames ...")
    stack_frames(p("31_stack_frames.mp4"), duration=3.0, fade_out=False)
    made.append("31_stack_frames.mp4")

    # 32. 色切り替えテキスト (Boosted フルーツ爆発動画・12本目)
    print("32 color_cycle ...")
    color_cycle(p("32_color_cycle.mp4"), border=True,
                duration=3.0, fade_out=False)
    made.append("32_color_cycle.mp4")

    # 33. シェブロンスイープ (Boosted フルーツ爆発動画・12本目)
    print("33 chevron_sweep ...")
    chevron_sweep(p("33_chevron_sweep.mp4"), duration=3.0, fade_out=False)
    made.append("33_chevron_sweep.mp4")

    # 34. 文字フィル切り替え (Boosted マーケティング代理店動画・13本目)
    print("34 text_fill_flip ...")
    text_fill_flip(p("34_text_fill_flip.mp4"), duration=3.0, fade_out=False)
    made.append("34_text_fill_flip.mp4")

    # 35. 帯しぼり (Boosted マーケティング代理店動画・13本目)
    print("35 band_shrink ...")
    band_shrink(p("35_band_shrink.mp4"), duration=3.0, fade_out=False)
    made.append("35_band_shrink.mp4")

    # 36. 枠フラッシュ (Boosted マーケティング代理店動画・13本目)
    print("36 frame_flash ...")
    frame_flash(p("36_frame_flash.mp4"), duration=3.0, fade_out=False)
    made.append("36_frame_flash.mp4")

    # 37. 右からスライドインするタイトル (Boosted マーケティング代理店動画・13本目)
    print("37 slide_in_title right ...")
    slide_in_title(p("37_slide_in_title_right.mp4"),
                   lines=("success.",), color=WHITE, x0=87, y0=687,
                   direction="right", font_query="Liberation Sans:style=Bold",
                   duration=3.0, fade_out=False)
    made.append("37_slide_in_title_right.mp4")

    # 38. 上向きシェブロンワイプ・Yeti色 (Boosted マーケティング代理店動画・13本目)
    print("38 chevron_wipe up yeti ...")
    chevron_wipe(p("38_chevron_wipe_up_yeti.mp4"),
                 colors=(YETI_NAVY, YETI_LIGHT, YETI_CHEVRON_BLUE),
                 direction="up", duration=3.0, fade_out=False)
    made.append("38_chevron_wipe_up_yeti.mp4")

    # 39. 虹色グラデーション歌詞 (リリックビデオ "Gimme Shelter")
    print("39 rainbow_lyric ...")
    rainbow_lyric(p("39_rainbow_lyric.mp4"), duration=3.0, fade_out=False)
    made.append("39_rainbow_lyric.mp4")

    # 40. 巨大ブラシ単語 (リリックビデオ "Gimme Shelter")
    print("40 brush_word ...")
    brush_word(p("40_brush_word.mp4"), duration=3.0, fade_out=False)
    made.append("40_brush_word.mp4")

    # 41. インクにじみ転換 (リリックビデオ "Gimme Shelter")
    print("41 ink_bleed ...")
    ink_bleed(p("41_ink_bleed.mp4"), duration=3.0, fade_out=False)
    made.append("41_ink_bleed.mp4")

    # 42. インク雲背景 (リリックビデオ "Gimme Shelter")
    print("42 ink_clouds ...")
    ink_clouds(p("42_ink_clouds.mp4"), duration=3.0, fade_out=False)
    made.append("42_ink_clouds.mp4")

    # 43. フィルムグレイン (リリックビデオ "Gimme Shelter")
    print("43 film_grain ...")
    film_grain(p("43_film_grain.mp4"), duration=3.0, fade_out=False)
    made.append("43_film_grain.mp4")

    # 44. 大きな文字が1行ずつ弾んで登場 (モーショングラフィックス)
    print("44 bounce_lines ...")
    bounce_lines(p("44_bounce_lines.mp4"), duration=3.0)
    made.append("44_bounce_lines.mp4")

    # 45. 言葉が切り替わりアイコンが描かれる (モーショングラフィックス)
    print("45 word_switch_icon ...")
    word_switch_icon(p("45_word_switch_icon.mp4"), duration=4.0)
    made.append("45_word_switch_icon.mp4")

    # 46. 文字が中央に集まってロゴ風に静止 (モーショングラフィックス)
    print("46 logo_gather ...")
    logo_gather(p("46_logo_gather.mp4"), duration=4.0)
    made.append("46_logo_gather.mp4")

    # 47. 行がマスクの下からせり上がる (モーショングラフィックス)
    print("47 mask_rise_lines ...")
    mask_rise_lines(p("47_mask_rise_lines.mp4"), duration=3.0)
    made.append("47_mask_rise_lines.mp4")

    # 48. 文字間が締まって収まるタイトル (モーショングラフィックス)
    print("48 tracking_in ...")
    tracking_in(p("48_tracking_in.mp4"), duration=3.0)
    made.append("48_tracking_in.mp4")

    # 49. 数字が数え上がって止まる (モーショングラフィックス)
    print("49 count_up ...")
    count_up(p("49_count_up.mp4"), end_value=218, suffix="セル",
             label="顔系列マスター", duration=3.0)
    made.append("49_count_up.mp4")

    # 50. 1フレーム目から文字があるフックタイトル (モーショングラフィックス)
    print("50 hook_title ...")
    hook_title(p("50_hook_title.mp4"), duration=2.0)
    made.append("50_hook_title.mp4")

    # 51. 言葉単位キャプション強調 (モーショングラフィックス)
    print("51 keyword_caption ...")
    keyword_caption(p("51_keyword_caption.mp4"),
                    text="顔系列マスターは218セルまで増えました。",
                    keywords=["218セル"], duration=3.2)
    made.append("51_keyword_caption.mp4")

    # 52. 標準化した退出 (モーショングラフィックス)
    print("52 exit_lines ...")
    exit_lines(p("52_exit_lines.mp4"), duration=2.4)
    made.append("52_exit_lines.mp4")

    # 53. シーン受け渡し (モーショングラフィックス)
    print("53 scene_handoff ...")
    scene_handoff(p("53_scene_handoff.mp4"), duration=3.4)
    made.append("53_scene_handoff.mp4")

    # 54. 注釈マークが描かれる (モーショングラフィックス)
    print("54 annotation_marks ...")
    annotation_marks(p("54_annotation_marks.mp4"), duration=3.0)
    made.append("54_annotation_marks.mp4")

    # 55. 写真ドリフト (モーショングラフィックス)
    print("55 photo_drift ...")
    photo_drift(p("55_photo_drift.mp4"), duration=4.0,
                lines=("まだ知らない私に、", "会いに来て。"))
    made.append("55_photo_drift.mp4")

    # 56. シームレスループ (モーショングラフィックス)
    print("56 seamless_loop ...")
    seamless_loop(p("56_seamless_loop.mp4"), duration=4.0)
    made.append("56_seamless_loop.mp4")

    # 57. 表紙フレーム (静止画を2秒ホールド)
    print("57 cover_frame ...")
    from PIL import Image as _Image
    cover_png = p("57_cover_frame.png")
    cover_frame(cover_png)
    cover_img = _Image.open(cover_png).convert("RGBA")
    render_video(lambda i, t: cover_img, int(2.0 * FPS),
                 p("57_cover_frame.mp4"), fps=FPS)
    made.append("57_cover_frame.mp4")

    # 58. ループするエンドページ (モーショングラフィックス)
    print("58 looping_end_page ...")
    looping_end_page(p("58_looping_end_page.mp4"), duration=4.0)
    made.append("58_looping_end_page.mp4")

    # 59. 章プログレス (モーショングラフィックス)
    print("59 progress_segments ...")
    progress_segments(p("59_progress_segments.mp4"), duration=4.0)
    made.append("59_progress_segments.mp4")

    # 60. 名前・出典の札 (モーショングラフィックス)
    print("60 lower_third ...")
    lower_third(p("60_lower_third.mp4"), duration=3.0)
    made.append("60_lower_third.mp4")

    # 61. 章タイトル札 (モーショングラフィックス)
    print("61 chapter_title ...")
    chapter_title(p("61_chapter_title.mp4"), duration=2.6)
    made.append("61_chapter_title.mp4")

    # ショーリールに連結
    print("showreel ...")
    concat_videos([os.path.join(PREVIEWS_DIR, m) for m in made], SHOWREEL)

    print(f"\npreviews: {PREVIEWS_DIR}")
    for m in made:
        path = os.path.join(PREVIEWS_DIR, m)
        print(f"  {m}: {probe_duration(path):.1f}s")
    print(f"showreel: {SHOWREEL} ({probe_duration(SHOWREEL):.1f}s)")
    print(f"total: {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()

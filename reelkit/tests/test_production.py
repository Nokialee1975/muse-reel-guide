import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from reelkit.production import (
    RecipeError,
    fit_text_block,
    render_recipe,
    timeline_starts,
    transition_frame,
    validate_recipe,
    wrap_text,
    _font,
    JP_SANS_BOLD,
)


class ProductionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="reelkit_test_")
        cls.dir = Path(cls.tmp.name)
        for name, color, freq in [
            ("a.mp4", "0x224466", 440),
            ("b.mp4", "0x664422", 660),
        ]:
            subprocess.run([
                "ffmpeg", "-y", "-loglevel", "error",
                "-f", "lavfi", "-i", f"color=c={color}:s=320x568:r=12:d=2",
                "-f", "lavfi", "-i", f"sine=frequency={freq}:sample_rate=48000:d=2",
                "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-c:a", "aac", str(cls.dir / name),
            ], check=True)
        badge = Image.new("RGBA", (240, 120), (0, 0, 0, 0))
        draw = ImageDraw.Draw(badge)
        draw.rounded_rectangle([4, 4, 236, 116], radius=24, fill=(255, 255, 255, 255))
        badge.save(cls.dir / "badge.png")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def recipe(self):
        return {
            "output": {"width": 320, "height": 568, "fps": 12},
            "segments": [
                {
                    "source": "a.mp4", "duration": 1.2,
                    "overlays": [
                        {"type": "slide_in_title", "text": "日本語の\nフック",
                         "start": 0.1, "duration": 0.9},
                        {"type": "box_caption", "text": "テロップ表示",
                         "start": 0.2, "duration": 0.8},
                    ],
                    "transition": {"type": "chevron_wipe", "duration": 0.4,
                                   "fade_edges": 40},
                },
                {
                    "type": "end_card", "duration": 1.0,
                    "title": "作成ガイド", "subtitle": "詳細はキャプションへ",
                    "handle": "@your_handle",
                    "transition": {"type": "chevron_sweep", "duration": 0.3},
                },
                {
                    "source": "b.mp4", "duration": 1.2,
                    "fade_in_black": 0.2, "fade_out_black": 0.2,
                    "overlays": [
                        {"type": "cta_rise", "design": "badge.png",
                         "start": 0, "duration": 1.2, "width": 180,
                         "center_y": 420}
                    ],
                },
            ],
        }

    def test_japanese_wrap_and_fit(self):
        font = _font(JP_SANS_BOLD, 40)
        draw = ImageDraw.Draw(Image.new("RGB", (10, 10)))
        lines = wrap_text(draw, "生成AIリール作成ガイド配布中", font, 220)
        self.assertGreater(len(lines), 1)
        fitted, fitted_lines, fits = fit_text_block(
            "カスタマイズ詳細はキャプションへ", JP_SANS_BOLD, 260, 150, 52)
        self.assertTrue(fits)
        self.assertLessEqual(fitted.size, 52)
        self.assertGreater(len(fitted_lines), 1)

    def test_transition_endpoints_and_panel_midpoint(self):
        a = Image.new("RGBA", (100, 160), (255, 0, 0, 255))
        b = Image.new("RGBA", (100, 160), (0, 0, 255, 255))
        for ttype in ("chevron_wipe", "slide_panel", "chevron_sweep"):
            transition = {"type": ttype, "duration": 0.5}
            self.assertEqual(transition_frame(a, b, 0, transition).getpixel((50, 80)),
                             (255, 0, 0, 255))
            self.assertEqual(transition_frame(a, b, 1, transition).getpixel((50, 80)),
                             (0, 0, 255, 255))
        mid = transition_frame(a, b, 0.5,
                               {"type": "slide_panel", "duration": 0.5,
                                "color": [255, 255, 255]})
        self.assertEqual(mid.getpixel((50, 80)), (255, 255, 255, 255))

    def test_validation_rejects_missing_text_and_last_transition(self):
        recipe = self.recipe()
        recipe["segments"][0]["overlays"][0]["text"] = ""
        with self.assertRaises(RecipeError):
            validate_recipe(recipe, base_dir=self.dir)
        recipe = self.recipe()
        recipe["segments"][-1]["transition"] = {
            "type": "slide_panel", "duration": 0.2}
        with self.assertRaises(RecipeError):
            validate_recipe(recipe, base_dir=self.dir)

    def test_render_recipe_with_audio_and_report(self):
        recipe = self.recipe()
        starts, total = timeline_starts(validate_recipe(recipe, base_dir=self.dir))
        self.assertEqual([round(v, 2) for v in starts], [0, 0.8, 1.5])
        self.assertAlmostEqual(total, 2.7)
        out = self.dir / "out.mp4"
        contact = self.dir / "contact.jpg"
        report_path = self.dir / "report.json"
        report = render_recipe(recipe, out, base_dir=self.dir,
                               contact_sheet=contact, report_path=report_path)
        self.assertTrue(out.is_file())
        self.assertTrue(contact.is_file())
        self.assertEqual(report["width"], 320)
        self.assertEqual(report["height"], 568)
        self.assertEqual(report["audio_codec"], "aac")
        self.assertLess(abs(report["actual_duration"] - total), 0.15)
        self.assertEqual(json.loads(report_path.read_text())["warnings"], [])


if __name__ == "__main__":
    unittest.main()


class CtaBlendTests(unittest.TestCase):
    def test_multiply_removes_white_badge_background(self):
        from reelkit.production import apply_overlay
        frame = Image.new("RGBA", (20, 20), (200, 100, 50, 255))
        layer = Image.new("RGBA", (20, 20), (255, 255, 255, 255))
        overlay = {"type": "cta_rise", "start": 0, "duration": 1,
                   "rise_duration": 0.01, "blend": "multiply"}
        out = apply_overlay(frame, overlay, 0.5, layer)
        self.assertEqual(out.getpixel((10, 10))[:3], (200, 100, 50))

    def test_screen_removes_black_badge_background(self):
        from reelkit.production import apply_overlay
        frame = Image.new("RGBA", (20, 20), (200, 100, 50, 255))
        layer = Image.new("RGBA", (20, 20), (0, 0, 0, 255))
        overlay = {"type": "cta_rise", "start": 0, "duration": 1,
                   "rise_duration": 0.01, "blend": "screen"}
        out = apply_overlay(frame, overlay, 0.5, layer)
        self.assertEqual(out.getpixel((10, 10))[:3], (200, 100, 50))


class ChevronFadeSvgTests(unittest.TestCase):
    def test_fade_svg_edges_transparent_center_opaque(self):
        from reelkit.svg_io import load_svg_layer
        path = Path(__file__).resolve().parents[1] / "reelkit/designs/chevron_bands_fade.svg"
        layer = load_svg_layer(path, (720, 1444))
        self.assertLess(layer.getpixel((2, 200))[3], 10)
        self.assertEqual(layer.getpixel((360, 200))[3], 255)
        self.assertLess(layer.getpixel((718, 200))[3], 10)

    def test_fade_transition_reveals_b_fully(self):
        from reelkit.production import transition_frame
        a = Image.new("RGBA", (720, 1280), (255, 0, 0, 255))
        b = Image.new("RGBA", (720, 1280), (0, 0, 255, 255))
        path = Path(__file__).resolve().parents[1] / "reelkit/designs/chevron_bands_fade.svg"
        transition = {"type": "chevron_wipe", "duration": 0.6,
                      "design": str(path)}
        end = transition_frame(a, b, 1, transition)
        self.assertEqual(end.getpixel((5, 5))[:3], (0, 0, 255))
        self.assertEqual(end.getpixel((715, 1275))[:3], (0, 0, 255))


class ChevronSolidSvgTests(unittest.TestCase):
    def test_solid_svg_edges_opaque(self):
        from reelkit.svg_io import load_svg_layer
        path = Path(__file__).resolve().parents[1] / "reelkit/designs/chevron_bands.svg"
        layer = load_svg_layer(path, (720, 1444))
        self.assertEqual(layer.getpixel((2, 200))[3], 255)
        self.assertEqual(layer.getpixel((360, 200))[3], 255)
        self.assertEqual(layer.getpixel((718, 200))[3], 255)


class CtaAutoBlendTests(unittest.TestCase):
    def test_auto_blend_visible_on_dark_and_light_background(self):
        from reelkit.production import apply_overlay
        frame = Image.new("RGBA", (40, 20), (0, 0, 0, 255))
        for x in range(20, 40):
            for y in range(20):
                frame.putpixel((x, y), (255, 255, 255, 255))
        dark = Image.new("RGBA", (40, 20), (0, 0, 0, 255))      # 黒文字版
        light = Image.new("RGBA", (40, 20), (255, 255, 255, 255))  # 白文字版
        overlay = {"type": "cta_rise", "start": 0, "duration": 1,
                   "rise_duration": 0.01, "blend": "auto", "auto_blur": 0}
        out = apply_overlay(frame, overlay, 0.5, {"dark": dark, "light": light})
        # 黒背景側は白文字版で明るく、白背景側は黒文字版で暗くなる
        self.assertGreater(out.getpixel((5, 10))[0], 200)
        self.assertLess(out.getpixel((35, 10))[0], 55)


class ChevronSweepDirectionTests(unittest.TestCase):
    def test_sweep_arrow_points_left_while_moving_left(self):
        from reelkit.production import transition_frame
        a = Image.new("RGBA", (720, 1280), (10, 10, 10, 255))
        b = Image.new("RGBA", (720, 1280), (240, 240, 240, 255))
        transition = {"type": "chevron_sweep", "duration": 0.6,
                      "colors": [[255, 0, 0, 255]], "stagger": 0}
        frame = transition_frame(a, b, 0.5, transition)
        # 中央の高さでは帯の尖りが左へ突き出し、上下端より左に赤がある
        reds_center = [x for x in range(720) if frame.getpixel((x, 640))[0] > 200
                       and frame.getpixel((x, 640))[1] < 80]
        reds_top = [x for x in range(720) if frame.getpixel((x, 10))[0] > 200
                    and frame.getpixel((x, 10))[1] < 80]
        self.assertTrue(reds_center and reds_top)
        self.assertLess(min(reds_center), min(reds_top))


class MusicTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ProductionTests.setUpClass()
        cls.dir = ProductionTests.dir

    @classmethod
    def tearDownClass(cls):
        ProductionTests.tearDownClass()

    def test_music_mixed_and_beat_alignment_reported(self):
        recipe = {
            "output": {"width": 320, "height": 568, "fps": 12},
            "source_audio_volume": 0.1,
            "music": {"source": "a.mp4", "volume": 0.8, "bpm": 120},
            "segments": [
                {"source": "a.mp4", "duration": 1.5,
                 "transition": {"type": "slide_panel", "duration": 0.5}},
                {"source": "b.mp4", "duration": 1.5},
            ],
        }
        # a.mp4を音楽代わりに使う（音声ストリームがある）
        out = self.dir / "music_out.mp4"
        report = render_recipe(recipe, out, base_dir=self.dir)
        self.assertEqual(report["music"]["bpm"], 120)
        self.assertTrue(report["beat_alignment"])
        self.assertLessEqual(
            max(e["off_beat_sec"] for e in report["beat_alignment"]), 0.06)


class AnnotationAndLoopEndTests(unittest.TestCase):
    """第5弾: annotationオーバーレイとloop_end_cardセグメント。"""

    def recipe(self):
        return {
            "output": {"width": 320, "height": 568, "fps": 12},
            "segments": [
                {"type": "solid", "color": [247, 243, 233], "duration": 2.0,
                 "overlays": [
                     {"type": "slide_in_title", "text": "顔が、別人みたい。",
                      "anchor": "center", "start": 0, "duration": 2.0},
                     {"type": "annotation", "mark": "circle",
                      "target": [0.15, 0.42, 0.85, 0.55],
                      "start": 0.6, "duration": 1.3,
                      "draw_duration": 0.45},
                 ]},
                {"type": "loop_end_card", "duration": 2.0,
                 "title": "Nokia Lee", "subtitle": "ちなみに、全部AIです。",
                 "handle": "@nokia_lee_", "loop_period": 2.0},
            ],
        }

    def test_annotation_validation_and_plan_check(self):
        from reelkit.production import annotation_plan_check
        checked = validate_recipe(self.recipe())
        self.assertEqual(annotation_plan_check(checked), [])
        bad = self.recipe()
        bad["segments"][0]["overlays"][1]["target"] = [0.8, 0.4, 0.2, 0.5]
        with self.assertRaises(RecipeError):
            validate_recipe(bad)
        bad = self.recipe()
        bad["segments"][0]["overlays"][1]["mark"] = "star"
        with self.assertRaises(RecipeError):
            validate_recipe(bad)
        # 描画が速すぎ・保持が短い・同時重なりは警告になる
        crowded = self.recipe()
        crowded["segments"][0]["overlays"][1].update(
            {"draw_duration": 0.1, "duration": 0.5})
        crowded["segments"][0]["overlays"].append(
            {"type": "annotation", "mark": "underline",
             "target": [0.2, 0.58, 0.8, 0.62], "start": 0.7,
             "duration": 1.0, "color": "#2244cc"})
        warnings = annotation_plan_check(validate_recipe(crowded))
        self.assertGreaterEqual(len(warnings), 3)

    def test_loop_period_must_divide_duration(self):
        recipe = self.recipe()
        recipe["segments"][1]["loop_period"] = 1.3
        checked = validate_recipe(recipe)
        self.assertTrue(checked["segments"][1]["_loop_warnings"])
        recipe["segments"][1]["loop_style"] = "spin"
        with self.assertRaises(RecipeError):
            validate_recipe(recipe)

    def test_render_annotation_and_loop_end_card(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out.mp4"
            report = render_recipe(self.recipe(), out)
            self.assertTrue(out.is_file())
            self.assertEqual(report["audio_codec"], "aac")
            self.assertEqual(report["warnings"], [])

    def test_loop_end_page_seam_is_continuous(self):
        from reelkit.motion_graphics import (
            looping_end_page_scene, seam_difference)
        scene = looping_end_page_scene(size=(320, 568))
        first = scene(0.0, 2.0)
        last = scene(2.0 - 1 / 30, 2.0)  # 末尾は先頭の1つ手前
        self.assertLess(seam_difference(first, last), 2.0)
        # 周期のちょうど終わりは先頭と同一（重複フレームは入れない前提）
        self.assertEqual(seam_difference(first, scene(2.0, 2.0)), 0.0)


class SixthBatchTests(unittest.TestCase):
    """第6弾: 注釈の実配置対象、エンドカード統一、章プログレス。"""

    def recipe(self):
        chapters = [{"label": "顔", "duration": 2},
                    {"label": "終わり", "duration": 2}]
        return {
            "output": {"width": 320, "height": 568, "fps": 12},
            "end_card_style": "loop",
            "segments": [
                {"type": "solid", "color": [247, 243, 233], "duration": 2.0,
                 "overlays": [
                     {"type": "slide_in_title",
                      "text": "顔が、別人みたい。", "anchor": "center",
                      "start": 0, "duration": 2.0},
                     {"type": "annotation", "mark": "circle",
                      "target_from": "previous", "target_text": "別人",
                      "start": 0.6, "duration": 1.3},
                     {"type": "progress_segments", "chapters": chapters,
                      "label": True, "start": 0, "duration": 2.0},
                 ]},
                {"type": "end_card", "duration": 2.0, "title": "Nokia Lee",
                 "subtitle": "ちなみに、全部AIです。",
                 "handle": "@nokia_lee_", "loop_period": 2.0,
                 "overlays": [
                     {"type": "progress_segments", "chapters": chapters,
                      "label": True, "start": 0, "duration": 2.0}]},
            ],
        }

    def test_annotation_target_from_layout(self):
        from reelkit.production import (
            annotation_target_from_layout, box_caption_layout, overlay_layout)
        size = (720, 1280)
        overlay = {"type": "box_caption",
                   "text": "顔系列マスターは218セルになりました。"}
        layout = overlay_layout(size, overlay)
        self.assertEqual(layout["type"], "box_caption")
        _layer, internal = box_caption_layout(size, overlay, [])
        target = annotation_target_from_layout(
            internal, size, text="218セル")
        # 折り返しで割れても対象は文字の範囲内
        self.assertTrue(0 <= target[0] < target[2] <= 1)
        self.assertTrue(0 <= target[1] < target[3] <= 1)
        with self.assertRaises(RecipeError):
            annotation_target_from_layout(internal, size, text="無い言葉")

    def test_annotation_target_from_validation(self):
        recipe = self.recipe()
        del recipe["segments"][0]["overlays"][1]["target_from"]
        with self.assertRaises(RecipeError):
            validate_recipe(recipe)
        recipe = self.recipe()
        recipe["segments"][0]["overlays"][1]["target_from"] = "nowhere"
        with self.assertRaises(RecipeError):
            validate_recipe(recipe)

    def test_end_card_style_default_unchanged_and_loop_opt_in(self):
        from reelkit.production import end_card_plan_check
        plain = {"segments": [{"type": "end_card", "duration": 3.0,
                               "title": "Nokia Lee"}]}
        self.assertEqual(
            validate_recipe(plain)["segments"][0]["_end_style"], "static")
        checked = validate_recipe(self.recipe())
        self.assertEqual(checked["segments"][1]["_end_style"], "loop")
        self.assertEqual(end_card_plan_check(checked), [])
        bad = self.recipe()
        bad["segments"][1]["fade_out_black"] = 0.5
        warnings = end_card_plan_check(validate_recipe(bad))
        self.assertTrue(any("暗転" in w for w in warnings))

    def test_progress_chapters_normalize_and_check(self):
        from reelkit.motion_graphics import (
            normalize_chapters, progress_plan_check)
        norm = normalize_chapters([{"label": "a", "until": 0.25},
                                   {"label": "b", "until": 1}])
        self.assertEqual(norm[1]["start"], 0.25)
        self.assertEqual(progress_plan_check(["顔", "直す", "投稿"]), [])
        self.assertTrue(progress_plan_check(["ひとつだけ"]))
        with self.assertRaises(ValueError):
            normalize_chapters([{"label": "a", "until": 0.5}])

    def test_render_sixth_batch(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out.mp4"
            report = render_recipe(self.recipe(), out)
            self.assertTrue(out.is_file())
            self.assertEqual(report["audio_codec"], "aac")
            self.assertEqual(report["warnings"], [])


class SeventhBatchTests(unittest.TestCase):
    """第7弾: 章の自動生成、keyword_caption接続、lower_third。"""

    def recipe(self):
        return {
            "output": {"width": 320, "height": 568, "fps": 12},
            "progress_segments": {"label": True},
            "segments": [
                {"type": "solid", "color": [247, 243, 233],
                 "duration": 3.0, "chapter": "顔",
                 "overlays": [
                     {"type": "keyword_caption",
                      "text": "顔系列マスターは218セルまで増えました。",
                      "keywords": ["218セル"], "style": "highlight",
                      "start": 0, "duration": 3.0},
                     {"type": "annotation", "mark": "underline",
                      "target_from": {"type": "keyword_caption",
                                      "sync": True}},
                 ]},
                {"type": "solid", "color": [247, 243, 233],
                 "duration": 3.0, "chapter": "名前",
                 "overlays": [
                     {"type": "lower_third", "name": "ノキア・リー",
                      "sub": "AIキャラクター", "start": 0.2,
                      "duration": 2.4},
                     {"type": "annotation", "mark": "circle",
                      "target_from": "previous",
                      "target_text": "ノキア・リー",
                      "start": 0.8, "duration": 1.4},
                 ]},
                {"type": "end_card", "duration": 2.0, "chapter": "終わり",
                 "title": "Nokia Lee",
                 "subtitle": "ちなみに、全部AIです。",
                 "handle": "@nokia_lee_"},
            ],
        }

    def test_chapters_from_segments_grouping_and_transitions(self):
        from reelkit.production import chapters_from_segments
        segments = [
            {"type": "solid", "duration": 2.0, "chapter": "顔",
             "transition": {"type": "slide_panel", "duration": 0.5}},
            {"type": "solid", "duration": 2.0},
            {"type": "solid", "duration": 2.0, "chapter": "投稿"},
            {"type": "end_card", "duration": 1.0, "title": "Nokia Lee"},
        ]
        chapters = chapters_from_segments(segments)
        self.assertEqual([c["label"] for c in chapters],
                         ["顔", "投稿", "終わり"])
        self.assertEqual(chapters[0]["segment_indices"], [0, 1])
        # 転換0.5秒の重なりを差し引いた全体6.5秒で境界を測る
        self.assertAlmostEqual(chapters[1]["start"], 3.5 / 6.5, places=5)
        self.assertEqual(chapters[-1]["end"], 1.0)
        without_end = chapters_from_segments(
            segments, include_end_card=False)
        self.assertEqual([c["label"] for c in without_end], ["顔", "投稿"])
        self.assertEqual(without_end[-1]["end"], 1.0)

    def test_progress_auto_injection_and_keyword_layout(self):
        from reelkit.production import (
            annotation_target_from_layout, overlay_layout)
        checked = validate_recipe(self.recipe())
        for segment in checked["segments"]:
            progress = [o for o in segment["overlays"]
                        if o["type"] == "progress_segments"]
            self.assertEqual(len(progress), 1)
            self.assertEqual(
                [c["label"] for c in progress[0]["chapters"]],
                ["顔", "名前", "終わり"])
        caption = checked["segments"][0]["overlays"][0]
        layout = overlay_layout((720, 1280), caption)
        keyword = [t for t in layout["tokens"] if t["keyword"]]
        self.assertEqual(len(keyword), 1)
        self.assertEqual(keyword[0]["text"], "218セル")
        target = annotation_target_from_layout(
            layout, (720, 1280), part="keyword")
        self.assertAlmostEqual(target[0], keyword[0]["rect"][0] / 720)
        self.assertAlmostEqual(target[2], keyword[0]["rect"][2] / 720)

    def test_render_seventh_batch_and_annotation_sync(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out.mp4"
            report = render_recipe(self.recipe(), out)
            self.assertTrue(out.is_file())
            self.assertEqual(report["audio_codec"], "aac")
            self.assertEqual(report["warnings"], [])


class EighthBatchTests(unittest.TestCase):
    """第8弾: 章タイトル札の自動配置、キーワード効果音キュー。"""

    def recipe(self):
        return {
            "output": {"width": 320, "height": 568, "fps": 12},
            "progress_segments": {"label": True, "titles": True},
            "sfx": "auto",
            "segments": [
                {"type": "solid", "color": [247, 243, 233],
                 "duration": 3.0, "chapter": "顔",
                 "chapter_sub": "別人みたい問題",
                 "overlays": [
                     {"type": "keyword_caption",
                      "text": "顔系列マスターは218セルまで増えました。",
                      "keywords": ["218セル"], "style": "highlight",
                      "start": 0, "duration": 3.0},
                 ]},
                {"type": "solid", "color": [247, 243, 233],
                 "duration": 3.0, "chapter": "直す",
                 "overlays": [
                     {"type": "keyword_caption",
                      "text": "マスターを直して確かめる。",
                      "keywords": ["直して"], "style": "highlight",
                      "start": 0, "duration": 3.0, "sfx": False},
                 ]},
                {"type": "end_card", "duration": 2.0,
                 "title": "Nokia Lee",
                 "subtitle": "ちなみに、全部AIです。",
                 "handle": "@nokia_lee_"},
            ],
        }

    def test_chapter_titles_auto_injection(self):
        checked = validate_recipe(self.recipe())
        titles = []
        for segment in checked["segments"]:
            titles.extend(o for o in segment["overlays"]
                          if o["type"] == "chapter_title")
        # エンドカードの章には札を出さない。番号・総数はバーと同じ章から
        self.assertEqual([(t["number"], t["total"], t["title"])
                          for t in titles],
                         [(1, 3, "顔"), (2, 3, "直す")])
        self.assertEqual(titles[0]["sub"], "別人みたい問題")
        self.assertGreater(titles[0]["y_ratio"], 0.19)  # バーの札と重ねない
        # 既定は無効: 指定が無ければ札は出ない
        plain = self.recipe()
        del plain["progress_segments"]
        checked_plain = validate_recipe(plain)
        self.assertFalse(any(
            o["type"] == "chapter_title"
            for s in checked_plain["segments"] for o in s["overlays"]))

    def test_keyword_sfx_cues_and_opt_out(self):
        from reelkit.production import sfx_cues_from_recipe
        checked = validate_recipe(self.recipe())
        starts, _total = timeline_starts(checked)
        cues = sfx_cues_from_recipe(checked, starts)
        # sfx:false のキャプションは鳴らさない。キーワード1語に1つ
        self.assertEqual(len(cues), 1)
        self.assertEqual(cues[0]["kind"], "pop")
        self.assertEqual(cues[0]["text"], "218セル")
        self.assertLessEqual(cues[0]["volume"], 0.35)
        # 明示キューと重なる自動キューは落とす（1転換に効果音1つ）
        recipe = self.recipe()
        recipe["sfx"] = {"auto": True,
                         "cues": [{"at": cues[0]["at"], "kind": "chime"}]}
        checked2 = validate_recipe(recipe)
        cues2 = sfx_cues_from_recipe(checked2, starts)
        self.assertEqual([c["kind"] for c in cues2], ["chime"])

    def test_render_eighth_batch(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out.mp4"
            report = render_recipe(self.recipe(), out)
            self.assertTrue(out.is_file())
            self.assertEqual(report["audio_codec"], "aac")
            self.assertEqual(len(report["sfx_cues"]), 1)
            self.assertEqual(report["warnings"], [])


class NinthBatchTests(unittest.TestCase):
    """第9弾: 転換whooshのproduction接続、章札の登場音。"""

    def recipe(self):
        return {
            "output": {"width": 320, "height": 568, "fps": 12},
            "progress_segments": {"label": True, "titles": True},
            "chapter_titles": {"sfx": {"kind": "pop", "volume": 0.14}},
            "transition_sfx": {"kind": "whoosh", "volume": 0.22},
            "sfx": "auto",
            "segments": [
                {"type": "solid", "color": [247, 243, 233],
                 "duration": 3.0, "chapter": "顔",
                 "overlays": [
                     {"type": "keyword_caption",
                      "text": "顔系列マスターは218セルまで増えました。",
                      "keywords": ["218セル"], "style": "highlight",
                      "start": 0.4, "duration": 2.4},
                 ],
                 "transition": {"type": "chevron_wipe", "duration": 0.5}},
                {"type": "solid", "color": [247, 243, 233],
                 "duration": 3.0, "chapter": "直す",
                 "overlays": [
                     {"type": "keyword_caption",
                      "text": "直して、生成して、確かめる。",
                      "keywords": ["確かめる"], "style": "highlight",
                      "start": 0.4, "duration": 2.4},
                 ],
                 # 全体指定があっても転換ごとに切れる
                 "transition": {"type": "slide_panel", "duration": 0.5,
                                "sfx": False}},
                {"type": "end_card", "style": "loop", "duration": 4.0,
                 "loop_period": 4.0, "title": "Nokia Lee",
                 "subtitle": "ちなみに、全部AIです。",
                 "handle": "@nokia_lee_"},
            ],
        }

    def test_transition_whoosh_peak_and_opt_out(self):
        from reelkit.production import transition_sfx_cues
        checked = validate_recipe(self.recipe())
        starts, _total = timeline_starts(checked)
        cues = transition_sfx_cues(checked, starts)
        # sfx:false の転換は鳴らさない
        self.assertEqual(len(cues), 1)
        cue = cues[0]
        self.assertEqual(cue["kind"], "whoosh")
        # ピークはワイプ中央、開始はピークより前
        self.assertAlmostEqual(cue["peak_at"], starts[1] + 0.25, places=4)
        self.assertLess(cue["at"], cue["peak_at"])
        self.assertAlmostEqual(
            cue["at"] + cue["length"] * cue["peak_ratio"],
            cue["peak_at"], places=3)
        self.assertLessEqual(cue["volume"], 0.35)
        # 既定は無効: 指定が無ければ転換は鳴らない
        plain = self.recipe()
        del plain["transition_sfx"]
        checked_plain = validate_recipe(plain)
        self.assertEqual(transition_sfx_cues(checked_plain, starts), [])
        # 転換ごとの指定だけでも有効化できる
        local = self.recipe()
        del local["transition_sfx"]
        local["segments"][0]["transition"]["sfx"] = True
        checked_local = validate_recipe(local)
        self.assertEqual(
            len(transition_sfx_cues(checked_local, starts)), 1)

    def test_chapter_title_sfx_and_priority(self):
        from reelkit.production import (chapter_title_sfx_cues,
                                        sfx_cues_from_recipe)
        checked = validate_recipe(self.recipe())
        starts, _total = timeline_starts(checked)
        chapter_cues = chapter_title_sfx_cues(checked, starts)
        # 自動配置の札2枚に登場音が付く（エンドカードの章には無い）
        self.assertEqual([c["text"] for c in chapter_cues], ["顔", "直す"])
        cues = sfx_cues_from_recipe(checked, starts)
        sources = [c["source"] for c in cues]
        self.assertIn("transition", sources)
        self.assertIn("chapter_title", sources)
        self.assertIn("keyword", sources)
        # ピーク同士が0.35秒未満に近づかない（1転換に1つ）
        peaks = sorted(float(c.get("peak_at", c["at"])) for c in cues)
        for prev, cur in zip(peaks, peaks[1:]):
            self.assertGreaterEqual(cur - prev, 0.35)

    def test_example_recipe_is_valid(self):
        import json
        path = (Path(__file__).resolve().parents[1]
                / "examples" / "recipe_chapter_transition_sfx.json")
        recipe = json.loads(path.read_text(encoding="utf-8"))
        checked = validate_recipe(recipe, base_dir=str(path.parent))
        from reelkit.production import sfx_cues_from_recipe
        starts, _total = timeline_starts(checked)
        cues = sfx_cues_from_recipe(checked, starts)
        self.assertTrue(any(c["source"] == "explicit" for c in cues))
        self.assertTrue(any(c["source"] == "transition" for c in cues))

    def test_render_ninth_batch(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out.mp4"
            report = render_recipe(self.recipe(), out)
            self.assertTrue(out.is_file())
            self.assertEqual(report["audio_codec"], "aac")
            self.assertTrue(report["sfx_cues"])
            self.assertEqual(report["warnings"], [])


class TenthBatchTests(unittest.TestCase):
    """第10弾: 転換種別ごとのwhoosh既定、ピークのビート点検・吸着。"""

    def recipe(self, snap=True):
        return {
            "output": {"width": 720, "height": 1280, "fps": 12},
            "beat": {"bpm": 120, "offset": 0},
            "transition_sfx": {"kind": "whoosh", "snap_to_beat": snap},
            "segments": [
                {"type": "solid", "color": [247, 243, 233], "duration": 3.17,
                 "overlays": [{"type": "box_caption", "text": "顔が、別人みたい。",
                               "start": 0.3, "duration": 2.4}],
                 "transition": {"type": "chevron_wipe", "duration": 0.5}},
                {"type": "solid", "color": [247, 243, 233], "duration": 3.0,
                 "overlays": [{"type": "box_caption",
                               "text": "マスターを直して、確かめる。",
                               "start": 0.3, "duration": 2.4}],
                 "transition": {"type": "slide_panel", "duration": 0.5}},
                {"type": "solid", "color": [247, 243, 233], "duration": 3.0,
                 "overlays": [{"type": "box_caption", "text": "218セルになりました。",
                               "start": 0.3, "duration": 2.4}],
                 "transition": {"type": "chevron_sweep", "duration": 0.5}},
                {"type": "end_card", "style": "loop", "duration": 4.0,
                 "loop_period": 4.0, "title": "Nokia Lee",
                 "subtitle": "ちなみに、全部AIです。",
                 "handle": "@nokia_lee_"},
            ],
        }

    def test_type_defaults_differ(self):
        from reelkit.production import transition_sfx_cues
        checked = validate_recipe(self.recipe(snap=False))
        starts, _ = timeline_starts(checked)
        cues = transition_sfx_cues(checked, starts)
        by_type = {c["transition_type"]: c for c in cues}
        # slide_panelは柔らかいswipe寄りで短く、chevron_wipeより小さい
        self.assertLess(by_type["slide_panel"]["length"],
                        by_type["chevron_wipe"]["length"])
        self.assertLess(by_type["slide_panel"]["volume"],
                        by_type["chevron_wipe"]["volume"])
        self.assertLess(by_type["chevron_sweep"]["length"],
                        by_type["chevron_wipe"]["length"])
        # 明示指定が種別既定より優先する
        explicit = self.recipe(snap=False)
        explicit["transition_sfx"] = {"volume": 0.3, "length": 0.6}
        cues2 = transition_sfx_cues(validate_recipe(explicit), starts)
        self.assertTrue(all(c["volume"] == 0.3 and c["length"] == 0.6
                            for c in cues2))

    def test_beat_check_and_snap(self):
        from reelkit.production import (beat_offset_seconds,
                                        transition_beat_check,
                                        transition_sfx_cues)
        self.assertAlmostEqual(beat_offset_seconds(2.92, 120), -0.08)
        self.assertAlmostEqual(beat_offset_seconds(3.08, 120), 0.08)
        # 吸着なし: ピークが0.08秒ずれているので警告が出る
        checked = validate_recipe(self.recipe(snap=False))
        starts, _ = timeline_starts(checked)
        self.assertEqual(len(transition_beat_check(checked, starts)), 3)
        # 吸着あり: ピークがビートへ寄り、警告は消える
        checked_snap = validate_recipe(self.recipe(snap=True))
        cues = transition_sfx_cues(checked_snap, starts)
        self.assertEqual([c["peak_at"] for c in cues], [3.0, 5.5, 8.0])
        self.assertTrue(all(c["beat_snap_sec"] == 0.08 for c in cues))
        self.assertEqual(transition_beat_check(checked_snap, starts), [])
        # bpmが無ければ点検も吸着もしない
        no_beat = self.recipe(snap=True)
        del no_beat["beat"]
        checked_nb = validate_recipe(no_beat)
        self.assertEqual(transition_beat_check(checked_nb, starts), [])
        self.assertNotIn("beat_snap_sec",
                         transition_sfx_cues(checked_nb, starts)[0])

    def test_render_tenth_batch(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out.mp4"
            report = render_recipe(self.recipe(), out)
            self.assertTrue(out.is_file())
            self.assertEqual(report["audio_codec"], "aac")
            peaks = [c["peak_at"] for c in report["sfx_cues"]
                     if c["source"] == "transition"]
            self.assertEqual(peaks, [3.0, 5.5, 8.0])
            self.assertEqual(report["warnings"], [])


class EleventhBatchTests(unittest.TestCase):
    """第11弾: popのビート報告、slide_panel方向別whoosh、動き密度。"""

    def recipe(self):
        import json
        path = (Path(__file__).resolve().parents[1]
                / "examples" / "recipe_pop_beat_slide_panel.json")
        return json.loads(path.read_text(encoding="utf-8"))

    def test_slide_panel_axis_defaults(self):
        from reelkit.production import (slide_panel_axis,
                                        transition_sfx_cues,
                                        transition_sfx_defaults)
        self.assertEqual(slide_panel_axis("from_bottom"), "vertical")
        self.assertEqual(slide_panel_axis("from_left"), "horizontal")
        self.assertEqual(slide_panel_axis(None), "horizontal")
        vert = transition_sfx_defaults(
            {"type": "slide_panel", "direction": "from_top"})
        horiz = transition_sfx_defaults(
            {"type": "slide_panel", "direction": "from_right"})
        # 縦は移動距離が長く速く感じるので長く・大きく
        self.assertGreater(vert["length_factor"], horiz["length_factor"])
        self.assertGreater(vert["volume"], horiz["volume"])
        checked = validate_recipe(self.recipe())
        starts, _ = timeline_starts(checked)
        cues = transition_sfx_cues(checked, starts)
        self.assertEqual([c["axis"] for c in cues],
                         ["horizontal", "vertical"])
        self.assertGreater(cues[1]["length"], cues[0]["length"])
        # 明示指定が方向別既定より優先する
        explicit = self.recipe()
        explicit["transition_sfx"] = {"volume": 0.3, "length": 0.6}
        cues2 = transition_sfx_cues(validate_recipe(explicit), starts)
        self.assertTrue(all(c["volume"] == 0.3 and c["length"] == 0.6
                            for c in cues2))

    def test_pop_beat_report_keyword_not_movable(self):
        from reelkit.production import pop_beat_check, sfx_beat_report
        checked = validate_recipe(self.recipe())
        starts, _ = timeline_starts(checked)
        report = sfx_beat_report(checked, starts)
        sources = {row["source"] for row in report}
        self.assertTrue({"keyword", "chapter_title", "transition"}
                        <= sources)
        for row in report:
            if row["source"] == "keyword":
                # 発話時刻が正: 吸着でずらさない
                self.assertFalse(row["movable"])
                if not row["on_beat"]:
                    self.assertIn("動かさない", row["advice"])
            if row["source"] == "chapter_title":
                self.assertTrue(row["movable"])
        # 警告は章札だけ（キーワードは警告にしない）
        warnings = pop_beat_check(checked, starts)
        self.assertTrue(all("章札" in w for w in warnings))
        # bpmが無ければ報告も警告も無い
        no_beat = self.recipe()
        del no_beat["beat"]
        checked_nb = validate_recipe(no_beat)
        self.assertEqual(sfx_beat_report(checked_nb, starts), [])
        self.assertEqual(pop_beat_check(checked_nb, starts), [])

    def test_motion_density_report(self):
        from reelkit.production import motion_density_report
        checked = validate_recipe(self.recipe())
        starts, total = timeline_starts(checked)
        density = motion_density_report(checked, starts)
        self.assertEqual(density["total_duration"], round(total, 4))
        self.assertGreaterEqual(density["event_count"], 4)
        self.assertIsNotNone(density["seconds_per_event"])
        self.assertIn("意味の切れ目", density["advice"])

    def test_render_eleventh_batch(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out.mp4"
            report = render_recipe(self.recipe(), out)
            self.assertTrue(out.is_file())
            self.assertEqual(report["audio_codec"], "aac")
            self.assertTrue(report["sfx_beat_report"])
            self.assertGreaterEqual(
                report["motion_density"]["event_count"], 4)
            # キーワードpopのずれは警告に入らない
            self.assertFalse(any("218セル" in w
                                 for w in report["warnings"]))


class TwelfthBatchTests(unittest.TestCase):
    """第12弾: holdなしreveal連鎖の警告、縦slide_panelのピッチ方向。"""

    def recipe(self):
        import json
        path = (Path(__file__).resolve().parents[1]
                / "examples" / "recipe_motion_density_pitch.json")
        return json.loads(path.read_text(encoding="utf-8"))

    def test_vertical_pitch_glide_direction(self):
        from reelkit.production import (slide_panel_pitch_glide,
                                        transition_sfx_cues)
        self.assertGreater(slide_panel_pitch_glide("from_bottom"), 0)
        self.assertLess(slide_panel_pitch_glide("from_top"), 0)
        self.assertEqual(slide_panel_pitch_glide("from_right"), 0.0)
        checked = validate_recipe(self.recipe())
        starts, _ = timeline_starts(checked)
        cues = transition_sfx_cues(checked, starts)
        self.assertEqual([c["direction"] for c in cues],
                         ["from_bottom", "from_top"])
        self.assertGreater(cues[0]["pitch_glide_semitones"], 0)
        self.assertLess(cues[1]["pitch_glide_semitones"], 0)
        # 明示0で無効化でき、明示値が方向別既定より優先する
        off = self.recipe()
        off["transition_sfx"] = {"kind": "whoosh",
                                 "pitch_glide_semitones": 0}
        cues_off = transition_sfx_cues(validate_recipe(off), starts)
        self.assertTrue(all("pitch_glide_semitones" not in c
                            for c in cues_off))

    def test_pitch_glide_moves_brightness_not_volume(self):
        import wave
        import numpy as np
        from reelkit.motion_graphics import synth_sfx_wav
        with tempfile.TemporaryDirectory() as tmp:
            centroids = {}
            for name, glide in (("up", 8.0), ("down", -8.0),
                                ("flat", 0.0)):
                path = Path(tmp) / f"{name}.wav"
                synth_sfx_wav(str(path), 0.6, [{
                    "at": 0.0, "kind": "whoosh", "volume": 0.5,
                    "length": 0.6, "peak_ratio": 0.5,
                    "pitch_glide_semitones": glide}])
                with wave.open(str(path)) as wf:
                    frames = wf.readframes(wf.getnframes())
                    rate = wf.getframerate()
                x = np.frombuffer(frames, dtype=np.int16)[::2]
                x = x.astype(np.float64) / 32767
                half = len(x) // 2

                def centroid(seg):
                    freq = np.fft.rfftfreq(len(seg), 1 / rate)
                    mag = np.abs(np.fft.rfft(seg * np.hanning(len(seg))))
                    return float((freq * mag).sum() / mag.sum())
                centroids[name] = (centroid(x[:half]),
                                   centroid(x[half:]),
                                   float(np.sqrt((x ** 2).mean())))
            # 上昇は後半が明るく、下降は後半が暗い。音量はほぼ同じ
            self.assertGreater(centroids["up"][1], centroids["up"][0])
            self.assertLess(centroids["down"][1], centroids["down"][0])
            self.assertAlmostEqual(centroids["up"][2],
                                   centroids["down"][2], delta=0.01)

    def test_motion_density_check_only_chains(self):
        from reelkit.production import (motion_density_check,
                                        motion_density_report)
        # 作例は章札＋転換＋キャプションが同じ切れ目で重なるが、
        # 束ねれば主な動きの間隔は十分あるので警告しない
        checked = validate_recipe(self.recipe())
        starts, _ = timeline_starts(checked)
        density = motion_density_report(checked, starts)
        self.assertLess(density["primary_move_count"],
                        density["event_count"])
        self.assertEqual(density["crowded_chains"], [])
        self.assertEqual(motion_density_check(checked, starts), [])
        # 主な動きを0.5秒間隔で3つ続けると警告する
        crowded = {
            "output": {"width": 720, "height": 1280, "fps": 30},
            "segments": [{
                "type": "solid", "color": [247, 243, 233],
                "duration": 4.0,
                "overlays": [
                    {"type": "lower_third", "name": "一",
                     "start": 0.0, "duration": 1.0},
                    {"type": "lower_third", "name": "二",
                     "start": 0.5, "duration": 1.0},
                    {"type": "lower_third", "name": "三",
                     "start": 1.0, "duration": 1.0},
                ]}],
        }
        checked_c = validate_recipe(crowded)
        starts_c, _ = timeline_starts(checked_c)
        warnings = motion_density_check(checked_c, starts_c)
        self.assertEqual(len(warnings), 1)
        self.assertIn("holdなし", warnings[0])
        # 2つだけなら単発の短い間隔として警告しない
        crowded["segments"][0]["overlays"] = \
            crowded["segments"][0]["overlays"][:2]
        checked_2 = validate_recipe(crowded)
        starts_2, _ = timeline_starts(checked_2)
        self.assertEqual(motion_density_check(checked_2, starts_2), [])

    def test_render_twelfth_batch(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out.mp4"
            report = render_recipe(self.recipe(), out)
            self.assertTrue(out.is_file())
            self.assertEqual(report["audio_codec"], "aac")
            glides = [c.get("pitch_glide_semitones")
                      for c in report["sfx_cues"]
                      if c.get("source") == "transition"]
            self.assertEqual(len(glides), 2)
            self.assertGreater(glides[0], 0)
            self.assertLess(glides[1], 0)
            self.assertEqual(
                report["motion_density"]["crowded_chains"], [])
            self.assertFalse(any("holdなし" in w
                                 for w in report["warnings"]))


class ThirteenthBatchTests(unittest.TestCase):
    """第13弾: hold候補の提案、chevron系の明るさグライド。"""

    def recipe(self):
        import json
        path = (Path(__file__).resolve().parents[1]
                / "examples" / "recipe_hold_chevron_pitch.json")
        return json.loads(path.read_text(encoding="utf-8"))

    def test_chevron_pitch_glide_only_vertical(self):
        from reelkit.production import (transition_pitch_glide,
                                        transition_sfx_cues)
        self.assertGreater(transition_pitch_glide(
            {"type": "chevron_wipe", "direction": "up"}), 0)
        self.assertLess(transition_pitch_glide(
            {"type": "chevron_wipe", "direction": "down"}), 0)
        self.assertLess(transition_pitch_glide(
            {"type": "chevron_wipe"}), 0)  # 既定はdown
        # 横移動は明るさの上下では左右を表せないので中立
        self.assertEqual(transition_pitch_glide(
            {"type": "chevron_sweep"}), 0.0)
        self.assertEqual(transition_pitch_glide(
            {"type": "slide_panel", "direction": "from_left"}), 0.0)
        checked = validate_recipe(self.recipe())
        starts, _ = timeline_starts(checked)
        cues = transition_sfx_cues(checked, starts)
        self.assertEqual([c["direction"] for c in cues],
                         ["up", "right_to_left", "down"])
        self.assertGreater(cues[0]["pitch_glide_semitones"], 0)
        self.assertNotIn("pitch_glide_semitones", cues[1])
        self.assertLess(cues[2]["pitch_glide_semitones"], 0)
        # 明示0で無効化できる
        off = self.recipe()
        off["transition_sfx"] = {"kind": "whoosh",
                                 "pitch_glide_semitones": 0}
        cues_off = transition_sfx_cues(validate_recipe(off), starts)
        self.assertTrue(all("pitch_glide_semitones" not in c
                            for c in cues_off))

    def test_hold_suggestions_rank_and_speech_lock(self):
        from reelkit.production import (motion_density_check,
                                        motion_hold_suggestions)
        crowded = {
            "output": {"width": 720, "height": 1280, "fps": 30},
            "segments": [{
                "type": "solid", "color": [247, 243, 233],
                "duration": 4.0,
                "overlays": [
                    {"type": "lower_third", "name": "一",
                     "start": 0.0, "duration": 1.0},
                    {"type": "keyword_caption", "text": "二つ目です。",
                     "keywords": ["二つ目"], "start": 0.5,
                     "duration": 1.0, "entrance": 0.35},
                    {"type": "lower_third", "name": "三",
                     "start": 1.0, "duration": 1.0},
                    {"type": "lower_third", "name": "四",
                     "start": 1.5, "duration": 1.0},
                ]}],
        }
        checked = validate_recipe(crowded)
        starts, _ = timeline_starts(checked)
        result = motion_hold_suggestions(checked, starts)
        self.assertEqual(len(result), 1)
        suggestions = result[0]["suggestions"]
        self.assertEqual(len(suggestions), 3)
        best = suggestions[0]
        # 発見を分ける真ん中寄りで、発話に縛られない境界が1位
        self.assertFalse(best["speech_locked"])
        self.assertEqual(best["before_at_sec"], 1.35)
        self.assertGreaterEqual(best["resulting_gap_sec"], 0.85)
        # キーワードの前は発話を動かさない提案として最下位
        locked = [s for s in suggestions if s["speech_locked"]]
        self.assertEqual(len(locked), 1)
        self.assertEqual(locked[0]["rank"], 3)
        self.assertTrue(locked[0]["requires_duration_change"])
        self.assertIn("発話は動かさない", locked[0]["method"])
        # 警告文にも候補時刻と秒数が入る。尺は書き換えていない
        warnings = motion_density_check(checked, starts)
        self.assertEqual(len(warnings), 1)
        self.assertIn("1.35sの動き", warnings[0])
        self.assertIn("約0.35秒のhold", warnings[0])
        # 連鎖が無ければ候補も無い
        checked_ok = validate_recipe(self.recipe())
        starts_ok, _ = timeline_starts(checked_ok)
        self.assertEqual(motion_hold_suggestions(checked_ok, starts_ok), [])

    def test_render_thirteenth_batch(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out.mp4"
            report = render_recipe(self.recipe(), out)
            self.assertTrue(out.is_file())
            self.assertEqual(report["audio_codec"], "aac")
            glides = [c.get("pitch_glide_semitones")
                      for c in report["sfx_cues"]
                      if c.get("source") == "transition"]
            self.assertEqual(len(glides), 3)
            self.assertGreater(glides[0], 0)
            self.assertIsNone(glides[1])
            self.assertLess(glides[2], 0)
            self.assertEqual(
                report["motion_density"]["crowded_chains"], [])
            self.assertFalse(any("holdなし" in w
                                 for w in report["warnings"]))


class FourteenthBatchTests(unittest.TestCase):
    """第14弾: 再点検の1コマンド化、札の縦入りグライド。"""

    def recipe(self):
        path = (Path(__file__).resolve().parents[1]
                / "examples" / "recipe_recheck_card_glide.json")
        return json.loads(path.read_text(encoding="utf-8"))

    def test_card_glide_only_vertical(self):
        from reelkit.production import (card_pitch_glide, card_sfx_cues,
                                        lower_third_sfx_cues)
        self.assertGreater(card_pitch_glide("from_bottom"), 0)
        self.assertLess(card_pitch_glide("from_top"), 0)
        self.assertEqual(card_pitch_glide("from_left"), 0.0)
        self.assertEqual(card_pitch_glide("from_right"), 0.0)
        checked = validate_recipe(self.recipe())
        starts, _ = timeline_starts(checked)
        cues = card_sfx_cues(checked, starts)
        self.assertEqual([c["source"] for c in cues],
                         ["chapter_title", "lower_third",
                          "chapter_title"])
        self.assertTrue(all(c["kind"] == "whoosh" for c in cues))
        self.assertGreater(cues[0]["pitch_glide_semitones"], 0)
        self.assertLess(cues[1]["pitch_glide_semitones"], 0)
        self.assertGreater(cues[2]["pitch_glide_semitones"], 0)
        # 札は転換より小さい動きなので音も小さい
        self.assertTrue(all(c["volume"] < 0.17 for c in cues))
        self.assertEqual(len(lower_third_sfx_cues(checked, starts)), 1)
        # 横入りは従来通りpopで、明るさグライドは付けない
        horizontal = {
            "output": {"width": 720, "height": 1280, "fps": 30},
            "segments": [{
                "type": "solid", "color": [247, 243, 233],
                "duration": 3.0,
                "overlays": [
                    {"type": "chapter_title", "title": "顔",
                     "start": 0.1, "duration": 2.0, "sfx": True},
                    {"type": "lower_third", "name": "ノキア・リー",
                     "start": 1.5, "duration": 1.3,
                     "entrance_direction": "from_bottom",
                     "sfx": {"kind": "pop"}},
                ]}],
        }
        cues_h = card_sfx_cues(validate_recipe(horizontal))
        self.assertEqual([c["kind"] for c in cues_h], ["pop", "pop"])
        self.assertTrue(all("pitch_glide_semitones" not in c
                            for c in cues_h))
        # 明示0でグライドを無効化できる
        off = self.recipe()
        off["chapter_titles"] = {
            "entrance_direction": "from_bottom",
            "sfx": {"kind": "whoosh", "pitch_glide_semitones": 0}}
        cues_off = card_sfx_cues(validate_recipe(off), starts)
        self.assertTrue(all("pitch_glide_semitones" not in c
                            for c in cues_off
                            if c["source"] == "chapter_title"))
        # 不正な方向は検証で止める
        bad = self.recipe()
        bad["segments"][0]["overlays"][1]["entrance_direction"] = "diagonal"
        with self.assertRaises(RecipeError):
            validate_recipe(bad)

    def test_recipe_check_report_and_cli(self):
        import contextlib
        import io
        from reelkit.production import main, recipe_check_report
        report = recipe_check_report(self.recipe())
        self.assertTrue(report["ok"])
        self.assertEqual(report["warnings"], [])
        self.assertEqual(report["hold_suggestions"], [])
        # hold候補を適用する前の混んだレシピは警告と候補を返す
        crowded = {
            "output": {"width": 720, "height": 1280, "fps": 30},
            "segments": [{
                "type": "solid", "color": [247, 243, 233],
                "duration": 4.0,
                "overlays": [
                    {"type": "lower_third", "name": "一",
                     "start": 0.0, "duration": 1.0},
                    {"type": "lower_third", "name": "二",
                     "start": 0.5, "duration": 1.0},
                    {"type": "lower_third", "name": "三",
                     "start": 1.0, "duration": 1.0},
                ]}],
        }
        report_c = recipe_check_report(crowded)
        self.assertFalse(report_c["ok"])
        self.assertTrue(any("holdなし" in w
                            for w in report_c["warnings"]))
        self.assertEqual(len(report_c["hold_suggestions"]), 1)
        # CLI --check はレンダリングせず、警告で終了コード1
        with tempfile.TemporaryDirectory() as tmp:
            good = Path(tmp) / "good.json"
            good.write_text(json.dumps(self.recipe()),
                            encoding="utf-8")
            bad = Path(tmp) / "bad.json"
            bad.write_text(json.dumps(crowded), encoding="utf-8")
            out_report = Path(tmp) / "check.json"
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main([str(good), "--check"]), 0)
                self.assertEqual(
                    main([str(bad), "--check",
                          "--report", str(out_report)]), 1)
            saved = json.loads(out_report.read_text(encoding="utf-8"))
            self.assertFalse(saved["ok"])

    def test_render_fourteenth_batch(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out.mp4"
            report = render_recipe(self.recipe(), out)
            self.assertTrue(out.is_file())
            self.assertEqual(report["audio_codec"], "aac")
            glides = [(c["source"], c.get("pitch_glide_semitones"))
                      for c in report["sfx_cues"]]
            self.assertEqual(
                [source for source, _ in glides],
                ["chapter_title", "lower_third", "transition",
                 "chapter_title", "transition"])
            self.assertGreater(glides[0][1], 0)
            self.assertLess(glides[1][1], 0)
            self.assertGreater(glides[2][1], 0)
            self.assertGreater(glides[3][1], 0)
            self.assertLess(glides[4][1], 0)
            self.assertFalse(any("holdなし" in w
                                 for w in report["warnings"]))


class FifteenthBatchTests(unittest.TestCase):
    """第15弾: 再点検差分、札の退出swish。"""

    def recipe(self):
        path = (Path(__file__).resolve().parents[1]
                / "examples" / "recipe_check_diff_card_exit.json")
        return json.loads(path.read_text(encoding="utf-8"))

    def crowded(self, starts=(0.0, 0.5, 1.0)):
        return {
            "output": {"width": 720, "height": 1280, "fps": 30},
            "segments": [{
                "type": "solid", "color": [247, 243, 233],
                "duration": 5.0,
                "overlays": [
                    {"type": "lower_third", "name": name,
                     "start": start, "duration": 1.0}
                    for name, start in zip("一二三", starts)],
            }],
        }

    def test_recipe_check_diff(self):
        import contextlib
        import io
        from reelkit.production import (main, recipe_check_diff,
                                        recipe_check_report)
        before = recipe_check_report(self.crowded())
        after = recipe_check_report(self.crowded((0.0, 1.5, 3.0)))
        self.assertFalse(before["ok"])
        self.assertTrue(after["ok"])
        diff = recipe_check_diff(before, after)
        self.assertTrue(diff["verified"])
        self.assertTrue(diff["improved"])
        self.assertEqual(diff["fixed_count"], 1)
        self.assertEqual(diff["remaining_count"], 0)
        self.assertEqual(diff["new_regression_count"], 0)
        self.assertEqual(diff["metrics"]["warning_count"]["delta"], -1)
        self.assertEqual(
            diff["metrics"]["crowded_chain_count"]["delta"], -1)
        # 時刻だけずれた同じ警告は「残った」で、直った＋新規にしない
        shifted = recipe_check_report(self.crowded((0.2, 0.7, 1.2)))
        diff2 = recipe_check_diff(before, shifted)
        self.assertFalse(diff2["verified"])
        self.assertEqual(diff2["fixed_count"], 0)
        self.assertEqual(diff2["remaining_count"], 1)
        self.assertEqual(diff2["new_regression_count"], 0)
        # 逆向きは新たな警告として数える
        diff3 = recipe_check_diff(after, before)
        self.assertFalse(diff3["verified"])
        self.assertEqual(diff3["new_regression_count"], 1)
        # CLI --check --compare は diff を report に入れる
        with tempfile.TemporaryDirectory() as tmp:
            before_path = Path(tmp) / "before.json"
            before_path.write_text(json.dumps(before), encoding="utf-8")
            fixed_path = Path(tmp) / "fixed.json"
            fixed_path.write_text(
                json.dumps(self.crowded((0.0, 1.5, 3.0))),
                encoding="utf-8")
            out_report = Path(tmp) / "after.json"
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main([
                    str(fixed_path), "--check",
                    "--compare", str(before_path),
                    "--report", str(out_report)]), 0)
            saved = json.loads(out_report.read_text(encoding="utf-8"))
            self.assertTrue(saved["diff"]["verified"])
            self.assertEqual(saved["diff"]["fixed_count"], 1)

    def test_card_exit_swish_smaller_than_entrance(self):
        from reelkit.production import (card_exit_direction,
                                        card_exit_pitch_glide,
                                        card_sfx_cues)
        self.assertLess(card_exit_pitch_glide("to_bottom"), 0)
        self.assertGreater(card_exit_pitch_glide("to_top"), 0)
        self.assertEqual(card_exit_pitch_glide("to_left"), 0.0)
        self.assertEqual(card_exit_pitch_glide("fade"), 0.0)
        checked = validate_recipe(self.recipe())
        starts, _ = timeline_starts(checked)
        cues = card_sfx_cues(checked, starts)
        self.assertEqual(
            [(c["source"], c["phase"]) for c in cues],
            [("chapter_title", "entrance"),
             ("chapter_title", "exit"),
             ("lower_third", "entrance"),
             ("lower_third", "exit"),
             ("chapter_title", "entrance"),
             ("chapter_title", "exit")])
        for entrance, exit_cue in zip(cues[::2], cues[1::2]):
            # 退出は登場より小さく・短く、グライドも小さい
            self.assertLess(exit_cue["volume"], entrance["volume"])
            self.assertLess(exit_cue["length"], entrance["length"])
            self.assertLess(abs(exit_cue["pitch_glide_semitones"]),
                            abs(entrance["pitch_glide_semitones"]))
            # 入ってきた側へ戻るのでグライドの符号は逆
            self.assertLess(
                exit_cue["pitch_glide_semitones"]
                * entrance["pitch_glide_semitones"], 0)
        # exit_sfx だけ明示すれば退出方向は入ってきた側への戻り
        implicit = {
            "output": {"width": 720, "height": 1280, "fps": 30},
            "segments": [{
                "type": "solid", "color": [247, 243, 233],
                "duration": 3.0,
                "overlays": [
                    {"type": "lower_third", "name": "ノキア・リー",
                     "start": 0.2, "duration": 2.0,
                     "entrance_direction": "from_bottom",
                     "exit_sfx": True},
                    {"type": "chapter_title", "title": "顔",
                     "start": 0.2, "duration": 2.0},
                ]}],
        }
        checked_i = validate_recipe(implicit)
        overlay = checked_i["segments"][0]["overlays"][0]
        self.assertEqual(card_exit_direction(overlay), "to_bottom")
        cues_i = card_sfx_cues(checked_i)
        self.assertEqual(len(cues_i), 1)
        self.assertEqual(cues_i[0]["phase"], "exit")
        # 何も明示しない札は従来通り無音・fade
        plain = checked_i["segments"][0]["overlays"][1]
        self.assertEqual(card_exit_direction(plain), "fade")
        # 横退出はswishでも明るさグライドを付けない
        horizontal = {
            "output": {"width": 720, "height": 1280, "fps": 30},
            "segments": [{
                "type": "solid", "color": [247, 243, 233],
                "duration": 3.0,
                "overlays": [
                    {"type": "chapter_title", "title": "顔",
                     "start": 0.2, "duration": 2.0,
                     "exit_direction": "to_left",
                     "exit_sfx": True},
                ]}],
        }
        cues_h = card_sfx_cues(validate_recipe(horizontal))
        self.assertEqual(cues_h[0]["kind"], "whoosh")
        self.assertNotIn("pitch_glide_semitones", cues_h[0])
        # 不正な退出方向は検証で止める
        bad = self.recipe()
        bad["segments"][0]["overlays"][1]["exit_direction"] = "diagonal"
        with self.assertRaises(RecipeError):
            validate_recipe(bad)

    def test_render_fifteenth_batch(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out.mp4"
            report = render_recipe(self.recipe(), out)
            self.assertTrue(out.is_file())
            self.assertEqual(report["audio_codec"], "aac")
            self.assertEqual(report["warnings"], [])
            self.assertEqual(
                [(c["source"], c["phase"])
                 for c in report["sfx_cues"]],
                [("chapter_title", "entrance"),
                 ("chapter_title", "exit"),
                 ("lower_third", "entrance"),
                 ("lower_third", "exit"),
                 ("chapter_title", "entrance"),
                 ("chapter_title", "exit")])


class SixteenthBatchTests(unittest.TestCase):
    """第16弾: レンダリング後report差分、注釈のerase退出。"""

    def recipe(self):
        path = (Path(__file__).resolve().parents[1]
                / "examples" / "recipe_render_diff_annotation_exit.json")
        return json.loads(path.read_text(encoding="utf-8"))

    def test_render_report_diff(self):
        from reelkit.production import render_report_diff
        before = {
            "ok": False, "warnings": ["主な動きが1.00〜2.00sに3つ"],
            "expected_duration": 10.0, "actual_duration": 10.02,
            "width": 720, "height": 1280, "video_codec": "h264",
            "audio_codec": "aac", "audio_sample_rate": 48000,
            "audio_channels": 2, "segment_starts": [0.0, 5.0],
            "sfx_cues": [], "motion_density": {"primary_move_count": 3,
                                                "crowded_chains": [{}]},
            "hold_suggestions": [{}],
        }
        after = dict(before, ok=True, warnings=[],
                     actual_duration=10.03,
                     motion_density={"primary_move_count": 3,
                                     "crowded_chains": []},
                     hold_suggestions=[])
        diff = render_report_diff(before, after)
        self.assertTrue(diff["verified"])
        self.assertEqual(diff["fixed_count"], 1)
        self.assertEqual(diff["measured_regressions"], [])
        self.assertAlmostEqual(
            diff["measured"]["duration_error_sec"]["after"], 0.03)
        self.assertEqual(diff["measured"]["segment_count"]["delta"], 0)
        self.assertEqual(diff["audio_present"],
                         {"before": True, "after": True})
        # 音声ストリームが消えたら警告が無くてもverifiedにしない
        silent = dict(after, audio_codec=None)
        diff2 = render_report_diff(before, silent)
        self.assertFalse(diff2["verified"])
        self.assertTrue(any("音声ストリーム" in r
                            for r in diff2["measured_regressions"]))
        # 実測尺のずれと解像度変化も実測の壊れ
        broken = dict(after, actual_duration=10.4, width=540)
        diff3 = render_report_diff(before, broken)
        self.assertFalse(diff3["verified"])
        self.assertEqual(len(diff3["measured_regressions"]), 2)
        # コーデック変化だけは変化として残し、壊れと断定しない
        recoded = dict(after, audio_codec="opus")
        diff4 = render_report_diff(before, recoded)
        self.assertTrue(diff4["verified"])
        self.assertIn("audio_codec", diff4["measured_changes"])

    def test_annotation_erase_exit_smaller_and_quieter(self):
        from reelkit.production import (annotation_exit_duration,
                                        annotation_exit_style,
                                        annotation_exit_sfx_cues,
                                        annotation_plan_check)
        checked = validate_recipe(self.recipe())
        starts, _ = timeline_starts(checked)
        cues = annotation_exit_sfx_cues(checked, starts)
        self.assertEqual([c["mark"] for c in cues],
                         ["underline", "circle"])
        for cue in cues:
            self.assertEqual(cue["phase"], "exit")
            self.assertEqual(cue["exit_style"], "erase")
            # 札の退出（0.08）より小さく、描画より短い
            self.assertLess(cue["volume"], 0.08)
            self.assertLess(cue["length"], 0.45)
            self.assertNotIn("pitch_glide_semitones", cue)
        overlays = [o for s in checked["segments"]
                    for o in s.get("overlays", [])
                    if o["type"] == "annotation"]
        # 2つ目は exit_sfx だけ明示で erase が既定になる
        self.assertEqual([annotation_exit_style(o) for o in overlays],
                         ["erase", "erase"])
        for overlay in overlays:
            self.assertLess(annotation_exit_duration(overlay),
                            overlay["draw_duration"])
        # 何も明示しない注釈は従来通りfade・無音
        plain = {"type": "annotation", "mark": "check",
                 "target": [0.2, 0.4, 0.8, 0.5], "start": 0.2,
                 "duration": 2.0}
        recipe = {"output": {"width": 720, "height": 1280, "fps": 30},
                  "segments": [{"type": "solid",
                                "color": [247, 243, 233],
                                "duration": 3.0, "overlays": [plain]}]}
        checked_plain = validate_recipe(recipe)
        plain_o = checked_plain["segments"][0]["overlays"][0]
        self.assertEqual(annotation_exit_style(plain_o), "fade")
        self.assertEqual(annotation_exit_sfx_cues(checked_plain), [])
        # 退出が描画以上なら点検で警告する
        long_exit = json.loads(json.dumps(recipe))
        long_exit["segments"][0]["overlays"][0].update(
            {"exit_style": "erase", "exit_duration": 0.6,
             "draw_duration": 0.45, "duration": 2.6})
        warnings = annotation_plan_check(validate_recipe(long_exit))
        self.assertTrue(any("退出" in w and "描画" in w
                            for w in warnings))
        # 不正な退出の型は検証で止める
        bad = self.recipe()
        bad["segments"][0]["overlays"][1]["exit_style"] = "spin"
        with self.assertRaises(RecipeError):
            validate_recipe(bad)

    def test_render_sixteenth_batch_with_compare(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = render_recipe(self.recipe(), Path(tmp) / "v1.mp4")
            self.assertTrue(first["ok"])
            self.assertEqual(first["warnings"], [])
            self.assertEqual(
                [(c["source"], c.get("phase"))
                 for c in first["sfx_cues"]],
                [("annotation", "exit"), ("transition", None),
                 ("annotation", "exit"), ("transition", None)])
            second = render_recipe(
                self.recipe(), Path(tmp) / "v2.mp4",
                compare_before=first)
            self.assertTrue(second["diff"]["verified"])
            self.assertEqual(second["diff"]["measured_regressions"], [])
            self.assertEqual(
                second["diff"]["audio_present"],
                {"before": True, "after": True})
            self.assertAlmostEqual(
                second["diff"]["measured"]["actual_duration"]["delta"],
                0.0, places=2)


class AnnotationEntranceFrameDiffTest(unittest.TestCase):
    """第17弾: 注釈の登場音と申告範囲外の画差分検出。"""

    def recipe(self):
        path = (Path(__file__).resolve().parents[1]
                / "examples"
                / "recipe_annotation_entrance_frame_diff.json")
        return json.loads(path.read_text(encoding="utf-8"))

    def test_annotation_entrance_quieter_than_card(self):
        from reelkit.production import (annotation_entrance_sfx_cues,
                                        annotation_exit_sfx_cues,
                                        sfx_cues_from_recipe)
        checked = validate_recipe(self.recipe())
        starts, _ = timeline_starts(checked)
        cues = annotation_entrance_sfx_cues(checked, starts)
        self.assertEqual([c["mark"] for c in cues],
                         ["underline", "circle"])
        exits = annotation_exit_sfx_cues(checked, starts)
        for cue, exit_cue in zip(cues, exits):
            self.assertEqual(cue["phase"], "entrance")
            # 登場は退出よりわずかに大きく、札の登場より小さい
            self.assertGreater(cue["volume"], exit_cue["volume"])
            self.assertLess(cue["volume"], 0.12)
            self.assertNotIn("pitch_glide_semitones", cue)
            # ピークは描き終わる時刻（sync注釈ではキーワード時刻）
            self.assertAlmostEqual(
                cue["peak_at"] - cue["at"],
                cue["length"] * cue["peak_ratio"], places=3)
        # 統合では注釈登場がキーワードpopに優先し、同じ瞬間に
        # 音が2つ重ならない（1転換に効果音1つ）
        all_cues = sfx_cues_from_recipe(checked, starts)
        peaks = [c.get("peak_at", c["at"]) for c in all_cues]
        for i, peak in enumerate(peaks):
            for other in peaks[i + 1:]:
                self.assertGreaterEqual(abs(peak - other), 0.35)
        self.assertTrue(any(c.get("phase") == "entrance"
                            for c in all_cues))
        # 明示しない注釈は従来通り無音
        plain = {"output": {"width": 720, "height": 1280, "fps": 30},
                 "segments": [{"type": "solid",
                               "color": [247, 243, 233],
                               "duration": 3.0,
                               "overlays": [{
                                   "type": "annotation",
                                   "mark": "check",
                                   "target": [0.2, 0.4, 0.8, 0.5],
                                   "start": 0.2, "duration": 2.0}]}]}
        self.assertEqual(
            annotation_entrance_sfx_cues(validate_recipe(plain)), [])

    def test_frame_pixel_diff_two_thresholds(self):
        from PIL import Image, ImageDraw
        from reelkit.production import frame_pixel_diff
        base = Image.new("RGB", (100, 200), (240, 240, 240))
        same = frame_pixel_diff(base, base.copy())
        self.assertEqual(same["changed_ratio"], 0.0)
        self.assertIsNone(same["bbox"])
        # 全体の薄い色ずれは許容差で吸収する
        faint = Image.new("RGB", (100, 200), (248, 248, 248))
        self.assertEqual(frame_pixel_diff(base, faint)
                         ["changed_ratio"], 0.0)
        # 小さい配置ずれは割合と外接矩形で見える
        moved = base.copy()
        ImageDraw.Draw(moved).rectangle([10, 20, 29, 39],
                                        fill=(0, 0, 0))
        diff = frame_pixel_diff(base, moved)
        self.assertAlmostEqual(diff["changed_ratio"], 0.02, places=3)
        self.assertEqual(diff["bbox"], [0.1, 0.1, 0.3, 0.2])


class AnnotationScratchAudioDiffTest(unittest.TestCase):
    """第18弾: scratch描画音と申告範囲外の音差分検出。"""

    def recipe(self):
        path = (Path(__file__).resolve().parents[1]
                / "examples"
                / "recipe_annotation_scratch_audio_diff.json")
        return json.loads(path.read_text(encoding="utf-8"))

    def test_scratch_cues_keep_annotation_timing(self):
        from reelkit.production import (annotation_entrance_sfx_cues,
                                        annotation_exit_sfx_cues)
        checked = validate_recipe(self.recipe())
        starts, _ = timeline_starts(checked)
        for cues in (annotation_entrance_sfx_cues(checked, starts),
                     annotation_exit_sfx_cues(checked, starts)):
            self.assertEqual([c["kind"] for c in cues],
                             ["scratch", "scratch"])
            for cue in cues:
                self.assertAlmostEqual(
                    cue["peak_at"] - cue["at"],
                    cue["length"] * cue["peak_ratio"], places=3)
                self.assertNotIn("pitch_glide_semitones", cue)

    def test_scratch_is_quiet_friction_not_silence(self):
        import wave

        import numpy as np

        from reelkit.motion_graphics import synth_sfx_wav
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "scratch.wav"
            synth_sfx_wav(str(path), 2.0, [{
                "at": 0.5, "kind": "scratch", "volume": 0.07,
                "length": 0.45, "peak_ratio": 0.85}])
            with wave.open(str(path)) as wf:
                frames = np.frombuffer(
                    wf.readframes(wf.getnframes()),
                    dtype=np.int16).reshape(-1, 2)[:, 0] / 32767
            sr = 48000
            before = frames[:int(0.4 * sr)]
            during = frames[int(0.55 * sr):int(0.9 * sr)]
            self.assertEqual(float(np.abs(before).max()), 0.0)
            rms = float(np.sqrt(np.mean(during ** 2)))
            self.assertGreater(rms, 0.001)
            # 声の下に置く小さい音（volume 0.07 でピークも小さい）
            self.assertLess(float(np.abs(during).max()), 0.15)

    def test_audio_window_diff_expected_windows(self):
        from reelkit.motion_graphics import synth_sfx_wav
        from reelkit.production import audio_window_diff
        with tempfile.TemporaryDirectory() as tmp:
            before = Path(tmp) / "before.wav"
            after = Path(tmp) / "after.wav"
            base = [{"at": 0.5, "kind": "pop", "volume": 0.16}]
            synth_sfx_wav(str(before), 3.0, base)
            synth_sfx_wav(str(after), 3.0, base + [{
                "at": 2.0, "kind": "scratch", "volume": 0.07,
                "length": 0.45, "peak_ratio": 0.85}])
            same = audio_window_diff(before, before)
            self.assertTrue(same["verified"])
            declared = audio_window_diff(
                before, after, expected_windows=[(1.75, 2.75)])
            self.assertTrue(declared["verified"], declared["summary"])
            self.assertEqual(declared["expected_but_unchanged"], [])
            undeclared = audio_window_diff(before, after)
            self.assertFalse(undeclared["verified"])
            self.assertTrue(undeclared["unexpected_changes"])
            # 申告したのに変わっていない窓は手がかりとして残る
            unchanged = audio_window_diff(
                before, before, expected_windows=[(1.0, 1.5)])
            self.assertTrue(unchanged["verified"])
            self.assertEqual(unchanged["expected_but_unchanged"],
                             [[1.0, 1.5]])


class ScratchSurfaceLoudnessTest(unittest.TestCase):
    """第19弾: scratchの面・圧力とラウドネス窓比較。"""

    def recipe(self):
        path = (Path(__file__).resolve().parents[1]
                / "examples" / "recipe_scratch_surface_loudness.json")
        return json.loads(path.read_text(encoding="utf-8"))

    def test_surface_pressure_reach_cues(self):
        from reelkit.production import (annotation_entrance_sfx_cues,
                                        annotation_exit_sfx_cues)
        checked = validate_recipe(self.recipe())
        starts, _ = timeline_starts(checked)
        entrance = annotation_entrance_sfx_cues(checked, starts)
        exits = annotation_exit_sfx_cues(checked, starts)
        self.assertEqual(
            [(c["surface"], c["pressure"]) for c in entrance],
            [("marker", 0.8), ("paper", 0.9)])
        self.assertEqual(
            [(c["surface"], c["pressure"]) for c in exits],
            [("marker", 0.6), ("eraser", 0.4)])
        # 大小関係は面・圧力で崩れない（登場0.07・退出0.06）
        self.assertEqual([c["volume"] for c in entrance], [0.07, 0.07])
        self.assertEqual([c["volume"] for c in exits], [0.06, 0.06])

    def test_surface_params_and_validation(self):
        from reelkit.motion_graphics import scratch_surface_params
        # 既定 paper・0.5 は従来の合成パラメータと同一
        default = scratch_surface_params()
        self.assertEqual(
            (default["fine"], default["coarse"], default["grain"]),
            (12, 240, 480))
        # 圧力が高いほど明るく（窓が狭く）粒が深い
        low = scratch_surface_params("paper", 0.0)
        high = scratch_surface_params("paper", 1.0)
        self.assertLess(high["fine"], low["fine"])
        self.assertGreater(high["grain_depth"], low["grain_depth"])
        # marker だけ squeak、eraser は低域寄り（窓が広い）
        self.assertGreater(scratch_surface_params("marker")["squeak"], 0)
        self.assertEqual(scratch_surface_params("eraser")["squeak"], 0.0)
        self.assertGreater(scratch_surface_params("eraser")["fine"],
                           scratch_surface_params("marker")["fine"])
        with self.assertRaises(ValueError):
            scratch_surface_params("glass")
        bad = self.recipe()
        bad["segments"][0]["overlays"][1]["sfx"]["surface"] = "glass"
        with self.assertRaises(RecipeError):
            validate_recipe(bad)
        bad = self.recipe()
        bad["segments"][0]["overlays"][1]["sfx"]["pressure"] = 2
        with self.assertRaises(RecipeError):
            validate_recipe(bad)

    def test_loudness_report_and_window_diff(self):
        from reelkit.motion_graphics import synth_sfx_wav
        from reelkit.production import audio_window_diff, loudness_report
        with tempfile.TemporaryDirectory() as tmp:
            quiet = Path(tmp) / "quiet.wav"
            loud = Path(tmp) / "loud.wav"
            synth_sfx_wav(str(quiet), 3.0, [
                {"at": 0.5, "kind": "scratch", "volume": 0.07,
                 "length": 0.45, "peak_ratio": 0.85,
                 "surface": "eraser", "pressure": 0.4}])
            synth_sfx_wav(str(loud), 3.0, [
                {"at": 0.5, "kind": "scratch", "volume": 0.07,
                 "length": 0.45, "peak_ratio": 0.85,
                 "surface": "marker", "pressure": 0.8}])
            report = loudness_report(quiet)
            self.assertTrue(report["ok"])
            self.assertIsNotNone(report["integrated_lufs"])
            self.assertGreaterEqual(report["momentary_max_lufs"],
                                    report["integrated_lufs"])
            # 同じ volume でも高域寄りの marker は聞こえ方が大きい
            self.assertGreater(loudness_report(loud)["integrated_lufs"],
                               report["integrated_lufs"])
            diff = audio_window_diff(quiet, loud,
                                     expected_windows=[(0.25, 1.25)])
            self.assertTrue(diff["verified"], diff["summary"])
            self.assertIn("loudness_before", diff)
            self.assertTrue(any(
                row["loudness_delta_lu"] not in (None, 0.0)
                for row in diff["windows"]))
            # 無音は統合ラウドネスなし（明示的無音トラック自体はある）
            silent = Path(tmp) / "silent.wav"
            synth_sfx_wav(str(silent), 1.0, [])
            self.assertIsNone(loudness_report(silent)["integrated_lufs"])

    def test_true_peak_and_lra(self):
        # 第20弾: サンプル間ピークとLRA
        import math as _math
        import struct as _struct
        import wave as _wave
        from reelkit.production import loudness_report

        def write_wav(path, samples):
            with _wave.open(str(path), "wb") as wf:
                wf.setnchannels(2)
                wf.setsampwidth(2)
                wf.setframerate(48000)
                frames = b"".join(
                    _struct.pack("<hh", int(max(-1.0, min(1.0, v)) * 32767),
                                 int(max(-1.0, min(1.0, v)) * 32767))
                    for v in samples)
                wf.writeframes(frames)

        with tempfile.TemporaryDirectory() as tmp:
            # fs/4・位相45度の正弦: サンプルは±0.7でも波形の山は約0.99
            inter = Path(tmp) / "intersample.wav"
            write_wav(inter, [
                0.7 * _math.sqrt(2) * _math.sin(
                    2 * _math.pi * 12000 * i / 48000 + _math.pi / 4)
                for i in range(48000)])
            report = loudness_report(inter)
            self.assertAlmostEqual(report["sample_peak_dbfs"], -3.1,
                                   delta=0.15)
            self.assertAlmostEqual(report["true_peak_dbtp"], -0.09,
                                   delta=0.15)
            self.assertTrue(report["exceeds_minus1_dbtp"])
            self.assertLess(report["headroom_to_minus1_dbtp"], 0)
            # 静かな前半＋大きい後半: LRAが開く。1分未満は不安定明示
            two = Path(tmp) / "two_levels.wav"
            write_wav(two, [
                (0.01 if i < 4 * 48000 else 0.5)
                * _math.sin(2 * _math.pi * 1000 * i / 48000)
                for i in range(8 * 48000)])
            report2 = loudness_report(two)
            self.assertGreater(report2["lra_lu"], 3.0)
            self.assertFalse(report2["lra_stable"])
            self.assertIsNotNone(report2["peak_to_loudness_db"])


class ColorWashTransitionTests(unittest.TestCase):
    """color_wash正式型（2026-12-22）: 実績値既定のproduction転換。"""

    def test_endpoints_and_midpoint_tint(self):
        a = Image.new("RGBA", (200, 320), (40, 60, 100, 255))
        b = Image.new("RGBA", (200, 320), (20, 90, 70, 255))
        transition = {"type": "color_wash", "color": "#e96ea8"}
        self.assertEqual(
            transition_frame(a, b, 0, transition).getpixel((100, 160)),
            (40, 60, 100, 255))
        self.assertEqual(
            transition_frame(a, b, 1, transition).getpixel((100, 160)),
            (20, 90, 70, 255))
        # 中央（p=0.5）では前場面が色付け45%で染まっている。
        mid = transition_frame(a, b, 0.3, transition).getpixel((100, 160))
        expected = tuple(
            round(v * 0.55 + c * 0.45)
            for v, c in zip((40, 60, 100), (233, 110, 168)))
        for got, want in zip(mid[:3], expected):
            self.assertAlmostEqual(got, want, delta=2)
        # 後半の途中では次場面が現れつつ色付けが残る。
        late = transition_frame(a, b, 0.75, transition).getpixel((10, 160))
        self.assertNotEqual(late[:3], (20, 90, 70))
        self.assertGreater(late[0], 20)

    def test_validation_defaults_and_rejects(self):
        recipe = {
            "output": {"width": 320, "height": 568, "fps": 12},
            "segments": [
                {"type": "solid", "color": [40, 60, 100], "duration": 2.9,
                 "transition": {"type": "color_wash"}},
                {"type": "solid", "color": [20, 90, 70], "duration": 2.9},
            ],
        }
        validated = validate_recipe(recipe, base_dir=".")
        transition = validated["segments"][0]["transition"]
        self.assertEqual(transition["duration"], 1.1)
        self.assertEqual(transition["tint"], 0.45)
        self.assertEqual(transition["direction"], "from_left")
        for bad in ({"type": "color_wash", "tint": 1.5},
                    {"type": "color_wash", "direction": "diagonal"},
                    {"type": "color_wash", "color": "pinkish"}):
            recipe["segments"][0]["transition"] = bad
            with self.assertRaises(RecipeError):
                validate_recipe(recipe, base_dir=".")

    def test_example_recipe_and_sfx_defaults(self):
        from reelkit.production import (
            transition_pitch_glide, transition_sfx_cues,
            transition_sfx_defaults)
        path = (Path(__file__).resolve().parent.parent
                / "examples" / "recipe_color_wash.json")
        recipe = json.loads(path.read_text(encoding="utf-8"))
        validated = validate_recipe(recipe, base_dir=path.parent)
        cues = transition_sfx_cues(validated)
        self.assertEqual(len(cues), 2)
        self.assertEqual(cues[0]["transition_type"], "color_wash")
        self.assertEqual(cues[0]["axis"], "horizontal")
        self.assertNotIn("pitch_glide_semitones", cues[0])
        self.assertEqual(cues[1]["axis"], "vertical")
        self.assertEqual(cues[1]["pitch_glide_semitones"], 8.0)
        defaults = transition_sfx_defaults({"type": "color_wash"})
        self.assertLess(defaults["volume"], 0.22)
        self.assertEqual(transition_pitch_glide(
            {"type": "color_wash", "direction": "from_top"}), -8.0)


class RainbowLyricOverlayTests(unittest.TestCase):
    """rainbow_lyric正式型（2026-12-22）: productionオーバーレイ。"""

    def _recipe(self, overlay):
        return {"output": {"width": 720, "height": 1280, "fps": 30},
                "segments": [{"type": "solid", "color": [38, 52, 92],
                              "duration": 4.0, "overlays": [overlay]}]}

    def test_validation_defaults_and_rejects(self):
        validated = validate_recipe(self._recipe(
            {"type": "rainbow_lyric", "text": "静かな 夜が、 好きなの。"}),
            base_dir=".")
        overlay = validated["segments"][0]["overlays"][0]
        self.assertEqual(overlay["words"], ["静かな", "夜が、", "好きなの。"])
        self.assertEqual(overlay["word_interval"], 0.55)
        self.assertEqual(overlay["tilt"], -3.0)
        self.assertEqual(overlay["hue_period"], 4.0)
        for bad in ({"type": "rainbow_lyric"},
                    {"type": "rainbow_lyric", "words": []},
                    {"type": "rainbow_lyric", "words": ["a"],
                     "word_interval": 0},
                    {"type": "rainbow_lyric", "words": ["a"], "tilt": 40},
                    {"type": "rainbow_lyric", "words": ["a"],
                     "position": "middle"}):
            with self.assertRaises(RecipeError):
                validate_recipe(self._recipe(bad), base_dir=".")

    def test_words_accumulate_and_face_guard(self):
        from reelkit.production import (apply_overlay, rainbow_lyric_layout)
        overlay = {"type": "rainbow_lyric",
                   "words": ["静かな", "夜が、", "好きなの。"],
                   "start": 0.0, "duration": 3.0,
                   "face_box": [0.3, 0.35, 0.7, 0.62]}
        warnings = []
        bundle, layout = rainbow_lyric_layout((720, 1280), overlay,
                                              warnings)
        self.assertEqual(warnings, [])
        # 顔範囲（y 448〜794）と行が重ならない
        self.assertLess(layout["box"][3], 0.35 * 1280)
        base = Image.new("RGBA", (720, 1280), (38, 52, 92, 255))
        early = apply_overlay(base.copy(), overlay, 0.05, bundle)
        late = apply_overlay(base.copy(), overlay, 1.6, bundle)
        def changed(img):
            return sum(1 for px in img.getdata()
                       if px[:3] != (38, 52, 92))
        self.assertGreater(changed(early), 0)
        self.assertGreater(changed(late), changed(early))

    def test_example_recipe_validates(self):
        path = (Path(__file__).resolve().parent.parent
                / "examples" / "recipe_rainbow_lyric.json")
        recipe = json.loads(path.read_text(encoding="utf-8"))
        validated = validate_recipe(recipe, base_dir=path.parent)
        types = [o["type"] for seg in validated["segments"]
                 for o in seg.get("overlays", [])]
        self.assertEqual(types, ["rainbow_lyric", "rainbow_lyric"])

class CardSpinTransitionTests(unittest.TestCase):
    """spin_frame / stack_frames正式型（2026-12-22）: 写真カード転換。"""

    def test_endpoints_and_card_covers(self):
        a = Image.new("RGBA", (200, 320), (40, 60, 100, 255))
        b = Image.new("RGBA", (200, 320), (20, 90, 70, 255))
        for ttype in ("spin_frame", "stack_frames"):
            transition = {"type": ttype}
            self.assertEqual(
                transition_frame(a, b, 0, transition).getpixel((100, 160)),
                (40, 60, 100, 255))
            self.assertEqual(
                transition_frame(a, b, 1, transition).getpixel((100, 160)),
                (20, 90, 70, 255))
            # 中盤では背景色（spin白 / stack赤）が隅に見え、
            # 中央にはカード内の次場面が来ている。
            mid = transition_frame(a, b, 0.3, transition)
            corner = mid.getpixel((4, 4))[:3]
            expected_bg = (255, 255, 255) if ttype == "spin_frame" \
                else (252, 65, 64)
            for got, want in zip(corner, expected_bg):
                self.assertAlmostEqual(got, want, delta=3)
            self.assertEqual(mid.getpixel((100, 160))[:3], (20, 90, 70))

    def test_validation_defaults_and_rejects(self):
        recipe = {
            "output": {"width": 320, "height": 568, "fps": 12},
            "segments": [
                {"type": "solid", "color": [40, 60, 100], "duration": 2.6,
                 "transition": {"type": "spin_frame"}},
                {"type": "solid", "color": [20, 90, 70], "duration": 2.6,
                 "transition": {"type": "stack_frames"}},
                {"type": "solid", "color": [90, 40, 60], "duration": 2.6},
            ],
        }
        validated = validate_recipe(recipe, base_dir=".")
        spin = validated["segments"][0]["transition"]
        stack = validated["segments"][1]["transition"]
        self.assertEqual(spin["duration"], 1.0)
        self.assertEqual(spin["angle_start"], -28.0)
        self.assertEqual(spin["scale_start"], 0.55)
        self.assertEqual(stack["duration"], 0.9)
        self.assertEqual(stack["scale_start"], 0.12)
        for bad in ({"type": "spin_frame", "angle_start": 120},
                    {"type": "stack_frames", "scale_start": 0},
                    {"type": "spin_frame", "bg_color": "pinkish"},
                    {"type": "stack_frames", "frame_colors": []},
                    {"type": "stack_frames", "frame_colors": ["pinkish"]}):
            recipe["segments"][0]["transition"] = bad
            with self.assertRaises(RecipeError):
                validate_recipe(recipe, base_dir=".")

    def test_example_recipe_and_sfx_defaults(self):
        from reelkit.production import transition_sfx_cues
        path = (Path(__file__).resolve().parent.parent
                / "examples" / "recipe_spin_stack_frames.json")
        recipe = json.loads(path.read_text(encoding="utf-8"))
        validated = validate_recipe(recipe, base_dir=path.parent)
        cues = transition_sfx_cues(validated)
        self.assertEqual(len(cues), 2)
        self.assertEqual(cues[0]["transition_type"], "spin_frame")
        self.assertEqual(cues[1]["transition_type"], "stack_frames")
        for cue in cues:
            self.assertEqual(cue["axis"], "rotation")
            self.assertEqual(cue["angle_start"], -28.0)
            self.assertNotIn("pitch_glide_semitones", cue)
            # ピークは着地寄り（転換の後半）。
            self.assertGreater(cue["peak_ratio"], 0.5)


class HatchFrameSweepTests(unittest.TestCase):
    """hatch_frame / hatch_sweep正式型（2026-12-22）: 斜線枠と斜線帯転換。"""

    def _recipe(self, overlay=None, transition=None):
        segment = {"type": "solid", "color": [38, 52, 92],
                   "duration": 3.4}
        if overlay is not None:
            segment["overlays"] = [overlay]
        if transition is not None:
            segment["transition"] = transition
        return {"output": {"width": 720, "height": 1280, "fps": 30},
                "segments": [segment,
                             {"type": "solid", "color": [24, 68, 64],
                              "duration": 3.4}]}

    def test_hatch_frame_antiphase_and_face_guard(self):
        import numpy as np
        from reelkit.production import (apply_overlay, hatch_frame_layer,
                                       hatch_frame_layout)
        overlay = {"type": "hatch_frame", "text": "新作、きたよ",
                   "start": 0.0, "duration": 3.0,
                   "face_box": [0.3, 0.2, 0.7, 0.45]}
        warnings = []
        bundle, layout = hatch_frame_layout((720, 1280), overlay,
                                            warnings)
        self.assertEqual(warnings, [])
        self.assertTrue(layout["text_visible"])
        # 文言は顔範囲（y 256〜576）の下に置かれる
        self.assertGreater(layout["text"][1], 0.45 * 1280)
        line_mask = bundle["line_mask"]
        text_mask = bundle["text_mask"] > 0.9
        # 前半周期: 枠は白、文言は黄（逆相）。後半: 枠は黄、文言は白。
        early = np.asarray(hatch_frame_layer(
            (720, 1280), overlay, bundle, 0.25))
        late = np.asarray(hatch_frame_layer(
            (720, 1280), overlay, bundle, 0.65))
        self.assertEqual(
            tuple(early[line_mask][:, :3].mean(axis=0).round()),
            (255.0, 255.0, 255.0))
        self.assertEqual(
            tuple(early[text_mask][:, :3].mean(axis=0).round()),
            (253.0, 214.0, 16.0))
        self.assertEqual(
            tuple(late[line_mask][:, :3].mean(axis=0).round()),
            (253.0, 214.0, 16.0))
        self.assertEqual(
            tuple(late[text_mask][:, :3].mean(axis=0).round()),
            (255.0, 255.0, 255.0))
        # flash=false は枠が白のまま、文言は黄で固定。
        still = np.asarray(hatch_frame_layer(
            (720, 1280), dict(overlay, flash=False), bundle, 0.65))
        self.assertEqual(
            tuple(still[line_mask][:, :3].mean(axis=0).round()),
            (255.0, 255.0, 255.0))
        base = Image.new("RGBA", (720, 1280), (38, 52, 92, 255))
        drawn = apply_overlay(base.copy(), overlay, 0.25, bundle)
        self.assertNotEqual(drawn.getpixel((5, 5))[:3], (38, 52, 92))

    def test_hatch_frame_text_dropped_when_no_safe_spot(self):
        from reelkit.production import hatch_frame_layout
        # 顔が安全ゾーン全体を覆う場合は文言なし＋警告（枠だけ）。
        overlay = {"type": "hatch_frame", "text": "新作、きたよ",
                   "face_box": [0.05, 0.05, 0.95, 0.95]}
        warnings = []
        _bundle, layout = hatch_frame_layout((720, 1280), overlay,
                                             warnings)
        self.assertFalse(layout["text_visible"])
        self.assertTrue(any("文言なし" in w for w in warnings))
        # 文言なし指定は枠だけでも警告なし。
        warnings = []
        _bundle, layout = hatch_frame_layout(
            (720, 1280), {"type": "hatch_frame"}, warnings)
        self.assertEqual(warnings, [])
        self.assertFalse(layout["text_visible"])

    def test_hatch_sweep_endpoints_and_band_switch(self):
        a = Image.new("RGBA", (200, 320), (40, 60, 100, 255))
        b = Image.new("RGBA", (200, 320), (20, 90, 70, 255))
        transition = {"type": "hatch_sweep"}
        self.assertEqual(
            transition_frame(a, b, 0, transition).getpixel((100, 160)),
            (40, 60, 100, 255))
        self.assertEqual(
            transition_frame(a, b, 1, transition).getpixel((100, 160)),
            (20, 90, 70, 255))
        # 中盤では左上が次場面、右下が前場面（帯の下で切替）。
        mid = transition_frame(a, b, 0.5, transition)
        self.assertEqual(mid.getpixel((10, 10))[:3], (20, 90, 70))
        self.assertEqual(mid.getpixel((190, 310))[:3], (40, 60, 100))
        # 帯の中には白半透明の斜線が乗る（前場面より明るい画素）。
        band = transition_frame(a, b, 0.75, transition)
        self.assertGreater(band.getpixel((190, 310))[0], 100)

    def test_validation_defaults_and_rejects(self):
        validated = validate_recipe(self._recipe(
            overlay={"type": "hatch_frame", "text": "新作"},
            transition={"type": "hatch_sweep"}), base_dir=".")
        overlay = validated["segments"][0]["overlays"][0]
        self.assertEqual(overlay["period"], 1.0)
        self.assertAlmostEqual(overlay["inset_x"], 63 / 720)
        transition = validated["segments"][0]["transition"]
        self.assertEqual(transition["duration"], 1.2)
        self.assertAlmostEqual(transition["line_alpha"], 160 / 255)
        self.assertEqual(transition["band_width"], 0.6)
        for bad in ({"type": "hatch_frame", "period": 0},
                    {"type": "hatch_frame", "flash": "yes"},
                    {"type": "hatch_frame", "position": "middle"},
                    {"type": "hatch_frame", "inset_x": 0.5},
                    {"type": "hatch_frame", "line_width": 50},
                    {"type": "hatch_frame", "color": "yellowish"}):
            with self.assertRaises(RecipeError):
                validate_recipe(self._recipe(overlay=bad), base_dir=".")
        for bad in ({"type": "hatch_sweep", "line_alpha": 1.5},
                    {"type": "hatch_sweep", "band_width": 0},
                    {"type": "hatch_sweep", "color": "whitish"}):
            with self.assertRaises(RecipeError):
                validate_recipe(self._recipe(transition=bad),
                                base_dir=".")

    def test_example_recipe_and_sfx_defaults(self):
        from reelkit.production import (transition_pitch_glide,
                                       transition_sfx_cues,
                                       transition_sfx_defaults)
        path = (Path(__file__).resolve().parent.parent
                / "examples" / "recipe_hatch.json")
        recipe = json.loads(path.read_text(encoding="utf-8"))
        validated = validate_recipe(recipe, base_dir=path.parent)
        types = [o["type"] for seg in validated["segments"]
                 for o in seg.get("overlays", [])]
        self.assertEqual(types, ["hatch_frame", "hatch_frame",
                                 "box_caption"])
        cues = transition_sfx_cues(validated)
        self.assertEqual(len(cues), 2)
        for cue in cues:
            self.assertEqual(cue["transition_type"], "hatch_sweep")
            self.assertEqual(cue["axis"], "diagonal")
            self.assertEqual(cue["direction"],
                             "top_left_to_bottom_right")
            # 左上→右下の縦成分ぶん、下降グライドは縦転換の半分。
            self.assertEqual(cue["pitch_glide_semitones"], -4.0)
        defaults = transition_sfx_defaults({"type": "hatch_sweep"})
        self.assertLess(defaults["volume"], 0.22)
        self.assertEqual(transition_pitch_glide(
            {"type": "hatch_sweep"}), -4.0)

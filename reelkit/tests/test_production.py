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

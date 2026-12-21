import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from reelkit.motion_graphics import (
    THEMES, bounce_lines, cue_sheet, get_theme, logo_gather,
    motion_graphics_reel, word_switch_icon, _block_center_y,
)
from reelkit.face_guard import overlaps_face

SMALL = (360, 640)


def probe(path):
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,width,height", "-show_entries",
         "format=duration", "-of", "json", path], text=True)
    return json.loads(out)


class MotionGraphicsTest(unittest.TestCase):
    def test_themes(self):
        self.assertIn("kinari_navy_orange", THEMES)
        self.assertEqual(get_theme(None)["bg"], (247, 243, 233, 255))
        custom = get_theme({"accent": (1, 2, 3, 255)})
        self.assertEqual(custom["accent"], (1, 2, 3, 255))
        with self.assertRaises(ValueError):
            get_theme("no_such_theme")

    def test_cue_sheet_monotonic_and_inside(self):
        cues = cue_sheet((4.0, 4.0, 4.0), n_lines=2, n_words=3)
        ats = [c["at"] for c in cues]
        self.assertEqual(ats, sorted(ats))
        self.assertTrue(all(0 < a < 12.0 for a in ats))
        self.assertEqual(cues[-1]["what"], "logo_settle")

    def test_face_guard_block_moves_out_of_face(self):
        # 顔が中央にある場合、文字ブロックは安全ゾーンへ移り重ならない
        face = (0.3, 0.35, 0.7, 0.55)
        cy, scale = _block_center_y(face, (720, 1280), block_h=300)
        rect = (720 * 0.06, cy - 150 * scale, 720 * 0.94, cy + 150 * scale)
        self.assertFalse(overlaps_face(rect, face, (720, 1280)))

    def test_render_reel_has_audio_track(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "reel.mp4")
            cues = os.path.join(tmp, "cues.json")
            motion_graphics_reel(
                out, scene_durations=(1.2, 1.2, 1.2), fps=10, size=SMALL,
                cue_sheet_path=cues)
            info = probe(out)
            kinds = [s["codec_type"] for s in info["streams"]]
            self.assertIn("video", kinds)
            self.assertIn("audio", kinds)  # 明示的な音声トラック
            self.assertAlmostEqual(float(info["format"]["duration"]), 3.6,
                                   delta=0.3)
            with open(cues, encoding="utf-8") as f:
                self.assertTrue(json.load(f)["cues"])

    def test_silent_still_has_audio_track(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "silent.mp4")
            bounce_lines(out, duration=0.8, fps=10, size=SMALL, sfx=None)
            kinds = [s["codec_type"] for s in probe(out)["streams"]]
            self.assertIn("audio", kinds)

    def test_single_patterns_render(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name, fn in [("w", word_switch_icon), ("l", logo_gather)]:
                out = os.path.join(tmp, f"{name}.mp4")
                fn(out, duration=0.9, fps=10, size=SMALL, font=2)
                self.assertTrue(os.path.getsize(out) > 0)


if __name__ == "__main__":
    unittest.main()


class KnowhowTest(unittest.TestCase):
    """2026-12-21 ウェブ収集分の取り込みテスト。"""

    def test_easing_registry(self):
        from reelkit.core import EASINGS, cubic_bezier, get_easing
        for name, fn in EASINGS.items():
            self.assertAlmostEqual(fn(0), 0.0, delta=0.01, msg=name)
            self.assertAlmostEqual(fn(1), 1.0, delta=0.01, msg=name)
        # 登場は前半で大きく進み、退出は前半ゆっくり
        self.assertGreater(get_easing("enter")(0.5), 0.8)
        self.assertLess(get_easing("exit")(0.5), 0.2)
        # cubic-bezier 数値指定（Material standard）
        self.assertAlmostEqual(cubic_bezier(0.2, 0, 0, 1)(1), 1.0)
        self.assertAlmostEqual(get_easing((0.2, 0, 0, 1))(0), 0.0)
        with self.assertRaises(ValueError):
            get_easing("no_such_easing")

    def test_safe_zone_and_helpers(self):
        from reelkit.motion_graphics import (
            beat_grid, contrast_ratio, platform_safe_zone,
            reading_hold_seconds, rect_in_safe_zone, stagger_delay)
        z = platform_safe_zone((720, 1280), "reels")
        self.assertAlmostEqual(z[1], 1280 * 0.14)
        self.assertAlmostEqual(z[3], 1280 * 0.65)
        self.assertTrue(rect_in_safe_zone((100, 300, 620, 700),
                                          (720, 1280)))
        self.assertFalse(rect_in_safe_zone((100, 300, 620, 1100),
                                           (720, 1280)))
        # stagger は全体0.8秒で頭打ち
        self.assertLessEqual(stagger_delay(19, 20, step=0.12), 0.8)
        self.assertEqual(stagger_delay(0, 5), 0.0)
        self.assertGreaterEqual(reading_hold_seconds("短い"), 1.2)
        self.assertGreater(reading_hold_seconds("あ" * 30), 3.0)
        beats = beat_grid(120, 2.0)
        self.assertEqual(beats, [0.0, 0.5, 1.0, 1.5, 2.0])
        self.assertGreater(contrast_ratio((0, 0, 0), (255, 255, 255)), 20)
        self.assertAlmostEqual(contrast_ratio((10, 10, 10), (10, 10, 10)), 1.0)

    def test_new_patterns_render(self):
        from reelkit.motion_graphics import (
            count_up, hook_title, mask_rise_lines, tracking_in)
        with tempfile.TemporaryDirectory() as tmp:
            cases = [
                ("mask", lambda out: mask_rise_lines(
                    out, duration=0.9, fps=10, size=SMALL)),
                ("track", lambda out: tracking_in(
                    out, duration=0.9, fps=10, size=SMALL)),
                ("count", lambda out: count_up(
                    out, end_value=218, suffix="セル", label="マスター",
                    duration=0.9, fps=10, size=SMALL)),
                ("hook", lambda out: hook_title(
                    out, duration=0.9, fps=10, size=SMALL)),
            ]
            for name, fn in cases:
                out = os.path.join(tmp, f"{name}.mp4")
                fn(out)
                kinds = [s["codec_type"]
                         for s in probe(out)["streams"]]
                self.assertIn("video", kinds, name)
                self.assertIn("audio", kinds, name)  # 無音でも音声トラック


class KnowhowSecondTest(unittest.TestCase):
    """2026-12-21 第2弾（キャプション強調・退出標準化）のテスト。"""

    def test_caption_tokens_and_emphasis(self):
        from reelkit.motion_graphics import (
            caption_emphasis_check, caption_tokens_from_narration_scene,
            normalize_caption_tokens, split_caption_tokens)
        toks = split_caption_tokens(
            "顔系列マスターは218セルまで増えました。",
            keywords=["218セル"])
        self.assertEqual([t["text"] for t in toks if t["keyword"]],
                         ["218セル"])
        self.assertEqual("".join(t["text"] for t in toks),
                         "顔系列マスターは218セルまで増えました。")
        norm = normalize_caption_tokens(toks, start=0.2,
                                        speech_duration=2.4)
        ats = [t["at"] for t in norm]
        self.assertEqual(ats, sorted(ats))
        self.assertLessEqual(norm[-1]["at"] + norm[-1]["dur"], 2.61)
        # 明示した at は上書きしない（単語タイミングが取れた場合）
        explicit = normalize_caption_tokens(
            [{"text": "あ", "at": 1.0, "dur": 0.3}], speech_duration=2.0)
        self.assertEqual(explicit[0]["at"], 1.0)
        self.assertEqual(caption_emphasis_check(toks), [])
        many = [{"text": "あ", "keyword": True}] * 3
        self.assertTrue(caption_emphasis_check(many))
        self.assertTrue(caption_emphasis_check([{"text": "あ"}]))
        scene = {"text": "まだ知らない私に、会いに来て。",
                 "speech_start": 5.2, "speech_duration": 1.8,
                 "scene_start": 5.0}
        from_scene = caption_tokens_from_narration_scene(
            scene, keywords=["私"])
        self.assertLess(from_scene[0]["at"], 0.2)  # 1フレーム先行
        self.assertTrue(any(t["keyword"] for t in from_scene))

    def test_exit_helpers(self):
        from reelkit.motion_graphics import (
            EXIT_STYLES, exit_duration, exit_transform)
        self.assertAlmostEqual(exit_duration(0.5), 0.35)
        self.assertLess(exit_duration(0.5), 0.5)  # 退出は登場より速い
        self.assertEqual(exit_duration(2.0), 0.45)  # 上限で頭打ち
        with self.assertRaises(ValueError):
            exit_duration(0.5, ratio=0.2)
        for style in EXIT_STYLES:
            start = exit_transform(style, 0)
            end = exit_transform(style, 1)
            self.assertEqual(start["alpha"], 1.0, style)
            self.assertEqual(end["alpha"], 0.0, style)
        self.assertLess(exit_transform("rise_out", 1)["dy"], 0)
        self.assertLess(exit_transform("slide_left", 1)["dx"], 0)
        self.assertGreater(exit_transform("zoom_through", 1)["scale"], 1)
        with self.assertRaises(ValueError):
            exit_transform("no_such_exit", 0.5)

    def test_second_patterns_render(self):
        from reelkit.motion_graphics import (
            bounce_lines, exit_lines, keyword_caption, mask_rise_lines,
            scene_handoff)
        with tempfile.TemporaryDirectory() as tmp:
            cases = [
                ("caption", lambda out: keyword_caption(
                    out, text="顔系列マスターは218セルまで増えました。",
                    keywords=["218セル"], duration=1.6, fps=10,
                    size=SMALL)),
                ("caption_pop", lambda out: keyword_caption(
                    out, text="まだ知らない私に、会いに来て。",
                    keywords=["私"], style="pop", duration=1.6, fps=10,
                    size=SMALL, exit_style="rise_out")),
                ("exit", lambda out: exit_lines(
                    out, duration=1.4, exit_at=0.8, fps=10, size=SMALL)),
                ("handoff", lambda out: scene_handoff(
                    out, duration=2.0, switch_at=0.8, fps=10, size=SMALL)),
                ("bounce_exit", lambda out: bounce_lines(
                    out, duration=1.6, fps=10, size=SMALL,
                    exit_style="slide_left")),
                ("mask_exit", lambda out: mask_rise_lines(
                    out, duration=1.6, fps=10, size=SMALL,
                    exit_style="mask_sink")),
            ]
            for name, fn in cases:
                out = os.path.join(tmp, f"{name}.mp4")
                fn(out)
                kinds = [s["codec_type"]
                         for s in probe(out)["streams"]]
                self.assertIn("video", kinds, name)
                self.assertIn("audio", kinds, name)  # 無音でも音声トラック


class KnowhowThirdTest(unittest.TestCase):
    """2026-12-21 第3弾（シーン尺自動配分・安全ゾーン配置）のテスト。"""

    def test_plan_scene_timing(self):
        from reelkit.motion_graphics import plan_scene_timing
        plan = plan_scene_timing(
            ["まだ知らない私に、", "会いに来て。"], entrance=0.5,
            exit_style="rise_out", stagger_total=0.45)
        # 登場・退出は読書時間（静止）に含めない
        self.assertAlmostEqual(plan["settle_at"], 0.95)
        self.assertAlmostEqual(plan["hold"], plan["reading_hold"])
        self.assertLessEqual(plan["exit_duration"], plan["entrance"])
        self.assertAlmostEqual(
            plan["duration"],
            plan["entrance_total"] + plan["hold"] + plan["exit_duration"])
        self.assertEqual(plan["warnings"], [])
        # 登場は0.25〜0.5秒の目安に収める
        clamped = plan_scene_timing("短い", entrance=0.9)
        self.assertEqual(clamped["entrance"], 0.5)
        self.assertTrue(clamped["warnings"])
        # 尺固定で静止が足りなければ警告（尺は変えない）
        tight = plan_scene_timing("あ" * 30, duration=1.5,
                                  exit_style="fade")
        self.assertEqual(tight["duration"], 1.5)
        self.assertTrue(any("読書目安" in w for w in tight["warnings"]))
        # 発話尺からは前0.2・後0.35パッドでシーン尺を作る
        narrated = plan_scene_timing("まだ知らない私に、会いに来て。",
                                     speech_duration=1.8,
                                     exit_style="fade")
        self.assertAlmostEqual(narrated["duration"], 2.35)
        with self.assertRaises(ValueError):
            plan_scene_timing("短い", duration=0.3, exit_style="fade")

    def test_caption_safe_placement(self):
        from reelkit.face_guard import overlaps_face
        from reelkit.motion_graphics import (
            caption_safe_placement, platform_safe_zone, rect_in_safe_zone)
        x, y, rect = caption_safe_placement((720, 1280), 560, 140)
        self.assertTrue(rect_in_safe_zone(rect, (720, 1280)))
        zone = platform_safe_zone((720, 1280))
        self.assertLessEqual(rect[3], zone[3])
        # 顔がある場合は安全ゾーンと顔ガードを両方満たす
        face = (0.3, 0.45, 0.7, 0.75)
        _x, _y, rect2 = caption_safe_placement(
            (720, 1280), 560, 140, face_box=face)
        self.assertTrue(rect_in_safe_zone(rect2, (720, 1280)))
        self.assertFalse(overlaps_face(rect2, face, (720, 1280)))
        with self.assertRaises(ValueError):
            caption_safe_placement((720, 1280), 560, 900)

    def test_box_caption_safe_and_auto_timing(self):
        from reelkit.production import box_caption_layer, validate_recipe
        recipe = validate_recipe({"segments": [{
            "type": "solid", "color": "#16213e", "duration": 4.0,
            "overlays": [{"type": "box_caption",
                          "text": "顔系列マスターは218セルまで増えました。",
                          "start": 0.2, "timing": "auto",
                          "face_box": [0.3, 0.1, 0.7, 0.4]}]}]})
        overlay = recipe["segments"][0]["overlays"][0]
        self.assertIn("_timing", overlay)
        self.assertAlmostEqual(overlay["duration"],
                               overlay["_timing"]["duration"])
        warnings = []
        layer = box_caption_layer((720, 1280), overlay, warnings)
        bbox = layer.getbbox()
        self.assertEqual(warnings, [])
        # 安全ゾーン内（上14%・下35%・左右6%を空ける）
        self.assertGreaterEqual(bbox[0], 720 * 0.06 - 1)
        self.assertGreaterEqual(bbox[1], 1280 * 0.14 - 1)
        self.assertLessEqual(bbox[2], 720 * 0.94 + 1)
        self.assertLessEqual(bbox[3], 1280 * 0.65 + 1)

    def test_auto_duration_patterns_render(self):
        from reelkit.motion_graphics import (
            bounce_lines, exit_lines, hook_title, mask_rise_lines,
            scene_handoff)
        with tempfile.TemporaryDirectory() as tmp:
            cases = [
                ("bounce_auto", lambda out: bounce_lines(
                    out, fps=10, size=SMALL, exit_style="rise_out")),
                ("mask_auto", lambda out: mask_rise_lines(
                    out, fps=10, size=SMALL)),
                ("hook_auto", lambda out: hook_title(
                    out, fps=10, size=SMALL)),
                ("exit_auto", lambda out: exit_lines(
                    out, fps=10, size=SMALL)),
                ("handoff_auto", lambda out: scene_handoff(
                    out, fps=10, size=SMALL)),
            ]
            for name, fn in cases:
                out = os.path.join(tmp, f"{name}.mp4")
                fn(out)
                kinds = [s["codec_type"] for s in probe(out)["streams"]]
                self.assertIn("video", kinds, name)
                self.assertIn("audio", kinds, name)


class KnowhowFourthTest(unittest.TestCase):
    """2026-12-21 第4弾（注釈・写真・ループ・表紙・音）のテスト。"""

    def test_photo_and_loop_helpers(self):
        from reelkit.motion_graphics import (
            drift_direction, loop_phase, photo_drift_plan, seam_difference)
        plan = photo_drift_plan((2160, 3840), (720, 1280), zoom=1.12)
        self.assertEqual(plan["warnings"], [])
        self.assertTrue(photo_drift_plan((720, 1280), (720, 1280),
                                         zoom=1.12)["warnings"])
        dirs = [drift_direction(i) for i in range(4)]
        self.assertEqual(len(set(dirs)), 4)  # 同じ動きを繰り返さない
        self.assertEqual(loop_phase(0, 4.0), 0.0)
        self.assertAlmostEqual(loop_phase(3.9, 4.0), 0.975)
        self.assertEqual(loop_phase(4.0, 4.0), 0.0)
        from PIL import Image
        a = Image.new("RGB", (8, 8), (10, 10, 10))
        self.assertEqual(seam_difference(a, a.copy()), 0.0)
        with self.assertRaises(ValueError):
            seam_difference(a, Image.new("RGB", (4, 4)))

    def test_cover_and_audio_helpers(self):
        from reelkit.motion_graphics import (
            bgm_ducking_expression, cover_text_check, ducking_gain,
            mix_levels, silence_before_payoff)
        self.assertEqual(cover_text_check(["顔が、", "別人みたい。"]), [])
        self.assertTrue(cover_text_check(["あ", "い", "う"]))
        self.assertTrue(cover_text_check(["あ" * 20]))
        self.assertAlmostEqual(ducking_gain(0), 1.0)
        self.assertLess(ducking_gain(15), 0.2)
        with self.assertRaises(ValueError):
            ducking_gain(30)
        cues = [{"at": 1.0, "kind": "pop"}, {"at": 1.8, "kind": "whoosh"},
                {"at": 2.0, "kind": "impact"}]
        kept = silence_before_payoff(cues, payoff_at=2.0, gap=0.35)
        self.assertEqual([c["kind"] for c in kept], ["pop", "impact"])
        expr = bgm_ducking_expression(0.35, [(0.2, 2.4)], duck_db=15)
        self.assertIn("between(t,0.2,2.4)", expr)
        self.assertEqual(mix_levels()["integrated_lufs"], -14.0)

    def test_fourth_patterns_render(self):
        from reelkit.motion_graphics import (
            annotation_marks, cover_frame, photo_drift, seamless_loop)
        with tempfile.TemporaryDirectory() as tmp:
            cases = [
                ("mark_under", lambda out: annotation_marks(
                    out, duration=1.6, fps=10, size=SMALL)),
                ("mark_circle", lambda out: annotation_marks(
                    out, mark="circle", duration=1.6, fps=10, size=SMALL)),
                ("mark_arrow", lambda out: annotation_marks(
                    out, mark="arrow", duration=1.6, fps=10, size=SMALL)),
                ("mark_check", lambda out: annotation_marks(
                    out, mark="check", duration=1.6, fps=10, size=SMALL)),
                ("drift", lambda out: photo_drift(
                    out, duration=1.6, fps=10, size=SMALL,
                    lines=("まだ知らない私に、", "会いに来て。"))),
                ("drift_pad", lambda out: photo_drift(
                    out, duration=1.2, fps=10, size=SMALL,
                    direction="pan_right", fit="blur_pad")),
                ("loop_orbit", lambda out: seamless_loop(
                    out, duration=2.0, fps=10, size=SMALL)),
                ("loop_wrap", lambda out: seamless_loop(
                    out, duration=2.0, fps=10, size=SMALL, style="wrap")),
                ("loop_morph", lambda out: seamless_loop(
                    out, duration=2.0, fps=10, size=SMALL, style="morph")),
            ]
            for name, fn in cases:
                out = os.path.join(tmp, f"{name}.mp4")
                fn(out)
                kinds = [s["codec_type"] for s in probe(out)["streams"]]
                self.assertIn("video", kinds, name)
                self.assertIn("audio", kinds, name)  # 無音でも音声トラック
            cover = os.path.join(tmp, "cover.png")
            cover_frame(cover, size=SMALL, sub_text="ちなみに、全部AIです。")
            self.assertTrue(os.path.getsize(cover) > 0)
            with self.assertRaises(ValueError):
                annotation_marks(os.path.join(tmp, "x.mp4"), mark="nope",
                                 duration=0.5, fps=10, size=SMALL)
            with self.assertRaises(ValueError):
                photo_drift(os.path.join(tmp, "y.mp4"), zoom=1.5,
                            duration=0.5, fps=10, size=SMALL)


class FifthBatchTest(unittest.TestCase):
    """第5弾: 注釈オーバーレイ共通化とループするエンドページ。"""

    def test_annotation_overlay_layer_and_timing(self):
        from reelkit.motion_graphics import (
            annotation_overlay_layer, annotation_timing_check)
        for mark in ("underline", "circle", "arrow", "check"):
            layer = annotation_overlay_layer(
                SMALL, [0.2, 0.4, 0.8, 0.5], mark=mark, progress=1.0)
            self.assertIsNotNone(layer.getbbox(), mark)
            empty = annotation_overlay_layer(
                SMALL, [0.2, 0.4, 0.8, 0.5], mark=mark, progress=0.0)
            self.assertIsNone(empty.getbbox(), mark)
        with self.assertRaises(ValueError):
            annotation_overlay_layer(SMALL, [0.8, 0.4, 0.2, 0.5])
        good = [{"start": 0.5, "draw_duration": 0.45, "duration": 1.3}]
        self.assertEqual(annotation_timing_check(good, 30), [])
        many = [{"start": i * 2.0, "draw_duration": 0.45,
                 "duration": 1.3} for i in range(6)]
        self.assertTrue(annotation_timing_check(many, 30))

    def test_looping_end_page_render(self):
        from reelkit.motion_graphics import looping_end_page
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "end.mp4")
            looping_end_page(out, duration=2.0, fps=10, size=SMALL)
            kinds = [s["codec_type"] for s in probe(out)["streams"]]
            self.assertIn("video", kinds)
            self.assertIn("audio", kinds)  # 無音でも音声トラック


class SeventhBatchTest(unittest.TestCase):
    """第7弾: lower_third（名前・出典の札）。"""

    def test_lower_third_check_and_render(self):
        from reelkit.motion_graphics import lower_third, lower_third_check
        self.assertEqual(
            lower_third_check("ノキア・リー", "AIキャラクター", 3.0), [])
        self.assertTrue(lower_third_check("", "x" * 29, 1.0))
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "lower.mp4")
            lower_third(out, duration=2.0, fps=10, size=SMALL)
            kinds = [s["codec_type"] for s in probe(out)["streams"]]
            self.assertIn("video", kinds)
            self.assertIn("audio", kinds)


class EighthBatchTest(unittest.TestCase):
    """第8弾: chapter_title、キーワード効果音キュー。"""

    def test_keyword_sfx_cues_and_plan_check(self):
        from reelkit.motion_graphics import (
            keyword_sfx_cues, normalize_caption_tokens, sfx_plan_check)
        tokens = normalize_caption_tokens(
            ["顔は", "218セル", "まで", "増えた"],
            start=0.2, speech_duration=2.0, keywords=["218セル"])
        cues = keyword_sfx_cues(tokens, offset=3.0)
        self.assertEqual(len(cues), 1)
        self.assertEqual(cues[0]["text"], "218セル")
        self.assertLess(cues[0]["at"], 3.0 + tokens[1]["at"])  # 先行
        self.assertEqual(sfx_plan_check(cues, total_duration=10), [])
        loud = [{"at": 1.0, "kind": "pop", "volume": 0.8},
                {"at": 1.1, "kind": "pop", "volume": 0.8}]
        self.assertTrue(sfx_plan_check(loud, total_duration=10))
        many = [{"at": i * 1.0, "kind": "pop", "volume": 0.16}
                for i in range(9)]
        self.assertTrue(sfx_plan_check(many, total_duration=10))

    def test_chapter_title_check_and_render(self):
        from reelkit.motion_graphics import chapter_title, chapter_title_check
        self.assertEqual(chapter_title_check("顔を直す", "", 2.4), [])
        self.assertTrue(chapter_title_check("", "x" * 29, 0.8))
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "chapter.mp4")
            chapter_title(out, duration=2.0, fps=10, size=SMALL)
            kinds = [s["codec_type"] for s in probe(out)["streams"]]
            self.assertIn("video", kinds)
            self.assertIn("audio", kinds)

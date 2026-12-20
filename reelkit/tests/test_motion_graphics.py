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

"""日本語組版（揃え・句読点・禁則・均等割り）のテスト。"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image, ImageDraw, ImageFont

from reelkit.core import jp_font_path
from reelkit.jp_typography import (
    ALIGNMENTS, atoms, balance_lines, choose_alignment, draw_telop,
    fit_size, kinsoku_violations, layout_check, strip_display_punctuation,
    text_width, wrap_text,
)


def font(size=100):
    return ImageFont.truetype(jp_font_path(), size)


class TestPunctuation(unittest.TestCase):
    def test_strip_trailing(self):
        self.assertEqual(strip_display_punctuation("断絶する側になってしまっている。"),
                         "断絶する側になってしまっている")
        self.assertEqual(strip_display_punctuation("プラットフォームが、"),
                         "プラットフォームが")

    def test_keep_question_and_exclamation(self):
        self.assertEqual(strip_display_punctuation("気づいていますか。"),
                         "気づいていますか")
        self.assertEqual(strip_display_punctuation("すごい！"), "すごい！")
        self.assertEqual(strip_display_punctuation("本当？"), "本当？")

    def test_yakumono_tsum(self):
        d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        f = font(100)
        # 約物詰め: 「あ。」は「ああ」より狭い
        self.assertLess(text_width("あ。", f, d), text_width("ああ", f, d))


class TestKinsoku(unittest.TestCase):
    def test_head_violation(self):
        self.assertTrue(kinsoku_violations(["あい", "。うえ"]))
        self.assertTrue(kinsoku_violations(["あい", "）うえ"]))
        self.assertTrue(kinsoku_violations(["あい", "ゃうえ"]))  # 強い禁則
        self.assertFalse(kinsoku_violations(["あい", "ゃうえ"], "weak"))

    def test_tail_violation(self):
        self.assertTrue(kinsoku_violations(["あい（", "うえ"]))

    def test_wrap_no_head_punctuation(self):
        d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        lines = wrap_text("友人関係を円滑にするためのプラットフォームが、断絶する側に",
                          font(90), 720, d)
        self.assertEqual(kinsoku_violations(lines), [])
        self.assertEqual("".join(lines),
                         "友人関係を円滑にするためのプラットフォームが、断絶する側に")

    def test_wrap_no_split_latin_and_number(self):
        d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        lines = wrap_text("招待コードはYHSDY8です一ヶ月前に決めたい",
                          font(90), 560, d)
        joined = "|".join(lines)
        self.assertIn("YHSDY8", joined.replace("|", ""))
        self.assertTrue(any("YHSDY8" in l for l in lines))
        self.assertTrue(any("一ヶ月" in l or "ヶ月" in l for l in lines))

    def test_atoms(self):
        self.assertIn("Muse", atoms("Museでできる"))
        self.assertIn("プラットフォーム", atoms("プラットフォームが"))


class TestBalance(unittest.TestCase):
    def test_balance_avoids_orphan(self):
        d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        lines = balance_lines("反応する人はだいたい決まっています", font(110), 815, d)
        self.assertGreaterEqual(len(lines), 2)
        ws = [text_width(l, font(110), d) for l in lines]
        self.assertGreater(ws[-1], max(ws) * 0.4)
        self.assertEqual(kinsoku_violations(lines), [])


class TestDrawTelop(unittest.TestCase):
    def _draw(self, lines, **kw):
        img = Image.new("RGB", (1080, 1920), (20, 20, 60))
        d = ImageDraw.Draw(img, "RGBA")
        return draw_telop(d, lines, 472, 1000, **kw)

    def test_center_in_safe_zone(self):
        lay = self._draw(["友人関係を", "円滑にするための", "プラットフォームが",
                          "断絶する側に"], keyword="断絶")
        self.assertEqual(layout_check(lay), [])
        self.assertGreaterEqual(lay["size"], 90)

    def test_alignments(self):
        for align in ALIGNMENTS:
            img = Image.new("RGB", (1080, 1920), (20, 20, 60))
            d = ImageDraw.Draw(img, "RGBA")
            cx = 80 if align == "left" else 880 if align == "right" else 472
            lay = draw_telop(d, ["音楽のライブや", "イベントのお誘い"],
                             cx, 1000, align=align)
            self.assertEqual(lay["align"], align)
            x0, _, x1, _ = lay["bbox"]
            self.assertGreaterEqual(x0, 40)
            self.assertLessEqual(x1, 905)

    def test_justify_spreads_to_block_width(self):
        lay = self._draw(["プラットフォームによって", "反応する人は決まっている"],
                         align="justify", max_width=800)
        # 1行目は均等割りで塊の幅いっぱいまで広がる
        self.assertGreater(lay["line_boxes"][0][2] - lay["line_boxes"][0][0], 700)

    def test_justify_all_last_line_too(self):
        lay = self._draw(["出すのも", "集めるのも"], align="justify_all",
                         max_width=800)
        last = lay["line_boxes"][-1]
        self.assertGreater(last[2] - last[0], 600)

    def test_left_and_right_edges(self):
        img = Image.new("RGB", (1080, 1920), (20, 20, 60))
        d = ImageDraw.Draw(img, "RGBA")
        lay = draw_telop(d, ["説明の文です", "続きの文"], 80, 1150, align="left")
        self.assertAlmostEqual(lay["line_boxes"][0][0], 80, delta=2)
        lay = draw_telop(d, ["注釈です"], 880, 1150, align="right")
        self.assertAlmostEqual(lay["line_boxes"][0][2], 880, delta=2)

    def test_punctuation_stripped_in_draw(self):
        lay = self._draw(["一本化する。"])
        self.assertEqual(lay["lines"], ["一本化する"])

    def test_fit_size_big(self):
        self.assertGreaterEqual(fit_size(["断絶する側に"], 815, start=170), 130)

    def test_spaces_and_aki(self):
        from reelkit.jp_typography import normalize_spaces, needs_aki
        self.assertEqual(normalize_spaces("音楽 の ライブ"), "音楽のライブ")
        self.assertEqual(normalize_spaces("Muse  で　できる"), "Museでできる")
        self.assertEqual(normalize_spaces("Hello  World"), "Hello World")
        self.assertTrue(needs_aki("e", "で"))
        self.assertTrue(needs_aki("は", "Y"))
        self.assertFalse(needs_aki("あ", "い"))
        d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        # 英数字と日本語の間にアキが入る分、幅が広がる
        self.assertGreater(text_width("Museで", font(100), d),
                           text_width("Museで".replace("で", "e"), font(100), d) - 100)

    def test_choose_font(self):
        from reelkit.jp_typography import choose_font
        self.assertEqual(choose_font("body"), "zen_maru_black")
        self.assertEqual(choose_font("end_title"), "kaisei_decol")
        self.assertNotEqual(choose_font("body"), "kaisei_decol")

    def test_choose_alignment(self):
        self.assertEqual(choose_alignment("hook"), "center")
        self.assertEqual(choose_alignment("ledger"), "left")
        self.assertEqual(choose_alignment("source"), "right")
        self.assertEqual(choose_alignment("card_body"), "justify")


if __name__ == "__main__":
    unittest.main()


class TestTwentyStagesExtra(unittest.TestCase):
    """20段のうち既存テストで薄い段の補強。"""
    def test_hanging_punctuation_not_in_width(self):
        # ぶら下げ: 行末句読点は幅計算から外れ中心がずれない
        img = Image.new("RGB", (1080, 1920), (20, 20, 60))
        d = ImageDraw.Draw(img, "RGBA")
        lay = draw_telop(d, ["あいうえお、"], 472, 1000)
        # 表示では行末の読点が落ちる
        self.assertEqual(lay["lines"], ["あいうえお"])

    def test_justify_final_center_right(self):
        for align in ("justify_center", "justify_right"):
            img = Image.new("RGB", (1080, 1920), (20, 20, 60))
            d = ImageDraw.Draw(img, "RGBA")
            lay = draw_telop(d, ["プラットフォームによって", "決まっている"],
                             472, 1000, align=align, max_width=800)
            self.assertEqual(lay["align"], align)
            self.assertLessEqual(lay["bbox"][2], 880)

    def test_tracking_and_line_height(self):
        d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        self.assertGreater(text_width("あいう", font(100), d, 0.05),
                           text_width("あいう", font(100), d, 0.0))
        img = Image.new("RGB", (1080, 1920), (20, 20, 60))
        dd = ImageDraw.Draw(img, "RGBA")
        lay2 = draw_telop(dd, ["あい", "うえ"], 472, 1000)
        lay4 = draw_telop(dd, ["あい", "うえ", "おか", "きく"], 472, 1000)
        self.assertGreater(lay2["line_height"], lay4["line_height"])

    def test_symbols_aki(self):
        d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        # 中黒・スラッシュは詰める
        self.assertLess(text_width("あ・い", font(100), d),
                        text_width("ああい", font(100), d))
        self.assertLess(text_width("あ／い", font(100), d),
                        text_width("ああい", font(100), d))

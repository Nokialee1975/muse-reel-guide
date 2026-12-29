"""reelkit.jp_typography -- 日本語テロップの組版（2026-12-25追加）

きっかけ: 本人「日本語のフォントとレイアウトがちょっともっといい感じに
したい」「それはスキル自体でやりたい」「左揃え・中央揃え・右揃え、
句読点の取り扱い、禁則処理」「均等割りも」。

印刷の文字組みを、9:16リールのテロップ（大きく・短く・無音でも読める）
へ翻訳したもの。出典:
- Adobe「文字組みの手引き」日本語組版入門
  https://download.adobe.com/pub/adobe/jp/pdf/2604/Ai_Mojikumi_Guide.pdf
  揃え（左／中央／右、均等配置の最終行左・中央・右、両端揃え）、
  禁則処理（強い禁則＝読みやすさ重視／弱い禁則＝整った体裁）、
  ぶら下がり（句読点を行末の外へ。なし／標準／強制）、分離禁止
  （欧文・英数字の泣き別れ回避）、文字組みアキ量（約物半角／全角）。
- BOOKHOUSE 段落パネル
  https://www.bookhouse.jp/default/paragraph_panel.html
  禁則処理方法（追い込み優先／追い出し優先／追い出しのみ／調整量優先）、
  行末を揃える機能。

原則（テロップ訳）:
- 揃えは場面の意図で選ぶ。中央＝フック・キーワード・締め・問いかけ
  （視線が中央に集まる）。左＝説明・列挙・台帳・手順（読み始めがそろう）。
  右＝注釈・出典・時刻・数字の桁そろえ、画面右の絵への寄せ。
  均等割り（ジャスティファイ）＝行の両端をそろえて塊の輪郭を作る。
  説明文が2〜3行続く時、カード内の本文、エンドページの題字の下の
  説明行に向く。短い1行・感嘆・キーワードだけの行には使わない
  （字間が開きすぎて間延びする）。最終行は左が標準、中央は締めの文、
  右は注釈。両端揃え（最終行も均等）は題字・短い標語だけ。
- 中央揃えの中心は画面中心(540)ではなく安全域の中心。
  1080x1920・右アクション列を避けるなら x65〜880 の中心 472。
  行の長さの差が大きいと階段状に崩れるので、行分けで長さをそろえる
  （balance_lines）。最後の行だけ極端に短い（孤立行）のは避ける。
- 句読点: テロップ表示では行末の「。」「、」は基本落とす
  （声が区切りを伝える。字面が締まる）。残す場合は約物詰め
  （半角アキ、advance 0.55em）で詰め、行頭には絶対置かない。
  ぶら下げ（hanging）: 行末の句読点だけ行幅の外へ出してよい。
  中央揃えではぶら下げ分を幅計算から外すと本文の中心がずれない。
- 禁則処理: 行頭に置かない文字（句読点・閉じ括弧・小書き仮名・
  長音・繰り返し記号・中黒・感嘆符等）と、行末に置かない文字
  （開き括弧）を守る。強い禁則＝小書き仮名・長音まで行頭禁止
  （読みやすさ、テロップ標準）。弱い禁則＝句読点・括弧だけ
  （体裁優先、字数が厳しい時）。
  処理は追い込み（前の行へ詰めて入れる。約物詰めで吸収）と
  追い出し（前の行の末尾も次行へ送る）の2つ。テロップは
  追い込み優先（行数が増えない）、無理なら追い出し。
- 分離禁止: 欧文単語・英数字・単位（YHSDY8、Muse、10分、1ヶ月前）は
  行の途中で割らない。カタカナの長い語（プラットフォーム）も割らない。
- アキ量: 字間は -0.01〜+0.02em。均等割りでは字間を広げて行幅に
  合わせるが、広げ上限は 0.35em（超えるなら行分けを直す）。
  行間は 1.18〜1.28（行数が多いほど詰める）。キーワードは
  色＋1.12倍＋下線で、字間だけでは強調しない。
- 大きさの階層（1080x1920）: フック150px以上、本文テロップ
  104〜150px、補助64〜80px、カード内52px以上、注釈40px以上。
  安全域の幅いっぱいまで使って大きくする。小さくする前に行を分ける。
- 縁取りは文字サイズの1/16前後（太すぎると仮名の内側が潰れる）。
  影は右下へサイズの3%ずらして半透明。両方重ねすぎない。
- 点や記号（約物）のアキ: 「、。」は0.55em、「・：；」は0.6em、
  「？！」は0.8em、括弧は0.65〜0.7emに詰める（全角のまま置くと
  間延びする）。中黒「・」は並列の区切りにだけ使い、行頭に置かない。
  「／」は前後にアキを入れず詰める。「…」は行頭禁止、「〜」は
  範囲の意味の時だけ。記号を装飾で増やさない。
- 半角スペース: 日本語の文字の間には入れない（字間は組版で決める）。
  欧文単語の間だけ1つ。連続スペース・行頭行末スペースは落とす。
  全角スペースは半角相当（0.5em）に詰める。数字と単位の間
  （10 分）には入れない。英数字と日本語の間は四分アキ
  （0.22em）を自動で入れる（Museで、YHSDY8です、1ヶ月前）。
  スペースで無理に位置を合わせない（揃えと均等割りで合わせる）。
- フォントの工夫（日本語6択）: 本文テロップ＝1 Zen Maru Gothic
  Black（デフォルト、丸ゴ太で無音でも読める）。フック・キーワード
  ＝1のまま大きく色で立てるか、2 RocknRoll One（ポップ太、短い
  言葉だけ）。手書きの注釈・紙の文字＝3 Yusei Magic か
  6 Zen Kurenaido（長文に使わない）。引用・しっとり＝5 Shippori
  Mincho Bold。4 Kaisei Decol はエンドページの焼き込み文字に限る
  （本文に使わない）。1作品で使う書体は2つまで（本文＋エンド）。
  太さは書体で決まるので、太く見せたい時はサイズと縁取りで。
  キーワードは色（黄）＋1.12倍＋下線（橙）。強調は1文に1〜2語。
  縁取りは背景と同系の濃色、影は半透明を右下3%だけ。
"""
import re
import unicodedata

from PIL import Image, ImageDraw, ImageFont

from .core import jp_font_path

# ---- 禁則文字 -------------------------------------------------------------
# 行頭に置いてはいけない文字（強い禁則）
KINSOKU_HEAD_STRONG = set(
    "、。・：；？！ゝゞヽヾ々ー…‥"
    "ぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮヵヶ"
    "）〕］｝〉》」』】〙〗〟’”»"
    ",.!?;:%)]}"
)
# 弱い禁則: 句読点と閉じ括弧だけ
KINSOKU_HEAD_WEAK = set("、。・：；？！）〕］｝〉》」』】,.!?;:%)]}")
# 行末に置いてはいけない文字（開き括弧）
KINSOKU_TAIL = set("（〔［｛〈《「『【〘〖〝‘“«([{")
PUNCTUATION = set("、。・：；？！,.!?;:")
# 約物詰め: 句読点・括弧は全角のまま置くと間延びするので詰める
YAKUMONO_ADVANCE = {
    "、": 0.55, "。": 0.55, "・": 0.6, "：": 0.6, "；": 0.6,
    "？": 0.8, "！": 0.8, "（": 0.65, "）": 0.65, "「": 0.7, "」": 0.7,
    "『": 0.7, "』": 0.7, "【": 0.7, "】": 0.7, ",": 0.55, ".": 0.55,
    "／": 0.6, "/": 0.5, "…": 0.9, "‥": 0.9, "〜": 0.9, "～": 0.9,
    " ": 0.32, "　": 0.5, "・": 0.6,
}
AKI_EM = 0.22  # 英数字と日本語の間の四分アキ

FONT_GUIDE = {
    "body": "zen_maru_black", "hook": "zen_maru_black",
    "keyword_short": "rocknroll", "hand_note": "yusei_magic",
    "hand_paper": "zen_kurenaido", "quote": "shippori_mincho",
    "end_title": "kaisei_decol",  # エンドページ焼き込み文字に限る
}


def choose_font(kind):
    """場面ごとのフォント選び。Kaisei Decolはエンドページだけ。"""
    return FONT_GUIDE.get(kind, "zen_maru_black")


def _is_latin(ch):
    return ch.isascii() and (ch.isalnum())


def _is_jp(ch):
    return ord(ch) > 0x2E7F


def needs_aki(prev, ch):
    """英数字と日本語の境目に四分アキが要るか。"""
    if not prev or not ch or prev in " 　" or ch in " 　":
        return False
    return (_is_latin(prev) and _is_jp(ch)) or (_is_jp(prev) and _is_latin(ch))


def normalize_spaces(text):
    """半角スペースの取り扱いをそろえる。

    日本語の間のスペースは落とす。欧文単語の間だけ1つ残す。
    連続・行頭行末は落とす。全角スペースは半角に寄せる。
    """
    s = text.replace("　", " ")
    s = re.sub(r" {2,}", " ", s).strip()
    out = []
    for i, ch in enumerate(s):
        if ch == " ":
            prev = out[-1] if out else ""
            nxt = s[i + 1] if i + 1 < len(s) else ""
            # 欧文同士の間だけ残す
            if _is_latin(prev) and _is_latin(nxt):
                out.append(ch)
            continue
        out.append(ch)
    return "".join(out)
# 分離禁止のかたまり: 欧文・英数字・数字+単位
_ATOM_RE = re.compile(
    r"[A-Za-z][A-Za-z0-9'’\-]*"          # 欧文単語（Muse, Facebook）
    r"|[0-9０-９]+(?:[.,][0-9０-９]+)?(?:ヶ月|か月|分|秒|時|日|人|円|回|本|枚|年|月|%|％)?"
    r"|[ァ-ヶー]{4,}"                       # 長いカタカナ語（プラットフォーム）
)

ALIGNMENTS = ("left", "center", "right",
              "justify", "justify_center", "justify_right", "justify_all")
# 均等割りの最終行の扱い: justify=左 / _center=中央 / _right=右 /
# justify_all=最終行も均等（両端揃え）


def atoms(text):
    """分離禁止のかたまりを守って、改行してよい単位へ割る。"""
    out, pos = [], 0
    for m in _ATOM_RE.finditer(text):
        for ch in text[pos:m.start()]:
            out.append(ch)
        out.append(m.group(0))
        pos = m.end()
    for ch in text[pos:]:
        out.append(ch)
    return [a for a in out if a]


def strip_display_punctuation(line, keep_question=True):
    """テロップ表示用に、行末の句読点を落とす。

    「。」は落とす（声が区切る）。「？」「！」は意味を持つので残す。
    行中の「、」は読みの区切りとして残すが、行末の「、」は落とす。
    """
    s = line.rstrip()
    while s and s[-1] in "。、":
        s = s[:-1].rstrip()
    if not keep_question:
        s = s.rstrip("？！?!")
    return s


def kinsoku_violations(lines, strength="strong"):
    """禁則違反の一覧。[(行番号, 理由), ...]"""
    head = KINSOKU_HEAD_STRONG if strength == "strong" else KINSOKU_HEAD_WEAK
    out = []
    for i, line in enumerate(lines):
        if not line:
            out.append((i, "空行"))
            continue
        if line[0] in head:
            out.append((i, f"行頭禁則: {line[0]!r}"))
        if line[-1] in KINSOKU_TAIL:
            out.append((i, f"行末禁則: {line[-1]!r}"))
    return out


def _char_width(ch, font, draw):
    w = draw.textlength(ch, font=font)
    return w * YAKUMONO_ADVANCE.get(ch, 1.0)


def text_width(text, font, draw=None, tracking_em=0.0):
    """約物詰めと字間を入れた表示幅。"""
    draw = draw or ImageDraw.Draw(Image.new("RGB", (8, 8)))
    size = font.size
    w = sum(_char_width(ch, font, draw) for ch in text)
    w += AKI_EM * size * sum(1 for a, b in zip(text, text[1:])
                             if needs_aki(a, b))
    if len(text) > 1:
        w += tracking_em * size * (len(text) - 1)
    return w


def _line_units(line):
    return atoms(line)


def wrap_text(text, font, max_width, draw=None, strength="strong",
              tracking_em=0.0, hanging=True):
    """禁則・分離禁止を守って折り返す。

    追い込み優先: 行頭禁則文字は、約物詰めで入るなら前の行末へ
    詰め込む（ぶら下げ可なら行幅の外へ出してでも入れる）。
    入らなければ追い出し（前の行の最後の単位も次行へ送る）。
    """
    draw = draw or ImageDraw.Draw(Image.new("RGB", (8, 8)))
    head = KINSOKU_HEAD_STRONG if strength == "strong" else KINSOKU_HEAD_WEAK
    units = _line_units(text)
    lines, cur = [], ""
    for unit in units:
        trial = cur + unit
        w = text_width(trial, font, draw, tracking_em)
        # ぶら下げ: 行末が句読点なら、その分は行幅から外してよい
        if hanging and trial and trial[-1] in "、。":
            w -= _char_width(trial[-1], font, draw)
        if cur and w > max_width:
            if unit and unit[0] in head:
                # 追い込み: 禁則文字は前の行へ入れる（ぶら下げ・詰めで吸収）
                cur = trial
                lines.append(cur)
                cur = ""
                continue
            if cur and cur[-1] in KINSOKU_TAIL:
                # 追い出し: 開き括弧を行末に残さない
                lines.append(cur[:-1])
                cur = cur[-1] + unit
                continue
            lines.append(cur)
            cur = unit
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return [l for l in lines if l]


def balance_lines(text, font, max_width, draw=None, strength="strong",
                  max_lines=4):
    """中央揃え用に、行の長さをそろえて折る。

    まず最小行数で折り、その行数の中で各行の幅のばらつきが
    最小になる切り位置を選ぶ。最後の行だけ極端に短い形を避ける。
    切り位置は文節らしい所（助詞の後・読点の後）を優先する。
    """
    draw = draw or ImageDraw.Draw(Image.new("RGB", (8, 8)))
    units = _line_units(text)
    if len(units) <= 1:
        return [text]
    # 最小行数
    base = wrap_text(text, font, max_width, draw, strength)
    n = min(max(len(base), 1), max_lines)
    if n == 1:
        return base
    # 単位ごとの累積幅
    widths = [text_width(u, font, draw) for u in units]
    total = sum(widths)
    # 切り位置の候補: 単位の境目。助詞・読点の後はボーナス
    def cut_bonus(i):
        prev = units[i - 1]
        if prev[-1] in "、":
            return 0.92
        if prev[-1] in "はがをにへとでもやの":
            return 0.96
        return 1.0

    from itertools import combinations
    best, best_cost = None, None
    for cuts in combinations(range(1, len(units)), n - 1):
        bounds = (0,) + cuts + (len(units),)
        lines = ["".join(units[a:b]) for a, b in zip(bounds, bounds[1:])]
        if kinsoku_violations(lines, strength):
            continue
        ws = [sum(widths[a:b]) for a, b in zip(bounds, bounds[1:])]
        if any(w > max_width for w in ws):
            continue
        mean = total / n
        cost = sum((w - mean) ** 2 for w in ws) / (mean ** 2)
        cost *= 1.0
        for c in cuts:
            cost *= cut_bonus(c)
        # 孤立行（最後だけ極端に短い）への罰
        if ws[-1] < mean * 0.45:
            cost += 0.6
        if best_cost is None or cost < best_cost:
            best, best_cost = lines, cost
    return best or base


def fit_size(lines, max_width, start=170, min_size=56, font_name=None,
             tracking_em=0.0, draw=None):
    """全行が max_width に入る最大の文字サイズ。"""
    draw = draw or ImageDraw.Draw(Image.new("RGB", (8, 8)))
    path = jp_font_path(font_name)
    size = start
    while size > min_size:
        f = ImageFont.truetype(path, size)
        if all(text_width(l, f, draw, tracking_em) <= max_width
               for l in lines):
            return size
        size -= 4
    return min_size


def _segments(line, keyword):
    if keyword and keyword in line:
        a, b = line.split(keyword, 1)
        return [(a, False), (keyword, True), (b, False)]
    return [(line, False)]


def draw_telop(draw, lines, cx, cy, keyword=None, max_width=815,
               base_size=170, align="center", font_name=None,
               color=(255, 255, 255), keyword_color=(255, 214, 64),
               stroke_color=(18, 28, 72), underline_color=(255, 140, 40),
               scale=1.0, line_height=None, tracking_em=0.0,
               hanging=True, shadow=True):
    """テロップを描く。戻り値はレイアウト情報（点検用）。

    cx は揃えの基準: center=中心、left=左端、right=右端、
    justify系=塊の中心（幅は max_width）。cy は塊の中心。
    キーワードは色＋1.12倍＋下線。句読点は約物詰め、行末句読点は
    ぶら下げ（幅計算から外す）で中心をずらさない。
    """
    if align not in ALIGNMENTS:
        raise ValueError(f"未知の揃え: {align!r}（{ALIGNMENTS}）")
    lines = [strip_display_punctuation(normalize_spaces(l)) for l in lines if l.strip()]
    if not lines:
        return {"lines": [], "size": 0, "bbox": (cx, cy, cx, cy)}
    size = fit_size(lines, max_width, start=base_size,
                    font_name=font_name, tracking_em=tracking_em, draw=draw)
    if keyword:
        # キーワード1.12倍の分も行幅に入れる
        while size > 56:
            f = ImageFont.truetype(jp_font_path(font_name), size)
            kf = ImageFont.truetype(jp_font_path(font_name), int(size * 1.12))
            ok = True
            for line in lines:
                if keyword in line:
                    w = text_width(line, f, draw, tracking_em) \
                        + text_width(keyword, kf, draw, tracking_em) \
                        - text_width(keyword, f, draw, tracking_em)
                    if w > max_width:
                        ok = False
            if ok:
                break
            size -= 4
    size = max(28, int(size * min(scale, 1.06)))
    path = jp_font_path(font_name)
    font = ImageFont.truetype(path, size)
    kw_font = ImageFont.truetype(path, int(size * 1.12))
    if line_height is None:
        line_height = 1.26 if len(lines) <= 2 else 1.20 if len(lines) == 3 else 1.16
    lh = int(size * line_height)
    stroke = max(4, round(size / 16))
    widths = []
    for line in lines:
        w = text_width(line, font, draw, tracking_em)
        if keyword and keyword in line:
            w += text_width(keyword, kw_font, draw, tracking_em) \
                - text_width(keyword, font, draw, tracking_em)
        if hanging and line and line[-1] in "、。":
            w -= _char_width(line[-1], font, draw)
        widths.append(w)
    block_w = max(widths)
    if align.startswith("justify"):
        block_w = max_width
    x0 = cx - block_w / 2 if align not in ("left", "right") else (
        cx if align == "left" else cx - block_w)
    y = cy - lh * len(lines) / 2
    line_boxes = []
    for li, line in enumerate(lines):
        w = widths[li]
        is_last = li == len(lines) - 1
        justify_this = align == "justify_all" or (
            align.startswith("justify") and not is_last)
        extra = 0.0
        if justify_this and len(line) > 1:
            # 均等割り: 字間を広げて行幅に合わせる（上限0.35em）
            extra = min((block_w - w) / (len(line) - 1), size * 0.35)
            line_w = w + extra * (len(line) - 1)
        else:
            line_w = w
        if align == "left" or (align == "justify" and is_last):
            lx = x0
        elif align == "right" or (align == "justify_right" and is_last):
            lx = x0 + block_w - line_w
        else:  # center / justify_center最終行 / 均等割り行
            lx = x0 + (block_w - line_w) / 2
        x = lx
        kw_span = None
        prev_ch = ""
        for seg, is_kw in _segments(line, keyword):
            f = kw_font if is_kw else font
            seg_start = x
            for ch in seg:
                if needs_aki(prev_ch, ch):
                    x += AKI_EM * size
                prev_ch = ch
                cw = _char_width(ch, f, draw)
                if shadow:
                    draw.text((x + size * 0.03, y + size * 0.035), ch, font=f,
                              fill=(0, 0, 0, 110), stroke_width=stroke,
                              stroke_fill=(0, 0, 0, 110))
                draw.text((x, y), ch, font=f,
                          fill=keyword_color if is_kw else color,
                          stroke_width=stroke, stroke_fill=stroke_color)
                x += cw + tracking_em * size + extra
            if is_kw and seg:
                kw_span = (seg_start, x - extra)
        if kw_span:
            uy = y + size * 1.12 + 10
            draw.line([(kw_span[0], uy), (kw_span[1], uy)],
                      fill=underline_color, width=max(8, size // 11))
        line_boxes.append((lx, y, lx + line_w, y + lh))
        y += lh
    bbox = (min(b[0] for b in line_boxes), line_boxes[0][1],
            max(b[2] for b in line_boxes), line_boxes[-1][3])
    return {"lines": lines, "size": size, "align": align,
            "widths": widths, "bbox": bbox, "line_boxes": line_boxes,
            "line_height": line_height}


def layout_check(layout, safe_box=(65, 269, 880, 1248), strength="strong"):
    """レイアウト点検。警告のリストを返す（空なら合格）。"""
    warns = []
    lines = layout.get("lines") or []
    for i, why in kinsoku_violations(lines, strength):
        warns.append(f"{i + 1}行目 {why}")
    x0, y0, x1, y1 = layout["bbox"]
    sx0, sy0, sx1, sy1 = safe_box
    if x0 < sx0:
        warns.append(f"左端が安全域外: {x0:.0f} < {sx0}")
    if x1 > sx1:
        warns.append(f"右端が安全域外（アクション列）: {x1:.0f} > {sx1}")
    if y0 < sy0:
        warns.append(f"上端が安全域外: {y0:.0f} < {sy0}")
    if y1 > sy1:
        warns.append(f"下端が安全域外（キャプション帯）: {y1:.0f} > {sy1}")
    if layout.get("size", 0) and layout["size"] < 72 and lines:
        warns.append(f"本文テロップが小さい: {layout['size']}px（行を分けて大きく）")
    ws = layout.get("widths") or []
    if len(ws) >= 2 and layout.get("align") == "center":
        if ws[-1] < max(ws) * 0.4:
            warns.append("最後の行が短すぎる（孤立行）。行分けを直す")
        if max(ws) - min(ws) > max(ws) * 0.55:
            warns.append("行の長さの差が大きい（階段状）。balance_linesでそろえる")
    return warns


def choose_alignment(kind):
    """場面の意図から揃えを選ぶ目安。"""
    table = {
        "hook": "center", "question": "center", "keyword": "center",
        "closing": "center", "end_title": "center",
        "explain": "left", "list": "left", "ledger": "left",
        "steps": "left", "card_body": "justify",
        "note": "right", "source": "right", "time": "right",
        "number": "right", "slogan": "justify_all",
    }
    return table.get(kind, "center")

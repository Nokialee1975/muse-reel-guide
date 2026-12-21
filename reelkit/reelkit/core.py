"""reelkit.core -- 共通部品

フォント解決、イージング、文字間トラッキング描画、レイヤー操作、
フレーム→ffmpegエンコード。既定は 9:16 (720x1280)・30fps。
"""
import os
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter, ImageOps

# ---- 既定サイズ (9:16 リール) ----
W, H = 720, 1280
FPS = 30

# 私的素材はリポジトリに含めない。背景はユーザーがプロンプトで生成し、
# bg_path で渡すか、環境変数 REELKIT_BG に置く。未指定なら生成プレースホルダ。
DEFAULT_BG = os.environ.get("REELKIT_BG") or None

# ---- パレット (Boosted風リールの色) ----
NAVY = (22, 33, 62, 255)
NAVY_RGB = (22, 33, 62)
GOLD = (184, 147, 63, 255)
GOLD_RGB = (184, 147, 63)
WHITE = (255, 255, 255, 255)
BLACK = (0, 0, 0, 255)

# ---- フォント ----
SANS_QUERY = "Liberation Sans:style=Regular"
SERIF_BOLD_QUERY = "Liberation Serif:style=Bold"

# 日本語フォント6択（2026-12-19 あきのり決定。デフォルトは1）
# 実体は assets/fonts/ に同梱。レシピの "font" にキー名か番号で指定できる。
_FONT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "assets", "fonts")
JP_FONTS = {
    "zen_maru_black": "ZenMaruGothic-Black.ttf",      # 1 丸ゴ太（デフォルト）
    "rocknroll": "RocknRollOne-Regular.ttf",          # 2 ポップ太
    "yusei_magic": "YuseiMagic-Regular.ttf",          # 3 手書きポップ
    "kaisei_decol": "KaiseiDecol-Bold.ttf",           # 4 明朝装飾
    "shippori_mincho": "ShipporiMincho-Bold.ttf",     # 5 しっぽり明朝
    "zen_kurenaido": "ZenKurenaido-Regular.ttf",      # 6 手書き
}
JP_FONT_DEFAULT = "zen_maru_black"


def jp_font_path(name=None):
    """日本語フォントのパス。name はキー名・番号(1-6)・None(デフォルト)。"""
    keys = list(JP_FONTS)
    if name is None:
        key = JP_FONT_DEFAULT
    elif isinstance(name, int) or (isinstance(name, str) and name.isdigit()):
        key = keys[int(name) - 1]
    else:
        key = str(name)
    if key not in JP_FONTS:
        raise ValueError(f"未知の日本語フォント: {name!r}（選択肢: {keys}）")
    return os.path.join(_FONT_DIR, JP_FONTS[key])

_font_path_cache = {}


def font_path(query):
    """fc-match でフォントファイルのパスを解決する (結果をキャッシュ)。"""
    if query not in _font_path_cache:
        out = subprocess.check_output(["fc-match", "-f", "%{file}", query],
                                      text=True)
        _font_path_cache[query] = out.strip()
    return _font_path_cache[query]


def load_font(query_or_path, size):
    """フォントクエリまたはパスから ImageFont を作る。"""
    if os.path.exists(str(query_or_path)):
        path = str(query_or_path)
    else:
        path = font_path(str(query_or_path))
    return ImageFont.truetype(path, int(size))


def sans(size):
    return load_font(SANS_QUERY, size)


def serif_bold(size):
    return load_font(SERIF_BOLD_QUERY, size)


# ---- イージング ----
def clamp01(p):
    return min(max(p, 0.0), 1.0)


def ease_out_cubic(p):
    p = clamp01(p)
    return 1 - (1 - p) ** 3


def ease_out_back(p):
    p = clamp01(p)
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (p - 1) ** 3 + c1 * (p - 1) ** 2


def ease_in_out(p):
    p = clamp01(p)
    return p * p * (3 - 2 * p)


def ease_in_cubic(p):
    """退出用。ゆっくり始まって加速して去る。"""
    p = clamp01(p)
    return p ** 3


def ease_out_expo(p):
    """登場用。速く入って静かに収まる（expo-out）。"""
    p = clamp01(p)
    return 1.0 if p >= 1.0 else 1 - 2 ** (-10 * p)


def ease_in_out_cubic(p):
    """画面内に残る移動用。両端が静かで中央が速い。"""
    p = clamp01(p)
    return 4 * p ** 3 if p < 0.5 else 1 - (-2 * p + 2) ** 3 / 2


def ease_out_bounce(p):
    """床で跳ねて収まる。遊びの強い登場だけに使う。"""
    p = clamp01(p)
    n1, d1 = 7.5625, 2.75
    if p < 1 / d1:
        return n1 * p * p
    if p < 2 / d1:
        p -= 1.5 / d1
        return n1 * p * p + 0.75
    if p < 2.5 / d1:
        p -= 2.25 / d1
        return n1 * p * p + 0.9375
    p -= 2.625 / d1
    return n1 * p * p + 0.984375


def cubic_bezier(x1, y1, x2, y2):
    """CSS cubic-bezier(x1,y1,x2,y2) と同じ曲線を返す。

    ウェブ上の作例（Material の standard / emphasized 等）を
    そのまま数値で取り込むための受け口。y は 0..1 の外も許す
    （overshoot）。x は単調であること（0<=x1,x2<=1）。
    """
    if not (0 <= x1 <= 1 and 0 <= x2 <= 1):
        raise ValueError("cubic_bezier の x1/x2 は 0..1 で指定する")

    def curve(p):
        p = clamp01(p)
        # x(t)=p を二分法で解く（x は単調）
        lo, hi, t = 0.0, 1.0, p
        for _ in range(40):
            mt = 1 - t
            x = 3 * mt * mt * t * x1 + 3 * mt * t * t * x2 + t ** 3
            if abs(x - p) < 1e-6:
                break
            if x < p:
                lo = t
            else:
                hi = t
            t = (lo + hi) / 2
        mt = 1 - t
        return 3 * mt * mt * t * y1 + 3 * mt * t * t * y2 + t ** 3

    return curve


# 名前で選べるイージング。用途の目安:
#   enter    登場（速く入って収まる） / exit 退出（加速して去る）
#   move     画面内に残る移動 / pop 少し行き過ぎて戻る（遊び）
#   bounce   跳ねる（強い遊び。乱用しない） / linear 等速（ループ専用）
EASINGS = {
    "linear": clamp01,
    "enter": ease_out_expo,
    "exit": ease_in_cubic,
    "move": ease_in_out_cubic,
    "pop": ease_out_back,
    "bounce": ease_out_bounce,
    "out_cubic": ease_out_cubic,
    "in_out": ease_in_out,
    # Material 系トークン（cubic-bezier 値そのまま）
    "standard": cubic_bezier(0.2, 0.0, 0.0, 1.0),
    "emphasized_decelerate": cubic_bezier(0.05, 0.7, 0.1, 1.0),
    "emphasized_accelerate": cubic_bezier(0.3, 0.0, 0.8, 0.15),
}


def get_easing(name_or_fn):
    """名前・関数・(x1,y1,x2,y2) のいずれかからイージング関数を返す。"""
    if callable(name_or_fn):
        return name_or_fn
    if isinstance(name_or_fn, (tuple, list)) and len(name_or_fn) == 4:
        return cubic_bezier(*[float(v) for v in name_or_fn])
    if name_or_fn in EASINGS:
        return EASINGS[name_or_fn]
    raise ValueError(f"未知のイージング: {name_or_fn!r}"
                     f"（選択肢: {sorted(EASINGS)}、または関数／4数値）")


# ---- テキスト描画 ----
def tracked_width(draw, text, font, tracking=10):
    widths = [draw.textlength(ch, font=font) for ch in text]
    return sum(widths) + tracking * (len(text) - 1)


def draw_tracked(draw, cx, y, text, font, fill, tracking=10):
    """文字間を空けて中央揃えで描く。"""
    widths = [draw.textlength(ch, font=font) for ch in text]
    total = sum(widths) + tracking * (len(text) - 1)
    x = cx - total / 2
    for ch, w in zip(text, widths):
        draw.text((x, y), ch, font=font, fill=fill)
        x += w + tracking


def draw_centered(draw, cx, y, text, font, fill):
    w = draw.textlength(text, font=font)
    draw.text((cx - w / 2, y), text, font=font, fill=fill)


def fit_font(text, query_or_path, max_width, start_size, min_size=10):
    """max_width に収まる最大サイズのフォントを返す。"""
    size = int(start_size)
    probe = Image.new("RGB", (10, 10))
    d = ImageDraw.Draw(probe)
    while size > min_size:
        f = load_font(query_or_path, size)
        if d.textlength(text, font=f) <= max_width:
            return f
        size -= 2
    return load_font(query_or_path, min_size)


# ---- レイヤー操作 ----
def blank_layer(size=(W, H)):
    return Image.new("RGBA", size, (0, 0, 0, 0))


def text_layer(draw_fn, size=(W, H)):
    layer = blank_layer(size)
    draw_fn(ImageDraw.Draw(layer))
    return layer


def with_alpha(layer, alpha):
    """レイヤー全体の不透明度を alpha (0.0-1.0) 倍する。"""
    a = layer.split()[3].point(lambda v: int(v * clamp01(alpha)))
    out = layer.copy()
    out.putalpha(a)
    return out


def shifted(layer, dx=0, dy=0):
    out = blank_layer(layer.size)
    out.alpha_composite(layer, (int(dx), int(dy)))
    return out


def scaled(layer, scale, size=(W, H)):
    """レイヤーを画面中心を基準に拡大・縮小する。"""
    w, h = size
    nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
    small = layer.resize((nw, nh), Image.LANCZOS)
    out = blank_layer(size)
    out.alpha_composite(small, ((w - nw) // 2, (h - nh) // 2))
    return out


def edge_fade_gradient(width, edge):
    """両端 0・中央 1 の水平フェード (smoothstep)。"""
    if edge <= 0:
        return np.ones(width, dtype=np.float32)
    xs = np.linspace(0, 1, width)
    grad = np.ones(width, dtype=np.float32)
    e = edge / width
    left = xs < e
    grad[left] = 0.5 - 0.5 * np.cos(np.pi * xs[left] / e)
    right = xs > 1 - e
    grad[right] = 0.5 - 0.5 * np.cos(np.pi * (1 - xs[right]) / e)
    return grad


def fade_sides(layer, edge=150):
    """レイヤーの左右両端を透過させる。"""
    arr = np.asarray(layer).astype(np.float32)
    grad = edge_fade_gradient(layer.size[0], edge)
    arr[:, :, 3] *= grad[None, :]
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


# ---- 背景 ----
def placeholder_background(size=(W, H), darken=0.72):
    """素材未指定時の生成プレースホルダ（グラデーション＋玉ボケ風）。"""
    w, h = size
    top = np.array([38, 48, 92], dtype=np.float32)
    bottom = np.array([16, 20, 38], dtype=np.float32)
    grad = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    arr = (top[None, None, :] * (1 - grad) + bottom[None, None, :] * grad)
    arr = np.repeat(arr, w, axis=1)
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    rng = np.random.default_rng(11)
    for _ in range(36):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        r = rng.uniform(18, 70)
        c = [(184, 147, 63), (120, 150, 255), (255, 190, 200)][rng.integers(3)]
        d.ellipse([x - r, y - r, x + r, y + r], fill=c + (42,))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(9)))
    if darken != 1.0:
        img = ImageEnhance.Brightness(img.convert("RGB")).enhance(darken).convert("RGBA")
    return img


def load_bg(path=None, size=(W, H), darken=0.72):
    """画像をカバー方式でリサイズし、暗くして RGBA で返す。

    path が None のときは REELKIT_BG、それも無ければ生成プレースホルダを使う。
    実制作ではユーザーがプロンプトで作った素材を bg_path で渡すこと。
    """
    path = path or DEFAULT_BG
    if path is None or not os.path.exists(str(path)):
        return placeholder_background(size, darken)
    img = Image.open(path).convert("RGB")
    img = ImageOps.fit(img, size, Image.LANCZOS)
    if darken != 1.0:
        img = ImageEnhance.Brightness(img).enhance(darken)
    return img.convert("RGBA")


def bokeh_background(seed=11, size=(W, H), base=(20, 13, 24),
                     n=46, blur=7):
    """玉ボケ背景を作る。"""
    rng = np.random.default_rng(seed)
    w, h = size
    bg = Image.new("RGB", size, base)
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    cols = [(255, 80, 60), (80, 200, 120), (255, 180, 60),
            (90, 120, 255), (255, 90, 180), (255, 220, 120)]
    for _ in range(n):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        r = rng.uniform(14, 55)
        c = cols[rng.integers(len(cols))]
        d.ellipse([x - r, y - r, x + r, y + r],
                  fill=c + (int(rng.integers(60, 150)),))
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    return Image.alpha_composite(bg.convert("RGBA"), layer)


# ---- 動画エンコード ----
def render_video(frame_fn, n_frames, out_path, fps=FPS, workdir=None,
                 keep_frames=False):
    """frame_fn(i, t) -> PIL Image を PNG 連番にして ffmpeg で mp4 化する。

    frame_fn は i=0..n_frames-1 を順に呼ばれる。out_path を返す。
    """
    tmp = workdir or tempfile.mkdtemp(prefix="reelkit_")
    os.makedirs(tmp, exist_ok=True)
    try:
        for i in range(n_frames):
            img = frame_fn(i, i / fps)
            img.convert("RGB").save(os.path.join(tmp, f"frame_{i:04d}.png"))
        out_path = os.path.abspath(out_path)
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        cmd = ["ffmpeg", "-y", "-loglevel", "error",
               "-framerate", str(fps),
               "-i", os.path.join(tmp, "frame_%04d.png"),
               "-c:v", "libx264", "-pix_fmt", "yuv420p", out_path]
        subprocess.run(cmd, check=True)
        return out_path
    finally:
        if not keep_frames and workdir is None:
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)


def concat_videos(paths, out_path):
    """mp4 をつなげて1本にする (再エンコード)。out_path を返す。"""
    out_path = os.path.abspath(out_path)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        for p in paths:
            f.write(f"file '{os.path.abspath(p)}'\n")
        list_path = f.name
    try:
        cmd = ["ffmpeg", "-y", "-loglevel", "error",
               "-f", "concat", "-safe", "0", "-i", list_path,
               "-c:v", "libx264", "-pix_fmt", "yuv420p", out_path]
        subprocess.run(cmd, check=True)
        return out_path
    finally:
        os.unlink(list_path)


def probe_duration(path):
    """ffprobe で動画の長さ(秒)を返す。"""
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", path], text=True)
    return float(out.strip())

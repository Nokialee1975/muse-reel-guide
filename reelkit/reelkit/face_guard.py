"""reelkit.face_guard -- 顔範囲を検出して、文字・パネルが顔に被らないようにする

使い方:
    from reelkit.face_guard import detect_face_box, safe_text_zone, overlaps_face

    box = detect_face_box("scene.jpg")          # (x0, y0, x1, y1) 正規化 0-1、無ければ None
    zone = safe_text_zone(box, size=(720, 1280)) # 文字を置いてよい矩形 (px)
    if overlaps_face(text_rect_px, box, size):   # 被っていたら True
        ...

検出は InsightFace buffalo_l（顔向上プロジェクトと同じ）。無ければ
OpenCV Haar にフォールバックする。どちらも無ければ None を返し、
呼び出し側は「顔不明」として下部ゾーンなど安全側に倒すこと。

ルール:
- 顔ボックスは上下左右にマージンを足してから判定する（髪・顎まで含める）。
- 文字矩形が顔（マージン込み）と重なる配置は禁止。重なる場合は
  safe_text_zone の範囲内に収まるよう位置・サイズを調整する。
- 動画では代表フレーム（開始・中間・終了）で検出し、和集合を使う。
"""
from __future__ import annotations

from pathlib import Path
from typing import Iterable, Optional, Sequence

Box = tuple[float, float, float, float]  # x0, y0, x1, y1 正規化

# 顔ボックスへのマージン（顔幅・高さに対する比率）
MARGIN_X = 0.35
MARGIN_TOP = 0.45   # 髪の毛ぶん
MARGIN_BOTTOM = 0.25  # 顎・首ぶん


def _detect_insightface(path: str | Path) -> Optional[Box]:
    try:
        import cv2
        from insightface.app import FaceAnalysis
    except Exception:
        return None
    img = cv2.imread(str(path))
    if img is None:
        return None
    app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"])
    app.prepare(ctx_id=-1, det_size=(640, 640))
    faces = app.get(img)
    if not faces:
        return None
    h, w = img.shape[:2]
    # 一番大きい顔
    face = max(faces, key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]))
    x0, y0, x1, y1 = (float(v) for v in face.bbox)
    return (x0 / w, y0 / h, x1 / w, y1 / h)


def _detect_haar(path: str | Path) -> Optional[Box]:
    try:
        import cv2
    except Exception:
        return None
    img = cv2.imread(str(path))
    if img is None:
        return None
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    faces = cascade.detectMultiScale(gray, 1.1, 5)
    if len(faces) == 0:
        return None
    h, w = img.shape[:2]
    x, y, fw, fh = max(faces, key=lambda f: f[2] * f[3])
    return (x / w, y / h, (x + fw) / w, (y + fh) / h)


def detect_face_box(path: str | Path) -> Optional[Box]:
    """画像から一番大きい顔の正規化ボックスを返す。検出できなければ None。"""
    return _detect_insightface(path) or _detect_haar(path)


def union_boxes(boxes: Iterable[Optional[Box]]) -> Optional[Box]:
    """複数フレームの顔ボックスの和集合。動画の代表フレーム用。"""
    valid = [b for b in boxes if b]
    if not valid:
        return None
    return (min(b[0] for b in valid), min(b[1] for b in valid),
            max(b[2] for b in valid), max(b[3] for b in valid))


def expand_box(box: Box) -> Box:
    """髪・顎ぶんのマージンを足した「被ってはいけない範囲」。"""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    return (max(0.0, x0 - w * MARGIN_X), max(0.0, y0 - h * MARGIN_TOP),
            min(1.0, x1 + w * MARGIN_X), min(1.0, y1 + h * MARGIN_BOTTOM))


def overlaps_face(rect_px: Sequence[float], box: Optional[Box],
                  size: tuple[int, int]) -> bool:
    """文字矩形 (x0,y0,x1,y1 px) が顔範囲（マージン込み）と重なるか。

    box が None（顔不明）の場合は False。呼び出し側で安全側に倒すこと。
    """
    if box is None:
        return False
    ex0, ey0, ex1, ey1 = expand_box(box)
    W, H = size
    fx0, fy0, fx1, fy1 = ex0 * W, ey0 * H, ex1 * W, ey1 * H
    rx0, ry0, rx1, ry1 = rect_px
    return not (rx1 <= fx0 or rx0 >= fx1 or ry1 <= fy0 or ry0 >= fy1)


def safe_text_zone(box: Optional[Box], size: tuple[int, int],
                   prefer: str = "bottom") -> tuple[int, int, int, int]:
    """顔に被らない文字配置ゾーン (x0,y0,x1,y1 px) を返す。

    prefer="bottom": 顔の下の帯を優先。顔が下寄りなら上の帯。
    顔不明のときは下部 30% の帯を返す。
    """
    W, H = size
    pad = int(W * 0.06)
    if box is None:
        return (pad, int(H * 0.70), W - pad, int(H * 0.94))
    ex0, ey0, ex1, ey1 = expand_box(box)
    below = (pad, int(ey1 * H) + pad // 2, W - pad, int(H * 0.94))
    above = (pad, int(H * 0.06), W - pad, int(ey0 * H) - pad // 2)
    below_h = below[3] - below[1]
    above_h = above[3] - above[1]
    if prefer == "top":
        return above if above_h >= below_h * 0.6 else below
    return below if below_h >= above_h * 0.6 else above


if __name__ == "__main__":
    import json
    import sys
    for p in sys.argv[1:]:
        box = detect_face_box(p)
        print(p, json.dumps(
            {"face_box": box,
             "expanded": expand_box(box) if box else None,
             "safe_zone_720x1280": safe_text_zone(box, (720, 1280))},
            ensure_ascii=False))

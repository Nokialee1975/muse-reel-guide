"""試作用のオリジナル音楽 v2（120BPM、10.5秒）。

v1は単純なサイン波メロディ＋四つ打ちで安っぽかったので、
シティポップ／ローファイ寄りに作り直した:
- コードは Cmaj7 - Am7 - Dm7 - G7 - Cmaj7（7thの響き）
- ローズ風エレピ（倍音＋トレモロ）、ミュートギター風プラック
- ドラムはスウィングした16分ハット＋柔らかいキック／スネア
- リードメロディは置かず、コードトーンの短いフレーズだけ
- 畳み込みリバーブとソフトクリップで馴染ませる
転換 2.0 / 4.0 / 5.5秒、CTA 6.0秒のビートに合わせる。
"""
import math
import wave
from pathlib import Path

import numpy as np

SR = 48000
DUR = 10.5
OUT = Path(__file__).with_name("pilot_music.wav")
N = int(SR * DUR)
mix = np.zeros((N, 2))
rng = np.random.default_rng(42)


def freq(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


def put(start, sig, pan=0.0, amp=1.0):
    i0 = int(start * SR)
    i1 = min(N, i0 + len(sig))
    if i1 <= i0 or i0 >= N:
        return
    sig = sig[:i1 - i0] * amp
    mix[i0:i1, 0] += sig * math.sqrt((1 - pan) / 2) * 1.414
    mix[i0:i1, 1] += sig * math.sqrt((1 + pan) / 2) * 1.414


def env(dur, attack=0.005, decay=3.0):
    tt = np.arange(int(dur * SR)) / SR
    return tt, np.minimum(1, tt / attack) * np.exp(-tt * decay)


def rhodes(midi, dur=1.8, amp=0.16, pan=0.0, start=0.0):
    tt, e = env(dur, 0.004, 2.2)
    f = freq(midi)
    trem = 1 + 0.18 * np.sin(2 * np.pi * 4.5 * tt)
    sig = (np.sin(2 * np.pi * f * tt)
           + 0.45 * np.exp(-tt * 9) * np.sin(2 * np.pi * f * 2 * tt)
           + 0.18 * np.exp(-tt * 16) * np.sin(2 * np.pi * f * 3.01 * tt)
           + 0.08 * np.exp(-tt * 26) * np.sin(2 * np.pi * f * 4.16 * tt))
    put(start, sig * e * trem, pan, amp)


def pluck(midi, dur=0.32, amp=0.10, pan=0.0, start=0.0):
    # Karplus-Strong のミュートギター風
    f = freq(midi)
    period = max(2, int(SR / f))
    buf = rng.standard_normal(period)
    out = np.zeros(int(dur * SR))
    damp = 0.996 - 180.0 / SR * 8
    for i in range(len(out)):
        out[i] = buf[i % period]
        nxt = buf[(i + 1) % period]
        buf[i % period] = damp * 0.5 * (buf[i % period] + nxt)
    tt = np.arange(len(out)) / SR
    out *= np.exp(-tt * 7)
    # 高域を少し落とす
    out = np.convolve(out, np.ones(6) / 6, mode="same")
    put(start, out, pan, amp * 2.2)


def bass(midi, dur=0.9, amp=0.30, start=0.0):
    tt, e = env(dur, 0.008, 2.6)
    f = freq(midi)
    sig = (np.sin(2 * np.pi * f * tt)
           + 0.28 * np.sin(2 * np.pi * f * 2 * tt)
           + 0.07 * np.sin(2 * np.pi * f * 3 * tt))
    put(start, sig * e, 0, amp)


def kick(start, amp=0.55):
    tt, e = env(0.24, 0.002, 16)
    f = 105 * np.exp(-tt * 22) + 44
    phase = 2 * np.pi * np.cumsum(f) / SR
    put(start, np.sin(phase) * e, 0, amp)


def snare(start, amp=0.20):
    tt, e = env(0.16, 0.001, 30)
    noise = rng.standard_normal(len(tt))
    # 簡易バンドパス（差分＋移動平均）
    bp = np.convolve(np.diff(np.concatenate([[0], noise])),
                     np.ones(9) / 9, mode="same")
    tone = np.sin(2 * np.pi * 185 * tt) * np.exp(-tt * 42)
    put(start, bp * e * 1.6 + tone * e, 0.05, amp)


def hat(start, amp=0.05, open_=False, pan=0.18):
    dur = 0.22 if open_ else 0.045
    tt, e = env(dur, 0.001, 55 if not open_ else 16)
    noise = rng.standard_normal(len(tt))
    hp = noise - np.convolve(noise, np.ones(24) / 24, mode="same")
    put(start, hp * e, pan, amp)


def shaker(start, amp=0.028):
    tt, e = env(0.09, 0.02, 34)
    noise = rng.standard_normal(len(tt))
    hp = noise - np.convolve(noise, np.ones(30) / 30, mode="same")
    put(start, hp * e, -0.22, amp)


# コード進行（MIDI）: ルート, ローズのボイシング
bars = [
    (0.0, 36, [52, 55, 59, 62]),   # Cmaj7  C2 / E G B D
    (2.0, 33, [52, 55, 60, 64]),   # Am7    A1 / E G C E
    (4.0, 38, [53, 57, 60, 64]),   # Dm7    D2 / F A C E
    (6.0, 43, [53, 59, 62, 65]),   # G7     G2 / F B D F
    (8.0, 36, [52, 55, 59, 62]),   # Cmaj7
]
for start, root, voicing in bars:
    # ベース: 1拍目ルート、3拍目5度、4拍目裏に経過音
    bass(root + 12, 0.95, 0.30, start)
    bass(root + 19, 0.55, 0.20, start + 1.0)
    bass(root + 14, 0.30, 0.13, start + 1.75)
    # ローズ: 小節頭と2拍目裏に薄く
    for k, m in enumerate(voicing):
        rhodes(m, 1.9, 0.105, -0.3 + k * 0.2, start + k * 0.012)
    for k, m in enumerate(voicing):
        rhodes(m, 1.1, 0.055, 0.3 - k * 0.2, start + 0.75 + k * 0.01)
    # ミュートギター: 裏拍のカッティング
    for off in (0.25, 0.75, 1.25, 1.625):
        for k, m in enumerate(voicing[1:]):
            pluck(m + 12, 0.22, 0.045, 0.28 - k * 0.14, start + off + k * 0.008)

# コードトーンの短いフレーズ（置きすぎない）
phrase = [(1.5, 71), (1.75, 74), (3.5, 72), (3.75, 69),
          (5.5, 74), (5.75, 72), (7.5, 71), (7.75, 74),
          (9.0, 76), (9.5, 74)]
for start, m in phrase:
    rhodes(m, 0.7, 0.085, 0.12, start)

# ドラム: スウィング16分
for bar in range(5):
    base = bar * 2.0
    kick(base, 0.52)
    kick(base + 1.0, 0.46)
    kick(base + 1.75, 0.30)
    snare(base + 0.5, 0.19)
    snare(base + 1.5, 0.21)
    for step in range(16):
        swing = 0.018 if step % 2 else 0.0
        when = base + step * 0.125 + swing
        if when >= DUR:
            continue
        accent = 0.055 if step % 4 == 2 else 0.034
        hat(when, accent, open_=(step == 14))
        if step % 2 == 0:
            shaker(when, 0.024)

# 転換アクセントは控えめに（キック＋開いたハットだけ）
for accent in (2.0, 4.0, 5.5, 6.0):
    kick(accent, 0.30)
    hat(accent, 0.07, open_=True, pan=-0.1)

# リバーブ（指数減衰ノイズIRの畳み込み）
ir_len = int(SR * 1.1)
ir_t = np.arange(ir_len) / SR
wet = np.zeros_like(mix)
for ch in range(2):
    ir = rng.standard_normal(ir_len) * np.exp(-ir_t * 5.5)
    ir = np.convolve(ir, np.ones(40) / 40, mode="same")  # 高域を落とす
    conv = np.convolve(mix[:, ch], ir)[:N]
    wet[:, ch] = conv
wet *= 0.16 / (np.max(np.abs(wet)) + 1e-9) * np.max(np.abs(mix))
out = mix + wet

# テープ風ソフトクリップ＋フェード
out = np.tanh(out * 1.15) / np.tanh(1.15)
t = np.arange(N) / SR
out *= np.minimum(1, t / 0.03)[:, None]
out *= np.minimum(1, (DUR - t) / 0.5)[:, None]
peak = np.max(np.abs(out)) + 1e-9
out *= 0.84 / peak
pcm = np.clip(out, -1, 1)
with wave.open(str(OUT), "wb") as wf:
    wf.setnchannels(2)
    wf.setsampwidth(2)
    wf.setframerate(SR)
    wf.writeframes((pcm * 32767).astype(np.int16).tobytes())
print(OUT)

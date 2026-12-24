# Hook acceptance — worked synthetic cases (2026-12-24, media 第17弾)

All clips synthetic, 360x640, 30 fps, 4 s. Clean clip is
`testsrc2` (moving pattern, mid luminance) + 440 Hz sine from
sample 0; dead clip is black frames + silence throughout.

```
python3 scripts/hook_acceptance.py clean.mp4 \
  --hook-text "音で選ぶつもりが、見た目で即決" --text-start 0 --text-end 2.5 \
  --first-line "音で選ぶつもりが、見た目で即決してた" \
  --audio speech --muted-eye ok --payoff ok
frames=40 first_lum=0.499 first_std=0.256
dead_head=0.0s motion_1s=0.0152 motion_3s=0.0154 cut_3s=False
audio_onset=0.00s
summary PASS=7        # exit 0
```
Hook text is 15 weighted chars (full-width=1), on screen from
frame 0 for 2.5 s, and shares content tokens with the first
spoken line, so muted and unmuted viewers get the same promise.

```
# dead.mp4 = black + silence; long text arriving at 0.8s;
# greeting first line; muted-eye ng; payoff undeclared
FAIL: first frame near-black (lum 0.000)
FAIL: dead head 3.9s of identical frames
FAIL: no motion and no cut in first 3s
FAIL: declared audio but silent through first 4s
FAIL: hook text 27 weighted chars
FAIL: hook text starts 0.80s
REVIEW: hook text shown 0.60s < 3.38s needed to read
REVIEW: first line opens with warm-up 'こんにちは'
REVIEW: hook text and first line share no content token
FAIL: muted-eye ng
PENDING: no payoff declaration
summary REVIEW=4 PENDING=1 FAIL=7        # exit 1
```
Every layer fails independently: picture, sound, text timing,
text length, spoken opening. Fixing only the fade-in would
still leave a hook nobody can read or hear in the window.

```
# clean.mp4 with no declarations at all
PENDING: audio expectation undeclared
PENDING: hook text undeclared
PENDING: no muted-eye check
PENDING: no payoff declaration
summary PASS=2 PENDING=4        # exit 1

# clean.mp4 --hook-text none --audio none --muted-eye ok --payoff ok
summary PASS=4 NOTE=2        # exit 0 (declared visual-only hook)

# clean.mp4, text at 0.3s, greeting first line, rest ok
REVIEW: hook text starts 0.30s: print it at frame 0, no fade/slide
REVIEW: first line opens with warm-up 'こんにちは'
summary PASS=6 REVIEW=2        # exit 1

python3 scripts/hook_acceptance.py nope.mp4   # exit 2
```

The mechanical layer cannot tell whether the promise is
interesting or honest: --muted-eye (first 3 s muted, on a
phone: who is it for, what do they get, why wait) and
--payoff (the body delivers it before the 4-8 s cliff) are
required declarations, and ng on either is FAIL whatever the
numbers say. After posting, skip rate / stayed-to-watch in
the first 3 s is the real score; this check only refuses
openings that cannot earn it.

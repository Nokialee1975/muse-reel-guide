# Loop acceptance — worked synthetic cases (2026-12-24, media 第14弾)

All clips synthetic, 180x320, 30 fps, 2 s. Moving white box on
black, x = 70 + 40*sin(2π·frame/60), so motion is cyclic with
period exactly the clip length. Audio variants muxed as PCM.

```
python3 scripts/loop_acceptance.py seamless.mov --audio music --eye ok --ear ok
frames=60 median_step=1.06/255 seam_step=1.77/255 intent=seamless
audio seam_discontinuity=-80.8dBFS head_rms=-9.0dB tail_rms=-9.0dB
PASS: visual seam within ordinary frame step
PASS: seam luminance jump 0.00
PASS: audio seam discontinuity -80.8dBFS
summary PASS=3        # exit 0
```
Audio is a 440 Hz sine, exactly 880 cycles in 2 s. Note the raw
|first-last| sample step here is about -31 dBFS — that is the
sine's ordinary per-sample movement, not a click. The check
measures first minus the tail-slope prediction (-80.8 dBFS),
which is the actual discontinuity. First version of this check
used the raw step and flagged the perfect loop REVIEW; that bug
is why the prediction form is specified.

```
# dup.mov = seamless + first frame appended at the end
REVIEW: first==last frame while clip moves: duplicate boundary
frame stalls motion one frame period; trim out-point one frame
before the match          # exit 1, seam_step=0.02
```
The "perfect match" is the defect: the frame shows twice.

```
# click.mov = same video, audio +0.8 DC then -0.8 DC
FAIL: audio seam discontinuity 4.1dBFS: click every loop   # exit 1

# gap.mov = sine for 1.2 s, silence for 0.8 s
REVIEW: silence head=0.00s tail=0.80s against loud other side:
dead gap every cycle      # exit 1 (discontinuity itself is nil)

# jump.mp4 = 1 s red, 1 s blue, no audio
FAIL: visual seam 46.8 vs median step 0.0: visible jump every loop
REVIEW: seam luminance jump 0.18                            # exit 1
# same file --intent hard-cut --audio none --eye ok:
NOTE: visual seam 46.8/255 declared hard-cut; eye decides
REVIEW: seam luminance jump 0.18   # flash still applies      # exit 1

# seamless.mov without --eye/--ear
PENDING: no ear check / PENDING: no eye check              # exit 1
```

Fixes in order of preference: re-trim to a natural cycle /
matched pose (out-point one frame before the match); crossfade
tail into head (picture 3-6 frames micro-dissolve, audio 2-10 ms
or beat-aligned); split-and-swap halves so the seam moves to a
chosen mid-clip crossfade. Re-run after any re-encode: AAC
priming/padding alone moved a perfect sine's seam to about
-41 dBFS discontinuity in an earlier test encode, so judge the
delivered file, not the pre-encode master.

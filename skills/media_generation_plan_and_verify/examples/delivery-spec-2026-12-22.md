# Delivery spec acceptance (第7弾, 2026-12-22)

Plan-time spec row (write before rendering; destination = Instagram
Reels via API/app unless the plan says otherwise):

| item | planned |
|---|---|
| filename pattern | `^\d+_N1-.*\.mp4$` (連番_版数-元名) |
| display dimensions | 720x1280 (or 1080x1920), square pixels, rotation baked in |
| duration / fps | 20.93s ±0.5, 30 fps constant |
| video | h264/hevc, yuv420p, progressive, <=25 Mbps, bt709/tv tagged |
| audio | aac, <=48 kHz, mono/stereo |
| container | moov before mdat (faststart) |
| caption file | present, non-empty, contains 「全部AI」 |

Close-out (synthetic files + the real CM v7, 2026-12-22):

```
$ delivery_spec.py 82_N1-good.mp4 --width 720 --height 1280 --duration 2 \
    --fps 30 --caption cap.txt --require-text 全部AI \
    --filename-regex '^\d+_N1-.*\.mp4$'
summary: PASS=12 FAIL=0 REVIEW=0 PENDING=0 of 12        exit 0

$ delivery_spec.py rotated.mp4 --width 720 --height 1280 --no-audio
REVIEW moov/faststart: moov after mdat
PASS   display dimensions: display 720x1280 (coded 1280x720, rotation 270)
REVIEW rotation metadata: bake orientation into pixels for delivery
REVIEW colour tags: untagged ... each player guesses
summary: PASS=5 FAIL=0 REVIEW=3 PENDING=0               exit 0
# coded size alone would have failed this file as "landscape";
# display size passes, but rotation-as-metadata is still a risk.

$ delivery_spec.py square.mp4 --width 720 --height 1280 --fps 30 \
    --caption cap_bad.txt --require-text 全部AI
FAIL display dimensions 640x640 / FAIL fps 24 / FAIL audio absent /
FAIL caption missing ['全部AI']                          exit 1

$ delivery_spec.py gdeto_cm_v7_reelkit.mp4 --width 720 --height 1280 \
    --duration 20.93 --fps 30 --caption caption_v7.txt --require-text 全部AI
PASS x10 (720x1280, 20.933s, 30fps, h264 yuv420p, 2.20Mbps,
          aac 48kHz stereo, faststart, caption 348 chars with 全部AI)
REVIEW colour tags: untagged color_range,color_space,color_primaries,
       color_transfer — tag bt709/tv explicitly next render
summary: PASS=10 FAIL=0 REVIEW=1 PENDING=0              exit 0
```

Required caption wording with no `--caption` file is PENDING, not
passed. A first version crashed on moov-after-mdat files (the common
case); fixed and re-tested — the defect log rule applies to the
checker too.

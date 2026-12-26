# Aspect-ratio variant acceptance — worked rows (2026-12-26, media第19弾)

Master: 1080x1920 (9:16), 20.0 s, 30 fps. Must-survive items in
master coordinates: face y 0.18–0.42, telop y 0.62–0.72, logo
y 0.03–0.08 (top corner).

```csv
variant_id,target_ratio,method,width,height,source_kind,crop_x0,crop_y0,crop_x1,crop_y1,text_relaid,duration_sec,fps,eye
v45,4:5,crop,1080,1350,master,0,0.14,1,0.8425,yes,20.0,30,ok
v11,1:1,crop,1080,1080,master,0,0.22,1,0.7825,no,20.0,30,ok
v169crop,16:9,crop,1920,1080,master,0,0.34,1,0.6564,yes,19.2,30,ok
v169pad,16:9,blur_pad,1920,1080,master,,,,,na,20.0,30,
vstretch,1:1,stretch,1080,1080,variant,,,,,no,20.0,24,ng
vout,16:9,outpaint,1920,1080,master,,,,,yes,20.0,30,ok
```

Result: `FAIL=4 PENDING=1 REVIEW=1`, exit 1.

- `v45` FAIL — the 4:5 crop itself is fine (keeps 70% of the master,
  face and telop whole, text re-laid), but the top-corner logo at
  y 0.03–0.08 sits above the crop window (y0=0.14). Move the logo
  into the shared safe area or re-lay it per variant; do not shrink
  the crop to chase it.
- `v11` FAIL — 1:1 keeps 56%; the window starting at y 0.22 cuts the
  face (starts 0.18) and the logo, and burned-in text was carried
  over instead of re-laid. A square variant of a vertical talking
  shot needs its own framing decision, not a centre crop.
- `v169crop` FAIL — 16:9 from 9:16 keeps 32% of the height, upscales
  1.78x from the kept pixels to 1920 wide, cuts face and telop, and
  the duration drifted to 19.2 s (the edit changed). This is the
  arithmetic saying pad or re-edit, not crop harder.
- `v169pad` PENDING — blur-pad keeps everything but the picture
  fills 32% of the 16:9 frame, `text_relaid=na` contradicts the
  declared telop item, and eye is unconfirmed. Pad is honest but
  small; the eye check decides whether it reads as intentional.
- `vstretch` FAIL — stretch, derived from another variant, fps
  changed, eye ng. Every shortcut at once.
- `vout` REVIEW — outpainted 16:9: the side edges are generated.
  Ships only with the eye check done and face/text re-verified in
  the variant; never described as the original framing.

Clean case: the same `v45` row with items face+telop only (logo
re-laid inside the window) → `PASS=1`, exit 0. Zero variants →
PENDING, or NOTE with `--no-variants`. Duplicate variant_id and a
missing file → exit 2.

Lesson: decide the variant set at plan time and keep face/text/logo
inside the intersection of the planned windows; a variant invented
after delivery inherits whatever the master framing happened to
leave at the edges.

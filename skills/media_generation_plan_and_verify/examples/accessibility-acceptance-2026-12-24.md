# Accessibility acceptance (media 第13弾, 2026-12-24)

Plan-time rows: flash limit (<=3 candidate flashes in any 1 s,
loop seam included if looped), per-text role/fg/worst-frame bg/
plate/font_px/frame_height/bold/eye, declared audio
(none|speech|music), flash-eye and ear checks. Close on the
finished file with `scripts/accessibility_acceptance.py`.

## Synthetic worked cases (ffmpeg-generated, 720x1280, 2 s)

Clean (dark solid, quiet sine, text below): PASS, exit 0.

```csv
item,role,fg,bg,worst_bg,plate,plate_opacity,font_px,frame_height,bold,eye
caption1,caption,#ffffff,#202020,#f0f0f0,#000000,0.75,75,1920,yes,ok
hook1,hook,#ffffff,#202020,#808080,,,110,1920,yes,ok
```

- caption1 contrast 11.03:1 on the worst frame: the 75% black
  plate blended over near-white #f0f0f0 is what earns it; white
  on the bare worst frame would be ~1.1:1. Font 75px = 3.91% of
  frame height, above the 3.25% floor.
- hook1 contrast 3.95:1 passes the 3:1 large-bold-hook bar
  (110px = 5.73% of frame height); the same colours as a caption
  would fail the 4.5:1 bar.

Strobe (black/white alternating every 0.1 s): FAIL, exit 1.
Candidate flashes=9, worst 1 s window=6 (>3). Red/black strobe:
same, with red-dominance flashes also 6 in the worst window.

Bad text (white caption on worst-frame amber #ffb000, 40px, no
eye; plus a declared decorative row): FAIL=2 PENDING=1, exit 1.
Contrast 1.83:1 < 4.5:1; font 2.08% of frame height < 3.25%
floor; eye missing PENDING; decorative row exempt by declaration.

Loud jump (sine 0.01 -> 0.9 amplitude at 1 s): FAIL, exit 1.
Worst upward jump 36.0 dB between 0.4 s RMS windows.

Undeclared (clean file, no text.csv, no --no-text, no flash-eye):
PENDING=2, exit 1 — undeclared text and unwatched localised
flashing are unchecked, not passed. Missing file: exit 2.
Declared speech with no audio stream: FAIL.

## Limits stated in the check itself

- The flash screen is full-frame mean luminance + red dominance.
  It is blind to small-area flashing and is NOT a WCAG/Harding/
  PEAT certification; the flash-eye check (or a dedicated tool)
  closes what the screen cannot see.
- Loudness is a 0.4 s RMS proxy, not LUFS. Integrated loudness
  (~-14 LUFS habit, true peak <=-1 dBTP) is a mastering item;
  this check only closes sudden jumps, clipping, and peak risk.
- Contrast is judged on the worst frame behind the text. Sample
  that frame; a calm-frame sample passes captions that vanish
  on the bright shot.

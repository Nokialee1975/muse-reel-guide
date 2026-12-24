# Cover / thumbnail acceptance — worked example (2026-12-24, media第15弾)

Synthetic covers, 1080x1920. The point: a cover is judged where it
is shown — the 3:4 profile-grid tile (~131pt wide), the 4:5 feed
preview, possibly a square grid, and full-screen under playback UI
(top 14% / bottom 35% / sides 6%) — not at full size in an editor.

Items CSV (`item,role,x0,y0,x1,y1,font_px,fg`, normalised boxes):

```csv
item,role,x0,y0,x1,y1,font_px,fg
face,face,0.315,0.260,0.685,0.469,,
title,title,0.083,0.521,0.917,0.615,120,#FFFFFF
```

## Clean cover → PASS

```
$ python3 scripts/cover_acceptance.py clean.jpg clean.csv \
    --small-eye ok --promise ok --title-text "静かな夜" \
    --preview-dir previews
PASS    file: 1080x1920 matches 9:16
PASS    face: [face] face 28% of tile height
PASS    title: [title] font renders 14.6pt on tile; title contrast 17.6:1 vs ring quartile
PASS    title-text: ~4 full-width chars
PASS    small-eye: tile previews read at ~131px
PASS    promise: cover content appears in body
NOTE    preview: tile previews written to previews (read them before --small-eye ok)
PASS=6 REVIEW=0 PENDING=0 FAIL=0   # exit 0
```

`--preview-dir` writes grid/feed/square crops shrunk to 131px wide.
Read those at arm's length first; `--small-eye ok` is that reading,
declared, not a hope. Note the usable title band is the overlap of
all constraints, roughly y 0.22..0.65: below 0.65 the title is
grid-safe but sits under the caption/UI in the player (an earlier
draft of this very example put the title at y 0.56..0.66 and got
REVIEW for exactly that).

## Title at the top, small white type on light photo → FAIL

```
FAIL    title: [title] crosses grid 3:4 crop (keeps y 0.125..0.875);
        crosses feed 4:5 crop; crosses square 1:1 crop;
        side margin 4.6% < 6% UI band; title in playback UI band;
        font renders 5.8pt on tile < 11pt floor;
        title contrast vs ring quartile 1.7:1 < 3:1
FAIL    tinyface: [face] face 7% of tile height < 8%: nobody at tile size
FAIL    title-text: ~30 full-width chars: a sentence, not a cover title
PENDING small-eye / promise (undeclared)
REVIEW  title-text: repeats caption verbatim
# exit 1
```

The classic failure: headline across the top looks balanced at
1080x1920 and is deleted by the grid crop — invisible on the
profile, the one place it had to work. Font floor is arithmetic:
tile ≈131pt on a 393pt phone, so 48px type renders at 5.8pt;
91px at 1080 wide is the 11pt floor, aim 104–140px. Contrast is
measured against the pixels actually ringing the title box
(quartile nearest the fg), not the ground you intended.

## Other cases checked

- Square 1080x1080 file with no items: aspect FAIL (platform
  crops at its own offset) + PENDING items/small-eye/promise.
- Same file passed as `--previous`: identical-cover FAIL (a grid
  of repeats reads as one video reposted); near-duplicates by
  dHash ≤6/64 are REVIEW.
- Missing file: input error, exit 2.

# Reference-pack acceptance — worked rows (2026-12-24, media 第8弾)

Synthetic pack (generated test images, no new media generation for
production). Pack CSV: `order,path,role,borrow,eye`.

```
$ python3 scripts/reference_pack_acceptance.py pack.csv --expect-first nearest-cell
PASS    slot 1: 720x1280 display, role=nearest-cell
PASS    slot 2: 720x1280 display, role=anchor
PASS    slot 3: 720x1280 display, role=outfit
REVIEW  slot 4: 1280x720 display, role=background; aspect 1.78 vs target 0.56 (9:16) ...
FAIL    slot 5: byte-identical to slot 2: a wasted slot that double-weights one image; ...
PENDING slot 6: no eye check ...; near-duplicate of slot 2 (dHash distance 0) ...
FAIL    slot 7: 200x356 display, role=prop; short side 200px < 256px floor ...
FAIL    slot 8: eye ng; 1280x720 display, role=lighting; EXIF orientation 6 ...
REVIEW  slot 9: 720x1280 display, role=sketch; near-flat image ...
PASS=3 REVIEW=2 PENDING=1 FAIL=3   (exit 1)
```

Reading: slot 5 was labelled "hairstyle" but is a byte copy of the
anchor — the label lied, the hash caught it. Slot 6 is a resized
re-save of the same anchor (dHash distance 0) with no eye check.
Slot 8's display size is 1280x720 after EXIF transpose although the
stored pixels are 720x1280 — exactly the sideways-conditioning trap.

Clean 3-slot pack (nearest-cell / anchor / outfit, all borrow text
and eye ok): PASS=3, exit 0. A pack whose orders are not 1..N FAILs
at pack level even when the single row PASSes: the handed-over
order must be reconstructable from the plan.

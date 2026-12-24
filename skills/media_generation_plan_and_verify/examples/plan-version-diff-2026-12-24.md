# Plan version diff — worked example (2026-12-24, media第9弾)

Synthetic plan change: reference pack v3→v4, telop cap 4→6 cps,
mood note reworded (declared `wording`), music track added.
Script read, caption wording unchanged.

Plan old (`key,value,class`): prompt.face / refs.pack=pack_v3 /
script.line1 / telop.max_cps=4 / caption.required=全部AI /
delivery.width=720 / note.mood="quiet night".
Plan new: refs.pack=pack_v4, telop.max_cps=6,
note.mood="calm quiet night" (wording), music.track added.

Acceptance (`item,depends_on,verdict`) and result:

```
plan fingerprint old=6564fabc11d0 new=307421d2ac75
CHANGED note.mood [wording]: 'quiet night' -> 'calm quiet night'
CHANGED refs.pack [behavior]: 'pack_v3' -> 'pack_v4'
CHANGED telop.max_cps [behavior]: '4' -> '6'
ADDED   music.track: 'hand-added later'
STALE  face-match (was PASS) - depends on changed/added/removed ['refs.pack']; re-verify
CARRY  script-read (was PASS) - all dependencies unchanged
STALE  telop-readability (was PASS) - depends on changed/added/removed ['telop.max_cps']; re-verify
CARRY  caption-wording (was PASS) - all dependencies unchanged
OPEN   delivery-size (was PENDING) - verdict PENDING under old plan; still open
REVIEW mood-eye (was PASS) - wording-only change ['note.mood']; human confirms no behaviour change before carrying
STALE  overall-eye (was PASS) - depends on changed/added/removed ['music.track', 'refs.pack', 'telop.max_cps']; re-verify
REVIEW untraced-item (was PASS) - no depends_on declared; untraced verdict cannot carry
RETIRED old-item: history only, not counted
CARRY=2 STALE=3 REVIEW=2 OPEN=1 RETIRED=1   (exit 1)
```

Reading: only the two verdicts whose plan keys did not move carry.
The face PASS was earned against pack_v3, so pack_v4 makes it
history, not evidence. Loosening telop.max_cps 4→6 also stales
the readability PASS — the old verdict tested the stricter rule,
and carrying it would silently approve cues never checked at 6.
The wording change is not auto-carried: a human confirms the
rewording changed no behaviour. `music.track` is covered here
only because overall-eye depends on `*`; without that row it
would print as an uncovered change (verified separately, along
with a dangling dependency on a key in neither plan → REVIEW).
Identical plans fingerprint identically and clean PASSes carry
(exit 0); a duplicate plan key is an input error (exit 2).

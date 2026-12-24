# Defect regression acceptance (media 第10弾, 2026-12-24)

Synthetic defect log modelled on this team's real defect shapes
(scale jump, chevron direction, blank caption, face drift, untagged
colour, missing music). Run:

```
python3 scripts/defect_regression.py defects.csv --current-version v8
```

```
PASS    D1-scale-jump [transition/major x2] clear via scale continuity measured (both, streak 2)
FAIL    D2-chevron-direction [transition/major x1] RECURRED in current version
FAIL    D3-caption-blank [caption/critical x3] no regression check item (uncovered)
REVIEW  D4-face-other-person [face/critical x4] repeat offender x4: one clear is provisional, need streak>=2 (now 1)
PENDING D5-colour-untagged [delivery/minor x1] clear evidence is for v7, not v8 (confirmation != regression)
PENDING D6-music-missing [audio/major x1] check not run on current version: audio segment ear
RETIRED D7-old-typo [telop/minor x1] retired: fixed in template
SUMMARY PASS=1 REVIEW=1 PENDING=2 FAIL=2 RETIRED=1   (exit 1)
```

Clean log (2 defects, both clear on v8): PASS=2, exit 0.
Hotspot log (3/3 active defects in `face`, all clear): PASS=3 but
HOTSPOT line, exit 1 — clustering asks for neighbour checks
(adjacent cuts/roles), not only the original ticket.
Duplicate defect id: input error, exit 2.

# Face acceptance item: def4 + eye (第2弾, 2026-12-22)

The acceptance list carries one face item per cut/set, written at plan
time: series, reference set/cell used, def4 best/diff to be measured,
eye judgement to be recorded. Close-out fills both numbers and eye;
neither alone closes the item.

Worked rows (from recorded team cases, 2026-12-16):

| id | series | best | diff | eye | verdict |
|---|---|---|---|---|---|
| T-IMG-01-like | A | 0.644–0.790 range, avg diff +0.040 | +0.040 | 似てる | PASS — eye and number agree, own series 10/10 |
| T-IMG-02-like | C | — | -0.050 avg, all negative | 似てる (same person, same shoot by eye) | REVIEW — divergence; eye is final, best/diff stay as record, do not declare the method failed on numbers alone |
| cute-not-identity | any | high | >0 | 似てないけど可愛い | REVIEW — cute is not identity; never auto-pass |
| bad-eye | any | high | >0 | ダメ | FAIL — eye final, diff ignored |
| unjudged | any | measured | >0 | (none) | PENDING — measurement alone cannot pass |

Batch close-out reports the counts the same way every time:
measured N, diff-positive X/N, diff-max series breakdown, eye
judgements received Y/N, divergences listed by id. Example shape
(C58, 2026-12-22): 232 measured, own-series diff-positive 208/232,
diff-max A138/C45/FC28/B11/YF10, eye judgement pending — so the set
is PENDING, not passed, however good 208/232 looks.

Run: `python3 scripts/face_acceptance.py measurements.csv`
(columns id,series,best,diff,eye). Exit 1 on any FAIL, 2 on
REVIEW/PENDING only, 0 when all PASS.

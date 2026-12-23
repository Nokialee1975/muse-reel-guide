# Mixed speaker/language segment plan (第6弾, 2026-12-22)

Synthetic segment table (start, end, speaker, planned, detected, text),
run through `scripts/segment_plan.py`. No audio was generated.

Case 1 — planned ja/en with a short detected-ko blip and an overlap:
6 segments grouped into 4 decode runs (A/ja, A/ko, B/en, A/ja), each
run decoded pinned to its language with
`condition_on_previous_text=False` at switches. Three REVIEWs, exit 1:

- planned ja but detected en (4.20-6.00): decode pinned to ja and
  compare; detection never overrides a known script language silently.
- overlap 10.50-11.00 (B/A, 0.50s): word attribution ambiguous inside
  overlap; flag words there instead of assigning by max overlap.
- 0.50s detected ko unlike neighbours: language ID under 1s is
  unreliable; inherit the neighbour language or listen before giving
  it its own run.

Case 2 — clean planned ja then en: 2 runs, FAIL=0 REVIEW=0, exit 0.
A short *planned* foreign line (1.80s en) is not flagged: the
short-run guard applies only to detected language.

Case 3 — all detected, isolated 1.50s en run inside ja: REVIEW
(isolated detected run < 3s; possible misdetection on monolingual
audio), exit 1.

Rule of thumb: one decode call per speaker/language run, language
pinned per run. A single call over a mixed file either pins one
language (masking the rest — every segment reports the pinned code)
or lets each ~30s window pick one language for everything in it.

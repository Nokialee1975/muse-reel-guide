# Loudness acceptance — worked rows (2026-12-24, media第16弾)

Synthetic files (ffmpeg pink noise / sine), measured on the
delivered file with `scripts/loudness_acceptance.py`. Target
-14 LUFS unless stated.

| Case | Integrated | True peak | Verdict |
|---|---|---|---|
| Clean noise, gain set to target, `--ear ok` | -14.0 LUFS | -3.8 dBTP | PASS exit 0 (LRA/PLR NOTE) |
| Same file, no `--ear` | -14.0 | -3.8 | PENDING ear, exit 1 |
| Hot limited noise (+12 dB into limiter) | -9.6 (+4.4 LU) | -2.0 | FAIL integrated: platform turns it down, limiting spent for nothing |
| Quiet noise | -34.7 (-20.7 LU) | -25.0 | FAIL integrated: quieter is not turned up; fix NOTE says linear +20.7 dB reaches target (TP -4.3) |
| Sine driven to full scale | -0.1 | -0.1 dBTP | FAIL integrated + FAIL true-peak + REVIEW PLR 0.0 |
| Silence | -inf | — | FAIL integrated |
| 70 s speech, quiet half + loud half | -14.0 (gating hides the quiet half) | -2.8 | FAIL LRA 20.8 LU: integrated PASS does not mean followable |
| Voice stem -14.0 + music stem -29.0 | gap 15.0 LU | — | PASS balance |
| Voice stem -14.0 + music stem -20.0 | gap 6.0 LU | — | FAIL balance: bed masks consonants |
| Dialogue+music declared, no stems | — | — | PENDING balance (never inferred from the mix) |
| No audio stream, `--declare-audio` | — | — | FAIL audio |
| No audio stream, undeclared | — | — | PENDING audio |
| Missing file | — | — | ERROR exit 2 |

Notes:

- The 70 s case is the trap this check exists for: BS.1770
  gating drops blocks >10 LU under the rest, so a file that is
  half inaudible still integrates to exactly -14.0. LRA (only
  meaningful >=60 s) is what catches it; under 60 s LRA is a
  NOTE, per EBU short-form guidance.
- Fix arithmetic: when TP + (target - I) <= -1.0, one linear
  gain reaches target — two-pass loudnorm `linear=true` with
  the measured values, then re-measure the written file.
  Otherwise reaching target needs limiting/dynamic processing:
  a mix decision (REVIEW), not a volume knob. One-pass
  loudnorm is dynamic, can pump, and leaks 192 kHz into the
  output; its `output_*` JSON values are predictions, never
  the acceptance measurement.
- Balance gaps are stem-to-stem (voice vs music as mixed, same
  timeline): 12-18 LU under voice PASS, <8 FAIL, >25 REVIEW.

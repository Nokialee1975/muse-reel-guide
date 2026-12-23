# Normalization profile ja-v1 — synthetic runs (2026-12-22, 第7弾)

All cases synthetic; no new audio generated. Command form:
`python3 scripts/normalize_score.py --declared-before --script ... --transcript ...`

## 1. Formatting only -> PASS

Script「三千円です。割引は三十パーセント、重さは2キログラム。」vs
transcript「3,000円です、割引は30%、重さは2kg」:
raw CER 70.4%, normalized CER 0.0%, entity numbers [3000, 30, 2] ok,
verdict PASS, exit 0. Transformations counted per side
(kanji-number x2, unit:パーセント->%, unit:キログラム->kg, ...).

## 2. Wrong amount at low CER -> FAIL

「料金は三千円で、開始は午後3時です」vs「料金は8000円で、開始は午後3時です」:
normalized CER only 5.6%, but entity check FAIL
(script [3000, 3] vs transcript [8000, 3]), exit 1.
午後 time also flagged REVIEW (12h/24h not normalized away).

## 3. Profile not declared before -> exploratory

「三千円です」vs「3000円です」without `--declared-before`:
normalized 0.0%* shown, verdict REVIEW, exit 1. A profile chosen after
seeing the transcript is not a pass.

## 4. Fillers kept by default

「静かな夜が好きなの」vs「えー、静かな夜が好きなの」: normalized CER
22.2% REVIEW (filler may be generator speech). With declared
`--drop-fillers`: 0.0% PASS, filler removal counted in transformations.

## 5. Counters and kana

「一人がギターを弾く」both sides: PASS; 一人 is not rewritten to 1人
(counter readings are not guessed), katakana->hiragana counted.

## 6. Decimal point is meaning

「1.5キログラムで¥3,000です」vs「15kgで3000円です」: normalized CER
7.7% but entity FAIL ([1.5, 3000] vs [15, 3000]), exit 1. First test
run collapsed 1.5->15 by stripping the point; fixed and re-tested —
the decimal point between digits is never punctuation-removed.

## 7. Ambiguous forms flagged, not rewritten

「午後3時に3キロ走る」vs「15時に3キロ走る」: entity FAIL plus REVIEW
flags for 午後 time and bare キロ (kg/km ambiguous), exit 1.

# Audio per segment: worked example (第5弾, 2026-12-22)

Synthetic 14 s WAV (no generation): speech-like bursts, true silence,
continuous tone, dead air, low hum, quiet bursts. Plan CSV written
before measuring, as in real use:

```csv
segment,start,end,expect,ear
S1,0,3,speech,ok
S2,3,5,silence,
S3,5,8,music,
S4,8,10,speech,ok
S5,10,12,silence,
S6,12,14,speech,ok
```

`python3 scripts/audio_segment_acceptance.py segtest.wav segtest.csv`
(exit 1):

```text
S1 0.00- 3.00 speech  PASS    rms=-15.0dB peak=-10.5dB active=0.75
S2 3.00- 5.00 silence PASS    rms=-infdB  peak=-infdB  active=0.00
S3 5.00- 8.00 music   PENDING rms=-15.1dB peak=-12.0dB active=1.00
S4 8.00-10.00 speech  FAIL    rms=-infdB  peak=-infdB  active=0.00
S5 10.00-12.00 silence FAIL   rms=-37.0dB peak=-34.0dB active=1.00
S6 12.00-14.00 speech  REVIEW rms=-38.4dB peak=-34.0dB active=0.78
summary: PASS=2 FAIL=2 REVIEW=1 PENDING=1 of 6
```

What each verdict teaches:

- S3 is the point of the design: level is healthy, but RMS cannot
  tell music from speech or the right line from a wrong one, so
  without an ear check it stays PENDING. Numbers close absence
  (S2) and dead air (S4); identity needs ears (or a transcript
  check, transcribe_spoken_audio).
- S5: a -37 dB hum is not silence. If that hum is the room's noise
  floor everywhere, argue the threshold from the measured floor of
  a known-quiet segment and re-run with `--silence-pass-db` /
  `--silence-fail-db` — record the values used, do not silently
  widen until it passes.
- S6: present but quiet is REVIEW, not PASS/FAIL: audibility is a
  judgement against the neighbouring segments, so report its RMS
  next to theirs.
- Edges were guard-trimmed 0.10 s each side (default), so S1's
  tail cannot fail S2. A segment too short after trimming is
  PENDING, not measured on its neighbours.

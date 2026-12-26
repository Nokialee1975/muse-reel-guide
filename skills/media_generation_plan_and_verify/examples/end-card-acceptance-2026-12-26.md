# End-card acceptance — worked rows (2026-12-26, media第20弾)

Expected series ギタリストあるある, handle @guitarist.aruaru,
disclosure （全部AI） required, short-form platform.

```csv
card_id,duration_sec,card_start_sec,card_end_sec,entrance_sec,exit_sec,transition,lines,series_label,handle,disclosure,cta_count,last_speech_end_sec,audio_end_sec,audio_fade_sec,final_frame_is_card,text_x0,text_y0,text_x1,text_y1,eye
clean,20,16.5,20,0.4,0.3,fade,ギタリスト|あるある。|全部AI|@guitarist.aruaru,ギタリストあるある,@guitarist.aruaru,yes,1,16.2,20,0.5,yes,0.15,0.30,0.85,0.70,ok
flash,20,19.2,20,0.4,0.2,cut,ギタリスト|あるある。|全部AI|@guitarist.aruaru|次回も見てね|フォローしてね,ギタリストあるある,@guitarist.aruaru,yes,3,19.8,20,0,yes,0.10,0.20,0.97,0.85,ok
wrong,15,9,14.2,0.3,0.3,,ギタリスト|あるある。,業者デトックス,@gdeto_x,no,,8.5,8.8,0.2,no,,,,,
pad,12,5,12,0.3,0,slide,ギタリスト|あるある。|全部AI|@guitarist.aruaru,ギタリストあるある,@guitarist.aruaru,yes,1,4.8,12,0.5,yes,0.15,0.30,0.85,0.70,ok
```

Result: `FAIL=2 REVIEW=1 PASS=1`, exit 1.

- `clean` PASS — hold 3.50s, stable 2.80s after the 0.4s entrance
  and 0.3s exit; 4 lines / 21.5 weighted chars need 2.59s stable,
  so the card can be read to the end. Speech ends before the card,
  audio fades out, the literal final frame is the card, text sits
  clear of the platform UI zone.
- `flash` FAIL — the same card squeezed into the last 0.8s with two
  extra CTA lines (6 lines, 34.5 weighted chars, 3.67s required)
  leaves 0.20s stable: a flicker. Speech also runs 0.6s into it,
  audio is cut at full level, 3 CTAs compete, and the text bbox
  reaches into the bottom/right UI zone. The fix is a longer hold
  or fewer lines, never smaller type.
- `wrong` FAIL — another series' card shipped on this video
  （業者デトックス / @gdeto_x against the expectation), disclosure
  missing, card ends 0.8s before the video does and the final frame
  is not the card (the paused player shows trailing frames), audio
  dies before the card starts, and transition / CTA count / text
  bbox / eye are all undeclared. Identity mismatches are FAIL, not
  taste: the wrong card is a wrong delivery.
- `pad` REVIEW — a correct card held 7.0s of a 12s video (58%).
  Readable is not the same as proportionate; on short-form the
  excess hold is padding the viewer sits through.

Clean case: the `clean` row alone → `PASS=1`, exit 0. The same row
under `--platform youtube_endscreen` → FAIL (a 20s video gets no
YouTube end screen at all, and a 3.5s hold is under the 5s element
window): the platform window is part of the plan, not an upload-time
surprise. Zero rows → PENDING, or NOTE with `--no-end-card`.
Duplicate card_id and a missing file → exit 2.

Lesson: budget the card inside the edit (entrance + stable reading
time + exit), keep one primary action and the series identity exact,
and check the literal final frame — that is the frame a finished
player keeps showing.

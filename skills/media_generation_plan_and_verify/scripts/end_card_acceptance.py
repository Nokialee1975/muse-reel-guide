#!/usr/bin/env python3
"""Acceptance check for the end card (closing card) of a generated video.

Usage: end_card_acceptance.py cards.csv
       [--expected-series TEXT] [--expected-handle TEXT]
       [--require-disclosure] [--platform short|youtube_endscreen]
       [--no-end-card]

The end card is the last thing read and the frame a paused / finished
player keeps showing, so it is closed on its own: how long the final
frame actually holds still, whether its text can be read to the end
inside that hold, how the body hands over to it, and whether the
series label / handle / disclosure on it are the ones this series
ships. (Telop cues during the body are 第6弾, the cover image 第15弾,
the opening hook 第17弾; this is only the closing card.)

cards.csv columns: card_id,duration_sec,card_start_sec,card_end_sec,
  entrance_sec,exit_sec,transition,lines,series_label,handle,
  disclosure,cta_count,last_speech_end_sec,audio_end_sec,
  audio_fade_sec,final_frame_is_card,text_x0,text_y0,text_x1,text_y1,eye
  lines: card text lines separated by | (as rendered, top to bottom).
  transition cut|fade|dissolve|slide|zoom. disclosure yes|no.
  final_frame_is_card yes|no: is the literal last frame the card
  (not black, not a trailing body frame)? text_* : normalised bbox
  of all card text. eye ok|ng (watched at phone size, incl. paused
  on the final frame).

Checks:
- Hold arithmetic: hold = card_end - card_start; stable hold =
  hold - entrance - exit (text still animating in, or already fading
  out, is not readable time). Card ending before the video ends is
  REVIEW (trailing frames after the card), ending past the duration
  FAIL. Hold <1.0s FAIL (a flicker, not a card); entrance >0.8s
  REVIEW (the card spends its life arriving); stable <1.0s FAIL.
- Reading time: required stable = max(1.5, 0.8 + weighted_chars/12),
  weighted full-width 1 / half-width 0.5, over all lines. This is a
  static card with nothing competing for attention, so it is faster
  than subtitle speed (第6弾), but a name+handle card still needs
  ~2s and a card carrying a notice/CTA 3s+. Stable under 70% of
  required FAIL, under required REVIEW: cut lines or lengthen the
  hold, never shrink the type to fit. >5 lines REVIEW, a line over
  20 weighted chars REVIEW, a duplicated line REVIEW, no lines
  declared PENDING.
- Proportion: on short-form, a hold over both 5s and 25% of the
  video is REVIEW (padding the viewer sits through; retention dies
  there, not at the body). --platform youtube_endscreen instead
  applies the platform window: video <25s FAIL (no end screen at
  all), card starting before the last 20s FAIL, hold <5s REVIEW
  (below the element window), >4 CTA elements FAIL.
- Handover: transition undeclared PENDING. Speech ending more than
  0.2s after the card starts REVIEW (talking over the card / cut
  mid-sentence), speech ending after the card ends FAIL. Audio
  ending before the card starts REVIEW (the whole card is dead air
  unless declared intentional elsewhere), audio cut at full level
  with no fade REVIEW (click / abrupt stop). Undeclared speech /
  audio ends are NOTE, not PASS evidence.
- Identity: --expected-series / --expected-handle mismatch FAIL
  (the wrong series card shipped), missing label/handle PENDING
  when an expectation is given. Across several rows, differing
  series_label or handle is REVIEW (series drift) even without an
  expectation. --require-disclosure with disclosure != yes FAIL
  (e.g. the 全部AI line missing); cta_count >2 REVIEW (choice
  dilution), undeclared PENDING.
- Final frame & safe area: final_frame_is_card=no FAIL (the paused
  player shows black / a body frame, not the card), undeclared
  PENDING. Text bbox reaching into the platform UI zone (bottom
  past 0.78, right past 0.94, top above 0.04) REVIEW; bbox
  undeclared PENDING.
- eye ok required (phone size, and paused on the last frame);
  missing PENDING, ng FAIL. Duplicate card_id is an input error
  (exit 2). Zero rows PENDING unless --no-end-card declares the
  video intentionally ends on the body.

Exit 0 = all PASS/NOTE, 1 = any FAIL/REVIEW/PENDING, 2 = bad input.
"""
import argparse
import csv
import sys
import unicodedata

VERDICTS = ("FAIL", "PENDING", "REVIEW", "PASS", "NOTE")
TRANSITIONS = {"cut", "fade", "dissolve", "slide", "zoom"}


def fnum(row, key):
    v = (row.get(key) or "").strip()
    if not v:
        return None
    try:
        return float(v)
    except ValueError:
        return None


def weighted_len(s):
    return sum(1.0 if unicodedata.east_asian_width(c) in "WF" else 0.5
               for c in s if not c.isspace())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cards")
    ap.add_argument("--expected-series")
    ap.add_argument("--expected-handle")
    ap.add_argument("--require-disclosure", action="store_true")
    ap.add_argument("--platform", choices=("short", "youtube_endscreen"),
                    default="short")
    ap.add_argument("--no-end-card", action="store_true")
    args = ap.parse_args()

    try:
        with open(args.cards, newline="", encoding="utf-8") as fh:
            cards = list(csv.DictReader(fh))
    except OSError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    ids = [(c.get("card_id") or "").strip() for c in cards]
    if len(ids) != len(set(ids)) or "" in ids:
        print("error: duplicate or empty card_id", file=sys.stderr)
        return 2

    results = []
    if not cards:
        if args.no_end_card:
            results.append(("NOTE", "(none)",
                            ["video declared to end on the body, no end card"]))
        else:
            results.append(("PENDING", "(none)",
                            ["no end card declared; pass --no-end-card if the "
                             "video intentionally ends on the body"]))

    series_seen = {}
    handle_seen = {}
    for c in cards:
        cid = (c.get("card_id") or "").strip()
        notes, verdict = [], "PASS"

        def flag(level, msg):
            nonlocal verdict
            notes.append(msg)
            if VERDICTS.index(level) < VERDICTS.index(verdict):
                verdict = level

        dur = fnum(c, "duration_sec")
        start, end = fnum(c, "card_start_sec"), fnum(c, "card_end_sec")
        if dur is None or start is None or end is None or dur <= 0:
            print(f"error: {cid} missing duration_sec/card_start_sec/card_end_sec",
                  file=sys.stderr)
            return 2
        hold = end - start
        if hold <= 0:
            flag("FAIL", f"card hold {hold:.2f}s (end <= start)")
        if end > dur + 0.05:
            flag("FAIL", f"card ends {end:.2f}s past video duration {dur:.2f}s")
        elif end < dur - 0.1:
            flag("REVIEW", f"card ends {dur - end:.2f}s before the video does; "
                           f"trailing frames after the card")
        if 0 < hold < 1.0:
            flag("FAIL", f"hold {hold:.2f}s < 1.0s is a flicker, not a card")

        entrance = fnum(c, "entrance_sec") or 0.0
        exit_ = fnum(c, "exit_sec") or 0.0
        if entrance > 0.8:
            flag("REVIEW", f"entrance {entrance:.2f}s: the card spends its life arriving")
        stable = hold - entrance - exit_
        notes.append(f"hold {hold:.2f}s, stable {stable:.2f}s")
        if hold > 0 and stable < 1.0:
            flag("FAIL", f"stable hold {stable:.2f}s < 1.0s after entrance/exit")

        lines = [ln.strip() for ln in (c.get("lines") or "").split("|") if ln.strip()]
        if not lines:
            flag("PENDING", "card lines undeclared; reading time cannot be checked")
        else:
            total = sum(weighted_len(ln) for ln in lines)
            required = max(1.5, 0.8 + total / 12)
            notes.append(f"{len(lines)} lines, {total:.1f} weighted chars, "
                         f"required stable {required:.2f}s")
            if stable < required * 0.7:
                flag("FAIL", f"stable {stable:.2f}s << required {required:.2f}s; "
                             f"cut lines or lengthen the hold, do not shrink type")
            elif stable < required:
                flag("REVIEW", f"stable {stable:.2f}s < required {required:.2f}s "
                               f"to read the card to the end")
            if len(lines) > 5:
                flag("REVIEW", f"{len(lines)} lines on an end card; it is read in "
                               f"seconds, not studied")
            for ln in lines:
                if weighted_len(ln) > 20:
                    flag("REVIEW", f"line over 20 weighted chars: {ln!r}")
            if len(set(lines)) != len(lines):
                flag("REVIEW", "duplicated line on the card")

        if args.platform == "youtube_endscreen":
            if dur < 25:
                flag("FAIL", f"video {dur:.1f}s < 25s: no YouTube end screen at all")
            if start < dur - 20:
                flag("FAIL", f"card starts {dur - start:.1f}s before the end; "
                             f"end-screen window is the last 20s")
            if 0 < hold < 5:
                flag("REVIEW", f"hold {hold:.2f}s < 5s element window")
        elif hold > 5 and hold > 0.25 * dur:
            flag("REVIEW", f"hold {hold:.2f}s is {hold / dur:.0%} of a {dur:.1f}s "
                           f"video; padding, not a card")

        transition = (c.get("transition") or "").strip().lower()
        if not transition:
            flag("PENDING", "transition undeclared (cut/fade/dissolve/slide/zoom)")
        elif transition not in TRANSITIONS:
            flag("REVIEW", f"unknown transition {transition!r}")

        speech_end = fnum(c, "last_speech_end_sec")
        if speech_end is None:
            notes.append("last_speech_end undeclared (handover not evidenced)")
        elif speech_end > end:
            flag("FAIL", f"speech ends {speech_end:.2f}s, after the card ends "
                         f"{end:.2f}s")
        elif speech_end > start + 0.2:
            flag("REVIEW", f"speech runs {speech_end - start:.2f}s into the card; "
                           f"talking over it / cut mid-sentence")

        audio_end = fnum(c, "audio_end_sec")
        audio_fade = fnum(c, "audio_fade_sec")
        if audio_end is None:
            notes.append("audio_end undeclared (audio tail not evidenced)")
        else:
            if audio_end < start:
                flag("REVIEW", f"audio ends {start - audio_end:.2f}s before the card; "
                               f"the whole card is dead air")
            if audio_fade is not None and audio_fade <= 0 and audio_end >= dur - 0.05:
                flag("REVIEW", "audio cut at full level at the end, no fade "
                               "(click / abrupt stop)")

        series = (c.get("series_label") or "").strip()
        handle = (c.get("handle") or "").strip()
        if args.expected_series:
            if not series:
                flag("PENDING", "series_label missing against an expectation")
            elif series != args.expected_series:
                flag("FAIL", f"series_label {series!r} != expected "
                             f"{args.expected_series!r}; wrong series card shipped")
        if args.expected_handle:
            if not handle:
                flag("PENDING", "handle missing against an expectation")
            elif handle != args.expected_handle:
                flag("FAIL", f"handle {handle!r} != expected "
                             f"{args.expected_handle!r}")
        if series:
            if series_seen and series not in series_seen:
                flag("REVIEW", f"series_label {series!r} differs from "
                               f"{sorted(series_seen)} in this batch (series drift)")
            series_seen[series] = cid
        if handle:
            if handle_seen and handle not in handle_seen:
                flag("REVIEW", f"handle {handle!r} differs from "
                               f"{sorted(handle_seen)} in this batch (series drift)")
            handle_seen[handle] = cid

        disclosure = (c.get("disclosure") or "").strip().lower()
        if args.require_disclosure and disclosure != "yes":
            flag("FAIL", "required disclosure line missing from the card")

        cta = fnum(c, "cta_count")
        if cta is None:
            flag("PENDING", "cta_count undeclared")
        elif args.platform == "youtube_endscreen" and cta > 4:
            flag("FAIL", f"{int(cta)} CTA elements > 4 platform maximum")
        elif cta > 2:
            flag("REVIEW", f"{int(cta)} CTAs on one card; choice dilution, "
                           f"pick one primary action")

        final = (c.get("final_frame_is_card") or "").strip().lower()
        if final == "no":
            flag("FAIL", "final frame is not the card; the paused player shows "
                         "black / a body frame")
        elif final != "yes":
            flag("PENDING", "final_frame_is_card unconfirmed")

        box = [fnum(c, k) for k in ("text_x0", "text_y0", "text_x1", "text_y1")]
        if any(b is None for b in box):
            flag("PENDING", "text bbox undeclared; platform-UI overlap cannot be checked")
        else:
            x0, y0, x1, y1 = box
            if y1 > 0.78 or x1 > 0.94 or y0 < 0.04:
                flag("REVIEW", f"text bbox {box} reaches into the platform UI zone "
                               f"(bottom 0.78 / right 0.94 / top 0.04)")

        eye = (c.get("eye") or "").strip().lower()
        if eye == "ng":
            flag("FAIL", "eye ng")
        elif eye != "ok":
            flag("PENDING", "eye unconfirmed (phone size, incl. paused on the "
                            "final frame)")

        results.append((verdict, cid, notes))

    counts = {k: 0 for k in VERDICTS}
    for verdict, label, notes in results:
        counts[verdict] += 1
        print(f"{verdict:7s} {label}" + (": " + "; ".join(notes) if notes else ""))
    print(" ".join(f"{k}={counts[k]}" for k in VERDICTS if counts[k]))
    return 0 if counts["FAIL"] == counts["REVIEW"] == counts["PENDING"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""ASR segment-timestamp integrity acceptance (transcribe 第17弾).

Segment times are decoder predictions, not measurements: Whisper emits
timestamp tokens alongside text, so a plausible transcript can sit on a
displaced time axis, especially after long non-speech spans, and a
hallucinated segment gets a plausible-looking time. This screen closes
the *structural* layer only -- monotonicity, bounds against the media
duration, overlaps, word times inside their segment, text density
against segment length, and speech coverage. It cannot prove the
times are right; that is ear spot-checks (and 第8弾 word sync /
forced alignment when subtitle grade is needed).

Input: transcribe_audio.py JSON ({"duration":..., "segments":[...]})
or a bare list of {"start","end","text","words"?} objects.

  segment_timestamp_acceptance.py result.json [--duration SEC]
      [--expect-speech] [--min-coverage 0.5] [--allow-overlap]
      [--ear ok|ng]

FAIL:    negative start, end <= start, starts out of order, segment
         ending >0.5s past the media duration, word times running
         backwards or >0.3s outside their segment, >25 chars/sec
         (timestamps compressed onto text that cannot fit), empty
         result under --expect-speech, coverage under half the
         declared --min-coverage, ear ng.
REVIEW:  overlap between consecutive segments (chunk-merge duplicate
         or displaced axis; declare --allow-overlap only for a schema
         that really keeps overlapping speech), end up to 0.5s past
         duration, segment longer than the 30s decoder window (spans
         pauses, inner timing is fiction), 15-25 chars/sec, very short
         segment carrying long text, exact duplicate segment, word
         times slightly outside the segment, head/tail gaps and low
         coverage under --expect-speech (missing head/tail or drift).
PENDING: no duration known (bounds and coverage unchecked), REVIEW
         items not yet ear-checked. REVIEW closes only with --ear ok
         after listening at the flagged windows, never by sorting or
         clamping the numbers until they look tidy -- that destroys
         the evidence of which run produced them.
"""
import argparse
import json
import math
import sys


def load(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, list):
        return None, data
    if isinstance(data, dict) and isinstance(data.get("segments"), list):
        return data.get("duration"), data["segments"]
    raise ValueError("expected transcribe_audio.py JSON or a segment list")


def num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) \
        and math.isfinite(v)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--duration", type=float)
    ap.add_argument("--expect-speech", action="store_true",
                    help="speech is expected across the clip: head/tail "
                         "gaps and low coverage become findings")
    ap.add_argument("--min-coverage", type=float, default=0.5)
    ap.add_argument("--allow-overlap", action="store_true")
    ap.add_argument("--ear", choices=["ok", "ng"])
    a = ap.parse_args()

    try:
        file_duration, segs = load(a.file)
    except (OSError, ValueError) as e:
        print(f"ERROR: cannot read segments: {e}")
        return 2
    duration = a.duration if a.duration is not None else file_duration
    if duration is not None and not (num(duration) and duration > 0):
        print("ERROR: duration must be a positive number")
        return 2

    fails, reviews, pending, notes = [], [], [], []

    if not segs:
        if a.expect_speech:
            fails.append("no segments but speech was expected "
                         "(empty decode or VAD ate the clip)")
        else:
            pending.append("no segments and no --expect-speech: silence "
                           "and a failed decode look identical here")
    seen = {}
    prev = None
    covered = []
    for i, s in enumerate(segs):
        if not isinstance(s, dict) or not num(s.get("start")) \
                or not num(s.get("end")):
            print(f"ERROR: segment {i} lacks numeric start/end")
            return 2
        start, end = float(s["start"]), float(s["end"])
        text = str(s.get("text", "")).strip()
        tag = f"seg{i} [{start:.2f}-{end:.2f}]"
        if start < 0:
            fails.append(f"{tag}: negative start")
        if end <= start:
            fails.append(f"{tag}: end <= start")
        if duration is not None and end > duration + 0.5:
            fails.append(f"{tag}: ends {end - duration:.2f}s past media "
                         f"duration {duration:.2f}s (other cut, or a "
                         "hallucinated tail placed after the audio)")
        elif duration is not None and end > duration + 0.05:
            reviews.append(f"{tag}: ends {end - duration:.2f}s past "
                           "duration (rounding, or slight drift)")
        if prev is not None:
            if start < prev[0] - 1e-9:
                fails.append(f"{tag}: starts before previous segment "
                             f"start {prev[0]:.2f} (out of order; do not "
                             "just sort -- find which run merged wrong)")
            elif start < prev[1] - 0.02 and not a.allow_overlap:
                overlap = prev[1] - start
                msg = (f"{tag}: overlaps previous segment by "
                       f"{overlap:.2f}s (chunk-merge duplicate or "
                       "displaced axis)")
                (fails if overlap > 1.0 else reviews).append(msg)
        span = end - start
        if span > 30.0:
            reviews.append(f"{tag}: {span:.1f}s segment exceeds the 30s "
                           "decoder window; it spans pauses and its "
                           "inner timing is not evidence")
        if text and span > 0:
            cps = len(text) / span
            if cps > 25:
                fails.append(f"{tag}: {cps:.0f} chars/sec cannot be "
                             "spoken; timestamps are compressed")
            elif cps > 15:
                reviews.append(f"{tag}: {cps:.0f} chars/sec is faster "
                               "than speech; check the boundaries by ear")
        if not text:
            reviews.append(f"{tag}: empty text with a time span "
                           "(dropped words or a silence segment)")
        key = (round(start, 3), round(end, 3), text)
        if key in seen:
            reviews.append(f"{tag}: exact duplicate of seg{seen[key]} "
                           "(overlapping chunks both kept)")
        seen[key] = i
        words = s.get("words")
        if isinstance(words, list) and words:
            wprev = None
            for j, w in enumerate(words):
                if not isinstance(w, dict) or not num(w.get("start")) \
                        or not num(w.get("end")):
                    print(f"ERROR: seg{i} word {j} lacks numeric times")
                    return 2
                ws, we = float(w["start"]), float(w["end"])
                if we <= ws:
                    fails.append(f"{tag} word{j}: end <= start")
                if wprev is not None and ws < wprev - 1e-9:
                    fails.append(f"{tag} word{j}: word times run backwards")
                wprev = ws
                outside = max(start - ws, we - end)
                if outside > 0.3:
                    fails.append(f"{tag} word{j}: {outside:.2f}s outside "
                                 "its segment (segment and word axes "
                                 "disagree; one of them is displaced)")
                elif outside > 0.05:
                    reviews.append(f"{tag} word{j}: {outside:.2f}s outside "
                                   "its segment")
        if end > start:
            covered.append((max(start, 0.0), end))
        prev = (start, end)

    if segs and duration is None:
        pending.append("no duration known: end-of-media bounds and "
                       "coverage are unchecked (pass --duration)")
    if segs and duration is not None:
        union = 0.0
        cur = None
        for lo, hi in sorted(covered):
            hi = min(hi, duration)
            if cur is None:
                cur = [lo, hi]
            elif lo <= cur[1]:
                cur[1] = max(cur[1], hi)
            else:
                union += cur[1] - cur[0]
                cur = [lo, hi]
        if cur:
            union += cur[1] - cur[0]
        coverage = union / duration
        notes.append(f"speech coverage {coverage:.0%} "
                     f"({union:.1f}s of {duration:.1f}s), "
                     f"{len(segs)} segments")
        if a.expect_speech:
            head = min(s["start"] for s in segs)
            tail = duration - max(s["end"] for s in segs)
            if head > max(2.0, 0.1 * duration):
                reviews.append(f"first segment starts at {head:.1f}s: "
                               "missing head, or the axis drifted late")
            if tail > max(2.0, 0.1 * duration):
                reviews.append(f"last segment ends {tail:.1f}s before "
                               "the media ends: missing tail, or the "
                               "axis drifted early (long non-speech "
                               "spans do exactly this)")
            if coverage < a.min_coverage / 2:
                fails.append(f"coverage {coverage:.0%} is under half "
                             f"the declared floor {a.min_coverage:.0%}")
            elif coverage < a.min_coverage:
                reviews.append(f"coverage {coverage:.0%} under declared "
                               f"floor {a.min_coverage:.0%}")

    if a.ear == "ng":
        fails.append("ear check ng at the flagged windows")
    elif reviews and a.ear != "ok":
        pending.append("REVIEW items await an ear check at the flagged "
                       "windows (--ear ok closes them)")

    for label, items in (("FAIL", fails), ("REVIEW", reviews),
                         ("PENDING", pending), ("NOTE", notes)):
        for it in items:
            print(f"{label}: {it}")
    if fails:
        verdict = "FAIL"
    elif pending:
        verdict = "PENDING"
    elif reviews and a.ear == "ok":
        verdict = "PASS (REVIEW closed by ear)"
    elif reviews:
        verdict = "REVIEW"
    else:
        verdict = "PASS"
    print(f"verdict: {verdict} (FAIL={len(fails)} REVIEW={len(reviews)} "
          f"PENDING={len(pending)})")
    print("structural screen only: tidy times are not proof the axis "
          "sits on the right audio; spot-check by ear.")
    return 0 if verdict.startswith("PASS") else 1


if __name__ == "__main__":
    sys.exit(main())

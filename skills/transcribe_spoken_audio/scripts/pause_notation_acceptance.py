#!/usr/bin/env python3
"""Silence / pause notation acceptance (transcribe 第22弾).

A gap in a transcript is ambiguous: a real pause, quiet speech the ASR
dropped, inaudible speech, music, or an edit that removed time. Left
unmarked, a long silence reads as continuous speech (or as missing
text); marked with the wrong symbol it claims something false. This
closes the notation layer only: 第2弾 prevents hallucination over
silence, 第17弾 checks segment timestamps, 第18弾 annotates non-speech
events (laughter/music); here the question is whether each measured
gap is written down truthfully and consistently.

Symbols are style-relative and collide across styles: Jefferson (.)
is a micropause <0.2s and (1.2) is timed to tenths; Dresing & Pehl
(.)/(..)/(...) are ~1/2/3s and (12) is whole seconds over 3s; SDH /
caption style uses [silence] for extended absence of audio and an
ellipsis for a short pause or trailing off. So the style is declared
up front, one style per transcript, and a symbol is judged only
inside its style. Displayed durations are rounded to nearest at the
style's unit, never truncated, and tenths are claimed only when the
gap was actually measured (waveform/VAD/ear), not guessed or read off
an ASR segment gap -- an ASR gap can equally be dropped quiet speech.

Input pauses.csv columns:
  id,start_sec,end_sec,position,kind,notation,measured_by,ear,note
  position: within_turn|between_turns|leading|trailing|within_word
  kind: silence|pause|inaudible|omitted|music|unknown
        (silence = heard nothing there; inaudible = something was
         said but cannot be made out; omitted = time was edited out.
         These three must never share a notation.)
  notation: exactly as written, e.g. (.) (1.2) (..) [silence]
            [silence 00:00:10-00:00:14] [pause] … or empty
  measured_by: waveform|vad|ear|asr_gap|guess
  ear: ok|ng| (someone listened across the gap)
Usage:
  pause_notation_acceptance.py pauses.csv --style jefferson|dresing_pehl|sdh|plain
      [--annotate-from 1.0] [--duration SEC] [--segments segments.csv]
      [--transcript FILE] [--no-pauses]
  segments.csv columns: start_sec,end_sec,text (speech; a pause that
  overlaps speech is not silence)
Exit 0 = all PASS/NOTE, 1 = any FAIL/REVIEW/PENDING, 2 = input error.
REVIEW closes only with ear=ok on that row; ear never closes FAIL or
a missing declaration (PENDING).
"""
import argparse, csv, re, sys
from collections import Counter

STYLES = {"jefferson", "dresing_pehl", "sdh", "plain"}
KINDS = {"silence", "pause", "inaudible", "omitted", "music", "unknown"}
POSITIONS = {"within_turn", "between_turns", "leading", "trailing", "within_word"}
MEASURED = {"waveform", "vad", "ear"}

def read_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))

def parse_clock(s):
    p = s.strip().split(":")
    try:
        p = [float(x) for x in p]
    except ValueError:
        return None
    if len(p) == 3: return p[0] * 3600 + p[1] * 60 + p[2]
    if len(p) == 2: return p[0] * 60 + p[1]
    return None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pauses")
    ap.add_argument("--style", default="")
    ap.add_argument("--annotate-from", type=float, default=1.0,
                    help="gaps at/above this many seconds must be annotated")
    ap.add_argument("--duration", type=float, default=None)
    ap.add_argument("--segments", default="")
    ap.add_argument("--transcript", default="")
    ap.add_argument("--no-pauses", action="store_true",
                    help="declare the job has no gap at/above the threshold")
    a = ap.parse_args()
    try:
        rows = read_csv(a.pauses)
        segs = read_csv(a.segments) if a.segments else []
        transcript = open(a.transcript, encoding="utf-8").read() if a.transcript else None
    except OSError as e:
        print(f"error: {e}"); return 2
    ids = [(r.get("id") or "").strip() for r in rows]
    if len(ids) != len(set(ids)) or "" in ids:
        print("error: duplicate or empty id"); return 2
    if not rows:
        if a.no_pauses:
            print("NOTE no pauses at/above threshold (declared)"); return 0
        print("PENDING empty pause ledger: no long gap is a claim; "
              "declare --no-pauses if the job has none"); return 1

    counts = Counter(); results = []
    def emit(label, fail, review, pending, note, ear_ok=False):
        if fail: v = "FAIL"
        elif pending: v = "PENDING"
        elif review and not ear_ok: v = "REVIEW"
        elif review:
            v = "PASS"
            note = note + [f"review closed by ear=ok: {m}" for m in review]
        else: v = "PASS"
        counts[v] += 1
        msgs = fail + pending + (review if v == "REVIEW" else []) + note
        results.append(f"{v} {label}" + (": " + "; ".join(msgs) if msgs else ""))

    style = a.style.strip().lower()
    if style not in STYLES:
        emit("style", [], [], [f"style undeclared/unknown ({a.style!r}): "
             "(.) means <0.2s in Jefferson and ~1s in Dresing & Pehl; "
             "declare --style jefferson|dresing_pehl|sdh|plain"], [])

    speech = []
    for r in segs:
        try:
            speech.append((float(r["start_sec"]), float(r["end_sec"])))
        except (KeyError, TypeError, ValueError):
            print("error: segments.csv needs numeric start_sec,end_sec"); return 2

    parsed = []
    for r in rows:
        g = lambda k: (r.get(k) or "").strip()
        try:
            start, end = float(g("start_sec")), float(g("end_sec"))
        except ValueError:
            emit(g("id"), ["start_sec/end_sec not numeric"], [], [], []); continue
        parsed.append((g("id"), start, end, r))
    parsed.sort(key=lambda x: x[1])

    annotated_min = None; unannotated = []
    for pid, start, end, r in parsed:
        if (r.get("notation") or "").strip() and end - start >= a.annotate_from:
            # sub-threshold marks (Jefferson micropauses) are style, not
            # threshold evidence; compare threshold-driven marks only
            annotated_min = end - start if annotated_min is None else min(annotated_min, end - start)
        else:
            unannotated.append((pid, end - start))

    prev_end = None
    for pid, start, end, r in parsed:
        g = lambda k: (r.get(k) or "").strip()
        gl = lambda k: g(k).lower()
        fail, review, pending, note = [], [], [], []
        dur = end - start
        pos, kind, notation = gl("position"), gl("kind"), g("notation")
        measured, ear = gl("measured_by"), gl("ear")
        label = f"{pid} {start:.2f}-{end:.2f}s ({dur:.2f}s)"

        if dur <= 0:
            fail.append("end <= start: not a gap")
        if start < 0 or (a.duration is not None and end > a.duration + 0.05):
            fail.append("gap outside the recording duration")
        if prev_end is not None and start < prev_end - 0.01:
            fail.append("overlaps the previous annotated gap: one stretch "
                        "of time, one notation")
        prev_end = max(prev_end or end, end)
        if a.duration is None and pos in ("leading", "trailing"):
            pending.append("leading/trailing gap without --duration: "
                           "cannot tell lead-in from a missing head/tail")

        if pos not in POSITIONS:
            pending.append("position undeclared (within_turn/between_turns/"
                           "leading/trailing): a between-turns gap is not "
                           "either speaker's hesitation")
        if kind not in KINDS:
            pending.append("kind undeclared (silence/pause/inaudible/omitted/"
                           "music): silence, inaudible speech and edited-out "
                           "time must not share a notation")
        elif kind == "unknown":
            pending.append("kind=unknown: listen across the gap before "
                           "writing it down as anything")
        if not measured:
            pending.append("measured_by undeclared (waveform/vad/ear/asr_gap/guess)")
        elif measured == "guess":
            review.append("duration guessed: round to the style's coarse "
                          "unit or measure it; do not print tenths")
        elif measured == "asr_gap":
            review.append("gap read off ASR segments only: equally "
                          "consistent with dropped quiet speech; confirm "
                          "with waveform/VAD or by ear")
        if ear == "ng":
            fail.append("ear=ng: something is audible in the 'silence'")

        # kind vs notation truthfulness
        low = notation.lower()
        silence_like = bool(re.search(r"silence|pause|^\([.\d]+\)$|…|\.\.\.", low))
        if kind == "inaudible" and silence_like:
            fail.append("inaudible speech written as silence/pause: the "
                        "reader is told nothing was said")
        if kind == "omitted" and silence_like:
            fail.append("edited-out time written as a pause: the recording "
                        "did not contain this silence; mark the omission")
        if kind == "music" and re.search(r"silence", low):
            fail.append("music written as [silence]: name the sound that "
                        "fills the gap (第18弾 non-speech events)")
        if pos in ("leading", "trailing") and kind == "pause":
            review.append(f"{pos} gap called a speaker pause: it is "
                          "lead-in/tail silence; trim it or mark it as such, "
                          "do not attribute it to the speaker")
        if pos == "within_word" and notation:
            review.append("pause notation inside a word: that is a cut-off "
                          "or lengthening, not a pause; check the boundary")

        # overlap with declared speech
        for s0, s1 in speech:
            ov = min(end, s1) - max(start, s0)
            if ov > 0.2 and kind in ("silence", "pause"):
                fail.append(f"overlaps speech segment {s0:.2f}-{s1:.2f}s "
                            f"by {ov:.2f}s: not silence")
                break

        # notation vs duration, inside the declared style
        if not notation:
            if dur >= max(a.annotate_from, 3.0):
                fail.append(f"unannotated {dur:.1f}s gap: reads as continuous "
                            "speech or missing text; annotate it")
            elif dur >= a.annotate_from:
                pending.append(f"unannotated gap at/above the "
                               f"{a.annotate_from:.1f}s threshold")
            else:
                note.append("below annotation threshold, left unmarked")
        else:
            m_range = re.fullmatch(r"\[\s*silence\s+([\d:.]+)\s*-\s*([\d:.]+)\s*\]", low)
            m_dots = re.fullmatch(r"\((\.+)\)", notation)
            m_num = re.fullmatch(r"\((\d+(?:\.\d+)?)\)", notation)
            if m_range:
                t0, t1 = parse_clock(m_range.group(1)), parse_clock(m_range.group(2))
                if t0 is None or t1 is None or abs(t0 - start) > 1.0 or abs(t1 - end) > 1.0:
                    fail.append("written [silence start-end] range does not "
                                "match the measured gap")
                elif style in ("jefferson", "dresing_pehl"):
                    review.append("[silence range] is caption/full-verbatim "
                                  "style, not the declared style")
            elif m_dots:
                n = len(m_dots.group(1))
                if style == "jefferson":
                    if n > 1:
                        review.append(f"({'.' * n}) is not Jefferson: (.) is "
                                      "the only dot form (<0.2s)")
                    elif dur > 0.25:
                        fail.append(f"(.) claims a micropause <0.2s but the "
                                    f"gap is {dur:.2f}s: write ({dur:.1f})")
                elif style == "dresing_pehl":
                    if n > 3:
                        review.append("(....) is not Dresing & Pehl: over 3s "
                                      "write the seconds, e.g. (12)")
                    elif abs(dur - n) > 0.6:
                        fail.append(f"({'.' * n}) means ~{n}s in Dresing & "
                                    f"Pehl but the gap is {dur:.2f}s")
                elif style in STYLES:
                    review.append(f"({'.' * n}) has no defined meaning in "
                                  f"{style} style: use its own notation")
            elif m_num:
                shown = float(m_num.group(1))
                decimals = len(m_num.group(1).split(".")[1]) if "." in m_num.group(1) else 0
                unit = 10 ** -decimals
                if abs(shown - dur) > unit / 2 + 0.05:
                    fail.append(f"written ({m_num.group(1)}) vs measured "
                                f"{dur:.2f}s: round to nearest at the "
                                "style's unit, never truncate a long pause "
                                "into a short one")
                if decimals and measured not in MEASURED:
                    review.append("tenths printed without a measurement "
                                  "(waveform/vad/ear): false precision")
                if style == "dresing_pehl" and shown <= 3:
                    review.append("Dresing & Pehl writes <=3s as (.)/(..)/(...), "
                                  "digits only over 3s")
                if style in ("sdh", "plain"):
                    review.append(f"({m_num.group(1)}) is Jefferson/Dresing "
                                  f"notation inside {style} style")
            elif low in ("[silence]", "[pause]", "[long pause]"):
                if style in ("jefferson", "dresing_pehl"):
                    review.append(f"{notation} is caption style inside "
                                  f"{style}: time it instead")
                if dur >= 10:
                    fail.append(f"bare {notation} over {dur:.0f}s: give the "
                                "duration or start-end; a reader cannot "
                                "tell 10s from 10 minutes")
                elif dur >= 3:
                    review.append(f"bare {notation} at {dur:.1f}s: add "
                                  "duration/start-end (full-verbatim marks "
                                  "both ends from 3s)")
                elif dur < 0.8:
                    review.append(f"{notation} for a {dur:.2f}s gap overstates "
                                  "it: short pauses take an ellipsis or "
                                  "nothing, per the declared threshold")
                if low == "[long pause]" and dur < 3:
                    review.append("[long pause] under 3s: 'long' is doing "
                                  "work the number should do")
            elif notation in ("…", "..."):
                if dur >= 3:
                    fail.append(f"ellipsis hides a {dur:.1f}s gap: it also "
                                "means trailing off; write the silence")
                else:
                    review.append("ellipsis is ambiguous (short pause vs "
                                  "trailing off): acceptable only if the "
                                  "style key says which")
            elif kind in ("inaudible", "omitted", "music"):
                note.append(f"notation {notation!r} for kind={kind}: kept "
                            "distinct from silence")
            else:
                review.append(f"unrecognised notation {notation!r}: define it "
                              "in the style key or use the style's form")
        emit(label, fail, review, pending, note, ear_ok=(ear == "ok"))

    # threshold consistency across the ledger
    if annotated_min is not None:
        for pid, dur in unannotated:
            if dur >= a.annotate_from and dur > annotated_min:
                emit("threshold", [], [f"{pid} unannotated at {dur:.2f}s while "
                     f"a {annotated_min:.2f}s gap is annotated: one threshold, "
                     "applied to every gap, or the count of pauses means "
                     "nothing"], [], [])
                break

    # transcript screen: notation written vs notation ledgered
    if transcript is not None:
        found = Counter(re.findall(r"\([.\d]+\)|\[silence[^\]]*\]|\[pause\]|\[long pause\]",
                                   transcript.lower()))
        ledgered = Counter((r.get("notation") or "").strip().lower()
                            for r in rows if (r.get("notation") or "").strip())
        # range notations carry clocks; compare by family there
        extra = {k: v for k, v in found.items() if ledgered.get(k, 0) < v
                 and not k.startswith("[silence ")}
        missing = {k: v for k, v in ledgered.items()
                   if found.get(k, 0) < v and not k.startswith("[silence ")}
        if extra:
            emit("transcript", [], [f"notation in transcript but not in the "
                 f"ledger: {sorted(extra)} (unmeasured pauses written in)"], [], [])
        if missing:
            emit("transcript", [], [f"ledgered notation not found in the "
                 f"transcript: {sorted(missing)} (measured gap never "
                 "written down)"], [], [])

    for line in results:
        print(line)
    print("summary: " + " ".join(f"{k}={counts[k]}" for k in
          ("PASS", "REVIEW", "PENDING", "FAIL", "NOTE") if counts[k]))
    return 1 if (counts["FAIL"] or counts["REVIEW"] or counts["PENDING"]) else 0

if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Non-speech event annotation acceptance (transcribe 第18弾).

Laughter, applause and music are meaning a word transcript drops, but
they are also exactly where ASR invents text: Whisper was trained on
subtitled web audio, so over silence/music it emits caption vocabulary
([music], (dramatic music)) or outro stock phrases ("thank you for
watching") with ordinary confidence, and its no-speech skip only fires
when no_speech_prob is high AND avg_logprob is low. So an event layer
has two jobs that must not be confused: keep real non-speech events
with times, and stop hallucinated text / hallucinated tags from
entering the record as if they were heard.

Events are polyphonic: laughter and music legitimately overlap speech,
so overlap is never a FAIL by itself. A closed label list is decided
before annotation (free-text labels drift: laugh/laughs/laughter/
audience laughing become four classes), the offset rule is written
down (sound stops vs falls below background), and short repeated
bursts (claps) follow a declared gap-merge rule instead of becoming
100 events. SDH caption practice is the wording model: square
brackets, lowercase, name the source, present tense, only sounds that
change understanding; interpretation ([dramatic music], [sad sigh])
is a judgement, not an observation, and is flagged as such.

Input TSV, one event per line (header optional):
  start  end  label  [source]  [confidence]  [ear]
  source: ear | detector | asr   (asr = the recogniser emitted the tag)
  ear:    ok | ng                (a human listened at this window)

  non_speech_event_acceptance.py events.tsv [--duration SEC]
      [--segments result.json] [--expect-events] [--ear ok|ng]

FAIL:    end <= start, negative start, ending >0.5s past duration,
         label outside the closed list (use other:<name> to declare
         one deliberately), exact duplicate event, confidence outside
         0..1, ear ng, a stock outro phrase or bare transcript text
         filed as an event label, and -- with --segments -- speech
         text lying wholly inside a music/silence event with no
         overlapping speech declared (hallucination suspect: the
         words sit where the annotation says nobody spoke).
REVIEW:  source=asr (a tag the decoder emitted is a guess from caption
         vocabulary, not a detection), confidence < 0.5, undeclared
         source, generic label (noise/sound), subjective modifier
         (dramatic/sad/tense...), event < 0.1s (below reliable onset/
         offset marking; coughs excepted), same-label overlap, same
         label separated by < 0.4s (merge-rule question: one applause
         or two?), music event under 5s filed for SDH delivery
         (caption practice usually omits it; keep in annotation,
         decide at caption layer), singing filed as music (lyrics are
         speech and belong in the transcript).
PENDING: no duration known, REVIEW items / asr-sourced / low-confidence
         events without ear confirmation, --expect-events with an
         empty event list (absence of events is a claim too).
REVIEW closes only with ear confirmation at the flagged windows
(per-event ear=ok, or --ear ok for the whole file after listening);
ear ok never closes a FAIL. Deleting an asr tag without listening
destroys the evidence the same way sorting timestamps does (第17弾):
keep it flagged, then decide.
"""
import argparse
import json
import math
import re
import sys

LABELS = {
    "laughter", "applause", "cheering", "music", "singing", "cough",
    "sneeze", "sigh", "breath", "silence", "noise", "door", "phone",
    "alarm", "traffic", "rain", "thunder", "dog", "baby-cry",
    "crowd-murmur", "inaudible",
}
GENERIC = {"noise", "sound", "audio", "background"}
SUBJECTIVE = {"dramatic", "sad", "happy", "tense", "ominous", "beautiful",
              "angry", "nervous", "awkward", "emotional", "epic"}
STOCK = ("thank you for watching", "thanks for watching",
         "please subscribe", "don't forget to subscribe",
         "ご視聴ありがとう", "チャンネル登録")
SHORT_OK = {"cough", "sneeze", "door", "alarm", "dog"}


def load_events(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for ln, line in enumerate(f, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = re.split(r"\t| {2,}", line)
            if parts[0].lower() == "start":
                continue
            if len(parts) < 3:
                raise ValueError(f"line {ln}: need start, end, label")
            try:
                start, end = float(parts[0]), float(parts[1])
            except ValueError:
                raise ValueError(f"line {ln}: start/end not numeric")
            if not (math.isfinite(start) and math.isfinite(end)):
                raise ValueError(f"line {ln}: start/end not finite")
            ev = {"line": ln, "start": start, "end": end,
                  "label": parts[2].strip().lower(),
                  "source": None, "conf": None, "ear": None}
            for extra in parts[3:]:
                extra = extra.strip().lower()
                if extra in ("ear", "detector", "asr"):
                    ev["source"] = extra
                elif extra in ("ok", "ng"):
                    ev["ear"] = extra
                elif extra:
                    try:
                        ev["conf"] = float(extra)
                    except ValueError:
                        raise ValueError(f"line {ln}: bad field {extra!r}")
            rows.append(ev)
    return rows


def load_segments(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    segs = data["segments"] if isinstance(data, dict) else data
    out = []
    for s in segs:
        if isinstance(s.get("start"), (int, float)) and \
                isinstance(s.get("end"), (int, float)):
            out.append((float(s["start"]), float(s["end"]),
                        str(s.get("text", "")).strip()))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--duration", type=float)
    ap.add_argument("--segments", help="transcribe_audio.py JSON to "
                    "cross-check speech text against event spans")
    ap.add_argument("--expect-events", action="store_true",
                    help="events are expected; an empty list is PENDING")
    ap.add_argument("--ear", choices=["ok", "ng"],
                    help="whole file ear-checked at flagged windows")
    a = ap.parse_args()

    try:
        events = load_events(a.file)
        segs = load_segments(a.segments) if a.segments else []
    except (OSError, ValueError, KeyError) as e:
        print(f"ERROR: cannot read input: {e}")
        return 2
    if a.duration is not None and not (math.isfinite(a.duration)
                                       and a.duration > 0):
        print("ERROR: --duration must be positive")
        return 2

    counts = {"PASS": 0, "FAIL": 0, "REVIEW": 0, "PENDING": 0}
    findings = []  # (level, message, closable_by_ear)

    def add(level, msg, closable=False):
        findings.append((level, msg, closable))

    if a.ear == "ng":
        add("FAIL", "ear ng for the whole file")
    if not events and a.expect_events:
        add("PENDING", "no events filed but --expect-events: absence "
                       "of laughter/music is itself a claim to confirm")
    if a.duration is None and events:
        add("PENDING", "no --duration: event bounds unchecked")

    seen = set()
    for ev in events:
        tag = f"{ev['start']:.2f}-{ev['end']:.2f} [{ev['label']}]"
        dur = ev["end"] - ev["start"]
        base = ev["label"].split(":")[-1].split()[-1] \
            if ev["label"] else ""
        words = set(re.split(r"[\s\-]+", ev["label"]))
        if ev["start"] < 0:
            add("FAIL", f"{tag}: negative start")
        if dur <= 0:
            add("FAIL", f"{tag}: end <= start")
        if a.duration and ev["end"] > a.duration + 0.5:
            add("FAIL", f"{tag}: ends past media duration "
                        f"{a.duration:.2f}s (other cut?)")
        if any(s in ev["label"] for s in STOCK):
            add("FAIL", f"{tag}: stock outro phrase filed as an event; "
                        "this is hallucinated text, not an annotation")
        elif ev["label"] in GENERIC:
            add("REVIEW", f"{tag}: generic label; name the source "
                          "([dog barking], not [noise])", True)
        elif not (ev["label"] in LABELS
                  or ev["label"].startswith("other:")
                  or (words & SUBJECTIVE and base in LABELS)):
            add("FAIL", f"{tag}: label outside the closed list; add it "
                        "to the list deliberately or file other:<name>")
        if words & SUBJECTIVE:
            add("REVIEW", f"{tag}: subjective modifier "
                          f"{sorted(words & SUBJECTIVE)} is interpretation, "
                          "not observation", True)
        if base == "singing" or ev["label"] == "singing":
            add("REVIEW", f"{tag}: singing carries lyrics = speech; "
                          "transcribe the words, do not file as music",
                True)
        if 0 < dur < 0.1 and base not in SHORT_OK:
            add("REVIEW", f"{tag}: {dur:.2f}s is below reliable onset/"
                          "offset marking", True)
        if ev["label"] == "music" and 0 < dur < 5:
            add("REVIEW", f"{tag}: music under 5s; SDH practice usually "
                          "omits it at caption layer (keep here)", True)
        if ev["conf"] is not None and not (0 <= ev["conf"] <= 1):
            add("FAIL", f"{tag}: confidence {ev['conf']} outside 0..1")
        elif ev["conf"] is not None and ev["conf"] < 0.5:
            add("REVIEW", f"{tag}: detector confidence "
                          f"{ev['conf']:.2f} < 0.5", True)
        if ev["source"] == "asr":
            add("REVIEW", f"{tag}: source=asr; a tag the decoder emitted "
                          "is caption-vocabulary guessing, not detection",
                True)
        elif ev["source"] is None:
            add("REVIEW", f"{tag}: source undeclared (ear/detector/asr)",
                True)
        if ev["ear"] == "ng":
            add("FAIL", f"{tag}: ear ng")
        key = (ev["start"], ev["end"], ev["label"])
        if key in seen:
            add("FAIL", f"{tag}: exact duplicate event")
        seen.add(key)

    ordered = sorted(events, key=lambda e: (e["start"], e["end"]))
    for prev, cur in zip(ordered, ordered[1:]):
        if prev["label"] != cur["label"]:
            continue
        if cur["start"] < prev["end"]:
            add("REVIEW", f"[{cur['label']}] {prev['start']:.2f}-"
                          f"{prev['end']:.2f} overlaps "
                          f"{cur['start']:.2f}-{cur['end']:.2f}: same "
                          "label twice is one event or a merge error",
                True)
        elif cur["start"] - prev["end"] < 0.4:
            add("REVIEW", f"[{cur['label']}] gap "
                          f"{cur['start'] - prev['end']:.2f}s < 0.4s: "
                          "apply the declared gap-merge rule (one "
                          "applause, not two)", True)

    # Speech text wholly inside a music/silence span: nobody was
    # annotated as speaking there, so the words are suspect. Overlap
    # with laughter/applause is normal polyphony and is not flagged.
    for s, e, text in segs:
        if not text:
            continue
        for ev in events:
            if ev["label"] in ("music", "silence") and \
                    s >= ev["start"] - 0.05 and e <= ev["end"] + 0.05:
                stock = any(p in text.lower() for p in STOCK)
                add("FAIL" if stock else "REVIEW",
                    f"speech {s:.2f}-{e:.2f} {text[:40]!r} lies wholly "
                    f"inside [{ev['label']}] {ev['start']:.2f}-"
                    f"{ev['end']:.2f}: hallucination suspect"
                    + (" (stock phrase)" if stock else
                       "; ear-check or declare overlapping speech"),
                    not stock)
                break

    ear_ok = a.ear == "ok"
    for level, msg, closable in findings:
        if level == "REVIEW" and closable and ear_ok:
            print(f"PASS(ear) {msg}")
            counts["PASS"] += 1
        elif level == "REVIEW" and closable:
            print(f"PENDING {msg} -- needs ear check")
            counts["PENDING"] += 1
        else:
            print(f"{level} {msg}")
            counts[level] += 1
    if events and not findings:
        counts["PASS"] = len(events)
        print(f"PASS {len(events)} event(s), closed labels, declared "
              "sources, bounds checked")
    elif events:
        clean = len(events)
        print(f"NOTE {clean} event(s) filed; findings above are the "
              "exceptions, overlap with speech alone is not one")
    print(f"SUMMARY PASS={counts['PASS']} FAIL={counts['FAIL']} "
          f"REVIEW={counts['REVIEW']} PENDING={counts['PENDING']}")
    return 1 if counts["FAIL"] or counts["PENDING"] or counts["REVIEW"] \
        else 0


if __name__ == "__main__":
    sys.exit(main())

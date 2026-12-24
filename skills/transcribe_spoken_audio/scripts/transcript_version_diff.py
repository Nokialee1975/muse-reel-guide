#!/usr/bin/env python3
"""Which transcript verdicts survive a re-transcription (第10弾).

Usage:
  python3 scripts/transcript_version_diff.py old.json new.json verdicts.csv
      [--new-script-sha256 HEX] [--new-profile ja-v1]

old/new are transcribe_audio.py-shaped JSON: {file, input_sha256?,
settings{model,compute_type,device,language,beam_size,vad_filter,
vad_parameters,condition_on_previous_text,word_timestamps,hotwords?,
initial_prompt?,temperature?,library_version?}, segments[{start,end,
text,no_speech_prob?,avg_logprob?,words?}]}.
verdicts.csv columns: item,kind,verdict[,script_sha256,profile]
kind in: cer, allowlist, normalize, word_sync, review_queue,
ear_listen, model_claim.  verdict in PASS/FAIL/REVIEW/PENDING/RETIRED.

第4弾 (batch) decides whether to re-run a file; media 第9弾 stales
acceptance items by plan-key trace. This decides the other direction:
given an old and a new transcript of (allegedly) the same clip, which
verdicts earned against the old one still describe the new one.

A verdict is a function of specific derived artifacts, not of the
whole provenance blob, so invalidation follows the function:

  cer/allowlist/normalize  f(transcript text, script, profile/allowlist)
  word_sync                f(text, segment/word timings)
  review_queue             f(text, confidence signals)
  ear_listen               f(input audio) -- ears heard the clip,
                           not the transcript, so a re-decode alone
                           does not stale it; a changed input does
  model_claim              f(input, model, settings, library) --
                           "model X scores Y" dies with any of them,
                           even if the text happens to come out equal

Consequences worth the script: a model upgrade whose text, timings
and signals are byte-identical carries the score verdicts (they never
depended on the model) but stales model_claim; a timing-only shift
stales word_sync and carries CER; a confidence-only shift stales
review_queue alone. Conversely a changed input hash stales
everything, ear included -- same filename is not same audio.

Untraced provenance cannot carry: a missing input_sha256, missing
settings, or a settings key present on only one side (a default may
have drifted underneath) is REVIEW, never assumed unchanged.
Non-PASS verdicts stay OPEN across a re-transcription; RETIRED rows
are history, uncounted. Duplicate items are an input error (exit 2).
Exit 1 if any STALE or REVIEW, else 0.
"""
import argparse
import csv
import hashlib
import json
import sys

KINDS = {"cer", "allowlist", "normalize", "word_sync",
         "review_queue", "ear_listen", "model_claim"}


def h(obj):
    return hashlib.sha256(json.dumps(
        obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def provenance(doc):
    segs = doc.get("segments") or []
    settings = doc.get("settings")
    return {
        "input_sha256": doc.get("input_sha256"),
        "file": doc.get("file"),
        "settings": settings,
        "text": h([s.get("text", "") for s in segs]),
        "timing": h([[s.get("start"), s.get("end"),
                      [[w.get("start"), w.get("end")]
                       for w in (s.get("words") or [])]]
                     for s in segs]),
        "signals": h([[s.get("no_speech_prob"), s.get("avg_logprob"),
                       s.get("compression_ratio"), s.get("temperature"),
                       [w.get("probability")
                        for w in (s.get("words") or [])]]
                      for s in segs]),
    }


def diff_provenance(old, new):
    """Return (changed:set, unknown:list[str])."""
    changed, unknown = set(), []
    if old["input_sha256"] and new["input_sha256"]:
        if old["input_sha256"] != new["input_sha256"]:
            changed.add("input")
    else:
        unknown.append("input_sha256 missing on "
                       + ("old" if not old["input_sha256"] else "new")
                       + " side; same filename is not same audio")
    for key in ("text", "timing", "signals"):
        if old[key] != new[key]:
            changed.add(key)
    os_, ns = old["settings"], new["settings"]
    if not isinstance(os_, dict) or not isinstance(ns, dict):
        unknown.append("settings missing on "
                       + ("old" if not isinstance(os_, dict) else "new")
                       + " side; decode conditions untraced")
    else:
        for k in sorted(set(os_) | set(ns)):
            if k not in os_ or k not in ns:
                unknown.append(f"settings.{k} present on one side only; "
                               "a default may have drifted")
                changed.add("settings_unknown")
            elif os_[k] != ns[k]:
                changed.add("settings")
                unknown.append(f"settings.{k}: {os_[k]!r} -> {ns[k]!r}")
    return changed, unknown


# kind -> provenance facets the verdict is a function of
DEPENDS = {
    "cer": {"text"}, "allowlist": {"text"}, "normalize": {"text"},
    "word_sync": {"text", "timing"},
    "review_queue": {"text", "signals"},
    "ear_listen": {"input"},
    "model_claim": {"input", "settings", "settings_unknown", "text"},
}
SCORE_KINDS = {"cer", "allowlist", "normalize"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("old"); ap.add_argument("new"); ap.add_argument("verdicts")
    ap.add_argument("--new-script-sha256",
                    help="hash of the script the new scoring will use")
    ap.add_argument("--new-profile",
                    help="normalization/allowlist profile for new scoring")
    a = ap.parse_args()

    old = provenance(json.load(open(a.old, encoding="utf-8")))
    new = provenance(json.load(open(a.new, encoding="utf-8")))
    changed, notes = diff_provenance(old, new)
    print(f"old text={old['text']} timing={old['timing']} "
          f"signals={old['signals']}")
    print(f"new text={new['text']} timing={new['timing']} "
          f"signals={new['signals']}")
    print("changed: " + (", ".join(sorted(changed)) or "nothing"))
    for n in notes:
        print(f"  note: {n}")

    rows = list(csv.DictReader(open(a.verdicts, encoding="utf-8")))
    items = [r["item"] for r in rows]
    if len(items) != len(set(items)):
        print("duplicate verdict item: input error", file=sys.stderr)
        sys.exit(2)
    counts = {}
    for r in rows:
        kind, verdict = r["kind"].strip(), r["verdict"].strip().upper()
        if kind not in KINDS:
            print(f"unknown kind {kind!r} for {r['item']}", file=sys.stderr)
            sys.exit(2)
        if verdict == "RETIRED":
            out, why = "RETIRED", "history, uncounted"
        elif verdict != "PASS":
            out, why = "OPEN", f"was {verdict}; re-transcription never launders it"
        elif "input" in changed:
            out, why = "STALE", "input audio changed; every verdict described the old clip"
        else:
            hit = DEPENDS[kind] & changed
            review = []
            if kind != "ear_listen" and not (old["input_sha256"]
                                             and new["input_sha256"]):
                review.append("input identity untraced")
            if kind == "ear_listen" and not (old["input_sha256"]
                                             and new["input_sha256"]):
                review.append("cannot prove ears heard this audio")
            if kind in SCORE_KINDS:
                if a.new_script_sha256:
                    if not r.get("script_sha256"):
                        review.append("verdict records no script hash")
                    elif r["script_sha256"] != a.new_script_sha256:
                        hit = hit | {"script"}
                if a.new_profile:
                    if not r.get("profile"):
                        review.append("verdict records no profile")
                    elif r["profile"] != a.new_profile:
                        hit = hit | {"profile"}
            if kind == "model_claim" and "settings_unknown" in changed:
                hit = hit | {"settings_unknown"}
            if hit:
                out = "STALE"
                why = "depends on changed " + ", ".join(sorted(hit))
            elif review:
                out, why = "REVIEW", "; ".join(review)
            else:
                out = "CARRY"
                why = ("derived artifacts identical"
                       if changed else "provenance identical")
                if changed:
                    why += f" (changed {', '.join(sorted(changed))} "
                    why += "is not an input to this verdict)"
        counts[out] = counts.get(out, 0) + 1
        print(f"{out:7} {r['item']} [{kind}] {why}")
    print("summary: " + " ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    sys.exit(1 if counts.get("STALE") or counts.get("REVIEW") else 0)


if __name__ == "__main__":
    main()

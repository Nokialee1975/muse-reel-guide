#!/usr/bin/env python3
"""Speaker-diarization acceptance: DER when a reference exists, ear queue when not.

Hypothesis TSV columns: start<TAB>end<TAB>speaker[<TAB>eye]  eye in {ok,ng,}
Reference TSV columns:  start<TAB>end<TAB>speaker

Without a reference this cannot prove who spoke: it flags the turns where
diarization actually breaks (short back-channels, overlaps, rapid flips,
a possibly-split minor label, speaker-count mismatch against a known
attendance) and turns them into a merged ear-check queue. Unchecked
flagged turns are PENDING, eye=ng is FAIL.

With a reference it computes DER = (missed + false alarm + confusion) /
reference speech, after the optimal one-to-one label mapping (labels are
arbitrary), both strict (no collar) and with a boundary collar. The two
numbers measure different things; quoting one without its collar/overlap
protocol is meaningless. Overlap is scored in both.
"""
import argparse, itertools, sys
from collections import defaultdict

def read_tsv(path, with_eye=False):
    turns = []
    with open(path, encoding="utf-8") as f:
        for ln, line in enumerate(f, 1):
            line = line.rstrip("\n")
            if not line.strip() or line.startswith("#"):
                continue
            p = line.split("\t")
            if p[0] == "start":
                continue
            if len(p) < 3:
                sys.exit(f"{path}:{ln}: need start<TAB>end<TAB>speaker")
            try:
                s, e = float(p[0]), float(p[1])
            except ValueError:
                sys.exit(f"{path}:{ln}: non-numeric times")
            if e <= s:
                sys.exit(f"{path}:{ln}: end <= start")
            eye = p[3].strip().lower() if with_eye and len(p) > 3 else ""
            if eye not in ("", "ok", "ng"):
                sys.exit(f"{path}:{ln}: eye must be ok/ng/blank")
            turns.append({"s": s, "e": e, "spk": p[2].strip(), "eye": eye})
    if not turns:
        sys.exit(f"{path}: no turns")
    return sorted(turns, key=lambda t: (t["s"], t["e"]))

def overlap(a, b):
    return max(0.0, min(a["e"], b["e"]) - max(a["s"], b["s"]))

def der(ref, hyp, collar):
    """Return (der, miss, fa, conf, total) seconds, optimal label mapping."""
    ref_spk = sorted({t["spk"] for t in ref})
    hyp_spk = sorted({t["spk"] for t in hyp})
    # shared time matrix for mapping
    shared = defaultdict(float)
    for r in ref:
        for h in hyp:
            shared[(r["spk"], h["spk"])] += overlap(r, h)
    if len(ref_spk) <= 7 and len(hyp_spk) <= 7:
        best, best_map = -1.0, {}
        # pad the smaller side so every label can stay unmapped
        n = max(len(ref_spk), len(hyp_spk))
        refs = ref_spk + [None] * (n - len(ref_spk))
        hyps = hyp_spk + [None] * (n - len(hyp_spk))
        for perm in itertools.permutations(hyps):
            score = sum(shared.get((r, h), 0.0) for r, h in zip(refs, perm)
                        if r and h)
            if score > best:
                best = score
                best_map = {h: r for r, h in zip(refs, perm) if r and h}
    else:  # greedy fallback for many speakers
        best_map, used = {}, set()
        for (r, h), v in sorted(shared.items(), key=lambda kv: -kv[1]):
            if v > 0 and r not in used and h not in best_map:
                best_map[h] = r; used.add(r)
    bounds = sorted({t["s"] for t in ref + hyp} | {t["e"] for t in ref + hyp})
    ref_bounds = sorted({t["s"] for t in ref} | {t["e"] for t in ref})
    miss = fa = conf = total = 0.0
    for a, b in zip(bounds, bounds[1:]):
        if b - a < 1e-9:
            continue
        mid = (a + b) / 2
        if collar and any(abs(mid - rb) < collar for rb in ref_bounds):
            continue
        rset = [t["spk"] for t in ref if t["s"] <= mid < t["e"]]
        hset = [best_map.get(t["spk"]) for t in hyp if t["s"] <= mid < t["e"]]
        d = b - a
        total += d * len(rset)  # overlapped reference counts per speaker
        correct = sum(1 for h in hset if h is not None and h in rset)
        both = min(len(rset), len(hset))
        conf += d * (both - correct)
        miss += d * (len(rset) - both)
        fa += d * (len(hset) - both)
    return ((miss + fa + conf) / total if total else 0.0,
            miss, fa, conf, total, best_map)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("hyp")
    ap.add_argument("--ref", help="reference turns TSV; enables DER")
    ap.add_argument("--expect-speakers", type=int,
                    help="known attendance; count mismatch is REVIEW "
                         "(a silent attendee / split label both explain it)")
    ap.add_argument("--max-der", type=float, default=0.15,
                    help="planned DER ceiling, strict protocol (default 0.15)")
    ap.add_argument("--collar", type=float, default=0.25,
                    help="boundary collar seconds for the forgiving DER")
    ap.add_argument("--allow-overlap", action="store_true",
                    help="overlap turns are expected (not exclusive output)")
    a = ap.parse_args()
    hyp = read_tsv(a.hyp, with_eye=True)
    findings = []  # (level, message)  level in FAIL/REVIEW/PENDING/NOTE
    queue = []     # (start, end, why) ear-check windows

    speakers = sorted({t["spk"] for t in hyp})
    share = defaultdict(float)
    for t in hyp:
        share[t["spk"]] += t["e"] - t["s"]
    total_hyp = sum(share.values())
    print(f"turns={len(hyp)} speakers={len(speakers)} "
          f"hyp_speech={total_hyp:.1f}s shares=" +
          ", ".join(f"{s}:{share[s]/total_hyp:.0%}" for s in speakers))

    if a.expect_speakers and len(speakers) != a.expect_speakers:
        kind = ("too few: two people merged into one label is the usual cause"
                if len(speakers) < a.expect_speakers else
                "too many: one person split across labels (mic distance / "
                "quiet voice) is the usual cause")
        findings.append(("REVIEW",
            f"speaker count {len(speakers)} != expected {a.expect_speakers} ({kind}); "
            "telling the diarizer the known count removes the clustering guess"))
    for s in speakers:
        if len(speakers) > 1 and share[s] < 2.0 and share[s] / total_hyp < 0.02:
            findings.append(("REVIEW",
                f"{s} totals only {share[s]:.1f}s ({share[s]/total_hyp:.1%}): "
                "real brief speaker, split label, or noise cluster? ear-check"))

    for i, t in enumerate(hyp):
        dur = t["e"] - t["s"]
        why = []
        if dur < 0.5:
            why.append(f"short turn {dur:.2f}s (back-channel/interjection: "
                       "embedding unreliable, errors concentrate here)")
        if t["eye"] == "ng":
            findings.append(("FAIL", f"{t['s']:.1f}-{t['e']:.1f} {t['spk']}: ear ng"))
        for u in hyp[i + 1:]:
            if u["s"] >= t["e"]:
                break
            ov = overlap(t, u)
            if ov > 0.05 and u["spk"] != t["spk"]:
                if a.allow_overlap:
                    why.append(f"overlap {ov:.2f}s with {u['spk']} (allowed; "
                               "words in overlap still need an owner)")
                else:
                    why.append(f"overlap {ov:.2f}s with {u['spk']} in supposedly "
                               "exclusive output")
        # rapid A-B-A flip: fragmentation or a real interjection
        if 0 < i < len(hyp) - 1:
            prev, nxt = hyp[i - 1], hyp[i + 1]
            if prev["spk"] == nxt["spk"] != t["spk"] and dur < 1.0:
                why.append(f"rapid flip {prev['spk']}-{t['spk']}-{nxt['spk']}")
        if why:
            level = "PENDING" if t["eye"] == "" else "REVIEW"
            if t["eye"] == "ok":
                level = "NOTE"
            findings.append((level,
                f"{t['s']:.1f}-{t['e']:.1f} {t['spk']}: " + "; ".join(why) +
                ("" if t["eye"] else " -- ear-check before trusting")))
            if t["eye"] != "ok":  # already ear-checked: no queue window
                queue.append((max(0.0, t["s"] - 1.0), t["e"] + 1.0, t["spk"]))

    # every speaker change is a boundary the ear queue should sample,
    # even when nothing else flags it, unless a reference closes it
    if not a.ref:
        changes = [(hyp[i]["s"], hyp[i - 1]["spk"], hyp[i]["spk"])
                   for i in range(1, len(hyp))
                   if hyp[i]["spk"] != hyp[i - 1]["spk"]]
        unchecked = [(hyp[i]["s"], hyp[i - 1]["spk"], hyp[i]["spk"])
                     for i in range(1, len(hyp))
                     if hyp[i]["spk"] != hyp[i - 1]["spk"]
                     and hyp[i]["eye"] == ""]
        if changes and unchecked:
            findings.append(("PENDING",
                f"{len(unchecked)}/{len(changes)} speaker changes have no ear "
                "check and no reference: boundary words (first/last of a turn) "
                "are where wrong-speaker words concentrate"))
            for at, _, _ in unchecked:
                queue.append((max(0.0, at - 1.0), at + 1.0, "boundary"))

    if a.ref:
        ref = read_tsv(a.ref)
        for label, collar in (("strict collar=0", 0.0),
                              (f"collar={a.collar:.2f}s", a.collar)):
            d, miss, fa, conf, total, mapping = der(ref, hyp, collar)
            print(f"DER[{label}, overlap scored] = {d:.1%} "
                  f"(miss {miss:.1f}s + false-alarm {fa:.1f}s + "
                  f"confusion {conf:.1f}s) / ref {total:.1f}s  mapping={mapping}")
            if collar == 0.0:
                if d > a.max_der:
                    findings.append(("FAIL",
                        f"strict DER {d:.1%} > planned ceiling {a.max_der:.0%}; "
                        "largest component decides the fix (miss/false-alarm = "
                        "VAD, confusion = clustering / speaker count)"))
                elif d > a.max_der * 0.67:
                    findings.append(("REVIEW",
                        f"strict DER {d:.1%} within ceiling {a.max_der:.0%} but "
                        "close; do not compare against numbers scored with a "
                        "collar or overlap excluded"))

    if queue:
        queue.sort()
        merged = []
        for s, e, why in queue:
            if merged and s <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], e),
                              merged[-1][2] + "," + why)
            else:
                merged.append((s, e, why))
        listen = sum(e - s for s, e, _ in merged)
        print(f"ear queue: {len(merged)} window(s), ~{listen:.0f}s listening")
        for s, e, why in merged:
            print(f"  listen {s:.1f}-{e:.1f} ({why})")

    counts = defaultdict(int)
    for level, msg in findings:
        counts[level] += 1
        print(f"{level}: {msg}")
    if not findings:
        print("PASS: no flagged turns" +
              ("; DER within ceiling" if a.ref else
               " and every speaker change ear-checked"))
    else:
        print("summary: " + " ".join(f"{k}={counts[k]}" for k in
              ("FAIL", "PENDING", "REVIEW", "NOTE") if counts[k]))
    sys.exit(1 if any(counts[k] for k in ("FAIL", "PENDING", "REVIEW")) else 0)

if __name__ == "__main__":
    main()

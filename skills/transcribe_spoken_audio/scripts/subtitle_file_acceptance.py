#!/usr/bin/env python3
"""Subtitle file (SRT/WebVTT) delivery acceptance: the format layer.

Content checks live elsewhere: reading speed / line length / safe area
are media telop acceptance (media第6弾), sync against word timings is
第8弾. This script closes whether the delivered *file* will parse at
the destination at all, which fails silently in characteristic ways:
a renamed file is not a converted file (SRT comma milliseconds and no
header vs WebVTT dot milliseconds and a mandatory WEBVTT signature),
a UTF-8 BOM can eat cue 1 or the header in strict parsers, a missing
blank line merges two cues into one cue's text, and an encoding the
player has to guess (SRT declares none) turns Japanese into mojibake.

- FAIL: not valid UTF-8 / UTF-16 / replacement characters / NUL,
  format-vs-extension mismatch, missing WEBVTT header, wrong
  millisecond separator for the format, missing hours in SRT,
  minutes/seconds >= 60, malformed arrow, missing cue index (SRT),
  no cues, empty cue text, end <= start, cue starts out of order,
  a timing line inside cue text (missing blank line), cue text
  containing "-->", last cue ending after the media duration,
  --expect-cues mismatch, player check ng.
- REVIEW: UTF-8 BOM, mixed/lone-CR line endings, SRT index gaps or
  duplicates, non-standard SRT coordinates/settings, WebVTT-only
  tags in SRT, unknown WebVTT cue settings, duplicate WebVTT cue
  identifiers, unclosed inline tags, bare "&" in WebVTT text,
  overlapping cues (legitimate for two speakers in WebVTT; declare
  --allow-overlap if intended), inter-cue gap under two frames
  (~0.08s, flicker), exact duplicate cues, no trailing blank line.
- PENDING: media duration not declared (--duration), so the last cue
  cannot be checked against the media length; REVIEW items exist and
  no target-player check (--player ok) has closed them. A file that
  parses on this machine is not proof it parses at the destination:
  tolerant local players accept exactly the faults strict upload
  parsers reject.
"""
import argparse, os, re, sys

SRT_TS = re.compile(r"^(\d{2}):(\d{2}):(\d{2}),(\d{3})$")
VTT_TS = re.compile(r"^(?:(\d{2,}):)?(\d{2}):(\d{2})\.(\d{3})$")
LOOSE_TS = re.compile(r"^[\d:.,]+$")
TAG = re.compile(r"<(/?)([A-Za-z][\w.-]*)[^>]*>")


def ts_seconds(m, fmt):
    if fmt == "srt":
        h, mi, s, ms = (int(x) for x in m.groups())
    else:
        h = int(m.group(1) or 0); mi, s, ms = (int(x) for x in m.groups()[1:])
    return h * 3600 + mi * 60 + s + ms / 1000.0, mi, s


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("file")
    ap.add_argument("--format", choices=["srt", "vtt"], default=None,
                    help="declared format; default from extension")
    ap.add_argument("--duration", type=float, default=None,
                    help="media duration in seconds; undeclared is PENDING")
    ap.add_argument("--expect-cues", type=int, default=None)
    ap.add_argument("--allow-overlap", action="store_true",
                    help="overlapping cues are intended (e.g. two speakers)")
    ap.add_argument("--player", choices=["ok", "ng"], default=None,
                    help="checked in the target player/upload parser")
    a = ap.parse_args()
    try:
        raw = open(a.file, "rb").read()
    except OSError as e:
        print(f"error: {e}", file=sys.stderr); return 2

    fails, reviews, pendings, notes = [], [], [], []
    ext = os.path.splitext(a.file)[1].lower().lstrip(".")
    fmt = a.format or (ext if ext in ("srt", "vtt") else None)
    if fmt is None:
        print("error: cannot infer format; pass --format srt|vtt",
              file=sys.stderr); return 2
    if a.format and ext in ("srt", "vtt") and a.format != ext:
        fails.append(f"declared format {a.format} but extension .{ext}: "
                     "renaming is not converting")
    if not raw:
        fails.append("empty file: no cues to deliver")
        return report(fmt, 0, fails, reviews, pendings, notes, a)
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        fails.append("UTF-16 byte order mark: players expect UTF-8; "
                     "re-save as UTF-8 without BOM")
        return report(fmt, 0, fails, reviews, pendings, notes, a)
    if raw.startswith(b"\xef\xbb\xbf"):
        reviews.append("UTF-8 BOM: some parsers attach it to cue 1 / the "
                       "WEBVTT header and drop it; UTF-8 without BOM is "
                       "the safe default")
        raw_body = raw[3:]
    else:
        raw_body = raw
    try:
        text = raw_body.decode("utf-8")
    except UnicodeDecodeError as e:
        fails.append(f"not valid UTF-8 ({e}): the format declares no "
                     "encoding, so the player guesses and non-Latin text "
                     "becomes mojibake; re-save as UTF-8")
        return report(fmt, 0, fails, reviews, pendings, notes, a)
    if "\ufffd" in text:
        fails.append("replacement character U+FFFD present: text was "
                     "already destroyed by a wrong-encoding decode")
    if "\x00" in text:
        fails.append("NUL byte in file")
    crlf, lone_cr = text.count("\r\n"), len(re.findall(r"\r(?!\n)", text))
    lf = len(re.findall(r"(?<!\r)\n", text))
    if lone_cr:
        reviews.append(f"{lone_cr} lone CR line ending(s): old-Mac endings "
                       "break block splitting in strict parsers")
    if crlf and lf:
        reviews.append(f"mixed line endings (CRLF x{crlf}, LF x{lf}): "
                       "either alone is fine, the mix breaks some parsers")
    if not text.endswith(("\n\n", "\r\n\r\n")):
        reviews.append("no trailing blank line after the last cue: some "
                       "parsers drop a final cue without its terminator")

    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    blocks, cur = [], []
    for ln in lines:
        if ln.strip() == "":
            if cur: blocks.append(cur); cur = []
        else:
            cur.append(ln)
    if cur: blocks.append(cur)

    if fmt == "vtt":
        first = lines[0] if lines else ""
        if not re.match(r"^WEBVTT($|[ \t])", first):
            fails.append("missing WEBVTT signature on line 1: browsers "
                         "reject the whole track; an .srt renamed .vtt "
                         "is still SRT")
        elif blocks and blocks[0][0].startswith("WEBVTT"):
            blocks = blocks[1:]  # header block (may carry metadata lines)
    elif blocks and blocks[0][0].startswith("WEBVTT"):
        fails.append("WEBVTT header in an .srt file: this is WebVTT "
                     "wearing an SRT name; convert, do not rename")

    cues = []  # (start, end, text_lines, ident)
    seen_ids = set()
    for bi, block in enumerate(blocks, 1):
        if fmt == "vtt" and re.match(r"^(NOTE|STYLE|REGION)($|[ \t])", block[0]):
            notes.append(f"block {bi}: {block[0].split()[0]} block "
                         "(dropped by SRT conversion)")
            continue
        timing_at = next((i for i, ln in enumerate(block) if "-->" in ln), None)
        if timing_at is None:
            fails.append(f"block {bi}: no timing line ('-->' not found); "
                         f"first line {block[0]!r}")
            continue
        ident = None
        if fmt == "srt":
            if timing_at == 0:
                fails.append(f"block {bi}: timing line with no cue index "
                             "above it (SRT cues are numbered from 1)")
            elif timing_at > 1:
                fails.append(f"block {bi}: {timing_at} lines above the "
                             "timing line; a missing blank line probably "
                             "merged the previous cue into this one")
            else:
                ident = block[0].strip()
                if not ident.isdigit():
                    fails.append(f"block {bi}: cue index {ident!r} is not "
                                 "an integer")
        else:
            if timing_at > 1:
                fails.append(f"block {bi}: {timing_at} lines above the "
                             "timing line; only one cue identifier is allowed")
            elif timing_at == 1:
                ident = block[0].strip()
                if ident in seen_ids:
                    reviews.append(f"duplicate cue identifier {ident!r}: "
                                   "identifiers must be unique")
                seen_ids.add(ident)
        tline = block[timing_at].strip()
        parts = tline.split("-->")
        if len(parts) != 2:
            fails.append(f"block {bi}: malformed timing line {tline!r}")
            continue
        start_s, rest = parts[0].strip(), parts[1].strip()
        end_s = rest.split()[0] if rest else ""
        settings = rest[len(end_s):].strip()
        pat = SRT_TS if fmt == "srt" else VTT_TS
        ms_, me = pat.match(start_s), pat.match(end_s)
        if not ms_ or not me:
            bad = start_s if not ms_ else end_s
            if fmt == "srt" and "." in bad:
                why = ("dot before milliseconds is WebVTT syntax; SRT "
                       "requires a comma (HH:MM:SS,mmm)")
            elif fmt == "vtt" and "," in bad:
                why = ("comma before milliseconds is SRT syntax; WebVTT "
                       "requires a dot")
            elif fmt == "srt" and bad.count(":") == 1:
                why = "SRT always writes the hours field, even 00"
            elif LOOSE_TS.match(bad):
                why = ("field widths are fixed: two digits each, exactly "
                       "three millisecond digits")
            else:
                why = "not a timestamp"
            fails.append(f"block {bi}: bad timestamp {bad!r}: {why}")
            continue
        start, mi1, s1 = ts_seconds(ms_, fmt)
        end, mi2, s2 = ts_seconds(me, fmt)
        if mi1 >= 60 or s1 >= 60 or mi2 >= 60 or s2 >= 60:
            fails.append(f"block {bi}: minutes/seconds >= 60 in {tline!r}")
            continue
        if settings:
            if fmt == "srt":
                reviews.append(f"block {bi}: trailing {settings!r} on an SRT "
                               "timing line is non-standard (coordinates/"
                               "settings); strict parsers may reject the cue")
            else:
                known = {"vertical", "line", "position", "size", "align", "region"}
                unknown = [t for t in settings.split()
                           if t.split(":")[0] not in known]
                if unknown:
                    reviews.append(f"block {bi}: unknown cue setting(s) "
                                   f"{unknown}")
        body = block[timing_at + 1:]
        if not body or not "".join(body).strip():
            fails.append(f"block {bi}: cue with no text")
        for ln in body:
            if "-->" in ln:
                fails.append(f"block {bi}: timing line inside cue text "
                             f"({ln.strip()!r}): missing blank line "
                             "between cues")
            if fmt == "vtt" and re.search(r"&(?!(amp|lt|gt|nbsp|#\d+);)", ln):
                reviews.append(f"block {bi}: bare '&' in WebVTT text; "
                               "write &amp;")
            if fmt == "srt" and re.search(r"<(v|c)[ >]", ln):
                reviews.append(f"block {bi}: WebVTT voice/class tag in SRT; "
                               "SRT players show it as literal text")
        open_tags = [t for close, t in TAG.findall("\n".join(body)) if not close]
        close_tags = [t for close, t in TAG.findall("\n".join(body)) if close]
        for t in set(open_tags):
            if open_tags.count(t) > close_tags.count(t):
                reviews.append(f"block {bi}: unclosed <{t}> tag can style "
                               "the rest of the file in some players")
        cues.append((start, end, body, ident))

    if not cues and not fails:
        fails.append("no cues parsed")
    if fmt == "srt":
        idx = [int(c[3]) for c in cues if c[3] and c[3].isdigit()]
        if idx and idx != list(range(1, len(idx) + 1)):
            reviews.append(f"cue indices are {idx[:6]}{'...' if len(idx) > 6 else ''}, "
                           "not 1..N sequential: many players ignore the "
                           "number, upload checks may reject gaps/duplicates")
    seen_cues = set()
    for i, (start, end, body, ident) in enumerate(cues):
        label = f"cue {ident or i + 1}"
        if end <= start:
            fails.append(f"{label}: end {end:.3f}s <= start {start:.3f}s; "
                         "the cue is skipped or rejected")
        key = (start, end, "\n".join(body))
        if key in seen_cues:
            reviews.append(f"{label}: exact duplicate of an earlier cue "
                           "(same times and text)")
        seen_cues.add(key)
        if i:
            p_start, p_end = cues[i - 1][0], cues[i - 1][1]
            if start < p_start:
                fails.append(f"{label}: starts at {start:.3f}s before the "
                             f"previous cue's start {p_start:.3f}s; cues "
                             "must be in non-decreasing start order")
            elif start < p_end:
                msg = (f"{label}: overlaps the previous cue by "
                       f"{p_end - start:.3f}s; players stack both or cut "
                       "the first short")
                (notes if a.allow_overlap else reviews).append(
                    msg + (" (declared intended)" if a.allow_overlap else
                           "; declare --allow-overlap if intended"))
            elif 0 < start - p_end < 0.08:
                reviews.append(f"{label}: gap of {start - p_end:.3f}s after "
                               "the previous cue is under two frames; "
                               "the change flickers instead of registering")
    if a.expect_cues is not None and len(cues) != a.expect_cues:
        fails.append(f"cue count {len(cues)} != expected {a.expect_cues}")
    if cues:
        last_end = max(c[1] for c in cues)
        if a.duration is None:
            pendings.append(f"media duration undeclared: last cue ends at "
                            f"{last_end:.3f}s but nothing checks it against "
                            "the media length (pass --duration)")
        elif last_end > a.duration:
            fails.append(f"last cue ends at {last_end:.3f}s, after the "
                         f"media duration {a.duration:.3f}s: timings were "
                         "made against a different cut or frame rate")
        elif last_end < a.duration * 0.5:
            reviews.append(f"last cue ends at {last_end:.3f}s, before half "
                           f"the media duration {a.duration:.3f}s: truncated "
                           "file, or speech after that point is uncaptioned")
    return report(fmt, len(cues), fails, reviews, pendings, notes, a)


def report(fmt, n_cues, fails, reviews, pendings, notes, a):
    if a.player == "ng":
        fails.append("target player/upload parser check: ng")
    for n in notes: print(f"NOTE    {n}")
    for f in fails: print(f"FAIL    {f}")
    if reviews and a.player == "ok":
        for r in reviews: print(f"REVIEW  {r} [closed by player check]")
        reviews = []
    else:
        for r in reviews: print(f"REVIEW  {r}")
    for p in pendings: print(f"PENDING {p}")
    if reviews:
        pendings.append("REVIEW items unchecked in the target player "
                        "(--player ok closes them; local tolerance is "
                        "not destination proof)")
        print(f"PENDING {pendings[-1]}")
    verdict = "FAIL" if fails else ("PENDING" if pendings else "PASS")
    print(f"{verdict}: format={fmt} cues={n_cues} fail={len(fails)} "
          f"review={len(reviews)} pending={len(pendings)}")
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())

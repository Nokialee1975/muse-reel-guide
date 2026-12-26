#!/usr/bin/env python3
"""Quote / speaker-attribution acceptance (transcribe 第23弾).

A transcript can have every word right and still be wrong about who
said them, or put quotation marks around words nobody said in that
order. 第14弾 closes diarization quality (voice grouping), 第15弾
closes verbatim-vs-edited layers, 第19弾 closes factual claims in
speech against the script's source table; this closes attribution:
each quoted/paraphrased span attached to a speaker only as strongly
as the evidence allows, and quotation marks only around verbatim
wording.

Three separate questions, never collapsed into one label:
  words     -- what was said (direct = letter-for-letter, edits shown
               with […] / [brackets]; paraphrase/summary/inference
               never wear quotation marks)
  grouping  -- which voice (diarization: Speaker 2 is a cluster, not
               a name; it cannot by itself identify a person)
  identity  -- which person (needs self-identification, an isolated
               track/roster mapping, a checked introduction...).
               Content ("Morgan will send it" names a colleague, it
               does not identify the speaker), a meeting display
               name (a connection, not every voice on it) and voice
               resemblance alone are not identity evidence.
Unattributed is a valid end state: "Unknown speaker" / "speaker
uncertain" kept visible beats a plausible name. What fails is
presenting probable/uncertain/unknown attribution as definite, and
upgrading certainty on the way out (hedge dropped, "said" reported
as "confirmed/proved/admitted").

Input quotes.csv columns:
  id,start_sec,end_sec,quoted_text,source_text,form,quote_marks,
  edits,source_segments,attributed_to,speaker_label,identity_status,
  presented_as,attribution_basis,overlap,nested,inner_attributed_to,
  reporting_verb,context_checked,claim_id,checked,note
  form: direct|paraphrase|summary|inference|unknown
  edits: none|ellipsis|brackets|both|undeclared
  identity_status / presented_as: verified|probable|uncertain|unknown
        (presented_as also: definite)
  attribution_basis: self_id|roster_track|introduction|voice_match|
        diarization_only|content_guess|display_name|none|unknown
  overlap/nested/context_checked: yes|no
  checked: ok|ng| (someone listened / verified against the source)
Usage:
  quote_attribution_acceptance.py quotes.csv [--claims claims.csv]
      [--transcript FILE] [--no-quotes]
  claims.csv: id,... (第19弾 spoken-claim ids; a quote carrying a
  factual claim links to its source-table row instead of re-proving it)
  transcript screen: lines containing 「…」 or “…” must carry a [qN]
  tag naming a ledger row, or the quote was never ledgered.
Exit 0 = all PASS/NOTE, 1 = any FAIL/REVIEW/PENDING, 2 = input error.
REVIEW closes only with checked=ok on that row; checked never closes
FAIL or a missing declaration (PENDING).
"""
import argparse, csv, re, sys
from collections import Counter

FORMS = {"direct", "paraphrase", "summary", "inference", "unknown"}
EDITS = {"none", "ellipsis", "brackets", "both", "undeclared"}
STATUS = {"verified", "probable", "uncertain", "unknown"}
PRESENTED = STATUS | {"definite"}
BASES = {"self_id", "roster_track", "introduction", "voice_match",
         "diarization_only", "content_guess", "display_name", "none",
         "unknown"}
WEAK_BASES = {"diarization_only", "content_guess", "display_name"}
STRONG_VERBS = {"confirmed", "proved", "proven", "admitted", "revealed",
                "demonstrated", "断言", "証明", "認めた", "明らかにした"}
HEDGES = ["たぶん", "かもしれない", "かも", "くらい", "程度", "maybe",
          "might", "perhaps", "probably", "i think", "思う"]
NEGATIONS = ["ない", "ません", "なかった", "not ", "n't", "never", "no "]
UNKNOWN_LABEL = re.compile(r"unknown|uncertain|不明|未確認|speaker\s*\d+|話者\s*\d+", re.I)

def read_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))

def norm(s):
    return re.sub(r"[\s　、。,.!?！？「」『』“”\"'’]+", "", s or "").lower()

def digits(s):
    return re.findall(r"\d+(?:[.,]\d+)?", (s or "").replace(",", ""))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("quotes")
    ap.add_argument("--claims", default="",
                    help="第19弾 spoken-claims csv (id column) for claim_id links")
    ap.add_argument("--transcript", default="")
    ap.add_argument("--no-quotes", action="store_true",
                    help="declare the job quotes/attributes nobody")
    a = ap.parse_args()
    try:
        rows = read_csv(a.quotes)
        claim_ids = ({(r.get("id") or "").strip() for r in read_csv(a.claims)}
                     if a.claims else None)
        transcript = (open(a.transcript, encoding="utf-8").read()
                      if a.transcript else None)
    except OSError as e:
        print(f"error: {e}"); return 2
    ids = [(r.get("id") or "").strip() for r in rows]
    if len(ids) != len(set(ids)) or "" in ids:
        print("error: duplicate or empty id"); return 2
    if not rows:
        if a.no_quotes:
            print("NOTE no quotes/attributions (declared)"); return 0
        print("PENDING empty quote ledger: quoting nobody is a claim; "
              "declare --no-quotes if the job attributes nothing")
        return 1

    counts = Counter(); results = []
    def emit(label, fail, review, pending, note, checked_ok=False):
        if fail: v = "FAIL"
        elif pending: v = "PENDING"
        elif review and not checked_ok: v = "REVIEW"
        elif review:
            v = "PASS"
            note = note + [f"review closed by checked=ok: {m}" for m in review]
        else: v = "PASS"
        counts[v] += 1
        msgs = fail + pending + (review if v == "REVIEW" else []) + note
        results.append(f"{v} {label}" + (": " + "; ".join(msgs) if msgs else ""))

    for r in rows:
        g = lambda k: (r.get(k) or "").strip()
        gl = lambda k: g(k).lower()
        fail, review, pending, note = [], [], [], []
        form, edits = gl("form"), gl("edits")
        quoted, source = g("quoted_text"), g("source_text")
        who, label = g("attributed_to"), g("speaker_label")
        status, presented = gl("identity_status"), gl("presented_as")
        basis = gl("attribution_basis")
        checked = gl("checked")
        named = bool(who) and not UNKNOWN_LABEL.search(who)

        try:
            start, end = float(g("start_sec")), float(g("end_sec"))
            if end <= start:
                fail.append("end <= start: the quote has no span in the audio")
            span = end - start
        except ValueError:
            pending.append("start_sec/end_sec missing: a quote without a "
                           "timestamp cannot be checked against the audio")
            span = None
        if checked == "ng":
            fail.append("checked=ng: verification against the source failed")

        # --- words: form vs wording ---
        if form not in FORMS:
            pending.append("form undeclared (direct/paraphrase/summary/"
                           "inference): quotation marks are a verbatim "
                           "promise, paraphrase is not")
        elif form == "unknown":
            pending.append("form=unknown: decide verbatim-or-not before "
                           "this leaves the ledger")
        if not quoted:
            pending.append("quoted_text empty")
        if form in ("paraphrase", "summary", "inference") and gl("quote_marks") == "yes":
            fail.append(f"form={form} wearing quotation marks: marks promise "
                        "word-for-word; drop them or quote verbatim")
        if form == "direct":
            if edits not in EDITS or edits == "undeclared":
                pending.append("edits undeclared (none/ellipsis/brackets/both): "
                               "omissions and insertions inside a quote must "
                               "be shown, not silent")
            if not source:
                pending.append("direct quote without source_text: verbatim "
                               "cannot be verified from the quote alone")
            elif quoted:
                # segments outside [...] insertions and […] omissions must
                # appear in the source, in order
                body = re.sub(r"\[[^\]]*\]", "…", quoted)
                segs = [norm(s) for s in re.split(r"…|\.\.\.", body) if norm(s)]
                src, pos, ok = norm(source), 0, True
                for s in segs:
                    i = src.find(s, pos)
                    if i < 0:
                        ok = False; break
                    pos = i + len(s)
                if not ok:
                    fail.append("direct quote wording not found in source_text "
                                "in order: edited or paraphrased text in "
                                "quotation marks (show […] / [brackets] or "
                                "demote to paraphrase)")
                elif edits == "none" and norm(quoted) != src:
                    fail.append("edits=none but quote != source: silent edit "
                                "inside quotation marks")
            try:
                nseg = int(g("source_segments") or 1)
            except ValueError:
                nseg = 1
                pending.append("source_segments not numeric")
            if nseg > 1 and edits == "none":
                fail.append(f"composite quote from {nseg} source segments "
                            "presented as one utterance (edits=none): "
                            "splicing must be shown with […]")
            elif nseg > 1:
                review.append(f"composite quote from {nseg} segments: check "
                              "the join does not change the meaning")
            if span and quoted and len(norm(quoted)) / span > 12:
                review.append(f"{len(norm(quoted))} chars in {span:.1f}s "
                              f"({len(norm(quoted))/span:.0f}/s): too dense "
                              "for one span; spliced or mis-timestamped?")
        if form in ("paraphrase", "summary") and source and quoted:
            if norm(quoted) == norm(source):
                review.append("labelled paraphrase but word-for-word: it is "
                              "a direct quote; label and check it as one")
            if digits(quoted) != digits(source):
                fail.append(f"numbers changed in paraphrase "
                            f"{digits(source)} -> {digits(quoted)}: a "
                            "paraphrase may change words, not figures")
            neg = lambda s: sum(s.lower().count(n) for n in NEGATIONS)
            if neg(source) and not neg(quoted):
                review.append("negation present in source, absent in "
                              "paraphrase: meaning may have flipped")
        if form in ("paraphrase", "summary", "inference") and source:
            dropped = [h for h in HEDGES
                       if h in source.lower() and h not in quoted.lower()]
            if dropped:
                review.append(f"hedge dropped ({', '.join(dropped)}): "
                              "uncertainty must travel with the claim; "
                              "do not launder 'maybe' into certainty")

        # --- identity: evidence vs presentation ---
        if status not in STATUS:
            pending.append("identity_status undeclared (verified/probable/"
                           "uncertain/unknown)")
        if presented not in PRESENTED:
            pending.append("presented_as undeclared: how strongly the "
                           "output names this speaker is part of the claim")
        if basis not in BASES:
            pending.append("attribution_basis undeclared (self_id/"
                           "roster_track/introduction/voice_match/"
                           "diarization_only/content_guess/display_name/none)")
        if not who and not label:
            pending.append("neither attributed_to nor speaker_label: keep "
                           "an explicit Unknown/uncertain label instead of "
                           "a blank that later gets filled by plausibility")
        if named and basis in WEAK_BASES:
            why = {"diarization_only": "diarization groups voices; "
                   "Speaker N is a cluster, not a name",
                   "content_guess": "being mentioned in the speech does "
                   "not identify the speaker",
                   "display_name": "a display name is a connection, not "
                   "every voice captured on it"}[basis]
            fail.append(f"named attribution on basis={basis}: {why}")
        if named and basis in ("none", "unknown"):
            fail.append("named attribution with no identity evidence: "
                        "keep Unknown/uncertain until evidence exists")
        if named and basis == "voice_match":
            review.append("identity from voice resemblance alone: "
                          "corroborate with roster/introduction/self-id")
        if named and basis == "introduction":
            review.append("identity mapped from an introduction: the "
                          "mapping still needs checking at this span "
                          "(reconnects, shared mics, later turns)")
        if status in ("probable", "uncertain", "unknown") and presented == "definite":
            fail.append(f"identity_status={status} presented as definite: "
                        "the uncertainty is part of the attribution and "
                        "must stay visible")
        if status == "unknown" and named:
            fail.append("identity_status=unknown but a name is attached: "
                        "pick one; unknown kept visible is valid, "
                        "unknown-plus-name is a guess")
        if status == "verified" and basis in WEAK_BASES | {"voice_match", "none", "unknown"}:
            fail.append(f"identity_status=verified on basis={basis}: "
                        "verified needs self_id/roster_track-grade evidence")
        if not named and status in ("unknown", "uncertain"):
            note.append("left unattributed/uncertain: valid end state, "
                        "not a gap to fill by plausibility")
        if gl("overlap") == "yes" and presented == "definite" and named:
            review.append("overlapping speech attributed definitely to one "
                          "speaker: mark the overlap; a single-label turn "
                          "cannot represent both voices")
        if gl("nested") == "yes":
            inner = g("inner_attributed_to")
            if not inner:
                pending.append("nested quote without inner_attributed_to: "
                               "a quote inside a quote has two owners; "
                               "the inner words are not the outer "
                               "speaker's claim")
            elif inner == who:
                review.append("inner and outer attribution identical: "
                              "check this is really self-quotation, not "
                              "a collapsed nesting level")

        # --- reporting verb / context / claim link ---
        verb = gl("reporting_verb")
        if verb in STRONG_VERBS and (form in ("paraphrase", "summary", "inference")
                                     or status in ("uncertain", "unknown")):
            review.append(f"reporting verb '{verb}' upgrades the evidence: "
                          "'said' -> 'confirmed/admitted' changes the "
                          "claim, not just the style")
        if gl("context_checked") != "yes":
            if g("claim_id"):
                pending.append("factual claim quoted without context check: "
                               "enough surrounding context to preserve "
                               "meaning is part of the quote")
            else:
                review.append("context not checked: a verbatim excerpt can "
                              "still reverse meaning out of context")
        cid = g("claim_id")
        if cid and claim_ids is not None and cid not in claim_ids:
            fail.append(f"claim_id {cid} not in the spoken-claims ledger: "
                        "dangling link to the 第19弾 source table")
        if cid and status in ("uncertain", "unknown"):
            review.append("factual claim with uncertain attribution: the "
                          "source table proves the fact, not who said it; "
                          "keep both uncertainties visible")
        emit(f"{g('id')} {who or label or '?'} [{form or '?'}]",
             fail, review, pending, note, checked_ok=(checked == "ok"))

    if transcript is not None:
        known = set(ids)
        untagged = []
        for ln, line in enumerate(transcript.splitlines(), 1):
            if re.search(r"「[^」]+」|“[^”]+”", line):
                tags = re.findall(r"\[([A-Za-z0-9_-]+)\]", line)
                if not any(t in known for t in tags):
                    untagged.append(ln)
        if untagged:
            emit("transcript", [], [],
                 [f"quoted lines {untagged} carry no [qN] ledger tag: "
                  "a quote in the output that was never ledgered"], [])
        else:
            emit("transcript", [], [], [],
                 ["every quoted line carries a ledger tag"])

    for line in results:
        print(line)
    print("summary: " + " ".join(f"{k}={counts[k]}" for k in
          ("PASS", "REVIEW", "PENDING", "FAIL") if counts[k]))
    return 0 if not (counts["FAIL"] or counts["REVIEW"] or counts["PENDING"]) else 1

if __name__ == "__main__":
    sys.exit(main())

# Quote / speaker-attribution acceptance — synthetic worked runs (2026-12-26, transcribe 第23弾)

Script: `scripts/quote_attribution_acceptance.py quotes.csv
[--claims claims.csv] [--transcript FILE] [--no-quotes]`
Quotes: id, start_sec, end_sec, quoted_text, source_text, form
(direct|paraphrase|summary|inference|unknown), quote_marks, edits
(none|ellipsis|brackets|both|undeclared), source_segments,
attributed_to, speaker_label, identity_status / presented_as
(verified|probable|uncertain|unknown; presented_as also definite),
attribution_basis (self_id|roster_track|introduction|voice_match|
diarization_only|content_guess|display_name|none|unknown), overlap,
nested, inner_attributed_to, reporting_verb, context_checked,
claim_id (第19弾 spoken-claim link), checked (ok|ng|), note.
Claims: id, … (the 第19弾 ledger; the link is checked, not re-proved).

## Mixed ledger (synthetic)

| row | shape | verdict | why |
|---|---|---|---|
| q1 | direct, verbatim = source, self_id, claim c1 linked, context checked | PASS | words, grouping and identity each carry their own evidence |
| q2 | paraphrase wearing quotation marks; named from content_guess; probable presented as definite | FAIL | marks promise word-for-word; being mentioned does not identify the speaker; uncertainty must stay visible |
| q3 | direct, no name, label "Speaker 2", identity unknown presented as unknown | PASS | unattributed kept visible is a valid end state, not a gap to fill by plausibility |
| q4 | 「全部カバー」 quoted from 「多くのサービスをカバーします」, 2 segments spliced edits=none, named on diarization_only as verified, claim_id c9 dangling | FAIL | wording not in source in order; composite quote presented as one utterance; diarization groups voices, Speaker N is a cluster not a name; dangling 第19弾 link |
| q5 | nested quote, inner_attributed_to empty | PENDING | a quote inside a quote has two owners; the inner words are not the outer speaker's claim |
| q6 | paraphrase 980円 → 1980円, checked=ok | FAIL | a paraphrase may change words, not figures; checked never closes FAIL |
| q7 | direct verbatim, identity mapped from introduction, presented probable | REVIEW | an introduction mapping still needs checking at this span (reconnects, shared mics, later turns) |
| transcript | quoted line 2 without a [qN] tag | PENDING | a quote in the output that was never ledgered |

Summary: `PASS=2 REVIEW=1 PENDING=2 FAIL=3`, exit 1.

## Other cases checked

- Clean single row (q1 with --claims): PASS=1, exit 0.
- Declared edits done right: `[料金は]980円[…]です` against
  `料金は税込みで980円くらいです`, edits=both: PASS, exit 0 —
  segments outside […] / [brackets] must appear in the source, in
  order; what is inside the marks is the editor's, shown as such.
- Empty ledger: PENDING; with `--no-quotes`: NOTE, exit 0.
  Duplicate ids / missing file: exit 2.

## Reading the verdicts

- Three questions, three evidences: what was said (words), which
  voice (diarization grouping), which person (identity). A correct
  sentence under the wrong name is still wrong, and renaming every
  "Speaker 2" after hearing one introduction adds an attribution
  that needs its own basis at each span.
- Quotation marks are a verbatim promise about wording, not a
  confidence costume and not a truth claim: paraphrase, summary and
  inference never wear them; omissions take […], insertions take
  [brackets], splices across segments must show the join. A
  paraphrase keeps the figures, the negation and the hedge —
  dropping 「たぶん…くらい」 launders uncertainty into certainty,
  and reporting "said" as "confirmed / admitted / 断言" upgrades the
  claim, not just the style.
- Weak identity evidence stays weak in the output: content guesses
  (the person named in the speech), display names (a connection,
  not every voice on it) and diarization alone cannot carry a name;
  voice resemblance and introduction mappings are REVIEW until
  corroborated. Probable/uncertain/unknown presented as definite
  FAILs; "Unknown speaker" left standing PASSes.
- Overlap attributed definitely to one speaker, and nested quotes
  without an inner owner, are attribution losses, not formatting:
  mark the overlap, name both owners.
- A factual quote links to the 第19弾 spoken-claim ledger
  (claim_id): the source table proves the fact, this ledger proves
  who said it and in what words; an uncertain attribution keeps
  both uncertainties visible, and context must be checked so a
  verbatim excerpt does not reverse meaning.
- REVIEW closes only with checked=ok on that row; checked never
  closes FAIL (invented wording, spliced quote, changed figures,
  name on no evidence) or a missing declaration.

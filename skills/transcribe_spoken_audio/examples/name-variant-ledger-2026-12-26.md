# Proper-noun spelling-variant ledger — synthetic worked runs (2026-12-26, transcribe 第21弾)

Script: `scripts/name_variant_ledger.py entities.csv variants.csv [--transcript FILE]`
Entities: entity_id, canonical, kind, reading, source, source_type
(official|self|script|reference|memory|guess), do_not_change,
distinct_from, checked.
Variants: id, entity_id, variant, relation
(asr_error|spelling_variant|abbreviation|former_name|alias|
distinct_entity|common_word), evidence
(authoritative|context|ear|similarity_only|frequency|none),
occurrences, applied, replace_scope, word_boundary, expanded_first,
period, note.

## Mixed ledger (synthetic)

| row | shape | verdict | why |
|---|---|---|---|
| e1 ノキア・リー | coined, reading + script source, checked ok | PASS | canonical anchored in the script |
| e5 リー | source_type=memory | REVIEW | confirm spelling from official/self/script, not memory |
| v1 ノキアリー→ノキア・リー | spelling variant, context evidence, applied this_job | PASS | one entity, one spelling, scoped fold |
| v2 安倍し→あべし | ASR error, ear evidence, applied, but still in transcript | FAIL | the fold did not land (canonical mentions are scrubbed before counting, so ノキア inside ノキア・リー is not a false hit) |
| v3 Elias→Elisa Moreau | merged on similarity_only | REVIEW | near-names are often both real people; false merge |
| v4 github→GitHub | case-only difference, global replace | REVIEW | exact brand form + global scope need declaring |
| v5 リー→ノキア・リー | distinct_entity, applied | FAIL | a different person folded into the persona |
| v6 Lee→リー | frequency evidence, 6 occurrences, not folded | REVIEW | commonest ASR spelling is often wrong; two spellings remain |
| v7 ノキア (abbreviation) | no first expansion recorded | REVIEW, closed by entity checked=ok | human confirmation closes REVIEW, never FAIL/PENDING |
| v8 | entity_id not in entities.csv | FAIL | dangling variant |

Summary: `PASS=6 REVIEW=4 FAIL=3`, exit 1.

## Other cases checked

- Clean single entity + variant: PASS=2, exit 0.
- Empty ledger: PENDING; with `--no-proper-nouns`: NOTE, exit 0.
- Missing file: exit 2. Duplicate entity/variant ids: exit 2.
- First test run flagged ノキアリー (missing ・) as a case/kana-only
  difference and counted ノキア inside the canonical ノキア・リー as a
  leftover variant; fixed (case/kana-only test; canonical mentions
  scrubbed before counting) and re-tested.

## Reading the verdicts

- False merge > false split: folding two entities into one corrupts
  every mention and is hard to undo; leaving one entity in two
  spellings is visible and fixable. Similarity and frequency are
  candidate generators, never merge evidence.
- Register keep-distinct rows (distinct_entity / common_word) even
  though nothing is replaced: the ledger's job includes stopping a
  future similarity-based cleanup from merging them.
- Canonical spelling is what the person/brand uses (official / self /
  script), with reading recorded for person/coined names so
  same-reading and same-kanji neighbours stay separable.
- Applied replacements are whole-token and scoped (this_job/manual);
  global replace of a short or common-word variant corrupts unrelated
  text. Abbreviations need a first expansion; former names need a
  period, or dated material gets rewritten into the current name.

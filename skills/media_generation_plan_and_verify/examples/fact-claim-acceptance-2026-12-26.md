# Fact-claim / source-table acceptance — worked rows (第18弾, 2026-12-26)

Judging side of the team fact-check rule (procedure: reelkit skill).
One row per factual claim extracted from the script; generation does
not start until every row closes. Input columns:
`id,claim,kind,source_url,source_type,checked_date,source_date,support,counterexample_search,counterexample_found,volatile`

Synthetic run (`--today 2026-12-26`, plus `--script` with two lines):

| id | claim (abridged) | verdict | why |
|---|---|---|---|
| c1 | サブスクは全部カバー (universal, no source, no counterexample search) | FAIL | unsourced absolute assertion; confirming examples cannot close an all-claim |
| c2 | この曲は1998年発売 (primary source, checked 2026-12-25, support=supports) | PASS | source exists, was read, supports the exact wording, check date recorded |
| c3 | 全員が知っている曲 (source + supports, counterexample search none) | PENDING | universal claim without a recorded counterexample search |
| c4 | 唯一の公式配信 (counterexample found) | FAIL | weaken the wording or drop it, then re-row; never generate past it |
| c5 | 静かな夜が好き (opinion, no figure) | NOTE | not checkable as fact; only attribution is |
| c6 | 再生数は3000万回を超えたと思う (opinion + figure) | REVIEW | a fact hiding inside an opinion needs its own row |
| c7 | 料金は月額980円 (volatile, checked 86 days ago, source 2026-05-01) | REVIEW | prices/coverage move under the same wording; re-check |
| c8 | tertiary source, support=unchecked | PENDING | a citation existing is not a citation supporting the sentence |
| script:2 | サブスクは全部カバー。 (no `[cN]` tag in script) | PENDING | extraction completeness screen: marker/figure lines must tag a row |

Summary line: `PASS=1 NOTE=1 REVIEW=2 PENDING=3 FAIL=2`, exit 1.
Clean single-row table exits 0; duplicate id exits 2; zero rows is
PENDING unless `--no-factual-claims` declares the extraction pass.

Notes:

- The c1 shape is the real failure this closes: 「サブスクは全部
  カバー」asserted with no source table and no counterexample search.
  With a source but still no counterexample search it would be
  PENDING (c3); with a counterexample found, FAIL (c4).
- `support` is a human declaration after reading the source and
  comparing number/unit/date/scope/exceptions. The script cannot read
  the source for you; it refuses to let "URL present" stand in for it.
- `--script` tagging is a completeness screen, not proof: a
  paraphrased claim with no marker or figure still needs the human
  extraction pass.

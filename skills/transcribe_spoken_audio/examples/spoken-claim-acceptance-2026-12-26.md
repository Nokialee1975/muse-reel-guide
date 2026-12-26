# Spoken fact claims + correction ledger — worked rows (第19弾, 2026-12-26)

The delivered-speech end of the team fact-check rule: media 第18弾
closes the script's source table before generation; this checks what
the generated voice actually said against that table, and keeps the
ledger for claims corrected after posting. Inputs:
`spoken.csv` (`id,spoken_text,timestamp_sec,script_claim_id,origin,heard`),
`--script-claims` (the 第18弾 claims.csv), `--corrections`
(`id,reported_date,original_claim,correct_fact,source_url,kind,action,public_note,status,spoken_claim_id`),
`--transcript` for the extraction screen.

Synthetic run (`--today 2026-12-26`, script claims c1=1998年発売 /
c2=多くのサービスで聴ける / c3=月額980円):

| id | spoken / ledger row | verdict | why |
|---|---|---|---|
| s1 | この曲は1998年発売です (3.2s, c1, script, heard) | PASS | traces to a sourced row, figures match, wording ear-confirmed |
| s2 | サブスクは全部カバーしています (added, no row) | FAIL | generation added an unsourced absolute assertion; source it or cut it |
| s3 | 全部のサービスで聴けます (c2 kind=fact) | REVIEW | delivery strengthened 多くの to 全部, past what was sourced |
| s4 | 料金は月額1980円です (c3=980円) | FAIL | number drift in delivery is a new, unsourced claim |
| s5 | script_claim_id=c9 | FAIL | dangling link into the source table |
| s6 | 静かな夜が好き (improvised, no row) | REVIEW | no marker/figure, but confirm it carries no fact |
| s7 | heard=no, no timestamp | PENDING | a transcript is an index, not proof of wording, until listened to |
| transcript:2 | サブスクは全部カバーしています (no `[sN]` tag) | PENDING | extraction completeness screen |
| corr:k1 | 980円→1080円, source + caption_fixed + public note, closed | PASS | ledger complete and the action landed where the audience saw it |
| corr:k2 | 全部カバー correction closed, no source/action/note | FAIL | premature closure |
| corr:k3 | 3000万→8000万 labelled clarification, deleted, no note, open | PENDING | figures changed = correction not clarification; silent deletion erases the trail |
| corr:k4 | correct_fact identical to original | REVIEW | no-op ledger row |

Summary line: `PASS=2 REVIEW=3 PENDING=3 FAIL=4`, exit 1.
Clean single-row spoken table with `--script-claims` exits 0;
duplicate id exits 2; zero rows is PENDING unless
`--no-spoken-claims`; naming a script_claim_id without supplying
`--script-claims` is PENDING (linkage unchecked).

Notes:

- Low CER (第1弾) does not close this: one added sentence can be a
  small character distance and the only false claim in the piece.
  Conversely a paraphrase with identical figures and scope passes
  here while CER flags it — the two checks answer different
  questions (wording fidelity vs claim traceability).
- `heard` is a human declaration after listening at the timestamp.
  ASR wording over music/silence is exactly where invented claims
  hide (第18弾 non-speech events), so unheard rows never pass on
  transcript text alone.
- A correction is not closed by fixing the caption quietly: the
  ledger row (date / original claim / correct fact / source /
  action) plus a dated public note where the audience encountered
  the claim is the closure. Deleting the post without a note leaves
  everyone who already saw it with the wrong fact.

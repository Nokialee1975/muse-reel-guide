# Acceptance checks: process and provenance

Reference pack, plan versions, defect regression, candidate selection, provenance pack and script fact claims.

Paths in this file (`examples/`, `scripts/`) are relative to the skill folder `~/workspace/custom-skills/media_generation_plan_and_verify/`. Shared verdict rules and the item routing list are in `references/acceptance-item-checks.md`.

## Reference pack: close the inputs before generating (第8弾, 2026-12-24)

- The pack handed to the generator is a plan-time list, one row
  per slot: order, path, role, borrow, eye. Order is a
  conditioning variable, not filing — whichever pattern the team
  is testing (nearest-cell first, sketch-first 4-set, …), the
  plan states it (`--expect-first`) and the rows are 1..N with no
  gaps or repeats, so the handed-over order is reconstructable
  after the fact. Count is checked against the generator's
  stated ceiling (`--max-refs`, default 14): over-ceiling packs
  get their tail dropped or blended silently.
- One image, one job. Each row declares a role (nearest-cell /
  anchor / hairstyle / outfit / composition / background / prop /
  style / sketch …) and borrow text saying what to take and what
  to ignore. Two rows with the same role are REVIEW: same-job
  references are averaged into a compromise nobody chose, and
  when they disagree (hair length, outfit) the model resolves the
  conflict silently into a hybrid. Missing borrow text is
  PENDING — role separation was never declared. Fix order when
  output drifts: remove the conflicting reference, match
  crop/light, reduce count, and only then touch weights.
- Numbers close the mechanical defects: undecodable/missing
  file, byte-identical duplicate (sha256 — a wasted slot that
  double-weights one image, whatever its label says),
  near-duplicate by dHash distance (resized/re-saved copies of
  the same picture; flat images hash unreliably and are flagged
  instead), short side under the floor (default 512px REVIEW,
  half that FAIL — below it the borrowed detail is mostly
  upscaling artefacts), EXIF orientation carried only as
  metadata (some pipelines condition on the sideways stored
  pixels; bake orientation in), alpha channel (compositing
  ground is pipeline-chosen), and composition/background/pose
  references whose aspect conflicts with the target frame
  (crop/letterbox to the target aspect before handing over).
  Display dimensions are measured after EXIF transpose, as in
  delivery spec (第7弾).
- Numbers cannot tell whether the picture matches its label —
  wrong person, wrong outfit, busy background leaking into the
  shot. No eye check is PENDING however clean the measurements;
  eye ng is FAIL. This closes the pack itself; whether to
  generate at all, and with what prompt, stays with
  confirm_before_generating.
- Bundled check: `python3 scripts/reference_pack_acceptance.py
  pack.csv --expect-first nearest-cell` (order,path,role,borrow,
  eye). Worked rows in `examples/reference-pack-2026-12-24.md`.

Sources collected 2026-12-24 via Google search:
https://dev.to/jimmy_fa_df2a6d4a40947e2a/deterministic-multi-reference-image-workflows-aspect-locks-reference-weights-and-seed-control-10b2 ,
https://domer.io/blog/photorealistic-ai-images-multi-image-composition ,
https://www.ipad-safe.com/news/character-reference-sheet-for-ai ,
https://tutes.in/near-duplicate-images-perceptual-hash-postgres/

## Plan versions: which verdicts survive a plan change (第9弾, 2026-12-24)

- A PASS is evidence against the plan version it was earned
  under, not a property of the file. When the plan changes
  mid-production (reference pack swapped, telop cap loosened,
  script line edited, music added by hand), re-earning every
  verdict wastes the checks that cannot have moved, and carrying
  every verdict approves things never checked under the new
  plan. The middle path is traceability: each acceptance item
  declares `depends_on` plan keys at plan time, and a change
  stales exactly the items tracing to changed/added/removed
  keys. A link is a reason to look, not proof of impact — but
  no link is not proof of no impact either.
- Plan identity is content, not timestamp: fingerprint the
  sorted key=value set (sha256, whitespace-normalised) and stamp
  it on the acceptance list, so "which plan was this PASS
  earned under" is answerable after the fact. Duplicate plan
  keys or duplicate items are input errors, not last-one-wins.
- Classify the change before deciding depth: behaviour change
  (value, threshold, boundary, interface) stales dependents —
  loosening a cap stales too, because the old verdict tested
  the stricter rule and carrying it approves the untested band.
  Wording-only (clarification) is REVIEW, never auto-carry: a
  human confirms the rewording changed no behaviour, and that
  confirmation is recorded. Scope change (key added/removed)
  stales dependents and, for additions, usually needs a new
  acceptance item.
- Untraced evidence cannot carry: an item with no `depends_on`,
  or depending on a key in neither plan version, is REVIEW
  until the trace is fixed. A changed key no item depends on is
  an uncovered change (REVIEW) — add an item or record why none
  is needed; silence is how a music track or a new required
  caption line ships unchecked. Non-PASS verdicts stay OPEN
  across a plan change; a change never launders an open item
  into a pass. RETIRED items stay as history, uncounted, so a
  later reader can see which evidence was re-earned and which
  was carried over.
- Bundled check: `python3 scripts/plan_version_diff.py
  plan_old.csv plan_new.csv acceptance.csv` (plan: key,value,
  class; acceptance: item,depends_on,verdict; `*` = whole plan).
  Worked rows in `examples/plan-version-diff-2026-12-24.md`.

Sources collected 2026-12-24 via Google search:
https://reqlens.com/academy/requirements-change-impact-analysis ,
https://ones.com/blog/how-to-assess-the-impact-of-changing-a-technical-requirement-across-dependent-tests-in-2026/ ,
https://ones.com/blog/how-to-manage-requirement-changes-that-affect-test-cases/ ,
https://devexamples.com/articles/how-to-implement-monorepo-build-caching/

## Defect log: recurrence is an acceptance item (第10弾, 2026-12-24)

- A closed defect ticket explains history; it does not check the
  new file. Every defect in the log (template 第3弾) gets a
  regression row in the next version's plan-time list: defect id,
  area, severity, seen count, the check that would catch
  recurrence, check_kind (measured/eye/both), result on the
  CURRENT version. Confirmation (the fix worked once, on the
  version where it was fixed) is not regression (it stayed fixed
  through later changes): clear evidence stamped with an older
  version is PENDING, not PASS.
- Uncovered is a verdict, not an omission: a critical/major or
  repeat (seen>=2) defect with no check item is FAIL; a minor
  one-off without a check is REVIEW. Waivers are REVIEW with a
  recorded reason, never silent PASS — critical waivers
  especially. Retired defects stay in the log with their reason
  (history), but a retired defect that recurs is FAIL again.
- Repeat offenders earn trust slowly: seen>=3 needs clear_streak
  >=2 consecutive versions; one clear is provisional REVIEW.
  The check must be the cheapest reliable one that catches the
  user-visible failure (measured where numbers close it, eye
  where they cannot, both where each covers the other's blind
  spot) and must look around the fix — neighbours of the changed
  thing (adjacent cuts, other roles/slots), not only the exact
  original case, or the narrow ticket-shaped check misses the
  surrounding risk.
- Defects cluster: an area holding >=3 active defects, or >=40%
  of >=5, is flagged HOTSPOT even when each row is clear. That
  area gets neighbour checks and earlier attention next version;
  quiet areas get the smoke check, not equal effort. A clean
  regression run proves only that logged defects did not recur —
  it says nothing about defects never logged.
- Bundled check: `python3 scripts/defect_regression.py
  defects.csv --current-version v8` (defect,area,severity,seen,
  check,check_kind,result,checked_version,clear_streak,
  waiver_reason,status). Worked rows in
  `examples/defect-regression-2026-12-24.md`.

Sources collected 2026-12-24 via Google search:
https://alwaysqa.com/blog/how-to-turn-bug-reports-into-regression-tests/ ,
https://sudarshantechlabs.com/blog/regression-testing-strategy ,
https://trustedinstitute.com/concept/istqb-ctal-ta/test-analyst-in-risk-based-testing/risk-based-and-history-based-regression-test-selection/ ,
https://aqua-cloud.io/defect-clustering-software-testing/

## Candidate selection: gates first, score second, no least-bad winner (第11弾, 2026-12-24)

- Selecting one keeper from a batch is an acceptance item written
  before generating: hard gates (identity, required objects/strap,
  composition, destination fit), soft-score criteria, min-score,
  tie band + declared tiebreak, batch size N and the cap it draws
  on. Review in passes — reject blockers first, score survivors
  against the same brief, inspect detail only once the field is
  small — and judge survivors side by side at delivery size, not
  one at a time in arrival order (newest/first bias is not quality).
- Gates and scores do not trade: gate fail or eye ng is REJECT at
  any soft score (the prettiest candidate with the wrong outfit
  still loses), and every rejection carries a recorded reason.
  Gate pending, no eye judgement, or no score is HOLD — unjudged
  is not eligible, however promising it looks in the grid.
- A margin inside the tie band is a TIE, not a win: judgement
  scores are noisy, and the winner of a large batch won partly on
  that noise (winner's curse — its score overstates expected
  quality, more so as N grows and as near-duplicates shrink the
  effective N). Separate ties by the plan's declared tiebreak or
  a side-by-side eye judgement; never report the winner's score
  as the batch's expected quality.
- No eligible candidate, or best eligible under min-score, is
  NO_WINNER: do not lower the gate or promote the least-bad after
  seeing the batch. Read the rejection reasons instead — the same
  reason dominating (>=3 and >=half) is systematic: fix plan,
  prompt or reference before regenerating, or the next batch
  re-rolls the same defect. A recorded pick that is rejected,
  held, or not the winner must carry an override reason.
- Report N / eligible / hold / reject, the margin, and rejection
  reasons with the winner; "picked the best one" alone hides
  whether the batch nearly failed. Keep prompt/seed/settings and
  the full candidate table for the keeper.
- Bundled check: `python3 scripts/candidate_selection.py
  candidates.csv` (candidate,gate,score,eye,reason,picked,
  dup_group,tiebreak; --min-score/--tie-band). Worked rows in
  `examples/candidate-selection-2026-12-24.md`.

Sources collected 2026-12-24 via Google search:
https://hardeststories.com/ai-image-curation/ ,
https://koox.ai/posts/ai-image-generation-workflow-review-gate-refine-regenerate/ ,
https://www.preprints.org/manuscript/202608.2051 ,
https://buildwithaitoday.com/wiki/winners-curse

## Provenance pack: documented vs reproducible, never overclaim (第12弾, 2026-12-24)

- Every delivered artifact ships with a provenance pack beside it
  (key,value rows): artifact id/path/sha256, plan fingerprint
  (第9弾), full prompt text, hashed reference pack (第8弾) or
  declared none, model name/version/hosting, seed or a stated
  seed-unavailable reason, explicit settings summary, tool
  name/version, lineage parent id + edit list, AI disclosure
  label, approval by/verdict, and claim.level. The pack binds to
  exact bytes: hash mismatch or a missing file is FAIL, and the
  fix is re-earning verdicts, never editing the hash to match.
  Duplicate keys are input errors, not last-one-wins.
- Grade the pack honestly. DOCUMENTED means the archived file +
  hash is the truth and the recipe is supporting documentation.
  REPRODUCIBLE requires all of: pinned model version (not
  latest/main/auto), local hosting, prompt text (a prompt hash
  proves which prompt, it cannot re-run it), hashed references
  (names alone drift: same filename, different bytes), a recorded
  seed, explicit settings with no auto/default, and tool version.
  A seed alone reproduces nothing: weights, scheduler, library
  versions and hardware are part of the function, and hosted
  models roll forward under the same name, so the same seed maps
  to different output later. Claiming reproducible at documented
  grade is FAIL (overclaim), not a wording issue.
- A complete pack at documented grade is a PASS, with grade
  limiters (unpinned version, seed unavailable with reason) as
  NOTEs, not perpetual REVIEWs: the team often cannot pin a
  hosted model, and acceptance should reward recording that
  plainly instead of implying a re-run guarantee. Missing
  approval/disclosure is PENDING; references undeclared or prompt
  missing is FAIL; edits without tool version, parent lineage
  missing, or an approval verdict other than pass is REVIEW.
  This is the sidecar-record half of provenance; signed in-file
  manifests (C2PA/Content Credentials: assertions, ingredients,
  content-binding hash) travel with the file where supported,
  but a credential proves who signed which statements about
  which bytes, not that the statements are true, and platforms
  can strip it — keep the sidecar pack either way.
- Bundled check: `python3 scripts/provenance_pack.py pack.csv`
  (artifact.path resolved against the csv directory, or
  --base-dir). Worked rows in
  `examples/provenance-pack-2026-12-24.md`.

Sources collected 2026-12-24 via Google search:
https://providia.app/learn/ai-image-generation/reproducibility-and-budgets ,
https://theneuralbase.com/multimodal-generation/learn/advanced/versioning-generated-assets/ ,
https://aitoolsguidebook.com/en/articles/ai-image-seed-not-reproducible/ ,
https://alan-turing-institute.github.io/tea-techniques/techniques/c2pa-content-credentials/

## Script fact claims: source table + counterexample rule (第18弾, 2026-12-26)

- The fact-check procedure (extract claims, match each to a source,
  counterexample-search all/none/only claims, keep the source table
  with the script) lives in the reelkit skill; this is the judging
  side that closes it before generation. One row per factual claim
  in the plan-time list: claim text as worded, kind
  (fact/universal/nonexistence/superlative/opinion/prediction),
  source URL + source_type + checked_date, support verdict,
  counterexample search record, volatile flag. Split compound
  sentences first: one sentence can hold a true figure, a false
  superlative and an unchecked cause, and a single verdict hides
  which part failed. Pin scope (who/where/when/what is measured)
  before searching; a claim too vague to pin is a finding, not a pass.
- A citation existing is not a citation supporting the sentence:
  `support` is a human declaration after reading the source and
  comparing number/unit/date/scope/exceptions against the exact
  wording. Unchecked support is PENDING however official the URL
  looks; partial support is REVIEW (narrow the script to what the
  source says); contradicts is FAIL. Weak sources (tertiary/social/
  unknown) and undeclared source_type are REVIEW: find the primary/
  official record, and remember ten pages citing one press release
  are one source, not ten.
- Universal-class claims (全部/すべて/唯一/必ず/存在しない, all/
  never/only) cannot close on confirming examples: a recorded
  counterexample search is mandatory, missing is PENDING, and a
  counterexample found is FAIL until the wording is weakened or the
  claim dropped and re-rowed. A universal assertion with neither
  source nor counterexample search is FAIL outright (the
  「サブスクは全部カバー」shape). A fact row whose text carries
  universal markers but was classed fact is REVIEW: reclassify so
  the rule applies instead of routing around it.
- Dates are part of fitness: no checked_date is PENDING (the table
  cannot be re-audited), a future check date is FAIL, volatile
  claims (prices, service coverage, rankings) go REVIEW when
  checked >30 days ago or resting on a >180-day-old source, other
  claims at >365 days. A statement true of last year's data can be
  false under the same wording today.
- Opinion/prediction rows are NOTE (only attribution is checkable)
  unless they embed a figure or year, which is REVIEW: split the
  embedded fact into its own row; an opinion never launders a fact.
  Extraction completeness gets a screen, not a proof: with
  `--script`, lines carrying universal markers or figures must tag
  a claim id (`[c1]`), untagged is PENDING; zero rows is PENDING
  unless `--no-factual-claims` declares the extraction pass.
- Bundled check: `python3 scripts/fact_claim_acceptance.py
  claims.csv --script script.txt` (columns in the script header).
  Worked rows in `examples/fact-claim-acceptance-2026-12-26.md`.

Sources collected 2026-12-26 via Google search:
https://cantivia.com/guides/how-to-fact-check ,
https://androidexperto.com/how-to-fact-check-ai-research-without-relying-on-its-citations/ ,
https://jobhuntdaily.com/fact-checking-method-for-experts ,
https://edukatesingapore.com/2026/09/04/how-editorial-fact-checking-and-source-verification-work/

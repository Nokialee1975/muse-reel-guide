# Acceptance item checks

Paths in this file (`examples/`, `scripts/`, `references/`) are relative
to the skill folder
`~/workspace/custom-skills/media_generation_plan_and_verify/`.

This file routes to the per-item checks. For a named item, open its
detail file below with `muse.read` before judging: the thresholds,
verdict rules, rationale and sources for that item live there, and
the worked rows are in the named `examples/` file. Run the bundled
checker in `scripts/` where one is named; its header gives the CSV
columns and flags.

## Shared rules

- Write the acceptance row at plan time, one row per unit the item
  names (cut, segment, cue, candidate, claim, variant…), with the
  declarations that item requires. A whole-file check hides the one
  bad unit inside a healthy total.
- Numbers close mechanical defects; the eye or ear closes identity
  and meaning. Neither alone passes an item that requires both:
  missing eye/ear judgement or missing declaration is PENDING,
  however clean the numbers, and eye/ear ng is FAIL whatever the
  numbers say. REVIEW is a human decision still owed, not a pass.
- Undeclared is not absent. Zero rows is PENDING unless the item
  provides an explicit none-declaration (`--no-variants`,
  `--no-end-card`, `--hook-text none`, …) and the plan makes it.
- Measure the delivered file, not the master or the intention:
  re-encode, rotation metadata and platform crops change what the
  viewer gets.
- State the thresholds and limits used beside the verdicts. A limit
  loosened after a FAIL, or a threshold widened until a segment
  passes, is not a plan.
- Text that does not fit is split at a meaning boundary, shortened,
  or given more time — never shrunk to fit.
- Report the counts behind a verdict (measured, passed, pending,
  divergences by id, rejection reasons), not only the winner or
  the headline PASS.

## Choosing between near neighbours

- Face: 第2弾 closes a still/set (def4 + eye); 第4弾 adds time,
  one row per cut; 第21弾 is colour/exposure continuity at the
  cut, not identity.
- Audio: 第5弾 is per-segment presence/identity; 第16弾 is how
  loud the delivered file plays (integrated LUFS/true peak);
  第13弾 closes sudden loudness jumps, flash and text contrast.
- Text: 第6弾 is subtitle/telop cues against the speech window
  (4 chars/sec subtitle default); 第22弾 is every text element
  and simultaneous load (8 chars/sec large telop); 第20弾 is the
  closing card alone (12 chars/sec, nothing competing). Three
  contexts, three declared rates — do not borrow the fastest.
- Still vs opening vs closing: 第15弾 cover is the still that
  indexes the catalogue in grid/feed crops; 第17弾 hook is frame
  0 and the first 3 seconds; 第20弾 end card is the final frame
  a paused player keeps showing.
- File vs variant: 第7弾 is one file against its destination
  spec; 第19弾 is each aspect-ratio variant cut from the master.

## Items

### Identity and continuity — `references/acceptance-identity-and-continuity.md`

- Face/identity, def4 + eye (第2弾, 2026-12-22):
  `scripts/face_acceptance.py`; worked rows
  `examples/face-acceptance-2026-12-22.md`, copy-ready list
  `examples/acceptance-list-template.md`.
- Face stability across cuts in video (第4弾, 2026-12-22):
  `scripts/cut_face_stability.py`;
  `examples/cut-face-stability-2026-12-22.md`.
- Colour/exposure continuity across cuts (第21弾, 2026-12-26):
  `scripts/color_continuity_acceptance.py`;
  `examples/color-continuity-acceptance-2026-12-26.md`.

### Audio and loudness — `references/acceptance-audio-and-loudness.md`

- Audio per segment (第5弾, 2026-12-22):
  `scripts/audio_segment_acceptance.py`;
  `examples/audio-segment-acceptance-2026-12-22.md`.
- Delivered loudness, LUFS/true peak/balance (第16弾, 2026-12-24):
  `scripts/loudness_acceptance.py`;
  `examples/loudness-acceptance-2026-12-24.md`.

### Text and reading time — `references/acceptance-text-and-reading.md`

- Telop/subtitles per cue (第6弾, 2026-12-22):
  `scripts/telop_acceptance.py`;
  `examples/telop-acceptance-2026-12-22.md`.
- On-screen text reading time, whole-piece load (第22弾,
  2026-12-26): `scripts/reading_time_acceptance.py`;
  `examples/reading-time-acceptance-2026-12-26.md`.
- End card hold, reading time, series identity (第20弾,
  2026-12-26): `scripts/end_card_acceptance.py`;
  `examples/end-card-acceptance-2026-12-26.md`.

### Delivery and platform — `references/acceptance-delivery-and-platform.md`

- Delivery spec (第7弾, 2026-12-22): `scripts/delivery_spec.py`;
  `examples/delivery-spec-2026-12-22.md`.
- Accessibility: flash, contrast, text size, loudness jumps
  (第13弾, 2026-12-24): `scripts/accessibility_acceptance.py`;
  `examples/accessibility-acceptance-2026-12-24.md`.
- Loop playback seam (第14弾, 2026-12-24):
  `scripts/loop_acceptance.py`;
  `examples/loop-acceptance-2026-12-24.md`.
- Cover/thumbnail crops (第15弾, 2026-12-24):
  `scripts/cover_acceptance.py`;
  `examples/cover-acceptance-2026-12-24.md`.
- Opening hook, first frame + first 3 seconds (第17弾,
  2026-12-24): `scripts/hook_acceptance.py`;
  `examples/hook-acceptance-2026-12-24.md`.
- Aspect-ratio variants (第19弾, 2026-12-26):
  `scripts/aspect_variant_acceptance.py`;
  `examples/aspect-variant-acceptance-2026-12-26.md`.

### Process and provenance — `references/acceptance-process-and-provenance.md`

- Reference pack, close inputs before generating (第8弾,
  2026-12-24): `scripts/reference_pack_acceptance.py`;
  `examples/reference-pack-2026-12-24.md`.
- Plan versions, which verdicts survive a change (第9弾,
  2026-12-24): `scripts/plan_version_diff.py`;
  `examples/plan-version-diff-2026-12-24.md`.
- Defect log regression (第10弾, 2026-12-24):
  `scripts/defect_regression.py`;
  `examples/defect-regression-2026-12-24.md`.
- Candidate selection, gates first (第11弾, 2026-12-24):
  `scripts/candidate_selection.py`;
  `examples/candidate-selection-2026-12-24.md`.
- Provenance pack, documented vs reproducible (第12弾,
  2026-12-24): `scripts/provenance_pack.py`;
  `examples/provenance-pack-2026-12-24.md`.
- Script fact claims, source table + counterexample rule (第18弾,
  2026-12-26): `scripts/fact_claim_acceptance.py`;
  `examples/fact-claim-acceptance-2026-12-26.md`.

## Detail Files

- `references/acceptance-identity-and-continuity.md` — face/identity
  (第2弾), face stability across cuts (第4弾) and colour/exposure
  continuity (第21弾), with thresholds and sources. Open with
  `muse.read` when judging identity in a still or video, or colour
  jumps at a cut.
- `references/acceptance-audio-and-loudness.md` — audio per segment
  (第5弾) and delivered loudness/true peak/balance (第16弾). Open
  with `muse.read` when checking speech/music/silence per segment
  or how loud the delivered file plays.
- `references/acceptance-text-and-reading.md` — telop/subtitle cues
  (第6弾), whole-piece on-screen text load (第22弾) and end card
  (第20弾). Open with `muse.read` when checking any text in frame,
  its reading time, or the closing card.
- `references/acceptance-delivery-and-platform.md` — delivery spec
  (第7弾), accessibility (第13弾), loop seam (第14弾), cover crops
  (第15弾), opening hook (第17弾) and aspect-ratio variants
  (第19弾). Open with `muse.read` when checking a file against its
  destination, its cover/hook/loop, or a cropped/padded variant.
- `references/acceptance-process-and-provenance.md` — reference pack
  (第8弾), plan versions (第9弾), defect regression (第10弾),
  candidate selection (第11弾), provenance pack (第12弾) and script
  fact claims (第18弾). Open with `muse.read` before generating
  from a reference pack, after a plan change, when selecting a
  keeper, or when closing provenance or fact claims.

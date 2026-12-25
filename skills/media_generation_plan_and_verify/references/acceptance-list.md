# Acceptance list method and item checks

Paths in this file (`examples/`, `scripts/`) are relative to the skill folder `~/workspace/custom-skills/media_generation_plan_and_verify/`.

The acceptance-list workflow and the per-item checks below were grown
on the GitHub side (第2弾〜第17弾, 2026-12-22〜24) with worked examples
in `examples/` and checkers in `scripts/`. They complement the
reconciliation list above: write the list with the plan, carry it
through generation, close it out with measured values.

## Write the acceptance list with the plan

- With the plan, write one measurable check per promised quality:
  segment list in order with expected time windows, total duration,
  dimensions/aspect, transition and hold times, direction of arrows,
  chevrons, wipes and progress elements, scale continuity across cuts,
  which segments carry speech/music/silence, and the face/identity
  reference each cut must match.
- Name the materials and references in the plan itself (which reference
  image, cell, clip or file, in which order), not just the scene idea.
  A plan that names no material cannot be verified against material.
- State the generation count and the cap it draws on, and which cuts are
  deferred if the cap runs out. Never imply a full set from a partial one.
- Freeze the brief before judging: a clip that serves a different brief
  fails even when it looks impressive.

## Carry the list through generation

- Pass the same acceptance list to whoever or whatever generates or
  renders, and ask for measured values back, not a restatement of the
  settings that were requested.
- When a named tool or skill must be used, list in the plan which of its
  features will deliver each promised quality. If only a hand-made
  substitute ran, say so before presenting, not after being caught.
- Record defects with timecode and severity as they are found, so a
  fixed defect does not silently return in the next version.

## Close out with measured values, in passes

- Review the finished export, not the generation preview: encoding,
  resizing and the edit itself can add artifacts the preview hid.
- Pass 1, whole piece at normal speed without pausing: does it read as
  one coherent event, in the planned order?
- Pass 2, identity and continuity: face, clothing, object count, scale
  and background at start/middle/end of each cut and on both sides of
  each transition.
- Pass 3, motion and direction: frame-step the risky moments (fast
  movement, hands, occlusions, direction changes) and confirm animated
  elements point and move the way the plan said.
- Pass 4, audio per segment: speech/music present where planned, absent
  where silence was planned, lip sync within about 0.2 seconds.
- Pass 5, delivery: duration, dimensions, streams probed from the file;
  text fully inside frame; caption carries required wording (for this
  team, 「全部AI」 even in trials).
- Report each acceptance item as pass/fail with its measured value.
  A completion report that restates requested settings does not close
  the list. Regenerate only the failed cut under the same conditions.

## Worked example

業者デトックス CM v7, 2026-12-22
(`~/workspace/gdeto-cm-2026-12-22/gdeto_cm_v7_reelkit.mp4`).
Acceptance items carried from the plan: reelkit text-rich rendering,
chevron direction matching progress, keyword captions/annotations,
chapter progress, no warnings. Close-out measurement on the finished
file: duration 20.933 s, 720×1280, video+audio streams present
(ffprobe). Earlier versions are the defect log in action: v2 was too
thin, a chevron pointed against progress and was caught by eye, and
both were fixed and re-measured in later versions instead of being
reported as done from settings. Full note in
`examples/gdeto-cm-v7-2026-12-22.md`.

## Sources

Collected 2026-12-22 via Google search (no direct SNS investigation):

- Review the final export in passes, record defects with timecode and
  severity, frame-step risky moments:
  https://ruwana.studio/tag/cinematic-video/ and
  https://magichour.ai/blog/ai-video-quality-assurance-checklist
- Freeze the brief, approve the complete export not a still, continuity
  and audio-alignment checks before publishing:
  https://tryveo.ai/blog/ai-generated-video-quality-checklist-before-publishing
  and https://www.alternateaistudio.com/blog/ai-video-quality-control-checklist

## Alternatives for better results

- For a single edit's measurement mechanics, use
  [video_edit_output_verification](~/workspace/custom-skills/video_edit_output_verification/SKILL.md)
  directly; use this skill when plan, generation and verification span
  several steps or several hands.

Per-item checks are in `references/acceptance-item-checks.md` beside this file. Open it with `muse.read` when checking a named item.

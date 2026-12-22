# Plan and verify media generation

## Present the plan first

- Present a written plan before generating any image or video.

- List the stage structure, the generation count for each stage, and the total generation count.

- State what stays fixed across cuts, including framing, subject size, garment size, garment colour, garment shape, and camera position.

- State who moves what in each cut, including whether the subject touches the garment at all.

## Analyze the reference before you plan

- Watch the reference video body end to end before you write the plan.

- Never infer the reel content from its caption alone because the caption can describe a different scene than the video body shows.

- Record the reference audio track, lip sync timing and gesture timing as separate checks before you plan the cuts.

- Note the scene count, camera moves and subject actions from the video body and carry those notes into the plan.

- State any part of the reference you could not verify and treat it as unresolved instead of assuming it.

## Confirm understanding and material before assembling

- For a remake or an assembly from existing material, show your understanding and the scenario before you make anything. Name which original scenes are cut and how they enter, what text appears at what time, which transition or effect is used and with what intent, and confirm no topic from the original is dropped.

- Show the candidate existing clips or images themselves and ask whether each may be used before assembling. Never choose material unseen from a file name or thumbnail, and measure what can be measured, such as face similarity when a measurement route exists, before proposing a choice.

- Watch or read each candidate to its end before using it, so an unwanted tail such as a call-to-action card, a repeated line, or a line meant only for the final screen does not enter the body.

- Give every element you add an intent you can state, and search for what actually works as a hook before choosing one. A decoration with no stated purpose is not a hook, and movement of the text itself can be the hook instead.

- Treat a felt number in an instruction, such as a half-second annotation, as the user's sense of importance rather than a literal duration. Keep foreground material and annotations at different lengths and weights, and choose the actual length by intent.

- Carry only the current piece's material and jokes into it. When the user moves to the next piece, leave the previous piece's gag or theme behind unless they ask to reuse it.

- When the user hesitates over whether an element such as on-screen text is needed at all, do not guess which specific line survives. Name the exact text you would keep and the exact text you would drop, or offer a plain generic alternative, and get that choice confirmed before building. Keeping the most specific named line by default can keep the one line the user least wanted.

- When you revise a scenario, add to the previous version and never abridge it. Diff the revision against the previous scenario and confirm every earlier scene and topic is still present, because a tidier rewrite silently drops material the user already approved.

## Delegate production with the skill, not a summary of it

- When you delegate a reel, image or board build, name the relevant skill file in the brief and require reading it first and applying its principles. A summary of conditions you extracted is not a substitute, because principles recorded in the skill, such as text as large as possible and as much movement as possible, drop out of the summary.

- Verify the returned output against those principles yourself before showing it. A skill existing is not the skill being applied, and when its principles are missing from the output, find why they were not read or not followed and fix that mechanism, not only the instance.

## Keep the approved script and reference exact

- Count the spoken length before you present a script, in mora or the unit the format uses, and show the count. Never present an estimate as fitting the standard, and shorten or split the scene before generation when the count is over it.

- Apply a reading notation the user dictates to exactly that fragment, character for character, including which kana are hiragana or katakana and which numbers stay as digits. Leave every other character of the approved script untouched.

- Diff the script you are about to generate from against the approved script, and stop for approval before generating when anything beyond the named fragment changed, because a broader rewrite spends a generation the user did not approve.

- State where each piece of text lives, spoken line against caption against on-screen text, and keep a question the user placed in the spoken line in the spoken line.

- Check the reading of every ambiguous kanji compound in a narration script before rendering the voice, and write the intended reading beside it in the scenario. A text-to-speech reading guessed from the characters alone can pick the wrong reading, and the error is only heard after the render.

- Give a narrated piece summary on-screen text for viewers watching without sound. Summarise each scene in a short line rather than transcribing the narration, keep the screen from becoming all text, and label archival screenshots with their approximate year so the timeline reads without the voice.

- Carry the reference subject attributes as they are, including gender presentation, and change only attributes the user named. Name in the plan which attributes stay and which change, so an unnamed attribute is never added by the prompt.

## Scope and order the references

- When a generation takes several reference images, treat their order as a variable, not a fixed habit. The first reference can dominate, so a nearest angle and expression reference placed last may be overridden by general anchors placed first.

- Test order variants in small equal batches for each series or subject, such as nearest reference first against anchor first, and judge the survivors before scaling. Do not carry one series result over to another, because the winning order can differ by series.

- Pass as an image reference only what the image is meant to carry, such as the face master for identity. Write composition, pose, clothing and background as prompt text instead of passing a composition photo as an image reference, because the photo drags its own face and scene into the result and overrides the prompt. State for each reference what is taken from it and what is not, and check that the composition really is written into the prompt before generating.

- For a generated clip whose face and composition must hold, generate the scene image first and pass it as the starting frame rather than prompting from text alone. A starting frame is not an identity reference, so the identity-only rule above still governs the references used to make that image. Check the returned clip itself, face, expression and movement, before assembling the rest around it, and when the user specifies a fixed expression with blinking only, verify exactly that instead of accepting a livelier take.

## Prompt structure for image-to-video

Write each image-to-video prompt in five parts, and fill any missing part before generating:

- Preserve: the person, clothing, hairstyle, background, and held objects stay as in the reference frame.
- Camera: the shot size and the single camera move for the cut.
- Motion: the single main action of the cut. One cut, one camera move, one action.
- Final beat: how the cut lands at the end.
- Restrictions: what must not happen, stated explicitly (no camera shake, no object appearing, disappearing, deforming, or changing count, no text on held paper or panels collapsing or becoming unreadable).

## Identity lock block

- Write a fixed description block for the subject (age impression, hairstyle and hair colour, facial features, clothing, accessories) and reuse it verbatim in every cut's prompt. Do not rephrase or shorten it between cuts; paraphrase is how face, outfit, and age drift in.

- Use the block together with the reference image or expression × angle cell, not instead of it.

## Camera move whitelist and blacklist

- Allowed: locked-off, slow push-in, slow pull-out, slow orbit within about 90 degrees. Put a speed word (slow, gentle, steady) on every camera move.

- Avoid: handheld shake, FPV, whip pan, crash zoom. A purposeless constant-speed zoom and full-frame fades are what make a cut look like a moving slide deck; do not use them as filler.

- State "smooth stable camera, no camera shake" unless shake is the point of the cut.

## Object continuity

- The subject only touches or picks up objects already visible in frame. Nothing appears, disappears, deforms, or changes count mid-cut.

- Text written on held paper, panels, or boards is an object too: it stays readable and unchanged to the last frame.

## Performance size

- For talking hook reels, keep mouth movement minimal: small, restrained opening and closing, never a wide-open mouth, because a wider take reads as overacted.

- Keep facial expression, brow, and head movement equally minimal. Calm, natural delivery; held paper or panels stay still in both hands, body sway minimal.

- Lip movement still matches the spoken line; minimal does not mean out of sync.

## Edit element by element, never straight to a final

- Confirm each editing element on its own before rendering a final version, in the order the user is checking them, such as the cut points first, then the font and its kanji in a still, then shadow or logo treatment in a still.

- Treat approval of one element as approval of that element only. A confirmed cut does not approve the font, and a liked still does not approve the final render.

- Render the final version only after the user asks for it with the confirmed elements named, and keep the element stills so a later change re-renders from confirmed parts instead of restarting.

- Judge a morph or blend visually before measuring it. A simple transparency blend leaves ghosting, so warp the shape by landmarks and contour anchors first and mix texture after, and never report numbers from a blend the eye already rejects.

- Confirm the final still form before animating it. When a drawing, vector file or end page will move, render its finished form as a still and get that checked first, including fine details such as the eyes, because a defect in the final form is carried through every frame of the animation.

- When a sound effect carries texture, such as a pencil writing, prefer a real recorded sample over a synthesised imitation. If synthesised variants are rejected for not sounding like the real action, stop tweaking the synthesis and search for recorded material, then let the user audition the candidates.

- Verify every app icon, logo or similar mark against the real one before placing it. When the real mark cannot be found, for example because the app no longer exists, leave it out rather than substituting a similar-looking wrong icon.

- For a small local facial detail, such as reducing the dark of one eye, prefer an image edit constrained to that detail over manual pixel painting, which repeatedly lands on the wrong side or the wrong place. State which side in viewer terms, keep the eye shape and eyeliner unchanged, and confirm the image dimensions did not change.

## Generate only after approval

- Wait for the explicit go-ahead from the user before generating.

- Generate only the cuts the user approved, and stop at the approved count.

- Count completed cuts against the session generation cap, and name any deferred cuts explicitly instead of implying a full set.

## Verify the whole output before showing it

- Keep a reconciliation list of everything the user named for the piece and tick each item against the finished output before showing it. Cover topic and trivia points added along the way, material to exclude and material to use in full, annotations, transitions and text effects, and the end page in its named form, such as the moving version with its narration rather than a still. An item agreed in conversation and absent from the render is a defect, even when the render otherwise looks finished.

- Verify the finished video across its full duration, not from a few stills alone.

- Extract frames from the start, the middle, and the end of each cut, and compare garment size, garment colour, garment shape, subject action, and camera framing across those frames.

- Report any drift, self-action by the subject, collapse, or framing change you find, and do not present a cut as passed when verification found one.

- Check that a promised video exists before presenting a set as complete with video.

- Check audio per segment, not only overall loudness: a correct overall level can still hide a silent stretch in the middle. Verify speech is present and intelligible in each few-second segment, and that mouth movement and voice stay in sync (within about 0.2 seconds).

- When a cut fails verification, regenerate only that cut under the same conditions instead of redoing the set.

- Inspect every finished frame or page with your own eyes before showing it. Text stays fully inside the frame and inside its speech bubble or panel, never clipped at either edge and never sliding out of frame once it has entered.

- Check each speech bubble on its own page. The bubble is large with the text centred in it, and its single tail is a smooth, thick shape integrated with the bubble outline, curving toward the speaker's head and stopping before it reaches the face. A thin, long, straight tail that crosses the face and stabs into the mouth is a defect, and pointing the tail exactly at the mouth is not the criterion.

- Check the manga staging on each page, not only the bubbles. Concentration lines, effect lines, onomatopoeia, sparkles or sweat marks belong in the scene where they fit, and fixing one element such as the bubbles must not drop the staging the format calls for.

- When the user says a previous piece handled an element better, use that approved page or frame as the visual reference for the redo instead of re-deriving the element from a description.

- Keep a cropped face or figure at its original scale and aspect. A crop that stretches or rescales the face is a defect to fix before showing, not a framing choice.

- Check the piece as the destination platform displays it, not only at its file dimensions. A tall video inside a carousel can be cropped at the top and bottom to the centre band, and platform interface elements cover the edges of a reel, so keep the illustration, text and icons inside the surviving centre and safe area, preview that cropped view, and treat interface safe area as ahead of face avoidance when both cannot be satisfied. An end page designed for the full frame can lose its picture or text in the crop.

- Account for transition overlap in scene timing. A crossfade or wipe overlaps the neighbouring scenes, so a scene sized to its narration alone ends early and cuts the sentence. Add the overlap to the scene duration, then check every sentence start and end in the finished file for truncation and for a usable gap at each transition, including the direction a wipe or arrow travels.

## Deliver exactly the requested set, under a fresh name

- Build a report, sheet or carousel from only the sample set the user named, such as this run's ten images for one tool. Add no extra tools, past samples or comparison material the user did not ask for, and exclude or flag any sample made under different conditions, such as a different prompt, instead of mixing it in.

- Save every revised image, video or sheet you re-attach under a new file name, such as a `_v2` or `_v3` suffix, and never overwrite the same path. A same-name replacement can leave the client showing the old version, so the fix looks undone.

## Update the working document in the same pass

- Update the working how-to document in the same pass when a format rule, framing rule, or action rule changes.

- Record the failed variant and the rule that replaced it, so the next session does not relearn the same failure.

- Tell the user the document was updated in the same reply that reports the change.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Test a risky multi-stage idea with one pilot cut before committing to a full set.

- Prefer a single layering change over a multi-stage dressing change when the multi-stage version keeps drifting or collapsing.

- Reuse fixed first and last framing when a zoom or drift has crept into an earlier version.

## Carry one acceptance list from plan to close-out (ある第1弾, 2026-12-22)

- With the plan, write one measurable acceptance list: segment order
  with expected time windows, total duration, dimensions/aspect,
  transition and hold times, direction of arrows, chevrons, wipes and
  progress elements, scale continuity across cuts, which segments carry
  speech/music/silence, and the face/identity reference each cut must
  match. Name the materials and references in the plan itself.
- Pass the same list to whoever generates or renders, and ask for
  measured values back, not a restatement of requested settings. When a
  named tool must be used, list which of its features delivers each
  promised quality; if only a hand-made substitute ran, say so before
  presenting.
- Record defects with timecode and severity as they are found, so a
  fixed defect does not silently return in the next version.
- Close out on the finished export in passes: whole piece at normal
  speed; identity and continuity; motion and direction (frame-step the
  risky moments); audio per segment; delivery spec probed from the
  file. Report each item pass/fail with its measured value.
- Bundled check: `python3 scripts/check_acceptance.py <file>` probes
  duration, dimensions, and streams against expected values.

Worked example: 業者デトックス CM v7, 2026-12-22. Close-out measured
duration 20.933 s, 720x1280, video+audio streams present. Earlier
versions are the defect log in action: a chevron pointed against
progress, caught by eye and fixed in later versions. Full note in
`examples/gdeto-cm-v7-2026-12-22.md`.

Sources collected 2026-12-22 via Google search:
https://ruwana.studio/tag/cinematic-video/ ,
https://magichour.ai/blog/ai-video-quality-assurance-checklist ,
https://tryveo.ai/blog/ai-generated-video-quality-checklist-before-publishing

### Face/identity item: def4 + eye, neither alone (第2弾, 2026-12-22)

- Write the face item into the acceptance list at plan time: series,
  reference set/cell, def4 best/diff to measure (never mix def3
  numbers), eye judgement to record (2-axis 似てる/似てない ×
  最高/かわいい/許容範囲/ダメ, including 似てないけど可愛い).
- Close it only with both: eye 似てる + diff > 0 is PASS; eye ダメ is
  FAIL whatever the number; divergence (eye OK, diff <= 0) and
  似てないけど可愛い are REVIEW — cute is not identity, and the eye
  decides. No eye judgement yet is PENDING, however good the numbers
  (208/232 diff-positive still pending until judged).
- Batch close-out always reports: measured N, diff-positive X/N,
  diff-max series breakdown, eye judgements Y/N, divergences by id.
- Bundled check: `python3 scripts/face_acceptance.py measurements.csv`
  (id,series,best,diff,eye). Worked rows in
  `examples/face-acceptance-2026-12-22.md`; copy-ready list in
  `examples/acceptance-list-template.md` (第3弾).

Sources collected 2026-12-22 via Google search:
https://link.springer.com/article/10.1186/s13640-024-00645-0 ,
https://kahma.io/blog/choosing-an-arcface-verifier-thresholds-030-and-035.php

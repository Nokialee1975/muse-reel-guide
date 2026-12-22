# Media Generation Plan and Verify (Image Side)

## Plan before generating

- Write the generation plan first and get it confirmed before making images: subject, composition, aspect ratio, count, and where the result will be used.

- List the invariants that must not change, such as face identity, hairstyle, outfit, and background country or season. Turn that list into both prompt wording and the review checklist.

- Choose reference images deliberately. Prefer a small set of consistent references (front, angle, profile) over many varied ones, and state what each reference is for (face only, outfit only, composition only).

- Downscale large references before generation (long edge about 1024px, 640px if uploads keep failing) and record the exact references, prompt, and settings used for every output.

### Plan template (one sheet per batch, fill before generating)

Copy this and fill every field; an empty field is a question to resolve, not a default to assume silently.

```text
Purpose / destination slot:        (where used, display size, crop that will be applied)
Subject (one plain sentence):
Composition:                       (framing, subject position/size in frame, negative space, what is cropped out)
Format:                            (aspect ratio, count, file type/size limits)
FIXED blocks (same wording, same order, every item):
  Style / Light (named source) / Camera / Palette / Texture:
CHANGING per item:                 (the one named variable that differs item to item)
Invariants — MUST (gate):          (falsifiable statements, e.g. "exactly 1 person", "scarf is blue", "no text anywhere")
Invariants — SHOULD (graded):      (mood, detail level, variety across the batch)
Avoid:                             (what must never appear)
Text policy:                       (no text / exact text added later in a design tool / placeholder only)
References (role per file):
  - <file> controls: face only | outfit only | composition only | colour only
  - <file> must NOT transfer:      (e.g. its background, its hairstyle)
Sample first?                      (yes if format/character is new; batch only after sample passes)
```

- Separate FIXED from CHANGING: revising a prompt must not silently rewrite three unrelated decisions. When iterating, change one CHANGING variable (or one FIXED block, versioned) at a time and note which.
- Write invariants as falsifiable atomic statements ("exactly three dogs", "background is a Japanese street in winter"), not adjectives ("nice", "consistent"). Each MUST invariant becomes one row of the scoring sheet below, unchanged.
- Give every reference a role and a non-transfer list; a reference without a stated role transfers everything, including what you did not want.

### Atomic scoring sheet (one per image)

| # | Criterion (copied from plan) | Type | Verdict | Evidence (where in image) |
| --- | --- | --- | --- | --- |
| 1 | e.g. exactly 1 person | MUST | satisfied / partial / contradicted |  |
| 2 | e.g. no text or signage lettering | MUST | satisfied / partial / contradicted |  |
| 3 | e.g. hands: 5 fingers, grip wraps object | MUST | satisfied / partial / contradicted | checked at 100% |
| 4 | e.g. mood / lighting matches brief | SHOULD | satisfied / partial / contradicted |  |

- Gate first, never average: any MUST = contradicted fails the image outright, however good the rest looks. A beautiful image with the headline misspelled is unusable, and an average would hide that.
- SHOULD rows may be partial; record how many and whether the batch as a whole still meets the brief. Do not convert the sheet into one total score for the pass/redo decision (a total may be kept for comparing tools on the same brief only, with gates still applied first).
- Verdict needs evidence, not impression: name the location checked ("left hand at 100%", "sign top-right read character by character"). No evidence = not checked.
- The sheet is filled at full size, in plan order, for every image including remakes (full re-check, not only the fixed row).

## Generate in a controlled batch

- Generate a sample first when the format is new, and only batch after the sample passes.

- Keep one variable changing at a time when iterating, so a failure can be attributed to prompt, reference, or settings.

- Stop on quota or rate-limit errors for that day or provider. Do not retry through another route to bypass a limit.

## Verify every output

- Check each image against the invariant list at full size: identity drift, hands and anatomy, text accuracy character by character, background signage and season, outfit continuity, and aspect ratio.

- Score requirements atomically (satisfied, partial, contradicted) instead of giving one overall quality score, so a critical defect is not hidden by good looks.

- For a series, compare outputs against each other and against the reference set, not only against the prompt.

- Record pass or redo per image with the reason. Remake only the failed items under the same conditions, and keep the originals until the replacement passes.

- After any re-edit or remake, run the whole checklist again, not only the fixed item: fixing one defect often breaks another (identity, outfit, background).

### Common failure modes: check and usual fix

| Defect | Fastest check | Usual fix |
| --- | --- | --- |
| Hands / fingers (extra, fused, wrong grip) | Zoom to 100% on every hand; count fingers; check grip wraps the object | Simplify pose, hide or shrink hands, inpaint only the hand region; expect several remakes if hands are central |
| Garbled text / signage | Read every surface bearing marks, character by character, incl. background signs | Prompt for blank/unlabelled surfaces and add exact text afterwards in a design tool; never rely on the model for exact wording |
| Identity drift across a series | Compare side by side against the reference set, not memory | Same reference set and same invariant wording in same order; edit from a passed check image instead of separate generations |
| Object coherence / counts | Trace each object to its edges; count people and key objects | Simpler scene, explicit count wording, remake that item only |
| Lighting / shadow / physics | Name the light source; check all shadows and reflections agree | Specify a single named light source in the prompt |
| Background architecture / season / country | Check verticals, repeating patterns, signage language, season cues | Simpler background or shallower depth of field; state country/season as invariants |
| Batch sameness or inconsistency | View the batch together: too alike where variety was wanted, or mismatched colour/light where shown together | Vary one named variable per item; lock colour temperature and lighting for items shown together |

- A polished look is not evidence of correctness: clean rendering gives no signal that content, counts, or constraints are right. Check only what you fear and you will miss the rest, so walk the invariant list in order every time, at full size, not from a thumbnail.

## Hand over with provenance

- Deliver each image with its generation record: prompt, references, model or tool, date, and verification result.

- State plainly what was not verified, such as details only visible at print size or text in a language the reviewer cannot read.

## Sources

- https://dev.to/aitopkit/ai-image-editing-in-2026-a-practical-quality-control-checklist-47ii
- https://domer.io/blog/consistent-ai-character-workflow-image-video
- https://ai-magister.com/en/articles/ai-image-generator-evaluation-checklist
- https://www.seopix.ai/blog/ai-image-quality-control-checklist
- https://mentoor.io/skills/media-image-gen/common-failures
- https://img.now/learn/9-things-ai-image-generators-still-cannot-do-well
- https://texttoimage.cloud/troubleshoot-ai-generated-images-prompt-problems
- https://www.saschabutschalowski.com/notes/image-prompt-library
- https://dev.to/captainchaozi/a-practical-workflow-for-reusable-ai-image-prompts-3gkl
- https://bestaimagegenerator.com/how-to-evaluate

## 実機確認と細部チェック（2026-12-22反省から）
- 手順系コンテンツは作る前に実機で全手順を確認する。設定項目名・場所・選択肢は実機が正（例: 設定→アプリ→Googleは実機に無く、長押し→アプリ情報が正だった）。
- 原因・手順のパターンを洗い出す（例: バッテリーセーバー→制限なし／バックグラウンド未許可／通知OFFの3パターン）。
- 作った後は自分で細部までチェックして直す: コンタクトシート目視（画面内の文字・ロゴ・色が主題と合っているか。例: Googleの場面にLINE風画面）、音声と映像の尺一致（転換の重なり分を引く）、ナレーションが最後まで切れていないか。
- アカウントのキャラクターはアイコン等の実物を見てから作る。 invent しない。

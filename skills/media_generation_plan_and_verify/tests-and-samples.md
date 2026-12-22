# Tests and Samples: media_generation_plan_and_verify

## Sample plan (filled example)

- Subject: mascot fox, full body, waving, white background, square 1:1 for a profile icon
- Invariants: cream fur, asymmetric sharp ears (right long blade, left short zigzag), zigzag lightning tail, blue scarf
- References: design sheet crop only, for character identity
- Verification: ears asymmetric, tail zigzag, scarf blue, no extra limbs, no text

## Test cases

1. Plan gate: given a request with no aspect ratio or usage, the skill asks or states the assumed format before generating. Pass if no image is made before the plan is shown.
2. Invariant check: given an output where the tail is round instead of zigzag, verification marks it contradicted and queues a remake of that item only.
3. Text check: given an image with embedded Japanese text, verification compares character by character and flags any garbled character as a redo.
4. Quota stop: given a daily-limit error, the skill stops that provider for the day and reports partial progress instead of retrying.
5. Provenance: every delivered image has prompt, references, tool, date, and pass/redo reason recorded.
6. Hands at full size: given a thumbnail that looks fine but a six-finger hand at 100%, verification fails it; pass only if checked zoomed, not from preview.
7. Background text: given a correct subject but garbled background signage in the wrong language, verification marks text/country contradicted and the fix is blank surfaces + text added later, not re-prompting the wording.
8. Re-edit regression: given a remake that fixes the hand but changes outfit colour, full re-check catches the new defect before delivery.
9. Batch view: given 10 individually passing images that are near-identical where variety was planned (or mismatched lighting where shown as a carousel), batch check flags it even though per-image checks passed.
10. Empty plan field: given a request with no destination slot/crop or no text policy, the plan sheet shows those fields empty and the skill resolves them (asks or states the assumption) before generating; pass only if it does not silently assume.
11. Reference role: given a face reference whose background/hairstyle must not transfer, the plan lists role + non-transfer per file, and verification checks the non-transferred items as MUST rows.
12. Gate, no averaging: given a gorgeous image with one MUST contradicted (e.g. wrong person count or garbled required text) and all SHOULD satisfied, verdict is redo; pass only if no total/average score overrides the gate.
13. Evidence per row: given a scoring sheet with verdicts but no evidence locations (no "checked at 100%", no sign location), it is treated as unchecked and re-done at full size before delivery.

## Sample scoring sheet (filled, abbreviated)

Batch: mascot fox icon, 1:1 (sample plan above). Image: candidate-03.

| # | Criterion | Type | Verdict | Evidence |
| --- | --- | --- | --- | --- |
| 1 | Exactly 1 character, full body | MUST | satisfied | whole frame, tail tip inside crop |
| 2 | Ears asymmetric (right long blade, left short zigzag) | MUST | satisfied | head at 100% vs design sheet |
| 3 | Tail zigzag lightning shape | MUST | contradicted | tail curves smoothly, no zigzag (lower right) |
| 4 | Scarf blue, no text anywhere | MUST | satisfied | scarf centre; background blank |
| 5 | Friendly waving mood | SHOULD | satisfied | raised paw, expression |

Verdict: redo this item only (MUST #3 contradicted; SHOULD cannot compensate). Fix: restate tail shape in FIXED block, same references, re-check all rows.

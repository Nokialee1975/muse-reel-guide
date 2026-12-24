# Image-to-video prompt detail

Open this file when writing an image-to-video prompt or checking a talking hook reel take. It holds the five-part prompt structure, the identity lock block, camera moves, object continuity and performance size.

## Prompt structure for image-to-video

Write each image-to-video prompt in five parts, and fill any missing part before generating:

- Preserve: the person, clothing, hairstyle, background, and held objects stay as in the reference frame.
- Camera: the shot size and the single camera move for the cut.
- Motion: the single main action of the cut. One cut, one camera move, one action.
- Final beat: how the cut lands at the end.
- Restrictions: what must not happen, stated explicitly (no camera shake, no object appearing, disappearing, deforming, or changing count, no text on held paper or panels collapsing or becoming unreadable).

## Identity lock block

- Write a fixed description block for the subject (age impression, hairstyle and hair colour, facial features, clothing, accessories) and reuse it verbatim in every cut's prompt. Do not rephrase or shorten it between cuts, because paraphrase is how face, outfit, and age drift in.

- Use the block together with the reference image or expression × angle cell, not instead of it.

## Camera move whitelist and blacklist

- Allowed by default: locked-off, slow push-in, slow pull-out, slow orbit within about 90 degrees. A larger orbit or travel is used only when the user explicitly asks for the move to be visible and accepts the face risk. Put a speed word (slow, gentle, steady) on every camera move.

- Avoid: handheld shake, FPV, whip pan, crash zoom. A purposeless constant-speed zoom and full-frame fades are what make a cut look like a moving slide deck, so do not use them as filler.

- State "smooth stable camera, no camera shake" unless shake is the point of the cut.

## Object continuity

- The subject only touches or picks up objects already visible in frame. Nothing appears, disappears, deforms, or changes count mid-cut.

- Text written on held paper, panels, or boards is an object too: it stays readable and unchanged to the last frame.

## Performance size

- For talking hook reels, keep mouth movement minimal: small, restrained opening and closing, never a wide-open mouth, because a wider take reads as overacted.

- Keep facial expression, brow, and head movement equally minimal. Calm, natural delivery, and held paper or panels stay still in both hands, body sway minimal.

- Lip movement still matches the spoken line, and minimal does not mean out of sync.

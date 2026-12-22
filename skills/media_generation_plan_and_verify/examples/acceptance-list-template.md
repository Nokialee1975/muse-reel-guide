# Acceptance list template (第3弾, 2026-12-22)

Copy into the plan before generating. One row per promised quality;
close each row with a measured value from the finished file, never a
restatement of requested settings.

| # | item | promised (plan) | measured (finished file) | verdict |
|---|---|---|---|---|
| 1 | segments in order + time windows | | | |
| 2 | total duration | | ffprobe: | |
| 3 | dimensions / aspect | | ffprobe: | |
| 4 | transition + hold times (each cut) | | frame-step: | |
| 5 | direction: arrows/chevrons/wipes/progress | | eye, frame-step: | |
| 6 | scale continuity across cuts | | both sides of each cut: | |
| 7 | audio per segment (speech/music/silence) | | listen + transcript check: | |
| 8 | face/identity per cut (series, reference, def4 best/diff, eye) | | face_acceptance.py: | |
| 9 | text inside frame, required caption wording | | eye: | |
| 10 | generation count vs cap; deferred cuts named | | | |

Defect log (timecode, severity, fixed in which version — a fixed
defect must not silently return):

| timecode | defect | severity | fixed in |
|---|---|---|---|
| | | | |

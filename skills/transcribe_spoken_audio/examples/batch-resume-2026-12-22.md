# Batch resume / failure isolation test (第4弾, 2026-12-22)

Inputs: `silence.wav` (2 s generated silence) and `corrupt.mp4`
(9 bytes of text). Run with `scripts/batch_transcribe.py out ...`:

```
run: silence.wav (no done record)
run: corrupt.mp4 (no done record)
done: silence.wav -> silence.json
failed: corrupt.mp4: InvalidDataError: ... Invalid data found ...
summary: done=1 skipped=0 failed=1   (exit 2)
```

Re-running the same command retries only the failure:

```
skip: silence.wav (done, hash+settings match)
run: corrupt.mp4 (no done record)
failed: corrupt.mp4: InvalidDataError: ...
summary: done=0 skipped=1 failed=1   (exit 2)
```

Changing a setting invalidates the skip (`--beam-size 1 --plan-only`):

```
run: silence.wav (settings changed)
```

`out/manifest.jsonl` holds one `done` record (input sha256, settings
fingerprint, output name, transcript, seconds) and one `failed` record
per attempt with the error; `out/silence.json` has empty transcript and
no segments, as expected for silence under VAD.

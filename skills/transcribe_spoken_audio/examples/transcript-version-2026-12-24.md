# Transcript version diff — worked synthetic runs (2026-12-24, 第10弾)

Old transcript: clip.mp4, input_sha256=aaa111, small/int8/cpu/ja,
beam 5, library 1.2.1, one segment 「静かな夜が、好きなの。」
Verdicts: cer / allowlist / word_sync / review_queue / ear_listen /
model_claim PASS, one cer FAIL, one cer RETIRED.

## Model upgrade, derived artifacts identical (small -> medium, lib 1.2.1 -> 1.3.0)

Text/timing/signals hashes identical, changed=settings only.
CARRY=5 (cer, allowlist, word_sync, review_queue, ear_listen),
STALE=1 (model_claim — "small scores Y" died with the model even
though the text came out equal), OPEN=1, RETIRED=1, exit 1.

## Text changed (extra ね / です inserted)

changed=text. STALE: cer, allowlist, word_sync, review_queue,
model_claim. CARRY: ear_listen only — ears heard the clip, not the
transcript, so a re-decode alone does not stale listening.

## Timing-only shift (+0.5s) / signals-only shift (avg_logprob -0.2 -> -1.4)

Timing: STALE=word_sync only, CER carries. Signals:
STALE=review_queue only, everything else carries. Invalidation
follows what each verdict is a function of, not the whole blob.

## Input hash changed, same filename

changed=input. STALE=6, ear_listen included: every verdict
described the old clip.

## Untraced provenance (no input_sha256, hotwords on one side only)

REVIEW=5 (input identity untraced; ear cannot prove it heard this
audio), STALE=model_claim (settings_unknown), exit 1. Missing
provenance is never assumed unchanged.

## Script / profile changed, transcript identical

--new-script-sha256 differs: cer+allowlist STALE, rest CARRY.
Identical provenance with matching script+profile: CARRY=1, exit 0.
Duplicate verdict item: input error, exit 2.

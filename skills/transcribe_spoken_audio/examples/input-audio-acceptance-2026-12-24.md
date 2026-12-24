# Input-audio acceptance (第13弾, 2026-12-24)

Synthetic WAVs (tones/noise standing in for speech) through
`scripts/input_audio_acceptance.py`. The point is the fix/no-fix
decision before decoding, not a quality score.

## Clean 16 kHz mono bursts → PASS (exit 0)

```
clean.wav: 16000 Hz, 1 ch, 3.00s, peak -10.5 dBFS, channel RMS -14.4 dBFS
VERDICT PASS (FAIL=0 REVIEW=0 NOTE=0)
```

## Clipped → FAIL, normalising cannot help

```
clipped.wav: 16000 Hz, 1 ch, 2.00s, peak -0.0 dBFS, channel RMS -1.2 dBFS
FAIL   clipping: 20080 full-scale samples (62.75%), longest run 23 samples
       fix: information destroyed at capture; normalising cannot restore it...
VERDICT FAIL (FAIL=1 REVIEW=0 NOTE=0)   exit 1
```

## Quiet but clean → REVIEW, loudness-normalise (fixable)

```
quiet.wav: peak -40.0 dBFS, channel RMS -43.0 dBFS
REVIEW level: active RMS -43.0 dBFS (quiet)
       fix: loudness-normalise (e.g. loudnorm I=-16 TP=-1.5) before decoding
VERDICT REVIEW   exit 1
```

Quiet is a prep step; clipped is a re-record. Treating both as
"bad level" wastes the one fix that works and applies it where it
cannot.

## Stereo traps a mono conversion would hide

```
dead.wav: 48000 Hz, 2 ch, channel RMS -13.5/-120.0 dBFS
REVIEW dead_channel: right channel near-silent
NOTE   sample_rate: 48000 Hz (decoder resamples to 16 kHz)
VERDICT REVIEW (FAIL=0 REVIEW=1 NOTE=1)

phase.wav: channel RMS -13.5/-13.5 dBFS
FAIL   phase: channel correlation -1.00: mono downmix cancels speech
VERDICT FAIL
```

Run the check on the original before `ffmpeg -ac 1`: after downmix
the dead channel is invisible and the phase-inverted pair looks
like silence. Activity/level are measured on the loudest channel
for the same reason (an early version averaged to mono and
reported phase-inverted speech as no_speech).

## Bandwidth already lost + dead air

```
low8k.wav: 8000 Hz, 4.00s
FAIL   sample_rate: 8000 Hz (<16 kHz; consonant band already missing...)
REVIEW leading_silence: 3.0s before first active frame
VERDICT FAIL (FAIL=1 REVIEW=1 NOTE=0)
```

Upsampling to 16 kHz invents no consonants; decode as-is and
expect sibilant errors, or re-record. Leading silence is trimmed
or VAD'd (第2弾), with the offset noted for word timings (第8弾).

## Noise floor, estimated only when pauses exist

```
noisy2.wav: channel RMS -27.0 dBFS
REVIEW noise_floor: quiet-decile RMS -34.3 dBFS, loud decile only 10.0 dB above it
       fix: ... denoise only if an A/B on hand-checked clips improves CER
VERDICT REVIEW
```

A continuous loud signal has no quiet frames, so there is no floor
estimate; the check stays silent instead of calling the signal its
own noise (an early version flagged clean continuous audio).

## Silence with speech expected → FAIL; non-WAV → exit 2

```
silence.wav --expect-speech: FAIL no_speech ... VERDICT FAIL
/etc/hosts: INPUT ERROR: cannot read WAV ... exit 2
```

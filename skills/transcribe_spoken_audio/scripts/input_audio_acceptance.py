#!/usr/bin/env python3
"""Pre-decode input-audio acceptance for transcription (第13弾).

Decide, before decoding, what to fix and what to leave alone. Level
and format are fixable (mono 16 kHz, loudness normalisation);
clipping, a dead/phase-cancelled channel and lost bandwidth are
not recoverable by normalising louder. Denoising is never a
default fix: it trades familiar noise for unfamiliar artefacts, so
it needs an A/B on hand-checked clips first. This tool only
measures a PCM WAV and reports PASS / REVIEW / FAIL with the fix
each finding implies; it never modifies the audio. Convert other
containers first (ffmpeg -ac 1 -ar 16000 -c:a pcm_s16le), but run
this on the ORIGINAL too: converting first hides channel imbalance,
clipping headroom and the true sample rate.

Thresholds are gates, not quality scores: quiet-but-clean audio
normalises fine, loud clipped audio does not. Silence findings
point at VAD/trim (第2弾), not at deleting pauses blindly, because
word timings (第8弾) are measured against the submitted timeline.

Exit 1 if REVIEW or FAIL; 2 on unreadable/unsupported input.
"""
import argparse, math, struct, sys, wave

def db(x):
    return 20 * math.log10(x) if x > 0 else -120.0

def read_wav(path):
    try:
        w = wave.open(path, 'rb')
    except Exception as e:
        print(f'INPUT ERROR: cannot read WAV {path}: {e}', file=sys.stderr)
        print('Convert first, e.g. ffmpeg -i in -c:a pcm_s16le out.wav '
              '(keep channels/rate for this check)', file=sys.stderr)
        sys.exit(2)
    ch, width, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
    raw = w.readframes(n); w.close()
    if width not in (1, 2, 3, 4) or ch < 1 or sr <= 0:
        print(f'INPUT ERROR: unsupported WAV ch={ch} width={width} sr={sr}', file=sys.stderr)
        sys.exit(2)
    samples = [[] for _ in range(ch)]
    if width == 1:
        vals = [(b - 128) / 128.0 for b in raw]
    elif width == 2:
        vals = [v / 32768.0 for v in struct.unpack(f'<{len(raw)//2}h', raw)]
    elif width == 3:
        vals = []
        for i in range(0, len(raw) - 2, 3):
            v = int.from_bytes(raw[i:i+3], 'little', signed=True)
            vals.append(v / 8388608.0)
    else:
        vals = [v / 2147483648.0 for v in struct.unpack(f'<{len(raw)//4}i', raw)]
    for i, v in enumerate(vals):
        samples[i % ch].append(v)
    return sr, samples

def rms(xs):
    return math.sqrt(sum(x * x for x in xs) / len(xs)) if xs else 0.0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('wav')
    ap.add_argument('--expect-speech', action='store_true',
                    help='fail (not just review) when no active frames are found')
    args = ap.parse_args()
    sr, chans = read_wav(args.wav)
    ch = len(chans); n = len(chans[0]) if chans else 0
    dur = n / sr if sr else 0
    findings = []  # (level, code, detail, fix)
    def add(level, code, detail, fix):
        findings.append((level, code, detail, fix))

    if n == 0 or dur < 0.30:
        add('FAIL', 'too_short', f'duration={dur:.2f}s', 're-record / check truncation; nothing to decode reliably')
    # format: what the decoder will do anyway vs what is already lost
    if sr < 16000:
        add('FAIL' if sr <= 8000 else 'REVIEW', 'sample_rate',
            f'{sr} Hz (<16 kHz; consonant band already missing, upsampling invents nothing)',
            're-record at >=16 kHz if possible; otherwise decode as-is and expect sibilant errors')
    elif sr > 16000:
        add('NOTE', 'sample_rate', f'{sr} Hz (decoder resamples to 16 kHz)',
            'convert to 16 kHz mono for speed/reproducibility; not an accuracy gain')
    if ch > 2:
        add('REVIEW', 'channels', f'{ch} channels', 'pick the speech channel(s) explicitly; do not blind-downmix')

    peaks = [max((abs(x) for x in c), default=0) for c in chans]
    rmss = [rms(c) for c in chans]
    peak = max(peaks) if peaks else 0
    # clipping: full-scale samples, and how long the waveform sits there
    clip = [sum(1 for x in c if abs(x) >= 0.999) for c in chans]
    clip_ratio = max(clip) / n if n else 0
    longest = run = 0
    loudest = chans[peaks.index(peak)] if chans else []
    for x in loudest:
        run = run + 1 if abs(x) >= 0.999 else 0
        longest = max(longest, run)
    if clip_ratio > 0.001 or longest >= max(3, sr // 1000):
        add('FAIL', 'clipping',
            f'{max(clip)} full-scale samples ({clip_ratio:.2%}), longest run {longest} samples',
            'information destroyed at capture; normalising cannot restore it. Re-record lower, or decode and ear-check loud parts (第9弾)')
    elif max(clip) > 0:
        add('REVIEW', 'clipping', f'{max(clip)} full-scale samples (isolated)',
            'check those instants by ear; do not normalise upward')
    elif peak > 0.89:  # > -1 dBFS
        add('REVIEW', 'headroom', f'peak {db(peak):.1f} dBFS',
            'no headroom: any gain/EQ in prep will clip; normalise down or leave as-is')

    # channel balance / dead channel / phase cancellation on downmix
    if ch == 2 and n:
        a, b = chans
        if min(rmss) < 0.001 and max(rmss) >= 0.01:
            dead = 'left' if rmss[0] < rmss[1] else 'right'
            add('REVIEW', 'dead_channel', f'{dead} channel near-silent (rms {db(min(rmss)):.1f} vs {db(max(rmss)):.1f} dBFS)',
                f'extract the live channel; downmixing halves level and may add its noise')
        elif min(rmss) > 0:
            imb = abs(db(rmss[0]) - db(rmss[1]))
            ma, mb = sum(a)/n, sum(b)/n
            cov = sum((x-ma)*(y-mb) for x, y in zip(a, b))
            va = sum((x-ma)**2 for x in a); vb = sum((y-mb)**2 for y in b)
            corr = cov / math.sqrt(va*vb) if va > 0 and vb > 0 else 0
            if corr < -0.5:
                add('FAIL', 'phase', f'channel correlation {corr:.2f}: mono downmix cancels speech',
                    'decode one channel only; never average these')
            elif imb > 6:
                add('REVIEW', 'channel_imbalance', f'channel RMS differs by {imb:.1f} dB',
                    'pick/balance channels before downmix, or the quiet speaker stays buried')

    # frame activity: level, silence shape, noise floor
    frame = max(1, int(sr * 0.02))
    # activity/level on the loudest channel: a mono average hides a dead
    # channel's level and cancels phase-inverted speech to fake silence
    mono = chans[rmss.index(max(rmss))] if chans else []
    fr = [rms(mono[i:i+frame]) for i in range(0, n, frame)]
    active = [i for i, r in enumerate(fr) if db(r) > -45]
    if not active:
        add('FAIL' if args.expect_speech else 'REVIEW', 'no_speech',
            f'no 20ms frame above -45 dBFS (peak {db(peak):.1f} dBFS)',
            'silence/music-only input hallucinates stock phrases: confirm speech exists before decoding (VAD, 第2弾)')
    else:
        act_rms = rms([mono[i] for i in range(active[0]*frame, min(n, (active[-1]+1)*frame))])
        # active-only RMS from active frames
        act_rms = math.sqrt(sum(fr[i]**2 for i in active) / len(active))
        if db(act_rms) < -50:
            add('FAIL', 'level', f'active RMS {db(act_rms):.1f} dBFS',
                'speech near the noise/quantisation floor; loudnorm may lift noise with it. Re-record closer if possible')
        elif db(act_rms) < -32:
            add('REVIEW', 'level', f'active RMS {db(act_rms):.1f} dBFS (quiet)',
                'loudness-normalise (e.g. loudnorm I=-16 TP=-1.5) before decoding; quiet-but-clean is fixable')
        lead = active[0] * 0.02; trail = dur - (active[-1] + 1) * 0.02
        if lead > 2.0:
            add('REVIEW', 'leading_silence', f'{lead:.1f}s before first active frame',
                'trim or rely on VAD; long dead air invites hallucinated openers. Keep an offset note for timings')
        if trail > 2.0:
            add('REVIEW', 'trailing_silence', f'{trail:.1f}s after last active frame',
                'trim or rely on VAD; trailing silence/music invites hallucinated closers')
        # longest internal inactive run
        gap = best = 0
        for i in range(active[0], active[-1] + 1):
            gap = gap + 1 if db(fr[i]) <= -45 else 0
            best = max(best, gap)
        if best * 0.02 > 5.0:
            add('REVIEW', 'internal_silence', f'longest internal quiet run {best*0.02:.1f}s',
                'segment at the pause (第6弾) or VAD; do not let one window span it')
        # noise floor from the quiet decile of frames vs the loud
        # decile; with <6 dB of frame dynamics there are no pauses to
        # estimate a floor from, so say nothing rather than guess
        srt = sorted(fr)
        floor = srt[max(0, len(srt)//10 - 1)]
        loud = srt[min(len(srt)-1, 9*len(srt)//10)]
        snr = db(loud) - db(floor) if floor else 99
        if db(loud) - db(floor) >= 6 and db(floor) > -50 and snr < 15:
            add('REVIEW', 'noise_floor',
                f'quiet-decile RMS {db(floor):.1f} dBFS, loud decile only {snr:.1f} dB above it',
                'steady noise competes with consonants; try high-pass 80 Hz, and denoise only if an A/B on hand-checked clips improves CER')
    dc = max((abs(sum(c)/len(c)) for c in chans if c), default=0)
    if dc > 0.01:
        add('REVIEW', 'dc_offset', f'mean offset {dc:.3f}',
            'high-pass / DC removal in prep; offset wastes headroom and skews level reads')

    order = {'FAIL': 0, 'REVIEW': 1, 'NOTE': 2}
    findings.sort(key=lambda f: order[f[0]])
    verdict = 'FAIL' if any(f[0] == 'FAIL' for f in findings) else \
              'REVIEW' if any(f[0] == 'REVIEW' for f in findings) else 'PASS'
    print(f'{args.wav}: {sr} Hz, {ch} ch, {dur:.2f}s, peak {db(peak):.1f} dBFS, '
          f'channel RMS ' + '/'.join(f'{db(r):.1f}' for r in rmss) + ' dBFS')
    for level, code, detail, fix in findings:
        print(f'{level:6} {code}: {detail}\n       fix: {fix}')
    print(f'VERDICT {verdict} (FAIL={sum(1 for f in findings if f[0]=="FAIL")} '
          f'REVIEW={sum(1 for f in findings if f[0]=="REVIEW")} '
          f'NOTE={sum(1 for f in findings if f[0]=="NOTE")})')
    sys.exit(0 if verdict == 'PASS' else 1)

if __name__ == '__main__':
    main()

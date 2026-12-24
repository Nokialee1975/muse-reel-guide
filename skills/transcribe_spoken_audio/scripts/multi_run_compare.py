#!/usr/bin/env python3
"""Compare multiple transcription runs of the same clip (第12弾).

Agreement is a triage signal, not proof: runs that agree can share
the same error, especially same-family models/settings. This tool
aligns every run to a medoid pivot, merges mismatch intervals into
disagreement regions, and votes per region (ROVER-style). A strict
majority reading is provisional; plurality/tie regions, and any
region containing digits or --watch terms, go to ears (LISTEN).
Ear time is spent only on disagreement, never declared unnecessary
for digits/names just because runs agree.

Input TSV: run_id<TAB>family<TAB>text   (family may be '-')
Exit 1 if any LISTEN region; 2 on input error.
"""
import argparse, difflib, re, sys
from collections import Counter

def align(pivot, other):
    """Return (mapped, inserts): mapped[i]=char of other at pivot i or ''
    (deletion); inserts[pos]=string inserted before pivot pos."""
    mapped = [''] * len(pivot)
    inserts = {}
    sm = difflib.SequenceMatcher(a=pivot, b=other, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal':
            for k in range(i2 - i1):
                mapped[i1 + k] = other[j1 + k]
        elif tag == 'replace':
            n = min(i2 - i1, j2 - j1)
            for k in range(n):
                mapped[i1 + k] = other[j1 + k]
            if j2 - j1 > n:
                inserts[i1 + n] = inserts.get(i1 + n, '') + other[j1 + n:j2]
        elif tag == 'insert':
            inserts[i1] = inserts.get(i1, '') + other[j1:j2]
        # delete: mapped stays ''
    return mapped, inserts

def reading(mapped, inserts, a, b):
    out = []
    for i in range(a, b + 1):
        out.append(inserts.get(i, ''))
        if i < b:
            out.append(mapped[i])
    return ''.join(out)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('tsv')
    ap.add_argument('--watch', action='append', default=[])
    ap.add_argument('--context', type=int, default=8)
    args = ap.parse_args()
    runs = []
    for ln, line in enumerate(open(args.tsv, encoding='utf-8'), 1):
        line = line.rstrip('\n')
        if not line or line.startswith('#'):
            continue
        parts = line.split('\t')
        if len(parts) != 3:
            print(f'INPUT ERROR line {ln}: want run_id<TAB>family<TAB>text'); return 2
        runs.append(tuple(parts))
    if len(runs) < 2:
        print('INPUT ERROR: need >=2 runs'); return 2
    ids = [r[0] for r in runs]
    if len(set(ids)) != len(ids):
        print('INPUT ERROR: duplicate run_id'); return 2
    texts = [r[2] for r in runs]
    # medoid pivot: smallest total edit distance to others (not an authority)
    def dist(a, b):
        return 1 - difflib.SequenceMatcher(a=a, b=b, autojunk=False).ratio()
    pivot_i = min(range(len(texts)),
                  key=lambda i: sum(dist(texts[i], texts[j]) for j in range(len(texts))))
    pivot = texts[pivot_i]
    print(f'runs={len(runs)} pivot={ids[pivot_i]} (medoid, not authority)')
    for i in range(len(runs)):
        for j in range(i + 1, len(runs)):
            print(f'  disagreement {ids[i]} vs {ids[j]}: {dist(texts[i], texts[j]):.1%}')
    families = [r[1] for r in runs if r[1] != '-']
    correlated = len(families) == len(runs) and len(set(families)) == 1
    if correlated:
        print(f'REVIEW correlated runs: all family={families[0]}; agreement is weak evidence')
    aligns = [align(pivot, t) for t in texts]
    flagged = set()
    for i, ch in enumerate(pivot):
        if any(m[i] != ch for m, _ in aligns):
            flagged.add(i)
    for pos in range(len(pivot) + 1):
        ins = [ins.get(pos, '') for _, ins in aligns]
        if len(set(ins)) > 1:
            flagged.add(min(pos, len(pivot) - 1) if pivot else 0)
            if pos > 0:
                flagged.add(pos - 1)
    regions = []
    for i in sorted(flagged):
        if regions and i <= regions[-1][1] + 1:
            regions[-1][1] = i + 1
        else:
            regions.append([i, i + 1])
    agreed = len(pivot) - sum(b - a for a, b in regions)
    print(f'agreement coverage: {agreed}/{len(pivot)} pivot chars outside disagreement regions')
    listen = 0
    for a, b in regions:
        readings = [reading(m, ins, a, b) for m, ins in aligns]
        votes = Counter(readings)
        top, n_top = votes.most_common(1)[0]
        ctx = pivot[max(0, a - args.context):a] + '【' + pivot[a:b] + '】' + pivot[b:b + args.context]
        window = pivot[max(0, a - 4):b + 4]
        forced = any(re.search(r'\d', r) for r in readings) or \
                 any(w in r or w in window for r in readings for w in args.watch)
        if forced:
            verdict, why = 'LISTEN', 'digits/watch term: agreement does not clear entities'
        elif n_top * 2 > len(runs):
            verdict, why = 'MAJORITY', f'{n_top}/{len(runs)} strict majority (provisional)'
        else:
            verdict, why = 'LISTEN', f'no strict majority (top {n_top}/{len(runs)} = plurality/tie)'
        if verdict == 'LISTEN':
            listen += 1
        print(f'{verdict} [{a}:{b}] {ctx} -- {why}')
        for rid, r in zip(ids, readings):
            print(f'    {rid}: {r!r}')
    if not regions:
        print('UNANIMOUS: all runs identical. Shared errors remain possible; '
              'digits/names still need script/ear check (第9弾).')
    print(f'regions={len(regions)} LISTEN={listen}')
    return 1 if listen or correlated else 0

if __name__ == '__main__':
    sys.exit(main())

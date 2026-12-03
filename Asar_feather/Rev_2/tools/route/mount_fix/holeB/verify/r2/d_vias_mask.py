"""Check 2c (vias + mask), own code:
  V  each new via's (size, hole, span) exists on the base board; via-in-pad only with a type the base already puts in
     pads; no through via in (or touching) any SMD pad; Rules6 RoutingVias / HoleSize limits
  H  hole-to-hole (Rules6 0.24, stacked microvias allowed): new via holes vs every hole (vias, PTH, NPTH)
  M  solder-mask: openings = pad copper grown by the pad's expansion rule (part rules, else 0.05; vias tented);
     webs between a moved pad's opening and every other opening on its side (sliver rule 0.10); new copper
     (tracks / via lands) of another net exposed inside any opening
"""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
import collections
import math
import sys

from g import REV, SH, STACK, Grid, S, dist, jl, key_t, key_v, rect_pts, vtype

HERE = _ASAR + 'Rev_2/tools/route/mount_fix/holeB/verify/r2'
rev = int(sys.argv[1]) if len(sys.argv) > 1 else 2
R = REV[rev]
B = jl(R['base'])
A = jl('%s/placed_rev%d.json' % (HERE, rev))
parts = jl(R['d'] + '/parts.json')
moved = {p['ref'] for p in parts}
bv = collections.Counter(key_v(v) for v in B['vias'])
new_v = [v for v in A['vias'] if bv[key_v(v)] == 0]
bt = collections.Counter(key_t(t) for t in B['tracks'])
new_t = [t for t in A['tracks'] if bt[key_t(t)] == 0]
print('=' * 20, 'Rev', rev, '| new vias', len(new_v), 'new tracks', len(new_t))


def pad_poly(p, grow=0.0):
    if p['shape'] == 'circle':
        return S([(p['x'], p['y'])], p['w'] / 2 + grow)
    return S(rect_pts(p['x'], p['y'], p['w'], p['h'], grow), 0.0)


def on(p, L):
    return L in (p['layers'] or STACK)


# ------------------------------------------------------------- V
print('\n== V: via types / via-in-pad')
types = collections.Counter(vtype(v) for v in B['vias'])
smd = [p for p in B['pads'] if not p['drill']]


def in_pad(v, pads):
    out = []
    for p in pads:
        for L in (v['span'][0], v['span'][-1]):
            if L in ('Top Layer', 'Bottom Layer') and on(p, L):
                d = dist(S([(v['x'], v['y'])], v['size'] / 2), pad_poly(p))
                if d <= 0:
                    centre_in = dist(S([(v['x'], v['y'])], 0), pad_poly(p)) <= 0
                    out.append((p, L, round(d, 4), centre_in))
    return out


vip_types_base = collections.Counter()
for v in B['vias']:
    if in_pad(v, [p for p in smd if abs(p['x'] - v['x']) < 2 and abs(p['y'] - v['y']) < 2]):
        vip_types_base[vtype(v)] += 1
for v in new_v:
    t = vtype(v)
    near = [p for p in A['pads'] if not p['drill'] and abs(p['x'] - v['x']) < 2 and abs(p['y'] - v['y']) < 2]
    ip = in_pad(v, near)
    thru = v['span'][0] == 'Top Layer' and v['span'][-1] == 'Bottom Layer'
    flag = ''
    if t not in types:
        flag += ' TYPE-NOT-ON-BOARD'
    if ip and vip_types_base[t] == 0:
        flag += ' VIP-TYPE-NOT-USED-IN-PADS'
    if ip and thru:
        flag += ' THROUGH-VIA-IN-PAD'
    for p, L, d, ci in ip:
        if p['net'] != v['net']:
            flag += ' OTHER-NET-PAD %s-%s' % (p['ref'], p['pad'])
    print('  %-10s (%.3f,%.3f) %s on-board x%d, in pads as VIP x%d | %s%s' % (
        v['net'], v['x'], v['y'], t, types[t], vip_types_base[t],
        ['%s-%s %s overlap %.3f centre-in %s' % (p['ref'], p['pad'], SH[L], d, ci) for p, L, d, ci in ip] or 'not in a pad', flag))
# rule limits
lim = {'thru': (0.35, 0.35, 0.20, 0.20), 'micro': (0.25, 0.30, 0.10, 0.15), 'buried': (0.27, 0.27, 0.15, 0.15)}
for v in new_v:
    thru = v['span'][0] == 'Top Layer' and v['span'][-1] == 'Bottom Layer'
    outer = v['span'][0] == 'Top Layer' or v['span'][-1] == 'Bottom Layer'
    k = 'thru' if thru else ('micro' if outer or len(v['span']) == 2 and v['span'][0] in ('L2-GND',) or v['span'][-1] == 'L5-VCC3V3' else 'buried')
    a, b, c, d = lim[k]
    if not (a - 1e-4 <= v['size'] <= b + 1e-4 and c - 1e-4 <= v['hole'] <= d + 1e-4):
        print('  RULE LIMIT? %s %s %s' % (k, v['net'], vtype(v)))

# ------------------------------------------------------------- H
print('\n== H: hole-to-hole (0.24; stacked microvias allowed)')
holes = [(v['x'], v['y'], v['hole'] / 2, 'via %s %s-%s' % (v['net'], SH[v['span'][0]], SH[v['span'][-1]]), v) for v in A['vias']]
holes += [(p['x'], p['y'], p['drill'] / 2, 'pad %s-%s %s' % (p['ref'], p['pad'], 'PTH' if p['plated'] else 'NPTH'), p) for p in A['pads'] if p['drill']]
res = []
for v in new_v:
    for (x, y, r, nm, o) in holes:
        if o is v:
            continue
        d = math.hypot(x - v['x'], y - v['y']) - r - v['hole'] / 2
        if d < 0.5:
            stacked = 'span' in o and abs(x - v['x']) < 1e-6 and abs(y - v['y']) < 1e-6 and o['net'] == v['net']
            share = 'span' in o and len(set(o['span']) & set(v['span'])) > 0
            res.append((round(d, 4), '%s (%.3f,%.3f)' % (v['net'], v['x'], v['y']), '%s-%s' % (SH[v['span'][0]], SH[v['span'][-1]]), nm, 'stacked' if stacked else ('share-layer' if share or 'span' not in o else 'disjoint-spans')))
for r in sorted(set(res)):
    if r[4] != 'stacked':
        print('  ', r, 'FAIL' if r[0] < 0.24 and r[4] != 'disjoint-spans' else '')

# ------------------------------------------------------------- M
print('\n== M: solder mask (sliver 0.10)')
EXP = {'R130': 0.035, 'R133': 0.035, 'C3': 0.02, 'U2': 0.035, 'U1': 0.0, 'X3': 0.04}


def opening(p, L):
    e = EXP.get(p['ref'], 0.05)
    return pad_poly(p, e)


webs = []
exposed = []
for side in ('Top Layer', 'Bottom Layer'):
    pads = [p for p in A['pads'] if on(p, side) and p['ref'] != 'X2']
    ops = [(p, opening(p, side)) for p in pads]
    for p, o in ops:
        if p['ref'] not in moved:
            continue
        for q, oq in ops:
            if q is p or q['ref'] == p['ref'] and False:
                continue
            if abs(p['x'] - q['x']) > 3 or abs(p['y'] - q['y']) > 3:
                continue
            w = dist(o, oq)
            if w < 0.30:
                webs.append((round(w, 4), SH[side], '%s-%s %s' % (p['ref'], p['pad'], p['net']), '%s-%s %s' % (q['ref'], q['pad'], q['net']), 'SLIVER' if 0 < w < 0.1 - 1e-9 else ('MERGED' if w <= 0 else '')))
    # new copper exposed inside any opening on this side
    for t in new_t:
        if t['layer'] != side:
            continue
        ts = S([(t['x1'], t['y1']), (t['x2'], t['y2'])], t['w'] / 2)
        for p, o in ops:
            if abs(p['x'] - t['x1']) > 4 and abs(p['x'] - t['x2']) > 4:
                continue
            if dist(ts, o) < 0:
                if p['net'] != t['net']:
                    exposed.append(('OTHER-NET', SH[side], 'track %s (%.3f,%.3f)-(%.3f,%.3f)' % (t['net'], t['x1'], t['y1'], t['x2'], t['y2']), '%s-%s %s' % (p['ref'], p['pad'], p['net']), round(dist(ts, o), 4)))
    for v in new_v:
        if side not in (v['span'][0], v['span'][-1]):
            continue
        vs = S([(v['x'], v['y'])], v['size'] / 2)
        for p, o in ops:
            if abs(p['x'] - v['x']) > 3 or abs(p['y'] - v['y']) > 3:
                continue
            d = dist(vs, o)
            if d < 0.15:
                exposed.append(('same-net' if p['net'] == v['net'] else 'OTHER-NET', SH[side], 'via %s (%.3f,%.3f) %.2f' % (v['net'], v['x'], v['y'], v['size']), '%s-%s %s' % (p['ref'], p['pad'], p['net']), round(d, 4)))
for w in sorted(set(webs)):
    print('  web', w)
print('  new copper vs openings (track of another net inside an opening; via land within 0.15 of an opening):')
for e in sorted(set(exposed)):
    print('   ', e)

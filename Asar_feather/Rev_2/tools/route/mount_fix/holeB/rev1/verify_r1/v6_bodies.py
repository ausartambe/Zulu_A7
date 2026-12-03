# Rev 1 copy of the round-1 verifier script (holeB/verify/v6_bodies.py), paths re-pointed to the Rev 1 board / model
# and to holeB/rev1/; logic unchanged. Generated 2026-12-02.
"""Verifier step 3b: datasheet body model (body_check's BODY table and body_mech.json, built here with my own comps
from Components6, U10 rotated per parts.json) on my rebuilt placed model. Keep-out r 2.50 nominal and max on both
sides for every body; moved parts vs all bodies/pads >= 0.10, vs connector bodies/shell pads >= 0.25 (nom and max)."""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
from vlib import *
sys.path.insert(0, _ASAR + 'Rev_2/tools')
import body_check
d = load(PCB); C = comps(d)
parts = json.load(open(_ASAR + 'Rev_2/tools/route/mount_fix/holeB/rev1/parts.json'))
mv = {P['ref']: P for P in parts}
mech = json.load(open(_ASAR + 'Rev_2/tools/body_mech.json'))
mech = mech.get('mech', mech); mech.pop('_note', None)
comps_ = []
for c in C:
    ref = c['SOURCEDESIGNATOR']
    rot = float(c['ROTATION']) % 360
    if ref in mv:
        rot = (rot + mv[ref]['to']['rot'] - mv[ref]['from']['rot']) % 360
    comps_.append({'ref': ref, 'layer': c['LAYER'], 'rot': rot, 'pattern': c['PATTERN']})
D = {'comps': comps_, 'mech': mech}
# compare with the designer's comps_after.json
DA = json.load(open(_ASAR + 'Rev_2/tools/route/mount_fix/holeB/rev1/comps_after.json'))
da = {c['ref']: c for c in DA['comps']}
diff = [(c['ref'], (c['layer'], round(c['rot'], 3), c['pattern']), (da.get(c['ref'], {}).get('layer'), da.get(c['ref'], {}).get('rot'), da.get(c['ref'], {}).get('pattern')))
        for c in comps_ if c['ref'] in da and (c['layer'], round(c['rot'] % 360, 1), c['pattern']) != (da[c['ref']]['layer'], round(da[c['ref']]['rot'] % 360, 1), da[c['ref']]['pattern'])]
print('comps differing from designer comps_after.json:', diff, '| missing:', set(c['ref'] for c in comps_) ^ set(da))
print('mech mismatch:', body_check.mech_mismatch(D))
M = json.load(open('my_placed.json'))
B0 = json.load(open(_ASAR + 'Rev_1/tools/route/mount_fix/model_base.json'))
P1 = body_check.build(M, D)
cb = []
for c in C:
    rot = float(c['ROTATION']) % 360
    cb.append({'ref': c['SOURCEDESIGNATOR'], 'layer': c['LAYER'], 'rot': rot, 'pattern': c['PATTERN']})
P0 = body_check.build(B0, {'comps': cb, 'mech': mech})
# keep-out: nominal and max bodies of every part on both sides near hole B
def boxdist(bx, p):
    dx = max(bx[0] - p[0], 0, p[0] - bx[2]); dy = max(bx[1] - p[1], 0, p[1] - bx[3])
    return math.hypot(dx, dy)
print('\n== Body keep-out (hole B), nearest bodies, before -> after')
for tag, P in (('base', P0), ('after', P1)):
    for s in ('Top', 'Bottom'):
        rows = []
        for ref, X in P[s].items():
            for bx in X['body']:
                rows.append((round(boxdist(bx, HOLE_B), 4), 'nom', ref))
            for bx in X['bodyt']:
                rows.append((round(boxdist(bx, HOLE_B), 4), 'max', ref))
        rows.sort()
        print('  %-5s %-6s' % (tag, s), rows[:5], ' INSIDE 2.50:' if rows[0][0] < 2.5 else '', [r for r in rows if r[0] < 2.5])
print('\n== body_check pairs involving the moved parts (gap 0.10), after')
res = body_check.check(P1, {'U10', 'C168', 'C161'}, 0.10)
for r in sorted(set(res), key=lambda r: r[5]): print('  ', r)
print('  findings:', len(set(res)))
print('\n== whole-board body_check, base vs after (gap 0.10)')
w0 = set(r[:5] for r in body_check.check(P0, None, 0.10))
w1 = set(r[:5] for r in body_check.check(P1, None, 0.10))
print('  base', len(w0), 'after', len(w1), 'new:', sorted(w1 - w0), 'gone:', sorted(w0 - w1))
print('\n== moved parts vs connector bodies and connector pads (want >= 0.25), nominal and max')
CONN = ('X1', 'X2', 'X3', 'X4', 'X5')
for s in ('Top', 'Bottom'):
    for ref in ('U10', 'C168', 'C161'):
        if ref not in P1[s] or not P1[s][ref]['body']: continue
        for other, X in P1[s].items():
            if other.split('[')[0] not in CONN: continue
            for nb, tb in zip(P1[s][ref]['body'], P1[s][ref]['bodyt']):
                for ob in X['body']:
                    print('   %s %-4s body vs %s body: nom %.4f' % (s, ref, other, body_check.gap(nb, ob)))
                for ob in X['bodyt']:
                    print('   %s %-4s body vs %s body(max): max %.4f' % (s, ref, other, body_check.gap(tb, ob)))
                for pb, p in X['pads']:
                    g, gt = body_check.gap(nb, pb), body_check.gap(tb, pb)
                    if g < 1.0:
                        print('   %s %-4s body vs %s pad %s: nom %.4f max %.4f%s' % (s, ref, other, p['pad'], g, gt, '  < 0.25' if min(g, gt) < 0.25 else ''))
print('\n== moved bodies vs every pad/body on their side (closest 6)')
for s in ('Top', 'Bottom'):
    for ref in ('U10', 'C168', 'C161'):
        if ref not in P1[s] or not P1[s][ref]['body']: continue
        rows = []
        nb, tb = P1[s][ref]['body'][0], P1[s][ref]['bodyt'][0]
        for other, X in P1[s].items():
            if other == ref: continue
            for ob in X['body']:
                rows.append((round(body_check.gap(nb, ob), 4), 'body', other))
            for ob in X['bodyt']:
                rows.append((round(body_check.gap(tb, ob), 4), 'body max/max', other))
            for pb, p in X['pads']:
                rows.append((round(body_check.gap(nb, pb), 4), 'pad', '%s-%s' % (other, p['pad'])))
                rows.append((round(body_check.gap(tb, pb), 4), 'pad (max body)', '%s-%s' % (other, p['pad'])))
        print('  ', s, ref, 'nom', [round(v, 3) for v in nb], 'max', [round(v, 3) for v in tb])
        for r in sorted(rows)[:6]: print('      ', r)

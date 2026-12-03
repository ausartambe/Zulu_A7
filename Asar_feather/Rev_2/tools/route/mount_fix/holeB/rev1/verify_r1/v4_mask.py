# Rev 1 copy of the round-1 verifier script (holeB/verify/v4_mask.py), paths re-pointed to the Rev 1 board / model
# and to holeB/rev1/; logic unchanged. Generated 2026-12-02.
"""Verifier step 2c: solder-mask webs between every moved pad and every other pad on its side (after the move), with
the board's SolderMaskExpansion rules (Rules6) and Altium's sharp-rectangle growth; round lands grow their radius.
Also: via tenting flags of the existing vias (the new ones must match)."""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
from vlib import *
import re, collections, olefile
sys.path.insert(0, _ASAR + 'Rev_2/tools')
MIL = 0.0254
def to_mm(v):
    v = v.strip()
    return float(v[:-2]) if v.endswith('mm') else float(v[:-3] if v.endswith('mil') else v) * MIL
f = olefile.OleFileIO(PCB)
raw = f.openstream('Rules6/Data').read().decode('latin-1')
rules = [dict(x.split('=', 1) for x in r.strip('|').split('|') if '=' in x) for r in raw.split(chr(0)) if 'RULEKIND=' in r]
exp = []
sliver = None
for r in rules:
    if r.get('ENABLED') != 'TRUE': continue
    if r['RULEKIND'] == 'MinimumSolderMaskSliver': sliver = to_mm(r['MINSOLDERMASKWIDTH'])
    if r['RULEKIND'] == 'SolderMaskExpansion':
        s = r['SCOPE1EXPRESSION']
        refs = None if s == 'All' else ('VIA' if s == 'IsVia' else set(re.findall(r"InComponent\('([^']+)'\)", s)))
        exp.append((int(r['PRIORITY']), refs, to_mm(r['EXPANSION']), r['NAME']))
exp.sort()
def e_of(ref):
    for p, refs, e, n in exp:
        if refs == 'VIA': continue
        if refs is None or ref in refs: return e, n
print('sliver %.5f; expansion rules:' % sliver, [(p, n, round(e, 5)) for p, r, e, n in exp])
b = load_after(True)
pads = [q for q in b['pads'] if q['hole'] == 0 or q['plated']]
def side_shapes(q):
    out = {}
    for L in (1, 32):
        if q['L0'] == 74 or q['L0'] == L:
            w, h, sh = q['sizes'][L]
            out[L] = (w, h, sh)
    return out
SH = {1: 'round', 2: 'rect', 3: 'oct', 9: 'rrect'}
rows = []
moved = [q for q in pads if q.get('moved')]
print('moved pad shapes:', sorted(set((q['ref'], SH.get(side_shapes(q)[list(side_shapes(q))[0]][2], '?')) for q in moved)))
def geom_of(q, L, e):
    w, h, sh = side_shapes(q)[L]
    rot = q['rot'] % 180
    if abs(rot - 90) < 1e-6: w, h = h, w
    elif abs(rot) > 1e-6: raise SystemExit('non-orthogonal pad %s-%s rot %s' % (q['ref'], q['pad'], q['rot']))
    if sh == 1:
        r = min(w, h) / 2
        return ('cap', q['x'], q['y'], w / 2 - r, h / 2 - r, r + e)
    return ('box', q['x'], q['y'], w / 2 + e, h / 2 + e, 0.0)
def web(g1, g2):
    # box-box sharp; cap via Minkowski: core box +- radius
    _, x1, y1, hx1, hy1, r1 = g1
    _, x2, y2, hx2, hy2, r2 = g2
    gx = abs(x1 - x2) - hx1 - hx2
    gy = abs(y1 - y2) - hy1 - hy2
    if r1 == 0 and r2 == 0:
        if gx < 0 and gy < 0: return min(gx, gy)  # overlap
        return math.hypot(max(gx, 0), max(gy, 0)) if (gx > 0 and gy > 0) else max(gx, gy)
    d = math.hypot(max(gx, 0), max(gy, 0)) if (gx > 0 and gy > 0) else max(gx, gy)
    return d - r1 - r2
for m in moved:
    for L in side_shapes(m):
        em, nm = e_of(m['ref'])
        gm = geom_of(m, L, em)
        cm = geom_of(m, L, 0)
        for q in pads:
            if q is m or L not in side_shapes(q): continue
            if q['ref'] == m['ref']: continue
            if abs(q['x'] - m['x']) > 3 or abs(q['y'] - m['y']) > 3: continue
            eq, nq = e_of(q['ref'])
            w_ = web(gm, geom_of(q, L, eq))
            cu = web(cm, geom_of(q, L, 0))
            if w_ < 0.30:
                rows.append((round(w_, 5), round(cu, 5), {1: 'Top', 32: 'Bot'}[L], '%s-%s %s' % (m['ref'], m['pad'], m['net']), '%s-%s %s' % (q['ref'], q['pad'], q['net']), round(em, 4), round(eq, 4)))
rows = sorted(set(rows))
for r in rows: print(('FAIL ' if r[0] < sliver - 1e-6 else '     ') + str(r))
print('min web %.5f vs sliver %.5f; min copper gap %.5f' % (min(r[0] for r in rows), sliver, min(r[1] for r in rows)))
# exact Altium-unit margin for the tightest pairs (1 unit = 1e-4 mil)
for r in rows[:4]:
    print('  margin over sliver: %.6f mm = %.1f Altium units' % (r[0] - sliver, (r[0] - sliver) / (MIL * 1e-4)))
# via tenting on the saved board: Vias6 record flags
d = load(PCB)
cnt = collections.Counter()
for r in records(d, 'Vias6/Data'):
    s = r[1][0]
    cnt[(s[1], s[2])] += 1
print('Vias6 flag bytes (1,2) histogram:', cnt.most_common(6))

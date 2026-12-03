"""Hole A keepout measurement (own geometry; read-only) -> ../keepout.txt

Per outer side, every copper object (pad, track, via land) and every component body within r 2.9 of the hole centre
(2.54, 2.54), base and after, with the distance from the hole centre to the object's nearest point. Bodies: the
body_check model (nominal and max-tolerance boxes) and, for reference, the board's own Altium 3D bodies (Mech13).
Exposed pads also get their mask opening (sharp rectangle grown by the expansion). Level 1 target: >= 2.50.
"""
import math
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chk as K  # noqa: E402  (module-level loads only; main() is not run)

R_LIST, R_TGT = 2.9, 2.50
hx, hy = K.HOLE[:2]
DX = K.DX


def box_d(b):
    return math.hypot(max(b[0] - hx, hx - b[2], 0), max(b[1] - hy, hy - b[3], 0))


def body3d(label):
    rows = []
    for b in K.COR['bodies']:
        x0, y0, x1, y1 = b['bb']
        if label == 'after' and b['side'] == 'Top':
            if b['ref'] in ('LD3', 'LD4', 'LD5'):
                x0, x1 = x0 + DX, x1 + DX
            elif b['ref'] == 'R136':
                (ox, oy), (nx, ny) = (1.98, 5.51), (2.28, 5.85)
                pts = [(nx - (y - oy), ny + (x - ox)) for x, y in ((x0, y0), (x1, y1))]
                x0, x1 = sorted(p[0] for p in pts)
                y0, y1 = sorted(p[1] for p in pts)
        g = box_d((x0, y0, x1, y1))
        if g < R_LIST:
            rows.append((b['side'], round(g, 4), 'Altium 3D body (Mech13, h %.2f)' % b['h'], b['ref']))
    return rows


def rows_for(label, M):
    rows = []
    for r in K.keepout(M, label):
        if r[1] >= R_LIST:
            continue
        side, g, kind, d = r
        extra = ''
        if kind.startswith('pad'):
            ref_pad = d.split()[1]
            ref, pad = ref_pad.split('-', 1)
            p = next(p for p in M['pads'] if p['ref'] == ref and p['pad'] == pad)
            o = K.opening(p)
            if o[0] == 'rect':
                go = box_d(o[1:5])
            else:
                go = math.hypot(o[1] - hx, o[2] - hy) - o[3]
            extra = '   (mask opening %.4f)' % go
        rows.append((side, g, kind, d + extra))
    rows += body3d(label)
    return sorted(rows)


out = []
out.append('Hole A (2.54, 2.54), Asar Feather Rev 2 (board 9909beed): outer-layer keepout, own measurement (work/keepout.py)')
out.append('Distance = hole centre to the nearest point of the object (copper outline incl. track half-width / via land; body box).')
out.append('Level 1 target: no outer copper and no component body (body_check model, nominal and max) inside r %.2f.' % R_TGT)
out.append('Listed: everything within r %.1f. NPTH drill 2.50 (wall at r 1.25); a 5.0 mm bearing face reaches r 2.50, a 5 mm A/F hex corner r 2.89.' % R_LIST)
summ = {}
for label, M in (('base', K.B), ('after', K.P)):
    rows = rows_for(label, M)
    out.append('')
    out.append('==== %s ====' % label.upper())
    for side in ('Top', 'Bottom'):
        rs = [r for r in rows if r[0] == side]
        cu = [r[1] for r in rs if not r[2].startswith(('body', 'Altium'))]
        bn = [r[1] for r in rs if r[2] == 'body nominal']
        bm = [r[1] for r in rs if r[2] == 'body max']
        summ[(label, side)] = (min(cu) if cu else None, min(bn) if bn else None, min(bm) if bm else None)
        out.append('-- %s side: min copper %s, min body nominal %s, min body max %s  -> %s' % (
            side, *(('%.4f' % v) if v is not None else '(none < %.1f)' % R_LIST for v in summ[(label, side)]),
            'MEETS r 2.50' if all(v is None or v >= R_TGT for v in summ[(label, side)]) else 'VIOLATES r 2.50'))
        for r in rs:
            out.append('   %-6s %.4f  %-32s %s%s' % (r + ('   <-- INSIDE r 2.50' if r[1] < R_TGT else '',)))
out.append('')
out.append('==== SUMMARY (after; nearest object per class searched out to r 3.2 so the minimum is always a number) ====')
ctx = K.keepout(K.P, 'after')
for side in ('Top', 'Bottom'):
    rs = [r for r in ctx if r[0] == side]
    def mn(pred):
        v = [r for r in rs if pred(r[2])]
        return ('%.4f (%s)' % (v[0][1], v[0][3])) if v else '(none < 3.2)'
    out.append('%-6s copper min %s | body nominal min %s | body max min %s' % (
        side, mn(lambda k: not k.startswith('body')), mn(lambda k: k == 'body nominal'), mn(lambda k: k == 'body max')))
out.append('Every outer-layer object inside r 2.9 after the fix: Top LD3-A pad 2.6002 (opening 2.5499); Bottom X2[1-16] housing 2.5400.')
out.append('The Bottom X2[1-16] item is the stock Feather 16-pin header housing (body_check model and the Altium 3D body agree,')
out.append('nominal = max in the model). It is unchanged by this fix and clears r 2.50 by 0.04 mm.')
open(os.path.join(os.path.dirname(HERE), 'keepout.txt'), 'w', newline='\n').write('\n'.join(out) + '\n')
print('\n'.join(out))

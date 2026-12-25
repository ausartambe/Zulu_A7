"""stitch.py -- GND stitching vias for the Asar Rev 4 outer fill (GND-1, GND-2, dfm-04, dfm-05), planned on fx.py's forecast.

    python -B stitch.py [--dmax 4.5] [--amin 1.5]      writes parts/d_stitch.json, prints what each via buys

Bottom: through vias 0.35/0.20 (they tie the Top fill too where it reaches them); Top: Top-L2 lasers 0.30/0.15.
A via site is legal (raster 0.02 mm, then measured exactly with lib/geo.py) when
  every layer it crosses     land >= 0.10 from foreign copper (SDRAM nets on L3/L4 0.11, SDRAM-CLK there 0.21; judge asks 0.09 / 0.10 / 0.20)
  holes                      >= 0.25 wall to wall from every hole sharing a layer; a laser >= 0.30 off any L3-L4 buried via (no new stack)
  through vias only          land >= 0.10 from any SMD pad (no-plug) and from every mask opening on BOTH sides; L5 void (0.35 radius)
                             not under any L4 / Bottom signal track (edge >= 0.40 from the centre; supply nets and GND excepted)
  lasers                     land >= 0.10 from every Top mask opening
  print                      through vias: land >= 0.15 from silk ink on both sides (lasers are filled and capped: ink may cross)
  board                      land >= 0.40 from the outline (corner arcs), centre >= 2.675 from the hole centres, outside the panel tab
                             windows, the X3 areas (+0.20) and keep-out fills (+0.10), the fiducial keep circles, the VCC1V0 areas (+0.30)
  purpose                    the centre lies in the forecast fill of its layer
Target per fill piece that survives (area >= amin): two ties when it is 6 mm2 or more, and no fill point farther than dmax from a tie in the
same piece.  Pieces with no legal site are reported; Altium's island and dead-copper removal, or the owner, decide them.
"""
import json
import math
import os
import sys

import numpy as np
from scipy import ndimage

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
sys.path.insert(0, HERE)
import fx  # noqa: E402
import fid  # noqa: E402
G = fx.G
T, B = fx.T, fx.B
STACK = G.STACK
FACTS = json.load(open(HERE + '/../human_route/lib/asar_facts.json'))
SDRAM = set(FACTS['classes']['SDRAM_DATA'] + FACTS['classes']['SDRAM_ADDR'] + FACTS['classes']['SDRAM_CTRL'])
POWER = {'GND', 'VCC3V3', 'VCC1V0', 'VCC1V8', 'VU', 'USB5V0', 'VBATT', 'GNDADC', 'VCCADC', 'V5V0'}
PARTS = [HERE + '/parts/%s.json' % n for n in ('a_copper', 'b_supply', 'c_fid')]
THRU = dict(size=.35, hole=.20, span=list(STACK))
LASER = dict(size=.30, hole=.15, span=[T, 'L2-GND'])


def clr(net, layer):
    if layer in ('L3-SIG', 'L4-SIG') and net == 'SDRAM-CLK':
        return .21
    if layer in ('L3-SIG', 'L4-SIG') and (net in SDRAM or net.startswith('SDRAM')):
        return .11
    return .10


def masks(M, g, kind):
    """True where the CENTRE of a new GND via of this kind may NOT go"""
    v = THRU if kind == 'thru' else LASER
    r, rh = v['size'] / 2, v['hole'] / 2
    bad = ~g.board(.40 + r)
    for x, y, d in fx.HOLES:
        bad |= np.hypot(g.X - x, g.Y - y) < 2.675
    for z in fid.TABS:
        bad[g.win(z[0] - r, z[1] - r, z[2] + r, z[3] + r)] = True
    for L in v['span']:
        for t in M['tracks']:
            if t['layer'] == L and t['net'] != 'GND':
                g.seg(bad, t['x1'], t['y1'], t['x2'], t['y2'], t['w'] / 2 + clr(t['net'], L) + r)
        for o in M['vias']:
            if L in o['span'] and o['net'] != 'GND':
                g.seg(bad, o['x'], o['y'], o['x'], o['y'], o['size'] / 2 + clr(o['net'], L) + r)
        for p in M['pads']:
            if L in G.pad_layers(p) and p['net'] != 'GND' and not (p['drill'] > 0 and not p['plated']):
                g.pad(bad, p, clr(p['net'], L) + r)
    for o in M['vias']:                                         # holes
        if set(o['span']) & set(v['span']):
            g.seg(bad, o['x'], o['y'], o['x'], o['y'], o['hole'] / 2 + .25 + rh)
        if kind == 'laser' and o['span'] == ['L3-SIG', 'L4-SIG']:
            g.seg(bad, o['x'], o['y'], o['x'], o['y'], .30)
    for p in M['pads']:
        if p['drill'] > 0:
            g.seg(bad, p['x'], p['y'], p['x'], p['y'], max(p['drill'], 0) / 2 + .25 + rh + (.5 if G.SLOTS.get((p['ref'], p['pad'])) else 0))
    outer = [L for L in v['span'] if L in (T, B)] + ([B] if kind == 'thru' else [])
    for L in set(outer):
        cu, op, sk, bd = fid.rasters(M, g, L)
        bad |= fx.edt(op) < .10 + r
        if kind == 'thru':                                      # filled, capped lasers print flat: ink may cross them
            bad |= fx.edt(sk) < .15 + r
        for p in M['pads']:                                     # no-plug: no through via land near an SMD pad of any net
            if kind == 'thru' and L in p['layers'] and not p['drill']:
                g.pad(bad, p, .10 + r)
        for f in M['fids']:
            if f['layer'] == L:
                g.seg(bad, f['x'], f['y'], f['x'], f['y'], f['keep'] + r)
    if kind == 'thru':
        for z in FACTS['keepout_fills']:
            b = z['box']
            bad[g.win(b[0] - .10 - r, b[1] - .10 - r, b[2] + .10 - 0, b[3] + .10)] = True
        for z in fx.KO_X3:
            bad[g.win(z[0] - .20 - r, z[1] - .20 - r, z[2] + .20 + r, z[3] + .20 + r)] = True
        for t in M['tracks']:                                   # L5 void under L4 / Bottom signals
            if t['layer'] in ('L4-SIG', B) and t['net'] not in POWER:
                g.seg(bad, t['x1'], t['y1'], t['x2'], t['y2'], t['w'] / 2 + .40)
        for q in M['polys']:
            m = g.empty()
            g.poly(m, q['outline'])
            bad |= fx.edt(m) < .30 + r
    return bad


def piece_need(lab, keep, area, f, ties, cell, dmax):
    """per surviving piece: (piece, area, n ties, farthest fill distance to a tie of the piece, farthest point)"""
    out = []
    for q in range(1, len(keep)):
        if not keep[q]:
            continue
        m = (lab == q) & f
        if not m.any():
            continue
        pts = [t for t in ties if lab[int(round(t[1] / cell)), int(round(t[0] / cell))] == q]
        if pts:
            tm = np.zeros(m.shape, bool)
            for x, y in pts:
                tm[int(round(y / cell)), int(round(x / cell))] = True
            d = ndimage.distance_transform_edt(~tm) * cell
            dd = np.where(m, d, 0)
        else:
            dd = np.where(m, 99.0, 0)
        j, i = np.unravel_index(np.argmax(dd), dd.shape)
        out.append(dict(piece=q, mm2=float(area[q]), ties=len(pts), far=float(dd[j, i]), at=(i * cell, j * cell)))
    return out


def exact(M, v):
    """exact clearances of a planned via against the board (geo.gap / hole_gap): worst margin over the rules"""
    worst, who = 9.0, ''
    for k, o in G.objs(M):
        if o is v:
            continue
        com = G.layers_of('v', v) & G.layers_of(k, o)
        if com and o.get('net') != 'GND':
            if k == 'p' and o['drill'] > 0 and not o['plated']:
                pass
            else:
                need = max(clr(o.get('net', ''), L) for L in com)
                m = G.gap('v', v, k, o) - need
                if m < worst:
                    worst, who = m, G.desc(k, o)
        if (k == 'v' and set(o['span']) & set(v['span'])) or (k == 'p' and o['drill'] > 0):
            m = G.hole_gap('v', v, k, o) - .25
            if m < worst:
                worst, who = m, 'hole ' + G.desc(k, o)
    e = G.edge_gap(M, 'v', v) - .40
    if e < worst:
        worst, who = e, 'edge'
    return worst, who


def plan(dmax, amin):
    M = fx.load(PARTS)
    cfg = json.load(open(HERE + '/cfg1.json'))
    cfg['amin'] = amin
    g = fx.Grid(M)
    new = []
    for kind, L in (('thru', B), ('laser', T)):
        bad = masks(M, g, kind)
        given = set()
        while True:
            g2, f, lab, keep, area = fx.fill(M, L, cfg, g)
            ok = f & ~bad
            ties = [(v['x'], v['y']) for v in fx.ties(M, L)]
            need = piece_need(lab, keep, area, f, ties, fx.CELL, dmax)
            todo = [d for d in need if d['far'] > dmax or (d['mm2'] >= 6.0 and d['ties'] < 2) or d['ties'] < 1]
            todo = [d for d in todo if ((lab == d['piece']) & ok).any() and d['at'] not in given]
            if not todo:
                break
            d = max(todo, key=lambda d: (d['ties'] < 1, d['far']))
            cand = (lab == d['piece']) & ok
            js, is_ = np.nonzero(cand)
            fx0, fy0 = d['at']
            dist = np.hypot(is_ * fx.CELL - fx0, js * fx.CELL - fy0)
            best = None
            for idx in np.argsort(dist)[:400:8]:                 # the legal cells nearest the farthest point, every 8th
                x, y = round(float(is_[idx] * fx.CELL) / .025) * .025, round(float(js[idx] * fx.CELL) / .025) * .025
                vv = dict(THRU if kind == 'thru' else LASER, net='GND', x=round(x, 3), y=round(y, 3), new='d_stitch')
                vv['span'] = list(vv['span'])
                w, who = exact(M, vv)
                if w < .02:
                    continue
                own = [(tx, ty) for tx, ty in ties if lab[int(round(ty / fx.CELL)), int(round(tx / fx.CELL))] == d['piece']] + [(x, y)]
                tm = np.zeros(f.shape, bool)
                for tx, ty in own:
                    tm[int(round(ty / fx.CELL)), int(round(tx / fx.CELL))] = True
                dd = ndimage.distance_transform_edt(~tm) * fx.CELL
                far = float(np.where((lab == d['piece']) & f, dd, 0).max())
                if best is None or far < best[0] - 1e-9:
                    best = (far, vv, w, who)
            if best is not None and d['ties'] >= 1 and d['far'] <= dmax and d['mm2'] >= 6.0:
                pass                                             # the second tie of a compact piece: any legal site will do
            elif best is not None and best[0] > d['far'] - .05:
                best = None                                      # nothing near the farthest point helps
            if best is None:
                given.add(d['at'])                               # no exactly legal site that helps: give the piece up
                print('   %s: no legal site in piece %d (%.2f mm2, %d ties, farthest %.2f at %.2f,%.2f)' % (L, d['piece'], d['mm2'], d['ties'], d['far'], *d['at']))
                continue
            far, vv, w, who = best
            M['vias'].append(vv)
            new.append(dict(vv, why='%s piece %.2f mm2, ties %d -> %d, farthest %.2f -> %.2f; worst margin %.3f (%s)' % (
                L, d['mm2'], d['ties'], d['ties'] + 1, d['far'], far, w, who)))
            g.seg(bad, vv['x'], vv['y'], vv['x'], vv['y'], vv['hole'] / 2 + .25 + .1 + .25)    # next vias keep their distance
            print(' ', kind, (vv['x'], vv['y']), new[-1]['why'])
        g2, f, lab, keep, area = fx.fill(M, L, cfg, g)
        ties = [(v['x'], v['y']) for v in fx.ties(M, L)]
        need = piece_need(lab, keep, area, f, ties, fx.CELL, dmax)
        print('%s: %d pieces kept (%.1f mm2); single-tie pieces %s; farthest %.2f' % (
            L, len(need), sum(d['mm2'] for d in need), [(round(d['mm2'], 2), d['at']) for d in need if d['ties'] < 2], max(d['far'] for d in need)))
    vias = [{k: v[k] for k in ('net', 'x', 'y', 'size', 'hole', 'span', 'why')} for v in new]
    for v in vias:
        v['from'], v['to'] = v['span'][0], v['span'][-1]
        del v['span']
    json.dump({'name': 'd_stitch', 'vias': vias, 'amin': amin, 'dmax': dmax}, open(HERE + '/parts/d_stitch.json', 'w'), indent=1)
    print('wrote parts/d_stitch.json:', sum(v['size'] > .34 for v in vias), 'through vias,', sum(v['size'] < .34 for v in vias), 'Top-L2 lasers')


if __name__ == '__main__':
    a = sys.argv[1:]
    dmax = float(a[a.index('--dmax') + 1]) if '--dmax' in a else 4.5
    amin = float(a[a.index('--amin') + 1]) if '--amin' in a else 1.5
    plan(dmax, amin)

"""Route the X3 turn on Asar Feather Rev 1 with Rev_1/tools/router.py (2026-12-06). Read-only except plan_raw.json.

    python -B route_x3.py            -> plan_raw.json  (then plan_prune.py -> plan.json, see gates.sh)

Board: model_parts.json (X3 at rotation 270, R80 0.10 mm south with its laser) minus rip.json, plus fixed.json
(the in-pad laser stacks, the pin-4 VCC3V3 laser and the two GND dog-bone extensions to the kept vias).
Router rules on top of router.py's own (clearance 0.09, the per-net width table, hole-to-hole 0.24):
  * every new object >= 0.40 mm from the routed board edge (router EDGE 0.30 -> 0.40);
  * Level 1: no new Top or Bottom copper inside r 2.50 of holes A-D (painted as keep-out discs);
  * the two Hirose no-conductive-trace areas (keepouts.json) are Bottom keep-outs (tracks and via lands);
  * SD nets keep 0.30 mm from ANALOG-IO0 / ANALOG-IO1 on the same layer (and ANALOG-IO1 from the SD nets);
  * no router via whose Top or Bottom land comes within 0.0762 mm of any SMD pad on that side (no via in or
    touching a pad: the no-plug rule for through vias; the only vias in pads are the fixed in-pad lasers);
  * per-net layer costs and guide blocks give the topology of README.md "Routing": FLASH-D00 and CHAN-CLK stay on
    the Bottom (FLASH-D00 walks round the long no-trace area); SD-CMD stays on L3 from its cut end to a buried
    L3-L4 under its in-pad stack; DAT2/DAT3 reach their in-pad stacks on L4 from the west, under CMD;
    CLK/DAT0/DAT1 wrap round the south end of the stack column on L4 and come up the east channel, so the reversed
    contact order needs no crossing on one layer.
Each connection starts at a named point of the kept copper (the cut end) and ends on the new stack's L4 land
(SD-CMD: its L3 land)."""
import copy
import json
import math
import os
import sys

import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, TOOLS)
import router as R  # noqa: E402
import route_conn as C  # noqa: E402

assert os.path.dirname(os.path.abspath(R.__file__)) == TOOLS          # Rev_1/tools/router.py
R.EDGE = 0.40
SD = ('SD-DAT0', 'SD-DAT1', 'SD-DAT2', 'SD-DAT3', 'SD-CMD', 'SD-CLK')
ANALOG = ('ANALOG-IO0', 'ANALOG-IO1')
SD_ANALOG = 0.30
CUR = {'net': None}
_clear = R.clearance


def clearance(net, layer):
    c = _clear(net, layer)
    cur = CUR['net']
    if (cur in SD and net in ANALOG) or (cur in ANALOG and net in SD):
        return max(c, SD_ANALOG)
    return c


R.clearance = clearance
R.VIA_COST.update({'stack_top': 3.0, 'stack_bot': 3.0, 'buried': 3.0, 'through': 6.0, 'stack_tie': 6.0})
STACK = R.STACK
FORBID = 60.0
L4ONLY = {'Top Layer': FORBID, 'L3-SIG': FORBID, 'Bottom Layer': FORBID}


def load(n):
    return json.load(open(os.path.join(HERE, n)))


def span(v):
    return v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def same_t(t, r):
    return t['net'] == r['net'] and t['layer'] == r['layer'] and abs(t['w'] - r['w']) < 1e-4 and \
        {(round(t['x1'], 4), round(t['y1'], 4)), (round(t['x2'], 4), round(t['y2'], 4))} == \
        {(round(r['x1'], 4), round(r['y1'], 4)), (round(r['x2'], 4), round(r['y2'], 4))}


def same_v(v, r):
    return v['net'] == r['net'] and abs(v['x'] - r['x']) < 1e-4 and abs(v['y'] - r['y']) < 1e-4 and \
        abs(v['hole'] - r['hole']) < 1e-4 and span(v) == span(r)


def main():
    MP = load('model_parts.json')
    RIP = load('rip.json')
    FX = load('fixed.json')
    KO = load('keepouts.json')
    CFG = load('route_cfg.json')
    M = copy.deepcopy(MP)
    nt, nv = len(M['tracks']), len(M['vias'])
    for r in RIP['remove']:
        hit = [t for t in M['tracks'] if same_t(t, r)]
        assert len(hit) == 1, ('rip track not found once', r, len(hit))
        M['tracks'].remove(hit[0])
    for r in RIP['remove_vias']:
        hit = [v for v in M['vias'] if same_v(v, r)]
        assert len(hit) == 1, ('rip via not found once', r, len(hit))
        M['vias'].remove(hit[0])
    print('rip: %d tracks, %d vias (model %d -> %d tracks, %d -> %d vias)' % (
        len(RIP['remove']), len(RIP['remove_vias']), nt, len(M['tracks']), nv, len(M['vias'])))
    with open(os.path.join(HERE, 'model_ripped.json'), 'w', newline='\n') as f:
        json.dump(M, f)                                # the board after the rip, before any new copper (plan_prune input)
    M = copy.deepcopy(M)
    M['tracks'] += [dict(t) for t in FX['tracks']]
    M['vias'] += [dict(v, span=span(v)) for v in FX['vias']]
    B = R.Board(M)
    Rt = R.Router(B, max_pops=CFG.get('pops', 1500000))

    def cells_disk(x, y, r):
        i0, i1 = max(0, int((y - r) / R.G) - 1), min(B.H, int((y + r) / R.G) + 2)
        j0, j1 = max(0, int((x - r) / R.G) - 1), min(B.W, int((x + r) / R.G) + 2)
        yy, xx = np.mgrid[i0:i1, j0:j1]
        m = (xx * R.G - x) ** 2 + (yy * R.G - y) ** 2 <= r * r
        return i0, i1, j0, j1, m

    def block_box(arrs, layer, x0, y0, x1, y1):
        i0, i1 = max(0, int(math.floor(y0 / R.G))), min(B.H, int(math.ceil(y1 / R.G)) + 1)
        j0, j1 = max(0, int(math.floor(x0 / R.G))), min(B.W, int(math.ceil(x1 / R.G)) + 1)
        for a in arrs:
            a[layer][i0:i1, j0:j1] = -1
    # permanent: Hirose keep-outs (Bottom), Level 1 discs (Top, Bottom)
    for k in KO['keepouts']:
        b = k['box']
        block_box((B.r, B.base), k['layer'], b[0], b[1], b[2], b[3])
    for hx, hy in KO['holes'].values():
        i0, i1, j0, j1, m = cells_disk(hx, hy, KO['level1'])
        for l in ('Top Layer', 'Bottom Layer'):
            for a in (B.r, B.base):
                a[l][i0:i1, j0:j1][m] = -1
    # no router via land within 0.0762 (+ the raster allowance) of any SMD pad on an outer side it reaches
    pad_near = {l: np.zeros((B.H, B.W), bool) for l in ('Top Layer', 'Bottom Layer')}
    reach = 0.175 + 0.0762 + 0.01
    for p in M['pads']:
        if p['drill'] or not p['layers']:
            continue
        for l in ('Top Layer', 'Bottom Layer'):
            if l not in p['layers']:
                continue
            i0 = max(0, int((p['y'] - p['h'] / 2 - reach) / R.G) - 1)
            i1 = min(B.H, int((p['y'] + p['h'] / 2 + reach) / R.G) + 2)
            j0 = max(0, int((p['x'] - p['w'] / 2 - reach) / R.G) - 1)
            j1 = min(B.W, int((p['x'] + p['w'] / 2 + reach) / R.G) + 2)
            yy, xx = np.mgrid[i0:i1, j0:j1]
            X, Y = xx * R.G, yy * R.G
            if C.pad_round(p):
                d = np.hypot(X - p['x'], Y - p['y']) - min(p['w'], p['h']) / 2
            else:
                d = np.hypot(np.maximum(abs(X - p['x']) - p['w'] / 2, 0), np.maximum(abs(Y - p['y']) - p['h'] / 2, 0))
            pad_near[l][i0:i1, j0:j1] |= d < reach
    orig_via_ok = R.Router.via_ok

    def via_ok(self, net, kind, x, y, D, win, base=False):
        objs, occ, _ = R.VIAS[kind]
        i, j = int(round(y / R.G)), int(round(x / R.G))
        for l in ('Top Layer', 'Bottom Layer'):
            if l in occ and pad_near[l][i, j]:
                return False
        return orig_via_ok(self, net, kind, x, y, D, win, base)
    R.Router.via_ok = via_ok

    def pt_mask(win, pts):
        i0, i1, j0, j1 = win
        out = {}
        for l, x, y, r in pts:
            a = out.setdefault(l, np.zeros((i1 - i0, j1 - j0), bool))
            yy, xx = np.mgrid[i0:i1, j0:j1]
            a |= (xx * R.G - x) ** 2 + (yy * R.G - y) ** 2 <= r * r
        return out

    def win_of(pts, margin):
        xs = [p[1] for p in pts]
        ys = [p[2] for p in pts]
        return (max(0, int((min(ys) - margin) / R.G)), min(B.H, int((max(ys) + margin) / R.G) + 1),
                max(0, int((min(xs) - margin) / R.G)), min(B.W, int((max(xs) + margin) / R.G) + 1))
    log = []
    for st in CFG['steps']:
        net = st['net']
        CUR['net'] = net
        Rt.layer_cost = {net: st.get('cost', {})}
        R.WIDTH_OVERRIDE.pop(net, None)
        if st.get('width'):
            R.WIDTH_OVERRIDE[net] = st['width']
        Rt.rip(set())                                  # repaint base + plan copper (drops earlier temporary blocks)
        for l, x0, y0, x1, y1 in st.get('blocks', []):
            block_box((B.r,), l, x0, y0, x1, y1)
        if st.get('plane'):
            i0, i1, j0, j1 = win_of([('', st['from'][1], st['from'][2])], 1.0)
            r = None
            for mg in (0.8, 1.6, 3.0):
                win = win_of([('', st['from'][1], st['from'][2])], mg)
                src = pt_mask(win, [tuple(st['from'])])
                r = Rt.route(net, src, None, win, plane={l: tuple(k) for l, k in st['plane'].items()})
                if r:
                    break
            if not r:
                log.append('FAIL tie %s %s (%s)' % (net, st['from'], Rt.why))
                print(log[-1], flush=True)
                continue
            Rt.commit(net, *r)
            log.append('tie %s from %s: %s' % (net, st['from'][1:3], r[1]))
            print(log[-1], flush=True)
            continue
        r = None
        for mg in st.get('margins', (2.0, 4.0, 8.0)):
            pts = [tuple(st['from']), tuple(st['to'])]
            if st.get('win'):                          # a box the window must cover (room for a detour)
                x0, y0, x1, y1 = st['win']
                pts += [('', x0 + mg, y0 + mg, 0), ('', x1 - mg, y1 - mg, 0)]
            win = win_of(pts, mg)
            src = pt_mask(win, [tuple(st['from'])] + [tuple(p) for p in st.get('from_more', [])])
            dst = pt_mask(win, [tuple(st['to'])])
            r = Rt.route(net, src, dst, win)
            if r:
                break
            print('  %s margin %.1f: %s after %d pops' % (net, mg, Rt.why, getattr(Rt, 'pops', 0)), flush=True)
        if not r:
            log.append('FAIL %s (%s)' % (net, Rt.why))
            print(log[-1], flush=True)
            continue
        path, endv = r
        Rt.commit(net, path, endv)
        L = sum(math.hypot(b[1] - a[1], b[2] - a[2]) for a, b in zip(path, path[1:]) if not b[3])
        hops = [b[3] for b in path if b[3]]
        log.append('%s: %d cells, %.2f mm, vias %s' % (net, len(path), L, hops))
        print(log[-1], flush=True)
    CUR['net'] = None
    R.WIDTH_OVERRIDE.clear()
    # snap router track ends onto the exact start / end points (the grid is 0.025 mm; the points are not on it):
    # the end of a track within 0.036 mm (start / end disks are r 0.03) of a step's from / to point (same net, same layer) or of a fixed via centre
    snap = [(v['net'], None, v['x'], v['y']) for v in FX['vias']]
    for st in CFG['steps']:
        for k in ('from', 'to'):
            if st.get(k):
                snap.append((st['net'], st[k][0], st[k][1], st[k][2]))
    moved = 0
    for t in Rt.out_t:
        for k in ('1', '2'):
            for net, lay, sx, sy in snap:
                if net == t['net'] and lay in (None, t['layer']) and 0 < math.hypot(t['x' + k] - sx, t['y' + k] - sy) < 0.036:
                    t['x' + k], t['y' + k] = sx, sy
                    moved += 1
                    break
    print('snapped %d track ends onto exact points' % moved)
    plan = {'remove': RIP['remove'], 'remove_vias': RIP['remove_vias'],
            'tracks': [dict(t) for t in FX['tracks']] + Rt.out_t,
            'vias': [{k: v[k] for k in ('net', 'x', 'y', 'size', 'hole', 'from', 'to')} for v in FX['vias']] + Rt.out_v,
            'log': log}
    with open(os.path.join(HERE, CFG.get('out', 'plan_raw.json')), 'w', newline='\n') as f:
        json.dump(plan, f, indent=0)
    print('plan_raw: %d tracks, %d vias (%d fixed tracks, %d fixed vias); failures %d' % (
        len(plan['tracks']), len(plan['vias']), len(FX['tracks']), len(FX['vias']),
        sum(1 for l in log if l.startswith('FAIL'))))


if __name__ == '__main__':
    main()

"""A4 re-placement trial (2026-12-26): does moving the parts that block the U1-U3 spine let A4 route?

Builds variant base models from rev4_model_fixed.json (the released Rev 4 board) into replace/<variant>.json:

  UB       upper bound: DELETE the 11 Bottom bulk caps across the U1-U3 spine (C3 C7 C8 C9 C13 C101 C103 C105
           C141 C143 C145) and the 5 Bottom 0201s under U1's outer rings (C107 C108 C109 C110 C113). No real board
           can do this (they are decoupling); it bounds what any re-placement of them can buy.
  MV       realistic: the 5 U1 0201s move into U1's empty moat (rings 4-6), their pad edges at least 0.231 mm from
           every ball centre (room for a stacked via-in-pad land); the 11 bulk caps move to the nearest free spot
           outside the spine band (x 29.0-33.4) and a 1.0 mm escape band round U1 (every pad tested), Bottom first,
           then Top, preferring spots no copper of the A4 baseline route used (so the jam is removed, not moved).
           Keep-outs: every other part's pads (+0.20) and datasheet bodies (+0.10, Rev 4's body_check model: X2's
           bottom header housings, X3's housing), fiducials (1.05 mm from centre, their side), the four mounting holes
           (2.3 mm), the board edge (0.4 mm), kept copper of other nets.
  UB_r90   UB with U3 (SDRAM) AND its 16 DQ series resistors R119-R134 rotated 90 deg as a group about U3's centre;
           a rotated resistor that collides is moved to the nearest free Top spot.
  UB_r270  the same, 270 deg.

Every signal net with a pad on a moved / rotated / deleted part loses its kept copper (the router routes it again);
GND / VCC3V3 lose the kept tracks that touched such a pad, then any GND / VCC3V3 track left with no pad (floating)
is removed, as in the baseline start (which has none). Pads are replaced in place (the pad order, which sets the
router's search start, is unchanged). A gate refuses to write a variant with a kept track inside the clearance of a
foreign pad, a floating track, or a body collision of a moved part.

    python -B replace.py            (writes replace/<variant>.json and replace/summary.json)
"""
import json
import math
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
R4T = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'Rev_4', 'tools')
sys.path.insert(0, R4T)
import body_check as BC  # noqa: E402
import route_conn as RC  # noqa: E402

OUT = os.path.join(HERE, 'replace')
SPINE = ['C3', 'C7', 'C8', 'C9', 'C13', 'C101', 'C103', 'C105', 'C141', 'C143', 'C145']
U1CAPS = ['C107', 'C108', 'C109', 'C110', 'C113']
DQR = ['R%d' % i for i in range(119, 135)]
U1C = (24.40, 11.43)
U1BOX = (19.90 - 0.3, 6.93 - 0.3, 28.90 + 0.3, 15.93 + 0.3)
U3BOX = (31.80 - 0.3, 8.23 - 0.3, 38.20 + 0.3, 14.63 + 0.3)
SPINE_X = (29.0, 33.4)
ESC = 1.0
MARGIN = 0.20                    # pad to foreign pad
BODY_GAP = 0.10                  # pad to foreign body (body_check's warning gap)
CLR = 0.0762                     # Rev 4 clearance
VIA_ROOM = 0.231                 # pad edge to a U1 ball centre: a stacked via-in-pad land fits (0.135+0.02+0.0762)
FID = {'Top Layer': [(40.60, 8.30), (16.56, 18.00), (6.82, 9.54)],
       'Bottom Layer': [(3.15, 6.35), (27.94, 3.88), (43.18, 19.78)]}
FID_R = 1.05                     # 0.50 dot radius + 0.55 fiducial clearance
HOLES = [(2.54, 2.54), (2.54, 20.32), (48.26, 2.54), (48.26, 20.32)]
HOLE_R = 2.3
INNER6 = {'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3'}
EPS = 1e-6


# ---------------------------------------------------------------- model helpers
def load():
    M = json.load(open(os.path.join(HERE, 'rev4_model_fixed.json')))
    D = json.load(open(os.path.join(R4T, 'route', 'body_gate', 'comps.json')))
    return M, D


def gone_nets(M):
    """exactly run4l.strip(): nets that use L3/L4 or have an inner track (GND / VCC3V3 never)"""
    used, tl = defaultdict(set), defaultdict(set)
    for t in M['tracks']:
        used[t['net']].add(t['layer'])
        tl[t['net']].add(t['layer'])
    for v in M['vias']:
        used[v['net']].update(v['span'])
    return {n for n, s in used.items() if s & {'L3-SIG', 'L4-SIG'} or tl[n] & INNER6} - {'GND', 'VCC3V3'}


def kept_tracks(M, gone):
    return [t for t in M['tracks'] if t['net'] not in gone and t['layer'] not in INNER6]


def rect(p, m=0.0):
    return (p['x'] - p['w'] / 2 - m, p['y'] - p['h'] / 2 - m, p['x'] + p['w'] / 2 + m, p['y'] + p['h'] / 2 + m)


def overlap(a, b):
    return a[0] < b[2] - EPS and b[0] < a[2] - EPS and a[1] < b[3] - EPS and b[1] < a[3] - EPS


def pt_rect(x, y, r):
    dx = max(r[0] - x, 0, x - r[2])
    dy = max(r[1] - y, 0, y - r[3])
    return math.hypot(dx, dy)


def seg_rect_dist(t, r):
    """distance from a segment's centre line to a rectangle (sampled at 0.02 mm)"""
    n = max(2, int(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) / 0.02) + 1)
    return min(pt_rect(t['x1'] + (t['x2'] - t['x1']) * i / n, t['y1'] + (t['y2'] - t['y1']) * i / n, r)
               for i in range(n + 1))


def seg_pad_gap(t, p):
    """edge gap between a track and a pad (circle pads as circles, others as rectangles)"""
    if p.get('shape') == 'circle':
        x1, y1, x2, y2 = t['x1'], t['y1'], t['x2'], t['y2']
        L2 = (x2 - x1) ** 2 + (y2 - y1) ** 2
        u = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p['x'] - x1) * (x2 - x1) + (p['y'] - y1) * (y2 - y1)) / L2))
        d = math.hypot(x1 + u * (x2 - x1) - p['x'], y1 + u * (y2 - y1) - p['y'])
        return d - min(p['w'], p['h']) / 2 - t['w'] / 2
    return seg_rect_dist(t, rect(p)) - t['w'] / 2


def centre(ps):
    return (sum(p['x'] for p in ps) / len(ps), sum(p['y'] for p in ps) / len(ps))


def moved(pads, dx, dy, rot=None, about=None, side=None):
    out = []
    for p in pads:
        q = dict(p)
        x, y = p['x'], p['y']
        if rot:
            cx, cy = about
            a = math.radians(rot)
            x, y = (cx + (x - cx) * math.cos(a) - (y - cy) * math.sin(a),
                    cy + (x - cx) * math.sin(a) + (y - cy) * math.cos(a))
            if rot % 180:
                q['w'], q['h'] = p['h'], p['w']
        q['x'], q['y'] = round(x + dx, 4), round(y + dy, 4)
        if side and len(p['layers']) == 1:
            q['layers'] = [side]
        out.append(q)
    return out


def set_part(M, ref, newpads):
    """replace ref's pads in place (same order)"""
    it = iter(newpads)
    M['pads'] = [next(it) if p['ref'] == ref else p for p in M['pads']]


def set_comp(D, ref, side=None, drot=0):
    for c in D['comps']:
        if c['ref'] == ref:
            if side:
                c['layer'] = 'TOP' if side == 'Top Layer' else 'BOTTOM'
            c['rot'] = (c['rot'] + drot) % 360


# ---------------------------------------------------------------- obstacle index
class Obst:
    """everything a new pad on one side must clear, bucketed on a 1 mm grid"""

    def __init__(self, M, D, side, skip, gone, plan_copper):
        self.side = side
        self.boxes = defaultdict(list)          # cell -> [(box, kind)]
        self.tracks = defaultdict(list)         # cell -> [track]
        self.plan = defaultdict(list)           # cell -> [box] of the A4 baseline route's copper on this side
        parts = BC.build(M, D)['Top' if side == 'Top Layer' else 'Bottom']
        for ref, P in parts.items():
            if ref in skip or ref.split('[')[0] in skip:
                continue
            for b, p in P['pads']:
                self._add(self.boxes, (b[0] - MARGIN, b[1] - MARGIN, b[2] + MARGIN, b[3] + MARGIN), 'pad')
            for b in P['body']:
                self._add(self.boxes, (b[0] - BODY_GAP, b[1] - BODY_GAP, b[2] + BODY_GAP, b[3] + BODY_GAP), 'body')
            for b in P['bodyt']:                # the maximum-tolerance body must not reach a pad either
                self._add(self.boxes, (b[0] - 0.02, b[1] - 0.02, b[2] + 0.02, b[3] + 0.02), 'body_max')
        for t in kept_tracks(M, gone):
            if t['layer'] == side:
                bb = (min(t['x1'], t['x2']) - 1, min(t['y1'], t['y2']) - 1, max(t['x1'], t['x2']) + 1,
                      max(t['y1'], t['y2']) + 1)
                for c in self._cells(bb):
                    self.tracks[c].append(t)
        for b in plan_copper.get(side, []):
            self._add(self.plan, b, None)

    @staticmethod
    def _cells(b):
        for i in range(int(math.floor(b[0])), int(math.floor(b[2])) + 1):
            for j in range(int(math.floor(b[1])), int(math.floor(b[3])) + 1):
                yield (i, j)

    def _add(self, idx, b, kind):
        for c in self._cells(b):
            idx[c].append((b, kind) if kind else b)

    def free(self, cand):
        """cand: pad dicts on self.side, all of one part"""
        for c in cand:
            r = rect(c)
            if r[0] < 0.4 or r[1] < 0.4 or r[2] > 50.8 - 0.4 or r[3] > 22.86 - 0.4:
                return False
            if any(pt_rect(fx, fy, r) < FID_R for fx, fy in FID[self.side]):
                return False
            if any(pt_rect(hx, hy, r) < HOLE_R for hx, hy in HOLES):
                return False
            if self.side == 'Top Layer' and (overlap(r, U1BOX) or overlap(r, U3BOX)):
                return False
            for cell in self._cells(r):
                for b, kind in self.boxes[cell]:
                    if overlap(r, b):
                        return False
                for t in self.tracks[cell]:
                    if t['net'] != c['net'] and seg_rect_dist(t, r) < t['w'] / 2 + CLR + 0.01:
                        return False
        return True

    def hits(self, cand):
        n = 0
        for c in cand:
            r = rect(c, CLR)
            for cell in self._cells(r):
                n += sum(overlap(r, b) for b in self.plan[cell])
        return n


def plan_copper():
    """copper of the A4 baseline route (plan_A4_3mil_norip) per outer side: the corridors A4 needed"""
    P = json.load(open(os.path.join(HERE, 'runs', 'plan_A4_3mil_norip.json')))
    out = defaultdict(list)
    for t in P['tracks']:
        if t['layer'] in ('Top Layer', 'Bottom Layer'):
            hw = t['w'] / 2
            out[t['layer']].append((min(t['x1'], t['x2']) - hw, min(t['y1'], t['y2']) - hw,
                                    max(t['x1'], t['x2']) + hw, max(t['y1'], t['y2']) + hw))
    for v in P['vias']:
        for side in ('Top Layer', 'Bottom Layer'):
            if side in (v['from'], v['to']):
                s = v['size'] / 2
                out[side].append((v['x'] - s, v['y'] - s, v['x'] + s, v['y'] + s))
    return out


U1BALLS = []


def place(M, D, ref, region_ok, origin, gone, plan, sides, step, rmax, avoid_plan, u1_room):
    """nearest free spot for ref (both orientations, sides in order). region_ok(rects) tests every pad rectangle."""
    old = [p for p in M['pads'] if p['ref'] == ref]
    cx, cy = centre(old)
    n = int(rmax / step)
    cands = sorted((math.hypot(i * step, j * step), origin[0] + i * step, origin[1] + j * step)
                   for i in range(-n, n + 1) for j in range(-n, n + 1) if math.hypot(i * step, j * step) <= rmax)
    for side in sides:
        ob = Obst(M, D, side, {ref}, gone, plan)
        best = None
        for d, x, y in cands:
            if best and d > best[1] + 3.0:      # a hit-free spot within 3 mm beyond the best is not worth more
                break
            for turned, var in ((0, old), (90, moved(old, 0, 0, 90, (cx, cy)))):
                q = moved(var, x - cx, y - cy, side=side)
                rs = [rect(p) for p in q]
                if not region_ok(rs):
                    continue
                if u1_room and any(pt_rect(bx, by, r) < VIA_ROOM for r in rs for bx, by in U1BALLS):
                    continue
                if not ob.free(q):
                    continue
                h = ob.hits(q) if avoid_plan else 0
                if best is None or (h, d) < (best[0], best[1]):
                    best = (h, d, q, turned)
                break
            if best and best[0] == 0:
                break
        if best:
            return {'hits': best[0], 'dist': best[1], 'pads': best[2], 'turned': best[3], 'side': side}
    return None


# ---------------------------------------------------------------- strip / detach / gate
def detach(M, refs, gone):
    """signal nets of refs lose all kept copper; GND / VCC3V3 tracks touching refs' pads go"""
    pads = [p for p in M['pads'] if p['ref'] in refs]
    nets = {p['net'] for p in pads if p['net']}
    sig = nets - {'GND', 'VCC3V3'}

    def touches(t, p):
        if t['layer'] not in p['layers']:
            return False
        return seg_rect_dist(t, rect(p)) <= t['w'] / 2 + 1e-3
    M['tracks'] = [t for t in M['tracks'] if t['net'] not in sig and not (
        t['net'] in ('GND', 'VCC3V3') and any(p['net'] == t['net'] and touches(t, p) for p in pads))]
    return nets


def floating(M, gone):
    """kept GND / VCC3V3 tracks in a connected group with no pad"""
    kt = kept_tracks(M, gone)
    out = []
    for net in ('GND', 'VCC3V3'):
        T = [t for t in kt if t['net'] == net]
        isl = RC.islands({'pads': M['pads'], 'tracks': T, 'vias': [], 'planes': {}})
        used = {i for g in isl.get(net, []) for i in g['tracks']}
        out += [T[i] for i in range(len(T)) if i not in used]
    return out


def gate(M, D, gone, moved_refs):
    """kept copper inside the clearance of a MOVED pad (the released board is DRC-clean at 3 mil, so only pads that
    moved can clash), floating plane copper, and body collisions of moved parts"""
    kt = kept_tracks(M, gone)
    bad = []
    idx = defaultdict(list)
    for p in M['pads']:
        if p['ref'] not in moved_refs:
            continue
        for c in Obst._cells(rect(p, 0.5)):
            idx[c].append(p)
    for t in kt:
        bb = (min(t['x1'], t['x2']), min(t['y1'], t['y2']), max(t['x1'], t['x2']), max(t['y1'], t['y2']))
        seen = set()
        for c in Obst._cells(bb):
            for p in idx[c]:
                if id(p) in seen or p['net'] == t['net'] or t['layer'] not in p['layers']:
                    continue
                seen.add(id(p))
                g = seg_pad_gap(t, p)
                if g < CLR - 0.002:
                    bad.append((t['net'], p['ref'], p['pad'], p['net'], round(g, 4)))
    fl = floating(M, gone)
    parts = BC.build(M, D)
    body = [f for f in BC.check(parts, refs=sorted(moved_refs), min_gap=0.0)] if moved_refs else []
    return bad, fl, body


# ---------------------------------------------------------------- variants
def variant(name):
    M, D = load()
    gone = gone_nets(M)
    plan = plan_copper()
    U1BALLS[:] = [(p['x'], p['y']) for p in M['pads'] if p['ref'] == 'U1']
    log = {'variant': name, 'moves': {}}
    refs = SPINE + U1CAPS
    nets = set() if name == 'BASE' else detach(M, refs, gone)
    moved_refs = set()
    if name.startswith('UB'):
        M['pads'] = [p for p in M['pads'] if p['ref'] not in refs]
        D['comps'] = [c for c in D['comps'] if c['ref'] not in refs]
        log['deleted'] = refs
    elif name == 'MV':
        def moat(rs):
            for r in rs:
                for x, y in ((r[0], r[1]), (r[2], r[3])):
                    d = max(abs(x - U1C[0]), abs(y - U1C[1]))
                    if not 1.9 <= d <= 3.1:
                        return False
            return True

        def outside(rs):
            band = (U1BOX[0] - ESC, U1BOX[1] - ESC, U1BOX[2] + ESC, U1BOX[3] + ESC)
            return all(not (r[2] > SPINE_X[0] and r[0] < SPINE_X[1]) and not overlap(r, band) for r in rs)
        jobs = [(r, moat, 0.05, 4.0, ('Bottom Layer',), False, True) for r in U1CAPS] + \
               [(r, outside, 0.1, 22.0, ('Bottom Layer', 'Top Layer'), True, False) for r in SPINE]
        for ref, ok, step, rmax, sides, avoid, room in jobs:
            old = [p for p in M['pads'] if p['ref'] == ref]
            o = centre(old)
            r = place(M, D, ref, ok, o, gone, plan, sides, step, rmax, avoid, room)
            assert r, ref
            set_part(M, ref, r['pads'])
            set_comp(D, ref, r['side'], r['turned'])
            moved_refs.add(ref)
            log['moves'][ref] = {'from': [round(v, 3) for v in o], 'to': [round(v, 3) for v in centre(r['pads'])],
                                 'dist_mm': round(r['dist'], 2), 'side': r['side'], 'turned': r['turned'],
                                 'baseline_copper_hits': r['hits']}
            print('  placed', ref, log['moves'][ref], flush=True)
    if '_r' in name:
        rot = int(name.split('_r')[1])
        u3 = [p for p in M['pads'] if p['ref'] == 'U3']
        about = ((min(p['x'] for p in u3) + max(p['x'] for p in u3)) / 2,
                 (min(p['y'] for p in u3) + max(p['y'] for p in u3)) / 2)
        group = ['U3'] + DQR
        nets |= detach(M, group, gone)
        for ref in group:
            set_part(M, ref, moved([p for p in M['pads'] if p['ref'] == ref], 0, 0, rot, about))
            set_comp(D, ref, None, rot)
            moved_refs.add(ref)
        # a rotated resistor that collides goes to the nearest free Top spot
        for ref in DQR:
            mine = [p for p in M['pads'] if p['ref'] == ref]
            ob = Obst(M, D, 'Top Layer', {ref}, gone, plan)
            if ob.free(mine):
                continue
            r = place(M, D, ref, lambda rs: all(not overlap(x, U3BOX) and not overlap(x, U1BOX) for x in rs),
                      centre(mine), gone, plan, ('Top Layer',), 0.05, 6.0, False, False)
            assert r, ref
            set_part(M, ref, r['pads'])
            set_comp(D, ref, None, r['turned'])
            log['moves'][ref] = {'to': [round(v, 3) for v in centre(r['pads'])], 'dist_mm': round(r['dist'], 2),
                                 'side': 'Top Layer', 'turned': r['turned'], 'reason': 'collided after rotation'}
        log['U3_rotation'] = rot
        log['about'] = about
    # any other net whose kept copper now sits inside the clearance of a moved pad loses its kept copper too
    for _ in range(5):
        bad, _, _ = gate(M, D, gone, moved_refs)
        extra = {b[0] for b in bad} - {'GND', 'VCC3V3'}
        if not extra:
            break
        nets |= extra
        M['tracks'] = [t for t in M['tracks'] if t['net'] not in extra]
        log.setdefault('clash_stripped', []).extend(sorted(extra))
    fl = floating(M, gone)
    flset = {id(t) for t in fl}
    M['tracks'] = [t for t in M['tracks'] if id(t) not in flset]
    log['floating_removed'] = len(fl)
    bad, fl, body = gate(M, D, gone, moved_refs)
    log['gate'] = {'clearance': bad[:20], 'n_clearance': len(bad), 'floating': len(fl), 'body': body[:20],
                   'n_body': len(body)}
    log['nets_touched'] = sorted(nets)
    log['pads'], log['tracks'] = len(M['pads']), len(M['tracks'])
    return M, log


def main():
    os.makedirs(OUT, exist_ok=True)
    names = sys.argv[1:] or ['BASE', 'UB', 'MV', 'UB_r90', 'UB_r270']
    summary = {}
    if os.path.exists(os.path.join(OUT, 'summary.json')):
        summary = json.load(open(os.path.join(OUT, 'summary.json')))
    for name in names:
        M, log = variant(name)
        g = log['gate']
        ok = not g['n_clearance'] and not g['floating'] and not g['n_body']
        print('%-8s pads %d tracks %d nets %d floating-removed %d | gate: clearance %d floating %d body %d -> %s' %
              (name, log['pads'], log['tracks'], len(log['nets_touched']), log['floating_removed'],
               g['n_clearance'], g['floating'], g['n_body'], 'OK' if ok else 'REFUSED'), flush=True)
        for k, v in log['moves'].items():
            print('   %-5s -> %s %s %.2f mm turned %s hits %s %s' % (k, v['to'], v['side'][:3], v['dist_mm'], v['turned'],
                                                                 v.get('baseline_copper_hits', '-'), v.get('reason', '')))
        if not ok:
            print('   ', g['clearance'][:6], g['body'][:6])
        summary[name] = dict(log, written=ok)
        if ok and name != 'BASE':
            json.dump(M, open(os.path.join(OUT, name + '.json'), 'w'))
        json.dump(summary, open(os.path.join(OUT, 'summary.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()

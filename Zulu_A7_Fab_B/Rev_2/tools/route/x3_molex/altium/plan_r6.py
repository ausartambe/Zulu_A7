"""plan_r6.py -- one plan folder (design.json, plan.json, keepouts.json) joined with the Rev 5 board: every number the scripts, the
proof and the comparison need, in one place.  Imported by part_*.py, prove_rev6.py and compare_rev6.py; writes nothing.

The board is always the released Rev 5 PcbDoc, md5 5884f3b7 (Rev 6 starts as its copy), looked for in this revision, in its backups and
in Rev_5, so the scripts come out the same before and after the ECO.  Every removed track / via is found on that board one to one, in
Altium units.  Anything that does not fit stops with a message; nothing is guessed.
"""
import collections
import glob
import hashlib
import json
import math
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
MX = os.path.dirname(HERE)
TOOLS = os.path.dirname(os.path.dirname(MX))
REV = os.path.dirname(TOOLS)
REPO = os.path.dirname(os.path.dirname(REV))
for _p in (HERE, MX, TOOLS):                                          # in this order: Rev_6/tools holds modules of the same names
    if _p not in sys.path:
        sys.path.append(_p)
import pattern as P  # noqa: E402
import pcbdoc_r6 as D  # noqa: E402

PRJ = 'Imported zulu_a7.PrjPcb'
LIVE = os.path.join(REV, PRJ, 'zulu_a7_fab_b.PcbDoc')
BASE_MD5 = '5884f3b7868dd16df83f893d12807ba2'
DATA_MD5 = 'eec00ac2095eaf6c4b9e6ac3a81318bc'                       # the reviewed footprint data (tools/x3_molex_lib.py)
COUNTS = (914, 5592, 2007)
PATTERN, OLD_PATTERN = 'MOLEX-503398-1892', '3M-2908-05WB-MG'
MPN, OLD_MPN = '503398-1892', '2908-05WB-MG'
ROT_ECO, ROT = 90.0, 270.0
REV_OLD, REV_NEW = 'REV 2.8', 'REV 2.9'
MAY_MOVE = ('C148', 'C167', 'R34', 'R35')
KO_OLD = [[9.45, 18.13, 12.95, 18.79], [9.45, 17.03, 12.95, 17.69], [9.45, 15.93, 12.95, 16.59], [9.45, 14.83, 12.95, 15.49],
          [9.45, 13.73, 12.95, 14.39], [9.45, 12.63, 12.95, 13.29], [9.45, 11.53, 13.35, 12.19], [9.45, 10.43, 12.95, 11.09],
          [3.5, 19.35, 16.3, 19.95]]                                # the 3M's nine Top keep-out fills, in file order (checked)
VIA_TYPES = {('Top Layer', 'L2-GND'): (0.30, 0.15), ('L2-GND', 'L3-SIG'): (0.30, 0.15), ('L4-SIG', 'L5-VCC3V3'): (0.30, 0.15),
             ('L5-VCC3V3', 'Bottom Layer'): (0.30, 0.15), ('L3-SIG', 'L4-SIG'): (0.27, 0.15), ('Top Layer', 'Bottom Layer'): (0.35, 0.20)}
KO_PAD, KO_CU = 0.10, 0.09                                          # a fill to X3's own pads / to other Top copper
EPS = 0.00011                                                       # plan coordinates are rounded to 4 decimals


class PlanError(Exception):
    pass


def need(ok, msg):
    if not ok:
        raise PlanError(msg)


def load_json(p):
    with open(p) as f:
        return json.load(f)


def f4(v):
    return '%.4f' % (v + 0.0 if abs(v) > 5e-5 else 0.0)


def base_file():
    cand = [LIVE] + sorted(glob.glob(os.path.join(REV, 'backups', '*.PcbDoc*'))) + \
        [os.path.join(REPO, 'Zulu_A7_Fab_B', 'Rev_1_4', PRJ, 'zulu_a7_fab_b.PcbDoc')]
    for p in cand:
        if os.path.isfile(p) and D.md5(p) == BASE_MD5:
            return p
    raise PlanError('the Rev 5 board (md5 %s) is not in Rev 6, its backups or Rev_5' % BASE_MD5)


def lib_prims():
    """primitives of the library footprint, from the project library once it has it, else from its source (the Asar library)"""
    name = PATTERN + '/Data'
    for p in (os.path.join(REV, PRJ, 'zulu_a7.PcbLib'), os.path.join(REPO, 'Asar_feather', 'Rev_3', 'Asar_feather.PrjPcb', 'asar_feather.PcbLib')):
        if os.path.isfile(p):
            S = D.streams(p)
            if name in S:
                need(hashlib.md5(S[name]).hexdigest() == DATA_MD5, '%s in %s is not the reviewed footprint' % (PATTERN, os.path.basename(p)))
                return D.footprint(S, PATTERN), os.path.basename(p)
    raise PlanError('no library with %s found' % PATTERN)


def local(px, py):
    """pattern frame -> footprint frame (origin = body centre, mouth -Y, pin 1 at +X)"""
    return 6.83 - px, py - 6.525


def put(x, y, org, rot):
    """footprint point -> board point of a Top part"""
    a, b = D.turn(x, y, rot)
    return org[0] + a, org[1] + b


def box(pts):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def gap_rect(a, b):
    """edge to edge of two boxes; negative inside"""
    dx, dy = max(a[0] - b[2], b[0] - a[2]), max(a[1] - b[3], b[1] - a[3])
    return math.hypot(max(dx, 0), max(dy, 0)) if dx > 0 or dy > 0 else max(dx, dy)


def gap_track(b, x1, y1, x2, y2, w):
    """edge of a round-ended track to box b, sampled every 5 um"""
    n = max(1, int(math.hypot(x2 - x1, y2 - y1) / 0.005))
    return min(gap_rect(b, (x, y, x, y)) for x, y in ((x1 + (x2 - x1) * i / n, y1 + (y2 - y1) * i / n) for i in range(n + 1))) - w / 2


def trimmed(areas, pads, by=KO_PAD):
    """the harness's rule: each area pulled back to `by` from X3's own pads, by the side that loses least"""
    out = []
    for b in areas:
        b = list(b)
        for q in pads:
            if gap_rect(b, q) >= by - 1e-9:
                continue
            cut = [(b[2] - (q[0] - by), 2, q[0] - by), (q[2] + by - b[0], 0, q[2] + by), (b[3] - (q[1] - by), 3, q[1] - by), (q[3] + by - b[1], 1, q[3] + by)]
            _, i, v = min(c for c in cut if c[0] > 0)
            b[i] = round(v, 4)
        out.append(b)
    return out


class Plan(object):
    def __init__(self, d, base=None):
        self.dir, self.name = os.path.abspath(d), os.path.basename(os.path.abspath(d))
        self.des, self.plan = load_json(os.path.join(d, 'design.json')), load_json(os.path.join(d, 'plan.json'))
        self.stamp = ' '.join('%s %s' % (n, D.md5(os.path.join(d, n))[:8]) for n in ('design.json', 'plan.json'))
        need(self.des.get('x3') != 'base', 'design.json keeps the 3M (calibration mode), not a result')
        for k in ('remove', 'remove_vias', 'tracks', 'vias'):
            need(isinstance(self.plan.get(k), list), 'plan.json lacks the list %r' % k)
        self.B = B = base or D.Doc(base_file())
        need((len(B.o['pad']), len(B.routed()), len(B.o['via'])) == COUNTS, 'the base board does not hold %s pads / tracks / vias' % (COUNTS,))
        need(B.origin == (0, 0), 'the board origin is not (0, 0)')
        self.model = load_json(os.path.join(MX, 'model_base.json'))
        self.parts()
        self.copper()
        self.keepouts()
        self.silk()

    # ------------------------------------------------------------------------------------------------ X3 and the moved parts
    def parts(self):
        B, des = self.B, self.des
        xf, yc = float(des['xf']), float(des['yc'])
        need(0.499 <= xf <= 0.801 and 11.099 <= yc <= 12.9385, 'XF %.3f / YC %.3f outside the window 0.50..0.80 / 11.10..12.938' % (xf, yc))
        need(max(abs(v * 1e4 - round(v * 1e4)) for v in (xf, yc)) < 1e-6, 'XF / YC have more than 4 decimals')
        self.xf, self.yc, self.org = xf, yc, (round(xf + 7.025, 4), round(yc, 4))
        c = B.comp['X3']
        need((c['PATTERN'], c['LAYER'], c['NAMEON'], c['COMMENTON'], float(c['ROTATION'])) == (OLD_PATTERN, 'TOP', 'FALSE', 'FALSE', ROT_ECO), 'X3 of the base board is not the 3M as released')
        self.org_eco = (D.mm(D.mil(c['X'])), D.mm(D.mil(c['Y'])))
        need(max(abs(self.org_eco[0] - 8.9), abs(self.org_eco[1] - 12.7)) < 1e-4, 'X3 of the base board is not at (8.90, 12.70)')
        self.prims, self.lib = lib_prims()
        pads = {s[0][1:].decode('latin1'): s[4] for t, s in self.prims if t == 2}
        need(set(pads) == set(P.PADS) and len(pads) == 14 and sum(t == 2 for t, _ in self.prims) == 14, 'the footprint has not the 14 pads of pattern.py')
        want = P.board(xf, yc)['pads']
        self.x3, self.net, self.size = {}, dict(P.NETS), {}
        for n, (a, b, c2, d2) in P.PADS.items():
            o = local((a + c2) / 2, (b + d2) / 2)
            g = [D.mm(D.I4(pads[n], k)) for k in (13, 17, 21, 25)]
            need(max(abs(g[0] - o[0]), abs(g[1] - o[1]), abs(g[2] - (c2 - a)), abs(g[3] - (d2 - b))) < 1e-4, 'library pad %s is not pattern.PADS' % n)
            to = put(o[0], o[1], self.org, ROT)
            q = want[n]
            need(max(abs(to[0] - (q[0] + q[2]) / 2), abs(to[1] - (q[1] + q[3]) / 2)) < 1.1e-4, 'pad %s: pattern.board and the rotation disagree' % n)
            self.x3[n] = {'local': o, 'from': put(o[0], o[1], self.org_eco, ROT_ECO), 'to': to}
            self.size[n] = (c2 - a, d2 - b)
        arcs = [s[0] for t, s in self.prims if t == 1 and s[0][0] == 33]
        need(len(arcs) == 1 and abs(D.mm(D.I4(arcs[0], 21)) - 0.10) < 1e-4 and abs(D.mm(D.I4(arcs[0], 41)) - 0.20) < 1e-4, 'the footprint has not one pin-1 dot r 0.10 / 0.20')
        dot = (D.mm(D.I4(arcs[0], 13)), D.mm(D.I4(arcs[0], 17)))
        bodies = [s[0] for t, s in self.prims if t == 12]
        need(len(bodies) == 1 and bodies[0][0] == 69, 'the footprint has not one 3D body on Mechanical 13')
        q = [(D.mm(x), D.mm(y)) for x, y in D.outline(bodies[0], False)[0]]
        self.dot, self.body = {}, {}
        for k, o, r in (('from', self.org_eco, ROT_ECO), ('to', self.org, ROT)):
            self.dot[k] = put(dot[0], dot[1], o, r)
            self.body[k] = box([put(x, y, o, r) for x, y in q])
        t = {n: v['to'] for n, v in self.x3.items()}
        need(max(t[str(k)][0] for k in range(1, 9)) < min(t['G3'][0], t['G4'][0]) - 5 and t['1'][1] < t['8'][1] - 5, 'the mouth would not be WEST')
        f = {n: v['from'] for n, v in self.x3.items()}
        need(min(f[str(k)][0] for k in range(1, 9)) > max(f['G3'][0], f['G4'][0]), 'the ECO place is expected with the mouth EAST')
        self.moves = [self.move(r, m) for r, m in sorted((des.get('moves') or {}).items())]

    def move(self, ref, mv):
        B = self.B
        need(ref in MAY_MOVE, 'moves: %s is not one of %s' % (ref, ', '.join(MAY_MOVE)))
        c = B.comp[ref]
        need((c['LAYER'], c['NAMEON'], c['COMMENTON']) == ('BOTTOM', 'FALSE', 'FALSE'), '%s: side or visible texts' % ref)
        ps = {p.name: p for p in B.of('pad', ref)}
        need(set(ps) == set(mv['pads']) and len(ps) == len(B.of('pad', ref)), '%s pads %s, the plan names %s' % (ref, sorted(ps), sorted(mv['pads'])))
        fr = {n: (D.mm(p.pts[0][0]), D.mm(p.pts[0][1])) for n, p in ps.items()}
        to = {n: (float(v[0]), float(v[1])) for n, v in mv['pads'].items()}
        a, b = max(((m, n) for m in sorted(ps) for n in sorted(ps) if m < n), key=lambda t: (round(math.hypot(fr[t[0]][0] - fr[t[1]][0], fr[t[0]][1] - fr[t[1]][1]), 4), t))
        u, v = (fr[b][0] - fr[a][0], fr[b][1] - fr[a][1]), (to[b][0] - to[a][0], to[b][1] - to[a][1])
        q = [k for k in range(4) if max(abs(s - t) for s, t in zip(D.turn(u[0], u[1], 90 * k), v)) < 0.002]
        need(len(q) == 1, '%s: the new pads are not a quarter-turn multiple of the old ones' % ref)
        q = q[0]
        need(bool(mv.get('turn')) == bool(q % 2), '%s: the turn flag does not fit the pads' % ref)
        o0 = (D.mm(D.mil(c['X'])), D.mm(D.mil(c['Y'])))
        e = D.turn(o0[0] - fr[a][0], o0[1] - fr[a][1], 90 * q)
        org = (round(to[a][0] + e[0], 4), round(to[a][1] + e[1], 4))

        def go(x, y):
            r = D.turn(x - o0[0], y - o0[1], 90 * q)
            return org[0] + r[0], org[1] + r[1]
        t2 = {n: go(*fr[n]) for n in fr}
        bad = max(max(abs(s - t) for s, t in zip(t2[n], to[n])) for n in fr)
        need(bad < 0.0006, '%s: pads %.4f mm off a rigid move' % (ref, bad))
        bl = B.of('body', ref)
        need(len(bl) == 1 and bl[0].layer == 69, '%s has %d 3D bodies' % (ref, len(bl)))
        bx = [(D.mm(x), D.mm(y)) for x, y in bl[0].pts]
        need(not [o for k in ('track', 'arc', 'text') for o in B.of(k, ref) if o.layer in (33, 34) and k != 'text'], '%s carries ink of its own' % ref)
        r0 = float(c['ROTATION']) % 360
        return {'ref': ref, 'pattern': c['PATTERN'], 'rot0': r0, 'rot1': (r0 + 90 * q) % 360, 'q': q, 'org0': o0, 'org1': org, 'from': fr, 'to': t2, 'nets': {n: p.net for n, p in ps.items()},
                'anchor': (a, b), 'body0': box(bx), 'body1': box([go(x, y) for x, y in bx]), 'go': go, 'why': mv.get('why', '')}

    # ------------------------------------------------------------------------------------------------ copper
    def copper(self):
        B, P_ = self.B, self.plan
        need(not [1 for o in B.routed() + B.o['via'] for x in [v for p in o.pts for v in p] + list(o.nums[:1 if o.kind == 'track' else 2]) if D.tie(x)],
             'a copper coordinate of the base sits on a rounding tie of the key format')
        tr = collections.defaultdict(list)
        for o in B.routed():
            tr[(o.net, D.LAYER[o.layer])].append(o)
        vi = collections.defaultdict(list)
        for o in B.o['via']:
            vi[(o.net, D.LAYER[o.nums[2]], D.LAYER[o.nums[3]])].append(o)
        have = collections.Counter(map(D.tkey, B.routed())), collections.Counter(map(D.vkey, B.o['via']))

        def same_t(t, o):
            p = [D.mm(v) for q in o.pts for v in q]
            return abs(D.mm(o.nums[0]) - t['w']) <= EPS and any(max(abs(s - v) for s, v in zip(p, z)) <= EPS for z in
                                                              ((t['x1'], t['y1'], t['x2'], t['y2']), (t['x2'], t['y2'], t['x1'], t['y1'])))

        def same_v(v, o):
            return max(abs(D.mm(o.pts[0][0]) - v['x']), abs(D.mm(o.pts[0][1]) - v['y']), abs(D.mm(o.nums[0]) - v['size']), abs(D.mm(o.nums[1]) - v['hole'])) <= EPS
        self.rt, self.rv = [], []
        for lst, out, pool, key, same in ((P_['remove'], self.rt, tr, lambda t: (t['net'], t['layer']), same_t),
                                          (P_['remove_vias'], self.rv, vi, lambda v: (v['net'], v['span'][0], v['span'][-1]), same_v)):
            used = set()
            for e in lst:
                hit = [o for o in pool[key(e)] if id(o) not in used and same(e, o)]
                need(hit, 'removal not on the board%s: %s' % (' that often' if [o for o in pool[key(e)] if same(e, o)] else '', json.dumps(e)))
                used.add(id(hit[0]))
                out.append(hit[0])
        self.at = [dict(t, **{k: round(float(t[k]), 4) for k in ('w', 'x1', 'y1', 'x2', 'y2')}) for t in P_['tracks']]
        self.av = [dict(v, **{k: round(float(v[k]), 4) for k in ('x', 'y', 'size', 'hole')}) for v in P_['vias']]
        nets = set(B.nets)
        for t in self.at:
            need(t['net'] in nets and t['layer'] in ('Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer') and t['w'] > 0 and
                 (t['x1'], t['y1']) != (t['x2'], t['y2']), 'added track: %s' % json.dumps(t))
        for v in self.av:
            need(v['net'] in nets and VIA_TYPES.get((v['from'], v['to'])) == (v['size'], v['hole']), 'added via: %s' % json.dumps(v))
        self.keys = K = {'rt': collections.Counter(map(D.tkey, self.rt)), 'rv': collections.Counter(map(D.vkey, self.rv)),
                         'at': collections.Counter(self.key_t(t) for t in self.at), 'av': collections.Counter(self.key_v(v) for v in self.av)}
        for r, a, c, what in (('rt', 'at', have[0], 'track'), ('rv', 'av', have[1], 'via')):
            for k, n in K[r].items():
                need(c[k] == n, '%s removed %d times but %d times on the board (every copy must be listed): %s' % (what, n, c[k], k))
            for k, n in K[a].items():
                need(n == 1, 'added %s listed %d times: %s' % (what, n, k))
                need(not c[k] or k in K[r], 'added %s is already on the board: %s' % (what, k))
        low = collections.defaultdict(set)
        for k in list(have[0]) + list(have[1]) + list(K['at']) + list(K['av']):
            low[k.lower()].add(k)
        need(all(len(v) == 1 for v in low.values()), 'two keys differ only in letter case')
        self.again = sorted((set(K['rt']) & set(K['at'])) | (set(K['rv']) & set(K['av'])))
        n = (len(B.routed()), len(B.o['via']))
        self.totals = {'base': n, 'final': (n[0] - len(self.rt) + len(self.at), n[1] - len(self.rv) + len(self.av))}
        end = have[1] - K['rv'] + K['av']
        self.classes = collections.Counter()
        for k, m in end.items():
            q = k.split('|')
            self.classes['%s|%s|%s|%s' % (q[5], q[6], q[4], q[3])] += m        # low | high | size | hole in 0.1 um
        self.lasers = sum(m for k, m in self.classes.items() if k.endswith('|3000|1500'))
        self.lasers_base = sum(m for k, m in have[1].items() if k.split('|')[3:5] == ['1500', '3000'])

    @staticmethod
    def key_t(t):
        (a, b), (c, d) = [(D.um(D.units(x)), D.um(D.units(y))) for x, y in ((t['x1'], t['y1']), (t['x2'], t['y2']))]
        if (a, b) > (c, d):
            a, b, c, d = c, d, a, b
        return '%s|%s|%d|%d|%d|%d|%d' % (t['net'], D.SHORT[D.CODE[t['layer']]], D.um(D.units(t['w'])), a, b, c, d)

    @staticmethod
    def key_v(v):
        return '%s|%d|%d|%d|%d|%s|%s' % ((v['net'],) + tuple(D.um(D.units(v[k])) for k in ('x', 'y', 'hole', 'size')) + tuple(D.SHORT[D.CODE[v[k]]] for k in ('from', 'to')))

    # ------------------------------------------------------------------------------------------------ keep-outs
    def keepouts(self):
        B = self.B
        ko = [o for o in B.o['fill'] if o.style[0][2] == 2]
        got = [[round(D.mm(v), 4) for p in o.pts for v in p] for o in ko]
        need(got == KO_OLD and all(o.layer == 1 and o.net == '' and o.ref == '' and o.nums == (0.0,) for o in ko), 'the keep-out fills of the base are not the nine of the 3M: %s' % got)
        self.ko_old, self.ko_flags = ko, sorted({o.raw[0][45:47].hex() for o in ko})          # keep-out kind byte and restriction flags
        self.fills_other = len(B.o['fill']) - len(ko)
        others = [k for k in B.o if k not in ('fill', 'via') for o in B.o[k] if (o.style[0] if k != 'pad' else o.raw[4])[2] == 2]
        need(not others, 'other keep-out objects on the base: %s' % collections.Counter(others))
        areas = P.board(self.xf, self.yc)
        pads = {n: tuple(v['to'][i] + s * self.size[n][1 - i % 2] / 2 for i, s in ((0, -1), (1, -1), (0, 1), (1, 1))) for n, v in self.x3.items()}
        need(all(max(abs(s - t) for s, t in zip(pads[n], areas['pads'][n])) < 2e-4 for n in pads), 'X3 pad boxes')
        self.areas, mine = areas['ko'], trimmed(areas['ko'], list(areas['pads'].values()))
        p = os.path.join(self.dir, 'keepouts.json')
        self.fills = [[round(float(v), 4) for v in b] for b in load_json(p)['fills']] if os.path.isfile(p) else mine
        self.fills_src = 'keepouts.json of the plan folder, equal to the rule applied here' if os.path.isfile(p) else 'pattern.KO by the harness rule (the folder has no keepouts.json yet: run the harness)'
        need(len(self.fills) == len(mine) and all(max(abs(s - t) for s, t in zip(a, b)) < 2e-4 for a, b in zip(self.fills, mine)),
             'keepouts.json is not the Molex areas trimmed for XF %.3f / YC %.3f (older design?)' % (self.xf, self.yc))
        for b in self.fills:
            need(b[2] - b[0] > 0.05 and b[3] - b[1] > 0.05, 'keep-out fill %s is degenerate' % b)
            need(any(b[0] >= a[0] - 1e-4 and b[1] >= a[1] - 1e-4 and b[2] <= a[2] + 1e-4 and b[3] <= a[3] + 1e-4 for a in self.areas), 'fill %s leaves the Molex areas' % b)
            for n, q in pads.items():
                need(gap_rect(b, q) >= KO_PAD - 2e-4, 'fill %s is %.4f from X3-%s' % (b, gap_rect(b, q), n))
        self.ko_gap = self.top_gaps(pads)

    def result_copper(self):
        """(tracks, vias) after the plan, in mm, native values for what stays"""
        gone = {id(o) for o in self.rt} | {id(o) for o in self.rv}
        T = [(o.net, D.LAYER[o.layer], D.mm(o.nums[0])) + tuple(D.mm(v) for p in o.pts for v in p) for o in self.B.routed() if id(o) not in gone]
        V = [(o.net, D.mm(o.pts[0][0]), D.mm(o.pts[0][1]), D.mm(o.nums[0]), D.mm(o.nums[1]), D.LAYER[o.nums[2]], D.LAYER[o.nums[3]]) for o in self.B.o['via'] if id(o) not in gone]
        T += [(t['net'], t['layer'], t['w'], t['x1'], t['y1'], t['x2'], t['y2']) for t in self.at]
        V += [(v['net'], v['x'], v['y'], v['size'], v['hole'], v['from'], v['to']) for v in self.av]
        return T, V

    def top_gaps(self, pads):
        """nearest Top copper to each new fill: must keep 0.09 (exact geometry); near = foreign pads the script's box test would hit"""
        T, V = self.result_copper()
        out, self.near_pads = [], set()
        for b in self.fills:
            best = (9.0, '')
            for n, ly, w, x1, y1, x2, y2 in T:
                if ly == 'Top Layer' and gap_rect(b, (min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))) < 0.3 + w / 2:
                    best = min(best, (gap_track(b, x1, y1, x2, y2, w), 'track %s' % n))
            for n, x, y, s, h, a, z in V:
                if a == 'Top Layer':
                    best = min(best, (gap_rect(b, (x, y, x, y)) - s / 2, 'via %s (%.3f, %.3f)' % (n, x, y)))
            for o in self.B.o['pad']:
                if o.ref == 'X3' or o.layer not in (1, 74):
                    continue
                x, y, r = D.mm(o.pts[0][0]), D.mm(o.pts[0][1]), o.raw[4]
                w, h = D.mm(D.I4(r, 21)), D.mm(D.I4(r, 25))
                need(o.nums[0] % 90 == 0, 'pad %s-%s is turned %g' % (o.ref, o.name, o.nums[0]))
                if o.nums[0] % 180:
                    w, h = h, w
                g = gap_rect(b, (x - w / 2, y - h / 2, x + w / 2, y + h / 2))
                best = min(best, (g, 'pad %s-%s' % (o.ref, o.name)))
                if g < 0.15:                                        # a pad's BoundingRectangle reads larger than its copper in Altium
                    self.near_pads.add((o.ref, o.name))
            out.append(best)
        for b, (g, w) in zip(self.fills, out):
            need(g >= KO_CU - 2e-4, 'Top copper %.4f mm from the keep-out fill %s: %s' % (g, b, w))
        return out

    # ------------------------------------------------------------------------------------------------ silk
    def silk(self):
        free = [o for o in self.B.o['text'] if o.ref == '']
        hit = [o for o in free if o.name == REV_OLD]
        need(len(hit) == 1 and hit[0].layer == 34 and not [o for o in free if o.name == REV_NEW], "the base has not one free Bottom text '%s'" % REV_OLD)
        self.rev_text = hit[0]
        self.silk_moves = []
        for m in self.des.get('silk_moves') or []:
            q = [o for o in free if o.name == m['text'] and max(abs(D.mm(o.pts[0][0]) - m['from'][0]), abs(D.mm(o.pts[0][1]) - m['from'][1])) < 0.02]
            need(len(q) == 1 and q[0].layer in (33, 34), 'silk_moves %s: %d free texts there' % (json.dumps(m), len(q)))
            need(q[0] is not self.rev_text and not [s for s in self.silk_moves if s['obj'] is q[0]], 'silk_moves: %s listed twice or the revision text' % m['text'])
            need("'" not in m['text'], 'silk_moves: an apostrophe in the text')
            o = q[0]
            self.silk_moves.append({'obj': o, 'text': m['text'], 'layer': o.layer, 'rot': o.nums[2], 'all': sum(1 for z in free if z.name == m['text'] and z.layer == o.layer),
                                    'from': (D.mm(o.pts[0][0]), D.mm(o.pts[0][1])), 'to': (round(float(m['to'][0]), 4), round(float(m['to'][1]), 4))})
        to = collections.Counter((s['text'], s['layer'], s['to']) for s in self.silk_moves)
        need(all(n == 1 for n in to.values()), 'two silk_moves end at the same place')
        for s in self.silk_moves:                                     # the script finds a label by text, layer and place
            need(not [z for z in free if z.name == s['text'] and z.layer == s['layer'] and max(abs(D.mm(z.pts[0][k]) - s['to'][k]) for k in (0, 1)) < 0.005],
                 'silk_moves: %s ends where a label of the same text stands' % s['text'])

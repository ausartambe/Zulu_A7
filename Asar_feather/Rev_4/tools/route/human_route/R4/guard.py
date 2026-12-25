"""guard.py -- regression guard of a later stage against round 3 (R4, PORT.md "Round 4 rule changes").  judge.py compares a result
with the base (Rev 3) only, so a later stage could give back what round 3 gained and still pass; this compares it with a reference.

    python -B R4/guard.py RESULT.json [--ref R3/FINAL_r3.json] [--no-power] [--json out.json] [--list N]

Both files are judged as the copper Altium will hold (judge.prepare against model_base.json).  Prints PASS or FAIL and one row per
check; exit 0 = PASS.  Each check FAILS when, against the reference:
  a  crosstalk K   the coupling-weighted crosstalk from clock (sensitive.CK) and switch-node (sensitive.SW) nets into any AN or FB
                   net (sensitive.AN, FB) rises by more than 2 % + 0.02.  Model of R3/review/scan_kxt.py: same layer, for each victim
                   track sample and each aggressor net the nearest aggressor copper within 1.0 mm edge gap, k = 1 / (1 + (D / h)^2),
                   D centre to centre (edge gap + half widths; a pad counts its narrow side), h = scan_kxt.HT (dielectric to the
                   reference plane, to mid copper).  Aggressors: tracks AND vias AND pads.  K is in mm of fully coupled length
  b  near runs     for each AN / FB / clock victim and each aggressor net (a clock, a switch node or any other signal: every net
                   sensitive.py does not call quiet, the victim's AIN partner left out), the mm of the victim's tracks within 0.35 mm
                   edge to edge of the aggressor's tracks, vias or pads (same layer, summed over layers) rises by more than 0.10 mm,
                   or the smallest edge gap (victim tracks and vias to aggressor copper, exact) falls below min(reference, 0.20)
                   by more than 2e-4 mm (a 4-decimal re-cut of the same copper moves a gap by up to 1e-4)
  c  clock near    the mm of any clock net (sensitive.CK) within 0.20 mm edge to edge of copper of any other net (GND, the shield,
                   left out; tracks, vias, pads, same layer) rises by more than 0.10 mm
  d  AIN pairs     an AIN pair's within_0.6 share (share of the P leg with the N leg within 0.6 mm on its layer) or coupled share
                   (share of the P leg within 0.03 mm of the pair's usual gap) falls by more than 0.001, or its skew (leg length
                   difference) rises by more than 0.05 mm.  The shares are judge.ain_info's / pair_stats' measures taken on the fixed
                   0.02 mm board lattice (judge.exposure's sampling), so re-cutting the same copper does not move them; judge's own
                   figures are printed beside them
  e  net length    any net's track length exceeds the reference x 1.03 + 0.10 mm
  f  power         the worst source-to-pad (or pad-to-pour) path of any supply net of power.py rises by more than 2 % (lib/copper.
                   supply, the power gate's solve; only nets whose copper differs from the reference are solved); an open pad fails
  g  vias          the via count or the signal via sites (hops.py's stacks: via places of the nets judge.FROZEN does not hold) rise
Victim samples for a, b, c and d lie on a fixed 0.02 mm board lattice along x (along y for steep pieces), half open per track,
and a point drawn twice by overlapping pieces of one net counts once, so identical copper cut differently gives the same figures.
--no-power skips f (quick loops).  One process, one thread.
"""
import collections
import hashlib
import json
import math
import os
import sys
import time

for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[_v] = '1'
sys.dont_write_bytecode = True
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace(chr(92), '/')
for _p in (H, H + '/lib', H + '/R3/review'):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import numpy as np  # noqa: E402
import judge as J  # noqa: E402
import sensitive as SN  # noqa: E402
from scan_kxt import HT  # noqa: E402      the review's K model: height to the reference plane per layer

G, C = J.G, J.C
STEP = 0.02                          # lattice pitch, mm
K_REL, K_ABS = 0.02, 0.02            # a: K may rise 2 % + 0.02
NEAR_B, NEAR_B_TOL, GAP_B, GAP_TOL = 0.35, 0.10, 0.20, 2e-4   # b (GAP_TOL: a 4-decimal re-cut moves a gap by up to 1e-4)
NEAR_C, NEAR_C_TOL = 0.20, 0.10      # c
SHARE_TOL, SKEW_TOL = 0.001, 0.05    # d
LEN_REL, LEN_ABS = 0.03, 0.10        # e
PWR_REL = 0.02                       # f
KWIN = 1.0                           # a: aggressor copper within 1.0 mm edge gap (scan_kxt)
CK, SW = set(SN.CK), set(SN.SW)
VICT_A = tuple(SN.AN) + tuple(SN.FB)
VICT_B = tuple(SN.AN) + tuple(SN.FB) + tuple(SN.CK)


# ------------------------------------------------------------------------------------------------ geometry, vectorised
class Layer:
    """every object of one layer as arrays: tracks (segments), vias (discs), pads (discs, boxes, capsules), with net ids"""

    def __init__(self, M, L):
        self.net, rows = [], []
        for t in M['tracks']:
            if t['layer'] == L:
                rows.append((0, t['x1'], t['y1'], t['x2'], t['y2'], t['w'] / 2, t['w']))
                self.net.append(t['net'])
        for v in M['vias']:
            if L in v['span']:
                rows.append((1, v['x'], v['y'], v['x'], v['y'], v['size'] / 2, v['size']))
                self.net.append(v['net'])
        for p in M['pads']:
            if L in G.pad_layers(p):
                c = G.capsule(p)
                if c is not None:
                    rows.append((1, c[0], c[1], c[2], c[3], c[4], min(p['w'], p['h'])))
                elif C.pad_round(p):
                    rows.append((1, p['x'], p['y'], p['x'], p['y'], min(p['w'], p['h']) / 2, min(p['w'], p['h'])))
                else:
                    rows.append((2, p['x'], p['y'], p['w'] / 2, p['h'] / 2, 0.0, min(p['w'], p['h'])))
                self.net.append(p['net'] or '')
        a = np.array(rows, float).reshape(-1, 7)
        self.kind, self.ax, self.ay, self.bx, self.by, self.r, self.wa = (a[:, i] for i in range(7))
        self.net = np.array(self.net, object)
        self.lo_x = np.where(self.kind == 2, self.ax - self.bx, np.minimum(self.ax, self.bx) - self.r)
        self.hi_x = np.where(self.kind == 2, self.ax + self.bx, np.maximum(self.ax, self.bx) + self.r)
        self.lo_y = np.where(self.kind == 2, self.ay - self.by, np.minimum(self.ay, self.by) - self.r)
        self.hi_y = np.where(self.kind == 2, self.ay + self.by, np.maximum(self.ay, self.by) + self.r)

    def near(self, box, m):
        return np.flatnonzero((self.lo_x < box[2] + m) & (self.hi_x > box[0] - m) & (self.lo_y < box[3] + m) & (self.hi_y > box[1] - m))

    def dist(self, idx, px, py):
        """edge distance from points (px, py) (n,) to the copper of objects idx (m,) -> (n, m)"""
        k, ax, ay, bx, by, r = (a[idx][None, :] for a in (self.kind, self.ax, self.ay, self.bx, self.by, self.r))
        x, y = px[:, None], py[:, None]
        vx, vy = bx - ax, by - ay
        L2 = vx * vx + vy * vy
        t = np.where(L2 > 0, np.clip(((x - ax) * vx + (y - ay) * vy) / np.where(L2 > 0, L2, 1), 0, 1), 0)
        seg = np.hypot(x - ax - t * vx, y - ay - t * vy) - r
        box = np.hypot(np.maximum(np.abs(x - ax) - bx, 0), np.maximum(np.abs(y - ay) - by, 0))
        d = np.where(k == 2, box, seg)
        return np.where(k == 0, d, np.maximum(d, 0.0))         # pads and vias: 0 inside (route_conn.pad_point)


def lattice(t, seen):
    """sample points of track t on the fixed board lattice (judge.exposure), each with its mm; a point already drawn by another piece
    of the net on the layer (key rounded to 1e-4) is left out"""
    dx, dy = t['x2'] - t['x1'], t['y2'] - t['y1']
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return np.zeros(0), np.zeros(0), 0.0
    ax = 0 if abs(dx) >= 0.98 * abs(dy) else 1
    c0, dc = (t['x1'], dx) if ax == 0 else (t['y1'], dy)
    lo, hi = sorted((c0, c0 + dc))
    ks = np.arange(int(math.ceil(lo / STEP - 1e-9)), int(math.ceil(hi / STEP - 1e-9)))
    f = (ks * STEP - c0) / dc
    xs, ys = t['x1'] + f * dx, t['y1'] + f * dy
    keep = []
    for i, (x, y) in enumerate(zip(xs, ys)):
        q = (t['layer'], round(x, 4), round(y, 4))
        if q not in seen:
            seen.add(q)
            keep.append(i)
    return xs[keep], ys[keep], STEP * L / abs(dc)


def measure(M):
    """-> {'K': {victim: K}, 'near35': {(victim, aggressor): mm}, 'gap': {(victim, aggressor): min edge gap}, 'clk20': {clock: mm},
    'ain': {pair: {...}}, 'len': {net: mm}}"""
    layers = {L: Layer(M, L) for L in G.ROUTE}
    K = collections.Counter()
    near35, gap, clk20 = collections.Counter(), {}, collections.Counter()
    for v in sorted(set(VICT_B)):
        partner = SN.PARTNER.get(v)
        seen = set()
        for t in [t for t in M['tracks'] if t['net'] == v and t['layer'] in layers]:
            Lo = layers[t['layer']]
            xs, ys, wstep = lattice(t, seen)
            idx = Lo.near(G.bbox('t', t), KWIN + 0.05)
            idx = idx[Lo.net[idx] != v]
            if not len(idx):
                continue
            nets = Lo.net[idx]
            if len(xs):
                g = Lo.dist(idx, xs, ys) - t['w'] / 2                # (samples, objects) edge to edge
                for a in set(nets):
                    if not a:
                        continue
                    cols = np.flatnonzero(nets == a)
                    ga = g[:, cols]
                    j = np.argmin(ga, axis=1)
                    gmin = ga[np.arange(len(xs)), j]
                    if v in VICT_A and (a in CK or a in SW):        # a: K from clocks and switch nodes into AN / FB
                        D = gmin + (t['w'] + Lo.wa[idx[cols[j]]]) / 2
                        sel = gmin < KWIN
                        K[v] += float(np.sum(wstep / (1 + (D[sel] / HT[t['layer']]) ** 2)))
                    if a not in SN.QUIET and a != partner:          # b: mm within 0.35 of a signal aggressor
                        near35[(v, a)] += float(np.sum(gmin < NEAR_B) * wstep)
                if v in CK:                                         # c: clock near any other net but GND
                    other = np.array([n not in ('', 'GND') for n in nets])
                    if other.any():
                        clk20[v] += float(np.sum(g[:, other].min(axis=1) < NEAR_C) * wstep)
            for j in np.flatnonzero(np.array([n not in SN.QUIET and n != partner and n != '' for n in nets])):  # b: exact min gap
                o = idx[j]
                a = nets[j]
                if Lo.lo_x[o] > G.bbox('t', t)[2] + NEAR_B or Lo.hi_x[o] < G.bbox('t', t)[0] - NEAR_B or \
                        Lo.lo_y[o] > G.bbox('t', t)[3] + NEAR_B or Lo.hi_y[o] < G.bbox('t', t)[1] - NEAR_B:
                    continue
                d = float(seg_obj(t, Lo, o))
                if d < gap.get((v, a), 9.0):
                    gap[(v, a)] = d
        for w in [w for w in M['vias'] if w['net'] == v]:                # victim vias: smallest gap too
            for L in set(w['span']) & set(layers):
                Lo = layers[L]
                idx = Lo.near(G.bbox('v', w), NEAR_B)
                for o in idx:
                    a = Lo.net[o]
                    if a == v or a in SN.QUIET or a == partner or not a:
                        continue
                    d = float(Lo.dist(np.array([o]), np.array([w['x']]), np.array([w['y']]))[0, 0]) - w['size'] / 2
                    if d < gap.get((v, a), 9.0):
                        gap[(v, a)] = d
    ain = {nm: pair_lattice(M, a, b) for nm, (a, b) in J.AIN.items()}
    ln = collections.Counter()
    for t in M['tracks']:
        ln[t['net']] += G.tlen(t)
    return {'K': dict(K), 'near35': dict(near35), 'gap': gap, 'clk20': dict(clk20), 'ain': ain, 'len': dict(ln)}


def seg_obj(t, Lo, o):
    """exact edge gap between track t and object o of a Layer (route_conn geometry)"""
    k = Lo.kind[o]
    s = G.seg(t)
    if k == 0:
        return C.seg_seg(s, (Lo.ax[o], Lo.ay[o], Lo.bx[o], Lo.by[o])) - Lo.r[o] - t['w'] / 2
    if k == 1:
        if Lo.ax[o] == Lo.bx[o] and Lo.ay[o] == Lo.by[o]:
            return C.seg_dist(*s, Lo.ax[o], Lo.ay[o]) - Lo.r[o] - t['w'] / 2
        return max(0.0, C.seg_seg(s, (Lo.ax[o], Lo.ay[o], Lo.bx[o], Lo.by[o])) - Lo.r[o]) - t['w'] / 2
    p = {'ref': '', 'shape': 'rect', 'x': Lo.ax[o], 'y': Lo.ay[o], 'w': 2 * Lo.bx[o], 'h': 2 * Lo.by[o]}
    return C.pad_seg(p, s) - t['w'] / 2


def pair_lattice(M, a, b):
    """d: judge.ain_info's within_0.6 and pair_stats' coupled share on the fixed lattice; skew exact; judge's own figures beside"""
    ta, tb = ([t for t in M['tracks'] if t['net'] == n] for n in (a, b))
    seen, d = set(), []
    for t in ta:
        xs, ys, wstep = lattice(t, seen)
        tb_l = [u for u in tb if u['layer'] == t['layer']]
        for x, y in zip(xs, ys):
            g = [C.seg_dist(*G.seg(u), x, y) - (u['w'] + t['w']) / 2 for u in tb_l]
            d.append((min(g) if g else 9.0, wstep))
    tot = sum(w for _, w in d)
    near = sorted(g for g, _ in d if g < 0.6)
    med = near[len(near) // 2] if near else 9.0
    la, lb = sum(map(G.tlen, ta)), sum(map(G.tlen, tb))
    ji, js = J.ain_info(M, a, b), J.pair_stats(M, a, b)
    return {'within_0.6': sum(w for g, w in d if g < 0.6) / max(tot, 1e-9), 'coupled': sum(w for g, w in d if abs(g - med) <= 0.03) / max(tot, 1e-9),
            'skew': abs(la - lb), 'judge_within_0.6': ji['within_0.6'], 'judge_coupled': js['coupled'], 'judge_skew': js['skew']}


# ------------------------------------------------------------------------------------------------ power (f), via sites (g)
def power_rows(Mr, Mn):
    """f: lib/copper.supply (judge's power gate solve, power.py's sources) of every supply net whose tracks or vias differ"""
    import copper as KK
    import power as PW
    nets = sorted(set(PW.SRC) | set(PW.PLANE))
    key = lambda M, n: (collections.Counter(G.tk(t) for t in M['tracks'] if t['net'] == n),
                        collections.Counter(G.vk(v) for v in M['vias'] if v['net'] == n))
    changed = [n for n in nets if key(Mr, n) != key(Mn, n)]
    rows = []
    for n in nets:
        if n not in changed:
            rows.append((n, None, None, True, []))
            continue
        r0, r1 = (KK.supply(M, n, src=PW.SRC.get(n), plane=PW.PLANE.get(n)) for M in (Mr, Mn))
        fin = lambda r: max([v for v in r.values() if v == v and v != float('inf')] or [0.0])
        opened = [k for k in r1 if (r1[k] != r1[k] or r1[k] == float('inf')) and r0.get(k, 0) == r0.get(k, 0) and r0.get(k, 0) != float('inf')]
        w0, w1 = fin(r0), fin(r1)
        rows.append((n, w0, w1, not opened and w1 <= w0 * (1 + PWR_REL) + 1e-12, opened))
    return rows, changed


def via_counts(M):
    sites = {(v['net'], round(v['x'], 2), round(v['y'], 2)) for v in M['vias'] if v['net'] and v['net'] not in J.FROZEN}
    return len(M['vias']), len(sites)


# ------------------------------------------------------------------------------------------------ main
def main():
    a = sys.argv[1:]

    def opt(n, d):
        if n in a:
            i = a.index(n)
            v = a[i + 1]
            del a[i:i + 2]
            return v
        return d
    ref = opt('--ref', H + '/R3/FINAL_r3.json')
    js, lst = opt('--json', None), int(opt('--list', '6'))
    flags = {x for x in a if x.startswith('--')}
    res = [x for x in a if not x.startswith('--')][0]
    t0 = time.time()
    B = J.load(H + '/model_base.json')
    Mr, pr = J.prepare(B, ref)
    Mn, pn = J.prepare(B, res)
    md5 = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest()
    print('guard.py  result %s (md5 %s)  against reference %s (md5 %s)' % (os.path.relpath(res, H).replace(chr(92), '/'), md5(res)[:8],
                                                                         os.path.relpath(ref, H).replace(chr(92), '/'), md5(ref)[:8]))
    if pr or pn:
        print('  note: judge.prepare problems (not emitted as drawn): reference %d, result %d -- judge objects gate' % (len(pr), len(pn)))
    R0, R1 = measure(Mr), measure(Mn)
    F = collections.OrderedDict()
    # a
    f = F['a crosstalk K'] = []
    for v in VICT_A:
        k0, k1 = R0['K'].get(v, 0.0), R1['K'].get(v, 0.0)
        if k1 > k0 * (1 + K_REL) + K_ABS:
            f.append('%s K from clocks + switch nodes %.4f -> %.4f (limit %.4f)' % (v, k0, k1, k0 * (1 + K_REL) + K_ABS))
    ka = (sum(R0['K'].values()), sum(R1['K'].values()))
    # b
    f = F['b near runs'] = []
    for key in sorted(set(R0['near35']) | set(R1['near35']) | set(R0['gap']) | set(R1['gap'])):
        m0, m1 = R0['near35'].get(key, 0.0), R1['near35'].get(key, 0.0)
        g0, g1 = R0['gap'].get(key, 9.0), R1['gap'].get(key, 9.0)
        if m1 > m0 + NEAR_B_TOL:
            f.append('%s <- %s: %.3f -> %.3f mm within %.2f mm (limit %.3f)' % (key[0], key[1], m0, m1, NEAR_B, m0 + NEAR_B_TOL))
        if g1 < min(g0, GAP_B) - GAP_TOL:
            f.append('%s <- %s: smallest edge gap %.4f -> %.4f mm (limit %.4f)' % (key[0], key[1], min(g0, 9.0), g1, min(g0, GAP_B) - GAP_TOL))
    # c
    f = F['c clock near'] = []
    for v in SN.CK:
        m0, m1 = R0['clk20'].get(v, 0.0), R1['clk20'].get(v, 0.0)
        if m1 > m0 + NEAR_C_TOL:
            f.append('%s %.3f -> %.3f mm within %.2f mm of other nets (limit %.3f)' % (v, m0, m1, NEAR_C, m0 + NEAR_C_TOL))
    # d
    f = F['d AIN pairs'] = []
    for nm in J.AIN:
        p0, p1 = R0['ain'][nm], R1['ain'][nm]
        for q in ('within_0.6', 'coupled'):
            if p1[q] < p0[q] - SHARE_TOL:
                f.append('%s %s share %.4f -> %.4f (judge %.3f -> %.3f)' % (nm, q, p0[q], p1[q], p0['judge_' + q], p1['judge_' + q]))
        if p1['skew'] > p0['skew'] + SKEW_TOL:
            f.append('%s skew %.3f -> %.3f mm (limit %.3f)' % (nm, p0['skew'], p1['skew'], p0['skew'] + SKEW_TOL))
    # e
    f = F['e net length'] = []
    for n in sorted(R1['len']):
        l0, l1 = R0['len'].get(n, 0.0), R1['len'][n]
        if l1 > l0 * (1 + LEN_REL) + LEN_ABS:
            f.append('%s %.3f -> %.3f mm (limit %.3f)' % (n, l0, l1, l0 * (1 + LEN_REL) + LEN_ABS))
    # f
    f = F['f power'] = []
    prow = None
    if '--no-power' not in flags:
        prow, changed = power_rows(Mr, Mn)
        for r in prow:
            if not r[3]:
                f.append('%s worst path %.3f -> %.3f mOhm (limit %+.0f %%)%s' % (r[0], r[1], r[2], PWR_REL * 100,
                                                                            '; open: %s' % ', '.join(r[4]) if r[4] else ''))
    # g
    f = F['g vias'] = []
    (v0, s0), (v1, s1) = via_counts(Mr), via_counts(Mn)
    if v1 > v0:
        f.append('via count %d -> %d' % (v0, v1))
    if s1 > s0:
        f.append('signal via sites %d -> %d' % (s0, s1))
    ok = not any(F.values())
    print('GUARD %s' % ('PASS' if ok else 'FAIL'))
    summ = {
        'a crosstalk K': 'K clocks + switch nodes into AN / FB, all victims: %.3f -> %.3f' % ka,
        'b near runs': '%d victim / aggressor pairs within %.2f mm (ref %d), %.2f -> %.2f mm' % (
            sum(1 for x in R1['near35'].values() if x > 0), NEAR_B, sum(1 for x in R0['near35'].values() if x > 0),
            sum(R0['near35'].values()), sum(R1['near35'].values())),
        'c clock near': 'clocks within %.2f mm of other nets: %.2f -> %.2f mm' % (NEAR_C, sum(R0['clk20'].values()), sum(R1['clk20'].values())),
        'd AIN pairs': '; '.join('%s within_0.6 %.3f -> %.3f, coupled %.3f -> %.3f, skew %.3f -> %.3f' % (
            nm, R0['ain'][nm]['within_0.6'], R1['ain'][nm]['within_0.6'], R0['ain'][nm]['coupled'], R1['ain'][nm]['coupled'],
            R0['ain'][nm]['skew'], R1['ain'][nm]['skew']) for nm in J.AIN),
        'e net length': 'total %.2f -> %.2f mm' % (sum(R0['len'].values()), sum(R1['len'].values())),
        'f power': 'skipped (--no-power)' if prow is None else '%d supply nets, %d differ from the reference and were solved' % (len(prow), len(changed)),
        'g vias': 'vias %d -> %d, signal via sites %d -> %d' % (v0, v1, s0, s1)}
    for k, f in F.items():
        print('  %-14s %-7s %s' % (k, 'PASS' if not f else 'FAIL %d' % len(f), summ[k]))
        for x in f[:lst]:
            print('                 ', x)
    print('(%.0f s)' % (time.time() - t0))
    if js:
        json.dump({'verdict': 'PASS' if ok else 'FAIL', 'checks': F, 'summary': summ,
                   'ref': {'K': R0['K'], 'clk20': R0['clk20'], 'ain': R0['ain']}, 'res': {'K': R1['K'], 'clk20': R1['clk20'], 'ain': R1['ain']},
                   'power': prow}, open(js, 'w'), indent=0, default=str)
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()

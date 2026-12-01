"""coupled_sim.py -- crosstalk (review S3) on the r3_final layout with a coupled-line model. Analysis only.

Board copper of every net in a case -> ngspice, all nets in ONE netlist:
  * tracks are cut into sections <= SEG mm; each section = series L + shunt C (pi, C/2 per end) from fieldsolve's
    single-line values (same stack/geometry the engine uses);
  * every pair of PARALLEL sections of two different nets on the same layer with edge gap <= GMAX gets the coupled-line
    terms of a 2-conductor field solve at that gap (coupled2d.py): mutual inductance (K element, M = Lm x overlap)
    and mutual capacitance (Cm x overlap, half per end); the coupled part of each section takes the coupled self L11
    and ground C (C11 - Cm) instead of the single-line values. Gaps are rounded DOWN to 0.005 mm (conservative);
  * vias: bus_sim's via ladder (same L / C formulas), pads joined as in bus_sim.net_elements;
  * the 22 ohm parts sit where r3_final/parts.json puts them, with the 0201 package model (ESL 0.5 nH, 0.05 pF
    across, 0.08 pF per pad) of placed_sim.py;
  * buffers: IBIS (si/ibis): U1 LVCMOS33_S_8_HR on SDRAM nets (XDC DRIVE 8 SLOW), LVCMOS33_S_12_HR on SD-CMD and
    FLASH-D01 (XDC default DRIVE 12 SLOW); U3 DQ_100% / Input with the nominal FBGA package (0.30 ohm, 1.5 nH,
    0.6 pF); the SD card (X3-3) and the flash (U4-2) have no IBIS -> stand-in LVCMOS33_S_12_HR buffer;
    R35 4.7k pull-up on SD-CMD; CHAN20's header end (X2-26) = a source resistance to ground (50 ohm or 10 kohm).
Aggressors switch together (edges 6.0 / 13.5 / 21.0 / 28.5 ns, 36 ns window); the victim's driver holds it LOW
(Ku = 0, Kd = 1) or HIGH. Noise = peak deviation of the victim from its level at 5.9 ns, after 5.95 ns.
NEXT = victim end on the aggressor's driver side, FEXT = the other end.

    python coupled_sim.py --cases all|<name,...> [--workers 4]       -> coupled_results.json
    python coupled_sim.py --validate                                  -> single-net check against placed_sim
"""
import json, math, os, sys, re, collections
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SI = os.path.dirname(os.path.dirname(HERE))
REV = os.path.dirname(SI)
sys.path.insert(0, os.path.join(SI, 'spice'))
sys.path.insert(0, HERE)
SR = os.path.join(REV, 'tools', 'route', 'series_r')
MODELS = {'final': os.path.join(SR, 'r3_final', 'model_placed.json'), 'base': os.path.join(SR, 'model_base.json')}
PARTS = os.path.join(SR, 'r3_final', 'parts.json')
U1_IBS = os.path.join(SI, 'ibis', 'zulu_a7_no_pmod_u1.ibs')
U3_IBS = os.path.join(SI, 'ibis', 'Alliance-Memory_AS4C32M16SB-7TCN_Ibis.ibs')
ORDER = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
SEG = 0.05
GMAX = 0.30
GQ = 0.005
PAR_TOL = 0.10           # sections within ~5.7 deg count as parallel (the U1 ball-field escapes are a few deg off-axis)
U3PKG = (0.30, 1.5e-9, 0.60e-12)
RPKG = dict(L=0.5e-9, Cpar=0.05e-12, Cpad=0.08e-12)
EDGES = [(6.0e-9, 'rise'), (13.5e-9, 'fall'), (21.0e-9, 'rise'), (28.5e-9, 'fall')]
T_END = 36e-9
T_Q = 5.9e-9
U3SIG = {'BS1': 'BA1', 'BS0': 'BA0', 'LDQM': 'DQML', 'UDQM': 'DQMH', 'RAS#': 'RASB', 'CAS#': 'CASB', 'WE#': 'WEB'}
VRAIL = {'typ': 3.3, 'max': 3.465}


# ---------------------------------------------------------------- copper -> sections
class UF:
    def __init__(self):
        self.p = {}

    def find(self, a):
        self.p.setdefault(a, a)
        while self.p[a] != a:
            self.p[a] = self.p[self.p[a]]
            a = self.p[a]
        return a

    def union(self, a, b):
        self.p[self.find(a)] = self.find(b)


def _seg_dist(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    L2 = dx * dx + dy * dy
    u = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / L2))
    return math.hypot(px - (x1 + u * dx), py - (y1 + u * dy)), u


def build_net(M, net, tag):
    """bus_sim.net_elements topology (same T-split and same-layer merge rules), tracks cut into sections."""
    tracks = [dict(t) for t in M['tracks'] if t['net'] == net]
    vias = [v for v in M['vias'] if v['net'] == net]
    pads = [p for p in M['pads'] if p['net'] == net]
    changed = True
    while changed:
        changed = False
        for a in tracks:
            for (px, py) in ((a['x1'], a['y1']), (a['x2'], a['y2'])):
                for b in tracks:
                    if b is a or b['layer'] != a['layer']:
                        continue
                    d, u = _seg_dist(px, py, b['x1'], b['y1'], b['x2'], b['y2'])
                    Lb = math.hypot(b['x2'] - b['x1'], b['y2'] - b['y1'])
                    if d <= b['w'] / 2 + 1e-6 and 1e-3 < u * Lb < Lb - 1e-3:
                        mx, my = b['x1'] + u * (b['x2'] - b['x1']), b['y1'] + u * (b['y2'] - b['y1'])
                        nb = dict(b)
                        nb['x1'], nb['y1'] = mx, my
                        b['x2'], b['y2'] = mx, my
                        tracks.append(nb)
                        changed = True
                        break
                if changed:
                    break
            if changed:
                break
    uf = UF()
    pts = []
    for i, t in enumerate(tracks):
        for e, (x, y) in enumerate(((t['x1'], t['y1']), (t['x2'], t['y2']))):
            pts.append((('t', i, e), t['layer'], x, y, t['w'] / 2))
    for j, v in enumerate(vias):
        for L in v['span']:
            pts.append((('v', j, L), L, v['x'], v['y'], v['size'] / 2))
    for k, p in enumerate(pads):
        for L in p['layers']:
            pts.append((('p', k, L), L, p['x'], p['y'], None))
    for a in range(len(pts)):
        ka, la, xa, ya, ra = pts[a]
        for b in range(a + 1, len(pts)):
            kb, lb, xb, yb, rb = pts[b]
            if la != lb:
                continue
            if ka[0] == 'p' or kb[0] == 'p':
                pk, ok = (ka, kb) if ka[0] == 'p' else (kb, ka)
                p = pads[pk[1]]
                ox, oy = (xb, yb) if pk is ka else (xa, ya)
                if p['shape'] == 'circle':
                    touch = math.hypot(ox - p['x'], oy - p['y']) <= p['w'] / 2 + 1e-6
                else:
                    touch = abs(ox - p['x']) <= p['w'] / 2 + 1e-6 and abs(oy - p['y']) <= p['h'] / 2 + 1e-6
            else:
                touch = math.hypot(xa - xb, ya - yb) <= max(ra, rb) + 1e-6
            if touch:
                uf.union(ka, kb)
    for k, p in enumerate(pads):      # a plated through-hole pad (header X2) is one conductor on every layer
        if len(p['layers']) > 1 and p.get('plated', True) and p.get('drill', 0) > 0:
            for L in p['layers'][1:]:
                uf.union(('p', k, p['layers'][0]), ('p', k, L))
    names = {}

    def node(key):
        r = uf.find(key)
        if r not in names:
            names[r] = '%sn%d' % (tag, len(names))
        return names[r]

    import bus_sim as B
    import fieldsolve as F
    secs, lumpC, el = [], collections.defaultdict(float), []
    length = 0.0
    for i, t in enumerate(tracks):
        a, b = node(('t', i, 0)), node(('t', i, 1))
        L = math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])
        lp = B.line(t['layer'], t['w'])
        length += L
        if a == b or L < 1e-6:
            lumpC[a] += lp['C_pF_per_mm'] * L * 1e-12
            continue
        n = max(1, int(math.ceil(L / SEG - 1e-9)))
        xs = np.linspace(t['x1'], t['x2'], n + 1)
        ys = np.linspace(t['y1'], t['y2'], n + 1)
        nodes = [a] + ['%st%d_%d' % (tag, i, k) for k in range(1, n)] + [b]
        for k in range(n):
            x0, y0, x1, y1, n0, n1 = xs[k], ys[k], xs[k + 1], ys[k + 1], nodes[k], nodes[k + 1]
            dx, dy = x1 - x0, y1 - y0
            if dx < -1e-9 or (abs(dx) <= 1e-9 and dy < 0):
                x0, y0, x1, y1, n0, n1 = x1, y1, x0, y0, n1, n0
            secs.append(dict(net=net, layer=t['layer'], w=t['w'], x0=x0, y0=y0, x1=x1, y1=y1, n0=n0, n1=n1,
                             len=L / n, Ls=lp['L_nH_per_mm'], Cs=lp['C_pF_per_mm'], dL=0.0, dC=0.0,
                             name='%ss%d_%d' % (tag, i, k)))
    for j, v in enumerate(vias):
        span = [L for L in ORDER if L in v['span']]
        Z, CU = F.stack_z(B.STACK)
        h = Z[span[-1]] + CU[span[-1]] - Z[span[0]]
        d = max(v.get('hole', 0.2), 0.05)
        Ltot = 0.2 * h * (math.log(4 * h / d) + 1) * 1e-9
        Ctot = B.MICROVIA_C if h < 0.3 else B.VIA_C_PER_MM * h * (v['size'] / 0.35)
        nodes = [node(('v', j, L)) for L in span]
        for L, n_ in zip(span, nodes):
            lumpC[n_] += Ctot / len(span)
        for k in range(len(span) - 1):
            frac = (Z[span[k + 1]] - Z[span[k]]) / max(Z[span[-1]] - Z[span[0]], 1e-6)
            if nodes[k] != nodes[k + 1]:
                el.append('Lv%sv%d_%d %s %s %.4g' % (tag, j, k, nodes[k], nodes[k + 1], Ltot * frac))
    padnode = {}
    for k, p in enumerate(pads):
        padnode[(p['ref'], p['pad'])] = node(('p', k, p['layers'][0]))
    return dict(net=net, secs=secs, lumpC=lumpC, el=el, pads=padnode, len_mm=length, vias=len(vias))


def couple(nets, rep, only=None):
    """K / Cm elements between parallel sections of different nets; adjusts the sections' self L / C.
    only: set of net names -- couple only pairs that involve one of them (victim-only mode)."""
    import coupled2d as C2
    el = []
    by_layer = collections.defaultdict(list)
    for ni, n in enumerate(nets):
        for s in n['secs']:
            by_layer[s['layer']].append((ni, s))
    kcount = 0
    for layer, lst in by_layer.items():
        for ia in range(len(lst)):
            na, a = lst[ia]
            ax, ay = a['x1'] - a['x0'], a['y1'] - a['y0']
            la = math.hypot(ax, ay)
            ux, uy = ax / la, ay / la
            for ib in range(ia + 1, len(lst)):
                nb, b = lst[ib]
                if nb == na:
                    continue
                if only and nets[na]['net'] not in only and nets[nb]['net'] not in only:
                    continue
                if min(b['x0'], b['x1']) > max(a['x0'], a['x1']) + GMAX + 0.2 or \
                        max(b['x0'], b['x1']) < min(a['x0'], a['x1']) - GMAX - 0.2 or \
                        min(b['y0'], b['y1']) > max(a['y0'], a['y1']) + GMAX + 0.2 or \
                        max(b['y0'], b['y1']) < min(a['y0'], a['y1']) - GMAX - 0.2:
                    continue
                bx, by = b['x1'] - b['x0'], b['y1'] - b['y0']
                lb = math.hypot(bx, by)
                if abs(ux * by / lb - uy * bx / lb) > PAR_TOL:
                    continue
                mx, my = (b['x0'] + b['x1']) / 2 - a['x0'], (b['y0'] + b['y1']) / 2 - a['y0']
                d = abs(mx * uy - my * ux)
                gap = d - (a['w'] + b['w']) / 2
                if gap > GMAX or gap <= 0:
                    continue
                t0 = (b['x0'] - a['x0']) * ux + (b['y0'] - a['y0']) * uy
                t1 = (b['x1'] - a['x0']) * ux + (b['y1'] - a['y0']) * uy
                ov = min(la, max(t0, t1)) - max(0.0, min(t0, t1))
                if ov <= 1e-4:
                    continue
                g = max(0.075, math.floor(gap / GQ + 1e-9) * GQ)
                p = C2.pair(layer, a['w'], b['w'], g)
                La, Lb = a['Ls'] * a['len'], b['Ls'] * b['len']
                a['dL'] += (a['Ls'] - p['L11']) * ov
                b['dL'] += (b['Ls'] - p['L22']) * ov
                a['dC'] += (a['Cs'] - p['Cg1']) * ov
                b['dC'] += (b['Cs'] - p['Cg2']) * ov
                kcount += 1
                a.setdefault('k', []).append((b, p['Lm'] * ov))
                cm = p['Cm'] * ov * 1e-12 / 2
                # half the mutual C at each end of b, to a's nearer node
                for e_, (xx, yy, nn) in enumerate(((b['x0'], b['y0'], b['n0']), (b['x1'], b['y1'], b['n1']))):
                    da0 = math.hypot(xx - a['x0'], yy - a['y0'])
                    da1 = math.hypot(xx - a['x1'], yy - a['y1'])
                    el.append('Cm%d_%d %s %s %.4g' % (kcount, e_, nn, a['n0'] if da0 <= da1 else a['n1'], cm))
                pr = rep.setdefault((nets[na]['net'], nets[nb]['net'], layer), dict(len=0.0, min_gap=9.0))
                pr['len'] += ov
                pr['min_gap'] = min(pr['min_gap'], gap)
    # section elements (self L after the coupled correction), then K
    for n in nets:
        for s in n['secs']:
            Lsec = max(s['Ls'] * s['len'] - s['dL'], 0.5 * s['Ls'] * s['len'])
            Csec = max(s['Cs'] * s['len'] - s['dC'], 0.3 * s['Cs'] * s['len'])
            s['Lval'] = Lsec
            el.append('L%s %s %s %.5g' % (s['name'], s['n0'], s['n1'], Lsec * 1e-9))
            n['lumpC'][s['n0']] += Csec * 1e-12 / 2
            n['lumpC'][s['n1']] += Csec * 1e-12 / 2
    kk = 0
    ksum = collections.defaultdict(float)
    klist = []
    for n in nets:
        for s in n['secs']:
            for (b, M_) in s.get('k', []):
                k = M_ / math.sqrt(s['Lval'] * b['Lval'])
                if k > 1e-4:
                    klist.append((s['name'], b['name'], k))
                    ksum[s['name']] += k
                    ksum[b['name']] += k
    rep[('_k', 'max_sum', '')] = dict(len=max(ksum.values()) if ksum else 0.0, min_gap=float(len(klist)))
    for (a_, b_, k) in klist:
        sc = min(1.0, 0.9 / max(ksum[a_], ksum[b_]))
        kk += 1
        el.append('K%d L%s L%s %.5f' % (kk, a_, b_, k * sc))
    for n in nets:
        for nd, c in n['lumpC'].items():
            if c > 0:
                el.append('Cl_%s %s 0 %.4g' % (nd, nd, c))
        el += n['el']
    return el


# ---------------------------------------------------------------- signals
def signal(M, sig, parts):
    """physical nets, terminals {end: (net, ref, pad)}, R join for a bit with a placed part."""
    if re.fullmatch(r'D\d+', sig):
        p = parts.get(sig)
        nets = [sig] + (['SDRAM-' + sig] if p and any(q['net'] == 'SDRAM-' + sig for q in M['pads']) else [])
        u1 = [q for q in M['pads'] if q['net'] == sig and q['ref'] == 'U1'][0]
        u3 = [q for q in M['pads'] if q['net'] in nets and q['ref'] == 'U3'][0]
        join = (p['ref'], 'SDRAM-' + sig, sig) if len(nets) == 2 else None
        return dict(nets=nets, ends={'U1': (sig, 'U1', u1['pad']), 'U3': (u3['net'], 'U3', u3['pad'])}, join=join,
                    kind='dq')
    pads = [q for q in M['pads'] if q['net'] == sig]
    ends = {('%s-%s' % (q['ref'], q['pad']) if q['ref'] != 'U1' and q['ref'] != 'U3' else q['ref']): (sig, q['ref'], q['pad'])
            for q in pads}
    return dict(nets=[sig], ends=ends, join=None, kind='ca' if 'U3' in ends else 'other')


def end_model(sig, info, end, U1, U3):
    """(ibis object, pin, model name, package rlc)"""
    import ibis2spice as I
    net, ref, pad = info['ends'][end]
    if ref == 'U1':
        mdl = 'LVCMOS33_S_8_HR' if info['kind'] in ('dq', 'ca') else 'LVCMOS33_S_12_HR'
        U1.pins[pad] = (sig, mdl, None, None, None)
        return U1, pad, mdl, I.pkg_for(U1, pad, 'typ')
    if ref == 'U3':
        s3 = 'DQ' + sig[1:] if info['kind'] == 'dq' else U3SIG.get(sig, sig)
        sel = [v for v in U3.pins.values() if v[0].upper() == s3.upper()][0][1]
        mdl = 'DQ_100%' if sel == 'DQ' else 'Input'
        return U3, pad, mdl, U3PKG
    # stand-in for parts without IBIS (SD card, flash): FPGA LVCMOS33 12 mA slow, generic 0.5 nH / 0.3 pF package
    U1.pins['_' + end] = (sig, 'LVCMOS33_S_12_HR', 0.2, 0.5e-9, 0.3e-12)
    return U1, '_' + end, 'LVCMOS33_S_12_HR', (0.2, 0.5e-9, 0.3e-12)


def run_case(case):
    """case: name, model, corner, victim (sig, drv_end, state 'low'|'high'|None), aggressors [(sig, drv_end)],
    extra: {'chan_rsrc': ohm}"""
    import ngs
    import ibis2spice as I
    import bus_sim as B
    B.STACK = 'fab'
    M = json.load(open(MODELS[case['model']]))
    parts = {'D%d' % p['bit']: p for p in json.load(open(PARTS))} if case['model'] == 'final' else {}
    U1, U3 = I.Ibis(U1_IBS), I.Ibis(U3_IBS)
    corner = case['corner']
    rail = VRAIL[corner]
    sigs = [case['victim'][0]] if case.get('victim') else []
    sigs += [a[0] for a in case['aggressors']]
    nets, lines, probes, rep_sig = [], [], {}, {}
    for si, sig in enumerate(sigs):
        info = signal(M, sig, parts)
        built = [build_net(M, n, 'g%dm%d' % (si, k)) for k, n in enumerate(info['nets'])]
        nets += built
        padn = {}
        for b in built:
            padn.update({(n_, r, p): nd for (r, p), nd in b['pads'].items() for n_ in [b['net']]})
        rep_sig[sig] = dict(len_mm=round(sum(b['len_mm'] for b in built), 3), vias=sum(b['vias'] for b in built))
        if info['join']:
            ref, n1, n2 = info['join']
            a, b = padn[(n1, ref, '1')], padn[(n2, ref, '2')]
            x = 'rj%d' % si
            lines += ['Rj%d %s %s 22' % (si, a, x), 'Lj%d %s %s %g' % (si, x, b, RPKG['L']),
                      'Cjp%d %s %s %g' % (si, a, b, RPKG['Cpar']), 'Cja%d %s 0 %g' % (si, a, RPKG['Cpad']),
                      'Cjb%d %s 0 %g' % (si, b, RPKG['Cpad'])]
        is_victim = case.get('victim') and si == 0
        drv_end = case['victim'][1] if is_victim else [a for a in case['aggressors'] if a[0] == sig][0][1]
        for end, (net, ref, pad) in info['ends'].items():
            pin = padn[(net, ref, pad)]
            die = 'die%d_%s' % (si, re.sub(r'[^a-z0-9]', '', end.lower()))
            if ref == 'R35':
                lines.append('Rpu%d %s vrail %g' % (si, pin, 4700.0))
                continue
            if ref == 'X2':      # CHAN20 header end: source resistance
                lines.append('Rsrc%d %s 0 %g' % (si, pin, case.get('extra', {}).get('chan_rsrc', 50.0)))
                probes['%s:%s' % (sig, end)] = (pin, pin)
                continue
            if ref not in ('U1', 'U3') and ref not in ('X3', 'U4'):
                continue          # R pads of the bit itself are handled by the join
            ib, ipin, mdl, pkg = end_model(sig, info, end, U1, U3)
            m = ib.model(mdl)
            if end == drv_end:
                if is_victim:
                    st = case['victim'][2]
                    ku, kd = ('kuq', 'kdq')
                    lines += ['Vkuq kuq 0 %d' % (1 if st == 'high' else 0), 'Vkdq kdq 0 %d' % (0 if st == 'high' else 1)]
                else:
                    ku, kd = 'ku%d' % si, 'kd%d' % si
                    t, wu, wd = I.weights_pwl(m, corner, EDGES, T_END)
                    lines += B.pwl_source(ku, ku, t, wu) + B.pwl_source(kd, kd, t, wd)
                b_, _ = I.buffer_netlist('d%d' % si, m, corner, die, pin, pkg, ku, kd, rail=rail)
            else:
                b_, _ = I.buffer_netlist('r%d%s' % (si, re.sub(r'[^a-z0-9]', '', end.lower())), m, corner, die, pin,
                                         pkg, rail=rail)
            lines += b_
            probes['%s:%s' % (sig, end)] = (die, pin)
    cpl = {}
    vic_nets = None
    if case.get('victim') and case.get('victim_only'):
        vic_nets = set(signal(M, case['victim'][0], parts)['nets'])
    lines += couple(nets, cpl, vic_nets)
    lines = ['* coupled %s' % case['name'], 'Vrail vrail 0 %g' % rail] + lines
    lines += ['.options reltol=1e-4 abstol=1e-12 vntol=1e-6 method=gear', '.tran 5e-12 %g 0 5e-12' % T_END, '.end']
    r = ngs.run(lines)
    log = ngs.log()
    if 'time' not in r or r['time'][-1] < T_END * (1 - 1e-6):
        return dict(case, error=log[-1500:])
    t = r['time']
    out = dict(case, coupling={'%s|%s|%s' % k: dict(len=round(v['len'], 3), min_gap=round(v['min_gap'], 4))
                               for k, v in cpl.items()}, signals=rep_sig, probes={})
    i0 = np.searchsorted(t, T_Q)
    sel = t >= T_Q + 0.05e-9
    for k, (die, pin) in probes.items():
        res = {}
        for lab, nd in (('die', die), ('pin', pin)):
            v = r[nd.lower()]
            v0 = float(v[i0])
            res[lab] = dict(v0=round(v0, 4), vmax=round(float(v[sel].max()), 4), vmin=round(float(v[sel].min()), 4),
                            pos_mV=round(1e3 * float(v[sel].max() - v0), 1), neg_mV=round(1e3 * float(v0 - v[sel].min()), 1))
            if k.split(':')[0] == sigs[0] and case.get('victim'):
                # residual 5 ns after each edge (slow decay on high-impedance nodes)
                res[lab]['resid5_mV'] = round(1e3 * max(abs(float(np.interp(te + 5e-9, t, v)) - v0) for te, _ in EDGES), 2)
        out['probes'][k] = res
    os.makedirs(os.path.join(HERE, 'wave_xt'), exist_ok=True)
    np.savez_compressed(os.path.join(HERE, 'wave_xt', '%s.npz' % case['name']), t=t,
                        **{k.replace(':', '_').replace('#', 'N'): r[d.lower()] for k, (d, p) in probes.items()})
    return out


# ---------------------------------------------------------------- cases
def cases():
    C = []

    def add(name, model, victim, aggs, corners=('typ', 'max'), states=('low', 'high'), extra=None, victim_only=False):
        for c in corners:
            for st in states:
                C.append(dict(name='%s_%s_%s_%s' % (name, model, c, st), model=model, corner=c,
                              victim=(victim[0], victim[1], st), aggressors=aggs, extra=extra or {},
                              victim_only=victim_only))
    # review S3: D8 / D10, Top, 4.8 mm at 0.079 mm (south) -- both ways, write and read
    for v, a in (('D8', 'D10'), ('D10', 'D8')):
        for scen, end in (('write', 'U1'), ('read', 'U3')):
            for model in ('final', 'base'):
                add('%s_by_%s_%s' % (v, a, scen), model, (v, end), [(a, end)])
    # the other new tight Top pairs (south)
    for v, a in (('D14', 'D11'), ('D11', 'D14'), ('D12', 'D9'), ('D9', 'D12'), ('D13', 'D11')):
        for scen, end in (('write', 'U1'), ('read', 'U3')):
            add('%s_by_%s_%s' % (v, a, scen), 'final', (v, end), [(a, end)])
    # north: DQ next to a C/A net (A2 / D5 L3 1.45 mm @ 0.125; D7 and D4 / RAS# L4), C/A always U1 -> U3
    for v, a in (('D5', 'A2'), ('D7', 'RAS#'), ('D4', 'RAS#')):
        for scen, end in (('write', 'U1'), ('read', 'U3')):
            add('%s_by_%s_%s' % (v, a, scen), 'final', (v, end), [(a, 'U1')])
    for v, a in (('A2', 'D5'), ('RAS#', 'D7')):
        for scen, end in (('write', 'U1'), ('read', 'U3')):
            add('%s_by_%s_%s' % (v, a, scen), 'final', (v, 'U1'), [(a, end)])
    # north C/A next to non-SDRAM nets that were re-routed with them
    add('SDCMD_by_A1', 'final', ('SD-CMD', 'U1'), [('A1', 'U1')])
    add('SDCMDcard_by_A1', 'final', ('SD-CMD', 'X3-3'), [('A1', 'U1')])
    add('A1_by_SDCMD', 'final', ('A1', 'U1'), [('SD-CMD', 'U1')])
    add('FLASHD01_by_A0', 'final', ('FLASH-D01', 'U4-2'), [('A0', 'U1')])
    add('A0_by_FLASHD01', 'final', ('A0', 'U1'), [('FLASH-D01', 'U4-2')])
    add('FLASHD01_by_SDCMD', 'final', ('FLASH-D01', 'U4-2'), [('SD-CMD', 'U1')])
    add('SDCMD_by_FLASHD01', 'final', ('SD-CMD', 'X3-3'), [('FLASH-D01', 'U4-2')])
    # CHAN20 (XADC): all switching neighbours together, base vs final, low- and high-impedance source, quiet at 0 V
    for rs in (50.0, 10000.0):
        for scen, end in (('write', 'U1'), ('read', 'U3')):
            # max corner only (fastest edges = worst crosstalk); victim-only coupling keeps the 5-net netlist tractable
            add('CHAN20_%s_rs%d' % (scen, rs), 'final', ('CHAN20', 'X2-26'),
                [('D3', end), ('D5', end), ('D6', end), ('BS1', 'U1')], corners=('max',), states=('low',),
                extra=dict(chan_rsrc=rs), victim_only=True)
            add('CHAN20_%s_rs%d' % (scen, rs), 'base', ('CHAN20', 'X2-26'),
                [('D1', end), ('BS1', 'U1'), ('SD-CMD', 'U1')], corners=('max',), states=('low',),
                extra=dict(chan_rsrc=rs), victim_only=True)
    return C


def validate():
    """single switching net, no victim: compare the sectioned model with placed_sim (engine T-lines) at U3/U1."""
    E = {(r['net'], r['scenario']): r for r in json.load(open(os.path.join(HERE, 'results_all.json')))
         if r.get('mode') == 'placed' and r.get('rpkg') == 'parts' and r.get('pkg') == 'bga_L1.5' and r.get('corner') == 'max'}
    out = []
    for net, scen in (('D8', 'write'), ('D8', 'read'), ('D1', 'read'), ('A2', 'write')):
        end = 'U1' if scen == 'write' else 'U3'
        case = dict(name='val_%s_%s' % (net, scen), model='final', corner='max', victim=None,
                    aggressors=[(net, end)])
        r = run_case(case)
        if net.startswith('D'):
            e = E[(net, scen)]          # placed_sim.py (engine T-lines), same corner / package / 0201 model
            rcv = 'U3' if scen == 'write' else 'U1'
            mine = r['probes']['%s:%s' % (net, rcv)]
            out.append(dict(net=net, scen=scen, sectioned_die=[mine['die']['vmin'], mine['die']['vmax']],
                            sectioned_pin=[mine['pin']['vmin'], mine['pin']['vmax']],
                            engine_die=[round(e['die_vmin'], 4), round(e['die_vmax'], 4)],
                            engine_pin=[round(e['ball_vmin'], 4), round(e['ball_vmax'], 4)]))
        else:
            out.append(dict(net=net, scen=scen, sectioned=r['probes']))
    print(json.dumps(out, indent=1))
    json.dump(out, open(os.path.join(HERE, 'coupled_validate.json'), 'w'), indent=1)


def _worker(c):
    try:
        return run_case(c)
    except Exception as e:
        import traceback
        return dict(c, error=traceback.format_exc()[-1500:])


def main():
    import multiprocessing as mp
    a = sys.argv[1:]
    if '--validate' in a:
        validate()
        return
    which = a[a.index('--cases') + 1] if '--cases' in a else 'all'
    workers = int(a[a.index('--workers') + 1]) if '--workers' in a else 4
    C = cases()
    if which != 'all':
        pre = which.split(',')
        C = [c for c in C if any(c['name'].startswith(p) for p in pre)]
    dst = os.path.join(HERE, a[a.index('--out') + 1] if '--out' in a else 'coupled_results.json')
    ck = dst.replace('.json', '.jsonl')          # checkpoint: one result per line, finished cases are skipped
    out = []
    if os.path.exists(ck):
        for ln in open(ck):
            if ln.strip():
                r = json.loads(ln)
                if 'error' not in r:
                    out.append(r)
    done = {r['name'] for r in out}
    C = [c for c in C if c['name'] not in done]
    C.sort(key=lambda c: c['name'].startswith('CHAN20'))
    print('checkpoint: %d done, %d to run' % (len(done), len(C)), flush=True)
    with mp.Pool(workers, maxtasksperchild=1) as pool:
        for r in pool.imap_unordered(_worker, C):
            out.append(r)
            with open(ck, 'a') as fh:
                fh.write(json.dumps(r, default=float) + chr(10))
            if 'error' in r:
                print('ERROR', r['name'], r['error'][-600:], flush=True)
                continue
            v = r['victim'][0]
            s = ' '.join('%s %+.0f/-%.0f mV' % (k.split(':')[1], p['die']['pos_mV'], p['die']['neg_mV'])
                         for k, p in r['probes'].items() if k.startswith(v + ':'))
            print('%-40s %s' % (r['name'], s), flush=True)
    out.sort(key=lambda r: r['name'])
    json.dump(out, open(dst, 'w'), indent=1, default=float)
    print('done %d cases, %d errors -> %s' % (len(out), sum('error' in r for r in out), dst))


if __name__ == '__main__':
    main()

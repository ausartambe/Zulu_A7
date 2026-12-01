"""placed_sim.py -- Asar Feather Rev_2: READ and WRITE on all 16 DQ nets with the PLACED copper of
tools/route/series_r/r2_merged/model_placed.json and the 22 ohm resistors at their placed positions (r2_merged/parts.json).
(placed16 = copy of ../placed/placed_sim.py, only the two paths changed: round-2 merged layout, 8 bits placed.)

Engine: si/spice (bus_sim.py, ibis2spice.py, fieldsolve.py, ngs.py, ds181_check.py, asar_sim.py), NOT edited. This
script only (a) feeds it a different board model and (b) for a net with a placed R, splits the net in two the way
Zulu_A7_no_pmod/Rev_2/si/series_r/bus_sim_placed.py does: SDRAM-Dn (U3 ball .. R pad 1) and Dn (R pad 2 .. U1 ball),
each netlisted by the original bus_sim.net_elements(), joined by the R plus a 0201 package model
(Rser A-x, Lesl x-B, Cpar A-B, Cpad A-0, Cpad B-0; A = pad 1, U3 side).

Modes:
  placed : model_placed.json; nets with an R are split, the other 10 run on their (unchanged) copper with no R
  base   : model_base.json, no R (control: must reproduce si/results/results_all.json)
  pin    : model_base.json, ideal R at U3's ball via bus_sim's ZULU_RSER (control: must reproduce results_series.json)
0201 package sets: 'parts' = ESL 0.5 nH, 0.05 pF across, 0.08 pF per pad (no-PMOD parts.md estimate); 'ideal' = R only.
U3 FBGA package (asar_sim.PKG): bga_L1.0 / bga_L1.5 (nominal) / bga_L3.0. Stack: fab.

    python placed_sim.py --set main|ideal|control|all [--workers 8]
One case per worker process (ngspice.dll leaks when reused).
"""
import json, os, sys, re
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SI = os.path.dirname(os.path.dirname(HERE))                       # Rev_2/si
REV = os.path.dirname(SI)                                          # Rev_2
sys.path.insert(0, os.path.join(SI, 'spice'))
SR = os.path.join(REV, 'tools', 'route', 'series_r')
MODELS = {'placed': os.path.join(SR, 'r2_merged', 'model_placed.json'), 'base': os.path.join(SR, 'model_base.json')}
PARTS = os.path.join(SR, 'r2_merged', 'parts.json')
WAVE = os.path.join(HERE, 'wave')
RPKG = {'parts': dict(L=0.5e-9, Cpar=0.05e-12, Cpad=0.08e-12), 'ideal': None}
NETS = ['D%d' % i for i in range(16)]
VTH = 1.4


def r_package(a, b, r, pkg, tag='rp'):
    if not pkg:
        return ['R%s %s %s %g' % (tag, a, b, r)]
    x = tag + 'x'
    return ['R%s %s %s %g' % (tag, a, x, r), 'L%s %s %s %g' % (tag, x, b, pkg['L']),
            'C%sp %s %s %g' % (tag, a, b, pkg['Cpar']), 'C%sa %s 0 %g' % (tag, a, pkg['Cpad']),
            'C%sb %s 0 %g' % (tag, b, pkg['Cpad'])]


def _prefix(lines, pre):
    out = []
    for ln in lines:
        tok = ln.split()
        tok[0] = tok[0][0] + pre + tok[0][1:]
        tok = [tok[0]] + [(pre + x if re.fullmatch(r'n\d+', x) else x) for x in tok[1:]]
        out.append(' '.join(tok))
    return out


def make_split(orig, rref, r, pkg):
    """bus_sim.net_elements replacement for a net with a placed R (bus_sim_placed.placed_elements, same arithmetic)"""
    def placed_elements(M, net):
        sn = 'SDRAM-' + net
        Mx = dict(M)
        Mx['pads'] = []
        seen = set()
        for p in M['pads']:
            q = dict(p)
            if q['ref'] == rref:
                if q['net'] == sn and q['pad'] == '1':
                    q['ref'], q['pad'] = 'U1', 'RA'
                elif q['net'] == net and q['pad'] == '2':
                    q['ref'], q['pad'] = 'U3', 'RB'
                else:
                    raise RuntimeError('R pad on an unexpected net/pin %s' % q)
                seen.add(q['pad'])
            Mx['pads'].append(q)
        assert seen == {'RA', 'RB'}, (net, rref, seen)
        ea, a1, a3, ra = orig(Mx, sn)        # a1 = R pad 1, a3 = real U3 ball
        eb, b1, b3, rb = orig(Mx, net)       # b1 = real U1 ball, b3 = R pad 2
        el = _prefix(ea, 'a') + _prefix(eb, 'b') + r_package('a' + a1, 'b' + b3, r, pkg)
        rep = dict(rb)
        rep['u1_pin'], rep['u3_pin'] = rb['u1_pin'], ra['u3_pin']
        for k in ('len_mm', 'delay_ps', 'vias', 'tlines', 'lumped'):
            rep[k] = ra[k] + rb[k]
        rep['feed_mm'], rep['feed_ps'], rep['feed_vias'] = ra['len_mm'], ra['delay_ps'], ra['vias']
        rep['line_mm'], rep['line_ps'], rep['line_vias'] = rb['len_mm'], rb['delay_ps'], rb['vias']
        rep['connected'] = ra['connected'] and rb['connected']
        rep['connected_halves'] = [ra['connected'], rb['connected']]
        return el, 'b' + b1, 'a' + a3, rep
    return placed_elements


def load_parts(M, A, I, pkgkey):
    """asar_sim.load_parts, but the U3 ball may sit on SDRAM-Dn (placed bits)"""
    U1, U3 = I.Ibis(A.U1_IBS), I.Ibis(A.U3_IBS)
    tsop_by_sig = {v[0].upper(): v for v in U3.pins.values()}
    for net in NETS:
        u1 = [p for p in M['pads'] if p['net'] == net and p['ref'] == 'U1']
        u3 = [p for p in M['pads'] if p['net'] in (net, 'SDRAM-' + net) and p['ref'] == 'U3']
        assert len(u1) == 1 and len(u3) == 1, net
        U1.pins[u1[0]['pad']] = (net, A.U1_MODEL, None, None, None)
        assert u1[0]['pad'] in U1.pkg_model
        sig = 'DQ' + net[1:]
        t = tsop_by_sig[sig]
        if A.PKG[pkgkey] is None:
            U3.pins[u3[0]['pad']] = (sig, 'DQ', t[2], t[3], t[4])
        else:
            R, L, C = A.PKG[pkgkey]
            U3.pins[u3[0]['pad']] = (sig, 'DQ', R, L, C)
    return U1, U3


def crossings(t, v, edges, t_end, vth=VTH):
    """first/last crossing of vth after each stimulus edge (ns); the 1.0 ns rise starts from .ic and is skipped"""
    out = {}
    nxt = [e[0] for e in edges[1:]] + [t_end]
    for (te, kind), tn in list(zip(edges, nxt))[1:]:
        s = (t >= te) & (t < tn)
        tt, vv = t[s], v[s]
        above = vv >= vth
        idx = np.flatnonzero(above[1:] != above[:-1])
        idx = [i for i in idx if (not above[i] and above[i + 1]) == (kind == 'rise')]
        c = [float((tt[i] + (vth - vv[i]) / (vv[i + 1] - vv[i]) * (tt[i + 1] - tt[i]) - te) * 1e9) for i in idx]
        out['%s@%.1f' % (kind, te * 1e9)] = dict(first=c[0] if c else None, last=c[-1] if c else None, n=len(c))
    return out


def run_case(task):
    net, scen, corner, pkgkey, mode, rpkg = task['net'], task['scen'], task['corner'], task['pkg'], task['mode'], task['rpkg']
    import asar_sim as A
    import bus_sim as B
    import ibis2spice as I
    import ds181_check as D
    B.STACK = 'fab'
    key = dict(net=net, scenario=scen, corner=corner, stack='fab', pkg=pkgkey, mode=mode, rpkg=rpkg)
    M = json.load(open(MODELS['base' if mode in ('base', 'pin') else 'placed']))
    os.environ['ZULU_RSER'] = '0'
    key['r_ohm'] = 0.0
    if mode == 'placed':
        parts = {'D%d' % p['bit']: p for p in json.load(open(PARTS))}
        if net in parts:
            p = parts[net]
            B.net_elements = make_split(B.net_elements, p['ref'], 22.0, RPKG[rpkg])
            key.update(ref=p['ref'], r_ohm=22.0, r_pad1=p['pad1'], r_pad2=p['pad2'])
    elif mode == 'pin':
        os.environ['ZULU_RSER'] = '22'
        key['r_ohm'] = 22.0
    try:
        U1, U3 = load_parts(M, A, I, pkgkey)
        tt, vr, vd, vrp, vcc, rm, dm, rep = B.simulate(M, net, scen, corner, U1, U3)
    except Exception as e:
        return dict(key, error=str(e)[:800])
    rail = B.VRAIL[corner]
    if vr.max() < 0.5 * rail or vr.min() > 0.5 * rail:
        return dict(key, error='receiver never switched')
    md, mb = B.measure(tt, vr, rail), B.measure(tt, vrp, rail)
    key.update(rail=rail, driver_model=dm.name, receiver_model=rm.name, u1_ball=rep['u1_pin'], u3_ball=rep['u3_pin'],
               len_mm=round(rep['len_mm'], 3), flight_ps=round(rep['delay_ps'], 1), vias=rep['vias'],
               connected=rep['connected'], t_end_ns=float(tt[-1] * 1e9),
               die_vmin=float(vr.min()), die_vmax=float(vr.max()), ball_vmin=float(vrp.min()), ball_vmax=float(vrp.max()),
               die_t10_90_ns=md['t10_90_ns'], ball_t10_90_ns=mb['t10_90_ns'],
               die_ringback=md['ringback_into_band'], ball_ringback=mb['ringback_into_band'],
               t10_90_ns=md['t10_90_ns'], ringback_into_band=md['ringback_into_band'],
               die_cross=crossings(tt, vr, B.EDGES, B.T_END), drv_cross=crossings(tt, vd, B.EDGES, B.T_END))
    for k in ('feed_mm', 'feed_ps', 'feed_vias', 'line_mm', 'line_ps', 'line_vias', 'connected_halves'):
        if k in rep:
            key[k] = round(rep[k], 3) if isinstance(rep[k], float) else rep[k]
    if scen == 'read':
        key['die_budget'], key['die_detail'] = A.budget(tt, vr, rail, D)
        key['ball_budget'], key['ball_detail'] = A.budget(tt, vrp, rail, D)
        key['pass'] = bool(key['die_budget'] <= 1.0 and key['ball_budget'] <= 1.0 and md['ringback_into_band'] <= 0)
    else:
        key['write_pass'] = bool(min(vr.min(), vrp.min()) >= -1.0 and max(vr.max(), vrp.max()) <= 4.6)
        key['pass'] = bool(key['write_pass'] and md['ringback_into_band'] <= 0)
    if mode == 'placed' and pkgkey == 'bga_L1.5':
        os.makedirs(WAVE, exist_ok=True)
        np.savez_compressed(os.path.join(WAVE, '%s_%s_%s_%s_%s.npz' % (net, scen, corner, pkgkey, rpkg)),
                            t=tt, rx_die=vr, tx_die=vd, rx_pin=vrp)
    return key


def tasks_for(which):
    T = []
    C = ('typ', 'max')
    if which in ('main', 'all'):
        T += [dict(net=n, scen=s, corner=c, pkg=k, mode='placed', rpkg='parts')
              for k in ('bga_L1.0', 'bga_L1.5', 'bga_L3.0') for s in ('read', 'write') for c in C for n in NETS]
    if which in ('ideal', 'all'):
        placed = ['D%d' % p['bit'] for p in json.load(open(PARTS))]
        T += [dict(net=n, scen=s, corner=c, pkg='bga_L1.5', mode='placed', rpkg='ideal')
              for s in ('read', 'write') for c in C for n in placed]
    if which in ('control', 'all'):
        T += [dict(net=n, scen='read', corner=c, pkg='bga_L1.5', mode=m, rpkg='ideal')
              for m in ('base', 'pin') for c in C for n in NETS]
    return T


def main():
    import multiprocessing as mp
    a = sys.argv[1:]
    which = a[a.index('--set') + 1] if '--set' in a else 'all'
    workers = int(a[a.index('--workers') + 1]) if '--workers' in a else 8
    T = tasks_for(which)
    if '--nets' in a:
        only = a[a.index('--nets') + 1].split(',')
        T = [t for t in T if t['net'] in only]
    out = []
    with mp.Pool(workers, maxtasksperchild=1) as pool:
        for r in pool.imap_unordered(run_case, T):
            out.append(r)
            if 'error' in r:
                print('ERROR', json.dumps(r), flush=True)
            else:
                print('%-4s %-5s %-3s %-8s %-6s %-5s R%-4g ball %+.3f/%.3f die %+.3f/%.3f %s pass %s' % (
                    r['net'], r['scenario'], r['corner'], r['pkg'], r['mode'], r['rpkg'], r['r_ohm'], r['ball_vmin'],
                    r['ball_vmax'], r['die_vmin'], r['die_vmax'],
                    'budget ball %.1f%% die %.1f%%' % (100 * r['ball_budget'], 100 * r['die_budget'])
                    if r['scenario'] == 'read' else 'absmax %s' % r['write_pass'], r['pass']), flush=True)
    out.sort(key=lambda r: (r['mode'], r['rpkg'], r['pkg'], r['scenario'], r['corner'], int(r['net'][1:])))
    dst = os.path.join(HERE, 'results_%s.json' % which)
    json.dump(out, open(dst, 'w'), indent=1)
    print('done %d cases, %d errors -> %s' % (len(out), sum('error' in r for r in out), dst))


if __name__ == '__main__':
    os.makedirs(WAVE, exist_ok=True)
    main()

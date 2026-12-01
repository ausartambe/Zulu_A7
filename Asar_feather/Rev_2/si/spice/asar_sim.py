"""SDRAM DQ signal integrity on the Asar Feather (Rev_1): READ (U3 DQ drives, U1 receives) and WRITE (U1 drives, U3 receives)
for D0-D15, ngspice + IBIS, checked against Xilinx DS181 Table 4 (read, at U1's die and ball) and the AS4C32M16SB absolute
maximum 4.6 V / -1.0 V (write, at U3).

The engine is the Zulu_A7_no_pmod Rev_2 cross-check, copied here unchanged (bus_sim.py, ibis2spice.py, fieldsolve.py,
ngs.py, ds181_check.py; md5s in ../README.md). Only the inputs differ:
  * board   ../board/model.json  (tools/route_model.py on asar_feather.PcbDoc md5 6169774b, snapshot in ../board/)
  * U1      ../ibis/zulu_a7_no_pmod_u1.ibs: Vivado write_ibis for the same part (XC7A35T CPG236, -2) with the same DQ
            I/O settings (LVCMOS33, DRIVE 8, SLEW SLOW -> model LVCMOS33_S_8_HR). The Asar DQ balls are given that model
            here; their package R/L/C come from the file's [Define Package Model] xc7a35t_cpg236 diagonal (every ball),
            exactly as write_ibis on the Asar pinout would list them.
  * U3      ../ibis/Alliance-Memory_AS4C32M16SB-7TCN_Ibis.ibs buffer models (DQ selector -> DQ_100 %, the only drive:
            the part has no drive-strength register). Alliance publishes no -7BIN (54-ball FBGA) IBIS, so the TSOP-II
            package R/L/C is REPLACED by a stated FBGA assumption, swept (PKG below). 'tsop' keeps the TSOP per-pin values
            as the reference for what the package change does on this same copper.

    python asar_sim.py --set main|sweep|write|stack|all [--workers 8]
One case per worker process (ngspice.dll leaks when reused).
"""
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SI = os.path.dirname(HERE)
sys.path.insert(0, HERE)

MODEL = os.path.join(SI, 'board', 'model.json')
U1_IBS = os.path.join(SI, 'ibis', 'zulu_a7_no_pmod_u1.ibs')
U3_IBS = os.path.join(SI, 'ibis', 'Alliance-Memory_AS4C32M16SB-7TCN_Ibis.ibs')
U1_MODEL = 'LVCMOS33_S_8_HR'
UI_NS = 7.5            # 133 MHz

# FBGA package assumption (die pad -> ball): R ohm, L H, C F. Nominal 1.5 nH / 0.6 pF for a 0.8 mm pitch 8 x 8 mm
# two-layer-substrate TFBGA (wire bond, short substrate trace); the sweep brackets it.
PKG = {
    'bga_L1.0': (0.30, 1.0e-9, 0.60e-12),
    'bga_L1.5': (0.30, 1.5e-9, 0.60e-12),     # nominal
    'bga_L2.0': (0.30, 2.0e-9, 0.60e-12),
    'bga_L3.0': (0.30, 3.0e-9, 0.60e-12),
    'bga_C0.4': (0.30, 1.5e-9, 0.40e-12),
    'bga_C1.0': (0.30, 1.5e-9, 1.00e-12),
    'tsop': None,                              # TSOP-II per-pin values from the IBIS [Pin] table (reference only)
}
NOMINAL = 'bga_L1.5'
NETS = ['D%d' % i for i in range(16)]


def load_parts(B, I, pkgkey):
    M = json.load(open(MODEL))
    U1, U3 = I.Ibis(U1_IBS), I.Ibis(U3_IBS)
    tsop_by_sig = {v[0].upper(): v for v in U3.pins.values()}
    for net in NETS:
        pads = [p for p in M['pads'] if p['net'] == net]
        u1 = [p for p in pads if p['ref'] == 'U1']
        u3 = [p for p in pads if p['ref'] == 'U3']
        assert len(u1) == 1 and len(u3) == 1, net
        U1.pins[u1[0]['pad']] = (net, U1_MODEL, None, None, None)          # -> [Define Package Model] diagonal
        assert u1[0]['pad'] in U1.pkg_model, ('no package model for ball', u1[0]['pad'])
        sig = 'DQ' + net[1:]
        t = tsop_by_sig[sig]
        if PKG[pkgkey] is None:
            U3.pins[u3[0]['pad']] = (sig, 'DQ', t[2], t[3], t[4])
        else:
            R, L, C = PKG[pkgkey]
            U3.pins[u3[0]['pad']] = (sig, 'DQ', R, L, C)
    return M, U1, U3


def budget(t, v, rail, D):
    """DS181 Table 4 usage (1.0 = the limit) and the worst (kind, peak beyond rail/GND, ns beyond 0.20 V)."""
    rr, det = 0.0, None
    for w in D.windows(t, v, rail):
        for kind, peak, dur, tab in (('over', w['peak_over'], w['t_over_ns'], D.OVER),
                                     ('under', w['peak_under'], w['t_under_ns'], D.UNDER)):
            if peak <= 0.2:
                continue
            lim = D.allowed(tab, peak)
            r = (dur / UI_NS * 100) / lim if lim > 0 else 1e9
            if r > rr:
                rr, det = r, (kind, round(peak, 4), round(dur, 4), round(lim, 3))
    return rr, det


def run_case(task):
    net, scen, corner, stack, pkgkey = task
    import bus_sim as B
    import ibis2spice as I
    import ds181_check as D
    B.STACK = stack
    B.MODEL = MODEL
    M, U1, U3 = load_parts(B, I, pkgkey)
    base = dict(net=net, scenario=scen, corner=corner, stack=stack, pkg=pkgkey)
    try:
        tt, vr, vd, vrp, vcc, rm, dm, rep = B.simulate(M, net, scen, corner, U1, U3)
    except Exception as e:
        return dict(base, error=str(e)[:600])
    rail = B.VRAIL[corner]
    m = B.measure(tt, vr, rail)
    out = dict(base, rail=rail, driver_model=dm.name, receiver_model=rm.name,
               u1_ball=rep['u1_pin'], u3_ball=rep['u3_pin'], len_mm=round(rep['len_mm'], 2),
               flight_ps=round(rep['delay_ps']), vias=rep['vias'], connected=rep['connected'],
               t_end_ns=float(tt[-1] * 1e9), t10_90_ns=m['t10_90_ns'], ringback_into_band=m['ringback_into_band'],
               die_vmin=float(vr.min()), die_vmax=float(vr.max()), ball_vmin=float(vrp.min()), ball_vmax=float(vrp.max()))
    if scen == 'read':
        out['die_budget'], out['die_detail'] = budget(tt, vr, rail, D)
        out['ball_budget'], out['ball_detail'] = budget(tt, vrp, rail, D)
    else:
        out['write_pass'] = bool(min(vr.min(), vrp.min()) >= -1.0 and max(vr.max(), vrp.max()) <= 4.6)
    if pkgkey in (NOMINAL, 'tsop') and stack == 'fab':
        np.savez_compressed(os.path.join(SI, 'wave', '%s_%s_%s_%s.npz' % (net, scen, corner, pkgkey)),
                            t=tt, rx_die=vr, tx_die=vd, rx_pin=vrp)
    return out


def tasks_for(which):
    T = []
    C = ('typ', 'max')
    if which in ('main', 'all'):
        T += [(n, 'read', c, 'fab', NOMINAL) for c in C for n in NETS]
        T += [(n, 'read', c, 'fab', 'tsop') for c in C for n in NETS]
    if which in ('sweep', 'all'):
        T += [(n, 'read', c, 'fab', k) for k in PKG if k not in (NOMINAL, 'tsop') for c in C for n in NETS]
    if which in ('write', 'all'):
        T += [(n, 'write', c, 'fab', k) for k in (NOMINAL, 'bga_L1.0', 'tsop') for c in C for n in NETS]
    if which in ('stack', 'all'):
        T += [(n, 'read', c, 'pcbdoc', NOMINAL) for c in C for n in NETS]
    return T


def main():
    import multiprocessing as mp
    a = sys.argv[1:]
    which = a[a.index('--set') + 1] if '--set' in a else 'main'
    workers = int(a[a.index('--workers') + 1]) if '--workers' in a else 8
    only = a[a.index('--nets') + 1].split(',') if '--nets' in a else None
    T = tasks_for(which)
    if only:
        T = [t for t in T if t[0] in only]
    dst = os.path.join(SI, 'results', 'results_%s.json' % which)
    out = []
    with mp.Pool(workers, maxtasksperchild=1) as pool:
        for r in pool.imap_unordered(run_case, T):
            out.append(r)
            print(json.dumps(r), flush=True)
    out.sort(key=lambda r: (r['scenario'], r['stack'], r['pkg'], r['corner'], int(r['net'][1:])))
    json.dump(out, open(dst, 'w'), indent=1)
    print('done %d cases, %d errors -> %s' % (len(out), sum('error' in r for r in out), dst))


if __name__ == '__main__':
    os.makedirs(os.path.join(SI, 'wave'), exist_ok=True)
    os.makedirs(os.path.join(SI, 'results'), exist_ok=True)
    main()

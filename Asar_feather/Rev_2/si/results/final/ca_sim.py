"""ca_sim.py -- WRITE-direction SI (U1 drives, U3 receives) of the command/address nets the north pass re-routed
(A0, A1, A2, A3, A4, BS1, LDQM, RAS#, WE#), model_base vs r3_final/model_placed, typ / max, U3 FBGA 1.0 / 1.5 / 3.0 nH.

Engine: si/spice/bus_sim.py simulate()/measure(), NOT edited (same as placed_sim.py). U1: LVCMOS33_S_8_HR (XDC: DRIVE 8
SLEW SLOW on every SDRAM address/control port), package from the U1 IBIS [Define Package Model] diagonal. U3: the
AS4C32M16SB IBIS pin model (Input; DQML uses the DQ selector -> DQ_100% as a receiver) with the FBGA package of
asar_sim.PKG in place of the TSOP values. Limits: AS4C32M16SB absolute maximum 4.6 V / -1.0 V at the U3 ball and die;
no ringback into the 0.8-2.0 V band at the U3 die; overshoot above the rail is reported.

    python ca_sim.py [--workers 4]  -> ca_results.json, ca_table.md
"""
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SI = os.path.dirname(os.path.dirname(HERE))
REV = os.path.dirname(SI)
sys.path.insert(0, os.path.join(SI, 'spice'))
SR = os.path.join(REV, 'tools', 'route', 'series_r')
MODELS = {'final': os.path.join(SR, 'r3_final', 'model_placed.json'), 'base': os.path.join(SR, 'model_base.json')}
NETS = ['A0', 'A1', 'A2', 'A3', 'A4', 'BS1', 'LDQM', 'RAS#', 'WE#']
U3SIG = {'BS1': 'BA1', 'LDQM': 'DQML', 'RAS#': 'RASB', 'WE#': 'WEB'}
PKGS = ('bga_L1.0', 'bga_L1.5', 'bga_L3.0')


def run_case(task):
    net, model, corner, pkgkey = task['net'], task['model'], task['corner'], task['pkg']
    import asar_sim as A
    import bus_sim as B
    import ibis2spice as I
    B.STACK = 'fab'
    os.environ['ZULU_RSER'] = '0'
    key = dict(task)
    M = json.load(open(MODELS[model]))
    U1, U3 = I.Ibis(A.U1_IBS), I.Ibis(A.U3_IBS)
    u1 = [p for p in M['pads'] if p['net'] == net and p['ref'] == 'U1']
    u3 = [p for p in M['pads'] if p['net'] == net and p['ref'] == 'U3']
    assert len(u1) == 1 and len(u3) == 1, net
    U1.pins[u1[0]['pad']] = (net, A.U1_MODEL, None, None, None)
    sig = U3SIG.get(net, net)
    sel = [v for v in U3.pins.values() if v[0].upper() == sig][0]
    R, L, C = A.PKG[pkgkey]
    U3.pins[u3[0]['pad']] = (sig, sel[1], R, L, C)
    try:
        tt, vr, vd, vrp, vcc, rm, dm, rep = B.simulate(M, net, 'write', corner, U1, U3)
    except Exception as e:
        return dict(key, error=str(e)[:800])
    rail = B.VRAIL[corner]
    md, mb = B.measure(tt, vr, rail), B.measure(tt, vrp, rail)
    key.update(rail=rail, driver_model=dm.name, receiver_model=rm.name, u1_ball=rep['u1_pin'], u3_ball=rep['u3_pin'],
               len_mm=round(rep['len_mm'], 3), flight_ps=round(float(rep['delay_ps']), 1), vias=rep['vias'],
               connected=rep['connected'], die_vmin=float(vr.min()), die_vmax=float(vr.max()), ball_vmin=float(vrp.min()),
               ball_vmax=float(vrp.max()), die_ringback=md['ringback_into_band'], ball_ringback=mb['ringback_into_band'],
               die_t10_90_ns=md['t10_90_ns'], overshoot=float(max(vr.max(), vrp.max()) - rail))
    key['pass'] = bool(min(vr.min(), vrp.min()) >= -1.0 and max(vr.max(), vrp.max()) <= 4.6 and
                       md['ringback_into_band'] <= 0 and rep['connected'])
    return key


def main():
    import multiprocessing as mp
    a = sys.argv[1:]
    workers = int(a[a.index('--workers') + 1]) if '--workers' in a else 4
    T = [dict(net=n, model=m, corner=c, pkg=k) for m in ('base', 'final') for k in PKGS for c in ('typ', 'max')
         for n in NETS]
    out = []
    with mp.Pool(workers, maxtasksperchild=1) as pool:
        for r in pool.imap_unordered(run_case, T):
            out.append(r)
            print(json.dumps({k: v for k, v in r.items()}), flush=True)
    out.sort(key=lambda r: (r['net'], r['model'], r['pkg'], r['corner']))
    json.dump(out, open(os.path.join(HERE, 'ca_results.json'), 'w'), indent=1)
    P = {(r['net'], r['model'], r['pkg'], r['corner']): r for r in out if 'error' not in r}
    w = ['### Command/address WRITE (U1 DRIVE 8 SLOW -> U3), base vs r3_final, limits 4.6 / -1.0 V, no die ringback into 0.8-2.0 V',
         '', '| Net | U1-U3 | length mm base / final | vias base / final | U3 ball Vmin / Vmax max, 1.5 nH base -> final | '
         'U3 die Vmin / Vmax max, 1.5 nH base -> final | worst of 3 pkgs x 2 corners final (ball+die) | die ringback final | '
         'die 10-90 max ns base / final | verdict |', '|---|---|---|---|---|---|---|---|---|---|']
    for n in NETS:
        b, f = P[(n, 'base', 'bga_L1.5', 'max')], P[(n, 'final', 'bga_L1.5', 'max')]
        rs = [P[(n, 'final', k, c)] for k in PKGS for c in ('typ', 'max')]
        vmn = min(min(r['ball_vmin'], r['die_vmin']) for r in rs)
        vmx = max(max(r['ball_vmax'], r['die_vmax']) for r in rs)
        ok = all(r['pass'] for r in rs)
        w.append('| %s | %s-%s | %.2f / %.2f | %d / %d | %.2f / %.2f -> %.2f / %.2f | %.2f / %.2f -> %.2f / %.2f | %.2f / %.2f | '
                 '%.2f | %.2f / %.2f | %s |' % (
                     n, f['u1_ball'], f['u3_ball'], b['len_mm'], f['len_mm'], b['vias'], f['vias'], b['ball_vmin'],
                     b['ball_vmax'], f['ball_vmin'], f['ball_vmax'], b['die_vmin'], b['die_vmax'], f['die_vmin'],
                     f['die_vmax'], vmn, vmx, max(r['die_ringback'] for r in rs), b['die_t10_90_ns'], f['die_t10_90_ns'],
                     'PASS' if ok else 'FAIL'))
    open(os.path.join(HERE, 'ca_table.md'), 'w', newline='\n').write('\n'.join(w) + '\n')
    print('\n'.join(w))
    print('done %d cases, %d errors' % (len(out), sum('error' in r for r in out)))


if __name__ == '__main__':
    main()

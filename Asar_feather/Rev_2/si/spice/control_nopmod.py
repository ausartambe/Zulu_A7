"""Control: the copied engine + asar_sim.budget on the no-PMOD Rev_2 board (pre-series-R model, TSOP U3, R = 0) must
reproduce Zulu_A7_no_pmod/Rev_2/si/series_r/r0_pernet.json (die/ball Vmin and DS181 budget)."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
NP = os.path.join(HERE, '..', '..', '..', '..', 'Zulu_A7_no_pmod', 'Rev_2')

def run(task):
    net, corner = task
    import bus_sim as B, ibis2spice as I, ds181_check as D, asar_sim as A
    B.STACK = 'fab'
    M = json.load(open(os.path.join(NP, 'tools', 'route', 'model.json')))
    U1 = I.Ibis(os.path.join(NP, 'si', 'vivado', 'zulu_a7_no_pmod_u1.ibs'))
    U3 = I.Ibis(os.path.join(NP, 'si', 'ibis', 'as4c32m16sb', 'Alliance-Memory_AS4C32M16SB-7TCN_Ibis.ibs'))
    tt, vr, vd, vrp, vcc, rm, dm, rep = B.simulate(M, net, 'read', corner, U1, U3)
    rail = B.VRAIL[corner]
    return dict(net=net, corner=corner, die_vmin=float(vr.min()), ball_vmin=float(vrp.min()),
                die_budget=A.budget(tt, vr, rail, D)[0], ball_budget=A.budget(tt, vrp, rail, D)[0])

if __name__ == '__main__':
    import multiprocessing as mp
    ref = {(r['net'], r['corner']): r for r in json.load(open(os.path.join(NP, 'si', 'series_r', 'r0_pernet.json')))}
    with mp.Pool(4, maxtasksperchild=1) as p:
        for r in p.imap_unordered(run, [('D3', 'typ'), ('D0', 'max'), ('D1', 'typ'), ('D10', 'max')]):
            q = ref[(r['net'], r['corner'])]
            print('%-4s %-3s die_vmin %.4f/%.4f ball_vmin %.4f/%.4f die_budget %.4f/%.4f ball_budget %.4g/%.4g' % (
                r['net'], r['corner'], r['die_vmin'], q['die_vmin'], r['ball_vmin'], q['ball_vmin'],
                r['die_budget'], q['die_budget'], r['ball_budget'], q['ball_budget']))

"""route_try.py -- planner C scratch: can FT-RXTX-LED reach a new LD6-K with the board's own A* router?
Read-only on the project.  python -B route_try.py x y rot [kinds]   (LD6 origin / rot; kinds = comma list of via kinds)
"""
import json, math, sys, os
sys.dont_write_bytecode = True
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
T = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_3/tools'
sys.path.insert(0, T); sys.path.insert(0, T + '/route/rev3/ld6/harness')
import ld6lib as L
import router as R
import route_conn as C


def model_for(ld6, r136=None, extra_remove=()):
    M = json.load(open(L.CURRENT))
    bp = {(p['ref'], p['pad']): p for p in M['pads']}
    moved = {}
    for ref, pl in (('LD6', ld6), ('R136', r136)):
        if pl is None:
            continue
        for q in L.place_pads(bp, ref, pl[0], pl[1], pl[2], pl[3] if len(pl) > 3 else 'TOP'):
            moved[(q['ref'], q['pad'])] = q
    M['pads'] = [moved.get((p['ref'], p['pad']), p) for p in M['pads']]
    ot, ov = set(L.old_track_keys()), set(L.old_via_keys())
    M['tracks'] = [t for t in M['tracks'] if L.tk(t) not in ot]
    for v in M['vias']:
        v['span'] = L.span(v)
    M['vias'] = [v for v in M['vias'] if L.vk(v) not in ov]
    return M


def main():
    x, y, rot = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3])
    kinds = sys.argv[4].split(',') if len(sys.argv) > 4 else None
    if kinds:
        for k in list(R.VIAS):
            if k not in kinds:
                del R.VIAS[k]
    if os.environ.get("VC"):
        for k in R.VIA_COST: R.VIA_COST[k] = R.VIA_COST[k] * float(os.environ["VC"])
    M = model_for((x, y, rot))
    if len(sys.argv) > 5:
        R.MARGIN = float(sys.argv[5])
    B = R.Board(M)
    Rt = R.Router(B, 3000000)
    isl = C.islands(M)['FT-RXTX-LED']
    print('islands', [(len(i['pads']), len(i['tracks']), len(i['vias'])) for i in isl])
    src = [i for i in isl if any(M['pads'][p]['ref'] == 'U2' for p in i['pads'])][0]
    dst = [i for i in isl if any(M['pads'][p]['ref'] == 'LD6' for p in i['pads'])][0]
    win = R.window(B, [R.bbox(M, src), R.bbox(M, dst)], float(os.environ.get("WM", "6.0")))
    r = Rt.route('FT-RXTX-LED', R.island_mask(B, M, src, win), R.island_mask(B, M, dst, win), win)
    if not r:
        print('NO PATH', Rt.why, getattr(Rt, 'pops', None))
        return
    path, ev = r
    Rt.commit('FT-RXTX-LED', path, ev)
    L_ = 0
    for t in Rt.out_t:
        L_ += math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])
        print('  T %-10s w%.4f (%.4f, %.4f)-(%.4f, %.4f)' % (t['layer'], t['w'], t['x1'], t['y1'], t['x2'], t['y2']))
    for v in Rt.out_v:
        print('  V (%.4f, %.4f) %.2f/%.2f %s-%s' % (v['x'], v['y'], v['size'], v['hole'], v['from'], v['to']))
    print('tracks %d len %.3f, vias %d' % (len(Rt.out_t), L_, len(Rt.out_v)))
    json.dump({'tracks': Rt.out_t, 'vias': Rt.out_v}, open('work/route_try_%s_%s_%s.json' % (x, y, int(rot)), 'w'), indent=0)


if __name__ == '__main__':
    main()

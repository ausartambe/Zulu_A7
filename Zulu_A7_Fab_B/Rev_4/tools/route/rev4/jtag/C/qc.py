"""quick check of a twin plan on a base_moved (planner C helper; read-only on the project).
python -B qc.py <base_moved.json> <plan.json> [--quiet]
DRC new vs CURRENT (judge rules, JP 1.524 every layer), hole-hole (TH holes net-blind, as the gate), through via over
SMD pad, dead copper (prune_stubs.analyse), opens (route_conn), new-copper margin to other nets (per-layer JP land)."""
import json, math, os, sys
from collections import Counter
sys.dont_write_bytecode = True
H = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_4/tools/route/rev4/jtag/harness'
sys.path.insert(0, H)
import jtaglib as L
sys.path.insert(1, L.TOOLS)
import judge as J
import route_conn as C
import router as R
import prune_stubs as PS
import compose_plan as CP

def load(bn, plan):
    Bn, _ = L.strip_ko(json.load(open(bn)))
    P = json.load(open(plan)) if isinstance(plan, str) else plan
    for k in ('remove', 'remove_vias', 'tracks', 'vias'):
        P.setdefault(k, [])
    Res = CP.apply(Bn, P)
    for v in Res['vias']:
        v['span'] = L.span(v)
    return Bn, P, Res

_cur = {}
def current():
    if not _cur:
        Bc = json.load(open(L.CURRENT))
        for v in Bc['vias']:
            v['span'] = L.span(v)
        _cur['M'] = Bc
        _cur['drc'] = J.drc(Bc)
    return _cur['M'], _cur['drc']

def check(bn, plan, quiet=False):
    Bc, dc = current()
    Bn, P, Res = load(bn, plan)
    out = {}
    # emit match of removals
    kt, kv, probs = J.emit_match(Bn, P)
    out['emit'] = probs
    dr = J.drc(Res)
    out['drc_new'] = sorted(s for k, s in dr.items() if k not in dc)
    # hole-hole: subjects = new vias + JP TH holes
    add_v = [v for v in Res['vias'] if Counter()]  # placeholder
    nk = Counter(L.vk(v) for v in Res['vias']) - Counter(L.vk(v) for v in Bc['vias'])
    subj = [('v', v) for v in Res['vias'] if nk[L.vk(v)] > 0] + [('p', p) for p in Res['pads'] if p['ref'] in L.TH_MOVERS]
    holes = [('v', v) for v in Res['vias']] + [('p', p) for p in Res['pads'] if p['drill'] > 0]
    hh = []
    for ks, s in subj:
        hs = s['hole'] if ks == 'v' else s['drill']
        ss = set(s['span']) if ks == 'v' else set(L.STACK)
        for kh, o in holes:
            if o is s or abs(o['x'] - s['x']) > 2.5 or abs(o['y'] - s['y']) > 2.5:
                continue
            if ks == 'v' and kh == 'v' and abs(o['x'] - s['x']) < 1e-6 and abs(o['y'] - s['y']) < 1e-6:
                continue
            if kh == 'p' and o['ref'] == 'X1':
                continue
            ho = o['hole'] if kh == 'v' else o['drill']
            so = set(o['span']) if kh == 'v' else set(L.STACK)
            if not ss & so:
                continue
            g = math.hypot(o['x'] - s['x'], o['y'] - s['y']) - ho / 2 - hs / 2
            if g < 0.24 - 1e-4:
                hh.append((round(g, 4), J.desc(ks, s), J.desc(kh, o)))
    out['hole_hole'] = sorted(set(hh))
    # through over SMD
    smd = [p for p in Res['pads'] if not p['drill'] and p['layers']]
    tov = []
    for v in Res['vias']:
        if v['span'] != L.STACK:
            continue
        for p in smd:
            if abs(p['x'] - v['x']) > 2 or abs(p['y'] - v['y']) > 2 or not set(p['layers']) & set(v['span']):
                continue
            r = v['size'] / 2
            d = (math.hypot(v['x'] - p['x'], v['y'] - p['y']) - min(p['w'], p['h']) / 2) if C.pad_round(p) else \
                math.hypot(max(abs(v['x'] - p['x']) - p['w'] / 2, 0), max(abs(v['y'] - p['y']) - p['h'] / 2, 0))
            if r - d > -0.001:
                tov.append((round(r - d, 4), J.desc('v', v), '%s-%s' % (p['ref'], p['pad'])))
    out['through_over_smd'] = [x for x in tov if x[0] > 1e-6]
    out['through_tangent'] = [x for x in tov if x[0] <= 1e-6]
    dt, dv, _, _ = PS.analyse(Res)
    out['dead'] = [J.desc('t', t) for t in dt] + [J.desc('v', v) for v in dv]
    oc = C.open_count(C.islands(Res))
    out['open'] = {k: v for k, v in oc.items() if v}
    # margins of new copper (per-layer JP land) to other nets
    add_t = [t for t in P['tracks']]
    add_vv = [dict(v, span=L.span(v)) for v in P['vias']]
    objs = [('p', p) for p in Res['pads']] + [('t', t) for t in Res['tracks']] + [('v', v) for v in Res['vias']]
    def lays(k, o):
        return set(J.pad_layers(o)) if k == 'p' else ({o['layer']} if k == 't' else set(o['span']))
    mins = []
    for ka, x in [('t', t) for t in add_t] + [('v', v) for v in add_vv]:
        bx = J.bbox(ka, x)
        best = (9, '')
        for kb, y in objs:
            if (y.get('net') or '') == x['net']:
                continue
            sh = lays(ka, x) & lays(kb, y)
            if not sh:
                continue
            by = J.bbox(kb, y)
            if by[0] > bx[2] + 0.6 or bx[0] > by[2] + 0.6 or by[1] > bx[3] + 0.6 or bx[1] > by[3] + 0.6:
                continue
            for l in sh:
                yy = L.pad_on_layer(y, l) if kb == 'p' else y
                g = J.gap(ka, x, kb, yy)
                if g < best[0]:
                    best = (round(g, 4), '%s on %s' % (J.desc(kb, yy), l))
        mins.append((best[0], J.desc(ka, x), best[1]))
    mins.sort()
    out['margin_new'] = mins[:12]
    out['counts'] = {'removed_t': len(P['remove']), 'removed_v': len(P['remove_vias']), 'added_t': len(P['tracks']), 'added_v': len(P['vias'])}
    def vt(M):
        c = Counter(L.vtype(v) or 'other' for v in M['vias'])
        return dict(c)
    out['vias'] = {'current': vt(Bc), 'result': vt(Res)}
    if not quiet:
        for k in ('emit', 'drc_new', 'hole_hole', 'through_over_smd', 'through_tangent', 'dead'):
            print('%s: %d' % (k, len(out[k])))
            for s in out[k][:40]:
                print('   ', s)
        print('open:', out['open'], sum(out['open'].values()))
        print('margin_new (lowest):')
        for s in out['margin_new']:
            print('   ', s)
        print('counts', out['counts'])
        cv, rv = out['vias']['current'], out['vias']['result']
        print('vias', {k: (cv.get(k, 0), rv.get(k, 0)) for k in sorted(set(cv) | set(rv))})
    return out, Res

if __name__ == '__main__':
    check(sys.argv[1], sys.argv[2])

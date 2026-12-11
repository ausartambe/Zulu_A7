"""Planner A: compose the twin plan (emit format, "moves": []) on A/place/base_moved.json from the rip list, router
output(s) and hand copper, then prune dead copper to a fixpoint (prune_stubs.analyse) and fold it into the plan.

    python -B tools/route/rev4/jtag/A/build_plan.py <out_plan.json> <rip.json> [route1.json ...] [--hand hand.json]

rip.json:   prep.py output (remove / remove_vias against base_moved, tracks, vias).
route*.json: router.py output (tracks, vias with from / to) or any plan-like {tracks, vias, remove, remove_vias}
            (remove / remove_vias of a later file are applied too: a hand fix may take back router copper).
Prints the counts, the open connections of the result and the dead copper pruned."""
import json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_4/tools'
sys.path.insert(0, TOOLS)
import route_conn as C  # noqa: E402
import prune_stubs as PS  # noqa: E402

STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']


def span(v):
    return list(v['span']) if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def tk(t):
    a = (round(t['x1'], 4), round(t['y1'], 4))
    b = (round(t['x2'], 4), round(t['y2'], 4))
    return (t['net'], t['layer'], round(t['w'], 4), tuple(sorted((a, b))))


def vk(v):
    s = span(v)
    return (v['net'], round(v['x'], 4), round(v['y'], 4), round(v['size'], 4), round(v['hole'], 4), s[0], s[-1])


def ct(t):
    return {'net': t['net'], 'layer': t['layer'], 'w': round(t['w'], 4), 'x1': round(t['x1'], 4), 'y1': round(t['y1'], 4),
            'x2': round(t['x2'], 4), 'y2': round(t['y2'], 4)}


def cv_new(v):
    s = span(v)
    return {'net': v['net'], 'x': round(v['x'], 4), 'y': round(v['y'], 4), 'size': round(v['size'], 4),
            'hole': round(v['hole'], 4), 'from': s[0], 'to': s[-1]}


def cv_rm(v):
    return {'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'], 'span': span(v)}


def main():
    args = [a for a in sys.argv[1:]]
    out = args.pop(0)
    files = args
    BM = json.load(open(os.path.join(HERE, 'place', 'base_moved.json')))
    # base kept as LISTS: the board has 23 duplicate tracks, and a duplicated pair masks its own dead ends (each copy's
    # end lies on the other's), so collapsing duplicates would prune copper the change never touched.  A removal key
    # takes every copy, as compose_plan.apply (the gate's apply) does.
    base_t = {}
    for t in BM['tracks']:
        base_t.setdefault(tk(t), t)
    base_v = {}
    for v in BM['vias']:
        base_v.setdefault(vk(v), v)
    rm_t, rm_v = {}, {}
    new_t, new_v = {}, {}
    comment = []
    for f in files:
        P = json.load(open(f))
        comment.append(os.path.basename(f))
        for t in P.get('remove', []):
            k = tk(t)
            if k in new_t:
                del new_t[k]
            elif k in base_t:
                rm_t[k] = base_t[k]
            else:
                raise SystemExit('remove: no such track %s (%s)' % (k, f))
        for v in P.get('remove_vias', []):
            k = vk(v)
            if k in new_v:
                del new_v[k]
            elif k in base_v:
                rm_v[k] = base_v[k]
            else:
                raise SystemExit('remove_vias: no such via %s (%s)' % (k, f))
        for t in P.get('tracks', []):
            if abs(t['x1'] - t['x2']) < 1e-6 and abs(t['y1'] - t['y2']) < 1e-6:
                continue
            new_t[tk(t)] = ct(t)
        for v in P.get('vias', []):
            new_v[vk(v)] = cv_new(v)

    def result():
        tracks = [t for t in BM['tracks'] if tk(t) not in rm_t] + list(new_t.values())
        vias = [dict(v, span=span(v)) for v in BM['vias'] if vk(v) not in rm_v] + \
               [dict(v, span=span(v)) for v in new_v.values()]
        return dict(BM, tracks=tracks, vias=vias)
    # prune to a fixpoint
    while True:
        R = result()
        dt, dv, nt, nv = PS.analyse(R)
        trims = [t for t in nt if t.get('trimmed')]
        if not dt and not dv:
            break
        for t in dt:
            k = tk(t)
            if t.get('trimmed'):
                continue
            if k in new_t:
                del new_t[k]
                print('  pruned new   t %-10s %-12s (%.4f,%.4f)-(%.4f,%.4f)' % (t['net'], t['layer'], t['x1'], t['y1'], t['x2'], t['y2']))
            elif k in base_t:
                rm_t[k] = base_t[k]
                print('  pruned base  t %-10s %-12s (%.4f,%.4f)-(%.4f,%.4f) w%.4f' % (t['net'], t['layer'], t['x1'], t['y1'], t['x2'], t['y2'], t['w']))
        for t in trims:                       # a trimmed track: the original goes, the trim is new copper
            new_t[tk(t)] = ct(t)
            print('  trim         t %-10s %-12s now (%.4f,%.4f)-(%.4f,%.4f)' % (t['net'], t['layer'], t['x1'], t['y1'], t['x2'], t['y2']))
        for v in dv:
            k = vk(v)
            if k in new_v:
                del new_v[k]
                print('  pruned new   v %-10s (%.4f,%.4f) %s-%s' % (v['net'], v['x'], v['y'], span(v)[0], span(v)[-1]))
            elif k in base_v:
                rm_v[k] = base_v[k]
                print('  pruned base  v %-10s (%.4f,%.4f) %s-%s' % (v['net'], v['x'], v['y'], span(v)[0], span(v)[-1]))
    # a removed base track that is re-added identically cancels out
    for k in list(new_t):
        if k in rm_t:
            del rm_t[k]
            del new_t[k]
    for k in list(new_v):
        if k in rm_v:
            del rm_v[k]
            del new_v[k]
    plan = {'_comment': 'Fab B Rev 4 JTAG row, planner A: ' + ' + '.join(comment), 'moves': [],
            'remove': [ct(t) for t in rm_t.values()], 'remove_vias': [cv_rm(v) for v in rm_v.values()],
            'tracks': sorted(new_t.values(), key=lambda t: (t['net'], t['layer'], t['x1'], t['y1'])),
            'vias': sorted(new_v.values(), key=lambda v: (v['net'], v['x'], v['y'], v['from']))}
    # remove entries must carry the base object's exact numbers
    for t in plan['remove']:
        assert tk(t) in base_t
    json.dump(plan, open(out, 'w', newline='\n'), indent=1)
    R = result()
    oc = C.open_count(C.islands(R))
    nets = sorted({o['net'] for o in plan['remove'] + plan['remove_vias'] + plan['tracks'] + plan['vias']})
    print('plan: remove %d tracks + %d vias, add %d tracks + %d vias on %d nets %s' % (
        len(plan['remove']), len(plan['remove_vias']), len(plan['tracks']), len(plan['vias']), len(nets), nets))
    print('open after plan: %d %s' % (sum(oc.values()), dict(oc)))
    json.dump(R, open(out.replace('.json', '_result.json'), 'w'))


if __name__ == '__main__':
    main()

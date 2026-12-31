"""plan_rev5.py -- helpers between place_rev5.py, harness/router5.py and gate_rev5.py.  Writes only the --out paths.

  python -B plan_rev5.py rip <place_dir> --nets PMOD-1,PMOD-2 [--box x0,y0,x1,y1] [--prune] --out <dir>
      base_moved minus rip_min.json minus all copper of --nets (with --box: only tracks with both ends in the box and vias in
      it) minus, with --prune, every track / via that is dead afterwards.  Writes <dir>/model.json (router input) and
      <dir>/rip.json ({"remove", "remove_vias"}).
  python -B plan_rev5.py merge <rip.json> [router_out.json ...] [--pin-ack JA3,...] --out <plan.json>
      plan for gate_rev5.py: removals + the routed copper; copper removed and added unchanged is dropped from both lists.
  python -B plan_rev5.py prune <spec.json> <plan.json> --out <plan.json>
      takes tracks / vias that are dead in the composed board out of the plan (or adds them to its removals) and trims
      tracks that run past their last joint."""
import argparse
import json
import os
import sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'harness'))
import r5lib as L  # noqa: E402
import prune_stubs as PS  # noqa: E402
JL = L.JL


def rip(a):
    B = json.load(open(a.files[0] + '/base_moved.json'))
    R = json.load(open(a.files[0] + '/rip_min.json'))
    kt, kv = {JL.tk(t) for t in R['remove']}, {JL.vk(v) for v in R['remove_vias']}
    nets = set(x for x in a.nets.split(',') if x)
    bad = nets - {t['net'] for t in B['tracks']} - {p['net'] for p in B['pads']}
    if bad:
        raise SystemExit('unknown nets %s' % sorted(bad))
    bx = [float(v) for v in a.box.split(',')] if a.box else None
    inb = lambda x, y: bx is None or (bx[0] <= x <= bx[2] and bx[1] <= y <= bx[3])  # noqa: E731
    rt = [t for t in B['tracks'] if JL.tk(t) in kt or (t['net'] in nets and inb(t['x1'], t['y1']) and inb(t['x2'], t['y2']))]
    rv = [v for v in B['vias'] if JL.vk(v) in kv or (v['net'] in nets and inb(v['x'], v['y']))]

    def model():
        it, iv = {id(t) for t in rt}, {id(v) for v in rv}
        return dict(B, tracks=[t for t in B['tracks'] if id(t) not in it], vias=[v for v in B['vias'] if id(v) not in iv])
    M = model()
    n = 0
    while a.prune:
        dt, dv, nt, _ = PS.analyse(M)
        ends = {(t['net'], t['layer'], q) for t in nt if t.get('trimmed') for q in ((t['x1'], t['y1']), (t['x2'], t['y2']))}
        dt = [t for t in dt if not ends & {(t['net'], t['layer'], (t['x1'], t['y1'])), (t['net'], t['layer'], (t['x2'], t['y2']))}]   # trimmed later
        if not dt and not dv:
            break
        n += len(dt) + len(dv)
        rt += dt
        rv += dv
        M = model()
    os.makedirs(a.out, exist_ok=True)
    json.dump(M, open(a.out + '/model.json', 'w', newline='\n'))
    json.dump({'remove': rt, 'remove_vias': rv}, open(a.out + '/rip.json', 'w', newline='\n'), indent=0)
    print('ripped %d tracks + %d vias (%d of them dead stubs) -> %s' % (len(rt), len(rv), n, a.out))


def merge(a):
    R = json.load(open(a.files[0]))
    P = {'moves': [], 'remove': list(R['remove']), 'remove_vias': list(R['remove_vias']), 'tracks': [], 'vias': []}
    for f in a.files[1:]:
        q = json.load(open(f))
        P['tracks'] += q['tracks']
        P['vias'] += [dict({k: v[k] for k in ('net', 'x', 'y', 'size', 'hole')}, **{'from': JL.span(v)[0], 'to': JL.span(v)[-1]}) for v in q['vias']]
        if q.get('remove'):
            print('note: %s carries its own "remove" list (%d), not merged' % (f, len(q['remove'])))
    BASE = L.load_base()
    for add, rem, key in (('tracks', 'remove', JL.tk), ('vias', 'remove_vias', lambda v: JL.vk(dict(v, span=JL.span(v))))):
        seen, u = set(), []
        for o in P[add]:
            if key(o) not in seen and (add == 'vias' or JL.tlen(o) > 1e-6):
                seen.add(key(o))
                u.append(o)
        have = {key(o) for o in BASE[add]} - {key(o) for o in P[rem]}
        u = [o for o in u if key(o) not in have]              # e.g. a via the router re-used that is still on the board
        both = {key(o) for o in u} & {key(o) for o in P[rem]}
        P[add] = [o for o in u if key(o) not in both]
        P[rem] = [o for o in P[rem] if key(o) not in both]
    if a.pin_ack:
        P['pin_ack'] = a.pin_ack.split(',')
    json.dump(P, open(a.out, 'w', newline='\n'), indent=0)
    print('plan: remove %d + %d, add %d + %d -> %s' % (len(P['remove']), len(P['remove_vias']), len(P['tracks']), len(P['vias']), a.out))


def prune(a):
    B = L.build(json.load(open(a.files[0])))['base_moved']
    P = json.load(open(a.files[1]))
    kt, kv = {JL.tk(t) for t in P['remove']}, {JL.vk(v) for v in P['remove_vias']}
    M = dict(B, tracks=[t for t in B['tracks'] if JL.tk(t) not in kt] + P['tracks'],
             vias=[v for v in B['vias'] if JL.vk(v) not in kv] + [dict(v, span=JL.span(v)) for v in P['vias']])
    dt, dv, nt, nv = PS.analyse(M)                # nt / nv = the live board, over-long ends trimmed to their last joint
    n = len(dt) + len(dv) + sum(1 for t in nt if t.get('trimmed'))
    bt, bv = {JL.tk(t): t for t in B['tracks']}, {JL.vk(v): v for v in B['vias']}
    lt, lv = {JL.tk(t): t for t in nt}, {JL.vk(v): v for v in nv}
    P['remove'] = [t for k, t in bt.items() if k not in lt]
    P['remove_vias'] = [v for k, v in bv.items() if k not in lv]
    P['tracks'] = [{q: t[q] for q in ('net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2')} for k, t in lt.items() if k not in bt]
    P['vias'] = [dict({q: v[q] for q in ('net', 'x', 'y', 'size', 'hole')}, **{'from': JL.span(v)[0], 'to': JL.span(v)[-1]})
                 for k, v in lv.items() if k not in bv]
    json.dump(P, open(a.out, 'w', newline='\n'), indent=0)
    print('pruned %d dead items -> %s' % (n, a.out))


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('cmd', choices=['rip', 'merge', 'prune'])
ap.add_argument('files', nargs='+')
ap.add_argument('--nets', default='')
ap.add_argument('--box', default='')
ap.add_argument('--prune', action='store_true')
ap.add_argument('--pin-ack', default='')
ap.add_argument('--out', required=True)
A = ap.parse_args()
{'rip': rip, 'merge': merge, 'prune': prune}[A.cmd](A)

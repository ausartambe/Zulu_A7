"""Parallel rounds of the via-reduction re-route (reroute.py), 2026-11-27.

    python tools/route/gloss/reroute_par.py --model M.json --out-model M2.json --plan-out plan.json
                                            [--workers 12] [--rounds 2] [--min-ratio 3] [--pops 3000000]

Each round routes every candidate net in its own process from the SAME model (reroute.route_one + gloss_net),
then accepts candidates one by one, best gain first, re-checking each against the model as already updated by the
candidates accepted before it (exact clearance, hole-to-hole, edge, connectivity, fewer via sites, length cap).
A candidate that collides with an earlier acceptance is re-routed in the next round from the updated model.
About 2 GB of commit per worker (memory note): keep --workers at or below 16.
"""
import collections
import json
import math
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import reroute as RR  # noqa: E402

_M = None


def _init(model_path, scale):
    global _M
    for k in list(RR.R.VIA_COST):
        RR.R.VIA_COST[k] *= scale
    _M = json.load(open(model_path))
    for v in _M['vias']:
        v['span'] = RR.span(v)


def _work(args):
    net, pops = args
    try:
        res, why = RR.route_one(_M, net, pops)
        if res is None:
            return net, None, None, why
        Mx = dict(_M)
        Mx['tracks'] = [t for t in _M['tracks'] if t['net'] != net] + res
        Mx['vias'] = [v for v in _M['vias'] if v['net'] != net] + [dict(v, span=RR.span(v)) for v in why]
        tracks = RR.gloss_net(Mx, net)
        return net, tracks, why, 'ok'
    except Exception as e:                       # a crash in one net must not stop the round
        return net, None, None, 'error %r' % e


def main():
    argv = sys.argv[1:]

    def opt(name, default):
        return argv[argv.index(name) + 1] if name in argv else default
    model = opt('--model', os.path.join(HERE, 'model_after.json'))
    out_model = opt('--out-model', os.path.join(HERE, 'model_rerouted.json'))
    plan_out = opt('--plan-out', os.path.join(HERE, 'reroute_plan.json'))
    workers = int(opt('--workers', '12'))
    rounds = int(opt('--rounds', '2'))
    scale = float(opt('--via-scale', '6'))
    pops = int(opt('--pops', '3000000'))
    minr = float(opt('--min-ratio', '3'))
    M0 = json.load(open(model))
    M = json.loads(json.dumps(M0))
    for v in M['vias']:
        v['span'] = RR.span(v)
    pads = collections.Counter(p['net'] for p in M['pads'] if p['net'])
    if '--nets' in argv:
        todo = opt('--nets', '').split(',')
    else:
        rows = []
        for n in {v['net'] for v in M['vias']}:
            if pads[n] < 2 or RR.is_power(n, M):
                continue
            rows.append((len(RR.sites(M, n)) / (pads[n] - 1), n))
        rows.sort(reverse=True)
        todo = [n for r, n in rows if r >= minr]
    print('candidates: %d nets' % len(todo), flush=True)
    log = {}
    cur_path = out_model + '.round.json'
    for rnd in range(rounds):
        if not todo:
            break
        json.dump(M, open(cur_path, 'w'))
        with mp.Pool(min(workers, len(todo)), initializer=_init, initargs=(cur_path, scale)) as pool:
            results = pool.map(_work, [(n, pops) for n in todo], chunksize=1)
        cands = []
        for net, tracks, vias, why in results:
            if tracks is None:
                log[net] = ('route failed', why)
                print('r%d %-16s route failed (%s)' % (rnd, net, why), flush=True)
                continue
            old_s = RR.sites(M, net)
            new_s = {(round(v['x'], 3), round(v['y'], 3)) for v in vias}
            cands.append((len(old_s) - len(new_s), net, tracks, vias))
        cands.sort(key=lambda c: -c[0])
        retry = []
        for gain, net, tracks, vias in cands:
            old_t = [t for t in M['tracks'] if t['net'] == net]
            old_s = RR.sites(M, net)
            new_s = {(round(v['x'], 3), round(v['y'], 3)) for v in vias}
            Lo, Ln = RR.tlen(old_t), RR.tlen(tracks)
            base = dict(M)
            base['tracks'] = [t for t in M['tracks'] if t['net'] != net]
            base['vias'] = [v for v in M['vias'] if v['net'] != net]
            Mx = dict(base)
            Mx['tracks'] = base['tracks'] + tracks
            Mx['vias'] = base['vias'] + [dict(v, span=RR.span(v)) for v in vias]
            if len(new_s) >= len(old_s):
                verdict = 'no via gain'
            elif Ln > Lo * 1.05 + 0.5:
                verdict = 'too long'
            else:
                bad = RR.exact_ok(base, tracks, vias)
                opens = RR.C.open_count(RR.C.islands(Mx)).get(net, 0)
                verdict = 'KEEP' if not bad and not opens else ('collide' if bad else 'open %d' % opens)
            print('r%d %-16s sites %2d -> %2d  len %6.2f -> %6.2f  %s' % (rnd, net, len(old_s), len(new_s), Lo, Ln,
                                                                         verdict), flush=True)
            log[net] = (verdict, len(old_s), len(new_s), round(Lo, 2), round(Ln, 2))
            if verdict == 'KEEP':
                M = Mx
            elif verdict == 'collide':
                retry.append(net)
        todo = retry
    json.dump(M, open(out_model, 'w'))
    changed = {n for n, r in log.items() if r[0] == 'KEEP'}
    plan = {'remove': [t for t in M0['tracks'] if t['net'] in changed],
            'remove_vias': [v for v in M0['vias'] if v['net'] in changed],
            'tracks': [t for t in M['tracks'] if t['net'] in changed], 'vias': []}
    for v in M['vias']:
        if v['net'] in changed:
            sv = RR.span(v)
            plan['vias'].append({'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'],
                                 'from': sv[0], 'to': sv[-1]})
    json.dump(plan, open(plan_out, 'w'), indent=0)
    json.dump(log, open(plan_out.replace('.json', '_log.json'), 'w'), indent=0)
    before = sum(len(RR.sites(M0, n)) for n in changed)
    after = sum(len(RR.sites(M, n)) for n in changed)
    print('kept %d nets; via sites on them %d -> %d; plan -> %s' % (len(changed), before, after, plan_out))


if __name__ == '__main__':
    main()

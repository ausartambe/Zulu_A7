"""X3 turn (Asar Feather Rev 2), step 3 of 3: prune the routed plan and write plan.json + model_placed.json.

    python -B finish_x3.py           (after route_x3.py)

  1. tools/plan_prune.py on plan_raw.json against model_rip.json: dead ends of the NEW copper are trimmed;
  2. stub pass on the KEPT board copper of the nets this job touches: a board track that now ends in nothing (an
     antenna left where the rip cut a net) is added to the plan's removals, and so is a board via that joins fewer than
     two layers of its net; repeated until nothing changes; every net's island count must stay the same;
  3. plan.json = rip set + stub removals + pruned additions; model_placed.json = model_parts - removals + additions
     (the model the saved board must match after the Altium apply: compare_saved.py).
"""
import collections
import copy
import json
import math
import os
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, TOOLS)
import route_conn as C  # noqa: E402

STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
EPS = 1e-3
NETS = ('SD-DAT0', 'SD-DAT1', 'SD-DAT2', 'SD-DAT3', 'SD-CMD', 'SD-CLK', 'ANALOG-IO1', 'CHAN-CLK', 'FLASH-D00', 'GND',
        'VCC3V3')
REGION = (36.0, 0.0, 50.8, 22.86)                  # stubs are looked for here only (the rip area and its approaches)


def span(v):
    return v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def k(o):
    return json.dumps(o, sort_keys=True)


def end_free(net, t, end, pads, tracks, vias):
    x, y = (t['x1'], t['y1']) if end == 0 else (t['x2'], t['y2'])
    r = t['w'] / 2
    for p in pads:
        if t['layer'] in (p['layers'] or STACK) and C.pad_point(p, x, y) <= r + EPS:
            return False
    for v in vias:
        if t['layer'] in v['span'] and math.hypot(v['x'] - x, v['y'] - y) <= r + v['size'] / 2 + EPS:
            return False
    for o in tracks:
        if o is t or o['layer'] != t['layer']:
            continue
        if C.seg_dist(o['x1'], o['y1'], o['x2'], o['y2'], x, y) <= r + o['w'] / 2 + EPS:
            return False
    return True


def via_layers(v, pads, tracks, vias, plane):
    on = set()
    for p in pads:
        if C.pad_point(p, v['x'], v['y']) <= v['size'] / 2 + EPS:
            on |= set(p['layers'] or STACK) & set(v['span'])
    for t in tracks:
        if t['layer'] in v['span'] and C.seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], v['x'], v['y']) <= \
                (t['w'] + v['size']) / 2 + EPS:
            on.add(t['layer'])
    for o in vias:
        if o is not v and math.hypot(o['x'] - v['x'], o['y'] - v['y']) <= (o['size'] + v['size']) / 2 + EPS:
            on |= set(o['span']) & set(v['span'])
    if plane and plane in v['span']:
        on.add(plane)
    return on


def inreg(x, y):
    return REGION[0] <= x <= REGION[2] and REGION[1] <= y <= REGION[3]


def main():
    raw = os.path.join(HERE, 'plan_raw.json')
    pruned = os.path.join(HERE, 'work', 'plan_pruned.json')
    # relative paths with cwd = this folder: plan_prune prints its output path, and no absolute path may reach gates.txt
    r = subprocess.run([sys.executable, '-B', os.path.join(TOOLS, 'plan_prune.py'), 'plan_raw.json',
                        'model_rip.json', os.path.join('work', 'plan_pruned.json')], capture_output=True, text=True, cwd=HERE)
    print(r.stdout.strip().replace(chr(92), '/'))
    assert r.returncode == 0, r.stderr
    P = json.load(open(pruned))
    MR = json.load(open(os.path.join(HERE, 'model_rip.json')))
    MP = json.load(open(os.path.join(HERE, 'model_parts.json')))
    plane_of = {net: lay for lay, net in MR['planes'].items()}
    newv = [dict(v, span=span(v)) for v in P['vias']]
    extra_t, extra_v = [], []
    for net in NETS:
        pads = [p for p in MR['pads'] if p['net'] == net]
        bt = [t for t in MR['tracks'] if t['net'] == net]
        bv = [v for v in MR['vias'] if v['net'] == net]
        nt = [t for t in P['tracks'] if t['net'] == net]
        nv = [v for v in newv if v['net'] == net]
        changed = True
        while changed:
            changed = False
            alltr = bt + nt
            allv = bv + nv
            for t in list(bt):
                if not (inreg(t['x1'], t['y1']) or inreg(t['x2'], t['y2'])):
                    continue
                if end_free(net, t, 0, pads, alltr, allv) or end_free(net, t, 1, pads, alltr, allv):
                    bt.remove(t)
                    extra_t.append(t)
                    changed = True
                    break
            if changed:
                continue
            for v in list(bv):
                if not inreg(v['x'], v['y']):
                    continue
                if len(via_layers(v, pads, bt + nt, bv + nv, plane_of.get(net))) < 2:
                    bv.remove(v)
                    extra_v.append(v)
                    changed = True
                    break
    for t in extra_t:
        print('stub removed: %s %s (%.4f,%.4f)-(%.4f,%.4f)' % (t['net'], t['layer'], t['x1'], t['y1'], t['x2'], t['y2']))
    for v in extra_v:
        print('dead via removed: %s (%.4f,%.4f) %s-%s' % (v['net'], v['x'], v['y'], v['span'][0], v['span'][-1]))
    # the stubs come out of model_parts (they are board objects): each must be there exactly once
    bt_count = collections.Counter(k(t) for t in MP['tracks'])
    bv_count = collections.Counter(k(v) for v in MP['vias'])
    for t in extra_t:
        assert bt_count[k(t)] == 1, t
    for v in extra_v:
        assert bv_count[k(v)] == 1, v
    rip = json.load(open(os.path.join(HERE, 'rip.json')))
    plan = {'remove': rip['remove'] + extra_t, 'remove_vias': rip['remove_vias'] + extra_v,
            'tracks': [{kk: t[kk] for kk in ('net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2')} for t in P['tracks']],
            'vias': [{kk: v[kk] for kk in ('net', 'x', 'y', 'size', 'hole', 'from', 'to')} for v in P['vias']]}
    # model_placed = model_parts - removals + additions
    Q = copy.deepcopy(MP)
    rk = collections.Counter(k(t) for t in plan['remove'])
    rvk = collections.Counter(k(v) for v in plan['remove_vias'])
    Q['tracks'] = [t for t in Q['tracks'] if not rk[k(t)]] + [dict(t) for t in plan['tracks']]
    Q['vias'] = [v for v in Q['vias'] if not rvk[k(v)]] + [
        {'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'], 'span': span(v)}
        for v in plan['vias']]
    assert len(Q['tracks']) == len(MP['tracks']) - len(plan['remove']) + len(plan['tracks'])
    assert len(Q['vias']) == len(MP['vias']) - len(plan['remove_vias']) + len(plan['vias'])
    ib, ia = C.islands(MP), C.islands(Q)
    ob, oa = C.open_count(C.islands(json.load(open(os.path.join(HERE, 'model_base.json'))))), C.open_count(ia)
    print('open connections: board %d, placed %d' % (sum(ob.values()), sum(oa.values())))
    assert sum(oa.values()) == 0, oa
    for name, o in (('plan.json', plan), ('model_placed.json', Q)):
        with open(os.path.join(HERE, name), 'w', newline='\n') as f:
            json.dump(o, f, indent=1 if name == 'plan.json' else None)
    print('plan.json: remove %d tracks / %d vias, add %d tracks / %d vias; model_placed.json written' % (
        len(plan['remove']), len(plan['remove_vias']), len(plan['tracks']), len(plan['vias'])))
    print('FINISH PASS')


if __name__ == '__main__':
    main()

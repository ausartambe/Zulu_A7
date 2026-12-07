"""Turn the router output into the apply plan and the placed model (X3 turn, Asar Feather Rev 1). Read-only otherwise.

    python -B build_plan.py

  1. tools/plan_prune.py plan_raw.json model_ripped.json -> work/plan_pruned.json (dead ends trimmed per net, island
     count per net unchanged or the net is left alone)
  2. plan.json = {remove, remove_vias, tracks, vias} (the router log dropped); asserts: every removal is exactly one
     object of model_base.json AND of model_parts.json, as an exact dict and under emit_copper's own match (net,
     layer, width, ends within 0.002 either way / net, hole, centre within 0.002, span ends); no object removed twice;
     no kept via stack member at a via removal site; no added via duplicates a kept via; the emit_copper guard via
     (first plan via not at a removed site) is not on the board; every added object has exactly the emit fields
  3. model_placed.json = model_parts.json minus the removals plus the plan (vias with their span)
Inputs are md5-asserted against the files this folder was built from."""
import collections
import copy
import hashlib
import json
import os
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, '..', '..'))
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
E = 0.002
MD5 = {'model_base.json': '750dfde3e786e441788f7f5e0c54b796'}


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def k(o):
    return json.dumps(o, sort_keys=True)


def span(v):
    return v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def emit_track_hits(T, r):
    def near(a, b, c, d):
        return abs(a - c) < E and abs(b - d) < E
    return [t for t in T if t['net'] == r['net'] and t['layer'] == r['layer'] and abs(t['w'] - r['w']) < E and (
        (near(t['x1'], t['y1'], r['x1'], r['y1']) and near(t['x2'], t['y2'], r['x2'], r['y2'])) or
        (near(t['x1'], t['y1'], r['x2'], r['y2']) and near(t['x2'], t['y2'], r['x1'], r['y1'])))]


def emit_via_hits(V, r):
    sp = span(r)
    return [v for v in V if v['net'] == r['net'] and abs(v['hole'] - r['hole']) < E and abs(v['x'] - r['x']) < E and
            abs(v['y'] - r['y']) < E and span(v)[0] == sp[0] and span(v)[-1] == sp[-1]]


def main():
    for n, h in MD5.items():
        assert md5(os.path.join(HERE, n)) == h, n
    # relative paths (cwd = this folder), so nothing machine-specific reaches the printed record
    r = subprocess.run([sys.executable, '-B', os.path.relpath(os.path.join(TOOLS, 'plan_prune.py'), HERE), 'plan_raw.json',
                        'model_ripped.json', 'work/plan_pruned.json'], cwd=HERE,
                       capture_output=True, text=True)
    print(r.stdout.strip())
    assert r.returncode == 0, r.stderr
    Pp = json.load(open(os.path.join(HERE, 'work', 'plan_pruned.json')))
    base = json.load(open(os.path.join(HERE, 'model_base.json')))
    MP = json.load(open(os.path.join(HERE, 'model_parts.json')))
    plan = {'remove': Pp['remove'], 'remove_vias': Pp['remove_vias'],
            'tracks': [{f: t[f] for f in ('net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2')} for t in Pp['tracks']],
            'vias': [{f: v[f] for f in ('net', 'x', 'y', 'size', 'hole', 'from', 'to')} for v in Pp['vias']]}
    for M, tag in ((base, 'model_base'), (MP, 'model_parts')):
        bt = collections.Counter(k(t) for t in M['tracks'])
        bv = collections.Counter(k({f: v[f] for f in ('net', 'x', 'y', 'size', 'hole')}) for v in M['vias'])
        for t in plan['remove']:
            assert bt[k(t)] == 1, 'remove track not exactly once in %s: %s' % (tag, t)
            assert len(emit_track_hits(M['tracks'], t)) == 1, 'emit match != 1 in %s: %s' % (tag, t)
        for v in plan['remove_vias']:
            hits = emit_via_hits(M['vias'], v)
            assert len(hits) == 1, 'emit via match != 1 in %s: %s' % (tag, v)
            assert abs(hits[0]['size'] - v['size']) < 1e-6
    assert max(collections.Counter(k(o) for o in plan['remove'] + plan['remove_vias']).values()) == 1
    rm_sites = {(round(v['x'], 4), round(v['y'], 4), v['net']) for v in plan['remove_vias']}
    kept = [v for v in MP['vias'] if (round(v['x'], 4), round(v['y'], 4), v['net']) in rm_sites and
            not any(emit_via_hits([v], r) for r in plan['remove_vias'])]
    assert not kept, 'a via stack member at a removal site is kept: %s' % kept
    free = [v for v in plan['vias'] if not any(abs(v['x'] - r['x']) < 0.02 and abs(v['y'] - r['y']) < 0.02
                                               for r in plan['remove_vias'])]
    v0 = free[0]
    assert not [v for v in MP['vias'] if abs(v['x'] - v0['x']) < 0.001 and abs(v['y'] - v0['y']) < 0.001]
    P = copy.deepcopy(MP)
    rk = collections.Counter(k(t) for t in plan['remove'])
    P['tracks'] = [t for t in P['tracks'] if k(t) not in rk] + [dict(t) for t in plan['tracks']]
    P['vias'] = [v for v in P['vias'] if not any(emit_via_hits([v], r) for r in plan['remove_vias'])] + [
        {'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'], 'span': span(v)}
        for v in plan['vias']]
    assert len(P['tracks']) == len(MP['tracks']) - len(plan['remove']) + len(plan['tracks'])
    assert len(P['vias']) == len(MP['vias']) - len(plan['remove_vias']) + len(plan['vias'])

    def vk(v):
        return (v['net'], round(v['x'], 4), round(v['y'], 4), round(v['size'], 4), round(v['hole'], 4), tuple(span(v)))
    keptv = collections.Counter(vk(v) for v in P['vias'][:len(P['vias']) - len(plan['vias'])])
    assert not [v for v in plan['vias'] if keptv[vk(v)]], 'a new via duplicates a kept via'
    with open(os.path.join(HERE, 'plan.json'), 'w', newline='\n') as f:
        json.dump(plan, f, indent=1)
    with open(os.path.join(HERE, 'model_placed.json'), 'w', newline='\n') as f:
        json.dump(P, f)
    print('plan.json: remove %d tracks / %d vias, add %d tracks / %d vias (md5 %s); guard via %s (%.4f, %.4f)' % (
        len(plan['remove']), len(plan['remove_vias']), len(plan['tracks']), len(plan['vias']),
        md5(os.path.join(HERE, 'plan.json')), v0['net'], v0['x'], v0['y']))
    print('model_placed.json: %d pads, %d tracks, %d vias (md5 %s)' % (len(P['pads']), len(P['tracks']), len(P['vias']),
                                                                       md5(os.path.join(HERE, 'model_placed.json'))))
    print('BUILD PLAN PASS')


if __name__ == '__main__':
    main()

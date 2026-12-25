"""Apply a plan to the Rev 3 base model and run every whole-board gate on the result (read-only outside PLANDIR).

    python -B harness.py PLANDIR [--quick]        -> PLANDIR/gates.txt, exit 0 = every gate PASS

PLANDIR/design.json   {"xf": 51.0, "yc": 11.43, "note": "...", "moves": {"C3": {"pads": {"1": [x, y], "2": [x, y]},
                       "turn": false, "rot": 90, "why": "..."}, ...}}     'turn' true = quarter turn (pad w/h swap);
                       'rot' = the part's new rotation in comps_base.json terms (omit when unchanged)
PLANDIR/plan.json     {"remove": [track objects of model_base.json], "remove_vias": [via objects of model_base.json],
                       "tracks": [{net, layer, w, x1, y1, x2, y2}], "vias": [{net, x, y, size, hole, from, to}]}
                      Vias that travel with a moved part are written as one removal plus one addition.
Writes PLANDIR/{model_parts,model_placed,comps_after,body_mech_x3,keepouts}.json (model_parts = base with the new X3
pads and the moved parts, copper untouched).
"""
import collections
import copy
import json
import os
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROUTE = os.path.dirname(HERE)
TOOLS = os.path.dirname(ROUTE)
REV = os.path.dirname(TOOLS)
sys.path.insert(0, HERE)
sys.path.insert(0, TOOLS)
import pattern as P  # noqa: E402

PCB = os.path.join(REV, 'Asar_feather.PrjPcb', 'asar_feather.PcbDoc')
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
PATTERN = 'MOLEX-503398-1892'


def k(o):
    return json.dumps(o, sort_keys=True)


def dump(o, d, n, **kw):
    with open(os.path.join(d, n), 'w', newline='\n') as f:
        json.dump(o, f, **kw)


def build(d):
    base = json.load(open(os.path.join(HERE, 'model_base.json')))
    comps = json.load(open(os.path.join(HERE, 'comps_base.json')))
    des = json.load(open(os.path.join(d, 'design.json')))
    plan = json.load(open(os.path.join(d, 'plan.json')))
    B = P.board(des['xf'], des['yc'])
    M = copy.deepcopy(base)
    old = {p['pad']: p for p in M['pads'] if p['ref'] == 'X3'}
    assert set(old) == set(P.PADS), sorted(old)
    for n, p in old.items():
        want = P.NETS[n]
        assert p['net'] == want or n == 'B', (n, p['net'], want)
        b = B['pads'][n]
        p.update(net=want, x=round((b[0] + b[2]) / 2, 4), y=round((b[1] + b[3]) / 2, 4), w=round(b[2] - b[0], 4),
                 h=round(b[3] - b[1], 4), shape='rect', layers=['Bottom Layer'])
    cmap = {c['ref']: c for c in comps['comps']}
    for ref, mv in des['moves'].items():
        ps = {p['pad']: p for p in M['pads'] if p['ref'] == ref}
        assert set(ps) == set(mv['pads']), (ref, sorted(ps))
        a, b = sorted(ps)[:2]
        o = (ps[b]['x'] - ps[a]['x'], ps[b]['y'] - ps[a]['y'])
        n = (mv['pads'][b][0] - mv['pads'][a][0], mv['pads'][b][1] - mv['pads'][a][1])
        rots = [(o[0], o[1]), (-o[1], o[0]), (-o[0], -o[1]), (o[1], -o[0])]
        q = [i for i, r in enumerate(rots) if abs(r[0] - n[0]) < 2e-3 and abs(r[1] - n[1]) < 2e-3]
        assert q, '%s: pad vector %s is not a quarter-turn of %s' % (ref, n, o)
        assert bool(mv.get('turn')) == bool(q[0] % 2), '%s: turn flag' % ref
        for pn, p in ps.items():
            p['x'], p['y'] = round(mv['pads'][pn][0], 4), round(mv['pads'][pn][1], 4)
            if q[0] % 2:
                p['w'], p['h'] = p['h'], p['w']
        cmap[ref]['rot'] = round((cmap[ref]['rot'] + 90 * q[0]) % 360, 3)
    cmap['X3'].update(rot=270.0, pattern=PATTERN)
    ext = [min(b[0] for b in B['pads'].values()), min(b[1] for b in B['pads'].values()),
           max(b[2] for b in B['pads'].values()), max(b[3] for b in B['pads'].values())]
    off = lambda q: [round(q[i] - ext[i], 4) for i in range(4)]
    mech = {'side': 'Bottom', 'pad_ext': [round(v, 4) for v in ext], 'bodies': [list(B['body'])],
            'offs': [off(B['body'])], 'off': off(B['body']), 'offs_max': [off(B['body_max'])],
            'layer': 'BOTTOM', 'rot': 270, 'pattern': PATTERN}
    comps['mech']['X3'] = mech
    tc = collections.Counter(k(t) for t in M['tracks'])
    vc = collections.Counter(k(v) for v in M['vias'])
    for t in plan['remove']:
        assert tc[k(t)] == 1, ('remove: not exactly once in model_base', t)
    for v in plan['remove_vias']:
        assert vc[k(v)] == 1, ('remove_vias: not exactly once in model_base', v)
    assert len({k(t) for t in plan['remove']}) == len(plan['remove'])
    assert len({k(v) for v in plan['remove_vias']}) == len(plan['remove_vias'])
    Q = copy.deepcopy(M)
    rt, rv = {k(t) for t in plan['remove']}, {k(v) for v in plan['remove_vias']}
    Q['tracks'] = [t for t in Q['tracks'] if k(t) not in rt] + [
        {a: t[a] for a in ('net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2')} for t in plan['tracks']]
    Q['vias'] = [v for v in Q['vias'] if k(v) not in rv] + [
        {'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'],
         'span': STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]} for v in plan['vias']]
    dump(M, d, 'model_parts.json')
    dump(Q, d, 'model_placed.json')
    dump(comps, d, 'comps_after.json', indent=0)
    BM = json.load(open(os.path.join(TOOLS, 'body_mech.json')))
    BM['X3'] = mech
    dump(BM, d, 'body_mech_x3.json', indent=1)
    dump({'areas': B['ko'], 'body': B['body'], 'body_max': B['body_max'], 'body_worst': B['body_worst'],
          'note9': B['note9'], 'pads': B['pads']}, d, 'keepouts.json', indent=1)
    for q, n in ((M, 'model_parts_swap.json'), (Q, 'model_placed_swap.json')):
        sw = {'Top Layer': 'Bottom Layer', 'Bottom Layer': 'Top Layer'}
        q = copy.deepcopy(q)
        for p in q['pads']:
            p['layers'] = [sw.get(l, l) for l in p['layers']]
        for t in q['tracks']:
            t['layer'] = sw.get(t['layer'], t['layer'])
        for v in q['vias']:
            s = [sw.get(l, l) for l in v['span']]
            v['span'] = s[::-1] if s and s[0] == 'Bottom Layer' else s
        dump(q, d, n)
    if not os.path.exists(os.path.join(d, 'empty_plan.json')):
        dump({'remove': [], 'remove_vias': [], 'tracks': [], 'vias': []}, d, 'empty_plan.json')
    return des, plan


def main():
    d = os.path.abspath(sys.argv[1])
    des, plan = build(d)
    moved = sorted(des['moves'])
    out, bad = [], []

    def say(s):
        out.append(s)
        print(s, flush=True)

    def run(name, args, want=0):
        r = subprocess.run([sys.executable, '-B'] + args, cwd=d, capture_output=True, text=True)
        txt = (r.stdout + r.stderr).replace(chr(92), '/').replace(REV.replace(chr(92), '/'), '<rev>').strip()
        say('## %s -> exit %d%s' % (name, r.returncode, '' if r.returncode == want else '   <<<< FAIL'))
        out.append(txt)
        if r.returncode != want:
            bad.append(name)
            print('\n'.join(txt.splitlines()[-25:]))
        return txt
    R = lambda *a: os.path.join(ROUTE, *a)
    T = lambda *a: os.path.join(TOOLS, *a)
    say('################ x3_molex harness on %s: xf %.3f yc %.3f, moved %s; plan -%dt -%dv +%dt +%dv' % (
        os.path.basename(d), des['xf'], des['yc'], moved, len(plan['remove']), len(plan['remove_vias']),
        len(plan['tracks']), len(plan['vias'])))
    txt = run('1 route_check --clear 0.0762 (new copper against everything, and opens)',
              [T('route_check.py'), 'plan.json', 'model_parts.json', '--clear', '0.0762'])
    import route_conn as C  # noqa: E402
    op = {n: c for n, c in C.open_count(C.islands(json.load(open(os.path.join(d, 'model_placed.json'))))).items() if c}
    say('## 1b open connections on model_placed: %d %s%s' % (sum(op.values()), op or '', '   <<<< FAIL' if op else ''))
    if op:
        bad.append('1b opens')
    if 'violations: 0' not in txt:
        bad.append('1 violations')
        say('   route_check did not say violations: 0   <<<< FAIL')
    run('2 npth_gate', [R('npth_fix', 'npth_gate.py'), 'model_placed.json'])
    run('3 hole_gate 0.24', [T('hole_gate.py'), 'empty_plan.json', 'model_placed.json', '--pads', 'model_placed.json'])
    run('4 vip_check (no through via in or near an SMD pad)',
        [R('thru_vip_noplug', 'vip_check.py'), 'model_placed.json', '--plan', 'empty_plan.json', '--quiet'])
    run('5 vip_tight', [R('thru_vip_noplug', 'vip_tight.py'), 'model_placed.json', '--plan', 'empty_plan.json', '--quiet'])
    run('6 pad_gate on X3 and the moved parts (copper, mask web)',
        [T('pad_gate.py'), 'model_placed.json', 'X3', *moved, '--pcbdoc', PCB])
    run('7 newpad_gate (pads of X3 and the moved parts against all Bottom copper)',
        [R('led_port', 'newpad_gate.py'), 'model_placed_swap.json', 'X3', *moved])
    run('8 float_gate', [T('float_gate.py'), 'model_placed.json', os.path.join(HERE, 'model_base.json')])
    run('9 release body gate on the model', [R('mount_fix', 'holeC', 'relgate_plan.py'), 'model_placed.json', 'comps_after.json'])
    run('10 own gates (gates_mx.py)', [os.path.join(HERE, 'gates_mx.py'), d])
    say('HARNESS: %s%s' % ('PASS' if not bad else 'FAIL: ', '; '.join(bad)))
    with open(os.path.join(d, 'gates.txt'), 'w', newline='\n') as f:
        f.write('\n'.join(out) + '\n')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()

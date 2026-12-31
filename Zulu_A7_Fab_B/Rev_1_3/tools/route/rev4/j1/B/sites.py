"""site check: moved parts' pads vs other-net copper on their layer (after the B rip), pad-to-pad to other parts,
hand gap to J1.  python -B sites.py <place_dir> [R26,R29,...]"""
import json, sys, math
sys.dont_write_bytecode = True
import blib as B
sys.path.insert(0, B.TOOLS + '/route/rev2/judge')
sys.path.insert(0, B.TOOLS)
import judge as J
d = sys.argv[1]
M = B.load(d + '/base_moved.json')
P = json.load(open(d + '/placement.json'))
refs = sys.argv[2].split(',') if len(sys.argv) > 2 else [r for r in P['moved'] if r != 'J1']
rt, rv = B.rip_set(M)
N = B.without(M, rt, rv)
j1 = [p for p in N['pads'] if p['ref'] == 'J1']
for r in refs:
    pads = [p for p in N['pads'] if p['ref'] == r]
    print('==', r, [(p['pad'], p['net'], p['x'], p['y']) for p in pads])
    for p in pads:
        L = J.pad_layers(p)
        rows = []
        for q in N['pads']:
            if q['ref'] == r or q['ref'] == 'KO':
                continue
            if set(J.pad_layers(q)) & set(L):
                rows.append((J.gap('p', p, 'p', q), 'pad %s-%s %s' % (q['ref'], q['pad'], q['net'])))
        for t in N['tracks']:
            if t['layer'] in L and t['net'] != p['net']:
                rows.append((J.gap('p', p, 't', t), 'trk %s %s (%.3f,%.3f)-(%.3f,%.3f)' % (t['net'], t['layer'][:3], t['x1'], t['y1'], t['x2'], t['y2'])))
        for v in N['vias']:
            if set(v['span']) & set(L) and v['net'] != p['net']:
                rows.append((J.gap('p', p, 'v', v), 'via %s (%.3f,%.3f) %s' % (v['net'], v['x'], v['y'], v['span'][0][:3] + '-' + v['span'][-1][:3])))
        rows.sort()
        print('  pad', p['pad'], p['net'], ' '.join('%.3f %s |' % x for x in rows[:4]))

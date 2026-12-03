"""Step 1a: is ../../model_base.json the saved board?  Compare with my own KiCad dump (kc_base.json)."""
import json, collections, sys
M = json.load(open('../../model_base.json')); K = json.load(open('kc_base.json'))
def r4(v): return round(v + 0.0, 4)
mt = collections.Counter((t['net'], t['layer'], r4(t['w']), tuple(sorted([(r4(t['x1']), r4(t['y1'])), (r4(t['x2']), r4(t['y2']))]))) for t in M['tracks'])
kt = collections.Counter((t['net'], t['layer'], r4(t['w']), tuple(sorted([(r4(t['a'][0]), r4(t['a'][1])), (r4(t['b'][0]), r4(t['b'][1]))]))) for t in K['tracks'])
print('tracks model %d kc %d; only model %d, only kc %d' % (len(M['tracks']), len(K['tracks']), sum((mt - kt).values()), sum((kt - mt).values())))
print('arcs in kc:', sum(1 for t in K['tracks'] if t['cls'] != 'PCB_TRACK'))
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
mv = collections.Counter((v['net'], r4(v['x']), r4(v['y']), r4(v['size']), r4(v['hole']), v['span'][0], v['span'][-1]) for v in M['vias'])
kv = collections.Counter()
for v in K['vias']:
    a, z = sorted((STACK.index(v['top']), STACK.index(v['bot'])))
    kv[(v['net'], r4(v['pos'][0]), r4(v['pos'][1]), r4(v['size']), r4(v['hole']), STACK[a], STACK[z])] += 1
print('vias model %d kc %d; only model %d only kc %d' % (len(M['vias']), len(K['vias']), sum((mv - kv).values()), sum((kv - mv).values())))
mp = {(p['ref'], p['pad']): p for p in M['pads']}
kp = {(p['ref'], p['pad']): p for p in K['pads']}
bad = 0
for k, p in mp.items():
    q = kp.get(k)
    if not q or q['net'] != p['net'] or abs(q['pos'][0] - p['x']) > 1e-3 or abs(q['pos'][1] - p['y']) > 1e-3:
        bad += 1; print('pad mismatch', k, p, q and (q['net'], q['pos']))
print('pads model %d kc %d mismatches %d' % (len(mp), len(kp), bad), 'kc-only', [k for k in kp if k not in mp][:20])
print('planes', M['planes'], [(z['name'], z['net'], z['layers']) for z in K['zones']])

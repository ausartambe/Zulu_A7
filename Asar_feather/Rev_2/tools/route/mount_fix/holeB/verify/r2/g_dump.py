"""dump the plan's nets (pads, tracks, vias) in the region, base vs after, for the electrical review."""
import sys
from g import REV, jl, key_t, key_v, SH
import collections
B = jl(REV[2]['base']); A = jl('placed_rev2.json'); plan = jl(REV[2]['d'] + '/plan.json')
nets = sys.argv[1].split(',')
box = [float(v) for v in sys.argv[2].split(',')] if len(sys.argv) > 2 else [0, 0, 51, 23]
def inb(x, y): return box[0] <= x <= box[2] and box[1] <= y <= box[3]
bt = collections.Counter(key_t(t) for t in B['tracks']); at = collections.Counter(key_t(t) for t in A['tracks'])
bv = collections.Counter(key_v(v) for v in B['vias']); av = collections.Counter(key_v(v) for v in A['vias'])
for n in nets:
    print('==', n)
    print('  pads:', [(p['ref'], p['pad'], p['x'], p['y'], SH[p['layers'][0]] if p['layers'] else 'TH') for p in A['pads'] if p['net'] == n and inb(p['x'], p['y'])])
    for t in B['tracks']:
        if t['net'] == n and (inb(t['x1'], t['y1']) or inb(t['x2'], t['y2'])):
            print('   %s %-4s (%.4f,%.4f)-(%.4f,%.4f) w%.4f' % ('REMOVED' if at[key_t(t)] == 0 else 'kept   ', SH[t['layer']], t['x1'], t['y1'], t['x2'], t['y2'], t['w']))
    for t in A['tracks']:
        if t['net'] == n and bt[key_t(t)] == 0:
            print('   NEW     %-4s (%.4f,%.4f)-(%.4f,%.4f) w%.4f' % (SH[t['layer']], t['x1'], t['y1'], t['x2'], t['y2'], t['w']))
    for v in B['vias']:
        if v['net'] == n and inb(v['x'], v['y']):
            print('   %s via (%.4f,%.4f) %.2f/%.2f %s-%s' % ('REMOVED' if av[key_v(v)] == 0 else 'kept   ', v['x'], v['y'], v['size'], v['hole'], SH[v['span'][0]], SH[v['span'][-1]]))
    for v in A['vias']:
        if v['net'] == n and bv[key_v(v)] == 0:
            print('   NEW     via (%.4f,%.4f) %.2f/%.2f %s-%s' % (v['x'], v['y'], v['size'], v['hole'], SH[v['span'][0]], SH[v['span'][-1]]))

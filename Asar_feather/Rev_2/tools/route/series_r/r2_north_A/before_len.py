"""Dn route length U1 ball -> U3 ball on the board as saved (model_base.json), for the before/after report."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from gates import net_graph_len
M = json.load(open(os.path.join(HERE, '..', 'model_base.json')))
out = {}
for b in range(8):
    n = 'D%d' % b
    u1 = [p for p in M['pads'] if p['ref'] == 'U1' and p['net'] == n][0]
    u3 = [p for p in M['pads'] if p['ref'] == 'U3' and p['net'] == n][0]
    L, v = net_graph_len(M, n, u1, u3)
    out[n] = (L, v)
    print('%s U1-%s -> U3-%s: %.2f mm, %d via stacks' % (n, u1['pad'], u3['pad'], L, v))
json.dump(out, open(os.path.join(HERE, 'before_len.json'), 'w'), indent=1)

import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import post_apply as P
O = P.ole(P.DEFAULT_PCB)
pat = {i: c.get('PATTERN') for i, c in enumerate(O['comps'])}
c = collections.Counter((pat.get(t['comp']), t['layer']) for t in O['tracks'] if t['comp'] != 65535 and pat.get(t['comp']) in ('R0201','R0402'))
print(c)

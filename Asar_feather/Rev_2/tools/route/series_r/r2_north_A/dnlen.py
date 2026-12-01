"""Dn (U1 ball -> R pad 2) lengths of a router output folded onto the current rip/seed/hand: python dnlen.py out.json"""
import json, sys
from gates import apply, net_graph_len
import design
M = json.load(open('model_parts.json'))
R = json.load(open('rip.json')); S = json.load(open('seed.json')); H = json.load(open('hand.json'))
for f in sys.argv[1:]:
    O = json.load(open(f))
    P = {'remove': R['remove'] + S['all_tracks'], 'remove_vias': R['remove_vias'] + S['all_vias'],
         'tracks': H['tracks'] + O['tracks'], 'vias': H['vias'] + O['vias']}
    Mx, _, _ = apply(M, P)
    out = []
    for ref, (bit, rot, x, y) in sorted(design.PARTS.items(), key=lambda kv: kv[1][0]):
        dn = 'D%d' % bit
        u1 = [p for p in Mx['pads'] if p['ref'] == 'U1' and p['net'] == dn][0]
        p2 = [p for p in Mx['pads'] if p['ref'] == ref and p['pad'] == '2'][0]
        L, v = net_graph_len(Mx, dn, u1, p2)
        out.append('D%d %s/%s' % (bit, '%.2f' % L if L else 'OPEN', v))
    print(f, ' | '.join(out))

"""python ckopen.py <router json> [model]: opens of the board with that router copper on model_route"""
import json, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
import route_conn as C
S = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
R = json.load(open(sys.argv[2] if len(sys.argv) > 2 else 'model_route.json'))
K = json.load(open(sys.argv[1]))
R['tracks'] = R['tracks'] + K['tracks']
R['vias'] = R['vias'] + [dict(net=v['net'], x=v['x'], y=v['y'], size=v['size'], hole=v['hole'], span=S[S.index(v['from']):S.index(v['to']) + 1]) for v in K['vias']]
oc = C.open_count(C.islands(R))
print(sys.argv[1], 'opens', sum(oc.values()), dict(sorted(oc.items())))

"""python view.py <router_out_or_ckpt.json> <out_prefix> [x0 x1 y0 y1]: model_route + router copper -> draw.py pictures"""
import json, subprocess, sys
S = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
R = json.load(open('model_route.json'))
Cc = json.load(open(sys.argv[1]))
R['tracks'] = R['tracks'] + Cc['tracks']
R['vias'] = R['vias'] + [dict(v, span=S[S.index(v['from']):S.index(v['to']) + 1]) for v in Cc['vias']]
R['pads'] = [p for p in R['pads'] if p['ref'] != 'KO']
json.dump(R, open('runs/_view.json', 'w'))
win = sys.argv[3:] or ['27.5', '38.5', '12.3', '17.6']
subprocess.run([sys.executable, 'draw.py', 'runs/_view.json', sys.argv[2]] + win)

import json, sys, math
sys.path.insert(0, 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_2/tools')
sys.path.insert(0, 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_2/tools/route/rev2/judge')
import route_conn as C, judge as J
PREP = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_2/tools/route/x3_3m/prep'
R = json.load(open(sys.argv[1] + '/result.json'))
B = json.load(open(PREP + '/base_cur.json'))
KO = json.load(open(PREP + '/keepouts.json'))
def bp(b): return {'x': (b[0]+b[2])/2, 'y': (b[1]+b[3])/2, 'w': b[2]-b[0], 'h': b[3]-b[1], 'shape': 'rect', 'layers': ['Top Layer'], 'drill': 0, 'ref': 'KO', 'pad': '', 'net': ''}
for k in KO['keepouts']:
    if not k['board_keepout']: continue
    kp = bp(k['box'])
    near = []
    for t in R['tracks']:
        if t['layer'] == 'Top Layer':
            g = C.pad_seg(kp, (t['x1'], t['y1'], t['x2'], t['y2'])) - t['w']/2
            if g < 0.13: near.append((round(g, 4), J.desc('t', t)))
    for v in R['vias']:
        if 'Top Layer' in v['span']:
            g = C.pad_point(kp, v['x'], v['y']) - v['size']/2
            if g < 0.13: near.append((round(g, 4), J.desc('v', v)))
    for p in R['pads']:
        if 'Top Layer' in (p['layers'] or []):
            g = J.pad_pad(kp, p)
            if g < 0.13: near.append((round(g, 4), '%s-%s' % (p['ref'], p['pad'])))
    print(k['name'], sorted(near)[:4])
W, H = 69.85, 25.4
def eg(x, y, r): return min(x - r, y - r, W - x - r, H - y - r)
def cnt(M):
    n = 0
    for t in M['tracks']:
        if min(eg(t['x1'], t['y1'], t['w']/2), eg(t['x2'], t['y2'], t['w']/2)) < 0.4 - 1e-4: n += 1
    for v in M['vias']:
        if eg(v['x'], v['y'], v['size']/2) < 0.4 - 1e-4: n += 1
    return n
print('copper objects < 0.40 from edge: base_cur', cnt(B), 'result', cnt(R))
P = json.load(open(sys.argv[2]))
for v in P['vias']:
    print('V', v['net'], v['x'], v['y'], v['size'], v['hole'], v['from'][:3], v['to'][:3])

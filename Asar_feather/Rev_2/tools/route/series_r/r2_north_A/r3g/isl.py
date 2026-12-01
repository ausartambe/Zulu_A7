"""print islands of given nets in model (+ optional plan of router copper merged)
   python isl.py model.json nets [plan.json ...]"""
import json, sys, os
T = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..'))
sys.path.insert(0, T)
import route_conn as C
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
M = json.load(open(sys.argv[1]))
nets = set(sys.argv[2].split(','))
for pf in sys.argv[3:]:
    P = json.load(open(pf))
    rm = {(t['net'], t['layer'], round(t['x1'], 3), round(t['y1'], 3), round(t['x2'], 3), round(t['y2'], 3)) for t in P.get('remove', [])}
    M['tracks'] = [t for t in M['tracks'] if (t['net'], t['layer'], round(t['x1'], 3), round(t['y1'], 3), round(t['x2'], 3), round(t['y2'], 3)) not in rm]
    M['tracks'] += P['tracks']
    for v in P['vias']:
        v = dict(v); v.setdefault('span', STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]); M['vias'].append(v)
M['pads'] = [p for p in M['pads'] if p['net'] in nets]
M['tracks'] = [t for t in M['tracks'] if t['net'] in nets]
M['vias'] = [v for v in M['vias'] if v['net'] in nets]
isl = C.islands(M)
for net in sorted(nets):
    gs = isl.get(net, [])
    print('==', net, 'islands', len(gs))
    for g in gs:
        pads = ['%s-%s(%.2f,%.2f)' % (M['pads'][i]['ref'], M['pads'][i]['pad'], M['pads'][i]['x'], M['pads'][i]['y']) for i in g['pads']]
        xs = [M['tracks'][i] for i in g['tracks']]
        vs = [M['vias'][i] for i in g['vias']]
        print('   pads', pads, 'plane' if g['plane'] else '', '%d tracks %d vias' % (len(xs), len(vs)))
        for v in vs:
            print('      via (%.3f,%.3f) %s-%s' % (v['x'], v['y'], v['span'][0], v['span'][-1]))

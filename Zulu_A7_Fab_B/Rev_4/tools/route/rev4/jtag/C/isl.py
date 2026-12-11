import sys, json, math
sys.path.insert(0, 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_4/tools')
import route_conn as RC
M = json.load(open(sys.argv[1]))
nets = sys.argv[2].split(',')
isl = RC.islands(M)
for n in nets:
    gs = isl.get(n, [])
    print('NET', n, 'groups', len(gs))
    for g in gs:
        pads = ['%s-%s' % (M['pads'][i]['ref'], M['pads'][i]['pad']) for i in g['pads']]
        xs = [M['tracks'][i] for i in g['tracks']]
        L = sum(math.hypot(t['x2']-t['x1'], t['y2']-t['y1']) for t in xs)
        bb = None
        pts = [(t['x1'], t['y1']) for t in xs] + [(t['x2'], t['y2']) for t in xs] + [(M['vias'][i]['x'], M['vias'][i]['y']) for i in g['vias']]
        if pts:
            bb = (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
        print('   pads', pads, 'tracks', len(xs), 'len %.2f' % L, 'vias', len(g['vias']), 'plane', g['plane'], 'bbox', bb)

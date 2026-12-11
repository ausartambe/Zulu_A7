"""xgeo.py: exact checks for hand-placed X3 copper (geo.problems with EDGE 0.40 + X3 KO pads + through-via-in-SMD-pad)"""
import json, math, sys
TOOLS = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_2/tools'
PREP = TOOLS + '/route/x3_3m/prep'
sys.path.insert(0, TOOLS + '/route/sync/prep/scripts')
import geo  # noqa: E402  (SDRAM-D0..15 patched)
J, C, R = geo.J, geo.C, geo.R
R.EDGE = 0.40
STACK = R.STACK
KINDS = {k: v for k, v in R.VIAS.items()}


def vias_of(kind, net, x, y):
    objs, occ, _ = R.VIAS[kind]
    return [{'net': net, 'x': round(x, 4), 'y': round(y, 4), 'size': s, 'hole': h, 'from': fr, 'to': to,
             'span': STACK[STACK.index(fr):STACK.index(to) + 1]} for fr, to, s, h in objs]


def T(net, layer, w, x1, y1, x2, y2):
    return {'net': net, 'layer': layer, 'w': w, 'x1': round(x1, 4), 'y1': round(y1, 4), 'x2': round(x2, 4), 'y2': round(y2, 4)}


def load_model(path=PREP + '/after_rip.json', remove=None):
    M = json.load(open(path))
    for v in M['vias']:
        v['span'] = list(v['span'])
    if remove:
        rt = {tk(t) for t in remove.get('remove', [])}
        rv = {vk(v) for v in remove.get('remove_vias', [])}
        M['tracks'] = [t for t in M['tracks'] if tk(t) not in rt]
        M['vias'] = [v for v in M['vias'] if vk(v) not in rv]
    return M


def tk(t):
    a, b = (round(t['x1'], 4), round(t['y1'], 4)), (round(t['x2'], 4), round(t['y2'], 4))
    return (t['net'], t['layer'], round(t['w'], 4)) + tuple(sorted((a, b)))


def vk(v):
    sp = v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]
    return (v['net'], round(v['x'], 4), round(v['y'], 4), sp[0], sp[-1])


def check(M, tracks, vias):
    """problems of the new objects against M + each other"""
    idx = geo.Index()
    for p in M['pads']:
        idx.add('p', p)
    for t in M['tracks']:
        idx.add('t', t)
    for v in M['vias']:
        idx.add('v', v)
    for t in tracks:
        idx.add('t', t, 'new')
    for v in vias:
        idx.add('v', v, 'new')
    out = []
    smd = [p for p in M['pads'] if not p['drill'] and p['layers']]
    for t in tracks:
        for pr in geo.problems('t', t, idx, M['board']):
            out.append(('T', J.desc('t', t), pr[0], pr[1], pr[2], pr[3], pr[4], (J.desc(pr[4], pr[5]) if pr[5] is not None else '')))
    for v in vias:
        for pr in geo.problems('v', v, idx, M['board']):
            out.append(('V', J.desc('v', v), pr[0], pr[1], pr[2], pr[3], pr[4], (J.desc(pr[4], pr[5]) if pr[5] is not None else '')))
        if v['span'][0] == 'Top Layer' and v['span'][-1] == 'Bottom Layer':
            h = J.via_pad_hits(v, smd)
            if h:
                out.append(('V', J.desc('v', v), 'through-in-smd-pad', h))
    return out

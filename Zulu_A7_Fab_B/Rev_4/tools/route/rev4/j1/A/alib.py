"""alib.py -- planner A (Fab B Rev 4 J1 move, strategy A minimal) helpers: plan composition on base_moved, prune to a
fixpoint, and a quick exact pre-gate check of the new copper.  Read-only on the project; used by build.py / qc.py.

Keys follow the JTAG planner-A build_plan.py: a removal key takes every base copy of a duplicated track."""
import json
import math
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_4/tools'
JTAG_HARNESS = TOOLS + '/route/rev4/jtag/harness'
for p in (TOOLS, JTAG_HARNESS):
    if p not in sys.path:
        sys.path.insert(0, p)
import route_conn as C  # noqa: E402
import prune_stubs as PS  # noqa: E402

STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
CLR, AIM, EDGE, HOLE = 0.09, 0.10, 0.40, 0.24


def span(v):
    return list(v['span']) if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def tk(t):
    a = (round(t['x1'], 4), round(t['y1'], 4))
    b = (round(t['x2'], 4), round(t['y2'], 4))
    return (t['net'], t['layer'], round(t['w'], 4), tuple(sorted((a, b))))


def vk(v):
    s = span(v)
    return (v['net'], round(v['x'], 4), round(v['y'], 4), round(v['size'], 4), round(v['hole'], 4), s[0], s[-1])


def ct(t):
    return {'net': t['net'], 'layer': t['layer'], 'w': round(t['w'], 4), 'x1': round(t['x1'], 4), 'y1': round(t['y1'], 4),
            'x2': round(t['x2'], 4), 'y2': round(t['y2'], 4)}


def cv_new(v):
    s = span(v)
    return {'net': v['net'], 'x': round(v['x'], 4), 'y': round(v['y'], 4), 'size': round(v['size'], 4),
            'hole': round(v['hole'], 4), 'from': s[0], 'to': s[-1]}


def cv_rm(v):
    return {'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'], 'span': span(v)}


def load(p):
    return json.load(open(p))


def apply(BM, plan):
    rt = {tk(t) for t in plan.get('remove', [])}
    rv = {vk(v) for v in plan.get('remove_vias', [])}
    M = dict(BM)
    M['tracks'] = [t for t in BM['tracks'] if tk(t) not in rt] + [dict(t) for t in plan.get('tracks', [])]
    M['vias'] = [dict(v, span=span(v)) for v in BM['vias'] if vk(v) not in rv] + \
                [dict(v, span=span(v)) for v in plan.get('vias', [])]
    return M


def compose(BM, parts, log=print, prune=True):
    """parts: list of plan-like dicts applied in order (remove / remove_vias take base or earlier-added copper back).
    Prunes dead copper to a fixpoint (prune_stubs.analyse), cancels identical remove/add pairs."""
    base_t, base_v = {}, {}
    for t in BM['tracks']:
        base_t.setdefault(tk(t), t)
    for v in BM['vias']:
        base_v.setdefault(vk(v), v)
    rm_t, rm_v, new_t, new_v = {}, {}, {}, {}
    for P in parts:
        for t in P.get('remove', []):
            k = tk(t)
            if k in new_t:
                del new_t[k]
            elif k in base_t:
                rm_t[k] = base_t[k]
            else:
                raise SystemExit('remove: no such track %s' % (k,))
        for v in P.get('remove_vias', []):
            k = vk(v)
            if k in new_v:
                del new_v[k]
            elif k in base_v:
                rm_v[k] = base_v[k]
            else:
                raise SystemExit('remove_vias: no such via %s' % (k,))
        for t in P.get('tracks', []):
            if abs(t['x1'] - t['x2']) < 1e-6 and abs(t['y1'] - t['y2']) < 1e-6:
                continue
            new_t[tk(t)] = ct(t)
        for v in P.get('vias', []):
            new_v[vk(v)] = cv_new(v)

    def result():
        return apply(BM, {'remove': list(rm_t.values()), 'remove_vias': [cv_rm(v) for v in rm_v.values()],
                          'tracks': list(new_t.values()), 'vias': list(new_v.values())})
    pruned = []
    while True:
        R = result()
        if not prune:
            break
        dt, dv, nt, nv = PS.analyse(R)
        if not dt and not dv:
            break
        for t in dt:
            k = tk(t)
            if t.get('trimmed'):
                continue
            if k in new_t:
                del new_t[k]
                pruned.append(('new t', t))
            elif k in base_t:
                rm_t[k] = base_t[k]
                pruned.append(('base t', t))
        for t in [t for t in nt if t.get('trimmed')]:
            new_t[tk(t)] = ct(t)
            pruned.append(('trim', t))
        for v in dv:
            k = vk(v)
            if k in new_v:
                del new_v[k]
                pruned.append(('new v', v))
            elif k in base_v:
                rm_v[k] = base_v[k]
                pruned.append(('base v', v))
    for k in list(new_t):
        if k in rm_t:
            del rm_t[k]
            del new_t[k]
    for k in list(new_v):
        if k in rm_v:
            del rm_v[k]
            del new_v[k]
    for kind, o in pruned:
        if 'x1' in o:
            log('  pruned %-6s t %-12s %-12s (%.4f,%.4f)-(%.4f,%.4f)' % (kind, o['net'], o['layer'], o['x1'], o['y1'], o['x2'], o['y2']))
        else:
            log('  pruned %-6s v %-12s (%.4f,%.4f) %s-%s' % (kind, o['net'], o['x'], o['y'], span(o)[0], span(o)[-1]))
    plan = {'moves': [], 'remove': [ct(t) for t in rm_t.values()], 'remove_vias': [cv_rm(v) for v in rm_v.values()],
            'tracks': sorted(new_t.values(), key=lambda t: (t['net'], t['layer'], t['x1'], t['y1'])),
            'vias': sorted(new_v.values(), key=lambda v: (v['net'], v['x'], v['y'], v['from']))}
    return plan, result()


# ------------------------------------------------------------------ exact geometry (judge's metric)
def J():
    import judge
    return judge


def objs(M):
    import jtaglib as JL
    out = []
    for p in M['pads']:
        for l in J().pad_layers(p):
            out.append(('p', JL.pad_on_layer(p, l), l))
    for t in M['tracks']:
        out.append(('t', t, t['layer']))
    for v in M['vias']:
        for l in span(v):
            out.append(('v', v, l))
    return out


def near(b, o, d):
    return not (o[0] > b[2] + d or o[2] < b[0] - d or o[1] > b[3] + d or o[3] < b[1] - d)


def margins(M, new_items, limit=0.15):
    """new_items: [('t', track) | ('v', via)] -> rows (gap, item desc, other desc, layer) for gaps < limit"""
    JJ = J()
    allo = [(k, o, l, JJ.bbox(k, o)) for k, o, l in objs(M) if not (k == 'p' and o.get('ref') == 'KO')]
    rows = []
    for k, o in new_items:
        lays = [o['layer']] if k == 't' else (span(o) if k == 'v' else JJ.pad_layers(o))
        b = JJ.bbox(k, o)
        best = []
        for k2, o2, l2, b2 in allo:
            if l2 not in lays or o2['net'] == o['net'] and o2['net']:
                continue
            if o2 is o or (k2 == k == 'p' and o2.get('ref') == o.get('ref') and o2.get('pad') == o.get('pad')) or not near(b, b2, limit + 0.2):
                continue
            g = JJ.gap(k, o, k2, o2)
            if g < limit:
                best.append((round(g, 4), JJ.desc(k, o), JJ.desc(k2, o2), l2))
        rows += best
    return sorted(rows)


def holes(M, new_vias):
    """new vias vs every hole sharing a layer (TH pad holes on every layer): rows (gap, a, b)"""
    rows = []
    for v in new_vias:
        sv = set(span(v))
        for w in M['vias']:
            if w is v or (abs(w['x'] - v['x']) < 1e-6 and abs(w['y'] - v['y']) < 1e-6):
                continue
            if not sv & set(span(w)):
                continue
            g = math.hypot(w['x'] - v['x'], w['y'] - v['y']) - v['hole'] / 2 - w['hole'] / 2
            if g < 0.30:
                rows.append((round(g, 4), '%s %.3f,%.3f %s-%s' % (v['net'], v['x'], v['y'], span(v)[0][:3], span(v)[-1][:3]),
                             '%s %.3f,%.3f %s-%s' % (w['net'], w['x'], w['y'], span(w)[0][:3], span(w)[-1][:3])))
        for p in M['pads']:
            if p['drill'] <= 0:
                continue
            g = math.hypot(p['x'] - v['x'], p['y'] - v['y']) - v['hole'] / 2 - p['drill'] / 2
            if g < 0.30:
                rows.append((round(g, 4), '%s %.3f,%.3f' % (v['net'], v['x'], v['y']), '%s-%s hole' % (p['ref'], p['pad'])))
    return sorted(rows)


def edge_rows(M, items, W=None, H=None):
    W = W or M['board']['w']
    H = H or M['board']['h']
    JJ = J()
    rows = []
    for k, o in items:
        b = JJ.bbox(k, o)
        g = min(b[0], b[1], W - b[2], H - b[3])
        if g < 0.45:
            rows.append((round(g, 4), JJ.desc(k, o)))
    return sorted(rows)


def through_over_smd(M, vias):
    rows = []
    smd = [p for p in M['pads'] if p['drill'] == 0 and p.get('ref') != 'KO']
    for v in vias:
        if span(v) != STACK:
            continue
        for p in smd:
            g = C.pad_point(p, v['x'], v['y']) - v['size'] / 2
            if g < 0.05:
                rows.append((round(g, 4), '%s %.3f,%.3f' % (v['net'], v['x'], v['y']), '%s-%s %s' % (p['ref'], p['pad'], p['net'])))
    return rows


def octi(tracks):
    bad = []
    for t in tracks:
        dx, dy = t['x2'] - t['x1'], t['y2'] - t['y1']
        if abs(dx) < 1e-9 and abs(dy) < 1e-9:
            continue
        a = math.degrees(math.atan2(dy, dx)) % 45.0
        off = min(a, 45.0 - a)
        if off > 0.01:
            bad.append((round(off, 3), t))
    return bad


def junction_angles(M, new_tracks):
    """for every endpoint of an added track: the angle to every other same-net same-layer track sharing that endpoint
    (< 90 deg reported)"""
    rows = []
    by = {}
    for t in M['tracks']:
        by.setdefault((t['net'], t['layer']), []).append(t)
    for t in new_tracks:
        for (x, y), (ox, oy) in (((t['x1'], t['y1']), (t['x2'], t['y2'])), ((t['x2'], t['y2']), (t['x1'], t['y1']))):
            a1 = math.atan2(oy - y, ox - x)
            for u in by[(t['net'], t['layer'])]:
                if u is t:
                    continue
                for (ux, uy), (vx, vy) in (((u['x1'], u['y1']), (u['x2'], u['y2'])), ((u['x2'], u['y2']), (u['x1'], u['y1']))):
                    if abs(ux - x) < 1e-4 and abs(uy - y) < 1e-4:
                        if abs(vx - ux) < 1e-9 and abs(vy - uy) < 1e-9:
                            continue
                        a2 = math.atan2(vy - uy, vx - ux)
                        d = abs(math.degrees(a1 - a2)) % 360
                        d = min(d, 360 - d)
                        if d < 89.99:
                            rows.append((round(d, 2), t['net'], t['layer'], (x, y)))
    return rows

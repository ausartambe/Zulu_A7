"""tools/compose_plan.py for the Rev 3 prep: it adds rip['tracks'] / rip['vias'] (the kept pieces of split tracks)
to the router plan first, because compose_plan.main() reads only rip['remove'] / rip['remove_vias'] / rip['moves'].

    python -B tools/route/rev3/prep/scripts/compose_rev3.py <base_new.json> <rip.json> <route_plan.json> <out_plan.json>

base must be prep/base_new.json (pads already moved; rip['moves'] is empty on purpose). Router path ends that T-join a
same-net track off its centreline are first moved onto it (snap_tjunctions, <= w/2). Writes <out_plan>.merged_route.json
next to the output (the router plan + the kept pieces) and then runs compose_plan on it unchanged, so the composed
plan removes the original long tracks and adds back the pieces, the router's copper and the prune results.
The component moves for Altium are prep/moves.json, not part of this plan.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
sys.path.insert(0, TOOLS)
import compose_plan as CP  # noqa: E402
import prune_stubs as PS  # noqa: E402


def snap_tjunctions(base, rip, plan):
    """Router path ends that T-join a same-net track off its centreline (the router's 0.025 grid vs an off-grid board
    track) are moved onto that centreline. prune_stubs.joins() accepts such a join (within w/2), but its trim step only
    keeps junctions ON the body (1e-4): when the joined board track also gets a free end (its other end lost its via
    to the rip), it is removed whole and the cascade strips the branch back to the pad. Found by composing
    trials/ftled_rts.json: UART_FT_RTS#'s U1-L18 side died at (37.35, 19.15), 0.006 mm off the Top track
    (36.65, 19.275)-(39.45, 18.8). Returns the number of ends moved (each <= half a track width)."""
    rk, rv = {CP.tkey(t) for t in rip['remove']}, {CP.vkey(v) for v in rip['remove_vias']}
    board = [t for t in base['tracks'] if CP.tkey(t) not in rk] + list(rip.get('tracks', []))
    vias = [dict(v, span=CP.vspan(v)) for v in base['vias'] if CP.vkey(v) not in rv] + \
           [dict(v, span=CP.vspan(v)) for v in plan['vias']]
    pads = base['pads']
    moved = 0
    for t in plan['tracks']:
        for e in ((t['x1'], t['y1']), (t['x2'], t['y2'])):
            x, y = e
            if any(p['net'] == t['net'] and (not p['layers'] or t['layer'] in p['layers']) and
                   PS.C.pad_point(p, x, y) <= PS.EPS for p in pads):
                continue
            if any(v['net'] == t['net'] and t['layer'] in v['span'] and
                   ((v['x'] - x) ** 2 + (v['y'] - y) ** 2) ** 0.5 <= v['size'] / 2 + PS.EPS for v in vias):
                continue
            others = [o for o in board + plan['tracks'] if o is not t and o['net'] == t['net'] and o['layer'] == t['layer']]
            if any(min(((o['x1'] - x) ** 2 + (o['y1'] - y) ** 2) ** 0.5, ((o['x2'] - x) ** 2 + (o['y2'] - y) ** 2) ** 0.5)
                   <= PS.JOIN for o in others):
                continue
            for o in others:
                d = PS.seg_d(x, y, o)
                if PS.EPS < d <= o['w'] / 2 + PS.EPS:
                    dx, dy = o['x2'] - o['x1'], o['y2'] - o['y1']
                    L2 = dx * dx + dy * dy
                    k = ((x - o['x1']) * dx + (y - o['y1']) * dy) / L2
                    nx, ny = round(o['x1'] + k * dx, 4), round(o['y1'] + k * dy, 4)
                    for u in plan['tracks']:              # every plan end at that point moves with it
                        if u['net'] == t['net'] and u['layer'] == t['layer']:
                            for a, b in (('x1', 'y1'), ('x2', 'y2')):
                                if abs(u[a] - x) < 1e-6 and abs(u[b] - y) < 1e-6:
                                    u[a], u[b] = nx, ny
                    moved += 1
                    print('snapped %s %s end (%.4f, %.4f) -> (%.4f, %.4f) onto (%.4f,%.4f)-(%.4f,%.4f)' % (
                        t['net'], t['layer'], x, y, nx, ny, o['x1'], o['y1'], o['x2'], o['y2']))
                    break
    return moved


def main():
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    base, rip, rp, out = sys.argv[1:5]
    R = json.load(open(rip))
    P = json.load(open(rp))
    if R.get('moves'):
        sys.exit('rip.json carries moves: compose against base_cur instead, or clear them')
    snap_tjunctions(json.load(open(base)), R, P)
    keys = {CP.tkey(t) for t in P['tracks']}
    vkeys = {CP.vkey(v) for v in P['vias']}
    add_t = [t for t in R.get('tracks', []) if CP.tkey(t) not in keys]
    add_v = [v for v in R.get('vias', []) if CP.vkey(v) not in vkeys]
    merged = dict(P)
    merged['tracks'] = add_t + list(P['tracks'])
    merged['vias'] = add_v + list(P['vias'])
    mp = out + '.merged_route.json'
    json.dump(merged, open(mp, 'w', newline='\n'), indent=1)
    print('merged %d kept pieces + %d vias from %s into the router plan -> %s' % (len(add_t), len(add_v), rip, mp))
    sys.argv = [sys.argv[0], base, rip, mp, out]
    CP.main()


if __name__ == '__main__':
    main()

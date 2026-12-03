"""Hole C (48.26, 2.54) Level 1 fastener keepout fix on Asar Rev 2 (2026-12-02).

    python build.py            (run in this folder; reads ../model_base.json and comps_base.json only)

Start = ../model_base.json (byte-identical to a fresh route_model.py read of the saved board 9909beed). Moves R80 and
R82 (the 33R LD0 blue/green anode resistors, R0402) from the Top pocket beside hole C to the Bottom band under LD0,
between the X2 1x16 header housing and X3; deletes their Top edge runs and the two 4-high VCC3V3 in-pad stacks;
feeds each moved VCC3V3 pad with one L5-Bottom laser in the pad; joins each anode to LD0 with one tented through via.
R81 (330R, red) stays on Top. Writes, in this folder:
  parts.json        part moves (pad centres board-relative, rot in this board's convention: Bottom rot 0 = pad 1 west,
                    rot 90 = pad 1 south, as R102/C12 and R103/C8 on the saved board)
  model_parts.json  start + part moves (route_model format)
  plan.json         copper delta in emit_copper format (remove / remove_vias copied exactly from the start model)
  model_placed.json model_parts + plan
  comps_after.json  comps_base.json (comps_from_board.py read of 9909beed) with R80/R82 side and rotation patched
  silk.json         silk operations (none: see NOTES.md)
  region.json       bounding box of everything this plan touches
"""
import copy
import json
import math

BASE = '../model_base.json'
COMPS = 'comps_base.json'
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
W = 0.0762                              # width the LED nets already use
THRU = dict(size=0.35, hole=0.20)       # the board's only through via (109 on 9909beed)
LASER = dict(size=0.30, hole=0.15)      # the board's L5-Bottom laser (e.g. VCC3V3 at 36.375, 6.875 in C12-2)

# ---------------------------------------------------------------- part moves (R0402: pads +-0.65 on the long axis)
MOVES = {
    'R80': dict(layer='Bottom', rot=90, centre=(40.85, 3.90)),   # pad 1 VCC3V3 (40.85, 3.25), pad 2 N$LD0B (40.85, 4.55)
    'R82': dict(layer='Bottom', rot=0, centre=(38.40, 3.95)),    # pad 1 VCC3V3 (37.75, 3.95), pad 2 N$LD0G (39.05, 3.95)
}

# ---------------------------------------------------------------- copper to delete (matched exactly, once each)
RM_TRACKS = [
    # N$LD0G: all ten Top segments LD0-5 -> R82-2 (the y 3.5 edge run and the 2026-12-01 NPTH re-lay 0.28 from the wall)
    ('N$LD0G', 'Top Layer', 39.275, 3.8, 39.925, 3.5), ('N$LD0G', 'Top Layer', 39.925, 3.5, 46.3, 3.5),
    ('N$LD0G', 'Top Layer', 46.3, 3.5, 46.35, 3.525), ('N$LD0G', 'Top Layer', 46.35, 3.525, 46.85, 4.025),
    ('N$LD0G', 'Top Layer', 46.85, 4.025, 47.75, 4.025), ('N$LD0G', 'Top Layer', 47.75, 4.025, 47.835, 4.11),
    ('N$LD0G', 'Top Layer', 47.835, 4.11, 48.45, 4.11), ('N$LD0G', 'Top Layer', 48.45, 4.11, 48.525, 4.185),
    ('N$LD0G', 'Top Layer', 48.525, 4.185, 48.525, 4.75), ('N$LD0G', 'Top Layer', 48.525, 4.75, 49.2, 5.425),
    # N$LD0B: seven Top segments from the end of the LD0-1 stub to R80-2 (the stub (39.275,5.25)-(39.45,5.175) stays)
    ('N$LD0B', 'Top Layer', 39.45, 5.175, 40.35, 4.275), ('N$LD0B', 'Top Layer', 40.35, 3.669, 40.35, 4.275),
    ('N$LD0B', 'Top Layer', 40.35, 3.669, 46.244, 3.669), ('N$LD0B', 'Top Layer', 46.25, 3.675, 46.325, 3.75),
    ('N$LD0B', 'Top Layer', 46.325, 3.75, 46.325, 4.075), ('N$LD0B', 'Top Layer', 46.325, 4.075, 46.35, 4.1),
    ('N$LD0B', 'Top Layer', 46.35, 4.1, 46.475, 4.3),
]
RM_STACKS = [('VCC3V3', 48.05, 4.69), ('VCC3V3', 49.2, 4.125)]   # R80-1 / R82-1 in-pad Top-L2, L2-L3, L3-L4, L4-L5

# ---------------------------------------------------------------- copper to add
ADD_VIAS = [
    dict(net='N$LD0G', x=39.75, y=3.95, frm='Top Layer', to='Bottom Layer', **THRU),     # TV_G, tented, in no pad
    dict(net='N$LD0B', x=40.075, y=4.55, frm='Top Layer', to='Bottom Layer', **THRU),    # TV_B, tented, in no pad
    dict(net='VCC3V3', x=37.75, y=3.95, frm='L5-VCC3V3', to='Bottom Layer', **LASER),    # in R82-1, into the L5 pour
    dict(net='VCC3V3', x=40.85, y=3.25, frm='L5-VCC3V3', to='Bottom Layer', **LASER),    # in R80-1, into the L5 pour
]
ADD_TRACKS = [
    ('N$LD0G', 'Top Layer', 39.2, 3.95, 39.75, 3.95),          # LD0-5 -> TV_G
    ('N$LD0G', 'Bottom Layer', 39.05, 3.95, 39.75, 3.95),      # TV_G -> R82-2 centre
    ('N$LD0B', 'Top Layer', 39.45, 5.175, 39.7, 5.175),        # LD0-1 stub end -> east, 0.21 clear of LD0-3
    ('N$LD0B', 'Top Layer', 39.7, 5.175, 40.075, 4.8),         # 45 deg, 0.28 clear of LD0-3's corner
    ('N$LD0B', 'Top Layer', 40.075, 4.8, 40.075, 4.55),        # -> TV_B
    ('N$LD0B', 'Bottom Layer', 40.075, 4.55, 40.85, 4.55),     # TV_B -> R80-2 centre
]


def r4(v):
    return round(v, 4)


def pad_xy(centre, rot, pad):
    """R0402 pad centre: pad 1 at (-0.65, 0), pad 2 at (+0.65, 0), turned by rot (same rule on both sides here)."""
    off = -0.65 if pad == '1' else 0.65
    a = math.radians(rot)
    return r4(centre[0] + off * round(math.cos(a))), r4(centre[1] + off * round(math.sin(a)))


def main():
    S = json.load(open(BASE))
    # ---- parts
    parts, M = [], copy.deepcopy(S)
    for ref, mv in MOVES.items():
        old = [p for p in M['pads'] if p['ref'] == ref]
        assert len(old) == 2 and all(p['layers'] == ['Top Layer'] for p in old), ref
        frm_rot = {'R80': 180, 'R82': 90}[ref]
        rec = {'ref': ref,
               'from': {'layer': 'Top', 'rot': frm_rot, 'pads': {p['pad']: [p['x'], p['y']] for p in sorted(old, key=lambda p: p['pad'])}},
               'to': {'layer': mv['layer'], 'rot': mv['rot'], 'pads': {}},
               'nets': {p['pad']: p['net'] for p in old},
               'footprint': 'R0402', 'NameOn': False, 'CommentOn': False}
        for p in old:
            x, y = pad_xy(mv['centre'], mv['rot'], p['pad'])
            long_w, cross_h = sorted((p['w'], p['h']))            # 0.70 along the axis, 0.90 across
            horiz = mv['rot'] % 180 == 0
            p['x'], p['y'] = x, y
            p['w'], p['h'] = (long_w, cross_h) if horiz else (cross_h, long_w)
            p['layers'] = [mv['layer'] + ' Layer']
            rec['to']['pads'][p['pad']] = [x, y]
        rec['to']['pads'] = dict(sorted(rec['to']['pads'].items()))
        parts.append(rec)
    json.dump(parts, open('parts.json', 'w'), indent=1)
    json.dump(M, open('model_parts.json', 'w'))

    # ---- copper delta, removals matched exactly once in the START model
    def hits_t(net, layer, x1, y1, x2, y2):
        def eq(a, b):
            return abs(a - b) < 1e-6
        return [t for t in S['tracks'] if t['net'] == net and t['layer'] == layer and (
            (eq(t['x1'], x1) and eq(t['y1'], y1) and eq(t['x2'], x2) and eq(t['y2'], y2)) or
            (eq(t['x1'], x2) and eq(t['y1'], y2) and eq(t['x2'], x1) and eq(t['y2'], y1)))]
    rm = []
    for r in RM_TRACKS:
        h = hits_t(*r)
        assert len(h) == 1, (r, len(h))
        rm.append(h[0])
    rmv = []
    for net, x, y in RM_STACKS:
        h = [v for v in S['vias'] if v['net'] == net and abs(v['x'] - x) < 1e-6 and abs(v['y'] - y) < 1e-6]
        assert len(h) == 4 and sorted(len(v['span']) for v in h) == [2, 2, 2, 2], (net, x, y, h)
        rmv += h
    # no other object of the start model sits on a removed via point (a stack is removed whole)
    for v in rmv:
        assert sum(1 for w in S['vias'] if abs(w['x'] - v['x']) < 1e-6 and abs(w['y'] - v['y']) < 1e-6) == 4
    vias = [dict(net=v['net'], x=v['x'], y=v['y'], size=v['size'], hole=v['hole'], **{'from': v['frm'], 'to': v['to']})
            for v in ADD_VIAS]
    tracks = [dict(net=n, layer=L, w=W, x1=a, y1=b, x2=c, y2=d) for n, L, a, b, c, d in ADD_TRACKS]
    plan = {'remove': rm, 'remove_vias': rmv, 'tracks': tracks, 'vias': vias}
    json.dump(plan, open('plan.json', 'w'), indent=1)

    # ---- placed model = parts model + delta (object identity, not rounding, decides what is removed)
    P = copy.deepcopy(M)
    rmid = [json.dumps(t, sort_keys=True) for t in rm]
    P['tracks'] = [t for t in P['tracks'] if json.dumps(t, sort_keys=True) not in rmid] + tracks
    rvid = [json.dumps(v, sort_keys=True) for v in rmv]
    P['vias'] = [v for v in P['vias'] if json.dumps(v, sort_keys=True) not in rvid]
    for v in vias:
        i0, i1 = STACK.index(v['from']), STACK.index(v['to'])
        P['vias'].append(dict(net=v['net'], x=v['x'], y=v['y'], size=v['size'], hole=v['hole'], span=STACK[i0:i1 + 1]))
    assert len(P['tracks']) == len(S['tracks']) - len(rm) + len(tracks)
    assert len(P['vias']) == len(S['vias']) - len(rmv) + len(vias)
    json.dump(P, open('model_placed.json', 'w'))

    # ---- comps for the body gates
    D = json.load(open(COMPS))
    for c in D['comps']:
        if c['ref'] in MOVES:
            c['layer'] = MOVES[c['ref']]['layer'].upper()
            c['rot'] = float(MOVES[c['ref']]['rot'])
    json.dump(D, open('comps_after.json', 'w'))

    # ---- silk: nothing to do (R80/R82 NameOn/CommentOn FALSE; the R0402 footprint has no overlay primitive;
    #      no visible Bottom silk in the new band; no Top silk object belongs to the removed copper)
    json.dump([], open('silk.json', 'w'))

    # ---- touched region (part pads old and new, removed and added copper)
    xs, ys = [], []
    for rec in parts:
        for s in ('from', 'to'):
            for x, y in rec[s]['pads'].values():
                xs += [x - 0.45, x + 0.45]
                ys += [y - 0.45, y + 0.45]
    for t in rm + tracks:
        xs += [t['x1'], t['x2']]
        ys += [t['y1'], t['y2']]
    for v in rmv + plan['vias']:
        xs += [v['x'] - v['size'] / 2, v['x'] + v['size'] / 2]
        ys += [v['y'] - v['size'] / 2, v['y'] + v['size'] / 2]
    bb = [r4(min(xs)), r4(min(ys)), r4(max(xs)), r4(max(ys))]
    json.dump({'bbox_x0_y0_x1_y1': bb, 'layers': 'Top, L2 (antipads / repour), L3, L4 (removed stack lands), '
               'L5 (antipads / repour), Bottom'}, open('region.json', 'w'), indent=1)
    print('parts:', ', '.join('%s %s rot %s -> %s rot %s' % (p['ref'], p['from']['layer'], p['from']['rot'],
                                                              p['to']['layer'], p['to']['rot']) for p in parts))
    print('plan: remove %d tracks, %d vias; add %d tracks, %d vias' % (len(rm), len(rmv), len(tracks), len(vias)))
    print('board then: %d tracks, %d vias, %d pads' % (len(P['tracks']), len(P['vias']), len(P['pads'])))
    print('touched region bbox', bb)


if __name__ == '__main__':
    main()

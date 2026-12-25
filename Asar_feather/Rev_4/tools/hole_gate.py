"""Hole gate for routing plans (2026-11-06; drilled pads added 2026-11-30). route_check judges copper, not drills, and missed
five GND vias stacked inside a through via on a trial. Two holes that drill through the same dielectric must keep the board's
Hole To Hole rule (HoleToHoleClearance 0.24, NETSCOPE AnyNet), edge to edge. Stacked lasers pass: they meet on one copper
layer and share no dielectric.

Drilled pads (PTH and NPTH) are full-span holes and are judged against every via of ANY net (the rule is AnyNet, so a GND
via next to a GND PTH drill counts). Plated slots (X1 MH1/MH2, 0.50 x 1.20 mm along x, docs/x1_microb.md) are modelled as
stadiums; any other drilled pad as a round hole of its drill. Pad-to-pad hole pairs are footprint geometry and not judged.

    python tools/hole_gate.py <plan.json> <model.json> [--pads model_with_pads.json] [--rule 0.24]

The model must carry 'pads' or --pads must name a model that does (e.g. hole_in.json has vias only: pass
--pads model_parts.json); otherwise the gate stops with exit 2 instead of passing blind.
Reports every offending pair and exits 1 if there is one. The committed plan and the plan with five stacked vias are the
controls: 0 and 5 pairs; tools/gate_tests/ holds the drilled-pad controls."""
import json
import math
import sys
from collections import defaultdict

SPAN = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
LONG = {'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3'}
FULL = set(range(len(SPAN) - 1))
# plated slots: (ref, pad) -> (slot width, slot length, axis); from docs/x1_microb.md (verified from the saved library)
SLOTS = {('X1', 'MH1'): (0.50, 1.20, 'x'), ('X1', 'MH2'): (0.50, 1.20, 'x')}


def dielectrics(v):
    if v.get('from') and v.get('to'):
        a, b = SPAN.index(v['from']), SPAN.index(v['to'])
    else:
        ix = [SPAN.index(l) for l in v['span']]
        a, b = min(ix), max(ix)
    return set(range(min(a, b), max(a, b)))


def seg_dist(ax, ay, bx, by, px, py):
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(ax + t * dx - px, ay + t * dy - py)


def pad_hole_gap(p, x, y, r):
    """edge-to-edge distance from a round hole (centre x, y, radius r) to the drilled hole of pad p"""
    s = SLOTS.get((p['ref'], p['pad']))
    if s:
        w, L, axis = s
        h = (L - w) / 2
        ax, ay, bx, by = (p['x'] - h, p['y'], p['x'] + h, p['y']) if axis == 'x' else (p['x'], p['y'] - h, p['x'], p['y'] + h)
        return seg_dist(ax, ay, bx, by, x, y) - w / 2 - r
    return math.hypot(p['x'] - x, p['y'] - y) - p['drill'] / 2 - r


def pairs(plan, model, rule, pads=None):
    vias = model.get('vias', []) + plan['vias']
    grid = defaultdict(list)
    for i, v in enumerate(vias):
        grid[(int(v['x'] // 1), int(v['y'] // 1))].append(i)
    bad = []
    for i, v in enumerate(vias):
        cx, cy = int(v['x'] // 1), int(v['y'] // 1)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for j in grid.get((cx + dx, cy + dy), ()):
                    if j <= i:
                        continue
                    w = vias[j]
                    if not dielectrics(v) & dielectrics(w):
                        continue
                    d = math.hypot(v['x'] - w['x'], v['y'] - w['y'])
                    g = d - (v['hole'] + w['hole']) / 2
                    if g < rule:
                        bad.append((round(g, 4), v, w))
    for p in pads or ():
        if not p['drill'] > 0:
            continue
        reach = max(p['drill'], max(SLOTS.get((p['ref'], p['pad']), (0, 0, 0))[:2])) / 2 + rule + 0.5
        for v in vias:
            if abs(v['x'] - p['x']) > reach or abs(v['y'] - p['y']) > reach:
                continue
            g = pad_hole_gap(p, v['x'], v['y'], v['hole'] / 2)
            if g < rule:
                bad.append((round(g, 4), v, dict(net=p['net'] or '(NPTH)' if not p.get('plated') else p['net'],
                                                 x=p['x'], y=p['y'], hole=p['drill'],
                                                 pad='%s-%s %s' % (p['ref'], p['pad'], 'PTH' if p.get('plated') else 'NPTH'))))
    return bad


def show(b):
    g, v, w = b
    left = '%.4f %s %.3f,%.3f %s>%s %.2f' % (g, v['net'], v['x'], v['y'], (v.get('from') or v['span'][0])[:3],
                                            (v.get('to') or v['span'][-1])[:3], v['hole'])
    if 'pad' in w:
        return left + ' | pad %s [%s] %.3f,%.3f drill %.2f' % (w['pad'], w['net'], w['x'], w['y'], w['hole'])
    return left + ' | %s %.3f,%.3f %s>%s %.2f' % (w['net'], w['x'], w['y'], (w.get('from') or w['span'][0])[:3],
                                                (w.get('to') or w['span'][-1])[:3], w['hole'])


if __name__ == '__main__':
    a = sys.argv[1:]
    rule = 0.24
    if '--rule' in a:
        i = a.index('--rule')
        rule = float(a[i + 1])
        del a[i:i + 2]
    pads_src = None
    if '--pads' in a:
        i = a.index('--pads')
        pads_src = a[i + 1]
        del a[i:i + 2]
    plan, model = json.load(open(a[0])), json.load(open(a[1]))
    pads = json.load(open(pads_src))['pads'] if pads_src else model.get('pads')
    if pads is None:
        print('hole_gate: the model has no pads and no --pads was given: drilled pads cannot be judged (pass --pads <model.json>)')
        sys.exit(2)
    bad = pairs(plan, model, rule, pads)
    neg = [b for b in bad if b[0] < 0]
    npad = sum(1 for b in bad if 'pad' in b[2])
    print('%d pairs under %.3f mm edge to edge in the same dielectric (%d via-via, %d via-drilled pad of %d drilled pads), '
          '%d of them overlapping' % (len(bad), rule, len(bad) - npad, npad, sum(1 for p in pads if p['drill'] > 0), len(neg)))
    for b in sorted(bad, key=lambda x: x[0])[:12]:
        print('  ', show(b))
    print('PASS' if not bad else 'FAIL')
    sys.exit(1 if bad else 0)

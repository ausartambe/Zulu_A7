"""Release gate: component bodies must not collide (2026-11-19, ported from Zulu_A7_no_pmod/Rev_2). READ-ONLY on the board.

    python tools/release_body_gate.py [--pcb PcbDoc] [--gap 0.10]

Altium's batch DRC said nothing about parts sitting on each other (the 2026-11-18 board pictures showed BTN against
X5's housing and U8's body over C151's pad), so every release runs this gate as well. It re-reads the saved PcbDoc
with KiCad's Altium reader (tools/route_model.py for the pads, tools/comps_from_board.py for side, rotation and
footprint of every part), builds each body with tools/body_check.py (datasheet sizes, the connector outlines in
tools/body_mech.json, X2 as two bottom-side header housings) and checks every pair on each side.

FAIL (exit 1, and the release scripts stop):
  * two bodies overlap, at nominal or at maximum package tolerance (body_body < 0, body_body_max < 0);
  * a body lies over another part's pad (body_pad < 0);
  * a part's footprint has no body model (not in body_check.BODY, not in body_mech.json, not exempt below), so a new
    part cannot slip through unchecked;
  * a connector in body_mech.json (X1, X3, X4, X5) has changed side, rotation or footprint since its outline was
    derived (body_check.mech_mismatch). On Rev 3 that is also the stop for a board that still carries the Hirose
    DM3D-SF at X3: the table expects the Molex 503398-1892, Bottom, rot 270;
  * Level 1 (docs/mounting_holes.md, until Rev 2 checked by hand, in this gate since Rev 3, 2026-12-16): outer copper
    or a part body within r 2.50 mm of one of the four 2.5 mm mounting holes, on that side (level1()). One dated
    exception, HOLE_EXCEPTION: the owner chose the Molex socket on 2026-12-16 knowing that X3's own pads and body come
    closer at holes C and D on the Bottom; they must still keep HOLE_EXCEPTION['floor'].
WARN (reported, release continues): bodies or body-to-pad closer than --gap but not touching, and a maximum-tolerance
body over another part's pad where the nominal body clears it (body_pad_max).

tools/generate_pcbway_assembly.py and tools/package_fabrication_release.py call gate() before writing anything, and
take the fastener diameters they state from mounting_holes(), computed from the same two files gate() just wrote.
"""
import argparse
import json
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import body_check  # noqa: E402

PCB = os.path.join(ROOT, 'Asar_feather.PrjPcb', 'asar_feather.PcbDoc')
KICAD_PY = os.environ.get('KICAD_PYTHON', r'C:\Program Files\KiCad\10.0\bin\python.exe')
OUT = os.path.join(HERE, 'route', 'body_gate')
# footprints with no body by design: the Creative Commons artwork (off the board) and the JTAG test pads JP3/JP4
EXEMPT = {'CC_BY', 'CC_CC', 'CC_COPYRIGHT', 'CC_SA', 'TP-1X03-SMD'}

# Level 1: the fastener keepout at X2's four non-plated holes (board frame, mm)
HOLES = {'A': (2.54, 2.54), 'B': (2.54, 20.32), 'C': (48.26, 2.54), 'D': (48.26, 20.32)}
HOLE_DRILL = 2.50
HOLE_KEEP = 2.50              # no outer copper and no body closer to a hole centre than this: 5.0 mm round hardware
# X2's header housing on the Bottom (fitted by the customer): 2.54 nominal, 2.39 at the header length tolerance
# (docs/mounting_holes.md), so 4.7 mm round hardware there
HEADER_NEAR, HEADER_DIA = 2.60, 4.7
HARDWARE_CLEAR = 0.20         # mm left between a fastener and the excepted part (its copper or its largest body)
HOLE_EXCEPTION = {
    'ref': 'X3', 'pattern': 'MOLEX-503398-1892', 'side': 'Bottom', 'holes': ('C', 'D'), 'floor': 2.00,
    'date': '2026-12-16',
    'reason': 'owner decision: X3 becomes the push-push Molex 503398-1892, whose 13.1 mm housing and shell pads do not '
              'fit between holes C and D outside r 2.50'}


def _kicad(script, *args, env=None):
    e = dict(os.environ, **(env or {}))
    r = subprocess.run([KICAD_PY, script, *args], env=e, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError('%s failed:\n%s' % (os.path.basename(script), r.stderr[-2000:]))


def _box_dist(b, x, y):
    return math.hypot(max(b[0] - x, 0, x - b[2]), max(b[1] - y, 0, y - b[3]))


def _seg_dist(t, x, y):
    ex, ey = t['x2'] - t['x1'], t['y2'] - t['y1']
    n = ex * ex + ey * ey
    u = 0.0 if n == 0 else max(0.0, min(1.0, ((x - t['x1']) * ex + (y - t['y1']) * ey) / n))
    return math.hypot(x - t['x1'] - u * ex, y - t['y1'] - u * ey)


def level1(M, D):
    """(fails, holes): the Level 1 keepout at the four mounting holes, on the outer copper (pads, tracks, via lands) and
    the bodies (nominal and maximum) of the board read into M / D. holes[name][side] = {'near': (mm, what) the nearest
    outer copper or body, 'x3': mm of the excepted part or None, 'dia': the largest round fastener, spacer or washer,
    mm}. dia is 5.0 (the keepout itself), 4.7 where X2's header housing stands beside the hole on the Bottom, and on
    the excepted faces what leaves HARDWARE_CLEAR to X3's pads and largest housing, rounded down to 0.1 mm."""
    fails, holes, X = [], {}, HOLE_EXCEPTION
    got = [(p['x'], p['y']) for p in M['pads'] if p['ref'] == 'X2' and p['drill'] > 0 and not p['plated'] and
           abs(p['drill'] - HOLE_DRILL) < 0.01]
    for n, (hx, hy) in HOLES.items():
        if sum(math.hypot(x - hx, y - hy) < 0.01 for x, y in got) != 1 or len(got) != len(HOLES):
            fails.append('mounting hole %s: no single 2.5 mm non-plated X2 hole at (%.2f, %.2f) (holes read: %s)' % (
                n, hx, hy, got))
    pattern = {c['ref']: c['pattern'] for c in D['comps']}
    granted = pattern.get(X['ref']) == X['pattern']
    bodies = body_check.build(M, D)
    for n, (hx, hy) in HOLES.items():
        holes[n] = {}
        for side, layer in (('Top', 'Top Layer'), ('Bottom', 'Bottom Layer')):
            near = []                                   # (distance, what, the part it belongs to or '')
            for p in M['pads']:
                if layer in (p['layers'] or body_check.STACK) and (p['plated'] or p['drill'] == 0):
                    b = (p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2)
                    d = (math.hypot(p['x'] - hx, p['y'] - hy) - p['w'] / 2
                         if p['shape'] == 'circle' and p['w'] == p['h'] else _box_dist(b, hx, hy))
                    near.append((d, 'pad %s-%s (%s)' % (p['ref'], p['pad'], p['net'] or 'no net'), p['ref']))
            for v in M['vias']:
                if layer in v['span']:
                    near.append((math.hypot(v['x'] - hx, v['y'] - hy) - v['size'] / 2,
                                 'via %s (%.3f, %.3f)' % (v['net'], v['x'], v['y']), ''))
            for t in M['tracks']:
                if t['layer'] == layer:
                    near.append((_seg_dist(t, hx, hy) - t['w'] / 2, 'track %s' % t['net'], ''))
            header = False
            for ref, part in bodies[side].items():
                for b in part['body'] + part['bodyt']:
                    d = _box_dist(b, hx, hy)
                    near.append((d, 'body %s' % ref, ref))
                    header = header or (ref.startswith('X2[') and d < HEADER_NEAR)
            near.sort()
            own = [d for d, _, ref in near if ref == X['ref'] and granted and side == X['side'] and n in X['holes']]
            for d, what, ref in near:
                if d >= HOLE_KEEP:
                    break
                if own and ref == X['ref']:
                    if d < X['floor']:
                        fails.append('mounting hole %s %s: %s at %.3f mm, closer than the %.2f mm the %s exception for '
                                     '%s allows' % (n, side, what, d, X['floor'], X['date'], X['ref']))
                    continue
                fails.append('mounting hole %s %s: %s at %.3f mm, inside the %.2f mm fastener keepout' % (
                    n, side, what, d, HOLE_KEEP))
            x3 = own[0] if own and own[0] < HOLE_KEEP else None
            dia = HEADER_DIA if header else 2 * HOLE_KEEP
            if x3 is not None:
                dia = min(dia, math.floor(20 * (x3 - HARDWARE_CLEAR) + 1e-6) / 10)
            holes[n][side] = {'near': (round(near[0][0], 3), near[0][1]), 'x3': None if x3 is None else round(x3, 3),
                              'dia': dia}
    return fails, holes


def mounting_holes(out=None):
    """level1()'s fastener table from the model.json / comps.json that gate() wrote into out (default OUT); refuses if
    the keepout fails. The excepted holes get one common diameter, the smaller, which is what the notes state."""
    fails, holes = level1(*(json.load(open(os.path.join(out or OUT, n))) for n in ('model.json', 'comps.json')))
    if fails:
        raise RuntimeError('mounting-hole keepout failed: %s' % '; '.join(fails)[:600])
    side = HOLE_EXCEPTION['side']
    tight = [n for n in holes if holes[n][side]['x3'] is not None]
    for n in tight:
        holes[n][side]['dia'] = min(holes[m][side]['dia'] for m in tight)
    return holes


def _and(names):
    return ' and '.join([', '.join(names[:-1]), names[-1]] if len(names) > 1 else names)


def hardware_text(holes):
    """The fastener rule as one sentence for the notes of both packages, every number from mounting_holes()."""
    def faces(side):
        by = {}
        for n in sorted(holes):
            by.setdefault(holes[n][side]['dia'], []).append(n)
        return ', '.join('%.1f mm at %s' % (d, _and(by[d])) for d in sorted(by, reverse=True))
    x = {n: holes[n]['Bottom']['x3'] for n in sorted(holes) if holes[n]['Bottom']['x3'] is not None}
    text = ('Screw heads, washers, spacers and support pins at the four %.2f mm holes (top view, mm: %s): round, no hex, '
            'largest diameter on the top side %s, on the bottom side %s' % (
                HOLE_DRILL, ', '.join('%s %.2f/%.2f' % ((n,) + HOLES[n]) for n in sorted(HOLES)), faces('Top'),
                faces('Bottom')))
    if x:
        text += (' (the pads of %s are %s mm from the centres of %s on the bottom side)' % (
            HOLE_EXCEPTION['ref'], _and(['%.2f' % d for d in x.values()]), _and(list(x))))
    return text + '. Do not drill the holes out.'


def gate(pcb=PCB, gap=0.10, out=OUT, quiet=False):
    """Returns (failures, warnings) as lists of strings; raises RuntimeError if a FAIL is found."""
    os.makedirs(out, exist_ok=True)
    model, comps = os.path.join(out, 'model.json'), os.path.join(out, 'comps.json')
    _kicad(os.path.join(HERE, 'route_model.py'), env={'ASAR_PCB': pcb, 'ASAR_MODEL': model})
    _kicad(os.path.join(HERE, 'comps_from_board.py'), comps, env={'ASAR_PCB': pcb})
    M, D = json.load(open(model)), json.load(open(comps))
    fails, warns = list(body_check.mech_mismatch(D)), []
    for c in D['comps']:
        p = c['pattern']
        if p in body_check.BODY or c['ref'] in D['mech'] or p in EXEMPT or p in body_check.SPECIAL:
            continue
        fails.append('%s: footprint %s has no body model (add it to body_check.BODY or tools/body_mech.json)' % (c['ref'], p))
    worst = {}
    for r in body_check.check(body_check.build(M, D), None, gap):
        k = r[:4]
        if k not in worst or r[5] < worst[k][5]:
            worst[k] = r
    for side, kind, a, b, pad, g in sorted(worst.values(), key=lambda r: r[5]):
        what = '%-6s %-13s %-10s %-10s %-4s %7.3f mm' % (side, kind, a, b, pad, g)
        (fails if g < 0 and kind != 'body_pad_max' else warns).append(what)
    bad, holes = level1(M, D)
    fails += bad
    if not quiet:
        for n, s in sorted(holes.items()):
            for side in ('Top', 'Bottom'):
                r = s[side]
                print('BODY GATE hole %s %-6s nearest %.3f mm %s; round hardware up to %.1f mm%s' % (
                    n, side, r['near'][0], r['near'][1], r['dia'], '' if r['x3'] is None else
                    ' (%s exception of %s: %s at %.3f mm)' % (HOLE_EXCEPTION['ref'], HOLE_EXCEPTION['date'],
                                                              HOLE_EXCEPTION['ref'], r['x3'])))
        for f in fails:
            print('BODY GATE FAIL', f)
        for w in warns:
            print('BODY GATE warn', w)
        print('BODY GATE: %d fail, %d warn (gap %.2f mm) on %s' % (len(fails), len(warns), gap, os.path.basename(pcb)))
    if fails:
        raise RuntimeError('component-body gate failed: %d overlap(s), unmodelled footprint(s) or mounting-hole '
                           'keepout violation(s); see the BODY GATE FAIL lines' % len(fails))
    return fails, warns


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--pcb', default=PCB)
    ap.add_argument('--gap', type=float, default=0.10)
    a = ap.parse_args()
    try:
        gate(a.pcb, a.gap)
    except RuntimeError as e:
        print(e)
        return 1
    print('BODY_GATE PASS')
    return 0


if __name__ == '__main__':
    sys.exit(main())

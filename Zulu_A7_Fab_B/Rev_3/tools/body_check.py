"""Component-body collision gate (2026-11-14; Fab B Rev 2 copy 2026-11-20).

The board carries no 3D bodies and the batch DRC never ran its Component Clearance rule, so 'DRC 0' said nothing about
parts sitting on each other (the 2026-11-14 audit found U4 on U1, R34 on U7, X2's 11-20 housing on U10 and X4's housing
over U2's south pins).  This gate models every body from datasheet sizes and checks a router model (route_model.py
output, or a judge result.json after a plan):

    python tools/body_check.py <model.json> [--refs U4,R34,...] [--gap 0.10]

Body model
  * a box of the datasheet body size (BODY, nominal and maximum) centred on the part's pad extent on its own side,
    turned with the part (the pad extent's long axis decides nothing: the rotation in comps.json does);
  * X1, X3, X4, J1: the footprint's own Mechanical body outline, kept as an offset from the pad extent (comps.json
    'mech', from tools/body_mech.json), so a moved connector keeps its body. FAB B REV 2 (2026-11-20): an entry is
    used only when the part on the board has the entry's 'pattern' (footprint); a part whose footprint differs gets
    no mech body and falls back to BODY, and release_body_gate.py fails it if BODY has no entry either. That keeps
    a swapped footprint (X4 JST-B2B -> JST-S2B) from inheriting a stale outline;
  * X2: one 2.54 mm wide header housing on the BOTTOM side (the assembly notes put them there) around each RUN of
    pads on the 2.54 mm pitch, the run ending where a landing interrupts the row (x2_runs()). Fab B Rev 3: runs 1-9,
    10-20, 21-29 and 30-40 (1x9 + 1x11 strips per row, the X1 / X4 landings between pins 9/10 and 29/30); Rev 2's
    1-10, 11-20, 21-30 and 31-40 come out of the same rule.
Checks, per side, for every pair of parts (or every pair involving --refs):
  body_body       nominal bodies overlap, or come closer than --gap
  body_body_max   maximum-tolerance bodies overlap
  body_pad        a body (nominal) lies over, or within --gap of, another part's pad on the same side
Pads of a through-hole part count on both sides.  Exit status 1 if anything is reported.

Fab B Rev 2 copy (2026-11-20): from Zulu_A7_no_pmod/Rev_2/tools/body_check.py at 427960e. BODY is unchanged (J1, the
Pmod 2x6 header, is modelled by its Mechanical 7 outline in tools/body_mech.json; R26-R33 are R0201); only the
mech 'pattern' guard (mech_for) and this docstring are new.

Fab B Rev 3 (2026-12-09): X2's housings come from the pad runs (x2_runs) instead of fixed blocks of ten pins,
(pad - 1) // 10. With pins 10 and 30 back at x 26.67 the old rule built X2[1-10] from x 25.40 to 60.96, straight
across X1's slots (body_pad -2.004 mm on X1 MS1, a false release-gate FAIL). A row whose pins are not consecutive
or not on the pitch now raises ValueError instead of being modelled wrongly.
"""
import argparse
import collections
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
COMPS = os.path.join(HERE, 'route', 'illustration', 'comps.json')   # regenerate: route/illustration/comps_from_board.py
# pattern: nominal length along the footprint's x, width along its y, then the maximum-tolerance pair (mm)
BODY = {
    'R0201': (0.60, 0.30, 0.63, 0.33), 'C0201': (0.60, 0.30, 0.63, 0.33),
    'R0402': (1.00, 0.50, 1.05, 0.55), 'C0402': (1.00, 0.50, 1.05, 0.55),
    'C0603': (1.60, 0.80, 1.70, 0.90), 'IND0603': (1.60, 0.80, 1.75, 0.95), 'LED0603': (1.60, 0.80, 1.70, 0.90),
    'C0805': (2.00, 1.25, 2.10, 1.45), 'IND2520': (2.50, 2.00, 2.70, 2.20),
    'SOT23-5': (2.90, 1.60, 3.05, 1.75), 'QFN28-UFD-4X5': (4.00, 5.00, 4.10, 5.10),
    'SPI-8_SOIC_150': (3.90, 4.90, 4.00, 5.00), 'MSOP-8_3X3_P0.65': (3.00, 3.00, 3.10, 3.10), 'SOIC-8_208MIL': (5.28, 5.28, 5.38, 5.38),
    'TSOPII-54': (10.16, 22.22, 10.26, 22.42), 'FT2232HL-LQFP64': (10.0, 10.0, 10.2, 10.2),
    'FT2232HQ-QFN64': (9.0, 9.0, 9.1, 9.1),
    'XC7A35T-CPG236': (10.0, 10.0, 10.1, 10.1), '742C043': (1.60, 1.60, 1.75, 1.75), '742C083': (3.20, 1.60, 3.40, 1.75),
    '742C163': (6.40, 1.60, 6.55, 1.75), '32X25': (2.50, 3.20, 2.60, 3.30), 'EVERLIGHT-19-337': (1.60, 1.60, 1.70, 1.70),
    'PTS810': (4.20, 3.20, 4.30, 3.30),
}
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
# X2's bottom-side header housings (x2_runs): pin pitch, the step (in pitches) that marks a landing, and the housing
# margin around the pin centres (a 2.54 mm wide insulator, 2.54 mm per position)
X2_PITCH, X2_SPLIT, X2_MARGIN = 2.54, 1.5, 1.27


def ext(bs):
    return (min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs))


def gap(a, b):
    """Edge gap between two boxes; negative = overlap depth (the smaller of the two axes)."""
    dx = max(a[0] - b[2], b[0] - a[2])
    dy = max(a[1] - b[3], b[1] - a[3])
    if dx < 0 and dy < 0:
        return max(dx, dy)
    return math.hypot(max(dx, 0), max(dy, 0))


def load(model_path, comps_path=COMPS):
    return build(json.load(open(model_path)), json.load(open(comps_path)))


def mech_for(D, ref, pattern):
    """The body_mech.json entry for this part, or None when there is none or it belongs to another footprint."""
    m = D['mech'].get(ref)
    if m is None or m.get('pattern') != pattern:
        return None
    return m


def build(M, D):
    """M: a router model (only 'pads' is used); D: comps.json contents (rotations may be edited by the caller)."""
    C = {c['ref']: c for c in D['comps']}
    pads = collections.defaultdict(list)
    for p in M['pads']:
        if p.get('ref'):
            pads[p['ref']].append(p)

    def side(ref):
        return 'Top' if C[ref]['layer'] == 'TOP' else 'Bottom'

    def on(p, s):
        L = p['layers'] or STACK
        return ('Top Layer' if s == 'Top' else 'Bottom Layer') in L

    def pbox(p):
        return (p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2)
    parts = {s: {} for s in ('Top', 'Bottom')}
    for ref, ps in pads.items():
        if ref not in C:
            continue
        own = side(ref)
        for s in ('Top', 'Bottom'):
            pb = [(pbox(p), p) for p in ps if on(p, s)]
            body, bodyt = [], []
            if s == own and pb:
                e = ext([b for b, _ in pb])
                pat = C[ref]['pattern']
                m = mech_for(D, ref, pat)
                if m is not None:
                    o = m['off']
                    body = bodyt = [(e[0] + o[0], e[1] + o[1], e[2] + o[2], e[3] + o[3])]
                    # extra boxes (no-PMOD Rev 4, the 3M X3 lock-pin housing): (x0, y0, x1, y1) from the pad extent's
                    # min corner
                    for x0, y0, x1, y1 in m.get('extra', []):
                        body = bodyt = body + [(e[0] + x0, e[1] + y0, e[0] + x1, e[1] + y1)]
                elif pat in BODY:
                    L, W, Lt, Wt = BODY[pat]
                    if round(C[ref]['rot']) % 180 == 90:
                        L, W, Lt, Wt = W, L, Wt, Lt
                    cx, cy = (e[0] + e[2]) / 2, (e[1] + e[3]) / 2
                    body = [(cx - L / 2, cy - W / 2, cx + L / 2, cy + W / 2)]
                    bodyt = [(cx - Lt / 2, cy - Wt / 2, cx + Lt / 2, cy + Wt / 2)]
            if pb or body:
                parts[s][ref] = {'pads': pb, 'body': body, 'bodyt': bodyt}
    # X2: Bottom-side header housings, one per run of pads on the 2.54 mm pitch (Rev 3: 1-9, 10-20, 21-29, 30-40)
    if 'X2' in pads:
        for first, last, r in x2_runs(pads['X2']):
            xs, ys = [p['x'] for p in r], [p['y'] for p in r]
            h = (min(xs) - X2_MARGIN, min(ys) - X2_MARGIN, max(xs) + X2_MARGIN, max(ys) + X2_MARGIN)
            parts['Bottom']['X2[%d-%d]' % (first, last)] = {'pads': [], 'body': [h], 'bodyt': [h]}
    return parts


def x2_runs(pads, pitch=X2_PITCH, split=X2_SPLIT):
    """X2's header strips as the board has them (Fab B Rev 3, 2026-12-09): the pads grouped into rows (same
    coordinate across the row, to 0.01 mm), each row sorted along itself and cut wherever the step to the next pad is
    more than split x pitch (a landing for X1 or X4, not the next pin) -- the rule
    generate_jlcpcb_assembly.x2_pin_runs() holds the BOM to. Returns [(first pin, last pin, [pads])] sorted by first
    pin. Raises ValueError if a run's pin numbers are not consecutive or a step inside a run is not the pitch (a
    footprint this model does not describe). The old rule, (pad - 1) // 10, built Rev 3's 9 + 11 rows as one housing
    from pin 1 to pin 10 straight across the X1 landing."""
    xs, ys = [p['x'] for p in pads], [p['y'] for p in pads]
    along = 'x' if max(xs) - min(xs) >= max(ys) - min(ys) else 'y'
    across = 'y' if along == 'x' else 'x'
    rows = collections.defaultdict(list)
    for p in pads:
        rows[round(p[across], 2)].append(p)
    out = []
    for _, row in sorted(rows.items()):
        row.sort(key=lambda p: p[along])
        runs = [[row[0]]]
        for p in row[1:]:
            step = p[along] - runs[-1][-1][along]
            if step > split * pitch:
                runs.append([p])
            elif abs(step - pitch) > 0.01:
                raise ValueError('X2 pads %s and %s are %.3f mm apart: not the %.2f mm pitch'
                                 % (runs[-1][-1]['pad'], p['pad'], step, pitch))
            else:
                runs[-1].append(p)
        for run in runs:
            pins = sorted(int(p['pad']) for p in run)
            if pins != list(range(pins[0], pins[-1] + 1)):
                raise ValueError('X2 strip pins are not consecutive: %s' % pins)
            out.append((pins[0], pins[-1], run))
    return sorted(out, key=lambda r: r[0])


def check(parts, refs=None, min_gap=0.10):
    out = []
    for s, P in parts.items():
        names = sorted(P)
        if refs:
            pairs = [(a, b) for a in names if a.split('[')[0] in refs for b in names if b != a and
                     (b.split('[')[0] not in refs or b > a)]
        else:
            pairs = [(a, b) for i, a in enumerate(names) for b in names[i + 1:]]
        for a, b in pairs:
            if True:
                ba, bb = a.split('[')[0], b.split('[')[0]
                if ba == bb:
                    continue
                A, B = P[a], P[b]
                for x in A['body']:
                    for y in B['body']:
                        g = gap(x, y)
                        if g < min_gap:
                            out.append((s, 'body_body', a, b, '', round(g, 3)))
                for x in A['bodyt']:
                    for y in B['bodyt']:
                        g = gap(x, y)
                        if g < 0:
                            out.append((s, 'body_body_max', a, b, '', round(g, 3)))
                for X, Y, xn, yn in ((A, B, a, b), (B, A, b, a)):
                    for x in X['body']:
                        for pb, p in Y['pads']:
                            g = gap(x, pb)
                            if g < min_gap:
                                out.append((s, 'body_pad', xn, yn, p['pad'], round(g, 3)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('model')
    ap.add_argument('--refs', default='')
    ap.add_argument('--gap', type=float, default=0.10)
    ap.add_argument('--comps', default=COMPS)
    a = ap.parse_args()
    refs = set(r for r in a.refs.split(',') if r) or None
    res = check(load(a.model, a.comps), refs, a.gap)
    worst = {}
    for r in res:
        k = r[:4]
        if k not in worst or r[5] < worst[k][5]:
            worst[k] = r
    for r in sorted(worst.values(), key=lambda r: r[5]):
        print('%-6s %-13s %-10s %-10s %-5s %7.3f' % r)
    print('body_check: %d pair findings (gap < %.2f mm or max-tolerance overlap)' % (len(worst), a.gap))
    sys.exit(1 if worst else 0)


if __name__ == '__main__':
    main()

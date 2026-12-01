"""PROPOSED replacement for tools/pad_gate.py (review2, 2026-11-30). Not wired into any workflow.

Why: pad_gate.py computed the Euclidean copper gap g between two pad rectangles and then took web = g - e1 - e2.
That subtraction is exact only for openings grown with ROUND corners (copper Minkowski-summed with a disk). Altium
grows a rectangular pad's solder-mask opening to a SHARP rectangle (each side pushed out by e), so for two pads that
face each other diagonally (offset in x AND y) the true web is

    hypot(max(gx - e1 - e2, 0), max(gy - e1 - e2, 0))        (gx, gy = axis copper gaps)

which is smaller than hypot(gx, gy) - e1 - e2. R130-2/R133-1 (gx 0.120, gy 0.162): old 0.1016, true 0.0651 (Altium
0.065); R132-2/R133-1 (gx 0.160, gy 0.162): old 0.1277, true 0.0863 (Altium 0.086).

What this gate does instead:
  * every pad is an axis-aligned rounded rectangle: core half-extents + corner radius (rect: r = 0; round land:
    r = min(w, h) / 2), shape from vip_check's Gerber-proven pad_truth.json when the pad is there, else the model
    ('circle' -> round; U1 / U3 BGA lands round), so copper gap and mask web are exact for both shapes;
  * the mask opening of a rect pad is the SHARP rect grown by e; of a round land the radius grown by e;
  * e comes from the board's own SolderMaskExpansion rules read from Rules6 of the PcbDoc (InComponent(...) scopes,
    lowest PRIORITY number wins, 'All' as default), so SolderMaskExpansion_SeriesR / _C3 / _U2 / _U1 / _X3 are honoured;
  * Minimum Solder Mask Sliver is NETSCOPE AnyNet on this board: same-net pairs are judged too (pad_gate skipped them);
  * pads on the same outer side only (through-hole pads count on both sides);
  * copper clearance 0.0762 (Clearance, DifferentNets) on the exact shapes.
A web <= 0 (openings merge) is reported: for different nets it is a FAIL (no mask dam between two nets), for the
same net it is informational (Altium does not flag merged openings).

    python mask_gate.py <model.json> [REF ...] [--all] [--pcbdoc PcbDoc] [--truth pad_truth.json] [--no-rule NAME ...]

--all judges every pad pair on the board (calibration against an Altium DRC); --no-rule drops a named rule (to
reproduce the board as it was before that rule existed). Exit 1 on any failure.
"""
import argparse
import json
import math
import os
import re
import sys

import olefile

HERE = os.path.dirname(os.path.abspath(__file__))
REV2 = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', '..', '..'))
PCB = os.path.join(REV2, 'Asar_feather.PrjPcb', 'asar_feather.PcbDoc')
TRUTH = os.path.join(REV2, 'tools', 'route', 'thru_vip_noplug', 'pad_truth.json')
MIL = 0.0254
CLEAR = 0.0762
ROUND = ('U1', 'U3')


def mil(v):
    v = v.strip()
    return float(v[:-2]) if v.endswith('mm') else float(v[:-3] if v.endswith('mil') else v) * MIL


def read_rules(path):
    with olefile.OleFileIO(path) as f:
        d = f.openstream('Rules6/Data').read().decode('latin-1')
    out = []
    for r in d.split(chr(0)):
        if 'RULEKIND=' in r:
            out.append(dict(x.split('=', 1) for x in r.strip('|').split('|') if '=' in x))
    return out


def mask_rules(rules, drop=()):
    """[(priority, set_of_refs or None for All, expansion_mm)], plus the sliver limit."""
    exp, sliver = [], None
    for kv in rules:
        if kv.get('ENABLED') != 'TRUE' or kv.get('NAME') in drop:
            continue
        if kv['RULEKIND'] == 'MinimumSolderMaskSliver':
            sliver = mil(kv['MINSOLDERMASKWIDTH'])
        if kv['RULEKIND'] != 'SolderMaskExpansion':
            continue
        s = kv['SCOPE1EXPRESSION'].strip()
        if s == 'IsVia':
            continue                                    # vias: tented on this board
        if s == 'All':
            refs = None
        else:
            refs = set(re.findall(r"InComponent\('([^']+)'\)", s))
            rest = re.sub(r"InComponent\('[^']+'\)|\bOr\b|[()\s]", '', s)
            if rest:
                raise SystemExit('unsupported SolderMaskExpansion scope: %s' % s)
        exp.append((int(kv['PRIORITY']), refs, mil(kv['EXPANSION'])))
    exp.sort(key=lambda x: x[0])
    return exp, sliver


def expansion(exp, ref):
    for _, refs, e in exp:
        if refs is None or ref in refs:
            return e
    raise SystemExit('no SolderMaskExpansion rule matches ' + ref)


def load_truth(path):
    out = {}
    if path and os.path.exists(path):
        for e in json.load(open(path))['pads']:
            for side, s in e['sides'].items():
                out.setdefault((e['ref'], e['pad'], side), []).append((e['x'], e['y'], s['shape']))
    return out


class Pad(object):
    def __init__(self, p, side, truth, exp):
        self.p, self.side, self.ref, self.net = p, side, p['ref'], p['net']
        self.name = '%s-%s' % (p['ref'], p['pad'])
        cand = truth.get((p['ref'], p['pad'], side))
        if cand:
            shape = min(cand, key=lambda c: math.hypot(c[0] - p['x'], c[1] - p['y']))[2]
        else:
            shape = 'round' if (p['shape'] in ('circle', 'round') or p['ref'] in ROUND) else 'rect'
        self.shape = shape
        hx, hy = p['w'] / 2.0, p['h'] / 2.0
        r = min(hx, hy) if shape == 'round' else 0.0
        self.x, self.y = p['x'], p['y']
        self.cu = (hx - r, hy - r, r)                   # copper: core half-extents, corner radius
        self.e = expansion(exp, p['ref'])
        if shape == 'round':
            self.mk = (hx - r, hy - r, r + self.e)      # round grows its radius
        else:
            self.mk = (hx + self.e, hy + self.e, 0.0)   # rect grows to a SHARP rect


def rr_gap(a, A, b, B):
    """distance between two axis-aligned rounded rectangles (core half-extents + radius), < 0 = overlap (approx)"""
    gx = abs(a.x - b.x) - A[0] - B[0]
    gy = abs(a.y - b.y) - A[1] - B[1]
    if gx <= 0 and gy <= 0:
        return max(gx, gy) - A[2] - B[2]
    return math.hypot(max(gx, 0.0), max(gy, 0.0)) - A[2] - B[2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('model')
    ap.add_argument('refs', nargs='*')
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--pcbdoc', default=PCB)
    ap.add_argument('--truth', default=TRUTH)
    ap.add_argument('--no-rule', nargs='*', default=[])
    ap.add_argument('--show', type=int, default=10)
    a = ap.parse_args()
    M = json.load(open(a.model))
    exp, sliver = mask_rules(read_rules(a.pcbdoc), a.no_rule)
    truth = load_truth(a.truth)
    refs = set(a.refs)
    pads = []
    for p in M['pads']:
        if not (p['w'] and p['h']):
            continue
        for L in (p['layers'] or ['Top Layer', 'Bottom Layer']):
            if L in ('Top Layer', 'Bottom Layer'):
                pads.append(Pad(p, L[0], truth, exp))
    rows, bad = [], []
    for i, P in enumerate(pads):
        for Q in pads[i + 1:]:
            if P.side != Q.side or P.p is Q.p:
                continue
            if not a.all and P.ref not in refs and Q.ref not in refs:
                continue
            if abs(P.x - Q.x) > 3 or abs(P.y - Q.y) > 3:
                continue
            web = rr_gap(P, P.mk, Q, Q.mk)
            cu = rr_gap(P, P.cu, Q, Q.cu)
            if web > 0.3:
                continue
            same = P.net == Q.net and P.net != ''
            why = []
            if not same and cu < CLEAR - 1e-6:
                why.append('copper')
            if 0 < web < sliver - 1e-6:
                why.append('SLIVER')
            if web <= 0 and not same:
                why.append('merged-openings')
            row = (round(web, 4), round(cu, 4), P.side, P.name, P.net, P.shape, P.e, Q.name, Q.net, Q.shape, Q.e,
                   ','.join(why) or ('same-net' if same else ''))
            rows.append(row)
            if why:
                bad.append(row)
    rows.sort()
    print('rules: sliver %.4f; expansions %s' % (sliver, [(p, sorted(r) if r else 'All', round(e, 4)) for p, r, e in exp]))
    print('%d pairs with web <= 0.3 (%s)' % (len(rows), 'whole board' if a.all else 'touching ' + ' '.join(sorted(refs))))
    for r in rows[:a.show]:
        print('  web %.4f cu %.4f %s  %s [%s] %s e%.3f | %s [%s] %s e%.3f  %s' % r)
    print('%d failing pairs' % len(bad))
    for r in bad:
        print('  FAIL web %.4f cu %.4f %s  %s [%s] %s e%.3f | %s [%s] %s e%.3f  %s' % r)
    print('PASS' if not bad else 'FAIL')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())

"""Pad-to-pad gate for parts placed or moved after routing (2026-11-06; mask model corrected 2026-11-30).

route_check judges new tracks and vias only, so a pad moved next to another pad passes it. This gate checks every SMD/TH
pad pair on one outer side where at least one pad belongs to the given parts (or every pair with --all):
  * copper gap of different-net pairs against the Clearance rule (0.0762, DifferentNets);
  * the solder-mask web against the board's MinimumSolderMaskSliver rule (read from Rules6; NETSCOPE AnyNet, so
    same-net pairs are judged too). Only same-net pairs whose openings MERGE (web <= 0) are exempt: Altium does not
    flag one opening, and a merged opening between two nets is a FAIL (no dam at all).

Mask geometry, as Altium grows it (proven on the 2026-11-30 SeriesR DRC: R133-1/R130-2 0.065, R133-1/R132-2 0.086):
  * a rectangular pad's opening is the SHARP rectangle grown by e on every side, so for two pads offset diagonally
        web = hypot(max(gx - e1 - e2, 0), max(gy - e1 - e2, 0))      (gx, gy = axis copper gaps)
    and NOT hypot(gx, gy) - e1 - e2 (round-corner growth; the old formula here, which passed both slivers);
  * a round land (shape circle, U1/U3 BGA balls, or 'round' in pad_truth.json) grows its radius by e.
e per pad comes from the board's SolderMaskExpansion rules in Rules6 (lowest PRIORITY wins; InComponent(...) scopes;
'All' as the default; the IsVia rule is skipped, vias are tented), not from hard-coded values.

    python tools/pad_gate.py <model.json> REF [REF ...] [--all] [--pcbdoc PcbDoc] [--truth pad_truth.json]
                             [--no-rule NAME ...] [--show N]

--no-rule drops a named rule (to rebuild the board as it was before that rule existed, e.g. the pre-fix
SolderMaskExpansion_SeriesR case). Exit 1 on any failure, 0 on PASS."""
import argparse
import json
import math
import os
import re
import sys

import olefile

HERE = os.path.dirname(os.path.abspath(__file__))
REV2 = os.path.dirname(HERE)
PCB = os.path.join(REV2, 'Asar_feather.PrjPcb', 'asar_feather.PcbDoc')
TRUTH = os.path.join(HERE, 'route', 'thru_vip_noplug', 'pad_truth.json')
MIL = 0.0254
CLEAR = 0.0762
ROUND = ('U1', 'U3')
SIDES = {'Top Layer': 'Top', 'Bottom Layer': 'Bottom'}


def to_mm(v):
    v = v.strip()
    if v.endswith('mm'):
        return float(v[:-2])
    return float(v[:-3] if v.endswith('mil') else v) * MIL


def read_rules(path):
    with olefile.OleFileIO(path) as f:
        d = f.openstream('Rules6/Data').read().decode('latin-1')
    out = []
    for r in d.split(chr(0)):
        if 'RULEKIND=' in r:
            out.append(dict(x.split('=', 1) for x in r.strip('|').split('|') if '=' in x))
    return out


def mask_rules(rules, drop=()):
    """([(priority, set_of_refs or None for All, expansion_mm)] sorted by priority, sliver limit mm, sliver netscope)"""
    exp, sliver, scope = [], None, None
    for kv in rules:
        if kv.get('ENABLED') != 'TRUE' or kv.get('NAME') in drop:
            continue
        if kv['RULEKIND'] == 'MinimumSolderMaskSliver':
            sliver, scope = to_mm(kv['MINSOLDERMASKWIDTH']), kv.get('NETSCOPE', 'AnyNet')
        if kv['RULEKIND'] != 'SolderMaskExpansion':
            continue
        s = kv['SCOPE1EXPRESSION'].strip()
        if s == 'IsVia':
            continue
        if s == 'All':
            refs = None
        else:
            refs = set(re.findall(r"InComponent\('([^']+)'\)", s))
            if re.sub(r"InComponent\('[^']+'\)|\bOr\b|[()\s]", '', s):
                raise SystemExit('pad_gate: unsupported SolderMaskExpansion scope: %s' % s)
        exp.append((int(kv['PRIORITY']), refs, to_mm(kv['EXPANSION'])))
    if sliver is None:
        raise SystemExit('pad_gate: no enabled MinimumSolderMaskSliver rule in Rules6')
    exp.sort(key=lambda x: x[0])
    return exp, sliver, scope


def expansion(exp, ref):
    for _, refs, e in exp:
        if refs is None or ref in refs:
            return e
    raise SystemExit('pad_gate: no SolderMaskExpansion rule matches ' + ref)


def load_truth(path):
    out = {}
    if path and os.path.exists(path):
        for e in json.load(open(path))['pads']:
            for side, s in e['sides'].items():
                out.setdefault((e['ref'], e['pad'], side), []).append((e['x'], e['y'], s['shape']))
    return out


class Pad(object):
    def __init__(self, p, layer, truth, exp):
        self.p, self.side, self.ref, self.net = p, layer[0], p['ref'], p['net']
        self.name = '%s-%s' % (p['ref'], p['pad'])
        shape = 'round' if (p['shape'] in ('circle', 'round') or p['ref'] in ROUND) else 'rect'
        cand = [c for c in truth.get((p['ref'], p['pad'], SIDES[layer]), ())
                if math.hypot(c[0] - p['x'], c[1] - p['y']) < 0.01]       # Gerber-proven shape, same spot only
        if cand:
            shape = cand[0][2]
        self.shape = shape
        hx, hy = p['w'] / 2.0, p['h'] / 2.0
        r = min(hx, hy) if shape == 'round' else 0.0
        self.x, self.y = p['x'], p['y']
        self.cu = (hx - r, hy - r, r)                   # copper: core half-extents, corner radius
        self.e = expansion(exp, p['ref'])
        if shape == 'round':
            self.mk = (hx - r, hy - r, r + self.e)      # round land grows its radius
        else:
            self.mk = (hx + self.e, hy + self.e, 0.0)   # rect grows to a SHARP rect


def rr_gap(a, A, b, B):
    """distance between two axis-aligned rounded rectangles (core half-extents + radius); <= 0 = touching/overlap"""
    gx = abs(a.x - b.x) - A[0] - B[0]
    gy = abs(a.y - b.y) - A[1] - B[1]
    if gx <= 0 and gy <= 0:
        return max(gx, gy) - A[2] - B[2]
    return math.hypot(max(gx, 0.0), max(gy, 0.0)) - A[2] - B[2]


def judge(model, refs, judge_all, exp, sliver, scope, truth):
    pads = []
    for p in model['pads']:
        if not (p['w'] and p['h']):
            continue
        for L in (p['layers'] or ['Top Layer', 'Bottom Layer']):
            if L in SIDES:
                pads.append(Pad(p, L, truth, exp))
    rows, bad = [], []
    for i, P in enumerate(pads):
        for Q in pads[i + 1:]:
            if P.side != Q.side or P.p is Q.p:
                continue
            if not judge_all and P.ref not in refs and Q.ref not in refs:
                continue
            if abs(P.x - Q.x) > 5 or abs(P.y - Q.y) > 5:
                continue
            web = rr_gap(P, P.mk, Q, Q.mk)
            if web > 0.3:
                continue
            cu = rr_gap(P, P.cu, Q, Q.cu)
            same = P.net == Q.net and P.net != ''
            why = []
            if not same and cu < CLEAR - 1e-6:
                why.append('copper')
            if 0 < web < sliver - 1e-6 and (not same or scope == 'AnyNet'):
                why.append('SLIVER' + (' (same net)' if same else ''))
            if web <= 0 and not same:
                why.append('merged-openings')
            row = (round(web, 4), round(cu, 4), P.side, P.name, P.net, P.shape, P.e, Q.name, Q.net, Q.shape, Q.e,
                   ','.join(why) or ('same-net merged, exempt' if same and web <= 0 else ('same-net' if same else '')))
            rows.append(row)
            if why:
                bad.append(row)
    rows.sort()
    return rows, bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('model')
    ap.add_argument('refs', nargs='*')
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--pcbdoc', default=PCB)
    ap.add_argument('--truth', default=TRUTH)
    ap.add_argument('--no-rule', nargs='*', default=[])
    ap.add_argument('--show', type=int, default=8)
    a = ap.parse_args()
    if not a.refs and not a.all:
        ap.error('give REF ... or --all')
    exp, sliver, scope = mask_rules(read_rules(a.pcbdoc), a.no_rule)
    rows, bad = judge(json.load(open(a.model)), set(a.refs), a.all, exp, sliver, scope,
                      load_truth(a.truth))
    print('rules: sliver %.4f (%s); expansions %s%s' % (
        sliver, scope, [(p, sorted(r) if r else 'All', round(e, 4)) for p, r, e in exp],
        ('; dropped ' + ' '.join(a.no_rule)) if a.no_rule else ''))
    fmt = 'web %.4f cu %.4f %s  %s [%s] %s e%.3f | %s [%s] %s e%.3f  %s'
    for r in rows[:a.show]:
        print('  ' + fmt % r)
    print('%d pairs with web <= 0.3 (%s); %d failing (copper < %.4f, or web < %.4f)' % (
        len(rows), 'whole board' if a.all else 'touching ' + ' '.join(sorted(a.refs)), len(bad), CLEAR, sliver))
    for r in bad:
        print('  FAIL ' + fmt % r)
    print('PASS' if not bad else 'FAIL')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())

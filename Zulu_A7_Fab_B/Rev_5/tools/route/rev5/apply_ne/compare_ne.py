"""compare_ne.py -- compare a SAVED zulu_a7_fab_b.PcbDoc with the north-east plan (read-only, a few seconds).

    python -B tools/route/rev5/apply_ne/compare_ne.py [PcbDoc] --stage base|removed|placed|final [--marked]

Expectation = backups/zulu_a7_fab_b.PcbDoc.pre-ne (md5 a904386f) changed by expected_ne.json and by nothing else: copper, the eight moved
parts with pads, dot and 3D body, and every other component, pad, text, arc, rule, class, polygon, differential pair and net as before.
--marked: all lasers carry the microvia mark, no other via does.  Exit 0 = MATCH, 1 = MISMATCH.
"""
import argparse
import collections
import hashlib
import json
import os
import re
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'apply'))
import compare_rev5 as C  # noqa: E402

BASE = os.path.join(C.REV5, 'backups', 'zulu_a7_fab_b.PcbDoc.pre-ne')
Ctr, U = collections.Counter, C.U


def facts(X, ours):
    """everything the plan must leave alone; the eight parts left out"""
    rf = C.refs(X)
    own = lambda o: rf[o['comp']] if o.get('comp') is not None else ''  # noqa: E731
    keep = lambda L: [o for o in L if own(o) not in ours]  # noqa: E731
    drop = ('UNIQUEID', 'SELECTION')
    return {
        'components': Ctr((c['SOURCEDESIGNATOR'], c['PATTERN'], c['LAYER'], c['NAMEON'], c['COMMENTON'], C.mil(c['X']), C.mil(c['Y']), round(float(c['ROTATION']), 3) % 360)
                          for c in X['comps'] if c['SOURCEDESIGNATOR'] not in ours),
        'pads': Ctr((own(p), p['name'], p['net'], p['layer'], p['x'], p['y'], p['w'], p['h'], p['hole'], round(p['rot'], 3)) for p in keep(X['pads'])),
        'arcs': Ctr((own(a), a['net'], a['layer'], a['x'], a['y'], a['r'], a['w']) for a in keep(X['arcs'])),
        'art and keep-outs': Ctr((own(t), t['layer'], t['keepout'], t['x1'], t['y1'], t['x2'], t['y2'], t['w']) for t in keep(X['tracks']) if t['layer'] not in C.CODE or t['comp'] is not None or t['keepout']),
        'free texts': Ctr((t['layer'], t['text'], t['x'], t['y'], t['h'], t['w'], t['mirror'], round(t['rot'], 2)) for t in X['texts'] if t['comp'] is None),
        '3D bodies': Ctr((own(b), b['layer'], b['box']) for b in keep(X['bodies'])),
        'nets': Ctr(X['nets']),
        'rules': Ctr(tuple(sorted((k, v) for k, v in r.items() if k not in drop)) for r in X['Rules6']),
        'classes': Ctr((c['NAME'], c['KIND'], tuple(sorted(v for k, v in c.items() if re.fullmatch(r'M\d+', k)))) for c in X['Classes6']),
        'differential pairs': Ctr((d.get('NAME'), d.get('POSITIVENETNAME'), d.get('NEGATIVENETNAME')) for d in X['DifferentialPairs6']),
        'polygon outlines': Ctr((p.get('NAME'), X['nets'][int(p['NET'])]) + tuple(sorted((k, v) for k, v in p.items() if re.fullmatch(r'(LAYER|V[XY]\d+|KIND\d+)', k))) for p in X['Polygons6']),
        'board outline': Ctr((k, v) for k, v in X['board'].items() if re.fullmatch(r'(ORIGIN[XY]|V[XY]\d+)', k))}


def check(R, B, E, stage, marked=False):
    bad, ours = [], set(E['parts'])
    K = {k: Ctr(v) for k, v in E['keys'].items()}
    xt, xv = Ctr(map(C.tkey, C.routed(B))), Ctr(map(C.vkey, B['vias']))
    if stage != 'base':
        xt, xv = xt - K['rt'], xv - K['rv']
    if stage == 'final':
        xt, xv = xt + K['at'], xv + K['av']
    gt, gv = Ctr(map(C.tkey, C.routed(R))), Ctr(map(C.vkey, R['vias']))
    for nm, g, w in [('routed tracks', gt, xt), ('vias', gv, xv)] + [(k, v, facts(B, ours)[k]) for k, v in facts(R, ours).items()]:
        if g != w:
            bad.append('%s: %d missing, %d extra; missing %s; extra %s' % (nm, sum((w - g).values()), sum((g - w).values()), list(w - g)[:4], list(g - w)[:4]))
    rf, moved = C.refs(R), stage in ('placed', 'final')
    if len(set(rf)) != len(rf):
        bad.append('a designator is used twice')
    npad = 0
    for r, p in E['parts'].items():
        if r not in rf:
            bad.append(r + ' is not on the board')
            continue
        i = rf.index(r)
        c = R['comps'][i]
        x, y, rot = (p['x'], p['y'], p['rot']) if moved else p['old']
        g = (C.mil(c['X']) * U, C.mil(c['Y']) * U, float(c['ROTATION']) % 360)
        if abs(g[0] - x) > 0.001 or abs(g[1] - y) > 0.001 or abs(g[2] - rot) > 0.01 or (c['LAYER'], c['PATTERN'], c['NAMEON'], c['COMMENTON']) != (p['layer'], p['pattern'], 'FALSE', 'FALSE'):
            bad.append('%s at (%.4f, %.4f) r%.1f %s %s, expected (%.4f, %.4f) r%.1f %s' % ((r,) + g + (c['LAYER'], c['PATTERN'], x, y, rot, p['layer'])))
        want = {k.split('-', 1)[1]: q for k, q in E['new' if moved else 'old'].items() if k.split('-')[0] == r}
        size = {q['name']: (q['w'], q['h'], q['hole'], q['layer']) for q in B['pads'] if q['comp'] is not None and C.refs(B)[q['comp']] == r}
        got = {q['name']: q for q in R['pads'] if q['comp'] == i}
        if set(got) != set(want) or sum(q['comp'] == i for q in R['pads']) != len(want):
            bad.append('%s pads %s' % (r, sorted(got)))
            continue
        for n, q in got.items():
            w = want[n]
            ok = q['net'] == w['net'] and abs(q['x'] * U - w['x']) <= 0.001 and abs(q['y'] * U - w['y']) <= 0.001 and (q['w'], q['h'], q['hole'], q['layer']) == size[n]
            npad += ok
            if not ok:
                bad.append('pad %s-%s: net %s at (%.4f, %.4f), expected %s' % (r, n, q['net'], q['x'] * U, q['y'] * U, w))
        dots = [(round(a['x'] * U, 3), round(a['y'] * U, 3)) for a in R['arcs'] if a['comp'] == i and a['layer'] == 33]
        w = [tuple(round(v, 3) for v in E['dots' if moved else 'dots_old'][r])] if r in E['dots'] else []
        if len(dots) != len(w) or any(abs(a - b) > 0.0015 for d, e in zip(dots, w) for a, b in zip(d, e)):
            bad.append('%s pin-1 dot %s, expected %s' % (r, dots, w))
        bb = [b for b in R['bodies'] if b['comp'] == i]
        if len(bb) != 1 or (moved and any(abs(a * U - b) > 0.02 for a, b in zip(bb[0]['box'], E['bodies'][r]))):
            bad.append('%s 3D body %s, expected %s' % (r, [[round(v * U, 3) for v in b['box']] for b in bb], E['bodies'][r]))
    if R['rats'] and stage in ('base', 'final'):
        bad.append('%d open connections in the file: %s' % (len(R['rats']), dict(Ctr(R['rats']))))
    laser = [v for v in R['vias'] if round(v['size'] * U, 2) == 0.30]
    mk = sum(v['mark'] == 1 for v in R['vias'])
    if marked and not (all(v['mark'] == 1 for v in laser) and mk == len(laser)):
        bad.append('microvia marks %d, lasers %d' % (mk, len(laser)))
    info = 'tracks %d (expected %d), vias %d (expected %d), %d of %d pads of the moved parts, lasers %d, marks %d, open connections %d' % (
        sum(gt.values()), sum(xt.values()), sum(gv.values()), sum(xv.values()), npad, len(E['new']), len(laser), mk, len(R['rats']))
    return bad, info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pcb', nargs='?', default=C.LIVE)
    ap.add_argument('--stage', required=True, choices=('base', 'removed', 'placed', 'final'))
    ap.add_argument('--marked', action='store_true')
    a = ap.parse_args()
    md5 = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest()  # noqa: E731
    assert md5(BASE).startswith('a904386f')
    bad, info = check(C.load(a.pcb), C.load(BASE), json.load(open(os.path.join(HERE, 'expected_ne.json'))), a.stage, a.marked)
    print('%s md5 %s stage %s\n%s' % (os.path.basename(a.pcb), md5(a.pcb), a.stage, info))
    for b in bad:
        print('FAIL:', b)
    print('MISMATCH (%d)' % len(bad) if bad else 'MATCH')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())

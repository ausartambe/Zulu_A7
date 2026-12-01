"""Top solder-mask webs in the R119-R134 area with the true per-pad expansion (Rules6 precedence), Euclidean."""
import collections
import math
import pickle
import re

import clearance as C
import rd

S, B = pickle.load(open('boards.pkl', 'rb'))
NEWR = ['R%d' % n for n in range(119, 135)]
MIN = 3.937 * 0.0254

# SolderMaskExpansion rules, by priority (1 = highest)
rules = sorted([r for r in S['rules'] if r['RULEKIND'] == 'SolderMaskExpansion' and r['ENABLED'] == 'TRUE'],
               key=lambda r: int(r['PRIORITY']))
print('SolderMaskExpansion rules by priority:')
for r in rules:
    print('  %s %-28s %-45s exp %s tentTop %s' % (r['PRIORITY'], r['NAME'], r['SCOPE1EXPRESSION'], r['EXPANSION'],
                                                  r.get('ISTENTINGTOP')))
pri = [int(r['PRIORITY']) for r in rules]
print('  priorities unique:', len(set(pri)) == len(pri))


def matches(expr, p=None, via=False):
    if expr == 'All':
        return True
    if expr == 'IsVia':
        return via
    if via:
        return False
    refs = re.findall(r"InComponent\('([^']+)'\)", expr)
    rest = re.sub(r"InComponent\('([^']+)'\)", '', expr).replace('Or', '').strip()
    assert rest == '', expr
    return p['ref'] in refs


def expansion(p):
    if p['mask_mode'] == 2:
        return p['mask_man'], 'manual'
    for r in rules:
        if matches(r['SCOPE1EXPRESSION'], p):
            return rd.mil(r['EXPANSION']), r['NAME']
    raise ValueError


def opening(p):
    e, src = expansion(p)
    w, h = p['top']
    desc = '%s-%s(%s %.4f)' % (p['ref'], p['pad'], src, e)
    if p['ref'] in ('U1', 'U3') or (p['shapes'][0] == 1 and abs(w - h) < 1e-9):
        return C.Obj('m', p['net'], 'TopSolder', [(p['x'], p['y'])], min(w, h) / 2.0 + e, desc)
    if p['shapes'][0] == 1:
        o = C.pad_objs(p, '')[0]
        return C.Obj('m', p['net'], 'TopSolder', o.core, o.r + e, desc)
    alt = p.get('alt_shape')
    rad = 0.0
    if alt and alt[0] == 9:
        rad = p['corner'][0] / 100.0 * min(w, h) / 2.0
        return C.Obj('m', p['net'], 'TopSolder', C.rect_core(p['x'], p['y'], w, h, p['rot'], rad), rad + e, desc)
    return C.Obj('m', p['net'], 'TopSolder', C.rect_core(p['x'], p['y'], w + 2 * e, h + 2 * e, p['rot'], 0.0), 0.0, desc)


def main():
    rp = [p for p in S['pads'] if p['ref'] in NEWR]
    print('R119-R134 pads: %d; mask modes %s; sizes %s; rot %s' % (
        len(rp), dict(collections.Counter(p['mask_mode'] for p in rp)),
        dict(collections.Counter(tuple(round(v, 4) for v in p['top']) for p in rp)),
        dict(collections.Counter(round(p['rot'], 1) for p in rp))))
    for ref in ('R130', 'R133', 'R132', 'R119'):
        p = [q for q in S['pads'] if q['ref'] == ref][0]
        print('  %s expansion -> %.4f via %s' % (ref, *expansion(p)))
    x0 = min(p['x'] for p in rp) - 1.5
    x1 = max(p['x'] for p in rp) + 1.5
    y0 = min(p['y'] for p in rp) - 1.5
    y1 = max(p['y'] for p in rp) + 1.5
    print('area x %.2f..%.2f y %.2f..%.2f' % (x0, x1, y0, y1))
    area = [p for p in S['pads'] if p['layer'] in ('Top Layer', 'Multi') and x0 <= p['x'] <= x1 and y0 <= p['y'] <= y1]
    ops = [opening(p) for p in area]
    # other TopSolder primitives in the area
    extra = [t for t in S['tracks'] if t['layer'] == 'TopSolder'] + \
            [g for st in S['regions'].values() for g in st if g['layer'] == 'TopSolder']
    print('pads in area %d (Top/Multi); TopSolder tracks/regions on the board: %d' % (len(area), len(extra)))
    vias_open = [v for v in S['vias'] if v['span'][0] == 'Top Layer' and x0 <= v['x'] <= x1 and y0 <= v['y'] <= y1]
    print('top-side vias in area %d: rule SolderMaskExpansion_Vias tents them (ISTENTINGTOP=TRUE)' % len(vias_open))
    webs = []
    for i in range(len(ops)):
        for j in range(i + 1, len(ops)):
            a, b = ops[i], ops[j]
            if a.bb[0] > b.bb[2] + MIN or b.bb[0] > a.bb[2] + MIN or a.bb[1] > b.bb[3] + MIN or b.bb[1] > a.bb[3] + MIN:
                continue
            d = C.gap(a, b)
            webs.append((d, a.desc, b.desc))
    webs.sort()
    inv = [w for w in webs if 0 < w[0] < MIN - 1e-6]
    print('webs < %.4f (and > 0): %d' % (MIN, len(inv)))
    for w in inv:
        print('   %.4f %s | %s' % w)
    print('merged (overlapping) openings: %d' % sum(1 for w in webs if w[0] <= 0))
    for w in [w for w in webs if w[0] <= 0][:10]:
        print('   %.4f %s | %s' % w)
    print('tightest webs involving R119-R134:')
    for w in [w for w in webs if w[0] > 0 and (w[1][:4] in NEWR or w[2][:4] in NEWR)][:12]:
        print('   %.4f %s | %s' % w)
    # without the new rule (what DRC saw before)
    print('R130/R133 with the default 0.05 instead: ')
    for d, a, b in webs:
        pass


if __name__ == '__main__':
    main()

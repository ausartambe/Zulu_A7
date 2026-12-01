"""Saved board vs pre-series-r backup: every primitive class, decoded and raw (index fields masked)."""
import collections
import json
import pickle
import sys

import rd

SAVED = '../../../../../../Asar_feather.PrjPcb/asar_feather.PcbDoc'
BACK = '../../../../../../backups/asar_feather.PcbDoc.pre-series-r'
R4 = lambda v: round(v, 4)  # noqa: E731


def mask(raw, offs):
    b = bytearray(raw)
    for o in offs:
        if o < len(b):
            b[o] = 0
    return bytes(b)


IDX = [3, 4, 5, 6, 7, 8]          # net, polygon, component


def pkey(p):
    return (p['ref'], p['pad'], p['layer'], p['net'], R4(p['x']), R4(p['y']), tuple(map(R4, p['top'] + p['mid'] + p['bot'])),
            R4(p['hole']), p['shapes'], round(p['rot'], 3), p['plated'], p['padmode'], p['mask_mode'], R4(p['mask_man']),
            p['paste_mode'], R4(p['paste_man']), tuple(p.get('alt_shape', ())), tuple(p.get('corner', ())),
            mask(p['raw5'], IDX), p['raw6'])


def tkey(t):
    a, b = (R4(t['x1']), R4(t['y1'])), (R4(t['x2']), R4(t['y2']))
    return (t['layer'], t['net'], t['comp'], R4(t['w'])) + tuple(sorted([a, b])) + (mask(t['raw'], IDX + list(range(13, 33))),)


def vkey(v, with_micro=True):
    return (v['net'], R4(v['x']), R4(v['y']), R4(v['size']), R4(v['hole']), tuple(v['span'])) + \
        ((v['micro'],) if with_micro else ()) + (mask(v['raw'], IDX + [312]),)


def akey(a):
    return (a['layer'], a['net'], a['comp'], R4(a['x']), R4(a['y']), R4(a['r']), round(a['a1'], 3), round(a['a2'], 3),
            R4(a['w']), mask(a['raw'], IDX))


def xkey(t):
    return (t['layer'], t['comp'], R4(t['x']), R4(t['y']), R4(t['h']), round(t['rot'], 3), t['text'], mask(t['raw'], IDX + [115, 116, 117, 118]))


def rkey(r):
    return (r['layer'], r['net'], r['comp'], r['kind'], tuple(sorted(r['props'].items())),
            tuple(tuple(R4(c) for c in v[:2]) for v in r['outline']), len(r['holes']))


def bkey(b):
    pr = {k: v for k, v in b['props'].items() if k not in ('MODELID', 'MODEL.CHECKSUM')}
    return (b['layer'], b['comp'], tuple(sorted(pr.items())))


def mdiff(name, A, B, key, show=40):
    ca, cb = collections.Counter(key(x) for x in A), collections.Counter(key(x) for x in B)
    add, rem = ca - cb, cb - ca
    print('== %s: saved %d, backup %d; added %d, removed %d' % (name, len(A), len(B), sum(add.values()), sum(rem.values())))
    return add, rem


def main():
    S, B = rd.read(SAVED), rd.read(BACK)
    pickle.dump((S, B), open('boards.pkl', 'wb'))
    out = {}
    # nets
    ns, nb = set(S['nets']), set(B['nets'])
    print('nets added', sorted(ns - nb), 'removed', sorted(nb - ns))
    # components (by designator, all keys)
    cs = {c['SOURCEDESIGNATOR']: c for c in S['comps']}
    cb = {c['SOURCEDESIGNATOR']: c for c in B['comps']}
    print('comps added', sorted(set(cs) - set(cb)), 'removed', sorted(set(cb) - set(cs)))
    for r in sorted(set(cs) & set(cb)):
        d = {k: (cb[r].get(k), cs[r].get(k)) for k in set(cs[r]) | set(cb[r]) if cs[r].get(k) != cb[r].get(k)}
        if d:
            print('  comp changed', r, d)
    # pads
    add, rem = mdiff('pads', S['pads'], B['pads'], pkey)
    out['pads_add'] = [(k[0], k[1], k[3], k[4], k[5]) for k in add.elements()]
    out['pads_rem'] = [(k[0], k[1], k[3], k[4], k[5]) for k in rem.elements()]
    print('  added by ref', collections.Counter(k[0] for k in add.elements()))
    print('  removed by ref', collections.Counter(k[0] for k in rem.elements()))
    # pad changes other than ref R119-134: pair by (ref,pad)
    ra = collections.defaultdict(list)
    for k in rem.elements():
        ra[(k[0], k[1])].append(k)
    for k in add.elements():
        if (k[0], k[1]) in ra:
            o = ra[(k[0], k[1])].pop()
            fields = ['ref', 'pad', 'layer', 'net', 'x', 'y', 'sizes', 'hole', 'shapes', 'rot', 'plated', 'padmode',
                      'mask_mode', 'mask_man', 'paste_mode', 'paste_man', 'alt', 'corner', 'raw5', 'raw6']
            print('  pad change %s-%s:' % (k[0], k[1]), {f: (o[i], k[i]) if f not in ('raw5', 'raw6') else 'differs'
                                                         for i, f in enumerate(fields) if o[i] != k[i]})
    # tracks
    add, rem = mdiff('tracks', S['tracks'], B['tracks'], tkey)
    for nm, c in (('added', add), ('removed', rem)):
        print('  %s by (layer, comp-or-free, copper?)' % nm,
              collections.Counter((k[0], k[2] if k[2] else ('net' if k[1] else 'free')) for k in c.elements()))
    out['tracks_add'] = [k[:-1] for k in add.elements()]
    out['tracks_rem'] = [k[:-1] for k in rem.elements()]
    # vias
    add, rem = mdiff('vias', S['vias'], B['vias'], vkey)
    out['vias_add'] = [k[:-1] for k in add.elements()]
    out['vias_rem'] = [k[:-1] for k in rem.elements()]
    add2, rem2 = mdiff('vias (micro flag ignored)', S['vias'], B['vias'], lambda v: vkey(v, False))
    print('  micro-flag-only changes:', sum(add.values()) - sum(add2.values()))
    print('  added micro values', collections.Counter(k[6] for k in add.elements()),
          'removed micro values', collections.Counter(k[6] for k in rem.elements()))
    # arcs
    add, rem = mdiff('arcs', S['arcs'], B['arcs'], akey)
    for k in add.elements():
        print('  +arc', k[:-1])
    for k in rem.elements():
        print('  -arc', k[:-1])
    # arcs without raw
    add, rem = mdiff('arcs (decoded only)', S['arcs'], B['arcs'], lambda a: akey(a)[:-1])
    # raw arc differences
    for a, b in zip(S['arcs'], B['arcs']):
        if a['raw'] != b['raw']:
            diffs = [i for i in range(min(len(a['raw']), len(b['raw']))) if a['raw'][i] != b['raw'][i]]
            print('  arc raw diff offsets', diffs, a['net'], b['net'], a['layer'])
    # texts
    add, rem = mdiff('texts', S['texts'], B['texts'], xkey)
    print('  added by comp', collections.Counter(k[1] for k in add.elements()))
    print('  removed by comp', collections.Counter(k[1] for k in rem.elements()))
    for k in rem.elements():
        if k[1] not in ('R83',):
            print('   -', k[:-1])
    for k in add.elements():
        if not (k[1] or '').startswith('R1') and k[1] != 'R83':
            print('   +', k[:-1])
    # regions
    for st in ('Regions6', 'ShapeBasedRegions6'):
        A, Bb = [r for r in S['regions'][st] if r['poly'] == 65535], [r for r in B['regions'][st] if r['poly'] == 65535]
        add, rem = mdiff(st + ' (non-pour)', A, Bb, rkey)
        print('  added by comp', collections.Counter((k[2], k[0]) for k in add.elements()))
        print('  removed by comp', collections.Counter((k[2], k[0]) for k in rem.elements()))
    # bodies
    add, rem = mdiff('bodies', S['bodies'], B['bodies'], bkey)
    print('  added by comp', collections.Counter(k[1] for k in add.elements()))
    print('  removed by comp', collections.Counter(k[1] for k in rem.elements()))
    for k in rem.elements():
        ka = [x for x in add.elements() if x[1] == k[1]]
        if ka:
            d = dict(k[2])
            e = dict(ka[0][2])
            print('   body change', k[1], {q: (d.get(q), e.get(q)) for q in set(d) | set(e) if d.get(q) != e.get(q)})
    # classes
    cls = {c.get('NAME'): c for c in S['classes']}
    clb = {c.get('NAME'): c for c in B['classes']}
    print('classes added', sorted(set(cls) - set(clb)), 'removed', sorted(set(clb) - set(cls)))
    for n in sorted(set(cls) & set(clb)):
        ma, mb = rd.members(cls[n]), rd.members(clb[n])
        oa = {k: v for k, v in cls[n].items() if not k.startswith('M')}
        ob = {k: v for k, v in clb[n].items() if not k.startswith('M')}
        if ma != mb or oa != ob:
            print('  class', n, 'members +', sorted(set(ma) - set(mb)), '-', sorted(set(mb) - set(ma)),
                  'other', {k: (ob.get(k), oa.get(k)) for k in set(oa) | set(ob) if oa.get(k) != ob.get(k)})
    # Board6
    d = {k: (B['board'].get(k), S['board'].get(k)) for k in set(S['board']) | set(B['board'])
         if S['board'].get(k) != B['board'].get(k)}
    print('Board6 changed keys', d)
    # polygons
    for a, b in zip(S['polys'], B['polys']):
        print('poly diff', {k: (b.get(k), a.get(k)) for k in set(a) | set(b) if a.get(k) != b.get(k)})
    json.dump(out, open('diff_out.json', 'w'), default=str)


if __name__ == '__main__':
    main()

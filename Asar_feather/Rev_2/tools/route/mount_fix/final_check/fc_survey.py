"""Survey the raw copper primitives of both boards (read-only)."""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
import collections
import sys
import os
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fc_raw  # noqa

ROOT = _ASAR + '%s/Asar_feather.PrjPcb/asar_feather.PcbDoc'
for rev in ('Rev_2', 'Rev_1'):
    b = fc_raw.decode(ROOT % rev)
    print(rev, {k: len(v) for k, v in b.items() if isinstance(v, list)})
    print('  arcs by layer', dict(collections.Counter(a['L'] for a in b['arcs'])))
    print('  fills by layer', dict(collections.Counter(a['L'] for a in b['fills'])))
    print('  regions by (src,layer,kind,poly?)', dict(collections.Counter((a['src'], a['L'], a['kind'], a['poly'] != 0xFFFF) for a in b['regions'])))
    print('  tracks by layer', dict(collections.Counter(t['L'] for t in b['tracks'])))
    print('  comp-owned copper tracks', collections.Counter(t['comp'] for t in b['tracks'] if t['comp'] and t['L'] in fc_raw.LID))
    print('  comp-owned copper arcs', collections.Counter(t['comp'] for t in b['arcs'] if t['comp'] and t['L'] in fc_raw.LID))
    print('  comp-owned vias', collections.Counter(v['comp'] for v in b['vias'] if v['comp']))
    print('  copper fills', [(f['L'], f['net'], f['comp'], round(f['x1'], 3), round(f['y1'], 3)) for f in b['fills'] if f['L'] in fc_raw.LID][:20])
    print('  via (lo,hi) pairs', dict(collections.Counter((v['lo'], v['hi']) for v in b['vias'])))
    print('  polygons', [(p.get('LAYER'), p.get('NET'), p.get('POLYGONTYPE'), p.get('NAME')) for p in b['polygons']])
    rr = [r for r in b['rules']]
    for r in rr:
        if r.get('ENABLED') == 'TRUE':
            keys = {k: v for k, v in r.items() if k in ('GAP', 'GENERICCLEARANCE', 'MINLIMIT', 'MAXLIMIT', 'PREFEREDWIDTH', 'EXPANSION',
                                                          'MINSOLDERMASKWIDTH', 'CLEARANCE', 'COMPONENTCLEARANCE', 'GAPTOTEXT', 'PLANECLEARANCE',
                                                          'MINWIDTH', 'MAXWIDTH', 'SCOPE1EXPRESSION', 'SCOPE2EXPRESSION', 'PRIORITY', 'VERTICALCLEARANCE',
                                                          'HOLETOHOLECLEARANCE', 'MINHOLEWIDTH', 'MAXHOLEWIDTH', 'MINWIDTH', 'MAXWIDTH')}
            print('   RULE %-28s %-34s %s' % (r.get('RULEKIND'), r.get('NAME'), keys))

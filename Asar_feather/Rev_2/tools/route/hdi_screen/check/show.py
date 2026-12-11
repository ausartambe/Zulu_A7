import json, sys
from collections import Counter
D = json.load(open(sys.argv[1]))
S = json.load(open(sys.argv[2]))
sm = {'%s|%s|%s' % (s['net'], round(s['x'],4), round(s['y'],4)): s for s in S['sites']}
def show(k):
    r = D[k]; m = r['m']
    print('==', k, r['spans'], 'MY fails', r['fails'], '| screen reason', sm[k]['reason'], list(sm[k]['fails']))
    d = m['drill']; print('   drill: margin %+.4f %s' % (d[0], d[1]))
    for L in ('Top', 'L2', 'L3', 'L4', 'L5', 'Bot'):
        row = []
        for c in ('vl_', 'tr_', 'pd_'):
            mg, det = m[c + L]
            if det: row.append('%s %s gap %.4f need %.4f (m %+.4f)' % (det['obj'], det['net'], det['gap'], det['need'], mg))
        print('   %-3s' % L, ' | '.join(row) if row else '-')
    for c in ('noplug_Top', 'noplug_Bot', 'th_mask', 'edge', 'mount', 'keepout', 'analog'):
        print('   %-10s margin %+.4f %s' % (c, m[c][0], m[c][1]))
sel = [k for k in D if not D[k]['fails']]
want = sys.argv[3:] if len(sys.argv) > 3 else sel
for k in want: show(k)

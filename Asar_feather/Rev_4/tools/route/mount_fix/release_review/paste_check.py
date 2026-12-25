"""Independent review: paste/mask flashes at the moved parts' pad centres (new GTP/GBP/GTS/GBS vs the model)."""
import json, sys, re
sys.path.insert(0, '.')
from silk_check import parse
S = sys.argv[1]
m = json.load(open('model_review_saved.json'))
pre = json.load(open(S + '/model_review_pre.json'))
refs = ['LD3', 'LD4', 'LD5', 'R136', 'U10', 'U4', 'C11', 'C168', 'C161', 'R80', 'R82']
def flashes(path):
    return [(x, y) for x, y, d in parse(path) if d == '3']
for tag in ('new_fab',):
    F = {k: flashes('%s/%s/asar_feather.%s' % (S, tag, k)) for k in ('GTP', 'GBP', 'GTS', 'GBS')}
    bad = []
    for lab, model in (('saved', m), ('pre', pre)):
        for p in model['pads']:
            if p['ref'] not in refs or p['pad'] == 'EP' or p['drill'] > 0: continue
            side = 'T' if p['layers'] == ['Top Layer'] else 'B'
            for k in ('G%sP' % side, 'G%sS' % side):
                hit = any(abs(x - p['x']) < 0.003 and abs(y - p['y']) < 0.003 for x, y in F[k])
                if lab == 'saved' and not hit: bad.append(('missing', k, p['ref'], p['pad']))
    # old pad positions that must be gone (pads that moved)
    newpos = {(round(p['x'], 3), round(p['y'], 3)) for p in m['pads']}
    for p in pre['pads']:
        if p['ref'] not in refs or p['drill'] > 0: continue
        if (round(p['x'], 3), round(p['y'], 3)) in newpos: continue
        side = 'T' if p['layers'] == ['Top Layer'] else 'B'
        for k in ('G%sP' % side, 'G%sS' % side):
            if any(abs(x - p['x']) < 0.003 and abs(y - p['y']) < 0.003 for x, y in F[k]):
                bad.append(('stale', k, p['ref'], p['pad'], p['x'], p['y']))
    print(tag, 'problems:', bad if bad else 'none')

"""Assembly lens: two-pad parts on the saved board whose one pad has a laser into a plane-side layer (in-pad) and whose
other pad has none -- precedent for the moved R80/R82 (one VCC3V3 in-pad laser into L5, anode pad on a 0.0762 track)."""
import json, collections
M = json.load(open('../../model_base.json'))
P = json.load(open('../model_placed.json'))
C = {c['ref']: c for c in json.load(open('../comps_base.json'))['comps']}


def vip(M, p):
    side = p['layers'][0]
    out = []
    for v in M['vias']:
        if side in (v['span'][0], v['span'][-1]) and abs(v['x'] - p['x']) <= p['w'] / 2 and abs(v['y'] - p['y']) <= p['h'] / 2:
            out.append(v)
    return out


def survey(M, refs=None):
    byref = collections.defaultdict(list)
    for p in M['pads']:
        if p['drill'] == 0 and p['layers'] in (['Top Layer'], ['Bottom Layer']):
            byref[p['ref']].append(p)
    res = []
    for ref, ps in byref.items():
        if len(ps) != 2 or (refs and ref not in refs):
            continue
        pat = C.get(ref, {}).get('pattern', '')
        if not pat.startswith(('R0', 'C0')):
            continue
        k = [len(vip(M, p)) for p in ps]
        res.append((ref, pat, ps[0]['layers'][0], ps[0]['pad'], k[0], ps[1]['pad'], k[1]))
    return res


base = survey(M)
one = [r for r in base if (r[4] > 0) != (r[6] > 0)]
print('saved board: 0402/0201/0603 R/C with an in-pad via on ONE pad only: %d of %d (Bottom %d)' % (
    len(one), len(base), sum(1 for r in one if r[2] == 'Bottom Layer')))
print('  e.g.', one[:8])
print('R80/R82 before:', survey(M, {'R80', 'R82'}))
print('R80/R82 after :', survey(P, {'R80', 'R82'}))

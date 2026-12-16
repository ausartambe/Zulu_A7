"""Independent review: parse the Excellon files in the fab zip, count hits per tool, match one-to-one to the
saved-board model's vias/pads by position + size, and compare against the DRR."""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
import json, re, sys, os, math
from collections import Counter, defaultdict
S = sys.argv[1]
R = _ASAR + 'Rev_2/tools/route/mount_fix/release_review/'
F = S + '/new_fab/'
def parse(path):
    tools, hits, cur, x, y = {}, [], None, None, None
    body = False
    metric = False
    for ln in open(path, encoding='latin-1').read().replace('\r', '').split('\n'):
        ln = ln.strip()
        if ln.startswith('METRIC'):
            metric = True
            assert 'LZ' in ln
        m = re.match(r'^T(\d+)F\d+S\d+C([\d.]+)$', ln)
        if m:
            tools[int(m.group(1))] = float(m.group(2)); continue
        if ln == '%':
            body = True; continue
        if not body:
            continue
        m = re.match(r'^T(\d+)$', ln)
        if m:
            cur = int(m.group(1)); continue
        if ln.startswith('X') or ln.startswith('Y'):
            g85 = None
            if 'G85' in ln:
                ln, g85 = ln.split('G85')
            mx = re.search(r'X(\d+)', ln); my = re.search(r'Y(\d+)', ln)
            def val(s):
                s = s + '0' * max(0, 8 - len(s))
                return int(s[:4]) + int(s[4:]) / 1e4
            if mx: x = val(mx.group(1))
            if my: y = val(my.group(1))
            hits.append((cur, round(x, 4), round(y, 4), g85))
    return metric, tools, hits
model = json.load(open(R + 'model_review_saved.json'))
spans = {'TX6': ('Top Layer', 'L2-GND'), 'TX7': ('L2-GND', 'L3-SIG'), 'TX3': ('L3-SIG', 'L4-SIG'),
         'TX9': ('L4-SIG', 'L5-VCC3V3'), 'TX10': ('L5-VCC3V3', 'Bottom Layer')}
res = {}
total = 0
for ext, sp in list(spans.items()) + [('TXT', None)]:
    metric, tools, hits = parse(F + 'asar_feather-RoundHoles-Plated.' + ext)
    c = Counter(tools[t] for t, *_ in hits)
    res[ext] = dict(c)
    if sp:
        vs = [v for v in model['vias'] if (v['span'][0], v['span'][-1]) == sp]
        total += len(vs)
    else:
        vs = [v for v in model['vias'] if v['span'][0] == 'Top Layer' and v['span'][-1] == 'Bottom Layer']
        vs += [{'x': p['x'], 'y': p['y'], 'hole': p['drill']} for p in model['pads'] if p['drill'] > 0 and p['plated'] and abs(p['w'] - p['h']) < 1e-3 or (p['drill'] > 0 and p['plated'] and p['shape'] == 'circle')]
    want = Counter((round(v['x'], 3), round(v['y'], 3), round(v['hole'], 3)) for v in vs)
    got = Counter((round(x, 3), round(y, 3), round(tools[t], 3)) for t, x, y, _ in hits)
    miss = want - got; extra = got - want
    print(ext, 'metric', metric, dict(sorted(c.items())), 'model', len(vs), 'missing', sum(miss.values()), 'extra', sum(extra.values()))
    if miss or extra:
        print('   miss', list(miss)[:6], 'extra', list(extra)[:6])
metric, tools, hits = parse(F + 'asar_feather-RoundHoles-NonPlated.TXT')
print('NPTH', metric, tools, hits)
metric, tools, hits = parse(F + 'asar_feather-SlotHoles-Plated.TXT')
print('SLOT', metric, tools, hits)
vtypes = Counter()
for v in model['vias']:
    vtypes[(v['span'][0], v['span'][-1], v['hole'], v['size'])] += 1
for k, n in sorted(vtypes.items()):
    print('via type', k, n)
lasers = sum(n for (a, b, h, s), n in vtypes.items() if len({a, b} & {'Top Layer', 'Bottom Layer'}) < 2 and not (a == 'L3-SIG' and b == 'L4-SIG'))
print('laser total', lasers, 'buried', sum(n for (a, b, h, s), n in vtypes.items() if (a, b) == ('L3-SIG', 'L4-SIG')),
      'through', sum(n for (a, b, h, s), n in vtypes.items() if (a, b) == ('Top Layer', 'Bottom Layer')), 'all', len(model['vias']))
print('laser 0.10', sum(n for (a, b, h, s), n in vtypes.items() if h == 0.1), 'laser 0.15', sum(n for (a, b, h, s), n in vtypes.items() if h == 0.15 and (a, b) != ('L3-SIG', 'L4-SIG')))
# DRR
drr = open(F + 'asar_feather.DRR', encoding='latin-1').read()
print('DRR microvia total', re.findall(r'MicroVia Totals\s+(\d+)', drr))

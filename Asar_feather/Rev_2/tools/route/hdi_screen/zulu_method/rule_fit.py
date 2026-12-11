"""Exact replay of the screening with rule-scoped L3/L4 SDRAM clearances (read-only)."""
import json, sys, math
from collections import Counter, OrderedDict
sys.path.insert(0, '.')
T = sys.argv[1]
INP = json.load(open(T + '/route_inputs_before.json', encoding='utf-8'))
PLAN = json.load(open(T + '/through_conversion_plan.json', encoding='utf-8'))
H = PLAN['hdi']; STACK = tuple(H['stack']); THROUGH = STACK
SP = {tuple(s['span']): s for s in H['spans']}
C = 0.09
SDRAM = set(INP['classes']['SDRAM_DATA']) | set(INP['classes']['SDRAM_ADDR']) | set(INP['classes']['SDRAM_CTRL'])
MODE = sys.argv[2]  # 'none' | 'track' | 'either'
def r4(v): return round(v, 4)
def seg(px, py, t):
    x1, y1, x2, y2 = t['x1'], t['y1'], t['x2'], t['y2']; dx, dy = x2-x1, y2-y1; L = dx*dx+dy*dy
    u = 0 if L == 0 else max(0, min(1, ((px-x1)*dx+(py-y1)*dy)/L))
    return math.hypot(px-(x1+u*dx), py-(y1+u*dy))
def padd(px, py, p):
    hx, hy = p['sx']/2, p['sy']/2; cr = min(hx, hy) if p['shape'] == 'round' else min(p.get('cr', 0) or 0, hx, hy)
    return math.hypot(max(abs(px-p['x'])-(hx-cr), 0), max(abs(py-p['y'])-(hy-cr), 0)) - cr
def kind(s): return SP[tuple(s)]['kind']
def pitch(a, b):
    if not set(a) & set(b): return H['disjoint_span_pitch'] or None
    if kind(a) != kind(b): return H['laser_to_mechanical_pitch']
    return max(SP[tuple(a)]['pitch'], SP[tuple(b)]['pitch'])
def need(net, t):
    c = C
    if t['layer'] in ('L3-SIG', 'L4-SIG'):
        hit_t = t['net'] in SDRAM; hit_v = net in SDRAM
        if MODE == 'track' and hit_t or MODE == 'either' and (hit_t or hit_v):
            c = max(c, 0.1)
        if MODE != 'none' and (t['net'] == 'SDRAM-CLK' or (MODE == 'either' and net == 'SDRAM-CLK')):
            c = max(c, 0.2)
    return c
R = SP[THROUGH]['land'] / 2
vias = INP['vias']
sites = OrderedDict()
for v in vias:
    if tuple(v['span']) != THROUGH:
        sites.setdefault((v['net'], r4(v['x']), r4(v['y'])), []).append(v)
reasons = OrderedDict(); passing = []
for key, vs in sites.items():
    net, x, y = key; own = set(map(id, vs)); why = None
    for o in vias:
        if id(o) in own: continue
        p = pitch(THROUGH, tuple(o['span']))
        if p is not None and math.hypot(o['x']-x, o['y']-y) < p - 1e-9: why = 'via-spacing'; break
    if not why:
        for nm, pads in (('top-pad', INP['top_pads']), ('through-pad', INP['th_pads']), ('bottom-pad', INP['bottom_pads'])):
            for p in pads:
                if nm == 'through-pad' and p['net'] == net: continue
                if padd(x, y, p) - R < C - 1e-9: why = nm; break
            if why: break
    if not why:
        for t in INP['tracks']:
            if t['net'] == net: continue
            if seg(x, y, t) - t['width']/2 - R < need(net, t) - 1e-9: why = t['layer'] + '-track'; break
    if why: reasons[why] = reasons.get(why, 0) + 1
    else: passing.append(key)
print('MODE', MODE)
print('reasons (first-seen order)', dict(reasons))
print('target                   ', PLAN['stats']['rejected_reasons'])
sel = {(p['net'], r4(p['x']), r4(p['y'])) for p in PLAN['plan']['vias']}
print('passing', len(passing), 'equal to plan', set(passing) == sel, 'extra', set(passing) - sel, 'missing', sel - set(passing))
print('weights', Counter(len(sites[k]) for k in passing))
print('passing order', [k[0] for k in passing])

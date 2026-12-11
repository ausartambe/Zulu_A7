"""Sensitivity of the exact replay to each modelling choice (read-only)."""
import json, sys, math
from collections import Counter, OrderedDict
T = sys.argv[1]
INP = json.load(open(T + '/route_inputs_before.json', encoding='utf-8'))
PLAN = json.load(open(T + '/through_conversion_plan.json', encoding='utf-8'))
H = PLAN['hdi']; STACK = tuple(H['stack']); THROUGH = STACK
SP = {tuple(s['span']): s for s in H['spans']}
SDRAM = set(INP['classes']['SDRAM_DATA']) | set(INP['classes']['SDRAM_ADDR']) | set(INP['classes']['SDRAM_CTRL'])
TARGET = PLAN['stats']['rejected_reasons']
sel = {(p['net'], round(p['x'], 4), round(p['y'], 4)) for p in PLAN['plan']['vias']}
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
vias = INP['vias']
sites = OrderedDict()
for v in vias:
    if tuple(v['span']) != THROUGH:
        sites.setdefault((v['net'], r4(v['x']), r4(v['y'])), []).append(v)
R = SP[THROUGH]['land'] / 2
def run(C=0.09, sdram=True, clk=True, th_samenet=False, smd_samenet=True, via_samenet=True, edge=None, keepout=False, l2m=None, thr_pitch=None, land_r=R):
    reasons = OrderedDict(); passing = []
    for key, vs in sites.items():
        net, x, y = key; own = set(map(id, vs)); why = None
        for o in vias:
            if id(o) in own: continue
            if not via_samenet and o['net'] == net: continue
            p = pitch(THROUGH, tuple(o['span']))
            if p is not None and l2m is not None and kind(o['span']) == 'laser': p = l2m
            if p is not None and thr_pitch is not None and kind(o['span']) == 'mechanical': p = thr_pitch
            if p is not None and math.hypot(o['x']-x, o['y']-y) < p - 1e-9: why = 'via-spacing'; break
        if not why:
            for nm, pads in (('top-pad', INP['top_pads']), ('through-pad', INP['th_pads']), ('bottom-pad', INP['bottom_pads'])):
                for p in pads:
                    if p['net'] == net and ((nm == 'through-pad' and not th_samenet) or (nm != 'through-pad' and not smd_samenet)): continue
                    if padd(x, y, p) - land_r < C - 1e-9: why = nm; break
                if why: break
        if not why:
            for t in INP['tracks']:
                if t['net'] == net: continue
                c = C
                if t['layer'] in ('L3-SIG', 'L4-SIG'):
                    if sdram and t['net'] in SDRAM: c = max(c, 0.1)
                    if clk and t['net'] == 'SDRAM-CLK': c = max(c, 0.2)
                if seg(x, y, t) - t['width']/2 - land_r < c - 1e-9: why = t['layer'] + '-track'; break
        if not why and edge is not None:
            ol = INP['outline']
            if min(x-ol['x0'], ol['x1']-x, y-ol['y0'], ol['y1']-y) - land_r < edge - 1e-9: why = 'edge'
        if not why and keepout:
            for k in INP['keepouts']:
                if k['x0'] - land_r < x < k['x1'] + land_r and k['y0'] - land_r < y < k['y1'] + land_r: why = 'keepout'; break
        if why: reasons[why] = reasons.get(why, 0) + 1
        else: passing.append(key)
    exact = dict(reasons) == TARGET and list(reasons) == list(TARGET) and passing == [k for k in sites if k in sel] and set(passing) == sel
    return exact, dict(reasons), len(passing)
cases = [('baseline', {}), ('no SDRAM 0.10 rule', dict(sdram=False)), ('no SDRAM-CLK 0.20 rule', dict(clk=False)),
         ('same-net TH pads checked', dict(th_samenet=True)), ('same-net SMD pads skipped', dict(smd_samenet=False)),
         ('same-net vias skipped in pitch', dict(via_samenet=False)), ('edge 0.25 checked', dict(edge=0.25)),
         ('keepouts checked', dict(keepout=True)), ('C=0.0762', dict(C=0.0762)), ('C=0.10', dict(C=0.10)),
         ('l2m=0.44', dict(l2m=0.44)), ('mech pitch 0.39 (buried)', dict(thr_pitch=None, l2m=None))]
for name, kw in cases:
    print(name, run(**kw))
# pairwise conflicts among the 13
S = sorted(sel)
md = min((math.hypot(a[1]-b[1], a[2]-b[2]), a[0], b[0]) for i, a in enumerate(S) for b in S[i+1:])
print('closest pair of selected sites', md)

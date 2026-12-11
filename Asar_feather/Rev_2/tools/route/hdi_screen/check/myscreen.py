# Independent re-screen (read-only). Own reader (myread.py), own geometry. Computes for every HDI site the full metric
# set for an in-place 0.20/0.35 through via, and compares with the screen's json.
#   python -B myscreen.py <PcbDoc> <screen.json> <out.json> [--h2h-blind X] [--h2h-mech-diff X] [--h2h-mech-same X]
import sys, os, json, math
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from collections import Counter, defaultdict
import myread as R

A = sys.argv[1:]
PCB, SJ, OUT = A[0], A[1], A[2]
def opt(n, d):
    return float(A[A.index(n)+1]) if n in A else d
B = R.load(PCB)
MIL = 0.0254
rules = {r['NAME']: r for r in B['rules']}
g = lambda n: float(rules[n]['GAP'].replace('mil', '')) * MIL
CLR, SDR, SDCLK_G, NPTH_G, H2H = g('Clearance'), g('Clearance_SDRAM_INNER'), g('Clearance_SDRAM_CLK'), g('Clearance_NPTH_Track'), g('HoleToHoleClearance')
TH_H = float(rules['RoutingVias']['HOLEWIDTH'].replace('mil',''))*MIL
TH_D = float(rules['RoutingVias']['WIDTH'].replace('mil',''))*MIL
RH, RL = TH_H/2, TH_D/2
H2H_BLIND = opt('--h2h-blind', H2H)      # new through vs laser hole
H2H_MD = opt('--h2h-mech-diff', H2H)     # new through vs buried/through/pad hole, different net
H2H_MS = opt('--h2h-mech-same', H2H)     # same net mechanical
KO_NEED = opt('--ko', max(CLR, 0.05))
print('rules: clr %.4f sdram %.4f sdclk %.4f npth %.4f h2h %.4f th %.4f/%.4f | variant blind %.4f mdiff %.4f msame %.4f' % (CLR, SDR, SDCLK_G, NPTH_G, H2H, TH_H, TH_D, H2H_BLIND, H2H_MD, H2H_MS))
cls = {}
for kv in B['classes']:
    if kv.get('KIND') == '0':
        cls[kv.get('NAME')] = {kv[k] for k in kv if k[:1] == 'M' and k[1:].isdigit()}
SDRAM = cls['SDRAM_DATA'] | cls['SDRAM_ADDR'] | cls['SDRAM_CTRL']
SD = {'SD-DAT0', 'SD-DAT1', 'SD-DAT2', 'SD-DAT3', 'SD-CMD', 'SD-CLK'}   # gates_x3.py SD tuple
AN = {'ANALOG-IO0', 'ANALOG-IO1'}
ORDER = R.ORDER
V, P, T = B['vias'], B['pads'], [t for t in B['tracks'] if t['layer'] in ORDER]

def gov(n1, n2, layer):
    """conservative governing clearance between different nets on a layer"""
    if layer in ('L3', 'L4'):
        if 'SDRAM-CLK' in (n1, n2): return SDCLK_G
        if n1 in SDRAM or n2 in SDRAM: return SDR
    return CLR

# mask expansion by rule priority (own reading of the Rules6 scopes)
def mexp(p):
    r = p['ref']
    if r in ('R130', 'R133'): return 1.378*MIL
    if r == 'C3': return 0.7874*MIL
    if r == 'U2': return 1.378*MIL
    if r == 'U1': return 0.0
    if r == 'X3': return 1.5748*MIL
    return 1.9685*MIL
mm = [(p['ref'], p['name'], round(mexp(p),4), round(p['smexp'],4), p['smmode']) for p in P if p['hole'] == 0 and (abs(mexp(p)-p['smexp'])>1e-4 or p['smmode'] not in (0,1))]
print('pads whose stored mask value/mode differ from rule:', len(mm), mm[:6], 'modes', Counter(p['smmode'] for p in P))

def shp(p, layer):
    if p['layer'] == 'Top': return p['top']
    if p['layer'] == 'Bot': return p['bot']
    return p['top'] if layer == 'Top' else p['bot'] if layer == 'Bot' else p['mid']

def local(p, x, y):
    a = math.radians(-p['rot']); dx, dy = x - p['x'], y - p['y']
    return dx*math.cos(a) - dy*math.sin(a), dx*math.sin(a) + dy*math.cos(a)

def pad_d(p, layer, x, y, grow=0.0):
    """distance from point to pad copper grown by 'grow' (0 if inside); round=circle/obround, rect=sharp rect"""
    sx, sy, s = shp(p, layer)
    u, v = local(p, x, y)
    if s == 1 or (p.get('alt') and p['alt'][0] == 9 and p['cr'][0] == 100):
        r = min(sx, sy)/2
        hx, hy = sx/2 - r, sy/2 - r
        return max(math.hypot(max(abs(u)-hx, 0), max(abs(v)-hy, 0)) - r - grow, 0.0)
    return math.hypot(max(abs(u)-sx/2-grow, 0), max(abs(v)-sy/2-grow, 0))

def hole_d(p, x, y):
    if p.get('holeshape') == 2:
        L = p['slot']; a = math.radians(p['slotrot'] + p['rot']); h = max(L - p['hole'], 0)/2
        ax, ay, bx, by = p['x']-h*math.cos(a), p['y']-h*math.sin(a), p['x']+h*math.cos(a), p['y']+h*math.sin(a)
        return segd(ax, ay, bx, by, x, y) - p['hole']/2
    return math.hypot(x-p['x'], y-p['y']) - p['hole']/2

def segd(ax, ay, bx, by, px, py):
    vx, vy = bx-ax, by-ay; L2 = vx*vx+vy*vy
    t = 0 if L2 == 0 else max(0, min(1, ((px-ax)*vx+(py-ay)*vy)/L2))
    return math.hypot(ax+t*vx-px, ay+t*vy-py)

# outline from Board6
kv = dict(it.split('=', 1) for it in B['board'].split('|') if '=' in it)
mv = lambda s: float(s.replace('mil',''))*MIL
verts = []
n = 0
while 'VX%d' % n in kv:
    verts.append((int(kv['KIND%d'%n]), mv(kv['VX%d'%n]), mv(kv['VY%d'%n]), mv(kv['CX%d'%n]), mv(kv['CY%d'%n]), mv(kv['R%d'%n]), float(kv['SA%d'%n]), float(kv['EA%d'%n])))
    n += 1
def edge_d(x, y):
    best = 9e9
    for a, b in zip(verts, verts[1:]):
        if a[0] == 1:
            cx, cy, r, sa, ea = a[3], a[4], a[5], a[6], a[7]
            # sample the arc finely (independent of the screen's analytic test)
            span = (ea - sa) % 360 or 360
            for k in range(0, 721):
                t = math.radians(sa + span*k/720)
                best = min(best, math.hypot(x-cx-r*math.cos(t), y-cy-r*math.sin(t)))
        else:
            best = min(best, segd(a[1], a[2], b[1], b[2], x, y))
    return best
MOUNT = [(p['x'], p['y']) for p in P if p['hole'] > 2 and p['net'] is None]
KO = [f['box'] for f in B['fills'] if f['kflag'] == 2]
print('outline verts', len(verts), 'mount', [(round(a,3), round(b,3)) for a, b in MOUNT], 'keepouts', [[round(c,3) for c in b] for b in KO])

# sites
sites = defaultdict(list)
for k, v in enumerate(V):
    if (v['lo'], v['hi']) != (0, 5):
        sites[(v['net'], v['ix'], v['iy'])].append(k)
SPN = {(0,1):'Top-L2',(1,2):'L2-L3',(2,3):'L3-L4',(3,4):'L4-L5',(4,5):'L5-Bot',(0,5):'Top-Bot'}

def metrics(net, x, y, own):
    m = {}
    # drills
    hb = (9, None)
    for k, v in enumerate(V):
        if k in own: continue
        dc = math.hypot(v['x']-x, v['y']-y)
        if dc > 1.5: continue
        gap = dc - RH - v['h']/2
        sp = (v['lo'], v['hi'])
        laser = sp in ((0,1),(1,2),(3,4),(4,5))
        need = H2H_BLIND if laser else (H2H_MS if v['net'] == net else H2H_MD)
        if gap - need < hb[0]:
            hb = (gap - need, dict(other=v['net'], span=SPN[sp], gap=round(gap,4), need=round(need,4), same=v['net']==net))
    for p in P:
        if p['hole'] <= 0: continue
        if math.hypot(p['x']-x, p['y']-y) > 3: continue
        gap = hole_d(p, x, y) - RH
        need = H2H_MS if p['net'] == net else H2H_MD
        if gap - need < hb[0]:
            hb = (gap - need, dict(other='%s-%s' % (p['ref'], p['name']), gap=round(gap,4), need=round(need,4)))
    m['drill'] = hb
    # copper per layer, split by object class: via lands, tracks, through-hole pads, SMD pads (clearance only)
    for L in ORDER:
        bv, bt, bp = (9, None), (9, None), (9, None)
        for k, v in enumerate(V):
            if k in own or v['net'] == net or not (v['lo'] <= ORDER.index(L) <= v['hi']): continue
            dc = math.hypot(v['x']-x, v['y']-y)
            if dc > 1.5: continue
            gap = dc - RL - v['d']/2; need = gov(net, v['net'], L)
            if gap - need < bv[0]: bv = (gap - need, dict(obj='via ' + SPN[(v['lo'], v['hi'])], net=v['net'], gap=round(gap,4), need=round(need,4)))
        for t in T:
            if t['layer'] != L or t['net'] == net: continue
            gap = segd(t['x1'], t['y1'], t['x2'], t['y2'], x, y) - t['w']/2 - RL
            if gap > 2: continue
            need = gov(net, t['net'], L)
            if gap - need < bt[0]: bt = (gap - need, dict(obj='track', net=t['net'], gap=round(gap,4), need=round(need,4)))
        for p in P:
            if math.hypot(p['x']-x, p['y']-y) > 4: continue
            onl = p['layer'] == 'Multi' or p['layer'] == L
            if not onl or p['net'] == net: continue
            if p['hole'] > 0 and p['net'] is None and p['name'] == '':
                gap = max(math.hypot(p['x']-x, p['y']-y) - p['hole']/2, 0) - RL
            else:
                gap = pad_d(p, L, x, y) - RL
            need = NPTH_G if (p['name'] in ('',) and p['ref'] in ('X2', 'X1')) else gov(net, p['net'], L)
            if gap - need < bp[0]: bp = (gap - need, dict(obj='pad %s-%s' % (p['ref'], p['name']), net=p['net'], gap=round(gap,4), need=round(need,4), th=p['hole'] > 0))
        m['vl_' + L], m['tr_' + L], m['pd_' + L] = bv, bt, bp
    # NO-PLUG on every SMD pad, both sides, any net
    for side in ('Top', 'Bot'):
        best = (9, None)
        for p in P:
            if p['hole'] > 0 or p['layer'] != side: continue
            if math.hypot(p['x']-x, p['y']-y) > 4: continue
            dcu = pad_d(p, side, x, y) - RL
            dmh = pad_d(p, side, x, y, mexp(p)) - RH
            dml = pad_d(p, side, x, y, mexp(p)) - RL
            margins = [(dcu - 0.0762, 'land-cu'), (dmh - 0.10, 'hole-mask')]
            if p['net'] != net: margins.append((dml - 0.0, 'land-in-mask'))
            mg, why = min(margins)
            if mg < best[0]: best = (mg, dict(pad='%s-%s' % (p['ref'], p['name']), net=p['net'], why=why, cu_gap=round(dcu,4), hole_mask=round(dmh,4)))
        m['noplug_' + side] = best
    # TH pad mask openings (other net), outer sides
    best = (9, None)
    for p in P:
        if p['hole'] <= 0 or p['net'] == net: continue
        if math.hypot(p['x']-x, p['y']-y) > 4: continue
        for side in ('Top', 'Bot'):
            dml = (max(math.hypot(p['x']-x, p['y']-y) - p['hole']/2, 0) if (p['net'] is None and p['name'] == '') else pad_d(p, side, x, y, mexp(p))) - RL
            if dml < best[0]: best = (dml, dict(pad='%s-%s' % (p['ref'], p['name'])))
    m['th_mask'] = best
    m['edge'] = (edge_d(x, y) - RL - 0.40, round(edge_d(x, y) - RL, 4))
    m['mount'] = (min(math.hypot(x-a, y-b) for a, b in MOUNT) - RL - 2.50, None)
    kd = min(math.hypot(max(b[0]-x, 0, x-b[2]), max(b[1]-y, 0, y-b[3])) for b in KO) - RL
    m['keepout'] = (kd - KO_NEED, round(kd, 4))
    an = (9, None)
    if net in SD or net in AN:
        other = AN if net in SD else SD
        dd = 9
        for t in T:
            if t['net'] in other: dd = min(dd, segd(t['x1'], t['y1'], t['x2'], t['y2'], x, y) - t['w']/2 - RL)
        for v in V:
            if v['net'] in other: dd = min(dd, math.hypot(v['x']-x, v['y']-y) - v['d']/2 - RL)
        for p in P:
            if p['net'] in other: dd = min(dd, min(pad_d(p, L, x, y) for L in ('Top', 'Bot')) - RL)
        an = (dd - 0.30, round(dd, 4))
    m['analog'] = an
    return m

if '--calibrate' in A:
    bad = []
    nth = 0
    for k, v in enumerate(V):
        if (v['lo'], v['hi']) != (0, 5): continue
        nth += 1
        m = metrics(v['net'], v['x'], v['y'], {k})
        f = {q: (round(m[q][0], 4), m[q][1]) for q in m if m[q][0] < -1e-6}
        if f: bad.append(((v['net'], round(v['x'], 4), round(v['y'], 4)), f))
    print('calibration: through vias', nth, 'failing', len(bad))
    for b in bad: print('  ', b)
    # tightest margins among existing through vias per test
    sys.exit(0)
ORDER_T = ['via-spacing', 'top-pad', 'through-pad', 'bottom-pad', 'Top-track', 'L3-SIG-track', 'L4-SIG-track',
         'L5-VCC3V3-track', 'Bottom-track', 'edge', 'mount-keepout', 'x3-keepout', 'analog-gate']
LN = {'Top': 'Top', 'L2': 'L2-GND', 'L3': 'L3-SIG', 'L4': 'L4-SIG', 'L5': 'L5-VCC3V3', 'Bot': 'Bottom'}
def names(m):
    out = set()
    for k, (mg, d) in m.items():
        if mg >= -EPS: continue
        if k == 'drill' or k.startswith('vl_'): out.add('via-spacing')
        elif k == 'noplug_Top': out.add('top-pad')
        elif k == 'noplug_Bot': out.add('bottom-pad')
        elif k.startswith('tr_'): out.add(LN[k[3:]] + '-track')
        elif k.startswith('pd_'): out.add('through-pad' if d.get('th') else ('top-pad' if k[3:] == 'Top' else 'bottom-pad' if k[3:] == 'Bot' else 'smd-inner?'))
        elif k == 'th_mask': out.add('through-pad')
        elif k == 'edge': out.add('edge')
        elif k == 'mount': out.add('mount-keepout')
        elif k == 'keepout': out.add('x3-keepout')
        elif k == 'analog': out.add('analog-gate')
    return out
EPS = 1e-6
res = {}
for key, own in sites.items():
    net, ix, iy = key
    x, y = ix*R.U, iy*R.U
    m = metrics(net, x, y, set(own))
    nm = names(m)
    first = next((t for t in ORDER_T if t in nm), None)
    res[(net, round(x,4), round(y,4))] = dict(m=m, fails=sorted(nm), first=first, spans=sorted(SPN[(V[k]['lo'], V[k]['hi'])] for k in own), w=len(own))
passing = [k for k, r in res.items() if not r['fails']]
print('sites', len(res), 'passing', len(passing))
for k in passing: print('  PASS', k, res[k]['spans'])
S = json.load(open(SJ))
sm = {(s['net'], round(s['x'],4), round(s['y'],4)): s for s in S['sites']}
print('screen sites', len(sm), 'key match', len(set(sm) & set(res)))
spass = {k for k, s in sm.items() if s['reason'] is None}
print('screen pass', len(spass), 'mine', len(passing), 'agree', len(spass & set(passing)), 'screen-only', sorted(spass - set(passing)), 'mine-only', sorted(set(passing) - spass))
print('first reason mine  ', dict(Counter(r['first'] for r in res.values() if r['first'])))
print('first reason screen', dict(Counter(s['reason'] for s in sm.values() if s['reason'])))
print('KO_NEED', KO_NEED)
print('first-reason disagreements', sum(1 for k in res if res[k]['first'] != sm[k]['reason']))
print('all-fail mine  ', dict(Counter(n for r in res.values() for n in r['fails']).most_common()))
print('all-fail screen', dict(Counter(n for s in sm.values() for n in s['fails']).most_common()))
dis = Counter(); ex = defaultdict(list)
for k, r in res.items():
    a, b = set(r['fails']), set(sm[k]['fails'])
    for t in a ^ b:
        dis[(t, 'mine' if t in a else 'screen')] += 1
        if len(ex[(t, 'mine' if t in a else 'screen')]) < 3: ex[(t, 'mine' if t in a else 'screen')].append((k, {q: r['m'][q] for q in r['m'] if r['m'][q][0] < 0.02}))
print('per-site test disagreements', dict(dis))
for kk, e in ex.items():
    for z in e: print(' ', kk, z)
sole = Counter(r['fails'][0] for r in res.values() if len(r['fails']) == 1)
print('sole-reason mine', dict(sole))
# via-spacing breakdown: hole vs land, same-net blockers
vs = [r for r in res.values() if 'via-spacing' in r['fails']]
hole = sum(1 for r in vs if r['m']['drill'][0] < -EPS)
print('via-spacing sites', len(vs), 'hole-fail', hole, 'land-only', len(vs) - hole)
print('hole-fail where the WORST drill is same-net', sum(1 for r in vs if r['m']['drill'][0] < -EPS and r['m']['drill'][1].get('same')))
json.dump({'%s|%s|%s' % k: dict(fails=r['fails'], spans=r['spans'], w=r['w'], m={a: [round(b[0], 4), b[1]] for a, b in r['m'].items()}) for k, r in res.items()}, open(OUT, 'w'), indent=0, default=str)

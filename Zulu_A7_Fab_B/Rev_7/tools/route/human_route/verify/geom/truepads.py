"""True pad shapes per layer from the KiCad import of the PcbDoc (read only) matched to the model's pads -> truepads.json"""
import json, math, re, collections, sys
sys.dont_write_bytecode = True
HR = '../../'
src = open(HR + 'P/v/work/kc/base.kicad_pcb', encoding='utf8').read()
tok = re.compile(r'"((?:[^"\\]|\\.)*)"|([()])|([^\s()"]+)')
def parse(s):
    st = [[]]
    for m in tok.finditer(s):
        if m.group(2) == '(':
            st.append([])
        elif m.group(2) == ')':
            x = st.pop(); st[-1].append(x)
        else:
            st[-1].append(m.group(1) if m.group(1) is not None else m.group(3))
    return st[0][0]
T = parse(src)
def g(n, k): return next((x for x in n if isinstance(x, list) and x and x[0] == k), None)
def ga(n, k): return [x for x in n if isinstance(x, list) and x and x[0] == k]
X0, Y1 = 114.2111, 117.7036
LN = {'F.Cu': 'Top Layer', 'In1.Cu': 'L2-GND', 'In2.Cu': 'L3-SIG', 'In3.Cu': 'L4-SIG', 'In4.Cu': 'L5-VCC3V3', 'B.Cu': 'Bottom Layer'}
print([x for x in g(T, 'layers') if isinstance(x, list) and 'Cu' in x[1]])
out = []
stat = collections.Counter()
for f in ga(T, 'footprint'):
    at = [float(v) for v in g(f, 'at')[1:]]; fr = at[2] if len(at) > 2 else 0
    ref = next(p[2] for p in ga(f, 'property') if p[1] == 'Reference')
    for p in ga(f, 'pad'):
        pa = [float(v) for v in g(p, 'at')[1:]]; pr = pa[2] if len(pa) > 2 else 0
        a = math.radians(fr)
        x = at[0] + pa[0] * math.cos(a) + pa[1] * math.sin(a); y = at[1] - pa[0] * math.sin(a) + pa[1] * math.cos(a)
        sz = [float(v) for v in g(p, 'size')[1:]]
        rr = g(p, 'roundrect_rratio'); ch = g(p, 'chamfer_ratio'); ch2 = g(p, 'chamfer')
        dr = g(p, 'drill'); net = g(p, 'net')
        def sh(shape, sz, rr, ch, rot):
            return dict(shape=shape, w=sz[0], h=sz[1], rr=float(rr[1]) if rr else None, ch=float(ch[1]) if ch else None, rot=rot % 360)
        base = sh(p[3], sz, rr, ch, pr)
        lay = g(p, 'layers')[1:]
        cu = list(LN) if '*.Cu' in lay else [l for l in lay if l.endswith('.Cu')]
        lys = {l: base for l in cu}
        ps = g(p, 'padstack')
        if ps:
            for l in ga(ps, 'layer'):
                o = sh(g(l, 'shape')[1], [float(v) for v in g(l, 'size')[1:]], g(l, 'roundrect_rratio'), g(l, 'chamfer_ratio'), pr)
                for k in (['In1.Cu', 'In2.Cu', 'In3.Cu', 'In4.Cu'] if l[1] == 'Inner' else [l[1]]):
                    lys[k] = o
        off = None
        if dr:
            off = g(dr, 'offset')
        r = dict(ref=ref, pad=p[1], net=net[1] if net else '', x=round(x - X0, 6), y=round(Y1 - y, 6), kind=p[2], drill=dr[1:] if dr else None,
                 off=off, layers={LN[k]: v for k, v in lys.items()}, ch=ch2)
        out.append(r)
        stat[(p[2], p[3], rr[1] if rr else None, ch[1] if ch else None, pr % 90, bool(ps), str(off))] += 1
for k, v in stat.items(): print(v, k)
M = json.load(open(HR + 'model_base.json'))
used = set(); worst = 0; bad = 0
for i, p in enumerate(M['pads']):
    c = [(math.hypot(q['x'] - p['x'], q['y'] - p['y']), j) for j, q in enumerate(out) if q['ref'] == p['ref'] and q['pad'] == p['pad'] and j not in used]
    if not c: print('no match', p['ref'], p['pad']); bad += 1; continue
    d, j = min(c); used.add(j); q = out[j]; q['model'] = i
    worst = max(worst, d)
    if d > 1e-4: print('pos', p['ref'], p['pad'], d)
    if q['net'] != p['net']: print('net', p['ref'], p['pad'], p['net'], q['net'])
    if set(q['layers']) != set(p['layers']): print('layers', p['ref'], p['pad'], p['layers'], list(q['layers']))
    for l, s in q['layers'].items():
        w, h = (s['w'], s['h']) if s['rot'] % 180 < 1 else (s['h'], s['w'])
        if abs(s['rot'] % 90) > 1e-6: print('ROT', p['ref'], p['pad'], s['rot'])
        if l in ('Top Layer', 'Bottom Layer') and (abs(w - p['w']) > 2e-4 or abs(h - p['h']) > 2e-4): print('size', p['ref'], p['pad'], l, w, h, p['w'], p['h'])
print('unused', [(q['ref'], q['pad'], q['kind']) for j, q in enumerate(out) if j not in used], 'worst pos', worst, 'n', len(out), bad)
for q in out:
    if q['drill']: print(q['ref'], q['pad'], q['drill'], {k[:3]: (v['shape'], v['w'], v['h'], v['rr'], v['ch'], v['rot']) for k, v in q['layers'].items() if k in ('Top Layer', 'L3-SIG', 'L2-GND')}) if q['pad'] in ('1', 'MS1', 'MH1') or q['ref'] == 'J1' else None
json.dump(out, open('truepads.json', 'w'))

"""gate_ne.py -- gate of the Fab B Rev 5 STEMMA QT NORTH-EAST study (J1 SOUTH, X5 in the NE corner, I2C pull-ups, optional
pin-map changes, movable pull-ups R26 / R93 / R94 ...).  Needs the environment variable NE_SCRATCH (board copies, base cache).  Read-only on the project; writes only <out_dir> (put it in scratch: the result model is ~1 MB).

    python -B gate_ne.py <tag> <spec.json> <plan.json> <out_dir>

spec.json   the SAME file place_ne.py took (the gate rebuilds base_moved from it; nothing else of the placement is trusted)
plan.json   {"remove": [tracks], "remove_vias": [vias], "tracks": [...], "vias": [...],
             "pin_ack": ["JA3", ...] (optional: nets whose protected U1 ball changes on purpose: FAIL -> WARN)}
            track {"net","layer","w","x1","y1","x2","y2"}; layer 'Top Layer' | 'L3-SIG' | 'L4-SIG' | 'Bottom Layer'
            via   {"net","x","y","size","hole","from","to"}   ("span": [...] is accepted instead of from / to)
              lasers 0.30/0.15 Top Layer>L2-GND, L2-GND>L3-SIG, L4-SIG>L5-VCC3V3, L5-VCC3V3>Bottom Layer;
              buried 0.27/0.15 L3-SIG>L4-SIG; through 0.35/0.20 Top Layer>Bottom Layer
            "remove" entries are copied from base.json with the OLD net name (a swapped ball's copper is removed and, if
            kept, added again under the new net).  No "moves": placement comes from the spec only.
Exit 0 = no FAIL (PASS, WARN allowed), 1 = FAIL, 2 = bad input.  Outputs gate.txt, gate.json, result_model.json.

FAIL rules (anything the unmodified base already has is not counted):
  inputs       base md5, plan format, removal entries match exactly one base object each, no duplicates added
  placement    J1 moved only in y, 12 pins shifted by exactly (0, j1_d), pin -> net map unchanged; X5 pin order 1 GND,
               2 VCC3V3, 3 SDA, 4 SCL, tabs GND
  pin_map      a U1 ball that takes a net must be a user I/O (u1_io.json); each net of the base keeps its number of
               U1 balls unless dropped; protected nets (everything but LED*, the two droppable inputs, I2C-*; BTN too) may not
               change ball unless listed in plan pin_ack (then WARN)
  i2c          with X5: pin 3 / 4 nets each reach one user I/O ball (or PMOD-4 / PMOD-3); WARN if no pull-up to VCC3V3
  drc          exact clearance / hole-hole / edge 0.30 DRC of the whole board with the SDRAM rules: new violations
  route_check  the project's independent plan checker (edge 0.40, no corner squares) on the added copper
  widths       board Width rules (tools/widthcheck.py on a scratch PcbDoc)
  conn         open connections 0; no copper island without a pad; no copper on a net without pads
  dead         prune_stubs dead tracks / vias 0
  via_types    allowed via types only; no track on L2 / L5
  through_smd  through-via land overlapping an SMD pad (any net)                       microvia in pad: WARN (new ones)
  holes        hole-to-hole < 0.24 on a shared layer, TH pads included                 new projected overlap of
               different-net holes on disjoint spans: WARN
  edge         new / moved copper < 0.40 from the outline; X5 tabs < 0.30 FAIL, < 0.40 WARN (sister board released 0.30)
  webs         solder-mask webs < 0.10, openings of different nets merged              new webs < 0.11 WARN
  bodies       body_check overlaps new; Component Clearance 0.254 (X2 housings 0.05) for every moved / new part; a body
               outside the outline; X5 mouth face more than 1.0 inside or past its edge; X5 plug box over a Top body
  hand_gap     Bottom SMD copper to J1 lands < 0.50 FAIL, < 1.00 WARN; Top < 0.50 WARN
  silk         new silk findings < 0.254 (copper metric FAIL, opening metric WARN), J1 pin-1 dot, X2 labels
  planes       plane-net object off the main L2 / L5 pour (model) more than on the base
  moved_nets   every net of a moved / new two-pad part is ONE island that reaches its other parts (R93, R94, R26 ...)
  voids        WARN: new signal track running > 1.0 mm in one piece over a void of its reference plane pour (model)
  relief       J1-5 / -11 / -6 / -12 spokes: 0 FAIL, < 4 WARN; another TH pad losing spokes WARN
  usb_sdram    USB_D_P/N hash 8e4660cf, 55 SDRAM nets copper identical, no new L2 void / via within 0.10 of the pair
  x3_keepouts  new Top copper in the X3 keep-outs (only looked at when the plan adds copper west of x 20)
INFO: margins (WARN under the 0.10 aim), octilinear (off-45 / acute joints WARN), counts and net lengths.
"""
import contextlib
import hashlib
import io
import json
import math
import os
import pickle
import subprocess
import sys
from collections import Counter, OrderedDict, defaultdict

sys.dont_write_bytecode = True
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
sys.path.insert(0, HERE + '/harness')
import r5lib as L  # noqa: E402
import judge as J  # noqa: E402
import planeweb as PW  # noqa: E402
import relief as RF  # noqa: E402
import silkgeo as S  # noqa: E402
import fix_checks as FC  # noqa: E402
import body_check as BC  # noqa: E402
import prune_stubs as PS  # noqa: E402
import route_check5 as RC  # noqa: E402
JL, SK, SL, R, C = L.JL, L.SK, L.SL, J.R, J.C
STACK = L.STACK
W, H = L.W, L.H
IO = json.load(open(HERE + '/harness/u1_io.json'))
FREE = ('LED', 'I2C-', 'FT-PWREN#', 'UART_FT_DTR#')
HOLE, EDGE, AIM = 0.24, 0.40, 0.10


def free_net(n):
    return n == '' or n.startswith(FREE)


def layers_of(k, o):
    return set(J.pad_layers(o)) if k == 'p' else {o['layer']} if k == 't' else set(o['span'])


def objs(M):
    return [('p', p) for p in M['pads']] + [('t', t) for t in M['tracks']] + [('v', v) for v in M['vias']]


def edge_gap(k, o):
    b = J.bbox(k, o)
    return min(b[0], b[1], W - b[2], H - b[3])


def slot_gap(v, p):
    yy = min(max(v['y'], p['y'] - 0.35), p['y'] + 0.35)
    return math.hypot(p['x'] - v['x'], yy - v['y']) - 0.30 - v['hole'] / 2


def rect(p):
    return [(p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), (p['x'] + p['w'] / 2, p['y'] - p['h'] / 2),
            (p['x'] + p['w'] / 2, p['y'] + p['h'] / 2), (p['x'] - p['w'] / 2, p['y'] + p['h'] / 2)]


def octagon(p):
    a, b, c = p['w'] / 2, p['h'] / 2, min(p['w'], p['h']) / 4
    return [(p['x'] + dx, p['y'] + dy) for dx, dy in ((-a + c, -b), (a - c, -b), (a, -b + c), (a, b - c), (a - c, b), (-a + c, b),
                                                      (-a, b - c), (-a, -b + c))]


def through_rows(M):
    """vias whose land overlaps an SMD pad of a layer they touch: (kind, via, pad, depth)"""
    out = []
    smd = [p for p in M['pads'] if not p['drill'] and p['layers']]
    for v in M['vias']:
        for p in smd:
            if abs(p['x'] - v['x']) > 6 or abs(p['y'] - v['y']) > 6 or not set(p['layers']) & set(v['span']):
                continue
            g = C.pad_point(p, v['x'], v['y']) - v['size'] / 2
            if g < -1e-6:
                out.append(('through' if v['span'] == STACK else 'micro', J.desc('v', v), '%s-%s(%s)' % (p['ref'], p['pad'], p['net']),
                            round(-g, 4)))
    return out


def projected(M):
    """different-net vias whose holes overlap in projection on disjoint spans"""
    g = defaultdict(list)
    for i, v in enumerate(M['vias']):
        g[(int(v['x']), int(v['y']))].append(i)
    rows = set()
    for i, v in enumerate(M['vias']):
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for j in g.get((int(v['x']) + dx, int(v['y']) + dy), ()):
                    o = M['vias'][j]
                    if j <= i or o['net'] == v['net'] or set(o['span']) & set(v['span']):
                        continue
                    if math.hypot(o['x'] - v['x'], o['y'] - v['y']) < (o['hole'] + v['hole']) / 2 - 1e-6:
                        rows.add(tuple(sorted((J.desc('v', v), J.desc('v', o)))))
    return rows


def run_geom(model, comps, out):
    """harness/geom.py (overlay of the scratch PcbDoc + this model's pads and bodies)"""
    mp, cp, gp = out + '/_geom_model.json', out + '/_geom_comps.json', out + '/_geom.json'
    json.dump(model, open(mp, 'w'))
    json.dump(comps, open(cp, 'w'))
    r = subprocess.run([sys.executable, '-B', HERE + '/harness/geom.py', L.pcb(), mp, cp, L.TOOLS, gp], cwd=L.TOOLS, capture_output=True,
                       text=True)
    if r.returncode:
        raise RuntimeError('geom.py: ' + r.stderr[-1500:])
    G = json.load(open(gp))
    lw = {(p['ref'], p['pad']): p['layer_wh'] for p in model['pads'] if p.get('layer_wh')}
    for p in G['pads']:
        x = lw.get((p['ref'], p['pad']), {}).get('%s Layer' % p['side'])
        if x:
            p['w'], p['h'] = float(x[0]), float(x[1])
        p['cu'] = [p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2]
    for f in (mp, cp, gp):
        os.remove(f)
    return G


def body_rows(M, comps):
    parts = BC.build(M, comps)
    return parts, {tuple(r[:5]): r[5] for r in BC.check(parts, None, 0.10)}


def orphan_copper(M):
    """tracks / vias in an island that holds no pad and no plane tie"""
    isl = C.islands(M)
    ut, uv = set(), set()
    for gs in isl.values():
        for g in gs:
            if g['pads'] or g.get('plane'):
                ut |= set(g['tracks'])
                uv |= set(g['vias'])
    return [J.desc('t', t) for i, t in enumerate(M['tracks']) if i not in ut] + [J.desc('v', v) for i, v in enumerate(M['vias']) if i not in uv]


def l2_voids(M):
    pair = [t for t in M['tracks'] if t['net'] in JL.USB_NETS]

    def gp(x, y):
        return min(C.seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], x, y) - t['w'] / 2 for t in pair)
    o = set()
    for v in M['vias']:
        if v['net'] != 'GND' and 'L2-GND' in v['span']:
            c = 0.175 if v['span'] == STACK else 0.09
            if gp(v['x'], v['y']) - (v['size'] / 2 + c) < AIM - 1e-4:
                o.add(J.desc('v', v))
    return o


def quiet(fn, *a):
    with contextlib.redirect_stdout(io.StringIO()):
        return fn(*a)


def base_state():
    """everything measured on the unmodified base, cached in scratch (keyed by the harness sources)"""
    key = hashlib.md5()
    for f in sorted(os.listdir(HERE + '/harness')) + ['../gate_ne.py']:
        if f.endswith(('.py', '.json')):
            key.update(open(HERE + '/harness/' + f, 'rb').read())
    path = L.SCRATCH + '/base_state_%s.pkl' % key.hexdigest()[:12]
    if os.path.exists(path):
        return pickle.load(open(path, 'rb'))
    b = L.build({})
    M = b['base_moved']
    P0 = SL.read_pcb(L.pcb())
    out = L.SCRATCH + '/base_%d' % os.getpid()
    os.makedirs(out, exist_ok=True)
    G = run_geom(M, b['comps'], out)
    SK.set_mask(G, P0)
    st = {'drc': J.drc(M), 'webs': SK.webs(M, P0), 'P0': P0, 'planes': quiet(PW.run, M, 'base'), 'relief': RF.spokes(M),
          'through': through_rows(M), 'projected': projected(M), 'body': body_rows(M, b['comps'])[1], 'usb': J.usb_metrics(M),
          'silk': {m: SK.full(G, m) for m in ('copper', 'opening')}, 'dead': [len(x) for x in PS.analyse(M)[:2]],
          'orphans': orphan_copper(M)}
    os.rmdir(out)
    tmp = path + '.%d' % os.getpid()
    with open(tmp, 'wb') as fh:
        pickle.dump(st, fh)
    os.replace(tmp, path)
    return st


def main():
    if len(sys.argv) != 5:
        print(__doc__)
        return 2
    tag, spec_p, plan_p, out = sys.argv[1:5]
    os.makedirs(out, exist_ok=True)
    ck = OrderedDict()

    def put(name, fails, warns, summary, **data):
        ck[name] = dict(status='FAIL' if fails else 'WARN' if warns else 'PASS', summary=summary, problems=list(fails), warnings=list(warns), **data)
    spec, P = json.load(open(spec_p)), json.load(open(plan_p))
    if P.get('moves'):
        print('plan "moves" must be empty: placement comes from the spec')
        return 2
    for k in ('remove', 'remove_vias', 'tracks', 'vias'):
        P.setdefault(k, [])
    B0 = L.load_base()
    b = L.build(spec)
    Bm = b['base_moved']
    st = base_state()

    # ---------------------------------------------------------------- inputs / composition
    f = []
    if (len(B0['pads']), len(B0['tracks']), len(B0['vias'])) != L.COUNTS:
        f.append('base counts')
    kt, kv, probs = J.emit_match(Bm, P)
    f += probs[:10]
    newv = [dict(v, span=JL.span(v)) for v in P['vias']]
    Res = {'board': Bm['board'], 'planes': Bm['planes'], 'pads': Bm['pads'],
           'tracks': [t for i, t in enumerate(Bm['tracks']) if i not in kt] + [dict(t) for t in P['tracks']],
           'vias': [v for i, v in enumerate(Bm['vias']) if i not in kv] + newv}
    ct = Counter(JL.tk(t) for t in Res['tracks'])
    cv = Counter(JL.vk(v) for v in Res['vias'])
    dup = [str(k) for k in {JL.tk(t) for t in P['tracks']} if ct[k] > 1] + [str(k) for k in {JL.vk(v) for v in newv} if cv[k] > 1]
    f += ['added copper duplicates existing copper: ' + x for x in dup[:5]]
    put('inputs', f, [], 'base %s; plan removes %d+%d, adds %d+%d; J1 d %.3f; new parts %s' % (
        L.BASE_MD5[:8], len(P['remove']), len(P['remove_vias']), len(P['tracks']), len(P['vias']), b['j1_d'], sorted(b['added'])))
    b_t, b_v = Counter(JL.tk(t) for t in B0['tracks']), Counter(JL.vk(v) for v in B0['vias'])
    add_t = [t for t in P['tracks'] if JL.tk(t) not in b_t]
    add_v = [v for v in newv if JL.vk(v) not in b_v]
    p0 = {(p['ref'], p['pad']): p for p in B0['pads']}
    chg = [p for p in Res['pads'] if (p['ref'], p['pad']) not in p0 or
           any(p[k] != p0[(p['ref'], p['pad'])][k] for k in ('x', 'y', 'w', 'h', 'layers'))]
    touched = sorted({o['net'] for o in P['remove'] + P['remove_vias'] + P['tracks'] + P['vias']})
    added_obj = [('t', t) for t in add_t] + [('v', x) for x in add_v] + [('p', p) for p in chg]

    # ---------------------------------------------------------------- placement, J1
    f = []
    xn = {}
    for p in Res['pads']:
        if p['ref'] == 'J1':
            q = p0[('J1', p['pad'])]
            if p['net'] != q['net']:
                f.append('J1-%s net %s -> %s' % (p['pad'], q['net'], p['net']))
            if abs(p['x'] - q['x']) > 1e-4 or abs(p['y'] - q['y'] - b['j1_d']) > 1.1e-4 or p['drill'] != q['drill']:
                f.append('J1-%s is not the shifted pad' % p['pad'])
        elif p['ref'] == 'X5':
            xn[p['pad']] = p['net']
    if xn and (xn['1'], xn['2'], xn['MP1'], xn['MP2']) != ('GND', 'VCC3V3', 'GND', 'GND'):
        f.append('X5 power pins are not in STEMMA QT order: %s' % xn)
    if xn and ('SCL' in xn['3'] or 'SDA' in xn['4']):
        f.append('X5 signal pins are not in STEMMA QT order (3 SDA, 4 SCL): %s' % xn)
    put('placement', f, [], 'moved %s; added %s' % ({r: (n['x'], n['y'], n['rot']) for r, n in b['new'].items()},
                                                   {r: (n['x'], n['y'], n['rot'], n['layer']) for r, n in b['added'].items()}))

    # ---------------------------------------------------------------- pin map, I2C
    f, w = [], []
    c0 = Counter(p['net'] for p in B0['pads'] if p['ref'] == 'U1')
    c1 = Counter(p['net'] for p in Res['pads'] if p['ref'] == 'U1')
    ack = set(P.get('pin_ack') or [])
    for ball, old, new in b['pin_changes']:
        bn = ball.split('-')[1]
        if bn not in IO or old == 'PUDC_B':
            f.append('%s (%s) is not a user I/O that can be re-used' % (ball, old))
        for n in (old, new):
            if not free_net(n):
                (w if n in ack else f).append('protected net %s changes ball (%s: %s -> %s)' % (n, ball, old, new))
    for n in sorted(set(c0) | set(c1)):
        if n and c0[n] != c1[n] and not n.startswith('I2C-') and n not in b['drop']:
            f.append('net %s has %d U1 balls, base %d' % (n, c1[n], c0[n]))
    put('pin_map', f, w, 'changes %s; dropped %s' % (b['pin_changes'] or 'none', b['drop'] or 'none'), changes=b['pin_changes'])
    f, w, info = [], [], {}
    if xn:
        for pin, role in (('3', 'SDA'), ('4', 'SCL')):
            n = xn[pin]
            balls = [p['pad'] for p in Res['pads'] if p['ref'] == 'U1' and p['net'] == n]
            pu = [ref for ref in sorted({p['ref'] for p in Res['pads'] if p['net'] == n and p['ref'].startswith('R')})
                  if {p['net'] for p in Res['pads'] if p['ref'] == ref} == {n, 'VCC3V3'}]
            if n.startswith('PMOD-'):
                if {'3': 'PMOD-4', '4': 'PMOD-3'}[pin] != n:
                    w.append('X5-%s on %s: the Digilent I2C Pmod order is pin 3 SCL / pin 4 SDA' % (pin, n))
            elif len(balls) != 1 or balls[0] not in IO:
                f.append('%s net %s: U1 balls %s' % (role, n, balls))
            if not pu:
                w.append('%s net %s has no pull-up to VCC3V3' % (role, n))
            info[role] = {'net': n, 'ball': balls, 'pullup': pu, 'len_mm': round(sum(JL.tlen(t) for t in Res['tracks'] if t['net'] == n), 2),
                          'vias': sum(1 for v in Res['vias'] if v['net'] == n)}
        if xn['3'] == xn['4']:
            f.append('SDA and SCL on one net')
    put('i2c', f, w, json.dumps(info) if info else 'no X5 in the spec', info=info)

    # ---------------------------------------------------------------- DRC
    sd, _ = JL.sdram_nets(B0)
    vio = J.drc(Res)
    nd = sorted(s for k, s in vio.items() if k not in st['drc'])
    put('drc', nd[:25], [], 'violations %d (base %d), new %d' % (len(vio), len(st['drc']), len(nd)), new=nd)
    json.dump(Bm, open(out + '/_bm.json', 'w'))
    json.dump(dict(P, moves=[]), open(out + '/_plan.json', 'w'))
    r = subprocess.run([sys.executable, '-B', HERE + '/harness/rc_edge.py', out + '/_plan.json', out + '/_bm.json', str(EDGE)],
                       capture_output=True, text=True, cwd=L.TOOLS)
    ln = r.stdout.strip().splitlines()
    put('route_check', ([x.strip() for x in ln if x.startswith('  ')][:20] or ['exit %d: %s' % (r.returncode, (r.stderr or r.stdout)[-300:])])
        if r.returncode else [], [], ' | '.join(ln[-2:])[:200])
    r = subprocess.run([sys.executable, '-B', L.TOOLS + '/widthcheck.py', L.pcb(), out + '/_plan.json', HERE + '/harness/extra_classes.json'],
                       capture_output=True, text=True, cwd=L.TOOLS)
    wl = r.stdout.strip().splitlines()
    bad = [x for x in wl if x.startswith('WIDTH ')]
    ok = r.returncode == 0 and wl and 'width violations 0 ' in wl[-1] + ' '
    put('widths', bad[:10] or ([] if ok else ['widthcheck: ' + (r.stderr or r.stdout)[-300:]]), [], wl[-1][:120] if wl else '')
    os.remove(out + '/_bm.json')
    os.remove(out + '/_plan.json')

    # ---------------------------------------------------------------- connectivity, dead copper
    isl = C.islands(Res)
    oc = C.open_count(isl)
    f = ['open %s x%d: %s' % (n, k, [sorted({'%s-%s' % (Res['pads'][i]['ref'], Res['pads'][i]['pad']) for i in g['pads']})[:4] for g in isl[n]][:4])
         for n, k in sorted(oc.items()) if k]
    live = {p['net'] for p in Res['pads'] if p['net']}
    f += ['copper on net %s, which has no pad' % n for n in sorted({o['net'] for o in Res['tracks'] + Res['vias']} - live)]
    orp = orphan_copper(Res)
    f += ['copper island without a pad: ' + x for x in orp if x not in st['orphans']][:10]
    put('conn', f, [], 'open %d on %d nets; orphan copper %d (base %d)' % (sum(oc.values()), sum(1 for k in oc.values() if k), len(orp),
                                                                          len(st['orphans'])))
    f, rows = [], []
    mv = set(b['new']) | set(b['added'])
    for n in sorted({p['net'] for p in Res['pads'] if p['ref'] in mv and p['ref'] not in ('J1', 'X5') and p['net']}):
        gs = isl.get(n, [])
        refs = [sorted({'%s-%s' % (Res['pads'][i]['ref'], Res['pads'][i]['pad']) for i in g['pads']}) for g in gs]
        plane = n in ('GND', 'VCC3V3')
        lone = [q for g, q in zip(gs, refs) if any(x.split('-')[0] in mv for x in q) and not g.get('plane')] if plane else (refs if oc.get(n) else [])
        rows.append('%s %s' % (n, 'plane' if plane else refs))
        if lone or (not plane and (len(refs) != 1 or len(refs[0]) < 2)):
            f.append('%s is not one piece at the moved part: %s' % (n, [q[:5] for q in lone or refs]))
    put('moved_nets', f, [], '; '.join(rows)[:600])
    dt, dv = PS.analyse(Res)[:2]
    f = ['%s' % (J.desc('t', t) if isinstance(t, dict) else t,) for t in dt][:12] + ['%s' % (J.desc('v', x) if isinstance(x, dict) else x,) for x in dv][:12]
    put('dead', f, [], 'dead tracks %d, vias %d (base %s)' % (len(dt), len(dv), st['dead']))

    # ---------------------------------------------------------------- vias, holes
    f = ['via type not allowed: ' + J.desc('v', x) for x in newv if JL.vtype(x) is None]
    f += ['track on a plane layer: ' + J.desc('t', t) for t in P['tracks'] if t['layer'] not in ('Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer')]
    put('via_types', f, [], 'added %s' % dict(Counter(JL.vtype(x) or '?' for x in newv)))
    th = through_rows(Res)
    f = ['%s in %s (%.3f)' % r_[1:] for r_ in th if r_[0] == 'through' and r_ not in st['through']]
    w = ['%s in %s (%.3f)' % r_[1:] for r_ in th if r_[0] == 'micro' and r_ not in st['through']]
    put('through_smd', f, w[:12], 'through vias over SMD pads: new %d (base %d); microvias in pad: new %d (base %d)' % (
        len(f), sum(1 for x in st['through'] if x[0] == 'through'), len(w), sum(1 for x in st['through'] if x[0] == 'micro')))
    f, mn = [], 99.0
    akeys = {JL.vk(x) for x in add_v}
    subj = [('v', x) for x in Res['vias'] if JL.vk(x) in akeys] + [('p', p) for p in chg if p['drill'] > 0]
    allh = [('v', x) for x in Res['vias']] + [('p', p) for p in Res['pads'] if p['drill'] > 0]
    for ks, s in subj:
        for kh, o in allh:
            if o is s or abs(o['x'] - s['x']) > 3 or abs(o['y'] - s['y']) > 3 or (ks == kh == 'p' and o['ref'] == s['ref']):
                continue
            if ks == kh == 'v' and (not set(o['span']) & set(s['span']) or math.hypot(o['x'] - s['x'], o['y'] - s['y']) < 1e-6):
                continue
            g = math.hypot(o['x'] - s['x'], o['y'] - s['y']) - (o['hole'] if kh == 'v' else o['drill']) / 2 - (s['hole'] if ks == 'v' else s['drill']) / 2
            if kh == 'p' and o['ref'] == 'X1' and o['pad'] in ('MS1', 'MS2') and ks == 'v':
                g = slot_gap(s, o)
            mn = min(mn, g)
            if g < HOLE - 1e-4:
                f.append('%s | %s %.4f' % (J.desc(ks, s), J.desc(kh, o), g))
    pj = projected(Res)
    put('holes', f[:12], ['projected overlap ' + ' | '.join(x) for x in sorted(pj - st['projected'])][:12],
        'min hole gap of new / moved holes %s; projected different-net overlaps %d (base %d)' % (
            round(mn, 4) if mn < 99 else 'n/a', len(pj), len(st['projected'])))

    # ---------------------------------------------------------------- edge, margins
    f, w, rows = [], [], []
    for k, o in added_obj:
        e = edge_gap(k, o)
        row = (round(e, 4), J.desc(k, o))
        rows.append(row)
        if k == 'p' and o['ref'] == 'X5' and o['pad'].startswith('MP'):
            if e < 0.30 - 1e-4:
                f.append('X5 tab %s' % (row,))
            elif e < EDGE - 1e-4:
                w.append('X5 tab %s: under 0.40, the sister board released 0.30' % (row,))
        elif e < EDGE - 1e-4:
            f.append(str(row))
    rows.sort()
    put('edge', f[:12], w, 'new / moved copper min to the outline %s' % (rows[:2] or 'n/a'))
    OB = objs(Res)
    bb = [J.bbox(k, o) for k, o in OB]
    marg = []
    for k, o in added_obj:
        q = J.bbox(k, o)
        lo = layers_of(k, o)
        for (k2, o2), b2 in zip(OB, bb):
            if b2[0] > q[2] + .12 or b2[2] < q[0] - .12 or b2[1] > q[3] + .12 or b2[3] < q[1] - .12:
                continue
            if (o2.get('net') and o2['net'] == o['net']) or not lo & layers_of(k2, o2) or (k == k2 == 'p' and o['ref'] == o2['ref']):
                continue
            g = J.gap(k, o, k2, o2)
            if g < AIM - 1e-4:
                marg.append('%.4f %s | %s' % (g, J.desc(k, o), J.desc(k2, o2)))
    marg.sort()
    put('margins', [], marg[:12], 'new / moved copper closer than the 0.10 aim: %d' % len(marg))

    # ---------------------------------------------------------------- mask webs
    P_res = b['patch'](st['P0'])
    wr = SK.webs(Res, P_res)
    kb = {SK.web_key(r_): r_[0] for r_ in st['webs']['rows']}
    newweb = [r_ for r_ in wr['rows'] if SK.web_key(r_) not in kb or r_[0] < kb[SK.web_key(r_)] - 1e-6]
    f = ['web ' + SK.web_str(r_) for r_ in newweb if r_[0] < wr['rule'] - SL.EPS] + ['pad record mismatch %s' % (x,) for x in wr['warn'][:5]]
    crefs = {p['ref'] for p in chg}
    for side in SL.SIDES:
        O = wr['O'][side]
        for o in O:
            if o['ref'] not in crefs:
                continue
            for q in O:
                if q is not o and q['net'] != o['net'] and abs(q['x'] - o['x']) < 4 and abs(q['y'] - o['y']) < 4 and SL.gap(o, q) < SL.TOUCH:
                    f.append('openings merged: %s-%s(%s) / %s-%s(%s) %s' % (o['ref'], o['pad'], o['net'], q['ref'], q['pad'], q['net'], side))
    put('webs', f[:12], ['web ' + SK.web_str(r_) for r_ in newweb if r_[0] >= wr['rule'] - SL.EPS][:8],
        'webs listed %d (base %d), new or smaller %d' % (len(wr['rows']), len(st['webs']['rows']), len(newweb)))

    # ---------------------------------------------------------------- bodies
    parts, br = body_rows(Res, b['comps'])
    f, w = [], []
    for k, g in sorted(br.items(), key=lambda kv: kv[1]):
        if k not in st['body'] or g < st['body'][k] - 1e-6:
            (f if g < 0 else w).append('%s %.3f' % (' '.join(str(x) for x in k), g))
    movers = {r_: n for r_, n in list(b['new'].items()) + list(b['added'].items())}
    pat = {c['ref']: c['pattern'] for c in b['comps']['comps']}
    near = {}
    for ref, n in movers.items():
        s = 'Top' if n['layer'] == 'TOP' else 'Bottom'
        lst = []
        for x in parts[s].get(ref, {}).get('body', []):
            for o, vv in parts[s].items():
                if o.split('[')[0] != ref:
                    rule = 0.05 if o.startswith('X2') else 0.254
                    lst += [(round(BC.gap(x, y), 4), o, rule) for y in vv['body']]
            if min(x[0], x[1], W - x[2], H - x[3]) < -1e-6:
                f.append('%s body outside the outline: %s' % (ref, [round(u, 3) for u in x]))
            elif pat[ref].startswith('C') and min(x[0], W - x[2]) < 3.0:
                w.append('MLCC %s %.2f mm from a V-scored short edge' % (ref, min(x[0], W - x[2])))
        if not lst:
            f.append('%s has no body in body_check' % ref)
        lst.sort(key=lambda r_: r_[0] - r_[2])
        near[ref] = lst[:2]
        f += ['Component Clearance %s to %s %.4f < %.3f' % (ref, r_[1], r_[0], r_[2]) for r_ in lst if r_[0] < r_[2] - 1e-4]
    if 'X5' in b['added']:
        n = b['added']['X5']
        face = L.rot_box((-3.0, -2.18, 3.0, -2.18), n['x'], n['y'], n['rot'])
        ins = {90: W - face[2], 0: face[1], 180: H - face[3], 270: face[0]}[int(n['rot'])]
        near['X5 face inside its edge'] = round(ins, 3)
        if not -1e-6 <= ins <= 1.0 + 1e-6:
            f.append('X5 mouth face %.3f inside its edge (0 .. 1.0 allowed)' % ins)
        plug = L.rot_box((-3.5, -2.18 - L.X5_PLUG_OUT, 3.5, -2.18), n['x'], n['y'], n['rot'])
        for o, vv in parts['Top'].items():
            if o != 'X5' and any(BC.gap(plug, y) < 0 for y in vv['body']):
                f.append('X5 plug hits the body of %s' % o)
        near['Pmod module y'] = [round(12.70 + b['j1_d'] - L.PMOD_W / 2, 2), round(12.70 + b['j1_d'] + L.PMOD_W / 2, 2)]
    put('bodies', f[:15], w[:12], 'findings %d (base %d); nearest %s' % (len(br), len(st['body']), near), nearest=near)

    # ---------------------------------------------------------------- hand-solder gap
    f, w, best = [], [], {}
    j1 = [(p, octagon(p) if p['pad'] != '1' else rect(p)) for p in Res['pads'] if p['ref'] == 'J1']
    for side in ('Bottom', 'Top'):
        lst = []
        for p in Res['pads']:
            if p['ref'] != 'J1' and not p['drill'] and (side + ' Layer') in p['layers'] and p['x'] > 58:
                lst += [(round(SL.core_dist(A, rect(p)), 4), 'J1-' + j['pad'], '%s-%s' % (p['ref'], p['pad'])) for j, A in j1]
        lst.sort()
        best[side] = lst[:3]
        for r_ in lst:
            if side == 'Bottom' and r_[0] < 0.50 - 1e-4:
                f.append('%s %s' % (side, r_))
            elif r_[0] < (1.0 if side == 'Bottom' else 0.5) - 1e-4:
                w.append('%s %s' % (side, r_))
    put('hand_gap', f[:8], w[:8], 'SMD copper to J1 lands: Bottom %s (Rev 4 1.3704), Top %s' % (best['Bottom'][:2], best['Top'][:1]))

    # ---------------------------------------------------------------- silk
    G = run_geom(Res, b['comps'], out)
    SK.set_mask(G, P_res)
    inf = SK.apply_change(G, b['cur'], b['new'], {})
    f, w = list(inf['problems']), []
    for m in spec.get('silk_moves') or []:
        hit = [t for t in G['texts'] if t['kind'] == 'free' and t['text'] == m['text'] and
               math.hypot(t['x'] - m['from'][0], t['y'] - m['from'][1]) < 0.02]
        if len(hit) != 1:
            f.append('silk_moves %s: %d matching free texts' % (m, len(hit)))
        else:
            hit[0]['x'], hit[0]['y'] = [float(u) for u in m['to']]
    G['tracks'] += b['ink']['tracks']
    G['arcs'] += b['ink']['arcs']
    for metric, dst in (('copper', f), ('opening', w)):
        dst += ['%s: %s | %s %.3f' % ((metric,) + tuple(x)) for x in SK.full(G, metric) if x not in st['silk'][metric]][:10]
    dots = [a for a in G['arcs'] if a['ref'] == 'J1' and a['layer'] == 33]
    j1p = next(p for p in Res['pads'] if p['ref'] == 'J1' and p['pad'] == '1')
    dd = [round(math.hypot(a['cx'] - j1p['x'], a['cy'] - j1p['y']), 3) for a in dots]
    if len(dots) != 1 or dd[0] > 2.0:
        f.append('J1 pin-1 dot is not beside pad 1: %s' % dd)
    for k, t in SK.x2_labels(G).items():
        if 'problem' in t or t['below_copper']:
            f.append('X2 label %s %s' % (k, t.get('problem') or t['below_copper']))
    for t in S.shown_texts(G, {}):
        if t['kind'] == 'free' and t['layer'] == 33:
            for ref in ('J1', 'X5'):
                if ref in movers and any(S.bgap(S.box_of(t), bx) < 0 for bx in G['bodies'].get('Top', {}).get(ref, [])):
                    w.append('label %r under %s' % (t['text'], ref))
    put('silk', f[:12], w[:12], 'J1 dot at %s, %s from pad 1' % ([(round(a['cx'], 3), round(a['cy'], 3)) for a in dots], dd))

    # ---------------------------------------------------------------- planes, relief
    pr = quiet(PW.run, Res, 'res')
    f = []
    for l_ in pr:
        for m_ in pr[l_]:
            a_, c_ = pr[l_][m_]['objects_off_main'], st['planes'][l_][m_]['objects_off_main']
            if len(a_) > len(c_):
                f.append('%s %s: %d plane-net objects off the main pour (base %d): %s' % (l_, m_, len(a_), len(c_), a_[:6]))
    q0, q1 = st['planes'], pr
    put('planes', f, [], '; '.join('%s main %.1f -> %.1f mm2, components %d -> %d' % (
        l_, q0[l_]['raw']['main_area_mm2'], q1[l_]['raw']['main_area_mm2'], q0[l_]['raw']['components'], q1[l_]['raw']['components']) for l_ in q1))
    sp = RF.spokes(Res)
    f, w = [], []
    for k, r_ in sp.items():
        bad = [(s['dir'], s['nearest'], s['clear_margin']) for s in r_['spokes'] if not s['ok']]
        if k in ('J1-5', 'J1-11', 'J1-6', 'J1-12'):
            if r_['ok'] < 4:
                (f if r_['ok'] == 0 else w).append('%s %d of 4 spokes: %s' % (k, r_['ok'], bad))
        elif k in st['relief'] and r_['ok'] < st['relief'][k]['ok']:
            w.append('%s spokes %d -> %d: %s' % (k, st['relief'][k]['ok'], r_['ok'], bad))
    put('relief', f, w, 'spokes %s' % {k: sp[k]['ok'] for k in ('J1-5', 'J1-11', 'J1-6', 'J1-12')})

    # ---------------------------------------------------------------- reference plane under the new signal tracks
    w, tot = [], 0.0
    ras = {l_: RF.raster(Res, l_, n_) for l_, n_ in RF.PLANES}
    for t in add_t:
        if t['net'] in ('GND', 'VCC3V3') or JL.tlen(t) < 1e-6:
            continue
        lab = ras['L2-GND' if t['layer'] in ('Top Layer', 'L3-SIG') else 'L5-VCC3V3'][0]
        mine = [(p['x'], p['y'], p['w'] / 2 + 0.30) for p in Res['pads'] if p['drill'] and p['net'] == t['net']] + \
            [(x['x'], x['y'], x['size'] / 2 + 0.22) for x in Res['vias'] if x['net'] == t['net']]          # own antipads
        n_, run_, best_ = max(1, int(JL.tlen(t) / 0.02)), 0, (0, (0, 0))
        for k in range(n_ + 1):
            x, y = t['x1'] + (t['x2'] - t['x1']) * k / n_, t['y1'] + (t['y2'] - t['y1']) * k / n_
            i, j = int(round(x / RF.G)), int(round(y / RF.G))
            void = not lab[min(j, lab.shape[0] - 1), min(i, lab.shape[1] - 1)] and not any(math.hypot(x - a, y - c_) < r_ for a, c_, r_ in mine)
            run_ = run_ + 1 if void else 0
            tot += JL.tlen(t) / n_ if run_ else 0
            best_ = max(best_, (run_, (round(x, 2), round(y, 2))))
        if best_[0] * JL.tlen(t) / n_ > 1.0:
            w.append('%.2f mm over a void ending %s: %s' % (best_[0] * JL.tlen(t) / n_, best_[1], J.desc('t', t)))
    put('voids', [], w[:8], 'new signal track over reference-plane voids, total %.2f mm' % tot)

    # ---------------------------------------------------------------- USB / SDRAM / X3
    u = J.usb_metrics(Res)
    h = hashlib.md5(json.dumps(u['geom']).encode()).hexdigest()
    f = [] if h == L.USB_HASH else ['USB geometry hash %s' % h]
    f += ['new L2 void / via beside the USB pair: ' + x for x in sorted(l2_voids(Res) - l2_voids(B0))]
    if Counter(JL.tk(t) for t in Res['tracks'] if t['net'] in sd) != Counter(JL.tk(t) for t in B0['tracks'] if t['net'] in sd) or \
       Counter(JL.vk(x) for x in Res['vias'] if x['net'] in sd) != Counter(JL.vk(x) for x in B0['vias'] if x['net'] in sd):
        f.append('SDRAM copper changed: %s' % sorted(set(touched) & set(sd)))
    if [p for p in chg if p['net'] in sd]:
        f.append('an SDRAM pad moved')
    put('usb_sdram', f, [], 'USB hash %s; %d SDRAM nets' % (h[:8], len(sd)))
    f = []
    west = [('t', t) for t in add_t if min(t['x1'], t['x2']) < 20] + [('v', x) for x in add_v if x['x'] < 20]
    if west:
        kos, _ = JL.x3_keepouts(L.pcb())
        for q in JL.ko_pads(kos):
            for k, o in west:
                if 'Top Layer' in q['layers'] and 'Top Layer' in layers_of(k, o) and J.gap('p', q, k, o) < 0.09 - 1e-4:
                    f.append('X3 keep-out %s: %s' % (q['pad'], J.desc(k, o)))
    put('x3_keepouts', f[:8], [], '%d added items west of x 20' % len(west))

    # ---------------------------------------------------------------- info
    off = [J.desc('t', t) for t in add_t if JL.tlen(t) > 1e-6 and
           abs(((math.degrees(math.atan2(t['y2'] - t['y1'], t['x2'] - t['x1'])) + 22.5) % 45.0) - 22.5) > 0.01]
    ac = [r_ for r_ in (FC.junctions(Res, add_t) if add_t else []) if r_['min_angle'] < 89.9]
    put('octilinear', [], (['%d off 0/45/90, e.g. %s' % (len(off), off[0])] if off else []) + [
        'acute joint %s %s %s %s' % (r_['net'], r_['layer'], r_['at'], r_['min_angle']) for r_ in ac[:6]],
        'added tracks %d, off-45 %d, acute joints %d' % (len(add_t), len(off), len(ac)))

    def vt(M):
        return Counter((JL.vtype(x) or 'other').split()[0] for x in M['vias'])
    v0, v1 = vt(B0), vt(Res)
    dl = defaultdict(float)
    for s, M_ in ((-1, B0), (1, Res)):
        for t in M_['tracks']:
            dl[t['net']] += s * JL.tlen(t)
    dl = {n: round(x, 2) for n, x in sorted(dl.items()) if abs(x) > 0.005}
    put('counts', [], [], 'tracks %d -> %d; vias %d -> %d, by type %s -> %s; nets touched %d %s; length change %s' % (
        len(B0['tracks']), len(Res['tracks']), len(B0['vias']), len(Res['vias']), dict(v0), dict(v1), len(touched), touched, dl),
        vias=[dict(v0), dict(v1)], nets_touched=touched, len_change=dl)

    verdict = 'FAIL' if any(c['status'] == 'FAIL' for c in ck.values()) else 'PASS'
    with open(out + '/result_model.json', 'w', newline='\n') as fh:
        json.dump(Res, fh)
    with open(out + '/gate.json', 'w', newline='\n') as fh:
        json.dump({'tag': tag, 'verdict': verdict, 'spec': spec, 'spec_md5': L.md5(spec_p), 'plan_md5': L.md5(plan_p), 'checks': ck}, fh,
                  indent=1, default=str)
    lines = ['gate_ne %s: %s  (%d FAIL, %d WARN of %d checks)' % (tag, verdict, sum(c['status'] == 'FAIL' for c in ck.values()),
                                                                 sum(c['status'] == 'WARN' for c in ck.values()), len(ck))]
    for name, c in ck.items():
        lines.append('%-4s %-12s %s' % (c['status'], name, c['summary']))
        lines += ['       problem: %s' % x for x in c['problems'][:10]] + ['       warning: %s' % x for x in c['warnings'][:8]]
    with open(out + '/gate.txt', 'w', newline='\n') as fh:
        fh.write('\n'.join(lines) + '\n')
    print('\n'.join(lines))
    return 1 if verdict == 'FAIL' else 0


if __name__ == '__main__':
    sys.exit(main())

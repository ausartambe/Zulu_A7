"""Independent final check of the merged mounting-hole fix (mount_fix) on one revision. READ-ONLY on everything outside
this folder.

    python -B fc_check.py Rev_2      (or Rev_1)          -> prints the report; tee it to fc_<rev>.txt

It does NOT use the fix's own model_parts/model_placed/comps_after to measure: it decodes the saved PcbDoc itself
(fc_raw.py, olefile), applies plan.json/parts.json/silk.json to that raw copper exactly the way the three scripts
would (emit_copper match rules, pad-target rigid moves, Altium bottom-side convention), and measures the result with
exact capsule/polygon geometry (fc_geom.py). The fix's own JSON models are then only compared against this result.
"""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
import collections
import hashlib
import json
import math
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fc_raw  # noqa: E402
from fc_geom import Cap, Poly, dist, pad_shape, point_dist, rect, bbox_gap  # noqa: E402

REV = sys.argv[1]
ROOT = _ASAR + REV
MF = ROOT + '/tools/route/mount_fix'
BOARD = ROOT + '/Asar_feather.PrjPcb/asar_feather.PcbDoc'
BOARD_MD5 = {'Rev_2': '9909beed237b728ac3dc660937cf36c7', 'Rev_1': 'f1c7daee6882f0a92b1ccd700c1a60a3'}[REV]
HOLES = {'A': (2.54, 2.54), 'B': (2.54, 20.32), 'C': (48.26, 2.54), 'D': (48.26, 20.32)}
STACK = fc_raw.STACK
LID = fc_raw.LID
NID = {v: k for k, v in LID.items()}
OUTER = ('Top Layer', 'Bottom Layer')
CLR = 0.0762
FAIL = []
WARN = []


def fail(msg):
    FAIL.append(msg)
    print('  FAIL', msg)


def warn(msg):
    WARN.append(msg)
    print('  NOTE', msg)


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def r3(v):
    return round(v + 0.0, 3)


print('=== final_check %s  board %s' % (REV, 'Asar_feather/' + BOARD[len(_ASAR):]))   # repo-relative (privacy fix)
got = md5(BOARD)
print('board md5', got, 'OK' if got == BOARD_MD5 else 'MISMATCH')
if got != BOARD_MD5:
    fail('board md5 %s != %s' % (got, BOARD_MD5))
raw = fc_raw.decode(BOARD)
plan = json.load(open(MF + '/plan.json'))
parts = json.load(open(MF + '/parts.json'))
silk = json.load(open(MF + '/silk.json'))
M_base = json.load(open(MF + '/model_base.json'))
M_parts = json.load(open(MF + '/model_parts.json'))
M_placed = json.load(open(MF + '/model_placed.json'))
comps_after = json.load(open(MF + '/comps_after.json'))
comps_base = json.load(open(ROOT + '/tools/route/body_gate/comps.json'))
for n in ('plan', 'parts', 'silk', 'comps_after', 'model_base', 'model_parts', 'model_placed'):
    print('  %-13s md5 %s' % (n, md5(MF + '/%s.json' % n)[:8]))
COMP = {c.get('SOURCEDESIGNATOR'): c for c in raw['comps']}

# ------------------------------------------------------------------------------------------------ raw copper (base)
objs = []


def add(o):
    o['id'] = len(objs)
    objs.append(o)
    return o


for t in raw['tracks']:
    if t['L'] in LID:
        add({'kind': 'track', 'net': t['net'], 'layers': [LID[t['L']]], 'x1': t['x1'], 'y1': t['y1'], 'x2': t['x2'],
             'y2': t['y2'], 'w': t['w'], 'changed': False})
for v in raw['vias']:
    i0, i1 = sorted((STACK.index(LID[v['lo']]), STACK.index(LID[v['hi']])))
    add({'kind': 'via', 'net': v['net'], 'layers': STACK[i0:i1 + 1], 'x': v['x'], 'y': v['y'], 'size': v['size'],
         'hole': v['hole'], 'lo': v['lo'], 'hi': v['hi'], 'micro': v['micro'], 'changed': False})
HOLES_NPTH = []
for p in raw['pads']:
    if p['hole'] > 0 and not p['plated']:
        HOLES_NPTH.append((p['x'], p['y'], p['hole'] / 2, '%s-%s' % (p['ref'], p['pad'])))
        continue
    if p['L'] == 74:
        lay = {L: (p['top'] if L == 'Top Layer' else p['bot'] if L == 'Bottom Layer' else p['mid']) for L in STACK}
    elif p['L'] in (1, 32):
        lay = {LID[p['L']]: p['top'] if p['L'] == 1 else p['bot']}
    else:
        fail('pad %s-%s on unexpected layer %s' % (p['ref'], p['pad'], p['L']))
        continue
    add({'kind': 'pad', 'net': p['net'], 'layers': list(lay), 'ref': p['ref'], 'pad': p['pad'], 'x': p['x'],
         'y': p['y'], 'rot': p['rot'], 'size': lay, 'hole': p['hole'], 'smd': p['hole'] == 0, 'changed': False})


def shapes(o):
    if 'shp' in o:
        return o['shp']
    s = {}
    for L in o['layers']:
        if o['kind'] == 'track':
            s[L] = Cap((o['x1'], o['y1']), (o['x2'], o['y2']), o['w'] / 2)
        elif o['kind'] == 'via':
            s[L] = Cap((o['x'], o['y']), (o['x'], o['y']), o['size'] / 2)
        else:
            w, h, sh = o['size'][L]
            s[L] = pad_shape(o['x'], o['y'], w, h, sh, o['rot'])
    o['shp'] = s
    return s


def desc(o):
    if o['kind'] == 'track':
        return 'track %s %s w%.4f (%.4f,%.4f)-(%.4f,%.4f)' % (o['net'], o['layers'][0], o['w'], o['x1'], o['y1'], o['x2'], o['y2'])
    if o['kind'] == 'via':
        return 'via %s (%.4f,%.4f) %.2f/%.2f %s-%s' % (o['net'], o['x'], o['y'], o['size'], o['hole'], o['layers'][0], o['layers'][-1])
    return 'pad %s-%s %s (%.4f,%.4f) %s' % (o['ref'], o['pad'], o['net'], o['x'], o['y'], '/'.join(L.split()[0] for L in o['layers']) if len(o['layers']) < 6 else 'multi')


base_objs = list(objs)

# --------------------------------------------------------------------------- 1. raw board == model_base (KiCad read)
print('\n[1] raw PcbDoc vs model_base.json (rounded 3-decimal multisets)')


def k_trk(t):
    a, b = (r3(t['x1']), r3(t['y1'])), (r3(t['x2']), r3(t['y2']))
    return (t['net'], t['layer'], r3(t['w'])) + tuple(sorted([a, b]))


def k_via(v):
    return (v['net'], r3(v['x']), r3(v['y']), r3(v['size']), r3(v['hole']), tuple(v['span']))


def k_pad(p):
    return (p['ref'], p['pad'], p['net'], r3(p['x']), r3(p['y']))


def as_model(olist):
    T, V, P = [], [], []
    for o in olist:
        if o['kind'] == 'track':
            T.append({'net': o['net'], 'layer': o['layers'][0], 'w': o['w'], 'x1': o['x1'], 'y1': o['y1'], 'x2': o['x2'], 'y2': o['y2']})
        elif o['kind'] == 'via':
            V.append({'net': o['net'], 'x': o['x'], 'y': o['y'], 'size': o['size'], 'hole': o['hole'], 'span': o['layers']})
        else:
            P.append({'ref': o['ref'], 'pad': o['pad'], 'net': o['net'], 'x': o['x'], 'y': o['y']})
    return T, V, P


def tol_match(miss, extra, tol=0.0011):
    """pair the leftovers of the rounded comparison within tol (3-decimal rounding of x.xxx5 values splits them)"""
    def num(k):
        out = []
        for v in k:
            if isinstance(v, tuple):
                out += num(v)
            elif isinstance(v, float):
                out.append(v)
        return out

    def txt(k):
        return tuple(v for v in k if isinstance(v, str)) + tuple(v for v in k if isinstance(v, tuple) and v and isinstance(v[0], str))
    M_ = collections.Counter(miss)
    X_ = collections.Counter(extra)
    for a in list(M_.elements()):
        for b in list(X_.elements()):
            if txt(a) == txt(b) and len(num(a)) == len(num(b)) and all(abs(x - y) <= tol for x, y in zip(num(a), num(b))):
                M_[a] -= 1
                X_[b] -= 1
                M_ += collections.Counter()
                X_ += collections.Counter()
                break
    return M_, X_


def compare(olist, M, label):
    T, V, P = as_model(olist)
    ok = True
    for name, f, A, B in (('tracks', k_trk, T, M['tracks']), ('vias', k_via, V, M['vias']),
                          ('pads', k_pad, P, [p for p in M['pads'] if p['pad'] != '' or p.get('plated', True)])):
        ca, cb = collections.Counter(map(f, A)), collections.Counter(map(f, B))
        miss, extra = ca - cb, cb - ca
        miss, extra = tol_match(miss, extra)
        if name == 'pads':   # model_base keeps NPTH pads (drill only); raw copper list does not
            extra = collections.Counter({k: v for k, v in extra.items() if k[1] != ''})
        print('  %-7s %-14s ours %5d  model %5d  only-ours %d  only-model %d' % (name, label, sum(ca.values()), sum(cb.values()),
                                                                           sum(miss.values()), sum(extra.values())))
        for x in list(miss)[:4]:
            print('      only ours ', x)
        for x in list(extra)[:4]:
            print('      only model', x)
        ok &= not miss and not extra
    return ok


if not compare(base_objs, M_base, 'base'):
    fail('raw board != model_base')

# ------------------------------------------------------------------------------- 2. removals as the script matches
print('\n[2] plan removals matched on the raw board the way FeatherCopper_MountFix matches them')
E = 0.002


def near(a, b):
    return abs(a - b) < E


hits_per_obj = collections.Counter()
rm_ids = []
for r in plan['remove']:
    h = [o for o in base_objs if o['kind'] == 'track' and o['net'] == r['net'] and o['layers'][0] == r['layer'] and
         abs(o['w'] - r['w']) < E and ((near(o['x1'], r['x1']) and near(o['y1'], r['y1']) and near(o['x2'], r['x2']) and near(o['y2'], r['y2'])) or
                                       (near(o['x1'], r['x2']) and near(o['y1'], r['y2']) and near(o['x2'], r['x1']) and near(o['y2'], r['y1'])))]
    if len(h) != 1:
        fail('track removal %s matches %d raw tracks' % (r, len(h)))
    for o in h:
        hits_per_obj[o['id']] += 1
        rm_ids.append(o['id'])
for r in plan['remove_vias']:
    sp = r['span']
    h = [o for o in base_objs if o['kind'] == 'via' and o['net'] == r['net'] and abs(o['hole'] - r['hole']) < E and
         near(o['x'], r['x']) and near(o['y'], r['y']) and o['lo'] == NID[sp[0]] and o['hi'] == NID[sp[-1]]]
    if len(h) != 1:
        fail('via removal %s matches %d raw vias (lo/hi as the script reads them)' % (r, len(h)))
    for o in h:
        hits_per_obj[o['id']] += 1
        rm_ids.append(o['id'])
dup = [i for i, n in hits_per_obj.items() if n > 1]
print('  tracks: %d entries -> %d raw objects; vias: %d entries; raw objects hit twice: %d' % (
    len(plan['remove']), len([i for i in rm_ids if objs[i]['kind'] == 'track']), len(plan['remove_vias']), len(dup)))
if dup:
    fail('raw objects matched by two removal entries: %s' % [desc(objs[i]) for i in dup])
# the script's Kill list: a raw track is added once per matching line -> count must equal entries
kill_count = sum(hits_per_obj[o['id']] for o in base_objs if o['kind'] == 'track')
print('  script Kill.Count would be %d (needs %d); KillV.Count %d (needs %d)' % (
    kill_count, len(plan['remove']), len(set(i for i in rm_ids if objs[i]['kind'] == 'via')), len(plan['remove_vias'])))
# guard via
fv = [v for v in plan['vias'] if not any(abs(v['x'] - r['x']) < 0.02 and abs(v['y'] - r['y']) < 0.02 for r in plan['remove_vias'])][0]
g = [o for o in base_objs if o['kind'] == 'via' and abs(o['x'] - fv['x']) < 300 * fc_raw.U and abs(o['y'] - fv['y']) < 300 * fc_raw.U]
print('  guard via (%.4f, %.4f): raw vias there now %d (must be 0)' % (fv['x'], fv['y'], len(g)))
if g:
    fail('guard via position already occupied')
# additions must not already exist
for t in plan['tracks']:
    h = [o for o in base_objs if o['kind'] == 'track' and o['net'] == t['net'] and o['layers'][0] == t['layer'] and abs(o['w'] - t['w']) < E and
         ((near(o['x1'], t['x1']) and near(o['y1'], t['y1']) and near(o['x2'], t['x2']) and near(o['y2'], t['y2'])) or
          (near(o['x1'], t['x2']) and near(o['y1'], t['y2']) and near(o['x2'], t['x1']) and near(o['y2'], t['y1'])))]
    if h and not any(i in rm_ids for i in [o['id'] for o in h]):
        warn('added track already on the board (kept): %s' % t)

# ------------------------------------------------------------------------------------------ 3. parts (pad targets)
print('\n[3] parts.json against the raw board, rigid-move feasibility (Altium bottom = R(rot).mirror-y)')
rawpads = collections.defaultdict(dict)
for o in base_objs:
    if o['kind'] == 'pad':
        rawpads[o['ref']][o['pad']] = o


def R(th, x, y):
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    return (x * c - y * s, x * s + y * c)


moved = {}
for p in parts:
    ref = p['ref']
    rp = rawpads[ref]
    c = COMP[ref]
    side = 'Top' if c['LAYER'] == 'TOP' else 'Bottom'
    crot = float(c['ROTATION'].strip())
    ok = set(rp) == set(p['from']['pads']) == set(p['to']['pads'])
    if not ok:
        fail('%s pad set raw %s plan %s/%s' % (ref, sorted(rp), sorted(p['from']['pads']), sorted(p['to']['pads'])))
        continue
    if side != p['from']['layer'] or abs((crot - p['from']['rot'] + 180) % 360 - 180) > 0.01:
        fail('%s board side/rot %s %.2f, plan from %s %.2f' % (ref, side, crot, p['from']['layer'], p['from']['rot']))
    worst = 0.0
    for pn, (x, y) in p['from']['pads'].items():
        o = rp[pn]
        worst = max(worst, abs(o['x'] - x), abs(o['y'] - y))
        if o['layers'] != [p['from']['layer'] + ' Layer']:
            fail('%s-%s raw layers %s' % (ref, pn, o['layers']))
        if o['net'] != p['nets'][pn]:
            fail('%s-%s raw net %s, parts.json %s' % (ref, pn, o['net'], p['nets'][pn]))
    if worst > 0.005:
        fail('%s FROM pads off the board by %.4f (script guard tolerance 0.005)' % (ref, worst))
    # rigid image: footprint frame f = R(-rot_from) (p - o) [mirror-y first when FROM is Bottom]; TO = R(rot_to) [M] f + t
    flip = p['from']['layer'] != p['to']['layer']
    names = sorted(p['from']['pads'])
    a0 = names[0]

    def fp(pn):
        x, y = p['from']['pads'][pn]
        fx, fy = R(-p['from']['rot'], x - p['from']['pads'][a0][0], y - p['from']['pads'][a0][1])
        if p['from']['layer'] == 'Bottom':
            fy = -fy
        return fx, fy
    err = 0.0
    for pn in names:
        fx, fy = fp(pn)
        if p['to']['layer'] == 'Bottom':
            fy = -fy
        tx, ty = R(p['to']['rot'], fx, fy)
        X = p['to']['pads'][a0][0] + tx
        Y = p['to']['pads'][a0][1] + ty
        err = max(err, abs(X - p['to']['pads'][pn][0]), abs(Y - p['to']['pads'][pn][1]))
    print('  %-5s %s rot %5.1f -> %s rot %5.1f  FROM worst %.4f  TO rigid-image error %.4f %s' % (
        ref, p['from']['layer'], p['from']['rot'], p['to']['layer'], p['to']['rot'], worst, err, '(flip)' if flip else ''))
    if err > 0.001:
        fail('%s TO pads are not the rigid image at the plan rotation (err %.4f): the script would use another quarter turn or miss' % (ref, err))
    for pn, o in rp.items():
        n = dict(o)
        n.pop('shp', None)
        n['x'], n['y'] = p['to']['pads'][pn]
        dth = p['to']['rot'] - p['from']['rot']
        rel = o['rot'] - p['from']['rot']
        if flip:
            if abs(((rel % 90) + 45) % 90 - 45) > 0.01:
                fail('%s-%s pad rotation %.2f not a quarter turn off the part: mirror model invalid' % (ref, pn, o['rot']))
            rel = -rel
        n['rot'] = (p['to']['rot'] + rel) % 360
        if flip:
            L = p['to']['layer'] + ' Layer'
            n['size'] = {L: list(o['size'].values())[0]}
            n['layers'] = [L]
        n['changed'] = True
        n['moved_from'] = (o['x'], o['y'])
        moved[(ref, pn)] = n

# ----------------------------------------------------------------------------------------------- 4. after-state
after = []
for o in base_objs:
    if o['id'] in rm_ids:
        continue
    if o['kind'] == 'pad' and (o['ref'], o['pad']) in moved:
        after.append(moved[(o['ref'], o['pad'])])
    else:
        after.append(o)
for t in plan['tracks']:
    after.append({'kind': 'track', 'net': t['net'], 'layers': [t['layer']], 'x1': t['x1'], 'y1': t['y1'], 'x2': t['x2'],
                  'y2': t['y2'], 'w': t['w'], 'changed': True})
for v in plan['vias']:
    i0, i1 = STACK.index(v['from']), STACK.index(v['to'])
    if i0 > i1:
        fail('plan via from/to reversed %s' % v)
    after.append({'kind': 'via', 'net': v['net'], 'layers': STACK[min(i0, i1):max(i0, i1) + 1], 'x': v['x'], 'y': v['y'],
                  'size': v['size'], 'hole': v['hole'], 'lo': NID[v['from']], 'hi': NID[v['to']], 'changed': True})
for i, o in enumerate(after):
    o['id'] = i
    o.pop('shp', None)
for o in base_objs:
    o.pop('shp', None)
print('\n[4] after-state built from the raw board + plan: tracks %d, vias %d, pads %d' % (
    sum(o['kind'] == 'track' for o in after), sum(o['kind'] == 'via' for o in after), sum(o['kind'] == 'pad' for o in after)))
print('  vs the fix\'s model_placed.json:')
if not compare(after, M_placed, 'placed'):
    fail('independent after-state != model_placed.json')
# pad sizes: our bbox vs the model's w/h for every pad (catches a wrong turn of a moved pad)
mp = {(p['ref'], p['pad']): p for p in M_placed['pads'] if p['pad'] != ''}
bad = 0
for o in after:
    if o['kind'] != 'pad':
        continue
    bb = None
    for L, S in shapes(o).items():
        b = S.bb
        bb = b if bb is None else (min(bb[0], b[0]), min(bb[1], b[1]), max(bb[2], b[2]), max(bb[3], b[3]))
    q = mp.get((o['ref'], o['pad']))
    if q and (abs((bb[2] - bb[0]) - q['w']) > 0.003 or abs((bb[3] - bb[1]) - q['h']) > 0.003 or q['layers'] != o['layers']):
        bad += 1
        if o['changed']:
            fail('moved pad %s-%s bbox %.3fx%.3f %s, model %.3fx%.3f %s' % (o['ref'], o['pad'], bb[2] - bb[0], bb[3] - bb[1], o['layers'], q['w'], q['h'], q['layers']))
print('  pad bbox/layer mismatches vs model_placed: %d (moved pads checked individually)' % bad)
mb = {(p['ref'], p['pad']): p['net'] for p in M_base['pads'] if p['pad'] != ''}
ma = {(p['ref'], p['pad']): p['net'] for p in M_placed['pads'] if p['pad'] != ''}
print('  pad->net map model_base vs model_placed identical: %s (%d pads)' % (mb == ma, len(mb)))
if mb != ma:
    fail('pad-net map changed')

# --------------------------------------------------------------------------------------------- spatial index
CELL = 1.0


def index(olist):
    G = collections.defaultdict(list)
    for o in olist:
        for L, S in shapes(o).items():
            b = S.bb
            for i in range(int(math.floor(b[0] / CELL)), int(math.floor(b[2] / CELL)) + 1):
                for j in range(int(math.floor(b[1] / CELL)), int(math.floor(b[3] / CELL)) + 1):
                    G[(L, i, j)].append(o)
    return G


def around(G, L, bb, m=0.0):
    seen = set()
    for i in range(int(math.floor((bb[0] - m) / CELL)), int(math.floor((bb[2] + m) / CELL)) + 1):
        for j in range(int(math.floor((bb[1] - m) / CELL)), int(math.floor((bb[3] + m) / CELL)) + 1):
            for o in G.get((L, i, j), ()):
                if o['id'] not in seen:
                    seen.add(o['id'])
                    yield o


GA = index(after)
GB = index(base_objs)

# ----------------------------------------------------------------------------------------------- 5. keepout (K)
print('\n[5] Level 1 keepout: outer copper of every kind (pads, via lands, tracks) and bodies, r from hole centre')
sys.path.insert(0, ROOT + '/tools')
import body_check  # noqa: E402


def body_model(olist):
    P = []
    for o in olist:
        if o['kind'] != 'pad':
            continue
        bb = None
        for L, S in shapes(o).items():
            b = S.bb
            bb = b if bb is None else (min(bb[0], b[0]), min(bb[1], b[1]), max(bb[2], b[2]), max(bb[3], b[3]))
        P.append({'ref': o['ref'], 'pad': o['pad'], 'net': o['net'], 'x': (bb[0] + bb[2]) / 2, 'y': (bb[1] + bb[3]) / 2,
                  'w': bb[2] - bb[0], 'h': bb[3] - bb[1], 'layers': o['layers']})
    for h in HOLES_NPTH:
        P.append({'ref': h[3].split('-')[0], 'pad': '', 'net': '', 'x': h[0], 'y': h[1], 'w': 2 * h[2], 'h': 2 * h[2], 'layers': []})
    return {'pads': P}


def box_dist(px, py, b):
    dx = max(b[0] - px, 0, px - b[2])
    dy = max(b[1] - py, 0, py - b[3])
    return math.hypot(dx, dy)


BODY_B = body_check.build(body_model(base_objs), comps_base)
BODY_A = body_check.build(body_model(after), comps_after)
KEEP = {}
for hn, (hx, hy) in HOLES.items():
    for side in OUTER:
        sname = side.split()[0]
        res = {}
        for tag, olist, G, BOD in (('before', base_objs, GB, BODY_B), ('after', after, GA, BODY_A)):
            near_l = []
            for o in around(G, side, (hx - 4, hy - 4, hx + 4, hy + 4)):
                d = point_dist(hx, hy, shapes(o)[side])
                if d < 3.2:
                    near_l.append((d, desc(o), o['changed'], o['kind']))
            near_l.sort()
            bn = sorted((box_dist(hx, hy, b), ref) for ref, P in BOD[sname].items() for b in P['body'])
            bt = sorted((box_dist(hx, hy, b), ref) for ref, P in BOD[sname].items() for b in (P['bodyt'] or P['body']))
            res[tag] = (near_l, bn, bt)
        nb, bnb, btb = res['before']
        na, bna, bta = res['after']
        KEEP[(hn, sname)] = (na[0][0] if na else 9, bna[0][0], bta[0][0])
        print('  %s %-6s copper %.3f -> %.3f (%s) | body nom %.3f -> %.3f (%s) | body max %.3f -> %.3f (%s)' % (
            hn, sname, nb[0][0] if nb else 9, na[0][0] if na else 9, na[0][1] if na else '-', bnb[0][0], bna[0][0], bna[0][1],
            btb[0][0], bta[0][0], bta[0][1]))
        for d, ds, ch, kd in na:
            if d < 2.50:
                fail('hole %s %s: copper inside r 2.50: %.4f %s' % (hn, sname, d, ds))
            elif d < 2.60 and ch:
                warn('hole %s %s: NEW copper inside the 2.60 preference: %.4f %s' % (hn, sname, d, ds))
        for d, ref in bna:
            if d < 2.50:
                fail('hole %s %s: body (nominal) inside r 2.50: %.4f %s' % (hn, sname, d, ref))
        for d, ref in bta:
            if d < 2.50:
                (warn if ref.startswith('X2[') else fail)('hole %s %s: body (max) inside r 2.50: %.4f %s' % (hn, sname, d, ref))
        print('       after, within 3.0: ' + '; '.join('%.3f %s%s' % (d, ds, ' NEW' if ch else '') for d, ds, ch, kd in na if d < 3.0))
# parts without a body model near the holes
for hn, (hx, hy) in HOLES.items():
    for o in after:
        if o['kind'] == 'pad' and math.hypot(o['x'] - hx, o['y'] - hy) < 6:
            ref = o['ref']
            pat = (COMP.get(ref) or {}).get('PATTERN')
            if pat not in body_check.BODY and ref not in comps_after['mech'] and ref != 'X2':
                warn('hole %s: %s (%s) has no body model' % (hn, ref, pat))
                break

# ------------------------------------------------------------------------------------------------------ 6. NPTH
print('\n[6] NPTH rules (Clearance_NPTH_Track 0.25 on every layer, AnyNet; pours 0.40 after repour)')
for hx, hy, hr, nm in HOLES_NPTH:
    for tag, olist, G in (('before', base_objs, GB), ('after', after, GA)):
        best = (9, '')
        bestnew = (9, '')
        for L in STACK:
            for o in around(G, L, (hx - 3, hy - 3, hx + 3, hy + 3)):
                d = point_dist(hx, hy, shapes(o)[L]) - hr
                if d < best[0]:
                    best = (d, desc(o) + ' ' + L)
                if o['changed'] and d < bestnew[0]:
                    bestnew = (d, desc(o) + ' ' + L)
        print('  %s (%.2f,%.2f) %-6s min wall gap %.4f  %s%s' % (nm, hx, hy, tag, best[0], best[1],
                                                              ('  | nearest NEW %.4f %s' % bestnew) if tag == 'after' and bestnew[0] < 9 else ''))
        if tag == 'after' and best[0] < 0.25:
            fail('NPTH %s: copper %.4f from the wall (< 0.25): %s' % (nm, best[0], best[1]))
        if tag == 'after' and bestnew[0] < 0.40:
            warn('NPTH %s: new copper %.4f from the wall (inside the 0.40 pour pull-back) %s' % (nm, bestnew[0], bestnew[1]))
for r in raw['regions']:
    if r['L'] in (4, 5) and r['poly'] != 0xFFFF and r['src'] == 'Regions6':
        pass

# --------------------------------------------------------------------------------- 7. clearance of changed copper
print('\n[7] clearance of every changed object (new track/via, moved pad) vs ALL copper on its layers (rule %.4f, DifferentNets; no-net = own net)' % CLR)
worst = []
nchg = 0
for o in after:
    if not o['changed']:
        continue
    nchg += 1
    best = (9, '')
    for L, S in shapes(o).items():
        for q in around(GA, L, S.bb, 0.5):
            if q is o:
                continue
            if o['net'] and o['net'] == q['net']:
                continue
            if o['kind'] == 'pad' and q['kind'] == 'pad' and q.get('ref') == o['ref'] and q['changed']:
                continue          # same moved footprint: geometry unchanged
            d = dist(S, shapes(q)[L])
            if d < best[0]:
                best = (d, '%s | %s on %s' % (desc(o), desc(q), L))
    worst.append(best)
    if best[0] < CLR - 1e-6:
        fail('clearance %.4f < %.4f: %s' % (best[0], CLR, best[1]))
worst.sort()
print('  %d changed objects; tightest five:' % nchg)
for d, s in worst[:5]:
    print('    %.4f  %s' % (d, s))
# pours: new non-pour-net copper on L2/L5 is cleared by the repour; list it
for o in after:
    if o['changed']:
        for L in ('L2-GND', 'L5-VCC3V3'):
            if L in o['layers'] and o['net'] != {'L2-GND': 'GND', 'L5-VCC3V3': 'VCC3V3'}[L] and o['kind'] == 'track':
                print('  repour must clear: %s' % desc(o))

# ---------------------------------------------------------------------------------- 8. holes: hole-to-hole, edge
print('\n[8] hole-to-hole (rule 0.24) for new vias; board-edge distance of changed copper')
drills = [(o['x'], o['y'], o['hole'] / 2, desc(o), o['layers'], o['changed']) for o in after if o['kind'] in ('via',) or
          (o['kind'] == 'pad' and o['hole'] > 0)]
drills += [(h[0], h[1], h[2], 'NPTH ' + h[3], STACK, False) for h in HOLES_NPTH]
hh = []
for a in drills:
    if not a[5]:
        continue
    for b in drills:
        if b is a:
            continue
        cd = math.hypot(a[0] - b[0], a[1] - b[1])
        if cd < 1e-4:
            continue     # stacked column (same centre, different spans)
        g = cd - a[2] - b[2]
        if g < 1.0:
            share = set(a[4]) & set(b[4])
            hh.append((g, a[3], b[3], bool(share)))
hh.sort()
for g, a, b, s in hh[:4]:
    print('  %.4f  %s | %s %s' % (g, a, b, '(spans share a layer)' if s else '(spans disjoint)'))
for g, a, b, s in hh:
    if g < 0.24 - 1e-6:
        if s:
            fail('hole-to-hole %.4f < 0.24 between drills sharing a layer: %s | %s' % (g, a, b))
        else:
            warn('hole-to-hole %.4f between DISJOINT-span drills (the saved board already has 230+ such pairs < 0.24 at DRC 0, see fc_h2h.txt): %s | %s' % (g, a, b))
# base minimum, for context
B6 = raw['board6']


def outline():
    segs, arcs = [], []
    i = 0
    V = []
    while 'VX%d' % i in B6:
        V.append((int(B6['KIND%d' % i]), fc_raw.mil(B6['VX%d' % i]), fc_raw.mil(B6['VY%d' % i]), fc_raw.mil(B6['CX%d' % i]),
                  fc_raw.mil(B6['CY%d' % i]), fc_raw.mil(B6['R%d' % i]), float(B6['SA%d' % i]), float(B6['EA%d' % i])))
        i += 1
    for k in range(len(V) - 1):
        kd, x, y, cx, cy, r, sa, ea = V[k]
        if kd == 0:
            segs.append(((x, y), (V[k + 1][1], V[k + 1][2])))
        else:
            arcs.append((cx, cy, r, sa, ea))
    return segs, arcs


SEGS, ARCS = outline()


def edge_d(px, py):
    d = min(math.hypot(px - a[0], py - a[1]) if False else _ps(px, py, a, b) for a, b in SEGS)
    for cx, cy, r, sa, ea in ARCS:
        ang = math.degrees(math.atan2(py - cy, px - cx)) % 360
        lo, hi = sa % 360, ea if ea <= 360 else ea % 360
        inside = (lo <= ang <= (hi if hi > 0 else 360)) if lo < (hi if hi > 0 else 360) else (ang >= lo or ang <= hi)
        if inside:
            d = min(d, abs(r - math.hypot(px - cx, py - cy)))
        else:
            for t in (sa, ea):
                d = min(d, math.hypot(px - cx - r * math.cos(math.radians(t)), py - cy - r * math.sin(math.radians(t))))
    return d


def _ps(px, py, a, b):
    from fc_geom import ps
    return ps(px, py, a[0], a[1], b[0], b[1])


def obj_edge(o):
    best = 9
    for L, S in shapes(o).items():
        if isinstance(S, Cap):
            n = max(2, int(math.hypot(S.b[0] - S.a[0], S.b[1] - S.a[1]) / 0.002) + 1)
            for k in range(n):
                t = k / (n - 1)
                best = min(best, edge_d(S.a[0] + t * (S.b[0] - S.a[0]), S.a[1] + t * (S.b[1] - S.a[1])) - S.r)
        else:
            for p, q in S.edges():
                n = max(2, int(math.hypot(q[0] - p[0], q[1] - p[1]) / 0.002) + 1)
                for k in range(n):
                    t = k / (n - 1)
                    best = min(best, edge_d(p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return best


ed = sorted((obj_edge(o), desc(o)) for o in after if o['changed'])
print('  board edge, changed copper: min %.4f  %s' % ed[0])
print('  next: ' + '; '.join('%.3f %s' % e for e in ed[1:4]))

# ---------------------------------------------------------------------------------------- 9. connectivity (P, D)
print('\n[9] connectivity: islands per net (L2-GND pour = GND, L5-VCC3V3 pour = VCC3V3), opens, dangling track ends')
PLANE = {'L2-GND': 'GND', 'L5-VCC3V3': 'VCC3V3'}


def islands(olist, G):
    par = {}

    def f(x):
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x

    def u(a, b):
        ra, rb = f(a), f(b)
        if ra != rb:
            par[ra] = rb
    for o in olist:
        if o['net']:
            par[o['id']] = o['id']
    for L, net in PLANE.items():
        par['P' + L] = 'P' + L
    for o in olist:
        if not o['net']:
            continue
        for L, S in shapes(o).items():
            if PLANE.get(L) == o['net']:
                u(o['id'], 'P' + L)
            for q in around(G, L, S.bb, 0.01):
                if q['id'] <= o['id'] or q['net'] != o['net']:
                    continue
                if bbox_gap(S.bb, shapes(q)[L].bb) > 1e-4:
                    continue
                if dist(S, shapes(q)[L]) <= 1e-4:
                    u(o['id'], q['id'])
    comp = collections.defaultdict(set)
    for o in olist:
        if o['net']:
            comp[o['net']].add(f(o['id']))
    for L, net in PLANE.items():
        comp[net].add(f('P' + L))
    padisl = collections.defaultdict(set)
    for o in olist:
        if o['net'] and o['kind'] == 'pad':
            padisl[o['net']].add(f(o['id']))
    return comp, padisl, f


cb, pb, fb = islands(base_objs, GB)
ca, pa, fa = islands(after, GA)
nb = sum(len(v) > 1 for v in pb.values())
na = sum(len(v) > 1 for v in pa.values())
print('  nets whose pads sit in >1 island: base %d, after %d' % (nb, na))
for net in sorted(set(pa) | set(pb)):
    if len(pa.get(net, ())) > 1 or len(ca.get(net, ())) != len(cb.get(net, ())):
        print('  net %-14s pad-islands base %d after %d | copper islands base %d after %d' % (
            net, len(pb.get(net, ())), len(pa.get(net, ())), len(cb.get(net, ())), len(ca.get(net, ()))))
        if len(pa.get(net, ())) > max(1, len(pb.get(net, ()))):
            fail('net %s opens (pads in %d islands)' % (net, len(pa[net])))
        elif len(ca.get(net, ())) > len(cb.get(net, ())):
            fail('net %s gains a floating copper island (%d -> %d)' % (net, len(cb.get(net, ())), len(ca.get(net, ()))))
touched = sorted(set([t['net'] for t in plan['tracks'] + plan['remove']] + [v['net'] for v in plan['vias'] + plan['remove_vias']] +
                     [n for p in parts for n in p['nets'].values() if n]))
print('  nets touched (%d): %s' % (len(touched), ' '.join('%s:%d' % (n, len(pa.get(n, ()))) for n in touched)))


def dangling(olist, G):
    out = []
    for o in olist:
        if o['kind'] != 'track':
            continue
        L = o['layers'][0]
        for (x, y) in ((o['x1'], o['y1']), (o['x2'], o['y2'])):
            pt = Cap((x, y), (x, y), 0.0)
            ok = False
            for q in around(G, L, (x, y, x, y), 0.01):
                if q is o or q['net'] != o['net']:
                    continue
                if dist(pt, shapes(q)[L]) <= 1e-4:
                    ok = True
                    break
            if not ok and o['net'] and PLANE.get(L) != o['net']:
                out.append('%s end (%.4f,%.4f)' % (desc(o), x, y))
    return out


db, da = dangling(base_objs, GB), dangling(after, GA)
print('  dangling track ends: base %d, after %d' % (len(db), len(da)))
for s in sorted(set(da) - set(db)):
    fail('new dangling end: %s' % s)

# ---------------------------------------------------------------------------------- 10. widths, via types, VIP
print('\n[10] widths, via types, via-in-pad')
CLASSES = {}
for c in [fc_raw.kv(r) for r in fc_raw.split_ascii(fc_raw.load(BOARD)['Classes6/Data'])]:
    if c.get('KIND') == '0':
        CLASSES[c.get('NAME')] = set(v for k, v in c.items() if k.startswith('M') and k[1:].isdigit())


def width_rule(net):
    rs = sorted((int(r['PRIORITY']), r) for r in raw['rules'] if r.get('RULEKIND') == 'Width' and r.get('ENABLED') == 'TRUE')
    for _, r in rs:
        e = r['SCOPE1EXPRESSION']
        hit = e == 'All'
        import re
        for m in re.finditer(r"InNet\('([^']+)'\)", e):
            hit |= m.group(1) == net
        for m in re.finditer(r"InNetClass\('([^']+)'\)", e):
            hit |= net in CLASSES.get(m.group(1), ())
        if hit:
            return r['NAME'], fc_raw.mil(r['MINLIMIT']), fc_raw.mil(r['MAXLIMIT'])


bw = collections.defaultdict(set)
for o in base_objs:
    if o['kind'] == 'track':
        bw[o['net']].add(round(o['w'], 4))
        bw[(o['net'], o['layers'][0])].add(round(o['w'], 4))
for t in plan['tracks']:
    nm, lo, hi = width_rule(t['net'])
    if not (lo - 1e-6 <= t['w'] <= hi + 1e-6):
        fail('width %s %s %.4f outside %s [%.4f, %.4f]' % (t['net'], t['layer'], t['w'], nm, lo, hi))
    if round(t['w'], 4) not in bw[t['net']]:
        fail('width %.4f not used by %s on the board (%s)' % (t['w'], t['net'], sorted(bw[t['net']])))
    elif round(t['w'], 4) not in bw[(t['net'], t['layer'])]:
        warn('width %.4f used by %s, but not on %s (there: %s)' % (t['w'], t['net'], t['layer'], sorted(bw[(t['net'], t['layer'])])))
types = collections.Counter((round(o['size'], 4), round(o['hole'], 4), o['layers'][0], o['layers'][-1]) for o in base_objs if o['kind'] == 'via')
ntypes = collections.defaultdict(set)
for o in base_objs:
    if o['kind'] == 'via':
        ntypes[o['net']].add((round(o['size'], 4), round(o['hole'], 4), o['layers'][0], o['layers'][-1]))
for v in plan['vias']:
    k = (round(v['size'], 4), round(v['hole'], 4), v['from'], v['to'])
    if k not in types:
        fail('via type %s is new to the board' % (k,))
    elif k not in ntypes[v['net']]:
        warn('via type %s not used by %s before (board uses it %d times)' % (k, v['net'], types[k]))
# via in pad
smd_after = [o for o in after if o['kind'] == 'pad' and o['smd']]
vip_types = set()
for o in base_objs:
    if o['kind'] == 'via':
        for L in OUTER:
            if L in o['layers']:
                for q in around(GB, L, shapes(o)[L].bb):
                    if q['kind'] == 'pad' and q['smd'] and L in q['layers'] and dist(shapes(o)[L], shapes(q)[L]) <= 0:
                        vip_types.add((round(o['size'], 4), round(o['hole'], 4), o['layers'][0], o['layers'][-1]))
nvip = 0
for o in after:
    if o['kind'] != 'via' or not o['changed']:
        continue
    through = o['layers'][0] == 'Top Layer' and o['layers'][-1] == 'Bottom Layer'
    for L in OUTER:
        if L not in o['layers']:
            continue
        for q in around(GA, L, shapes(o)[L].bb, 0.3):
            if q['kind'] != 'pad' or not q['smd'] or L not in q['layers']:
                continue
            d = dist(shapes(o)[L], shapes(q)[L])
            if d <= 0:
                nvip += 1
                k = (round(o['size'], 4), round(o['hole'], 4), o['layers'][0], o['layers'][-1])
                if through:
                    fail('through via in/touching SMD pad: %s in %s' % (desc(o), desc(q)))
                elif k not in vip_types:
                    fail('via-in-pad of a type the board never puts in a pad: %s' % desc(o))
            elif through and d < CLR:
                fail('through via land %.4f from SMD pad %s (vip_tight 0.0762)' % (d, desc(q)))
            if through:
                # hole edge to the pad's mask opening (pad + 0.05 default)
                w, h, sh = q['size'][L]
                op = pad_shape(q['x'], q['y'], w, h, sh, q['rot'], 0.05)
                dh = dist(Cap((o['x'], o['y']), (o['x'], o['y']), o['hole'] / 2), op)
                if dh < 0.10 - 1e-6:
                    fail('through via hole %.4f from the mask opening of %s (vip_tight 0.10)' % (dh, desc(q)))
print('  new vias in SMD pads: %d (laser/stack types already used in pads: ok)' % nvip)

# ----------------------------------------------------------------------------------------------- 11. mask slivers
print('\n[11] solder mask: openings of moved pads vs all openings (MinimumSolderMaskSliver %.4f)' % 0.1)


def mask_exp(ref):
    rs = sorted((int(r['PRIORITY']), r) for r in raw['rules'] if r.get('RULEKIND') == 'SolderMaskExpansion' and r.get('ENABLED') == 'TRUE')
    for _, r in rs:
        e = r['SCOPE1EXPRESSION']
        if e == 'IsVia':
            continue
        if e == 'All' or ("InComponent('%s')" % ref) in e:
            return fc_raw.mil(r['EXPANSION'])


opens = {L: [] for L in OUTER}
for o in after:
    if o['kind'] != 'pad':
        continue
    e = mask_exp(o['ref'])
    for L in OUTER:
        if L in o['layers']:
            w, h, sh = o['size'][L]
            opens[L].append((o, pad_shape(o['x'], o['y'], w, h, sh, o['rot'], e), e))
mw = []
for L in OUTER:
    for o, S, e in opens[L]:
        if not o['changed']:
            continue
        for q, T, e2 in opens[L]:
            if q is o or (q['changed'] and q['ref'] == o['ref']):
                continue
            if bbox_gap(S.bb, T.bb) > 0.3:
                continue
            d = dist(S, T)
            mw.append((d, '%s | %s (%s)' % (desc(o), desc(q), 'same net' if o['net'] == q['net'] and o['net'] else 'other net')))
            if 0 < d < 0.1 - 1e-6:
                fail('mask sliver %.4f: %s | %s' % (d, desc(o), desc(q)))
            if d <= 0 and (o['net'] != q['net'] or not o['net']):
                warn('mask openings merge, other nets: %s | %s' % (desc(o), desc(q)))
mw.sort()
for d, s in mw[:4]:
    print('  %.4f  %s' % (d, s))

# ------------------------------------------------------------------------------------------------- 12. bodies
print('\n[12] body_check (project body model) on the independent after-state, whole board, vs base')
fb_ = body_check.check(BODY_B, None, 0.10)
fa_ = body_check.check(BODY_A, None, 0.10)


def worst_of(res):
    w = {}
    for r in res:
        k = r[:4]
        if k not in w or r[5] < w[k][5]:
            w[k] = r
    return w


wb, wa = worst_of(fb_), worst_of(fa_)
print('  findings base %d, after %d' % (len(wb), len(wa)))
movedrefs = {p['ref'] for p in parts}
for k, r in sorted(wa.items()):
    tag = 'same as base' if k in wb else 'NEW'
    print('   %s %s %s %s %s %.3f  [%s]' % (r[0], r[1], r[2], r[3], r[4], r[5], tag))
    if k not in wb:
        fail('new body finding %s' % (r,))
for k in wb:
    if k not in wa:
        print('   gone: %s' % (wb[k],))
# connector shell/tab clearance of moved bodies (>= 0.25 asked)
for ref in sorted(movedrefs):
    for sname in ('Top', 'Bottom'):
        P = BODY_A[sname].get(ref)
        if not P or not P['body']:
            continue
        for cref in ('X1', 'X3', 'X4', 'X5'):
            Q = BODY_A[sname].get(cref)
            if not Q:
                continue
            for b, bt in zip(P['body'], P['bodyt'] or P['body']):
                for pb, pp in Q['pads']:
                    g, gt = body_check.gap(b, pb), body_check.gap(bt, pb)
                    if g < 0.40:
                        msg = '%s body to %s-%s pad: nominal %.3f, max %.3f' % (ref, cref, pp['pad'], g, gt)
                        print('   ' + msg)
                        if g < 0.25:
                            fail(msg + ' (< 0.25 from a connector pad/tab)')
                        elif gt < 0.25:
                            warn(msg + ' (max-tolerance body < 0.25)')
                for cb_ in Q['body']:
                    g = body_check.gap(b, cb_)
                    if g < 0.40:
                        print('   %s body to %s body: %.3f' % (ref, cref, g))
                        if g < 0.25:
                            warn('%s body %.3f from the %s body outline' % (ref, g, cref))

# ------------------------------------------------------------------------------------------------- 13. lasers
print('\n[13] laser microvias (mark_microvias: pairs (1,4) (4,2) (3,5) (5,32), 0.30/0.15 or 0.25/0.10)')
PAIRS = {(1, 4), (4, 2), (3, 5), (5, 32)}
LAS = [(0.30, 0.15), (0.25, 0.10)]


def nlaser(olist):
    n = collections.Counter()
    for o in olist:
        if o['kind'] == 'via':
            if (o['lo'], o['hi']) in PAIRS and any(abs(o['size'] - a) < 1e-5 and abs(o['hole'] - b) < 1e-5 for a, b in LAS):
                n['laser'] += 1
            elif o['layers'][0] == 'Top Layer' and o['layers'][-1] == 'Bottom Layer':
                n['through'] += 1
            else:
                n['other'] += 1
    return n


lb, la = nlaser(base_objs), nlaser(after)
print('  base %s  after %s' % (dict(lb), dict(la)))
EXP = {'Rev_2': (1357, 1354), 'Rev_1': (1369, 1366)}[REV]
if (lb['laser'], la['laser']) != EXP:
    fail('laser counts %d -> %d, README expects %d -> %d' % (lb['laser'], la['laser'], EXP[0], EXP[1]))
nm_raw = sum(1 for o in base_objs if o['kind'] == 'via' and (o['lo'], o['hi']) in PAIRS and o['micro'] == 1)
print('  base candidates already marked microvia: %d of %d' % (nm_raw, lb['laser']))

# ------------------------------------------------------------------------------------------------- 14. silk
print('\n[14] silk: owned primitives follow their parts, the free X1 text, clearances (silk-to-mask 0.254 exposed copper, silk-to-silk 0.254)')
ov = {33: 'Top', 34: 'Bottom'}
xf = {}
for p in parts:
    if p['from']['layer'] == p['to']['layer']:
        a = sorted(p['from']['pads'])[0]
        b = sorted(p['from']['pads'])[-1]
        fa_ = p['from']['pads']
        ta_ = p['to']['pads']
        th = math.degrees(math.atan2(ta_[b][1] - ta_[a][1], ta_[b][0] - ta_[a][0]) - math.atan2(fa_[b][1] - fa_[a][1], fa_[b][0] - fa_[a][0]))

        def mk(fa_=fa_, ta_=ta_, a=a, th=th):
            def f(x, y):
                dx, dy = R(th, x - fa_[a][0], y - fa_[a][1])
                return ta_[a][0] + dx, ta_[a][1] + dy
            return f
        xf[p['ref']] = mk()
owned_moving = collections.defaultdict(list)
for kind in ('tracks', 'arcs', 'texts'):
    for s in raw[kind]:
        if s['L'] in ov and s.get('comp') in {p['ref'] for p in parts}:
            owned_moving[s['comp']].append((kind, s))
for ref, L in sorted(owned_moving.items()):
    vis = [k for k, s in L if k != 'texts']
    print('  %s owns %d overlay prims (%s); texts: %s' % (ref, len(L), collections.Counter(k for k, s in L),
                                                          [(s['text'], ov[s['L']]) for k, s in L if k == 'texts']))
    p = [q for q in parts if q['ref'] == ref][0]
    if p['from']['layer'] != p['to']['layer'] and vis:
        warn('%s flips to the Bottom and owns %d overlay line/arc prims (they mirror to Bottom Overlay)' % (ref, len(vis)))
# silk.json owned items: exist exactly once at old, owned by the part; new = rigid image
for s in silk:
    if s['op'] != 'move':
        continue
    if s['kind'] == 'arc':
        m = [a for a in raw['arcs'] if a['L'] == 33 and abs(a['x'] - s['old']['x']) < 1e-3 and abs(a['y'] - s['old']['y']) < 1e-3 and
             abs(a['r'] - s['old']['r']) < 1e-3 and abs(a['w'] - s['old']['w']) < 1e-3]
    elif s['kind'] == 'track':
        o_ = s['old']
        m = [t for t in raw['tracks'] if t['L'] == 33 and abs(t['w'] - o_['w']) < 1e-3 and (
            (abs(t['x1'] - o_['x1']) < 1e-3 and abs(t['y1'] - o_['y1']) < 1e-3 and abs(t['x2'] - o_['x2']) < 1e-3 and abs(t['y2'] - o_['y2']) < 1e-3) or
            (abs(t['x1'] - o_['x2']) < 1e-3 and abs(t['y1'] - o_['y2']) < 1e-3 and abs(t['x2'] - o_['x1']) < 1e-3 and abs(t['y2'] - o_['y1']) < 1e-3))]
    else:
        m = [t for t in raw['texts'] if t['L'] == 33 and t['text'] == s['old']['text'] and abs(t['x'] - s['old']['x']) < 1e-3 and abs(t['y'] - s['old']['y']) < 1e-3]
    owners = [x.get('comp') for x in m]
    ok = len(m) == 1 and owners[0] == s['owner']
    extra = ''
    if s['owner'] and ok:
        f = xf[s['owner']]
        if s['kind'] == 'arc':
            nx, ny = f(s['old']['x'], s['old']['y'])
            err = max(abs(nx - s['new']['x']), abs(ny - s['new']['y']))
        else:
            a1, b1 = f(s['old']['x1'], s['old']['y1'])
            a2, b2 = f(s['old']['x2'], s['old']['y2'])
            err = max(abs(a1 - s['new']['x1']), abs(b1 - s['new']['y1']), abs(a2 - s['new']['x2']), abs(b2 - s['new']['y2']))
        extra = ' rigid-image error %.4f' % err
        if err > 1e-3:
            fail('silk.json new position of %s %s is not where the part move takes it (%.4f)' % (s['owner'], s['kind'], err))
    if s['owner'] is None and ok:
        t = m[0]
        extra = ' h %.3f stroke %.3f rot %.1f (plan h %.3f stroke %.3f)' % (t['h'], t['stroke'], t['rot'], s['old']['h'], s['old']['stroke'])
        if abs(t['h'] - s['old']['h']) > 1e-3 or abs(t['stroke'] - s['old']['stroke']) > 1e-3 or abs(t['rot'] - s['old']['rot']) > 0.01:
            fail('free text size/stroke/rot differ from the script guard')
    print('  silk %s %s %s old found %d (owners %s)%s' % (s['hole'], s['kind'], s['owner'], len(m), owners, extra))
    if not ok:
        fail('silk.json %s %s old %s found %d times with owners %s' % (s['kind'], s['owner'], s['old'], len(m), owners))
# after-state silk geometry (Top/Bottom overlay lines, arcs as rings, texts as boxes) and exposed copper
def silk_shapes(after_state):
    out = []
    for t in raw['tracks']:
        if t['L'] in ov:
            moved_ = t.get('comp') in xf
            f = xf.get(t.get('comp'))
            a = f(t['x1'], t['y1']) if moved_ else (t['x1'], t['y1'])
            b = f(t['x2'], t['y2']) if moved_ else (t['x2'], t['y2'])
            if not after_state:
                a, b = (t['x1'], t['y1']), (t['x2'], t['y2'])
                moved_ = False
            out.append((ov[t['L']], Cap(a, b, t['w'] / 2), 'silk line %s (%.3f,%.3f)-(%.3f,%.3f)' % (t.get('comp'), a[0], a[1], b[0], b[1]), moved_ and after_state, t.get('comp')))
    for t in raw['arcs']:
        if t['L'] in ov:
            moved_ = t.get('comp') in xf and after_state
            c = xf[t['comp']](t['x'], t['y']) if moved_ else (t['x'], t['y'])
            if abs((t['ea'] - t['sa']) % 360) < 1e-6 or abs(t['ea'] - t['sa'] - 360) < 1e-6:
                S = Cap(c, c, t['r'] + t['w'] / 2)
            else:
                S = Cap(c, c, t['r'] + t['w'] / 2)        # conservative: partial arc as its full disc
            out.append((ov[t['L']], S, 'silk arc %s (%.3f,%.3f) r%.2f' % (t.get('comp'), c[0], c[1], t['r']), moved_, t.get('comp')))
    return out


def text_visible(t):
    if t.get('comp') is None:
        return True
    c = COMP.get(t['comp'], {})
    return False if (c.get('NAMEON') != 'TRUE' and c.get('COMMENTON') != 'TRUE') else None


SA = silk_shapes(True)
# free X1 text box (Altium stroke font: box ~ (0.85 h per char + stroke) wide, h + stroke tall; checked with a margin below)
xs = [s for s in silk if s['op'] == 'move' and s['kind'] == 'text'][0]
nch = len(xs['new']['text'])
H, ST = xs['new']['h'], xs['new']['stroke']
box_new = (xs['new']['x'] - ST / 2, xs['new']['y'] - ST / 2, xs['new']['x'] + nch * 0.85 * H + ST / 2, xs['new']['y'] + H + ST / 2)
SA.append(('Top', Poly([(box_new[0], box_new[1]), (box_new[2], box_new[1]), (box_new[2], box_new[3]), (box_new[0], box_new[3])]),
           'free text X1 box at (%.2f,%.2f) ~%.2fx%.2f' % (xs['new']['x'], xs['new']['y'], box_new[2] - box_new[0], box_new[3] - box_new[1]), True, None))
# other visible texts (free ones; component texts only when the part shows them) as boxes, for silk-to-silk
other_text_boxes = []
for t in raw['texts']:
    if t['L'] not in ov or (t['comp'] is None and t['text'] == 'X1' and abs(t['x'] - xs['old']['x']) < 1e-3):
        continue
    vis = text_visible(t)
    if vis is False:
        continue
    n = max(1, len(t['text']))
    w_ = n * 0.85 * t['h'] + t['stroke']
    h_ = t['h'] + t['stroke']
    pts = rect(t['x'] + w_ / 2 - t['stroke'] / 2, t['y'] + h_ / 2 - t['stroke'] / 2, w_, h_, 0)
    if abs(t['rot'] % 360) > 0.01:
        c_, s_ = math.cos(math.radians(t['rot'])), math.sin(math.radians(t['rot']))
        pts = [(t['x'] + (x - t['x']) * c_ - (y - t['y']) * s_, t['y'] + (x - t['x']) * s_ + (y - t['y']) * c_) for x, y in pts]
    other_text_boxes.append((ov[t['L']], Poly(pts), 'text %r %s (%.2f,%.2f)%s' % (t['text'], t['comp'], t['x'], t['y'], '' if vis else ' [comp text, visibility unknown]'), False, t['comp']))
exposed = {s: [] for s in ('Top', 'Bottom')}
for L in OUTER:
    for o, S, e in opens[L]:
        exposed[L.split()[0]].append((o, S))
sm = []
ss_ = []
for side, S, d_, mv, owner in SA:
    if not mv:
        continue
    for o, T in exposed[side]:
        if bbox_gap(S.bb, T.bb) > 0.5:
            continue
        g = dist(S, shapes(o)[side + ' Layer'])     # rule CLEARANCETOEXPOSEDCOPPER=TRUE: to the exposed pad copper
        sm.append((g, '%s | pad copper of %s (to its mask opening %.3f)' % (d_, desc(o), dist(S, T))))
    for side2, T, d2, mv2, owner2 in SA + other_text_boxes:
        if side2 != side or T is S or (owner and owner == owner2):
            continue
        if bbox_gap(S.bb, T.bb) > 0.5:
            continue
        g = dist(S, T)
        ss_.append((g, '%s | %s' % (d_, d2)))
    ed_ = None
sm.sort()
ss_.sort()
print('  moved silk to exposed copper (rule 0.254), tightest: ' + '; '.join('%.3f %s' % x for x in sm[:4]))
for g, s in sm:
    if g < 0.254 - 1e-6:
        fail('silk-to-mask %.4f: %s' % (g, s))
print('  moved silk to other silk (rule 0.254, text as box), tightest: ' + '; '.join('%.3f %s' % x for x in ss_[:4]))
for g, s in ss_:
    if g < 0.254 - 1e-6:
        (warn if 'visibility unknown' in s else fail)('silk-to-silk %.4f: %s' % (g, s))
# X1 text: edge, and what it sits on (bodies: legend on a body is not printed on the part but is a cosmetic flag)
eb = min(edge_d(x, y) for x in (box_new[0], box_new[2]) for y in (box_new[1], box_new[3]))
print('  X1 text box %s, nearest board edge corner %.3f' % (tuple(round(v, 3) for v in box_new), eb))
for ref, P in BODY_A['Top'].items():
    for b in P['body']:
        g = body_check.gap(b, box_new)
        if g < 0.1:
            warn('X1 legend box %.3f from/over the %s body (legend under a part)' % (g, ref))

# ------------------------------------------------------------------------------------------------- summary
print('\n=== %s: %d FAIL, %d NOTE' % (REV, len(FAIL), len(WARN)))
for f in FAIL:
    print('  FAIL', f)
for w in WARN:
    print('  NOTE', w)
json.dump({'rev': REV, 'fail': FAIL, 'note': WARN, 'keepout': {'%s %s' % k: v for k, v in KEEP.items()}},
          open(os.path.join(HERE, 'fc_%s.json' % REV), 'w'), indent=1)
print('board md5 at end', md5(BOARD))

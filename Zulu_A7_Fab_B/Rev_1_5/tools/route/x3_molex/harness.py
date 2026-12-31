"""Apply a design + plan to the Rev 6 base model and run every gate on the result (writes only inside PLANDIR).

    python -B harness.py PLANDIR [--quick]                      -> PLANDIR/gates.txt, gates.json; exit 0 = every gate PASS
    python -B harness.py PLANDIR --saved MODEL.json COMPS.json  judge the saved board instead (route_model.py / comps_from_board.py
                                                                extracts); also checks that it holds exactly the plan

PLANDIR/design.json   {"xf": 0.8, "yc": 12.9, "note": "...",     (YC above 12.938 fails the gate 'mating')
                       "moves": {"C148": {"pads": {"1": [x, y], "2": [x, y]}, "turn": false, "why": "..."}},   pad centres, board mm;
                                                 "turn" true = quarter turn (w / h swap); only C148, C167, R34, R35 may move
                       "silk_moves": [{"text": "C25", "from": [x, y], "to": [x, y]}]}                          optional
PLANDIR/plan.json     {"remove": [track objects of model_base.json], "remove_vias": [via objects of model_base.json],
                       "tracks": [{"net", "layer", "w", "x1", "y1", "x2", "y2"}],
                       "vias": [{"net", "x", "y", "size", "hole", "from", "to"}]}
    layers   'Top Layer' 'L3-SIG' 'L4-SIG' 'Bottom Layer'   (L2-GND and L5-VCC3V3 are planes: no tracks)
    vias     lasers 0.30/0.15 Top Layer>L2-GND, L2-GND>L3-SIG, L4-SIG>L5-VCC3V3, L5-VCC3V3>Bottom Layer; buried 0.27/0.15
             L3-SIG>L4-SIG; through 0.35/0.20 Top Layer>Bottom Layer.  A stack is one object per step at the same point.
    A track that exists more than once on the base (VU and USB5V0 have some) must be listed as often as it exists.
    Vias that travel with a moved part are one removal plus one addition.
    WIDTH RULES of the board (Altium DRC, gate 'widths'): VU, USB5V0 and VBATT 1.10 .. 1.50 on L3 / L4 and 0.20 .. 1.50 on Top / Bottom;
    VCC3V3 1.05 .. 1.50 on L3 / L4, >= 0.20 on Bottom; every net without a rule of its own (GND, SD-*, TDI ...) at most 0.50.

Writes PLANDIR/{model_parts,model_placed,comps_after,keepouts,body_mech_x3,gates}.json and gates.txt.  model_parts = base copper with
the new X3 pads and the moved parts; model_placed = with the plan; keepouts.json 'areas' = Molex areas, 'fills' = the same pulled back
0.10 from X3's own pads (what an Altium keep-out fill may cover without hitting the 0.09 rule).

Gates (a finding the base already has is not counted; rules about X3 itself are absolute; job gates are in gates_mx.py):
  inputs       base md5, formats, removals one to one, no duplicate left or added, no track of zero length
  placement    mating     molex_ko   bodies   gnd_ties   power   pin_caps   power_geom   broadside   sd_lengths        see gates_mx.py
  drc          exact clearance 0.09 (SDRAM rules as in tools/router.py), hole to hole 0.24, edge 0.30 of the whole board
  route_check  the board's independent plan checker with edge 0.40, without its rounded-corner squares (not with --quick)
  widths       the board's Width rules                     edge    new copper >= 0.40 from the outline
  conn         0 open connections, no island without a pad
  dead         prune_stubs (duplicates collapsed): no dangling track, no dead via; no new copper that lies on no path between two pads
               (loops on a stub); on a touched net what the base left dangling counts too: USB5V0 has such copper, see conflicts.py
  via_types    the six via types only, no track on a plane through_smd  no through-via land over an SMD pad of any net
  holes        wall to wall >= 0.24 (pads and stacks too, also a through via on the axis of a stack); WARN different-net holes overlapping in projection
  webs         solder-mask webs >= 0.10, no merged openings, on the mask rules of the PcbDoc (X3 +0.04 per side)
  silk         overlay >= 0.254 from pads, ink and edge with the Molex footprint's ink in place of the 3M's
  planes       L2 / L5 pour: nothing of the net off the main pour, no part of it cut off, also with necks < 0.25 mm opened
  relief       thermal spokes of through-hole pads          voids   WARN new signal track > 1 mm over a void of its reference plane
  usb          no new L2 void within 0.10 of the USB pair   nets    only VU USB5V0 VBATT GND VCC3V3 SD-* LD4_A TDI TCK TDO TMS
                                                                    PWR_CHRG PWR_PGOODALL CHAN* touched
  margins, octilinear   WARN only: new copper under 0.10 from foreign copper, off-45 tracks, joints sharper than 90 degrees
  counts       lasers (mark_microvias --expect), vias by type, tracks, lengths
"""
import collections
import copy
import hashlib
import json
import math
import os
import pickle
import re
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
for _p in (HERE, HERE + '/lib'):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import pattern as P  # noqa: E402
import geo as G  # noqa: E402
import mask as MK  # noqa: E402
import silk as S  # noqa: E402
import planes as PL  # noqa: E402
import copper as K  # noqa: E402
import gates_mx as GM  # noqa: E402
import prune_stubs as PS  # noqa: E402

C, R, STACK = G.C, G.R, G.STACK
BASE_MD5 = 'e4079fd8d9e0db78021e6f26c457c447'
COUNTS = (914, 5592, 2007)
PATTERN = 'MOLEX-503398-1892'
EDGE, AIM = 0.40, 0.10
ALLOW = ('VU', 'USB5V0', 'VBATT', 'GND', 'VCC3V3', 'LD4_A', 'TDI', 'TCK', 'TDO', 'TMS', 'PWR_CHRG', 'PWR_PGOODALL')
ALLOW_PREFIX = ('SD-', 'CHAN')
EMPTY = {'remove': [], 'remove_vias': [], 'tracks': [], 'vias': []}


class Report:
    def __init__(self):
        self.ck = collections.OrderedDict()

    def put(self, name, fails, warns, summary, info=()):
        self.ck[name] = {'status': 'FAIL' if fails else 'WARN' if warns else 'PASS', 'summary': summary, 'problems': list(fails),
                         'warnings': list(warns), 'info': list(info)}

    def failed(self):
        return [n for n, c in self.ck.items() if c['status'] == 'FAIL']

    def text(self, head):
        n = collections.Counter(c['status'] for c in self.ck.values())
        bad = self.failed()
        out = ['%s: %s  (%d FAIL, %d WARN, %d PASS)%s' % (head, 'FAIL' if bad else 'PASS', n['FAIL'], n['WARN'], n['PASS'],
                                                         '  failed: ' + ', '.join(bad) if bad else '')]
        for name, c in self.ck.items():
            out.append('%-4s %-11s %s' % (c['status'], name, c['summary']))
            for tag, lst, cap in (('FAIL', c['problems'], 40), ('warn', c['warnings'], 15), ('    ', c['info'], 60)):
                out += ['       %s %s' % (tag, x) for x in lst[:cap]]
                if len(lst) > cap:
                    out.append('       %s ... %d more in gates.json' % (tag, len(lst) - cap))
        return '\n'.join(out)


def dump(o, d, n, **kw):
    with open(os.path.join(d, n), 'w', newline='\n') as f:
        json.dump(o, f, **kw)


def load(p):
    with open(p) as f:
        return json.load(f)


def md5(p):
    with open(p, 'rb') as f:
        return hashlib.md5(f.read()).hexdigest()


def base_inputs():
    M, D = load(HERE + '/model_base.json'), load(HERE + '/comps_base.json')
    mech = load(G.TOOLS + '/body_mech.json')
    D['mech'] = {k: v for k, v in mech.items() if k != '_note'}
    for c in D['comps']:
        c.setdefault('height', 0.0)
    return M, D, load(HERE + '/lib/board_facts.json')


def trimmed(ko, pads, by=0.10):
    """prohibition areas pulled back from X3's own pads, for keep-out fills"""
    out = []
    for b in ko:
        b = list(b)
        for q in pads.values():
            if G.box_box(b, q) >= by - 1e-9:
                continue
            cut = [(b[2] - (q[0] - by), 2, q[0] - by), ((q[2] + by) - b[0], 0, q[2] + by), (b[3] - (q[1] - by), 3, q[1] - by),
                   ((q[3] + by) - b[1], 1, q[3] + by)]
            _, i, v = min(x for x in cut if x[0] > 0)
            b[i] = round(v, 4)
        out.append(b)
    return out


def compose(d, put):
    """design + plan -> context; every input problem goes to the 'inputs' gate"""
    base, cb, facts = base_inputs()
    des = load(d + '/design.json')
    plan = load(d + '/plan.json')
    f, w = [], []
    if md5(HERE + '/model_base.json') != BASE_MD5 or tuple(len(base[k]) for k in ('pads', 'tracks', 'vias')) != COUNTS:
        f.append('model_base.json is not the Rev 6 base (md5 %s, counts %s)' % (BASE_MD5, COUNTS))
    f += ['plan.json lacks %r' % k for k in EMPTY if k not in plan]
    f += ['plan.json has an unknown key %r' % k for k in plan if k not in EMPTY and not k.startswith('_') and k != 'note']
    f += ['design.json has an unknown key %r' % k for k in des if k not in ('xf', 'yc', 'note', 'moves', 'silk_moves', 'x3') and
          not k.startswith('_')]
    plan = {k: plan.get(k, []) for k in EMPTY}
    des.setdefault('moves', {})
    x3 = des.get('x3') != 'base'                                    # 'base' = keep the 3M (calibration only)
    if not x3:
        w.append('X3 is still the 3M: calibration mode, never a result')
    live = {p['net'] for p in base['pads'] if p['net']}
    good = {'tracks': [], 'vias': []}
    for t in plan['tracks']:
        try:
            q = dict({k: t[k] for k in ('net', 'layer')}, **{k: round(float(t[k]), 4) for k in ('w', 'x1', 'y1', 'x2', 'y2')})
            why = None if q['net'] in live and q['layer'] in STACK and q['w'] > 0 and all(
                math.isfinite(q[k]) for k in ('x1', 'y1', 'x2', 'y2')) else 'unknown net or layer, or a bad number'
            why = why or ('zero length' if G.tlen(q) < 1e-4 else None)
        except (KeyError, TypeError, ValueError) as e:
            q, why = None, 'malformed (%s)' % e
        if why:
            f.append('added track %s: %s' % (why, t))
        else:
            good['tracks'].append(q)
    for v in plan['vias']:
        try:
            a, b = STACK.index(v['from']), STACK.index(v['to'])
            q = dict({'net': v['net']}, **{k: round(float(v[k]), 4) for k in ('x', 'y', 'size', 'hole')})
            q['span'] = STACK[a:b + 1]
            why = None if v['net'] in live and a < b and 0 < q['hole'] < q['size'] and math.isfinite(q['x'] + q['y']) else \
                'unknown net, from / to not downwards, or a bad size'
        except (KeyError, TypeError, ValueError) as e:
            q, why = None, 'malformed (%s)' % e
        if why:
            f.append('added via %s: %s' % (why, v))
        else:
            good['vias'].append(q)
    # ---- parts
    parts = copy.deepcopy(base)
    comps = copy.deepcopy(cb)
    cmap = {c['ref']: c for c in comps['comps']}
    Bd = P.board(des['xf'], des['yc']) if x3 else None
    turns = {}
    if x3:
        at = next(i for i, p in enumerate(parts['pads']) if p['ref'] == 'X3')
        new = []
        for n in P.PADS:
            b = Bd['pads'][n]
            new.append({'ref': 'X3', 'pad': n, 'net': P.NETS[n], 'x': round((b[0] + b[2]) / 2, 4), 'y': round((b[1] + b[3]) / 2, 4),
                        'shape': 'rect', 'w': round(b[2] - b[0], 4), 'h': round(b[3] - b[1], 4), 'layers': ['Top Layer'], 'drill': 0.0,
                        'plated': False})
        rest = [p for p in parts['pads'] if p['ref'] != 'X3']
        parts['pads'] = rest[:at] + new + rest[at:]
        bs = list(Bd['pads'].values())
        ext = [min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs)]
        off = lambda q: [round(q[i] - ext[i], 4) for i in range(4)]
        comps['mech']['X3'] = {
            'side': 'Top', 'pattern': PATTERN, 'rot': 270, 'layer': 'TOP', 'pad_ext': [round(v, 4) for v in ext],
            'bodies': [list(Bd['body'])], 'offs': [off(Bd['body'])], 'off': off(Bd['body']), 'offs_max': [off(Bd['body_max'])],
            '_note': 'Molex 503398-1892 push-push microSD at XF %.3f, YC %.3f, Top, rotation 270, card mouth WEST: nominal housing 14.05 '
                     '(x) x 13.10 (y) from SD-503398-003, 1.28 mm high (1.40 maximum)' % (des['xf'], des['yc'])}
        cmap['X3'].update(rot=270.0, pattern=PATTERN, x=round(des['xf'] + 7.025, 4), y=round(des['yc'], 4))
    for ref, mv in des['moves'].items():
        ps = {p['pad']: p for p in parts['pads'] if p['ref'] == ref}
        if not ps or set(ps) != set(mv.get('pads', {})) or len(ps) < 2:
            f.append('moves %s: pads %s, the part has %s' % (ref, sorted(mv.get('pads', {})), sorted(ps)))
            continue
        a, b = sorted(ps)[:2]
        o = (ps[b]['x'] - ps[a]['x'], ps[b]['y'] - ps[a]['y'])
        ca, cbb = mv['pads'][a], mv['pads'][b]
        n = (cbb[0] - ca[0], cbb[1] - ca[1])
        rots = [(o[0], o[1]), (-o[1], o[0]), (-o[0], -o[1]), (o[1], -o[0])]
        q = [i for i, r in enumerate(rots) if abs(r[0] - n[0]) < 2e-3 and abs(r[1] - n[1]) < 2e-3]
        if not q or bool(mv.get('turn')) != bool(q[0] % 2):
            f.append('moves %s: pad vector %s is not a quarter-turn multiple of %s, or the turn flag is wrong' % (ref, n, o))
            continue
        rot = lambda x, y: [(x, y), (-y, x), (-x, -y), (y, -x)][q[0]]
        ax, ay = ps[a]['x'], ps[a]['y']
        for pn, p in ps.items():
            e = rot(p['x'] - ax, p['y'] - ay)
            if math.hypot(ca[0] + e[0] - mv['pads'][pn][0], ca[1] + e[1] - mv['pads'][pn][1]) > 3e-3:
                f.append('moves %s: pad %s does not turn with the part' % (ref, pn))
            p['x'], p['y'] = round(ca[0] + e[0], 4), round(ca[1] + e[1], 4)
            if q[0] % 2:
                p['w'], p['h'] = p['h'], p['w']
        e = rot(cmap[ref]['x'] - ax, cmap[ref]['y'] - ay)
        cmap[ref].update(x=round(ca[0] + e[0], 4), y=round(ca[1] + e[1], 4), rot=round((cmap[ref]['rot'] + 90 * q[0]) % 360, 3))
        turns[ref] = 90.0 * q[0]
    # ---- copper
    kt, kv, probs = G.match_removals(base, plan)
    f += probs
    kept_t = [t for i, t in enumerate(parts['tracks']) if i not in kt]
    kept_v = [v for i, v in enumerate(parts['vias']) if i not in kv]
    for pool, add, kf, kd in ((kept_t, good['tracks'], G.tk, 't'), (kept_v, good['vias'], G.vk, 'v')):
        have, mine = {kf(o) for o in pool}, collections.Counter(kf(o) for o in add)
        f += ['added copper already exists: ' + G.desc(kd, o) for o in add if kf(o) in have]
        f += ['added %d times: %s' % (n, q) for q, n in mine.items() if n > 1]
    cnt = collections.Counter(G.tk(t) for t in plan['remove'])
    gone = set(cnt) | {G.vk(v) for v in plan['remove_vias']}
    again = [G.desc('t', t) for t in good['tracks'] if G.tk(t) in gone] + [G.desc('v', v) for v in good['vias'] if G.vk(v) in gone]
    if again:
        w.append('%d objects are removed and added again unchanged, e.g. %s' % (len(again), again[0]))
    multi = sum(1 for n in cnt.values() if n > 1)
    info = ['%d removed tracks exist more than once on the board: tools/emit_copper.py counts every match, so its remove list needs one '
            'line per object and Kill.Count = objects' % multi] if multi else []
    res = dict(parts, tracks=kept_t + good['tracks'], vias=kept_v + good['vias'])
    put('inputs', f, w, 'base %s (board %s); plan -%d tracks -%d vias +%d tracks +%d vias; X3 %s' % (
        BASE_MD5[:8], facts['board_md5'][:8], len(plan['remove']), len(plan['remove_vias']), len(plan['tracks']), len(plan['vias']),
        'Molex XF %.3f YC %.3f' % (des['xf'], des['yc']) if x3 else 'unchanged (3M)'), info)
    return {'dir': d, 'base': base, 'comps_base': cb, 'facts': facts, 'des': des, 'plan': plan, 'parts': parts, 'res': res, 'comps': comps,
            'B': Bd, 'x3': x3, 'turns': turns, 'kept': dict(parts, tracks=kept_t, vias=kept_v)}


def finish(c):
    """what is new against the base, by identity"""
    b, r = c['base'], c['res']
    bt, bv = collections.Counter(G.tk(t) for t in b['tracks']), collections.Counter(G.vk(v) for v in b['vias'])
    rt, rv = collections.Counter(G.tk(t) for t in r['tracks']), collections.Counter(G.vk(v) for v in r['vias'])
    c['add_t'] = [t for t in r['tracks'] if G.tk(t) not in bt]
    c['add_v'] = [v for v in r['vias'] if G.vk(v) not in bv]
    ident = lambda p: (G.pk(p), p['net'], round(p['w'], 4), round(p['h'], 4), tuple(p['layers']))
    bp = {ident(p) for p in b['pads']}
    c['new_p'] = [p for p in r['pads'] if ident(p) not in bp]
    c['added'] = [('t', t) for t in c['add_t']] + [('v', v) for v in c['add_v']] + [('p', p) for p in c['new_p']]
    net = lambda cn, kind, objs, kf: {o['net'] for o in objs if kf(o) in cn}
    dt, dv = (bt - rt) + (rt - bt), (bv - rv) + (rv - bv)
    c['touched'] = sorted(net(dt, 't', b['tracks'] + r['tracks'], G.tk) | net(dv, 'v', b['vias'] + r['vias'], G.vk))
    c['watch'] = set(c['touched']) | {p['net'] for p in c['new_p'] if p['net']} | (set(P.NETS.values()) - {''} if c['x3'] else set())
    return c


def context(d, put):
    c = finish(compose(d, put))
    c['power0'] = base_state(c['base'], c['facts'])['power']
    return c


def base_state(base, facts):
    """what the unmodified base measures, cached outside the project (key: the base and the harness sources)"""
    key = hashlib.md5(BASE_MD5.encode())
    for n in [HERE + '/harness.py', HERE + '/gates_mx.py', HERE + '/pattern.py'] + sorted(
            HERE + '/lib/' + x for x in os.listdir(HERE + '/lib') if x.endswith(('.py', '.json'))):
        with open(n, 'rb') as fh:
            key.update(fh.read())
    path = os.path.join(tempfile.gettempdir(), 'fabb6_x3_base_%s.pkl' % key.hexdigest()[:16])
    if os.path.exists(path):
        try:
            with open(path, 'rb') as fh:
                return pickle.load(fh)
        except (EOFError, pickle.UnpicklingError, OSError):
            pass
    recs, bad = MK.records(facts, base, (), {})
    if bad:
        raise RuntimeError('board_facts.json does not fit the base model: %s' % bad[:5])
    A = PL.analyse(base)
    live = sorted({p['net'] for p in base['pads'] if p['net']})
    idle = {G.key(k, o) for n in live for k, r in K.idle(base, n, GM.PLANE.get(n)).items() for _, o in r}
    st = {'drc': G.drc(base), 'webs': MK.webs(MK.openings(facts, base, recs), 0.11), 'silk': S.check(facts, base, recs, S.build(facts)[0]),
          'planes': A, 'spokes': PL.spokes(base, A), 'through': through_rows(base), 'projected': G.projected(base),
          'orphans': orphans(base, C.islands(base)), 'dead': {G.key(k, o) for k, o in dead(base, live)}, 'idle': idle,
          'open': C.open_count(C.islands(base)),
          'power': GM.measure(base), 'usb': usb_voids(base)}
    tmp = '%s.%d' % (path, os.getpid())
    with open(tmp, 'wb') as fh:
        pickle.dump(st, fh)
    try:
        os.replace(tmp, path)
    except PermissionError:                                            # another run holds the same finished file open
        os.remove(tmp)
    return st


def through_rows(M):
    """through-via lands against SMD pads of both outer layers: overlaps and same-net gaps under 0.0762"""
    over, close, micro = {}, {}, set()
    cell = collections.defaultdict(list)
    for p in M['pads']:
        if p['drill'] or not p['layers']:
            continue
        for i in range(int(p['x'] - p['w'] / 2 - 0.5), int(p['x'] + p['w'] / 2 + 0.5) + 1):
            for j in range(int(p['y'] - p['h'] / 2 - 0.5), int(p['y'] + p['h'] / 2 + 0.5) + 1):
                cell[(i, j)].append(p)
    for v in M['vias']:
        for p in cell.get((int(v['x']), int(v['y'])), ()):
            if not set(p['layers']) & set(v['span']):
                continue
            g = C.pad_point(p, v['x'], v['y']) - v['size'] / 2
            k = (G.vk(v), G.pk(p))
            if v['span'] != STACK:
                if g < -1e-6:
                    micro.add(k)
            elif g < -1e-6:
                over[k] = '%s overlaps pad %s-%s(%s) by %.3f' % (G.desc('v', v), p['ref'], p['pad'], p['net'], -g)
            elif g < 0.0762 - 1e-4 and v['net'] == p['net']:
                close[k] = '%s is %.3f from its own net\'s pad %s-%s' % (G.desc('v', v), g, p['ref'], p['pad'])
    return over, close, micro


def dead(M, nets):
    """tools/prune_stubs.py, net by net, with identical copies collapsed (two copies of a stub keep each other alive there)"""
    out = []
    for n in nets:
        one = lambda objs, kf: list({kf(o): o for o in objs if o['net'] == n}.values())
        dt, dv = PS.analyse(dict(M, pads=[p for p in M['pads'] if p['net'] == n], tracks=one(M['tracks'], G.tk), vias=one(M['vias'], G.vk)))[:2]
        out += [('t', t) for t in dt if not t.get('trimmed')] + [('v', v) for v in dv]
    return out


def orphans(M, isl):
    ut, uv = set(), set()
    for gs in isl.values():
        for g in gs:
            if g['pads'] or g.get('plane'):
                ut |= set(g['tracks'])
                uv |= set(g['vias'])
    return {G.desc('t', t) for i, t in enumerate(M['tracks']) if i not in ut} | {G.desc('v', v) for i, v in enumerate(M['vias']) if i not in uv}


def usb_voids(M):
    """L2 voids of foreign vias that reach within 0.10 of the copper of the USB pair"""
    pair = [t for t in M['tracks'] if t['net'] in ('USB_D_P', 'USB_D_N', 'USB-DP', 'USB-DM', 'USB_DP', 'USB_DM')]
    out = set()
    for v in M['vias'] if pair else ():
        if v['net'] != 'GND' and 'L2-GND' in v['span']:
            r = v['size'] / 2 + (0.175 if v['span'] == STACK else 0.09)
            if min(C.seg_dist(*G.seg(t), v['x'], v['y']) - t['w'] / 2 for t in pair) - r < 0.10 - 1e-4:
                out.add(G.desc('v', v))
    return out


def width_gate(F, tracks):
    """the Width rules of the PcbDoc in priority order, matched the way tools/widthcheck.py does"""
    out = []

    def match(expr, net):
        for term in expr.split(' Or '):
            term = term.strip()
            m = re.match(r"InNet\('(.*)'\)", term)
            q = re.match(r"InNetClass\('(.*)'\)", term)
            if term == 'All' or (m and m.group(1) == net) or (q and net in F['classes'].get(q.group(1), ())):
                return True
        return False
    for t in tracks:
        r = next(r for r in F['width_rules'] if match(r['scope'], t['net']))
        lo, hi = r['lim'].get(t['layer'], [0, 99])
        if t['w'] < lo - 1e-4 or t['w'] > hi + 1e-4:
            out.append('%s: rule %s wants %.4f .. %.4f on %s' % (G.desc('t', t), r['name'], lo, hi, t['layer']))
    return out


def general(c, st, put, quick):
    res, F = c['res'], c['facts']
    added = c['added']
    # ---------------------------------------------------------------- rules on copper
    v = G.drc(res)
    new = sorted(s for k, s in v.items() if k not in st['drc'])
    put('drc', new, [], 'violations %d, base %d, new %d' % (len(v), len(st['drc']), len(new)))
    if not quick:
        tag = '%s/_rc_%d' % (c['dir'], os.getpid())
        dump(c['kept'], '', tag + '_m.json')                           # removals are done here: route_check would drop whole via stacks
        dump(dict(EMPTY, tracks=c['add_t'], vias=[dict(x, **{'from': x['span'][0], 'to': x['span'][-1]}) for x in c['add_v']]), '', tag + '_p.json')
        try:
            r = subprocess.run([sys.executable, '-B', HERE + '/lib/rc_edge.py', tag + '_p.json', tag + '_m.json', str(EDGE)], cwd=G.TOOLS,
                               capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
        finally:
            os.remove(tag + '_m.json')
            os.remove(tag + '_p.json')
        ln = r.stdout.strip().splitlines()
        put('route_check', ([x.strip() for x in ln if x.startswith('  ')] or ['exit %d: %s' % (r.returncode, (r.stderr or r.stdout)[-300:])])
            if r.returncode else [], [], ' | '.join(ln[-3:])[:200])
    bad = width_gate(F, c['add_t'])
    put('widths', bad, [], 'new tracks off the board\'s Width rules: %d of %d' % (len(bad), len(c['add_t'])))
    rows = sorted((round(G.edge_gap(res, k, o), 4), G.desc(k, o)) for k, o in added)
    put('edge', ['%.3f %s' % r for r in rows if r[0] < EDGE - 1e-4], [], 'new copper to the outline: nearest %s' % (
        '%.3f %s' % rows[0] if rows else 'n/a'))
    # ---------------------------------------------------------------- connectivity
    isl = C.islands(res)
    name = lambda g: sorted({'%s-%s' % (res['pads'][i]['ref'], res['pads'][i]['pad']) for i in g['pads']})
    f = ['%s is in %d pieces: %s' % (n, k + 1, ' || '.join(','.join(name(g)[:6]) + (',plane' if g.get('plane') else '') for g in sorted(
        isl[n], key=lambda g: len(g['pads']))[:5])) for n, k in sorted(C.open_count(isl).items()) if k > st['open'].get(n, 0)]
    lost = orphans(res, isl) - st['orphans']
    f += ['copper without a pad: ' + x for x in sorted(lost)]
    put('conn', f, [], 'open connections %d on %d nets; islands without a pad: %d objects' % (
        sum(C.open_count(isl).values()), len(C.open_count(isl)), len(lost)))
    dd = dead(res, sorted(c['watch']))                                  # every other net is the base's, object for object
    f = ['dangling %s%s' % (G.desc(k, o), ' (left over from the base)' if G.key(k, o) in st['dead'] else '') for k, o in dd
         if o['net'] in c['touched'] or G.key(k, o) not in st['dead']]
    gone = {G.key(k, o) for k, o in dd}
    w = []
    for n in sorted(c['watch']):
        r = K.idle(res, n, GM.PLANE.get(n))
        for k in 'tv':
            for mm, o in r[k]:
                if G.key(k, o) in gone:
                    continue
                txt = 'on no path between pads: %s%s' % ('%.2f mm of ' % mm if k == 't' else '', G.desc(k, o))
                if G.key(k, o) in st['idle']:
                    w.append(txt + ' (left over from the base)')
                else:
                    (f if k == 'v' or mm >= 0.25 else w).append(txt)
    put('dead', f, w, 'dangling copper on the %d nets of the job: %d objects (whole base, duplicates collapsed: %d)' % (
        len(c['watch']), len(dd), len(st['dead'])))
    # ---------------------------------------------------------------- vias and holes
    f = ['via type not allowed: ' + G.desc('v', x) for x in c['add_v'] if G.vtype(x) is None]
    f += ['track on a plane layer: ' + G.desc('t', t) for t in c['add_t'] if t['layer'] not in G.ROUTE]
    put('via_types', f, [], 'new vias %s' % (dict(collections.Counter(G.vtype(x) or '?' for x in c['add_v'])) or 'none'))
    (o1, c1, m1), (o0, c0, m0) = through_rows(res), st['through']
    put('through_smd', sorted(s for k, s in o1.items() if k not in o0), sorted(s for k, s in c1.items() if k not in c0),
        'through-via lands over SMD pads: %d (base %d); lasers in pads: %d new of %d' % (len(o1), len(o0), len(m1 - m0), len(m1)))
    f, mn = [], (99.0, '')
    holes = [('v', x) for x in res['vias']] + [('p', p) for p in res['pads'] if p['drill'] > 0]
    mine = {id(o) for k, o in added}
    for k, s in added:
        if k == 't' or (k == 'p' and not s['drill']):
            continue
        for k2, o in holes:
            if o is s or abs(o['x'] - s['x']) > 2 or abs(o['y'] - s['y']) > 2 or (id(o) in mine and id(o) < id(s)):
                continue
            if k == k2 == 'v' and (not set(o['span']) & set(s['span']) or G.stack_step(o, s)):
                continue                                                       # other layers, or the next step of the same stack
            g = G.hole_gap(k, s, k2, o)
            mn = min(mn, (g, '%s | %s' % (G.desc(k, s), G.desc(k2, o))))
            if g < R.HOLE_HOLE - 1e-4:
                f.append('%.4f %s | %s' % (g, G.desc(k, s), G.desc(k2, o)))
    f += ['stack not at one point: %s | %s' % (G.desc('v', x), G.desc('v', o)) for x in c['add_v'] for o in res['vias']
          if o['net'] == x['net'] and 1e-6 < math.hypot(o['x'] - x['x'], o['y'] - x['y']) < 0.01]
    pj = G.projected(res) - st['projected']
    put('holes', f, ['different-net holes overlap in projection: ' + ' | '.join(map(str, x)) for x in sorted(pj)],
        'nearest hole to a new hole %s' % ('%.4f %s' % mn if mn[0] < 99 else 'n/a'))
    # ---------------------------------------------------------------- mask, silk
    recs, warn = MK.records(F, res, ('X3',) if c['x3'] else (), c['turns'])
    rows, merged = MK.webs(MK.openings(F, res, recs), 0.11)
    r0, g0 = st['webs']
    chg = {(p['ref'], p['pad']) for p in c['new_p']}
    isnew = lambda k, g: k not in r0 or g < r0[k][0] - 1e-6 or bool(k[1] & chg)
    order = sorted((x[0], x[1], k) for k, x in rows.items() if isnew(k, x[0]))
    lim = F['sliver_min'] - MK.EPS
    f = ['web %.4f %s' % (g, t) for g, t, k in order if g < lim]
    f += ['openings merged: ' + t for k, t in merged.items() if k not in g0 or k[1] & chg] + ['mask record: ' + x for x in warn]
    put('webs', f, ['web %.4f %s' % (g, t) for g, t, k in order if g >= lim], 'mask webs under 0.11: %d (base %d); limit %.2f' % (
        len(rows), len(r0), F['sliver_min']))
    ov, probs = S.build(F, c['des']['xf'] if c['x3'] else None, c['des'].get('yc'), c['des']['moves'], c['des'].get('silk_moves'))
    sk = S.check(F, res, recs, ov)
    f = probs + ['%.3f %s' % (g, t) for t, g in sk['copper'].items() if g < st['silk']['copper'].get(t, 9) - 1e-4]
    w = ['to the mask opening %.3f %s' % (g, t) for t, g in sk['opening'].items() if g < st['silk']['opening'].get(t, 9) - 1e-4 and
         t not in sk['copper']]
    if c['x3']:
        w += ['%r lies under the X3 housing' % t['text'] for t in ov['texts'] if t['layer'] == S.TOP and S.bgap(S.box_of(t), c['B']['body']) < 0]
    put('silk', f, w, 'ink under 0.254: to copper %d (base %d), to openings %d (base %d)' % (
        len(sk['copper']), len(st['silk']['copper']), len(sk['opening']), len(st['silk']['opening'])))
    # ---------------------------------------------------------------- planes
    A0, A = st['planes'], PL.analyse(res)
    f, w, s = [], [], []
    for l, d in A.items():
        for m, tag in (('raw', ''), ('open', ' with necks under 0.25 mm opened')):
            a, b = d[m]['off'], A0[l][m]['off']
            if len(a) > len(b):
                f.append('%s: %d %s objects off the main pour%s: %s' % (l, len(a), d['net'], tag, a[:6]))
        for mm2, x, y in PL.cut_off(A0[l], d):
            (f if mm2 >= 0.10 else w).append('%s: %.3f mm2 of the pour cut off near (%.2f,%.2f)' % (l, mm2, x, y))
        s.append('%s main %.1f -> %.1f mm2, islands %d -> %d' % (l, A0[l]['raw']['main_mm2'], d['raw']['main_mm2'],
                                                                A0[l]['raw']['components'] - 1, d['raw']['components'] - 1))
    put('planes', f, w, '; '.join(s))
    sp, f, w = PL.spokes(res, A), [], []
    for k, (n, miss) in sp.items():
        n0 = st['spokes'].get(k, (4,))[0]
        if n < n0:
            (f if n < 2 else w).append('%s keeps %d of 4 spokes (base %d): %s' % (k, n, n0, '; '.join(miss)))
    put('relief', f, w, 'thermal spokes of %d through-hole plane pads; fewest %d' % (len(sp), min(n for n, _ in sp.values())))
    rows, tot = PL.voids(res, A, c['add_t'])
    put('voids', [], rows, 'new signal track over voids of its reference plane: %.2f mm in all' % tot)
    nu = sorted(usb_voids(res) - st['usb'])
    put('usb', nu, [], 'new L2 voids beside the USB pair: %d (base %d)' % (len(nu), len(st['usb'])))
    # ---------------------------------------------------------------- scope, style, counts
    bad = [n for n in c['touched'] if n not in ALLOW and not n.startswith(ALLOW_PREFIX)]
    put('nets', ['%s is not on the allow list' % n for n in bad], [], 'touched: %s' % (', '.join(c['touched']) or 'none'))
    marg, OB = set(), [(k, o, G.bbox(k, o)) for k, o in G.objs(res)]
    for k, o in added:
        q, lo = G.bbox(k, o), set(G.layers_of(k, o))
        for k2, o2, b in OB:
            if b[0] > q[2] + AIM or b[2] < q[0] - AIM or b[1] > q[3] + AIM or b[3] < q[1] - AIM or (o2['net'] and o2['net'] == o['net']) or \
               not lo & set(G.layers_of(k2, o2)) or (k == k2 == 'p' and o['ref'] == o2['ref']):
                continue
            g = G.gap(k, o, k2, o2)
            if R.CLEAR - 1e-4 <= g < AIM - 1e-4:                                  # below 0.09 the drc gate speaks
                marg.add('%.4f %s | %s' % (g, G.desc(k, o), G.desc(k2, o2)))
    put('margins', [], sorted(marg), 'new copper under %.2f from foreign copper: %d' % (AIM, len(marg)))
    off = [G.desc('t', t) for t in c['add_t'] if abs(((math.degrees(math.atan2(t['y2'] - t['y1'], t['x2'] - t['x1'])) + 22.5) % 45.0) - 22.5) > 0.05]
    ac = [r for r in G.junctions(res, c['add_t']) if r[0] < 89.9]
    put('octilinear', [], ['off 0/45/90: ' + x for x in off] + ['joint %.1f deg %s' % (r[0], ' '.join(map(str, r[1:]))) for r in ac],
        'new tracks %d, off-45 %d, joints sharper than 90 degrees %d' % (len(c['add_t']), len(off), len(ac)))
    kind = lambda M: collections.Counter(G.vtype(x) or 'other' for x in M['vias'])
    las = lambda M: sum(1 for x in M['vias'] if x['hole'] < 0.16 and len(x['span']) == 2 and x['span'] != ['L3-SIG', 'L4-SIG'])
    k0, k1 = kind(c['base']), kind(res)
    l0, l1 = las(c['base']), las(res)
    dl = collections.defaultdict(float)
    for sgn, M in ((-1, c['base']), (1, res)):
        for t in M['tracks']:
            dl[t['net']] += sgn * G.tlen(t)
    c['counts'] = {'lasers': l1, 'lasers_base': l0, 'vias': dict(k1), 'vias_base': dict(k0), 'tracks': len(res['tracks']),
                   'vias_total': len(res['vias']), 'added_mm': round(sum(G.tlen(t) for t in c['add_t']), 2), 'off45': len(off),
                   'length_change_mm': {n: round(x, 2) for n, x in sorted(dl.items()) if abs(x) > 0.005}}
    put('counts', [], [], 'lasers %d (base %d) -> mark_microvias --expect %d; tracks %d -> %d; vias %d -> %d; new track %.1f mm, off-45 %d' % (
        l1, l0, l1, len(c['base']['tracks']), len(res['tracks']), len(c['base']['vias']), len(res['vias']), c['counts']['added_mm'], len(off)),
        ['vias by type: ' + ', '.join('%s %d -> %d' % (t, k0[t], k1[t]) for t in sorted(set(k0) | set(k1))),
         'length change (mm): ' + (', '.join('%s %+.2f' % q for q in c['counts']['length_change_mm'].items()) or 'none')])


def flat(k):
    return [x for y in k for x in (flat(y) if isinstance(y, (tuple, list)) else [y])]


def saved(c, args, put):
    """swap the judged board for the saved one and prove that it holds the plan (1.5 um)"""
    M, D = load(args[0]), load(args[1])
    want, f = c['res'], []

    def same(u, v):
        return len(u) == len(v) and all(abs(x - y) < 1.5e-3 if isinstance(x, (int, float)) else x == y for x, y in zip(u, v))
    for nm, kf in (('tracks', G.tk), ('vias', G.vk), ('pads', lambda p: (p['x'], p['y'], p['w'], p['h'], p['drill']))):
        a, b = collections.defaultdict(list), collections.defaultdict(list)
        for o in want[nm]:
            a[(o.get('net'), o.get('layer'), o.get('ref'), o.get('pad'))].append(flat(kf(o)))
        for o in M[nm]:
            b[(o.get('net'), o.get('layer'), o.get('ref'), o.get('pad'))].append(flat(kf(o)))
        for g in sorted(set(a) | set(b), key=str):
            left = list(b.get(g, []))
            for o in a.get(g, []):
                hit = next((i for i, x in enumerate(left) if same(o, x)), None)
                if hit is None:
                    f.append('missing on the saved board: %s %s' % (nm, (g, o)))
                else:
                    left.pop(hit)
            f += ['not in the plan: %s %s' % (nm, (g, x)) for x in left]
    cm = {x['ref']: x for x in D['comps']}
    for x in c['comps']['comps']:
        y = cm.get(x['ref'])
        if y is None or y['layer'] != x['layer'] or y['pattern'] != x['pattern'] or abs((y['rot'] - x['rot'] + 180) % 360 - 180) > 0.01:
            f.append('part %s: saved %s, expected %s' % (x['ref'], y and {k: y[k] for k in ('layer', 'rot', 'pattern')},
                                                        {k: x[k] for k in ('layer', 'rot', 'pattern')}))
    put('saved', f, [], 'saved board against the plan: %d differences' % len(f))
    c['res'] = M
    return c


def main():
    av = sys.argv[1:]
    if not av or av[0].startswith('--'):
        print(__doc__)
        return 2
    sv = av[av.index('--saved') + 1:av.index('--saved') + 3] if '--saved' in av else None
    quick = '--quick' in av
    t0 = time.time()
    d = os.path.abspath(av[0]).replace(chr(92), '/')
    out = 'gates_saved' if sv else 'gates'
    for n in ('.txt', '.json'):                                        # a run that dies must not leave an older verdict behind
        if os.path.exists('%s/%s%s' % (d, out, n)):
            os.remove('%s/%s%s' % (d, out, n))
    rep = Report()
    c = compose(d, rep.put)
    if sv:
        c = saved(c, sv, rep.put)
    c = finish(c)
    if not sv:
        dump(c['parts'], d, 'model_parts.json')
        dump(c['res'], d, 'model_placed.json')
        dump(c['comps'], d, 'comps_after.json', indent=0)
        if c['x3']:
            B = c['B']
            BM = load(G.TOOLS + '/body_mech.json')
            BM['X3'] = c['comps']['mech']['X3']
            dump(BM, d, 'body_mech_x3.json', indent=1)
            dump({'areas': B['ko'], 'fills': trimmed(B['ko'], B['pads']), 'body': B['body'], 'body_max': B['body_max'],
                  'body_worst': B['body_worst'], 'note9': B['note9'], 'pads': B['pads']}, d, 'keepouts.json', indent=1)
    st = base_state(c['base'], c['facts'])
    c['power0'] = st['power']
    general(c, st, rep.put, quick)
    GM.run(c, rep.put)
    txt = rep.text('HARNESS %s%s%s' % (os.path.basename(d), ' --quick' if quick else '', ' (saved board)' if sv else ''))
    with open('%s/%s.txt' % (d, out), 'w', newline='\n') as fh:
        fh.write(txt + '\n')
    dump({'verdict': 'FAIL' if rep.failed() else 'PASS', 'failed': rep.failed(), 'quick': quick, 'design': c['des'], 'counts': c['counts'],
          'power': {n: {k: [round(c['power0'][n][k][0], 4), round(v[0], 4)] for k, v in r.items()} for n, r in c['power1'].items()},
          'checks': rep.ck}, d, out + '.json', indent=1, default=str)
    print(txt)
    print('%.1f s' % (time.time() - t0))
    return 1 if rep.failed() else 0


if __name__ == '__main__':
    sys.exit(main())

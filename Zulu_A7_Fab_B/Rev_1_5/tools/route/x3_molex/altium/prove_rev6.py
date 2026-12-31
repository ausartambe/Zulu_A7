"""prove_rev6.py -- proof, without Altium, that the four emitted scripts do exactly the plan.  Read only.

    python -B altium/prove_rev6.py PLANDIR [--out DIR] [--boards DIR] [--quick]

DIR (default Rev_6/tools) holds the FabB6_* files emit_all.py wrote for PLANDIR; PLANDIR must hold the harness results model_placed.json
and keepouts.json (and gates.json, if there) of the same plan.  Sections
  0 model      the simulator and the model of a save against real Altium: three Rev 5 scripts run on a Rev 5 backup must give the
               board Altium saved after the same three scripts
  1 files      the files are what emit_all.py gives now, twice the same; pas_check_r6 finds nothing
  2 text       numbers parsed back out of the .pas text against plan.json, design.json, model_base.json, model_placed.json, pattern.py and the PcbDoc
               (none of them through plan_r6's tables)
  3 run        Place, Copper, Keepout, Conn in the simulator on the board as the ECO leaves it: the stated dialogs, then copper and
               pads equal to the harness's model_placed.json, and compare_rev6 finds exactly the plan (before and after the marking)
  4 refusals   wrong board, wrong order, second run, missing / extra duplicate, wrong net, footprint, body, text ...: every case must
               end in 'Refusing' with nothing changed
  5 misses     Altium not doing what it is told (part lands elsewhere, object lost ...): 'DO NOT SAVE'
  6 faults     the script text altered in one place: text check, pas_check or the simulated run must notice
  7 compare    the final board altered in one place: compare_rev6 must report it
--quick leaves out 4 to 7.  --boards DIR writes the simulated boards eco / unmarked / final .PcbDoc there (test data, never Altium output).
Exit 0 only when every line is PASS.
"""
import argparse
import collections
import math
import os
import re
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import board_r6 as W  # noqa: E402
import compare_rev6 as C  # noqa: E402
import emit_all as E  # noqa: E402
import pas_check_r6 as K  # noqa: E402
import pcbdoc_r6 as D  # noqa: E402
import plan_r6 as R  # noqa: E402
import sim_r6 as V  # noqa: E402

Ctr = collections.Counter
CHAIN = (('FabB6_Place.pas', 'PlaceRev6'), ('FabB6_Copper.pas', 'CopperRev6'), ('FabB6_Keepout.pas', 'KeepoutRev6'), ('FabB6_Conn.pas', 'ConnRev6'))
BS = chr(92)
TARGET = 'C:' + BS + BS.join(['Zulu_A7_Fab_B', 'Rev_1_5', 'Imported zulu_a7.PrjPcb', 'zulu_a7_fab_b.PcbDoc'])
failed = []


def say(ok, what, detail=''):
    print('%s %s%s' % ('PASS' if ok else 'FAIL', what, ': ' + str(detail) if detail else ''))
    if not ok:
        failed.append(what)
    return ok


# ------------------------------------------------------------------------------------------------------------ 0 the model itself
def geometry(a, b):
    """objects of one board without a partner on the other: same kind, part, net, layer, name, sizes, place within 4 units"""
    out = []
    ident = lambda o: (o.kind, o.ref, o.net, o.layer, o.name, o.nums)                  # noqa: E731
    for k in D.STREAM:
        rest = collections.defaultdict(list)
        for o in b.o[k]:
            rest[ident(o)].append(o)
        for o in a.o[k]:
            if o.poly is not None or (k == 'text' and o.ref):
                continue
            c = rest[ident(o)]
            h = next((q for q in c if q.pts == o.pts), None) or next((q for q in c if D.shape_near(o.pts, q.pts, 4)), None)
            if h is None:
                out.append('only in the first: ' + D.show(o))
            else:
                c[:] = [q for q in c if q is not h]
        out += ['only in the second: ' + D.show(o) for v in rest.values() for o in v if o.poly is None and not (k == 'text' and o.ref)]
    return out


def model():
    bk = os.path.join(R.REPO, 'Zulu_A7_Fab_B', 'Rev_1_4', 'backups', 'zulu_a7_fab_b.PcbDoc.')
    a, b = D.Doc(bk + 'pre-ne'), D.Doc(bk + 'pre-microvia-ne')
    w = V.World(V.make_board(a, TARGET.replace('Rev_1_5', 'Rev_1_4'), D.mil))
    msgs = []
    for f, p in (('FabB5N_Remove', 'RemoveRev5NE'), ('FabB5N_Place', 'PlaceRev5NE'), ('FabBCopper_Rev5NE', 'CopperRev5NE')):
        with open(os.path.join(R.TOOLS, f + '.pas')) as h:
            msgs += w.run(h.read(), p)
    s = D.Doc(W.save(a, w.board))
    d = geometry(s, b)
    say([m.split(':')[0].split('.')[0] for m in msgs] == ['RemoveRev5NE OK', 'PlaceRev5NE OK', 'CopperRev5NE OK'] and not d,
        '0 model: Rev 5 scripts in the simulator give the board Altium saved', '%d tracks, %d vias, %d pads, %d objects without a partner %s' % (
            len(s.routed()), len(s.o['via']), len(s.o['pad']), len(d), d[:3] or ''))


# ------------------------------------------------------------------------------------------------------------ 2 the text
def k1(v):
    """mm -> 0.1 um through 4 decimals, as harness.py and plan_r6 round: a plan value with a fifth decimal 5 lands on the same side"""
    return int(math.floor(round(float(v), 4) * 1e4 + 0.5))


def ktrack(t):
    a, b = sorted([(k1(t['x1']), k1(t['y1'])), (k1(t['x2']), k1(t['y2']))])
    return '%s|%s|%d|%d|%d|%d|%d' % (t['net'], SH[t['layer']], k1(t['w']), a[0], a[1], b[0], b[1])


def kvia(v):
    lo, hi = (v['span'][0], v['span'][-1]) if 'span' in v else (v['from'], v['to'])
    return '%s|%d|%d|%d|%d|%s|%s' % (v['net'], k1(v['x']), k1(v['y']), k1(v['hole']), k1(v['size']), SH[lo], SH[hi])


SH = {'Top Layer': 'T', 'L2-GND': '2', 'L3-SIG': '3', 'L4-SIG': '4', 'L5-VCC3V3': '5', 'Bottom Layer': 'B'}
EN = {'eTopLayer': 'Top Layer', 'eMidLayer3': 'L2-GND', 'eMidLayer1': 'L3-SIG', 'eMidLayer2': 'L4-SIG', 'eMidLayer4': 'L5-VCC3V3', 'eBottomLayer': 'Bottom Layer'}
NUM = r'(-?\d+\.\d+)'


class Truth(object):
    """the inputs, read again without plan_r6.Plan"""

    def __init__(self, plandir, doc):
        j = lambda n: R.load_json(os.path.join(plandir, n))           # noqa: E731
        self.des, self.plan, self.placed, self.ko = j('design.json'), j('plan.json'), j('model_placed.json'), j('keepouts.json')
        self.base = R.load_json(os.path.join(R.MX, 'model_base.json'))
        self.doc = doc
        self.have = Ctr(map(D.tkey, doc.routed())), Ctr(map(D.vkey, doc.o['via']))
        p = os.path.join(plandir, 'gates.json')
        self.counts = R.load_json(p)['counts'] if os.path.isfile(p) else None
        self.placed_pads = {(p['ref'], p['pad']): p for p in self.placed['pads']}


def static(files, T):
    """findings in the script text"""
    bad = []

    def same(what, got, want):
        if got != want:
            g, w = (got, want) if not isinstance(got, Ctr) else (sorted((got - want).elements())[:3], sorted((want - got).elements())[:3])
            bad.append('%s: script has %s, inputs say %s' % (what, g, w))
    pl, des = T.plan, T.des
    xf, yc = des['xf'], des['yc']
    # ---- copper
    s = files['FabB6_Copper.pas']
    L = {n: Ctr(re.findall(r"(?m)^    %s\.Add\('([^']*)'\);$" % n, s)) for n in ('RT', 'RX', 'RV', 'RY', 'AT', 'AV')}
    for u, x, lst, f, pool, hv in (('RT', 'RX', 'remove', ktrack, 'tracks', 0), ('RV', 'RY', 'remove_vias', kvia, 'vias', 1)):
        want = Ctr(map(f, pl[lst]))
        same('%s + %s' % (u, x), L[u] + L[x], want)
        if max(list(L[u].values()) or [1]) > 1:
            bad.append('%s lists a key twice: a sorted Delphi list would drop it' % u)
        model_ = Ctr(map(f, T.base[pool]))
        for k, n in want.items():
            if not n == model_[k] == T.have[hv][k]:
                bad.append('%s is %d times in the plan, %d in model_base, %d on the board' % (k, n, model_[k], T.have[hv][k]))
    same('AT', L['AT'], Ctr(map(ktrack, pl['tracks'])))
    same('AV', L['AV'], Ctr(map(kvia, pl['vias'])))
    net, gt, gv = None, Ctr(), Ctr()
    for m in re.finditer(r"N := NetByName\('([^']*)'\);|^        T\(N, (\w+), %s\);$|^        V\(N, %s, (\w+), (\w+)\);$" % (', '.join([NUM] * 5), ', '.join([NUM] * 4)), s[s.index('Procedure AddPart1;'):], re.M):
        g = m.groups()
        if g[0] is not None:
            net = g[0]
        elif g[1]:
            gt[ktrack(dict(zip(('w', 'x1', 'y1', 'x2', 'y2'), g[2:7]), net=net, layer=EN[g[1]]))] += 1
            for v in g[3:7]:                                          # the coordinate Altium gets lies on the key it is checked by
                if D.um(D.units(float(v))) != k1(v):
                    bad.append('coordinate %s does not read back as itself' % v)
        else:
            gv[kvia(dict(zip(('x', 'y', 'size', 'hole'), g[7:11]), net=net, **{'from': EN[g[11]], 'to': EN[g[12]]}))] += 1
    same('T() calls', gt, Ctr(map(ktrack, pl['tracks'])))
    same('V() calls', gv, Ctr(map(kvia, pl['vias'])))
    nets = {t['net'] for t in pl['tracks'] + pl['vias']}
    same('NetWanted', set(re.findall(r"NetWanted\('([^']*)', 'before'\);", s)), nets)
    b, e = (len(T.base['tracks']), len(T.base['vias'])), (len(T.placed['tracks']), len(T.placed['vias']))
    same('copper totals', re.findall(r"TotalsOk\((\d+), (\d+), '(\w+)'\)", s), [('%d' % b[0], '%d' % b[1], 'before'), ('%d' % e[0], '%d' % e[1], 'after')])
    if T.counts:
        same('harness counts', (T.counts['tracks'], T.counts['vias_total']), e)
    # ---- place
    s = files['FabB6_Place.pas']
    moved = sorted(des.get('moves') or {})
    mine = lambda p: p['ref'] == 'X3' or p['ref'] in moved                                # noqa: E731
    pads = lambda kind, src: {(r, n): (w, float(x), float(y)) for k, r, n, w, x, y in re.findall(r"(VPad|PrePad)\('(\w+)', '(\w+)', '([^']*)', %s, %s\);" % (NUM, NUM), src) if k == kind}       # noqa: E731

    def near(what, got, want):
        for k in sorted(set(got) | set(want)):
            if k not in got or k not in want or got[k][0] != want[k][0] or max(abs(got[k][i] - want[k][i]) for i in (1, 2)) > 1.01e-4:
                bad.append('%s %s-%s: script %s, inputs %s' % (what, k[0], k[1], got.get(k), want.get(k)))
    after = {(p['ref'], p['pad']): (p['net'], p['x'], p['y']) for p in T.placed['pads'] if mine(p)}
    near('place VPad', pads('VPad', s), after)
    box = R.P.board(xf, yc)['pads']
    near('pattern', {k: v for k, v in pads('VPad', s).items() if k[0] == 'X3'}, {('X3', n): (R.P.NETS[n], (q[0] + q[2]) / 2, (q[1] + q[3]) / 2) for n, q in box.items()})
    eco = {('X3', n): (R.P.NETS[n], 8.9 - ((q[1] + q[3]) / 2 - 6.525), 12.7 + 6.83 - (q[0] + q[2]) / 2) for n, q in R.P.PADS.items() if n != 'B'}
    eco.update({(p['ref'], p['pad']): (p['net'], p['x'], p['y']) for p in T.base['pads'] if p['ref'] in moved or (p['ref'], p['pad']) in (('R134', '2'), ('C123', '2'))})
    near('place PrePad', pads('PrePad', s), eco)
    pr = {m[0]: m[1:] for m in re.findall(r"PlaceRN\('(\w+)', %s, %s, %s, '(\w+)', %s, %s, '(\w+)', %s, %s\);" % ((NUM,) * 7), s)}
    same('PlaceRN parts', sorted(pr), sorted(['X3'] + moved))
    for r, m in pr.items():
        near('PlaceRN', {(r, m[3]): ('', float(m[4]), float(m[5])), (r, m[6]): ('', float(m[7]), float(m[8]))}, {(r, n): ('',) + after[(r, n)][1:] for n in (m[3], m[6]) if (r, n) in after})
    if 'X3' in pr:
        same('X3 rotation and origin', [round(float(v), 4) for v in pr['X3'][:3]], [270.0, round(xf + 7.025, 4), round(yc, 4)])
    same('labels', Ctr((t, float(a), float(b_), float(c), float(d)) for t, a, b_, c, d in re.findall(r"MoveText\(e\w+, '([^']*)', %s, %s, \d+\.\d, %s, %s\);" % ((NUM,) * 4), s)).total(), len(des.get('silk_moves') or []))
    for m in des.get('silk_moves') or []:
        if not [1 for t, a, b_, c, d in re.findall(r"MoveText\(e\w+, '([^']*)', %s, %s, \d+\.\d, %s, %s\);" % ((NUM,) * 4), s)
                if t == m['text'] and max(abs(float(a) - m['from'][0]), abs(float(b_) - m['from'][1])) < 0.02 and max(abs(float(c) - m['to'][0]), abs(float(d) - m['to'][1])) < 1e-4]:
            bad.append('label %s is not moved as designed' % m)
    for t, n in (("SetPadNet('X3', 'B', G);", 1), ("G := NetByName('GND');", 1), ("P.Net := G;", 1), ('G.AddPCBObject(P);', 1), ("TT.Text := 'REV 2.9';", 1), ("MouthOk('after');", 1),
                 ("TotalsOk(%d, %d, 'before');" % b, 1), ("TotalsOk(%d, %d, 'after');" % b, 1)):
        same('place: ' + t, s.count(t), n)
    # ---- keep-out
    s = files['FabB6_Keepout.pas']
    near('keepout PrePad', pads('PrePad', s), after)
    near('copper PrePad', pads('PrePad', files['FabB6_Copper.pas']), after)
    rows = re.findall(r"If k = (\d+) Then Begin Result := '([\w-]+)'; x0 := %s; y0 := %s; x1 := %s; y1 := %s; End;" % ((NUM,) * 4), s)
    new = [[float(v) for v in r[2:]] for r in rows if r[1].startswith('MOLEX')]
    old = [[float(v) for v in r[2:]] for r in rows if r[1].startswith('3M')]
    same('new fills', [[k1(v) for v in b_] for b_ in new], [[k1(v) for v in b_] for b_ in T.ko['fills']])
    ko = [[k1(D.mm(v)) for p in o.pts for v in p] for o in T.doc.o['fill'] if o.style[0][2] == 2]
    same('old fills', [[k1(v) for v in b_] for b_ in old], ko)
    same('fill numbers', [int(r[0]) for r in rows], list(range(1, len(new) + len(old) + 1)))
    same('loops', sorted(set(re.findall(r'For k := (\d+) To (\d+) Do', s))), sorted({('1', str(len(new))), (str(len(new) + 1), str(len(rows)))}))
    for t in ('F.Layer := eTopLayer;', 'F.IsKeepout := True;', 'F.Rotation := 0;', 'If O.LowLayer = eTopLayer Then'):
        same('keepout: ' + t, s.count(t), 1)
    return bad


# ------------------------------------------------------------------------------------------------------------ 3 the run
def fresh(eco):
    return V.World(V.make_board(eco, TARGET, D.mil))


def run(w, files, n=4):
    """run the first n scripts; dialogs"""
    return [''.join(w.run(files[f], p)) for f, p in CHAIN[:n]]


def chain_ok(msgs):
    return [bool(re.match(r'(PlaceRev6|CopperRev6|KeepoutRev6) OK: |ConnRev6: removed \d+ connection objects; 0 remain', m)) for m in msgs] == [True] * len(msgs)


def harness_equal(doc, T):
    """saved copper and pads against the harness's model_placed.json"""
    t = Ctr(map(D.tkey, doc.routed())), Ctr(map(D.vkey, doc.o['via']))
    h = Ctr(map(ktrack, T.placed['tracks'])), Ctr(map(kvia, T.placed['vias']))
    bad = ['copper %s' % k for i in (0, 1) for k in list(((t[i] - h[i]) + (h[i] - t[i])).elements())]
    pool = collections.defaultdict(list)                              # several pads of a part may share a name (shields): by place too
    for o in doc.o['pad']:
        b = o.raw[4]
        w, h_ = D.mm(D.I4(b, 21)), D.mm(D.I4(b, 25))
        pool[(o.ref, o.name, o.net)].append((D.mm(o.pts[0][0]), D.mm(o.pts[0][1])) + ((h_, w) if o.nums[0] % 180 else (w, h_)))
    for p in T.placed['pads']:
        c = pool[(p['ref'], p['pad'], p['net'])]
        hit = next((q for q in c if max(abs(q[0] - p['x']), abs(q[1] - p['y']), abs(q[2] - p['w']), abs(q[3] - p['h'])) < 1.1e-4), None)
        if hit is None:
            bad.append('pad %s-%s of the harness is not on the board: %s' % (p['ref'], p['pad'], c))
        else:
            c.remove(hit)
    return bad + ['pad %s at %s is not in the harness model' % (k, q) for k, c in pool.items() for q in c]


def outcome(files, pl, eco, T):
    """everything the simulated run has to satisfy: list of faults, and the saved boards"""
    w = fresh(eco)
    for n in ('GND', 'SD-CLK'):
        V.add_conn(w.board, n)                                        # the ratsnest of the ECO: ConnRev6 has to clear it
    try:
        msgs = run(w, files)
    except (V.Halt, V.PascalError, KeyError, TypeError) as e:
        return ['script error: %s: %s' % (type(e).__name__, e)], None, None, None
    if not chain_ok(msgs):
        return ['dialog: ' + m.split(chr(13))[0][:160] for m, ok in zip(msgs, [chain_ok([m]) for m in msgs]) if not ok], None, None, msgs
    raw = D.Doc(W.save(eco, w.board))
    fin = D.Doc(W.mark(raw.S))
    bad = harness_equal(fin, T)
    bad += C.check(pl.B, raw, C.change(pl, 'final', False))[0] + C.check(pl.B, fin, C.change(pl, 'final'))[0]
    return bad, raw, fin, msgs


# ------------------------------------------------------------------------------------------------------------ 4, 5 refusals and misses
def pad(B, ref, n):
    return next(p for p in B.comps[ref].prims if p.kind == 'pad' and p.name == n)


def drop(L, o):
    L[:] = [q for q in L if q is not o]


def dup(B, o):
    q = type(o)()
    q.__dict__.update({k: v for k, v in o.__dict__.items() if k != 'src'})
    B.objs.append(q)


def key_of(o):
    nm = o.net.name if o.net else ''
    if o.kind == 'via':
        return '%s|%d|%d|%d|%d|%s|%s' % (nm, D.um(o.x), D.um(o.y), D.um(o.holesize), D.um(o.size), D.SHORT[o.lowlayer], D.SHORT[o.highlayer])
    a, b = sorted([(D.um(o.x1), D.um(o.y1)), (D.um(o.x2), D.um(o.y2))])
    return '%s|%s|%d|%d|%d|%d|%d' % (nm, D.SHORT[o.layer], D.um(o.width), a[0], a[1], b[0], b[1])


def on(B, kind, keys):
    return [o for o in B.objs if o.kind == kind and (kind == 'via' or o.layer in D.SHORT) and key_of(o) in keys]


def refusals(files, pl, eco):
    """(name, step 0..2 that must refuse, what is done to the board before that step)"""
    u = D.units
    place, copper, keep = 0, 1, 2
    K1 = pl.keys
    x3 = lambda B: B.comps['X3']                                      # noqa: E731
    body = lambda B: next(p for p in x3(B).prims if p.kind == 'body')  # noqa: E731

    def attr(o, **k):
        for a, v in k.items():
            setattr(o, a, v)
    cases = [
        ('scripts focused on the Rev 5 board', n, lambda w: attr(w, focus=TARGET.replace('Rev_1_5', 'Rev_1_4'))) for n in (0, 1, 2, 3)] + [
        ('current board is the Rev 5 board, n', n, lambda w: attr(w.board, filename=TARGET.replace('Rev_1_5', 'Rev_1_4'))) for n in (0, 1, 2, 3)] + [
        ('ECO not done: footprint still the 3M', place, lambda w: attr(x3(w.board), pattern=R.OLD_PATTERN)),
        ('X3 on the Bottom', place, lambda w: attr(x3(w.board), layer=32)),
        ('X3 moved by hand, 0.05 mm', place, lambda w: x3(w.board).s_x(x3(w.board).x + u(0.05))),
        ('X3 turned by hand', place, lambda w: x3(w.board).s_rotation(180)),
        ('X3 without its 3D body', place, lambda w: drop(x3(w.board).prims, body(w.board))),
        ('X3 with a second 3D body', place, lambda w: x3(w.board).prims.append(body(w.board))),
        ('X3 comment visible', place, lambda w: attr(x3(w.board), commenton=True)),
        ('X3 designator visible', place, lambda w: attr(x3(w.board), nameon=True)),
        ('X3 lacks pad A', place, lambda w: drop(x3(w.board).prims, pad(w.board, 'X3', 'A'))),
        ('X3-1 and X3-2 nets swapped', place, lambda w: (attr(pad(w.board, 'X3', '1'), net=w.board.nets['SD-DAT3']), attr(pad(w.board, 'X3', '2'), net=w.board.nets['SD-DAT2']))),
        ('X3-A on GND', place, lambda w: attr(pad(w.board, 'X3', 'A'), net=w.board.nets['GND'])),
        ('X3-B on VCC3V3', place, lambda w: attr(pad(w.board, 'X3', 'B'), net=w.board.nets['VCC3V3'])),
        ('X3-5 without a net', place, lambda w: attr(pad(w.board, 'X3', '5'), net=None)),
        ('REV text already 2.9', place, lambda w: [attr(t, text='REV 2.9') for t in w.board.objs if t.kind == 'text' and t.text == 'REV 2.8']),
        ('REV 2.8 there twice', place, lambda w: [dup(w.board, t) for t in list(w.board.objs) if t.kind == 'text' and t.text == 'REV 2.8']),
        ('one track missing', place, lambda w: w.board.objs.remove(next(o for o in w.board.objs if o.kind == 'track' and o.layer == 1 and o.net))),
        ('one via too many', place, lambda w: dup(w.board, next(o for o in w.board.objs if o.kind == 'via'))),
        ('Copper before Place', copper, None), ('Keepout before Place', keep, None),
        ('Keepout before Copper', keep, 'place'),
        ('a via without a net', copper, lambda w: attr(next(o for o in w.board.objs if o.kind == 'via'), net=None)),
        ('X3-3 off its net after Place', copper, lambda w: attr(pad(w.board, 'X3', '3'), net=None)),
        ('an old 3M fill missing', keep, lambda w: w.board.objs.remove(next(o for o in w.board.objs if o.kind == 'fill' and o.iskeepout))),
        ('an old 3M fill there twice', keep, lambda w: dup(w.board, next(o for o in w.board.objs if o.kind == 'fill' and o.iskeepout))),
        ('an old 3M fill 0.01 mm off', keep, lambda w: attr(next(o for o in w.board.objs if o.kind == 'fill' and o.iskeepout), x1location=u(9.46))),
        ('a keep-out fill in a footprint', keep, lambda w: attr(next(o for c in w.board.comps.values() for o in c.prims if o.kind == 'fill'), iskeepout=True)),
        ('a tenth keep-out fill', keep, lambda w: (dup(w.board, next(o for o in w.board.objs if o.kind == 'fill' and o.iskeepout)), attr(w.board.objs[-1], x1location=u(40.0), x2location=u(41.0)))),
    ]
    b = pl.fills[0]
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2

    def shove(w, layer, x1, y1, x2, y2):
        """move an existing GND track of that layer there: the totals stay right"""
        o = next(o for o in w.board.objs if o.kind == 'track' and o.layer == layer and o.net and o.net.name == 'GND')
        attr(o, x1=u(x1), y1=u(y1), x2=u(x2), y2=u(y2), width=u(0.2))
    cases += [('a Top track under a new fill', keep, lambda w: shove(w, 1, cx, cy, cx + 0.5, cy)),
              ('a Top track 0.07 mm from a new fill', keep, lambda w: shove(w, 1, b[0] - 0.17, cy, b[0] - 0.17, cy + 0.5)),
              ('a Top via under a new fill', keep, lambda w: attr(next(o for o in w.board.objs if o.kind == 'via' and o.lowlayer == 1), x=u(cx), y=u(cy)))]
    if K1['rt']:
        one, two = sorted(k for k, n in K1['rt'].items() if n == 1), sorted(k for k, n in K1['rt'].items() if n > 1)

        def swap(w, k, kind='track'):
            """the object goes 0.001 mm aside: one key is missing, the totals are right"""
            o = on(w.board, kind, {k})[0]
            if kind == 'via':
                o.x += 400
            else:
                o.x1 += 400
        cases.append(('a track to remove lies 0.001 mm aside', copper, lambda w: swap(w, one[0])))
        if two:
            cases.append(('one copy of a duplicate track lies aside', copper, lambda w: swap(w, two[0])))
        stay = next(o for o in pl.B.routed() if D.tkey(o) not in K1['rt'] and D.tkey(o) not in K1['at'])

        def third(w, k):
            """a kept track turns into one more copy of a track to remove"""
            o, q = on(w.board, 'track', {D.tkey(stay)})[0], on(w.board, 'track', {k})[0]
            attr(o, net=q.net, layer=q.layer, width=q.width, x1=q.x1, y1=q.y1, x2=q.x2, y2=q.y2)
        cases.append(('one more copy of a track to remove', copper, lambda w: third(w, (two or one)[0])))
    if K1['rv']:
        cases.append(('a via to remove lies 0.001 mm aside', copper, lambda w: swap(w, sorted(K1['rv'])[0], 'via')))
    if K1['av']:
        v = next((v for v in pl.av if pl.key_v(v) not in K1['rv']), None)

        def already(w):
            o = next(o for o in w.board.objs if o.kind == 'via' and key_of(o) not in K1['rv'] and key_of(o) not in K1['av'])
            attr(o, net=w.board.nets[v['net']], x=u(v['x']), y=u(v['y']), size=u(v['size']), holesize=u(v['hole']), lowlayer=D.CODE[v['from']], highlayer=D.CODE[v['to']])
        if v:
            cases.append(('an added via is on the board already', copper, already))
        n0 = pl.av[0]['net']
        cases.append(('net %s missing' % n0, copper, lambda w: attr(w.board.nets[n0], name='X')))
    for m in pl.moves:
        r, n = m['ref'], sorted(m['from'])[0]
        cases += [('%s moved by hand' % r, place, lambda w, r=r: w.board.comps[r].s_y(w.board.comps[r].y + u(0.01))),
                  ('%s-%s on another net' % (r, n), place, lambda w, r=r, n=n: attr(pad(w.board, r, n), net=None)),
                  ('%s put back after Place' % r, copper, lambda w, r=r, m=m: w.board.comps[r].s_x(u(m['org0'][0] + 0.004 * (abs(m['org0'][0] - m['org1'][0]) < 0.003))))]
    for q in pl.silk_moves[:1]:
        cases.append(('label %s not at its place' % q['text'], place, lambda w: [attr(t, xlocation=t.xlocation + u(0.01)) for t in w.board.objs if t.kind == 'text' and t.text == q['text']]))
    bad, n = [], 0
    for name, step, f in cases + [('Place run twice', place, 'twice'), ('Copper run twice', copper, 'twice'), ('Keepout run twice', keep, 'twice')]:
        if name == 'Copper run twice' and not (K1['rt'] or K1['rv'] or K1['at'] or K1['av']):
            continue
        w = fresh(eco)
        if f == 'place':
            run(w, files, 1)
        elif f is not None:
            m = run(w, files, min(step, 3))
            assert chain_ok(m), (name, m)
            if f == 'twice':
                w.run(files[CHAIN[step][0]], CHAIN[step][1])
            else:
                f(w)
        before = V.snapshot(w.board)
        try:
            m = ''.join(w.run(files[CHAIN[step][0]], CHAIN[step][1]))
        except V.Halt as e:
            m = 'script error: %s' % e
        n += 1
        if not m.startswith('Refusing') or V.snapshot(w.board) != before:
            bad.append('%s (%s): %s' % (name, CHAIN[step][1], m[:200]))
    say(not bad, '4 refusals: %d cases end in Refusing, nothing changed' % n, bad or '')


def misses(files, pl, eco):
    """Altium does not do what the script asks"""
    out = []

    def case(name, step, patch, needs=True):
        if not needs:
            return
        w = fresh(eco)
        m = run(w, files, step)
        assert chain_ok(m), m
        undo = patch(w)
        try:
            msg = ''.join(w.run(files[CHAIN[step][0]], CHAIN[step][1]))
        except V.Halt as e:
            msg = 'script error: %s' % e
        finally:
            undo()
        out.append((name, msg))

    def method(cls, name, new):
        old = getattr(cls, name)
        setattr(cls, name, new(old))
        return lambda: setattr(cls, name, old)
    K1 = pl.keys
    case('X3 lands 0.003 mm off', 0, lambda w: method(V.Comp, 's_x', lambda old: lambda c, v: old(c, v + 1200)))
    case('rotation is ignored', 0, lambda w: method(V.Comp, 's_rotation', lambda old: lambda c, v: None))
    case('the pad keeps no net', 0, lambda w: method(V.Pad, 's_net', lambda old: lambda p, n: None))
    case('the text is not changed', 0, lambda w: text_stuck())
    case('the body stays behind', 0, lambda w: method(V.Comp, 'each', lambda old: lambda c, f: each_without_body(old, c, f)))
    case('AddPCBObject loses an object', 1, lambda w: method(V.Board, 'm_addpcbobject', lambda old: lose(old)), bool(K1['at'] or K1['av']))
    case('RemovePCBObject keeps an object', 1, lambda w: method(V.Board, 'm_removepcbobject', lambda old: lose(old)), bool(K1['rt'] or K1['rv']))
    case('a new via arrives without a net', 1, lambda w: method(V.Board, 'm_addpcbobject', lambda old: no_net(old)), bool(K1['av']))
    case('a new fill is lost', 2, lambda w: method(V.Board, 'm_addpcbobject', lambda old: lose(old)))
    case('a new fill is no keep-out', 2, lambda w: method(V.Board, 'm_addpcbobject', lambda old: lambda b, o: (setattr(o, 'iskeepout', False), old(b, o))[1]))
    case('an old fill stays', 2, lambda w: method(V.Board, 'm_removepcbobject', lambda old: lose(old)))
    bad = ['%s: %s' % (n, m[:160]) for n, m in out if not m.startswith('DO NOT SAVE')]
    say(not bad, '5 misses: %d cases end in DO NOT SAVE' % len(out), bad or '')
    w = fresh(eco)
    run(w, files, 3)
    w.board.opens = lambda: [V.add_conn(w.board, 'SD-CLK')]           # each analysis finds one open connection
    m = ''.join(w.run(files[CHAIN[3][0]], CHAIN[3][1]))
    say('1 remain' in m and 'DO NOT SAVE' in m and 'SD-CLK' in m, '5 misses: an open connection is listed', m.split(chr(13))[0])


def text_stuck():
    V.Text.s_text = lambda t, v: None
    return lambda: delattr(V.Text, 's_text')


def each_without_body(old, c, f):
    b = [p for p in c.prims if p.kind == 'body']
    c.prims = [p for p in c.prims if p.kind != 'body']
    old(c, f)
    c.prims += b


def lose(old):
    n = []

    def f(b, o):
        n.append(1)
        return None if len(n) == 1 else old(b, o)
    return f


def no_net(old):
    n = []

    def f(b, o):
        if o.kind == 'via' and not n:
            n.append(1)
            o.net = None
        return old(b, o)
    return f


# ------------------------------------------------------------------------------------------------------------ 6 faults in the text
def text_faults(files, pl, eco, T):
    def sub(f, a, b, n=1):
        """replace the first n hits of the pattern"""
        def g(F):
            s, k = re.subn(a, b, F[f], count=n, flags=re.M)
            assert k, (f, a)
            return dict(F, **{f: s})
        return g
    P_, C_, K_, N_ = [c[0] for c in CHAIN]
    Q = pl.keys
    F = [
        ('the board path of Rev 5', sub(P_, "'Rev_1_5'", "'Rev_1_4'")),
        ('guard call left out', sub(C_, r"    Brd := GuardBoard\('CopperRev6'\);\n    If Brd = Nil Then Exit;\n", "    Brd := PCBServer.GetCurrentPCBBoard;\n")),
        ('an undeclared name', sub(K_, r'    nold := 0;', '    nolds := 0;')),
        ('an API name no proven script uses', sub(P_, r'    TT\.Text :=', '    TT.RotateBy(0);\n        TT.Text :=')),
        ('a literal backslash', sub(N_, r"S := Chr\(92\);", lambda m: "S := '" + BS + "';")),
        ('a string of 300 characters', sub(N_, "'Next: DRC;", lambda m: "'" + 'x' * 300)),
        ('a comment end inside the header', sub(K_, r'step 3, after', 'step 3 }, after')),
        ('Net.AddPCBObject left out', sub(P_, r'    G\.AddPCBObject\(P\);\n', '')),
        ('X3 turned to 90 instead of 270', sub(P_, r"PlaceRN\('X3', 270\.0", "PlaceRN('X3', 90.0")),
        ('X3 origin 0.1 mm off', sub(P_, r"PlaceRN\('X3', 270\.0, (\d+)\.(\d)", lambda m: "PlaceRN('X3', 270.0, %s.%d" % (m.group(1), (int(m.group(2)) + 1) % 10))),
        ('a measured pad place altered by 0.001', sub(P_, r"VPad\('X3', '4', 'VCC3V3', (\d+\.\d\d)\d", lambda m: "VPad('X3', '4', 'VCC3V3', %s%s" % (m.group(1), '1'))),
        ('a pad check left out', sub(P_, r"    VPad\('X3', 'G2'.*\n", '')),
        ('revision text 2.8 kept', sub(P_, r"TT\.Text := 'REV 2\.9'", "TT.Text := 'REV 2.8'")),
        ('a new fill 0.01 mm too wide', sub(K_, r"'MOLEX-2'; x0 := (\d+\.\d)(\d)", lambda m: "'MOLEX-2'; x0 := %s%d" % (m.group(1), (int(m.group(2)) + 1) % 10))),
        ('a new fill left out', sub(K_, r"    If k = 3 Then Begin.*\n", '')),
        ('an old fill left out of the loop', sub(K_, r'For k := (\d+) To (\d+) Do\n    Begin\n        F := FillAt\(k\);\n        If F = Nil', lambda m: m.group(0).replace('To %s Do' % m.group(2), 'To %d Do' % (int(m.group(2)) - 1)))),
        ('fills on the Bottom', sub(K_, r'F\.Layer := eTopLayer', 'F.Layer := eBottomLayer')),
        ('fills without the keep-out flag', sub(K_, r'            F\.IsKeepout := True;\n', '')),
        ('the final totals wrong by one', sub(C_, r"TotalsOk\((\d+), (\d+), 'after'\)", lambda m: "TotalsOk(%d, %s, 'after')" % (int(m.group(1)) + 1, m.group(2)))),
    ]
    if Q['rt']:
        F += [('a removed track left out', sub(C_, r"    RT\.Add\('.*\n", '')),
              ('a removed track with a width changed by 0.0001', sub(C_, r"RT\.Add\('([^|]*\|\w)\|(\d+)", lambda m: "RT.Add('%s|%d" % (m.group(1), int(m.group(2)) + 1))),
              ('a removal list not loaded', sub(C_, r'    LoadRT1;\n', ''))]
    if len(Q['rt']) < sum(Q['rt'].values()):
        F += [('the further copies of duplicates left out', sub(C_, r"    RX\.Add\('.*\n", '', 0)), ('one copy too many', sub(C_, r"(    RX\.Add\('.*\n)", r'\1\1'))]
    if Q['rv']:
        F.append(('a removed via left out', sub(C_, r"    RV\.Add\('.*\n", '')))
    if Q['at']:
        F += [('an added track left out', sub(C_, r'        T\(N, .*\n', '')), ('an added track there twice', sub(C_, r'(        T\(N, .*\n)', r'\1\1')),
              ('an added track 0.0001 mm off', sub(C_, r'T\(N, (\w+), (\S+), (\d+\.\d{3})(\d)', lambda m: 'T(N, %s, %s, %s%d' % (m.group(1), m.group(2), m.group(3), (int(m.group(4)) + 1) % 10))),
              ('an added track on another layer', sub(C_, r'T\(N, (\w+),', lambda m: 'T(N, %s,' % ('eMidLayer2' if m.group(1) != 'eMidLayer2' else 'eMidLayer1')))]
    if Q['av']:
        F += [('an added via left out', sub(C_, r'        V\(N, .*\n', '')), ('an added via with another span', sub(C_, r'(V\(N, .*, )(\w+), (\w+)\);', lambda m: '%s%s, %s);' % (m.group(1), m.group(2), 'eBottomLayer' if m.group(3) != 'eBottomLayer' else 'eMidLayer3'))),
              ('added copper on another net', sub(C_, r"N := NetByName\('(?!VCC1V8)[^']*'\)", "N := NetByName('VCC1V8')"))]
    for m in pl.moves[:1]:
        F += [('%s not moved' % m['ref'], sub(P_, r"        PlaceRN\('%s'.*\n" % m['ref'], '')), ('%s body check altered' % m['ref'], sub(P_, r"BodyOk\('%s', (\d+\.\d)" % m['ref'], lambda q: q.group(0)[:-1] + str((int(q.group(0)[-1]) + 5) % 10)))]
    if pl.silk_moves:
        F.append(('a label not moved', sub(P_, r'        MoveText\(.*\n', '')))
    by, bad = Ctr(), []
    for name, f in F:
        g = f(files)
        assert g != files, name
        for who, res in (('text', lambda: static(g, T)), ('pas_check', lambda: K.check_all({n: s for n, s in g.items() if n.endswith('.pas')})), ('run', lambda: outcome(g, pl, eco, T)[0])):
            try:
                r = res()
            except (ValueError, KeyError, V.PascalError) as e:
                r = ['%s: %s' % (type(e).__name__, e)]
            if r:
                by[who] += 1
                break
        else:
            bad.append(name)
    say(not bad, '6 faults in the script text: %d of %d noticed' % (len(F) - len(bad), len(F)), 'not noticed: %s' % bad if bad else 'first by ' + ', '.join('%s %d' % q for q in by.items()))


# ------------------------------------------------------------------------------------------------------------ 7 faults on the board
def board_faults(pl, eco, fin):
    """(name, stream changes) -> compare_rev6 must report"""
    S0 = fin.S

    def rec(kind, pick, change, n=1):
        """change(sub-record list) -> new list, or None to delete the record, for the first n objects that pick accepts"""
        def f(S):
            st, out, k = D.STREAM[kind] + '/Data', [], 0
            for (t, s), o in zip(D.records(S[st]), fin.o[kind]):
                if k < n and pick(o):
                    k += 1
                    s = change([*s])
                    if s is None:
                        continue
                out.append((t, s))
            assert k, (kind, 'nothing picked')
            return dict(S, **{st: D.join(out)})
        return f

    def twice(kind, pick):
        def f(S):
            st = D.STREAM[kind] + '/Data'
            r = next(r for r, o in zip(D.records(S[st]), fin.o[kind]) if pick(o))
            return dict(S, **{st: S[st] + D.join([r])})
        return f

    def raw(st, a, b):
        def f(S):
            assert S[st].count(a) >= 1 and len(a) == len(b), (st, a)
            return dict(S, **{st: S[st].replace(a, b, 1)})
        return f
    i4, u2, nx = W.i4, W.u2, {n: i for i, n in enumerate(fin.nets)}
    xy = lambda at, d: lambda s: [W.patch(s[0], (at, i4(D.I4(s[0], at) + d)))] + s[1:]                        # noqa: E731
    far = lambda o: o.ref == '' and o.poly is None and o.layer in D.SHORT and D.mm(o.pts[0][0]) > 30           # noqa: E731
    xp = lambda n: lambda o: o.ref == 'X3' and o.name == n                                                    # noqa: E731
    p4 = lambda *at: lambda s: s[:4] + [W.patch(s[4], *at)] + s[5:]                                           # noqa: E731
    ko = lambda o: o.style[0][2] == 2                                                                        # noqa: E731
    dupk = {k for k, n in Ctr(map(D.tkey, fin.routed())).items() if n > 1}
    cases = [
        ('a far track deleted', rec('track', far, lambda s: None)), ('a far track doubled', twice('track', far)),
        ('a far track end moved 2.5 nm', rec('track', far, xy(13, 1))), ('a far track on another net', rec('track', far, lambda s: [W.patch(s[0], (3, u2((D.H(s[0], 3) + 1) % len(fin.nets))))])),
        ('a track width changed', rec('track', far, xy(29, 100))), ('a via moved 2.5 nm', rec('via', lambda o: D.mm(o.pts[0][0]) > 30, xy(13, 1))),
        ('a via hole changed', rec('via', lambda o: 1, xy(25, 500))), ('a via deleted', rec('via', lambda o: 1, lambda s: None)),
        ('a laser not marked', rec('via', lambda o: o.mark == 1, lambda s: [W.patch(s[0], (D.MARK_AT, b'\0'))])), ('a through via marked', rec('via', lambda o: o.nums[2:] == (1, 32), lambda s: [W.patch(s[0], (D.MARK_AT, b'\1'))])),
        ('X3-5 net lost', rec('pad', xp('5'), p4((3, u2(0xFFFF))))), ('X3-B net lost', rec('pad', xp('B'), p4((3, u2(0xFFFF))))), ('X3-A on GND', rec('pad', xp('A'), p4((3, u2(nx['GND']))))),
        ('X3-1 mask expansion 0.05', rec('pad', xp('1'), p4((90, i4(19685))))), ('X3-G1 paste shrunk', rec('pad', xp('G1'), p4((86, i4(-19685))))),
        ('X3-2 moved 0.001', rec('pad', xp('2'), lambda s: s[:4] + [W.patch(s[4], (13, i4(D.I4(s[4], 13) + 394)))] + s[5:])), ('X3-3 wider', rec('pad', xp('3'), lambda s: s[:4] + [W.patch(s[4], (21, i4(D.I4(s[4], 21) + 394)))] + s[5:])),
        ('X3-4 renamed', rec('pad', xp('4'), lambda s: [b'\x019'] + s[1:])), ('a pad of U1 moved', rec('pad', lambda o: o.ref == 'U1', lambda s: s[:4] + [W.patch(s[4], (13, i4(D.I4(s[4], 13) + 1)))] + s[5:])),
        ('X3 outline line missing', rec('track', lambda o: o.ref == 'X3', lambda s: None)), ('X3 pin-1 dot missing', rec('arc', lambda o: o.ref == 'X3', lambda s: None)),
        ('X3 body missing', rec('body', lambda o: o.ref == 'X3', lambda s: None)), ('X3 body doubled', twice('body', lambda o: o.ref == 'X3')), ('X3 body height changed', lambda S: dict(S, **{'ShapeBasedComponentBodies6/Data': height(S, fin)})),
        ('a keep-out fill missing', rec('fill', ko, lambda s: None)), ('a fill without its keep-out kind', rec('fill', ko, lambda s: [W.patch(s[0], (2, b'\0'))])),
        ('a fill that lets vias through', rec('fill', ko, lambda s: [W.patch(s[0], (46, b'\x1e'))])), ('a fill 0.01 mm off', rec('fill', ko, xy(13, 3937))), ('a paste fill of U2 deleted', rec('fill', lambda o: o.ref == 'U2', lambda s: None)),
        ('a free label moved', rec('text', lambda o: o.ref == '' and o.name != R.REV_NEW and o.name not in [s['text'] for s in pl.silk_moves], xy(13, 1000))), ('a text taller', rec('text', lambda o: o.ref == '', xy(21, 100))),
        ('a designator shown', lambda S: comp(S, fin, 'R108', NAMEON='TRUE')), ('another part turned', lambda S: comp(S, fin, 'U1', ROTATION=' 9.00000000000000E+0001')), ('JP3 footprint changed', lambda S: comp(S, fin, 'JP3', PATTERN='X')),
        ('X3 origin 0.01 mm off', lambda S: comp(S, fin, 'X3', X=W.milstr(D.mil(fin.comp['X3']['X']) + 3937))), ('X3 description of the 3M', lambda S: comp(S, fin, 'X3', SOURCEDESCRIPTION=pl.B.comp['X3']['SOURCEDESCRIPTION'])),
        ('a parameter of another part', lambda S: dict(S, **{'PrimitiveParameters/Data': W.params(S['PrimitiveParameters/Data'], {fin.refs.index('U1'): {'MANF#': 'X'}})})),
        ('X3 MANF# of the 3M', lambda S: dict(S, **{'PrimitiveParameters/Data': W.params(S['PrimitiveParameters/Data'], {fin.refs.index('X3'): {'MANF#': R.OLD_MPN}})})),
        ('a rule value', raw('Rules6/Data', b'ENABLED=TRUE', b'ENABLED=FALS')), ('a net class member', lambda S: dict(S, **{'Classes6/Data': member(S['Classes6/Data'])})),
        ('the layer stack', lambda S: dict(S, **{'Board6/Data': W.pack([re.sub(rb'(LAYER1COPTHICK=)[^|]*', rb'\g<1>9mil', r, count=1) for r in W.unpack(S['Board6/Data'])])})),
        ('the board outline', lambda S: dict(S, **{'Board6/Data': W.pack([re.sub(rb'\|VX1=[^|]*', b'|VX1=1mil', r, count=1) for r in W.unpack(S['Board6/Data'])])})),
        ('a plane polygon', lambda S: dict(S, **{'Polygons6/Data': W.pack([re.sub(rb'\|VX1=[^|]*', b'|VX1=1mil', r, count=1) for r in W.unpack(S['Polygons6/Data'])])})),
        ('an open connection', lambda S: dict(S, **{'Connections6/Data': W.pack([b'\x38\0\0' + u2(nx['GND']) + bytes(40)])})),
        ('a foreign stream', lambda S: dict(S, **{'Dimensions6/Data': b'abc'})),
    ]
    if dupk:
        cases.append(('one copy of a kept duplicate deleted', rec('track', lambda o: o.ref == '' and o.layer in D.SHORT and o.poly is None and D.tkey(o) in dupk, lambda s: None)))
    bad = []
    for name, f in cases:
        S = f(S0)
        assert S != S0, name
        if not C.check(pl.B, D.Doc(S), C.change(pl, 'final'))[0]:
            bad.append(name)
    stages = [('final board judged as eco', fin, 'eco'), ('eco board judged as final', eco, 'final'), ('Rev 5 board judged as eco', pl.B, 'eco')]
    bad += [n for n, d, s in stages if not C.check(pl.B, d, C.change(pl, s))[0]]
    say(not bad, '7 compare: %d of %d altered boards reported' % (len(cases) + len(stages) - len(bad), len(cases) + len(stages)), bad or '')


def height(S, fin):
    out = []
    for (t, s), o in zip(D.records(S['ShapeBasedComponentBodies6/Data']), fin.o['body']):
        b = s[0]
        if o.ref == 'X3':
            assert b.count(b'OVERALLHEIGHT=55.1181mil') == 1
            b = b.replace(b'OVERALLHEIGHT=55.1181mil', b'OVERALLHEIGHT=45.1181mil')
        out.append((t, [b]))
    return D.join(out)


def member(b):
    L = W.unpack(b)
    i = next(i for i, r in enumerate(L) if b'|M0=' in r)
    L[i] = re.sub(rb'\|M0=[^|]*', b'|M0=XX', L[i], count=1)
    return W.pack(L)


def comp(S, doc, ref, **kw):
    c = W.unpack(S['Components6/Data'])
    i = doc.refs.index(ref)
    c[i] = W.setkey(c[i], **kw)
    return dict(S, **{'Components6/Data': W.pack(c)})


# ------------------------------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('plandir')
    ap.add_argument('--out', default=R.TOOLS)
    ap.add_argument('--boards')
    ap.add_argument('--quick', action='store_true')
    a = ap.parse_args()
    try:
        pl = R.Plan(a.plandir)
        T = Truth(a.plandir, pl.B)
        files = {}
        for n in E.make(pl):
            with open(os.path.join(a.out, n), newline='', encoding='utf-8') as f:
                files[n] = f.read()
    except (R.PlanError, OSError, KeyError) as e:
        print('CANNOT PROVE: %s: %s (run harness.py and emit_all.py on the plan first)' % (type(e).__name__, e))
        return 2
    print('plan %s (%s), scripts in %s' % (pl.name, pl.stamp, os.path.basename(os.path.abspath(a.out))))
    model()
    one, two = E.make(pl), E.make(R.Plan(a.plandir))
    say(files == one == two, '1 files: %d files are what emit_all.py gives, twice the same' % len(one), [n for n in one if files[n] != one[n]] or '')
    b = K.check_all({n: s for n, s in files.items() if n.endswith('.pas')})
    say(not b, '1 files: pas_check_r6', b or 'no finding')
    b = static(files, T)
    say(not b, '2 text: numbers of the scripts against the inputs', b[:8] or '%d + %d removals, %d + %d additions, %d pads, %d + 9 fills' % (
        len(T.plan['remove']), len(T.plan['remove_vias']), len(T.plan['tracks']), len(T.plan['vias']), len(pl.x3) + sum(len(m['to']) for m in pl.moves), len(pl.fills)))
    eco = D.Doc(W.eco_streams(pl))
    b, notes, info = C.check(pl.B, eco, C.change(pl, 'eco'))
    say(not b, '3 run: the model of the board after the ECO is what --stage eco expects', b[:5] or '; '.join(notes))
    b, raw, fin, msgs = outcome(files, pl, eco, T)
    say(not b, '3 run: four dialogs as stated, result = model_placed.json, compare_rev6 finds exactly the plan', b[:8] or '')
    for m in msgs or []:
        print('     | ' + m.replace(chr(13) + chr(10), chr(10) + '     | ').rstrip(' |\n'))
    if fin:
        n = sum(o.mark == 1 for o in fin.o['via'])
        say(n == pl.lasers and (not T.counts or T.counts['lasers'] == n), '3 run: lasers to mark (mark_microvias --expect)', n)
    if a.boards and fin:
        os.makedirs(a.boards, exist_ok=True)
        for n, d in (('eco', eco), ('unmarked', raw), ('final', fin)):
            W.write(os.path.join(os.path.abspath(a.boards), n + '.PcbDoc'), d.S)
    if not a.quick and fin:
        refusals(files, pl, eco)
        misses(files, pl, eco)
        text_faults(files, pl, eco, T)
        board_faults(pl, eco, fin)
    print('PROOF %s' % ('PASS' if not failed else 'FAIL: ' + '; '.join(failed)))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())

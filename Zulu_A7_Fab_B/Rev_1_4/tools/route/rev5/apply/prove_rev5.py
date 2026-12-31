"""prove_rev5.py -- prove the six Rev 5 scripts without Altium (read-only on everything; writes prove_rev5.json next to itself).

    python -B tools/route/rev5/apply/prove_rev5.py --pcb COPY.PcbDoc --lib R0201_C0201.PcbLib --x5lib JST.PcbLib [--model result_model.json]

COPY.PcbDoc   a copy of the board the scripts will run on (md5 4ab7ce28)
--lib/--x5lib PcbLib files that hold R0201 / C0201 and JST-SM04B-SRSS-TB (the same file once stemma5_lib.py has run)
--model       the gate's result model (gate_rev5.py D --out ...), compared with base - removed + added and with the simulated board
"""
import argparse
import collections
import contextlib
import copy
import glob
import hashlib
import importlib.util
import io
import json
import os
import re
import struct
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import compare_rev5 as C  # noqa: E402
import emit_rev5 as E  # noqa: E402
import sim_altium as A  # noqa: E402

TOOLS = E.TOOLS
NPM = os.path.abspath(os.path.join(C.REV5, '..', '..', 'Zulu_A7_no_pmod'))
FOCUS = 'C:' + E.BS + 'x' + E.TARGET
RES, BAD = [], []


def say(ok, name, text=''):
    RES.append([bool(ok), name, text])
    if not ok:
        BAD.append(name)
    print('%-5s %s%s' % ('ok' if ok else 'FAIL', name, ': ' + text if text else ''))


def src(n):
    return open(os.path.join(TOOLS, n + '.pas'), newline='', encoding='latin-1').read()


def strip(code):
    code = re.sub(r"'(?:[^'\n]|'')*'", "''", re.sub(r'\{[^}]*\}', ' ', code))
    return re.sub(r'//[^\n]*', ' ', code)


# ------------------------------------------------------------------------------------------------ library reader
def footprint(path, name):
    import olefile
    f = olefile.OleFileIO(path)
    d = f.openstream([name, 'Data']).read()
    f.close()
    i = 4 + struct.unpack('<I', d[:4])[0]
    out = dict(pads=[], arcs=[], bodies=[], kinds=collections.Counter())
    n = {1: 1, 2: 6, 3: 1, 4: 1, 5: 2, 6: 1, 11: 1, 12: 1}
    while i < len(d):
        t = d[i]
        i += 1
        s = []
        for _ in range(n[t]):
            ln = struct.unpack('<I', d[i:i + 4])[0]
            s.append(d[i + 4:i + 4 + ln])
            i += 4 + ln
        out['kinds'][t] += 1
        b = s[0]
        if t == 2:
            b = s[4]
            out['pads'].append((s[0][1:].decode('latin1'), C.I4(b, 13), C.I4(b, 17), C.I4(b, 21), C.I4(b, 25), C.I4(b, 45), b[0], struct.unpack('<d', b[52:60])[0] % 360))
        elif t == 1:
            out['arcs'].append((b[0], C.I4(b, 13), C.I4(b, 17), C.I4(b, 21), C.I4(b, 41)))
        elif t == 12:
            pl = struct.unpack('<I', b[18:22])[0]
            o = 22 + pl
            m = struct.unpack('<I', b[o:o + 4])[0]
            q = (len(b) - o - 4) // max(m, 1)
            if q >= 37 or (len(b) - o - 4) == 37 * (m + 1):
                xy = [(C.I4(b, o + 5 + 37 * k), C.I4(b, o + 9 + 37 * k)) for k in range(m + 1)]
            else:
                xy = [tuple(int(round(v)) for v in struct.unpack('<dd', b[o + 4 + 16 * k:o + 20 + 16 * k])) for k in range(m)]
            h = re.search(r'STANDOFFHEIGHT=([-\d.]+)mil', b[22:o].decode('latin1')), re.search(r'OVERALLHEIGHT=([-\d.]+)mil', b[22:o].decode('latin1'))
            out['bodies'].append((min(p[0] for p in xy), min(p[1] for p in xy), max(p[0] for p in xy), max(p[1] for p in xy),
                                  float(h[1].group(1)) * 0.0254 if h[1] else None, b[0]))
    return out


# ------------------------------------------------------------------------------------------------ mock ECO
def eco(B, FP, drop=True, renet=True, parts=tuple(E.ORDER_NEW), stage='good', x5rot=0):
    """what the main session's ECO is asked to do: 4 parts off board, 5 pads re-netted, 2 nets out, 2 nets in"""
    for n in ('I2C-SDA', 'I2C-SCL'):
        B.nets[n] = A.Net(n)
    net = lambda n: B.nets[n] if n else None  # noqa: E731
    if renet:
        for r, pad, old, new in E.RENET:
            p = next(p for p in B.comps[r].prims if p.kind == 'pad' and p.name == pad)
            assert (p.net.name if p.net else '') == old
            p.net = net(new)
    if drop:
        for n in E.GONE:
            del B.nets[n]
    for k, r in enumerate(parts):
        c = A.Comp()
        c.name, c.pattern, c.layer, c.rotation, c.nameon, c.commenton = A.Rec(text=r), E.NEW[r]['pattern'], 1, 0.0, True, False
        c.x, c.y = int(75 / C.U) + 1000000 * k, int(30 / C.U)
        fp = FP[c.pattern]
        for nm, x, y, w, h, hole, ly, rot in fp['pads']:
            p = A.Pad()
            p.name, p.net, p.layer, p.x, p.y, p.comp = nm, net(E.NEW[r]['nets'][nm]), ly, c.x + x, c.y + y, c
            c.prims.append(p)
        for ly, x, y, rad, w in fp['arcs']:
            a = A.Arc()
            a.layer, a.xcenter, a.ycenter, a.radius, a.linewidth, a.comp = ly, c.x + x, c.y + y, rad, w, c
            c.prims.append(a)
        for x0, y0, x1, y1, h, ly in fp['bodies']:
            b = A.Body()
            b.layer, b.box, b.comp = ly, (c.x + x0, c.y + y0, c.x + x1, c.y + y1), c
            c.prims.append(b)
        if x5rot and r == 'X5':
            c.s_rotation(x5rot)
        B.comps[r] = c


# ------------------------------------------------------------------------------------------------ compare_rev5.py on simulated saves
def saved(R, B, FP, rats=(), members=None):
    """the mock board B in the shape compare_rev5.load() gives, as if Altium had saved it.  rats = net names of the saved ratsnest;
    members = {component class: [designators added by ticked ECO rows]}"""
    O = copy.deepcopy(R)
    rf = C.refs(R)
    nm = lambda n: n.name if n else ''  # noqa: E731
    O['nets'], O['rats'] = list(B.nets), list(rats)
    O['comps'], O['pads'], O['arcs'], O['bodies'] = [], [], [], []
    O['texts'] = [t for t in O['texts'] if t['comp'] is None]
    old = {c['SOURCEDESIGNATOR']: c for c in R['comps']}
    for i, (r, c) in enumerate(B.comps.items()):
        O['comps'].append(dict(old.get(r, {'SOURCEDESIGNATOR': r, 'LOCKED': 'FALSE'}), PATTERN=c.pattern, X='%.4fmil' % (c.x / 1e4), Y='%.4fmil' % (c.y / 1e4),
                               ROTATION=str(c.rotation), LAYER={1: 'TOP', 32: 'BOTTOM'}[c.layer], NAMEON=str(c.nameon).upper(), COMMENTON=str(c.commenton).upper()))
        was = iter([p for p in R['pads'] if p['comp'] is not None and rf[p['comp']] == r])
        for p in c.prims:
            if p.kind == 'pad' and r in old:
                O['pads'].append(dict(next(was), net=nm(p.net), x=p.x, y=p.y, comp=i))
            elif p.kind == 'pad':
                f = next(f for f in FP[c.pattern]['pads'] if f[0] == p.name)
                O['pads'].append(dict(name=p.name, net=nm(p.net), layer=1, comp=i, x=p.x, y=p.y, w=f[3], h=f[4], hole=0, rot=(f[7] + c.rotation) % 360))
            elif p.kind == 'arc':
                O['arcs'].append(dict(net='', layer=p.layer, comp=i, x=p.xcenter, y=p.ycenter, r=p.radius, w=p.linewidth, a1=0, a2=360))
            elif p.kind == 'body':
                O['bodies'].append(dict(comp=i, layer=69, box=p.box, prop=''))
    t, v = A.export(B)
    O['tracks'] = [x for x in R['tracks'] if not (x['layer'] in C.CODE and x['comp'] is None)] + [dict(x, comp=None, poly=False, keepout=False) for x in t]
    O['vias'] = [dict(x, mark=0) for x in v]
    if any(o.kind == 'text' and o.text == 'REV 2.8' for o in B.objs):
        next(x for x in O['texts'] if x['text'] == 'REV 2.7')['text'] = 'REV 2.8'
    for k, add in (members or {}).items():
        c = next(c for c in O['Classes6'] if c['NAME'] == k)
        n = sum(1 for q in c if re.fullmatch(r'M\d+', q))
        c.update({'M%d' % (n + j): r for j, r in enumerate(add)})
    return O


def compared(pcb, board, before, stage):
    """run compare_rev5.main() with the board and the backup given as loaded data -> exit code, text"""
    real, q, buf = C.load, [board, before], io.StringIO()
    C.load = lambda path: q.pop(0)
    try:
        with contextlib.redirect_stdout(buf):
            rc = C.main([pcb, '--stage', stage, '--before', pcb])
    finally:
        C.load = real
    return rc, buf.getvalue()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pcb', required=True)
    ap.add_argument('--lib', required=True)
    ap.add_argument('--x5lib', required=True)
    ap.add_argument('--model')
    a = ap.parse_args()
    B, P = E.inputs()
    X = E.expected(B, P)
    S = {n: src(n) for n, _ in E.SCRIPTS}

    # 1. form of the files ----------------------------------------------------------------------------------
    proven = [f for f in glob.glob(os.path.join(TOOLS, 'FabB*.pas')) + glob.glob(os.path.join(C.REV5, '..', 'Rev_1_2', 'tools', 'FabB3_*.pas')) +
              glob.glob(os.path.join(NPM, 'Rev_*', 'tools', '*.pas')) if not re.search(r'FabB5_|_Rev5', os.path.basename(f))]
    corp = {f: strip(open(f, encoding='latin-1').read()) for f in proven}
    mem = {m.lower() for s in corp.values() for m in re.findall(r'\.\s*([A-Za-z_]\w*)', s)}
    idn = {m.lower() for s in corp.values() for m in re.findall(r'[A-Za-z_]\w*', s)}
    run = [f for f in proven if re.search(r'FabB4_|Rev4', os.path.basename(f))]
    mem4 = {m.lower() for f in run for m in re.findall(r'\.\s*([A-Za-z_]\w*)', corp[f])}
    idn4 = {m.lower() for f in run for m in re.findall(r'[A-Za-z_]\w*', corp[f])}
    longest = max(len(ln.rstrip('\r')) for f in proven for ln in open(f, newline='', encoding='latin-1').read().split('\n'))
    new_names, not4 = set(), {}
    builtin = set(A.World(A.Board(FOCUS)).builtins())
    for n, proc in E.SCRIPTS:
        s = S[n]
        prj = open(os.path.join(TOOLS, n + '.PrjScr'), newline='').read()
        ref = open(os.path.join(TOOLS, 'FabB4_J1Check.PrjScr'), newline='').read()
        say(s.isascii() and '\r' not in s and s.endswith('End;\n') and '\t' not in s and prj == ref.replace('FabB4_J1Check', n), n + ' form',
            'ASCII, LF, no tabs; .PrjScr as FabB4_J1Check.PrjScr; longest line %d (proven files up to %d)' % (max(map(len, s.split('\n'))), longest))
        assert max(map(len, s.split('\n'))) <= longest
        q = A.Parser(s, builtin)
        q.unit()                                                         # parses completely: Begin/End, ';' before Else, undeclared names
        st = strip(s)
        nb, ne = len(re.findall(r'\b(?:Begin|Try)\b', st, re.I)), len(re.findall(r'\bEnd\b', st, re.I))
        say(nb == ne and proc.lower() in q.f, n + ' parses', '%d Begin/Try = %d End; procedure %s; every name declared or an API name' % (nb, ne, proc))
        own = set(q.f) | set(q.g) | {w.lower() for m in re.finditer(r'\bVar\b(.*?)\bBegin\b', st, re.S | re.I) for w in re.findall(r'\w+(?=\s*[,:])', m.group(1))}
        m = {x.lower() for x in re.findall(r'\.\s*([A-Za-z_]\w*)', st)}
        i = {x for x in q.ids if x in builtin} | {x.lower() for x in re.findall(r':\s*(IPCB_\w+|T[A-Z]\w+|IDocument)\b', st)}
        new_names |= {'.' + x for x in m - mem} | (i - idn - own)
        not4[n] = sorted({'.' + x for x in m - mem4} | (i - idn4 - own))
    say(not new_names, 'names', 'no API name that is not in %d earlier .pas files; not used by the Rev 4 scripts themselves: %s' % (
        len(proven), {k: v for k, v in not4.items() if v}) if not new_names else 'NEW: %s' % sorted(new_names))
    g = [re.search(r"S \+ 'Zulu_A7_Fab_B' \+ S \+ 'Rev_5' \+ S \+ 'Imported zulu_a7\.PrjPcb' \+ S \+ 'zulu_a7_fab_b\.PcbDoc'", s) is not None for s in S.values()]
    say(all(g) and not [n for n, s in S.items() if 'Rev_1_3' in strip(s) or "'Rev_1_3'" in s], 'document guard', 'all six refuse any board but ...%s' % E.TARGET)

    # 2. tables against plan.json ---------------------------------------------------------------------------
    cnt = collections.Counter
    want = dict(RT=cnt(map(C.mtkey, P['remove'])), RV=cnt(map(C.mvkey, P['remove_vias'])), AT=cnt(map(C.mtkey, P['tracks'])), AV=cnt(map(C.mvkey, P['vias'])))
    for n, ls in (('FabB5_Remove', 'RT RV'), ('FabBCopper_Rev5D', 'AT AV RT RV'), ('FabB5_Check', 'AT AV RT RV')):
        got = {k: cnt(re.findall(r"^    %s\.Add\('([^']*)'\);$" % k, S[n], re.M)) for k in ls.split()}
        say(all(got[k] == want[k] for k in got), n + ' tables', ', '.join('%s %d' % (k, sum(v.values())) for k, v in got.items()) + ' = plan.json, as multisets')
    inv = {'eTopLayer': 'T', 'eMidLayer3': '2', 'eMidLayer1': '3', 'eMidLayer2': '4', 'eMidLayer4': '5', 'eBottomLayer': 'B'}
    gt, gv, net = cnt(), cnt(), None
    for ln in S['FabBCopper_Rev5D'].split('\n'):
        m = re.match(r"    N := NetByName\('(.*)'\);", ln)
        net = m.group(1) if m else net
        m = re.match(r'        T\(N, (\w+), (.*)\);', ln)
        if m:
            w, x1, y1, x2, y2 = (C.umm(float(v)) for v in m.group(2).split(', '))
            (x1, y1), (x2, y2) = sorted([(x1, y1), (x2, y2)])
            gt['|'.join(map(str, (net, inv[m.group(1)], w, x1, y1, x2, y2)))] += 1
        m = re.match(r'        V\(N, (.*), (\w+), (\w+)\);', ln)
        if m:
            x, y, sz, h = (C.umm(float(v)) for v in m.group(1).split(', '))
            gv['|'.join(map(str, (net, x, y, h, sz, inv[m.group(2)], inv[m.group(3)])))] += 1
    say(gt == want['AT'] and gv == want['AV'], 'FabBCopper_Rev5D T() / V() calls', '%d + %d = plan.json' % (sum(gt.values()), sum(gv.values())))
    cls = cnt('%s-%s %s/%s' % tuple(k.split('|')[q] for q in (5, 6, 4, 3)) for k in gv.elements())
    legal = {'T-2 3000/1500', '2-3 3000/1500', '4-5 3000/1500', '5-B 3000/1500', '3-4 2700/1500', 'T-B 3500/2000'}
    say(set(cls) <= legal, 'added via classes', str(dict(cls)))

    # 3. against the board file -----------------------------------------------------------------------------
    R = C.load(a.pcb)
    md = hashlib.md5(open(a.pcb, 'rb').read()).hexdigest()
    bt, bv = cnt(map(C.tkey, C.routed(R))), cnt(map(C.vkey, R['vias']))
    one = [k for k in want['RT'] if bt[k] != 1] + [k for k in want['RV'] if bv[k] != 1]
    hit = [k for k in want['AT'] if bt[k]] + [k for k in want['AV'] if bv[k]]
    say(md.startswith('4ab7ce28') and not one and not hit, 'keys on the PcbDoc', 'md5 %s; 243 + 58 removal keys select exactly one object each; none of the 132 + 29 added keys exists' % md[:8])
    ft, fv = bt - want['RT'] + want['AT'], bv - want['RV'] + want['AV']
    say((sum(ft.values()), sum(fv.values())) == (5614, 2026), 'PcbDoc - removed + added', '%d tracks, %d vias' % (sum(ft.values()), sum(fv.values())))
    left = {n: sum(1 for k in (bt - want['RT'] + (bv - want['RV'])) if k.split('|')[0] == n) for n in ('FT-PWREN#', 'UART_FT_DTR#', 'LED2')}
    say(not any(left.values()), 'old nets after FabB5_Remove', 'objects left: %s' % left)
    M = None
    if a.model:
        M = json.load(open(a.model))
        say(cnt(map(C.mtkey, M['tracks'])) == ft and cnt(map(C.mvkey, M['vias'])) == fv, "gate's result model", 'copper identical, as multisets of keys')
        mp = {}
        for p in M['pads']:
            mp.setdefault('%s-%s' % (p['ref'], p['pad']), p)
        d = [k for k, q in X['new'].items() if k not in mp or mp[k]['net'] != q['net'] or any(abs(mp[k][v] - q[v]) > 0.0002 for v in ('x', 'y', 'w', 'h', 'drill'))]
        rest = [k for k, q in ((('%s-%s' % (p['ref'], p['pad'])), p) for p in B['pads']) if k not in X['new'] and not any(
            p['net'] == q['net'] and abs(p['x'] - q['x']) < 2e-4 and abs(p['y'] - q['y']) < 2e-4 for p in M['pads'] if p['ref'] == q['ref'] and p['pad'] == q['pad'])]
        say(not d and not rest and len(M['pads']) == 914, 'expected pads = gate placement', '%d pads of the six parts and the five re-netted pads; the other pads as base%s' % (len(X['new']), (d + rest)[:5] or ''))

    # 4. library footprints ---------------------------------------------------------------------------------
    FP = {'R0201': footprint(a.lib, 'R0201'), 'C0201': footprint(a.lib, 'C0201'), 'JST-SM04B-SRSS-TB': footprint(a.x5lib, 'JST-SM04B-SRSS-TB')}
    for n, f in FP.items():
        pads = {}
        for nm, x, y, w, h, hole, ly, rot in f['pads']:
            if round(rot) % 180 == 90:
                w, h = h, w
            pads[nm] = tuple(round(v * C.U, 4) for v in (x, y, w, h))
        ok = set(pads) == set(E.LIB[n]) and all(abs(p - q) < 0.0006 for k in pads for p, q in zip(pads[k], E.LIB[n][k])) and all(q[5] == 0 and q[6] == 1 for q in f['pads'])
        bd = f['bodies']
        bok = len(bd) == 1 and all(abs((v * C.U if j < 4 else v) - E.BODY[n][j]) < 0.002 for j, v in enumerate(bd[0][:5]))
        say(ok and bok, 'library ' + n, '%d SMD Top pads as planned; one 3D body %s, height %.2f mm' % (len(pads), [round(v * C.U, 3) for v in bd[0][:4]], bd[0][4]))
    arc = [z for z in FP['JST-SM04B-SRSS-TB']['arcs'] if z[0] == 33]
    say(len(arc) == 1 and all(abs(v * C.U - w) < 0.001 for v, w in zip(arc[0][1:], E.X5_DOT)), 'library X5 dot', 'one Top Overlay arc at %s' % [round(v * C.U, 4) for v in arc[0][1:]])

    # 5. simulation -----------------------------------------------------------------------------------------
    fresh = lambda path=FOCUS: A.World(A.make_board(R, path))  # noqa: E731
    W = fresh(FOCUS.replace('Rev_1_4', 'Rev_1_3'))
    m = W.run(src('FabB4_J1Check'), 'CheckRev4J1')
    say(m[0].startswith('CheckRev4J1 PASS') and '5 vertices, x 0.000 68.580 68.580 0.000 0.000' in m[0], 'simulator calibration',
        'FabB4_J1Check on the mock of this PcbDoc: PASS, as in Altium on 2026-12-11')
    W = fresh()
    logs = {}

    def step(n, proc, w, start):
        try:
            t = w.run(S[n], proc)
        except (A.Halt, AssertionError, AttributeError, TypeError) as e:
            t = ['HALT %s: %s' % (type(e).__name__, e)]
        logs['%s%s' % (proc, '' if w is W else ' (negative)')] = t
        return len(t) == 1 and t[0].startswith(start), t[0] if t else '(no dialog)'
    new4 = list(E.ORDER_NEW)
    cls0 = {'Outside Board Components': new4}                           # Altium's own class; the new parts arrive beside the board
    cls2 = dict(cls0, zulu_a7_2=new4)                                   # ... and the four ticked Add Component Class Members rows
    opened = sorted({k.split('|')[0] for k in list(want['RT']) + list(want['RV'])})

    def cmp5(name, stage, good, inside, **k):
        rc, t = compared(a.pcb, saved(R, W.board, FP, **k), R, stage)
        ln = [x for x in t.split('\n') if x]
        say(rc == (0 if good else 1) and ln[-1].startswith('MATCH' if good else 'MISMATCH') and inside in t, 'compare_rev5 --stage %s: %s' % (stage, name),
            ln[-1] + ' | ' + next((x for x in ln if inside in x), 'NOT FOUND: ' + inside)[:230])
    cmp5('base board', 'base', True, 'tracks 5725')
    cmp5('a rat on the complete board', 'base', False, 'FAIL: 1 connection objects', rats=['BTN'])
    say(*_s('sim RemoveRev5D', step('FabB5_Remove', 'RemoveRev5D', W, 'RemoveRev5D OK')))
    cmp5('with the saved ratsnest', 'removed', True, 'note: %d connection objects' % len(opened), rats=opened)
    eco(W.board, FP)
    gone = [n for n in opened if n not in E.GONE] + ['I2C-SDA', 'I2C-SCL', 'GND', 'VCC3V3']
    cmp5('no ratsnest', 'eco', True, 'tracks 5482', members=cls0)
    cmp5('with the saved ratsnest, class rows ticked', 'eco', True, 'note: %d connection objects' % len(gone), rats=gone, members=cls2)
    cmp5('an old part added to its sheet class', 'eco', False, 'FAIL: class', rats=gone, members=dict(cls2, zulu_a7_4=['U7']))
    say(*_s('sim PlaceRev5D after the mock ECO', step('FabB5_Place', 'PlaceRev5D', W, 'PlaceRev5D OK')))
    say(*_s('sim CopperRev5D', step('FabBCopper_Rev5D', 'CopperRev5D', W, 'CopperRev5D OK')))
    say(*_s('sim TitleRev5', step('FabB5_Title', 'TitleRev5', W, 'TitleRev5 OK')))
    say(*_s('sim RebuildConnRev5', step('FabB5_Conn', 'RebuildConnRev5', W, 'RebuildConn: removed 0 connection objects; 0 remain')))
    snap = A.snapshot(W.board)
    say(*_s('sim CheckRev5D', step('FabB5_Check', 'CheckRev5D', W, 'CheckRev5D PASS')))
    say(A.snapshot(W.board) == snap, 'CheckRev5D is read-only')
    end = dict(zulu_a7_2=new4)
    cmp5('complete board', 'final', True, 'tracks 5614', members=end)
    cmp5('one rat left', 'final', False, 'FAIL: 1 connection objects', members=end, rats=['I2C-SDA'])
    t, v = A.export(W.board)
    say(cnt(map(C.tkey, t)) == ft and cnt(map(C.vkey, v)) == fv, 'simulated board = PcbDoc - removed + added', '%d tracks, %d vias' % (len(t), len(v)))
    if M:
        sp = cnt((c, p.name, p.net.name if p.net else '', round(p.x * C.U, 3) + 0.0, round(p.y * C.U, 3) + 0.0) for c, o in W.board.comps.items() for p in o.prims if p.kind == 'pad')
        gp = [(p['ref'], p['pad'], p['net'], p['x'], p['y']) for p in M['pads']]
        lst = list(sp.elements())
        miss = [q for q in gp if not any(z[:3] == q[:3] and abs(z[3] - q[3]) < 0.0012 and abs(z[4] - q[4]) < 0.0012 for z in lst)]
        say(len(lst) == len(gp) and not miss, "simulated pads = gate's result model", '%d pads, name, net, place%s' % (len(lst), miss[:3] or ''))
    dots = [(c, round(p.xcenter * C.U, 3), round(p.ycenter * C.U, 3)) for c in ('J1', 'X5') for p in W.board.comps[c].prims if p.kind == 'arc' and p.layer == 33]
    say(dots == [('J1', 62.13, 21.59), ('X5', 62.105, 2.45)], 'simulated dots', str(dots))

    # 6. negative cases: each must refuse (or say DO NOT SAVE / FAIL) ----------------------------------------
    def neg(name, prep, n, proc, start, inside, unchanged=True):
        w = fresh()
        prep(w)
        s0 = A.snapshot(w.board)
        ok, t = step(n, proc, w, start)
        say(ok and inside in t and (not unchanged or A.snapshot(w.board) == s0), 'refuses: ' + name, t.split('\r\n')[0][:110] + ' | ' + next((x for x in t.split('\r\n') if inside in x), '')[:150])
    quiet = lambda w, *ls: [w.run(S[n], p) for n, p in ls]  # noqa: E731
    RM, PL, CU, TI = E.SCRIPTS[0], E.SCRIPTS[1], E.SCRIPTS[2], E.SCRIPTS[3]

    def ready(w, **k):
        quiet(w, RM)
        eco(w.board, FP, **k)
    neg('wrong board in front', lambda w: setattr(w, 'focus', FOCUS.replace('Rev_1_4', 'Rev_1_3')), *RM, 'Refusing (RemoveRev5D): the focused document', 'Rev_1_3')
    neg('Remove twice', lambda w: quiet(w, RM), *RM, 'Refusing (RemoveRev5D)', 'found 0 of 243')
    neg('Remove after the ECO', lambda w: eco(w.board, FP), *RM, 'Refusing (RemoveRev5D)', 'X5 is already on the board')

    def dup(w):
        o = next(o for o in w.board.objs if o.kind == 'track' and C.tkey(dict(net=o.net.name, layer=o.layer, w=o.width, x1=o.x1, y1=o.y1, x2=o.x2, y2=o.y2)) in want['RT']
                 if o.layer in C.CODE)
        n = A.Track()
        n.__dict__.update(o.__dict__)
        z = next(q for q in w.board.objs if q.kind == 'track' and q is not o and q.layer in C.CODE and C.tkey(dict(
            net=q.net.name, layer=q.layer, w=q.width, x1=q.x1, y1=q.y1, x2=q.x2, y2=q.y2)) in want['RT'])
        w.board.objs.remove(z)
        w.board.objs.append(n)
    neg('one removal key twice, another missing (totals right)', dup, *RM, 'Refusing (RemoveRev5D)', 'found more than once')
    neg('Place without the ECO', lambda w: quiet(w, RM), *PL, 'Refusing (PlaceRev5D)', 'X5 is not on the board')
    neg('Place without Remove', lambda w: eco(w.board, FP), *PL, 'Refusing (PlaceRev5D)', '5725 routed tracks')
    neg('ECO without Remove Nets', lambda w: ready(w, drop=False), *PL, 'Refusing (PlaceRev5D)', 'FT-PWREN# is still on the board')
    neg('ECO without the pin changes', lambda w: ready(w, renet=False, drop=False), *PL, 'Refusing (PlaceRev5D)', 'U1-P19 net is "FT-PWREN#"')
    neg('ECO without C169', lambda w: ready(w, parts=('X5', 'R137', 'R138')), *PL, 'Refusing (PlaceRev5D)', 'C169 is not on the board')

    def padnet(w):
        ready(w)
        next(p for p in w.board.comps['X5'].prims if p.kind == 'pad' and p.name == 'MP2').net = None
    neg('X5 tab without a net', padnet, *PL, 'Refusing (PlaceRev5D)', 'X5-MP2 net is ""')
    neg('Place twice', lambda w: (ready(w), quiet(w, PL)), *PL, 'PlaceRev5D: X5 is already at', 'nothing changed')
    neg('Copper before Place', ready, *CU, 'Refusing (CopperRev5D)', 'run FabB5_Place')
    neg('Copper twice', lambda w: (ready(w), quiet(w, PL, CU)), *CU, 'Refusing (CopperRev5D)', 'already on the board')
    neg('Title twice', lambda w: quiet(w, TI), *TI, 'Refusing (TitleRev5)', 'REV 2.7')

    def part(w):
        ready(w)
        quiet(w, PL, CU, TI)
        w.board.objs.remove(next(o for o in w.board.objs if o.kind == 'via' and o.net.name == 'I2C-SCL'))
    neg('one added via lost before the check', part, *E.SCRIPTS[5], 'CheckRev5D FAIL', 'added via I2C-SCL')

    def nobody(w):
        ready(w)
        c = w.board.comps['R137']
        c.prims = [p for p in c.prims if p.kind != 'body']
    neg('a new part came without its 3D body', nobody, *PL, 'DO NOT SAVE (PlaceRev5D)', 'R137 has 0 3D bodies', unchanged=False)
    W2 = fresh()
    ready(W2, x5rot=90)
    ok, t = step(*PL, W2, 'PlaceRev5D OK')
    say(ok, 'sim PlaceRev5D with X5 delivered at rotation 90', t[:80])
    bad = [k for k, v in logs.items() if any(x.startswith('HALT') for x in v)]
    say(not bad, 'no halt in any simulated run', str(bad or ''))
    json.dump(dict(result='PASS' if not BAD else 'FAIL', checks=RES, scripts={n + x: E.md5(os.path.join(TOOLS, n + x)) for n, _ in E.SCRIPTS for x in ('.pas', '.PrjScr')},
                   dialogs={k: v for k, v in logs.items() if 'negative' not in k}), open(os.path.join(HERE, 'prove_rev5.json'), 'w', newline='\n'), indent=1)
    print('PROVE %s: %d checks, %d failed' % ('FAIL' if BAD else 'PASS', len(RES), len(BAD)))
    return 1 if BAD else 0


def _s(name, r):
    return r[0], name, r[1].replace('\r\n', ' / ')[:700]


if __name__ == '__main__':
    sys.exit(main())

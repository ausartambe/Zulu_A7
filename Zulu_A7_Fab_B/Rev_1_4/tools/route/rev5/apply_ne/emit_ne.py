"""emit_ne.py -- Fab B Rev 5, north-east plan (2026-12-16): ne/final2/delta_vs_live.json -> the five Altium scripts of the apply step.

    python -B tools/route/rev5/apply_ne/emit_ne.py [--force]

Start: the board with plan D + the TCK fix (md5 a904386f, kept as backups/zulu_a7_fab_b.PcbDoc.pre-ne).
Writes tools/FabB5N_Remove, FabB5N_Place, FabBCopper_Rev5NE, FabB5N_Conn, FabB5N_Check (.pas + .PrjScr) and expected_ne.json.
Read-only on the board.  The Pascal routines are those of ../apply/emit_rev5.py, which ran on this board on 2026-12-16.
Removal keys are the keys of the native records the delta names.  Pads, dots and 3D bodies of the eight parts are the live ones,
turned and shifted here; prove_ne.py compares them with the gate's result model, which was built by other code.
"""
import collections
import json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'apply'))
import compare_rev5 as C  # noqa: E402
import emit_rev5 as R  # noqa: E402

TOOLS, REV5 = R.TOOLS, C.REV5
BASE = os.path.join(REV5, 'backups', 'zulu_a7_fab_b.PcbDoc.pre-ne')
DELTA = os.path.join(REV5, 'tools', 'route', 'rev5', 'ne', 'final2', 'delta_vs_live.json')
PINS = {BASE: 'a904386f8842373e7c1d4ea9118fc25d', DELTA: '259bc1a8'}
SCRIPTS = [('FabB5N_Remove', 'RemoveRev5NE'), ('FabB5N_Place', 'PlaceRev5NE'), ('FabBCopper_Rev5NE', 'CopperRev5NE'),
           ('FabB5N_Conn', 'RebuildConnRev5NE'), ('FabB5N_Check', 'CheckRev5NE')]
ORDER = ['X5', 'R137', 'R138', 'C169', 'J1', 'R26', 'R29', 'R33']
ANCHOR = {'X5': ('1', 'MP2'), 'J1': ('1', '12')}
NR, NRV, NA, NAV = 153, 42, 128, 23
f4 = R.f4
WHERE = 'tools/route/rev5/apply_ne/emit_ne.py'


def spin(x, y, k):
    return [(x, y), (-y, x), (-x, -y), (y, -x)][k % 4]


def expected():
    for p, want in PINS.items():
        assert R.md5(p).startswith(want), (p, R.md5(p))
    B, D = C.load(BASE), json.load(open(DELTA))
    assert D['ok'] and not D['pad_net_changes'] and not B['rats']
    rf = C.refs(B)
    mv = D['part_moves']
    assert sorted(mv) == sorted(ORDER)
    live = collections.Counter(map(C.tkey, C.routed(B))), collections.Counter(map(C.vkey, B['vias']))

    # removals: the native record each entry names (2 um), and its exact key
    def native(e, pool, near):
        hit = [o for o in pool if o['net'] == e['net'] and near(o)]
        assert len(hit) == 1, (e, len(hit))
        return hit[0]
    U, um = C.U, 0.002
    tr, K = C.routed(B), {}

    def tnear(e):
        a = (e['x1'], e['y1'], e['x2'], e['y2'])
        return lambda o: C.CODE[o['layer']] == C.CNAME[e['layer']] and abs(o['w'] * U - e['w']) < um and any(
            max(abs(o[k] * U - v) for k, v in zip(q, a)) < um for q in (('x1', 'y1', 'x2', 'y2'), ('x2', 'y2', 'x1', 'y1')))

    def vnear(e):
        s = {C.CNAME[e['from']], C.CNAME[e['to']]}
        return lambda o: {C.CODE[o['lo']], C.CODE[o['hi']]} == s and max(abs(o['x'] * U - e['x']), abs(o['y'] * U - e['y']), abs(
            o['size'] * U - e['size']), abs(o['hole'] * U - e['hole'])) < um
    K['rt'] = [C.tkey(native(e, tr, tnear(e))) for e in D['remove']]
    K['rv'] = [C.vkey(native(e, B['vias'], vnear(e))) for e in D['remove_vias']]
    K['at'], K['av'] = [C.mtkey(t) for t in D['tracks']], [C.mvkey(v) for v in D['vias']]
    assert [len(K[k]) for k in ('rt', 'rv', 'at', 'av')] == [NR, NRV, NA, NAV]
    for k, c in (('rt', live[0]), ('rv', live[1])):
        assert len(set(K[k])) == len(K[k]) and all(c[x] == 1 for x in K[k]), 'removal key not exactly once on the board'
    for k, c, rem in (('at', live[0], 'rt'), ('av', live[1], 'rv')):
        assert len(set(K[k])) == len(K[k]) and not [x for x in K[k] if c[x]] and not set(K[k]) & set(K[rem])

    # the eight parts: pads, dots, bodies turned and shifted with their component
    E = dict(old={}, new={}, parts={}, dots={}, dots_old={}, bodies={}, keys=K)
    for r in ORDER:
        i = rf.index(r)
        c = B['comps'][i]
        m = mv[r]
        x0, y0, r0 = C.mil(c['X']) * U, C.mil(c['Y']) * U, float(c['ROTATION']) % 360
        assert abs(x0 - m['from'][0]) < um and abs(y0 - m['from'][1]) < um and abs(r0 - m['from'][2]) < 0.01 and c['LAYER'] == m['layer']
        assert c['NAMEON'] == c['COMMENTON'] == 'FALSE'
        k = int(round((m['to'][2] - r0) / 90))
        assert abs(m['to'][2] - r0 - 90 * k) < 0.01

        def go(x, y):
            a, b = spin(x - x0, y - y0, k)
            return m['to'][0] + a, m['to'][1] + b
        E['parts'][r] = dict(pattern=c['PATTERN'], layer=c['LAYER'], old=[round(x0, 4), round(y0, 4), r0], x=m['to'][0], y=m['to'][1], rot=float(m['to'][2]))
        for p in (p for p in B['pads'] if p['comp'] == i):
            x, y = p['x'] * U, p['y'] * U
            q = '%s-%s' % (r, p['name'])
            assert q not in E['old']
            E['old'][q] = dict(net=p['net'], x=round(x, 4), y=round(y, 4))
            a, b = go(x, y)
            E['new'][q] = dict(net=p['net'], x=round(a, 4), y=round(b, 4))
        for z in (z for z in B['arcs'] if z['comp'] == i and z['layer'] == 33):
            assert r not in E['dots']
            E['dots_old'][r] = [round(z['x'] * U, 4), round(z['y'] * U, 4)]
            E['dots'][r] = [round(v, 4) for v in go(z['x'] * U, z['y'] * U)]
        bb = [z['box'] for z in B['bodies'] if z['comp'] == i]
        assert len(bb) == 1
        q = [go(a * U, b * U) for a in (bb[0][0], bb[0][2]) for b in (bb[0][1], bb[0][3])]
        E['bodies'][r] = [round(f(v[j] for v in q), 4) for f, j in ((min, 0), (min, 1), (max, 0), (max, 1))]
    assert sorted(E['dots']) == ['J1', 'X5']

    end = live[1] - collections.Counter(K['rv']) + collections.Counter(K['av'])
    cls = collections.Counter()
    for k, n in end.items():
        q = k.split('|')
        cls['%s|%s|%s|%s' % (q[5], q[6], q[4], q[3])] += n
    sites = {'|'.join(k.split('|')[1:3]): 0 for k in K['rv'] + K['av']}
    for k, n in end.items():
        s = '|'.join(k.split('|')[1:3])
        if s in sites:
            sites[s] += n
    nt, nv = sum(live[0].values()), sum(live[1].values())
    E.update(via_classes=dict(cls), sites=sites, totals=dict(base=[nt, nv], removed=[nt - NR, nv - NRV], final=[nt - NR + NA, nv - NRV + NAV], pads=len(B['pads'])))
    assert E['totals'] == dict(base=[5616, 2026], removed=[5463, 1984], final=[5591, 2007], pads=914), E['totals']
    return E, D


def comp(E, r, old, st):
    p = E['parts'][r]
    x, y, rot = p['old'] if old else (p['x'], p['y'], p['rot'])
    return "    If Not CompOk('%s', '%s', %s, %.1f, %s, %s, 0.002, Why) Then Fail('%s: ' + Why);" % (
        r, p['pattern'], 'True' if p['layer'] == 'BOTTOM' else 'False', rot, f4(x), f4(y), st)


def npads(E, r):
    return sum(1 for k in E['new'] if k.split('-')[0] == r)


def parts(E, old, st):
    """origin, texts, pads, dots (and after: bodies) of the eight parts"""
    L = []
    for r in ORDER:
        L += [comp(E, r, old, st), "    ShowOk('%s', '%s', False, %d);" % (r, st, npads(E, r))]
    L += [R.padline('PrePad' if old else 'VPad', k, q) for k, q in E['old' if old else 'new'].items()]
    L += ["    DotOk('%s', %s, %s, %s, '%s');" % (r, f4(v[0]), f4(v[1]), '0.003' if old else '0.001', st) for r, v in E['dots_old' if old else 'dots'].items()]
    if not old:
        L += ["    BodyOk('%s', %s, '%s');" % (r, ', '.join(f4(v) for v in E['bodies'][r]), st) for r in ORDER]
    return L


PART_FNS = [R.PLACE4['CompOk'], R.PLACE4['ShowOk'], R.PLACE4['OwnArc'], R.DOT, R.BOD['BodyCount'], R.BODYOK]


def emit_remove(E):
    K, T = E['keys'], E['totals']
    head = '''{ FabB5N_Remove.pas -- GENERATED 2026-12-16 by %s; do not edit by hand.
  Fab B Rev 5, north-east plan, step 1: takes %d tracks + %d vias off the board that carries plan D (ne/final2/delta_vs_live.json).
  Refuses, changing nothing, unless the eight parts stand at their plan D places with their pads and nets, the board holds %d routed
  tracks + %d vias, and EVERY removal key selects exactly one object.  After: %d + %d; a miss is DO NOT SAVE.
  Keys (0.1 um): net|layer|width|x1|y1|x2|y2 and net|x|y|hole|size|low|high.  Procedure RemoveRev5NE. }
''' % ((WHERE, NR, NRV) + tuple(T['base']) + tuple(T['removed']))
    L = ['Procedure RemoveRev5NE;', 'Var', '    Why, s : String;', '    It : IPCB_BoardIterator;', '    K  : IPCB_Track;', '    KV : IPCB_Via;',
         '    i  : Integer;', 'Begin'] + R.start('RemoveRev5NE')
    L += parts(E, True, 'before')
    L += ["    TotalsOk(%d, %d, 'before');" % tuple(T['base']),
          '    RT := TStringList.Create; RV := TStringList.Create; FT := TStringList.Create;',
          '    RT.Sorted := True; RV.Sorted := True; FT.Sorted := True;', '    LoadRTAll; LoadRVAll;',
          '    Kill := TInterfaceList.Create; KillV := TInterfaceList.Create;']
    L += R.scan_keys('kill')
    n = (NR, NRV, NR, NRV, NR + NRV)
    L += ['    If (RT.Count <> %d) Or (RV.Count <> %d) Or (Kill.Count <> %d) Or (KillV.Count <> %d) Or (FT.Count <> %d) Then' % n,
          "        Fail('before: found ' + IntToStr(Kill.Count) + ' of %d tracks and ' + IntToStr(KillV.Count) + ' of %d vias (' + IntToStr(FT.Count) + ' different keys of %d)');" % (NR, NRV, NR + NRV),
          '    For i := 0 To RT.Count - 1 Do', "        If FT.IndexOf(RT.Strings[i]) < 0 Then Fail('before: not found: ' + RT.Strings[i]);",
          '    For i := 0 To RV.Count - 1 Do', "        If FT.IndexOf(RV.Strings[i]) < 0 Then Fail('before: not found: ' + RV.Strings[i]);"]
    L += R.refuse('RemoveRev5NE')
    L += ['    For i := 0 To KillV.Count - 1 Do Brd.RemovePCBObject(KillV.Items[i]);',
          '    For i := 0 To Kill.Count - 1 Do Brd.RemovePCBObject(Kill.Items[i]);', '    Brd.ViewManager_FullUpdate;', '',
          '    { ---- after ---- }'] + R.scan_keys('left')
    L += ["    TotalsOk(%d, %d, 'after');" % tuple(T['removed'])]
    L += R.finish('RemoveRev5NE', "'RemoveRev5NE OK: removed %d tracks and %d vias.' + #13#10 + Info + 'Next: FabB5N_Place > PlaceRev5NE.'" % (NR, NRV)) + ['End;']
    R.write('FabB5N_Remove', [head, '\n'.join(R.VARS + ['    RT, RV, FT : TStringList;', '    Kill, KillV : TInterfaceList;'])] + R.BASIC + R.PADS + [R.PRE] +
            PART_FNS[:4] + R.KEYS + [R.TOTALS, R.table('LoadRT', 'RT', K['rt']), R.table('LoadRV', 'RV', K['rv']), '\n'.join(L)])


def emit_place(E):
    T, n = E['totals'], len(E['new'])
    rows = '\n'.join('    %-5s (%.2f, %.2f) rot %.0f -> (%.2f, %.2f) rot %.0f %s' % ((r,) + tuple(E['parts'][r]['old']) + tuple(E['parts'][r][k] for k in ('x', 'y', 'rot', 'layer')))
                     for r in ORDER)
    head = '''{ FabB5N_Place.pas -- GENERATED 2026-12-16 by %s; do not edit by hand.
  Fab B Rev 5, north-east plan, step 2: moves eight parts, after FabB5N_Remove.
%s
  PlaceRN: rotation, then origin; accepted only when two named pads land within 0.001 mm.  Pin-1 dots, outlines and 3D bodies ride
  with the parts.  Refuses, changing nothing, unless the parts are at their plan D places with pads, nets and hidden texts and the
  copper is FabB5N_Remove's %d + %d.  After: origins, %d pads within 0.001 mm with their nets, dots, one 3D body each at its
  place, copper untouched; a miss is DO NOT SAVE.  Procedure PlaceRev5NE. }
''' % ((WHERE, rows) + tuple(T['removed']) + (n,))
    L = ['Procedure PlaceRev5NE;', 'Var', '    Why : String;', 'Begin'] + R.start('PlaceRev5NE')
    L += parts(E, True, 'before') + ["    TotalsOk(%d, %d, 'before');" % tuple(T['removed'])] + R.refuse('PlaceRev5NE')
    L += ["    Info := '';", '    { ---- apply ---- }', '    PCBServer.PreProcess;', '    Try']
    for r in ORDER:
        p = E['parts'][r]
        a, b = ANCHOR.get(r, ('1', '2'))
        pa, pb = E['new']['%s-%s' % (r, a)], E['new']['%s-%s' % (r, b)]
        L += ["        PlaceRN('%s', %.1f, %s, %s, '%s', %s, %s, '%s', %s, %s);" % (r, p['rot'], f4(p['x']), f4(p['y']), a, f4(pa['x']), f4(pa['y']), b, f4(pb['x']), f4(pb['y']))]
    L += ['    Finally', '        PCBServer.PostProcess;', '    End;', '    Brd.ViewManager_FullUpdate;', '', '    { ---- after ---- }']
    L += parts(E, False, 'after') + ["    TotalsOk(%d, %d, 'after');" % tuple(T['removed'])]
    L += R.finish('PlaceRev5NE', "'PlaceRev5NE OK: 8 parts placed; ' + IntToStr(NPadOk) + ' of %d pads within 0.001 mm with their nets; dots and 3D bodies in place; ' + Info + 'Next: FabBCopper_Rev5NE > CopperRev5NE.'" % n)
    L += ['End;']
    R.write('FabB5N_Place', [head, '\n'.join(R.VARS)] + R.BASIC + R.PADS + [R.PRE, R.POST] + PART_FNS[:3] + [R.PLACE4['PlaceAt'], R.PLACE4['PadAt'], R.PLACE4['PlaceRN']] +
            R.KEYS[:1] + [R.TOTALS] + PART_FNS[3:] + ['\n'.join(L)])


def emit_copper(E, D):
    K, T = E['keys'], E['totals']
    by = collections.defaultdict(lambda: ([], []))
    for v in D['vias']:
        by[v['net']][0].append(v)
    for t in D['tracks']:
        by[t['net']][1].append(t)
    nets, LY, q = sorted(by), R.ED.LAYER, R.ED.q
    head = '''{ FabBCopper_Rev5NE.pas -- GENERATED 2026-12-16 by %s; do not edit by hand.
  Fab B Rev 5, north-east plan, step 3, after FabB5N_Place.  Adds %d tracks + %d vias (ne/final2/delta_vs_live.json) on %d nets.
  Via spans and sizes as FabBCopper_Rev5D: laser 0.30/0.15 on adjacent layers, buried 0.27/0.15 L3-L4, through 0.35/0.20.
  Refuses, changing nothing, unless the eight parts are where FabB5N_Place puts them with their nets, every net is on the board, the
  copper is FabB5N_Remove's %d + %d, and no added or removed key is on the board.
  After: each added key exactly once, %d tracks + %d vias; a miss is DO NOT SAVE.  Procedure CopperRev5NE. }
''' % ((WHERE, NA, NAV, len(nets)) + tuple(T['removed']) + tuple(T['final']))
    pieces, cur = [], []
    for n in nets:
        L = ["    N := NetByName('%s');" % q(n), "    If N = Nil Then Fail('after: net %s is missing') Else" % q(n), '    Begin']
        L += ['        V(N, %.4f, %.4f, %.4f, %.4f, %s, %s);' % (v['x'], v['y'], v['size'], v['hole'], LY[v['from']], LY[v['to']]) for v in by[n][0]]
        L += ['        T(N, %s, %.4f, %.4f, %.4f, %.4f, %.4f);' % (LY[t['layer']], t['w'], t['x1'], t['y1'], t['x2'], t['y2']) for t in by[n][1]] + ['    End;']
        if cur and len(cur) + len(L) > R.CHUNK:
            pieces.append(cur)
            cur = []
        cur = cur + L
    pieces.append(cur)
    adds = []
    for i, ln in enumerate(pieces):
        adds += ['Procedure AddPart%d;' % (i + 1), 'Var', '    N : IPCB_Net;', 'Begin'] + ln + ['End;', '']
    adds += ['Procedure AddAll;', 'Begin'] + ['    AddPart%d;' % (i + 1) for i in range(len(pieces))] + ['End;']
    L = ['Procedure CopperRev5NE;', 'Var', '    Why : String;', 'Begin'] + R.start('CopperRev5NE')
    L += [comp(E, r, False, 'before (run FabB5N_Place > PlaceRev5NE first)') for r in ORDER]
    L += [R.padline('PrePad', k, v) for k, v in E['new'].items()] + ["    NetWanted('%s', 'before');" % q(n) for n in nets]
    L += R.load_lists() + ["    TotalsOk(%d, %d, 'before');" % tuple(T['removed']), '    NoKeyYet;'] + R.refuse('CopperRev5NE')
    L += ['    AddAll;', '    Brd.ViewManager_FullUpdate;', '', '    { ---- after ---- }', '    CopperOk;', "    TotalsOk(%d, %d, 'after');" % tuple(T['final'])]
    L += R.finish('CopperRev5NE', "'CopperRev5NE OK: placed %d vias and %d tracks on %d nets.' + #13#10 + Info + 'Next: Tools > Polygon Pours > Repour All, FabB5N_Conn > RebuildConnRev5NE, FabB5N_Check > CheckRev5NE, save.'" % (NAV, NA, len(nets)))
    L += ['End;']
    R.write('FabBCopper_Rev5NE', [head, '\n'.join(R.VARS + ['    AT, AV, RT, RV : TStringList;'])] + R.GUARD_CU + R.BASIC[3:] + R.PADS + [R.PRE, R.PLACE4['CompOk'], R.NETBY] +
            R.KEYS + [R.TOTALS, R.NETS, R.CU4['V'], R.CU4['T'], R.table('LoadAT', 'AT', K['at']), R.table('LoadAV', 'AV', K['av']), R.table('LoadRT', 'RT', K['rt']),
                      R.table('LoadRV', 'RV', K['rv']), '\n'.join(adds), R.NOKEY.replace('FabB5_Remove', 'FabB5N_Remove'), R.CHECK4['CountOf'], R.CHECK4['CopperOk'], '\n'.join(L)])


def emit_conn():
    s = R.rd(os.path.join(TOOLS, 'FabB5_Conn.pas'))
    i = s.index('}\n') + 2
    b = s[i:]
    assert b.count('RebuildConnRev5') == 2 and b.count('connections_after_rev5.txt') == 1 and b.count("rev5' + '") + b.count('%sapply%s' % (R.BS, R.BS)) == 1
    b = b.replace('RebuildConnRev5', 'RebuildConnRev5NE').replace('%sapply%sconnections_after_rev5.txt' % (R.BS, R.BS), '%sapply_ne%sconnections_after_ne.txt' % (R.BS, R.BS))
    R.write('FabB5N_Conn', ['''{ FabB5N_Conn.pas -- GENERATED 2026-12-16 by %s from tools/FabB5_Conn.pas; do not edit by hand.
  Only the procedure name and the log file differ.  Run after Repour All.  Expect "0 remain"; a survivor is a real open: do not save.
  Log: tools/route/rev5/apply_ne/connections_after_ne.txt.  Procedure RebuildConnRev5NE. }
''' % WHERE, b])


def emit_check(E):
    K, T = E['keys'], E['totals']
    n = len(E['new'])
    head = '''{ FabB5N_Check.pas -- GENERATED 2026-12-16 by %s; do not edit by hand.
  READ-ONLY check of the whole north-east step: the eight parts (footprint, side, origin, rotation, hidden texts, one 3D body each at
  its place), their %d pads (net, 0.001 mm), both pin-1 dots, board edges / outline / planes, 'ZULU A7' and 'REV 2.8', each added key
  exactly once, every removed key absent, the via count at each via site, %d tracks + %d vias, and the vias by span and size.
  Procedure CheckRev5NE. }
''' % ((WHERE, n) + tuple(T['final']))
    L = ['Procedure CheckRev5NE;', 'Var', '    Why : String;', '    TX  : IPCB_Text;', '    R   : TCoordRect;', '    na, nall : Integer;', 'Begin'] + R.start('CheckRev5NE')
    L += ['    Polys := TInterfaceList.Create;'] + parts(E, False, 'check')
    L += ["    NetWanted('%s', 'check');" % x for x in ('I2C-SDA', 'I2C-SCL', 'LED2', 'BTN')] + ["    NetGone('%s', 'check');" % x for x in R.GONE]
    L += ["    EdgesOk(68.58, 'check');", "    OutlineOk(68.58, 'check');", '    FindPolys;',
          "    If Polys.Count <> 2 Then Fail(IntToStr(Polys.Count) + ' polygons on the board, expected 2 (the planes)');",
          "    PolyOk('L2_GND_PLANE', eMidLayer3, 'GND', 0.25, 68.33, 'check');", "    PolyOk('L5_VCC3V3_PLANE', eMidLayer4, 'VCC3V3', 0.25, 68.33, 'check');"]
    L += R.zulu_ok('TX', 'check') + R.rev_ok('REV 2.8', 'TX', 'check') + R.none_left('REV 2.7', 'check')
    L += R.load_lists() + ['    CopperOk;', "    TotalsOk(%d, %d, 'check');" % tuple(T['final'])]
    L += ['    VS := TStringList.Create; SS := TStringList.Create; VC := TStringList.Create;', '    VS.Sorted := True;', '    LoadVSAll;', '    ViaPass;', '    SitesOk;']
    L += ["    ClassOk('%s', %d);" % (k, v) for k, v in sorted(E['via_classes'].items())]
    L += ['    If NBad > 0 Then', "        ShowMessage('CheckRev5NE FAIL: ' + IntToStr(NBad) + ' check(s):' + #13#10 + Bad + #13#10 + Info)", '    Else',
          ("        ShowMessage('CheckRev5NE PASS: 8 parts placed, ' + IntToStr(NPadOk) + ' of %d pads in place with their nets; dots and 3D bodies in place; ' +\n"
           "            'board 68.58 x 25.40, planes to 68.33; ZULU A7 and REV 2.8; %d via sites as planned.' + #13#10 + Info);") % (n, len(E['sites'])), 'End;']
    sites = '\n'.join(['Procedure SitesOk;', 'Begin'] + ["    SiteOk('%s', %d);" % (k, v) for k, v in sorted(E['sites'].items())] + ['End;'])
    geo = [R.CHECK4[x] for x in ('Mech1Count', 'EdgeCount', 'EdgesOk', 'OutlineOk', 'FindPolys', 'PolyNamed', 'PolyOk')]
    R.write('FabB5N_Check', [head, '\n'.join(R.VARS + ['    AT, AV, RT, RV, VS, SS, VC : TStringList;', '    Kill   : TInterfaceList;', '    Polys  : TInterfaceList;'])] +
            R.BASIC + R.PADS + [R.POST] + PART_FNS[:3] + [R.TITLE4[x] for x in ('FreeText', 'OneTextAt', 'BoxStr')] + [R.NETBY] + geo + [R.CHECK4['CountOf']] + R.KEYS +
            [R.TOTALS, R.NETS] + PART_FNS[3:] + [R.table('LoadAT', 'AT', K['at']), R.table('LoadAV', 'AV', K['av']), R.table('LoadRT', 'RT', K['rt']),
                                                 R.table('LoadRV', 'RV', K['rv']), R.table('LoadVS', 'VS', sorted(E['sites'])), R.CHECK4['CopperOk'], R.VIAPASS, sites, '\n'.join(L)])


def main():
    old = [n for n, _ in SCRIPTS if os.path.exists(os.path.join(TOOLS, n + '.pas'))]
    if old and '--force' not in sys.argv:
        sys.exit('%s exist (use --force to regenerate)' % old)
    E, D = expected()
    with open(os.path.join(HERE, 'expected_ne.json'), 'w', newline='\n') as f:
        json.dump(E, f, indent=1)
    emit_remove(E)
    emit_place(E)
    emit_copper(E, D)
    emit_conn()
    emit_check(E)
    print('via classes', E['via_classes'], 'sites', len(E['sites']), 'pads', len(E['new']), 'totals', E['totals'])
    print('dots', E['dots'], 'bodies', E['bodies'])


if __name__ == '__main__':
    main()

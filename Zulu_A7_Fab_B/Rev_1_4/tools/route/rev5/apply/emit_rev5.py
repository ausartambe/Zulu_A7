"""emit_rev5.py -- Fab B Rev 5, plan D (2026-12-15): stemma/D/{spec,plan}.json -> the six Altium scripts of the apply step.

    python -B tools/route/rev5/apply/emit_rev5.py [--force]

Writes tools/FabB5_Remove, FabB5_Place, FabBCopper_Rev5D, FabB5_Title, FabB5_Conn, FabB5_Check (.pas + .PrjScr) and
tools/route/rev5/apply/expected.json (placement, pads, totals; compare_rev5.py and prove_rev5.py read it).
Read-only on the board.  Routines are copied at emit time from scripts that ran on this board on 2026-12-11 (FabB4_J1Place,
FabBCopper_Rev4J1, FabB4_Title, FabB4_J1Check, FabB4_J1Conn) and from FabB_SyncBodies; only the document guard (Rev_4 ->
Rev_5) changes in them.  Inputs are md5-pinned.  The expected pads are computed here from base.json and the footprint
geometry below, not taken from the study's placement code; prove_rev5.py compares them with the gate's result model.
"""
import collections
import hashlib
import importlib.util
import json
import os
import re
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
STEMMA = os.path.join(TOOLS, 'route', 'rev5', 'stemma')
PINS = {'base.json': 'd0cc6615981d450be1da164ab323be51', 'D/spec.json': '06cfc2ac', 'D/plan.json': 'd29641ac'}
BS = chr(92)
TARGET = BS + BS.join(['Zulu_A7_Fab_B', 'Rev_1_4', 'Imported zulu_a7.PrjPcb', 'zulu_a7_fab_b.PcbDoc'])
SCRIPTS = [('FabB5_Remove', 'RemoveRev5D'), ('FabB5_Place', 'PlaceRev5D'), ('FabBCopper_Rev5D', 'CopperRev5D'),
           ('FabB5_Title', 'TitleRev5'), ('FabB5_Conn', 'RebuildConnRev5'), ('FabB5_Check', 'CheckRev5D')]
CHUNK = 120
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
f4 = lambda v: '%.4f' % v  # noqa: E731

# footprint geometry, own frame at rotation 0: pad -> (x, y, w, h).  Read from the PcbLib records (prove_rev5.py re-reads them)
LIB = {'R0201': {'1': (-0.3, 0, 0.3, 0.3), '2': (0.3, 0, 0.3, 0.3)},
       'C0201': {'1': (-0.3, 0, 0.3, 0.3), '2': (0.3, 0, 0.3, 0.3)},
       'JST-SM04B-SRSS-TB': {'1': (-1.5, 2.395, 0.6, 1.55), '2': (-0.5, 2.395, 0.6, 1.55), '3': (0.5, 2.395, 0.6, 1.55),
                             '4': (1.5, 2.395, 0.6, 1.55), 'MP1': (-2.8, -1.48, 1.2, 1.8), 'MP2': (2.8, -1.48, 1.2, 1.8)}}
BODY = {'R0201': (-0.3, -0.15, 0.3, 0.15, 0.26), 'C0201': (-0.3, -0.15, 0.3, 0.15, 0.33),
        'JST-SM04B-SRSS-TB': (-3.0, -2.18, 3.0, 2.07, 2.95)}        # library 3D body outline box and height
X5_DOT = (-1.35, 3.695, 0.10, 0.20)
NEW = {'X5': dict(pattern='JST-SM04B-SRSS-TB', x=65.80, y=3.80, rot=90.0, layer='TOP',
                  nets={'1': 'GND', '2': 'VCC3V3', '3': 'I2C-SDA', '4': 'I2C-SCL', 'MP1': 'GND', 'MP2': 'GND'}),
       'R137': dict(pattern='R0201', x=62.20, y=4.75, rot=90.0, layer='TOP', nets={'1': 'VCC3V3', '2': 'I2C-SDA'}),
       'R138': dict(pattern='R0201', x=61.95, y=8.89, rot=0.0, layer='TOP', nets={'1': 'I2C-SCL', '2': 'VCC3V3'}),
       'C169': dict(pattern='C0201', x=61.35, y=2.30, rot=90.0, layer='TOP', nets={'1': 'GND', '2': 'VCC3V3'})}
MOVE = {'J1': dict(pattern='2X06', old=(65.13, 12.70), x=65.13, y=15.24, rot=90.0, layer='TOP'),
        'R26': dict(pattern='R0201', old=(63.1501, 22.59), x=63.15, y=24.05, rot=0.0, layer='BOTTOM')}
ORDER_NEW, ORDER_MOVE = ['X5', 'R137', 'R138', 'C169'], ['J1', 'R26']
RENET = [('U1', 'P19', 'FT-PWREN#', 'I2C-SDA'), ('U1', 'M19', 'LED2', 'I2C-SCL'), ('U1', 'M18', 'UART_FT_DTR#', 'LED2'),
         ('U2', '60', 'FT-PWREN#', ''), ('U2', '43', 'UART_FT_DTR#', '')]
GONE = ['FT-PWREN#', 'UART_FT_DTR#']
J1_DOT_OLD, J1_DOT_NEW = (62.13, 19.05), (62.13, 21.59)
ANCHOR = {'X5': ('1', 'MP2'), 'J1': ('1', '12')}                     # the two pads PlaceRN accepts a rotation on
REV_AT = (49.0, 15.125)                                              # 'REV 2.x' anchor, Rev 4 TitleRev4


def md5(p):
    with open(p, 'rb') as f:
        return hashlib.md5(f.read()).hexdigest()


def rd(p):
    with open(p, encoding='ascii') as f:                             # FabB_SyncBodies.pas is CRLF, the FabB4_* files LF: both run
        return f.read()


def load_ed():
    s = importlib.util.spec_from_file_location('emit_delta', os.path.join(TOOLS, 'emit_delta.py'))
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


ED = load_ed()


def turn(x, y, rot):
    k = int(round(rot / 90.0)) % 4
    return [(x, y), (-y, x), (-x, -y), (y, -x)][k]


def world(lx, ly, p):
    if p['layer'] == 'BOTTOM':
        ly = -ly
    dx, dy = turn(lx, ly, p['rot'])
    return p['x'] + dx, p['y'] + dy


def wbox(b, p):
    q = [world(x, y, p) for x in (b[0], b[2]) for y in (b[1], b[3])]
    return (min(a[0] for a in q), min(a[1] for a in q), max(a[0] for a in q), max(a[1] for a in q))


def inputs():
    for n, want in PINS.items():
        got = md5(os.path.join(STEMMA, n))
        assert got.startswith(want), (n, got, want)
    B = json.load(open(os.path.join(STEMMA, 'base.json')))
    P = json.load(open(os.path.join(STEMMA, 'D', 'plan.json')))
    S = json.load(open(os.path.join(STEMMA, 'D', 'spec.json')))
    # the tables above are the spec
    assert S['j1_d'] == 2.54 and S['parts'] == {'R26': {'x': 63.15, 'y': 24.05, 'rot': 0}} and sorted(S['drop_nets']) == GONE
    assert S['pin_map'] == {'P19': 'I2C-SDA', 'M19': 'I2C-SCL', 'M18': 'LED2'} and S['x5'] == 'SE_E_0.40'
    assert {q['ref']: (q['pattern'], q['x'], q['y'], float(q['rot']), q['layer'], q['nets']) for q in S['new_parts']} == \
        {r: (n['pattern'], n['x'], n['y'], n['rot'], n['layer'], n['nets']) for r, n in NEW.items() if r != 'X5'}
    assert not P['moves'] and (len(P['remove']), len(P['remove_vias']), len(P['tracks']), len(P['vias'])) == (243, 58, 132, 29)
    return B, P


def expected(B, P):
    """pads of the moved / new / re-netted parts, before and after, from base.json + the tables above"""
    bp = {(p['ref'], p['pad']): p for p in B['pads']}
    out = {'old': {}, 'new': {}}
    for r in ORDER_MOVE:
        m = MOVE[r]
        for p in (q for q in B['pads'] if q['ref'] == r):
            k = '%s-%s' % (r, p['pad'])
            out['old'][k] = dict(net=p['net'], x=p['x'], y=p['y'])
            out['new'][k] = dict(net=p['net'], x=round(p['x'] + m['x'] - m['old'][0], 4), y=round(p['y'] + m['y'] - m['old'][1], 4),
                                 w=p['w'], h=p['h'], layers=p['layers'], drill=p['drill'])
    for r in ORDER_NEW:
        n = NEW[r]
        for pad, (lx, ly, w, h) in LIB[n['pattern']].items():
            x, y = world(lx, ly, n)
            if int(round(n['rot'] / 90)) % 2:
                w, h = h, w
            out['new']['%s-%s' % (r, pad)] = dict(net=n['nets'][pad], x=round(x, 4), y=round(y, 4), w=w, h=h, layers=['Top Layer'], drill=0.0)
    for r, pad, a, b in RENET:
        p = bp[(r, pad)]
        assert p['net'] == a, (r, pad, p['net'])
        out['old']['%s-%s' % (r, pad)] = dict(net=a, x=p['x'], y=p['y'])
        out['new']['%s-%s' % (r, pad)] = dict(net=b, x=p['x'], y=p['y'], w=p['w'], h=p['h'], layers=p['layers'], drill=p['drill'])
    assert not [r for r in NEW if any(p['ref'] == r for p in B['pads'])]
    bt, bv = collections.Counter(map(ED.tkey, B['tracks'])), collections.Counter(map(ED.vkey, B['vias']))
    K = {'rt': [ED.tkey(t) for t in P['remove']], 'rv': [ED.vkey(v) for v in P['remove_vias']],
         'at': [ED.tkey(t) for t in P['tracks']], 'av': [ED.vkey(v) for v in P['vias']]}
    for k, c in (('rt', bt), ('rv', bv)):
        assert all(c[x] == 1 for x in K[k]) and len(set(K[k])) == len(K[k]), 'removal key not exactly once on base.json'
    for k, c, rem in (('at', bt, 'rt'), ('av', bv, 'rv')):
        assert len(set(K[k])) == len(K[k]) and not [x for x in K[k] if c[x]], 'added key already on the board'
        assert not set(K[k]) & set(K[rem])
    res_v = bv - collections.Counter(K['rv']) + collections.Counter(K['av'])
    cls = collections.Counter()
    for k, n in res_v.items():
        q = k.split('|')
        cls['%s|%s|%s|%s' % (q[5], q[6], q[4], q[3])] += n            # low | high | size | hole, 0.1 um
    sites = {}
    for k in K['rv'] + K['av']:
        sites['|'.join(k.split('|')[1:3])] = 0
    for k, n in res_v.items():
        s = '|'.join(k.split('|')[1:3])
        if s in sites:
            sites[s] += n
    out.update(keys=K, via_classes=dict(cls), sites=sites,
               totals={'base': [len(B['tracks']), len(B['vias'])],
                       'removed': [len(B['tracks']) - 243, len(B['vias']) - 58],
                       'final': [len(B['tracks']) - 243 + 132, len(B['vias']) - 58 + 29], 'pads': [len(B['pads']), len(B['pads']) + 12]})
    assert out['totals']['final'] == [5614, 2026]
    return out


# ------------------------------------------------------------------------------------------------ routines copied from proven scripts
def routines(name):
    s = rd(os.path.join(TOOLS, name + '.pas'))
    out = {}
    for m in re.finditer(r'^(?:\{[^}]*\}\n)?(?:Function|Procedure) (\w+)', s, re.M):
        e = re.compile(r'^End;', re.M).search(s, m.start()).end()
        out[m.group(1)] = s[m.start():e] + '\n'
    return out


PLACE4, CU4, TITLE4, CHECK4, CONN4, BOD = (routines(n) for n in ('FabB4_J1Place', 'FabBCopper_Rev4J1', 'FabB4_Title', 'FabB4_J1Check',
                                                                'FabB4_J1Conn', 'FabB_SyncBodies'))


def r5(t):
    return t.replace("'Rev_1_3'", "'Rev_1_4'").replace('not the Rev 4 board', 'not the Rev 5 board')


GUARD = [r5(PLACE4[n]) for n in ('TargetPath', 'EndsWithTarget', 'GuardBoard')]
# FabBCopper_Rev5D has procedures named T and V (as its Rev 4 model): no local of the same name there
GUARD_CU = [re.sub(r'\bT\b', 'Tg', re.sub(r'\bU\b', 'Up', g)) if 'EndsWithTarget(P' in g.split('\n')[0] else g for g in GUARD]
BASIC = GUARD + [PLACE4[n] for n in ('Fail', 'RotOff', 'FmtXY', 'MX', 'MY')]
PADS = [PLACE4[n] for n in ('FindPad', 'PadNameCount', 'PadCount', 'NetOf', 'PadOk')]
PRE, POST = PLACE4['PrePad'], PLACE4['VPad']
KEYS = [CU4[n] for n in ('LN', 'UM', 'TrackKey', 'ViaKey')]
NETBY = CU4['NetByName']
VARS = ['Var', '    Brd    : IPCB_Board;', '    Bad    : String;', '    NBad   : Integer;', '    NPadOk : Integer;', '    Info   : String;']

TOTALS = '''{ routed copper: tracks on the six copper layers outside components (NT with a net), vias (NV with a net), N0 = either without a net }
Procedure CuTotals(Var NT, NV, N0 : Integer);
Var
    It : IPCB_BoardIterator;
    K  : IPCB_Track;
    KV : IPCB_Via;
Begin
    NT := 0;
    NV := 0;
    N0 := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTrackObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    K := It.FirstPCBObject;
    While K <> Nil Do
    Begin
        If (LN(K.Layer) <> '?') And (Not K.InComponent) Then
        Begin
            If K.Net = Nil Then N0 := N0 + 1 Else NT := NT + 1;
        End;
        K := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eViaObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    KV := It.FirstPCBObject;
    While KV <> Nil Do
    Begin
        If KV.Net = Nil Then N0 := N0 + 1 Else NV := NV + 1;
        KV := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

{ the board must hold WT routed tracks and WV vias, none without a net }
Procedure TotalsOk(WT, WV : Integer; Stage : String);
Var
    nt, nv, n0 : Integer;
Begin
    nt := 0;
    nv := 0;
    n0 := 0;
    CuTotals(nt, nv, n0);
    If (nt <> WT) Or (nv <> WV) Or (n0 <> 0) Then
        Fail(Stage + ': the board has ' + IntToStr(nt) + ' routed tracks and ' + IntToStr(nv) + ' vias (expected ' + IntToStr(WT) + ' and ' + IntToStr(WV) + '), and ' + IntToStr(n0) + ' without a net (expected 0)');
    Info := Info + Stage + ': ' + IntToStr(nt) + ' tracks, ' + IntToStr(nv) + ' vias' + #13#10;
End;
'''
PRENET = '''{ pad Ref-PName exists once and carries Net, wherever the part is }
Procedure PreNet(Ref, PName, Net : String);
Var
    C : IPCB_Component;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Begin Fail('before: ' + Ref + ' is not on the board'); Exit; End;
    If PadNameCount(C, PName) <> 1 Then Begin Fail('before: ' + Ref + ' has ' + IntToStr(PadNameCount(C, PName)) + ' pads named ' + PName); Exit; End;
    If NetOf(FindPad(C, PName)) <> Net Then Fail('before: ' + Ref + '-' + PName + ' net is "' + NetOf(FindPad(C, PName)) + '", expected "' + Net + '"');
End;
'''
NEWOK = '''{ a part the ECO placed: footprint and pad count }
Procedure NewOk(Ref, Pat : String; NP : Integer);
Var
    C : IPCB_Component;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Begin Fail('before (ECO not executed?): ' + Ref + ' is not on the board'); Exit; End;
    If C.Pattern <> Pat Then Fail('before: ' + Ref + ' footprint is ' + C.Pattern + ', expected ' + Pat);
    If PadCount(C) <> NP Then Fail('before: ' + Ref + ' has ' + IntToStr(PadCount(C)) + ' pads, expected ' + IntToStr(NP));
End;
'''
ABSENT = '''Procedure AbsentOk(Ref : String);
Begin
    If Brd.GetPcbComponentByRefDes(Ref) <> Nil Then Fail('before: ' + Ref + ' is already on the board (this script runs BEFORE the ECO)');
End;
'''
NETS = '''Procedure NetWanted(Nm, Stage : String);
Begin
    If NetByName(Nm) = Nil Then Fail(Stage + ': net ' + Nm + ' is not on the board');
End;

Procedure NetGone(Nm, Stage : String);
Begin
    If NetByName(Nm) <> Nil Then Fail(Stage + ': net ' + Nm + ' is still on the board (its ECO Remove Nets row was not executed)');
End;
'''
SETUP = '''{ a new part: Top side, designator and comment hidden, like every chip part on this board }
Procedure SetUpNew(Ref : String);
Var
    C : IPCB_Component;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    C.BeginModify;
    If C.Layer <> eTopLayer Then C.Layer := eTopLayer;
    C.NameOn := False;
    C.CommentOn := False;
    C.EndModify;
End;
'''
DOT = '''{ part Ref owns exactly one Top Overlay arc, at (X, Y) within Tol, radius 0.10, line 0.20: its pin-1 dot }
Procedure DotOk(Ref : String; X, Y, Tol : Double; Stage : String);
Var
    Cm : IPCB_Component;
    A  : IPCB_Arc;
    na : Integer;
Begin
    Cm := Brd.GetPcbComponentByRefDes(Ref);
    If Cm = Nil Then Begin Fail(Stage + ': ' + Ref + ' is not on the board'); Exit; End;
    na := 0;
    A := OwnArc(Cm, na);
    If (A = Nil) Or (na <> 1) Then
    Begin
        Fail(Stage + ': ' + Ref + ' owns ' + IntToStr(na) + ' Top Overlay arcs, expected 1 (its pin-1 dot)');
        Exit;
    End;
    If (Abs(MX(A.XCenter) - X) > Tol) Or (Abs(MY(A.YCenter) - Y) > Tol) Or (Abs(CoordToMMs(A.Radius) - 0.1) > 0.002) Or (Abs(CoordToMMs(A.LineWidth) - 0.2) > 0.002) Then
        Fail(Stage + ': ' + Ref + ' dot is at ' + FmtXY(MX(A.XCenter), MY(A.YCenter)) + ', expected ' + FmtXY(X, Y) + ' (r 0.10, w 0.20)');
End;
'''
BODYOK = '''{ part Ref owns exactly one 3D body, outline box as given (0.02 mm): the body its library footprint carries }
Procedure BodyOk(Ref : String; X0, Y0, X1, Y1 : Double; Stage : String);
Var
    n : Integer;
    a, b, c, d : Double;
Begin
    a := 0; b := 0; c := 0; d := 0;
    n := BodyCount(Ref, a, b, c, d);
    If n <> 1 Then Begin Fail(Stage + ': ' + Ref + ' has ' + IntToStr(n) + ' 3D bodies, expected 1 (from the library footprint)'); Exit; End;
    If (Abs(a - X0) > 0.02) Or (Abs(b - Y0) > 0.02) Or (Abs(c - X1) > 0.02) Or (Abs(d - Y1) > 0.02) Then
        Fail(Stage + ': ' + Ref + ' body is at ' + FmtXY(a, b) + ' - ' + FmtXY(c, d) + ', expected ' + FmtXY(X0, Y0) + ' - ' + FmtXY(X1, Y1));
End;
'''
NOKEY = '''{ no added key and no removed key may be on the board }
Procedure NoKeyYet;
Var
    It : IPCB_BoardIterator;
    K  : IPCB_Track;
    KV : IPCB_Via;
    s  : String;
Begin
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTrackObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    K := It.FirstPCBObject;
    While K <> Nil Do
    Begin
        s := TrackKey(K);
        If AT.IndexOf(s) >= 0 Then Fail('before: already on the board: ' + s);
        If RT.IndexOf(s) >= 0 Then Fail('before: FabB5_Remove left: ' + s);
        K := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eViaObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    KV := It.FirstPCBObject;
    While KV <> Nil Do
    Begin
        s := ViaKey(KV);
        If AV.IndexOf(s) >= 0 Then Fail('before: already on the board: ' + s);
        If RV.IndexOf(s) >= 0 Then Fail('before: FabB5_Remove left: ' + s);
        KV := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;
'''
VIAPASS = '''{ one pass over the vias: SS gets the site key of every via on a plan site, VC the span and size class of every via }
Procedure ViaPass;
Var
    It : IPCB_BoardIterator;
    KV : IPCB_Via;
    s  : String;
Begin
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eViaObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    KV := It.FirstPCBObject;
    While KV <> Nil Do
    Begin
        s := IntToStr(UM(KV.X - Brd.XOrigin)) + '|' + IntToStr(UM(KV.Y - Brd.YOrigin));
        If VS.IndexOf(s) >= 0 Then SS.Add(s);
        VC.Add(LN(KV.LowLayer) + '|' + LN(KV.HighLayer) + '|' + IntToStr(UM(KV.Size)) + '|' + IntToStr(UM(KV.HoleSize)));
        KV := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

Procedure SiteOk(S : String; N : Integer);
Begin
    If CountOf(SS, S) <> N Then Fail('via site ' + S + ' (0.1 um) holds ' + IntToStr(CountOf(SS, S)) + ' vias, expected ' + IntToStr(N));
End;

Procedure ClassOk(S : String; N : Integer);
Var
    n1 : Integer;
Begin
    n1 := CountOf(VC, S);
    If n1 <> N Then Fail('via class ' + S + ': ' + IntToStr(n1) + ', expected ' + IntToStr(N));
    Info := Info + S + ': ' + IntToStr(n1) + '; ';
End;
'''


def table(proc, lst, items):
    out, n = [], 0
    for i in range(0, len(items), CHUNK):
        n += 1
        out += ['Procedure %s%d;' % (proc, n), 'Begin'] + ["    %s.Add('%s');" % (lst, ED.q(k)) for k in items[i:i + CHUNK]] + ['End;', '']
    return '\n'.join(out + ['Procedure %sAll;' % proc, 'Begin'] + ['    %s%d;' % (proc, i + 1) for i in range(n)] + ['End;', ''])


def start(proc):
    return ["    Brd := GuardBoard('%s');" % proc, '    If Brd = Nil Then Exit;', "    Bad := '';", '    NBad := 0;', '    NPadOk := 0;',
            "    Info := '';"]


def refuse(proc, free=()):
    return ['    If NBad > 0 Then', '    Begin',
            "        ShowMessage('Refusing (%s): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad + #13#10 + Info);" % proc] + \
        ['        ' + x for x in free] + ['        Exit;', '    End;', '']


def finish(proc, ok):
    return ['    If NBad > 0 Then',
            "        ShowMessage('DO NOT SAVE (%s): ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad + #13#10 + Info)" % proc,
            '    Else', '        ShowMessage(%s);' % ok]


def write(name, parts):
    s = '\n'.join(p.rstrip('\n') + '\n' for p in parts)
    assert '\r' not in s and all(ord(c) < 128 for c in s)
    p = os.path.join(TOOLS, name + '.pas')
    with open(p, 'w', newline='\n') as f:
        f.write(s)
    with open(os.path.join(TOOLS, name + '.PrjScr'), 'w', newline='\n') as f:
        f.write('[Design]\nVersion=1.0\n\n[Document1]\nDocumentPath=%s.pas\n' % name)
    print('%-20s %s  PrjScr %s  %d lines, longest %d' % (name, md5(p), md5(p[:-4] + '.PrjScr')[:8], s.count('\n'), max(map(len, s.split('\n')))))


def comp(r, x, y, p, why, tol='0.002'):
    return "    If Not CompOk('%s', '%s', %s, %.1f, %s, %s, %s, Why) Then Fail('%s: ' + Why);" % (
        r, p['pattern'], 'True' if p['layer'] == 'BOTTOM' else 'False', p['rot'], f4(x), f4(y), tol, why)


def padline(proc, k, q):
    r, pad = k.split('-', 1)
    return "    %s('%s', '%s', '%s', %s, %s);" % (proc, r, pad, q['net'], f4(q['x']), f4(q['y']))


def of(E, which, refs):
    return [(k, q) for k, q in E[which].items() if k.split('-', 1)[0] in refs]


def scan_keys(kind):
    """one pass over tracks and vias: kill collects the removal objects, left fails on any key still there"""
    L = []
    for obj, var, fn, lst, kl in (('eTrackObject', 'K', 'TrackKey', 'RT', 'Kill'), ('eViaObject', 'KV', 'ViaKey', 'RV', 'KillV')):
        L += ['    It := Brd.BoardIterator_Create;', '    It.AddFilter_ObjectSet(MkSet(%s));' % obj, '    It.AddFilter_LayerSet(AllLayers);',
              '    It.AddFilter_Method(eProcessAll);', '    %s := It.FirstPCBObject;' % var, '    While %s <> Nil Do' % var, '    Begin',
              '        s := %s(%s);' % (fn, var)]
        if kind == 'kill':
            L += ['        If %s.IndexOf(s) >= 0 Then' % lst, '        Begin', '            %s.Add(%s);' % (kl, var),
                  "            If FT.IndexOf(s) >= 0 Then Fail('before: found more than once: ' + s);", '            FT.Add(s);', '        End;']
        else:
            L += ["        If %s.IndexOf(s) >= 0 Then Fail('after: still on the board: ' + s);" % lst]
        L += ['        %s := It.NextPCBObject;' % var, '    End;', '    Brd.BoardIterator_Destroy(It);']
    return L


def emit_remove(E):
    K, T = E['keys'], E['totals']
    head = '''{ FabB5_Remove.pas -- GENERATED 2026-12-15 by tools/route/rev5/apply/emit_rev5.py; do not edit by hand.
  Fab B Rev 5, plan D, step 1 of the PCB work: run on the released Rev 4 copper, BEFORE the ECO.
  Removes the plan's 243 tracks + 58 vias (stemma/D/plan.json remove / remove_vias, OLD net names): all copper of FT-PWREN#,
  UART_FT_DTR# and LED2, and the parts of BTN, CHAN-CLK, JA1 and the Pmod nets that plan D re-lays.
  Refuses, changing nothing, unless: J1 and R26 are at their Rev 4 places, X5 / R137 / R138 / C169 are not on the board, the five
  pads still carry the old nets, the board holds 5725 routed tracks + 2055 vias, and EVERY removal key selects exactly one object.
  After: none of the keys is left and the board holds 5482 + 1997; a miss is DO NOT SAVE.
  Keys (0.1 um): net|layer|width|x1|y1|x2|y2 and net|x|y|hole|size|low|high, as FabBCopper_Rev4J1.  Procedure RemoveRev5D. }
'''
    L = ['Procedure RemoveRev5D;', 'Var', '    Why, s : String;', '    It : IPCB_BoardIterator;', '    K  : IPCB_Track;', '    KV : IPCB_Via;',
         '    i  : Integer;', 'Begin'] + start('RemoveRev5D')
    L += [comp(r, *MOVE[r]['old'], MOVE[r], 'before') for r in ORDER_MOVE]
    L += ["    AbsentOk('%s');" % r for r in ORDER_NEW]
    L += [padline('PrePad', k, q) for k, q in of(E, 'old', ('U1', 'U2'))]
    L += ["    TotalsOk(%d, %d, 'before');" % tuple(T['base']),
          '    RT := TStringList.Create; RV := TStringList.Create; FT := TStringList.Create;',
          '    RT.Sorted := True; RV.Sorted := True; FT.Sorted := True;', '    LoadRTAll; LoadRVAll;',
          '    Kill := TInterfaceList.Create; KillV := TInterfaceList.Create;']
    L += scan_keys('kill')
    L += ['    If (RT.Count <> 243) Or (RV.Count <> 58) Or (Kill.Count <> 243) Or (KillV.Count <> 58) Or (FT.Count <> 301) Then',
          "        Fail('before: found ' + IntToStr(Kill.Count) + ' of 243 tracks and ' + IntToStr(KillV.Count) + ' of 58 vias (' + IntToStr(FT.Count) + ' different keys of 301)');",
          '    For i := 0 To RT.Count - 1 Do', "        If FT.IndexOf(RT.Strings[i]) < 0 Then Fail('before: not found: ' + RT.Strings[i]);",
          '    For i := 0 To RV.Count - 1 Do', "        If FT.IndexOf(RV.Strings[i]) < 0 Then Fail('before: not found: ' + RV.Strings[i]);"]
    L += refuse('RemoveRev5D')
    L += ['    For i := 0 To KillV.Count - 1 Do Brd.RemovePCBObject(KillV.Items[i]);',
          '    For i := 0 To Kill.Count - 1 Do Brd.RemovePCBObject(Kill.Items[i]);', '    Brd.ViewManager_FullUpdate;', '',
          '    { ---- after ---- }'] + scan_keys('left')
    L += ["    TotalsOk(%d, %d, 'after');" % tuple(T['removed'])]
    L += finish('RemoveRev5D', "'RemoveRev5D OK: removed 243 tracks and 58 vias.' + #13#10 + Info + 'Next: the ECO (tools/route/rev5/apply/APPLY.md).'")
    L += ['End;']
    write('FabB5_Remove', [head, '\n'.join(VARS + ['    RT, RV, FT : TStringList;', '    Kill, KillV : TInterfaceList;'])] + BASIC + PADS +
          [PRE, PLACE4['CompOk']] + KEYS + [TOTALS, ABSENT, table('LoadRT', 'RT', K['rt']), table('LoadRV', 'RV', K['rv']), '\n'.join(L)])


def after_parts(E, st):
    L = []
    for r in ORDER_NEW + ORDER_MOVE:
        p = NEW.get(r) or MOVE[r]
        L += [comp(r, p['x'], p['y'], p, st), "    ShowOk('%s', '%s', False, %d);" % (r, st, len(of(E, 'new', (r,))))]
    L += [padline('VPad', k, q) for k, q in E['new'].items()]
    L += ["    DotOk('J1', %s, %s, 0.001, '%s');" % (f4(J1_DOT_NEW[0]), f4(J1_DOT_NEW[1]), st)]
    dx, dy = world(X5_DOT[0], X5_DOT[1], NEW['X5'])
    L += ["    DotOk('X5', %s, %s, 0.001, '%s');" % (f4(dx), f4(dy), st)]
    for r in ORDER_NEW:
        L += ["    BodyOk('%s', %s, %s, %s, %s, '%s');" % ((r,) + tuple(f4(v) for v in wbox(BODY[NEW[r]['pattern']], NEW[r])) + (st,))]
    return L + ["    BodyOk('J1', 62.5900, 7.6200, 67.6700, 22.8600, '%s');" % st, "    BodyOk('R26', 62.8500, 23.9000, 63.4500, 24.2000, '%s');" % st]


def emit_place(E):
    T = E['totals']
    npad = len(E['new'])
    head = '''{ FabB5_Place.pas -- GENERATED 2026-12-15 by tools/route/rev5/apply/emit_rev5.py; do not edit by hand.
  Fab B Rev 5, plan D: run after FabB5_Remove and the ECO (saved, checked with compare_rev5.py --stage eco, reopened).
    X5    JST-SM04B-SRSS-TB  (65.80, 3.80) rot 90 Top, mouth east        R137  R0201  (62.20, 4.75) rot 90 Top
    R138  R0201  (61.95, 8.89) rot 0 Top                                 C169  C0201  (61.35, 2.30) rot 90 Top
    J1    (65.13, 12.70) -> (65.13, 15.24) rot 90 Top                    R26   (63.1501, 22.59) -> (63.15, 24.05) rot 0 Bottom
  FabB4_J1Place's method (PlaceRN: rotation, then origin; accepted only when two named pads land within 0.001 mm).  J1's pin-1
  dot, outline and 3D body ride with it.  Designators and comments of the new parts are hidden; J1's and R26's already are.
  Refuses, changing nothing, unless: the four parts are there with their footprint, pad count, pad names and nets; the five
  re-netted pads carry the new nets; nets I2C-SDA / I2C-SCL / LED2 exist and FT-PWREN# / UART_FT_DTR# do not; J1 and R26 are at
  their Rev 4 places, pads and nets, texts hidden, J1's dot at (62.13, 19.05); the copper is FabB5_Remove's 5482 + 1997.
  After: origins, %d pads within 0.001 mm with their nets, texts hidden, dots at (62.13, 21.59) for J1 and (62.105, 2.45) for X5,
  one 3D body on each of the six parts at its place, copper untouched; a miss is DO NOT SAVE.  Procedure PlaceRev5D. }
''' % npad
    x = NEW['X5']
    L = ['Procedure PlaceRev5D;', 'Var', '    Why : String;', 'Begin'] + start('PlaceRev5D')
    L += ["    If CompOk('X5', '%s', False, 90.0, %s, %s, 0.002, Why) Then" % (x['pattern'], f4(x['x']), f4(x['y'])), '    Begin',
          "        ShowMessage('PlaceRev5D: X5 is already at (65.8000, 3.8000) rot 90; nothing changed (was this script run before?).');", '        Exit;', '    End;']
    for r in ORDER_NEW:
        L += ["    NewOk('%s', '%s', %d);" % (r, NEW[r]['pattern'], len(NEW[r]['nets']))]
        L += ["    PreNet('%s', '%s', '%s');" % (r, p, n) for p, n in NEW[r]['nets'].items()]
    L += [padline('PrePad', k, q) for k, q in of(E, 'new', ('U1', 'U2'))]
    L += ["    NetWanted('%s', 'before');" % n for n in ('I2C-SDA', 'I2C-SCL', 'LED2')] + ["    NetGone('%s', 'before');" % n for n in GONE]
    for r in ORDER_MOVE:
        L += [comp(r, *MOVE[r]['old'], MOVE[r], 'before'), "    ShowOk('%s', 'before', False, %d);" % (r, len(of(E, 'old', (r,))))]
        L += [padline('PrePad', k, q) for k, q in of(E, 'old', (r,))]
    L += ["    DotOk('J1', %s, %s, 0.003, 'before');" % (f4(J1_DOT_OLD[0]), f4(J1_DOT_OLD[1])), "    TotalsOk(%d, %d, 'before');" % tuple(T['removed'])]
    L += refuse('PlaceRev5D')
    L += ["    Info := '';", '    { ---- apply ---- }', '    PCBServer.PreProcess;', '    Try']
    L += ["        SetUpNew('%s');" % r for r in ORDER_NEW]
    for r in ORDER_NEW + ORDER_MOVE:
        p = NEW.get(r) or MOVE[r]
        a, b = ANCHOR.get(r, ('1', '2'))
        pa, pb = E['new']['%s-%s' % (r, a)], E['new']['%s-%s' % (r, b)]
        L += ["        PlaceRN('%s', %.1f, %s, %s, '%s', %s, %s, '%s', %s, %s);" % (r, p['rot'], f4(p['x']), f4(p['y']), a, f4(pa['x']), f4(pa['y']),
                                                                               b, f4(pb['x']), f4(pb['y']))]
    L += ['    Finally', '        PCBServer.PostProcess;', '    End;', '    Brd.ViewManager_FullUpdate;', '', '    { ---- after ---- }']
    L += after_parts(E, 'after')
    L += ["    TotalsOk(%d, %d, 'after');" % tuple(T['removed'])]
    L += finish('PlaceRev5D', "'PlaceRev5D OK: 6 parts placed; ' + IntToStr(NPadOk) + ' of %d pads within 0.001 mm with their nets; dots J1 (62.1300, 21.5900), X5 (62.1050, 2.4500); designators and comments hidden; one 3D body each; ' + Info + 'Next: FabBCopper_Rev5D > CopperRev5D.'" % npad)
    L += ['End;']
    write('FabB5_Place', [head, '\n'.join(VARS)] + BASIC + PADS + [PRE, POST, PLACE4['CompOk'], PLACE4['ShowOk'], PLACE4['OwnArc'], PLACE4['PlaceAt'],
                                                                 PLACE4['PadAt'], PLACE4['PlaceRN'], NETBY] + KEYS[:1] +
          [TOTALS, NETS, NEWOK, PRENET, SETUP, DOT, BOD['BodyCount'], BODYOK, '\n'.join(L)])


def load_lists():
    return ['    AT := TStringList.Create; AV := TStringList.Create; RT := TStringList.Create; RV := TStringList.Create;',
            '    AT.Sorted := True; AV.Sorted := True; RT.Sorted := True; RV.Sorted := True;', '    LoadATAll; LoadAVAll; LoadRTAll; LoadRVAll;']


def emit_copper(E, P):
    K, T = E['keys'], E['totals']
    by = collections.defaultdict(lambda: ([], []))
    for v in P['vias']:
        by[v['net']][0].append(v)
    for t in P['tracks']:
        by[t['net']][1].append(t)
    nets = sorted(by)
    head = '''{ FabBCopper_Rev5D.pas -- GENERATED 2026-12-15 by tools/route/rev5/apply/emit_rev5.py; do not edit by hand.
  Fab B Rev 5, plan D: run after FabB5_Place.  Adds the plan's 132 tracks + 29 vias (stemma/D/plan.json) on %d nets; removes nothing.
  Via spans and sizes as FabBCopper_Rev4J1: laser 0.30/0.15 on adjacent layers, buried 0.27/0.15 L3-L4, through 0.35/0.20.
  Refuses, changing nothing, unless: the six parts are where FabB5_Place puts them, the re-netted and new pads carry their nets,
  every net of the plan is on the board, the copper is FabB5_Remove's 5482 + 1997, and no added or removed key is on the board.
  After: each added key exactly once, 5614 tracks + 2026 vias; a miss is DO NOT SAVE.  Procedure CopperRev5D. }
''' % len(nets)
    adds, cur, cnt, parts = [], [], 0, []
    for n in nets:
        L = ["    N := NetByName('%s');" % ED.q(n), "    If N = Nil Then Fail('after: net %s is missing') Else" % ED.q(n), '    Begin']
        L += ['        V(N, %.4f, %.4f, %.4f, %.4f, %s, %s);' % (v['x'], v['y'], v['size'], v['hole'], ED.LAYER[v['from']], ED.LAYER[v['to']]) for v in by[n][0]]
        L += ['        T(N, %s, %.4f, %.4f, %.4f, %.4f, %.4f);' % (ED.LAYER[t['layer']], t['w'], t['x1'], t['y1'], t['x2'], t['y2']) for t in by[n][1]]
        L += ['    End;']
        if cur and cnt + len(L) > CHUNK:
            parts.append(cur)
            cur, cnt = [], 0
        cur, cnt = cur + L, cnt + len(L)
    parts.append(cur)
    for i, ln in enumerate(parts):
        adds += ['Procedure AddPart%d;' % (i + 1), 'Var', '    N : IPCB_Net;', 'Begin'] + ln + ['End;', '']
    adds += ['Procedure AddAll;', 'Begin'] + ['    AddPart%d;' % (i + 1) for i in range(len(parts))] + ['End;']
    L = ['Procedure CopperRev5D;', 'Var', '    Why : String;', 'Begin'] + start('CopperRev5D')
    for r in ORDER_NEW + ORDER_MOVE:
        p = NEW.get(r) or MOVE[r]
        L += [comp(r, p['x'], p['y'], p, 'before (run FabB5_Place > PlaceRev5D first)')]
    L += [padline('PrePad', k, q) for k, q in E['new'].items()]
    L += ["    NetWanted('%s', 'before');" % ED.q(n) for n in nets]
    L += load_lists() + ["    TotalsOk(%d, %d, 'before');" % tuple(T['removed']), '    NoKeyYet;']
    L += refuse('CopperRev5D')
    L += ['    AddAll;', '    Brd.ViewManager_FullUpdate;', '', '    { ---- after ---- }', '    CopperOk;', "    TotalsOk(%d, %d, 'after');" % tuple(T['final'])]
    L += finish('CopperRev5D', "'CopperRev5D OK: placed 29 vias and 132 tracks on %d nets.' + #13#10 + Info + 'Next: FabB5_Title > TitleRev5, then Tools > Polygon Pours > Repour All, FabB5_Conn > RebuildConnRev5, FabB5_Check > CheckRev5D, save.'" % len(nets))
    L += ['End;']
    write('FabBCopper_Rev5D', [head, '\n'.join(VARS + ['    AT, AV, RT, RV : TStringList;'])] + GUARD_CU + BASIC[3:] + PADS + [PRE, PLACE4['CompOk'], NETBY] + KEYS +
          [TOTALS, NETS, CU4['V'], CU4['T'], table('LoadAT', 'AT', K['at']), table('LoadAV', 'AV', K['av']), table('LoadRT', 'RT', K['rt']),
           table('LoadRV', 'RV', K['rv']), '\n'.join(adds), NOKEY, CHECK4['CountOf'], CHECK4['CopperOk'], '\n'.join(L)])


REV_LIM = ('(MX(R.Left) < 41.8583) Or (MX(R.Left) > 42.6583) Or (MY(R.Bottom) < 14.9150) Or (MX(R.Right) < 48.9250) Or '
           '(MX(R.Right) > 49.2250) Or (MY(R.Top) > 16.3350)')


def rev_ok(txt, var, st, more=()):
    """the one Bottom text txt at the Rev 4 anchor, mirrored, 1.00 / 0.15, inside TitleRev4's limits"""
    return ['    ' + x for x in [
        "%s := OneTextAt(eBottomOverlay, '%s', %s, %s, 0, 0.002, Why);" % (var, txt, f4(REV_AT[0]), f4(REV_AT[1])),
        "If %s = Nil Then Fail('%s: ' + Why)" % (var, st), 'Else', 'Begin',
        "    If Not %s.MirrorFlag Then Fail('%s: %s is not mirrored');" % (var, st, txt),
        "    If %s.UseTTFonts Then Fail('%s: %s uses a TrueType font');" % (var, st, txt),
        "    If (Abs(CoordToMMs(%s.Size) - 1.0000) > 0.005) Or (Abs(CoordToMMs(%s.Width) - 0.1500) > 0.005) Then Fail('%s: %s is not 1.00 / 0.15 mm');" % (var, var, st, txt),
        '    R := %s.BoundingRectangle;' % var,
        '    If %s Then' % REV_LIM,
        "        Fail('%s: %s box ' + BoxStr(%s) + ' is outside the limits Left 41.8583..42.6583, Bottom >= 14.9150 (C123-2 opening), Right 48.9250..49.2250, Top <= 16.3350 (R134-2 opening)');" % (st, txt, var),
        "    Info := Info + '%s %s: ' + BoxStr(%s) + #13#10;" % (st, txt, var)]] + list(more) + ['    End;']


def zulu_ok(var, st):
    return ["    %s := OneTextAt(eTopOverlay, 'ZULU A7', 40.3000, 3.7700, 0, 0.002, Why);" % var, "    If %s = Nil Then Fail('%s: ' + Why);" % (var, st)]


def none_left(txt, st):
    return ["    TX := FreeText(eTopOverlay, '%s', 0, 0, 0, 0, na, nall);" % txt, "    If nall <> 0 Then Fail('%s: a free Top text %s is on the board');" % (st, txt),
            "    TX := FreeText(eBottomOverlay, '%s', 0, 0, 0, 0, na, nall);" % txt, "    If nall <> 0 Then Fail('%s: a free Bottom text %s is on the board');" % (st, txt)]


def emit_title(E, B):
    head = '''{ FabB5_Title.pas -- GENERATED 2026-12-15 by tools/route/rev5/apply/emit_rev5.py; do not edit by hand.
  Fab B Rev 5 silk revision: the one free Bottom Overlay text 'REV 2.7' at (49.0000, 15.1250), mirrored, 1.00 / 0.15, becomes
  'REV 2.8'.  Only the string changes.  'ZULU A7' on the Top stays.
  The stroke-font '8' and '7' have the same box (2/3 of the height wide, full height; measured on the Rev 4 Gerbers: 'C8' on GTO,
  'REV 2.7' on GBO), so the box must stay within 0.03 mm of the old one, which Altium read as x 42.352..49.150 y 14.975..16.275.
  TitleRev4's limits (R134-2's mask opening to the north, C123-2's to the south, 0.254 rule) are checked before and after.
  Refuses unless the text is there once, as Rev 4 left it, no 'REV 2.8' exists and the two pads are in place; a post-check miss is DO
  NOT SAVE.  Procedure TitleRev5. }
'''
    L = ['Procedure TitleRev5;', 'Var', '    Why : String;', '    TT, TC, TX : IPCB_Text;', '    R, R0 : TCoordRect;', '    na, nall : Integer;',
         'Begin'] + start('TitleRev5')
    L += rev_ok('REV 2.7', 'TT', 'before', ['        R0 := TT.BoundingRectangle;']) + zulu_ok('TX', 'before') + none_left('REV 2.8', 'before')
    for r, p in (('R134', '2'), ('C123', '2')):
        L += [padline('PrePad', r + '-' + p, next(q for q in B['pads'] if (q['ref'], q['pad']) == (r, p)))]
    L += refuse('TitleRev5')
    L += ['    PCBServer.PreProcess;', '    Try', '        TT.BeginModify;', "        TT.Text := 'REV 2.8';", '        TT.EndModify;',
          '        TT.GraphicallyInvalidate;', '    Finally', '        PCBServer.PostProcess;', '    End;', '    Brd.ViewManager_FullUpdate;', '',
          '    { ---- after ---- }']
    L += rev_ok('REV 2.8', 'TC', 'after', [
        '        If (Abs(MX(R.Left) - MX(R0.Left)) > 0.03) Or (Abs(MX(R.Right) - MX(R0.Right)) > 0.03) Or (Abs(MY(R.Bottom) - MY(R0.Bottom)) > 0.03) Or (Abs(MY(R.Top) - MY(R0.Top)) > 0.03) Then',
        "            Fail('after: the REV 2.8 box ' + BoxStr(TC) + ' differs from the old box by more than 0.03 mm');"])
    L += none_left('REV 2.7', 'after') + zulu_ok('TX', 'after')
    L += finish('TitleRev5', "'TitleRev5 OK.' + #13#10 + Info + 'Next: Tools > Polygon Pours > Repour All, FabB5_Conn > RebuildConnRev5, FabB5_Check > CheckRev5D, save.'")
    L += ['End;']
    write('FabB5_Title', [head, '\n'.join(VARS)] + BASIC + PADS + [PRE] + [TITLE4[n] for n in ('FreeText', 'OneTextAt', 'BoxStr')] + ['\n'.join(L)])


def emit_conn():
    head = '''{ FabB5_Conn.pas -- GENERATED 2026-12-15 by tools/route/rev5/apply/emit_rev5.py from tools/FabB4_J1Conn.pas; do not edit by hand.
  Same body: invalidate every net and re-analyse, remove the remaining connection objects, re-analyse, list the survivors (real
  opens).  Only the document guard, the procedure name and the log path (built from the board's own path) differ.  Run after Repour
  All.  Expect "0 remain"; a survivor is a real open: do not save.  Log: tools/route/rev5/apply/connections_after_rev5.txt.
  Procedure RebuildConnRev5. }
'''
    b = CONN4['RebuildConnRev4J1'].replace('RebuildConnRev4J1', 'RebuildConnRev5')
    log = re.findall(r"^    Log\.SaveToFile\('[^']*'\);\n", b, re.M)
    assert len(log) == 1
    b = b.replace(log[0], ("    Log.SaveToFile(Copy(Brd.FileName, 1, Length(Brd.FileName) - Length('Imported zulu_a7.PrjPcb%szulu_a7_fab_b.PcbDoc')) + "
                           "'tools%sroute%srev5%sapply%sconnections_after_rev5.txt');\n") % ((BS,) * 5))
    write('FabB5_Conn', [head] + GUARD + [CONN4['InvalidateAll'], b])


def emit_check(E, B):
    K, T = E['keys'], E['totals']
    head = '''{ FabB5_Check.pas -- GENERATED 2026-12-15 by tools/route/rev5/apply/emit_rev5.py; do not edit by hand.
  READ-ONLY check of the whole Fab B Rev 5 step (plan D): the six parts (footprint, side, origin, rotation, hidden texts, one 3D
  body each), their %d pads and the five re-netted pads (net, 0.001 mm), both pin-1 dots, nets I2C-SDA / I2C-SCL there and
  FT-PWREN# / UART_FT_DTR# gone, BTN still on U1-N19, board edges / outline / planes as Rev 4, 'ZULU A7' and 'REV 2.8', each added
  key exactly once, every removed key absent, the via count at each via site of the plan, 5614 tracks + 2026 vias, and the vias by
  span and size (laser 1312, buried 390, through 324).  Run before saving and again after save / close / mark_microvias / reopen.
  Procedure CheckRev5D. }
''' % (len(E['new']) - 5)
    L = ['Procedure CheckRev5D;', 'Var', '    Why : String;', '    TX  : IPCB_Text;', '    R   : TCoordRect;', '    na, nall : Integer;', 'Begin'] + start('CheckRev5D')
    L += ['    Polys := TInterfaceList.Create;'] + after_parts(E, 'check')
    L += [padline('VPad', 'U1-N19', next(p for p in B['pads'] if (p['ref'], p['pad']) == ('U1', 'N19')))]
    L += ["    NetWanted('%s', 'check');" % n for n in ('I2C-SDA', 'I2C-SCL', 'LED2', 'BTN')] + ["    NetGone('%s', 'check');" % n for n in GONE]
    L += ["    EdgesOk(68.58, 'check');", "    OutlineOk(68.58, 'check');", '    FindPolys;',
          "    If Polys.Count <> 2 Then Fail(IntToStr(Polys.Count) + ' polygons on the board, expected 2 (the planes)');",
          "    PolyOk('L2_GND_PLANE', eMidLayer3, 'GND', 0.25, 68.33, 'check');", "    PolyOk('L5_VCC3V3_PLANE', eMidLayer4, 'VCC3V3', 0.25, 68.33, 'check');"]
    L += zulu_ok('TX', 'check') + rev_ok('REV 2.8', 'TX', 'check') + none_left('REV 2.7', 'check')
    L += load_lists() + ['    CopperOk;', "    TotalsOk(%d, %d, 'check');" % tuple(T['final'])]
    L += ['    VS := TStringList.Create; SS := TStringList.Create; VC := TStringList.Create;', '    VS.Sorted := True;', '    LoadVSAll;', '    ViaPass;', '    SitesOk;']
    L += ["    ClassOk('%s', %d);" % (k, n) for k, n in sorted(E['via_classes'].items())]
    L += ['    If NBad > 0 Then',
          "        ShowMessage('CheckRev5D FAIL: ' + IntToStr(NBad) + ' check(s):' + #13#10 + Bad + #13#10 + Info)", '    Else',
          ("        ShowMessage('CheckRev5D PASS: 6 parts placed, ' + IntToStr(NPadOk) + ' of %d pads in place with their nets; dots J1 (62.1300, 21.5900), X5 (62.1050, 2.4500); ' +\n"
           "            'board 68.58 x 25.40, planes to 68.33; ZULU A7 and REV 2.8; 132 added tracks + 29 added vias present once, 243 + 58 removed absent, ' +\n"
           "            '%d via sites as planned; 5614 tracks, 2026 vias.' + #13#10 + Info);") % (len(E['new']) + 1, len(E['sites'])), 'End;']
    sites = '\n'.join(['Procedure SitesOk;', 'Begin'] + ["    SiteOk('%s', %d);" % (k, n) for k, n in sorted(E['sites'].items())] + ['End;'])
    geo = [CHECK4[n] for n in ('Mech1Count', 'EdgeCount', 'EdgesOk', 'OutlineOk', 'FindPolys', 'PolyNamed', 'PolyOk')]
    write('FabB5_Check', [head, '\n'.join(VARS + ['    AT, AV, RT, RV, VS, SS, VC : TStringList;', '    Kill   : TInterfaceList;', '    Polys  : TInterfaceList;'])] +
          BASIC + PADS + [POST, PLACE4['CompOk'], PLACE4['ShowOk'], PLACE4['OwnArc']] + [TITLE4[n] for n in ('FreeText', 'OneTextAt', 'BoxStr')] +
          [NETBY] + geo + [CHECK4['CountOf']] + KEYS + [TOTALS, NETS, DOT, BOD['BodyCount'], BODYOK, table('LoadAT', 'AT', K['at']),
                                                       table('LoadAV', 'AV', K['av']), table('LoadRT', 'RT', K['rt']), table('LoadRV', 'RV', K['rv']),
                                                       table('LoadVS', 'VS', sorted(E['sites'])), CHECK4['CopperOk'], VIAPASS, sites, '\n'.join(L)])


def main():
    old = [n for n, _ in SCRIPTS if os.path.exists(os.path.join(TOOLS, n + '.pas'))]
    if old and '--force' not in sys.argv:
        sys.exit('%s exist (use --force to regenerate)' % old)
    B, P = inputs()
    E = expected(B, P)
    J = {k: v for k, v in E.items() if k != 'keys'}
    J['parts'] = {r: dict(pattern=p['pattern'], x=p['x'], y=p['y'], rot=p['rot'], layer=p['layer'], new=r in NEW) for r, p in {**NEW, **MOVE}.items()}
    J['dots'] = {'J1': list(J1_DOT_NEW), 'X5': [round(v, 4) for v in world(X5_DOT[0], X5_DOT[1], NEW['X5'])]}
    J['bodies'] = {r: [round(v, 4) for v in wbox(BODY[NEW[r]['pattern']], NEW[r])] + [BODY[NEW[r]['pattern']][4]] for r in ORDER_NEW}
    J['gone_nets'], J['inputs'] = GONE, {n: md5(os.path.join(STEMMA, n)) for n in PINS}
    with open(os.path.join(HERE, 'expected.json'), 'w', newline='\n') as f:
        json.dump(J, f, indent=1)
    emit_remove(E)
    emit_place(E)
    emit_copper(E, P)
    emit_title(E, B)
    emit_conn()
    emit_check(E, B)
    print('via classes', E['via_classes'], 'sites', len(E['sites']), 'pads', len(E['new']), 'totals', E['totals'])


if __name__ == '__main__':
    main()

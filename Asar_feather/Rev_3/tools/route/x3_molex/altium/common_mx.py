"""Shared parts of the X3 = Molex 503398-1892 Altium script emitters (Asar Feather Rev 3): plan loading, the derived
placement data, the proven DelphiScript blocks and the writer. Imported by the emit_*.py files; runs nothing itself.

Every Pascal block here is copied from a script that ran in Altium 26.11.1 on this board family, with only names, texts
and numbers changed (pas_check_mx.py proves each identifier against those scripts):
  TargetPath / EndsWithTarget / GuardBoard   FabB5_Title.pas (path built from Chr(92), must END the focused path)
  Fail, RotOff, FmtXY, CompAt                AsarX3Place_R3.pas
No backslash, no absolute path, no CR and no non-ASCII byte is ever written into a script (asserted in write()).
"""
import hashlib
import json
import math
import os
import struct
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
MX = os.path.dirname(HERE)
ROUTE = os.path.dirname(MX)
TOOLS = os.path.dirname(ROUTE)
REV = os.path.dirname(TOOLS)
sys.path[:0] = [HERE, MX, os.path.join(ROUTE, 'mount_fix')]
import pattern as P  # noqa: E402

BS = chr(92)
DATE = '2026-12-16'
PATTERN = 'MOLEX-503398-1892'
BASE_PCB = os.path.join(REV, '..', 'Rev_2', 'Asar_feather.PrjPcb', 'asar_feather.PcbDoc')  # Rev 3's start, md5 9f45232b
LAYER = {'Top Layer': 'eTopLayer', 'L2-GND': 'eMidLayer3', 'L3-SIG': 'eMidLayer1', 'L4-SIG': 'eMidLayer2',
         'L5-VCC3V3': 'eMidLayer4', 'Bottom Layer': 'eBottomLayer'}
STACK = list(LAYER)
ECO_ORG = (44.0750, 11.4549)                   # X3 after the ECO footprint swap: the Hirose's stored origin
ROT = 270.0
NAMES = {'lib': 'AsarLibMolex_MX1.pas', 'place': 'AsarX3Place_MX1.pas', 'body': 'AsarX3Body_MX1.pas',
         'copper': 'FeatherCopper_X3Molex_MX1.pas', 'keepout': 'AsarX3Keepout_MX1.pas', 'conn': 'AsarRebuildConn_MX1.pas'}
PROC = {'lib': 'DrawMolexMX1', 'place': 'PlaceX3MolexMX1', 'body': 'X3BodyMX1', 'copper': 'CopperX3MolexMX1',
        'keepout': 'X3KeepoutMX1', 'conn': 'RebuildConnMX1'}
U = 2.54e-6                                                          # PcbDoc unit (1e-4 mil) in mm


def load(d, n):
    with open(os.path.join(d, n)) as f:
        return json.load(f)


def f4(v):
    return '%.4f' % (v + 0.0 if abs(v) > 5e-5 else 0.0)


def pstr(s):
    return "'" + s.replace("'", "''") + "'"


def txy(p):
    return '(%s, %s)' % (f4(p[0]), f4(p[1]))


# --------------------------------------------------------------------------------------------- footprint <-> board map
def fp_pads():
    """footprint frame, as the DM3D-SF: origin = body centre, mouth -Y, pin 1 at +X: name -> (x0, y0, x1, y1)"""
    return {n: fp_box(b) for n, b in P.PADS.items()}


def fp_box(b):
    """pattern box (px0, py0, px1, py1) -> footprint box: x = 6.83 - px, y = py - 6.525"""
    return tuple(round(v, 4) for v in (6.83 - b[2], b[1] - 6.525, 6.83 - b[0], b[3] - 6.525))


def org(des):
    return (round(des['xf'] - 7.025, 4), round(des['yc'], 4))


def to_board(o, x, y):
    """footprint point -> board point for a Bottom part at rotation 270 (checked on the DM3D-SF's own pads)"""
    return (o[0] - y, o[1] - x)


def to_fp(o, x, y):
    return (o[1] - y, o[0] - x)


# ---------------------------------------------------------------------------------------------------- 3D body decode
def board_bodies(path=BASE_PCB):
    """[(ref, layer id, (x0, y0, x1, y1), height mm, projection)] of every component body of a PcbDoc (read-only)"""
    import silk_decode as SD
    d = SD.load(path)
    comps = [SD.kv(r) for r in SD.split_ascii(d['Components6/Data'])]
    out = []
    for _, (s,) in SD.split_bin(d['ComponentBodies6/Data'], 1):
        ci = struct.unpack_from('<H', s, 7)[0]
        m = struct.unpack_from('<I', s, 18)[0]
        t = SD.kv(s[22:22 + m])
        j = 22 + m
        nv = struct.unpack_from('<I', s, j)[0]
        pts = [struct.unpack_from('<2d', s, j + 4 + 16 * q) for q in range(nv)]
        xs, ys = [p[0] * U for p in pts], [p[1] * U for p in pts]
        out.append((None if ci == 0xFFFF else comps[ci]['SOURCEDESIGNATOR'], s[0], (min(xs), min(ys), max(xs), max(ys)),
                    SD.mil(t.get('OVERALLHEIGHT', '0mil')), t.get('BODYPROJECTION')))
    return out


# --------------------------------------------------------------------------------------------------------- plan data
class Plan(object):
    """design.json + plan.json of one plan folder, with the FROM / TO data the place script needs"""

    def __init__(self, d, pcb=BASE_PCB):
        self.dir = os.path.abspath(d)
        self.name = os.path.basename(self.dir)
        self.des, self.plan = load(d, 'design.json'), load(d, 'plan.json')
        self.base = load(MX, 'model_base.json')
        self.comps = {c['ref']: c for c in load(MX, 'comps_base.json')['comps']}
        self.org = org(self.des)
        self.B = P.board(self.des['xf'], self.des['yc'])
        bodies = {}
        for ref, lay, box, h, proj in board_bodies(pcb):
            bodies.setdefault(ref, []).append((lay, box, h, proj))
        self.x3_from, self.x3_to = {}, {}
        for n, (x0, y0, x1, y1) in fp_pads().items():
            c = ((x0 + x1) / 2, (y0 + y1) / 2)
            self.x3_from[n] = to_board(ECO_ORG, *c)
            self.x3_to[n] = to_board(self.org, *c)
            b = self.B['pads'][n]                     # the same centre as pattern.board / the harness model, within 1e-4
            assert max(abs(self.x3_to[n][0] - (b[0] + b[2]) / 2), abs(self.x3_to[n][1] - (b[1] + b[3]) / 2)) < 1.1e-4, n
        self.moves = []
        for ref in sorted(self.des['moves']):
            self.moves.append(self._move(ref, self.des['moves'][ref], bodies))
        r, a = self.plan['remove'], self.plan['tracks']
        assert not any(self.same_track(x, y) for x in r for y in a), 'a track is both removed and added (drop both lines)'
        assert not any(self.same_via(x, y) for x in self.plan['remove_vias'] for y in self.plan['vias']), \
            'a via is both removed and added (drop both lines from the plan)'
        for lst, same in ((r, self.same_track), (a, self.same_track), (self.plan['remove_vias'], self.same_via),
                          (self.plan['vias'], self.same_via)):
            for i, x in enumerate(lst):
                assert not any(same(x, y) for y in lst[i + 1:]), ('listed twice', x)

    @staticmethod
    def same_track(a, b, e=0.0041):
        if a['net'] != b['net'] or a['layer'] != b['layer'] or abs(a['w'] - b['w']) > e:
            return False
        p = (a['x1'], a['y1'], a['x2'], a['y2'])
        return any(max(abs(u - v) for u, v in zip(p, q)) < e for q in
                   ((b['x1'], b['y1'], b['x2'], b['y2']), (b['x2'], b['y2'], b['x1'], b['y1'])))

    @staticmethod
    def ends(v):
        return (v['span'][0], v['span'][-1]) if 'span' in v else (v['from'], v['to'])

    @classmethod
    def same_via(cls, a, b, e=0.0041):
        return (a['net'] == b['net'] and abs(a['x'] - b['x']) < e and abs(a['y'] - b['y']) < e and
                cls.ends(a) == cls.ends(b) and abs(a['hole'] - b['hole']) < e and abs(a['size'] - b['size']) < e)

    def _move(self, ref, mv, bodies):
        ps = {p['pad']: p for p in self.base['pads'] if p['ref'] == ref}
        assert set(ps) == set(mv['pads']), (ref, sorted(ps), sorted(mv['pads']))
        c = self.comps[ref]
        fr = {n: (p['x'], p['y']) for n, p in ps.items()}
        to = {n: tuple(mv['pads'][n]) for n in ps}
        a, b = max(((m, n) for m in sorted(ps) for n in sorted(ps) if m < n),
                   key=lambda t: math.hypot(fr[t[0]][0] - fr[t[1]][0], fr[t[0]][1] - fr[t[1]][1]))
        o = (fr[b][0] - fr[a][0], fr[b][1] - fr[a][1])
        n = (to[b][0] - to[a][0], to[b][1] - to[a][1])
        R = [lambda x, y: (x, y), lambda x, y: (-y, x), lambda x, y: (-x, -y), lambda x, y: (y, -x)]
        q = [i for i in range(4) if max(abs(u - v) for u, v in zip(R[i](*o), n)) < 0.002]
        assert len(q) == 1, '%s: pads %s-%s are not a quarter turn of the base part' % (ref, a, b)
        rot = R[q[0]]

        def tr(x, y):
            u = rot(x - fr[a][0], y - fr[a][1])
            return (to[a][0] + u[0], to[a][1] + u[1])
        for pn in ps:
            assert max(abs(u - v) for u, v in zip(tr(*fr[pn]), to[pn])) < 0.0015, '%s-%s is not a rigid move' % (ref, pn)
        bl = bodies.get(ref, [])
        assert len(bl) == 1 and bl[0][0] == 69, '%s: %d bodies, expected one on Mechanical 13' % (ref, len(bl))
        box = bl[0][1]
        k = [tr(box[0], box[1]), tr(box[2], box[3])]
        box2 = (min(k[0][0], k[1][0]), min(k[0][1], k[1][1]), max(k[0][0], k[1][0]), max(k[0][1], k[1][1]))
        return {'ref': ref, 'pattern': c['pattern'], 'bottom': c['layer'] == 'BOTTOM', 'rot0': c['rot'] % 360,
                'rot1': round((c['rot'] + 90 * q[0]) % 360, 3), 'q': q[0], 'nets': {pn: p['net'] for pn, p in ps.items()},
                'from': fr, 'to': to, 'orient': (a, b), 'box0': box, 'box1': box2, 'why': mv.get('why', '')}


# ----------------------------------------------------------------------------------------------------- Pascal blocks
def target_fn(leaf):
    return ['{ the tail of the only path this script accepts; Chr(92) is the path separator }',
            'Function TargetPath : String;',
            'Var',
            '    S : String;',
            'Begin',
            '    S := Chr(92);',
            "    Result := S + 'Asar_feather' + S + 'Rev_3' + S + 'Asar_feather.PrjPcb' + S + '%s';" % leaf,
            'End;',
            '',
            'Function EndsWithTarget(P : String) : Boolean;',
            'Var',
            '    tail, full : String;',
            'Begin',
            '    tail := UpperCase(TargetPath);',
            '    full := UpperCase(P);',
            '    Result := (Length(full) >= Length(tail)) And (Copy(full, Length(full) - Length(tail) + 1, Length(tail)) = tail);',
            'End;',
            '']


GUARD_FN = ['Function GuardBoard(Who : String) : IPCB_Board;',
            'Var',
            '    Doc : IDocument;',
            'Begin',
            '    Result := Nil;',
            '    Doc := GetWorkspace.DM_FocusedDocument;',
            '    If Doc = Nil Then',
            '    Begin',
            "        ShowMessage('Refusing (' + Who + '): no document is focused; nothing changed.');",
            '        Exit;',
            '    End;',
            '    If Not EndsWithTarget(Doc.DM_FullPath) Then',
            '    Begin',
            "        ShowMessage('Refusing (' + Who + '): the focused document is ' + Doc.DM_FullPath + '; its path must end in ' +",
            "            TargetPath + '. Nothing changed.');",
            '        Exit;',
            '    End;',
            '    Result := PCBServer.GetCurrentPCBBoard;',
            '    If Result = Nil Then',
            '    Begin',
            "        ShowMessage('Refusing (' + Who + '): no PCB board is current; nothing changed.');",
            '        Exit;',
            '    End;',
            '    If Not EndsWithTarget(Result.FileName) Then',
            '    Begin',
            "        ShowMessage('Refusing (' + Who + '): the current board is ' + Result.FileName + ', not ' + TargetPath + '; nothing changed.');",
            '        Result := Nil;',
            '        Exit;',
            '    End;',
            'End;',
            '']

FAIL_FN = ['Procedure Fail(S : String);',
           'Begin',
           '    NBad := NBad + 1;',
           '    If NBad <= 30 Then Report := Report + S + #13#10;',
           'End;',
           '']

FMT_FN = ['Function FmtXY(X, Y : Double) : String;',
          'Begin',
          "    Result := '(' + FormatFloat('0.0000', X) + ', ' + FormatFloat('0.0000', Y) + ')';",
          'End;',
          '']

ROT_FN = ['Function RotOff(A, B : Double) : Double;',
          'Var',
          '    d : Double;',
          'Begin',
          '    d := A - B;',
          '    While d < 0 Do d := d + 360;',
          '    While d >= 360 Do d := d - 360;',
          '    If d > 180 Then d := 360 - d;',
          '    Result := d;',
          'End;',
          '']

COMPAT_FN = ['{ True when Ref is the footprint Pat on the Bottom, its origin at (X, Y) within Tol and its rotation Rot }',
             'Function CompAt(Ref, Pat : String; Rot, X, Y, Tol : Double) : Boolean;',
             'Var',
             '    C : IPCB_Component;',
             '    cx, cy : Double;',
             'Begin',
             '    Result := False;',
             '    C := Brd.GetPcbComponentByRefDes(Ref);',
             '    If C = Nil Then Exit;',
             '    If C.Pattern <> Pat Then Exit;',
             '    If C.Layer <> eBottomLayer Then Exit;',
             '    cx := CoordToMMs(C.X - Brd.XOrigin);',
             '    cy := CoordToMMs(C.Y - Brd.YOrigin);',
             '    If (Abs(cx - X) > Tol) Or (Abs(cy - Y) > Tol) Then Exit;',
             '    If RotOff(C.Rotation, Rot) > 0.01 Then Exit;',
             '    Result := True;',
             'End;',
             '']

NBODY_FN = ['{ number of 3D bodies part Ref owns; -1 when the part is missing }',
            'Function NBodies(Ref : String) : Integer;',
            'Var',
            '    Cm : IPCB_Component;',
            '    GI : IPCB_GroupIterator;',
            '    O  : IPCB_Primitive;',
            'Begin',
            '    Result := -1;',
            '    Cm := Brd.GetPcbComponentByRefDes(Ref);',
            '    If Cm = Nil Then Exit;',
            '    Result := 0;',
            '    GI := Cm.GroupIterator_Create;',
            '    GI.AddFilter_ObjectSet(MkSet(eComponentBodyObject));',
            '    O := GI.FirstPCBObject;',
            '    While O <> Nil Do',
            '    Begin',
            '        Result := Result + 1;',
            '        O := GI.NextPCBObject;',
            '    End;',
            '    Cm.GroupIterator_Destroy(GI);',
            'End;',
            '']

BODYOK_FN = ['{ part Ref owns exactly one 3D body, on Mechanical 13, whose extent is (X0, Y0)-(X1, Y1) within 0.005 mm }',
             'Procedure BodyOk(Ref : String; X0, Y0, X1, Y1 : Double; What : String);',
             'Var',
             '    Cm : IPCB_Component;',
             '    GI : IPCB_GroupIterator;',
             '    O  : IPCB_Primitive;',
             '    R  : TCoordRect;',
             '    nb, ok : Integer;',
             '    got : String;',
             'Begin',
             '    Cm := Brd.GetPcbComponentByRefDes(Ref);',
             '    If Cm = Nil Then',
             '    Begin',
             "        Fail(What + ' ' + Ref + ' missing');",
             '        Exit;',
             '    End;',
             '    nb := 0;',
             '    ok := 0;',
             "    got := '';",
             '    GI := Cm.GroupIterator_Create;',
             '    GI.AddFilter_ObjectSet(MkSet(eComponentBodyObject));',
             '    O := GI.FirstPCBObject;',
             '    While O <> Nil Do',
             '    Begin',
             '        nb := nb + 1;',
             '        R := O.BoundingRectangle;',
             "        got := got + ' ' + FmtXY(CoordToMMs(R.Left - Brd.XOrigin), CoordToMMs(R.Bottom - Brd.YOrigin)) + '-' +",
             '               FmtXY(CoordToMMs(R.Right - Brd.XOrigin), CoordToMMs(R.Top - Brd.YOrigin));',
             '        If (Abs(CoordToMMs(R.Left - Brd.XOrigin) - X0) <= 0.005) And (Abs(CoordToMMs(R.Bottom - Brd.YOrigin) - Y0) <= 0.005) And',
             '           (Abs(CoordToMMs(R.Right - Brd.XOrigin) - X1) <= 0.005) And (Abs(CoordToMMs(R.Top - Brd.YOrigin) - Y1) <= 0.005) And',
             '           (O.Layer = eMechanical13) Then ok := ok + 1;',
             '        O := GI.NextPCBObject;',
             '    End;',
             '    Cm.GroupIterator_Destroy(GI);',
             '    If (nb <> 1) Or (ok <> 1) Then',
             "        Fail(What + ' ' + Ref + ' owns ' + IntToStr(nb) + ' body/bodies,' + got + '; expected one Mechanical-13 body ' +",
             "             FmtXY(X0, Y0) + '-' + FmtXY(X1, Y1));",
             'End;',
             '']

PADINFO_FN = ['{ number of pads named PN on part D (1 expected); X, Y, Net and OnBot of the last one }',
              'Function PadInfo(D, PN : String; Var X, Y : Double; Var Net : String; Var OnBot : Boolean) : Integer;',
              'Var',
              '    C  : IPCB_Component;',
              '    It : IPCB_GroupIterator;',
              '    P  : IPCB_Pad;',
              'Begin',
              '    Result := 0;',
              '    C := Brd.GetPcbComponentByRefDes(D);',
              '    If C = Nil Then Exit;',
              '    It := C.GroupIterator_Create;',
              '    It.AddFilter_ObjectSet(MkSet(ePadObject));',
              '    P := It.FirstPCBObject;',
              '    While P <> Nil Do',
              '    Begin',
              '        If P.Name = PN Then',
              '        Begin',
              '            X := CoordToMMs(P.X - Brd.XOrigin);',
              '            Y := CoordToMMs(P.Y - Brd.YOrigin);',
              "            Net := '';",
              '            If P.Net <> Nil Then Net := P.Net.Name;',
              '            OnBot := (P.Layer = eBottomLayer);',
              '            Result := Result + 1;',
              '        End;',
              '        P := It.NextPCBObject;',
              '    End;',
              '    C.GroupIterator_Destroy(It);',
              'End;',
              '']

PADOK_FN = ['{ a pad at (X, Y) within Tol, on the Bottom when Bot, with net Net; counts NPadOk when all hold }',
            'Procedure PadOk(Ref, PN, Net : String; X, Y, Tol : Double; Bot : Boolean; What : String);',
            'Var',
            '    px, py : Double;',
            '    pnet : String;',
            '    b : Boolean;',
            '    n : Integer;',
            'Begin',
            '    px := 0;',
            '    py := 0;',
            "    pnet := '';",
            '    b := False;',
            '    n := PadInfo(Ref, PN, px, py, pnet, b);',
            '    If n <> 1 Then',
            '    Begin',
            "        Fail(What + ' ' + Ref + '-' + PN + ' found ' + IntToStr(n) + ' times');",
            '        Exit;',
            '    End;',
            '    If pnet <> Net Then',
            '    Begin',
            "        Fail(What + ' ' + Ref + '-' + PN + ' net is \"' + pnet + '\", expected \"' + Net + '\"');",
            '        Exit;',
            '    End;',
            '    If Not Bot Then b := Not b;',
            '    If (Abs(px - X) > Tol) Or (Abs(py - Y) > Tol) Or (Not b) Then',
            "        Fail(What + ' ' + Ref + '-' + PN + ' is at ' + FmtXY(px, py) + ' or on the wrong side, expected ' + FmtXY(X, Y))",
            '    Else',
            '        NPadOk := NPadOk + 1;',
            'End;',
            '']

NETBY_FN = ['Function NetByName(AName : String) : IPCB_Net;',
            'Var',
            '    It : IPCB_BoardIterator;',
            '    N  : IPCB_Net;',
            'Begin',
            '    Result := Nil;',
            '    It := Brd.BoardIterator_Create;',
            '    It.AddFilter_ObjectSet(MkSet(eNetObject));',
            '    It.AddFilter_LayerSet(AllLayers);',
            '    It.AddFilter_Method(eProcessAll);',
            '    N := It.FirstPCBObject;',
            '    While N <> Nil Do',
            '    Begin',
            '        If N.Name = AName Then Result := N;',
            '        N := It.NextPCBObject;',
            '    End;',
            '    Brd.BoardIterator_Destroy(It);',
            'End;',
            '']


def placed_fn(pl):
    """Function NotPlaced: '' when PlaceX3MolexMX1 has run (X3 and every moved part on their TO pads), else the reason"""
    L = ['{ empty when %s has run: X3 at its final origin and every moved part on its TO pads (0.002 mm) }' % PROC['place'],
         'Function NotPlaced : String;',
         'Var',
         '    ok, want : Integer;',
         'Begin',
         "    Result := '';",
         '    NPadOk := 0;',
         "    If Not CompAt('X3', %s, %.1f, %s, %s, 0.002) Then Result := 'X3 is not the %s at %s rotation %.0f on the Bottom';" % (
             pstr(PATTERN), ROT, f4(pl.org[0]), f4(pl.org[1]), PATTERN, txy(pl.org), ROT)]
    n = 0
    for m in pl.moves:
        for pn in sorted(m['to']):
            n += 1
            L.append("    PadOk(%s, %s, %s, %s, %s, 0.002, %s, 'placed');" % (
                pstr(m['ref']), pstr(pn), pstr(m['nets'][pn]), f4(m['to'][pn][0]), f4(m['to'][pn][1]), m['bottom']))
    L += ['    ok := NPadOk;',
          '    want := %d;' % n,
          "    If ok <> want Then Result := Result + ' ' + IntToStr(ok) + ' of ' + IntToStr(want) + ' pads of the moved parts (%s) are in place';" % (
              ' '.join(m['ref'] for m in pl.moves) or 'none'),
          "    If Result <> '' Then Result := Result + '; run %s (%s) first';" % (PROC['place'], NAMES['place']),
          'End;',
          '']
    return L


def stamp(pl):
    """md5 (first 8) of the plan's two inputs: printed by the emitters and the checkers, so a rebuilt plan is noticed"""
    return ' '.join('%s %s' % (n, hashlib.md5(open(os.path.join(pl.dir, n), 'rb').read()).hexdigest()[:8]) for n in ('design.json', 'plan.json'))


def write(outdir, key, lines):
    """the .pas and its one-file .PrjScr: LF, printable ASCII, no backslash, no line over 250 characters"""
    name, text = NAMES[key], '\n'.join(lines).rstrip('\n') + '\n'
    assert BS not in text, '%s: a backslash would be written' % name
    assert all(c == '\n' or 32 <= ord(c) < 127 for c in text), '%s: non-ASCII or control byte' % name
    long_ = [i for i, l in enumerate(text.split('\n'), 1) if len(l) > 250]
    assert not long_, '%s: lines over 250 characters: %s' % (name, long_[:5])
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, name), 'w', newline='\n') as f:
        f.write(text)
    with open(os.path.join(outdir, name[:-4] + '.PrjScr'), 'w', newline='\n') as f:
        f.write('[Design]\nVersion=1.0\n\n[Document1]\nDocumentPath=%s\n' % name)
    print('wrote %s + .PrjScr (%d lines)' % (name, text.count('\n')))

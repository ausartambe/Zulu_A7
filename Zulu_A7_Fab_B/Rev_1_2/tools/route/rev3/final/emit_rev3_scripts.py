"""emit_rev3_scripts.py -- judge stage 2026-12-10: writes the Fab B Rev 3 placement / body / silk / ratsnest
DelphiScripts into tools/ (NEW names: Altium caches compiled .pas by name). Every number comes from a file:
  prep/base_cur.json  (pads before, md5 bb513e6c)      prep/base_new.json (pads after, md5 b4f2e944)
  prep/moves.json     (origins / rotations)            prep/board_read.json (pattern, side, designator visibility)
  silk/geom_cur.json + silk/geom_raw.json (X2 bodies: body_check.build on base_cur / base_new; text anchors)
  silk/spots.json     (verified silk spots, rev3_silk.py)
    python -B tools/route/rev3/final/emit_rev3_scripts.py [--force]
Writes tools/FabB3_X2Pads, FabB3_Place, FabB3_X2Bodies, FabB3_Silk, FabB3_RebuildConn (.pas + .PrjScr).
Each script refuses unless the focused document's path ENDS WITH
\\Zulu_A7_Fab_B\\Rev_1_2\\Imported zulu_a7.PrjPcb\\zulu_a7_fab_b.PcbDoc (case-insensitive) and checks every
precondition before it changes anything; after the change it re-measures and says DO NOT SAVE on any miss.
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
R3 = os.path.dirname(HERE)
TOOLS = os.path.abspath(os.path.join(R3, '..', '..'))
J = lambda *p: json.load(open(os.path.join(R3, *p)))  # noqa: E731
MD5 = {('prep', 'base_cur.json'): 'bb513e6c', ('prep', 'base_new.json'): 'b4f2e944'}
STAMP = '2026-12-10'
f4 = lambda v: '%.4f' % v  # noqa: E731

GUARD = r"""
Function TargetPath : String;
Var
    S : String;
Begin
    S := Chr(92);
    Result := S + 'Zulu_A7_Fab_B' + S + 'Rev_1_2' + S + 'Imported zulu_a7.PrjPcb' + S + 'zulu_a7_fab_b.PcbDoc';
End;

Function EndsWithTarget(P : String) : Boolean;
Var
    T, U : String;
Begin
    T := UpperCase(TargetPath);
    U := UpperCase(P);
    Result := (Length(U) >= Length(T)) And (Copy(U, Length(U) - Length(T) + 1, Length(T)) = T);
End;

Function GuardBoard(Who : String) : IPCB_Board;
Var
    Doc : IDocument;
Begin
    Result := Nil;
    Doc := GetWorkspace.DM_FocusedDocument;
    If Doc = Nil Then
    Begin
        ShowMessage('Refusing (' + Who + '): no document is focused; nothing changed.');
        Exit;
    End;
    If Not EndsWithTarget(Doc.DM_FullPath) Then
    Begin
        ShowMessage('Refusing (' + Who + '): the focused document is ' + Doc.DM_FullPath + '; its path must end in ' +
            TargetPath + '. Nothing changed.');
        Exit;
    End;
    Result := PCBServer.GetCurrentPCBBoard;
    If Result = Nil Then
    Begin
        ShowMessage('Refusing (' + Who + '): no PCB board is current; nothing changed.');
        Exit;
    End;
    If Not EndsWithTarget(Result.FileName) Then
    Begin
        ShowMessage('Refusing (' + Who + '): the current board is ' + Result.FileName + ', not the Rev 3 board; nothing changed.');
        Result := Nil;
        Exit;
    End;
End;
"""

HELPERS = r"""
Procedure Fail(S : String);
Begin
    NBad := NBad + 1;
    If NBad <= 30 Then Bad := Bad + S + #13#10;
End;

Function RotOff(A, B : Double) : Double;
Var
    d : Double;
Begin
    d := A - B;
    While d < 0 Do d := d + 360;
    While d >= 360 Do d := d - 360;
    If d > 180 Then d := 360 - d;
    Result := d;
End;

Function FmtXY(X, Y : Double) : String;
Begin
    Result := '(' + FormatFloat('0.0000', X) + ', ' + FormatFloat('0.0000', Y) + ')';
End;

Function MX(C : TCoord) : Double;
Begin
    Result := CoordToMMs(C - Brd.XOrigin);
End;

Function MY(C : TCoord) : Double;
Begin
    Result := CoordToMMs(C - Brd.YOrigin);
End;
"""

PADS = r"""
Function FindPad(C : IPCB_Component; PName : String) : IPCB_Pad;
Var
    It : IPCB_GroupIterator;
    P  : IPCB_Pad;
Begin
    Result := Nil;
    It := C.GroupIterator_Create;
    It.AddFilter_ObjectSet(MkSet(ePadObject));
    P := It.FirstPCBObject;
    While P <> Nil Do
    Begin
        If P.Name = PName Then Result := P;
        P := It.NextPCBObject;
    End;
    C.GroupIterator_Destroy(It);
End;

Function PadNameCount(C : IPCB_Component; PName : String) : Integer;
Var
    It : IPCB_GroupIterator;
    P  : IPCB_Pad;
Begin
    Result := 0;
    It := C.GroupIterator_Create;
    It.AddFilter_ObjectSet(MkSet(ePadObject));
    P := It.FirstPCBObject;
    While P <> Nil Do
    Begin
        If P.Name = PName Then Result := Result + 1;
        P := It.NextPCBObject;
    End;
    C.GroupIterator_Destroy(It);
End;

Function PadCount(C : IPCB_Component) : Integer;
Var
    It : IPCB_GroupIterator;
    P  : IPCB_Pad;
Begin
    Result := 0;
    It := C.GroupIterator_Create;
    It.AddFilter_ObjectSet(MkSet(ePadObject));
    P := It.FirstPCBObject;
    While P <> Nil Do
    Begin
        Result := Result + 1;
        P := It.NextPCBObject;
    End;
    C.GroupIterator_Destroy(It);
End;

Function NetOf(P : IPCB_Pad) : String;
Begin
    Result := '';
    If P.Net <> Nil Then Result := P.Net.Name;
End;

{ pad Ref-PName: exactly one pad of that name, on Net, at (X, Y) within Tol }
Function PadOk(Ref, PName, Net : String; X, Y, Tol : Double; Var Why : String) : Boolean;
Var
    C : IPCB_Component;
    P : IPCB_Pad;
Begin
    Result := False;
    Why := '';
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Begin Why := Ref + ' not found'; Exit; End;
    If PadNameCount(C, PName) <> 1 Then Begin Why := Ref + ' has ' + IntToStr(PadNameCount(C, PName)) + ' pads named ' + PName; Exit; End;
    P := FindPad(C, PName);
    If NetOf(P) <> Net Then Begin Why := Ref + '-' + PName + ' net is "' + NetOf(P) + '", expected "' + Net + '"'; Exit; End;
    If (Abs(MX(P.X) - X) > Tol) Or (Abs(MY(P.Y) - Y) > Tol) Then
    Begin
        Why := Ref + '-' + PName + ' is at ' + FmtXY(MX(P.X), MY(P.Y)) + ', expected ' + FmtXY(X, Y);
        Exit;
    End;
    Result := True;
End;

Procedure PrePad(Ref, PName, Net : String; X, Y : Double);
Var
    Why : String;
Begin
    If Not PadOk(Ref, PName, Net, X, Y, 0.002, Why) Then Fail('before: ' + Why);
End;

Procedure VPad(Ref, PName, Net : String; X, Y : Double);
Var
    Why : String;
Begin
    If PadOk(Ref, PName, Net, X, Y, 0.001, Why) Then NPadOk := NPadOk + 1 Else Fail('after: ' + Why);
End;

{ component Ref: footprint, side, origin, rotation (Tol mm / 0.01 deg) }
Function CompOk(Ref, Pat : String; Bot : Boolean; Rot, X, Y, Tol : Double; Var Why : String) : Boolean;
Var
    C : IPCB_Component;
Begin
    Result := False;
    Why := '';
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Begin Why := Ref + ' is not on the board'; Exit; End;
    If C.Pattern <> Pat Then Begin Why := Ref + ' footprint is ' + C.Pattern + ', expected ' + Pat; Exit; End;
    If Bot And (C.Layer <> eBottomLayer) Then Begin Why := Ref + ' is not on the Bottom side'; Exit; End;
    If (Not Bot) And (C.Layer <> eTopLayer) Then Begin Why := Ref + ' is not on the Top side'; Exit; End;
    If (Abs(MX(C.X) - X) > Tol) Or (Abs(MY(C.Y) - Y) > Tol) Then
    Begin
        Why := Ref + ' origin is ' + FmtXY(MX(C.X), MY(C.Y)) + ', expected ' + FmtXY(X, Y);
        Exit;
    End;
    If RotOff(C.Rotation, Rot) > 0.01 Then
    Begin
        Why := Ref + ' rotation is ' + FormatFloat('0.###', C.Rotation) + ', expected ' + FormatFloat('0.###', Rot);
        Exit;
    End;
    Result := True;
End;
"""

TEXTS = r"""
{ free (not in a component) texts on Lay whose text is Txt: NAll anywhere, NAt at anchor (X, Y) and rotation Rot }
Function FreeText(Lay : TLayer; Txt : String; X, Y, Rot, Tol : Double; Var NAt, NAll : Integer) : IPCB_Text;
Var
    It : IPCB_BoardIterator;
    O  : IPCB_Text;
Begin
    Result := Nil;
    NAt := 0;
    NAll := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTextObject));
    It.AddFilter_LayerSet(MkSet(Lay));
    It.AddFilter_Method(eProcessAll);
    O := It.FirstPCBObject;
    While O <> Nil Do
    Begin
        If (Not O.InComponent) And (O.Text = Txt) Then
        Begin
            NAll := NAll + 1;
            If (Abs(MX(O.XLocation) - X) <= Tol) And (Abs(MY(O.YLocation) - Y) <= Tol) And (RotOff(O.Rotation, Rot) < 0.01) Then
            Begin
                Result := O;
                NAt := NAt + 1;
            End;
        End;
        O := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

{ exactly one free Txt on Lay, and it sits at (X, Y) / Rot }
Function OneTextAt(Lay : TLayer; Txt : String; X, Y, Rot, Tol : Double; Var Why : String) : IPCB_Text;
Var
    na, nall : Integer;
Begin
    Why := '';
    Result := FreeText(Lay, Txt, X, Y, Rot, Tol, na, nall);
    If (na <> 1) Or (nall <> 1) Then
    Begin
        Why := 'free text "' + Txt + '": ' + IntToStr(nall) + ' on the layer, ' + IntToStr(na) + ' at ' + FmtXY(X, Y) +
               ' rot ' + FormatFloat('0.#', Rot) + ' (each must be 1)';
        Result := Nil;
    End;
End;

Function BoxStr(T : IPCB_Text) : String;
Var
    R : TCoordRect;
Begin
    R := T.BoundingRectangle;
    Result := 'x ' + FormatFloat('0.000', MX(R.Left)) + '..' + FormatFloat('0.000', MX(R.Right)) + ' y ' +
              FormatFloat('0.000', MY(R.Bottom)) + '..' + FormatFloat('0.000', MY(R.Top));
End;
"""


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def q(s):
    return s.replace("'", "''")


def write(name, header, body, proc):
    pas = os.path.join(TOOLS, name + '.pas')
    if os.path.exists(pas) and '--force' not in sys.argv:
        raise SystemExit('%s exists (use --force to regenerate)' % pas)
    text = header.rstrip() + '\n' + body
    assert 'Procedure %s;' % proc in text
    open(pas, 'w', newline='\n').write(text)
    open(os.path.join(TOOLS, name + '.PrjScr'), 'w', newline='\n').write(
        '[Design]\nVersion=1.0\n\n[Document1]\nDocumentPath=%s.pas\n' % name)
    print('%-22s %5d lines  md5 %s  procedure %s' % (name + '.pas', text.count('\n') + 1, md5(pas)[:8], proc))


def main():
    for p, m in MD5.items():
        assert md5(os.path.join(R3, *p)).startswith(m), p
    cur, new = J('prep', 'base_cur.json'), J('prep', 'base_new.json')
    mv, br, spots = J('prep', 'moves.json'), J('prep', 'board_read.json'), J('silk', 'spots.json')
    gcur, gnew = J('silk', 'geom_cur.json'), J('silk', 'geom_raw.json')
    padc = {(p['ref'], p['pad']): p for p in cur['pads']}
    padn = {(p['ref'], p['pad']): p for p in new['pads']}
    comps = br['components']
    texts = {t['idx']: t for t in gnew['texts']}
    byname = {t['text']: t for t in gnew['texts'] if t['shown'] and t['kind'] == 'free'}
    ST = spots['texts']

    # ------------------------------------------------------------------ FabB3_X2Pads
    x2 = {p['pad']: p for p in mv['x2_pads']}
    for k in ('10', '30'):
        assert padc[('X2', k)]['x'] == x2[k]['from'][0] and abs(padn[('X2', k)]['x'] - x2[k]['to'][0]) < 1e-6
    c7o, c20o = byname['C7'], byname['C20']
    c7n, c20n = ST['C7'], ST['C20']
    hdr = """{ FabB3_X2Pads.pas -- GENERATED %s by tools/route/rev3/final/emit_rev3_scripts.py; do not edit by hand.
  Fab B Rev 3, owner decision: X2 pins 10 (CHAN7) and 30 (CHAN20) go back 10.16 mm west, (36.83, 24.13) -> (26.67, 24.13)
  and (36.83, 1.27) -> (26.67, 1.27), so the header strips become 2x PRPC009SAAN-RC (pins 1-9, 21-29) + 2x PRPC011SAAN-RC
  (10-20, 30-40). Nets stay. The free Top Overlay pin labels follow (verified spots, tools/route/rev3/silk/spots.json):
  C7 (%s, %s) -> (%s, %s) rot 0; C20 (%s, %s) rot 90 -> (%s, %s) rot 0 (row style: 3-character labels at pin x - 0.94,
  as C21). Reverse of Rev 2's FabB_Rev2Pads2.pas.
  RUN FIRST (before FabB3_Place / FabBCopper_Rev3). Refuses unless the Rev 3 board is focused, X2 is ZULU-DIP37 at (0, 0)
  rotation 0 Top, each pad name is unique, both pads sit at x 36.83 on their nets (0.002 mm) and each label is the only
  free text of its name, at its old anchor; nothing changes then. After the move it re-measures pads (0.001 mm) and
  labels (0.002 mm); a miss is DO NOT SAVE (close without saving, reopen). Procedure X2Pads3. }
""" % (STAMP, f4(c7o['x']), f4(c7o['y']), f4(c7n['x']), f4(c7n['y']), f4(c20o['x']), f4(c20o['y']), f4(c20n['x']), f4(c20n['y']))
    pre = ''.join("    PrePad('X2', '%s', '%s', %s, %s);\n" % (k, x2[k]['net'], f4(x2[k]['from'][0]), f4(x2[k]['from'][1])) for k in ('10', '30'))
    post = ''.join("    VPad('X2', '%s', '%s', %s, %s);\n" % (k, x2[k]['net'], f4(x2[k]['to'][0]), f4(x2[k]['to'][1])) for k in ('10', '30'))
    body = """
Var
    Brd    : IPCB_Board;
    Bad    : String;
    NBad   : Integer;
    NPadOk : Integer;
""" + GUARD + HELPERS + PADS + TEXTS + """
Procedure X2Pads3;
Var
    Cm : IPCB_Component;
    P10, P30 : IPCB_Pad;
    T7, T20 : IPCB_Text;
    D : TCoord;
    Why : String;
Begin
    Brd := GuardBoard('X2Pads3');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    NPadOk := 0;
    If Not CompOk('X2', 'ZULU-DIP37', False, 0, 0.0000, 0.0000, 0.002, Why) Then Fail('before: ' + Why);
    Cm := Brd.GetPcbComponentByRefDes('X2');
    If Cm <> Nil Then
        If PadCount(Cm) <> 40 Then Fail('before: X2 has ' + IntToStr(PadCount(Cm)) + ' pads, expected 40');
""" + pre + """    T7 := OneTextAt(eTopOverlay, 'C7', %s, %s, 0, 0.01, Why);
    If T7 = Nil Then Fail('before: ' + Why);
    T20 := OneTextAt(eTopOverlay, 'C20', %s, %s, %s, 0.01, Why);
    If T20 = Nil Then Fail('before: ' + Why);
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing (X2Pads3): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad);
        Exit;
    End;

    P10 := FindPad(Cm, '10');
    P30 := FindPad(Cm, '30');
    D := MMsToCoord(10.16);
    PCBServer.PreProcess;
    Try
        P10.BeginModify; P10.MoveByXY(-D, 0); P10.EndModify;
        P30.BeginModify; P30.MoveByXY(-D, 0); P30.EndModify;
        T7.BeginModify;
        T7.MoveToXY(Brd.XOrigin + MMsToCoord(%s), Brd.YOrigin + MMsToCoord(%s));
        T7.EndModify;
        T20.BeginModify;
        T20.Rotation := 0;
        T20.MoveToXY(Brd.XOrigin + MMsToCoord(%s), Brd.YOrigin + MMsToCoord(%s));
        T20.EndModify;
        T7.GraphicallyInvalidate;
        T20.GraphicallyInvalidate;
    Finally
        PCBServer.PostProcess;
    End;
    Brd.ViewManager_FullUpdate;

""" % (f4(c7o['x']), f4(c7o['y']), f4(c20o['x']), f4(c20o['y']), '%.1f' % c20o['rot'],
       f4(c7n['x']), f4(c7n['y']), f4(c20n['x']), f4(c20n['y'])) + post + """    If OneTextAt(eTopOverlay, 'C7', %s, %s, 0, 0.002, Why) = Nil Then Fail('after: ' + Why);
    If OneTextAt(eTopOverlay, 'C20', %s, %s, 0, 0.002, Why) = Nil Then Fail('after: ' + Why);
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE: ' + IntToStr(NBad) + ' check(s) failed after the move (' + IntToStr(NPadOk) +
            ' of 2 pads in place). Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad)
    Else
        ShowMessage('X2Pads3 OK: X2-10 and X2-30 at x 26.67 (0.001 mm, nets kept); C7 ' + BoxStr(T7) + ', C20 ' + BoxStr(T20) +
            ' (expected ink C7 %s, C20 %s). Next: FabB3_Place.');
End;
""" % (f4(c7n['x']), f4(c7n['y']), f4(c20n['x']), f4(c20n['y']),
       ' '.join(f4(v) for v in c7n['ink_box']), ' '.join(f4(v) for v in c20n['ink_box']))
    write('FabB3_X2Pads', hdr, body, 'X2Pads3')

    # ------------------------------------------------------------------ FabB3_Place
    order = ['X1', 'X4', 'LD6', 'R136', 'R84', 'R86']
    M = mv['components']
    for r in order:
        c = comps[r]
        assert abs(c['x'] - M[r]['from'][0]) < 1e-6 and abs(c['y'] - M[r]['from'][1]) < 1e-6 and c['rot'] == M[r]['rot_from']
        assert c['nameon'] == 'FALSE', r
    lines_pre, lines_post, npads = [], [], 0
    for r in order:
        c = comps[r]
        bot = c['layer'] == 'BOTTOM'
        pads = sorted([p for (rr, _), p in padc.items() if rr == r], key=lambda p: p['pad'])
        lines_pre.append("    If Not CompOk('%s', '%s', %s, %s, %s, %s, 0.002, Why) Then Fail('before: ' + Why);"
                         % (r, c['pattern'], 'True' if bot else 'False', '%.1f' % c['rot'], f4(c['x']), f4(c['y'])))
        lines_pre.append("    PreHidden('%s', %d);" % (r, len(pads)))
        for p in pads:
            lines_pre.append("    PrePad('%s', '%s', '%s', %s, %s);" % (r, p['pad'], q(p['net']), f4(p['x']), f4(p['y'])))
            n = padn[(r, p['pad'])]
            assert n['net'] == p['net']
            lines_post.append("    VPad('%s', '%s', '%s', %s, %s);" % (r, p['pad'], q(n['net']), f4(n['x']), f4(n['y'])))
            npads += 1
    place = []
    for r in ('X1', 'X4', 'LD6'):
        assert not M[r]['rotates']
        place.append("        PlaceXY('%s', %s, %s);" % (r, f4(M[r]['to'][0]), f4(M[r]['to'][1])))
    for r in ('R136', 'R84', 'R86'):
        bot = M[r]['layer'] == 'BOTTOM'
        p1, p2 = padn[(r, '1')], padn[(r, '2')]
        place.append("        PlaceR('%s', %s, %s, %s, %s, %s, %s, %s, %s);" % (
            r, 'True' if bot else 'False', '%.1f' % M[r]['rot_to'], f4(M[r]['to'][0]), f4(M[r]['to'][1]),
            f4(p1['x']), f4(p1['y']), f4(p2['x']), f4(p2['y'])))
    post_comp = []
    for r in ('X1', 'X4', 'LD6'):
        c = comps[r]
        post_comp.append("    If Not CompOk('%s', '%s', False, %s, %s, %s, 0.002, Why) Then Fail('after: ' + Why);"
                         % (r, c['pattern'], '%.1f' % M[r]['rot_to'], f4(M[r]['to'][0]), f4(M[r]['to'][1])))
    for r in ('R136', 'R84', 'R86'):
        post_comp.append("    PostOrigin('%s', %s, %s);" % (r, f4(M[r]['to'][0]), f4(M[r]['to'][1])))
    desc = '; '.join('%s %s (%s, %s) rot %g -> (%s, %s) rot %g' % (r, comps[r]['layer'].title(), f4(M[r]['from'][0]),
                     f4(M[r]['from'][1]), M[r]['rot_from'], f4(M[r]['to'][0]), f4(M[r]['to'][1]), M[r]['rot_to']) for r in order)
    import textwrap
    desc = '\n  '.join(textwrap.wrap(desc + '.', 116))
    hdr = """{ FabB3_Place.pas -- GENERATED %s by tools/route/rev3/final/emit_rev3_scripts.py; do not edit by hand.
  Fab B Rev 3 placement (owner decisions; tools/route/rev3/prep/moves.json):
  %s
  X1 / X4 / LD6 are pure translations (component origin set, rotation kept, FabB_X3Place PlaceXY pattern). R136 / R84 /
  R86 also rotate: FabB_SyncPlace PlaceR pattern -- set the rotation, then the origin, and accept it only when pads 1 and
  2 land on the planned pads within 0.001 mm, trying +90 steps (a Bottom part's rotation sense is mirrored).
  Placement moves component primitives only (pads, X4 outline, LD6 cathode dot, bodies, hidden designators); free
  copper stays, so the released copper (prep/base_cur.json) is what FabBCopper_Rev3 expects next.
  RUN SECOND (after FabB3_X2Pads, before FabBCopper_Rev3). Preconditions (nothing moves unless all hold): each part's
  footprint, side, origin and rotation (0.002 mm), its designator AND comment hidden (the silk plan assumes it), its pad
  count, and every pad's name (unique), net and place (0.002 mm). After: all %d pads re-measured against
  prep/base_new.json (0.001 mm) and the six origins (0.002 mm); a miss is DO NOT SAVE. Procedure Place3. }
""" % (STAMP, desc, npads)
    body = """
Var
    Brd    : IPCB_Board;
    Bad    : String;
    NBad   : Integer;
    NPadOk : Integer;
    Info   : String;
""" + GUARD + HELPERS + PADS + """
Procedure PreHidden(Ref : String; NP : Integer);
Var
    C : IPCB_Component;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Exit;
    If C.NameOn Then Fail('before: ' + Ref + ' designator is shown (the Rev 3 silk plan assumes it hidden)');
    If C.CommentOn Then Fail('before: ' + Ref + ' comment is shown (the Rev 3 silk plan assumes it hidden)');
    If PadCount(C) <> NP Then Fail('before: ' + Ref + ' has ' + IntToStr(PadCount(C)) + ' pads, expected ' + IntToStr(NP));
End;

Procedure PlaceXY(Ref : String; X, Y : Double);
Var
    C : IPCB_Component;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    C.BeginModify;
    C.X := Brd.XOrigin + MMsToCoord(X);
    C.Y := Brd.YOrigin + MMsToCoord(Y);
    C.EndModify;
End;

Procedure PlaceAt(Ref : String; Rot, X, Y : Double);
Var
    C : IPCB_Component;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    C.BeginModify;
    C.Rotation := Rot;
    C.EndModify;
    C.BeginModify;
    C.X := Brd.XOrigin + MMsToCoord(X);
    C.Y := Brd.YOrigin + MMsToCoord(Y);
    C.EndModify;
End;

Function PadAt(Ref, PName : String; X, Y : Double) : Boolean;
Var
    C : IPCB_Component;
    P : IPCB_Pad;
Begin
    Result := False;
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Exit;
    P := FindPad(C, PName);
    If P = Nil Then Exit;
    If (Abs(MX(P.X) - X) <= 0.001) And (Abs(MY(P.Y) - Y) <= 0.001) Then Result := True;
End;

{ FabB_SyncPlace PlaceR: the side never changes here (each part stays on its side; checked before) }
Procedure PlaceR(Ref : String; Bot : Boolean; Rot, X, Y, X1, Y1, X2, Y2 : Double);
Var
    k : Integer;
    ok : Boolean;
    r : Double;
Begin
    ok := False;
    k := 0;
    While (Not ok) And (k < 4) Do
    Begin
        r := Rot + 90 * k;
        While r >= 360 Do r := r - 360;
        PlaceAt(Ref, r, X, Y);
        ok := PadAt(Ref, '1', X1, Y1) And PadAt(Ref, '2', X2, Y2);
        k := k + 1;
    End;
    If Not ok Then
        Fail('after: ' + Ref + ' pads 1/2 do not land on ' + FmtXY(X1, Y1) + ' / ' + FmtXY(X2, Y2) + ' at any rotation')
    Else
        Info := Info + Ref + ' rotation ' + FormatFloat('0.#', r) + '; ';
End;

Procedure PostOrigin(Ref : String; X, Y : Double);
Var
    C : IPCB_Component;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    If (Abs(MX(C.X) - X) > 0.002) Or (Abs(MY(C.Y) - Y) > 0.002) Then
        Fail('after: ' + Ref + ' origin is ' + FmtXY(MX(C.X), MY(C.Y)) + ', expected ' + FmtXY(X, Y));
End;

Procedure Place3;
Var
    Why : String;
Begin
    Brd := GuardBoard('Place3');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    NPadOk := 0;
    Info := '';
    If CompOk('X1', '%s', False, 0, %s, %s, 0.002, Why) Then
    Begin
        ShowMessage('Place3: X1 is already at %s; nothing changed (was this script run before?).');
        Exit;
    End;
    If Not PadOk('X2', '10', 'CHAN7', 26.6700, 24.1300, 0.002, Why) Then Fail('before: run FabB3_X2Pads first -- ' + Why);
    If Not PadOk('X2', '30', 'CHAN20', 26.6700, 1.2700, 0.002, Why) Then Fail('before: run FabB3_X2Pads first -- ' + Why);
%s
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing (Place3): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad);
        Exit;
    End;

    PCBServer.PreProcess;
    Try
%s
    Finally
        PCBServer.PostProcess;
    End;
    Brd.ViewManager_FullUpdate;

%s
%s
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE: ' + IntToStr(NBad) + ' check(s) failed after the moves (' + IntToStr(NPadOk) +
            ' of %d pads in place). Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad)
    Else
        ShowMessage('Place3 OK: X1 +2.54, X4 +2.00, LD6, R136, R84, R86 placed; %d of %d pads within 0.001 mm of ' +
            'prep/base_new.json (' + Info + '). Next: FabBCopper_Rev3 (PlaceRev3). Save only after the whole sequence.');
End;
""" % (comps['X1']['pattern'], f4(M['X1']['to'][0]), f4(M['X1']['to'][1]), '(%s, %s)' % (f4(M['X1']['to'][0]), f4(M['X1']['to'][1])),
       '\n'.join(lines_pre), '\n'.join(place), '\n'.join(lines_post), '\n'.join(post_comp), npads, npads, npads)
    write('FabB3_Place', hdr, body, 'Place3')

    # ------------------------------------------------------------------ FabB3_X2Bodies
    old = gcur['bodies']['Bottom']
    newb = gnew['bodies']['Bottom']
    oldk = ['X2[1-10]', 'X2[11-20]', 'X2[21-30]', 'X2[31-40]']
    newk = ['X2[1-9]', 'X2[10-20]', 'X2[21-29]', 'X2[30-40]']
    ob = [old[k][0] for k in oldk]
    nb = [newb[k][0] for k in newk]
    assert all(len(old[k]) == 1 for k in oldk) and all(len(newb[k]) == 1 for k in newk)
    hdr = """{ FabB3_X2Bodies.pas -- GENERATED %s by tools/route/rev3/final/emit_rev3_scripts.py; do not edit by hand.
  Fab B Rev 3: X2's four bottom header-housing bodies follow the new strips (pins 10 / 30 moved 10.16 mm west):
    old (Rev 2, FabB_SyncBodies)            new (body_check.build on prep/base_new.json)
%s
  each extruded 2.70 mm, Mechanical 13, projected Bottom, standoff 0, colour $808080 (FabB_SyncBodies AddBody).
  RUN after FabB3_X2Pads (X2-10 / X2-30 must already be at x 26.67). X2 owns exactly the 4 old bodies (bounding box
  within 0.02 mm, each once) -> all 4 removed, the 4 new added; already the 4 new -> nothing changed; anything else ->
  refuses. Re-counts after (4 bodies, each new box once, all projected Bottom); a miss is DO NOT SAVE.
  Procedure X2Bodies3. }
""" % (STAMP, '\n'.join('    %-10s x %s..%s y %s..%s      %-10s x %s..%s y %s..%s' % (
        oldk[i], f4(ob[i][0]), f4(ob[i][2]), f4(ob[i][1]), f4(ob[i][3]), newk[i], f4(nb[i][0]), f4(nb[i][2]), f4(nb[i][1]), f4(nb[i][3]))
        for i in range(4)))
    oldcalls = '\n'.join("    na := na + BoxCount('X2', %s, %s, %s, %s, False);" % tuple(f4(v) for v in b) for b in ob)
    newcalls = '\n'.join("    nn := nn + BoxCount('X2', %s, %s, %s, %s, False);" % tuple(f4(v) for v in b) for b in nb)
    newone = '\n'.join("    If BoxCount('X2', %s, %s, %s, %s, True) <> 1 Then Fail('after: new body x %s..%s y %s..%s is not there exactly once, projected Bottom');"
                       % (tuple(f4(v) for v in b) + (f4(b[0]), f4(b[2]), f4(b[1]), f4(b[3]))) for b in nb)
    oldone = '\n'.join("    If BoxCount('X2', %s, %s, %s, %s, False) <> 1 Then Fail('before: old body x %s..%s y %s..%s is not there exactly once');"
                       % (tuple(f4(v) for v in b) + (f4(b[0]), f4(b[2]), f4(b[1]), f4(b[3]))) for b in ob)
    adds = '\n'.join("        AddBody(Cm, %s, %s, %s, %s, 2.700);" % tuple(f4(v) for v in b) for b in nb)
    body = """
Var
    Brd    : IPCB_Board;
    Bad    : String;
    NBad   : Integer;
    NPadOk : Integer;
""" + GUARD + HELPERS + PADS + """
Function BodyTotal(Ref : String) : Integer;
Var
    It : IPCB_BoardIterator;
    B  : IPCB_ComponentBody;
Begin
    Result := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eComponentBodyObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    B := It.FirstPCBObject;
    While B <> Nil Do
    Begin
        If B.InComponent Then
            If B.Component.Name.Text = Ref Then Result := Result + 1;
        B := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

{ bodies of Ref whose bounding box is (X0, Y0)-(X1, Y1) within 0.02 mm (and projected Bottom when NeedBot) }
Function BoxCount(Ref : String; X0, Y0, X1, Y1 : Double; NeedBot : Boolean) : Integer;
Var
    It : IPCB_BoardIterator;
    B  : IPCB_ComponentBody;
    Rc : TCoordRect;
Begin
    Result := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eComponentBodyObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    B := It.FirstPCBObject;
    While B <> Nil Do
    Begin
        If B.InComponent Then
            If B.Component.Name.Text = Ref Then
            Begin
                Rc := B.BoundingRectangle;
                If (Abs(MX(Rc.Left) - X0) < 0.02) And (Abs(MY(Rc.Bottom) - Y0) < 0.02) And (Abs(MX(Rc.Right) - X1) < 0.02) And
                   (Abs(MY(Rc.Top) - Y1) < 0.02) Then
                    If (Not NeedBot) Or (B.BodyProjection = eBoardSide_Bottom) Then Result := Result + 1;
            End;
        B := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

Procedure AddBody(Cm : IPCB_Component; X0, Y0, X1, Y1, H : Double);
Var
    B  : IPCB_ComponentBody;
    Ct : IPCB_Contour;
    Md : IPCB_Model;
Begin
    B := PCBServer.PCBObjectFactory(eComponentBodyObject, eNoDimension, eCreate_Default);
    Ct := PCBServer.PCBContourFactory;
    Ct.AddPoint(Brd.XOrigin + MMsToCoord(X0), Brd.YOrigin + MMsToCoord(Y0));
    Ct.AddPoint(Brd.XOrigin + MMsToCoord(X1), Brd.YOrigin + MMsToCoord(Y0));
    Ct.AddPoint(Brd.XOrigin + MMsToCoord(X1), Brd.YOrigin + MMsToCoord(Y1));
    Ct.AddPoint(Brd.XOrigin + MMsToCoord(X0), Brd.YOrigin + MMsToCoord(Y1));
    B.SetOutlineContour(Ct);
    B.Layer := eMechanical13;
    B.BodyProjection := eBoardSide_Bottom;
    Md := B.ModelFactory_CreateExtruded(0, MMsToCoord(H), $808080);
    B.SetModel(Md);
    Cm.AddPCBObject(B);
    Brd.AddPCBObject(B);
End;

Procedure X2Bodies3;
Var
    Cm   : IPCB_Component;
    It   : IPCB_BoardIterator;
    B    : IPCB_ComponentBody;
    Kill : TInterfaceList;
    i, n, na, nn : Integer;
    Why  : String;
Begin
    Brd := GuardBoard('X2Bodies3');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    NPadOk := 0;
    If Not CompOk('X2', 'ZULU-DIP37', False, 0, 0.0000, 0.0000, 0.002, Why) Then Fail('before: ' + Why);
    If Not PadOk('X2', '10', 'CHAN7', 26.6700, 24.1300, 0.002, Why) Then Fail('before: run FabB3_X2Pads first -- ' + Why);
    If Not PadOk('X2', '30', 'CHAN20', 26.6700, 1.2700, 0.002, Why) Then Fail('before: run FabB3_X2Pads first -- ' + Why);
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing (X2Bodies3): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad);
        Exit;
    End;
    n := BodyTotal('X2');
    na := 0;
    nn := 0;
""" + oldcalls + '\n' + newcalls + """
    If (n = 4) And (nn = 4) Then
    Begin
        ShowMessage('X2Bodies3: X2 already has the four Rev 3 bodies; nothing changed.');
        Exit;
    End;
    If (n <> 4) Or (na <> 4) Then
    Begin
        ShowMessage('Refusing (X2Bodies3): X2 owns ' + IntToStr(n) + ' bodies, ' + IntToStr(na) + ' of them at the Rev 2 boxes ' +
            '(expected 4 and 4); NOTHING was changed.');
        Exit;
    End;
""" + oldone + """
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing (X2Bodies3): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad);
        Exit;
    End;

    Cm := Brd.GetPcbComponentByRefDes('X2');
    Kill := TInterfaceList.Create;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eComponentBodyObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    B := It.FirstPCBObject;
    While B <> Nil Do
    Begin
        If B.InComponent Then
            If B.Component.Name.Text = 'X2' Then Kill.Add(B);
        B := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    PCBServer.PreProcess;
    Try
        For i := 0 To Kill.Count - 1 Do
        Begin
            B := Kill.Items[i];
            Cm.RemovePCBObject(B);
            Brd.RemovePCBObject(B);
        End;
""" + adds + """
    Finally
        PCBServer.PostProcess;
    End;
    Brd.ViewManager_FullUpdate;
    n := BodyTotal('X2');
    If n <> 4 Then Fail('after: X2 owns ' + IntToStr(n) + ' bodies, expected 4');
""" + newone + """
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE: ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad)
    Else
        ShowMessage('X2Bodies3 OK: removed ' + IntToStr(Kill.Count) + ' Rev 2 bodies, added the 4 Rev 3 header housings ' +
            '(1-9, 10-20, 21-29, 30-40; 2.70 mm, Mechanical 13, Bottom). Next: FabB3_Silk.');
    Kill.Free;
End;
"""
    write('FabB3_X2Bodies', hdr, body, 'X2Bodies3')

    # ------------------------------------------------------------------ FabB3_Silk
    T, L, R, C19 = ST['TITLE'], ST['LD6'], ST['REV'], ST['C19']
    told, lold = byname['ZULU A7 2.2'], byname['LD6']
    dot = spots['LD6_dot']
    u2 = spots['U2_NE_corner_delete']
    assert len(u2) == 2
    hdr = """{ FabB3_Silk.pas -- GENERATED %s by tools/route/rev3/final/emit_rev3_scripts.py; do not edit by hand.
  Fab B Rev 3 silkscreen (spots verified by tools/route/rev3/silk/rev3_silk.py; rules 0.254 silk-silk and silk to exposed
  copper, every new spot also >= 0.26 to the mask OPENING; full-board result: 0 findings on the DRC metric):
   - title 'ZULU A7 2.2' (%s, %s) -> 'ZULU A7' at (%s, %s), 1.3 / 0.18 kept: clear of X4's moved outline and MP2
     (ink x %s..%s, y %s..%s; worst %s to %s);
   - NEW Bottom Overlay 'REV 2.6', MIRRORED, 1.0 mm / 0.15 mm stroke font, anchor (%s, %s) rot 0 (a mirrored text's ink
     runs -x from the anchor: x %s..%s, y %s..%s), in the clear lane between the FPGA decoupling rows, off every
     body (worst %s to %s);
   - free 'LD6' label (%s, %s) -> (%s, %s), east of the moved LD6 in its row (worst %s to %s);
   - LD6's cathode dot (an LD6-owned arc, r 0.10 / w 0.20) moved with LD6 onto U2-50: -> (%s, %s), west of LD6-K on the
     LED axis, %s mm from K's copper and nearer K than any other pad;
   - U2's north-east corner L (two U2-owned tracks, (34.75, 19.15)-(35.10, 19.15) and (35.10, 18.80)-(35.10, 19.15))
     would print on R136-1's land: deleted (no trim keeps 0.254). U2 keeps three corners, its pin-1 tick and pin-1 dot;
   - checked, NOT moved: C19 (%s, %s) is legal with X4 at +2.00 (worst %s); C7 / C20 where FabB3_X2Pads put them.
  RUN after FabB3_X2Pads, FabB3_Place (and the copper / body scripts). Refuses unless every item is found exactly once
  at its expected place and the parts are placed; the new text object is fully built (MirrorFlag first) before anything
  on the board changes. After: re-reads every edited object; a miss is DO NOT SAVE. Procedure Silk3. }
""" % (STAMP, f4(told['x']), f4(told['y']), f4(T['x']), f4(T['y']), f4(T['ink_box'][0]), f4(T['ink_box'][2]), f4(T['ink_box'][1]),
       f4(T['ink_box'][3]), T['worst_opening'], T['worst_opening_vs'], f4(R['x']), f4(R['y']), f4(R['ink_box'][0]), f4(R['ink_box'][2]),
       f4(R['ink_box'][1]), f4(R['ink_box'][3]), R['worst_copper'], R['worst_copper_vs'], f4(lold['x']), f4(lold['y']), f4(L['x']),
       f4(L['y']), L['worst_copper'], L['worst_copper_vs'], f4(dot['to'][0]), f4(dot['to'][1]), dot['gap_to_K_copper'],
       f4(C19['x']), f4(C19['y']), C19['worst_copper'])
    trk = '\n'.join("        TrkMatch(U2, %s, %s, %s, %s, nm);" % tuple(f4(t[k]) for k in ('x1', 'y1', 'x2', 'y2')) for t in u2)
    body = """
Var
    Brd    : IPCB_Board;
    Bad    : String;
    NBad   : Integer;
    NPadOk : Integer;
    Kill   : TInterfaceList;
""" + GUARD + HELPERS + PADS + TEXTS + """
Function OverlayTracks(Cm : IPCB_Component) : Integer;
Var
    GI : IPCB_GroupIterator;
    O  : IPCB_Track;
Begin
    Result := 0;
    GI := Cm.GroupIterator_Create;
    GI.AddFilter_ObjectSet(MkSet(eTrackObject));
    O := GI.FirstPCBObject;
    While O <> Nil Do
    Begin
        If O.Layer = eTopOverlay Then Result := Result + 1;
        O := GI.NextPCBObject;
    End;
    Cm.GroupIterator_Destroy(GI);
End;

{ U2-owned Top Overlay track with these ends (either order, 0.003 mm) -> Kill; Nm counts the matches }
Procedure TrkMatch(Cm : IPCB_Component; X1, Y1, X2, Y2 : Double; Var Nm : Integer);
Var
    GI : IPCB_GroupIterator;
    O  : IPCB_Track;
    a, b : Boolean;
Begin
    GI := Cm.GroupIterator_Create;
    GI.AddFilter_ObjectSet(MkSet(eTrackObject));
    O := GI.FirstPCBObject;
    While O <> Nil Do
    Begin
        If O.Layer = eTopOverlay Then
        Begin
            a := (Abs(MX(O.X1) - X1) < 0.003) And (Abs(MY(O.Y1) - Y1) < 0.003) And (Abs(MX(O.X2) - X2) < 0.003) And (Abs(MY(O.Y2) - Y2) < 0.003);
            b := (Abs(MX(O.X1) - X2) < 0.003) And (Abs(MY(O.Y1) - Y2) < 0.003) And (Abs(MX(O.X2) - X1) < 0.003) And (Abs(MY(O.Y2) - Y1) < 0.003);
            If a Or b Then
            Begin
                Kill.Add(O);
                Nm := Nm + 1;
            End;
        End;
        O := GI.NextPCBObject;
    End;
    Cm.GroupIterator_Destroy(GI);
End;

{ the single Top Overlay arc owned by Cm (Na = how many there are) }
Function OwnArc(Cm : IPCB_Component; Var Na : Integer) : IPCB_Arc;
Var
    GI : IPCB_GroupIterator;
    O  : IPCB_Arc;
Begin
    Result := Nil;
    Na := 0;
    GI := Cm.GroupIterator_Create;
    GI.AddFilter_ObjectSet(MkSet(eArcObject));
    O := GI.FirstPCBObject;
    While O <> Nil Do
    Begin
        If O.Layer = eTopOverlay Then
        Begin
            Result := O;
            Na := Na + 1;
        End;
        O := GI.NextPCBObject;
    End;
    Cm.GroupIterator_Destroy(GI);
End;

Procedure Silk3;
Var
    Why : String;
    TT, TL, TC, TR, TX : IPCB_Text;
    U2, LD : IPCB_Component;
    A : IPCB_Arc;
    R : TCoordRect;
    i, nm, na, nall, n0 : Integer;
Begin
    Brd := GuardBoard('Silk3');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    NPadOk := 0;
    Kill := TInterfaceList.Create;
    { parts where FabB3_X2Pads / FabB3_Place put them }
    If Not PadOk('X2', '10', 'CHAN7', 26.6700, 24.1300, 0.002, Why) Then Fail('before: ' + Why);
    If Not PadOk('X2', '30', 'CHAN20', 26.6700, 1.2700, 0.002, Why) Then Fail('before: ' + Why);
    If Not CompOk('X4', '%s', False, 0, %s, %s, 0.002, Why) Then Fail('before: ' + Why);
    If Not CompOk('LD6', '%s', False, 180, %s, %s, 0.002, Why) Then Fail('before: ' + Why);
    If Not PadOk('R136', '1', 'VCC3V3', %s, %s, 0.002, Why) Then Fail('before: ' + Why);
    If Not PadOk('LD6', 'K', 'FT-RXTX-LED', %s, %s, 0.002, Why) Then Fail('before: ' + Why);
    { texts }
    TT := OneTextAt(eTopOverlay, 'ZULU A7 2.2', %s, %s, 0, 0.01, Why);
    If TT = Nil Then Fail('before: ' + Why)
    Else If (Abs(CoordToMMs(TT.Size) - 1.3) > 0.005) Or (Abs(CoordToMMs(TT.Width) - 0.18) > 0.005) Then Fail('before: title is not 1.3 / 0.18 mm');
    TX := FreeText(eTopOverlay, 'ZULU A7', 0, 0, 0, 0, na, nall);
    If nall <> 0 Then Fail('before: a free Top text ZULU A7 already exists');
    TL := OneTextAt(eTopOverlay, 'LD6', %s, %s, 0, 0.01, Why);
    If TL = Nil Then Fail('before: ' + Why);
    TX := FreeText(eBottomOverlay, 'REV 2.6', 0, 0, 0, 0, na, nall);
    If nall <> 0 Then Fail('before: a free Bottom text REV 2.6 already exists');
    If OneTextAt(eTopOverlay, 'C19', %s, %s, 0, 0.002, Why) = Nil Then Fail('before: ' + Why);
    If OneTextAt(eTopOverlay, 'C7', %s, %s, 0, 0.002, Why) = Nil Then Fail('before (FabB3_X2Pads first): ' + Why);
    If OneTextAt(eTopOverlay, 'C20', %s, %s, 0, 0.002, Why) = Nil Then Fail('before (FabB3_X2Pads first): ' + Why);
    { LD6 dot: one Top Overlay arc of LD6, where FabB3_Place moved it }
    LD := Brd.GetPcbComponentByRefDes('LD6');
    A := Nil;
    If LD <> Nil Then A := OwnArc(LD, na);
    If (A = Nil) Or (na <> 1) Then Fail('before: LD6 must own exactly one Top Overlay arc (its cathode dot)')
    Else If (Abs(MX(A.XCenter) - %s) > 0.003) Or (Abs(MY(A.YCenter) - %s) > 0.003) Or (Abs(CoordToMMs(A.Radius) - 0.1) > 0.002) Or
            (Abs(CoordToMMs(A.LineWidth) - 0.2) > 0.002) Then
        Fail('before: LD6 dot is at ' + FmtXY(MX(A.XCenter), MY(A.YCenter)) + ', expected %s (r 0.10, w 0.20)');
    { U2 north-east corner: exactly the two tracks, 9 U2 overlay tracks in all }
    U2 := Brd.GetPcbComponentByRefDes('U2');
    nm := 0;
    n0 := 0;
    If U2 = Nil Then Fail('before: U2 not found')
    Else
    Begin
        n0 := OverlayTracks(U2);
        If n0 <> 9 Then Fail('before: U2 owns ' + IntToStr(n0) + ' Top Overlay tracks, expected 9');
%s
        If nm <> 2 Then Fail('before: found ' + IntToStr(nm) + ' of the 2 U2 north-east corner tracks');
    End;
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing (Silk3): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad);
        Kill.Free;
        Exit;
    End;

    { the new text is complete before the board is touched (MirrorFlag first: if that name were rejected, nothing changed) }
    TR := PCBServer.PCBObjectFactory(eTextObject, eNoDimension, eCreate_Default);
    TR.MirrorFlag := True;
    TR.Layer := eBottomOverlay;
    TR.Text := 'REV 2.6';
    TR.UseTTFonts := False;
    TR.Size := MMsToCoord(%s);
    TR.Width := MMsToCoord(%s);
    TR.Rotation := 0;
    TR.XLocation := Brd.XOrigin + MMsToCoord(%s);
    TR.YLocation := Brd.YOrigin + MMsToCoord(%s);

    PCBServer.PreProcess;
    Try
        Brd.AddPCBObject(TR);
        PCBServer.SendMessageToRobots(Brd.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, TR.I_ObjectAddress);
        TT.BeginModify;
        TT.Text := 'ZULU A7';
        TT.MoveToXY(Brd.XOrigin + MMsToCoord(%s), Brd.YOrigin + MMsToCoord(%s));
        TT.EndModify;
        TT.GraphicallyInvalidate;
        TL.BeginModify;
        TL.MoveToXY(Brd.XOrigin + MMsToCoord(%s), Brd.YOrigin + MMsToCoord(%s));
        TL.EndModify;
        TL.GraphicallyInvalidate;
        A.BeginModify;
        A.XCenter := Brd.XOrigin + MMsToCoord(%s);
        A.YCenter := Brd.YOrigin + MMsToCoord(%s);
        A.EndModify;
        A.GraphicallyInvalidate;
        For i := 0 To Kill.Count - 1 Do
        Begin
            U2.RemovePCBObject(Kill.Items[i]);
            Brd.RemovePCBObject(Kill.Items[i]);
        End;
    Finally
        PCBServer.PostProcess;
    End;
    Brd.ViewManager_FullUpdate;

    { re-read }
    If OneTextAt(eTopOverlay, 'ZULU A7', %s, %s, 0, 0.002, Why) = Nil Then Fail('after: ' + Why);
    TX := FreeText(eTopOverlay, 'ZULU A7 2.2', 0, 0, 0, 0, na, nall);
    If nall <> 0 Then Fail('after: the old title text is still there');
    If OneTextAt(eTopOverlay, 'LD6', %s, %s, 0, 0.002, Why) = Nil Then Fail('after: ' + Why);
    TC := OneTextAt(eBottomOverlay, 'REV 2.6', %s, %s, 0, 0.002, Why);
    If TC = Nil Then Fail('after: ' + Why)
    Else
    Begin
        If Not TC.MirrorFlag Then Fail('after: REV 2.6 is not mirrored');
        R := TC.BoundingRectangle;
        If (Abs(MX(R.Right) - %s) > 0.15) Or (Abs(MX(R.Left) - %s) > 0.40) Then
            Fail('after: REV 2.6 box is ' + BoxStr(TC) + '; the plan has the ink at x %s..%s (mirrored text runs -x from ' +
                 'the anchor). Check it on screen before saving.');
    End;
    If (Abs(MX(A.XCenter) - %s) > 0.001) Or (Abs(MY(A.YCenter) - %s) > 0.001) Then Fail('after: LD6 dot is at ' + FmtXY(MX(A.XCenter), MY(A.YCenter)));
    If OverlayTracks(U2) <> 7 Then Fail('after: U2 owns ' + IntToStr(OverlayTracks(U2)) + ' Top Overlay tracks, expected 7');
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE: ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad)
    Else
        ShowMessage('Silk3 OK: title ZULU A7 ' + BoxStr(TT) + '; REV 2.6 (Bottom, mirrored) ' + BoxStr(TC) + '; LD6 label ' +
            BoxStr(TL) + '; LD6 dot ' + FmtXY(MX(A.XCenter), MY(A.YCenter)) + '; U2 NE corner removed (' + IntToStr(Kill.Count) +
            ' tracks). Planned ink: title %s; REV %s; LD6 %s. Next: Repour All, FabB3_RebuildConn, save.');
    Kill.Free;
End;
""" % (comps['X4']['pattern'], f4(M['X4']['to'][0]), f4(M['X4']['to'][1]),
       comps['LD6']['pattern'], f4(M['LD6']['to'][0]), f4(M['LD6']['to'][1]),
       f4(padn[('R136', '1')]['x']), f4(padn[('R136', '1')]['y']), f4(padn[('LD6', 'K')]['x']), f4(padn[('LD6', 'K')]['y']),
       f4(told['x']), f4(told['y']), f4(lold['x']), f4(lold['y']), f4(C19['x']), f4(C19['y']),
       f4(ST['C7']['x']), f4(ST['C7']['y']), f4(ST['C20']['x']), f4(ST['C20']['y']),
       f4(dot['from_after_place'][0]), f4(dot['from_after_place'][1]), 'FmtXY(%s, %s)' % (f4(dot['from_after_place'][0]), f4(dot['from_after_place'][1])),
       trk,
       f4(R['h']), f4(R['stroke']), f4(R['x']), f4(R['y']),
       f4(T['x']), f4(T['y']), f4(L['x']), f4(L['y']), f4(dot['to'][0]), f4(dot['to'][1]),
       f4(T['x']), f4(T['y']), f4(L['x']), f4(L['y']), f4(R['x']), f4(R['y']),
       f4(R['ink_box'][2]), f4(R['ink_box'][0]), f4(R['ink_box'][0]), f4(R['ink_box'][2]),
       f4(dot['to'][0]), f4(dot['to'][1]),
       ' '.join(f4(v) for v in T['ink_box']), ' '.join(f4(v) for v in R['ink_box']), ' '.join(f4(v) for v in L['ink_box']))
    body = body.replace("expected FmtXY(%s, %s) (r 0.10" % (f4(dot['from_after_place'][0]), f4(dot['from_after_place'][1])),
                        "expected (%s, %s) (r 0.10" % (f4(dot['from_after_place'][0]), f4(dot['from_after_place'][1])))
    write('FabB3_Silk', hdr, body, 'Silk3')

    # ------------------------------------------------------------------ FabB3_RebuildConn
    src = open(os.path.join(TOOLS, 'FabB_RebuildConnR2.pas')).read()
    i0 = src.index('Procedure InvalidateAll(')
    core = src[i0:]
    bs = chr(92)
    oldguard = ("    Doc := GetWorkspace.DM_FocusedDocument;\n"
                "    If (Doc = Nil) Or (Pos('" + bs + "Zulu_A7_Fab_B" + bs + "Rev_2" + bs + "Imported zulu_a7.PrjPcb" + bs +
                "zulu_a7_fab_b.PcbDoc', Doc.DM_FullPath) = 0) Then\n"
                "    Begin\n"
                "        ShowMessage('Refusing: focus Zulu_A7_Fab_B" + bs + "Rev_2" + bs + "Imported zulu_a7.PrjPcb" + bs +
                "zulu_a7_fab_b.PcbDoc first.');\n"
                "        Exit;\n"
                "    End;\n"
                "    Brd := PCBServer.GetCurrentPCBBoard;\n")
    assert core.count(oldguard) == 1, 'RebuildConnR2 guard block changed'
    core = core.replace(oldguard, "    Brd := GuardBoard('RebuildConnR3');\n    If Brd = Nil Then Exit;\n")
    core = core.replace('Procedure RebuildConnR2;', 'Procedure RebuildConnR3;')
    oldlog = bs.join(['C:', 'Users', 'tambe', 'Documents', 'Electronics', 'Zulu_A7', 'Zulu_A7_Fab_B', 'Rev_2', 'tools', 'connections_after.txt'])
    assert core.count(oldlog) == 1
    core = core.replace(oldlog, bs.join(['C:', 'Users', 'tambe', 'Documents', 'Electronics', 'Zulu_A7', 'Zulu_A7_Fab_B', 'Rev_3', 'tools',
                                         'connections_after_rev3.txt']))
    core = core.replace("    Doc   : IDocument;\n", '')
    assert 'Rev_2' not in core and 'Doc.' not in core
    hdr = """{ FabB3_RebuildConn.pas -- GENERATED %s by tools/route/rev3/final/emit_rev3_scripts.py from FabB_RebuildConnR2.pas
  (whose guard names Rev_2, so it refuses on this board). Same body: invalidate every net and re-analyse, remove the
  remaining connection (ratsnest) objects, invalidate and re-analyse again, list survivors (real opens) in
  tools\\connections_after_rev3.txt. Only the guard (ENDS-WITH the Rev 3 path, like the other FabB3 scripts), the
  procedure name (RebuildConnR3) and the log path differ. Run after Repour All, then save. }
""" % STAMP
    body = '\n' + GUARD + '\n' + core
    write('FabB3_RebuildConn', hdr, body, 'RebuildConnR3')


if __name__ == '__main__':
    main()

"""Generate the three Altium scripts of the X3 turn on Asar Feather Rev 1 from this folder's files (2026-12-06).

    python -B emit_scripts.py        (writes only the six script files below in Rev_1/tools/)

  (a) tools/AsarX3Place_R1.pas + .PrjScr        procedure X3PlaceR1, from parts.json and comps_base/comps_after.json
  (b) tools/FeatherCopper_X3Rot_R1.pas + .PrjScr procedure PlaceX3Rot_R1, from plan.json via tools/emit_copper.py,
      then post-processed: the emitted backslash-literal guard is replaced by GuardBoard (focused document path built
      with Chr(92) + Brd.FileName) and an X3Placed precondition (X3 and R80 already at their new places)
  (c) tools/AsarX3Keepout_R1.pas + .PrjScr      procedure X3KeepoutR1, from keepouts.json: the two Hirose no-trace
      areas as Bottom Layer keep-out fills; X3's own pads exempt from its pre-check (Fab B BoundingRectangle trap)
Apply order: (a), (b), (c), Repour All, AsarRebuildConn, DRC, save (README.md). Every script refuses with NOTHING
changed when a precondition fails and reports counts. No backslash appears in any generated source (pas_check.py).
Only API names already used by scripts that ran on this board (or on the same Altium for Fab B's X3 swap) are
written; pas_check.py verifies this."""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, '..', '..'))
DATE = '2026-12-06'
PLACE, COPPER, KEEP = 'AsarX3Place_R1', 'X3Rot_R1', 'AsarX3Keepout_R1'
# the Altium component origins (raw Components6, work/raw_x3.py): before, and after the pad-target move
X3_FROM = (43.79996, 11.404981)
X3_TO = (44.074998, 11.454892)
R80_FROM = (40.850005, 3.89999)
R80_VIA = {'net': 'VCC3V3', 'x': 40.85, 'y': 3.25, 'hole': 0.15, 'to_y': 3.15}
TOL = 0.002


def f6(v):
    return '%.6f' % v


def write(name, text):
    assert '\\' not in text, name + ': a backslash in the generated source'
    with open(os.path.join(TOOLS, name + '.pas'), 'w', newline='\n') as fh:
        fh.write(text)
    with open(os.path.join(TOOLS, name + '.PrjScr'), 'w', newline='\n') as fh:
        fh.write('[Design]\nVersion=1.0\n\n[Document1]\nDocumentPath=%s.pas\n' % name)
    print('wrote tools/%s.pas + .PrjScr' % name)


GUARD = '''
Function TargetPath : String;
Var
    S : String;
Begin
    S := Chr(92);
    Result := S + 'Asar_feather' + S + 'Rev_1' + S + 'Asar_feather.PrjPcb' + S + 'asar_feather.PcbDoc';
End;

Function GuardBoard(Who : String) : IPCB_Board;
Var
    Doc : IDocument;
Begin
    Result := Nil;
    Doc := GetWorkspace.DM_FocusedDocument;
    If (Doc = Nil) Or (Pos(TargetPath, Doc.DM_FullPath) = 0) Then
    Begin
        ShowMessage('Refusing (' + Who + '): focus ...' + TargetPath + ' first; nothing changed.');
        Exit;
    End;
    Result := PCBServer.GetCurrentPCBBoard;
    If Result = Nil Then
    Begin
        ShowMessage('Refusing (' + Who + '): no PCB board is current; nothing changed.');
        Exit;
    End;
    If Pos(TargetPath, Result.FileName) = 0 Then
    Begin
        ShowMessage('Refusing (' + Who + '): the current board is ' + Result.FileName + ', not ...' + TargetPath + '; nothing changed.');
        Result := Nil;
        Exit;
    End;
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

{ True when Ref is the Pat footprint on the Bottom at rotation Rot with its origin within Tol mm of (X, Y) }
Function CompAt(Ref, Pat : String; Rot, X, Y, Tol : Double) : Boolean;
Var
    C : IPCB_Component;
    cx, cy : Double;
Begin
    Result := False;
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Exit;
    If C.Pattern <> Pat Then Exit;
    If C.Layer <> eBottomLayer Then Exit;
    cx := CoordToMMs(C.X - Brd.XOrigin);
    cy := CoordToMMs(C.Y - Brd.YOrigin);
    If (Abs(cx - X) > Tol) Or (Abs(cy - Y) > Tol) Then Exit;
    If RotOff(C.Rotation, Rot) > 0.01 Then Exit;
    Result := True;
End;

Function CompWhere(Ref : String) : String;
Var
    C : IPCB_Component;
Begin
    Result := Ref + ' missing';
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Exit;
    Result := Ref + ' ' + C.Pattern + ' at (' + FormatFloat('0.0000', CoordToMMs(C.X - Brd.XOrigin)) + ', ' +
              FormatFloat('0.0000', CoordToMMs(C.Y - Brd.YOrigin)) + ') rotation ' + FormatFloat('0.###', C.Rotation);
    If C.Layer = eBottomLayer Then Result := Result + ' Bottom' Else Result := Result + ' not Bottom';
End;

{ X3 and R80 already at their new places (X3PlaceR1 has run) }
Function X3Placed : Boolean;
Begin
    Result := CompAt('X3', 'DM3D-SF', 270, %(x3tx)s, %(x3ty)s, %(tol)s) And CompAt('R80', 'R0402', 90, %(r80tx)s, %(r80ty)s, %(tol)s);
End;
'''


def guard_block(parts):
    r80 = parts['R80']
    a = r80['to']['pads']['1']
    b = r80['from']['pads']['1']
    r80t = (R80_FROM[0] + a[0] - b[0], R80_FROM[1] + a[1] - b[1])
    return GUARD % {'x3tx': f6(X3_TO[0]), 'x3ty': f6(X3_TO[1]), 'tol': '%.3f' % TOL, 'r80tx': f6(r80t[0]),
                    'r80ty': f6(r80t[1])}, r80t


# ===================================================================================================== (a) place
def emit_place(parts, body_from, body_to):
    x3, r80 = parts['X3'], parts['R80']
    gb, r80t = guard_block(parts)
    v = R80_VIA
    L = ['''{ %(name)s.pas -- GENERATED %(date)s by tools/route/x3_rot/emit_scripts.py from tools/route/x3_rot/parts.json;
  do not edit by hand. Asar Feather Rev 1, X3 turn (tools/route/x3_rot/README.md), step (a) of 3.
  X3PlaceR1 turns X3 (Hirose DM3D-SF, Bottom) from rotation 90 to 270 so the card mouth faces the east edge, placed by
  PAD TARGETS: pad 1 to (%(p1x).4f, %(p1y).4f), pad 8 checked at (%(p8x).4f, %(p8y).4f); origin (%(fx).3f, %(fy).3f) -> (%(tx).3f, %(ty).3f).
  R80 (R0402, Bottom, rotation 90) moves 0.10 mm south with its in-pad VCC3V3 L5-Bottom laser (%(vx).2f, %(vy).2f) -> (%(vx).2f, %(vty).2f).
  Refuses with NOTHING changed unless the Rev_1 board is focused and current, X3 is the DM3D-SF on the Bottom at
  rotation 90 with its origin within %(tol).3f mm of (%(fx).4f, %(fy).4f), all its 14 pads at their FROM places within %(tol).3f mm
  on the Bottom, its one 3D body at its FROM box, R80 the R0402 at rotation 90 with both pads at their FROM places,
  and the R80 laser found exactly once at its FROM place and not yet at its TO place.
  Then, inside one PreProcess/PostProcess: X3 to rotation 270 (the other quarter turns only if pads 1-8 do not line
  up; reported), translated so pad 1 lands on its target; R80 translated by pad 1; the laser's Y moved 0.10 mm
  (a moved via keeps its microvia marking). NameOn/CommentOn stay False. Afterwards every pad of both parts, both
  origins, X3's body box and the laser are re-measured; any miss reads DO NOT SAVE (close without saving, reopen).
  Copper is not touched: FeatherCopper_X3Rot_R1.pas (PlaceX3Rot_R1) follows, then AsarX3Keepout_R1.pas. }

Var
    Brd : IPCB_Board;
    Report : String;
    NBad, NDone : Integer;
    FoundVia : IPCB_Via;
''' % {'name': PLACE, 'date': DATE, 'p1x': x3['to']['pads']['1'][0], 'p1y': x3['to']['pads']['1'][1],
       'p8x': x3['to']['pads']['8'][0], 'p8y': x3['to']['pads']['8'][1], 'fx': X3_FROM[0], 'fy': X3_FROM[1],
       'tx': X3_TO[0], 'ty': X3_TO[1], 'vx': v['x'], 'vy': v['y'], 'vty': v['to_y'], 'tol': TOL}]
    L.append(gb)
    L.append('''
Function PadAt(D, PN : String; Var X, Y : Double; Var OnTop, OnBot : Boolean) : Integer;
Var
    C  : IPCB_Component;
    It : IPCB_GroupIterator;
    P  : IPCB_Pad;
Begin
    Result := 0;
    C := Brd.GetPcbComponentByRefDes(D);
    If C = Nil Then Exit;
    It := C.GroupIterator_Create;
    It.AddFilter_ObjectSet(MkSet(ePadObject));
    P := It.FirstPCBObject;
    While P <> Nil Do
    Begin
        If P.Name = PN Then
        Begin
            X := CoordToMMs(P.X - Brd.XOrigin);
            Y := CoordToMMs(P.Y - Brd.YOrigin);
            OnTop := (P.Layer = eTopLayer);
            OnBot := (P.Layer = eBottomLayer);
            Result := Result + 1;
        End;
        P := It.NextPCBObject;
    End;
    C.GroupIterator_Destroy(It);
End;

Function NPadsOf(D : String) : Integer;
Var
    C  : IPCB_Component;
    It : IPCB_GroupIterator;
    P  : IPCB_Pad;
Begin
    Result := -1;
    C := Brd.GetPcbComponentByRefDes(D);
    If C = Nil Then Exit;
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

Procedure Bad(S : String);
Begin
    NBad := NBad + 1;
    If NBad <= 30 Then Report := Report + S + '; ';
End;

Procedure Check(D, PN : String; PX, PY : Double; What : String);
Var
    x, y : Double;
    t, b : Boolean;
    n : Integer;
Begin
    t := False;
    b := False;
    n := PadAt(D, PN, x, y, t, b);
    If n <> 1 Then
    Begin
        Bad(What + ' ' + D + '-' + PN + ' found ' + IntToStr(n) + ' times');
        Exit;
    End;
    If (Abs(x - PX) > %(tol).3f) Or (Abs(y - PY) > %(tol).3f) Or (Not b) Then
        Bad(What + ' ' + D + '-' + PN + ' at ' + FormatFloat('0.0000', x) + ',' + FormatFloat('0.0000', y) +
            ' (plan ' + FormatFloat('0.0000', PX) + ',' + FormatFloat('0.0000', PY) + ' Bottom)');
End;

{ bodies of Ref: how many, and how many match the box within 0.02 mm (outline bounding box) }
Function Bodies(Ref : String; Var NMatch : Integer; X0, Y0, X1, Y1 : Double) : Integer;
Var
    It : IPCB_BoardIterator;
    B  : IPCB_ComponentBody;
    Rc : TCoordRect;
    a0, b0, a1, b1 : Double;
Begin
    Result := 0;
    NMatch := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eComponentBodyObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    B := It.FirstPCBObject;
    While B <> Nil Do
    Begin
        If B.InComponent Then
        Begin
            If B.Component.Name.Text = Ref Then
            Begin
                Result := Result + 1;
                Rc := B.BoundingRectangle;
                a0 := CoordToMMs(Rc.Left - Brd.XOrigin);
                b0 := CoordToMMs(Rc.Bottom - Brd.YOrigin);
                a1 := CoordToMMs(Rc.Right - Brd.XOrigin);
                b1 := CoordToMMs(Rc.Top - Brd.YOrigin);
                If (Abs(a0 - X0) < 0.02) And (Abs(b0 - Y0) < 0.02) And (Abs(a1 - X1) < 0.02) And (Abs(b1 - Y1) < 0.02) Then
                    NMatch := NMatch + 1
                Else
                    Report := Report + Ref + ' body box ' + FormatFloat('0.000', a0) + '..' + FormatFloat('0.000', a1) + ' x ' +
                              FormatFloat('0.000', b0) + '..' + FormatFloat('0.000', b1) + '; ';
            End;
        End;
        B := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

{ VCC3V3 L5-Bottom lasers of hole 0.15 at (X, Y) within 0.002 mm; the last one found is kept in FoundVia }
Function LasersAt(X, Y : Double) : Integer;
Var
    It : IPCB_BoardIterator;
    O  : IPCB_Via;
    nm : String;
Begin
    Result := 0;
    FoundVia := Nil;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eViaObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    O := It.FirstPCBObject;
    While O <> Nil Do
    Begin
        nm := '';
        If O.Net <> Nil Then nm := O.Net.Name;
        If (nm = '%(vnet)s') And (Abs(CoordToMMs(O.HoleSize) - %(vhole).4f) < 0.002) And
           (Abs(CoordToMMs(O.X - Brd.XOrigin) - X) < 0.002) And (Abs(CoordToMMs(O.Y - Brd.YOrigin) - Y) < 0.002) And
           (O.LowLayer = eMidLayer4) And (O.HighLayer = eBottomLayer) Then
        Begin
            Result := Result + 1;
            FoundVia := O;
        End;
        O := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

Procedure Place(D : String; Rot : Double; P1, P2 : String; X1, Y1, X2, Y2 : Double);
Var
    C : IPCB_Component;
    k : Integer;
    R, BestR, E, BestE : Double;
    ax, ay, bx, by : Double;
    t, b : Boolean;
Begin
    C := Brd.GetPcbComponentByRefDes(D);
    If C = Nil Then
    Begin
        Bad(D + ' missing');
        Exit;
    End;
    If RotOff(C.Rotation, Rot) > 0.01 Then
    Begin
        C.BeginModify;
        C.Rotation := Rot;
        C.EndModify;
    End;
    BestR := Rot;
    BestE := 1000;
    If (PadAt(D, P1, ax, ay, t, b) = 1) And (PadAt(D, P2, bx, by, t, b) = 1) Then
        BestE := Abs((bx - ax) - (X2 - X1)) + Abs((by - ay) - (Y2 - Y1));
    If BestE > 0.005 Then
    Begin
        For k := 1 To 3 Do
        Begin
            R := Rot + 90 * k;
            If R >= 360 Then R := R - 360;
            C.BeginModify;
            C.Rotation := R;
            C.EndModify;
            If (PadAt(D, P1, ax, ay, t, b) = 1) And (PadAt(D, P2, bx, by, t, b) = 1) Then
            Begin
                E := Abs((bx - ax) - (X2 - X1)) + Abs((by - ay) - (Y2 - Y1));
                If E < BestE Then
                Begin
                    BestE := E;
                    BestR := R;
                End;
            End;
        End;
        C.BeginModify;
        C.Rotation := BestR;
        C.EndModify;
        Report := Report + D + ' plan rotation ' + FormatFloat('0', Rot) + ' did not line up ' + P1 + '-' + P2 + ', used ' + FormatFloat('0', BestR) + '; ';
    End;
    If PadAt(D, P1, ax, ay, t, b) <> 1 Then
    Begin
        Bad(D + '-' + P1 + ' not found after the turn');
        Exit;
    End;
    C.BeginModify;
    C.X := C.X + MMsToCoord(X1 - ax);
    C.Y := C.Y + MMsToCoord(Y1 - ay);
    C.NameOn := False;
    C.CommentOn := False;
    C.EndModify;
    NDone := NDone + 1;
End;

Procedure X3PlaceR1;
Var
    V : IPCB_Via;
    n, nm : Integer;
Begin
    Brd := GuardBoard('X3PlaceR1');
    If Brd = Nil Then Exit;
    Report := '';
    NBad := 0;
    NDone := 0;
    { guard: X3 and R80 at their FROM places, every pad, the X3 body, the R80 laser }
    If Not CompAt('X3', 'DM3D-SF', 90, %(x3fx)s, %(x3fy)s, %(tol).3f) Then Bad('FROM ' + CompWhere('X3') + ' (plan DM3D-SF (%(x3fx4)s, %(x3fy4)s) rotation 90 Bottom)');
    If Not CompAt('R80', 'R0402', 90, %(r80fx)s, %(r80fy)s, %(tol).3f) Then Bad('FROM ' + CompWhere('R80') + ' (plan R0402 (%(r80fx4)s, %(r80fy4)s) rotation 90 Bottom)');
    n := NPadsOf('X3');
    If n <> %(nx3)d Then Bad('X3 has ' + IntToStr(n) + ' pads (plan %(nx3)d)');
    n := NPadsOf('R80');
    If n <> 2 Then Bad('R80 has ' + IntToStr(n) + ' pads (plan 2)');''' % {
        'tol': TOL, 'vnet': v['net'], 'vhole': v['hole'], 'x3fx': f6(X3_FROM[0]), 'x3fy': f6(X3_FROM[1]),
        'x3fx4': '%.4f' % X3_FROM[0], 'x3fy4': '%.4f' % X3_FROM[1], 'r80fx': f6(R80_FROM[0]), 'r80fy': f6(R80_FROM[1]),
        'r80fx4': '%.4f' % R80_FROM[0], 'r80fy4': '%.4f' % R80_FROM[1], 'nx3': len(x3['from']['pads'])})
    for p in (x3, r80):
        for pn, (x, y) in sorted(p['from']['pads'].items()):
            L.append("    Check('%s', '%s', %s, %s, 'FROM');" % (p['ref'], pn, f6(x), f6(y)))
    L.append('''    n := Bodies('X3', nm, %s, %s, %s, %s);
    If (n <> 1) Or (nm <> 1) Then Bad('X3 has ' + IntToStr(n) + ' 3D bodies, ' + IntToStr(nm) + ' at the FROM box (want 1 and 1)');
    If LasersAt(%.4f, %.4f) <> 1 Then Bad('R80 laser not found exactly once at (%.4f, %.4f)');
    V := FoundVia;
    If LasersAt(%.4f, %.4f) <> 0 Then Bad('a laser already sits at the R80 TO place (%.4f, %.4f)');
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing (X3PlaceR1), nothing changed (' + IntToStr(NBad) + ' problems): ' + Report);
        Exit;
    End;
    PCBServer.PreProcess;''' % (f6(body_from[0]), f6(body_from[1]), f6(body_from[2]), f6(body_from[3]),
                                v['x'], v['y'], v['x'], v['y'], v['x'], v['to_y'], v['x'], v['to_y']))
    for p, a, b in ((x3, '1', '8'), (r80, '1', '2')):
        t = p['to']['pads']
        L.append("    Place('%s', %.1f, '%s', '%s', %s, %s, %s, %s);" % (p['ref'], p['to']['rot'], a, b, f6(t[a][0]),
                                                                       f6(t[a][1]), f6(t[b][0]), f6(t[b][1])))
    L.append('''    V.BeginModify;
    V.Y := V.Y + MMsToCoord(%.4f);
    V.EndModify;
    PCBServer.PostProcess;
    { check: both parts at their TO places, every pad, the X3 body, the laser }
    If Not CompAt('X3', 'DM3D-SF', 270, %s, %s, %.3f) Then Bad('TO ' + CompWhere('X3') + ' (plan (%.4f, %.4f) rotation 270 Bottom)');
    If Not CompAt('R80', 'R0402', 90, %s, %s, %.3f) Then Bad('TO ' + CompWhere('R80') + ' (plan (%.4f, %.4f) rotation 90 Bottom)');''' % (
        v['to_y'] - v['y'], f6(X3_TO[0]), f6(X3_TO[1]), TOL, X3_TO[0], X3_TO[1], f6(r80t[0]), f6(r80t[1]), TOL,
        r80t[0], r80t[1]))
    for p in (x3, r80):
        for pn, (x, y) in sorted(p['to']['pads'].items()):
            L.append("    Check('%s', '%s', %s, %s, 'TO');" % (p['ref'], pn, f6(x), f6(y)))
    npads = len(x3['to']['pads']) + len(r80['to']['pads'])
    L.append('''    n := Bodies('X3', nm, %s, %s, %s, %s);
    If (n <> 1) Or (nm <> 1) Then Bad('X3 has ' + IntToStr(n) + ' 3D bodies, ' + IntToStr(nm) + ' at the TO box (want 1 and 1)');
    If LasersAt(%.4f, %.4f) <> 1 Then Bad('R80 laser not found exactly once at its TO place (%.4f, %.4f)');
    If LasersAt(%.4f, %.4f) <> 0 Then Bad('a laser is still at the R80 FROM place (%.4f, %.4f)');
    Brd.ViewManager_FullUpdate;
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE (X3PlaceR1): ' + IntToStr(NBad) + ' check(s) failed after placing ' + IntToStr(NDone) +
            ' of 2 parts. Close the PcbDoc WITHOUT saving and reopen it. ' + Report)
    Else
        ShowMessage('X3PlaceR1 OK: X3 turned to 270 and placed by pad targets, R80 and its laser 0.10 mm south; ' +
            '%d pads, both origins, the X3 body box and the laser re-measured. ' + Report +
            'Next: PlaceX3Rot_R1 (FeatherCopper_X3Rot_R1.pas).');
End;
''' % (f6(body_to[0]), f6(body_to[1]), f6(body_to[2]), f6(body_to[3]), v['x'], v['to_y'], v['x'], v['to_y'],
       v['x'], v['y'], v['x'], v['y'], npads))
    write(PLACE, '\n'.join(L))


# ===================================================================================================== (b) copper
def emit_copper(parts):
    r = subprocess.run([sys.executable, '-B', os.path.join(TOOLS, 'emit_copper.py'), os.path.join(HERE, 'plan.json'),
                        COPPER], cwd=TOOLS, capture_output=True, text=True)
    print(r.stdout.strip(), r.stderr.strip())
    assert r.returncode == 0
    path = os.path.join(TOOLS, 'FeatherCopper_%s.pas' % COPPER)
    s = open(path).read()
    bs = chr(92)
    old = ("    Doc := GetWorkspace.DM_FocusedDocument;\n"
           "    If (Doc = Nil) Or (Pos('{b}Rev_1{b}Asar_feather.PrjPcb{b}asar_feather.PcbDoc', Doc.DM_FullPath) = 0) Then\n"
           "    Begin\n"
           "        ShowMessage('Refusing: focus Asar_feather{b}Rev_1{b}Asar_feather.PrjPcb{b}asar_feather.PcbDoc first.');\n"
           "        Exit;\n"
           "    End;\n"
           "    Brd := PCBServer.GetCurrentPCBBoard;\n").format(b=bs)
    assert s.count(old) == 1, 'emit_copper guard text changed'
    new = ("    Brd := GuardBoard('PlaceX3Rot_R1');\n"
           "    If Brd = Nil Then Exit;\n"
           "    If Not X3Placed Then\n"
           "    Begin\n"
           "        ShowMessage('Refusing (PlaceX3Rot_R1): ' + CompWhere('X3') + '; ' + CompWhere('R80') + '. Run X3PlaceR1 "
           "(AsarX3Place_R1.pas) first; nothing changed.');\n"
           "        Exit;\n"
           "    End;\n")
    s = s.replace(old, new)
    gvar = 'Var\n    Brd : IPCB_Board;\n'
    assert s.count(gvar) == 1
    gb, _ = guard_block(parts)
    s = s.replace(gvar, gvar + gb, 1)
    assert 'Rev_2' not in s and bs not in s.split('\n', 2)[2], 'backslash or Rev_2 left in the copper script'
    head = ('{ x3_rot (X3 turn, Asar Feather Rev 1, step (b) of 3): generated %s by tools/emit_copper.py from\n'
            '  tools/route/x3_rot/plan.json via tools/route/x3_rot/emit_scripts.py; the emitted guard is replaced by\n'
            '  GuardBoard (focused document path built with Chr(92) + Brd.FileName) and X3Placed (X3 and R80 at their new\n'
            '  places). Every removal key must select exactly its object count, or nothing changes. Run AFTER X3PlaceR1;\n'
            '  then X3KeepoutR1 (AsarX3Keepout_R1.pas), Repour All, AsarRebuildConn, DRC, save. }\n' % DATE)
    s = head + s
    msg_old = ". Save, then mark microvias.');"
    assert s.count(msg_old) == 1, 'emit_copper final message changed'
    s = s.replace(msg_old, ". Do NOT save yet: next X3KeepoutR1 (AsarX3Keepout_R1.pas), then Repour All, AsarRebuildConn, "
                           "DRC, save, close, mark_microvias.');")
    s = s.replace(bs, '/')                                  # the emitted header names the plan with a backslash on Windows
    assert bs not in s
    with open(path, 'w', newline='\n') as f:
        f.write(s)
    print('post-processed tools/FeatherCopper_%s.pas (Chr(92) guard, Brd.FileName, X3Placed)' % COPPER)


# ===================================================================================================== (c) keep-out
def emit_keepout(parts, ko):
    boxes = [(k['name'], k['box']) for k in ko['keepouts']]
    assert [k['layer'] for k in ko['keepouts']] == ['Bottom Layer'] * len(boxes)
    gb, _ = guard_block(parts)
    L = ['''{ %(name)s.pas -- GENERATED %(date)s by tools/route/x3_rot/emit_scripts.py from tools/route/x3_rot/keepouts.json;
  do not edit by hand. Asar Feather Rev 1, X3 turn, step (c) of 3 (after X3PlaceR1 and PlaceX3Rot_R1).
  X3KeepoutR1 adds %(n)d Bottom Layer keep-out FILLS: Hirose DM3D-SF's two 'no conductive traces' areas (catalogue p.9
  note 3), in the board frame at X3 (%(tx).3f, %(ty).3f) rotation 270, grown 0.05 mm:
%(list)s
  A Bottom keep-out bars Bottom tracks, pads and every via with a Bottom land; inner layers and the Top are free.
  Refuses, changing nothing, unless the Rev_1 board is focused and current, X3 and R80 are at their new places, none
  of these fills exists yet, and no Bottom copper (track, arc, fill, region, via reaching the Bottom, Bottom or
  multi-layer pad) comes within 0.0895 mm of a box (listed if one does). X3's own pads are exempt from that pre-check:
  a pad's BoundingRectangle reads larger than its copper (the Fab B X3Keepout trap); none is within 0.5 mm anyway.
  Then adds the fills and re-counts them. In the Properties panel, check that the keep-out restrictions are all
  ticked (the default). Then Repour All, AsarRebuildConn, DRC, save. }

Var
    Brd   : IPCB_Board;
    Report : String;
    NBad  : Integer;
''' % {'name': KEEP, 'date': DATE, 'n': len(boxes), 'tx': X3_TO[0], 'ty': X3_TO[1],
       'list': '\n'.join('    %-12s x %.3f..%.3f, y %.3f..%.3f' % (n, b[0], b[2], b[1], b[3]) for n, b in boxes)}]
    L.append(gb)
    L.append('''
Procedure Bad(S : String);
Begin
    NBad := NBad + 1;
    If NBad <= 30 Then Report := Report + S + '; ';
End;

{ keep-out box k (1..%d): name, and x0 y0 x1 y1 in board mm }
Function KBox(k : Integer; Var x0, y0, x1, y1 : Double) : String;
Begin
    Result := '';''' % len(boxes))
    for i, (n, b) in enumerate(boxes, 1):
        L.append("    If k = %d Then Begin Result := '%s'; x0 := %s; y0 := %s; x1 := %s; y1 := %s; End;" % (
            i, n, f6(b[0]), f6(b[1]), f6(b[2]), f6(b[3])))
    L.append('''End;

{ True when the rectangle (a0, b0, a1, b1) grown by r comes within 0.0895 mm of keep-out box k (no Sqrt needed) }
Function NearBox(k : Integer; a0, b0, a1, b1, r : Double) : Boolean;
Var
    x0, y0, x1, y1, dx, dy, lim : Double;
    nm : String;
Begin
    nm := KBox(k, x0, y0, x1, y1);
    dx := 0;
    If x0 - a1 > dx Then dx := x0 - a1;
    If a0 - x1 > dx Then dx := a0 - x1;
    dy := 0;
    If y0 - b1 > dy Then dy := y0 - b1;
    If b0 - y1 > dy Then dy := b0 - y1;
    lim := 0.0895 + r;
    Result := (dx * dx + dy * dy) < lim * lim;
End;

{ a round-ended track of half-width r from (x1, y1) to (x2, y2), sampled every <= 0.02 mm }
Function TrackNear(k : Integer; x1, y1, x2, y2, r : Double) : Boolean;
Var
    n, i : Integer;
    x, y : Double;
Begin
    n := Round((Abs(x2 - x1) + Abs(y2 - y1)) / 0.02) + 1;
    Result := False;
    For i := 0 To n Do
    Begin
        x := x1 + (x2 - x1) * i / n;
        y := y1 + (y2 - y1) * i / n;
        If NearBox(k, x, y, x, y, r) Then Result := True;
    End;
End;

Function NN(O : IPCB_Primitive) : String;
Begin
    Result := '';
    If O.Net <> Nil Then Result := O.Net.Name;
End;

Procedure CheckCopper;
Var
    own : Boolean;
    It : IPCB_BoardIterator;
    O  : IPCB_Primitive;
    Rc : TCoordRect;
    k, n : Integer;
    hit : Boolean;
    x0, y0, x1, y1 : Double;
    what : String;
Begin
    n := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTrackObject, eArcObject, eFillObject, eRegionObject, eViaObject, ePadObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    O := It.FirstPCBObject;
    While O <> Nil Do
    Begin
        For k := 1 To %d Do
        Begin
            hit := False;
            what := '';
            If O.ObjectId = eTrackObject Then
            Begin
                If (O.Layer = eBottomLayer) And (Not O.IsKeepout) Then
                Begin
                    hit := TrackNear(k, CoordToMMs(O.X1 - Brd.XOrigin), CoordToMMs(O.Y1 - Brd.YOrigin),
                                     CoordToMMs(O.X2 - Brd.XOrigin), CoordToMMs(O.Y2 - Brd.YOrigin), CoordToMMs(O.Width) / 2);
                    what := 'track';
                End;
            End
            Else If O.ObjectId = eViaObject Then
            Begin
                If O.HighLayer = eBottomLayer Then
                Begin
                    x0 := CoordToMMs(O.X - Brd.XOrigin);
                    y0 := CoordToMMs(O.Y - Brd.YOrigin);
                    hit := NearBox(k, x0, y0, x0, y0, CoordToMMs(O.Size) / 2);
                    what := 'via (' + FormatFloat('0.000', x0) + ', ' + FormatFloat('0.000', y0) + ')';
                End;
            End
            Else If (O.Layer = eBottomLayer) Or ((O.ObjectId = ePadObject) And (O.Layer = eMultiLayer)) Then
            Begin
                own := False;
                If O.InComponent Then
                    If O.Component.Name.Text = 'X3' Then own := True;
                If (Not O.IsKeepout) And (Not own) Then
                Begin
                    Rc := O.BoundingRectangle;
                    hit := NearBox(k, CoordToMMs(Rc.Left - Brd.XOrigin), CoordToMMs(Rc.Bottom - Brd.YOrigin),
                                   CoordToMMs(Rc.Right - Brd.XOrigin), CoordToMMs(Rc.Top - Brd.YOrigin), 0);
                    what := 'object kind ' + IntToStr(O.ObjectId);
                End;
            End;
            If hit Then
                Bad(what + ' ' + NN(O) + ' within 0.09 mm of ' + KBox(k, x0, y0, x1, y1));
        End;
        n := n + 1;
        O := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    Report := Report + IntToStr(n) + ' objects checked; ';
End;

{ Bottom keep-out fills that match box k within 0.005 mm }
Function FillsAt(k : Integer) : Integer;
Var
    It : IPCB_BoardIterator;
    F  : IPCB_Fill;
    x0, y0, x1, y1, t, a0, b0, a1, b1 : Double;
    nm : String;
Begin
    Result := 0;
    nm := KBox(k, a0, b0, a1, b1);
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eFillObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    F := It.FirstPCBObject;
    While F <> Nil Do
    Begin
        If F.IsKeepout And (F.Layer = eBottomLayer) Then
        Begin
            x0 := CoordToMMs(F.X1Location - Brd.XOrigin);
            y0 := CoordToMMs(F.Y1Location - Brd.YOrigin);
            x1 := CoordToMMs(F.X2Location - Brd.XOrigin);
            y1 := CoordToMMs(F.Y2Location - Brd.YOrigin);
            If x0 > x1 Then Begin t := x0; x0 := x1; x1 := t; End;
            If y0 > y1 Then Begin t := y0; y0 := y1; y1 := t; End;
            If (Abs(x0 - a0) < 0.005) And (Abs(y0 - b0) < 0.005) And (Abs(x1 - a1) < 0.005) And (Abs(y1 - b1) < 0.005) Then
                Result := Result + 1;
        End;
        F := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

Procedure X3KeepoutR1;
Var
    F : IPCB_Fill;
    k, n : Integer;
    x0, y0, x1, y1 : Double;
    nm : String;
Begin
    Brd := GuardBoard('X3KeepoutR1');
    If Brd = Nil Then Exit;
    Report := '';
    NBad := 0;
    If Not X3Placed Then
    Begin
        ShowMessage('Refusing (X3KeepoutR1): ' + CompWhere('X3') + '; ' + CompWhere('R80') + '. Run X3PlaceR1 and PlaceX3Rot_R1 first; nothing changed.');
        Exit;
    End;
    n := 0;
    For k := 1 To %d Do n := n + FillsAt(k);
    If n > 0 Then
    Begin
        ShowMessage('Refusing (X3KeepoutR1): ' + IntToStr(n) + ' of these keep-out fills already exist; nothing changed.');
        Exit;
    End;
    CheckCopper;
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing (X3KeepoutR1): ' + IntToStr(NBad) + ' Bottom copper object(s) within 0.09 mm of a keep-out box ' +
            '(run PlaceX3Rot_R1 first, or fix these); nothing changed. ' + Report);
        Exit;
    End;
    PCBServer.PreProcess;
    For k := 1 To %d Do
    Begin
        nm := KBox(k, x0, y0, x1, y1);
        F := PCBServer.PCBObjectFactory(eFillObject, eNoDimension, eCreate_Default);
        F.X1Location := Brd.XOrigin + MMsToCoord(x0);
        F.Y1Location := Brd.YOrigin + MMsToCoord(y0);
        F.X2Location := Brd.XOrigin + MMsToCoord(x1);
        F.Y2Location := Brd.YOrigin + MMsToCoord(y1);
        F.Rotation := 0;
        F.Layer := eBottomLayer;
        F.IsKeepout := True;
        Brd.AddPCBObject(F);
    End;
    PCBServer.PostProcess;
    Brd.ViewManager_FullUpdate;
    n := 0;
    For k := 1 To %d Do
    Begin
        If FillsAt(k) <> 1 Then Bad(KBox(k, x0, y0, x1, y1) + ' fill not found once after adding')
        Else n := n + 1;
    End;
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE (X3KeepoutR1): ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it. ' + Report)
    Else
        ShowMessage('X3KeepoutR1 OK: ' + IntToStr(n) + ' Bottom keep-out fills added (%s). ' + Report +
            'Check their restrictions in the Properties panel, then Repour All, AsarRebuildConn, DRC, save.');
End;
''' % (len(boxes), len(boxes), len(boxes), len(boxes), ' + '.join(n for n, _ in boxes)))
    write(KEEP, '\n'.join(L))


def main():
    parts = {p['ref']: p for p in json.load(open(os.path.join(HERE, 'parts.json')))}
    plan = json.load(open(os.path.join(HERE, 'plan.json')))
    ko = json.load(open(os.path.join(HERE, 'keepouts.json')))
    assert 'moves' not in plan, 'the copper script must not move parts (X3PlaceR1 does)'
    assert sorted(parts) == ['R80', 'X3']
    x3 = parts['X3']
    assert (x3['from']['rot'], x3['to']['rot'], x3['from']['layer'], x3['to']['layer']) == (90.0, 270.0, 'Bottom', 'Bottom')
    assert max(abs(a - b) for a, b in zip(x3['origin_from'], X3_FROM)) < 1e-5
    assert max(abs(a - b) for a, b in zip(x3['origin_to'], X3_TO)) < 1e-5
    assert parts['R80']['via_move']['to_y'] == R80_VIA['to_y'] and parts['R80']['via_move']['y'] == R80_VIA['y']
    # X3 body: the saved board's box (comps_base mech) before, its point reflection through the move after
    cb = json.load(open(os.path.join(HERE, 'comps_base.json')))['mech']['X3']['bodies']
    ca = json.load(open(os.path.join(HERE, 'comps_after.json')))['mech']['X3']['bodies']
    assert len(cb) == len(ca) == 1
    sx, sy = X3_FROM[0] + X3_TO[0], X3_FROM[1] + X3_TO[1]
    b = cb[0]
    body_to = (sx - b[2], sy - b[3], sx - b[0], sy - b[1])
    assert max(abs(u - w) for u, w in zip(body_to, ca[0])) < 0.0005, (body_to, ca[0])
    emit_place(parts, b, body_to)
    emit_copper(parts)
    emit_keepout(parts, ko)


if __name__ == '__main__':
    main()

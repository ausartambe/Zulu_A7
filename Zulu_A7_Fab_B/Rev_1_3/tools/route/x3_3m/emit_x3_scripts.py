"""Write the three Altium scripts of the Fab B Rev 2 X3 swap from tools/route/x3_3m/placement.json and
prep/keepouts.json (2026-12-03):

    python tools/route/x3_3m/emit_x3_scripts.py
        -> tools/FabB_X3Place.pas/.PrjScr    procedure X3Place    (after the ECO footprint swap)
           tools/FabB_X3Body.pas/.PrjScr     procedure X3Body     (after FabB_X3Place)
           tools/FabB_X3Keepout2.pas/.PrjScr procedure X3Keepout  (after the copper script)

FabB_X3Keepout2 (2026-12-03): the first FabB_X3Keepout refused on the board because X3's own G2 pad (real copper gap
0.10 mm to the X3STRIP box, which is drawn from X3's own pad geometry) reads closer through BoundingRectangle; the
check now skips X3's own pads (O.InComponent and O.Component.Name.Text = 'X3'). A new file name because a procedure
changed in an already-compiled .pas may not be recompiled by Altium.

Each script is its own .pas/.PrjScr (a procedure added to an already-compiled .pas is a silent no-op in Altium).
Guards: the focused document's path must contain \\Zulu_A7_Fab_B\\Rev_1_1\\Imported zulu_a7.PrjPcb\\zulu_a7_fab_b.PcbDoc,
built with Chr(92) (no backslash literal in the source), and the current board's file name must be
zulu_a7_fab_b.PcbDoc. API names are only those already proven on this board (FabB_SyncPlace / FabB_SyncBodies /
FabBDumpCopper / FabBLedPlace / no-PMOD Rev 4 NoPmodX3Body / NoPmodX3Tab).
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(os.path.dirname(HERE))
PL = json.load(open(os.path.join(HERE, 'placement.json')))
KO = json.load(open(os.path.join(HERE, 'prep', 'keepouts.json')))
X3 = PL['parts'][0]
BTN = PL['parts'][1]
assert X3['ref'] == 'X3' and BTN['ref'] == 'BTN'
# exact Altium values of md5 f3a2a8a8 (tools/sync_altium_read.py)
BTN_PADS_BEFORE = {'1': ('VCC3V3', 16.92510204, 10.84509896), '2': ('VCC3V3', 16.92510204, 14.99495096),
                   '3': ('N$BTN', 19.07495804, 10.84509896), '4': ('N$BTN', 19.07495804, 14.99495096)}
NEIGHBOURS = [('C158', 'C0201', 270.0, 18.09999936, 16.64992606), ('R135', 'R0201', 90.0, 20.52999958, 14.1849983)]
BTN_BODY = (BTN['x'] - 1.60, 12.92002496 - 2.10, BTN['x'] + 1.60, 12.92002496 + 2.10)   # PTS810 4.20 x 3.20, rot 90
HEIGHT = 1.85                                    # tools/body_heights.json height_max_mm['3M-2908-05WB-MG']


def f(v):
    return '%.6f' % v


GUARD = '''
Function TargetPath : String;
Var
    S : String;
Begin
    S := Chr(92);
    Result := S + 'Zulu_A7_Fab_B' + S + 'Rev_1_1' + S + 'Imported zulu_a7.PrjPcb' + S + 'zulu_a7_fab_b.PcbDoc';
End;

Function GuardBoard(Who : String) : IPCB_Board;
Var
    Doc : IDocument;
Begin
    Result := Nil;
    Doc := GetWorkspace.DM_FocusedDocument;
    If (Doc = Nil) Or (Pos(TargetPath, Doc.DM_FullPath) = 0) Then
    Begin
        ShowMessage('Refusing (' + Who + '): focus' + TargetPath + ' first; nothing changed.');
        Exit;
    End;
    Result := PCBServer.GetCurrentPCBBoard;
    If Result = Nil Then
    Begin
        ShowMessage('Refusing (' + Who + '): no PCB board is current; nothing changed.');
        Exit;
    End;
    If Pos('zulu_a7_fab_b.PcbDoc', Result.FileName) = 0 Then
    Begin
        ShowMessage('Refusing (' + Who + '): the current board is ' + Result.FileName + ', not zulu_a7_fab_b.PcbDoc; nothing changed.');
        Result := Nil;
        Exit;
    End;
End;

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

Function CompAt(Ref, Pat : String; Rot, X, Y, Tol : Double) : Boolean;
Var
    C : IPCB_Component;
    cx, cy : Double;
Begin
    Result := False;
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Exit;
    If C.Pattern <> Pat Then Exit;
    If C.Layer <> eTopLayer Then Exit;
    cx := CoordToMMs(C.X - Brd.XOrigin);
    cy := CoordToMMs(C.Y - Brd.YOrigin);
    If (Abs(cx - X) > Tol) Or (Abs(cy - Y) > Tol) Then Exit;
    If RotOff(C.Rotation, Rot) > 0.01 Then Exit;
    Result := True;
End;
'''

PADFN = '''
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
'''


def prjscr(name):
    return '[Design]\r\nVersion=1.0\r\n\r\n[Document1]\r\nDocumentPath=%s.pas\r\n' % name


def write(name, text):
    with open(os.path.join(TOOLS, name + '.pas'), 'w', newline='\r\n') as fh:
        fh.write(text)
    with open(os.path.join(TOOLS, name + '.PrjScr'), 'w', newline='') as fh:
        fh.write(prjscr(name))
    print('wrote', os.path.join(TOOLS, name + '.pas'))


# ------------------------------------------------------------------------------------------------ FabB_X3Place
def place():
    ae, ax = X3['pads_after_eco'], X3['pad_xy']
    L = ['''{ FabB_X3Place.pas -- GENERATED 2026-12-03 by tools/route/x3_3m/emit_x3_scripts.py from tools/route/x3_3m/placement.json;
  do not edit by hand. Fab B Rev 2: X3 Hirose DM3D-SF -> 3M 2908-05WB-MG with the card mouth WEST, as no-PMOD Rev 4.

  Run X3Place with zulu_a7_fab_b.PcbDoc focused AFTER (1) tools/route/x3_3m/lib_add_x3_3m.py put the footprint into
  zulu_a7.PcbLib, (2) the schematic X3 change and (3) the ECO (Design > Update PCB, only X3's footprint/parameter rows)
  swapped X3's footprint in place (origin %s, rotation 90 kept); save, close and reopen the board first.
  Preconditions (nothing moves unless all hold): X3 is 3M-2908-05WB-MG, Top, rotation 90, 12 pads with the microSD nets,
  every pad where the swap puts it (0.002 mm); BTN is PTS810 at %s rotation 90 with its 4 pads/nets;
  C158 and R135 at their places.
  Moves: X3 to (%.3f, %.3f), BTN +%.3f mm x to (%.6f, %.6f) (Rev 4 centring). Designators: X3 visible at %s
  rotation 0 (the old one would sit on G2), comment hidden; BTN's follows the part (+%.3f x).
  After the moves all 16 pads are re-measured (0.001 mm) and both designators (0.005 mm); a miss is DO NOT SAVE
  (close without saving and reopen). Next: tools/FabB_X3Body.pas, then the copper script. }

Var
    Brd    : IPCB_Board;
    Bad    : String;
    NBad   : Integer;
    NPadOk : Integer;
    Forced : String;
''' % (FmtXY_py(X3['origin_before']), FmtXY_py(BTN['origin_before']), X3['x'], X3['y'], BTN['dx'], BTN['x'], BTN['y'],
       FmtXY_py(X3['designator']['after']), BTN['dx'])]
    L.append(GUARD)
    L.append(PADFN)
    L.append('''
Procedure PrePad(Ref, PName, Net : String; X, Y : Double);
Var
    C : IPCB_Component;
    P : IPCB_Pad;
    px, py : Double;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Exit;
    P := FindPad(C, PName);
    If P = Nil Then
    Begin
        Fail(Ref + '-' + PName + ' pad is missing');
        Exit;
    End;
    If NetOf(P) <> Net Then
        Fail(Ref + '-' + PName + ' net is "' + NetOf(P) + '", expected "' + Net + '"');
    px := CoordToMMs(P.X - Brd.XOrigin);
    py := CoordToMMs(P.Y - Brd.YOrigin);
    If (Abs(px - X) > 0.002) Or (Abs(py - Y) > 0.002) Then
        Fail(Ref + '-' + PName + ' is at ' + FmtXY(px, py) + ', expected ' + FmtXY(X, Y));
End;

Procedure PreComp(Ref, Pat : String; NP : Integer; Rot, X, Y : Double);
Var
    C : IPCB_Component;
    cx, cy : Double;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then
    Begin
        Fail(Ref + ' is not on the board');
        Exit;
    End;
    If C.Pattern <> Pat Then
    Begin
        Fail(Ref + ' footprint is ' + C.Pattern + ', expected ' + Pat + ' (run the library copy and the ECO first)');
        Exit;
    End;
    If C.Layer <> eTopLayer Then Fail(Ref + ' is not on the Top side');
    If PadCount(C) <> NP Then Fail(Ref + ' has ' + IntToStr(PadCount(C)) + ' pads, expected ' + IntToStr(NP));
    cx := CoordToMMs(C.X - Brd.XOrigin);
    cy := CoordToMMs(C.Y - Brd.YOrigin);
    If (Abs(cx - X) > 0.002) Or (Abs(cy - Y) > 0.002) Then
        Fail(Ref + ' origin is ' + FmtXY(cx, cy) + ', expected ' + FmtXY(X, Y));
    If RotOff(C.Rotation, Rot) > 0.01 Then
        Fail(Ref + ' rotation is ' + FormatFloat('0.###', C.Rotation) + ', expected ' + FormatFloat('0.###', Rot));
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

Procedure VPad(Ref, PName : String; X, Y : Double);
Var
    C : IPCB_Component;
    P : IPCB_Pad;
    px, py : Double;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    P := FindPad(C, PName);
    If P = Nil Then
    Begin
        Fail(Ref + '-' + PName + ' missing after the move');
        Exit;
    End;
    px := CoordToMMs(P.X - Brd.XOrigin);
    py := CoordToMMs(P.Y - Brd.YOrigin);
    If (Abs(px - X) <= 0.001) And (Abs(py - Y) <= 0.001) Then
        NPadOk := NPadOk + 1
    Else
        Fail(Ref + '-' + PName + ' is at ' + FmtXY(px, py) + ', not ' + FmtXY(X, Y));
End;

{ designator: visibility, then manual auto-position and the anchor (FabB_SyncPlace Desig pattern) }
Procedure Desig(Ref : String; NOn : Boolean; X, Y, Rot : Double);
Var
    C : IPCB_Component;
    T : IPCB_Text;
    tx, ty : Double;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    C.BeginModify;
    C.NameOn := NOn;
    C.EndModify;
    T := C.Name;
    tx := CoordToMMs(T.XLocation - Brd.XOrigin);
    ty := CoordToMMs(T.YLocation - Brd.YOrigin);
    If (Abs(tx - X) > 0.002) Or (Abs(ty - Y) > 0.002) Or (RotOff(T.Rotation, Rot) > 0.01) Then
    Begin
        C.BeginModify;
        C.ChangeNameAutoposition(eAutoPos_Manual);
        T.BeginModify;
        T.MoveToXY(Brd.XOrigin + MMsToCoord(X), Brd.YOrigin + MMsToCoord(Y));
        T.Rotation := Rot;
        T.EndModify;
        C.EndModify;
        T.GraphicallyInvalidate;
        Forced := Forced + Ref + ' ';
    End;
    T := C.Name;
    tx := CoordToMMs(T.XLocation - Brd.XOrigin);
    ty := CoordToMMs(T.YLocation - Brd.YOrigin);
    If (Abs(tx - X) > 0.005) Or (Abs(ty - Y) > 0.005) Then
        Fail(Ref + ' designator is at ' + FmtXY(tx, ty) + ', not ' + FmtXY(X, Y));
    If C.NameOn <> NOn Then
        Fail(Ref + ' designator visibility did not take');
End;

Procedure X3Place;
Var
    C : IPCB_Component;
Begin
    Brd := GuardBoard('X3Place');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    NPadOk := 0;
    Forced := '';
''')
    L.append("    If CompAt('X3', '3M-2908-05WB-MG', 90, %s, %s, 0.002) Then" % (f(X3['x']), f(X3['y'])))
    L.append("    Begin\n        ShowMessage('X3Place: X3 is already at (%.3f, %.3f); nothing changed.');\n        Exit;\n    End;"
             % (X3['x'], X3['y']))
    L.append('\n    { ---- preconditions: nothing changes unless all of them hold ---- }')
    L.append("    PreComp('X3', '3M-2908-05WB-MG', 12, 90, %s, %s);" % (f(X3['origin_after_eco'][0]), f(X3['origin_after_eco'][1])))
    for k in ['1', '2', '3', '4', '5', '6', '7', '8', 'G1', 'G2', 'G3', 'G4']:
        L.append("    PrePad('X3', '%s', '%s', %s, %s);" % (k, X3['pad_nets'][k], f(ae[k][0]), f(ae[k][1])))
    L.append("    PreComp('BTN', 'PTS810', 4, 90, %s, %s);" % (f(BTN['origin_before'][0]), f(BTN['origin_before'][1])))
    for k, (n, x, y) in sorted(BTN_PADS_BEFORE.items()):
        L.append("    PrePad('BTN', '%s', '%s', %s, %s);" % (k, n, f(x), f(y)))
    for ref, pat, rot, x, y in NEIGHBOURS:
        L.append("    PreComp('%s', '%s', 2, %s, %s, %s);" % (ref, pat, f(rot), f(x), f(y)))
    L.append('''    If NBad > 0 Then
    Begin
        ShowMessage('Refusing: ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad);
        Exit;
    End;

    { ---- moves ---- }
    PCBServer.PreProcess;
    Try''')
    L.append("        PlaceXY('X3', %s, %s);" % (f(X3['x']), f(X3['y'])))
    L.append("        PlaceXY('BTN', %s, %s);" % (f(BTN['x']), f(BTN['y'])))
    L.append("        C := Brd.GetPcbComponentByRefDes('X3');\n        C.BeginModify;\n        C.CommentOn := False;\n        C.EndModify;")
    L.append("        Desig('X3', True, %s, %s, 0);" % (f(X3['designator']['after'][0]), f(X3['designator']['after'][1])))
    L.append("        Desig('BTN', True, %s, %s, 0);" % (f(BTN['designator']['after'][0]), f(BTN['designator']['after'][1])))
    L.append('''    Finally
        PCBServer.PostProcess;
    End;
    Brd.ViewManager_FullUpdate;

    { ---- re-measure every pad of both parts ---- }''')
    for k in ['1', '2', '3', '4', '5', '6', '7', '8', 'G1', 'G2', 'G3', 'G4']:
        L.append("    VPad('X3', '%s', %s, %s);" % (k, f(ax[k][0]), f(ax[k][1])))
    for k, (n, x, y) in sorted(BTN_PADS_BEFORE.items()):
        L.append("    VPad('BTN', '%s', %s, %s);" % (k, f(x + BTN['dx']), f(y)))
    L.append('''    If Not CompAt('X3', '3M-2908-05WB-MG', 90, %s, %s, 0.002) Then Fail('X3 origin/rotation after the move');
    If Not CompAt('BTN', 'PTS810', 90, %s, %s, 0.002) Then Fail('BTN origin/rotation after the move');
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE: ' + IntToStr(NBad) + ' check(s) failed after the moves (' + IntToStr(NPadOk) +
            ' of 16 pads in place). Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad)
    Else
        ShowMessage('X3Place OK: X3 at (%.3f, %.3f) rotation 90 (mouth west), BTN at (%.4f, %.4f); 16 of 16 pads within ' +
            '0.001 mm; designators set (forced to manual: ' + Forced + '). Next: FabB_X3Body, then the copper script. ' +
            'Save only after the copper script reports success.');
End;
''' % (f(X3['x']), f(X3['y']), f(BTN['x']), f(BTN['y']), X3['x'], X3['y'], BTN['x'], BTN['y']))
    write('FabB_X3Place', '\n'.join(L))


def FmtXY_py(p):
    return '(%.4f, %.4f)' % (p[0], p[1])


# ------------------------------------------------------------------------------------------------ FabB_X3Body
def body():
    m = X3['body_mech13']['main']
    t = X3['body_mech13']['lock_housing']
    L = ['''{ FabB_X3Body.pas -- GENERATED 2026-12-03 by tools/route/x3_3m/emit_x3_scripts.py; do not edit by hand.
  Fab B Rev 2: the 3D bodies of X3 = 3M 2908-05WB-MG (TS-2197-02), as no-PMOD Rev 4 NoPmodX3Body.pas + NoPmodX3Tab.pas:
    main body     x %.2f..%.2f, y %.2f..%.2f (14.20 x 14.00)
    lock housing  x %.2f..%.2f, y %.2f..%.2f (1.0 mm proud of the 14.20 edge at the G1 / mouth corner)
  both extruded %.2f mm (tools/body_heights.json), Mechanical 13, projected Top, standoff 0, colour $808080 -- the boxes
  tools/body_check.py builds from tools/body_mech.json X3 (off + extra).
  Run X3Body with zulu_a7_fab_b.PcbDoc focused after FabB_X3Place. Refuses unless X3 is the 3M footprint at
  (%.3f, %.3f) rotation 90 Top. The ECO footprint swap leaves X3 with no body (the Hirose body went with the old
  footprint): 0 bodies -> both added; 1 body (anything) -> removed and both added; 2 bodies matching both boxes (0.02 mm)
  -> already done, nothing changed; anything else -> refuses. Also checks that BTN's single body moved with it
  (x %.3f..%.3f, y %.2f..%.2f). Re-counts after; a miss is DO NOT SAVE. }

Var
    Brd   : IPCB_Board;
    Bad   : String;
    NBad  : Integer;
''' % (m[0], m[2], m[1], m[3], t[0], t[2], t[1], t[3], HEIGHT, X3['x'], X3['y'], BTN_BODY[0], BTN_BODY[2], BTN_BODY[1],
       BTN_BODY[3])]
    L.append(GUARD)
    L.append('''
{ bodies of Ref: count, and how many match box A and box B within 0.02 mm (outline bounding box) }
Function Bodies(Ref : String; Var NA, NB : Integer; AX0, AY0, AX1, AY1, BX0, BY0, BX1, BY1 : Double) : Integer;
Var
    It : IPCB_BoardIterator;
    B  : IPCB_ComponentBody;
    Rc : TCoordRect;
    x0, y0, x1, y1 : Double;
Begin
    Result := 0;
    NA := 0;
    NB := 0;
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
                x0 := CoordToMMs(Rc.Left - Brd.XOrigin);
                y0 := CoordToMMs(Rc.Bottom - Brd.YOrigin);
                x1 := CoordToMMs(Rc.Right - Brd.XOrigin);
                y1 := CoordToMMs(Rc.Top - Brd.YOrigin);
                If (Abs(x0 - AX0) < 0.02) And (Abs(y0 - AY0) < 0.02) And (Abs(x1 - AX1) < 0.02) And (Abs(y1 - AY1) < 0.02) Then NA := NA + 1;
                If (Abs(x0 - BX0) < 0.02) And (Abs(y0 - BY0) < 0.02) And (Abs(x1 - BX1) < 0.02) And (Abs(y1 - BY1) < 0.02) Then NB := NB + 1;
            End;
        End;
        B := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

Function FirstBody(Ref : String) : IPCB_ComponentBody;
Var
    It : IPCB_BoardIterator;
    B  : IPCB_ComponentBody;
Begin
    Result := Nil;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eComponentBodyObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    B := It.FirstPCBObject;
    While B <> Nil Do
    Begin
        If B.InComponent Then
            If B.Component.Name.Text = Ref Then Result := B;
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
    B.BodyProjection := eBoardSide_Top;
    Md := B.ModelFactory_CreateExtruded(0, MMsToCoord(H), $808080);
    B.SetModel(Md);
    Cm.AddPCBObject(B);
    Brd.AddPCBObject(B);
End;

Procedure X3Body;
Var
    Cm  : IPCB_Component;
    Old : IPCB_ComponentBody;
    n, na, nb, k1, k2 : Integer;
    Removed : String;
Begin
    Brd := GuardBoard('X3Body');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    Removed := 'none';''')
    A = '%s, %s, %s, %s' % (f(m[0]), f(m[1]), f(m[2]), f(m[3]))
    B = '%s, %s, %s, %s' % (f(t[0]), f(t[1]), f(t[2]), f(t[3]))
    BB = '%s, %s, %s, %s' % tuple(f(v) for v in BTN_BODY)
    L.append('''    If Not CompAt('X3', '3M-2908-05WB-MG', 90, %s, %s, 0.002) Then
    Begin
        ShowMessage('Refusing (X3Body): X3 is not the 3M-2908-05WB-MG at (%.3f, %.3f) rotation 90 Top; run FabB_X3Place first. Nothing changed.');
        Exit;
    End;
    If Not CompAt('BTN', 'PTS810', 90, %s, %s, 0.002) Then
    Begin
        ShowMessage('Refusing (X3Body): BTN is not at (%.4f, %.4f); run FabB_X3Place first. Nothing changed.');
        Exit;
    End;
    Cm := Brd.GetPcbComponentByRefDes('X3');
    n := Bodies('X3', na, nb, %s, %s);
    If (n = 2) And (na = 1) And (nb = 1) Then
    Begin
        ShowMessage('X3Body: X3 already has both 3M bodies; nothing changed.');
        Exit;
    End;
    If n > 1 Then
    Begin
        ShowMessage('Refusing (X3Body): X3 owns ' + IntToStr(n) + ' bodies that are not exactly the two 3M bodies; nothing changed.');
        Exit;
    End;
    PCBServer.PreProcess;
    Try
        If n = 1 Then
        Begin
            Old := FirstBody('X3');
            Removed := 'one old body';
            Cm.RemovePCBObject(Old);
            Brd.RemovePCBObject(Old);
        End;
        AddBody(Cm, %s, %.2f);
        AddBody(Cm, %s, %.2f);
    Finally
        PCBServer.PostProcess;
    End;
    Brd.ViewManager_FullUpdate;
    n := Bodies('X3', na, nb, %s, %s);
    If (n <> 2) Or (na <> 1) Or (nb <> 1) Then
        Fail('X3 has ' + IntToStr(n) + ' bodies after the change (main matches ' + IntToStr(na) + ', housing ' + IntToStr(nb) + ')');
    k1 := Bodies('BTN', k2, na, %s, %s);
    If (k1 <> 1) Or (k2 <> 1) Then
        Fail('BTN has ' + IntToStr(k1) + ' bodies, ' + IntToStr(k2) + ' at the moved box (did it follow the part?)');
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE: ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad)
    Else
        ShowMessage('X3Body OK: removed ' + Removed + '; added the 3M body (%.2f x %.2f) and the lock housing, %.2f mm, ' +
            'Mechanical 13, Top. BTN body moved with BTN. Next: the copper script, then FabB_X3Keepout.');
End;
''' % (f(X3['x']), f(X3['y']), X3['x'], X3['y'], f(BTN['x']), f(BTN['y']), BTN['x'], BTN['y'], A, B, A, HEIGHT, B, HEIGHT,
       A, B, BB, BB, m[2] - m[0], m[3] - m[1], HEIGHT))
    write('FabB_X3Body', '\n'.join(L))


# ------------------------------------------------------------------------------------------------ FabB_X3Keepout
def keepout():
    boxes = [(k['name'], k['box']) for k in KO['keepouts'] if k.get('board_keepout')]
    assert len(boxes) == 9, boxes
    L = ['''{ FabB_X3Keepout2 (2026-12-03: X3 own-pad exemption added) -- was FabB_X3Keepout.pas -- GENERATED 2026-12-03 by tools/route/x3_3m/emit_x3_scripts.py from
  tools/route/x3_3m/prep/keepouts.json; do not edit by hand.
  Fab B Rev 2, X3 = 3M 2908-05WB-MG at (%.3f, %.3f) rotation 90: %d Top Layer keep-out FILLS, so DRC keeps them free:
    X3STRIP  the 3M 'pattern prohibition area' (TS-2197-02 sheet 3, footprint X 6.65..7.25, Y -7.40..5.50 = board
             x 3.40..16.30, y 19.35..19.95) under the shell's GND flange; the fill starts at x 3.50 so the 0.09 mm
             Clearance rule does not hit G2 (x <= 3.40). On Rev 4 it was not drawn (prep2.py only kept it clear).
    SLOT1-8  the open contact-spring slots (TS-2197-02 sheet 2 bottom view, measured from the drawing, +~0.03 mm):
             no Top copper and no via with a Top land under a spring (Rev 4 review: VU vias under pins 1-2's slots).
  A Top keep-out bars Top tracks/pads and every via whose span starts on Top (through and Top-L2 microvias); inner
  layers and the Bottom are not restricted. Altium's Clearance rule (All, All) 0.09 mm applies around each fill.
  Run X3Keepout with zulu_a7_fab_b.PcbDoc focused AFTER FabB_X3Place, FabB_X3Body and the copper script. Refuses,
  changing nothing, unless X3 is at its new place, none of these fills exists yet, and no Top copper (track, arc,
  fill, region, via with a Top land, pad on Top / multi-layer) comes within 0.09 mm of a box (listed if it does).
  Then adds the fills and re-counts them. Check in the Properties panel that Via / Track / Copper / SMD Pad / TH Pad
  restrictions are ticked (the default for a new keep-out). Then repour, rebuild connections, save, DRC. }

Var
    Brd   : IPCB_Board;
    Bad   : String;
    NBad  : Integer;
''' % (X3['x'], X3['y'], len(boxes))]
    L.append(GUARD)
    L.append('''
{ keep-out box k (1..%d): name, and x0 y0 x1 y1 in board mm }
Function KBox(k : Integer; Var x0, y0, x1, y1 : Double) : String;
Begin
    Result := '';''' % len(boxes))
    for i, (n, b) in enumerate(boxes, 1):
        L.append("    If k = %d Then Begin Result := '%s'; x0 := %s; y0 := %s; x1 := %s; y1 := %s; End;" % (
            i, n, f(b[0]), f(b[1]), f(b[2]), f(b[3])))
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
    k  : Integer;
    hit : Boolean;
    x0, y0, x1, y1 : Double;
    what, nm : String;
Begin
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
                If (O.Layer = eTopLayer) And (Not O.IsKeepout) Then
                Begin
                    hit := TrackNear(k, CoordToMMs(O.X1 - Brd.XOrigin), CoordToMMs(O.Y1 - Brd.YOrigin),
                                     CoordToMMs(O.X2 - Brd.XOrigin), CoordToMMs(O.Y2 - Brd.YOrigin), CoordToMMs(O.Width) / 2);
                    what := 'track';
                End;
            End
            Else If O.ObjectId = eViaObject Then
            Begin
                If O.LowLayer = eTopLayer Then
                Begin
                    x0 := CoordToMMs(O.X - Brd.XOrigin);
                    y0 := CoordToMMs(O.Y - Brd.YOrigin);
                    hit := NearBox(k, x0, y0, x0, y0, CoordToMMs(O.Size) / 2);
                    what := 'via (' + FormatFloat('0.000', x0) + ', ' + FormatFloat('0.000', y0) + ')';
                End;
            End
            Else If (O.Layer = eTopLayer) Or ((O.ObjectId = ePadObject) And (O.Layer = eMultiLayer)) Then
            Begin
                { X3's own pads are exempt: the keep-out boxes are drawn from X3's own pad geometry (the strip 0.10 mm
                  off G2), and a pad's BoundingRectangle reads larger than its copper, so G2 tripped the 0.09 test. }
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
                Fail(what + ' ' + NN(O) + ' within 0.09 mm of ' + KBox(k, x0, y0, x1, y1));
        End;
        O := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

{ Top keep-out fills that match box k within 0.005 mm }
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
        If F.IsKeepout And (F.Layer = eTopLayer) Then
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

Procedure X3Keepout;
Var
    F : IPCB_Fill;
    k, n : Integer;
    x0, y0, x1, y1 : Double;
    nm : String;
Begin
    Brd := GuardBoard('X3Keepout');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;''' % len(boxes))
    L.append('''    If Not CompAt('X3', '3M-2908-05WB-MG', 90, %s, %s, 0.002) Then
    Begin
        ShowMessage('Refusing (X3Keepout): X3 is not the 3M-2908-05WB-MG at (%.3f, %.3f) rotation 90 Top; nothing changed.');
        Exit;
    End;
    n := 0;
    For k := 1 To %d Do n := n + FillsAt(k);
    If n > 0 Then
    Begin
        ShowMessage('Refusing (X3Keepout): ' + IntToStr(n) + ' of these keep-out fills already exist; nothing changed.');
        Exit;
    End;
    CheckCopper;
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing (X3Keepout): ' + IntToStr(NBad) + ' Top copper object(s) within 0.09 mm of a keep-out box ' +
            '(run the copper script first, or fix these); nothing changed.' + #13#10 + Bad);
        Exit;
    End;
    PCBServer.PreProcess;
    Try
        For k := 1 To %d Do
        Begin
            nm := KBox(k, x0, y0, x1, y1);
            F := PCBServer.PCBObjectFactory(eFillObject, eNoDimension, eCreate_Default);
            F.X1Location := Brd.XOrigin + MMsToCoord(x0);
            F.Y1Location := Brd.YOrigin + MMsToCoord(y0);
            F.X2Location := Brd.XOrigin + MMsToCoord(x1);
            F.Y2Location := Brd.YOrigin + MMsToCoord(y1);
            F.Rotation := 0;
            F.Layer := eTopLayer;
            F.IsKeepout := True;
            Brd.AddPCBObject(F);
        End;
    Finally
        PCBServer.PostProcess;
    End;
    Brd.ViewManager_FullUpdate;
    For k := 1 To %d Do
        If FillsAt(k) <> 1 Then Fail(KBox(k, x0, y0, x1, y1) + ' fill not found once after adding');
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE: ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad)
    Else
        ShowMessage('X3Keepout OK: %d Top keep-out fills added (X3STRIP + SLOT1-8). Check their restrictions in the ' +
            'Properties panel, then Repour All, rebuild connections, save, DRC.');
End;
''' % (f(X3['x']), f(X3['y']), X3['x'], X3['y'], len(boxes), len(boxes), len(boxes), len(boxes)))
    write('FabB_X3Keepout2', '\n'.join(L))


if __name__ == '__main__':
    place()
    body()
    keepout()

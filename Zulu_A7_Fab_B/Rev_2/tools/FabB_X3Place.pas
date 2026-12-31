{ FabB_X3Place.pas -- GENERATED 2026-12-03 by tools/route/x3_3m/emit_x3_scripts.py from tools/route/x3_3m/placement.json;
  do not edit by hand. Fab B Rev 2: X3 Hirose DM3D-SF -> 3M 2908-05WB-MG with the card mouth WEST, as no-PMOD Rev 4.

  Run X3Place with zulu_a7_fab_b.PcbDoc focused AFTER (1) tools/route/x3_3m/lib_add_x3_3m.py put the footprint into
  zulu_a7.PcbLib, (2) the schematic X3 change and (3) the ECO (Design > Update PCB, only X3's footprint/parameter rows)
  swapped X3's footprint in place (origin (8.8000, 12.4750), rotation 90 kept); save, close and reopen the board first.
  Preconditions (nothing moves unless all hold): X3 is 3M-2908-05WB-MG, Top, rotation 90, 12 pads with the microSD nets,
  every pad where the swap puts it (0.002 mm); BTN is PTS810 at (18.0000, 12.9200) rotation 90 with its 4 pads/nets;
  C158 and R135 at their places.
  Moves: X3 to (8.900, 12.700), BTN +0.475 mm x to (18.475030, 12.920025) (Rev 4 centring). Designators: X3 visible at (4.5000, 20.2000)
  rotation 0 (the old one would sit on G2), comment hidden; BTN's follows the part (+0.475 x).
  After the moves all 16 pads are re-measured (0.001 mm) and both designators (0.005 mm); a miss is DO NOT SAVE
  (close without saving and reopen). Next: tools/FabB_X3Body.pas, then the copper script. }

Var
    Brd    : IPCB_Board;
    Bad    : String;
    NBad   : Integer;
    NPadOk : Integer;
    Forced : String;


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

    If CompAt('X3', '3M-2908-05WB-MG', 90, 8.900000, 12.700000, 0.002) Then
    Begin
        ShowMessage('X3Place: X3 is already at (8.900, 12.700); nothing changed.');
        Exit;
    End;

    { ---- preconditions: nothing changes unless all of them hold ---- }
    PreComp('X3', '3M-2908-05WB-MG', 12, 90, 8.799998, 12.475007);
    PrePad('X3', '1', 'SD-DAT2', 5.199998, 10.535007);
    PrePad('X3', '2', 'SD-DAT3', 5.599998, 11.635007);
    PrePad('X3', '3', 'SD-CMD', 5.199998, 12.735007);
    PrePad('X3', '4', 'VCC3V3', 4.999998, 13.835007);
    PrePad('X3', '5', 'SD-CLK', 5.199998, 14.935007);
    PrePad('X3', '6', 'GND', 4.999998, 16.035007);
    PrePad('X3', '7', 'SD-DAT0', 5.199998, 17.135007);
    PrePad('X3', '8', 'SD-DAT1', 5.199998, 18.235007);
    PrePad('X3', 'G1', 'GND', 1.349998, 5.875007);
    PrePad('X3', 'G2', 'GND', 2.349998, 19.025007);
    PrePad('X3', 'G3', 'GND', 15.499998, 11.725007);
    PrePad('X3', 'G4', 'GND', 15.499998, 17.425007);
    PreComp('BTN', 'PTS810', 4, 90, 18.000030, 12.920025);
    PrePad('BTN', '1', 'VCC3V3', 16.925102, 10.845099);
    PrePad('BTN', '2', 'VCC3V3', 16.925102, 14.994951);
    PrePad('BTN', '3', 'N$BTN', 19.074958, 10.845099);
    PrePad('BTN', '4', 'N$BTN', 19.074958, 14.994951);
    PreComp('C158', 'C0201', 2, 270.000000, 18.099999, 16.649926);
    PreComp('R135', 'R0201', 2, 90.000000, 20.530000, 14.184998);
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing: ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad);
        Exit;
    End;

    { ---- moves ---- }
    PCBServer.PreProcess;
    Try
        PlaceXY('X3', 8.900000, 12.700000);
        PlaceXY('BTN', 18.475030, 12.920025);
        C := Brd.GetPcbComponentByRefDes('X3');
        C.BeginModify;
        C.CommentOn := False;
        C.EndModify;
        Desig('X3', True, 4.500000, 20.200000, 0);
        Desig('BTN', True, 17.408548, 9.067759, 0);
    Finally
        PCBServer.PostProcess;
    End;
    Brd.ViewManager_FullUpdate;

    { ---- re-measure every pad of both parts ---- }
    VPad('X3', '1', 5.300000, 10.760000);
    VPad('X3', '2', 5.700000, 11.860000);
    VPad('X3', '3', 5.300000, 12.960000);
    VPad('X3', '4', 5.100000, 14.060000);
    VPad('X3', '5', 5.300000, 15.160000);
    VPad('X3', '6', 5.100000, 16.260000);
    VPad('X3', '7', 5.300000, 17.360000);
    VPad('X3', '8', 5.300000, 18.460000);
    VPad('X3', 'G1', 1.450000, 6.100000);
    VPad('X3', 'G2', 2.450000, 19.250000);
    VPad('X3', 'G3', 15.600000, 11.950000);
    VPad('X3', 'G4', 15.600000, 17.650000);
    VPad('BTN', '1', 17.400102, 10.845099);
    VPad('BTN', '2', 17.400102, 14.994951);
    VPad('BTN', '3', 19.549958, 10.845099);
    VPad('BTN', '4', 19.549958, 14.994951);
    If Not CompAt('X3', '3M-2908-05WB-MG', 90, 8.900000, 12.700000, 0.002) Then Fail('X3 origin/rotation after the move');
    If Not CompAt('BTN', 'PTS810', 90, 18.475030, 12.920025, 0.002) Then Fail('BTN origin/rotation after the move');
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE: ' + IntToStr(NBad) + ' check(s) failed after the moves (' + IntToStr(NPadOk) +
            ' of 16 pads in place). Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad)
    Else
        ShowMessage('X3Place OK: X3 at (8.900, 12.700) rotation 90 (mouth west), BTN at (18.4750, 12.9200); 16 of 16 pads within ' +
            '0.001 mm; designators set (forced to manual: ' + Forced + '). Next: FabB_X3Body, then the copper script. ' +
            'Save only after the copper script reports success.');
End;

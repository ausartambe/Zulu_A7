{ FabB4_J1Place.pas -- GENERATED 2026-12-11 by tools/route/rev4/j1/final/emit_j1_scripts.py; do not edit by hand.
  Fab B Rev 4 J1 step (owner 2026-12-11: J1 west, board 2.70 in; judged plan B v6, tools/route/rev4/j1/DECISION.md).
  RUN FIRST, on the saved post-JTAG board.  Moves (origins mm, Components6-calibrated in j1/final/placement.json):
    J1   (66.4000, 12.7000) rot 90 TOP -> (65.1300, 12.7000) rot 90 TOP
    R26  (63.1501, 5.6500) rot 0 BOTTOM -> (63.1501, 22.5900) rot 0 BOTTOM
    R29  (63.1501, 8.4900) rot 0 BOTTOM -> (61.1000, 9.8500) rot 180 BOTTOM
    R32  (63.1501, 11.3300) rot 0 BOTTOM -> (59.0500, 9.8500) rot 180 BOTTOM
    R90  (63.1501, 14.1700) rot 0 BOTTOM -> (61.1000, 2.8100) rot 180 BOTTOM
    R93  (63.1501, 17.0100) rot 0 BOTTOM -> (61.1000, 22.5900) rot 180 BOTTOM
  Rev_1_2 PlaceRN pattern with NAMED anchor pads (set rotation, then origin; accepted only when both anchors land within
  0.001 mm).  A placement moves component primitives only (J1's pin-1 dot arc, Mechanical 7 outline, hidden designator /
  comment and 3D body ride with J1); the free copper stays, so j1/final/base_moved.json is what FabBCopper_Rev4J1 expects.
  Preconditions (nothing changes unless ALL hold): the JTAG step's seven movers at jtag/final/placement.json "new"; the six
  parts' footprint, side, origin (0.002 mm) and rotation; designators and comments hidden; pad counts; all 22 pads' names,
  nets and places (0.002 mm); J1 owns exactly one Top Overlay arc, at (63.4000, 19.0500) r 0.10 w 0.20.  After: origins, 22 pads within
  0.001 mm with their nets, designators / comments still hidden, J1's dot at (62.1300, 19.0500); any miss is DO NOT SAVE.
  Procedure PlaceJ1Rev4. }

Var
    Brd    : IPCB_Board;
    Bad    : String;
    NBad   : Integer;
    NPadOk : Integer;
    Info   : String;

Function TargetPath : String;
Var
    S : String;
Begin
    S := Chr(92);
    Result := S + 'Zulu_A7_Fab_B' + S + 'Rev_1_3' + S + 'Imported zulu_a7.PrjPcb' + S + 'zulu_a7_fab_b.PcbDoc';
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
        ShowMessage('Refusing (' + Who + '): the current board is ' + Result.FileName + ', not the Rev 4 board; nothing changed.');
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

Function MX(C : TCoord) : Double;
Begin
    Result := CoordToMMs(C - Brd.XOrigin);
End;

Function MY(C : TCoord) : Double;
Begin
    Result := CoordToMMs(C - Brd.YOrigin);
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

{ part Ref: designator visibility as wanted (WantName), comment hidden, NP pads }
Procedure ShowOk(Ref, Stage : String; WantName : Boolean; NP : Integer);
Var
    C : IPCB_Component;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Begin Fail(Stage + ': ' + Ref + ' is not on the board'); Exit; End;
    If C.NameOn And (Not WantName) Then Fail(Stage + ': ' + Ref + ' designator is shown (expected hidden)');
    If (Not C.NameOn) And WantName Then Fail(Stage + ': ' + Ref + ' designator is hidden (expected shown)');
    If C.CommentOn Then Fail(Stage + ': ' + Ref + ' comment is shown (the silk plan assumes it hidden)');
    If PadCount(C) <> NP Then Fail(Stage + ': ' + Ref + ' has ' + IntToStr(PadCount(C)) + ' pads, expected ' + IntToStr(NP));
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

{ FabB3_Place PlaceR with NAMED pads (LD6: K / A, R136: 1 / 2): set the rotation, then the origin; accepted only when
  both pads land on the planned spots within 0.001 mm, trying +90 steps.  The side never changes (Top, checked before). }
Procedure PlaceRN(Ref : String; Rot, X, Y : Double; PA : String; XA, YA : Double; PB : String; XB, YB : Double);
Var
    k  : Integer;
    ok : Boolean;
    r  : Double;
Begin
    ok := False;
    k := 0;
    While (Not ok) And (k < 4) Do
    Begin
        r := Rot + 90 * k;
        While r >= 360 Do r := r - 360;
        PlaceAt(Ref, r, X, Y);
        ok := PadAt(Ref, PA, XA, YA) And PadAt(Ref, PB, XB, YB);
        k := k + 1;
    End;
    If Not ok Then
        Fail('after: ' + Ref + ' pads ' + PA + '/' + PB + ' do not land on ' + FmtXY(XA, YA) + ' / ' + FmtXY(XB, YB) + ' at any rotation')
    Else
        Info := Info + Ref + ' rotation ' + FormatFloat('0.#', r) + '; ';
End;

Procedure PlaceJ1Rev4;
Var
    Why : String;
    Cm  : IPCB_Component;
    A   : IPCB_Arc;
    na  : Integer;
Begin
    Brd := GuardBoard('PlaceJ1Rev4');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    NPadOk := 0;
    Info := '';
    If CompOk('J1', '2X06', False, 90.0, 65.1300, 12.7000, 0.002, Why) Then
    Begin
        ShowMessage('PlaceJ1Rev4: J1 is already at (65.1300, 12.7000) rot 90; nothing changed (was this script run before?).');
        Exit;
    End;
    { the JTAG step is on the board (post-JTAG preconditions) }
    If Not CompOk('JP3', '1X03-NOSILK', False, 0.0, 11.4200, 21.0000, 0.002, Why) Then Fail('before (JTAG step not applied?): ' + Why);
    If Not CompOk('JP4', '1X03-NOSILK', False, 0.0, 3.8000, 21.0000, 0.002, Why) Then Fail('before (JTAG step not applied?): ' + Why);
    If Not CompOk('C11', 'C0402', True, 0.0, 4.6499, 22.3400, 0.002, Why) Then Fail('before (JTAG step not applied?): ' + Why);
    If Not CompOk('C12', 'C0402', True, 0.0, 6.9498, 22.3400, 0.002, Why) Then Fail('before (JTAG step not applied?): ' + Why);
    If Not CompOk('C13', 'C0603', True, 180.0, 2.1500, 19.5900, 0.002, Why) Then Fail('before (JTAG step not applied?): ' + Why);
    If Not CompOk('R34', '742C083', True, 90.0, 14.4200, 17.5900, 0.002, Why) Then Fail('before (JTAG step not applied?): ' + Why);
    If Not CompOk('R35', 'R0402', True, 180.0, 10.5700, 22.3400, 0.002, Why) Then Fail('before (JTAG step not applied?): ' + Why);
    { the six movers at their post-JTAG places }
    If Not CompOk('J1', '2X06', False, 90.0, 66.4000, 12.7000, 0.002, Why) Then Fail('before: ' + Why);
    ShowOk('J1', 'before', False, 12);
    PrePad('J1', '1', 'PMOD-1', 65.1300, 19.0500);
    PrePad('J1', '2', 'PMOD-2', 65.1300, 16.5100);
    PrePad('J1', '3', 'PMOD-3', 65.1300, 13.9700);
    PrePad('J1', '4', 'PMOD-4', 65.1300, 11.4300);
    PrePad('J1', '5', 'GND', 65.1300, 8.8900);
    PrePad('J1', '6', 'VCC3V3', 65.1300, 6.3500);
    PrePad('J1', '7', 'PMOD-7', 67.6700, 19.0500);
    PrePad('J1', '8', 'PMOD-8', 67.6700, 16.5100);
    PrePad('J1', '9', 'PMOD-9', 67.6700, 13.9700);
    PrePad('J1', '10', 'PMOD-10', 67.6700, 11.4300);
    PrePad('J1', '11', 'GND', 67.6700, 8.8900);
    PrePad('J1', '12', 'VCC3V3', 67.6700, 6.3500);
    If Not CompOk('R26', 'R0201', True, 0.0, 63.1501, 5.6500, 0.002, Why) Then Fail('before: ' + Why);
    ShowOk('R26', 'before', False, 2);
    PrePad('R26', '1', 'JA1', 62.8501, 5.6500);
    PrePad('R26', '2', 'PMOD-1', 63.4500, 5.6500);
    If Not CompOk('R29', 'R0201', True, 0.0, 63.1501, 8.4900, 0.002, Why) Then Fail('before: ' + Why);
    ShowOk('R29', 'before', False, 2);
    PrePad('R29', '1', 'JA4', 62.8501, 8.4900);
    PrePad('R29', '2', 'PMOD-4', 63.4500, 8.4900);
    If Not CompOk('R32', 'R0201', True, 0.0, 63.1501, 11.3300, 0.002, Why) Then Fail('before: ' + Why);
    ShowOk('R32', 'before', False, 2);
    PrePad('R32', '1', 'PMOD-9', 62.8501, 11.3300);
    PrePad('R32', '2', 'JA9', 63.4500, 11.3300);
    If Not CompOk('R90', 'R0201', True, 0.0, 63.1501, 14.1700, 0.002, Why) Then Fail('before: ' + Why);
    ShowOk('R90', 'before', False, 2);
    PrePad('R90', '1', 'TDI', 62.8501, 14.1700);
    PrePad('R90', '2', 'VCC3V3', 63.4500, 14.1700);
    If Not CompOk('R93', 'R0201', True, 0.0, 63.1501, 17.0100, 0.002, Why) Then Fail('before: ' + Why);
    ShowOk('R93', 'before', False, 2);
    PrePad('R93', '1', 'UART_FT_CTS#', 62.8501, 17.0100);
    PrePad('R93', '2', 'VCC3V3', 63.4500, 17.0100);
    Cm := Brd.GetPcbComponentByRefDes('J1');
    A := Nil;
    If Cm <> Nil Then A := OwnArc(Cm, na);
    If (A = Nil) Or (na <> 1) Then Fail('before: J1 must own exactly one Top Overlay arc (its pin-1 dot)')
    Else If (Abs(MX(A.XCenter) - 63.4000) > 0.003) Or (Abs(MY(A.YCenter) - 19.0500) > 0.003) Or (Abs(CoordToMMs(A.Radius) - 0.1) > 0.002) Or
            (Abs(CoordToMMs(A.LineWidth) - 0.2) > 0.002) Then
        Fail('before: J1 dot is at ' + FmtXY(MX(A.XCenter), MY(A.YCenter)) + ', expected (63.4000, 19.0500) (r 0.10, w 0.20)');
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing (PlaceJ1Rev4): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad);
        Exit;
    End;

    { ---- apply ---- }
    PCBServer.PreProcess;
    Try
        PlaceRN('J1', 90.0, 65.1300, 12.7000, '1', 63.8600, 19.0500, '12', 66.4000, 6.3500);
        PlaceRN('R26', 0.0, 63.1501, 22.5900, '1', 62.8501, 22.5900, '2', 63.4500, 22.5900);
        PlaceRN('R29', 180.0, 61.1000, 9.8500, '1', 61.4000, 9.8500, '2', 60.8001, 9.8500);
        PlaceRN('R32', 180.0, 59.0500, 9.8500, '1', 59.3500, 9.8500, '2', 58.7501, 9.8500);
        PlaceRN('R90', 180.0, 61.1000, 2.8100, '1', 61.4000, 2.8100, '2', 60.8001, 2.8100);
        PlaceRN('R93', 180.0, 61.1000, 22.5900, '1', 61.4000, 22.5900, '2', 60.8001, 22.5900);
    Finally
        PCBServer.PostProcess;
    End;
    Brd.ViewManager_FullUpdate;

    { ---- after ---- }
    If Not CompOk('J1', '2X06', False, 90.0, 65.1300, 12.7000, 0.002, Why) Then Fail('after: ' + Why);
    ShowOk('J1', 'after', False, 12);
    If Not CompOk('R26', 'R0201', True, 0.0, 63.1501, 22.5900, 0.002, Why) Then Fail('after: ' + Why);
    ShowOk('R26', 'after', False, 2);
    If Not CompOk('R29', 'R0201', True, 180.0, 61.1000, 9.8500, 0.002, Why) Then Fail('after: ' + Why);
    ShowOk('R29', 'after', False, 2);
    If Not CompOk('R32', 'R0201', True, 180.0, 59.0500, 9.8500, 0.002, Why) Then Fail('after: ' + Why);
    ShowOk('R32', 'after', False, 2);
    If Not CompOk('R90', 'R0201', True, 180.0, 61.1000, 2.8100, 0.002, Why) Then Fail('after: ' + Why);
    ShowOk('R90', 'after', False, 2);
    If Not CompOk('R93', 'R0201', True, 180.0, 61.1000, 22.5900, 0.002, Why) Then Fail('after: ' + Why);
    ShowOk('R93', 'after', False, 2);
    VPad('J1', '1', 'PMOD-1', 63.8600, 19.0500);
    VPad('J1', '2', 'PMOD-2', 63.8600, 16.5100);
    VPad('J1', '3', 'PMOD-3', 63.8600, 13.9700);
    VPad('J1', '4', 'PMOD-4', 63.8600, 11.4300);
    VPad('J1', '5', 'GND', 63.8600, 8.8900);
    VPad('J1', '6', 'VCC3V3', 63.8600, 6.3500);
    VPad('J1', '7', 'PMOD-7', 66.4000, 19.0500);
    VPad('J1', '8', 'PMOD-8', 66.4000, 16.5100);
    VPad('J1', '9', 'PMOD-9', 66.4000, 13.9700);
    VPad('J1', '10', 'PMOD-10', 66.4000, 11.4300);
    VPad('J1', '11', 'GND', 66.4000, 8.8900);
    VPad('J1', '12', 'VCC3V3', 66.4000, 6.3500);
    VPad('R26', '1', 'JA1', 62.8501, 22.5900);
    VPad('R26', '2', 'PMOD-1', 63.4500, 22.5900);
    VPad('R29', '1', 'JA4', 61.4000, 9.8500);
    VPad('R29', '2', 'PMOD-4', 60.8001, 9.8500);
    VPad('R32', '1', 'PMOD-9', 59.3500, 9.8500);
    VPad('R32', '2', 'JA9', 58.7501, 9.8500);
    VPad('R90', '1', 'TDI', 61.4000, 2.8100);
    VPad('R90', '2', 'VCC3V3', 60.8001, 2.8100);
    VPad('R93', '1', 'UART_FT_CTS#', 61.4000, 22.5900);
    VPad('R93', '2', 'VCC3V3', 60.8001, 22.5900);
    A := Nil;
    If Cm <> Nil Then A := OwnArc(Cm, na);
    If (A = Nil) Or (na <> 1) Then Fail('after: J1 no longer owns exactly one Top Overlay arc')
    Else If (Abs(MX(A.XCenter) - 62.1300) > 0.001) Or (Abs(MY(A.YCenter) - 19.0500) > 0.001) Then
        Fail('after: J1 dot is at ' + FmtXY(MX(A.XCenter), MY(A.YCenter)) + ', expected (62.1300, 19.0500)');
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE (PlaceJ1Rev4): ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad)
    Else
        ShowMessage('PlaceJ1Rev4 OK: 6 parts placed; ' + IntToStr(NPadOk) + ' of 22 pads within 0.001 mm; J1 dot (62.1300, 19.0500); designators and comments hidden; ' + Info + #13#10 + 'Next: FabB4_Outline > OutlineRev4.');
End;

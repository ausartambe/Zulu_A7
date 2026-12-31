{ FabB5N_Place.pas -- GENERATED 2026-12-16 by tools/route/rev5/apply_ne/emit_ne.py; do not edit by hand.
  Fab B Rev 5, north-east plan, step 2: moves eight parts, after FabB5N_Remove.
    X5    (65.80, 3.80) rot 90 -> (65.80, 21.60) rot 90 TOP
    R137  (62.20, 4.75) rot 90 -> (61.52, 21.80) rot 90 TOP
    R138  (61.95, 8.89) rot 0 -> (61.95, 23.40) rot 90 TOP
    C169  (61.35, 2.30) rot 90 -> (62.10, 21.25) rot 90 TOP
    J1    (65.13, 15.24) rot 90 -> (65.13, 10.16) rot 90 TOP
    R26   (63.15, 24.05) rot 0 -> (63.15, 22.59) rot 0 BOTTOM
    R29   (61.10, 9.85) rot 180 -> (54.45, 9.55) rot 0 BOTTOM
    R33   (59.05, 14.17) rot 0 -> (56.05, 9.80) rot 180 BOTTOM
  PlaceRN: rotation, then origin; accepted only when two named pads land within 0.001 mm.  Pin-1 dots, outlines and 3D bodies ride
  with the parts.  Refuses, changing nothing, unless the parts are at their plan D places with pads, nets and hidden texts and the
  copper is FabB5N_Remove's 5463 + 1984.  After: origins, 30 pads within 0.001 mm with their nets, dots, one 3D body each at its
  place, copper untouched; a miss is DO NOT SAVE.  Procedure PlaceRev5NE. }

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
    Result := S + 'Zulu_A7_Fab_B' + S + 'Rev_1_4' + S + 'Imported zulu_a7.PrjPcb' + S + 'zulu_a7_fab_b.PcbDoc';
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
        ShowMessage('Refusing (' + Who + '): the current board is ' + Result.FileName + ', not the Rev 5 board; nothing changed.');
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

Function LN(Ly : TLayer) : String;
Begin
    Result := '?';
    If Ly = eTopLayer Then Result := 'T'
    Else If Ly = eMidLayer3 Then Result := '2'
    Else If Ly = eMidLayer1 Then Result := '3'
    Else If Ly = eMidLayer2 Then Result := '4'
    Else If Ly = eMidLayer4 Then Result := '5'
    Else If Ly = eBottomLayer Then Result := 'B';
End;

{ routed copper: tracks on the six copper layers outside components (NT with a net), vias (NV with a net), N0 = either without a net }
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

{ part Ref owns exactly one Top Overlay arc, at (X, Y) within Tol, radius 0.10, line 0.20: its pin-1 dot }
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

{ bodies owned by Ref, and the outline box of the last one }
Function BodyCount(Ref : String; Var X0, Y0, X1, Y1 : Double) : Integer;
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
        Begin
            If B.Component.Name.Text = Ref Then
            Begin
                Result := Result + 1;
                Rc := B.BoundingRectangle;
                X0 := CoordToMMs(Rc.Left - Brd.XOrigin);
                Y0 := CoordToMMs(Rc.Bottom - Brd.YOrigin);
                X1 := CoordToMMs(Rc.Right - Brd.XOrigin);
                Y1 := CoordToMMs(Rc.Top - Brd.YOrigin);
            End;
        End;
        B := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

{ part Ref owns exactly one 3D body, outline box as given (0.02 mm): the body its library footprint carries }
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

Procedure PlaceRev5NE;
Var
    Why : String;
Begin
    Brd := GuardBoard('PlaceRev5NE');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    NPadOk := 0;
    Info := '';
    If Not CompOk('X5', 'JST-SM04B-SRSS-TB', False, 90.0, 65.8000, 3.8000, 0.002, Why) Then Fail('before: ' + Why);
    ShowOk('X5', 'before', False, 6);
    If Not CompOk('R137', 'R0201', False, 90.0, 62.2000, 4.7500, 0.002, Why) Then Fail('before: ' + Why);
    ShowOk('R137', 'before', False, 2);
    If Not CompOk('R138', 'R0201', False, 0.0, 61.9500, 8.8900, 0.002, Why) Then Fail('before: ' + Why);
    ShowOk('R138', 'before', False, 2);
    If Not CompOk('C169', 'C0201', False, 90.0, 61.3500, 2.3000, 0.002, Why) Then Fail('before: ' + Why);
    ShowOk('C169', 'before', False, 2);
    If Not CompOk('J1', '2X06', False, 90.0, 65.1300, 15.2400, 0.002, Why) Then Fail('before: ' + Why);
    ShowOk('J1', 'before', False, 12);
    If Not CompOk('R26', 'R0201', True, 0.0, 63.1500, 24.0500, 0.002, Why) Then Fail('before: ' + Why);
    ShowOk('R26', 'before', False, 2);
    If Not CompOk('R29', 'R0201', True, 180.0, 61.1000, 9.8500, 0.002, Why) Then Fail('before: ' + Why);
    ShowOk('R29', 'before', False, 2);
    If Not CompOk('R33', 'R0201', True, 0.0, 59.0500, 14.1700, 0.002, Why) Then Fail('before: ' + Why);
    ShowOk('R33', 'before', False, 2);
    PrePad('X5', '1', 'GND', 63.4050, 2.3000);
    PrePad('X5', '2', 'VCC3V3', 63.4050, 3.3000);
    PrePad('X5', '3', 'I2C-SDA', 63.4050, 4.3000);
    PrePad('X5', '4', 'I2C-SCL', 63.4050, 5.3000);
    PrePad('X5', 'MP1', 'GND', 67.2800, 1.0000);
    PrePad('X5', 'MP2', 'GND', 67.2800, 6.6000);
    PrePad('R137', '2', 'I2C-SDA', 62.2000, 5.0500);
    PrePad('R137', '1', 'VCC3V3', 62.2000, 4.4500);
    PrePad('R138', '2', 'VCC3V3', 62.2500, 8.8900);
    PrePad('R138', '1', 'I2C-SCL', 61.6500, 8.8900);
    PrePad('C169', '2', 'VCC3V3', 61.3500, 2.6000);
    PrePad('C169', '1', 'GND', 61.3500, 2.0000);
    PrePad('J1', '1', 'PMOD-1', 63.8600, 21.5900);
    PrePad('J1', '2', 'PMOD-2', 63.8600, 19.0500);
    PrePad('J1', '3', 'PMOD-3', 63.8600, 16.5100);
    PrePad('J1', '4', 'PMOD-4', 63.8600, 13.9700);
    PrePad('J1', '5', 'GND', 63.8600, 11.4300);
    PrePad('J1', '6', 'VCC3V3', 63.8600, 8.8900);
    PrePad('J1', '7', 'PMOD-7', 66.4000, 21.5900);
    PrePad('J1', '8', 'PMOD-8', 66.4000, 19.0500);
    PrePad('J1', '9', 'PMOD-9', 66.4000, 16.5100);
    PrePad('J1', '10', 'PMOD-10', 66.4000, 13.9700);
    PrePad('J1', '11', 'GND', 66.4000, 11.4300);
    PrePad('J1', '12', 'VCC3V3', 66.4000, 8.8900);
    PrePad('R26', '2', 'PMOD-1', 63.4500, 24.0500);
    PrePad('R26', '1', 'JA1', 62.8500, 24.0500);
    PrePad('R29', '2', 'PMOD-4', 60.8000, 9.8500);
    PrePad('R29', '1', 'JA4', 61.4000, 9.8500);
    PrePad('R33', '2', 'JA10', 59.3499, 14.1700);
    PrePad('R33', '1', 'PMOD-10', 58.7500, 14.1700);
    DotOk('X5', 62.1050, 2.4500, 0.003, 'before');
    DotOk('J1', 62.1300, 21.5900, 0.003, 'before');
    TotalsOk(5463, 1984, 'before');
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing (PlaceRev5NE): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad + #13#10 + Info);
        Exit;
    End;

    Info := '';
    { ---- apply ---- }
    PCBServer.PreProcess;
    Try
        PlaceRN('X5', 90.0, 65.8000, 21.6000, '1', 63.4050, 20.1000, 'MP2', 67.2800, 24.4000);
        PlaceRN('R137', 90.0, 61.5200, 21.8000, '1', 61.5200, 21.5000, '2', 61.5200, 22.1000);
        PlaceRN('R138', 90.0, 61.9500, 23.4000, '1', 61.9500, 23.1000, '2', 61.9500, 23.7000);
        PlaceRN('C169', 90.0, 62.1000, 21.2500, '1', 62.1000, 20.9500, '2', 62.1000, 21.5500);
        PlaceRN('J1', 90.0, 65.1300, 10.1600, '1', 63.8600, 16.5100, '12', 66.4000, 3.8100);
        PlaceRN('R26', 0.0, 63.1500, 22.5900, '1', 62.8500, 22.5900, '2', 63.4500, 22.5900);
        PlaceRN('R29', 0.0, 54.4500, 9.5500, '1', 54.1500, 9.5500, '2', 54.7500, 9.5500);
        PlaceRN('R33', 180.0, 56.0500, 9.8000, '1', 56.3500, 9.8000, '2', 55.7500, 9.8000);
    Finally
        PCBServer.PostProcess;
    End;
    Brd.ViewManager_FullUpdate;

    { ---- after ---- }
    If Not CompOk('X5', 'JST-SM04B-SRSS-TB', False, 90.0, 65.8000, 21.6000, 0.002, Why) Then Fail('after: ' + Why);
    ShowOk('X5', 'after', False, 6);
    If Not CompOk('R137', 'R0201', False, 90.0, 61.5200, 21.8000, 0.002, Why) Then Fail('after: ' + Why);
    ShowOk('R137', 'after', False, 2);
    If Not CompOk('R138', 'R0201', False, 90.0, 61.9500, 23.4000, 0.002, Why) Then Fail('after: ' + Why);
    ShowOk('R138', 'after', False, 2);
    If Not CompOk('C169', 'C0201', False, 90.0, 62.1000, 21.2500, 0.002, Why) Then Fail('after: ' + Why);
    ShowOk('C169', 'after', False, 2);
    If Not CompOk('J1', '2X06', False, 90.0, 65.1300, 10.1600, 0.002, Why) Then Fail('after: ' + Why);
    ShowOk('J1', 'after', False, 12);
    If Not CompOk('R26', 'R0201', True, 0.0, 63.1500, 22.5900, 0.002, Why) Then Fail('after: ' + Why);
    ShowOk('R26', 'after', False, 2);
    If Not CompOk('R29', 'R0201', True, 0.0, 54.4500, 9.5500, 0.002, Why) Then Fail('after: ' + Why);
    ShowOk('R29', 'after', False, 2);
    If Not CompOk('R33', 'R0201', True, 180.0, 56.0500, 9.8000, 0.002, Why) Then Fail('after: ' + Why);
    ShowOk('R33', 'after', False, 2);
    VPad('X5', '1', 'GND', 63.4050, 20.1000);
    VPad('X5', '2', 'VCC3V3', 63.4050, 21.1000);
    VPad('X5', '3', 'I2C-SDA', 63.4050, 22.1000);
    VPad('X5', '4', 'I2C-SCL', 63.4050, 23.1000);
    VPad('X5', 'MP1', 'GND', 67.2800, 18.8000);
    VPad('X5', 'MP2', 'GND', 67.2800, 24.4000);
    VPad('R137', '2', 'I2C-SDA', 61.5200, 22.1000);
    VPad('R137', '1', 'VCC3V3', 61.5200, 21.5000);
    VPad('R138', '2', 'VCC3V3', 61.9500, 23.7000);
    VPad('R138', '1', 'I2C-SCL', 61.9500, 23.1000);
    VPad('C169', '2', 'VCC3V3', 62.1000, 21.5500);
    VPad('C169', '1', 'GND', 62.1000, 20.9500);
    VPad('J1', '1', 'PMOD-1', 63.8600, 16.5100);
    VPad('J1', '2', 'PMOD-2', 63.8600, 13.9700);
    VPad('J1', '3', 'PMOD-3', 63.8600, 11.4300);
    VPad('J1', '4', 'PMOD-4', 63.8600, 8.8900);
    VPad('J1', '5', 'GND', 63.8600, 6.3500);
    VPad('J1', '6', 'VCC3V3', 63.8600, 3.8100);
    VPad('J1', '7', 'PMOD-7', 66.4000, 16.5100);
    VPad('J1', '8', 'PMOD-8', 66.4000, 13.9700);
    VPad('J1', '9', 'PMOD-9', 66.4000, 11.4300);
    VPad('J1', '10', 'PMOD-10', 66.4000, 8.8900);
    VPad('J1', '11', 'GND', 66.4000, 6.3500);
    VPad('J1', '12', 'VCC3V3', 66.4000, 3.8100);
    VPad('R26', '2', 'PMOD-1', 63.4500, 22.5900);
    VPad('R26', '1', 'JA1', 62.8500, 22.5900);
    VPad('R29', '2', 'PMOD-4', 54.7500, 9.5500);
    VPad('R29', '1', 'JA4', 54.1500, 9.5500);
    VPad('R33', '2', 'JA10', 55.7500, 9.8000);
    VPad('R33', '1', 'PMOD-10', 56.3500, 9.8000);
    DotOk('X5', 62.1050, 20.2500, 0.001, 'after');
    DotOk('J1', 62.1300, 16.5100, 0.001, 'after');
    BodyOk('X5', 63.7300, 18.6000, 67.9800, 24.6000, 'after');
    BodyOk('R137', 61.3700, 21.5000, 61.6700, 22.1000, 'after');
    BodyOk('R138', 61.8000, 23.1000, 62.1000, 23.7000, 'after');
    BodyOk('C169', 61.9500, 20.9500, 62.2500, 21.5500, 'after');
    BodyOk('J1', 62.5900, 2.5400, 67.6700, 17.7800, 'after');
    BodyOk('R26', 62.8500, 22.4400, 63.4500, 22.7400, 'after');
    BodyOk('R29', 54.1500, 9.4000, 54.7500, 9.7000, 'after');
    BodyOk('R33', 55.7500, 9.6500, 56.3500, 9.9500, 'after');
    TotalsOk(5463, 1984, 'after');
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE (PlaceRev5NE): ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad + #13#10 + Info)
    Else
        ShowMessage('PlaceRev5NE OK: 8 parts placed; ' + IntToStr(NPadOk) + ' of 30 pads within 0.001 mm with their nets; dots and 3D bodies in place; ' + Info + 'Next: FabBCopper_Rev5NE > CopperRev5NE.');
End;

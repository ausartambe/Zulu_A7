{ FabB5_Place.pas -- GENERATED 2026-12-15 by tools/route/rev5/apply/emit_rev5.py; do not edit by hand.
  Fab B Rev 5, plan D: run after FabB5_Remove and the ECO (saved, checked with compare_rev5.py --stage eco, reopened).
    X5    JST-SM04B-SRSS-TB  (65.80, 3.80) rot 90 Top, mouth east        R137  R0201  (62.20, 4.75) rot 90 Top
    R138  R0201  (61.95, 8.89) rot 0 Top                                 C169  C0201  (61.35, 2.30) rot 90 Top
    J1    (65.13, 12.70) -> (65.13, 15.24) rot 90 Top                    R26   (63.1501, 22.59) -> (63.15, 24.05) rot 0 Bottom
  FabB4_J1Place's method (PlaceRN: rotation, then origin; accepted only when two named pads land within 0.001 mm).  J1's pin-1
  dot, outline and 3D body ride with it.  Designators and comments of the new parts are hidden; J1's and R26's already are.
  Refuses, changing nothing, unless: the four parts are there with their footprint, pad count, pad names and nets; the five
  re-netted pads carry the new nets; nets I2C-SDA / I2C-SCL / LED2 exist and FT-PWREN# / UART_FT_DTR# do not; J1 and R26 are at
  their Rev 4 places, pads and nets, texts hidden, J1's dot at (62.13, 19.05); the copper is FabB5_Remove's 5482 + 1997.
  After: origins, 31 pads within 0.001 mm with their nets, texts hidden, dots at (62.13, 21.59) for J1 and (62.105, 2.45) for X5,
  one 3D body on each of the six parts at its place, copper untouched; a miss is DO NOT SAVE.  Procedure PlaceRev5D. }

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

Function NetByName(AName : String) : IPCB_Net;
Var
    It : IPCB_BoardIterator;
    N  : IPCB_Net;
Begin
    Result := Nil;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eNetObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    N := It.FirstPCBObject;
    While N <> Nil Do
    Begin
        If N.Name = AName Then Result := N;
        N := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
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

Procedure NetWanted(Nm, Stage : String);
Begin
    If NetByName(Nm) = Nil Then Fail(Stage + ': net ' + Nm + ' is not on the board');
End;

Procedure NetGone(Nm, Stage : String);
Begin
    If NetByName(Nm) <> Nil Then Fail(Stage + ': net ' + Nm + ' is still on the board (its ECO Remove Nets row was not executed)');
End;

{ a part the ECO placed: footprint and pad count }
Procedure NewOk(Ref, Pat : String; NP : Integer);
Var
    C : IPCB_Component;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Begin Fail('before (ECO not executed?): ' + Ref + ' is not on the board'); Exit; End;
    If C.Pattern <> Pat Then Fail('before: ' + Ref + ' footprint is ' + C.Pattern + ', expected ' + Pat);
    If PadCount(C) <> NP Then Fail('before: ' + Ref + ' has ' + IntToStr(PadCount(C)) + ' pads, expected ' + IntToStr(NP));
End;

{ pad Ref-PName exists once and carries Net, wherever the part is }
Procedure PreNet(Ref, PName, Net : String);
Var
    C : IPCB_Component;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Begin Fail('before: ' + Ref + ' is not on the board'); Exit; End;
    If PadNameCount(C, PName) <> 1 Then Begin Fail('before: ' + Ref + ' has ' + IntToStr(PadNameCount(C, PName)) + ' pads named ' + PName); Exit; End;
    If NetOf(FindPad(C, PName)) <> Net Then Fail('before: ' + Ref + '-' + PName + ' net is "' + NetOf(FindPad(C, PName)) + '", expected "' + Net + '"');
End;

{ a new part: Top side, designator and comment hidden, like every chip part on this board }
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

Procedure PlaceRev5D;
Var
    Why : String;
Begin
    Brd := GuardBoard('PlaceRev5D');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    NPadOk := 0;
    Info := '';
    If CompOk('X5', 'JST-SM04B-SRSS-TB', False, 90.0, 65.8000, 3.8000, 0.002, Why) Then
    Begin
        ShowMessage('PlaceRev5D: X5 is already at (65.8000, 3.8000) rot 90; nothing changed (was this script run before?).');
        Exit;
    End;
    NewOk('X5', 'JST-SM04B-SRSS-TB', 6);
    PreNet('X5', '1', 'GND');
    PreNet('X5', '2', 'VCC3V3');
    PreNet('X5', '3', 'I2C-SDA');
    PreNet('X5', '4', 'I2C-SCL');
    PreNet('X5', 'MP1', 'GND');
    PreNet('X5', 'MP2', 'GND');
    NewOk('R137', 'R0201', 2);
    PreNet('R137', '1', 'VCC3V3');
    PreNet('R137', '2', 'I2C-SDA');
    NewOk('R138', 'R0201', 2);
    PreNet('R138', '1', 'I2C-SCL');
    PreNet('R138', '2', 'VCC3V3');
    NewOk('C169', 'C0201', 2);
    PreNet('C169', '1', 'GND');
    PreNet('C169', '2', 'VCC3V3');
    PrePad('U1', 'P19', 'I2C-SDA', 50.9000, 9.8999);
    PrePad('U1', 'M19', 'I2C-SCL', 50.9000, 10.8999);
    PrePad('U1', 'M18', 'LED2', 50.4001, 10.8999);
    PrePad('U2', '60', '', 28.7500, 18.9750);
    PrePad('U2', '43', '', 34.9250, 15.8000);
    NetWanted('I2C-SDA', 'before');
    NetWanted('I2C-SCL', 'before');
    NetWanted('LED2', 'before');
    NetGone('FT-PWREN#', 'before');
    NetGone('UART_FT_DTR#', 'before');
    If Not CompOk('J1', '2X06', False, 90.0, 65.1300, 12.7000, 0.002, Why) Then Fail('before: ' + Why);
    ShowOk('J1', 'before', False, 12);
    PrePad('J1', '1', 'PMOD-1', 63.8600, 19.0500);
    PrePad('J1', '2', 'PMOD-2', 63.8600, 16.5100);
    PrePad('J1', '3', 'PMOD-3', 63.8600, 13.9700);
    PrePad('J1', '4', 'PMOD-4', 63.8600, 11.4300);
    PrePad('J1', '5', 'GND', 63.8600, 8.8900);
    PrePad('J1', '6', 'VCC3V3', 63.8600, 6.3500);
    PrePad('J1', '7', 'PMOD-7', 66.4000, 19.0500);
    PrePad('J1', '8', 'PMOD-8', 66.4000, 16.5100);
    PrePad('J1', '9', 'PMOD-9', 66.4000, 13.9700);
    PrePad('J1', '10', 'PMOD-10', 66.4000, 11.4300);
    PrePad('J1', '11', 'GND', 66.4000, 8.8900);
    PrePad('J1', '12', 'VCC3V3', 66.4000, 6.3500);
    If Not CompOk('R26', 'R0201', True, 0.0, 63.1501, 22.5900, 0.002, Why) Then Fail('before: ' + Why);
    ShowOk('R26', 'before', False, 2);
    PrePad('R26', '2', 'PMOD-1', 63.4501, 22.5900);
    PrePad('R26', '1', 'JA1', 62.8501, 22.5900);
    DotOk('J1', 62.1300, 19.0500, 0.003, 'before');
    TotalsOk(5482, 1997, 'before');
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing (PlaceRev5D): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad + #13#10 + Info);
        Exit;
    End;

    Info := '';
    { ---- apply ---- }
    PCBServer.PreProcess;
    Try
        SetUpNew('X5');
        SetUpNew('R137');
        SetUpNew('R138');
        SetUpNew('C169');
        PlaceRN('X5', 90.0, 65.8000, 3.8000, '1', 63.4050, 2.3000, 'MP2', 67.2800, 6.6000);
        PlaceRN('R137', 90.0, 62.2000, 4.7500, '1', 62.2000, 4.4500, '2', 62.2000, 5.0500);
        PlaceRN('R138', 0.0, 61.9500, 8.8900, '1', 61.6500, 8.8900, '2', 62.2500, 8.8900);
        PlaceRN('C169', 90.0, 61.3500, 2.3000, '1', 61.3500, 2.0000, '2', 61.3500, 2.6000);
        PlaceRN('J1', 90.0, 65.1300, 15.2400, '1', 63.8600, 21.5900, '12', 66.4000, 8.8900);
        PlaceRN('R26', 0.0, 63.1500, 24.0500, '1', 62.8500, 24.0500, '2', 63.4500, 24.0500);
    Finally
        PCBServer.PostProcess;
    End;
    Brd.ViewManager_FullUpdate;

    { ---- after ---- }
    If Not CompOk('X5', 'JST-SM04B-SRSS-TB', False, 90.0, 65.8000, 3.8000, 0.002, Why) Then Fail('after: ' + Why);
    ShowOk('X5', 'after', False, 6);
    If Not CompOk('R137', 'R0201', False, 90.0, 62.2000, 4.7500, 0.002, Why) Then Fail('after: ' + Why);
    ShowOk('R137', 'after', False, 2);
    If Not CompOk('R138', 'R0201', False, 0.0, 61.9500, 8.8900, 0.002, Why) Then Fail('after: ' + Why);
    ShowOk('R138', 'after', False, 2);
    If Not CompOk('C169', 'C0201', False, 90.0, 61.3500, 2.3000, 0.002, Why) Then Fail('after: ' + Why);
    ShowOk('C169', 'after', False, 2);
    If Not CompOk('J1', '2X06', False, 90.0, 65.1300, 15.2400, 0.002, Why) Then Fail('after: ' + Why);
    ShowOk('J1', 'after', False, 12);
    If Not CompOk('R26', 'R0201', True, 0.0, 63.1500, 24.0500, 0.002, Why) Then Fail('after: ' + Why);
    ShowOk('R26', 'after', False, 2);
    VPad('J1', '1', 'PMOD-1', 63.8600, 21.5900);
    VPad('J1', '2', 'PMOD-2', 63.8600, 19.0500);
    VPad('J1', '3', 'PMOD-3', 63.8600, 16.5100);
    VPad('J1', '4', 'PMOD-4', 63.8600, 13.9700);
    VPad('J1', '5', 'GND', 63.8600, 11.4300);
    VPad('J1', '6', 'VCC3V3', 63.8600, 8.8900);
    VPad('J1', '7', 'PMOD-7', 66.4000, 21.5900);
    VPad('J1', '8', 'PMOD-8', 66.4000, 19.0500);
    VPad('J1', '9', 'PMOD-9', 66.4000, 16.5100);
    VPad('J1', '10', 'PMOD-10', 66.4000, 13.9700);
    VPad('J1', '11', 'GND', 66.4000, 11.4300);
    VPad('J1', '12', 'VCC3V3', 66.4000, 8.8900);
    VPad('R26', '2', 'PMOD-1', 63.4500, 24.0500);
    VPad('R26', '1', 'JA1', 62.8500, 24.0500);
    VPad('X5', '1', 'GND', 63.4050, 2.3000);
    VPad('X5', '2', 'VCC3V3', 63.4050, 3.3000);
    VPad('X5', '3', 'I2C-SDA', 63.4050, 4.3000);
    VPad('X5', '4', 'I2C-SCL', 63.4050, 5.3000);
    VPad('X5', 'MP1', 'GND', 67.2800, 1.0000);
    VPad('X5', 'MP2', 'GND', 67.2800, 6.6000);
    VPad('R137', '1', 'VCC3V3', 62.2000, 4.4500);
    VPad('R137', '2', 'I2C-SDA', 62.2000, 5.0500);
    VPad('R138', '1', 'I2C-SCL', 61.6500, 8.8900);
    VPad('R138', '2', 'VCC3V3', 62.2500, 8.8900);
    VPad('C169', '1', 'GND', 61.3500, 2.0000);
    VPad('C169', '2', 'VCC3V3', 61.3500, 2.6000);
    VPad('U1', 'P19', 'I2C-SDA', 50.9000, 9.8999);
    VPad('U1', 'M19', 'I2C-SCL', 50.9000, 10.8999);
    VPad('U1', 'M18', 'LED2', 50.4001, 10.8999);
    VPad('U2', '60', '', 28.7500, 18.9750);
    VPad('U2', '43', '', 34.9250, 15.8000);
    DotOk('J1', 62.1300, 21.5900, 0.001, 'after');
    DotOk('X5', 62.1050, 2.4500, 0.001, 'after');
    BodyOk('X5', 63.7300, 0.8000, 67.9800, 6.8000, 'after');
    BodyOk('R137', 62.0500, 4.4500, 62.3500, 5.0500, 'after');
    BodyOk('R138', 61.6500, 8.7400, 62.2500, 9.0400, 'after');
    BodyOk('C169', 61.2000, 2.0000, 61.5000, 2.6000, 'after');
    BodyOk('J1', 62.5900, 7.6200, 67.6700, 22.8600, 'after');
    BodyOk('R26', 62.8500, 23.9000, 63.4500, 24.2000, 'after');
    TotalsOk(5482, 1997, 'after');
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE (PlaceRev5D): ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad + #13#10 + Info)
    Else
        ShowMessage('PlaceRev5D OK: 6 parts placed; ' + IntToStr(NPadOk) + ' of 31 pads within 0.001 mm with their nets; dots J1 (62.1300, 21.5900), X5 (62.1050, 2.4500); designators and comments hidden; one 3D body each; ' + Info + 'Next: FabBCopper_Rev5D > CopperRev5D.');
End;

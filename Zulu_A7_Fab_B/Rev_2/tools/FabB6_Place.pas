{ FabB6_Place.pas -- GENERATED 2026-12-16 by tools/route/x3_molex/altium/emit_all.py; do not edit by hand.
  Fab B Rev 6, step 1, after the ECO (X3 is the Molex 503398-1892 at the place of the 3M) and before FabB6_Copper.  Plan design.json f08ab8e1 plan.json e8dff7cf.
    X3    (8.9000, 12.7000) rot 90 -> (7.8250, 11.5800) rot 270 TOP, card mouth WEST; pad B on GND
    free Bottom Overlay text REV 2.8 -> REV 2.9, string only
  PlaceRN: rotation, then origin; accepted only when two named pads land within 0.001 mm.  Dot, outline and 3D body ride with the part.
  Refuses, changing nothing, unless footprint, pads, nets, hidden texts, the one 3D body X3 brings along, the texts and the copper
  (5592 + 2007) are as expected.  After: 14 pads within 0.001 mm with their nets; a miss is DO NOT SAVE.  Procedure PlaceRev6. }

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
    Result := S + 'Zulu_A7_Fab_B' + S + 'Rev_1_5' + S + 'Imported zulu_a7.PrjPcb' + S + 'zulu_a7_fab_b.PcbDoc';
End;

Function EndsWithTarget(P : String) : Boolean;
Var
    Tg, Up : String;
Begin
    Tg := UpperCase(TargetPath);
    Up := UpperCase(P);
    Result := (Length(Up) >= Length(Tg)) And (Copy(Up, Length(Up) - Length(Tg) + 1, Length(Tg)) = Tg);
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
        ShowMessage('Refusing (' + Who + '): the current board is ' + Result.FileName + ', not the Rev 6 board; nothing changed.');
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

{ pad PName of part Ref goes on net G; without Net.AddPCBObject the net is lost at the next save }
Procedure SetPadNet(Ref, PName : String; G : IPCB_Net);
Var
    C : IPCB_Component;
    P : IPCB_Pad;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    P := FindPad(C, PName);
    If (P = Nil) Or (G = Nil) Then Begin Fail('after: ' + Ref + '-' + PName + ' or its net is missing'); Exit; End;
    P.BeginModify;
    P.Net := G;
    P.EndModify;
    G.AddPCBObject(P);
End;

{ X3: every pad on the Top copper, the card mouth WEST (contacts 1-8 at smaller X than G3 and G4), pad 1 south of pad 8 }
Procedure MouthOk(Stage : String);
Var
    C  : IPCB_Component;
    It : IPCB_GroupIterator;
    P, P1, P8, G3, G4 : IPCB_Pad;
    xc : Double;
    nt : Integer;
Begin
    C := Brd.GetPcbComponentByRefDes('X3');
    If C = Nil Then Begin Fail(Stage + ': X3 is not on the board'); Exit; End;
    nt := 0;
    xc := -1000;
    It := C.GroupIterator_Create;
    It.AddFilter_ObjectSet(MkSet(ePadObject));
    P := It.FirstPCBObject;
    While P <> Nil Do
    Begin
        If P.Layer = eTopLayer Then nt := nt + 1;
        If Length(P.Name) = 1 Then
        Begin
            If (P.Name <> 'A') And (P.Name <> 'B') And (MX(P.X) > xc) Then xc := MX(P.X);
        End;
        P := It.NextPCBObject;
    End;
    C.GroupIterator_Destroy(It);
    If nt <> 14 Then Fail(Stage + ': ' + IntToStr(nt) + ' of 14 pads of X3 are on the Top Layer');
    P1 := FindPad(C, '1');
    P8 := FindPad(C, '8');
    G3 := FindPad(C, 'G3');
    G4 := FindPad(C, 'G4');
    If (P1 = Nil) Or (P8 = Nil) Or (G3 = Nil) Or (G4 = Nil) Then Begin Fail(Stage + ': X3 lacks pad 1, 8, G3 or G4'); Exit; End;
    If (xc > MX(G3.X) - 5) Or (xc > MX(G4.X) - 5) Then Fail(Stage + ': the card mouth of X3 is not WEST');
    If MY(P1.Y) > MY(P8.Y) - 5 Then Fail(Stage + ': X3 pad 1 is not south of pad 8 (mirrored or turned the wrong way)');
End;

{ free texts Txt on Lay: NWant in all, NHere of them at (X, Y) / Rot }
Procedure TextOk(Lay : TLayer; Txt : String; X, Y, Rot : Double; NWant, NHere : Integer; Stage : String);
Var
    O : IPCB_Text;
    na, nall : Integer;
Begin
    O := FreeText(Lay, Txt, X, Y, Rot, 0.002, na, nall);
    If (na <> NHere) Or (nall <> NWant) Then
        Fail(Stage + ': free text "' + Txt + '": ' + IntToStr(nall) + ' on the layer (expected ' + IntToStr(NWant) + '), ' + IntToStr(na) + ' at ' + FmtXY(X, Y) +
             ' (expected ' + IntToStr(NHere) + ')');
End;

Procedure PlaceRev6;
Var
    Why : String;
    G : IPCB_Net;
    TT, TC : IPCB_Text;
    R : TCoordRect;
Begin
    Brd := GuardBoard('PlaceRev6');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    NPadOk := 0;
    Info := '';
    If Not CompOk('X3', 'MOLEX-503398-1892', False, 90.0, 8.9000, 12.7000, 0.002, Why) Then Fail('before: ' + Why);
    ShowOk('X3', 'before', False, 14);
    PrePad('X3', '1', 'SD-DAT2', 14.5250, 15.0800);
    PrePad('X3', '2', 'SD-DAT3', 14.5250, 13.9800);
    PrePad('X3', '3', 'SD-CMD', 14.5250, 12.8800);
    PrePad('X3', '4', 'VCC3V3', 14.5250, 11.7800);
    PrePad('X3', '5', 'SD-CLK', 14.5250, 10.6800);
    PrePad('X3', '6', 'GND', 14.5250, 9.5800);
    PrePad('X3', '7', 'SD-DAT0', 14.5250, 8.4800);
    PrePad('X3', '8', 'SD-DAT1', 14.5250, 7.3800);
    PrePad('X3', 'G1', 'GND', 14.5100, 18.9600);
    PrePad('X3', 'G2', 'GND', 14.0250, 6.3000);
    PrePad('X3', 'G3', 'GND', 3.2600, 19.1800);
    PrePad('X3', 'G4', 'GND', 3.2600, 6.2200);
    PrePad('X3', 'A', '', 1.9850, 12.6050);
    If PadOk('X3', 'B', 'GND', 2.0600, 16.8700, 0.002, Why) Then Info := Info + 'before: X3-B is on GND already' + #13#10
    Else
    Begin
        If PadOk('X3', 'B', '', 2.0600, 16.8700, 0.002, Why) Then Info := Info + 'before: X3-B has no net' + #13#10 Else Fail('before: ' + Why);
    End;
    BodyOk('X3', 1.8755, 6.1505, 15.9245, 19.2495, 'before');
    DotOk('X3', 15.2250, 20.0300, 0.003, 'before');
    G := NetByName('GND');
    If G = Nil Then Fail('before: net GND is not on the board');
    TT := OneTextAt(eBottomOverlay, 'REV 2.8', 49.0000, 15.1250, 0.0, 0.002, Why);
    If TT = Nil Then Fail('before: ' + Why)
    Else
    Begin
        If Not TT.MirrorFlag Then Fail('before: REV 2.8 is not mirrored');
        If TT.UseTTFonts Then Fail('before: REV 2.8 uses a TrueType font');
        If (Abs(CoordToMMs(TT.Size) - 1.0000) > 0.005) Or (Abs(CoordToMMs(TT.Width) - 0.1500) > 0.005) Then Fail('before: REV 2.8 is not 1.00 / 0.15 mm');
        R := TT.BoundingRectangle;
        If (MX(R.Left) < 41.8583) Or (MX(R.Left) > 42.6583) Or (MY(R.Bottom) < 14.9150) Or (MX(R.Right) < 48.9250) Or (MX(R.Right) > 49.2250) Or (MY(R.Top) > 16.3350) Then
            Fail('before: REV 2.8 box ' + BoxStr(TT) + ' is outside Left 41.8583..42.6583, Bottom >= 14.9150 (C123-2), Right 48.9250..49.2250, Top <= 16.3350 (R134-2)');
        Info := Info + 'before REV 2.8: ' + BoxStr(TT) + #13#10;
    End;
    TextOk(eTopOverlay, 'REV 2.9', 0, 0, 0, 0, 0, 'before');
    TextOk(eBottomOverlay, 'REV 2.9', 0, 0, 0, 0, 0, 'before');
    PrePad('R134', '2', 'D15', 47.1000, 16.8000);
    PrePad('C123', '2', 'GNDADC', 46.8501, 14.4500);
    TotalsOk(5592, 2007, 'before');
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing (PlaceRev6): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad + #13#10 + Info);
        Exit;
    End;

    { ---- apply ---- }
    PCBServer.PreProcess;
    Try
        PlaceRN('X3', 270.0, 7.8250, 11.5800, '1', 2.2000, 9.2000, 'G3', 13.4650, 5.1000);
        SetPadNet('X3', 'B', G);
        TT.BeginModify;
        TT.Text := 'REV 2.9';
        TT.EndModify;
        TT.GraphicallyInvalidate;
    Finally
        PCBServer.PostProcess;
    End;
    Brd.ViewManager_FullUpdate;

    { ---- after ---- }
    If Not CompOk('X3', 'MOLEX-503398-1892', False, 270.0, 7.8250, 11.5800, 0.002, Why) Then Fail('after: ' + Why);
    ShowOk('X3', 'after', False, 14);
    VPad('X3', '1', 'SD-DAT2', 2.2000, 9.2000);
    VPad('X3', '2', 'SD-DAT3', 2.2000, 10.3000);
    VPad('X3', '3', 'SD-CMD', 2.2000, 11.4000);
    VPad('X3', '4', 'VCC3V3', 2.2000, 12.5000);
    VPad('X3', '5', 'SD-CLK', 2.2000, 13.6000);
    VPad('X3', '6', 'GND', 2.2000, 14.7000);
    VPad('X3', '7', 'SD-DAT0', 2.2000, 15.8000);
    VPad('X3', '8', 'SD-DAT1', 2.2000, 16.9000);
    VPad('X3', 'G1', 'GND', 2.2150, 5.3200);
    VPad('X3', 'G2', 'GND', 2.7000, 17.9800);
    VPad('X3', 'G3', 'GND', 13.4650, 5.1000);
    VPad('X3', 'G4', 'GND', 13.4650, 18.0600);
    VPad('X3', 'A', '', 14.7400, 11.6750);
    VPad('X3', 'B', 'GND', 14.6650, 7.4100);
    MouthOk('after');
    BodyOk('X3', 0.8005, 5.0305, 14.8495, 18.1295, 'after');
    DotOk('X3', 1.5000, 4.2500, 0.001, 'after');
    If NPadOk <> 14 Then Fail('after: ' + IntToStr(NPadOk) + ' of 14 pads in place');
    TC := OneTextAt(eBottomOverlay, 'REV 2.9', 49.0000, 15.1250, 0.0, 0.002, Why);
    If TC = Nil Then Fail('after: ' + Why)
    Else
    Begin
        If Not TC.MirrorFlag Then Fail('after: REV 2.9 is not mirrored');
        If TC.UseTTFonts Then Fail('after: REV 2.9 uses a TrueType font');
        If (Abs(CoordToMMs(TC.Size) - 1.0000) > 0.005) Or (Abs(CoordToMMs(TC.Width) - 0.1500) > 0.005) Then Fail('after: REV 2.9 is not 1.00 / 0.15 mm');
        R := TC.BoundingRectangle;
        If (MX(R.Left) < 41.8583) Or (MX(R.Left) > 42.6583) Or (MY(R.Bottom) < 14.9150) Or (MX(R.Right) < 48.9250) Or (MX(R.Right) > 49.2250) Or (MY(R.Top) > 16.3350) Then
            Fail('after: REV 2.9 box ' + BoxStr(TC) + ' is outside Left 41.8583..42.6583, Bottom >= 14.9150 (C123-2), Right 48.9250..49.2250, Top <= 16.3350 (R134-2)');
        Info := Info + 'after REV 2.9: ' + BoxStr(TC) + #13#10;
    End;
    TextOk(eTopOverlay, 'REV 2.8', 0, 0, 0, 0, 0, 'after');
    TextOk(eBottomOverlay, 'REV 2.8', 0, 0, 0, 0, 0, 'after');
    TotalsOk(5592, 2007, 'after');
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE (PlaceRev6): ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad + #13#10 + Info)
    Else
        ShowMessage('PlaceRev6 OK: ' + 'X3 placed; ' + IntToStr(NPadOk) + ' of 14 pads within 0.001 mm with their nets; X3-B on GND; card mouth WEST; dot and 3D body in place; silk REV 2.9. ' + #13#10 + Info + 'Do not save yet. Next: FabB6_Copper > CopperRev6.');
End;

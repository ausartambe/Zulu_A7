{ FabB5_Check.pas -- GENERATED 2026-12-15 by tools/route/rev5/apply/emit_rev5.py; do not edit by hand.
  READ-ONLY check of the whole Fab B Rev 5 step (plan D): the six parts (footprint, side, origin, rotation, hidden texts, one 3D
  body each), their 26 pads and the five re-netted pads (net, 0.001 mm), both pin-1 dots, nets I2C-SDA / I2C-SCL there and
  FT-PWREN# / UART_FT_DTR# gone, BTN still on U1-N19, board edges / outline / planes as Rev 4, 'ZULU A7' and 'REV 2.8', each added
  key exactly once, every removed key absent, the via count at each via site of the plan, 5614 tracks + 2026 vias, and the vias by
  span and size (laser 1312, buried 390, through 324).  Run before saving and again after save / close / mark_microvias / reopen.
  Procedure CheckRev5D. }

Var
    Brd    : IPCB_Board;
    Bad    : String;
    NBad   : Integer;
    NPadOk : Integer;
    Info   : String;
    AT, AV, RT, RV, VS, SS, VC : TStringList;
    Kill   : TInterfaceList;
    Polys  : TInterfaceList;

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

{ Mechanical 1 tracks: how many there are }
Function Mech1Count : Integer;
Var
    It : IPCB_BoardIterator;
    T  : IPCB_Track;
Begin
    Result := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTrackObject));
    It.AddFilter_LayerSet(MkSet(eMechanical1));
    It.AddFilter_Method(eProcessAll);
    T := It.FirstPCBObject;
    While T <> Nil Do
    Begin
        Result := Result + 1;
        T := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

{ Mechanical 1 tracks from (X1, Y1) to (X2, Y2) (either order, 0.002 mm), 0.10 mm wide, not in a component; AddKill: also
  collect them in Kill }
Function EdgeCount(X1, Y1, X2, Y2 : Double; AddKill : Boolean) : Integer;
Var
    It : IPCB_BoardIterator;
    T  : IPCB_Track;
    a, b : Boolean;
Begin
    Result := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTrackObject));
    It.AddFilter_LayerSet(MkSet(eMechanical1));
    It.AddFilter_Method(eProcessAll);
    T := It.FirstPCBObject;
    While T <> Nil Do
    Begin
        a := (Abs(MX(T.X1) - X1) < 0.002) And (Abs(MY(T.Y1) - Y1) < 0.002) And (Abs(MX(T.X2) - X2) < 0.002) And (Abs(MY(T.Y2) - Y2) < 0.002);
        b := (Abs(MX(T.X1) - X2) < 0.002) And (Abs(MY(T.Y1) - Y2) < 0.002) And (Abs(MX(T.X2) - X1) < 0.002) And (Abs(MY(T.Y2) - Y1) < 0.002);
        If (a Or b) And (Abs(CoordToMMs(T.Width) - 0.1) < 0.002) And (Not T.InComponent) Then
        Begin
            Result := Result + 1;
            If AddKill Then Kill.Add(T);
        End;
        T := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

{ the four Mechanical 1 edges of the W x 25.40 rectangle, each exactly once, and nothing else on Mechanical 1 }
Procedure EdgesOk(W : Double; Stage : String);
Var
    n1, n2, n3, n4, nall : Integer;
Begin
    n1 := EdgeCount(0, 0, W, 0, False);
    n2 := EdgeCount(W, 0, W, 25.4, False);
    n3 := EdgeCount(W, 25.4, 0, 25.4, False);
    n4 := EdgeCount(0, 25.4, 0, 0, False);
    nall := Mech1Count;
    If (n1 <> 1) Or (n2 <> 1) Or (n3 <> 1) Or (n4 <> 1) Or (nall <> 4) Then
        Fail(Stage + ': Mechanical 1 holds ' + IntToStr(nall) + ' tracks; edges of the ' + FormatFloat('0.00', W) +
             ' x 25.40 rectangle (S, E, N, W) found ' + IntToStr(n1) + IntToStr(n2) + IntToStr(n3) + IntToStr(n4) + ' times (each must be 1, 4 tracks in all)');
End;

{ Brd.BoardOutline: 4 or 5 vertices, every vertex x on 0 or W (two on W), box 0,0 .. W,25.40 (0.002 mm) }
Procedure OutlineOk(W : Double; Stage : String);
Var
    k, n, ne : Integer;
    Seg : TPolySegment;
    x : Double;
    s : String;
    R : TCoordRect;
Begin
    n := Brd.BoardOutline.PointCount;
    ne := 0;
    s := '';
    For k := 0 To n - 1 Do
    Begin
        Seg := Brd.BoardOutline.Segments[k];
        x := MX(Seg.vx);
        s := s + FormatFloat('0.000', x) + ' ';
        If Abs(x - W) <= 0.002 Then ne := ne + 1
        Else If Abs(x) > 0.002 Then Fail(Stage + ': board outline vertex x ' + FormatFloat('0.0000', x) + ' is neither 0 nor ' + FormatFloat('0.00', W));
    End;
    If (n < 4) Or (n > 5) Or (ne <> 2) Then
        Fail(Stage + ': board outline has ' + IntToStr(n) + ' vertices, ' + IntToStr(ne) + ' of them on x ' + FormatFloat('0.00', W) + ' (expected 4 or 5, and 2): x ' + s);
    R := Brd.BoardOutline.BoundingRectangle;
    If (Abs(MX(R.Left)) > 0.002) Or (Abs(MY(R.Bottom)) > 0.002) Or (Abs(MX(R.Right) - W) > 0.002) Or (Abs(MY(R.Top) - 25.4) > 0.002) Then
        Fail(Stage + ': board outline box x ' + FormatFloat('0.0000', MX(R.Left)) + '..' + FormatFloat('0.0000', MX(R.Right)) + ' y ' +
             FormatFloat('0.0000', MY(R.Bottom)) + '..' + FormatFloat('0.0000', MY(R.Top)) + ', expected 0..' + FormatFloat('0.00', W) + ' x 0..25.40');
    Info := Info + Stage + ' outline: ' + IntToStr(n) + ' vertices, x ' + s + '; box x ' + FormatFloat('0.000', MX(R.Left)) + '..' +
            FormatFloat('0.000', MX(R.Right)) + ' y ' + FormatFloat('0.000', MY(R.Bottom)) + '..' + FormatFloat('0.000', MY(R.Top)) + #13#10;
End;

{ every polygon of the board into Polys }
Procedure FindPolys;
Var
    It : IPCB_BoardIterator;
    P  : IPCB_Polygon;
Begin
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(ePolyObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    P := It.FirstPCBObject;
    While P <> Nil Do
    Begin
        Polys.Add(P);
        P := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

{ the polygon of Polys named Nm (Nil when not exactly one) }
Function PolyNamed(Nm : String) : IPCB_Polygon;
Var
    i, n : Integer;
    P : IPCB_Polygon;
Begin
    Result := Nil;
    n := 0;
    For i := 0 To Polys.Count - 1 Do
    Begin
        P := Polys.Items[i];
        If P.Name = Nm Then
        Begin
            Result := P;
            n := n + 1;
        End;
    End;
    If n <> 1 Then Result := Nil;
End;

{ plane polygon Nm: on layer Ly, net Net, 4 or 5 vertices, exactly two of them on x XE and the others on x X0 (0.002 mm) }
Procedure PolyOk(Nm : String; Ly : TLayer; Net : String; X0, XE : Double; Stage : String);
Var
    P : IPCB_Polygon;
    k, n, ne, nbad : Integer;
    Seg : TPolySegment;
    x : Double;
    s, nn : String;
Begin
    P := PolyNamed(Nm);
    If P = Nil Then Begin Fail(Stage + ': not exactly one polygon named ' + Nm); Exit; End;
    nn := '';
    If P.Net <> Nil Then nn := P.Net.Name;
    If P.Layer <> Ly Then Fail(Stage + ': polygon ' + Nm + ' is not on its plane layer');
    If nn <> Net Then Fail(Stage + ': polygon ' + Nm + ' net is "' + nn + '", expected "' + Net + '"');
    n := P.PointCount;
    ne := 0;
    nbad := 0;
    s := '';
    For k := 0 To n - 1 Do
    Begin
        Seg := P.Segments[k];
        x := MX(Seg.vx);
        s := s + FormatFloat('0.000', x) + ' ';
        If Abs(x - XE) <= 0.002 Then ne := ne + 1
        Else If Abs(x - X0) > 0.002 Then nbad := nbad + 1;
    End;
    If (n < 4) Or (n > 5) Or (ne <> 2) Or (nbad <> 0) Then
        Fail(Stage + ': polygon ' + Nm + ' vertex x ' + s + '(expected 4 or 5 vertices, two on ' + FormatFloat('0.00', XE) + ', the rest on ' + FormatFloat('0.00', X0) + ')');
    Info := Info + Stage + ' ' + Nm + ' x ' + s + #13#10;
End;

Function CountOf(L : TStringList; S : String) : Integer;
Var
    i : Integer;
Begin
    Result := 0;
    For i := 0 To L.Count - 1 Do
        If L.Strings[i] = S Then Result := Result + 1;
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

Function UM(Cv : TCoord) : Integer;
Begin
    Result := Round(CoordToMMs(Cv) * 10000);
End;

Function TrackKey(K : IPCB_Track) : String;
Var
    nm : String;
    a, b, c, d, tmp : Integer;
Begin
    nm := '';
    If K.Net <> Nil Then nm := K.Net.Name;
    a := UM(K.X1 - Brd.XOrigin); b := UM(K.Y1 - Brd.YOrigin);
    c := UM(K.X2 - Brd.XOrigin); d := UM(K.Y2 - Brd.YOrigin);
    If (a > c) Or ((a = c) And (b > d)) Then
    Begin
        tmp := a; a := c; c := tmp;
        tmp := b; b := d; d := tmp;
    End;
    Result := nm + '|' + LN(K.Layer) + '|' + IntToStr(UM(K.Width)) + '|' + IntToStr(a) + '|' + IntToStr(b) + '|' + IntToStr(c) + '|' + IntToStr(d);
End;

Function ViaKey(K : IPCB_Via) : String;
Var
    nm : String;
Begin
    nm := '';
    If K.Net <> Nil Then nm := K.Net.Name;
    Result := nm + '|' + IntToStr(UM(K.X - Brd.XOrigin)) + '|' + IntToStr(UM(K.Y - Brd.YOrigin)) + '|' + IntToStr(UM(K.HoleSize)) + '|' + IntToStr(UM(K.Size)) + '|' + LN(K.LowLayer) + '|' + LN(K.HighLayer);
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

Procedure LoadAT1;
Begin
    AT.Add('PMOD-1|B|762|634500|240500|638600|236400');
    AT.Add('PMOD-1|B|762|638600|215900|638600|236400');
    AT.Add('JA1|4|762|624000|167500|624000|236000');
    AT.Add('JA1|B|762|624000|236000|628500|240500');
    AT.Add('PMOD-2|T|762|624750|108750|624750|176650');
    AT.Add('PMOD-2|T|762|624750|176650|638600|190500');
    AT.Add('PMOD-3|4|762|621000|87250|621000|147500');
    AT.Add('PMOD-3|4|762|621000|147500|638600|165100');
    AT.Add('PMOD-4|B|762|627900|103600|629900|101600');
    AT.Add('PMOD-4|B|762|629900|101600|647300|101600');
    AT.Add('PMOD-4|B|762|647300|101600|651300|105600');
    AT.Add('PMOD-4|B|762|651300|105600|651300|127000');
    AT.Add('PMOD-4|B|762|638600|139700|651300|127000');
    AT.Add('PMOD-7|B|762|619000|154000|624500|159500');
    AT.Add('PMOD-7|B|762|624500|159500|624500|201200');
    AT.Add('PMOD-7|B|762|624500|201200|626500|203200');
    AT.Add('PMOD-7|B|762|626500|203200|651300|203200');
    AT.Add('PMOD-7|B|762|651300|203200|664000|215900');
    AT.Add('PMOD-8|B|762|621300|148100|626700|153500');
    AT.Add('PMOD-8|B|762|626700|153500|626700|175800');
    AT.Add('PMOD-8|B|762|626700|175800|628700|177800');
    AT.Add('PMOD-8|B|762|628700|177800|651300|177800');
    AT.Add('PMOD-8|B|762|651300|177800|664000|190500');
    AT.Add('PMOD-9|B|762|624000|123000|626500|125500');
    AT.Add('PMOD-9|B|762|626500|125500|626500|150000');
    AT.Add('PMOD-9|B|762|626500|150000|628900|152400');
    AT.Add('PMOD-9|B|762|628900|152400|651300|152400');
    AT.Add('PMOD-9|B|762|651300|152400|664000|165100');
    AT.Add('PMOD-10|T|762|626900|101600|647300|101600');
    AT.Add('PMOD-10|T|762|647300|101600|651300|105600');
    AT.Add('PMOD-10|T|762|651300|105600|651300|127000');
    AT.Add('PMOD-10|T|762|651300|127000|664000|139700');
    AT.Add('CHAN-CLK|3|762|519500|103000|525500|103000');
    AT.Add('CHAN-CLK|3|762|525500|103000|531000|108500');
    AT.Add('I2C-SDA|T|762|509000|98999|512001|98999');
    AT.Add('I2C-SDA|T|762|512001|98999|512400|98600');
    AT.Add('I2C-SDA|3|762|512400|98600|512400|100600');
    AT.Add('I2C-SDA|3|762|512400|100600|517900|106100');
    AT.Add('I2C-SDA|3|762|517900|106100|521200|106100');
    AT.Add('I2C-SDA|3|762|521200|106100|529500|114400');
    AT.Add('I2C-SDA|3|762|529500|114400|529500|115560');
    AT.Add('I2C-SDA|3|762|529500|115560|534490|120550');
    AT.Add('I2C-SDA|3|762|534490|120550|566050|120550');
    AT.Add('I2C-SDA|3|762|566050|120550|570500|125000');
    AT.Add('I2C-SDA|3|762|570500|125000|570500|125750');
    AT.Add('BTN|T|762|509000|104000|512200|107200');
    AT.Add('BTN|T|762|512200|107200|514200|107200');
    AT.Add('BTN|3|762|514200|107200|515300|108300');
    AT.Add('BTN|3|762|515300|108300|520900|108300');
    AT.Add('BTN|3|762|520900|108300|527500|114900');
    AT.Add('BTN|3|762|527500|114900|527500|116015');
    AT.Add('BTN|3|762|527500|116015|533835|122350');
    AT.Add('BTN|3|762|533835|122350|540350|122350');
    AT.Add('BTN|3|762|540350|122350|546000|128000');
    AT.Add('I2C-SCL|T|762|509000|108999|510501|110500');
    AT.Add('I2C-SCL|T|762|510501|110500|519000|110500');
    AT.Add('I2C-SCL|T|762|519000|110500|520000|111500');
    AT.Add('I2C-SCL|3|762|520000|111500|526000|117500');
    AT.Add('I2C-SCL|3|762|526000|117500|526530|117500');
    AT.Add('I2C-SCL|3|762|526530|117500|533230|124200');
    AT.Add('I2C-SCL|3|762|533230|124200|538200|124200');
    AT.Add('I2C-SCL|3|762|538200|124200|547000|133000');
    AT.Add('I2C-SCL|3|762|547000|133000|557000|133000');
    AT.Add('I2C-SDA|4|762|570500|125750|570500|129750');
    AT.Add('I2C-SDA|4|762|570500|129750|572250|131500');
    AT.Add('I2C-SDA|4|762|572250|131500|575500|131500');
    AT.Add('I2C-SDA|4|762|575500|131500|581250|125750');
    AT.Add('I2C-SDA|4|762|581250|111500|581250|125750');
    AT.Add('I2C-SDA|4|762|580750|111000|581250|111500');
    AT.Add('I2C-SDA|4|762|580750|107250|580750|111000');
    AT.Add('I2C-SDA|4|762|580750|107250|583250|104750');
    AT.Add('I2C-SDA|T|762|583250|104750|594500|104750');
    AT.Add('I2C-SDA|T|762|594500|104750|622000|77250');
    AT.Add('I2C-SDA|T|762|622000|50500|622000|77250');
    AT.Add('I2C-SDA|T|762|622000|50500|629500|43000');
    AT.Add('I2C-SDA|T|762|629500|43000|634050|43000');
    AT.Add('I2C-SCL|T|762|616500|88900|634050|71350');
    AT.Add('I2C-SCL|T|762|634050|53000|634050|71350');
    AT.Add('VCC3V3|T|2000|622500|88900|638600|88900');
    AT.Add('VCC3V3|T|2000|622000|29000|622000|44500');
    AT.Add('VCC3V3|T|3000|622000|33000|634050|33000');
    AT.Add('VCC3V3|T|2000|616500|29000|622000|29000');
    AT.Add('VCC3V3|T|2000|613500|26000|616500|29000');
    AT.Add('GND|T|2000|631000|23000|634050|23000');
    AT.Add('GND|T|2000|624000|16000|631000|23000');
    AT.Add('GND|T|2000|617500|16000|624000|16000');
    AT.Add('GND|T|2000|613500|20000|617500|16000');
    AT.Add('GND|T|3000|660500|10000|672800|10000');
    AT.Add('GND|T|3000|660500|66000|672800|66000');
    AT.Add('I2C-SCL|T|762|557000|133000|585000|133000');
    AT.Add('I2C-SCL|T|762|585000|133000|594000|124000');
    AT.Add('I2C-SCL|T|762|594000|123250|594000|124000');
    AT.Add('I2C-SCL|T|762|594000|123250|601000|116250');
    AT.Add('I2C-SCL|3|762|601000|116250|610500|106750');
    AT.Add('I2C-SCL|3|762|610500|95500|610500|106750');
    AT.Add('I2C-SCL|T|762|610500|95500|616500|89500');
    AT.Add('I2C-SCL|T|762|616500|88900|616500|89500');
    AT.Add('LED2|T|762|501500|111500|504001|108999');
    AT.Add('LED2|T|762|487750|111500|501500|111500');
    AT.Add('LED2|T|762|487000|110750|487750|111500');
    AT.Add('LED2|3|762|447500|110750|487000|110750');
    AT.Add('LED2|3|762|437500|120750|447500|110750');
    AT.Add('LED2|B|762|432750|120750|437500|120750');
    AT.Add('LED2|B|762|427750|125750|432750|120750');
    AT.Add('LED2|B|762|427750|125750|427750|128750');
    AT.Add('LED2|4|762|427750|128750|427750|131000');
    AT.Add('LED2|4|762|420750|138000|427750|131000');
    AT.Add('LED2|4|762|420750|138000|420750|146750');
    AT.Add('LED2|3|762|420750|146750|421250|146750');
    AT.Add('LED2|3|762|421250|146750|427250|152750');
    AT.Add('LED2|3|762|427250|152750|427250|155250');
    AT.Add('LED2|3|762|415250|167250|427250|155250');
    AT.Add('LED2|3|762|411500|167250|415250|167250');
    AT.Add('LED2|3|762|409750|165500|411500|167250');
    AT.Add('LED2|3|762|395250|165500|409750|165500');
    AT.Add('LED2|3|762|392250|168500|395250|165500');
    AT.Add('LED2|T|762|379500|181250|392250|168500');
    AT.Add('LED2|T|762|373750|181250|379500|181250');
    AT.Add('LED2|T|762|363500|191500|373750|181250');
    AT.Add('LED2|T|762|363500|191500|363500|196500');
End;

Procedure LoadAT2;
Begin
    AT.Add('LED2|T|762|363500|196500|366000|199000');
    AT.Add('LED2|T|762|366000|199000|366000|209000');
    AT.Add('LED2|T|762|358500|216500|366000|209000');
    AT.Add('LED2|T|762|350250|216500|358500|216500');
    AT.Add('LED2|B|762|340250|226500|350250|216500');
    AT.Add('LED2|B|762|311000|226500|340250|226500');
    AT.Add('LED2|B|762|307250|222750|311000|226500');
    AT.Add('LED2|B|762|307250|220000|307250|222750');
    AT.Add('LED2|B|762|307000|219750|307250|220000');
    AT.Add('LED2|B|762|307000|215500|307000|219750');
    AT.Add('LED2|B|762|302000|210500|307000|215500');
    AT.Add('LED2|B|762|302000|208499|302000|210500');
End;

Procedure LoadATAll;
Begin
    LoadAT1;
    LoadAT2;
End;

Procedure LoadAV1;
Begin
    AV.Add('JA1|624000|236000|1500|3000|4|5');
    AV.Add('JA1|624000|236000|1500|3000|5|B');
    AV.Add('I2C-SDA|512400|98600|1500|3000|T|2');
    AV.Add('I2C-SDA|512400|98600|1500|3000|2|3');
    AV.Add('I2C-SDA|570500|125750|1500|2700|3|4');
    AV.Add('BTN|514200|107200|1500|3000|T|2');
    AV.Add('BTN|514200|107200|1500|3000|2|3');
    AV.Add('I2C-SCL|520000|111500|1500|3000|T|2');
    AV.Add('I2C-SCL|520000|111500|1500|3000|2|3');
    AV.Add('I2C-SCL|557000|133000|1500|3000|T|2');
    AV.Add('I2C-SCL|557000|133000|1500|3000|2|3');
    AV.Add('I2C-SDA|583250|104750|2000|3500|T|B');
    AV.Add('VCC3V3|622000|29000|2000|3500|T|B');
    AV.Add('GND|622000|16000|2000|3500|T|B');
    AV.Add('GND|660500|10000|2000|3500|T|B');
    AV.Add('GND|660500|66000|2000|3500|T|B');
    AV.Add('I2C-SCL|601000|116250|1500|3000|T|2');
    AV.Add('I2C-SCL|601000|116250|1500|3000|2|3');
    AV.Add('I2C-SCL|610500|95500|1500|3000|T|2');
    AV.Add('I2C-SCL|610500|95500|1500|3000|2|3');
    AV.Add('LED2|487000|110750|1500|3000|T|2');
    AV.Add('LED2|487000|110750|1500|3000|2|3');
    AV.Add('LED2|437500|120750|2000|3500|T|B');
    AV.Add('LED2|427750|128750|1500|3000|4|5');
    AV.Add('LED2|427750|128750|1500|3000|5|B');
    AV.Add('LED2|420750|146750|1500|2700|3|4');
    AV.Add('LED2|392250|168500|1500|3000|T|2');
    AV.Add('LED2|392250|168500|1500|3000|2|3');
    AV.Add('LED2|350250|216500|2000|3500|T|B');
End;

Procedure LoadAVAll;
Begin
    LoadAV1;
End;

Procedure LoadRT1;
Begin
    RT.Add('PMOD-9|B|762|651300|127000|664000|139700');
    RT.Add('PMOD-9|B|762|628000|127000|651300|127000');
    RT.Add('PMOD-9|B|762|624000|123000|628000|127000');
    RT.Add('PMOD-8|B|762|651300|152400|664000|165100');
    RT.Add('PMOD-8|B|762|625600|152400|651300|152400');
    RT.Add('PMOD-8|B|762|621300|148100|625600|152400');
    RT.Add('PMOD-7|B|762|651300|177800|664000|190500');
    RT.Add('PMOD-7|B|762|627800|177800|651300|177800');
    RT.Add('PMOD-7|B|762|626000|176000|627800|177800');
    RT.Add('PMOD-7|B|762|626000|161000|626000|176000');
    RT.Add('PMOD-7|B|762|619000|154000|626000|161000');
    RT.Add('PMOD-4|B|762|627900|103600|638600|114300');
    RT.Add('PMOD-1|B|762|638600|190500|638600|221800');
    RT.Add('PMOD-1|B|762|634500|225900|638600|221800');
    RT.Add('UART_FT_DTR#|B|762|417750|122250|440250|116500');
    RT.Add('UART_FT_DTR#|B|762|387500|123750|392750|123750');
    RT.Add('UART_FT_DTR#|B|762|387250|124000|387500|123750');
    RT.Add('UART_FT_DTR#|B|762|387000|124000|387250|124000');
    RT.Add('UART_FT_DTR#|B|762|373000|138000|387000|124000');
    RT.Add('FT-PWREN#|B|762|433000|120750|437250|120750');
    RT.Add('FT-PWREN#|B|762|432750|121000|433000|120750');
    RT.Add('FT-PWREN#|B|762|432500|121000|432750|121000');
    RT.Add('FT-PWREN#|B|762|427500|126000|432500|121000');
    RT.Add('FT-PWREN#|B|762|427500|126000|427500|128750');
    RT.Add('FT-PWREN#|B|762|411500|140500|422500|140500');
    RT.Add('FT-PWREN#|B|762|422500|140500|424250|142250');
    RT.Add('FT-PWREN#|B|762|424250|142250|424250|142500');
    RT.Add('FT-PWREN#|B|762|424250|142500|424500|142750');
    RT.Add('FT-PWREN#|B|762|424500|142750|424500|146250');
    RT.Add('FT-PWREN#|B|762|424250|146500|424500|146250');
    RT.Add('FT-PWREN#|B|762|424250|146500|424250|146750');
    RT.Add('FT-PWREN#|B|762|420500|153250|424250|146750');
    RT.Add('LED2|B|762|304750|212000|305500|213750');
    RT.Add('LED2|B|762|305500|213750|307000|215250');
    RT.Add('LED2|B|762|307000|215250|307000|217000');
    RT.Add('LED2|B|762|307000|217000|307250|217250');
    RT.Add('LED2|B|762|307250|217250|309750|223250');
    RT.Add('LED2|B|762|309750|223250|310000|223500');
    RT.Add('LED2|B|762|310000|223500|310000|225750');
    RT.Add('LED2|B|762|310000|225750|310750|226500');
    RT.Add('LED2|B|762|310750|226500|319250|226500');
    RT.Add('LED2|B|762|319250|226500|320250|225500');
    RT.Add('LED2|B|762|320250|225500|338500|225500');
    RT.Add('LED2|B|762|338500|225500|339000|225250');
    RT.Add('LED2|B|762|339000|225250|341750|222500');
    RT.Add('LED2|B|762|341750|222500|344500|222500');
    RT.Add('LED2|B|762|344500|222500|344750|222250');
    RT.Add('LED2|B|762|344750|222250|345000|222250');
    RT.Add('LED2|B|762|345000|222250|347000|220250');
    RT.Add('LED2|B|762|347000|220250|347250|219750');
    RT.Add('LED2|B|762|347250|215500|347250|219750');
    RT.Add('LED2|B|762|347250|215500|348250|214500');
    RT.Add('LED2|B|762|547000|180000|550000|180000');
    RT.Add('LED2|B|762|539500|187500|547000|180000');
    RT.Add('LED2|B|762|526500|187500|539500|187500');
    RT.Add('LED2|B|762|523000|191000|526500|187500');
    RT.Add('PMOD-2|T|762|624750|151250|638600|165100');
    RT.Add('PMOD-2|T|762|624750|108750|624750|151250');
    RT.Add('PMOD-10|T|762|651300|101600|664000|114300');
    RT.Add('PMOD-10|T|762|626900|101600|651300|101600');
    RT.Add('UART_FT_DTR#|T|762|352750|156750|373000|138000');
    RT.Add('UART_FT_DTR#|T|762|352000|157000|352750|156750');
    RT.Add('FT-PWREN#|T|762|383000|177750|389250|171500');
    RT.Add('FT-PWREN#|T|762|382500|178000|383000|177750');
    RT.Add('FT-PWREN#|T|762|382250|178000|382500|178000');
    RT.Add('FT-PWREN#|T|762|382000|178250|382250|178000');
    RT.Add('FT-PWREN#|T|762|355500|181500|382000|178250');
    RT.Add('FT-PWREN#|T|762|303000|183750|305000|183500');
    RT.Add('FT-PWREN#|T|762|300750|184000|303000|183750');
    RT.Add('FT-PWREN#|T|762|297250|184250|300750|184000');
    RT.Add('FT-PWREN#|T|762|294500|184500|297250|184250');
    RT.Add('FT-PWREN#|T|762|290750|184500|294500|184500');
    RT.Add('FT-PWREN#|T|762|290500|184750|290750|184500');
    RT.Add('FT-PWREN#|T|762|290250|184750|290500|184750');
    RT.Add('FT-PWREN#|T|762|288750|186250|290250|184750');
    RT.Add('FT-PWREN#|T|762|288500|187000|288750|186250');
    RT.Add('FT-PWREN#|T|762|383000|178000|392750|168250');
    RT.Add('FT-PWREN#|T|762|382750|178000|383000|178000');
    RT.Add('FT-PWREN#|T|762|382500|178250|382750|178000');
    RT.Add('FT-PWREN#|T|762|363000|178250|382500|178250');
    RT.Add('FT-PWREN#|T|762|359500|181750|363000|178250');
    RT.Add('UART_FT_DTR#|T|762|499750|111500|504001|108999');
    RT.Add('UART_FT_DTR#|T|762|492500|111500|499750|111500');
    RT.Add('UART_FT_DTR#|T|762|491500|112500|492500|111500');
    RT.Add('LED2|T|762|520000|110500|520000|111500');
    RT.Add('LED2|T|762|510501|110500|520000|110500');
    RT.Add('LED2|T|762|509000|108999|510501|110500');
    RT.Add('LED2|T|762|378000|207000|381500|207000');
    RT.Add('LED2|T|762|372000|201000|378000|207000');
    RT.Add('BTN|T|762|516500|104000|520000|107500');
    RT.Add('BTN|T|762|509000|104000|516500|104000');
    RT.Add('UART_FT_DTR#|3|762|392750|123750|405000|117750');
    RT.Add('UART_FT_DTR#|3|762|490250|112500|491500|112500');
    RT.Add('UART_FT_DTR#|3|762|487250|115500|490250|112500');
    RT.Add('UART_FT_DTR#|3|762|487250|115500|487250|120500');
    RT.Add('UART_FT_DTR#|3|762|485500|122250|487250|120500');
    RT.Add('UART_FT_DTR#|3|762|472000|122250|485500|122250');
    RT.Add('UART_FT_DTR#|3|762|465500|115750|472000|122250');
    RT.Add('UART_FT_DTR#|3|762|452250|115750|465500|115750');
    RT.Add('UART_FT_DTR#|3|762|448750|114000|452250|115750');
    RT.Add('UART_FT_DTR#|3|762|446500|114000|448750|114000');
    RT.Add('UART_FT_DTR#|3|762|440250|116500|446500|114000');
    RT.Add('FT-PWREN#|3|762|476750|103500|496250|97500');
    RT.Add('FT-PWREN#|3|762|476500|103500|476750|103500');
    RT.Add('FT-PWREN#|3|762|476250|103750|476500|103500');
    RT.Add('FT-PWREN#|3|762|476000|103750|476250|103750');
    RT.Add('FT-PWREN#|3|762|475750|104000|476000|103750');
    RT.Add('FT-PWREN#|3|762|475500|104000|475750|104000');
    RT.Add('FT-PWREN#|3|762|475250|104250|475500|104000');
    RT.Add('FT-PWREN#|3|762|474500|104500|475250|104250');
    RT.Add('FT-PWREN#|3|762|473750|104750|474500|104500');
    RT.Add('FT-PWREN#|3|762|473000|105000|473750|104750');
    RT.Add('FT-PWREN#|3|762|472000|105250|473000|105000');
    RT.Add('FT-PWREN#|3|762|471250|105500|472000|105250');
    RT.Add('FT-PWREN#|3|762|470500|105750|471250|105500');
    RT.Add('FT-PWREN#|3|762|469750|106000|470500|105750');
    RT.Add('FT-PWREN#|3|762|468250|107250|469750|106000');
    RT.Add('FT-PWREN#|3|762|468000|107250|468250|107250');
    RT.Add('FT-PWREN#|3|762|467750|107500|468000|107250');
    RT.Add('FT-PWREN#|3|762|467500|107500|467750|107500');
End;

Procedure LoadRT2;
Begin
    RT.Add('FT-PWREN#|3|762|467250|107750|467500|107500');
    RT.Add('FT-PWREN#|3|762|453000|111000|467250|107750');
    RT.Add('FT-PWREN#|3|762|449750|111250|453000|111000');
    RT.Add('FT-PWREN#|3|762|447000|111500|449750|111250');
    RT.Add('FT-PWREN#|3|762|446750|111750|447000|111500');
    RT.Add('FT-PWREN#|3|762|446500|111750|446750|111750');
    RT.Add('FT-PWREN#|3|762|446250|112000|446500|111750');
    RT.Add('FT-PWREN#|3|762|446000|112000|446250|112000');
    RT.Add('FT-PWREN#|3|762|445250|112250|446000|112000');
    RT.Add('FT-PWREN#|3|762|445000|112500|445250|112250');
    RT.Add('FT-PWREN#|3|762|444750|112500|445000|112500');
    RT.Add('FT-PWREN#|3|762|444000|112750|444750|112500');
    RT.Add('FT-PWREN#|3|762|443750|113000|444000|112750');
    RT.Add('FT-PWREN#|3|762|443500|113000|443750|113000');
    RT.Add('FT-PWREN#|3|762|439250|113250|443500|113000');
    RT.Add('FT-PWREN#|3|762|439000|113500|439250|113250');
    RT.Add('FT-PWREN#|3|762|438750|113500|439000|113500');
    RT.Add('FT-PWREN#|3|762|437250|115000|438750|113500');
    RT.Add('FT-PWREN#|3|762|437250|115000|437250|115250');
    RT.Add('FT-PWREN#|3|762|437000|115500|437250|115250');
    RT.Add('FT-PWREN#|3|762|437000|115500|437000|120500');
    RT.Add('FT-PWREN#|3|762|437000|120500|437250|120750');
    RT.Add('FT-PWREN#|3|762|417250|143000|420250|146500');
    RT.Add('FT-PWREN#|3|762|417000|142500|417250|143000');
    RT.Add('FT-PWREN#|3|762|415500|141000|417000|142500');
    RT.Add('FT-PWREN#|3|762|415250|141000|415500|141000');
    RT.Add('FT-PWREN#|3|762|415000|140750|415250|141000');
    RT.Add('FT-PWREN#|3|762|411500|140500|415000|140750');
    RT.Add('FT-PWREN#|3|762|420500|158000|420750|162750');
    RT.Add('FT-PWREN#|3|762|420750|162750|420750|163000');
    RT.Add('FT-PWREN#|3|762|420750|163000|421000|163250');
    RT.Add('FT-PWREN#|3|762|421000|163250|421000|163500');
    RT.Add('FT-PWREN#|3|762|421000|163500|421250|163750');
    RT.Add('FT-PWREN#|3|762|421250|163750|421250|164750');
    RT.Add('FT-PWREN#|3|762|421000|165000|421250|164750');
    RT.Add('FT-PWREN#|3|762|421000|165000|421000|165250');
    RT.Add('FT-PWREN#|3|762|420750|165500|421000|165250');
    RT.Add('FT-PWREN#|3|762|420750|165500|420750|165750');
    RT.Add('FT-PWREN#|3|762|419750|166750|420750|165750');
    RT.Add('FT-PWREN#|3|762|419250|167000|419750|166750');
    RT.Add('FT-PWREN#|3|762|419000|167000|419250|167000');
    RT.Add('FT-PWREN#|3|762|418750|167250|419000|167000');
    RT.Add('FT-PWREN#|3|762|416750|168500|418750|167250');
    RT.Add('FT-PWREN#|3|762|416500|168500|416750|168500');
    RT.Add('FT-PWREN#|3|762|416250|168750|416500|168500');
    RT.Add('FT-PWREN#|3|762|416000|168750|416250|168750');
    RT.Add('FT-PWREN#|3|762|415750|169000|416000|168750');
    RT.Add('FT-PWREN#|3|762|415500|169000|415750|169000');
    RT.Add('FT-PWREN#|3|762|415250|169250|415500|169000');
    RT.Add('FT-PWREN#|3|762|411500|167000|414000|170000');
    RT.Add('FT-PWREN#|3|762|410000|165500|411500|167000');
    RT.Add('FT-PWREN#|3|762|395500|165500|410000|165500');
    RT.Add('FT-PWREN#|3|762|392750|168250|395500|165500');
    RT.Add('FT-PWREN#|3|762|323500|181750|359500|181750');
    RT.Add('FT-PWREN#|3|762|309750|183750|316500|184250');
    RT.Add('FT-PWREN#|3|762|305500|183750|309750|183750');
    RT.Add('FT-PWREN#|3|762|305000|183500|305500|183750');
    RT.Add('FT-PWREN#|3|762|414000|170000|415250|169250');
    RT.Add('LED2|3|762|340750|207250|346500|201500');
    RT.Add('LED2|3|762|344250|210750|348250|214500');
    RT.Add('LED2|3|762|340750|207250|344250|210750');
    RT.Add('LED2|3|762|550000|178500|550000|180000');
    RT.Add('LED2|3|762|549000|177500|550000|178500');
    RT.Add('LED2|3|762|549000|146500|549000|177500');
    RT.Add('LED2|3|762|548000|145500|549000|146500');
    RT.Add('LED2|3|762|536500|122500|549000|135000');
    RT.Add('LED2|3|762|534000|122500|536500|122500');
    RT.Add('LED2|3|762|530000|118500|534000|122500');
    RT.Add('LED2|3|762|527000|118500|530000|118500');
    RT.Add('LED2|3|762|520000|111500|527000|118500');
    RT.Add('LED2|3|762|509500|204500|519500|194500');
    RT.Add('LED2|3|762|509500|204500|509500|209500');
    RT.Add('LED2|3|762|463000|209500|472500|209500');
    RT.Add('LED2|3|762|457000|203500|463000|209500');
    RT.Add('LED2|3|762|371500|201500|372000|201000');
    RT.Add('LED2|3|762|346500|201500|371500|201500');
    RT.Add('CHAN-CLK|3|762|525000|108500|531000|108500');
    RT.Add('CHAN-CLK|3|762|519500|103000|525000|108500');
    RT.Add('BTN|3|762|538500|120500|546000|128000');
    RT.Add('BTN|3|762|534500|120500|538500|120500');
    RT.Add('BTN|3|762|521500|107500|534500|120500');
    RT.Add('BTN|3|762|520000|107500|521500|107500');
    RT.Add('PMOD-3|4|762|621000|122100|638600|139700');
    RT.Add('PMOD-3|4|762|621000|87250|621000|122100');
    RT.Add('JA1|4|762|624000|221400|628500|225900');
    RT.Add('JA1|4|762|624000|167500|624000|221400');
    RT.Add('UART_FT_DTR#|4|762|415500|122250|417750|122250');
    RT.Add('UART_FT_DTR#|4|762|412250|119000|415500|122250');
    RT.Add('UART_FT_DTR#|4|762|412250|118000|412250|119000');
    RT.Add('UART_FT_DTR#|4|762|412000|117500|412250|118000');
    RT.Add('UART_FT_DTR#|4|762|410500|116000|412000|117500');
    RT.Add('UART_FT_DTR#|4|762|410250|116000|410500|116000');
    RT.Add('UART_FT_DTR#|4|762|410000|115750|410250|116000');
    RT.Add('UART_FT_DTR#|4|762|408000|115750|410000|115750');
    RT.Add('UART_FT_DTR#|4|762|407750|116000|408000|115750');
    RT.Add('UART_FT_DTR#|4|762|407500|116000|407750|116000');
    RT.Add('UART_FT_DTR#|4|762|405000|117750|407500|116000');
    RT.Add('FT-PWREN#|4|762|506250|97000|509500|98500');
    RT.Add('FT-PWREN#|4|762|506000|97000|506250|97000');
    RT.Add('FT-PWREN#|4|762|505750|96750|506000|97000');
    RT.Add('FT-PWREN#|4|762|505500|96750|505750|96750');
    RT.Add('FT-PWREN#|4|762|505250|96500|505500|96750');
    RT.Add('FT-PWREN#|4|762|497250|96500|505250|96500');
    RT.Add('FT-PWREN#|4|762|496250|97500|497250|96500');
    RT.Add('FT-PWREN#|4|762|426500|130750|427500|128750');
    RT.Add('FT-PWREN#|4|762|420250|137000|426500|130750');
    RT.Add('FT-PWREN#|4|762|420250|137000|420250|146500');
    RT.Add('FT-PWREN#|4|762|420500|153250|420500|158000');
    RT.Add('FT-PWREN#|4|762|321000|184250|323500|181750');
    RT.Add('FT-PWREN#|4|762|320500|184500|321000|184250');
    RT.Add('FT-PWREN#|4|762|316750|184500|320500|184500');
    RT.Add('FT-PWREN#|4|762|316500|184250|316750|184500');
    RT.Add('LED2|4|762|548000|136000|549000|135000');
    RT.Add('LED2|4|762|548000|136000|548000|145500');
    RT.Add('LED2|4|762|519500|194500|523000|191000');
    RT.Add('LED2|4|762|472500|209500|509500|209500');
    RT.Add('LED2|4|762|455000|203500|457000|203500');
    RT.Add('LED2|4|762|452500|206000|455000|203500');
    RT.Add('LED2|4|762|402000|206000|452500|206000');
    RT.Add('LED2|4|762|396500|211500|402000|206000');
End;

Procedure LoadRT3;
Begin
    RT.Add('LED2|4|762|394000|211500|396500|211500');
    RT.Add('LED2|4|762|389500|207000|394000|211500');
    RT.Add('LED2|4|762|381500|207000|389500|207000');
End;

Procedure LoadRTAll;
Begin
    LoadRT1;
    LoadRT2;
    LoadRT3;
End;

Procedure LoadRV1;
Begin
    RV.Add('JA1|628500|225900|1500|3000|5|B');
    RV.Add('JA1|628500|225900|1500|3000|4|5');
    RV.Add('UART_FT_DTR#|440250|116500|2000|3500|T|B');
    RV.Add('UART_FT_DTR#|417750|122250|1500|3000|4|5');
    RV.Add('UART_FT_DTR#|417750|122250|1500|3000|5|B');
    RV.Add('UART_FT_DTR#|405000|117750|1500|2700|3|4');
    RV.Add('UART_FT_DTR#|392750|123750|1500|2700|3|4');
    RV.Add('UART_FT_DTR#|392750|123750|1500|3000|4|5');
    RV.Add('UART_FT_DTR#|392750|123750|1500|3000|5|B');
    RV.Add('UART_FT_DTR#|373000|138000|2000|3500|T|B');
    RV.Add('FT-PWREN#|509500|98500|1500|3000|T|2');
    RV.Add('FT-PWREN#|509500|98500|1500|3000|2|3');
    RV.Add('FT-PWREN#|509500|98500|1500|2700|3|4');
    RV.Add('FT-PWREN#|496250|97500|1500|2700|3|4');
    RV.Add('FT-PWREN#|437250|120750|2000|3500|T|B');
    RV.Add('FT-PWREN#|427500|128750|1500|3000|4|5');
    RV.Add('FT-PWREN#|427500|128750|1500|3000|5|B');
    RV.Add('FT-PWREN#|420250|146500|1500|2700|3|4');
    RV.Add('FT-PWREN#|411500|140500|1500|2700|3|4');
    RV.Add('FT-PWREN#|411500|140500|1500|3000|4|5');
    RV.Add('FT-PWREN#|411500|140500|1500|3000|5|B');
    RV.Add('FT-PWREN#|420500|153250|1500|3000|4|5');
    RV.Add('FT-PWREN#|420500|153250|1500|3000|5|B');
    RV.Add('FT-PWREN#|420500|158000|1500|2700|3|4');
    RV.Add('FT-PWREN#|355500|181500|1500|3000|T|2');
    RV.Add('FT-PWREN#|355500|181500|1500|3000|2|3');
    RV.Add('FT-PWREN#|305000|183500|1500|3000|T|2');
    RV.Add('FT-PWREN#|305000|183500|1500|3000|2|3');
    RV.Add('FT-PWREN#|392750|168250|1500|3000|T|2');
    RV.Add('FT-PWREN#|392750|168250|1500|3000|2|3');
    RV.Add('FT-PWREN#|359500|181750|1500|3000|T|2');
    RV.Add('FT-PWREN#|359500|181750|1500|3000|2|3');
    RV.Add('FT-PWREN#|323500|181750|1500|2700|3|4');
    RV.Add('FT-PWREN#|316500|184250|1500|2700|3|4');
    RV.Add('LED2|348250|214500|2000|3500|T|B');
    RV.Add('UART_FT_DTR#|491500|112500|1500|2700|3|4');
    RV.Add('UART_FT_DTR#|491500|112500|1500|3000|2|3');
    RV.Add('UART_FT_DTR#|491500|112500|1500|3000|T|2');
    RV.Add('LED2|520000|111500|1500|3000|2|3');
    RV.Add('LED2|520000|111500|1500|3000|T|2');
    RV.Add('LED2|549000|135000|1500|2700|3|4');
    RV.Add('LED2|548000|145500|1500|2700|3|4');
    RV.Add('LED2|550000|180000|1500|3000|5|B');
    RV.Add('LED2|550000|180000|1500|3000|4|5');
    RV.Add('LED2|550000|180000|1500|2700|3|4');
    RV.Add('LED2|523000|191000|1500|3000|5|B');
    RV.Add('LED2|523000|191000|1500|3000|4|5');
    RV.Add('LED2|519500|194500|1500|2700|3|4');
    RV.Add('LED2|509500|209500|1500|2700|3|4');
    RV.Add('LED2|472500|209500|1500|2700|3|4');
    RV.Add('LED2|457000|203500|1500|2700|3|4');
    RV.Add('LED2|381500|207000|1500|2700|3|4');
    RV.Add('LED2|381500|207000|1500|3000|2|3');
    RV.Add('LED2|381500|207000|1500|3000|T|2');
    RV.Add('LED2|372000|201000|1500|3000|2|3');
    RV.Add('LED2|372000|201000|1500|3000|T|2');
    RV.Add('BTN|520000|107500|1500|3000|2|3');
    RV.Add('BTN|520000|107500|1500|3000|T|2');
End;

Procedure LoadRVAll;
Begin
    LoadRV1;
End;

Procedure LoadVS1;
Begin
    VS.Add('305000|183500');
    VS.Add('316500|184250');
    VS.Add('323500|181750');
    VS.Add('348250|214500');
    VS.Add('350250|216500');
    VS.Add('355500|181500');
    VS.Add('359500|181750');
    VS.Add('372000|201000');
    VS.Add('373000|138000');
    VS.Add('381500|207000');
    VS.Add('392250|168500');
    VS.Add('392750|123750');
    VS.Add('392750|168250');
    VS.Add('405000|117750');
    VS.Add('411500|140500');
    VS.Add('417750|122250');
    VS.Add('420250|146500');
    VS.Add('420500|153250');
    VS.Add('420500|158000');
    VS.Add('420750|146750');
    VS.Add('427500|128750');
    VS.Add('427750|128750');
    VS.Add('437250|120750');
    VS.Add('437500|120750');
    VS.Add('440250|116500');
    VS.Add('457000|203500');
    VS.Add('472500|209500');
    VS.Add('487000|110750');
    VS.Add('491500|112500');
    VS.Add('496250|97500');
    VS.Add('509500|209500');
    VS.Add('509500|98500');
    VS.Add('512400|98600');
    VS.Add('514200|107200');
    VS.Add('519500|194500');
    VS.Add('520000|107500');
    VS.Add('520000|111500');
    VS.Add('523000|191000');
    VS.Add('548000|145500');
    VS.Add('549000|135000');
    VS.Add('550000|180000');
    VS.Add('557000|133000');
    VS.Add('570500|125750');
    VS.Add('583250|104750');
    VS.Add('601000|116250');
    VS.Add('610500|95500');
    VS.Add('622000|16000');
    VS.Add('622000|29000');
    VS.Add('624000|236000');
    VS.Add('628500|225900');
    VS.Add('660500|10000');
    VS.Add('660500|66000');
End;

Procedure LoadVSAll;
Begin
    LoadVS1;
End;

Procedure CopperOk;
Var
    It : IPCB_BoardIterator;
    K  : IPCB_Track;
    KV : IPCB_Via;
    SA, SV : TStringList;
    s  : String;
    i, n : Integer;
Begin
    SA := TStringList.Create;
    SV := TStringList.Create;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTrackObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    K := It.FirstPCBObject;
    While K <> Nil Do
    Begin
        s := TrackKey(K);
        If AT.IndexOf(s) >= 0 Then SA.Add(s);
        If RT.IndexOf(s) >= 0 Then Fail('removed track still on the board: ' + s);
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
        If AV.IndexOf(s) >= 0 Then SV.Add(s);
        If RV.IndexOf(s) >= 0 Then Fail('removed via still on the board: ' + s);
        KV := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    For i := 0 To AT.Count - 1 Do
    Begin
        n := CountOf(SA, AT.Strings[i]);
        If n <> 1 Then Fail('added track ' + AT.Strings[i] + ' found ' + IntToStr(n) + ' times');
    End;
    For i := 0 To AV.Count - 1 Do
    Begin
        n := CountOf(SV, AV.Strings[i]);
        If n <> 1 Then Fail('added via ' + AV.Strings[i] + ' found ' + IntToStr(n) + ' times');
    End;
    Info := Info + 'copper: ' + IntToStr(SA.Count) + ' of ' + IntToStr(AT.Count) + ' added tracks and ' + IntToStr(SV.Count) + ' of ' + IntToStr(AV.Count) + ' added vias found; ' + IntToStr(RT.Count) + ' + ' + IntToStr(RV.Count) + ' removal keys checked absent' + #13#10;
    SA.Free;
    SV.Free;
End;

{ one pass over the vias: SS gets the site key of every via on a plan site, VC the span and size class of every via }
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

Procedure SitesOk;
Begin
    SiteOk('305000|183500', 0);
    SiteOk('316500|184250', 0);
    SiteOk('323500|181750', 0);
    SiteOk('348250|214500', 0);
    SiteOk('350250|216500', 1);
    SiteOk('355500|181500', 0);
    SiteOk('359500|181750', 0);
    SiteOk('372000|201000', 0);
    SiteOk('373000|138000', 0);
    SiteOk('381500|207000', 0);
    SiteOk('392250|168500', 2);
    SiteOk('392750|123750', 0);
    SiteOk('392750|168250', 0);
    SiteOk('405000|117750', 0);
    SiteOk('411500|140500', 0);
    SiteOk('417750|122250', 0);
    SiteOk('420250|146500', 0);
    SiteOk('420500|153250', 0);
    SiteOk('420500|158000', 0);
    SiteOk('420750|146750', 1);
    SiteOk('427500|128750', 0);
    SiteOk('427750|128750', 2);
    SiteOk('437250|120750', 0);
    SiteOk('437500|120750', 1);
    SiteOk('440250|116500', 0);
    SiteOk('457000|203500', 0);
    SiteOk('472500|209500', 0);
    SiteOk('487000|110750', 2);
    SiteOk('491500|112500', 0);
    SiteOk('496250|97500', 0);
    SiteOk('509500|209500', 0);
    SiteOk('509500|98500', 0);
    SiteOk('512400|98600', 2);
    SiteOk('514200|107200', 2);
    SiteOk('519500|194500', 0);
    SiteOk('520000|107500', 0);
    SiteOk('520000|111500', 2);
    SiteOk('523000|191000', 0);
    SiteOk('548000|145500', 0);
    SiteOk('549000|135000', 0);
    SiteOk('550000|180000', 0);
    SiteOk('557000|133000', 2);
    SiteOk('570500|125750', 1);
    SiteOk('583250|104750', 1);
    SiteOk('601000|116250', 2);
    SiteOk('610500|95500', 2);
    SiteOk('622000|16000', 1);
    SiteOk('622000|29000', 1);
    SiteOk('624000|236000', 2);
    SiteOk('628500|225900', 0);
    SiteOk('660500|10000', 1);
    SiteOk('660500|66000', 1);
End;

Procedure CheckRev5D;
Var
    Why : String;
    TX  : IPCB_Text;
    R   : TCoordRect;
    na, nall : Integer;
Begin
    Brd := GuardBoard('CheckRev5D');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    NPadOk := 0;
    Info := '';
    Polys := TInterfaceList.Create;
    If Not CompOk('X5', 'JST-SM04B-SRSS-TB', False, 90.0, 65.8000, 3.8000, 0.002, Why) Then Fail('check: ' + Why);
    ShowOk('X5', 'check', False, 6);
    If Not CompOk('R137', 'R0201', False, 90.0, 62.2000, 4.7500, 0.002, Why) Then Fail('check: ' + Why);
    ShowOk('R137', 'check', False, 2);
    If Not CompOk('R138', 'R0201', False, 0.0, 61.9500, 8.8900, 0.002, Why) Then Fail('check: ' + Why);
    ShowOk('R138', 'check', False, 2);
    If Not CompOk('C169', 'C0201', False, 90.0, 61.3500, 2.3000, 0.002, Why) Then Fail('check: ' + Why);
    ShowOk('C169', 'check', False, 2);
    If Not CompOk('J1', '2X06', False, 90.0, 65.1300, 15.2400, 0.002, Why) Then Fail('check: ' + Why);
    ShowOk('J1', 'check', False, 12);
    If Not CompOk('R26', 'R0201', True, 0.0, 63.1500, 24.0500, 0.002, Why) Then Fail('check: ' + Why);
    ShowOk('R26', 'check', False, 2);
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
    DotOk('J1', 62.1300, 21.5900, 0.001, 'check');
    DotOk('X5', 62.1050, 2.4500, 0.001, 'check');
    BodyOk('X5', 63.7300, 0.8000, 67.9800, 6.8000, 'check');
    BodyOk('R137', 62.0500, 4.4500, 62.3500, 5.0500, 'check');
    BodyOk('R138', 61.6500, 8.7400, 62.2500, 9.0400, 'check');
    BodyOk('C169', 61.2000, 2.0000, 61.5000, 2.6000, 'check');
    BodyOk('J1', 62.5900, 7.6200, 67.6700, 22.8600, 'check');
    BodyOk('R26', 62.8500, 23.9000, 63.4500, 24.2000, 'check');
    VPad('U1', 'N19', 'BTN', 50.9000, 10.4000);
    NetWanted('I2C-SDA', 'check');
    NetWanted('I2C-SCL', 'check');
    NetWanted('LED2', 'check');
    NetWanted('BTN', 'check');
    NetGone('FT-PWREN#', 'check');
    NetGone('UART_FT_DTR#', 'check');
    EdgesOk(68.58, 'check');
    OutlineOk(68.58, 'check');
    FindPolys;
    If Polys.Count <> 2 Then Fail(IntToStr(Polys.Count) + ' polygons on the board, expected 2 (the planes)');
    PolyOk('L2_GND_PLANE', eMidLayer3, 'GND', 0.25, 68.33, 'check');
    PolyOk('L5_VCC3V3_PLANE', eMidLayer4, 'VCC3V3', 0.25, 68.33, 'check');
    TX := OneTextAt(eTopOverlay, 'ZULU A7', 40.3000, 3.7700, 0, 0.002, Why);
    If TX = Nil Then Fail('check: ' + Why);
    TX := OneTextAt(eBottomOverlay, 'REV 2.8', 49.0000, 15.1250, 0, 0.002, Why);
    If TX = Nil Then Fail('check: ' + Why)
    Else
    Begin
        If Not TX.MirrorFlag Then Fail('check: REV 2.8 is not mirrored');
        If TX.UseTTFonts Then Fail('check: REV 2.8 uses a TrueType font');
        If (Abs(CoordToMMs(TX.Size) - 1.0000) > 0.005) Or (Abs(CoordToMMs(TX.Width) - 0.1500) > 0.005) Then Fail('check: REV 2.8 is not 1.00 / 0.15 mm');
        R := TX.BoundingRectangle;
        If (MX(R.Left) < 41.8583) Or (MX(R.Left) > 42.6583) Or (MY(R.Bottom) < 14.9150) Or (MX(R.Right) < 48.9250) Or (MX(R.Right) > 49.2250) Or (MY(R.Top) > 16.3350) Then
            Fail('check: REV 2.8 box ' + BoxStr(TX) + ' is outside the limits Left 41.8583..42.6583, Bottom >= 14.9150 (C123-2 opening), Right 48.9250..49.2250, Top <= 16.3350 (R134-2 opening)');
        Info := Info + 'check REV 2.8: ' + BoxStr(TX) + #13#10;
    End;
    TX := FreeText(eTopOverlay, 'REV 2.7', 0, 0, 0, 0, na, nall);
    If nall <> 0 Then Fail('check: a free Top text REV 2.7 is on the board');
    TX := FreeText(eBottomOverlay, 'REV 2.7', 0, 0, 0, 0, na, nall);
    If nall <> 0 Then Fail('check: a free Bottom text REV 2.7 is on the board');
    AT := TStringList.Create; AV := TStringList.Create; RT := TStringList.Create; RV := TStringList.Create;
    AT.Sorted := True; AV.Sorted := True; RT.Sorted := True; RV.Sorted := True;
    LoadATAll; LoadAVAll; LoadRTAll; LoadRVAll;
    CopperOk;
    TotalsOk(5614, 2026, 'check');
    VS := TStringList.Create; SS := TStringList.Create; VC := TStringList.Create;
    VS.Sorted := True;
    LoadVSAll;
    ViaPass;
    SitesOk;
    ClassOk('2|3|3000|1500', 314);
    ClassOk('3|4|2700|1500', 390);
    ClassOk('4|5|3000|1500', 313);
    ClassOk('5|B|3000|1500', 329);
    ClassOk('T|2|3000|1500', 356);
    ClassOk('T|B|3500|2000', 324);
    If NBad > 0 Then
        ShowMessage('CheckRev5D FAIL: ' + IntToStr(NBad) + ' check(s):' + #13#10 + Bad + #13#10 + Info)
    Else
        ShowMessage('CheckRev5D PASS: 6 parts placed, ' + IntToStr(NPadOk) + ' of 32 pads in place with their nets; dots J1 (62.1300, 21.5900), X5 (62.1050, 2.4500); ' +
            'board 68.58 x 25.40, planes to 68.33; ZULU A7 and REV 2.8; 132 added tracks + 29 added vias present once, 243 + 58 removed absent, ' +
            '52 via sites as planned; 5614 tracks, 2026 vias.' + #13#10 + Info);
End;

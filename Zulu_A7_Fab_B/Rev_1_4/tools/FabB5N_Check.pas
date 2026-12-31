{ FabB5N_Check.pas -- GENERATED 2026-12-16 by tools/route/rev5/apply_ne/emit_ne.py; do not edit by hand.
  READ-ONLY check of the whole north-east step: the eight parts (footprint, side, origin, rotation, hidden texts, one 3D body each at
  its place), their 30 pads (net, 0.001 mm), both pin-1 dots, board edges / outline / planes, 'ZULU A7' and 'REV 2.8', each added key
  exactly once, every removed key absent, the via count at each via site, 5591 tracks + 2007 vias, and the vias by span and size.
  Procedure CheckRev5NE. }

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
    AT.Add('BTN|3|762|520000|107500|521500|107500');
    AT.Add('BTN|3|762|521500|107500|534500|120500');
    AT.Add('BTN|3|762|534500|120500|538500|120500');
    AT.Add('BTN|3|762|538500|120500|546000|128000');
    AT.Add('BTN|T|762|509000|104000|516500|104000');
    AT.Add('BTN|T|762|516500|104000|520000|107500');
    AT.Add('CHAN-CLK|3|762|519500|103000|525000|108500');
    AT.Add('CHAN-CLK|3|762|525000|108500|531000|108500');
    AT.Add('GND|T|2000|621000|206500|621000|209500');
    AT.Add('GND|T|2000|621000|206500|626500|201000');
    AT.Add('GND|T|2000|626500|201000|646500|201000');
    AT.Add('GND|T|3000|660500|188000|672800|188000');
    AT.Add('GND|T|3000|660500|244000|672800|244000');
    AT.Add('I2C-SCL|T|1016|608000|101800|614400|108200');
    AT.Add('I2C-SCL|T|1016|609600|196800|609600|229000');
    AT.Add('I2C-SCL|T|1016|609600|196800|614400|192000');
    AT.Add('I2C-SCL|T|1016|609600|229000|611600|231000');
    AT.Add('I2C-SCL|T|1016|611600|231000|634050|231000');
    AT.Add('I2C-SCL|T|1016|614400|108200|614400|192000');
    AT.Add('I2C-SCL|T|762|509000|109000|514000|109000');
    AT.Add('I2C-SCL|T|762|514000|109000|521500|116500');
    AT.Add('I2C-SCL|T|762|521500|116500|574800|116500');
    AT.Add('I2C-SCL|T|762|574800|116500|583300|108000');
    AT.Add('I2C-SCL|T|762|583300|108000|593800|108000');
    AT.Add('I2C-SCL|T|762|593800|108000|602700|99100');
    AT.Add('I2C-SCL|T|762|602700|99100|605300|99100');
    AT.Add('I2C-SCL|T|762|605300|99100|608000|101800');
    AT.Add('I2C-SDA|T|1016|608000|98400|616800|107200');
    AT.Add('I2C-SDA|T|1016|612000|197800|612000|219000');
    AT.Add('I2C-SDA|T|1016|612000|197800|616800|193000');
    AT.Add('I2C-SDA|T|1016|612000|219000|614000|221000');
    AT.Add('I2C-SDA|T|1016|614000|221000|634050|221000');
    AT.Add('I2C-SDA|T|1016|616800|107200|616800|193000');
    AT.Add('I2C-SDA|T|762|509000|99000|509700|99700');
    AT.Add('I2C-SDA|T|762|509700|99700|537800|99700');
    AT.Add('I2C-SDA|T|762|537800|99700|539000|98500');
    AT.Add('I2C-SDA|T|762|539000|84500|539000|98500');
    AT.Add('I2C-SDA|T|762|539000|84500|540000|83500');
    AT.Add('I2C-SDA|T|762|540000|83500|578000|83500');
    AT.Add('I2C-SDA|T|762|578000|83500|591500|97000');
    AT.Add('I2C-SDA|T|762|591500|97000|606600|97000');
    AT.Add('I2C-SDA|T|762|606600|97000|608000|98400');
    AT.Add('JA10|4|762|520750|77750|541000|98000');
    AT.Add('JA10|4|762|541000|98000|552500|98000');
    AT.Add('JA10|B|762|552500|98000|557500|98000');
    AT.Add('JA1|4|762|624000|167500|624000|221400');
    AT.Add('JA1|4|762|624000|221400|628500|225900');
    AT.Add('JA4|4|762|495500|118000|495500|122000');
    AT.Add('JA4|4|762|495500|118000|498750|114750');
    AT.Add('JA4|4|762|495500|122000|499500|126000');
    AT.Add('JA4|4|762|498750|112500|498750|114750');
    AT.Add('JA4|4|762|498750|112500|503000|108250');
    AT.Add('JA4|4|762|499500|126000|499500|147500');
    AT.Add('JA4|4|762|503000|108250|507000|108250');
    AT.Add('JA4|4|762|507000|108250|512500|102750');
    AT.Add('JA4|B|762|512500|102750|517000|98250');
    AT.Add('JA4|B|762|517000|98250|521500|98250');
    AT.Add('JA4|B|762|521500|98250|526000|93750');
    AT.Add('JA4|B|762|526000|93750|539750|93750');
    AT.Add('JA4|B|762|539750|93750|541500|95500');
    AT.Add('JA7|3|762|513000|104750|518750|110500');
    AT.Add('JA7|3|762|513000|96600|513000|104750');
    AT.Add('JA7|3|762|518750|110500|521000|110500');
    AT.Add('JA7|3|762|521000|110500|536250|125750');
    AT.Add('JA7|3|762|536250|125750|539750|125750');
    AT.Add('JA7|3|762|539750|125750|544750|130750');
    AT.Add('JA7|3|762|544750|130750|547250|130750');
    AT.Add('JA7|3|762|547250|130750|549500|128500');
    AT.Add('JA7|3|762|549500|123500|549500|128500');
    AT.Add('JA7|3|762|549500|123500|551250|121750');
    AT.Add('JA7|3|762|551250|121750|572000|121750');
    AT.Add('JA7|4|762|572000|121750|580250|113500');
    AT.Add('JA7|B|762|580250|113500|583500|110250');
    AT.Add('JA7|B|762|583500|110250|590450|110250');
    AT.Add('JA7|B|762|590450|110250|593500|113300');
    AT.Add('JA7|T|762|509000|94000|511600|96600');
    AT.Add('JA7|T|762|511600|96600|513000|96600');
    AT.Add('JA9|B|762|552000|92000|572000|92000');
    AT.Add('JA9|B|762|572000|92000|575000|95000');
    AT.Add('PMOD-10|4|762|567000|62000|567000|95000');
    AT.Add('PMOD-10|4|762|567000|62000|573000|56000');
    AT.Add('PMOD-10|4|762|573000|56000|619000|56000');
    AT.Add('PMOD-10|4|762|619000|56000|624200|50800');
    AT.Add('PMOD-10|4|762|624200|50800|649300|50800');
    AT.Add('PMOD-10|4|762|649300|50800|651300|52800');
    AT.Add('PMOD-10|4|762|651300|52800|651300|76200');
    AT.Add('PMOD-10|4|762|651300|76200|664000|88900');
    AT.Add('PMOD-10|B|762|563500|98000|564000|98000');
    AT.Add('PMOD-10|B|762|564000|98000|567000|95000');
    AT.Add('PMOD-1|B|762|634500|225900|638600|221800');
    AT.Add('PMOD-1|B|762|638600|165100|638600|190500');
    AT.Add('PMOD-1|B|762|638600|190500|638600|221800');
    AT.Add('PMOD-2|T|762|624750|108750|624750|125850');
    AT.Add('PMOD-2|T|762|624750|125850|638600|139700');
    AT.Add('PMOD-3|4|762|621000|100200|624400|103600');
    AT.Add('PMOD-3|4|762|621000|87250|621000|100200');
    AT.Add('PMOD-3|4|762|624400|103600|627900|103600');
    AT.Add('PMOD-3|4|762|627900|103600|638600|114300');
    AT.Add('PMOD-4|4|762|573000|63500|573000|77750');
    AT.Add('PMOD-4|4|762|573000|63500|577750|58750');
    AT.Add('PMOD-4|4|762|573000|77750|586500|91250');
    AT.Add('PMOD-4|4|762|577750|58750|612750|58750');
    AT.Add('PMOD-4|4|762|583250|104750|584000|104000');
    AT.Add('PMOD-4|4|762|584000|104000|586500|104000');
    AT.Add('PMOD-4|4|762|586500|91250|586500|104000');
    AT.Add('PMOD-4|4|762|612750|58750|638600|84600');
    AT.Add('PMOD-4|4|762|638600|84600|638600|88900');
    AT.Add('PMOD-4|B|762|547500|100800|549500|102800');
    AT.Add('PMOD-4|B|762|547500|95500|547500|100800');
    AT.Add('PMOD-4|B|762|549500|102800|579000|102800');
    AT.Add('PMOD-4|B|762|579000|102800|580200|104000');
    AT.Add('PMOD-4|B|762|580200|104000|582500|104000');
    AT.Add('PMOD-4|B|762|582500|104000|583250|104750');
    AT.Add('PMOD-7|B|762|619000|141000|619000|150400');
    AT.Add('PMOD-7|B|762|619000|150400|622000|153400');
    AT.Add('PMOD-7|B|762|622000|153400|652300|153400');
    AT.Add('PMOD-7|B|762|652300|153400|664000|165100');
    AT.Add('PMOD-8|B|762|621300|148100|624600|151400');
    AT.Add('PMOD-8|B|762|624600|151400|652300|151400');
    AT.Add('PMOD-8|B|762|652300|151400|664000|139700');
End;

Procedure LoadAT2;
Begin
    AT.Add('PMOD-9|B|762|624000|123000|628000|127000');
    AT.Add('PMOD-9|B|762|628000|127000|651300|127000');
    AT.Add('PMOD-9|B|762|651300|127000|664000|114300');
    AT.Add('VCC3V3|B|2000|614000|170100|620200|170100');
    AT.Add('VCC3V3|T|2000|615200|215000|625000|215000');
    AT.Add('VCC3V3|T|2000|619500|237000|619500|243000');
    AT.Add('VCC3V3|T|2000|625000|215000|629000|211000');
    AT.Add('VCC3V3|T|2000|629000|211000|646500|211000');
End;

Procedure LoadATAll;
Begin
    LoadAT1;
    LoadAT2;
End;

Procedure LoadAV1;
Begin
    AV.Add('BTN|520000|107500|1500|3000|2|3');
    AV.Add('BTN|520000|107500|1500|3000|T|2');
    AV.Add('GND|576250|110500|2000|3500|T|B');
    AV.Add('GND|646500|201000|2000|3500|T|B');
    AV.Add('GND|660500|188000|2000|3500|T|B');
    AV.Add('GND|660500|244000|2000|3500|T|B');
    AV.Add('JA10|552500|98000|1500|3000|4|5');
    AV.Add('JA10|552500|98000|1500|3000|5|B');
    AV.Add('JA1|628500|225900|1500|3000|4|5');
    AV.Add('JA1|628500|225900|1500|3000|5|B');
    AV.Add('JA4|512500|102750|1500|3000|4|5');
    AV.Add('JA4|512500|102750|1500|3000|5|B');
    AV.Add('JA7|513000|96600|1500|3000|2|3');
    AV.Add('JA7|513000|96600|1500|3000|T|2');
    AV.Add('JA7|572000|121750|1500|2700|3|4');
    AV.Add('JA7|580250|113500|1500|3000|4|5');
    AV.Add('JA7|580250|113500|1500|3000|5|B');
    AV.Add('PMOD-10|567000|95000|1500|3000|4|5');
    AV.Add('PMOD-10|567000|95000|1500|3000|5|B');
    AV.Add('PMOD-4|583250|104750|2000|3500|T|B');
    AV.Add('VCC3V3|619500|243000|2000|3500|T|B');
    AV.Add('VCC3V3|620200|170100|2000|3500|T|B');
    AV.Add('VCC3V3|646500|211000|2000|3500|T|B');
End;

Procedure LoadAVAll;
Begin
    LoadAV1;
End;

Procedure LoadRT1;
Begin
    RT.Add('BTN|3|762|514200|107200|515300|108300');
    RT.Add('BTN|3|762|515300|108300|520900|108300');
    RT.Add('BTN|3|762|520900|108300|527500|114900');
    RT.Add('BTN|3|762|527500|114900|527500|116015');
    RT.Add('BTN|3|762|527500|116015|533835|122350');
    RT.Add('BTN|3|762|533835|122350|540350|122350');
    RT.Add('BTN|3|762|540350|122350|546000|128000');
    RT.Add('BTN|T|762|509000|104000|512200|107200');
    RT.Add('BTN|T|762|512200|107200|514200|107200');
    RT.Add('CHAN-CLK|3|762|519500|103000|525500|103000');
    RT.Add('CHAN-CLK|3|762|525500|103000|531000|108500');
    RT.Add('GND|T|2000|613500|20000|617500|16000');
    RT.Add('GND|T|2000|617500|16000|624000|16000');
    RT.Add('GND|T|2000|624000|16000|631000|23000');
    RT.Add('GND|T|2000|631000|23000|634050|23000');
    RT.Add('GND|T|3000|660500|10000|672800|10000');
    RT.Add('GND|T|3000|660500|66000|672800|66000');
    RT.Add('I2C-SCL|3|762|520000|111500|526000|117500');
    RT.Add('I2C-SCL|3|762|526000|117500|526530|117500');
    RT.Add('I2C-SCL|3|762|526530|117500|533230|124200');
    RT.Add('I2C-SCL|3|762|533230|124200|538200|124200');
    RT.Add('I2C-SCL|3|762|538200|124200|547000|133000');
    RT.Add('I2C-SCL|3|762|547000|133000|557000|133000');
    RT.Add('I2C-SCL|3|762|601000|116250|610500|106750');
    RT.Add('I2C-SCL|3|762|610500|95500|610500|106750');
    RT.Add('I2C-SCL|T|762|509000|108999|510501|110500');
    RT.Add('I2C-SCL|T|762|510501|110500|519000|110500');
    RT.Add('I2C-SCL|T|762|519000|110500|520000|111500');
    RT.Add('I2C-SCL|T|762|557000|133000|585000|133000');
    RT.Add('I2C-SCL|T|762|585000|133000|594000|124000');
    RT.Add('I2C-SCL|T|762|594000|123250|594000|124000');
    RT.Add('I2C-SCL|T|762|594000|123250|601000|116250');
    RT.Add('I2C-SCL|T|762|610500|95500|616500|89500');
    RT.Add('I2C-SCL|T|762|616500|88900|616500|89500');
    RT.Add('I2C-SCL|T|762|616500|88900|634050|71350');
    RT.Add('I2C-SCL|T|762|634050|53000|634050|71350');
    RT.Add('I2C-SDA|3|762|512400|100600|517900|106100');
    RT.Add('I2C-SDA|3|762|512400|98600|512400|100600');
    RT.Add('I2C-SDA|3|762|517900|106100|521200|106100');
    RT.Add('I2C-SDA|3|762|521200|106100|529500|114400');
    RT.Add('I2C-SDA|3|762|529500|114400|529500|115560');
    RT.Add('I2C-SDA|3|762|529500|115560|534490|120550');
    RT.Add('I2C-SDA|3|762|534490|120550|566050|120550');
    RT.Add('I2C-SDA|3|762|566050|120550|570500|125000');
    RT.Add('I2C-SDA|3|762|570500|125000|570500|125750');
    RT.Add('I2C-SDA|4|762|570500|125750|570500|129750');
    RT.Add('I2C-SDA|4|762|570500|129750|572250|131500');
    RT.Add('I2C-SDA|4|762|572250|131500|575500|131500');
    RT.Add('I2C-SDA|4|762|575500|131500|581250|125750');
    RT.Add('I2C-SDA|4|762|580750|107250|580750|111000');
    RT.Add('I2C-SDA|4|762|580750|107250|583250|104750');
    RT.Add('I2C-SDA|4|762|580750|111000|581250|111500');
    RT.Add('I2C-SDA|4|762|581250|111500|581250|125750');
    RT.Add('I2C-SDA|T|762|509000|98999|512001|98999');
    RT.Add('I2C-SDA|T|762|512001|98999|512400|98600');
    RT.Add('I2C-SDA|T|762|583250|104750|594500|104750');
    RT.Add('I2C-SDA|T|762|594500|104750|622000|77250');
    RT.Add('I2C-SDA|T|762|622000|50500|622000|77250');
    RT.Add('I2C-SDA|T|762|622000|50500|629500|43000');
    RT.Add('I2C-SDA|T|762|629500|43000|634050|43000');
    RT.Add('JA10|4|762|520750|77750|546000|103000');
    RT.Add('JA10|4|762|546000|103000|552000|103000');
    RT.Add('JA10|4|762|572000|106000|573000|112000');
    RT.Add('JA10|4|762|573000|112000|577000|120000');
    RT.Add('JA10|B|762|552000|103000|569000|103000');
    RT.Add('JA10|B|762|569000|103000|572000|106000');
    RT.Add('JA10|B|762|577000|120000|579000|121000');
    RT.Add('JA10|B|762|579000|121000|593499|135499');
    RT.Add('JA10|B|762|593499|135499|593499|141700');
    RT.Add('JA1|4|762|624000|167500|624000|236000');
    RT.Add('JA1|B|762|624000|236000|628500|240500');
    RT.Add('JA4|3|762|500500|137000|501500|136000');
    RT.Add('JA4|3|762|501500|131500|501500|136000');
    RT.Add('JA4|4|762|499500|147500|500500|146500');
    RT.Add('JA4|4|762|500500|137000|500500|146500');
    RT.Add('JA4|B|762|614000|98500|624500|98500');
    RT.Add('JA4|T|762|501500|123000|501500|131500');
    RT.Add('JA4|T|762|501500|123000|503000|121500');
    RT.Add('JA4|T|762|503000|121500|505000|121500');
    RT.Add('JA4|T|762|505000|121500|506500|120000');
    RT.Add('JA4|T|762|506500|118000|506500|120000');
    RT.Add('JA4|T|762|506500|118000|508000|116500');
    RT.Add('JA4|T|762|508000|116500|512000|116500');
    RT.Add('JA4|T|762|512000|116500|512500|117000');
    RT.Add('JA4|T|762|512500|117000|513500|117000');
    RT.Add('JA4|T|762|513500|117000|514000|117500');
    RT.Add('JA4|T|762|514000|117500|515000|117500');
    RT.Add('JA4|T|762|515000|117500|517500|115000');
    RT.Add('JA4|T|762|517500|115000|520500|115000');
    RT.Add('JA4|T|762|520500|115000|522000|116500');
    RT.Add('JA4|T|762|522000|116500|575000|116500');
    RT.Add('JA4|T|762|575000|116500|583500|108000');
    RT.Add('JA4|T|762|583500|108000|594000|108000');
    RT.Add('JA4|T|762|594000|108000|603500|98500');
    RT.Add('JA4|T|762|603500|98500|617000|98500');
    RT.Add('JA4|T|762|617000|98500|624500|98500');
    RT.Add('JA7|4|762|582500|92000|594000|107500');
    RT.Add('JA7|B|762|593499|113300|594000|107500');
    RT.Add('JA7|T|762|509000|94000|522250|99500');
    RT.Add('JA7|T|762|522250|99500|538000|99500');
    RT.Add('JA7|T|762|538000|99500|539000|98500');
    RT.Add('JA7|T|762|539000|84500|539000|98500');
    RT.Add('JA7|T|762|539000|84500|540000|83500');
    RT.Add('JA7|T|762|540000|83500|574000|83500');
    RT.Add('JA7|T|762|574000|83500|582500|92000');
    RT.Add('JA9|B|762|552000|92000|575000|95000');
    RT.Add('PMOD-10|B|762|587500|141700|591800|146000');
    RT.Add('PMOD-10|B|762|591800|146000|596000|146000');
    RT.Add('PMOD-10|T|762|596000|141050|596000|146000');
    RT.Add('PMOD-10|T|762|596000|141050|599250|137800');
    RT.Add('PMOD-10|T|762|599250|137800|601700|137800');
    RT.Add('PMOD-10|T|762|601700|137800|607500|132000');
    RT.Add('PMOD-10|T|762|607500|121000|607500|132000');
    RT.Add('PMOD-10|T|762|607500|121000|626900|101600');
    RT.Add('PMOD-10|T|762|626900|101600|647300|101600');
    RT.Add('PMOD-10|T|762|647300|101600|651300|105600');
    RT.Add('PMOD-10|T|762|651300|105600|651300|127000');
    RT.Add('PMOD-10|T|762|651300|127000|664000|139700');
    RT.Add('PMOD-1|B|762|634500|240500|638600|236400');
    RT.Add('PMOD-1|B|762|638600|215900|638600|236400');
End;

Procedure LoadRT2;
Begin
    RT.Add('PMOD-2|T|762|624750|108750|624750|176650');
    RT.Add('PMOD-2|T|762|624750|176650|638600|190500');
    RT.Add('PMOD-3|4|762|621000|147500|638600|165100');
    RT.Add('PMOD-3|4|762|621000|87250|621000|147500');
    RT.Add('PMOD-4|B|762|608001|103600|627900|103600');
    RT.Add('PMOD-4|B|762|608001|98500|608001|103600');
    RT.Add('PMOD-4|B|762|627900|103600|629900|101600');
    RT.Add('PMOD-4|B|762|629900|101600|647300|101600');
    RT.Add('PMOD-4|B|762|638600|139700|651300|127000');
    RT.Add('PMOD-4|B|762|647300|101600|651300|105600');
    RT.Add('PMOD-4|B|762|651300|105600|651300|127000');
    RT.Add('PMOD-7|B|762|619000|141000|619000|154000');
    RT.Add('PMOD-7|B|762|619000|154000|624500|159500');
    RT.Add('PMOD-7|B|762|624500|159500|624500|201200');
    RT.Add('PMOD-7|B|762|624500|201200|626500|203200');
    RT.Add('PMOD-7|B|762|626500|203200|651300|203200');
    RT.Add('PMOD-7|B|762|651300|203200|664000|215900');
    RT.Add('PMOD-8|B|762|621300|148100|626700|153500');
    RT.Add('PMOD-8|B|762|626700|153500|626700|175800');
    RT.Add('PMOD-8|B|762|626700|175800|628700|177800');
    RT.Add('PMOD-8|B|762|628700|177800|651300|177800');
    RT.Add('PMOD-8|B|762|651300|177800|664000|190500');
    RT.Add('PMOD-9|B|762|624000|123000|626500|125500');
    RT.Add('PMOD-9|B|762|626500|125500|626500|150000');
    RT.Add('PMOD-9|B|762|626500|150000|628900|152400');
    RT.Add('PMOD-9|B|762|628900|152400|651300|152400');
    RT.Add('PMOD-9|B|762|651300|152400|664000|165100');
    RT.Add('VCC3V3|B|2000|613999|170100|618200|170000');
    RT.Add('VCC3V3|T|2000|613500|26000|616500|29000');
    RT.Add('VCC3V3|T|2000|616500|29000|622000|29000');
    RT.Add('VCC3V3|T|2000|622000|29000|622000|44500');
    RT.Add('VCC3V3|T|2000|622500|88900|638600|88900');
    RT.Add('VCC3V3|T|3000|622000|33000|634050|33000');
End;

Procedure LoadRTAll;
Begin
    LoadRT1;
    LoadRT2;
End;

Procedure LoadRV1;
Begin
    RV.Add('BTN|514200|107200|1500|3000|2|3');
    RV.Add('BTN|514200|107200|1500|3000|T|2');
    RV.Add('GND|576500|110500|2000|3500|T|B');
    RV.Add('GND|622000|16000|2000|3500|T|B');
    RV.Add('GND|660500|10000|2000|3500|T|B');
    RV.Add('GND|660500|66000|2000|3500|T|B');
    RV.Add('I2C-SCL|520000|111500|1500|3000|2|3');
    RV.Add('I2C-SCL|520000|111500|1500|3000|T|2');
    RV.Add('I2C-SCL|557000|133000|1500|3000|2|3');
    RV.Add('I2C-SCL|557000|133000|1500|3000|T|2');
    RV.Add('I2C-SCL|601000|116250|1500|3000|2|3');
    RV.Add('I2C-SCL|601000|116250|1500|3000|T|2');
    RV.Add('I2C-SCL|610500|95500|1500|3000|2|3');
    RV.Add('I2C-SCL|610500|95500|1500|3000|T|2');
    RV.Add('I2C-SDA|512400|98600|1500|3000|2|3');
    RV.Add('I2C-SDA|512400|98600|1500|3000|T|2');
    RV.Add('I2C-SDA|570500|125750|1500|2700|3|4');
    RV.Add('I2C-SDA|583250|104750|2000|3500|T|B');
    RV.Add('JA10|552000|103000|1500|3000|4|5');
    RV.Add('JA10|552000|103000|1500|3000|5|B');
    RV.Add('JA10|572000|106000|1500|3000|4|5');
    RV.Add('JA10|572000|106000|1500|3000|5|B');
    RV.Add('JA10|577000|120000|1500|3000|4|5');
    RV.Add('JA10|577000|120000|1500|3000|5|B');
    RV.Add('JA1|624000|236000|1500|3000|4|5');
    RV.Add('JA1|624000|236000|1500|3000|5|B');
    RV.Add('JA4|500500|137000|1500|2700|3|4');
    RV.Add('JA4|501500|131500|1500|3000|2|3');
    RV.Add('JA4|501500|131500|1500|3000|T|2');
    RV.Add('JA4|624500|98500|2000|3500|T|B');
    RV.Add('JA7|582500|92000|1500|2700|3|4');
    RV.Add('JA7|582500|92000|1500|3000|2|3');
    RV.Add('JA7|582500|92000|1500|3000|T|2');
    RV.Add('JA7|594000|107500|1500|3000|4|5');
    RV.Add('JA7|594000|107500|1500|3000|5|B');
    RV.Add('PMOD-10|596000|146000|1500|2700|3|4');
    RV.Add('PMOD-10|596000|146000|1500|3000|2|3');
    RV.Add('PMOD-10|596000|146000|1500|3000|4|5');
    RV.Add('PMOD-10|596000|146000|1500|3000|5|B');
    RV.Add('PMOD-10|596000|146000|1500|3000|T|2');
    RV.Add('VCC3V3|618200|170000|2000|3500|T|B');
    RV.Add('VCC3V3|622000|29000|2000|3500|T|B');
End;

Procedure LoadRVAll;
Begin
    LoadRV1;
End;

Procedure LoadVS1;
Begin
    VS.Add('500500|137000');
    VS.Add('501500|131500');
    VS.Add('512400|98600');
    VS.Add('512500|102750');
    VS.Add('513000|96600');
    VS.Add('514200|107200');
    VS.Add('520000|107500');
    VS.Add('520000|111500');
    VS.Add('552000|103000');
    VS.Add('552500|98000');
    VS.Add('557000|133000');
    VS.Add('567000|95000');
    VS.Add('570500|125750');
    VS.Add('572000|106000');
    VS.Add('572000|121750');
    VS.Add('576250|110500');
    VS.Add('576500|110500');
    VS.Add('577000|120000');
    VS.Add('580250|113500');
    VS.Add('582500|92000');
    VS.Add('583250|104750');
    VS.Add('594000|107500');
    VS.Add('596000|146000');
    VS.Add('601000|116250');
    VS.Add('610500|95500');
    VS.Add('618200|170000');
    VS.Add('619500|243000');
    VS.Add('620200|170100');
    VS.Add('622000|16000');
    VS.Add('622000|29000');
    VS.Add('624000|236000');
    VS.Add('624500|98500');
    VS.Add('628500|225900');
    VS.Add('646500|201000');
    VS.Add('646500|211000');
    VS.Add('660500|10000');
    VS.Add('660500|188000');
    VS.Add('660500|244000');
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
    SiteOk('500500|137000', 0);
    SiteOk('501500|131500', 0);
    SiteOk('512400|98600', 0);
    SiteOk('512500|102750', 2);
    SiteOk('513000|96600', 2);
    SiteOk('514200|107200', 0);
    SiteOk('520000|107500', 2);
    SiteOk('520000|111500', 0);
    SiteOk('552000|103000', 0);
    SiteOk('552500|98000', 2);
    SiteOk('557000|133000', 0);
    SiteOk('567000|95000', 2);
    SiteOk('570500|125750', 0);
    SiteOk('572000|106000', 0);
    SiteOk('572000|121750', 1);
    SiteOk('576250|110500', 1);
    SiteOk('576500|110500', 0);
    SiteOk('577000|120000', 0);
    SiteOk('580250|113500', 2);
    SiteOk('582500|92000', 0);
    SiteOk('583250|104750', 1);
    SiteOk('594000|107500', 0);
    SiteOk('596000|146000', 0);
    SiteOk('601000|116250', 0);
    SiteOk('610500|95500', 0);
    SiteOk('618200|170000', 0);
    SiteOk('619500|243000', 1);
    SiteOk('620200|170100', 1);
    SiteOk('622000|16000', 0);
    SiteOk('622000|29000', 0);
    SiteOk('624000|236000', 0);
    SiteOk('624500|98500', 0);
    SiteOk('628500|225900', 2);
    SiteOk('646500|201000', 1);
    SiteOk('646500|211000', 1);
    SiteOk('660500|10000', 0);
    SiteOk('660500|188000', 1);
    SiteOk('660500|244000', 1);
    SiteOk('660500|66000', 0);
End;

Procedure CheckRev5NE;
Var
    Why : String;
    TX  : IPCB_Text;
    R   : TCoordRect;
    na, nall : Integer;
Begin
    Brd := GuardBoard('CheckRev5NE');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    NPadOk := 0;
    Info := '';
    Polys := TInterfaceList.Create;
    If Not CompOk('X5', 'JST-SM04B-SRSS-TB', False, 90.0, 65.8000, 21.6000, 0.002, Why) Then Fail('check: ' + Why);
    ShowOk('X5', 'check', False, 6);
    If Not CompOk('R137', 'R0201', False, 90.0, 61.5200, 21.8000, 0.002, Why) Then Fail('check: ' + Why);
    ShowOk('R137', 'check', False, 2);
    If Not CompOk('R138', 'R0201', False, 90.0, 61.9500, 23.4000, 0.002, Why) Then Fail('check: ' + Why);
    ShowOk('R138', 'check', False, 2);
    If Not CompOk('C169', 'C0201', False, 90.0, 62.1000, 21.2500, 0.002, Why) Then Fail('check: ' + Why);
    ShowOk('C169', 'check', False, 2);
    If Not CompOk('J1', '2X06', False, 90.0, 65.1300, 10.1600, 0.002, Why) Then Fail('check: ' + Why);
    ShowOk('J1', 'check', False, 12);
    If Not CompOk('R26', 'R0201', True, 0.0, 63.1500, 22.5900, 0.002, Why) Then Fail('check: ' + Why);
    ShowOk('R26', 'check', False, 2);
    If Not CompOk('R29', 'R0201', True, 0.0, 54.4500, 9.5500, 0.002, Why) Then Fail('check: ' + Why);
    ShowOk('R29', 'check', False, 2);
    If Not CompOk('R33', 'R0201', True, 180.0, 56.0500, 9.8000, 0.002, Why) Then Fail('check: ' + Why);
    ShowOk('R33', 'check', False, 2);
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
    DotOk('X5', 62.1050, 20.2500, 0.001, 'check');
    DotOk('J1', 62.1300, 16.5100, 0.001, 'check');
    BodyOk('X5', 63.7300, 18.6000, 67.9800, 24.6000, 'check');
    BodyOk('R137', 61.3700, 21.5000, 61.6700, 22.1000, 'check');
    BodyOk('R138', 61.8000, 23.1000, 62.1000, 23.7000, 'check');
    BodyOk('C169', 61.9500, 20.9500, 62.2500, 21.5500, 'check');
    BodyOk('J1', 62.5900, 2.5400, 67.6700, 17.7800, 'check');
    BodyOk('R26', 62.8500, 22.4400, 63.4500, 22.7400, 'check');
    BodyOk('R29', 54.1500, 9.4000, 54.7500, 9.7000, 'check');
    BodyOk('R33', 55.7500, 9.6500, 56.3500, 9.9500, 'check');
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
    TotalsOk(5591, 2007, 'check');
    VS := TStringList.Create; SS := TStringList.Create; VC := TStringList.Create;
    VS.Sorted := True;
    LoadVSAll;
    ViaPass;
    SitesOk;
    ClassOk('2|3|3000|1500', 307);
    ClassOk('3|4|2700|1500', 387);
    ClassOk('4|5|3000|1500', 312);
    ClassOk('5|B|3000|1500', 328);
    ClassOk('T|2|3000|1500', 349);
    ClassOk('T|B|3500|2000', 324);
    If NBad > 0 Then
        ShowMessage('CheckRev5NE FAIL: ' + IntToStr(NBad) + ' check(s):' + #13#10 + Bad + #13#10 + Info)
    Else
        ShowMessage('CheckRev5NE PASS: 8 parts placed, ' + IntToStr(NPadOk) + ' of 30 pads in place with their nets; dots and 3D bodies in place; ' +
            'board 68.58 x 25.40, planes to 68.33; ZULU A7 and REV 2.8; 39 via sites as planned.' + #13#10 + Info);
End;

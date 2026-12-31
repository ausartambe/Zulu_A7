{ FabB4_J1Check.pas -- GENERATED 2026-12-11 by tools/route/rev4/j1/final/emit_j1_scripts.py; do not edit by hand.
  READ-ONLY probe of the Fab B Rev 4 J1 step (changes nothing): the JTAG step's seven movers still at their places; J1,
  R26, R29, R32, R90, R93 placed (footprint, side, origin, rotation), designators and comments hidden, all 22 pads within
  0.001 mm with their nets; J1's pin-1 dot at (62.1300, 19.0500); Mechanical 1 = the four edges of the 68.58 x 25.40 rectangle; the board
  outline's vertices on x 0 / 68.58 and its box 0,0..68.58,25.40; the two plane polygons with two vertices on x 68.33 and the
  rest on 0.25; exactly one free Top 'ZULU A7' at (40.3000, 3.7700) (1.3 / 0.18) inside the legality limits and no 'ZULU A7 2.2'; exactly one free
  Bottom 'REV 2.7' at (49.0000, 15.1250), mirrored, 1 / 0.15, inside the limits; copper: each of the 70 added tracks and 8 added vias of
  final_plan.json exactly once (emit_delta TrackKey / ViaKey), none of the 78 removed tracks / 23 removed vias left, and
  the 19 via sites they touch hold the result model's via counts.  Run after FabB4_J1Conn (before saving) and again
  after save / close / mark_microvias / reopen.  Procedure CheckRev4J1. }

Var
    Brd    : IPCB_Board;
    Bad    : String;
    NBad   : Integer;
    NPadOk : Integer;
    Info   : String;
    AT, AV, RT, RV : TStringList;
    Kill   : TInterfaceList;
    Polys  : TInterfaceList;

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

{ vias at (X, Y) within 0.001 mm: AnyKind = every via there; else only net Net, LowLayer Lo, HighLayer Hi, size S, hole H }
Function ViaCount(Net : String; X, Y : Double; Lo, Hi : TLayer; S, H : Double; AnyKind : Boolean) : Integer;
Var
    It : IPCB_BoardIterator;
    O  : IPCB_Via;
    nm : String;
    ok : Boolean;
Begin
    Result := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eViaObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    O := It.FirstPCBObject;
    While O <> Nil Do
    Begin
        If (Abs(MX(O.X) - X) <= 0.001) And (Abs(MY(O.Y) - Y) <= 0.001) Then
        Begin
            nm := '';
            If O.Net <> Nil Then nm := O.Net.Name;
            ok := AnyKind;
            If Not ok Then
            Begin
                If (nm = Net) And (O.LowLayer = Lo) And (O.HighLayer = Hi) Then
                    If (Abs(CoordToMMs(O.Size) - S) <= 0.001) And (Abs(CoordToMMs(O.HoleSize) - H) <= 0.001) Then ok := True;
            End;
            If ok Then Result := Result + 1;
        End;
        O := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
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

Procedure LoadAT1;
Begin
    AT.Add('TDI|B|762|614000|28100|614000|33600');
    AT.Add('TDI|B|762|614000|33600|617600|37200');
    AT.Add('TDI|3|762|617600|37200|619500|39100');
    AT.Add('TDI|3|762|619500|39100|619500|162500');
    AT.Add('TDI|3|762|608000|174000|619500|162500');
    AT.Add('TDO|3|762|553500|26000|606000|26000');
    AT.Add('TDO|3|762|606000|26000|613500|33500');
    AT.Add('TDO|3|762|613500|33500|613500|110500');
    AT.Add('TDO|3|762|613500|110500|617000|114000');
    AT.Add('UART_FT_CTS#|B|762|611000|173500|622500|173500');
    AT.Add('UART_FT_CTS#|B|762|622500|173500|622500|217400');
    AT.Add('UART_FT_CTS#|B|762|614000|225900|622500|217400');
    AT.Add('PMOD-1|B|762|634500|225900|638600|221800');
    AT.Add('PMOD-1|B|762|638600|190500|638600|221800');
    AT.Add('PMOD-8|B|762|608000|113300|611200|110100');
    AT.Add('PMOD-8|B|762|611200|110100|617500|110100');
    AT.Add('PMOD-8|B|762|617500|110100|621300|113900');
    AT.Add('PMOD-8|B|762|621300|113900|621300|148100');
    AT.Add('PMOD-8|B|762|621300|148100|625600|152400');
    AT.Add('PMOD-8|B|762|625600|152400|651300|152400');
    AT.Add('PMOD-8|B|762|651300|152400|664000|165100');
    AT.Add('PMOD-7|B|762|587500|113300|587500|114000');
    AT.Add('PMOD-7|B|762|587500|114000|598250|124750');
    AT.Add('PMOD-7|B|762|598250|124750|601000|124750');
    AT.Add('PMOD-7|B|762|601000|124750|614750|138500');
    AT.Add('PMOD-7|B|762|614750|138500|616500|138500');
    AT.Add('PMOD-7|B|762|616500|138500|619000|141000');
    AT.Add('PMOD-7|B|762|619000|141000|619000|154000');
    AT.Add('PMOD-7|B|762|619000|154000|626000|161000');
    AT.Add('PMOD-7|B|762|626000|161000|626000|176000');
    AT.Add('PMOD-7|B|762|626000|176000|627800|177800');
    AT.Add('PMOD-7|B|762|627800|177800|651300|177800');
    AT.Add('PMOD-7|B|762|651300|177800|664000|190500');
    AT.Add('JA9|B|762|575000|95000|584000|95000');
    AT.Add('JA9|B|762|584000|95000|587500|98500');
    AT.Add('JA4|T|762|617000|98500|624500|98500');
    AT.Add('JA4|B|762|614000|98500|624500|98500');
    AT.Add('PMOD-4|B|762|608001|98500|608001|103600');
    AT.Add('PMOD-4|B|762|608001|103600|627900|103600');
    AT.Add('PMOD-4|B|762|627900|103600|638600|114300');
    AT.Add('PMOD-9|B|762|593500|98500|603000|108000');
    AT.Add('PMOD-9|B|762|603000|108000|619000|108000');
    AT.Add('PMOD-9|B|762|619000|108000|624000|113000');
    AT.Add('PMOD-9|B|762|624000|113000|624000|123000');
    AT.Add('PMOD-9|B|762|624000|123000|628000|127000');
    AT.Add('PMOD-9|B|762|628000|127000|651300|127000');
    AT.Add('PMOD-9|B|762|651300|127000|664000|139700');
    AT.Add('PMOD-10|T|762|596000|141050|596000|146000');
    AT.Add('PMOD-10|T|762|596000|141050|599250|137800');
    AT.Add('PMOD-10|T|762|599250|137800|601700|137800');
    AT.Add('PMOD-10|T|762|601700|137800|607500|132000');
    AT.Add('PMOD-10|T|762|607500|121000|607500|132000');
    AT.Add('PMOD-10|T|762|607500|121000|626900|101600');
    AT.Add('PMOD-10|T|762|626900|101600|651300|101600');
    AT.Add('PMOD-10|T|762|651300|101600|664000|114300');
    AT.Add('JA1|4|762|613500|62000|617500|66000');
    AT.Add('JA1|4|762|617500|66000|617500|161000');
    AT.Add('JA1|4|762|617500|161000|624000|167500');
    AT.Add('JA1|4|762|624000|167500|624000|221400');
    AT.Add('JA1|4|762|624000|221400|628500|225900');
End;

Procedure LoadAT2;
Begin
    AT.Add('PMOD-3|B|762|614000|84900|616350|87250');
    AT.Add('PMOD-3|B|762|616350|87250|621000|87250');
    AT.Add('PMOD-3|4|762|621000|87250|621000|122100');
    AT.Add('PMOD-3|4|762|621000|122100|638600|139700');
    AT.Add('PMOD-2|B|762|593499|84900|593499|92000');
    AT.Add('PMOD-2|B|762|593499|92000|607250|105750');
    AT.Add('PMOD-2|B|762|607250|105750|621750|105750');
    AT.Add('PMOD-2|B|762|621750|105750|624750|108750');
    AT.Add('PMOD-2|T|762|624750|108750|624750|151250');
    AT.Add('PMOD-2|T|762|624750|151250|638600|165100');
End;

Procedure LoadATAll;
Begin
    LoadAT1;
    LoadAT2;
End;

Procedure LoadAV1;
Begin
    AV.Add('VCC3V3|608001|28100|1500|3000|5|B');
    AV.Add('VCC3V3|608001|225900|1500|3000|5|B');
    AV.Add('JA1|628500|225900|1500|3000|4|5');
    AV.Add('JA1|628500|225900|1500|3000|5|B');
    AV.Add('JA4|624500|98500|2000|3500|T|B');
    AV.Add('PMOD-3|621000|87250|1500|3000|5|B');
    AV.Add('PMOD-3|621000|87250|1500|3000|4|5');
    AV.Add('PMOD-2|624750|108750|2000|3500|T|B');
End;

Procedure LoadAVAll;
Begin
    LoadAV1;
End;

Procedure LoadRT1;
Begin
    RT.Add('PMOD-9|B|762|664000|127000|676700|139700');
    RT.Add('PMOD-9|B|762|642500|127000|664000|127000');
    RT.Add('PMOD-9|B|762|635500|120000|642500|127000');
    RT.Add('PMOD-9|B|762|628501|120000|635500|120000');
    RT.Add('PMOD-9|B|762|628501|113300|628501|120000');
    RT.Add('PMOD-4|B|762|639000|114300|651300|114300');
    RT.Add('PMOD-4|B|762|639000|89400|639000|114300');
    RT.Add('PMOD-4|B|762|634500|84900|639000|89400');
    RT.Add('PMOD-3|B|762|623000|96000|631000|97000');
    RT.Add('PMOD-3|B|762|619500|90400|623000|96000');
    RT.Add('PMOD-3|B|762|613999|84900|619500|90400');
    RT.Add('PMOD-1|B|762|634500|56500|638500|52500');
    RT.Add('PMOD-8|B|762|611300|110000|623000|110000');
    RT.Add('PMOD-8|B|762|608000|113300|611300|110000');
    RT.Add('PMOD-7|B|762|583000|105000|587500|113300');
    RT.Add('PMOD-2|B|762|593499|84900|604000|85000');
    RT.Add('PMOD-2|T|762|604000|85000|624000|83000');
    RT.Add('PMOD-10|T|762|664000|101600|676700|114300');
    RT.Add('PMOD-10|T|762|635400|101600|664000|101600');
    RT.Add('PMOD-10|T|762|631000|106000|635400|101600');
    RT.Add('PMOD-10|T|762|631000|106000|631000|144000');
    RT.Add('PMOD-10|T|762|629000|146000|631000|144000');
    RT.Add('PMOD-10|T|762|596000|146000|629000|146000');
    RT.Add('PMOD-7|T|762|617000|91000|620000|90000');
    RT.Add('PMOD-7|T|762|583000|105000|617000|91000');
    RT.Add('PMOD-8|3|762|664000|152400|676700|165100');
    RT.Add('PMOD-8|3|762|640950|152400|664000|152400');
    RT.Add('PMOD-8|3|762|637550|149000|640950|152400');
    RT.Add('PMOD-8|3|762|637550|115550|637550|149000');
    RT.Add('PMOD-8|3|762|632000|110000|637550|115550');
    RT.Add('PMOD-8|3|762|623000|110000|632000|110000');
    RT.Add('PMOD-7|3|762|664000|177800|676700|190500');
    RT.Add('PMOD-7|3|762|636800|177800|664000|177800');
    RT.Add('PMOD-7|3|762|631000|172000|636800|177800');
    RT.Add('PMOD-7|3|762|631000|159000|631000|172000');
    RT.Add('PMOD-7|3|762|631000|159000|631600|156000');
    RT.Add('PMOD-7|3|762|631600|145000|631600|156000');
    RT.Add('PMOD-7|3|762|625500|138900|631600|145000');
    RT.Add('PMOD-7|3|762|619600|133000|625500|138900');
    RT.Add('PMOD-7|3|762|619600|93000|619600|133000');
    RT.Add('PMOD-7|3|762|619600|93000|620000|90000');
    RT.Add('PMOD-3|3|762|644100|139700|651300|139700');
    RT.Add('PMOD-3|3|762|639400|135000|644100|139700');
    RT.Add('PMOD-3|3|762|639400|105400|639400|135000');
    RT.Add('PMOD-3|3|762|631000|97000|639400|105400');
    RT.Add('PMOD-2|4|762|647100|165100|651300|165100');
    RT.Add('PMOD-2|4|762|636000|154000|647100|165100');
    RT.Add('PMOD-2|4|762|631000|149000|636000|154000');
    RT.Add('PMOD-2|4|762|631000|118000|631000|149000');
    RT.Add('PMOD-2|4|762|629500|116500|631000|118000');
    RT.Add('PMOD-2|4|762|624000|116500|629500|116500');
    RT.Add('PMOD-2|4|762|619600|112100|624000|116500');
    RT.Add('PMOD-2|4|762|619600|87400|619600|112100');
    RT.Add('PMOD-2|4|762|619600|87400|624000|83000');
    RT.Add('PMOD-1|4|762|651300|190500|664000|177800');
    RT.Add('PMOD-1|4|762|664000|49500|664000|177800');
    RT.Add('PMOD-1|4|762|641500|49500|664000|49500');
    RT.Add('PMOD-1|4|762|638500|52500|641500|49500');
    RT.Add('JA1|B|762|613500|62000|628501|56500');
    RT.Add('JA4|T|762|617000|98500|624500|91000');
End;

Procedure LoadRT2;
Begin
    RT.Add('JA4|B|762|624500|91000|628501|86999');
    RT.Add('JA4|B|762|628501|84900|628501|86999');
    RT.Add('JA9|B|762|616200|95000|634500|113300');
    RT.Add('TDI|B|762|628500|153500|628501|141700');
    RT.Add('TDI|B|762|628501|128001|628501|141700');
    RT.Add('TDI|B|762|627500|127000|628501|128001');
    RT.Add('TDI|3|762|608000|174000|628500|153500');
    RT.Add('TDI|4|762|617600|117100|627500|127000');
    RT.Add('TDO|3|762|553500|26000|631800|26000');
    RT.Add('TDO|3|762|631800|26000|643000|37200');
    RT.Add('TDO|3|762|617000|88000|643000|37200');
    RT.Add('UART_FT_CTS#|B|762|611000|173500|625101|173500');
    RT.Add('UART_FT_CTS#|B|762|625101|173500|628501|170100');
    RT.Add('VCC3V3|B|2000|634400|165800|634500|170100');
    RT.Add('VCC3V3|B|2000|634400|137400|634500|141700');
    RT.Add('TDI|4|762|617600|37200|617600|117100');
    RT.Add('TDO|3|762|617000|88000|617000|114000');
    RT.Add('JA9|B|762|575000|95000|616200|95000');
End;

Procedure LoadRTAll;
Begin
    LoadRT1;
    LoadRT2;
End;

Procedure LoadRV1;
Begin
    RV.Add('PMOD-3|631000|97000|1500|2700|3|4');
    RV.Add('PMOD-3|631000|97000|1500|3000|4|5');
    RV.Add('PMOD-3|631000|97000|1500|3000|5|B');
    RV.Add('PMOD-2|624000|83000|1500|2700|3|4');
    RV.Add('PMOD-2|624000|83000|1500|3000|2|3');
    RV.Add('PMOD-2|624000|83000|1500|3000|T|2');
    RV.Add('PMOD-1|638500|52500|1500|3000|4|5');
    RV.Add('PMOD-1|638500|52500|1500|3000|5|B');
    RV.Add('PMOD-8|623000|110000|2000|3500|T|B');
    RV.Add('PMOD-7|620000|90000|1500|3000|2|3');
    RV.Add('PMOD-7|620000|90000|1500|3000|T|2');
    RV.Add('PMOD-7|583000|105000|2000|3500|T|B');
    RV.Add('PMOD-2|604000|85000|1500|3000|5|B');
    RV.Add('PMOD-2|604000|85000|1500|3000|4|5');
    RV.Add('PMOD-2|604000|85000|1500|2700|3|4');
    RV.Add('PMOD-2|604000|85000|1500|3000|2|3');
    RV.Add('PMOD-2|604000|85000|1500|3000|T|2');
    RV.Add('JA1|613500|62000|2000|3500|T|B');
    RV.Add('JA4|624500|91000|2000|3500|T|B');
    RV.Add('TDI|628500|153500|2000|3500|T|B');
    RV.Add('TDI|627500|127000|2000|3500|T|B');
    RV.Add('VCC3V3|634400|165800|2000|3500|T|B');
    RV.Add('VCC3V3|634400|137400|2000|3500|T|B');
End;

Procedure LoadRVAll;
Begin
    LoadRV1;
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

Procedure CheckRev4J1;
Var
    Why : String;
    TX  : IPCB_Text;
    Cm  : IPCB_Component;
    A   : IPCB_Arc;
    R   : TCoordRect;
    na, nall, n : Integer;
Begin
    Brd := GuardBoard('CheckRev4J1');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    NPadOk := 0;
    Info := '';
    Polys := TInterfaceList.Create;
    If Not CompOk('JP3', '1X03-NOSILK', False, 0.0, 11.4200, 21.0000, 0.002, Why) Then Fail('JTAG step: ' + Why);
    If Not CompOk('JP4', '1X03-NOSILK', False, 0.0, 3.8000, 21.0000, 0.002, Why) Then Fail('JTAG step: ' + Why);
    If Not CompOk('C11', 'C0402', True, 0.0, 4.6499, 22.3400, 0.002, Why) Then Fail('JTAG step: ' + Why);
    If Not CompOk('C12', 'C0402', True, 0.0, 6.9498, 22.3400, 0.002, Why) Then Fail('JTAG step: ' + Why);
    If Not CompOk('C13', 'C0603', True, 180.0, 2.1500, 19.5900, 0.002, Why) Then Fail('JTAG step: ' + Why);
    If Not CompOk('R34', '742C083', True, 90.0, 14.4200, 17.5900, 0.002, Why) Then Fail('JTAG step: ' + Why);
    If Not CompOk('R35', 'R0402', True, 180.0, 10.5700, 22.3400, 0.002, Why) Then Fail('JTAG step: ' + Why);
    If Not CompOk('J1', '2X06', False, 90.0, 65.1300, 12.7000, 0.002, Why) Then Fail(Why);
    ShowOk('J1', 'check', False, 12);
    If Not CompOk('R26', 'R0201', True, 0.0, 63.1501, 22.5900, 0.002, Why) Then Fail(Why);
    ShowOk('R26', 'check', False, 2);
    If Not CompOk('R29', 'R0201', True, 180.0, 61.1000, 9.8500, 0.002, Why) Then Fail(Why);
    ShowOk('R29', 'check', False, 2);
    If Not CompOk('R32', 'R0201', True, 180.0, 59.0500, 9.8500, 0.002, Why) Then Fail(Why);
    ShowOk('R32', 'check', False, 2);
    If Not CompOk('R90', 'R0201', True, 180.0, 61.1000, 2.8100, 0.002, Why) Then Fail(Why);
    ShowOk('R90', 'check', False, 2);
    If Not CompOk('R93', 'R0201', True, 180.0, 61.1000, 22.5900, 0.002, Why) Then Fail(Why);
    ShowOk('R93', 'check', False, 2);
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
    Cm := Brd.GetPcbComponentByRefDes('J1');
    A := Nil;
    If Cm <> Nil Then A := OwnArc(Cm, na);
    If (A = Nil) Or (na <> 1) Then Fail('J1 does not own exactly one Top Overlay arc')
    Else If (Abs(MX(A.XCenter) - 62.1300) > 0.001) Or (Abs(MY(A.YCenter) - 19.0500) > 0.001) Then
        Fail('J1 dot is at ' + FmtXY(MX(A.XCenter), MY(A.YCenter)) + ', expected (62.1300, 19.0500)');
    EdgesOk(68.58, 'check');
    OutlineOk(68.58, 'check');
    FindPolys;
    If Polys.Count <> 2 Then Fail(IntToStr(Polys.Count) + ' polygons on the board, expected 2 (the planes)');
    PolyOk('L2_GND_PLANE', eMidLayer3, 'GND', 0.25, 68.33, 'check');
    PolyOk('L5_VCC3V3_PLANE', eMidLayer4, 'VCC3V3', 0.25, 68.33, 'check');
    TX := OneTextAt(eTopOverlay, 'ZULU A7', 40.3000, 3.7700, 0, 0.002, Why);
    If TX = Nil Then Fail('title: ' + Why)
    Else
    Begin
        If (Abs(CoordToMMs(TX.Size) - 1.3000) > 0.005) Or (Abs(CoordToMMs(TX.Width) - 0.1800) > 0.005) Then Fail('title is not 1.3 / 0.18 mm');
        R := TX.BoundingRectangle;
        If (MX(R.Left) < 39.8100) Or (MY(R.Bottom) < 3.5550) Or (MX(R.Right) > 49.4567) Or (MY(R.Top) > 5.2900) Then
            Fail('title box ' + BoxStr(TX) + ' is outside the legality limits');
        Info := Info + 'title ZULU A7 box ' + BoxStr(TX) + #13#10;
    End;
    TX := FreeText(eTopOverlay, 'ZULU A7 2.2', 0, 0, 0, 0, na, nall);
    If nall <> 0 Then Fail(IntToStr(nall) + ' free ZULU A7 2.2 text(s) left on Top Overlay');
    TX := OneTextAt(eBottomOverlay, 'REV 2.7', 49.0000, 15.1250, 0, 0.002, Why);
    If TX = Nil Then Fail('REV: ' + Why)
    Else
    Begin
        If Not TX.MirrorFlag Then Fail('REV 2.7 is not mirrored');
        If (Abs(CoordToMMs(TX.Size) - 1.0000) > 0.005) Or (Abs(CoordToMMs(TX.Width) - 0.1500) > 0.005) Then Fail('REV 2.7 is not 1 / 0.15 mm');
        R := TX.BoundingRectangle;
        If (MX(R.Left) < 41.8583) Or (MX(R.Left) > 42.6583) Or (MY(R.Bottom) < 14.9150) Or (MX(R.Right) < 48.9250) Or (MX(R.Right) > 49.2250) Or (MY(R.Top) > 16.3350) Then
            Fail('REV 2.7 box ' + BoxStr(TX) + ' is outside the legality limits');
        Info := Info + 'REV 2.7 box ' + BoxStr(TX) + #13#10;
    End;
    AT := TStringList.Create; AV := TStringList.Create; RT := TStringList.Create; RV := TStringList.Create;
    AT.Sorted := True; AV.Sorted := True; RT.Sorted := True; RV.Sorted := True;
    LoadATAll; LoadAVAll; LoadRTAll; LoadRVAll;
    CopperOk;
    n := ViaCount('', 58.3000, 10.5000, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 0 Then Fail('via site (58.3000, 10.5000) holds ' + IntToStr(n) + ' vias, expected 0');
    n := ViaCount('', 60.4000, 8.5000, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 0 Then Fail('via site (60.4000, 8.5000) holds ' + IntToStr(n) + ' vias, expected 0');
    n := ViaCount('', 60.8001, 2.8100, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 1 Then Fail('via site (60.8001, 2.8100) holds ' + IntToStr(n) + ' vias, expected 1');
    n := ViaCount('', 60.8001, 22.5900, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 1 Then Fail('via site (60.8001, 22.5900) holds ' + IntToStr(n) + ' vias, expected 1');
    n := ViaCount('', 61.3500, 6.2000, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 0 Then Fail('via site (61.3500, 6.2000) holds ' + IntToStr(n) + ' vias, expected 0');
    n := ViaCount('', 62.0000, 9.0000, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 0 Then Fail('via site (62.0000, 9.0000) holds ' + IntToStr(n) + ' vias, expected 0');
    n := ViaCount('', 62.1000, 8.7250, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 2 Then Fail('via site (62.1000, 8.7250) holds ' + IntToStr(n) + ' vias, expected 2');
    n := ViaCount('', 62.3000, 11.0000, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 0 Then Fail('via site (62.3000, 11.0000) holds ' + IntToStr(n) + ' vias, expected 0');
    n := ViaCount('', 62.4000, 8.3000, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 0 Then Fail('via site (62.4000, 8.3000) holds ' + IntToStr(n) + ' vias, expected 0');
    n := ViaCount('', 62.4500, 9.1000, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 0 Then Fail('via site (62.4500, 9.1000) holds ' + IntToStr(n) + ' vias, expected 0');
    n := ViaCount('', 62.4500, 9.8500, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 1 Then Fail('via site (62.4500, 9.8500) holds ' + IntToStr(n) + ' vias, expected 1');
    n := ViaCount('', 62.4750, 10.8750, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 1 Then Fail('via site (62.4750, 10.8750) holds ' + IntToStr(n) + ' vias, expected 1');
    n := ViaCount('', 62.7500, 12.7000, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 0 Then Fail('via site (62.7500, 12.7000) holds ' + IntToStr(n) + ' vias, expected 0');
    n := ViaCount('', 62.8500, 15.3500, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 0 Then Fail('via site (62.8500, 15.3500) holds ' + IntToStr(n) + ' vias, expected 0');
    n := ViaCount('', 62.8500, 22.5900, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 2 Then Fail('via site (62.8500, 22.5900) holds ' + IntToStr(n) + ' vias, expected 2');
    n := ViaCount('', 63.1000, 9.7000, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 0 Then Fail('via site (63.1000, 9.7000) holds ' + IntToStr(n) + ' vias, expected 0');
    n := ViaCount('', 63.4400, 13.7400, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 0 Then Fail('via site (63.4400, 13.7400) holds ' + IntToStr(n) + ' vias, expected 0');
    n := ViaCount('', 63.4400, 16.5800, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 0 Then Fail('via site (63.4400, 16.5800) holds ' + IntToStr(n) + ' vias, expected 0');
    n := ViaCount('', 63.8500, 5.2500, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 0 Then Fail('via site (63.8500, 5.2500) holds ' + IntToStr(n) + ' vias, expected 0');
    AT.Free; AV.Free; RT.Free; RV.Free;
    Polys.Free;
    If NBad > 0 Then
        ShowMessage('CheckRev4J1 FAIL: ' + IntToStr(NBad) + ' check(s):' + #13#10 + Bad + #13#10 + Info)
    Else
        ShowMessage('CheckRev4J1 PASS: JTAG movers in place; 6 parts placed, ' + IntToStr(NPadOk) + ' of 22 pads in place with their nets, J1 dot (62.1300, 19.0500); board 68.58 x 25.40; planes to 68.33; title ZULU A7 and REV 2.7 as planned; 70 added tracks + 8 added vias present once, 78 + 23 removed absent, 19 via sites as planned.' + #13#10 + Info);
End;

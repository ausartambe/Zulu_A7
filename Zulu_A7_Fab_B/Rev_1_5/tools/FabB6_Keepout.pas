{ FabB6_Keepout.pas -- GENERATED 2026-12-16 by tools/route/x3_molex/altium/emit_all.py; do not edit by hand.
  Fab B Rev 6, step 3, after FabB6_Copper.  Plan design.json f08ab8e1 plan.json e8dff7cf.
  Deletes the 9 Top keep-out fills of the 3M socket and adds the 9 of the Molex: no-layout areas of SD-503398-003 plus 0.10 mm,
  pulled back to 0.10 mm from the socket's own pads (harness keepouts.json).  Same kind as before: free fill, Top Layer, keep-out, all five
  restrictions.  Refuses, changing nothing, unless the parts and the copper are as FabB6_Place and FabB6_Copper leave them, the 9 old
  fills are there once each and no other keep-out fill is, and no Top copper is closer than 0.089 mm to a new fill (the socket's own
  pads excepted).  After: 9 new, 0 old; a miss is DO NOT SAVE.  Procedure KeepoutRev6. }

Var
    Brd    : IPCB_Board;
    Bad    : String;
    NBad   : Integer;
    NPadOk : Integer;
    Info   : String;
    NKeep, NOther : Integer;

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

{ box k in board mm: 1..9 the new Molex fills, 10..18 the old 3M fills; returns its name }
Function KBox(k : Integer; Var x0, y0, x1, y1 : Double) : String;
Begin
    Result := '';
    If k = 1 Then Begin Result := 'MOLEX-1'; x0 := 4.2000; y0 := 8.4100; x1 := 9.1000; y1 := 17.5500; End;
    If k = 2 Then Begin Result := 'MOLEX-2'; x0 := 4.2000; y0 := 17.5500; x1 := 11.7000; y1 := 18.4100; End;
    If k = 3 Then Begin Result := 'MOLEX-3'; x0 := 9.1000; y0 := 7.7600; x1 := 11.7000; y1 := 17.7100; End;
    If k = 4 Then Begin Result := 'MOLEX-4'; x0 := 11.7000; y0 := 12.1500; x1 := 12.9500; y1 := 17.6100; End;
    If k = 5 Then Begin Result := 'MOLEX-5'; x0 := 12.9500; y0 := 9.8500; x1 := 14.2500; y1 := 17.6100; End;
    If k = 6 Then Begin Result := 'MOLEX-6'; x0 := 14.3500; y0 := 9.8500; x1 := 15.1300; y1 := 11.0500; End;
    If k = 7 Then Begin Result := 'MOLEX-7'; x0 := 6.7000; y0 := 4.7500; x1 := 9.1000; y1 := 5.4500; End;
    If k = 8 Then Begin Result := 'MOLEX-8'; x0 := 12.4000; y0 := 6.3450; x1 := 14.5500; y1 := 6.8600; End;
    If k = 9 Then Begin Result := 'MOLEX-9'; x0 := 14.2000; y0 := 8.3600; x1 := 14.7500; y1 := 8.9100; End;
    If k = 10 Then Begin Result := '3M-1'; x0 := 9.4500; y0 := 18.1300; x1 := 12.9500; y1 := 18.7900; End;
    If k = 11 Then Begin Result := '3M-2'; x0 := 9.4500; y0 := 17.0300; x1 := 12.9500; y1 := 17.6900; End;
    If k = 12 Then Begin Result := '3M-3'; x0 := 9.4500; y0 := 15.9300; x1 := 12.9500; y1 := 16.5900; End;
    If k = 13 Then Begin Result := '3M-4'; x0 := 9.4500; y0 := 14.8300; x1 := 12.9500; y1 := 15.4900; End;
    If k = 14 Then Begin Result := '3M-5'; x0 := 9.4500; y0 := 13.7300; x1 := 12.9500; y1 := 14.3900; End;
    If k = 15 Then Begin Result := '3M-6'; x0 := 9.4500; y0 := 12.6300; x1 := 12.9500; y1 := 13.2900; End;
    If k = 16 Then Begin Result := '3M-7'; x0 := 9.4500; y0 := 11.5300; x1 := 13.3500; y1 := 12.1900; End;
    If k = 17 Then Begin Result := '3M-8'; x0 := 9.4500; y0 := 10.4300; x1 := 12.9500; y1 := 11.0900; End;
    If k = 18 Then Begin Result := '3M-9'; x0 := 3.5000; y0 := 19.3500; x1 := 16.3000; y1 := 19.9500; End;
End;

{ True when the rectangle (a0, b0, a1, b1) grown by r comes closer than the limit to box k (no Sqrt needed) }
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
    lim := 0.0890 + r;
    Result := (dx * dx + dy * dy) < lim * lim;
End;

{ a round-ended track of half-width r from (x1, y1) to (x2, y2), sampled every 0.02 mm or closer }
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

{ every Top copper object against every new fill; a track is sampled only when its box is near }
Procedure CheckCopper;
Var
    own : Boolean;
    It : IPCB_BoardIterator;
    O  : IPCB_Primitive;
    Rc : TCoordRect;
    k  : Integer;
    hit : Boolean;
    x0, y0, x1, y1 : Double;
    what : String;
Begin
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTrackObject, eArcObject, eFillObject, eRegionObject, eViaObject, ePadObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    O := It.FirstPCBObject;
    While O <> Nil Do
    Begin
        For k := 1 To 9 Do
        Begin
            hit := False;
            what := '';
            If O.ObjectId = eTrackObject Then
            Begin
                If (O.Layer = eTopLayer) And (Not O.IsKeepout) Then
                Begin
                    Rc := O.BoundingRectangle;
                    If NearBox(k, CoordToMMs(Rc.Left - Brd.XOrigin), CoordToMMs(Rc.Bottom - Brd.YOrigin),
                               CoordToMMs(Rc.Right - Brd.XOrigin), CoordToMMs(Rc.Top - Brd.YOrigin), 0) Then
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
                    what := 'via ' + FmtXY(x0, y0);
                End;
            End
            Else If (O.Layer = eTopLayer) Or ((O.ObjectId = ePadObject) And (O.Layer = eMultiLayer)) Then
            Begin
                own := False;
                If O.InComponent Then
                    If (O.Component.Name.Text = 'X3') Then own := True;
                If (Not O.IsKeepout) And (Not O.InPolygon) And (Not own) Then
                Begin
                    Rc := O.BoundingRectangle;
                    hit := NearBox(k, CoordToMMs(Rc.Left - Brd.XOrigin), CoordToMMs(Rc.Bottom - Brd.YOrigin),
                                   CoordToMMs(Rc.Right - Brd.XOrigin), CoordToMMs(Rc.Top - Brd.YOrigin), 0);
                    what := 'object kind ' + IntToStr(O.ObjectId);
                End;
            End;
            If hit Then
                Fail('before: ' + what + ' ' + NN(O) + ' closer than 0.089 mm to ' + KBox(k, x0, y0, x1, y1));
        End;
        O := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

{ the Top keep-out fill on box k within 0.002 mm, Nil unless exactly one.  NKeep = keep-out fills on the board, of parts too, NOther = all
  other fills (the paste windows of U2, only counted).  InComponent is not read here: no script has used it on an IPCB_Fill yet }
Function FillAt(k : Integer) : IPCB_Fill;
Var
    It : IPCB_BoardIterator;
    F  : IPCB_Fill;
    x0, y0, x1, y1, t, a0, b0, a1, b1 : Double;
    nm : String;
    hits : Integer;
Begin
    Result := Nil;
    hits := 0;
    NKeep := 0;
    NOther := 0;
    nm := KBox(k, a0, b0, a1, b1);
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eFillObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    F := It.FirstPCBObject;
    While F <> Nil Do
    Begin
        If F.IsKeepout Then NKeep := NKeep + 1 Else NOther := NOther + 1;
        If F.IsKeepout And (F.Layer = eTopLayer) Then
        Begin
            x0 := CoordToMMs(F.X1Location - Brd.XOrigin);
            y0 := CoordToMMs(F.Y1Location - Brd.YOrigin);
            x1 := CoordToMMs(F.X2Location - Brd.XOrigin);
            y1 := CoordToMMs(F.Y2Location - Brd.YOrigin);
            If x0 > x1 Then Begin t := x0; x0 := x1; x1 := t; End;
            If y0 > y1 Then Begin t := y0; y0 := y1; y1 := t; End;
            If (Abs(x0 - a0) < 0.002) And (Abs(y0 - b0) < 0.002) And (Abs(x1 - a1) < 0.002) And (Abs(y1 - b1) < 0.002) Then
            Begin
                hits := hits + 1;
                Result := F;
            End;
        End;
        F := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    If hits <> 1 Then Result := Nil;
End;

Procedure KeepoutRev6;
Var
    Why : String;
    F : IPCB_Fill;
    k, nnew, nold, other : Integer;
    x0, y0, x1, y1 : Double;
    nm : String;
Begin
    Brd := GuardBoard('KeepoutRev6');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    NPadOk := 0;
    Info := '';
    NKeep := 0;
    NOther := 0;
    If Not CompOk('X3', 'MOLEX-503398-1892', False, 270.0, 7.8250, 11.5800, 0.002, Why) Then Fail('before (run FabB6_Place > PlaceRev6 first): ' + Why);
    PrePad('X3', '1', 'SD-DAT2', 2.2000, 9.2000);
    PrePad('X3', '2', 'SD-DAT3', 2.2000, 10.3000);
    PrePad('X3', '3', 'SD-CMD', 2.2000, 11.4000);
    PrePad('X3', '4', 'VCC3V3', 2.2000, 12.5000);
    PrePad('X3', '5', 'SD-CLK', 2.2000, 13.6000);
    PrePad('X3', '6', 'GND', 2.2000, 14.7000);
    PrePad('X3', '7', 'SD-DAT0', 2.2000, 15.8000);
    PrePad('X3', '8', 'SD-DAT1', 2.2000, 16.9000);
    PrePad('X3', 'G1', 'GND', 2.2150, 5.3200);
    PrePad('X3', 'G2', 'GND', 2.7000, 17.9800);
    PrePad('X3', 'G3', 'GND', 13.4650, 5.1000);
    PrePad('X3', 'G4', 'GND', 13.4650, 18.0600);
    PrePad('X3', 'A', '', 14.7400, 11.6750);
    PrePad('X3', 'B', 'GND', 14.6650, 7.4100);
    TotalsOk(5523, 2051, 'before (FabB6_Copper > CopperRev6 done)');
    For k := 10 To 18 Do
    Begin
        F := FillAt(k);
        If F = Nil Then Fail('before: the old fill ' + KBox(k, x0, y0, x1, y1) + ' is not there exactly once');
    End;
    If NKeep <> 9 Then Fail('before: the board holds ' + IntToStr(NKeep) + ' keep-out fills, expected the 9 of the 3M');
    other := NOther;
    CheckCopper;
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing (KeepoutRev6): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad + #13#10 + Info);
        Exit;
    End;

    PCBServer.PreProcess;
    Try
        For k := 10 To 18 Do
        Begin
            F := FillAt(k);
            If F <> Nil Then Brd.RemovePCBObject(F);
        End;
        For k := 1 To 9 Do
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

    { ---- after ---- }
    nnew := 0;
    nold := 0;
    For k := 1 To 9 Do
    Begin
        F := FillAt(k);
        If F <> Nil Then nnew := nnew + 1 Else Fail('after: the new fill ' + KBox(k, x0, y0, x1, y1) + ' is not there exactly once');
    End;
    For k := 10 To 18 Do
    Begin
        F := FillAt(k);
        If F <> Nil Then nold := nold + 1;
    End;
    If nold <> 0 Then Fail('after: ' + IntToStr(nold) + ' old fill(s) still there');
    If NKeep <> 9 Then Fail('after: the board holds ' + IntToStr(NKeep) + ' keep-out fills, expected 9');
    If NOther <> other Then Fail('after: the other fills went from ' + IntToStr(other) + ' to ' + IntToStr(NOther));
    TotalsOk(5523, 2051, 'after');
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE (KeepoutRev6): ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad + #13#10 + Info)
    Else
        ShowMessage('KeepoutRev6 OK: ' + 'the 9 keep-out fills of the 3M are gone, ' + IntToStr(nnew) + ' of 9 Molex Top keep-out fills are in. ' + #13#10 + Info + 'Do not save yet. Next: Tools > Polygon Pours > Repour All, then FabB6_Conn > ConnRev6.');
End;

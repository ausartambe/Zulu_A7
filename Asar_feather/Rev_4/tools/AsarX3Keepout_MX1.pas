{ AsarX3Keepout_MX1.pas -- GENERATED 2026-12-16 by tools/route/x3_molex/altium/emit_keepout.py from plan final; do not edit by hand.
  Run X3KeepoutMX1 after CopperX3MolexMX1. Deletes the two Bottom keep-out fills of the old Hirose X3:
    HIROSE-LONG   x 42.500..44.600, y 7.805..16.405
    HIROSE-SMALL  x 38.300..40.400, y 10.855..13.455
  and adds the no-copper areas of the Molex 503398-1892 (SD-503398-003 sheet 2) as 13 Bottom keep-out fills:
    KO1a          x 42.7000..47.7000, y 8.2600..17.3000
    KO1b          x 42.7000..47.6000, y 8.2600..17.4000
    KO2           x 40.1000..47.6000, y 17.4000..18.2600
    KO3a          x 40.0000..42.7000, y 7.6100..17.4600
    KO3b          x 40.1000..42.7000, y 7.6100..17.5600
    KO4           x 38.8500..40.1000, y 12.0000..17.4600
    KO5a          x 37.5500..38.8500, y 9.7000..17.4600
    KO5b          x 37.4500..38.8500, y 12.1500..17.4600
    KO5c          x 37.4500..38.8500, y 9.7000..10.9000
    KO6           x 36.6700..37.4500, y 9.7000..10.9000
    KO7           x 42.7000..45.1000, y 4.6000..5.3000
    KO8           x 37.2500..39.4000, y 6.1950..6.7100
    KO9           x 37.0655..37.6000, y 8.2100..8.7600
  Each fill stays 0.10 mm off X3's own pads, because the areas touch pads G2, G4 and A and the Clearance rule (3 mil)
  also runs between a keep-out and a pad. The full areas are judged by gates_mx.py on the saved board.
  Refuses with NOTHING changed unless Rev_3 asar_feather.PcbDoc is focused, the parts are placed, the board holds exactly
  the two old fills and no other, and no Bottom copper (track, arc, fill, region, via land, pad) comes within 0.08 mm of
  a new fill. X3's own pads are exempt from that test: it reads a pad's BoundingRectangle, which is
  larger than its copper; the emitter measured the real gaps. Counts again afterwards. DO NOT SAVE or a script-error
  box: close WITHOUT saving and reopen. Then Repour All, RebuildConnMX1, DRC with Component Clearance, save. }

Var
    Brd : IPCB_Board;
    Report : String;
    NBad, NPadOk, NFill : Integer;

{ the tail of the only path this script accepts; Chr(92) is the path separator }
Function TargetPath : String;
Var
    S : String;
Begin
    S := Chr(92);
    Result := S + 'Asar_feather' + S + 'Rev_3' + S + 'Asar_feather.PrjPcb' + S + 'asar_feather.PcbDoc';
End;

Function EndsWithTarget(P : String) : Boolean;
Var
    tail, full : String;
Begin
    tail := UpperCase(TargetPath);
    full := UpperCase(P);
    Result := (Length(full) >= Length(tail)) And (Copy(full, Length(full) - Length(tail) + 1, Length(tail)) = tail);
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
        ShowMessage('Refusing (' + Who + '): the current board is ' + Result.FileName + ', not ' + TargetPath + '; nothing changed.');
        Result := Nil;
        Exit;
    End;
End;

Procedure Fail(S : String);
Begin
    NBad := NBad + 1;
    If NBad <= 30 Then Report := Report + S + #13#10;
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

{ True when Ref is the footprint Pat on the Bottom, its origin at (X, Y) within Tol and its rotation Rot }
Function CompAt(Ref, Pat : String; Rot, X, Y, Tol : Double) : Boolean;
Var
    C : IPCB_Component;
    cx, cy : Double;
Begin
    Result := False;
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Exit;
    If C.Pattern <> Pat Then Exit;
    If C.Layer <> eBottomLayer Then Exit;
    cx := CoordToMMs(C.X - Brd.XOrigin);
    cy := CoordToMMs(C.Y - Brd.YOrigin);
    If (Abs(cx - X) > Tol) Or (Abs(cy - Y) > Tol) Then Exit;
    If RotOff(C.Rotation, Rot) > 0.01 Then Exit;
    Result := True;
End;

{ number of pads named PN on part D (1 expected); X, Y, Net and OnBot of the last one }
Function PadInfo(D, PN : String; Var X, Y : Double; Var Net : String; Var OnBot : Boolean) : Integer;
Var
    C  : IPCB_Component;
    It : IPCB_GroupIterator;
    P  : IPCB_Pad;
Begin
    Result := 0;
    C := Brd.GetPcbComponentByRefDes(D);
    If C = Nil Then Exit;
    It := C.GroupIterator_Create;
    It.AddFilter_ObjectSet(MkSet(ePadObject));
    P := It.FirstPCBObject;
    While P <> Nil Do
    Begin
        If P.Name = PN Then
        Begin
            X := CoordToMMs(P.X - Brd.XOrigin);
            Y := CoordToMMs(P.Y - Brd.YOrigin);
            Net := '';
            If P.Net <> Nil Then Net := P.Net.Name;
            OnBot := (P.Layer = eBottomLayer);
            Result := Result + 1;
        End;
        P := It.NextPCBObject;
    End;
    C.GroupIterator_Destroy(It);
End;

{ a pad at (X, Y) within Tol, on the Bottom when Bot, with net Net; counts NPadOk when all hold }
Procedure PadOk(Ref, PN, Net : String; X, Y, Tol : Double; Bot : Boolean; What : String);
Var
    px, py : Double;
    pnet : String;
    b : Boolean;
    n : Integer;
Begin
    px := 0;
    py := 0;
    pnet := '';
    b := False;
    n := PadInfo(Ref, PN, px, py, pnet, b);
    If n <> 1 Then
    Begin
        Fail(What + ' ' + Ref + '-' + PN + ' found ' + IntToStr(n) + ' times');
        Exit;
    End;
    If pnet <> Net Then
    Begin
        Fail(What + ' ' + Ref + '-' + PN + ' net is "' + pnet + '", expected "' + Net + '"');
        Exit;
    End;
    If Not Bot Then b := Not b;
    If (Abs(px - X) > Tol) Or (Abs(py - Y) > Tol) Or (Not b) Then
        Fail(What + ' ' + Ref + '-' + PN + ' is at ' + FmtXY(px, py) + ' or on the wrong side, expected ' + FmtXY(X, Y))
    Else
        NPadOk := NPadOk + 1;
End;

{ empty when PlaceX3MolexMX1 has run: X3 at its final origin and every moved part on its TO pads (0.002 mm) }
Function NotPlaced : String;
Var
    ok, want : Integer;
Begin
    Result := '';
    NPadOk := 0;
    If Not CompAt('X3', 'MOLEX-503398-1892', 270.0, 43.9750, 11.4300, 0.002) Then Result := 'X3 is not the MOLEX-503398-1892 at (43.9750, 11.4300) rotation 270 on the Bottom';
    PadOk('C12', '1', 'GND', 34.8200, 7.2300, 0.002, True, 'placed');
    PadOk('C12', '2', 'VCC3V3', 36.1200, 7.2300, 0.002, True, 'placed');
    PadOk('C146', '1', 'VCC3V3', 34.1101, 17.9000, 0.002, True, 'placed');
    PadOk('C146', '2', 'GND', 35.8099, 17.9000, 0.002, True, 'placed');
    PadOk('C3', '1', 'GND', 33.9400, 7.2300, 0.002, True, 'placed');
    PadOk('C3', '2', 'VCC3V3', 32.6400, 7.2300, 0.002, True, 'placed');
    PadOk('C9', '1', 'GND', 30.4600, 7.2300, 0.002, True, 'placed');
    PadOk('C9', '2', 'VCC3V3', 31.7600, 7.2300, 0.002, True, 'placed');
    PadOk('R80', '1', 'VCC3V3', 42.0500, 3.5000, 0.002, True, 'placed');
    PadOk('R80', '2', 'N$LD0B', 40.7500, 3.5000, 0.002, True, 'placed');
    ok := NPadOk;
    want := 10;
    If ok <> want Then Result := Result + ' ' + IntToStr(ok) + ' of ' + IntToStr(want) + ' pads of the moved parts (C12 C146 C3 C9 R80) are in place';
    If Result <> '' Then Result := Result + '; run PlaceX3MolexMX1 (AsarX3Place_MX1.pas) first';
End;

{ box k in board mm: 1..13 the new fills, 14..15 the old Hirose fills; returns its name }
Function KBox(k : Integer; Var x0, y0, x1, y1 : Double) : String;
Begin
    Result := '';
    If k = 1 Then Begin Result := 'KO1a'; x0 := 42.7000; y0 := 8.2600; x1 := 47.7000; y1 := 17.3000; End;
    If k = 2 Then Begin Result := 'KO1b'; x0 := 42.7000; y0 := 8.2600; x1 := 47.6000; y1 := 17.4000; End;
    If k = 3 Then Begin Result := 'KO2'; x0 := 40.1000; y0 := 17.4000; x1 := 47.6000; y1 := 18.2600; End;
    If k = 4 Then Begin Result := 'KO3a'; x0 := 40.0000; y0 := 7.6100; x1 := 42.7000; y1 := 17.4600; End;
    If k = 5 Then Begin Result := 'KO3b'; x0 := 40.1000; y0 := 7.6100; x1 := 42.7000; y1 := 17.5600; End;
    If k = 6 Then Begin Result := 'KO4'; x0 := 38.8500; y0 := 12.0000; x1 := 40.1000; y1 := 17.4600; End;
    If k = 7 Then Begin Result := 'KO5a'; x0 := 37.5500; y0 := 9.7000; x1 := 38.8500; y1 := 17.4600; End;
    If k = 8 Then Begin Result := 'KO5b'; x0 := 37.4500; y0 := 12.1500; x1 := 38.8500; y1 := 17.4600; End;
    If k = 9 Then Begin Result := 'KO5c'; x0 := 37.4500; y0 := 9.7000; x1 := 38.8500; y1 := 10.9000; End;
    If k = 10 Then Begin Result := 'KO6'; x0 := 36.6700; y0 := 9.7000; x1 := 37.4500; y1 := 10.9000; End;
    If k = 11 Then Begin Result := 'KO7'; x0 := 42.7000; y0 := 4.6000; x1 := 45.1000; y1 := 5.3000; End;
    If k = 12 Then Begin Result := 'KO8'; x0 := 37.2500; y0 := 6.1950; x1 := 39.4000; y1 := 6.7100; End;
    If k = 13 Then Begin Result := 'KO9'; x0 := 37.0655; y0 := 8.2100; x1 := 37.6000; y1 := 8.7600; End;
    If k = 14 Then Begin Result := 'HIROSE-LONG'; x0 := 42.5000; y0 := 7.8050; x1 := 44.6000; y1 := 16.4050; End;
    If k = 15 Then Begin Result := 'HIROSE-SMALL'; x0 := 38.3000; y0 := 10.8550; x1 := 40.4000; y1 := 13.4550; End;
End;

{ True when the rectangle (a0, b0, a1, b1) grown by r comes within 0.08 mm of box k (no Sqrt needed) }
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
    lim := 0.0790 + r;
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

{ every Bottom copper object against every new fill; a track is sampled only when its box is near }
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
        For k := 1 To 13 Do
        Begin
            hit := False;
            what := '';
            If O.ObjectId = eTrackObject Then
            Begin
                If (O.Layer = eBottomLayer) And (Not O.IsKeepout) Then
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
                If O.HighLayer = eBottomLayer Then
                Begin
                    x0 := CoordToMMs(O.X - Brd.XOrigin);
                    y0 := CoordToMMs(O.Y - Brd.YOrigin);
                    hit := NearBox(k, x0, y0, x0, y0, CoordToMMs(O.Size) / 2);
                    what := 'via ' + FmtXY(x0, y0);
                End;
            End
            Else If (O.Layer = eBottomLayer) Or ((O.ObjectId = ePadObject) And (O.Layer = eMultiLayer)) Then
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
                Fail(what + ' ' + NN(O) + ' within 0.08 mm of ' + KBox(k, x0, y0, x1, y1));
        End;
        O := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

{ the Bottom keep-out fill on box k within 0.002 mm, Nil unless exactly one; NFill = fills of any kind on the board }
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
    NFill := 0;
    nm := KBox(k, a0, b0, a1, b1);
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eFillObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    F := It.FirstPCBObject;
    While F <> Nil Do
    Begin
        NFill := NFill + 1;
        If F.IsKeepout And (F.Layer = eBottomLayer) Then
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

Procedure X3KeepoutMX1;
Var
    F : IPCB_Fill;
    k, nnew, nold : Integer;
    x0, y0, x1, y1 : Double;
    nm, why : String;
Begin
    Brd := GuardBoard('X3KeepoutMX1');
    If Brd = Nil Then Exit;
    Report := '';
    NBad := 0;
    NFill := 0;
    why := NotPlaced;
    If why <> '' Then
    Begin
        ShowMessage('Refusing (X3KeepoutMX1): ' + why + '. Nothing changed.');
        Exit;
    End;
    Report := '';
    NBad := 0;
    For k := 14 To 15 Do
    Begin
        F := FillAt(k);
        If F = Nil Then Fail('before: the old fill ' + KBox(k, x0, y0, x1, y1) + ' is not there exactly once');
    End;
    If NFill <> 2 Then Fail('before: the board holds ' + IntToStr(NFill) + ' fills, expected the 2 old ones only');
    CheckCopper;
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing (X3KeepoutMX1): ' + IntToStr(NBad) + ' precondition(s) failed (is CopperX3MolexMX1 done?); NOTHING was changed.' + #13#10 + Report);
        Exit;
    End;
    PCBServer.PreProcess;
    Try
        For k := 14 To 15 Do
        Begin
            F := FillAt(k);
            If F <> Nil Then Brd.RemovePCBObject(F);
        End;
        For k := 1 To 13 Do
        Begin
            nm := KBox(k, x0, y0, x1, y1);
            F := PCBServer.PCBObjectFactory(eFillObject, eNoDimension, eCreate_Default);
            F.X1Location := Brd.XOrigin + MMsToCoord(x0);
            F.Y1Location := Brd.YOrigin + MMsToCoord(y0);
            F.X2Location := Brd.XOrigin + MMsToCoord(x1);
            F.Y2Location := Brd.YOrigin + MMsToCoord(y1);
            F.Rotation := 0;
            F.Layer := eBottomLayer;
            F.IsKeepout := True;
            Brd.AddPCBObject(F);
        End;
    Finally
        PCBServer.PostProcess;
    End;
    Brd.ViewManager_FullUpdate;
    nnew := 0;
    nold := 0;
    For k := 1 To 13 Do
    Begin
        F := FillAt(k);
        If F <> Nil Then nnew := nnew + 1
        Else Fail('after: fill ' + KBox(k, x0, y0, x1, y1) + ' is not there exactly once');
    End;
    For k := 14 To 15 Do
    Begin
        F := FillAt(k);
        If F <> Nil Then nold := nold + 1;
    End;
    If nold <> 0 Then Fail('after: ' + IntToStr(nold) + ' old fill(s) still there');
    If NFill <> 13 Then Fail('after: the board holds ' + IntToStr(NFill) + ' fills, expected 13');
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE (X3KeepoutMX1): ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Report)
    Else
        ShowMessage('SAVE (X3KeepoutMX1 OK): the 2 Hirose keep-out fills are gone, ' + IntToStr(nnew) + ' of 13 Molex Bottom keep-out fills are in. ' +
            'Check their Via / Track / Copper restrictions in the Properties panel, then Repour All, RebuildConnMX1, DRC with Component Clearance, save.');
End;

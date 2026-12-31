{ FabB_X3Keepout2 (2026-12-03: X3 own-pad exemption added) -- was FabB_X3Keepout.pas -- GENERATED 2026-12-03 by tools/route/x3_3m/emit_x3_scripts.py from
  tools/route/x3_3m/prep/keepouts.json; do not edit by hand.
  Fab B Rev 2, X3 = 3M 2908-05WB-MG at (8.900, 12.700) rotation 90: 9 Top Layer keep-out FILLS, so DRC keeps them free:
    X3STRIP  the 3M 'pattern prohibition area' (TS-2197-02 sheet 3, footprint X 6.65..7.25, Y -7.40..5.50 = board
             x 3.40..16.30, y 19.35..19.95) under the shell's GND flange; the fill starts at x 3.50 so the 0.09 mm
             Clearance rule does not hit G2 (x <= 3.40). On Rev 4 it was not drawn (prep2.py only kept it clear).
    SLOT1-8  the open contact-spring slots (TS-2197-02 sheet 2 bottom view, measured from the drawing, +~0.03 mm):
             no Top copper and no via with a Top land under a spring (Rev 4 review: VU vias under pins 1-2's slots).
  A Top keep-out bars Top tracks/pads and every via whose span starts on Top (through and Top-L2 microvias); inner
  layers and the Bottom are not restricted. Altium's Clearance rule (All, All) 0.09 mm applies around each fill.
  Run X3Keepout with zulu_a7_fab_b.PcbDoc focused AFTER FabB_X3Place, FabB_X3Body and the copper script. Refuses,
  changing nothing, unless X3 is at its new place, none of these fills exists yet, and no Top copper (track, arc,
  fill, region, via with a Top land, pad on Top / multi-layer) comes within 0.09 mm of a box (listed if it does).
  Then adds the fills and re-counts them. Check in the Properties panel that Via / Track / Copper / SMD Pad / TH Pad
  restrictions are ticked (the default for a new keep-out). Then repour, rebuild connections, save, DRC. }

Var
    Brd   : IPCB_Board;
    Bad   : String;
    NBad  : Integer;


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


{ keep-out box k (1..9): name, and x0 y0 x1 y1 in board mm }
Function KBox(k : Integer; Var x0, y0, x1, y1 : Double) : String;
Begin
    Result := '';
    If k = 1 Then Begin Result := 'X3STRIP'; x0 := 3.500000; y0 := 19.350000; x1 := 16.300000; y1 := 19.950000; End;
    If k = 2 Then Begin Result := 'SLOT1'; x0 := 9.450000; y0 := 10.430000; x1 := 12.950000; y1 := 11.090000; End;
    If k = 3 Then Begin Result := 'SLOT2'; x0 := 9.450000; y0 := 11.530000; x1 := 13.350000; y1 := 12.190000; End;
    If k = 4 Then Begin Result := 'SLOT3'; x0 := 9.450000; y0 := 12.630000; x1 := 12.950000; y1 := 13.290000; End;
    If k = 5 Then Begin Result := 'SLOT4'; x0 := 9.450000; y0 := 13.730000; x1 := 12.950000; y1 := 14.390000; End;
    If k = 6 Then Begin Result := 'SLOT5'; x0 := 9.450000; y0 := 14.830000; x1 := 12.950000; y1 := 15.490000; End;
    If k = 7 Then Begin Result := 'SLOT6'; x0 := 9.450000; y0 := 15.930000; x1 := 12.950000; y1 := 16.590000; End;
    If k = 8 Then Begin Result := 'SLOT7'; x0 := 9.450000; y0 := 17.030000; x1 := 12.950000; y1 := 17.690000; End;
    If k = 9 Then Begin Result := 'SLOT8'; x0 := 9.450000; y0 := 18.130000; x1 := 12.950000; y1 := 18.790000; End;
End;

{ True when the rectangle (a0, b0, a1, b1) grown by r comes within 0.0895 mm of keep-out box k (no Sqrt needed) }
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
    lim := 0.0895 + r;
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

Procedure CheckCopper;
Var
    own : Boolean;
    It : IPCB_BoardIterator;
    O  : IPCB_Primitive;
    Rc : TCoordRect;
    k  : Integer;
    hit : Boolean;
    x0, y0, x1, y1 : Double;
    what, nm : String;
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
                    what := 'via (' + FormatFloat('0.000', x0) + ', ' + FormatFloat('0.000', y0) + ')';
                End;
            End
            Else If (O.Layer = eTopLayer) Or ((O.ObjectId = ePadObject) And (O.Layer = eMultiLayer)) Then
            Begin
                { X3's own pads are exempt: the keep-out boxes are drawn from X3's own pad geometry (the strip 0.10 mm
                  off G2), and a pad's BoundingRectangle reads larger than its copper, so G2 tripped the 0.09 test. }
                own := False;
                If O.InComponent Then
                    If O.Component.Name.Text = 'X3' Then own := True;
                If (Not O.IsKeepout) And (Not own) Then
                Begin
                    Rc := O.BoundingRectangle;
                    hit := NearBox(k, CoordToMMs(Rc.Left - Brd.XOrigin), CoordToMMs(Rc.Bottom - Brd.YOrigin),
                                   CoordToMMs(Rc.Right - Brd.XOrigin), CoordToMMs(Rc.Top - Brd.YOrigin), 0);
                    what := 'object kind ' + IntToStr(O.ObjectId);
                End;
            End;
            If hit Then
                Fail(what + ' ' + NN(O) + ' within 0.09 mm of ' + KBox(k, x0, y0, x1, y1));
        End;
        O := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

{ Top keep-out fills that match box k within 0.005 mm }
Function FillsAt(k : Integer) : Integer;
Var
    It : IPCB_BoardIterator;
    F  : IPCB_Fill;
    x0, y0, x1, y1, t, a0, b0, a1, b1 : Double;
    nm : String;
Begin
    Result := 0;
    nm := KBox(k, a0, b0, a1, b1);
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eFillObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    F := It.FirstPCBObject;
    While F <> Nil Do
    Begin
        If F.IsKeepout And (F.Layer = eTopLayer) Then
        Begin
            x0 := CoordToMMs(F.X1Location - Brd.XOrigin);
            y0 := CoordToMMs(F.Y1Location - Brd.YOrigin);
            x1 := CoordToMMs(F.X2Location - Brd.XOrigin);
            y1 := CoordToMMs(F.Y2Location - Brd.YOrigin);
            If x0 > x1 Then Begin t := x0; x0 := x1; x1 := t; End;
            If y0 > y1 Then Begin t := y0; y0 := y1; y1 := t; End;
            If (Abs(x0 - a0) < 0.005) And (Abs(y0 - b0) < 0.005) And (Abs(x1 - a1) < 0.005) And (Abs(y1 - b1) < 0.005) Then
                Result := Result + 1;
        End;
        F := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

Procedure X3Keepout;
Var
    F : IPCB_Fill;
    k, n : Integer;
    x0, y0, x1, y1 : Double;
    nm : String;
Begin
    Brd := GuardBoard('X3Keepout');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    If Not CompAt('X3', '3M-2908-05WB-MG', 90, 8.900000, 12.700000, 0.002) Then
    Begin
        ShowMessage('Refusing (X3Keepout): X3 is not the 3M-2908-05WB-MG at (8.900, 12.700) rotation 90 Top; nothing changed.');
        Exit;
    End;
    n := 0;
    For k := 1 To 9 Do n := n + FillsAt(k);
    If n > 0 Then
    Begin
        ShowMessage('Refusing (X3Keepout): ' + IntToStr(n) + ' of these keep-out fills already exist; nothing changed.');
        Exit;
    End;
    CheckCopper;
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing (X3Keepout): ' + IntToStr(NBad) + ' Top copper object(s) within 0.09 mm of a keep-out box ' +
            '(run the copper script first, or fix these); nothing changed.' + #13#10 + Bad);
        Exit;
    End;
    PCBServer.PreProcess;
    Try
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
    For k := 1 To 9 Do
        If FillsAt(k) <> 1 Then Fail(KBox(k, x0, y0, x1, y1) + ' fill not found once after adding');
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE: ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad)
    Else
        ShowMessage('X3Keepout OK: 9 Top keep-out fills added (X3STRIP + SLOT1-8). Check their restrictions in the ' +
            'Properties panel, then Repour All, rebuild connections, save, DRC.');
End;

{ AsarX3Keepout_R3.pas -- GENERATED 2026-12-06 by tools/route/x3_rot/emit_scripts.py from tools/route/x3_rot/keepouts.json; do not
  edit by hand. X3 turn, step (c) of 3. X3 = Hirose DM3D-SF on the Bottom at rotation 270, origin (44.0750, 11.4550).
  2 Bottom Layer keep-out FILLS, the Hirose no-trace areas (Hirose DM3 catalogue p.9 no-trace areas from the drawing datums (#8, contact-pad inner edge), board frame at origin (44.075, 11.455) rot 270):
    LONG   x 42.500..44.600, y 7.805..16.405
    SMALL  x 38.300..40.400, y 10.855..13.455
  A Bottom keep-out bars Bottom tracks, arcs, fills, regions and every via whose span reaches the Bottom (HighLayer
  eBottomLayer: through vias and L5-Bottom lasers); inner layers are not restricted. The board Clearance rule
  (3 mil, DifferentNets) applies around each fill. Run X3KeepoutR3 with Rev_2 asar_feather.PcbDoc focused AFTER
  PlaceX3Turn and PlaceX3Rot_R3. Refuses, changing nothing, unless the board guard holds (Chr(92) path on
  DM_FullPath and Brd.FileName), X3 is at its new place, none of these fills exists yet, and no Bottom copper
  (track, arc, fill, region, via with a Bottom land, Bottom or multi-layer pad; poured polygon pieces skipped, they
  repour) comes within 0.080 mm of a box (listed if it does). X3's OWN pads are exempt from that pre-check: a pad's
  BoundingRectangle reads larger than its copper (FabB_X3Keepout2 trap), and none of X3's pads is near these boxes
  (gates_x3.py measures the real copper). Then adds the fills and re-counts them. Check in the Properties panel that
  the Via / Track / Copper restrictions are ticked (the default for a new keep-out), then Repour All, AsarSeriesRConn,
  DRC with Component Clearance. A refusal changes nothing; DO NOT SAVE or an Altium script-error box: close the
  PcbDoc WITHOUT saving and reopen it (or restore the backup). }

Var
    Brd : IPCB_Board;
    Report : String;
    NBad : Integer;

Function TargetPath : String;
Var
    S : String;
Begin
    S := Chr(92);
    Result := S + 'Rev_2' + S + 'Asar_feather.PrjPcb' + S + 'asar_feather.PcbDoc';
End;

Function GuardBoard(Who : String) : IPCB_Board;
Var
    Doc : IDocument;
Begin
    Result := Nil;
    Doc := GetWorkspace.DM_FocusedDocument;
    If (Doc = Nil) Or (Pos(TargetPath, Doc.DM_FullPath) = 0) Then
    Begin
        ShowMessage('Refusing (' + Who + '): focus Asar_feather' + TargetPath + ' first; nothing changed.');
        Exit;
    End;
    Result := PCBServer.GetCurrentPCBBoard;
    If Result = Nil Then
    Begin
        ShowMessage('Refusing (' + Who + '): no PCB board is current; nothing changed.');
        Exit;
    End;
    If Pos(TargetPath, Result.FileName) = 0 Then
    Begin
        ShowMessage('Refusing (' + Who + '): the current board is ' + Result.FileName + ', not Asar_feather' + TargetPath + '; nothing changed.');
        Result := Nil;
        Exit;
    End;
End;

Procedure Fail(S : String);
Begin
    NBad := NBad + 1;
    If NBad <= 40 Then Report := Report + S + #13#10;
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

{ keep-out box k (1..2): name, and x0 y0 x1 y1 in board mm }
Function KBox(k : Integer; Var x0, y0, x1, y1 : Double) : String;
Begin
    Result := '';
    If k = 1 Then Begin Result := 'LONG'; x0 := 42.500000; y0 := 7.805000; x1 := 44.600000; y1 := 16.405000; End;
    If k = 2 Then Begin Result := 'SMALL'; x0 := 38.300000; y0 := 10.855000; x1 := 40.400000; y1 := 13.455000; End;
End;

{ True when the rectangle (a0, b0, a1, b1) grown by r comes within 0.080 mm of keep-out box k (no Sqrt needed) }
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
    lim := 0.0800 + r;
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
    what : String;
Begin
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTrackObject, eArcObject, eFillObject, eRegionObject, eViaObject, ePadObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    O := It.FirstPCBObject;
    While O <> Nil Do
    Begin
        For k := 1 To 2 Do
        Begin
            hit := False;
            what := '';
            If O.ObjectId = eTrackObject Then
            Begin
                If (O.Layer = eBottomLayer) And (Not O.IsKeepout) Then
                Begin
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
                { X3's own pads are exempt (Fab B trap: a pad's BoundingRectangle reads larger than its copper) }
                own := False;
                If O.InComponent Then
                    If O.Component.Name.Text = 'X3' Then own := True;
                If (Not O.IsKeepout) And (Not O.InPolygon) And (Not own) Then
                Begin
                    Rc := O.BoundingRectangle;
                    hit := NearBox(k, CoordToMMs(Rc.Left - Brd.XOrigin), CoordToMMs(Rc.Bottom - Brd.YOrigin),
                                   CoordToMMs(Rc.Right - Brd.XOrigin), CoordToMMs(Rc.Top - Brd.YOrigin), 0);
                    what := 'object kind ' + IntToStr(O.ObjectId);
                End;
            End;
            If hit Then
                Fail(what + ' ' + NN(O) + ' within 0.080 mm of ' + KBox(k, x0, y0, x1, y1));
        End;
        O := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

{ Bottom keep-out fills that match box k within 0.005 mm }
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
        If F.IsKeepout And (F.Layer = eBottomLayer) Then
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

Procedure X3KeepoutR3;
Var
    F : IPCB_Fill;
    k, n : Integer;
    x0, y0, x1, y1 : Double;
    nm : String;
Begin
    Brd := GuardBoard('X3KeepoutR3');
    If Brd = Nil Then Exit;
    Report := '';
    NBad := 0;
    If Not CompAt('X3', 'DM3D-SF', 270.0, 44.0750, 11.4550, 0.002) Then
    Begin
        ShowMessage('Refusing (X3KeepoutR3): X3 is not the DM3D-SF at (44.0750, 11.4550) rotation 270 on the Bottom (run PlaceX3Turn first); nothing changed.');
        Exit;
    End;
    n := 0;
    For k := 1 To 2 Do n := n + FillsAt(k);
    If n > 0 Then
    Begin
        ShowMessage('Refusing (X3KeepoutR3): ' + IntToStr(n) + ' of these keep-out fills already exist; nothing changed.');
        Exit;
    End;
    CheckCopper;
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing (X3KeepoutR3): ' + IntToStr(NBad) + ' Bottom copper object(s) within 0.080 mm of a keep-out box ' +
            '(run PlaceX3Rot_R3 first, or fix these); nothing changed.' + #13#10 + Report);
        Exit;
    End;
    PCBServer.PreProcess;
    Try
        For k := 1 To 2 Do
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
    n := 0;
    For k := 1 To 2 Do
    Begin
        If FillsAt(k) = 1 Then n := n + 1
        Else Fail(KBox(k, x0, y0, x1, y1) + ' fill not found exactly once after adding');
    End;
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE: ' + IntToStr(NBad) + ' check(s) failed (' + IntToStr(n) + ' of 2 fills found once). Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Report)
    Else
        ShowMessage('X3KeepoutR3 OK: ' + IntToStr(n) + ' of 2 Bottom keep-out fills added (LONG + SMALL). Check their restrictions in the ' +
            'Properties panel, then Repour All, AsarSeriesRConn, DRC with Component Clearance, save.');
End;

{ AsarX3Keepout_R1.pas -- GENERATED 2026-12-06 by tools/route/x3_rot/emit_scripts.py from tools/route/x3_rot/keepouts.json;
  do not edit by hand. Asar Feather Rev 1, X3 turn, step (c) of 3 (after X3PlaceR1 and PlaceX3Rot_R1).
  X3KeepoutR1 adds 2 Bottom Layer keep-out FILLS: Hirose DM3D-SF's two 'no conductive traces' areas (catalogue p.9
  note 3), in the board frame at X3 (44.075, 11.455) rotation 270, grown 0.05 mm:
    HIROSE_LONG  x 42.500..44.600, y 7.805..16.405
    HIROSE_SMALL x 38.300..40.400, y 10.855..13.455
  A Bottom keep-out bars Bottom tracks, pads and every via with a Bottom land; inner layers and the Top are free.
  Refuses, changing nothing, unless the Rev_1 board is focused and current, X3 and R80 are at their new places, none
  of these fills exists yet, and no Bottom copper (track, arc, fill, region, via reaching the Bottom, Bottom or
  multi-layer pad) comes within 0.0895 mm of a box (listed if one does). X3's own pads are exempt from that pre-check:
  a pad's BoundingRectangle reads larger than its copper (the Fab B X3Keepout trap); none is within 0.5 mm anyway.
  Then adds the fills and re-counts them. In the Properties panel, check that the keep-out restrictions are all
  ticked (the default). Then Repour All, AsarRebuildConn, DRC, save. }

Var
    Brd   : IPCB_Board;
    Report : String;
    NBad  : Integer;


Function TargetPath : String;
Var
    S : String;
Begin
    S := Chr(92);
    Result := S + 'Asar_feather' + S + 'Rev_1' + S + 'Asar_feather.PrjPcb' + S + 'asar_feather.PcbDoc';
End;

Function GuardBoard(Who : String) : IPCB_Board;
Var
    Doc : IDocument;
Begin
    Result := Nil;
    Doc := GetWorkspace.DM_FocusedDocument;
    If (Doc = Nil) Or (Pos(TargetPath, Doc.DM_FullPath) = 0) Then
    Begin
        ShowMessage('Refusing (' + Who + '): focus ...' + TargetPath + ' first; nothing changed.');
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
        ShowMessage('Refusing (' + Who + '): the current board is ' + Result.FileName + ', not ...' + TargetPath + '; nothing changed.');
        Result := Nil;
        Exit;
    End;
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

{ True when Ref is the Pat footprint on the Bottom at rotation Rot with its origin within Tol mm of (X, Y) }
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

Function CompWhere(Ref : String) : String;
Var
    C : IPCB_Component;
Begin
    Result := Ref + ' missing';
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Exit;
    Result := Ref + ' ' + C.Pattern + ' at (' + FormatFloat('0.0000', CoordToMMs(C.X - Brd.XOrigin)) + ', ' +
              FormatFloat('0.0000', CoordToMMs(C.Y - Brd.YOrigin)) + ') rotation ' + FormatFloat('0.###', C.Rotation);
    If C.Layer = eBottomLayer Then Result := Result + ' Bottom' Else Result := Result + ' not Bottom';
End;

{ X3 and R80 already at their new places (X3PlaceR1 has run) }
Function X3Placed : Boolean;
Begin
    Result := CompAt('X3', 'DM3D-SF', 270, 44.074998, 11.454892, 0.002) And CompAt('R80', 'R0402', 90, 40.850000, 3.799986, 0.002);
End;


Procedure Bad(S : String);
Begin
    NBad := NBad + 1;
    If NBad <= 30 Then Report := Report + S + '; ';
End;

{ keep-out box k (1..2): name, and x0 y0 x1 y1 in board mm }
Function KBox(k : Integer; Var x0, y0, x1, y1 : Double) : String;
Begin
    Result := '';
    If k = 1 Then Begin Result := 'HIROSE_LONG'; x0 := 42.500000; y0 := 7.805000; x1 := 44.600000; y1 := 16.405000; End;
    If k = 2 Then Begin Result := 'HIROSE_SMALL'; x0 := 38.300000; y0 := 10.855000; x1 := 40.400000; y1 := 13.455000; End;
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
    k, n : Integer;
    hit : Boolean;
    x0, y0, x1, y1 : Double;
    what : String;
Begin
    n := 0;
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
                    what := 'via (' + FormatFloat('0.000', x0) + ', ' + FormatFloat('0.000', y0) + ')';
                End;
            End
            Else If (O.Layer = eBottomLayer) Or ((O.ObjectId = ePadObject) And (O.Layer = eMultiLayer)) Then
            Begin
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
                Bad(what + ' ' + NN(O) + ' within 0.09 mm of ' + KBox(k, x0, y0, x1, y1));
        End;
        n := n + 1;
        O := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    Report := Report + IntToStr(n) + ' objects checked; ';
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

Procedure X3KeepoutR1;
Var
    F : IPCB_Fill;
    k, n : Integer;
    x0, y0, x1, y1 : Double;
    nm : String;
Begin
    Brd := GuardBoard('X3KeepoutR1');
    If Brd = Nil Then Exit;
    Report := '';
    NBad := 0;
    If Not X3Placed Then
    Begin
        ShowMessage('Refusing (X3KeepoutR1): ' + CompWhere('X3') + '; ' + CompWhere('R80') + '. Run X3PlaceR1 and PlaceX3Rot_R1 first; nothing changed.');
        Exit;
    End;
    n := 0;
    For k := 1 To 2 Do n := n + FillsAt(k);
    If n > 0 Then
    Begin
        ShowMessage('Refusing (X3KeepoutR1): ' + IntToStr(n) + ' of these keep-out fills already exist; nothing changed.');
        Exit;
    End;
    CheckCopper;
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing (X3KeepoutR1): ' + IntToStr(NBad) + ' Bottom copper object(s) within 0.09 mm of a keep-out box ' +
            '(run PlaceX3Rot_R1 first, or fix these); nothing changed. ' + Report);
        Exit;
    End;
    PCBServer.PreProcess;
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
    PCBServer.PostProcess;
    Brd.ViewManager_FullUpdate;
    n := 0;
    For k := 1 To 2 Do
    Begin
        If FillsAt(k) <> 1 Then Bad(KBox(k, x0, y0, x1, y1) + ' fill not found once after adding')
        Else n := n + 1;
    End;
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE (X3KeepoutR1): ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it. ' + Report)
    Else
        ShowMessage('X3KeepoutR1 OK: ' + IntToStr(n) + ' Bottom keep-out fills added (HIROSE_LONG + HIROSE_SMALL). ' + Report +
            'Check their restrictions in the Properties panel, then Repour All, AsarRebuildConn, DRC, save.');
End;

{ AsarX3Place_R1.pas -- GENERATED 2026-12-06 by tools/route/x3_rot/emit_scripts.py from tools/route/x3_rot/parts.json;
  do not edit by hand. Asar Feather Rev 1, X3 turn (tools/route/x3_rot/README.md), step (a) of 3.
  X3PlaceR1 turns X3 (Hirose DM3D-SF, Bottom) from rotation 90 to 270 so the card mouth faces the east edge, placed by
  PAD TARGETS: pad 1 to (49.4250, 8.2550), pad 8 checked at (49.4250, 15.9550); origin (43.800, 11.405) -> (44.075, 11.455).
  R80 (R0402, Bottom, rotation 90) moves 0.10 mm south with its in-pad VCC3V3 L5-Bottom laser (40.85, 3.25) -> (40.85, 3.15).
  Refuses with NOTHING changed unless the Rev_1 board is focused and current, X3 is the DM3D-SF on the Bottom at
  rotation 90 with its origin within 0.002 mm of (43.8000, 11.4050), all its 14 pads at their FROM places within 0.002 mm
  on the Bottom, its one 3D body at its FROM box, R80 the R0402 at rotation 90 with both pads at their FROM places,
  and the R80 laser found exactly once at its FROM place and not yet at its TO place.
  Then, inside one PreProcess/PostProcess: X3 to rotation 270 (the other quarter turns only if pads 1-8 do not line
  up; reported), translated so pad 1 lands on its target; R80 translated by pad 1; the laser's Y moved 0.10 mm
  (a moved via keeps its microvia marking). NameOn/CommentOn stay False. Afterwards every pad of both parts, both
  origins, X3's body box and the laser are re-measured; any miss reads DO NOT SAVE (close without saving, reopen).
  Copper is not touched: FeatherCopper_X3Rot_R1.pas (PlaceX3Rot_R1) follows, then AsarX3Keepout_R1.pas. }

Var
    Brd : IPCB_Board;
    Report : String;
    NBad, NDone : Integer;
    FoundVia : IPCB_Via;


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


Function PadAt(D, PN : String; Var X, Y : Double; Var OnTop, OnBot : Boolean) : Integer;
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
            OnTop := (P.Layer = eTopLayer);
            OnBot := (P.Layer = eBottomLayer);
            Result := Result + 1;
        End;
        P := It.NextPCBObject;
    End;
    C.GroupIterator_Destroy(It);
End;

Function NPadsOf(D : String) : Integer;
Var
    C  : IPCB_Component;
    It : IPCB_GroupIterator;
    P  : IPCB_Pad;
Begin
    Result := -1;
    C := Brd.GetPcbComponentByRefDes(D);
    If C = Nil Then Exit;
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

Procedure Bad(S : String);
Begin
    NBad := NBad + 1;
    If NBad <= 30 Then Report := Report + S + '; ';
End;

Procedure Check(D, PN : String; PX, PY : Double; What : String);
Var
    x, y : Double;
    t, b : Boolean;
    n : Integer;
Begin
    t := False;
    b := False;
    n := PadAt(D, PN, x, y, t, b);
    If n <> 1 Then
    Begin
        Bad(What + ' ' + D + '-' + PN + ' found ' + IntToStr(n) + ' times');
        Exit;
    End;
    If (Abs(x - PX) > 0.002) Or (Abs(y - PY) > 0.002) Or (Not b) Then
        Bad(What + ' ' + D + '-' + PN + ' at ' + FormatFloat('0.0000', x) + ',' + FormatFloat('0.0000', y) +
            ' (plan ' + FormatFloat('0.0000', PX) + ',' + FormatFloat('0.0000', PY) + ' Bottom)');
End;

{ bodies of Ref: how many, and how many match the box within 0.02 mm (outline bounding box) }
Function Bodies(Ref : String; Var NMatch : Integer; X0, Y0, X1, Y1 : Double) : Integer;
Var
    It : IPCB_BoardIterator;
    B  : IPCB_ComponentBody;
    Rc : TCoordRect;
    a0, b0, a1, b1 : Double;
Begin
    Result := 0;
    NMatch := 0;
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
                a0 := CoordToMMs(Rc.Left - Brd.XOrigin);
                b0 := CoordToMMs(Rc.Bottom - Brd.YOrigin);
                a1 := CoordToMMs(Rc.Right - Brd.XOrigin);
                b1 := CoordToMMs(Rc.Top - Brd.YOrigin);
                If (Abs(a0 - X0) < 0.02) And (Abs(b0 - Y0) < 0.02) And (Abs(a1 - X1) < 0.02) And (Abs(b1 - Y1) < 0.02) Then
                    NMatch := NMatch + 1
                Else
                    Report := Report + Ref + ' body box ' + FormatFloat('0.000', a0) + '..' + FormatFloat('0.000', a1) + ' x ' +
                              FormatFloat('0.000', b0) + '..' + FormatFloat('0.000', b1) + '; ';
            End;
        End;
        B := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

{ VCC3V3 L5-Bottom lasers of hole 0.15 at (X, Y) within 0.002 mm; the last one found is kept in FoundVia }
Function LasersAt(X, Y : Double) : Integer;
Var
    It : IPCB_BoardIterator;
    O  : IPCB_Via;
    nm : String;
Begin
    Result := 0;
    FoundVia := Nil;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eViaObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    O := It.FirstPCBObject;
    While O <> Nil Do
    Begin
        nm := '';
        If O.Net <> Nil Then nm := O.Net.Name;
        If (nm = 'VCC3V3') And (Abs(CoordToMMs(O.HoleSize) - 0.1500) < 0.002) And
           (Abs(CoordToMMs(O.X - Brd.XOrigin) - X) < 0.002) And (Abs(CoordToMMs(O.Y - Brd.YOrigin) - Y) < 0.002) And
           (O.LowLayer = eMidLayer4) And (O.HighLayer = eBottomLayer) Then
        Begin
            Result := Result + 1;
            FoundVia := O;
        End;
        O := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

Procedure Place(D : String; Rot : Double; P1, P2 : String; X1, Y1, X2, Y2 : Double);
Var
    C : IPCB_Component;
    k : Integer;
    R, BestR, E, BestE : Double;
    ax, ay, bx, by : Double;
    t, b : Boolean;
Begin
    C := Brd.GetPcbComponentByRefDes(D);
    If C = Nil Then
    Begin
        Bad(D + ' missing');
        Exit;
    End;
    If RotOff(C.Rotation, Rot) > 0.01 Then
    Begin
        C.BeginModify;
        C.Rotation := Rot;
        C.EndModify;
    End;
    BestR := Rot;
    BestE := 1000;
    If (PadAt(D, P1, ax, ay, t, b) = 1) And (PadAt(D, P2, bx, by, t, b) = 1) Then
        BestE := Abs((bx - ax) - (X2 - X1)) + Abs((by - ay) - (Y2 - Y1));
    If BestE > 0.005 Then
    Begin
        For k := 1 To 3 Do
        Begin
            R := Rot + 90 * k;
            If R >= 360 Then R := R - 360;
            C.BeginModify;
            C.Rotation := R;
            C.EndModify;
            If (PadAt(D, P1, ax, ay, t, b) = 1) And (PadAt(D, P2, bx, by, t, b) = 1) Then
            Begin
                E := Abs((bx - ax) - (X2 - X1)) + Abs((by - ay) - (Y2 - Y1));
                If E < BestE Then
                Begin
                    BestE := E;
                    BestR := R;
                End;
            End;
        End;
        C.BeginModify;
        C.Rotation := BestR;
        C.EndModify;
        Report := Report + D + ' plan rotation ' + FormatFloat('0', Rot) + ' did not line up ' + P1 + '-' + P2 + ', used ' + FormatFloat('0', BestR) + '; ';
    End;
    If PadAt(D, P1, ax, ay, t, b) <> 1 Then
    Begin
        Bad(D + '-' + P1 + ' not found after the turn');
        Exit;
    End;
    C.BeginModify;
    C.X := C.X + MMsToCoord(X1 - ax);
    C.Y := C.Y + MMsToCoord(Y1 - ay);
    C.NameOn := False;
    C.CommentOn := False;
    C.EndModify;
    NDone := NDone + 1;
End;

Procedure X3PlaceR1;
Var
    V : IPCB_Via;
    n, nm : Integer;
Begin
    Brd := GuardBoard('X3PlaceR1');
    If Brd = Nil Then Exit;
    Report := '';
    NBad := 0;
    NDone := 0;
    { guard: X3 and R80 at their FROM places, every pad, the X3 body, the R80 laser }
    If Not CompAt('X3', 'DM3D-SF', 90, 43.799960, 11.404981, 0.002) Then Bad('FROM ' + CompWhere('X3') + ' (plan DM3D-SF (43.8000, 11.4050) rotation 90 Bottom)');
    If Not CompAt('R80', 'R0402', 90, 40.850005, 3.899990, 0.002) Then Bad('FROM ' + CompWhere('R80') + ' (plan R0402 (40.8500, 3.9000) rotation 90 Bottom)');
    n := NPadsOf('X3');
    If n <> 14 Then Bad('X3 has ' + IntToStr(n) + ' pads (plan 14)');
    n := NPadsOf('R80');
    If n <> 2 Then Bad('R80 has ' + IntToStr(n) + ' pads (plan 2)');
    Check('X3', '1', 38.449961, 14.604873, 'FROM');
    Check('X3', '2', 38.449961, 13.505053, 'FROM');
    Check('X3', '3', 38.449961, 12.404979, 'FROM');
    Check('X3', '4', 38.449961, 11.304905, 'FROM');
    Check('X3', '5', 38.449961, 10.205085, 'FROM');
    Check('X3', '6', 38.449961, 9.105011, 'FROM');
    Check('X3', '7', 38.449961, 8.004937, 'FROM');
    Check('X3', '8', 38.449961, 6.904863, 'FROM');
    Check('X3', 'A', 49.250041, 17.004919, 'FROM');
    Check('X3', 'B', 47.674987, 5.779897, 'FROM');
    Check('X3', 'G1', 38.574929, 5.704967, 'FROM');
    Check('X3', 'G2', 46.174863, 5.455031, 'FROM');
    Check('X3', 'G3', 46.824849, 17.404969, 'FROM');
    Check('X3', 'G4', 38.574929, 17.054957, 'FROM');
    Check('R80', '1', 40.850005, 3.250004, 'FROM');
    Check('R80', '2', 40.850005, 4.549976, 'FROM');
    n := Bodies('X3', nm, 38.075000, 5.430000, 49.525000, 17.380000);
    If (n <> 1) Or (nm <> 1) Then Bad('X3 has ' + IntToStr(n) + ' 3D bodies, ' + IntToStr(nm) + ' at the FROM box (want 1 and 1)');
    If LasersAt(40.8500, 3.2500) <> 1 Then Bad('R80 laser not found exactly once at (40.8500, 3.2500)');
    V := FoundVia;
    If LasersAt(40.8500, 3.1500) <> 0 Then Bad('a laser already sits at the R80 TO place (40.8500, 3.1500)');
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing (X3PlaceR1), nothing changed (' + IntToStr(NBad) + ' problems): ' + Report);
        Exit;
    End;
    PCBServer.PreProcess;
    Place('X3', 270.0, '1', '8', 49.425000, 8.255000, 49.425000, 15.955010);
    Place('R80', 90.0, '1', '2', 40.850000, 3.150000, 40.850000, 4.449972);
    V.BeginModify;
    V.Y := V.Y + MMsToCoord(-0.1000);
    V.EndModify;
    PCBServer.PostProcess;
    { check: both parts at their TO places, every pad, the X3 body, the laser }
    If Not CompAt('X3', 'DM3D-SF', 270, 44.074998, 11.454892, 0.002) Then Bad('TO ' + CompWhere('X3') + ' (plan (44.0750, 11.4549) rotation 270 Bottom)');
    If Not CompAt('R80', 'R0402', 90, 40.850000, 3.799986, 0.002) Then Bad('TO ' + CompWhere('R80') + ' (plan (40.8500, 3.8000) rotation 90 Bottom)');
    Check('X3', '1', 49.425000, 8.255000, 'TO');
    Check('X3', '2', 49.425000, 9.354820, 'TO');
    Check('X3', '3', 49.425000, 10.454894, 'TO');
    Check('X3', '4', 49.425000, 11.554968, 'TO');
    Check('X3', '5', 49.425000, 12.654788, 'TO');
    Check('X3', '6', 49.425000, 13.754862, 'TO');
    Check('X3', '7', 49.425000, 14.854936, 'TO');
    Check('X3', '8', 49.425000, 15.955010, 'TO');
    Check('X3', 'A', 38.624920, 5.854954, 'TO');
    Check('X3', 'B', 40.199974, 17.079976, 'TO');
    Check('X3', 'G1', 49.300032, 17.154906, 'TO');
    Check('X3', 'G2', 41.700098, 17.404842, 'TO');
    Check('X3', 'G3', 41.050112, 5.454904, 'TO');
    Check('X3', 'G4', 49.300032, 5.804916, 'TO');
    Check('R80', '1', 40.850000, 3.150000, 'TO');
    Check('R80', '2', 40.850000, 4.449972, 'TO');
    n := Bodies('X3', nm, 38.349958, 5.479873, 49.799958, 17.429873);
    If (n <> 1) Or (nm <> 1) Then Bad('X3 has ' + IntToStr(n) + ' 3D bodies, ' + IntToStr(nm) + ' at the TO box (want 1 and 1)');
    If LasersAt(40.8500, 3.1500) <> 1 Then Bad('R80 laser not found exactly once at its TO place (40.8500, 3.1500)');
    If LasersAt(40.8500, 3.2500) <> 0 Then Bad('a laser is still at the R80 FROM place (40.8500, 3.2500)');
    Brd.ViewManager_FullUpdate;
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE (X3PlaceR1): ' + IntToStr(NBad) + ' check(s) failed after placing ' + IntToStr(NDone) +
            ' of 2 parts. Close the PcbDoc WITHOUT saving and reopen it. ' + Report)
    Else
        ShowMessage('X3PlaceR1 OK: X3 turned to 270 and placed by pad targets, R80 and its laser 0.10 mm south; ' +
            '16 pads, both origins, the X3 body box and the laser re-measured. ' + Report +
            'Next: PlaceX3Rot_R1 (FeatherCopper_X3Rot_R1.pas).');
End;

{ AsarX3Place_R3.pas -- GENERATED 2026-12-06 by tools/route/x3_rot/emit_scripts.py from tools/route/x3_rot/parts.json and
  tools/route/x3_rot/work/bodies_measured.json; do not edit by hand. X3 turn, step (a) of 3 (tools/route/x3_rot/README.md).
  PlaceX3Turn turns the Hirose DM3D-SF X3 on the Bottom from rotation 90 at (43.800, 11.405) to rotation 270 by PAD
  TARGETS: pad 1 -> (49.4250, 8.2550), pad 8 -> (49.4250, 15.9550) (card mouth to the east edge), origin then (44.0750, 11.4550);
  and moves R80 (R0402, Bottom, rotation 90) 0.10 mm south with its in-pad VCC3V3 laser (L5-Bottom 0.30/0.15),
  which is removed at (40.8500, 3.2500) and placed again at (40.8500, 3.1500) (same net, size, hole, span; mark_microvias re-marks it).
  Refuses with NOTHING changed unless Rev_2/Asar_feather.PrjPcb/asar_feather.PcbDoc is focused (path built from
  Chr(92), checked on DM_FullPath and Brd.FileName) and: X3 is DM3D-SF on the Bottom at rotation 90 with its origin
  within 0.002 mm and exactly 14 pads, each at its FROM centre within 0.002 mm with its net; R80 is R0402 on the
  Bottom at rotation 90 with 2 pads likewise; the laser is found exactly once at its old centre and no via sits at
  its new one; X3 and R80 each own exactly one Mechanical-13 body on its saved box (0.005 mm).
  Afterwards all 16 pads are re-measured (0.001 mm, Bottom), X3 origin/rotation (0.002 mm), both body boxes
  (Mechanical 13, 0.005 mm) and the laser (exactly once at the new centre, none at the old). Any miss shows
  DO NOT SAVE: close the PcbDoc WITHOUT saving and reopen it. An Altium script-error box after the moves means the
  same. The R80 laser is found by ViaOne (Nil unless exactly one), so a lookup miss refuses before any move.
  Designators/comments stay hidden (False today).
  Copper is not touched here: FeatherCopper_X3Rot_R3.pas (PlaceX3Rot_R3) follows, then AsarX3Keepout_R3.pas. }

Var
    Brd : IPCB_Board;
    Report : String;
    NBad, NDone, NPadOk, NViaHit : Integer;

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

{ precondition on a part: footprint, Bottom, rotation, pad count; origin too when ChkOrg }
Procedure PreComp(Ref, Pat : String; NP : Integer; Rot, X, Y : Double; ChkOrg : Boolean);
Var
    C : IPCB_Component;
    cx, cy : Double;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then
    Begin
        Fail(Ref + ' is not on the board');
        Exit;
    End;
    If C.Pattern <> Pat Then Fail(Ref + ' footprint is ' + C.Pattern + ', expected ' + Pat);
    If C.Layer <> eBottomLayer Then Fail(Ref + ' is not on the Bottom');
    If NPadsOf(Ref) <> NP Then Fail(Ref + ' has ' + IntToStr(NPadsOf(Ref)) + ' pads, expected ' + IntToStr(NP));
    cx := CoordToMMs(C.X - Brd.XOrigin);
    cy := CoordToMMs(C.Y - Brd.YOrigin);
    If ChkOrg And ((Abs(cx - X) > 0.002) Or (Abs(cy - Y) > 0.002)) Then
        Fail(Ref + ' origin is ' + FmtXY(cx, cy) + ', expected ' + FmtXY(X, Y));
    If RotOff(C.Rotation, Rot) > 0.01 Then
        Fail(Ref + ' rotation is ' + FormatFloat('0.###', C.Rotation) + ', expected ' + FormatFloat('0.###', Rot));
End;

{ a pad at (X, Y) within Tol on the Bottom (and with net Net when ChkNet); counts NPadOk when it is }
Procedure PadOk(Ref, PN, Net : String; X, Y, Tol : Double; ChkNet : Boolean; What : String);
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
    If ChkNet And (pnet <> Net) Then
        Fail(What + ' ' + Ref + '-' + PN + ' net is "' + pnet + '", expected "' + Net + '"');
    If (Abs(px - X) > Tol) Or (Abs(py - Y) > Tol) Or (Not b) Then
        Fail(What + ' ' + Ref + '-' + PN + ' is at ' + FmtXY(px, py) + ', expected ' + FmtXY(X, Y) + ' on the Bottom')
    Else
        NPadOk := NPadOk + 1;
End;

{ THE via of net Net at (X, Y) within 0.002 mm with this size, hole and span (LowLayer = the upper layer):
  Nil unless exactly one matches; NViaHit holds the number found. The via comes back as the function result
  (the FindVia / NetByName pattern of the scripts that ran on this board), never through a Var parameter. }
Function ViaOne(Net : String; X, Y, S, H : Double; Lo, Hi : TLayer) : IPCB_Via;
Var
    It : IPCB_BoardIterator;
    O  : IPCB_Via;
    nm : String;
Begin
    Result := Nil;
    NViaHit := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eViaObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    O := It.FirstPCBObject;
    While O <> Nil Do
    Begin
        nm := '';
        If O.Net <> Nil Then nm := O.Net.Name;
        If (Abs(CoordToMMs(O.X - Brd.XOrigin) - X) < 0.002) And (Abs(CoordToMMs(O.Y - Brd.YOrigin) - Y) < 0.002) And
           (nm = Net) And (Abs(CoordToMMs(O.Size) - S) < 0.002) And (Abs(CoordToMMs(O.HoleSize) - H) < 0.002) And
           (O.LowLayer = Lo) And (O.HighLayer = Hi) Then
        Begin
            NViaHit := NViaHit + 1;
            Result := O;
        End;
        O := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    If NViaHit <> 1 Then Result := Nil;
End;

{ any via whose centre is within 0.002 mm of (X, Y) }
Function AnyViaAt(X, Y : Double) : Integer;
Var
    It : IPCB_BoardIterator;
    O  : IPCB_Via;
Begin
    Result := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eViaObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    O := It.FirstPCBObject;
    While O <> Nil Do
    Begin
        If (Abs(CoordToMMs(O.X - Brd.XOrigin) - X) < 0.002) And (Abs(CoordToMMs(O.Y - Brd.YOrigin) - Y) < 0.002) Then
            Result := Result + 1;
        O := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

{ part Ref owns exactly one 3D body, on Mechanical 13, whose extent is (X0, Y0)-(X1, Y1) within 0.005 mm }
Procedure BodyOk(Ref : String; X0, Y0, X1, Y1 : Double; What : String);
Var
    Cm : IPCB_Component;
    GI : IPCB_GroupIterator;
    O  : IPCB_Primitive;
    R  : TCoordRect;
    nb, ok : Integer;
    got : String;
Begin
    Cm := Brd.GetPcbComponentByRefDes(Ref);
    If Cm = Nil Then
    Begin
        Fail(What + ' ' + Ref + ' missing');
        Exit;
    End;
    nb := 0;
    ok := 0;
    got := '';
    GI := Cm.GroupIterator_Create;
    GI.AddFilter_ObjectSet(MkSet(eComponentBodyObject));
    O := GI.FirstPCBObject;
    While O <> Nil Do
    Begin
        nb := nb + 1;
        R := O.BoundingRectangle;
        got := got + ' ' + FmtXY(CoordToMMs(R.Left - Brd.XOrigin), CoordToMMs(R.Bottom - Brd.YOrigin)) + '-' +
               FmtXY(CoordToMMs(R.Right - Brd.XOrigin), CoordToMMs(R.Top - Brd.YOrigin));
        If (Abs(CoordToMMs(R.Left - Brd.XOrigin) - X0) <= 0.005) And (Abs(CoordToMMs(R.Bottom - Brd.YOrigin) - Y0) <= 0.005) And
           (Abs(CoordToMMs(R.Right - Brd.XOrigin) - X1) <= 0.005) And (Abs(CoordToMMs(R.Top - Brd.YOrigin) - Y1) <= 0.005) And
           (O.Layer = eMechanical13) Then ok := ok + 1;
        O := GI.NextPCBObject;
    End;
    Cm.GroupIterator_Destroy(GI);
    If (nb <> 1) Or (ok <> 1) Then
        Fail(What + ' ' + Ref + ' owns ' + IntToStr(nb) + ' body/bodies,' + got + '; expected one Mechanical-13 body ' +
             FmtXY(X0, Y0) + '-' + FmtXY(X1, Y1));
End;

{ turn part D to Rot (trying the other quarter turns only if pads P1-P2 do not line up), then translate it so
  pad P1 lands on (X1, Y1); AsarMountPlace.pas Place without the side change (both parts stay on the Bottom) }
Procedure Place(D : String; Rot : Double; P1, P2 : String; X1, Y1, X2, Y2 : Double);
Var
    C : IPCB_Component;
    k : Integer;
    R, BestR, E, BestE : Double;
    ax, ay, bx, by : Double;
    nt : String;
    b : Boolean;
Begin
    C := Brd.GetPcbComponentByRefDes(D);
    If C = Nil Then
    Begin
        Fail(D + ' missing at the move');
        Exit;
    End;
    If Abs(C.Rotation - Rot) > 0.01 Then
    Begin
        C.BeginModify;
        C.Rotation := Rot;
        C.EndModify;
    End;
    BestR := Rot;
    BestE := 1000;
    If (PadInfo(D, P1, ax, ay, nt, b) = 1) And (PadInfo(D, P2, bx, by, nt, b) = 1) Then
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
            If (PadInfo(D, P1, ax, ay, nt, b) = 1) And (PadInfo(D, P2, bx, by, nt, b) = 1) Then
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
        Fail(D + ' plan rotation ' + FormatFloat('0', Rot) + ' did not line up ' + P1 + '-' + P2 + ', used ' + FormatFloat('0', BestR));
    End;
    If PadInfo(D, P1, ax, ay, nt, b) <> 1 Then
    Begin
        Fail(D + '-' + P1 + ' not found after the turn');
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

Procedure PlaceX3Turn;
Var
    OldV, NewV : IPCB_Via;
    N : IPCB_Net;
Begin
    Brd := GuardBoard('PlaceX3Turn');
    If Brd = Nil Then Exit;
    Report := '';
    NBad := 0;
    NDone := 0;
    NPadOk := 0;
    If CompAt('X3', 'DM3D-SF', 270.0, 44.0750, 11.4550, 0.002) Then
    Begin
        ShowMessage('PlaceX3Turn: X3 is already at rotation 270, origin (44.0750, 11.4550); nothing changed.');
        Exit;
    End;

    { ---- preconditions: nothing changes unless all of them hold ---- }
    PreComp('X3', 'DM3D-SF', 14, 90.0, 43.8000, 11.4050, True);
    PreComp('R80', 'R0402', 2, 90.0, 0, 0, False);
    PadOk('X3', '1', 'SD-DAT2', 38.4500, 14.6049, 0.002, True, 'FROM');
    PadOk('X3', '2', 'SD-DAT3', 38.4500, 13.5051, 0.002, True, 'FROM');
    PadOk('X3', '3', 'SD-CMD', 38.4500, 12.4050, 0.002, True, 'FROM');
    PadOk('X3', '4', 'VCC3V3', 38.4500, 11.3049, 0.002, True, 'FROM');
    PadOk('X3', '5', 'SD-CLK', 38.4500, 10.2051, 0.002, True, 'FROM');
    PadOk('X3', '6', 'GND', 38.4500, 9.1050, 0.002, True, 'FROM');
    PadOk('X3', '7', 'SD-DAT0', 38.4500, 8.0049, 0.002, True, 'FROM');
    PadOk('X3', '8', 'SD-DAT1', 38.4500, 6.9049, 0.002, True, 'FROM');
    PadOk('X3', 'A', '', 49.2500, 17.0049, 0.002, True, 'FROM');
    PadOk('X3', 'B', '', 47.6750, 5.7799, 0.002, True, 'FROM');
    PadOk('X3', 'G1', 'GND', 38.5749, 5.7050, 0.002, True, 'FROM');
    PadOk('X3', 'G2', 'GND', 46.1749, 5.4550, 0.002, True, 'FROM');
    PadOk('X3', 'G3', 'GND', 46.8248, 17.4050, 0.002, True, 'FROM');
    PadOk('X3', 'G4', 'GND', 38.5749, 17.0550, 0.002, True, 'FROM');
    PadOk('R80', '1', 'VCC3V3', 40.8500, 3.2500, 0.002, True, 'FROM');
    PadOk('R80', '2', 'N$LD0B', 40.8500, 4.5500, 0.002, True, 'FROM');
    OldV := ViaOne('VCC3V3', 40.8500, 3.2500, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
    If OldV = Nil Then
        Fail('R80 laser (VCC3V3 L5-Bottom 0.30/0.15) not found exactly once at (40.8500, 3.2500) (' + IntToStr(NViaHit) + ' found)');
    If AnyViaAt(40.8500, 3.1500) <> 0 Then
        Fail('a via already sits at the new R80 laser centre (40.8500, 3.1500)');
    BodyOk('X3', 38.0751, 5.4300, 49.5251, 17.3800, 'FROM');
    BodyOk('R80', 40.6000, 3.4000, 41.1000, 4.4000, 'FROM');
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing: ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Report);
        Exit;
    End;
    NPadOk := 0;

    { ---- moves: X3 turned by pad targets, R80 0.10 mm south ---- }
    PCBServer.PreProcess;
    Place('X3', 270.0, '1', '8', 49.4250, 8.2550, 49.4250, 15.9550);
    Place('R80', 90.0, '1', '2', 40.8500, 3.1500, 40.8500, 4.4500);
    PCBServer.PostProcess;

    { ---- R80's in-pad laser: removed at its old centre, placed again at the new one (emit_copper's V pattern) ---- }
    OldV := ViaOne('VCC3V3', 40.8500, 3.2500, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
    If OldV <> Nil Then
    Begin
        N := OldV.Net;
        Brd.RemovePCBObject(OldV);
        NewV := PCBServer.PCBObjectFactory(eViaObject, eNoDimension, eCreate_Default);
        NewV.X := Brd.XOrigin + MMsToCoord(40.8500); NewV.Y := Brd.YOrigin + MMsToCoord(3.1500);
        NewV.Size := MMsToCoord(0.3000); NewV.HoleSize := MMsToCoord(0.1500);
        NewV.LowLayer := eMidLayer4; NewV.HighLayer := eBottomLayer;
        NewV.Net := N; Brd.AddPCBObject(NewV); N.AddPCBObject(NewV);
        NDone := NDone + 1;
    End
    Else
        Fail('R80 laser vanished before its move');
    Brd.ViewManager_FullUpdate;

    { ---- re-measure: every pad (0.001 mm), X3 origin/rotation, both bodies, the laser ---- }
    PadOk('X3', '1', 'SD-DAT2', 49.4250, 8.2550, 0.001, True, 'TO');
    PadOk('X3', '2', 'SD-DAT3', 49.4250, 9.3548, 0.001, True, 'TO');
    PadOk('X3', '3', 'SD-CMD', 49.4250, 10.4549, 0.001, True, 'TO');
    PadOk('X3', '4', 'VCC3V3', 49.4250, 11.5550, 0.001, True, 'TO');
    PadOk('X3', '5', 'SD-CLK', 49.4250, 12.6548, 0.001, True, 'TO');
    PadOk('X3', '6', 'GND', 49.4250, 13.7549, 0.001, True, 'TO');
    PadOk('X3', '7', 'SD-DAT0', 49.4250, 14.8550, 0.001, True, 'TO');
    PadOk('X3', '8', 'SD-DAT1', 49.4250, 15.9550, 0.001, True, 'TO');
    PadOk('X3', 'A', '', 38.6250, 5.8550, 0.001, True, 'TO');
    PadOk('X3', 'B', '', 40.2000, 17.0800, 0.001, True, 'TO');
    PadOk('X3', 'G1', 'GND', 49.3001, 17.1549, 0.001, True, 'TO');
    PadOk('X3', 'G2', 'GND', 41.7001, 17.4049, 0.001, True, 'TO');
    PadOk('X3', 'G3', 'GND', 41.0502, 5.4549, 0.001, True, 'TO');
    PadOk('X3', 'G4', 'GND', 49.3001, 5.8049, 0.001, True, 'TO');
    PadOk('R80', '1', 'VCC3V3', 40.8500, 3.1500, 0.001, True, 'TO');
    PadOk('R80', '2', 'N$LD0B', 40.8500, 4.4500, 0.001, True, 'TO');
    If Not CompAt('X3', 'DM3D-SF', 270.0, 44.0750, 11.4550, 0.002) Then Fail('X3 origin/rotation after the turn is not 270 at (44.0750, 11.4550)');
    BodyOk('X3', 38.3499, 5.4799, 49.7999, 17.4299, 'TO');
    BodyOk('R80', 40.6000, 3.3000, 41.1000, 4.3000, 'TO');
    NewV := ViaOne('VCC3V3', 40.8500, 3.1500, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
    If NewV = Nil Then Fail('R80 laser not found once at (40.8500, 3.1500) (' + IntToStr(NViaHit) + ' found)');
    If AnyViaAt(40.8500, 3.2500) <> 0 Then Fail('a via is still at the old R80 laser centre (40.8500, 3.2500)');
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE: ' + IntToStr(NBad) + ' check(s) failed after the moves (' + IntToStr(NPadOk) +
            ' of 16 pads in place, ' + IntToStr(NDone) + ' of 3 moves done). Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Report)
    Else
        ShowMessage('PlaceX3Turn OK: X3 rotation 270, origin (44.0750, 11.4550); R80 0.10 mm south; ' + IntToStr(NDone) + ' of 3 moves (X3, R80, laser); ' +
            IntToStr(NPadOk) + ' of 16 pads within 0.001 mm; X3 and R80 bodies on Mechanical 13 at their new boxes; laser moved. ' +
            'Next: PlaceX3Rot_R3 (FeatherCopper_X3Rot_R3.pas). Save only after the copper and keep-out scripts report success.');
End;

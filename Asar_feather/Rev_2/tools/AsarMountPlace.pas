{ AsarMountPlace.pas -- GENERATED 2026-12-02 by tools/route/mount_fix/emit_scripts.py from tools/route/mount_fix/parts.json;
  do not edit by hand. Level 1 mounting-hole fix, all four corners (tools/route/mount_fix/README.md), step (a) of 3.
  PlaceMount places the 11 parts of the merged plan by PAD TARGETS (AsarC11Place.pas / AsarLtcPlace3.pas pattern):
  LD3 (hole A), LD4 (hole A), LD5 (hole A), R136 (hole A), U10 (hole B), C168 (hole B), C161 (hole B), R80 (hole C), R82 (hole C), U4 (hole D), C11 (hole D).
  Flips to the Bottom: R80, R82. Turns: R136, U10.
  Refuses with NOTHING changed unless Rev_2\Asar_feather.PrjPcb\asar_feather.PcbDoc is focused and every part is on
  its plan side with exactly its plan pads, each at its plan FROM position within 0.005 mm on the FROM side.
  Then, inside one PreProcess/PostProcess, each part is flipped if the plan says so, set to its plan rotation (the
  other three quarter turns are tried only if the plan rotation does not line its two orientation pads up; the
  report names any such part), translated so its anchor pad lands on its target, and NameOn/CommentOn are set
  False (they are False on the board today). Component-owned silk (cathode dots, U4 outline and pin-1 dot, U10
  pin-1 tick), hidden texts and 3D bodies move with their parts. Afterwards EVERY pad is checked at its TO position
  within 0.005 mm and on its TO side; any pad off plan is listed: Undo (Ctrl+Z) if the count is not 0.
  Copper is not touched: FeatherCopper_MountFix.pas (PlaceMountFix) follows, then AsarMountSilk.pas. }

Var
    Brd : IPCB_Board;
    Report : String;
    NBad, NDone : Integer;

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

Procedure NeedSide(D : String; WantBot : Boolean; NPads : Integer);
Var
    C : IPCB_Component;
    n : Integer;
Begin
    C := Brd.GetPcbComponentByRefDes(D);
    If C = Nil Then
    Begin
        NBad := NBad + 1;
        Report := Report + D + ' missing; ';
        Exit;
    End;
    If WantBot And (C.Layer <> eBottomLayer) Then
    Begin
        NBad := NBad + 1;
        Report := Report + D + ' is not on the Bottom; ';
    End;
    If (Not WantBot) And (C.Layer <> eTopLayer) Then
    Begin
        NBad := NBad + 1;
        Report := Report + D + ' is not on the Top; ';
    End;
    n := NPadsOf(D);
    If n <> NPads Then
    Begin
        NBad := NBad + 1;
        Report := Report + D + ' has ' + IntToStr(n) + ' pads (plan ' + IntToStr(NPads) + '); ';
    End;
End;

Procedure Check(D, PN : String; PX, PY : Double; WantBot : Boolean; What : String);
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
        NBad := NBad + 1;
        Report := Report + What + ' ' + D + '-' + PN + ' found ' + IntToStr(n) + ' times; ';
        Exit;
    End;
    If (Abs(x - PX) > 0.005) Or (Abs(y - PY) > 0.005) Or (WantBot And (Not b)) Or ((Not WantBot) And (Not t)) Then
    Begin
        NBad := NBad + 1;
        Report := Report + What + ' ' + D + '-' + PN + ' at ' + FormatFloat('0.000', x) + ',' + FormatFloat('0.000', y);
        If b Then Report := Report + ' Bottom';
        If t Then Report := Report + ' Top';
        Report := Report + ' (plan ' + FormatFloat('0.000', PX) + ',' + FormatFloat('0.000', PY) + '); ';
    End;
End;

Procedure Place(D : String; ToBot : Boolean; Rot : Double; P1, P2 : String; X1, Y1, X2, Y2 : Double);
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
        NBad := NBad + 1;
        Report := Report + D + ' missing; ';
        Exit;
    End;
    If ToBot And (C.Layer <> eBottomLayer) Then
    Begin
        C.BeginModify;
        C.Layer := eBottomLayer;
        C.EndModify;
    End;
    If (Not ToBot) And (C.Layer <> eTopLayer) Then
    Begin
        C.BeginModify;
        C.Layer := eTopLayer;
        C.EndModify;
    End;
    If Abs(C.Rotation - Rot) > 0.01 Then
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
        NBad := NBad + 1;
        Report := Report + D + '-' + P1 + ' not found after the turn; ';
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

Procedure PlaceMount;
Var
    Doc : IDocument;
Begin
    Doc := GetWorkspace.DM_FocusedDocument;
    If (Doc = Nil) Or (Pos('\Rev_2\Asar_feather.PrjPcb\asar_feather.PcbDoc', Doc.DM_FullPath) = 0) Then
    Begin
        ShowMessage('Refusing: focus Asar_feather\Rev_2\Asar_feather.PrjPcb\asar_feather.PcbDoc first; nothing changed.');
        Exit;
    End;
    Brd := PCBServer.GetCurrentPCBBoard;
    If Brd = Nil Then Begin ShowMessage('Refusing: no PCB is focused; nothing changed.'); Exit; End;
    If Pos('\Rev_2\Asar_feather.PrjPcb\asar_feather.PcbDoc', Brd.FileName) = 0 Then
    Begin
        ShowMessage('Refusing: the current PCB is not Asar_feather\Rev_2\Asar_feather.PrjPcb\asar_feather.PcbDoc; nothing changed.');
        Exit;
    End;
    Report := '';
    NBad := 0;
    NDone := 0;
    { guard: every part on its FROM side with its plan pads, every pad at its FROM position }
    NeedSide('LD3', False, 2);
    Check('LD3', 'A', 4.7299, 3.0300, False, 'FROM');
    Check('LD3', 'K', 6.3301, 3.0300, False, 'FROM');
    NeedSide('LD4', False, 2);
    Check('LD4', 'A', 4.7299, 4.3300, False, 'FROM');
    Check('LD4', 'K', 6.3301, 4.3300, False, 'FROM');
    NeedSide('LD5', False, 2);
    Check('LD5', 'A', 4.7300, 6.7600, False, 'FROM');
    Check('LD5', 'K', 6.3302, 6.7600, False, 'FROM');
    NeedSide('R136', False, 2);
    Check('R136', '1', 1.9800, 5.2100, False, 'FROM');
    Check('R136', '2', 1.9800, 5.8100, False, 'FROM');
    NeedSide('U10', False, 9);
    Check('U10', '1', 4.7000, 17.5500, False, 'FROM');
    Check('U10', '2', 5.2000, 17.5500, False, 'FROM');
    Check('U10', '3', 5.7000, 17.5500, False, 'FROM');
    Check('U10', '4', 6.2000, 17.5500, False, 'FROM');
    Check('U10', '5', 6.2000, 20.4500, False, 'FROM');
    Check('U10', '6', 5.7000, 20.4500, False, 'FROM');
    Check('U10', '7', 5.2000, 20.4500, False, 'FROM');
    Check('U10', '8', 4.7000, 20.4500, False, 'FROM');
    Check('U10', 'EP', 5.4500, 19.0000, False, 'FROM');
    NeedSide('C168', True, 2);
    Check('C168', '1', 3.2750, 18.3100, True, 'FROM');
    Check('C168', '2', 4.9748, 18.3100, True, 'FROM');
    NeedSide('C161', True, 2);
    Check('C161', '1', 2.7000, 17.0500, True, 'FROM');
    Check('C161', '2', 4.0000, 17.0500, True, 'FROM');
    NeedSide('R80', False, 2);
    Check('R80', '1', 48.0500, 4.6900, False, 'FROM');
    Check('R80', '2', 46.7500, 4.6900, False, 'FROM');
    NeedSide('R82', False, 2);
    Check('R82', '1', 49.5500, 4.4000, False, 'FROM');
    Check('R82', '2', 49.5500, 5.7000, False, 'FROM');
    NeedSide('U4', False, 9);
    Check('U4', '1', 41.4500, 17.5050, False, 'FROM');
    Check('U4', '2', 41.4500, 16.2350, False, 'FROM');
    Check('U4', '3', 41.4500, 14.9650, False, 'FROM');
    Check('U4', '4', 41.4500, 13.6950, False, 'FROM');
    Check('U4', '5', 47.1500, 13.6950, False, 'FROM');
    Check('U4', '6', 47.1500, 14.9650, False, 'FROM');
    Check('U4', '7', 47.1500, 16.2350, False, 'FROM');
    Check('U4', '8', 47.1500, 17.5050, False, 'FROM');
    Check('U4', 'EP', 44.3000, 15.6000, False, 'FROM');
    NeedSide('C11', False, 2);
    Check('C11', '1', 49.6000, 17.5050, False, 'FROM');
    Check('C11', '2', 48.3000, 17.5050, False, 'FROM');
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing, nothing changed (' + IntToStr(NBad) + ' problems): ' + Report);
        Exit;
    End;
    PCBServer.PreProcess;
    Place('LD3', False, 0.0, 'A', 'K', 5.5899, 3.0300, 7.1901, 3.0300);
    Place('LD4', False, 0.0, 'A', 'K', 5.5899, 4.3300, 7.1901, 4.3300);
    Place('LD5', False, 0.0, 'A', 'K', 5.5900, 6.7600, 7.1902, 6.7600);
    Place('R136', False, 180.0, '1', '2', 2.5800, 5.8500, 1.9800, 5.8500);
    Place('U10', False, 90.0, '1', '5', 5.0500, 15.9500, 2.1500, 17.4500);
    Place('C168', True, 0.0, '1', '2', 1.5000, 15.9500, 3.1998, 15.9500);
    Place('C161', True, 0.0, '1', '2', 2.0000, 17.1500, 3.3000, 17.1500);
    Place('R80', True, 90.0, '1', '2', 40.8500, 3.2500, 40.8500, 4.5500);
    Place('R82', True, 0.0, '1', '2', 37.7500, 3.9500, 39.0500, 3.9500);
    Place('U4', False, 0.0, '1', '5', 40.9000, 17.5050, 46.6000, 13.6950);
    Place('C11', False, 180.0, '1', '2', 49.2500, 17.0000, 47.9500, 17.0000);
    PCBServer.PostProcess;
    { check: every pad at its TO position and on its TO side }
    Check('LD3', 'A', 5.5899, 3.0300, False, 'TO');
    Check('LD3', 'K', 7.1901, 3.0300, False, 'TO');
    Check('LD4', 'A', 5.5899, 4.3300, False, 'TO');
    Check('LD4', 'K', 7.1901, 4.3300, False, 'TO');
    Check('LD5', 'A', 5.5900, 6.7600, False, 'TO');
    Check('LD5', 'K', 7.1902, 6.7600, False, 'TO');
    Check('R136', '1', 2.5800, 5.8500, False, 'TO');
    Check('R136', '2', 1.9800, 5.8500, False, 'TO');
    Check('U10', '1', 5.0500, 15.9500, False, 'TO');
    Check('U10', '2', 5.0500, 16.4500, False, 'TO');
    Check('U10', '3', 5.0500, 16.9500, False, 'TO');
    Check('U10', '4', 5.0500, 17.4500, False, 'TO');
    Check('U10', '5', 2.1500, 17.4500, False, 'TO');
    Check('U10', '6', 2.1500, 16.9500, False, 'TO');
    Check('U10', '7', 2.1500, 16.4500, False, 'TO');
    Check('U10', '8', 2.1500, 15.9500, False, 'TO');
    Check('U10', 'EP', 3.6000, 16.7000, False, 'TO');
    Check('C168', '1', 1.5000, 15.9500, True, 'TO');
    Check('C168', '2', 3.1998, 15.9500, True, 'TO');
    Check('C161', '1', 2.0000, 17.1500, True, 'TO');
    Check('C161', '2', 3.3000, 17.1500, True, 'TO');
    Check('R80', '1', 40.8500, 3.2500, True, 'TO');
    Check('R80', '2', 40.8500, 4.5500, True, 'TO');
    Check('R82', '1', 37.7500, 3.9500, True, 'TO');
    Check('R82', '2', 39.0500, 3.9500, True, 'TO');
    Check('U4', '1', 40.9000, 17.5050, False, 'TO');
    Check('U4', '2', 40.9000, 16.2350, False, 'TO');
    Check('U4', '3', 40.9000, 14.9650, False, 'TO');
    Check('U4', '4', 40.9000, 13.6950, False, 'TO');
    Check('U4', '5', 46.6000, 13.6950, False, 'TO');
    Check('U4', '6', 46.6000, 14.9650, False, 'TO');
    Check('U4', '7', 46.6000, 16.2350, False, 'TO');
    Check('U4', '8', 46.6000, 17.5050, False, 'TO');
    Check('U4', 'EP', 43.7500, 15.6000, False, 'TO');
    Check('C11', '1', 49.2500, 17.0000, False, 'TO');
    Check('C11', '2', 47.9500, 17.0000, False, 'TO');
    Brd.ViewManager_FullUpdate;
    ShowMessage('PlaceMount: placed ' + IntToStr(NDone) + ' of 11 parts (36 pads checked). Pads off plan: ' + IntToStr(NBad) + '. ' + Report +
        'Undo if that is not 0; else run PlaceMountFix (FeatherCopper_MountFix.pas).');
End;

{ AsarLedPlace.pas -- 2026-11-27, DONE LED LD5 + R135 and UART activity LED LD6 + R136 (docs/led_port.md,
  tools/route/led_port). Run after the ECO has added the four parts.
  Puts them on the TOP in the west pocket between X1, LD3/LD4 and U2 (0 existing copper disturbed):
    LD5 rot 0 (anode west, cathode east like LD3/LD4), A (4.73, 6.76) K (6.33, 6.76) -- LD3/LD4's column
    R135 rot 90, pad 1 DONE (4.73, 5.21), pad 2 (4.73, 5.81) -- under LD5's anode
    LD6 rot 0, A (1.98, 6.76) K (3.58, 6.76) -- same row, 2.75 mm west
    R136 rot 90, pad 1 VCC3V3 (1.98, 5.21), pad 2 (1.98, 5.81)
  Each part is anchored on its first pad, then every pad is checked within 0.005 mm and must be on the top layer.
  Designators and comments are hidden, like every chip LED and passive on this board. Refuses unless all four
  parts exist and none of them is already inside the board outline. Then run FeatherCopper_LedPort. }

Var
    Brd : IPCB_Board;
    Missing, Report : String;
    NDone, NBad : Integer;

Procedure PlaceTop(D : String; Rot : Double; PN : String; PX, PY : Double);
Var
    C  : IPCB_Component;
    It : IPCB_GroupIterator;
    P  : IPCB_Pad;
    FX, FY : TCoord;
    Got : Boolean;
Begin
    C := Brd.GetPcbComponentByRefDes(D);
    If C = Nil Then
    Begin
        Missing := Missing + D + ' ';
        Exit;
    End;
    C.BeginModify;
    If C.Layer <> eTopLayer Then C.Layer := eTopLayer;
    C.Rotation := Rot;
    C.NameOn := False;
    C.CommentOn := False;
    C.EndModify;
    Got := False;
    It := C.GroupIterator_Create;
    It.AddFilter_ObjectSet(MkSet(ePadObject));
    P := It.FirstPCBObject;
    While (P <> Nil) And (Not Got) Do
    Begin
        If P.Name = PN Then
        Begin
            FX := P.X; FY := P.Y;
            Got := True;
        End;
        P := It.NextPCBObject;
    End;
    C.GroupIterator_Destroy(It);
    If Not Got Then
    Begin
        Missing := Missing + D + '.' + PN + ' ';
        Exit;
    End;
    C.BeginModify;
    C.X := C.X + (Brd.XOrigin + MMsToCoord(PX) - FX);
    C.Y := C.Y + (Brd.YOrigin + MMsToCoord(PY) - FY);
    C.EndModify;
    NDone := NDone + 1;
End;

Procedure Check(D, PN : String; PX, PY : Double);
Var
    C  : IPCB_Component;
    It : IPCB_GroupIterator;
    P  : IPCB_Pad;
    Got : Boolean;
    x, y : Double;
Begin
    C := Brd.GetPcbComponentByRefDes(D);
    If C = Nil Then Exit;
    Got := False;
    It := C.GroupIterator_Create;
    It.AddFilter_ObjectSet(MkSet(ePadObject));
    P := It.FirstPCBObject;
    While P <> Nil Do
    Begin
        If P.Name = PN Then
        Begin
            Got := True;
            x := CoordToMMs(P.X - Brd.XOrigin);
            y := CoordToMMs(P.Y - Brd.YOrigin);
            If (Abs(x - PX) > 0.005) Or (Abs(y - PY) > 0.005) Or (P.Layer <> eTopLayer) Then
            Begin
                NBad := NBad + 1;
                Report := Report + D + '-' + PN + ' at ' + FormatFloat('0.000', x) + ',' + FormatFloat('0.000', y) + '; ';
            End;
        End;
        P := It.NextPCBObject;
    End;
    C.GroupIterator_Destroy(It);
    If Not Got Then
    Begin
        NBad := NBad + 1;
        Report := Report + D + '-' + PN + ' missing; ';
    End;
End;

Function OnBoard(D : String) : Boolean;
Var
    C : IPCB_Component;
    x, y : Double;
Begin
    Result := False;
    C := Brd.GetPcbComponentByRefDes(D);
    If C = Nil Then Exit;
    x := CoordToMMs(C.X - Brd.XOrigin);
    y := CoordToMMs(C.Y - Brd.YOrigin);
    Result := (x > -0.5) And (x < 51.3) And (y > -0.5) And (y < 23.4);
End;

Procedure InvalidateAll(Brd : IPCB_Board);
Var
    It : IPCB_BoardIterator;
    N  : IPCB_Net;
Begin
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eNetObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    N := It.FirstPCBObject;
    While N <> Nil Do
    Begin
        N.ConnectivelyInValidate;
        N := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    Brd.ConnectivelyValidateNets;
End;

Procedure AsarLedPlace;
Begin
    Brd := PCBServer.GetCurrentPCBBoard;
    If Brd = Nil Then Begin ShowMessage('Refusing: no PCB is focused.'); Exit; End;
    If Pos('\Rev_1\Asar_feather.PrjPcb\asar_feather.PcbDoc', Brd.FileName) = 0 Then
    Begin ShowMessage('Refusing: focus Asar_feather\Rev_1\Asar_feather.PrjPcb\asar_feather.PcbDoc first.'); Exit; End;
    If (Brd.GetPcbComponentByRefDes('LD5') = Nil) Or (Brd.GetPcbComponentByRefDes('LD6') = Nil) Or
       (Brd.GetPcbComponentByRefDes('R135') = Nil) Or (Brd.GetPcbComponentByRefDes('R136') = Nil) Then
    Begin ShowMessage('Refusing: run the ECO first (LD5, LD6, R135, R136 must be on the board).'); Exit; End;
    If OnBoard('LD5') Or OnBoard('LD6') Or OnBoard('R135') Or OnBoard('R136') Then
    Begin ShowMessage('Refusing: a new part is already inside the board outline; nothing changed.'); Exit; End;
    Missing := ''; Report := ''; NDone := 0; NBad := 0;
    PCBServer.PreProcess;
    PlaceTop('LD5', 0, 'A', 4.73, 6.76);
    PlaceTop('R135', 90, '1', 4.73, 5.21);
    PlaceTop('LD6', 0, 'A', 1.98, 6.76);
    PlaceTop('R136', 90, '1', 1.98, 5.21);
    PCBServer.PostProcess;
    Check('LD5', 'A', 4.73, 6.76);  Check('LD5', 'K', 6.33, 6.76);
    Check('R135', '1', 4.73, 5.21); Check('R135', '2', 4.73, 5.81);
    Check('LD6', 'A', 1.98, 6.76);  Check('LD6', 'K', 3.58, 6.76);
    Check('R136', '1', 1.98, 5.21); Check('R136', '2', 1.98, 5.81);
    InvalidateAll(Brd);
    Brd.ViewManager_FullUpdate;
    If (Missing = '') And (NBad = 0) Then
        ShowMessage('AsarLedPlace OK: ' + IntToStr(NDone) + ' parts placed, all 8 pads within 0.005 mm. Now run PlaceLedPort.')
    Else
        ShowMessage('AsarLedPlace PROBLEM: placed ' + IntToStr(NDone) + '; missing: ' + Missing + '; bad: ' + Report);
End;

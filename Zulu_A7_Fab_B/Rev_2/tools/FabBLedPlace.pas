{ FabBLedPlace.pas -- 2026-11-28, Fab B Rev 2: DONE LED LD5 + R135 and UART activity LED LD6 + R136 (docs/led_port.md,
  tools/route/led_port). Port of the Asar Feather's AsarLedPlace.pas. Run after the ECO has added the four parts.
  Puts them on the TOP (sites.py + eval_site.py):
    LD5 rot 0 (anode west, cathode east like LD1-LD4), A (21.40, 14.185) K (23.00, 14.185) -- the LED column's empty
        slot between LD3 and LD2 (the column becomes a uniform 1.6 mm pitch)
    R135 rot 90, pad 1 DONE (20.53, 13.885), pad 2 (20.53, 14.485) -- west of LD5's anode
    LD6 rot 180 (anode east), A (36.00, 20.40) K (34.40, 20.40) -- between U2's north-east corner and X1
    R136 rot 90, pad 1 VCC3V3 (36.00, 18.75), pad 2 (36.00, 19.35) -- under LD6's anode
  Each part is anchored on its first pad, then every pad is checked within 0.005 mm and must be on the top layer.
  Designators and comments are hidden, like every chip LED and passive on this board. Refuses unless all four
  parts exist and none of them is already inside the board outline. Then run the FabBCopper_LedPort script. }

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
    Result := (x > -0.5) And (x < 70.35) And (y > -0.5) And (y < 25.9);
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

Procedure FabBLedPlace;
Begin
    Brd := PCBServer.GetCurrentPCBBoard;
    If Brd = Nil Then Begin ShowMessage('Refusing: no PCB is focused.'); Exit; End;
    If Pos('\Zulu_A7_Fab_B\Rev_1_1\Imported zulu_a7.PrjPcb\zulu_a7_fab_b.PcbDoc', Brd.FileName) = 0 Then
    Begin ShowMessage('Refusing: focus Zulu_A7_Fab_B\Rev_1_1\Imported zulu_a7.PrjPcb\zulu_a7_fab_b.PcbDoc first.'); Exit; End;
    If (Brd.GetPcbComponentByRefDes('LD5') = Nil) Or (Brd.GetPcbComponentByRefDes('LD6') = Nil) Or
       (Brd.GetPcbComponentByRefDes('R135') = Nil) Or (Brd.GetPcbComponentByRefDes('R136') = Nil) Then
    Begin ShowMessage('Refusing: run the ECO first (LD5, LD6, R135, R136 must be on the board).'); Exit; End;
    If OnBoard('LD5') Or OnBoard('LD6') Or OnBoard('R135') Or OnBoard('R136') Then
    Begin ShowMessage('Refusing: a new part is already inside the board outline; nothing changed.'); Exit; End;
    Missing := ''; Report := ''; NDone := 0; NBad := 0;
    PCBServer.PreProcess;
    PlaceTop('LD5', 0, 'A', 21.40, 14.185);
    PlaceTop('R135', 90, '1', 20.53, 13.885);
    PlaceTop('LD6', 180, 'A', 36.00, 20.40);
    PlaceTop('R136', 90, '1', 36.00, 18.75);
    PCBServer.PostProcess;
    Check('LD5', 'A', 21.40, 14.185);  Check('LD5', 'K', 23.00, 14.185);
    Check('R135', '1', 20.53, 13.885); Check('R135', '2', 20.53, 14.485);
    Check('LD6', 'A', 36.00, 20.40);   Check('LD6', 'K', 34.40, 20.40);
    Check('R136', '1', 36.00, 18.75);  Check('R136', '2', 36.00, 19.35);
    InvalidateAll(Brd);
    Brd.ViewManager_FullUpdate;
    If (Missing = '') And (NBad = 0) Then
        ShowMessage('FabBLedPlace OK: ' + IntToStr(NDone) + ' parts placed, all 8 pads within 0.005 mm. Now run PlaceLedPort.')
    Else
        ShowMessage('FabBLedPlace PROBLEM: placed ' + IntToStr(NDone) + '; missing: ' + Missing + '; bad: ' + Report);
End;

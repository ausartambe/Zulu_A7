{ FabBLedLabels.pas -- 2026-11-28, Fab B Rev 2: free Top Overlay LED labels at PCBWay's minimum silk size (0.8 mm,
  0.15 mm stroke, stroke font; as the Asar Feather and no-PMOD Rev 4 labels): 'CHRG' north-west of LD4 (charging),
  'LD0' west of LD0, 'LD6' east of LD6 in its row. Spots from tools/route/led_labels/find_spots.py, checked
  independently (workflow wf_55c5f900-1b3): each 0.267-0.282 mm from pad copper / printing silk (rules 0.254), so the
  anchors must be exact. RXTX was rejected (it reads as R136's / Q1's label); LD1, LD2, LD3, LD5 have no legal spot
  (owner choice: CHRG, LD0, LD6). Refuses unless the Fab B Rev 2 board is focused and none of the texts exists yet.
  Save, then DRC. }
Procedure AddLabel(Brd : IPCB_Board; Txt : String; X, Y : Double; Rot : Integer; Var S : String);
Var
    T : IPCB_Text;
    R : TCoordRect;
Begin
    T := PCBServer.PCBObjectFactory(eTextObject, eNoDimension, eCreate_Default);
    T.XLocation := Brd.XOrigin + MMsToCoord(X);
    T.YLocation := Brd.YOrigin + MMsToCoord(Y);
    T.Layer := eTopOverlay;
    T.Text := Txt;
    T.Size := MMsToCoord(0.8000);
    T.Width := MMsToCoord(0.1500);
    T.Rotation := Rot;
    T.UseTTFonts := False;
    Brd.AddPCBObject(T);
    PCBServer.SendMessageToRobots(Brd.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, T.I_ObjectAddress);
    R := T.BoundingRectangle;
    S := S + Txt + ' x ' + FormatFloat('0.000', CoordToMMs(R.Left - Brd.XOrigin)) + '..' + FormatFloat('0.000', CoordToMMs(R.Right - Brd.XOrigin)) +
         ' y ' + FormatFloat('0.000', CoordToMMs(R.Bottom - Brd.YOrigin)) + '..' + FormatFloat('0.000', CoordToMMs(R.Top - Brd.YOrigin)) + #13#10;
End;

Procedure FabBLedLabels;
Var
    Brd : IPCB_Board;
    It  : IPCB_BoardIterator;
    T   : IPCB_Text;
    n   : Integer;
    S   : String;
Begin
    Brd := PCBServer.GetCurrentPCBBoard;
    If Brd = Nil Then Begin ShowMessage('Refusing: no PCB is focused.'); Exit; End;
    If Pos('\Zulu_A7_Fab_B\Rev_1_1\Imported zulu_a7.PrjPcb\zulu_a7_fab_b.PcbDoc', Brd.FileName) = 0 Then
    Begin ShowMessage('Refusing: focus Zulu_A7_Fab_B\Rev_1_1\Imported zulu_a7.PrjPcb\zulu_a7_fab_b.PcbDoc first.'); Exit; End;
    n := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTextObject));
    It.AddFilter_LayerSet(MkSet(eTopOverlay));
    It.AddFilter_Method(eProcessAll);
    T := It.FirstPCBObject;
    While T <> Nil Do
    Begin
        If (Not T.InComponent) And ((T.Text = 'CHRG') Or (T.Text = 'LD0') Or (T.Text = 'LD6')) Then n := n + 1;
        T := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    If n <> 0 Then
    Begin
        ShowMessage('Refusing: a free CHRG/LD0/LD6 text already exists; nothing changed.');
        Exit;
    End;
    S := '';
    PCBServer.PreProcess;
    AddLabel(Brd, 'CHRG', 17.925, 18.185, 0, S);
    AddLabel(Brd, 'LD0', 18.625, 7.835, 0, S);
    AddLabel(Brd, 'LD6', 36.800, 20.000, 0, S);
    PCBServer.PostProcess;
    Brd.ViewManager_FullUpdate;
    ShowMessage('FabBLedLabels done:' + #13#10 + S + 'Save, then DRC.');
End;

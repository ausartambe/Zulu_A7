{ AsarLedLabels.pas -- 2026-11-28, Asar Feather: free Top Overlay function labels at PCBWay's minimum silk size
  (0.8 mm, 0.15 mm stroke; same as no-PMOD Rev 4's LED labels): 'DONE' above LD5 (rotation 0) and 'RXTX' west of LD6
  at the board edge (rotation 90). Spots from tools/route/led_labels/find_spots.py (0.26 mm from every pad and printing
  silk, off part bodies, nearer their own LED), checked independently (workflow wf_35e18286-f56). LD0-LD4 stay
  unlabelled (owner choice: LD0's spot reads as 'LD0 BTN', LD2/LD3/LD4 have no legal spot). Refuses unless the Asar
  board is focused and neither text exists yet. Save, then DRC. }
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

Procedure AsarLedLabels;
Var
    Brd : IPCB_Board;
    It  : IPCB_BoardIterator;
    T   : IPCB_Text;
    n   : Integer;
    S   : String;
Begin
    Brd := PCBServer.GetCurrentPCBBoard;
    If Brd = Nil Then Begin ShowMessage('Refusing: no PCB is focused.'); Exit; End;
    If Pos('\Rev_1\Asar_feather.PrjPcb\asar_feather.PcbDoc', Brd.FileName) = 0 Then
    Begin ShowMessage('Refusing: focus Asar_feather\Rev_1\Asar_feather.PrjPcb\asar_feather.PcbDoc first.'); Exit; End;
    n := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTextObject));
    It.AddFilter_LayerSet(MkSet(eTopOverlay));
    It.AddFilter_Method(eProcessAll);
    T := It.FirstPCBObject;
    While T <> Nil Do
    Begin
        If (Not T.InComponent) And ((T.Text = 'DONE') Or (T.Text = 'RXTX')) Then n := n + 1;
        T := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    If n <> 0 Then
    Begin
        ShowMessage('Refusing: a free DONE/RXTX text already exists; nothing changed.');
        Exit;
    End;
    S := '';
    PCBServer.PreProcess;
    AddLabel(Brd, 'DONE', 4.955, 7.560, 0, S);
    AddLabel(Brd, 'RXTX', 1.180, 4.335, 90, S);
    PCBServer.PostProcess;
    Brd.ViewManager_FullUpdate;
    ShowMessage('AsarLedLabels done:' + #13#10 + S + 'Save, then DRC.');
End;

{ AsarR4X_Fix1.pas -- written by hand 2026-12-24 after the first DRC of the finishing pass.
  Altium's Top fill does not reach the stitching laser at (37.40, 2.55) (DRC Net Antennae), so the via ties nothing:
  remove it. Run DropAntenna with Asar_feather\Rev_4\Asar_feather.PrjPcb\asar_feather.PcbDoc focused, then Repour All and DRC. }

Var
    Brd : IPCB_Board;

Function OnR4(Who : String) : Boolean;
Var
    Doc : IDocument;
Begin
    Result := False;
    Doc := GetWorkspace.DM_FocusedDocument;
    If Doc <> Nil Then
        If Pos('\Asar_feather\Rev_4\Asar_feather.PrjPcb\asar_feather.PcbDoc', Doc.DM_FullPath) > 0 Then Result := True;
    If Result Then Brd := PCBServer.GetCurrentPCBBoard
    Else ShowMessage('Refusing (' + Who + '): focus Asar_feather\Rev_4\Asar_feather.PrjPcb\asar_feather.PcbDoc first; nothing changed.');
End;

Procedure DropAntenna;
Var
    It    : IPCB_BoardIterator;
    O     : IPCB_Via;
    Hit   : IPCB_Via;
    n     : Integer;
    Total : Integer;
    Lay   : Boolean;
Begin
    If Not OnR4('DropAntenna') Then Exit;
    Hit := Nil; n := 0; Total := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eViaObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    O := It.FirstPCBObject;
    While O <> Nil Do
    Begin
        Total := Total + 1;
        If (Abs(CoordToMMs(O.X - Brd.XOrigin) - 37.40) <= 0.002) And (Abs(CoordToMMs(O.Y - Brd.YOrigin) - 2.55) <= 0.002) Then
        Begin
            Hit := O; n := n + 1;
        End;
        O := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    If Total <> 1754 Then Begin ShowMessage('Refusing (DropAntenna): ' + IntToStr(Total) + ' vias on the board, expected 1754; nothing changed.'); Exit; End;
    If n <> 1 Then Begin ShowMessage('Refusing (DropAntenna): ' + IntToStr(n) + ' vias at (37.40, 2.55), expected 1; nothing changed.'); Exit; End;
    Lay := ((Hit.LowLayer = eTopLayer) And (Hit.HighLayer = eMidLayer3)) Or ((Hit.LowLayer = eMidLayer3) And (Hit.HighLayer = eTopLayer));
    If Not Lay Then Begin ShowMessage('Refusing (DropAntenna): the via at (37.40, 2.55) is not Top-L2; nothing changed.'); Exit; End;
    If Hit.Net = Nil Then Begin ShowMessage('Refusing (DropAntenna): the via at (37.40, 2.55) has no net; nothing changed.'); Exit; End;
    If Hit.Net.Name <> 'GND' Then Begin ShowMessage('Refusing (DropAntenna): the via at (37.40, 2.55) is on ' + Hit.Net.Name + ', not GND; nothing changed.'); Exit; End;
    If Abs(CoordToMMs(Hit.HoleSize) - 0.15) > 0.002 Then Begin ShowMessage('Refusing (DropAntenna): the via at (37.40, 2.55) is not a 0.15 mm laser; nothing changed.'); Exit; End;
    PCBServer.PreProcess;
    Brd.RemovePCBObject(Hit);
    PCBServer.PostProcess;
    Brd.ViewManager_FullUpdate;
    ShowMessage('DropAntenna OK: removed the Top-L2 GND laser at (37.40, 2.55); vias ' + IntToStr(Total) + ' -> ' + IntToStr(Total - 1) + '. Next: Repour All, DRC.');
End;

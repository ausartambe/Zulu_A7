{ FabB7_D9.pas -- Rev 7, 2026-12-23. The first DRC of the re-route found net D9 on Bottom at 0.0762 mm; the SDRAM width rule asks
  for 0.10 there (preferred 0.125). Replaces the two pieces by the same line at 0.125 mm. Procedure D9Rev7, run after CopperRev7.
  FabB7_Copper.pas was emitted again afterwards and already holds 0.125. }

Var
    Brd : IPCB_Board;

Function MMX(C : TCoord) : Integer;
Begin
    Result := Round(CoordToMMs(C) * 1000);
End;

Procedure AddT(N : IPCB_Net; X1, Y1, X2, Y2 : Double);
Var
    O : IPCB_Track;
Begin
    O := PCBServer.PCBObjectFactory(eTrackObject, eNoDimension, eCreate_Default);
    O.X1 := Brd.XOrigin + MMsToCoord(X1); O.Y1 := Brd.YOrigin + MMsToCoord(Y1);
    O.X2 := Brd.XOrigin + MMsToCoord(X2); O.Y2 := Brd.YOrigin + MMsToCoord(Y2);
    O.Layer := eBottomLayer; O.Width := MMsToCoord(0.125); O.Net := N; Brd.AddPCBObject(O);
End;

Procedure D9Rev7;
Var
    Doc  : IDocument;
    It   : IPCB_BoardIterator;
    K    : IPCB_Track;
    N    : IPCB_Net;
    Kill : TInterfaceList;
    i, nT, nW : Integer;
Begin
    Doc := GetWorkspace.DM_FocusedDocument;
    If (Doc = Nil) Or (Pos('\Zulu_A7_Fab_B\Rev_7\Imported zulu_a7.PrjPcb\zulu_a7_fab_b.PcbDoc', Doc.DM_FullPath) = 0) Then
    Begin
        ShowMessage('Refusing: focus Zulu_A7_Fab_B\Rev_7\Imported zulu_a7.PrjPcb\zulu_a7_fab_b.PcbDoc first.');
        Exit;
    End;
    Brd := PCBServer.GetCurrentPCBBoard;
    N := Nil;
    Kill := TInterfaceList.Create;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTrackObject));
    It.AddFilter_LayerSet(MkSet(eBottomLayer));
    It.AddFilter_Method(eProcessAll);
    K := It.FirstPCBObject;
    While K <> Nil Do
    Begin
        If K.Net <> Nil Then
            If (K.Net.Name = 'D9') And (Not K.InComponent) Then
            Begin
                N := K.Net;
                If MMX(K.Width) = 76 Then Kill.Add(K);
            End;
        K := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    If (Kill.Count <> 2) Or (N = Nil) Then
    Begin
        ShowMessage('Refusing (D9Rev7): found ' + IntToStr(Kill.Count) + ' of 2 narrow D9 tracks on Bottom; NOTHING was changed.');
        Kill.Free;
        Exit;
    End;
    PCBServer.PreProcess;
    For i := 0 To Kill.Count - 1 Do Brd.RemovePCBObject(Kill.Items[i]);
    Kill.Free;
    AddT(N, 42.35, 12.95, 42.8857, 12.95);
    AddT(N, 42.8857, 12.95, 43.4, 12.4357);
    PCBServer.PostProcess;
    Brd.ViewManager_FullUpdate;
    nT := 0; nW := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTrackObject));
    It.AddFilter_LayerSet(MkSet(eBottomLayer));
    It.AddFilter_Method(eProcessAll);
    K := It.FirstPCBObject;
    While K <> Nil Do
    Begin
        If K.Net <> Nil Then
            If (K.Net.Name = 'D9') And (Not K.InComponent) Then
            Begin
                nT := nT + 1;
                If MMX(K.Width) = 125 Then nW := nW + 1;
            End;
        K := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    If (nT = 2) And (nW = 2) Then
        ShowMessage('D9Rev7 OK: D9 on Bottom has 2 tracks, both 0.125 mm.')
    Else
        ShowMessage('DO NOT SAVE (D9Rev7): D9 on Bottom has ' + IntToStr(nT) + ' tracks, ' + IntToStr(nW) + ' at 0.125 mm.');
End;

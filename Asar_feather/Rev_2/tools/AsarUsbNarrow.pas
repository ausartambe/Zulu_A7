{ AsarUsbNarrow.pas -- 2026-12-01, Asar Feather Rev 2: the USB 2.0 pair USB_D_P / USB_D_N goes from 0.15 mm to
  0.10 mm wide on the same centrelines (gap 0.15 -> 0.20 mm), for the thinner outer prepreg the owner chose after
  PCBWay's 0.8:1 laser rule (1080, about 0.071 mm, Top-L2 and L5-Bottom; docs/outer_prepreg.md). On 0.071 mm the
  0.15/0.15 pair is about 70 ohm differential; 0.10/0.20 is about 90-94 ohm (PCBWay's own calculation for the
  first Zulu A7 order calibrates the estimate).
  Refuses unless the focused document is Rev_2's asar_feather.PcbDoc and it finds exactly 14 Top tracks of these
  nets, all 0.15 mm wide. Save, DRC, then export. }
Procedure AsarUsbNarrow;
Var
    Doc : IDocument;
    Brd : IPCB_Board;
    It  : IPCB_BoardIterator;
    T   : IPCB_Track;
    L   : TInterfaceList;
    I, Bad : Integer;
Begin
    Doc := GetWorkspace.DM_FocusedDocument;
    If (Doc = Nil) Or (Pos('\Asar_feather\Rev_2\Asar_feather.PrjPcb\asar_feather.PcbDoc', Doc.DM_FullPath) = 0) Then
    Begin
        ShowMessage('Refusing: focus Asar_feather\Rev_2\Asar_feather.PrjPcb\asar_feather.PcbDoc first.');
        Exit;
    End;
    Brd := PCBServer.GetCurrentPCBBoard;
    L := TInterfaceList.Create;
    Bad := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTrackObject));
    It.AddFilter_LayerSet(MkSet(eTopLayer, eMidLayer1, eMidLayer2, eMidLayer3, eMidLayer4, eBottomLayer));
    It.AddFilter_Method(eProcessAll);
    T := It.FirstPCBObject;
    While T <> Nil Do
    Begin
        If T.Net <> Nil Then
            If (T.Net.Name = 'USB_D_P') Or (T.Net.Name = 'USB_D_N') Then
            Begin
                If (T.Layer = eTopLayer) And (Abs(T.Width - MMsToCoord(0.15)) < 50) Then L.Add(T)
                Else Bad := Bad + 1;
            End;
        T := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    If (L.Count <> 14) Or (Bad <> 0) Then
    Begin
        ShowMessage('Refusing, nothing changed: found ' + IntToStr(L.Count) + ' Top USB tracks at 0.15 mm (expected 14) and ' +
                    IntToStr(Bad) + ' other USB tracks (expected 0).');
        L.Free;
        Exit;
    End;
    PCBServer.PreProcess;
    For I := 0 To L.Count - 1 Do
    Begin
        T := L.Items[I];
        T.BeginModify;
        T.Width := MMsToCoord(0.10);
        T.EndModify;
    End;
    PCBServer.PostProcess;
    L.Free;
    Brd.ViewManager_FullUpdate;
    ShowMessage('AsarUsbNarrow done: 14 USB tracks 0.15 -> 0.10 mm. Save, then DRC.');
End;

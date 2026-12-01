{ AsarSeriesRMask2.pas -- 2026-11-30: SolderMaskExpansion_SeriesR 0.025 -> 0.035 mm (the U2 rule value). The review
  (wf_9e1952de-eb8) computed sharp-cornered openings: 0.035 mm still leaves R130-2/R133-1 0.105 mm and R132-2/R133-1
  0.107 mm (rule 0.10) and gives more mask-registration margin on the 0.30 mm 0201 lands. Calls as
  tools/FeatherFixC3Mask.pas. Run SeriesRMask2 with Asar_feather\Rev_2\...\asar_feather.PcbDoc focused; DRC; save. }

Procedure InvalidateMask2(Brd : IPCB_Board; Ref : String; Var N : Integer);
Var
    C  : IPCB_Component;
    GI : IPCB_GroupIterator;
    P  : IPCB_Pad;
    Ch : TPadCache;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Exit;
    GI := C.GroupIterator_Create;
    GI.AddFilter_ObjectSet(MkSet(ePadObject));
    P := GI.FirstPCBObject;
    While P <> Nil Do
    Begin
        Ch := P.Cache;
        Ch.SolderMaskExpansionValid := eCacheInvalid;
        P.BeginModify;
        P.Cache := Ch;
        P.EndModify;
        N := N + 1;
        P := GI.NextPCBObject;
    End;
    C.GroupIterator_Destroy(GI);
End;

Procedure SeriesRMask2;
Var
    Doc   : IDocument;
    Brd   : IPCB_Board;
    It    : IPCB_BoardIterator;
    R     : IPCB_Rule;
    N     : Integer;
    Found : Boolean;
Begin
    Doc := GetWorkspace.DM_FocusedDocument;
    If (Doc = Nil) Or (Pos('\Asar_feather\Rev_2\Asar_feather.PrjPcb\asar_feather.PcbDoc', Doc.DM_FullPath) = 0) Then
    Begin
        ShowMessage('Refusing: focus Asar_feather\Rev_2\Asar_feather.PrjPcb\asar_feather.PcbDoc first.');
        Exit;
    End;
    Brd := PCBServer.GetCurrentPCBBoard;
    Found := False;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eRuleObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    R := It.FirstPCBObject;
    While R <> Nil Do
    Begin
        If R.Name = 'SolderMaskExpansion_SeriesR' Then
        Begin
            R.BeginModify;
            R.Expansion := MMsToCoord(0.035);
            R.EndModify;
            Found := True;
        End;
        R := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    If Not Found Then
    Begin
        ShowMessage('SolderMaskExpansion_SeriesR not found; nothing changed.');
        Exit;
    End;
    N := 0;
    InvalidateMask2(Brd, 'R130', N);
    InvalidateMask2(Brd, 'R133', N);
    Brd.ViewManager_FullUpdate;
    ShowMessage('SolderMaskExpansion_SeriesR set to 0.035 mm, ' + IntToStr(N) + ' pad caches invalidated. Run DRC, then save.');
End;

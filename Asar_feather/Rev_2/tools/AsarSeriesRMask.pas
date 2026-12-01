{ AsarSeriesRMask.pas -- 2026-11-30, Asar Rev 2 series R (r3_final): the first DRC after the apply flagged 2 Minimum
  Solder Mask Sliver violations, diagonal corner webs between R133-1 and R130-2 (0.065 mm) / R132-2 (0.086 mm) with the
  board-wide 0.05 mm expansion. R130 cannot move east (D12 track 0.082 mm), R132 cannot move west (U3 chamfer silk
  0.265 mm), R130/R132 sit at the U3 body limit and R133 cannot move south (LD1-A web 0.103). Same fix as
  SolderMaskExpansion_C3 (0.02 mm) on this board: a 0.025 mm expansion on R130 and R133 only, giving 0.132 mm
  (R130-2/R133-1) and 0.122 mm (R132-2/R133-1). Rule and pad-cache calls as tools/FeatherFixStage4.pas.
  Run SeriesRMask with Asar_feather\Rev_2\...\asar_feather.PcbDoc focused; save; DRC. }

Procedure InvalidateMask(Brd : IPCB_Board; Ref : String; Var N : Integer);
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

Procedure SeriesRMask;
Var
    Doc : IDocument;
    Brd : IPCB_Board;
    It  : IPCB_BoardIterator;
    R   : IPCB_Rule;
    N   : Integer;
Begin
    Doc := GetWorkspace.DM_FocusedDocument;
    If (Doc = Nil) Or (Pos('\Asar_feather\Rev_2\Asar_feather.PrjPcb\asar_feather.PcbDoc', Doc.DM_FullPath) = 0) Then
    Begin
        ShowMessage('Refusing: focus Asar_feather\Rev_2\Asar_feather.PrjPcb\asar_feather.PcbDoc first.');
        Exit;
    End;
    Brd := PCBServer.GetCurrentPCBBoard;
    If (Brd.GetPcbComponentByRefDes('R130') = Nil) Or (Brd.GetPcbComponentByRefDes('R133') = Nil) Then
    Begin
        ShowMessage('Refusing: R130 or R133 not on the board; nothing changed.');
        Exit;
    End;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eRuleObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    R := It.FirstPCBObject;
    While R <> Nil Do
    Begin
        If R.Name = 'SolderMaskExpansion_SeriesR' Then
        Begin
            Brd.BoardIterator_Destroy(It);
            ShowMessage('SolderMaskExpansion_SeriesR already exists; nothing changed.');
            Exit;
        End;
        R := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    PCBServer.PreProcess;
    R := PCBServer.PCBRuleFactory(eRule_SolderMaskExpansion);
    R.Name := 'SolderMaskExpansion_SeriesR';
    R.Scope1Expression := 'InComponent(''R130'') Or InComponent(''R133'')';
    R.Scope2Expression := 'All';
    R.Expansion := MMsToCoord(0.025);
    R.NetScope := eNetScope_AnyNet;
    R.LayerKind := eRuleLayerKind_SameLayer;
    Brd.AddPCBObject(R);
    PCBServer.PostProcess;
    N := 0;
    InvalidateMask(Brd, 'R130', N);
    InvalidateMask(Brd, 'R133', N);
    Brd.ViewManager_FullUpdate;
    ShowMessage('SeriesRMask: added SolderMaskExpansion_SeriesR (0.025 mm, R130 + R133), priority ' + IntToStr(R.Priority) +
                ', ' + IntToStr(N) + ' pad caches invalidated. Save, then re-run the DRC.');
End;

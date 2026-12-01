{ AsarNpthRules.pas -- 2026-12-01, Asar Rev 1 (copy of the Rev 2 script, guard changed). PCBWay (answers received 2026-11-30): non-plated holes need >= 0.25 mm to
  traces and >= 0.4 mm to copper pours. Clearance_NPTH_Track 5 mil -> 0.25 mm, scope1 also covers pads (C168-1 was
  0.232 mm from an X2 corner hole); Clearance_Plane_NPTH 0.25 -> 0.40 mm (L2/L5 pours). Copper/moves are in
  FeatherCopper_NpthFix.pas (tools/route/npth_fix). Run NpthRules with the Rev_1 board focused, then Repour All, DRC. }

Procedure NpthRules;
Var
    Doc : IDocument;
    Brd : IPCB_Board;
    It  : IPCB_BoardIterator;
    R   : IPCB_Rule;
    nT, nP : Integer;
    S : String;
Begin
    Doc := GetWorkspace.DM_FocusedDocument;
    If (Doc = Nil) Or (Pos('\Asar_feather\Rev_1\Asar_feather.PrjPcb\asar_feather.PcbDoc', Doc.DM_FullPath) = 0) Then
    Begin
        ShowMessage('Refusing: focus Asar_feather\Rev_1\Asar_feather.PrjPcb\asar_feather.PcbDoc first.');
        Exit;
    End;
    Brd := PCBServer.GetCurrentPCBBoard;
    nT := 0; nP := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eRuleObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    R := It.FirstPCBObject;
    While R <> Nil Do
    Begin
        If R.Name = 'Clearance_NPTH_Track' Then nT := nT + 1;
        If R.Name = 'Clearance_Plane_NPTH' Then nP := nP + 1;
        R := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    If (nT <> 1) Or (nP <> 1) Then
    Begin
        ShowMessage('Refusing: expected one Clearance_NPTH_Track and one Clearance_Plane_NPTH; nothing changed.');
        Exit;
    End;
    S := '';
    PCBServer.PreProcess;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eRuleObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    R := It.FirstPCBObject;
    While R <> Nil Do
    Begin
        If R.Name = 'Clearance_NPTH_Track' Then
        Begin
            R.BeginModify;
            R.Scope1Expression := '(IsTrack Or IsVia Or IsArc Or IsPad)';
            R.Gap := MMsToCoord(0.25);
            R.EndModify;
            S := S + R.Name + ': ' + R.Scope1Expression + ' gap ' + FloatToStr(CoordToMMs(R.Gap)) + ' mm' + #13#10;
        End;
        If R.Name = 'Clearance_Plane_NPTH' Then
        Begin
            R.BeginModify;
            R.Gap := MMsToCoord(0.40);
            R.EndModify;
            S := S + R.Name + ': gap ' + FloatToStr(CoordToMMs(R.Gap)) + ' mm' + #13#10;
        End;
        R := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    PCBServer.PostProcess;
    ShowMessage('NpthRules done:' + #13#10 + S + 'Next: Repour All, then DRC.');
End;

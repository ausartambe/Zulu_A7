{ FabB7_FidRule.pas -- after FabB7_Fid: the rule Clearance_FIDUCIAL keeps other copper 0.55 mm away from FD1 to FD6, so that the ground
  fill stays out of their mask openings. A scope only works while its rule is on the board, so the rule is added first and then tested;
  it is taken off again if no scope sees exactly the six pads. Procedure FidRule. Afterwards: Repour All, FabB7_Conn (ConnRev7), DRC, save. }

Var
    Brd  : IPCB_Board;
    Bad  : String;
    NBad : Integer;

Function OnRev7(Who : String) : Boolean;
Var
    Doc : IDocument;
Begin
    Result := False; Bad := ''; NBad := 0;
    Doc := GetWorkspace.DM_FocusedDocument;
    If Doc <> Nil Then
        If Pos('\Zulu_A7_Fab_B\Rev_7\Imported zulu_a7.PrjPcb\zulu_a7_fab_b.PcbDoc', Doc.DM_FullPath) > 0 Then Result := True;
    If Result Then Brd := PCBServer.GetCurrentPCBBoard
    Else ShowMessage('Refusing (' + Who + '): focus Zulu_A7_Fab_B\Rev_7\Imported zulu_a7.PrjPcb\zulu_a7_fab_b.PcbDoc first; nothing changed.');
End;

Procedure Fail(S : String);
Begin
    NBad := NBad + 1;
    If NBad <= 25 Then Bad := Bad + S + #13#10;
End;

Function HasRule(AName : String) : Boolean;
Var
    It : IPCB_BoardIterator;
    R  : IPCB_Rule;
Begin
    Result := False;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eRuleObject)); It.AddFilter_LayerSet(AllLayers); It.AddFilter_Method(eProcessAll);
    R := It.FirstPCBObject;
    While R <> Nil Do Begin If R.Name = AName Then Result := True; R := It.NextPCBObject; End;
    Brd.BoardIterator_Destroy(It);
End;

{ how many pads the rule sees in its first scope: all, and of these the fiducials }
Function Seen(R : IPCB_Rule) : String;
Var
    It   : IPCB_BoardIterator;
    P    : IPCB_Pad;
    n, f : Integer;
Begin
    n := 0; f := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(ePadObject)); It.AddFilter_LayerSet(AllLayers); It.AddFilter_Method(eProcessAll);
    P := It.FirstPCBObject;
    While P <> Nil Do
    Begin
        If R.Scope1Includes(P) Then
        Begin
            n := n + 1;
            If Not P.InComponent Then If Copy(P.Name, 1, 2) = 'FD' Then f := f + 1;
        End;
        P := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    Result := IntToStr(n) + '/' + IntToStr(f);
End;

Procedure FidRule;
Var
    R    : IPCB_Rule;
    i    : Integer;
    S, M : String;
    Hit  : Boolean;
Begin
    If Not OnRev7('FidRule') Then Exit;
    If HasRule('Clearance_FIDUCIAL') Then Begin ShowMessage('Refusing (FidRule): the rule is there already; nothing changed.'); Exit; End;
    R := PCBServer.PCBRuleFactory(eRule_Clearance);
    R.Name := 'Clearance_FIDUCIAL'; R.Scope1Expression := 'IsPad And (Name Like ''*FD?'')'; R.Scope2Expression := 'All';
    R.NetScope := eNetScope_AnyNet; R.LayerKind := eRuleLayerKind_SameLayer; R.Gap := MMsToCoord(0.55);
    Brd.AddPCBObject(R);
    M := ''; Hit := False;
    For i := 1 To 3 Do
    Begin
        If Not Hit Then
        Begin
            If i = 1 Then S := '(Name = ''Free-FD1'') Or (Name = ''Free-FD2'') Or (Name = ''Free-FD3'') Or (Name = ''Free-FD4'') Or (Name = ''Free-FD5'') Or (Name = ''Free-FD6'')';
            If i = 2 Then S := '(Name = ''FD1'') Or (Name = ''FD2'') Or (Name = ''FD3'') Or (Name = ''FD4'') Or (Name = ''FD5'') Or (Name = ''FD6'')';
            If i = 3 Then S := 'IsPad And (Name Like ''*FD?'')';
            R.BeginModify; R.Scope1Expression := S; R.EndModify;
            M := M + IntToStr(i) + ': ' + Seen(R) + '; ';
            If Seen(R) = '6/6' Then Begin Hit := True; M := M + 'used ' + S; End;
        End;
    End;
    If Not Hit Then Begin Brd.RemovePCBObject(R); ShowMessage('FidRule: no scope sees exactly the six pads, rule taken off again. ' + M); Exit; End;
    ShowMessage('FidRule OK: gap ' + FloatToStr(CoordToMMs(R.Gap)) + ' mm, priority ' + IntToStr(R.Priority) + '. ' + M + #13#10 + 'Next: Repour All, ConnRev7, DRC.');
End;

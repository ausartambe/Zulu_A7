{ AsarSeriesRClass.pas -- 2026-11-30, Asar Feather Rev 2, series-R apply step 3 (tools/route/series_r/r3_final,
  altium_apply.json net_class): add SDRAM-D0..SDRAM-D15 (the U3-side nets the ECO creates) to the net class SDRAM_DATA,
  keeping D0..D15. Class API as AsarLtcPlace3.pas / AsarTpsPlace.pas, whose PWR_SWITCH additions (PWR_SWAB3,
  PWR_SWCD3, NetL3_1) are in the saved Classes6: eClassObject iterator, Cls.MemberKind = eClassMemberKind_Net, Cls.Name,
  Cls.AddMemberByName, inside PCBServer.PreProcess/PostProcess. Membership is tested with the net OBJECT,
  Cd.IsMember(NetByName(...)), as Zulu_A7_Fab_B/Rev_2/tools/FabB_SyncRules2.pas (which added SDRAM-D0..15 to
  SDRAM_DATA on Fab B): IsMember('name') is always False on this build (Fab B docs/sync_altium_steps.md), so a string
  test would refuse every run. IsMember is only called on a net NetByName found (never Nil).
  Rule effect (tools/route/series_r/r3_final/apply/rules_impact.md): Width_SDRAM and Clearance_SDRAM_INNER then cover
  the SDRAM-Dn stubs too; all 40 SDRAM-Dn tracks of the plan are Top Layer 0.0762 mm (Top floor 3 mil = 0.0762), none on
  L3/L4, so no new violation.
  State check, nothing changed if any fails: board guard (Rev_2); class SDRAM_DATA (net kind) exists once; D0..D15 are
  all members; the 16 SDRAM-Dn nets exist on the board (run the ECO first); refuses if all 16 SDRAM-Dn are already
  members (done) or only some are (partial). Run SeriesRClass, then the copper script. }

Var
    Brd : IPCB_Board;

Function NetByName(AName : String) : IPCB_Net;
Var
    It : IPCB_BoardIterator;
    N  : IPCB_Net;
Begin
    Result := Nil;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eNetObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    N := It.FirstPCBObject;
    While N <> Nil Do
    Begin
        If N.Name = AName Then Result := N;
        N := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

Procedure SeriesRClass;
Var
    It : IPCB_BoardIterator;
    Cls, Cd : IPCB_ObjectClass;
    N  : IPCB_Net;
    nCls, i, nOld, nNew, nNets : Integer;
    Msg, S : String;
Begin
    Brd := PCBServer.GetCurrentPCBBoard;
    If Brd = Nil Then Begin ShowMessage('Refusing: no PCB is focused.'); Exit; End;
    If Pos('\Rev_2\Asar_feather.PrjPcb\asar_feather.PcbDoc', Brd.FileName) = 0 Then
    Begin ShowMessage('Refusing: focus Asar_feather\Rev_2\Asar_feather.PrjPcb\asar_feather.PcbDoc first.'); Exit; End;

    Cd := Nil; nCls := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eClassObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    Cls := It.FirstPCBObject;
    While Cls <> Nil Do
    Begin
        If (Cls.MemberKind = eClassMemberKind_Net) And (Cls.Name = 'SDRAM_DATA') Then
        Begin
            Cd := Cls;
            nCls := nCls + 1;
        End;
        Cls := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    If nCls <> 1 Then
    Begin
        ShowMessage('Refusing, nothing changed: found ' + IntToStr(nCls) + ' net classes named SDRAM_DATA, expected 1.');
        Exit;
    End;

    Msg := ''; nOld := 0; nNew := 0; nNets := 0;
    For i := 0 To 15 Do
    Begin
        N := NetByName('D' + IntToStr(i));
        If N = Nil Then Msg := Msg + 'net D' + IntToStr(i) + ' not on the board; '
        Else If Cd.IsMember(N) Then nOld := nOld + 1
        Else Msg := Msg + 'D' + IntToStr(i) + ' is not in SDRAM_DATA; ';
        N := NetByName('SDRAM-D' + IntToStr(i));
        If N = Nil Then Msg := Msg + 'net SDRAM-D' + IntToStr(i) + ' not on the board (run the ECO first); '
        Else
        Begin
            nNets := nNets + 1;
            If Cd.IsMember(N) Then nNew := nNew + 1;
        End;
    End;
    If Msg <> '' Then
    Begin
        ShowMessage('Refusing, nothing changed (unexpected start state):' + #13#10 + Msg);
        Exit;
    End;
    If nNew = 16 Then
    Begin
        ShowMessage('Refusing, nothing changed: SDRAM-D0..SDRAM-D15 are already in SDRAM_DATA (already done).');
        Exit;
    End;
    If nNew > 0 Then
    Begin
        ShowMessage('Refusing, nothing changed: ' + IntToStr(nNew) + ' of SDRAM-D0..SDRAM-D15 are already in SDRAM_DATA (partial). ' +
                    'Finish in Design > Classes (Object Class Explorer) by hand.');
        Exit;
    End;

    PCBServer.PreProcess;
    For i := 0 To 15 Do
        If Not Cd.IsMember(NetByName('SDRAM-D' + IntToStr(i))) Then Cd.AddMemberByName('SDRAM-D' + IntToStr(i));
    PCBServer.PostProcess;

    nOld := 0; nNew := 0; S := '';
    For i := 0 To 15 Do
    Begin
        If Cd.IsMember(NetByName('D' + IntToStr(i))) Then nOld := nOld + 1 Else S := S + ' D' + IntToStr(i) + ' LOST;';
        If Cd.IsMember(NetByName('SDRAM-D' + IntToStr(i))) Then nNew := nNew + 1 Else S := S + ' SDRAM-D' + IntToStr(i) + ' NOT ADDED;';
    End;
    Brd.ViewManager_FullUpdate;
    If (nOld = 16) And (nNew = 16) Then
        ShowMessage('SeriesRClass OK: SDRAM_DATA now holds D0..D15 (16) and SDRAM-D0..SDRAM-D15 (16) = 32 nets. ' +
                    'Next: FeatherCopper_SeriesR3 (PlaceSeriesR3).')
    Else
        ShowMessage('SeriesRClass PROBLEM: D members ' + IntToStr(nOld) + '/16, SDRAM-D members ' + IntToStr(nNew) + '/16:' + S +
                    #13#10 + 'Add the missing ones in Design > Classes (Object Class Explorer).');
End;

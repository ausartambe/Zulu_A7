{ AsarSeriesRSilk.pas -- 2026-11-30, Asar Feather Rev 2, series-R apply step 5 (tools/route/series_r/r3_final
  silk_edits.json, as amended by the owner: the north tick is DELETED, not kept). U3's own Top Overlay outline, width
  0.15 mm, board mm:
    south (30.85, 7.28)-(39.15, 7.28): the end at x 39.15 is pulled back to 31.65, keeping (30.85, 7.28)-(31.65, 7.28)
          with the pin-1 chamfer; a new U3 primitive (35.87, 7.28)-(39.15, 7.28) is added. The gap 31.65..35.87 clears
          the R127-R133 pads.
    north (30.85, 15.58)-(33.90, 15.58): removed entirely (the 0.15 mm corner tick the plan left is below what prints;
          the review advice the owner accepted). Clears R120/R122-R126.
    untouched: west edge (30.85, 7.28)-(30.85, 15.58), chamfer (30.85, 8.08)-(31.65, 7.28), east edge
          (39.15, 7.28)-(39.15, 15.56), U3's texts/arcs.
  Checked against tools/route/series_r/r3_final/apply/silk_final.json (pads-to-silk gate: every new pad >= 0.26 mm).
  The PcbLib footprint FBGA-54-8X8-P0.8 is NOT changed: never Update-from-library U3 afterwards, or mirror this there.
  Found through U3's group iterator (AsarU2Pin1.pas); the edit (BeginModify/EndModify), the add (Cm.AddPCBObject +
  Brd.AddPCBObject + PCBM_BoardRegisteration as AsarLedDots.pas / AsarPin1Dots.pas) and the delete of a
  component-owned primitive (Cm.RemovePCBObject then Brd.RemovePCBObject, as AsarPin1Dots.pas and
  Zulu_A7_no_pmod/Rev_4/tools/NoPmodX3Body2.pas) are all calls this project has used on a saved board. The detach from
  U3 comes first so U3's group iterator (re-run below for the report) and the saved component agree.
  State check, nothing changed if any fails: board guard (Rev_2); U3 is FBGA-54-8X8-P0.8 on Top at (35.0, 11.43),
  rotation 90; U3 owns exactly the 5 outline tracks, the south and north ones at their exact ends (0.002 mm) and width
  0.15; refuses if the south piece (30.85..31.65) or the east piece (35.87..39.15) already exists (done). }

Var
    Brd : IPCB_Board;

Function CloseTo(V : Integer; MM : Double) : Boolean;
Begin
    Result := Abs(CoordToMMs(V) - MM) <= 0.002;
End;

{ track with ends (AX, AY) and (BX, BY) in board mm, either direction }
Function SameSeg(Tr : IPCB_Track; AX, AY, BX, BY : Double) : Boolean;
Var x1, y1, x2, y2 : Integer;
Begin
    x1 := Tr.X1 - Brd.XOrigin; y1 := Tr.Y1 - Brd.YOrigin;
    x2 := Tr.X2 - Brd.XOrigin; y2 := Tr.Y2 - Brd.YOrigin;
    Result := (CloseTo(x1, AX) And CloseTo(y1, AY) And CloseTo(x2, BX) And CloseTo(y2, BY)) Or
              (CloseTo(x1, BX) And CloseTo(y1, BY) And CloseTo(x2, AX) And CloseTo(y2, AY));
End;

Function SegText(Tr : IPCB_Track) : String;
Begin
    Result := '(' + FormatFloat('0.000', CoordToMMs(Tr.X1 - Brd.XOrigin)) + ', ' + FormatFloat('0.000', CoordToMMs(Tr.Y1 - Brd.YOrigin)) +
              ')-(' + FormatFloat('0.000', CoordToMMs(Tr.X2 - Brd.XOrigin)) + ', ' + FormatFloat('0.000', CoordToMMs(Tr.Y2 - Brd.YOrigin)) +
              ') w ' + FormatFloat('0.000', CoordToMMs(Tr.Width));
End;

Procedure SeriesRSilk;
Var
    Cm : IPCB_Component;
    GI : IPCB_GroupIterator;
    O  : IPCB_Primitive;
    TS, TN, Tr : IPCB_Track;
    nTop, nS, nN, nDone : Integer;
    Rep : String;
Begin
    Brd := PCBServer.GetCurrentPCBBoard;
    If Brd = Nil Then Begin ShowMessage('Refusing: no PCB is focused.'); Exit; End;
    If Pos('\Rev_2\Asar_feather.PrjPcb\asar_feather.PcbDoc', Brd.FileName) = 0 Then
    Begin ShowMessage('Refusing: focus Asar_feather\Rev_2\Asar_feather.PrjPcb\asar_feather.PcbDoc first.'); Exit; End;
    Cm := Brd.GetPcbComponentByRefDes('U3');
    If Cm = Nil Then Begin ShowMessage('Refusing, nothing changed: U3 not found.'); Exit; End;
    If (Cm.Pattern <> 'FBGA-54-8X8-P0.8') Or (Cm.Layer <> eTopLayer) Or (Abs(Cm.Rotation - 90) > 0.01) Or
       (Abs(CoordToMMs(Cm.X - Brd.XOrigin) - 35.0) > 0.002) Or (Abs(CoordToMMs(Cm.Y - Brd.YOrigin) - 11.43) > 0.002) Then
    Begin
        ShowMessage('Refusing, nothing changed: U3 is not FBGA-54-8X8-P0.8 on Top at (35.0, 11.43) rotation 90.');
        Exit;
    End;

    TS := Nil; TN := Nil; nTop := 0; nS := 0; nN := 0; nDone := 0;
    GI := Cm.GroupIterator_Create;
    GI.AddFilter_ObjectSet(MkSet(eTrackObject));
    O := GI.FirstPCBObject;
    While O <> Nil Do
    Begin
        If O.Layer = eTopOverlay Then
        Begin
            nTop := nTop + 1;
            If SameSeg(O, 30.85, 7.28, 39.15, 7.28) And CloseTo(O.Width, 0.15) Then Begin TS := O; nS := nS + 1; End;
            If SameSeg(O, 30.85, 15.58, 33.90, 15.58) And CloseTo(O.Width, 0.15) Then Begin TN := O; nN := nN + 1; End;
            If SameSeg(O, 30.85, 7.28, 31.65, 7.28) Or SameSeg(O, 35.87, 7.28, 39.15, 7.28) Then nDone := nDone + 1;
        End;
        O := GI.NextPCBObject;
    End;
    Cm.GroupIterator_Destroy(GI);
    If nDone > 0 Then
    Begin
        ShowMessage('Refusing, nothing changed: U3 already owns a trimmed south piece (30.85..31.65 or 35.87..39.15) (already done).');
        Exit;
    End;
    If (nS <> 1) Or (nN <> 1) Or (nTop <> 5) Then
    Begin
        ShowMessage('Refusing, nothing changed: U3 Top Overlay tracks ' + IntToStr(nTop) + ' (expected 5), south (30.85,7.28)-(39.15,7.28) found ' +
                    IntToStr(nS) + ', north (30.85,15.58)-(33.90,15.58) found ' + IntToStr(nN) + ' (expected 1 each).');
        Exit;
    End;

    PCBServer.PreProcess;
    { south: pull the x 39.15 end back to 31.65 }
    TS.BeginModify;
    If CloseTo(TS.X2 - Brd.XOrigin, 39.15) Then TS.X2 := Brd.XOrigin + MMsToCoord(31.65)
    Else TS.X1 := Brd.XOrigin + MMsToCoord(31.65);
    TS.EndModify;
    { south: the east piece, owned by U3 }
    Tr := PCBServer.PCBObjectFactory(eTrackObject, eNoDimension, eCreate_Default);
    Tr.X1 := Brd.XOrigin + MMsToCoord(35.87); Tr.Y1 := Brd.YOrigin + MMsToCoord(7.28);
    Tr.X2 := Brd.XOrigin + MMsToCoord(39.15); Tr.Y2 := Brd.YOrigin + MMsToCoord(7.28);
    Tr.Layer := eTopOverlay;
    Tr.Width := MMsToCoord(0.15);
    Cm.AddPCBObject(Tr);
    Brd.AddPCBObject(Tr);
    PCBServer.SendMessageToRobots(Brd.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, Tr.I_ObjectAddress);
    { north: delete the whole segment }
    Cm.RemovePCBObject(TN);
    Brd.RemovePCBObject(TN);
    TN := Nil;
    PCBServer.PostProcess;
    Brd.ViewManager_FullUpdate;

    { measure what U3 owns now }
    Rep := ''; nTop := 0;
    GI := Cm.GroupIterator_Create;
    GI.AddFilter_ObjectSet(MkSet(eTrackObject));
    O := GI.FirstPCBObject;
    While O <> Nil Do
    Begin
        If O.Layer = eTopOverlay Then
        Begin
            nTop := nTop + 1;
            Rep := Rep + '  ' + SegText(O) + #13#10;
        End;
        O := GI.NextPCBObject;
    End;
    Cm.GroupIterator_Destroy(GI);
    ShowMessage('SeriesRSilk: U3 now owns ' + IntToStr(nTop) + ' Top Overlay tracks (expected 5: west edge, east edge, chamfer, ' +
                'south 30.85..31.65, south 35.87..39.15; no north segment):' + #13#10 + Rep + 'Next: AsarSeriesRBodies (SeriesRBodies).');
End;

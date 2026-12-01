{ AsarSeriesRPlace.pas -- 2026-11-30, Asar Feather Rev 2: the 16 SDRAM DQ series resistors R119-R134 (22R 0201,
  RC0201FR-0722RL) of tools/route/series_r/r3_final (parts.json; altium_apply.json order step 2).
  Run SeriesRPlace AFTER the ECO (which adds R119-R134, the nets SDRAM-D0..SDRAM-D15 and re-nets the 16 U3 balls) and
  BEFORE the copper script FeatherCopper_SeriesR3 (which needs R83 still at (34.2, 6.3); this script does not touch R83).
  Pad 1 = SDRAM-Dn (U3 side), pad 2 = Dn. Rotation 90 = pad 1 south, 270 = pad 1 north (R0201 pad 1 at -x at rotation 0).
  Method = AsarLedPlace.pas (proven within 0.005 mm): Top layer, rotation, designator + comment hidden, then the part is
  moved so pad 1 lands on its planned centre; afterwards BOTH pads of all 16 parts are measured.
  State check, nothing changed if any fails: board guard (Rev_2), all 16 parts present, footprint R0201, exactly 2 pads
  named 1 and 2, pad nets SDRAM-Dn / Dn, U3's 16 re-netted balls on SDRAM-Dn; refuses if the 16 are already placed
  (all pads on target) or partly placed.
  All-or-nothing: if any of the 32 pads ends more than 0.005 mm from its planned centre (or off the Top layer), every one
  of the 16 parts is put back exactly where the ECO left it (layer, rotation, X, Y, NameOn, CommentOn) and the message
  says PROBLEM. No SendMessageToRobots (AsarLedPlace moves parts with BeginModify/EndModify only). }

Var
    Brd : IPCB_Board;

Function FindPad(Cm : IPCB_Component; AName : String) : IPCB_Pad;
Var GI : IPCB_GroupIterator; O : IPCB_Primitive;
Begin
    Result := Nil;
    GI := Cm.GroupIterator_Create;
    GI.AddFilter_ObjectSet(MkSet(ePadObject));
    O := GI.FirstPCBObject;
    While O <> Nil Do
    Begin
        If O.Name = AName Then Result := O;
        O := GI.NextPCBObject;
    End;
    Cm.GroupIterator_Destroy(GI);
End;

Function PadCount(Cm : IPCB_Component) : Integer;
Var GI : IPCB_GroupIterator; O : IPCB_Primitive;
Begin
    Result := 0;
    GI := Cm.GroupIterator_Create;
    GI.AddFilter_ObjectSet(MkSet(ePadObject));
    O := GI.FirstPCBObject;
    While O <> Nil Do
    Begin
        Result := Result + 1;
        O := GI.NextPCBObject;
    End;
    Cm.GroupIterator_Destroy(GI);
End;

Function NetOf(O : IPCB_Primitive) : String;
Begin
    Result := '';
    If O.Net <> Nil Then Result := O.Net.Name;
End;

Function PadOn(P : IPCB_Pad; PX, PY : Double) : Boolean;
Begin
    Result := (P <> Nil) And (Abs(CoordToMMs(P.X - Brd.XOrigin) - PX) <= 0.005) And
              (Abs(CoordToMMs(P.Y - Brd.YOrigin) - PY) <= 0.005) And (P.Layer = eTopLayer);
End;

Function PadText(P : IPCB_Pad) : String;
Begin
    If P = Nil Then Result := 'missing'
    Else Result := '(' + FormatFloat('0.0000', CoordToMMs(P.X - Brd.XOrigin)) + ', ' +
                   FormatFloat('0.0000', CoordToMMs(P.Y - Brd.YOrigin)) + ') ' + NetOf(P);
End;

Procedure InvalidateAll(Brd : IPCB_Board);
Var
    It : IPCB_BoardIterator;
    N  : IPCB_Net;
Begin
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eNetObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    N := It.FirstPCBObject;
    While N <> Nil Do
    Begin
        N.ConnectivelyInValidate;
        N := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    Brd.ConnectivelyValidateNets;
End;

Procedure SeriesRPlace;
Var
    Rf : Array[0..15] Of String;
    N1 : Array[0..15] Of String;
    N2 : Array[0..15] Of String;
    Ball : Array[0..15] Of String;
    Ro : Array[0..15] Of Double;
    AX : Array[0..15] Of Double;
    AY : Array[0..15] Of Double;
    BX : Array[0..15] Of Double;
    BY : Array[0..15] Of Double;
    OX : Array[0..15] Of Integer;
    OY : Array[0..15] Of Integer;
    ORot : Array[0..15] Of Double;
    OLay : Array[0..15] Of Integer;
    ONm : Array[0..15] Of Boolean;
    OCm : Array[0..15] Of Boolean;
    Cm, U3 : IPCB_Component;
    P1, P2, PB : IPCB_Pad;
    FX, FY : Integer;
    i, nAt, NBad : Integer;
    Msg, Rep : String;
Begin
    Brd := PCBServer.GetCurrentPCBBoard;
    If Brd = Nil Then Begin ShowMessage('Refusing: no PCB is focused.'); Exit; End;
    If Pos('\Rev_2\Asar_feather.PrjPcb\asar_feather.PcbDoc', Brd.FileName) = 0 Then
    Begin ShowMessage('Refusing: focus Asar_feather\Rev_2\Asar_feather.PrjPcb\asar_feather.PcbDoc first.'); Exit; End;

    { plan: tools/route/series_r/r3_final/parts.json (ref, rotation, pad 1, pad 2, net 1, net 2) + the U3 ball of each bit }
    Rf[0] := 'R119'; Ro[0] := 90; AX[0] := 30.3000; AY[0] := 13.6000; BX[0] := 30.3000; BY[0] := 14.2000; N1[0] := 'SDRAM-D0'; N2[0] := 'D0'; Ball[0] := 'A8';
    Rf[1] := 'R120'; Ro[1] := 90; AX[1] := 31.5200; AY[1] := 15.7300; BX[1] := 31.5200; BY[1] := 16.3300; N1[1] := 'SDRAM-D1'; N2[1] := 'D1'; Ball[1] := 'B9';
    Rf[2] := 'R121'; Ro[2] := 90; AX[2] := 30.3000; AY[2] := 14.7200; BX[2] := 30.3000; BY[2] := 15.3200; N1[2] := 'SDRAM-D2'; N2[2] := 'D2'; Ball[2] := 'B8';
    Rf[3] := 'R122'; Ro[3] := 90; AX[3] := 32.7600; AY[3] := 15.7300; BX[3] := 32.7600; BY[3] := 16.3300; N1[3] := 'SDRAM-D3'; N2[3] := 'D3'; Ball[3] := 'C9';
    Rf[4] := 'R123'; Ro[4] := 90; AX[4] := 32.1400; AY[4] := 15.7300; BX[4] := 32.1400; BY[4] := 16.3300; N1[4] := 'SDRAM-D4'; N2[4] := 'D4'; Ball[4] := 'C8';
    Rf[5] := 'R124'; Ro[5] := 90; AX[5] := 34.0000; AY[5] := 15.7300; BX[5] := 34.0000; BY[5] := 16.3300; N1[5] := 'SDRAM-D5'; N2[5] := 'D5'; Ball[5] := 'D9';
    Rf[6] := 'R125'; Ro[6] := 90; AX[6] := 33.3800; AY[6] := 15.7300; BX[6] := 33.3800; BY[6] := 16.3300; N1[6] := 'SDRAM-D6'; N2[6] := 'D6'; Ball[6] := 'D8';
    Rf[7] := 'R126'; Ro[7] := 90; AX[7] := 34.6200; AY[7] := 15.7300; BX[7] := 34.6200; BY[7] := 16.3300; N1[7] := 'SDRAM-D7'; N2[7] := 'D7'; Ball[7] := 'E9';
    Rf[8] := 'R127'; Ro[8] := 270; AX[8] := 35.3750; AY[8] := 7.1400; BX[8] := 35.3750; BY[8] := 6.5400; N1[8] := 'SDRAM-D8'; N2[8] := 'D8'; Ball[8] := 'E1';
    Rf[9] := 'R128'; Ro[9] := 270; AX[9] := 34.0600; AY[9] := 7.1400; BX[9] := 34.0600; BY[9] := 6.5400; N1[9] := 'SDRAM-D9'; N2[9] := 'D9'; Ball[9] := 'D2';
    Rf[10] := 'R129'; Ro[10] := 270; AX[10] := 34.6800; AY[10] := 7.1400; BX[10] := 34.6800; BY[10] := 6.5400; N1[10] := 'SDRAM-D10'; N2[10] := 'D10'; Ball[10] := 'D1';
    Rf[11] := 'R130'; Ro[11] := 270; AX[11] := 33.0200; AY[11] := 7.1400; BX[11] := 33.0200; BY[11] := 6.5400; N1[11] := 'SDRAM-D11'; N2[11] := 'D11'; Ball[11] := 'C2';
    Rf[12] := 'R131'; Ro[12] := 270; AX[12] := 33.5600; AY[12] := 6.2200; BX[12] := 33.5600; BY[12] := 5.6200; N1[12] := 'SDRAM-D12'; N2[12] := 'D12'; Ball[12] := 'C1';
    Rf[13] := 'R132'; Ro[13] := 270; AX[13] := 32.1400; AY[13] := 7.1400; BX[13] := 32.1400; BY[13] := 6.5400; N1[13] := 'SDRAM-D13'; N2[13] := 'D13'; Ball[13] := 'B2';
    Rf[14] := 'R133'; Ro[14] := 270; AX[14] := 32.6000; AY[14] := 6.0780; BX[14] := 32.6000; BY[14] := 5.4780; N1[14] := 'SDRAM-D14'; N2[14] := 'D14'; Ball[14] := 'B1';
    Rf[15] := 'R134'; Ro[15] := 270; AX[15] := 30.3600; AY[15] := 9.0300; BX[15] := 30.3600; BY[15] := 8.4300; N1[15] := 'SDRAM-D15'; N2[15] := 'D15'; Ball[15] := 'A2';

    { ---- state check: changes nothing ---- }
    Msg := ''; nAt := 0;
    U3 := Brd.GetPcbComponentByRefDes('U3');
    If U3 = Nil Then Msg := Msg + 'U3 not found; ';
    For i := 0 To 15 Do
    Begin
        Cm := Brd.GetPcbComponentByRefDes(Rf[i]);
        If Cm = Nil Then Msg := Msg + Rf[i] + ' not on the board (run the ECO first); '
        Else
        Begin
            If Cm.Pattern <> 'R0201' Then Msg := Msg + Rf[i] + ' footprint is ' + Cm.Pattern + ', not R0201; ';
            If PadCount(Cm) <> 2 Then Msg := Msg + Rf[i] + ' has ' + IntToStr(PadCount(Cm)) + ' pads, not 2; ';
            P1 := FindPad(Cm, '1'); P2 := FindPad(Cm, '2');
            If (P1 = Nil) Or (P2 = Nil) Then Msg := Msg + Rf[i] + ' has no pad 1 or pad 2; '
            Else
            Begin
                If NetOf(P1) <> N1[i] Then Msg := Msg + 'NET MISMATCH ' + Rf[i] + '-1 is "' + NetOf(P1) + '", expected ' + N1[i] + '; ';
                If NetOf(P2) <> N2[i] Then Msg := Msg + 'NET MISMATCH ' + Rf[i] + '-2 is "' + NetOf(P2) + '", expected ' + N2[i] + '; ';
                If PadOn(P1, AX[i], AY[i]) And PadOn(P2, BX[i], BY[i]) Then nAt := nAt + 1;
            End;
        End;
        If U3 <> Nil Then
        Begin
            PB := FindPad(U3, Ball[i]);
            If PB = Nil Then Msg := Msg + 'U3-' + Ball[i] + ' not found; '
            Else If NetOf(PB) <> N1[i] Then Msg := Msg + 'NET MISMATCH U3-' + Ball[i] + ' is "' + NetOf(PB) + '", expected ' + N1[i] + '; ';
        End;
    End;
    If Msg <> '' Then
    Begin
        ShowMessage('Refusing, nothing changed (the ECO did not leave the expected state):' + #13#10 + Msg);
        Exit;
    End;
    If nAt = 16 Then
    Begin
        ShowMessage('Refusing, nothing changed: R119-R134 are already on their planned pads (placement already done).');
        Exit;
    End;
    If nAt > 0 Then
    Begin
        ShowMessage('Refusing, nothing changed: ' + IntToStr(nAt) + ' of R119-R134 are already on their planned pads and ' +
                    IntToStr(16 - nAt) + ' are not (partly placed). Reload the board from the backup or finish by hand.');
        Exit;
    End;

    { ---- remember where the ECO left them ---- }
    For i := 0 To 15 Do
    Begin
        Cm := Brd.GetPcbComponentByRefDes(Rf[i]);
        OX[i] := Cm.X; OY[i] := Cm.Y; ORot[i] := Cm.Rotation; OLay[i] := Cm.Layer;
        ONm[i] := Cm.NameOn; OCm[i] := Cm.CommentOn;
    End;

    { ---- place: AsarLedPlace.PlaceTop, anchored on pad 1 ---- }
    PCBServer.PreProcess;
    For i := 0 To 15 Do
    Begin
        Cm := Brd.GetPcbComponentByRefDes(Rf[i]);
        Cm.BeginModify;
        If Cm.Layer <> eTopLayer Then Cm.Layer := eTopLayer;
        Cm.Rotation := Ro[i];
        Cm.NameOn := False;
        Cm.CommentOn := False;
        Cm.EndModify;
        P1 := FindPad(Cm, '1');
        FX := P1.X; FY := P1.Y;
        Cm.BeginModify;
        Cm.X := Cm.X + (Brd.XOrigin + MMsToCoord(AX[i]) - FX);
        Cm.Y := Cm.Y + (Brd.YOrigin + MMsToCoord(AY[i]) - FY);
        Cm.EndModify;
    End;
    PCBServer.PostProcess;

    { ---- measure all 32 pads ---- }
    NBad := 0; Rep := '';
    For i := 0 To 15 Do
    Begin
        Cm := Brd.GetPcbComponentByRefDes(Rf[i]);
        P1 := FindPad(Cm, '1'); P2 := FindPad(Cm, '2');
        Rep := Rep + Rf[i] + ' rot ' + FormatFloat('0', Cm.Rotation) + ': 1 ' + PadText(P1) + ' | 2 ' + PadText(P2);
        If (Not PadOn(P1, AX[i], AY[i])) Or (Not PadOn(P2, BX[i], BY[i])) Then
        Begin
            NBad := NBad + 1;
            Rep := Rep + '  <-- OFF PLAN (want 1 (' + FormatFloat('0.000', AX[i]) + ', ' + FormatFloat('0.000', AY[i]) + ') 2 (' +
                   FormatFloat('0.000', BX[i]) + ', ' + FormatFloat('0.000', BY[i]) + '))';
        End;
        If (Cm.NameOn) Or (Cm.CommentOn) Then Rep := Rep + '  <-- designator/comment still shown';
        Rep := Rep + #13#10;
    End;

    If NBad > 0 Then
    Begin
        { ---- all-or-nothing: put all 16 back ---- }
        PCBServer.PreProcess;
        For i := 0 To 15 Do
        Begin
            Cm := Brd.GetPcbComponentByRefDes(Rf[i]);
            Cm.BeginModify;
            Cm.Layer := OLay[i];
            Cm.Rotation := ORot[i];
            Cm.X := OX[i];
            Cm.Y := OY[i];
            Cm.NameOn := ONm[i];
            Cm.CommentOn := OCm[i];
            Cm.EndModify;
        End;
        PCBServer.PostProcess;
        InvalidateAll(Brd);
        Brd.ViewManager_FullUpdate;
        ShowMessage('SeriesRPlace PROBLEM: ' + IntToStr(NBad) + ' part(s) off plan; ALL 16 were put back where the ECO left them. Do not run the copper script.' + #13#10 + Rep);
        Exit;
    End;

    InvalidateAll(Brd);
    Brd.ViewManager_FullUpdate;
    ShowMessage('SeriesRPlace OK: R119-R134 on Top, all 32 pads within 0.005 mm of plan, designators/comments hidden.' + #13#10 +
                'Measured pad centres (board mm) and nets:' + #13#10 + Rep + 'Next: AsarSeriesRClass (SeriesRClass).');
End;

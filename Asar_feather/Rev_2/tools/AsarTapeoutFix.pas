{ AsarTapeoutFix.pas -- 2026-12-11, tape-out fixes on Rev 2 (docs/tapeout_fixes_2026-12-11.md,
  tools/route/tapeout_fix/). One procedure, TapeoutFix, with Rev_2 asar_feather.PcbDoc focused:
  1. U2's exposed pad EP (FT2232HQ QFN-64, 4.20 mm square at (13.700, 7.400), Top) goes on net GND. FTDI's current
     datasheet (DS_FT2232H, p57 section 8.1 note 2): the bottom-side central pad must be connected to system ground.
     The schematic got the matching pin EP on GND (tools/route/tapeout_fix/sch_fix.py).
  2. Nine Top-L2 laser vias 0.30 / 0.15 (the board's 0.15 laser class, 0.47:1 through the 0.071 mm 1080 prepreg) on
     net GND inside the pad, a 3 x 3 pattern at x 12.600 / 13.900 / 15.150, y 5.700 / 6.850 / 9.000: they land on the
     solid L2-GND pour, which no via touches under the pad today. Every one is at least 0.350 mm hole edge to hole edge
     from any other hole in plan view, any span (the board rule is 0.24 mm), so none adds an offset drill pair (Q3).
     Lands are at least 0.25 mm inside the pad edge (filled and capped like every via-in-pad).
  3. A Top Overlay free text "REV2", 0.80 mm high, 0.15 mm stroke (as the other labels), anchor (5.450, 12.150), in the
     free strip between X1 and U2 below the "X1" label: ink box about 5.375..8.455 x 12.075..13.025, at least 0.254 mm
     (the silk-to-silk / silk-to-mask rules) from every Top pad opening, overlay line and text.
     As run on 2026-12-11 that last claim did not hold: Altium's silk-to-silk rule measures the text's bounding BOX
     (x 5.300..8.532, y 12.000..13.100 at this anchor), which came 0.221 mm from U2's pin-1 arc at (8.525, 11.675).
     AsarRev2Nudge.pas then moved the text 0.10 mm north, to anchor (5.450, 12.250), box y 12.100..13.200; the
     release DRC (docs/drc_tapeout_fix.drc) is 0 / 0. Re-running this script on another board: use 12.250.
  Refuses, changing nothing, unless the board guard holds (Chr(92) path on DM_FullPath and Brd.FileName), U2-EP has no
  net and sits at (13.700, 7.400) within 0.002 mm with a 4.20 mm square, no via lies within 0.45 mm of a new site, and
  no Top Overlay text "REV2" exists. Then: Repour All, RebuildConnections (AsarSeriesRConn.pas), DRC with Component
  Clearance, save, close, mark_microvias --expect 1377, reopen, DRC, save. An Altium script-error box mid-way leaves a
  half-changed board: close it WITHOUT saving (or restore backups/asar_feather.PcbDoc.pre-tapeout-fix). }

Function TFTarget : String;
Var
    S : String;
Begin
    S := Chr(92);
    Result := S + 'Asar_feather' + S + 'Rev_2' + S + 'Asar_feather.PrjPcb' + S + 'asar_feather.PcbDoc';
End;

Function TFNet(B : IPCB_Board; AName : String) : IPCB_Net;
Var
    It : IPCB_BoardIterator;
    N  : IPCB_Net;
Begin
    Result := Nil;
    It := B.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eNetObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    N := It.FirstPCBObject;
    While N <> Nil Do
    Begin
        If N.Name = AName Then Result := N;
        N := It.NextPCBObject;
    End;
    B.BoardIterator_Destroy(It);
End;

Procedure TapeoutFix;
Var
    Doc : IDocument;
    B : IPCB_Board;
    G : IPCB_Net;
    C : IPCB_Component;
    PIt : IPCB_GroupIterator;
    Pd, EP : IPCB_Pad;
    It : IPCB_BoardIterator;
    V : IPCB_Via;
    T : IPCB_Text;
    R : TCoordRect;
    SX, SY : Array[0..8] Of Double;
    i, nEP, nNear, nAdded, nGndVia : Integer;
    x, y, d : Double;
    Msg : String;
Begin
    Doc := GetWorkspace.DM_FocusedDocument;
    If (Doc = Nil) Or (Pos(TFTarget, Doc.DM_FullPath) = 0) Then
    Begin
        ShowMessage('Refusing: focus' + TFTarget + ' first; nothing changed.');
        Exit;
    End;
    B := PCBServer.GetCurrentPCBBoard;
    If B = Nil Then Begin ShowMessage('Refusing: no PCB board is current; nothing changed.'); Exit; End;
    If Pos(TFTarget, B.FileName) = 0 Then
    Begin
        ShowMessage('Refusing: the current board is ' + B.FileName + '; nothing changed.');
        Exit;
    End;
    SX[0] := 12.600; SY[0] := 5.700;
    SX[1] := 13.900; SY[1] := 5.700;
    SX[2] := 15.150; SY[2] := 5.700;
    SX[3] := 12.600; SY[3] := 6.850;
    SX[4] := 13.900; SY[4] := 6.850;
    SX[5] := 15.150; SY[5] := 6.850;
    SX[6] := 12.600; SY[6] := 9.000;
    SX[7] := 13.900; SY[7] := 9.000;
    SX[8] := 15.150; SY[8] := 9.000;

    G := TFNet(B, 'GND');
    If G = Nil Then Begin ShowMessage('Refusing: net GND not found; nothing changed.'); Exit; End;
    C := B.GetPcbComponentByRefDes('U2');
    If C = Nil Then Begin ShowMessage('Refusing: U2 not found; nothing changed.'); Exit; End;
    EP := Nil;
    nEP := 0;
    PIt := C.GroupIterator_Create;
    PIt.AddFilter_ObjectSet(MkSet(ePadObject));
    Pd := PIt.FirstPCBObject;
    While Pd <> Nil Do
    Begin
        If Pd.Name = 'EP' Then Begin EP := Pd; nEP := nEP + 1; End;
        Pd := PIt.NextPCBObject;
    End;
    C.GroupIterator_Destroy(PIt);
    If nEP <> 1 Then Begin ShowMessage('Refusing: U2 has ' + IntToStr(nEP) + ' pads named EP; nothing changed.'); Exit; End;
    If EP.Net <> Nil Then Begin ShowMessage('Refusing: U2-EP is already on net ' + EP.Net.Name + '; nothing changed.'); Exit; End;
    x := CoordToMMs(EP.X - B.XOrigin);
    y := CoordToMMs(EP.Y - B.YOrigin);
    If (Abs(x - 13.700) > 0.002) Or (Abs(y - 7.400) > 0.002) Or (Abs(CoordToMMs(EP.TopXSize) - 4.200) > 0.002) Or
       (Abs(CoordToMMs(EP.TopYSize) - 4.200) > 0.002) Then
    Begin
        ShowMessage('Refusing: U2-EP is at ' + FormatFloat('0.000', x) + ', ' + FormatFloat('0.000', y) + ' size ' +
            FormatFloat('0.000', CoordToMMs(EP.TopXSize)) + '; expected 13.700, 7.400, 4.200; nothing changed.');
        Exit;
    End;

    nNear := 0;
    Msg := '';
    It := B.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eViaObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    V := It.FirstPCBObject;
    While V <> Nil Do
    Begin
        x := CoordToMMs(V.X - B.XOrigin);
        y := CoordToMMs(V.Y - B.YOrigin);
        For i := 0 To 8 Do
        Begin
            d := Sqrt(Sqr(x - SX[i]) + Sqr(y - SY[i]));
            If d < 0.45 Then
            Begin
                nNear := nNear + 1;
                Msg := Msg + ' (' + FormatFloat('0.000', x) + ', ' + FormatFloat('0.000', y) + ')';
            End;
        End;
        V := It.NextPCBObject;
    End;
    B.BoardIterator_Destroy(It);
    If nNear > 0 Then
    Begin
        ShowMessage('Refusing: ' + IntToStr(nNear) + ' via(s) within 0.45 mm of a new site:' + Msg + '; nothing changed.');
        Exit;
    End;

    It := B.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTextObject));
    It.AddFilter_LayerSet(MkSet(eTopOverlay));
    It.AddFilter_Method(eProcessAll);
    T := It.FirstPCBObject;
    While T <> Nil Do
    Begin
        If T.Text = 'REV2' Then
        Begin
            B.BoardIterator_Destroy(It);
            ShowMessage('Refusing: a Top Overlay text REV2 already exists; nothing changed.');
            Exit;
        End;
        T := It.NextPCBObject;
    End;
    B.BoardIterator_Destroy(It);

    PCBServer.PreProcess;
    EP.BeginModify;
    EP.Net := G;
    EP.EndModify;
    G.AddPCBObject(EP);

    nAdded := 0;
    For i := 0 To 8 Do
    Begin
        V := PCBServer.PCBObjectFactory(eViaObject, eNoDimension, eCreate_Default);
        V.X := B.XOrigin + MMsToCoord(SX[i]);
        V.Y := B.YOrigin + MMsToCoord(SY[i]);
        V.Size := MMsToCoord(0.30);
        V.HoleSize := MMsToCoord(0.15);
        V.LowLayer := eTopLayer;
        V.HighLayer := eMidLayer3;
        V.Net := G;
        B.AddPCBObject(V);
        G.AddPCBObject(V);
        nAdded := nAdded + 1;
    End;

    T := PCBServer.PCBObjectFactory(eTextObject, eNoDimension, eCreate_Default);
    T.Layer := eTopOverlay;
    T.Text := 'REV2';
    T.UseTTFonts := False;
    T.Size := MMsToCoord(0.80);
    T.Width := MMsToCoord(0.15);
    T.Rotation := 0;
    T.XLocation := B.XOrigin + MMsToCoord(5.450);
    T.YLocation := B.YOrigin + MMsToCoord(12.150);
    B.AddPCBObject(T);
    PCBServer.PostProcess;
    B.ViewManager_FullUpdate;

    nGndVia := 0;
    It := B.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eViaObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    V := It.FirstPCBObject;
    While V <> Nil Do
    Begin
        x := CoordToMMs(V.X - B.XOrigin);
        y := CoordToMMs(V.Y - B.YOrigin);
        If (Abs(x - 13.700) < 2.1) And (Abs(y - 7.400) < 2.1) And (V.Net <> Nil) Then
            If V.Net.Name = 'GND' Then nGndVia := nGndVia + 1;
        V := It.NextPCBObject;
    End;
    B.BoardIterator_Destroy(It);

    R := T.BoundingRectangle;
    Msg := 'none';
    If EP.Net <> Nil Then Msg := EP.Net.Name;
    ShowMessage('TapeoutFix OK: U2-EP net ' + Msg + '; ' + IntToStr(nAdded) + ' of 9 lasers placed, ' + IntToStr(nGndVia) +
        ' GND vias inside the pad; text REV2 box x ' + FormatFloat('0.000', CoordToMMs(R.Left - B.XOrigin)) + '..' +
        FormatFloat('0.000', CoordToMMs(R.Right - B.XOrigin)) + ', y ' + FormatFloat('0.000', CoordToMMs(R.Bottom - B.YOrigin)) +
        '..' + FormatFloat('0.000', CoordToMMs(R.Top - B.YOrigin)) + '. Next: Repour All, RebuildConnections, DRC, save.');
End;

{ AsarLibMolex_MX1.pas -- GENERATED 2026-12-16 by tools/route/x3_molex/altium/emit_lib.py; do not edit by hand.
  Draws MOLEX-503398-1892 (X3, microSD push-push socket) in the focused Rev_3 asar_feather.PcbLib: 14 pads, 12 tracks, 2 arcs.
  Land pattern: Molex drawing SD-503398-003 sheet 2 (tools/route/x3_molex/pattern.py; the GCT MEM2080 has the same pads).
  Frame: origin = body centre, card mouth -Y, pin 1 at the +X end, as the DM3D-SF it replaces. Body 13.10 x 14.05, 1.28 high
  (largest 13.50 x 14.35 x 1.40). The front 0.20 mm of the body overhangs the board edge, so there is no front silk line.
  Pads are Top SMD rectangles; the mask opening comes from the board rule InComponent(X3) (0.04).
  Mechanical 3 = body outline 0.127; Mechanical 7 = the outline broken at the pads + pin-1 dot (as the DM3D-SF).
  Top Overlay = outline 0.15 outside the LARGEST body, 0.254 clear of every mask opening and of the neighbours at the
  planned position (origin (43.9750, 11.4300), rotation 270, Bottom), and a 0.40 mm pin-1 dot beside G1, visible after assembly.
  The 3D body is added on the board by AsarX3Body_MX1.pas (a library script cannot make one).
  Refuses unless the focused document is Rev_3 asar_feather.PcbLib and has no MOLEX-503398-1892 yet. Re-counts and
  re-measures everything before it reports. SAVE = File > Save the PcbLib only. DO NOT SAVE, or an Altium script-error
  box: close the PcbLib WITHOUT saving and reopen it. }

Var
    Report : String;
    NBad : Integer;
    OffX, OffY : TCoord;

{ the tail of the only path this script accepts; Chr(92) is the path separator }
Function TargetPath : String;
Var
    S : String;
Begin
    S := Chr(92);
    Result := S + 'Asar_feather' + S + 'Rev_3' + S + 'Asar_feather.PrjPcb' + S + 'asar_feather.PcbLib';
End;

Function EndsWithTarget(P : String) : Boolean;
Var
    tail, full : String;
Begin
    tail := UpperCase(TargetPath);
    full := UpperCase(P);
    Result := (Length(full) >= Length(tail)) And (Copy(full, Length(full) - Length(tail) + 1, Length(tail)) = tail);
End;

Function LibOrNil : IPCB_Library;
Var
    Doc : IDocument;
Begin
    Result := Nil;
    Doc := GetWorkspace.DM_FocusedDocument;
    If Doc = Nil Then
    Begin
        ShowMessage('Refusing (DrawMolexMX1): no document is focused; nothing changed.');
        Exit;
    End;
    If Not EndsWithTarget(Doc.DM_FullPath) Then
    Begin
        ShowMessage('Refusing (DrawMolexMX1): the focused document is ' + Doc.DM_FullPath + '; its path must end in ' + TargetPath + '. Nothing changed.');
        Exit;
    End;
    Result := PCBServer.GetCurrentPCBLibrary;
    If Result = Nil Then
    Begin
        ShowMessage('Refusing (DrawMolexMX1): no PCB library is current; nothing changed.');
        Exit;
    End;
    If Not EndsWithTarget(Result.Board.FileName) Then
    Begin
        ShowMessage('Refusing (DrawMolexMX1): the current library is ' + Result.Board.FileName + ', not ' + TargetPath + '; nothing changed.');
        Result := Nil;
        Exit;
    End;
End;

Procedure Fail(S : String);
Begin
    NBad := NBad + 1;
    If NBad <= 30 Then Report := Report + S + #13#10;
End;

Function FindFp(Lib : IPCB_Library; AName : String) : IPCB_LibComponent;
Var
    It : IPCB_LibraryIterator;
    Fp : IPCB_LibComponent;
Begin
    Result := Nil;
    It := Lib.LibraryIterator_Create;
    It.SetState_FilterAll;
    Fp := It.FirstPCBObject;
    While Fp <> Nil Do
    Begin
        If Fp.Name = AName Then Result := Fp;
        Fp := It.NextPCBObject;
    End;
    Lib.LibraryIterator_Destroy(It);
End;

Procedure MPad(Fp : IPCB_LibComponent; AName : String; X, Y, DX, DY : Double);
Var
    P : IPCB_Pad;
Begin
    P := PCBServer.PCBObjectFactory(ePadObject, eNoDimension, eCreate_Default);
    P.Name := AName;
    P.X := MMsToCoord(X);
    P.Y := MMsToCoord(Y);
    P.TopShape := eRectangular;
    P.MidShape := eRectangular;
    P.BotShape := eRectangular;
    P.TopXSize := MMsToCoord(DX);
    P.TopYSize := MMsToCoord(DY);
    P.MidXSize := MMsToCoord(DX);
    P.MidYSize := MMsToCoord(DY);
    P.BotXSize := MMsToCoord(DX);
    P.BotYSize := MMsToCoord(DY);
    P.Layer := eTopLayer;
    P.HoleSize := 0;
    Fp.AddPCBObject(P);
End;

Procedure MLine(Fp : IPCB_LibComponent; L : TLayer; W, X1, Y1, X2, Y2 : Double);
Var
    T : IPCB_Track;
Begin
    T := PCBServer.PCBObjectFactory(eTrackObject, eNoDimension, eCreate_Default);
    T.X1 := MMsToCoord(X1);
    T.Y1 := MMsToCoord(Y1);
    T.X2 := MMsToCoord(X2);
    T.Y2 := MMsToCoord(Y2);
    T.Width := MMsToCoord(W);
    T.Layer := L;
    Fp.AddPCBObject(T);
End;

Procedure MDot(Fp : IPCB_LibComponent; L : TLayer; R, W, X, Y : Double);
Var
    A : IPCB_Arc;
Begin
    A := PCBServer.PCBObjectFactory(eArcObject, eNoDimension, eCreate_Default);
    A.XCenter := MMsToCoord(X);
    A.YCenter := MMsToCoord(Y);
    A.Radius := MMsToCoord(R);
    A.LineWidth := MMsToCoord(W);
    A.StartAngle := 0;
    A.EndAngle := 360;
    A.Layer := L;
    Fp.AddPCBObject(A);
End;

{ objects of the footprint: pads (k = 1), tracks (k = 2) or arcs (k = 3); -1 for another k }
Function CountOf(Fp : IPCB_LibComponent; k : Integer) : Integer;
Var
    GI : IPCB_GroupIterator;
    O  : IPCB_Primitive;
Begin
    Result := -1;
    If (k < 1) Or (k > 3) Then Exit;
    Result := 0;
    GI := Fp.GroupIterator_Create;
    If k = 1 Then GI.AddFilter_ObjectSet(MkSet(ePadObject));
    If k = 2 Then GI.AddFilter_ObjectSet(MkSet(eTrackObject));
    If k = 3 Then GI.AddFilter_ObjectSet(MkSet(eArcObject));
    O := GI.FirstPCBObject;
    While O <> Nil Do
    Begin
        Result := Result + 1;
        O := GI.NextPCBObject;
    End;
    Fp.GroupIterator_Destroy(GI);
End;

Function PadOf(Fp : IPCB_LibComponent; AName : String) : IPCB_Pad;
Var
    GI : IPCB_GroupIterator;
    O  : IPCB_Pad;
Begin
    Result := Nil;
    GI := Fp.GroupIterator_Create;
    GI.AddFilter_ObjectSet(MkSet(ePadObject));
    O := GI.FirstPCBObject;
    While O <> Nil Do
    Begin
        If O.Name = AName Then Result := O;
        O := GI.NextPCBObject;
    End;
    Fp.GroupIterator_Destroy(GI);
End;

{ one pad re-measured from pad 1: centre and size within 0.001 mm }
Procedure ChkPad(Fp : IPCB_LibComponent; AName : String; X, Y, DX, DY : Double);
Var
    P : IPCB_Pad;
Begin
    P := PadOf(Fp, AName);
    If P = Nil Then
    Begin
        Fail('pad ' + AName + ' is missing');
        Exit;
    End;
    If (Abs(CoordToMMs(P.X - OffX) - X) > 0.001) Or (Abs(CoordToMMs(P.Y - OffY) - Y) > 0.001) Or
       (Abs(CoordToMMs(P.TopXSize) - DX) > 0.001) Or (Abs(CoordToMMs(P.TopYSize) - DY) > 0.001) Then
        Fail('pad ' + AName + ' is ' + FormatFloat('0.0000', CoordToMMs(P.X - OffX)) + ', ' + FormatFloat('0.0000', CoordToMMs(P.Y - OffY)) +
             ' size ' + FormatFloat('0.0000', CoordToMMs(P.TopXSize)) + ' x ' + FormatFloat('0.0000', CoordToMMs(P.TopYSize)));
End;

Procedure DrawMolexMX1;
Var
    Lib : IPCB_Library;
    Fp, Chk : IPCB_LibComponent;
    P1 : IPCB_Pad;
Begin
    Lib := LibOrNil;
    If Lib = Nil Then Exit;
    Report := '';
    NBad := 0;
    If FindFp(Lib, 'MOLEX-503398-1892') <> Nil Then
    Begin
        ShowMessage('Refusing (DrawMolexMX1): MOLEX-503398-1892 already exists in this library; nothing changed.');
        Exit;
    End;
    If FindFp(Lib, 'DM3D-SF') = Nil Then
    Begin
        ShowMessage('Refusing (DrawMolexMX1): the DM3D-SF is not in this library, so it is not the Asar Feather library; nothing changed.');
        Exit;
    End;

    Fp := PCBServer.CreatePCBLibComp;
    Fp.Name := 'MOLEX-503398-1892';
    Fp.Description := 'Molex 503398-1892 microSD push-push socket, 1.28 mm high; land pattern per Molex SD-503398-003 sheet 2; GCT MEM2080-00-128-00-A fits the same pads';
    Fp.Height := MMsToCoord(1.28);
    Lib.RegisterComponent(Fp);

    MPad(Fp, '1', 2.3800, -5.6250, 0.7000, 1.1000);
    MPad(Fp, '2', 1.2800, -5.6250, 0.7000, 1.1000);
    MPad(Fp, '3', 0.1800, -5.6250, 0.7000, 1.1000);
    MPad(Fp, '4', -0.9200, -5.6250, 0.7000, 1.1000);
    MPad(Fp, '5', -2.0200, -5.6250, 0.7000, 1.1000);
    MPad(Fp, '6', -3.1200, -5.6250, 0.7000, 1.1000);
    MPad(Fp, '7', -4.2200, -5.6250, 0.7000, 1.1000);
    MPad(Fp, '8', -5.3200, -5.6250, 0.7000, 1.1000);
    MPad(Fp, 'G1', 6.2600, -5.6100, 1.1400, 1.8300);
    MPad(Fp, 'G2', -6.4000, -5.1250, 0.8600, 2.8000);
    MPad(Fp, 'G3', 6.4800, 5.6400, 0.7000, 3.3300);
    MPad(Fp, 'G4', -6.4800, 5.6400, 0.7000, 3.3300);
    MPad(Fp, 'A', -0.0950, 6.9150, 1.0500, 0.7800);
    MPad(Fp, 'B', 4.1700, 6.8400, 0.9000, 0.9300);

    MLine(Fp, eMechanical3, 0.127, -6.5500, -7.0250, 6.5500, -7.0250);
    MLine(Fp, eMechanical3, 0.127, 6.5500, -7.0250, 6.5500, 7.0250);
    MLine(Fp, eMechanical3, 0.127, 6.5500, 7.0250, -6.5500, 7.0250);
    MLine(Fp, eMechanical3, 0.127, -6.5500, 7.0250, -6.5500, -7.0250);
    MLine(Fp, eMechanical7, 0.127, -6.5500, -7.0250, 6.5500, -7.0250);
    MLine(Fp, eMechanical7, 0.127, 6.5500, -4.4750, 6.5500, 3.7550);
    MLine(Fp, eMechanical7, 0.127, 5.9100, 7.0250, 4.8400, 7.0250);
    MLine(Fp, eMechanical7, 0.127, 3.5000, 7.0250, 0.6500, 7.0250);
    MLine(Fp, eMechanical7, 0.127, -0.8400, 7.0250, -5.9100, 7.0250);
    MLine(Fp, eMechanical7, 0.127, -6.5500, 3.7550, -6.5500, -3.5050);
    MLine(Fp, eTopOverlay, 0.150, 6.8350, -4.3140, 6.8350, 3.5990);
    MLine(Fp, eTopOverlay, 0.150, -6.8350, -3.3440, -6.8350, 3.5990);
    MDot(Fp, eMechanical7, 0.10, 0.20, 7.3300, -6.3250);
    MDot(Fp, eTopOverlay, 0.10, 0.20, 7.3300, -6.3250);

    Lib.CurrentComponent := Fp;
    Lib.Board.ViewManager_FullUpdate;

    { ---- re-count and re-measure what the library now holds under this name ---- }
    Chk := FindFp(Lib, 'MOLEX-503398-1892');
    If Chk = Nil Then
        Fail('the footprint is not in the library after drawing')
    Else
    Begin
        If CountOf(Chk, 1) <> 14 Then Fail('pads ' + IntToStr(CountOf(Chk, 1)) + ', expected 14');
        If CountOf(Chk, 2) <> 12 Then Fail('tracks ' + IntToStr(CountOf(Chk, 2)) + ', expected 12');
        If CountOf(Chk, 3) <> 2 Then Fail('arcs ' + IntToStr(CountOf(Chk, 3)) + ', expected 2');
        P1 := PadOf(Chk, '1');
        If P1 = Nil Then
            Fail('pad 1 is missing')
        Else
        Begin
            OffX := P1.X - MMsToCoord(2.3800);
            OffY := P1.Y - MMsToCoord(-5.6250);
            ChkPad(Chk, '1', 2.3800, -5.6250, 0.7000, 1.1000);
            ChkPad(Chk, '2', 1.2800, -5.6250, 0.7000, 1.1000);
            ChkPad(Chk, '3', 0.1800, -5.6250, 0.7000, 1.1000);
            ChkPad(Chk, '4', -0.9200, -5.6250, 0.7000, 1.1000);
            ChkPad(Chk, '5', -2.0200, -5.6250, 0.7000, 1.1000);
            ChkPad(Chk, '6', -3.1200, -5.6250, 0.7000, 1.1000);
            ChkPad(Chk, '7', -4.2200, -5.6250, 0.7000, 1.1000);
            ChkPad(Chk, '8', -5.3200, -5.6250, 0.7000, 1.1000);
            ChkPad(Chk, 'G1', 6.2600, -5.6100, 1.1400, 1.8300);
            ChkPad(Chk, 'G2', -6.4000, -5.1250, 0.8600, 2.8000);
            ChkPad(Chk, 'G3', 6.4800, 5.6400, 0.7000, 3.3300);
            ChkPad(Chk, 'G4', -6.4800, 5.6400, 0.7000, 3.3300);
            ChkPad(Chk, 'A', -0.0950, 6.9150, 1.0500, 0.7800);
            ChkPad(Chk, 'B', 4.1700, 6.8400, 0.9000, 0.9300);
        End;
    End;
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE (DrawMolexMX1): ' + IntToStr(NBad) + ' check(s) failed. Close the PcbLib WITHOUT saving and reopen it.' + #13#10 + Report)
    Else
        ShowMessage('SAVE (DrawMolexMX1 OK): MOLEX-503398-1892 drawn with 14 pads, 12 tracks (2 of them Top Overlay) and 2 arcs, height 1.28 mm. ' +
            'File > Save this PcbLib only, close it, then run check_lib_mx.py on the saved file before the ECO.');
End;

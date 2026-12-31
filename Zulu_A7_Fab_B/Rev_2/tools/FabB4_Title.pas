{ FabB4_Title.pas -- GENERATED 2026-12-11 by tools/route/rev4/j1/final/emit_j1_scripts.py; do not edit by hand.
  Fab B Rev 4 silkscreen title (owner 2026-12-11: "write ZULU A7 on top layer, and find a place at the bottom layer to
  write REV 2.7"; spots verified by gate_j1.py, gates/B/silk.txt; per-side margins final/title_margins.json):
   - title 'ZULU A7 2.2' (37.7000, 3.7700) -> 'ZULU A7' at (40.3000, 3.7700), 1.3 / 0.18 kept (the old text's centre kept); model ink x 40.2100..49.0567 y 3.6800..5.1600; nearest
     ruled neighbours: text C19 to the south (allowance 0.135), text U1 to the north (0.14); west / east free (>= 1.5);
   - NEW Bottom Overlay 'REV 2.7', MIRRORED, 1 / 0.15, anchor (49.0000, 15.1250) rot 0 (a mirrored text's ink runs -x from the anchor: model
     x 42.2583..49.0750 y 15.0500..16.2000), off every Bottom body, 13.85 mm from J1's pads; nearest: R134-2's mask opening to the north
     (allowance 0.145), C123-2's to the south (0.145).
  RUN after FabBCopper_Rev4J1.  Refuses unless J1 is placed, exactly one free Top 'ZULU A7 2.2' sits at (37.7000, 3.7700) (1.3 / 0.18, stroke font,
  not mirrored) and its measured box is inside the envelope of the model box (Left / Right within 0.15 / 0.40, Bottom
  -0.125..+0.15, Top -0.15..+0.13: a title already lower / higher than that would break the rule after the move), its
  measured Top offset <= 0.135 and Bottom offset >= -0.135 (the REV text's north / south tolerance: the same readback offset on
  the new text would cross the R134-2 / C123-2 limit, so it refuses BEFORE writing instead of ending in DO NOT SAVE), no free
  'ZULU A7' on Top and no free 'REV 2.7' on either overlay exist, and the neighbours that bound the margins are where the plan has
  them.  The new text is fully built (MirrorFlag first) before anything on the board changes.  After (RELATIVE to the
  measured readback): the re-lettered title's Left / Bottom / Top must keep the offsets the old box showed (0.02 mm) and
  its Right within 0.15 of the model + offset + 0.2183 (fix stage: the model's right edge overstates the ink of the old
  last glyph '2' by 0.2211 and of the new '7' by 0.0028, measured on the released Rev 2 / Rev 3 GTO Gerbers; the JTAG step's
  CheckRev4 readback of the old title is that ink grown by w/2 = 0.09 on every side, so the expected readback is x
  40.120..49.144 y 3.590..5.250); both boxes inside the per-side legality limits; a miss is DO NOT SAVE.
  Procedure TitleRev4. }

Var
    Brd    : IPCB_Board;
    Bad    : String;
    NBad   : Integer;
    NPadOk : Integer;
    Info   : String;

Function TargetPath : String;
Var
    S : String;
Begin
    S := Chr(92);
    Result := S + 'Zulu_A7_Fab_B' + S + 'Rev_1_3' + S + 'Imported zulu_a7.PrjPcb' + S + 'zulu_a7_fab_b.PcbDoc';
End;

Function EndsWithTarget(P : String) : Boolean;
Var
    T, U : String;
Begin
    T := UpperCase(TargetPath);
    U := UpperCase(P);
    Result := (Length(U) >= Length(T)) And (Copy(U, Length(U) - Length(T) + 1, Length(T)) = T);
End;

Function GuardBoard(Who : String) : IPCB_Board;
Var
    Doc : IDocument;
Begin
    Result := Nil;
    Doc := GetWorkspace.DM_FocusedDocument;
    If Doc = Nil Then
    Begin
        ShowMessage('Refusing (' + Who + '): no document is focused; nothing changed.');
        Exit;
    End;
    If Not EndsWithTarget(Doc.DM_FullPath) Then
    Begin
        ShowMessage('Refusing (' + Who + '): the focused document is ' + Doc.DM_FullPath + '; its path must end in ' +
            TargetPath + '. Nothing changed.');
        Exit;
    End;
    Result := PCBServer.GetCurrentPCBBoard;
    If Result = Nil Then
    Begin
        ShowMessage('Refusing (' + Who + '): no PCB board is current; nothing changed.');
        Exit;
    End;
    If Not EndsWithTarget(Result.FileName) Then
    Begin
        ShowMessage('Refusing (' + Who + '): the current board is ' + Result.FileName + ', not the Rev 4 board; nothing changed.');
        Result := Nil;
        Exit;
    End;
End;

Procedure Fail(S : String);
Begin
    NBad := NBad + 1;
    If NBad <= 30 Then Bad := Bad + S + #13#10;
End;

Function RotOff(A, B : Double) : Double;
Var
    d : Double;
Begin
    d := A - B;
    While d < 0 Do d := d + 360;
    While d >= 360 Do d := d - 360;
    If d > 180 Then d := 360 - d;
    Result := d;
End;

Function FmtXY(X, Y : Double) : String;
Begin
    Result := '(' + FormatFloat('0.0000', X) + ', ' + FormatFloat('0.0000', Y) + ')';
End;

Function MX(C : TCoord) : Double;
Begin
    Result := CoordToMMs(C - Brd.XOrigin);
End;

Function MY(C : TCoord) : Double;
Begin
    Result := CoordToMMs(C - Brd.YOrigin);
End;

Function FindPad(C : IPCB_Component; PName : String) : IPCB_Pad;
Var
    It : IPCB_GroupIterator;
    P  : IPCB_Pad;
Begin
    Result := Nil;
    It := C.GroupIterator_Create;
    It.AddFilter_ObjectSet(MkSet(ePadObject));
    P := It.FirstPCBObject;
    While P <> Nil Do
    Begin
        If P.Name = PName Then Result := P;
        P := It.NextPCBObject;
    End;
    C.GroupIterator_Destroy(It);
End;

Function PadNameCount(C : IPCB_Component; PName : String) : Integer;
Var
    It : IPCB_GroupIterator;
    P  : IPCB_Pad;
Begin
    Result := 0;
    It := C.GroupIterator_Create;
    It.AddFilter_ObjectSet(MkSet(ePadObject));
    P := It.FirstPCBObject;
    While P <> Nil Do
    Begin
        If P.Name = PName Then Result := Result + 1;
        P := It.NextPCBObject;
    End;
    C.GroupIterator_Destroy(It);
End;

Function PadCount(C : IPCB_Component) : Integer;
Var
    It : IPCB_GroupIterator;
    P  : IPCB_Pad;
Begin
    Result := 0;
    It := C.GroupIterator_Create;
    It.AddFilter_ObjectSet(MkSet(ePadObject));
    P := It.FirstPCBObject;
    While P <> Nil Do
    Begin
        Result := Result + 1;
        P := It.NextPCBObject;
    End;
    C.GroupIterator_Destroy(It);
End;

Function NetOf(P : IPCB_Pad) : String;
Begin
    Result := '';
    If P.Net <> Nil Then Result := P.Net.Name;
End;

{ pad Ref-PName: exactly one pad of that name, on Net, at (X, Y) within Tol }
Function PadOk(Ref, PName, Net : String; X, Y, Tol : Double; Var Why : String) : Boolean;
Var
    C : IPCB_Component;
    P : IPCB_Pad;
Begin
    Result := False;
    Why := '';
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Begin Why := Ref + ' not found'; Exit; End;
    If PadNameCount(C, PName) <> 1 Then Begin Why := Ref + ' has ' + IntToStr(PadNameCount(C, PName)) + ' pads named ' + PName; Exit; End;
    P := FindPad(C, PName);
    If NetOf(P) <> Net Then Begin Why := Ref + '-' + PName + ' net is "' + NetOf(P) + '", expected "' + Net + '"'; Exit; End;
    If (Abs(MX(P.X) - X) > Tol) Or (Abs(MY(P.Y) - Y) > Tol) Then
    Begin
        Why := Ref + '-' + PName + ' is at ' + FmtXY(MX(P.X), MY(P.Y)) + ', expected ' + FmtXY(X, Y);
        Exit;
    End;
    Result := True;
End;

Procedure PrePad(Ref, PName, Net : String; X, Y : Double);
Var
    Why : String;
Begin
    If Not PadOk(Ref, PName, Net, X, Y, 0.002, Why) Then Fail('before: ' + Why);
End;

Procedure VPad(Ref, PName, Net : String; X, Y : Double);
Var
    Why : String;
Begin
    If PadOk(Ref, PName, Net, X, Y, 0.001, Why) Then NPadOk := NPadOk + 1 Else Fail('after: ' + Why);
End;

{ component Ref: footprint, side, origin, rotation (Tol mm / 0.01 deg) }
Function CompOk(Ref, Pat : String; Bot : Boolean; Rot, X, Y, Tol : Double; Var Why : String) : Boolean;
Var
    C : IPCB_Component;
Begin
    Result := False;
    Why := '';
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Begin Why := Ref + ' is not on the board'; Exit; End;
    If C.Pattern <> Pat Then Begin Why := Ref + ' footprint is ' + C.Pattern + ', expected ' + Pat; Exit; End;
    If Bot And (C.Layer <> eBottomLayer) Then Begin Why := Ref + ' is not on the Bottom side'; Exit; End;
    If (Not Bot) And (C.Layer <> eTopLayer) Then Begin Why := Ref + ' is not on the Top side'; Exit; End;
    If (Abs(MX(C.X) - X) > Tol) Or (Abs(MY(C.Y) - Y) > Tol) Then
    Begin
        Why := Ref + ' origin is ' + FmtXY(MX(C.X), MY(C.Y)) + ', expected ' + FmtXY(X, Y);
        Exit;
    End;
    If RotOff(C.Rotation, Rot) > 0.01 Then
    Begin
        Why := Ref + ' rotation is ' + FormatFloat('0.###', C.Rotation) + ', expected ' + FormatFloat('0.###', Rot);
        Exit;
    End;
    Result := True;
End;

{ free (not in a component) texts on Lay whose text is Txt: NAll anywhere, NAt at anchor (X, Y) and rotation Rot }
Function FreeText(Lay : TLayer; Txt : String; X, Y, Rot, Tol : Double; Var NAt, NAll : Integer) : IPCB_Text;
Var
    It : IPCB_BoardIterator;
    O  : IPCB_Text;
Begin
    Result := Nil;
    NAt := 0;
    NAll := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTextObject));
    It.AddFilter_LayerSet(MkSet(Lay));
    It.AddFilter_Method(eProcessAll);
    O := It.FirstPCBObject;
    While O <> Nil Do
    Begin
        If (Not O.InComponent) And (O.Text = Txt) Then
        Begin
            NAll := NAll + 1;
            If (Abs(MX(O.XLocation) - X) <= Tol) And (Abs(MY(O.YLocation) - Y) <= Tol) And (RotOff(O.Rotation, Rot) < 0.01) Then
            Begin
                Result := O;
                NAt := NAt + 1;
            End;
        End;
        O := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

{ exactly one free Txt on Lay, and it sits at (X, Y) / Rot }
Function OneTextAt(Lay : TLayer; Txt : String; X, Y, Rot, Tol : Double; Var Why : String) : IPCB_Text;
Var
    na, nall : Integer;
Begin
    Why := '';
    Result := FreeText(Lay, Txt, X, Y, Rot, Tol, na, nall);
    If (na <> 1) Or (nall <> 1) Then
    Begin
        Why := 'free text "' + Txt + '": ' + IntToStr(nall) + ' on the layer, ' + IntToStr(na) + ' at ' + FmtXY(X, Y) +
               ' rot ' + FormatFloat('0.#', Rot) + ' (each must be 1)';
        Result := Nil;
    End;
End;

Function BoxStr(T : IPCB_Text) : String;
Var
    R : TCoordRect;
Begin
    R := T.BoundingRectangle;
    Result := 'x ' + FormatFloat('0.000', MX(R.Left)) + '..' + FormatFloat('0.000', MX(R.Right)) + ' y ' +
              FormatFloat('0.000', MY(R.Bottom)) + '..' + FormatFloat('0.000', MY(R.Top));
End;

Procedure TitleRev4;
Var
    Why : String;
    TT, TR, TX, TC : IPCB_Text;
    R, R0 : TCoordRect;
    na, nall : Integer;
    dL, dB, dR, dT : Double;
Begin
    Brd := GuardBoard('TitleRev4');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    NPadOk := 0;
    Info := '';
    dL := 0;
    dB := 0;
    dR := 0;
    dT := 0;
    If Not CompOk('J1', '2X06', False, 90.0, 65.1300, 12.7000, 0.002, Why) Then Fail('before (run FabB4_J1Place first): ' + Why);
    TT := OneTextAt(eTopOverlay, 'ZULU A7 2.2', 37.7000, 3.7700, 0, 0.01, Why);
    If TT = Nil Then Fail('before: ' + Why)
    Else
    Begin
        If (Abs(CoordToMMs(TT.Size) - 1.3000) > 0.005) Or (Abs(CoordToMMs(TT.Width) - 0.1800) > 0.005) Then Fail('before: title is not 1.3 / 0.18 mm');
        If TT.UseTTFonts Then Fail('before: the title uses a TrueType font (the plan is the stroke font)');
        If TT.MirrorFlag Then Fail('before: the Top title is mirrored');
        R0 := TT.BoundingRectangle;
        dL := MX(R0.Left) - 37.6100;
        dB := MY(R0.Bottom) - 3.6800;
        dR := MX(R0.Right) - 51.6567;
        dT := MY(R0.Top) - 5.1600;
        Info := Info + 'title before: ' + BoxStr(TT) + ' (model x 37.6100..51.6567 y 3.6800..5.1600; offsets L ' + FormatFloat('0.000', dL) + ' B ' + FormatFloat('0.000', dB) + ' R ' + FormatFloat('0.000', dR) + ' T ' + FormatFloat('0.000', dT) + ')' + #13#10;
        If (Abs(dL) > 0.15) Or (Abs(dR) > 0.40) Or (dB < -0.125) Or (dB > 0.15) Or (dT > 0.130) Or (dT < -0.15) Then
            Fail('before: the title box ' + BoxStr(TT) + ' is outside the envelope of the model box x 37.6100..51.6567 y 3.6800..5.1600 (Left 0.15, Right 0.40, Bottom -0.125..+0.15, Top -0.15..+0.130)');
        { the same readback offset on the new REV 2.7 (smaller text, so as-is is conservative) must stay inside its legality limits }
        If (dT > 0.135) Or (dB < -0.135) Then
            Fail('before: the title readback offsets T ' + FormatFloat('0.000', dT) + ' / B ' + FormatFloat('0.000', dB) + ' exceed the REV 2.7 tolerance (Top <= +0.135: R134-2 opening to the north; Bottom >= -0.135: C123-2 opening to the south); a REV 2.7 box offset the same way would break Silk To Solder Mask 0.254');
    End;
    TX := FreeText(eTopOverlay, 'ZULU A7', 0, 0, 0, 0, na, nall);
    If nall <> 0 Then Fail('before: a free Top text ZULU A7 already exists');
    TX := FreeText(eBottomOverlay, 'REV 2.7', 0, 0, 0, 0, na, nall);
    If nall <> 0 Then Fail('before: a free Bottom text REV 2.7 already exists');
    TX := FreeText(eTopOverlay, 'REV 2.7', 0, 0, 0, 0, na, nall);
    If nall <> 0 Then Fail('before: a free Top text REV 2.7 already exists');
    { the neighbours that bound the margins }
    If OneTextAt(eTopOverlay, 'C19', 38.3032, 2.4110, 0, 0.002, Why) = Nil Then Fail('before: ' + Why);
    If OneTextAt(eTopOverlay, 'U1', 45.8670, 5.6300, 0, 0.002, Why) = Nil Then Fail('before: ' + Why);
    PrePad('R134', '2', 'D15', 47.1000, 16.8000);
    PrePad('C123', '2', 'GNDADC', 46.8500, 14.4500);
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing (TitleRev4): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad + #13#10 + Info);
        Exit;
    End;

    { the new text is complete before the board is touched (MirrorFlag first: if that name were rejected, nothing changed) }
    TR := PCBServer.PCBObjectFactory(eTextObject, eNoDimension, eCreate_Default);
    TR.MirrorFlag := True;
    TR.Layer := eBottomOverlay;
    TR.Text := 'REV 2.7';
    TR.UseTTFonts := False;
    TR.Size := MMsToCoord(1.0000);
    TR.Width := MMsToCoord(0.1500);
    TR.Rotation := 0;
    TR.XLocation := Brd.XOrigin + MMsToCoord(49.0000);
    TR.YLocation := Brd.YOrigin + MMsToCoord(15.1250);

    PCBServer.PreProcess;
    Try
        Brd.AddPCBObject(TR);
        PCBServer.SendMessageToRobots(Brd.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, TR.I_ObjectAddress);
        TT.BeginModify;
        TT.Text := 'ZULU A7';
        TT.MoveToXY(Brd.XOrigin + MMsToCoord(40.3000), Brd.YOrigin + MMsToCoord(3.7700));
        TT.EndModify;
        TT.GraphicallyInvalidate;
    Finally
        PCBServer.PostProcess;
    End;
    Brd.ViewManager_FullUpdate;

    { ---- after: re-read, relative to the measured before box, then the legality limits ---- }
    TC := OneTextAt(eTopOverlay, 'ZULU A7', 40.3000, 3.7700, 0, 0.002, Why);
    If TC = Nil Then Fail('after: ' + Why)
    Else
    Begin
        If (Abs(CoordToMMs(TC.Size) - 1.3000) > 0.005) Or (Abs(CoordToMMs(TC.Width) - 0.1800) > 0.005) Then Fail('after: title is not 1.3 / 0.18 mm');
        R := TC.BoundingRectangle;
        If (Abs(MX(R.Left) - (40.2100 + dL)) > 0.02) Or (Abs(MY(R.Bottom) - (3.6800 + dB)) > 0.02) Or (Abs(MY(R.Top) - (5.1600 + dT)) > 0.02) Or
           (Abs(MX(R.Right) - (49.2750 + dR)) > 0.15) Then
            Fail('after: title box ' + BoxStr(TC) + ' does not keep the offsets of the old box (model x 40.2100..49.0567 y 3.6800..5.1600 plus L ' + FormatFloat('0.000', dL) + ' B ' + FormatFloat('0.000', dB) + ' R ' + FormatFloat('0.000', dR) + ' (+0.2183 last-glyph ink correction) T ' + FormatFloat('0.000', dT) + ')');
        If (MX(R.Left) < 39.8100) Or (MY(R.Bottom) < 3.5550) Or (MX(R.Right) > 49.4567) Or (MY(R.Top) > 5.2900) Then
            Fail('after: title box ' + BoxStr(TC) + ' is outside the legality limits x >= 39.8100, y >= 3.5550, x <= 49.4567, y <= 5.2900');
        Info := Info + 'title after: ' + BoxStr(TC) + ' (model x 40.2100..49.0567 y 3.6800..5.1600)' + #13#10;
    End;
    TX := FreeText(eTopOverlay, 'ZULU A7 2.2', 0, 0, 0, 0, na, nall);
    If nall <> 0 Then Fail('after: the old title text is still there');
    TC := OneTextAt(eBottomOverlay, 'REV 2.7', 49.0000, 15.1250, 0, 0.002, Why);
    If TC = Nil Then Fail('after: ' + Why)
    Else
    Begin
        If Not TC.MirrorFlag Then Fail('after: REV 2.7 is not mirrored');
        If (Abs(CoordToMMs(TC.Size) - 1.0000) > 0.005) Or (Abs(CoordToMMs(TC.Width) - 0.1500) > 0.005) Then Fail('after: REV 2.7 is not 1 / 0.15 mm');
        R := TC.BoundingRectangle;
        If (MX(R.Left) < 41.8583) Or (MX(R.Left) > 42.6583) Or (MY(R.Bottom) < 14.9150) Or (MX(R.Right) < 48.9250) Or (MX(R.Right) > 49.2250) Or (MY(R.Top) > 16.3350) Then
            Fail('after: REV 2.7 box is ' + BoxStr(TC) + '; the plan has the ink at x 42.2583..49.0750 y 15.0500..16.2000 (mirrored text runs -x from the anchor); limits Left 41.8583..42.6583, Bottom >= 14.9150, Right 48.9250..49.2250, Top <= 16.3350 (R134-2 opening to the north). Check it on screen before saving.');
        Info := Info + 'REV 2.7 (Bottom, mirrored): ' + BoxStr(TC) + ' (model x 42.2583..49.0750 y 15.0500..16.2000)' + #13#10;
    End;
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE (TitleRev4): ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad + #13#10 + Info)
    Else
        ShowMessage('TitleRev4 OK.' + #13#10 + Info + 'Next: Tools > Polygon Pours > Repour All, FabB4_J1Conn > RebuildConnRev4J1, FabB4_J1Check > CheckRev4J1, then save.');
End;

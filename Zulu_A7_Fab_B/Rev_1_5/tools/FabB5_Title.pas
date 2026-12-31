{ FabB5_Title.pas -- GENERATED 2026-12-15 by tools/route/rev5/apply/emit_rev5.py; do not edit by hand.
  Fab B Rev 5 silk revision: the one free Bottom Overlay text 'REV 2.7' at (49.0000, 15.1250), mirrored, 1.00 / 0.15, becomes
  'REV 2.8'.  Only the string changes.  'ZULU A7' on the Top stays.
  The stroke-font '8' and '7' have the same box (2/3 of the height wide, full height; measured on the Rev 4 Gerbers: 'C8' on GTO,
  'REV 2.7' on GBO), so the box must stay within 0.03 mm of the old one, which Altium read as x 42.352..49.150 y 14.975..16.275.
  TitleRev4's limits (R134-2's mask opening to the north, C123-2's to the south, 0.254 rule) are checked before and after.
  Refuses unless the text is there once, as Rev 4 left it, no 'REV 2.8' exists and the two pads are in place; a post-check miss is DO
  NOT SAVE.  Procedure TitleRev5. }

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
    Result := S + 'Zulu_A7_Fab_B' + S + 'Rev_1_4' + S + 'Imported zulu_a7.PrjPcb' + S + 'zulu_a7_fab_b.PcbDoc';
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
        ShowMessage('Refusing (' + Who + '): the current board is ' + Result.FileName + ', not the Rev 5 board; nothing changed.');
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

Procedure TitleRev5;
Var
    Why : String;
    TT, TC, TX : IPCB_Text;
    R, R0 : TCoordRect;
    na, nall : Integer;
Begin
    Brd := GuardBoard('TitleRev5');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    NPadOk := 0;
    Info := '';
    TT := OneTextAt(eBottomOverlay, 'REV 2.7', 49.0000, 15.1250, 0, 0.002, Why);
    If TT = Nil Then Fail('before: ' + Why)
    Else
    Begin
        If Not TT.MirrorFlag Then Fail('before: REV 2.7 is not mirrored');
        If TT.UseTTFonts Then Fail('before: REV 2.7 uses a TrueType font');
        If (Abs(CoordToMMs(TT.Size) - 1.0000) > 0.005) Or (Abs(CoordToMMs(TT.Width) - 0.1500) > 0.005) Then Fail('before: REV 2.7 is not 1.00 / 0.15 mm');
        R := TT.BoundingRectangle;
        If (MX(R.Left) < 41.8583) Or (MX(R.Left) > 42.6583) Or (MY(R.Bottom) < 14.9150) Or (MX(R.Right) < 48.9250) Or (MX(R.Right) > 49.2250) Or (MY(R.Top) > 16.3350) Then
            Fail('before: REV 2.7 box ' + BoxStr(TT) + ' is outside the limits Left 41.8583..42.6583, Bottom >= 14.9150 (C123-2 opening), Right 48.9250..49.2250, Top <= 16.3350 (R134-2 opening)');
        Info := Info + 'before REV 2.7: ' + BoxStr(TT) + #13#10;
        R0 := TT.BoundingRectangle;
    End;
    TX := OneTextAt(eTopOverlay, 'ZULU A7', 40.3000, 3.7700, 0, 0.002, Why);
    If TX = Nil Then Fail('before: ' + Why);
    TX := FreeText(eTopOverlay, 'REV 2.8', 0, 0, 0, 0, na, nall);
    If nall <> 0 Then Fail('before: a free Top text REV 2.8 is on the board');
    TX := FreeText(eBottomOverlay, 'REV 2.8', 0, 0, 0, 0, na, nall);
    If nall <> 0 Then Fail('before: a free Bottom text REV 2.8 is on the board');
    PrePad('R134', '2', 'D15', 47.1000, 16.8000);
    PrePad('C123', '2', 'GNDADC', 46.8500, 14.4500);
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing (TitleRev5): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad + #13#10 + Info);
        Exit;
    End;

    PCBServer.PreProcess;
    Try
        TT.BeginModify;
        TT.Text := 'REV 2.8';
        TT.EndModify;
        TT.GraphicallyInvalidate;
    Finally
        PCBServer.PostProcess;
    End;
    Brd.ViewManager_FullUpdate;

    { ---- after ---- }
    TC := OneTextAt(eBottomOverlay, 'REV 2.8', 49.0000, 15.1250, 0, 0.002, Why);
    If TC = Nil Then Fail('after: ' + Why)
    Else
    Begin
        If Not TC.MirrorFlag Then Fail('after: REV 2.8 is not mirrored');
        If TC.UseTTFonts Then Fail('after: REV 2.8 uses a TrueType font');
        If (Abs(CoordToMMs(TC.Size) - 1.0000) > 0.005) Or (Abs(CoordToMMs(TC.Width) - 0.1500) > 0.005) Then Fail('after: REV 2.8 is not 1.00 / 0.15 mm');
        R := TC.BoundingRectangle;
        If (MX(R.Left) < 41.8583) Or (MX(R.Left) > 42.6583) Or (MY(R.Bottom) < 14.9150) Or (MX(R.Right) < 48.9250) Or (MX(R.Right) > 49.2250) Or (MY(R.Top) > 16.3350) Then
            Fail('after: REV 2.8 box ' + BoxStr(TC) + ' is outside the limits Left 41.8583..42.6583, Bottom >= 14.9150 (C123-2 opening), Right 48.9250..49.2250, Top <= 16.3350 (R134-2 opening)');
        Info := Info + 'after REV 2.8: ' + BoxStr(TC) + #13#10;
        If (Abs(MX(R.Left) - MX(R0.Left)) > 0.03) Or (Abs(MX(R.Right) - MX(R0.Right)) > 0.03) Or (Abs(MY(R.Bottom) - MY(R0.Bottom)) > 0.03) Or (Abs(MY(R.Top) - MY(R0.Top)) > 0.03) Then
            Fail('after: the REV 2.8 box ' + BoxStr(TC) + ' differs from the old box by more than 0.03 mm');
    End;
    TX := FreeText(eTopOverlay, 'REV 2.7', 0, 0, 0, 0, na, nall);
    If nall <> 0 Then Fail('after: a free Top text REV 2.7 is on the board');
    TX := FreeText(eBottomOverlay, 'REV 2.7', 0, 0, 0, 0, na, nall);
    If nall <> 0 Then Fail('after: a free Bottom text REV 2.7 is on the board');
    TX := OneTextAt(eTopOverlay, 'ZULU A7', 40.3000, 3.7700, 0, 0.002, Why);
    If TX = Nil Then Fail('after: ' + Why);
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE (TitleRev5): ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad + #13#10 + Info)
    Else
        ShowMessage('TitleRev5 OK.' + #13#10 + Info + 'Next: Tools > Polygon Pours > Repour All, FabB5_Conn > RebuildConnRev5, FabB5_Check > CheckRev5D, save.');
End;

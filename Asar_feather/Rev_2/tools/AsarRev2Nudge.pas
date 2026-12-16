{ AsarRev2Nudge.pas -- 2026-12-11, tape-out fixes on Rev 2. The first DRC after TapeoutFix (AsarTapeoutFix.pas) found
  one silk-to-silk hit: the REV2 text box (Altium measures the text BOX, x 5.300..8.532, y 12.000..13.100) sits
  0.221 mm above U2's pin-1 arc at (8.525, 11.675), rule 0.254. Moves the Top Overlay text "REV2" from anchor
  (5.450, 12.150) to (5.450, 12.250): box bottom 12.100, 0.321 mm clear of the arc; box top 13.200, 0.73 mm below the
  "X1" label. Refuses, changing nothing, unless the board guard holds and exactly one Top Overlay "REV2" sits at
  (5.450, 12.150) within 0.002 mm. Then DRC again. }

Function NGTarget : String;
Var
    S : String;
Begin
    S := Chr(92);
    Result := S + 'Asar_feather' + S + 'Rev_2' + S + 'Asar_feather.PrjPcb' + S + 'asar_feather.PcbDoc';
End;

Procedure NudgeRev2;
Var
    Doc : IDocument;
    B : IPCB_Board;
    It : IPCB_BoardIterator;
    T, Hit : IPCB_Text;
    n : Integer;
    x, y : Double;
    R : TCoordRect;
Begin
    Doc := GetWorkspace.DM_FocusedDocument;
    If (Doc = Nil) Or (Pos(NGTarget, Doc.DM_FullPath) = 0) Then
    Begin
        ShowMessage('Refusing: focus' + NGTarget + ' first; nothing changed.');
        Exit;
    End;
    B := PCBServer.GetCurrentPCBBoard;
    If B = Nil Then Begin ShowMessage('Refusing: no PCB board is current; nothing changed.'); Exit; End;
    If Pos(NGTarget, B.FileName) = 0 Then
    Begin
        ShowMessage('Refusing: the current board is ' + B.FileName + '; nothing changed.');
        Exit;
    End;
    n := 0;
    Hit := Nil;
    It := B.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTextObject));
    It.AddFilter_LayerSet(MkSet(eTopOverlay));
    It.AddFilter_Method(eProcessAll);
    T := It.FirstPCBObject;
    While T <> Nil Do
    Begin
        If T.Text = 'REV2' Then Begin n := n + 1; Hit := T; End;
        T := It.NextPCBObject;
    End;
    B.BoardIterator_Destroy(It);
    If n <> 1 Then Begin ShowMessage('Refusing: found ' + IntToStr(n) + ' REV2 texts; nothing changed.'); Exit; End;
    x := CoordToMMs(Hit.XLocation - B.XOrigin);
    y := CoordToMMs(Hit.YLocation - B.YOrigin);
    If (Abs(x - 5.450) > 0.002) Or (Abs(y - 12.150) > 0.002) Then
    Begin
        ShowMessage('Refusing: REV2 is at ' + FormatFloat('0.000', x) + ', ' + FormatFloat('0.000', y) + '; expected 5.450, 12.150; nothing changed.');
        Exit;
    End;
    PCBServer.PreProcess;
    Hit.BeginModify;
    Hit.YLocation := B.YOrigin + MMsToCoord(12.250);
    Hit.EndModify;
    PCBServer.PostProcess;
    B.ViewManager_FullUpdate;
    R := Hit.BoundingRectangle;
    ShowMessage('NudgeRev2 OK: REV2 anchor ' + FormatFloat('0.000', CoordToMMs(Hit.XLocation - B.XOrigin)) + ', ' +
        FormatFloat('0.000', CoordToMMs(Hit.YLocation - B.YOrigin)) + '; box x ' + FormatFloat('0.000', CoordToMMs(R.Left - B.XOrigin)) + '..' +
        FormatFloat('0.000', CoordToMMs(R.Right - B.XOrigin)) + ', y ' + FormatFloat('0.000', CoordToMMs(R.Bottom - B.YOrigin)) + '..' +
        FormatFloat('0.000', CoordToMMs(R.Top - B.YOrigin)) + '. Next: DRC.');
End;

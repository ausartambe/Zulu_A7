{ FabB7_Rev30.pas -- the free Bottom Overlay text REV 2.9 becomes REV 3.0. String only: place, size, stroke, font and mirror stay.
  Refuses without a change unless exactly one free REV 2.9 is on the Bottom Overlay and no REV 3.0 is on the board. }

Var
    Brd : IPCB_Board;
    Hit : IPCB_Text;

Function CountText(S : String) : Integer;
Var
    It : IPCB_BoardIterator;
    T  : IPCB_Text;
Begin
    Result := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTextObject));
    It.AddFilter_LayerSet(MkSet(eTopOverlay, eBottomOverlay));
    It.AddFilter_Method(eProcessAll);
    T := It.FirstPCBObject;
    While T <> Nil Do
    Begin
        If T.Text = S Then
        Begin
            Result := Result + 1;
            Hit := T;
        End;
        T := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

Function Where(T : IPCB_Text) : String;
Begin
    Result := FormatFloat('0.0000', CoordToMMs(T.XLocation - Brd.XOrigin)) + ' / ' + FormatFloat('0.0000', CoordToMMs(T.YLocation - Brd.YOrigin)) +
              ' size ' + FormatFloat('0.000', CoordToMMs(T.Size)) + ' stroke ' + FormatFloat('0.000', CoordToMMs(T.Width));
End;

Procedure Rev30;
Var
    Doc : IDocument;
    A, B, OldAt : String;
    N, M : Integer;
Begin
    Doc := GetWorkspace.DM_FocusedDocument;
    If Doc = Nil Then Exit;
    If Pos('\Zulu_A7_Fab_B\Rev_7\Imported zulu_a7.PrjPcb\zulu_a7_fab_b.PcbDoc', Doc.DM_FullPath) = 0 Then
    Begin
        ShowMessage('Refusing: focus the Rev_7 zulu_a7_fab_b.PcbDoc first.');
        Exit;
    End;
    Brd := PCBServer.GetCurrentPCBBoard;
    M := CountText('REV 3.0');
    N := CountText('REV 2.9');
    If (N <> 1) Or (M <> 0) Then
    Begin
        ShowMessage('Refusing: ' + IntToStr(N) + ' text(s) REV 2.9 and ' + IntToStr(M) + ' text(s) REV 3.0; NOTHING was changed.');
        Exit;
    End;
    If (Hit.Layer <> eBottomOverlay) Or (Not Hit.MirrorFlag) Then
    Begin
        ShowMessage('Refusing: REV 2.9 is not a mirrored Bottom Overlay text; NOTHING was changed.');
        Exit;
    End;
    OldAt := Where(Hit);
    PCBServer.PreProcess;
    Hit.BeginModify;
    Hit.Text := 'REV 3.0';
    Hit.EndModify;
    Hit.GraphicallyInvalidate;
    PCBServer.PostProcess;
    Brd.ViewManager_FullUpdate;
    N := CountText('REV 2.9');
    M := CountText('REV 3.0');
    If (N = 0) And (M = 1) And (Where(Hit) = OldAt) And (Hit.Layer = eBottomOverlay) And Hit.MirrorFlag Then
        ShowMessage('Rev30 OK: Bottom label is REV 3.0 at ' + OldAt + ', mirrored.')
    Else
        ShowMessage('DO NOT SAVE (Rev30): REV 2.9 x ' + IntToStr(N) + ', REV 3.0 x ' + IntToStr(M) + ', was ' + OldAt + ', is ' + Where(Hit));
End;

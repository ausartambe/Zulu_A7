{ AsarR4_Rev.pas -- written 2026-12-23 for Asar Rev 4 (re-route): the free Top Overlay text 'REV3' at (5.450, 12.250) becomes 'REV4'
  (only the string changes; same place, size and font). Path guard and helpers from AsarR4_Conn.pas. Procedure RevLabel4. }

Var
    Brd : IPCB_Board;

{ the tail of the only path this script accepts; Chr(92) is the path separator }
Function TargetPath : String;
Var
    S : String;
Begin
    S := Chr(92);
    Result := S + 'Asar_feather' + S + 'Rev_4' + S + 'Asar_feather.PrjPcb' + S + 'asar_feather.PcbDoc';
End;

Function EndsWithTarget(P : String) : Boolean;
Var
    tail, full : String;
Begin
    tail := UpperCase(TargetPath);
    full := UpperCase(P);
    Result := (Length(full) >= Length(tail)) And (Copy(full, Length(full) - Length(tail) + 1, Length(tail)) = tail);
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
        ShowMessage('Refusing (' + Who + '): the current board is ' + Result.FileName + ', not ' + TargetPath + '; nothing changed.');
        Result := Nil;
        Exit;
    End;
End;

{ the free Top Overlay text REV3 at (5.450, 12.250), rotation 0, written by AsarX3Place_MX1 on Rev 3 }
Function FreeText(Txt : String; X, Y : Double; Var NAt, NAll : Integer) : IPCB_Text;
Var
    It : IPCB_BoardIterator;
    O  : IPCB_Text;
Begin
    Result := Nil;
    NAt := 0;
    NAll := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTextObject));
    It.AddFilter_LayerSet(MkSet(eTopOverlay));
    It.AddFilter_Method(eProcessAll);
    O := It.FirstPCBObject;
    While O <> Nil Do
    Begin
        If (Not O.InComponent) And (O.Text = Txt) Then
        Begin
            NAll := NAll + 1;
            If (Abs(CoordToMMs(O.XLocation - Brd.XOrigin) - X) <= 0.002) And (Abs(CoordToMMs(O.YLocation - Brd.YOrigin) - Y) <= 0.002) Then
            Begin
                Result := O;
                NAt := NAt + 1;
            End;
        End;
        O := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

Procedure RevLabel4;
Var
    TT : IPCB_Text;
    na, nall, nb, nball : Integer;
Begin
    Brd := GuardBoard('RevLabel4');
    If Brd = Nil Then Exit;
    TT := FreeText('REV4', 5.4500, 12.2500, nb, nball);
    If nball <> 0 Then
    Begin
        ShowMessage('Refusing (RevLabel4): a free text REV4 is already on the Top Overlay; nothing changed.');
        Exit;
    End;
    TT := FreeText('REV3', 5.4500, 12.2500, na, nall);
    If (na <> 1) Or (nall <> 1) Then
    Begin
        ShowMessage('Refusing (RevLabel4): found ' + IntToStr(na) + ' REV3 text(s) at (5.450, 12.250) and ' + IntToStr(nall) + ' on the Top Overlay (expected 1 and 1); nothing changed.');
        Exit;
    End;
    PCBServer.PreProcess;
    Try
        TT.BeginModify;
        TT.Text := 'REV4';
        TT.EndModify;
        TT.GraphicallyInvalidate;
    Finally
        PCBServer.PostProcess;
    End;
    Brd.ViewManager_FullUpdate;
    TT := FreeText('REV4', 5.4500, 12.2500, nb, nball);
    If (nb = 1) And (nball = 1) Then ShowMessage('RevLabel4 OK: the Top Overlay text at (5.450, 12.250) now reads REV4.')
    Else ShowMessage('DO NOT SAVE (RevLabel4): REV4 found ' + IntToStr(nb) + ' / ' + IntToStr(nball) + ' times.');
End;

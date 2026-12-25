{ AsarRebuildConn_MX1.pas -- GENERATED 2026-12-16 by tools/route/x3_molex/altium/emit_conn.py; do not edit by hand.
  AsarSeriesRConn.pas for Rev_3: marks every net connectively invalid, has Altium re-analyse them all and lists the
  connection objects that remain. Run RebuildConnMX1 after Repour All, then DRC, then save. It changes no copper,
  part or class, so a second run is harmless. Expect 0 connections. }

Var
    Brd : IPCB_Board;

{ the tail of the only path this script accepts; Chr(92) is the path separator }
Function TargetPath : String;
Var
    S : String;
Begin
    S := Chr(92);
    Result := S + 'Asar_feather' + S + 'Rev_3' + S + 'Asar_feather.PrjPcb' + S + 'asar_feather.PcbDoc';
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

Procedure RebuildConnMX1;
Var
    It    : IPCB_BoardIterator;
    N     : IPCB_Net;
    C     : IPCB_Connection;
    Nets, Conns : Integer;
    S, Msg, Verdict : String;
Begin
    Brd := GuardBoard('RebuildConnMX1');
    If Brd = Nil Then Exit;
    Nets := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eNetObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    N := It.FirstPCBObject;
    While N <> Nil Do
    Begin
        N.ConnectivelyInValidate;
        Nets := Nets + 1;
        N := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    Brd.ConnectivelyValidateNets;
    Brd.ViewManager_FullUpdate;
    Conns := 0;
    Msg := '';
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eConnectionObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    C := It.FirstPCBObject;
    While C <> Nil Do
    Begin
        Conns := Conns + 1;
        If C.Net <> Nil Then S := C.Net.Name Else S := '(no net)';
        If Conns <= 25 Then
            Msg := Msg + S + '  ' + FormatFloat('0.000', CoordToMMs(C.X1 - Brd.XOrigin)) + ', ' + FormatFloat('0.000', CoordToMMs(C.Y1 - Brd.YOrigin)) + '  to  ' +
                   FormatFloat('0.000', CoordToMMs(C.X2 - Brd.XOrigin)) + ', ' + FormatFloat('0.000', CoordToMMs(C.Y2 - Brd.YOrigin)) + #13#10;
        C := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    Verdict := 'SAVE only after a clean DRC';
    If Conns <> 0 Then Verdict := 'DO NOT SAVE: the board is not fully connected';
    ShowMessage('RebuildConnMX1: ' + IntToStr(Nets) + ' nets re-analysed, ' + IntToStr(Conns) + ' connection(s) remain (expected 0). ' + Verdict + '.' + #13#10 + Msg);
End;

{ AsarSeriesRConn.pas -- 2026-11-30. Rev_2 copy of AsarRebuildConn.pas (2026-11-21) for the series-R apply
  (tools/route/series_r/r3_final, order: ... Repour All -> this -> save); the stock script's guard requires Rev_1 and
  refuses on this board. Changes from the original: the path guard (Rev_2), this header, and the log write is wrapped in
  Try/Except (Rev_2 has no 'Project Logs for asar_feather' folder until Altium makes one; the counts are in the message
  either way). It marks every net connectively invalid (IPCB_Net.ConnectivelyInValidate) and has Altium re-analyse them
  all (IPCB_Board.ConnectivelyValidateNets), so Connections6 saves empty on a fully routed board. It touches no copper,
  no component and no class, so running it twice is harmless (no done-state to refuse on). It then lists the connection
  objects that remain in "Project Logs for asar_feather\rebuild_conn.log".
  Run RebuildConnections with Rev_2\Asar_feather.PrjPcb\asar_feather.PcbDoc focused, then save. }

Procedure RebuildConnections;
Var
    Doc   : IDocument;
    Brd   : IPCB_Board;
    It    : IPCB_BoardIterator;
    N     : IPCB_Net;
    C     : IPCB_Connection;
    Log   : TStringList;
    Nets  : Integer;
    Conns : Integer;
    S     : String;
Begin
    Doc := GetWorkspace.DM_FocusedDocument;
    If (Doc = Nil) Or (Pos('\Asar_feather\Rev_2\Asar_feather.PrjPcb\asar_feather.PcbDoc', Doc.DM_FullPath) = 0) Then
    Begin
        ShowMessage('Refusing: focus Asar_feather\Rev_2\Asar_feather.PrjPcb\asar_feather.PcbDoc first.');
        Exit;
    End;
    Brd := PCBServer.GetCurrentPCBBoard;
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

    Log := TStringList.Create;
    Conns := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eConnectionObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    C := It.FirstPCBObject;
    While C <> Nil Do
    Begin
        Conns := Conns + 1;
        If C.Net <> Nil Then S := C.Net.Name Else S := '(no net)';
        Log.Add(S + ' ' + FloatToStr(CoordToMMs(C.X1 - Brd.XOrigin)) + ' ' + FloatToStr(CoordToMMs(C.Y1 - Brd.YOrigin)) + ' | ' +
                Layer2String(C.Layer1) + ' | ' + FloatToStr(CoordToMMs(C.X2 - Brd.XOrigin)) + ' ' + FloatToStr(CoordToMMs(C.Y2 - Brd.YOrigin)) + ' | ' +
                Layer2String(C.Layer2));
        C := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    Log.Insert(0, 'nets ' + IntToStr(Nets) + ' connections after rebuild ' + IntToStr(Conns));
    S := 'log written';
    Try
        Log.SaveToFile(ExtractFilePath(Doc.DM_FullPath) + 'Project Logs for asar_feather\rebuild_conn.log');
    Except
        S := 'log NOT written (no Project Logs for asar_feather folder)';
    End;
    Log.Free;
    ShowMessage('RebuildConnections: ' + IntToStr(Nets) + ' nets re-analysed, ' + IntToStr(Conns) + ' connection objects remain (expected 0 on the fully routed board); ' + S + '. Now File > Save.');
End;

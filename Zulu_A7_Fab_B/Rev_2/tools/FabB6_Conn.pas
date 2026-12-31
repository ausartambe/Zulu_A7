{ FabB6_Conn.pas -- GENERATED 2026-12-16 by tools/route/x3_molex/altium/emit_all.py; do not edit by hand.
  Fab B Rev 6, step 4, after Repour All.  FabB5N_Conn with the Rev 6 path and log; the same for every plan.
  Rebuilds the connection lines and lists what is still open.  Expect "0 remain"; a survivor is a real open: do not save.
  Log: tools/route/x3_molex/altium/connections_after_rev6.txt.  Procedure ConnRev6. }

Var
    Brd : IPCB_Board;

Function TargetPath : String;
Var
    S : String;
Begin
    S := Chr(92);
    Result := S + 'Zulu_A7_Fab_B' + S + 'Rev_1_5' + S + 'Imported zulu_a7.PrjPcb' + S + 'zulu_a7_fab_b.PcbDoc';
End;

Function EndsWithTarget(P : String) : Boolean;
Var
    Tg, Up : String;
Begin
    Tg := UpperCase(TargetPath);
    Up := UpperCase(P);
    Result := (Length(Up) >= Length(Tg)) And (Copy(Up, Length(Up) - Length(Tg) + 1, Length(Tg)) = Tg);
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
        ShowMessage('Refusing (' + Who + '): the current board is ' + Result.FileName + ', not the Rev 6 board; nothing changed.');
        Result := Nil;
        Exit;
    End;
End;

{ every net is analysed again }
Procedure InvalidateAll;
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

Procedure ConnRev6;
Var
    It    : IPCB_BoardIterator;
    C     : IPCB_Connection;
    Kill  : TInterfaceList;
    Log   : TStringList;
    i     : Integer;
    S, Msg, Verdict : String;
Begin
    Brd := GuardBoard('ConnRev6');
    If Brd = Nil Then Exit;
    InvalidateAll;

    Kill := TInterfaceList.Create;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eConnectionObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    C := It.FirstPCBObject;
    While C <> Nil Do
    Begin
        Kill.Add(C);
        C := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    PCBServer.PreProcess;
    For i := 0 To Kill.Count - 1 Do Brd.RemovePCBObject(Kill.Items[i]);
    PCBServer.PostProcess;
    InvalidateAll;
    Brd.ViewManager_FullUpdate;

    Log := TStringList.Create;
    Msg := '';
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eConnectionObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    C := It.FirstPCBObject;
    While C <> Nil Do
    Begin
        If C.Net <> Nil Then S := C.Net.Name Else S := '(no net)';
        S := S + ' ' + FormatFloat('0.000', CoordToMMs(C.X1 - Brd.XOrigin)) + ' ' + FormatFloat('0.000', CoordToMMs(C.Y1 - Brd.YOrigin)) + ' ' +
             Layer2String(C.Layer1) + ' -> ' + FormatFloat('0.000', CoordToMMs(C.X2 - Brd.XOrigin)) + ' ' +
             FormatFloat('0.000', CoordToMMs(C.Y2 - Brd.YOrigin)) + ' ' + Layer2String(C.Layer2);
        Log.Add(S);
        If Log.Count <= 25 Then Msg := Msg + S + #13#10;
        C := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    Verdict := 'Next: DRC; save only when it is clean.';
    If Log.Count <> 0 Then Verdict := 'DO NOT SAVE: the board is not fully connected.';
    Log.Insert(0, 'removed ' + IntToStr(Kill.Count) + ' after first re-analysis; ' + IntToStr(Log.Count) + ' after second');
    S := Chr(92);
    Log.SaveToFile(Copy(Brd.FileName, 1, Length(Brd.FileName) - Length('Imported zulu_a7.PrjPcb' + S + 'zulu_a7_fab_b.PcbDoc')) + 'tools' + S + 'route' + S + 'x3_molex' + S + 'altium' + S + 'connections_after_rev6.txt');
    ShowMessage('ConnRev6: removed ' + IntToStr(Kill.Count) + ' connection objects; ' + IntToStr(Log.Count - 1) +
        ' remain after re-analysis (expected 0). ' + Verdict + #13#10 + Msg);
    Log.Free;
    Kill.Free;
End;

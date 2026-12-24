{ FabB4_Conn.pas -- GENERATED 2026-12-11 by tools/route/rev4/jtag/final/emit_rev4_scripts.py from Rev_3 tools/FabB3_LD6Conn.pas
  (itself FabB3_Fix1Conn.pas / FabB3_RebuildConn.pas); do not edit by hand.  Same body (invalidate every net and
  re-analyse, remove the remaining connection objects, re-analyse, list survivors = real opens); only the board guard
  (Rev_4), the procedure name (RebuildConnRev4, so Altium's compiled-script cache is not reused) and the log
  (tools/route/rev4/jtag/final/connections_after_rev4.txt) differ.  Run after FabBCopper_Rev4Jtag and Repour All,
  then FabB4_Check, then save.  Expect "... 0 after second" (0 remain); any survivor is a real open: do not save. }





Function TargetPath : String;
Var
    S : String;
Begin
    S := Chr(92);
    Result := S + 'Zulu_A7_Fab_B' + S + 'Rev_4' + S + 'Imported zulu_a7.PrjPcb' + S + 'zulu_a7_fab_b.PcbDoc';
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

Procedure InvalidateAll(Brd : IPCB_Board);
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

Procedure RebuildConnRev4;
Var
    Brd   : IPCB_Board;
    It    : IPCB_BoardIterator;
    C     : IPCB_Connection;
    Kill  : TInterfaceList;
    Log   : TStringList;
    i     : Integer;
    S     : String;
Begin
    Brd := GuardBoard('RebuildConnRev4');
    If Brd = Nil Then Exit;
    InvalidateAll(Brd);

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
    InvalidateAll(Brd);
    Brd.ViewManager_FullUpdate;

    Log := TStringList.Create;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eConnectionObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    C := It.FirstPCBObject;
    While C <> Nil Do
    Begin
        If C.Net <> Nil Then S := C.Net.Name Else S := '(no net)';
        Log.Add(S + ' ' + FloatToStr(CoordToMMs(C.X1 - Brd.XOrigin)) + ' ' + FloatToStr(CoordToMMs(C.Y1 - Brd.YOrigin)) + ' ' +
                Layer2String(C.Layer1) + ' -> ' + FloatToStr(CoordToMMs(C.X2 - Brd.XOrigin)) + ' ' +
                FloatToStr(CoordToMMs(C.Y2 - Brd.YOrigin)) + ' ' + Layer2String(C.Layer2));
        C := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    Log.Insert(0, 'removed ' + IntToStr(Kill.Count) + ' after first re-analysis; ' + IntToStr(Log.Count) + ' after second');
    Log.SaveToFile('C:\Users\tambe\Documents\Electronics\Zulu_A7\Zulu_A7_Fab_B\Rev_4\tools\route\rev4\jtag\final\connections_after_rev4.txt');
    ShowMessage('RebuildConn: removed ' + IntToStr(Kill.Count) + ' connection objects; ' + IntToStr(Log.Count - 1) +
        ' remain after re-analysis.');
    Log.Free;
    Kill.Free;
End;

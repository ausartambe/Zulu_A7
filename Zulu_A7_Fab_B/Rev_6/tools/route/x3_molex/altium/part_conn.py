"""part_conn.py -- FabB6_Conn.pas, procedure ConnRev6: FabB5N_Conn.pas (which ran on this board) with the Rev 6 path, the survivors shown in
the box as the Asar script does, and the log path built with Chr(92).  Run through emit_all.py."""
import pascal_r6 as S

NAME, PROC = 'FabB6_Conn', 'ConnRev6'
LOG = ('tools', 'route', 'x3_molex', 'altium', 'connections_after_rev6.txt')

INVALIDATE = """{ every net is analysed again }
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
"""

MAIN = """Procedure ConnRev6;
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
    Log.SaveToFile(Copy(Brd.FileName, 1, Length(Brd.FileName) - Length('Imported zulu_a7.PrjPcb' + S + 'zulu_a7_fab_b.PcbDoc')) + @LOG@);
    ShowMessage('ConnRev6: removed ' + IntToStr(Kill.Count) + ' connection objects; ' + IntToStr(Log.Count - 1) +
        ' remain after re-analysis (expected 0). ' + Verdict + #13#10 + Msg);
    Log.Free;
    Kill.Free;
End;
"""


def emit(pl=None):
    head = ['Fab B Rev 6, step 4, after Repour All.  FabB5N_Conn with the Rev 6 path and log; the same for every plan.',
            'Rebuilds the connection lines and lists what is still open.  Expect "0 remain"; a survivor is a real open: do not save.',
            'Log: %s.' % '/'.join(LOG)]
    main = MAIN.replace('@LOG@', ' + S + '.join("'%s'" % x for x in LOG))
    return S.script(NAME, PROC, head, 'Var\n    Brd : IPCB_Board;\n', S.GUARD + [('InvalidateAll', INVALIDATE)], main)

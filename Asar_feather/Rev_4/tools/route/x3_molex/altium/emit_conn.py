"""Emit AsarRebuildConn_MX1.pas: AsarSeriesRConn.pas (RebuildConnections, ran on Rev_2) with the Rev_3 path guard.

    python -B emit_conn.py PLANDIR OUTDIR          (PLANDIR is not used; the text is the same for every plan)

The Rev_2 script refuses on Rev_3, and Rev_3/tools holds no .pas file. It only marks every net connectively invalid, lets
Altium analyse them again and lists the connection objects that remain. It touches no copper, part or class.
"""
import sys

import common_mx as C


def emit(pl, outdir):
    p = C.PROC['conn']
    L = ['{ %s -- GENERATED %s by tools/route/x3_molex/altium/emit_conn.py; do not edit by hand.' % (C.NAMES['conn'], C.DATE),
         '  AsarSeriesRConn.pas for Rev_3: marks every net connectively invalid, has Altium re-analyse them all and lists the',
         '  connection objects that remain. Run %s after Repour All, then DRC, then save. It changes no copper,' % p,
         '  part or class, so a second run is harmless. Expect 0 connections. }',
         '',
         'Var',
         '    Brd : IPCB_Board;',
         '']
    L += C.target_fn('asar_feather.PcbDoc') + C.GUARD_FN
    L += ['Procedure %s;' % p,
          'Var',
          '    It    : IPCB_BoardIterator;',
          '    N     : IPCB_Net;',
          '    C     : IPCB_Connection;',
          '    Nets, Conns : Integer;',
          '    S, Msg, Verdict : String;',
          'Begin',
          "    Brd := GuardBoard('%s');" % p,
          '    If Brd = Nil Then Exit;',
          '    Nets := 0;',
          '    It := Brd.BoardIterator_Create;',
          '    It.AddFilter_ObjectSet(MkSet(eNetObject));',
          '    It.AddFilter_LayerSet(AllLayers);',
          '    It.AddFilter_Method(eProcessAll);',
          '    N := It.FirstPCBObject;',
          '    While N <> Nil Do',
          '    Begin',
          '        N.ConnectivelyInValidate;',
          '        Nets := Nets + 1;',
          '        N := It.NextPCBObject;',
          '    End;',
          '    Brd.BoardIterator_Destroy(It);',
          '    Brd.ConnectivelyValidateNets;',
          '    Brd.ViewManager_FullUpdate;',
          '    Conns := 0;',
          "    Msg := '';",
          '    It := Brd.BoardIterator_Create;',
          '    It.AddFilter_ObjectSet(MkSet(eConnectionObject));',
          '    It.AddFilter_LayerSet(AllLayers);',
          '    It.AddFilter_Method(eProcessAll);',
          '    C := It.FirstPCBObject;',
          '    While C <> Nil Do',
          '    Begin',
          '        Conns := Conns + 1;',
          "        If C.Net <> Nil Then S := C.Net.Name Else S := '(no net)';",
          '        If Conns <= 25 Then',
          "            Msg := Msg + S + '  ' + FormatFloat('0.000', CoordToMMs(C.X1 - Brd.XOrigin)) + ', ' + FormatFloat('0.000', CoordToMMs(C.Y1 - Brd.YOrigin)) + '  to  ' +",
          "                   FormatFloat('0.000', CoordToMMs(C.X2 - Brd.XOrigin)) + ', ' + FormatFloat('0.000', CoordToMMs(C.Y2 - Brd.YOrigin)) + #13#10;",
          '        C := It.NextPCBObject;',
          '    End;',
          '    Brd.BoardIterator_Destroy(It);',
          "    Verdict := 'SAVE only after a clean DRC';",
          "    If Conns <> 0 Then Verdict := 'DO NOT SAVE: the board is not fully connected';",
          "    ShowMessage('%s: ' + IntToStr(Nets) + ' nets re-analysed, ' + IntToStr(Conns) + ' connection(s) remain (expected 0). ' + Verdict + '.' + #13#10 + Msg);" % p,
          'End;']
    C.write(outdir, 'conn', L)


if __name__ == '__main__':
    emit(None, sys.argv[2])

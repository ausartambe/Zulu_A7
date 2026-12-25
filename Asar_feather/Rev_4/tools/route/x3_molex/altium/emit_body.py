"""Emit AsarX3Body_MX1.pas: the one extruded 3D body of X3 on the board (Mechanical 13, Bottom, standoff 0).

    python -B emit_body.py PLANDIR OUTDIR

AddBody is AsarBodies3D.pas / AsarSeriesRBodies.pas (Bottom projection) and FabB_X3Body.pas, all of which ran: factory
object, 4-point contour, layer, projection, extruded model (standoff 0, height, colour $808080), then added to the part
AND to the board. Box = pattern.BODY (nominal 13.10 x 14.05) at the planned position, the same box tools/body_check.py
gets from body_mech_x3.json, so the release body gate and Altium's Component Clearance judge the same body.
"""
import sys

import common_mx as C
import pattern as P

ADD_FN = ['Procedure AddBody(Cm : IPCB_Component; X0, Y0, X1, Y1, H : Double);',
          'Var',
          '    B  : IPCB_ComponentBody;',
          '    Ct : IPCB_Contour;',
          '    Md : IPCB_Model;',
          'Begin',
          '    B := PCBServer.PCBObjectFactory(eComponentBodyObject, eNoDimension, eCreate_Default);',
          '    Ct := PCBServer.PCBContourFactory;',
          '    Ct.AddPoint(Brd.XOrigin + MMsToCoord(X0), Brd.YOrigin + MMsToCoord(Y0));',
          '    Ct.AddPoint(Brd.XOrigin + MMsToCoord(X1), Brd.YOrigin + MMsToCoord(Y0));',
          '    Ct.AddPoint(Brd.XOrigin + MMsToCoord(X1), Brd.YOrigin + MMsToCoord(Y1));',
          '    Ct.AddPoint(Brd.XOrigin + MMsToCoord(X0), Brd.YOrigin + MMsToCoord(Y1));',
          '    B.SetOutlineContour(Ct);',
          '    B.Layer := eMechanical13;',
          '    B.BodyProjection := eBoardSide_Bottom;',
          '    Md := B.ModelFactory_CreateExtruded(0, MMsToCoord(H), $808080);',
          '    B.SetModel(Md);',
          '    Cm.AddPCBObject(B);',
          '    Brd.AddPCBObject(B);',
          'End;',
          '']


def emit(pl, outdir):
    proc, b = C.PROC['body'], tuple(C.f4(v) for v in pl.B['body'])
    L = ['{ %s -- GENERATED %s by tools/route/x3_molex/altium/emit_body.py from plan %s; do not edit by hand.' % (C.NAMES['body'], C.DATE, pl.name),
         '  Run %s after %s: X3 (%s) gets its 3D body, x %s..%s, y %s..%s,' % (proc, C.PROC['place'], C.PATTERN, b[0], b[2], b[1], b[3]),
         '  extruded %.2f mm from the Bottom, standoff 0, Mechanical 13, colour $808080, as every other part of this board.' % P.HEIGHT_MAX,
         '  The ECO footprint swap leaves X3 without a body. Refuses with NOTHING changed unless Rev_3 asar_feather.PcbDoc is',
         '  focused, X3 is at its final place and owns no body. Re-measures the body afterwards. The body overhangs the board',
         '  edge by 0.20 mm on purpose (card mouth). DO NOT SAVE or a script-error box: close WITHOUT saving and reopen. }',
         '',
         'Var',
         '    Brd : IPCB_Board;',
         '    Report : String;',
         '    NBad : Integer;',
         '']
    L += C.target_fn('asar_feather.PcbDoc') + C.GUARD_FN + C.FAIL_FN + C.ROT_FN + C.FMT_FN + C.COMPAT_FN + C.NBODY_FN + C.BODYOK_FN + ADD_FN
    L += ['Procedure %s;' % proc,
          'Var',
          '    Cm : IPCB_Component;',
          '    n : Integer;',
          'Begin',
          "    Brd := GuardBoard('%s');" % proc,
          '    If Brd = Nil Then Exit;',
          "    Report := '';",
          '    NBad := 0;',
          "    If Not CompAt('X3', %s, %.1f, %s, %s, 0.002) Then" % (C.pstr(C.PATTERN), C.ROT, C.f4(pl.org[0]), C.f4(pl.org[1])),
          '    Begin',
          "        ShowMessage('Refusing (%s): X3 is not the %s at %s rotation %.0f on the Bottom; run %s first. Nothing changed.');" % (
              proc, C.PATTERN, C.txy(pl.org), C.ROT, C.PROC['place']),
          '        Exit;',
          '    End;',
          "    n := NBodies('X3');",
          '    If n <> 0 Then',
          '    Begin',
          "        ShowMessage('Refusing (%s): X3 already owns ' + IntToStr(n) + ' 3D body/bodies; nothing changed.');" % proc,
          '        Exit;',
          '    End;',
          "    Cm := Brd.GetPcbComponentByRefDes('X3');",
          '    PCBServer.PreProcess;',
          '    Try',
          '        AddBody(Cm, %s, %s, %s, %s, %.2f);' % (b + (P.HEIGHT_MAX,)),
          '    Finally',
          '        PCBServer.PostProcess;',
          '    End;',
          '    Brd.ViewManager_FullUpdate;',
          "    BodyOk('X3', %s, %s, %s, %s, 'after');" % b,
          '    If NBad > 0 Then',
          "        ShowMessage('DO NOT SAVE (%s): the body check failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Report)" % proc,
          '    Else',
          "        ShowMessage('SAVE (%s OK): X3 owns one 3D body, (%s, %s)-(%s, %s), %.2f mm high, Mechanical 13, Bottom. Next: %s (%s). Save once, after the keep-out script.');" % (
              (proc,) + b + (P.HEIGHT_MAX, C.PROC['copper'], C.NAMES['copper'])),
          'End;']
    C.write(outdir, 'body', L)


if __name__ == '__main__':
    emit(C.Plan(sys.argv[1]), sys.argv[2])

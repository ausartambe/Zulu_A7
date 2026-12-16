"""Emit AsarX3Place_MX1.pas: X3 to the plan origin, every moved part to its pad targets, silk REV2 -> REV3.

    python -B emit_place.py PLANDIR OUTDIR

Runs after the ECO swapped X3's footprint in place. Method: AsarX3Place_R3.pas (Place turns a part by PAD TARGETS, tries
the other quarter turns only if the planned rotation does not line the two orientation pads up, then translates it so the
first one lands on its target). Differences: X3 only translates (its rotation is 270 already); no via moves here (the
in-pad lasers of moved parts are one removal + one addition in the copper script); a rotation correction is reported, not
failed, because the 0.001 mm pad re-measure decides; X3-B's GND net is set again with Net.AddPCBObject (a pad net that
only the ECO set has been lost on save before); the text edit is FabB5_Title.pas's (BeginModify, Text, EndModify).
"""
import sys

import common_mx as C

REV_TXT = {'old': 'REV2', 'new': 'REV3', 'x': 5.450, 'y': 12.250, 'h': 0.80, 'w': 0.15, 'rot': 0.0}

TEXT_FN = ['{ free (not in a component) Top Overlay texts whose text is Txt: NAll anywhere, NAt at anchor (X, Y), unrotated }',
           'Function FreeText(Txt : String; X, Y : Double; Var NAt, NAll : Integer) : IPCB_Text;',
           'Var',
           '    It : IPCB_BoardIterator;',
           '    O  : IPCB_Text;',
           'Begin',
           '    Result := Nil;',
           '    NAt := 0;',
           '    NAll := 0;',
           '    It := Brd.BoardIterator_Create;',
           '    It.AddFilter_ObjectSet(MkSet(eTextObject));',
           '    It.AddFilter_LayerSet(MkSet(eTopOverlay));',
           '    It.AddFilter_Method(eProcessAll);',
           '    O := It.FirstPCBObject;',
           '    While O <> Nil Do',
           '    Begin',
           '        If (Not O.InComponent) And (O.Text = Txt) Then',
           '        Begin',
           '            NAll := NAll + 1;',
           '            If (Abs(CoordToMMs(O.XLocation - Brd.XOrigin) - X) <= 0.002) And (Abs(CoordToMMs(O.YLocation - Brd.YOrigin) - Y) <= 0.002) And',
           '               (RotOff(O.Rotation, 0) < 0.01) Then',
           '            Begin',
           '                Result := O;',
           '                NAt := NAt + 1;',
           '            End;',
           '        End;',
           '        O := It.NextPCBObject;',
           '    End;',
           '    Brd.BoardIterator_Destroy(It);',
           'End;',
           '',
           'Function BoxStr(T : IPCB_Text) : String;',
           'Var',
           '    R : TCoordRect;',
           'Begin',
           '    R := T.BoundingRectangle;',
           "    Result := FmtXY(CoordToMMs(R.Left - Brd.XOrigin), CoordToMMs(R.Bottom - Brd.YOrigin)) + '-' +",
           '              FmtXY(CoordToMMs(R.Right - Brd.XOrigin), CoordToMMs(R.Top - Brd.YOrigin));',
           'End;',
           '']

# X3-B may come out of the ECO without its net (a pad net set by an ECO has been lost on save before); this script sets it,
# so its FROM check accepts 'no net' on that one pad. The TO check, and every other script, wants GND.
_i = C.PADOK_FN.index('    If pnet <> Net Then')
PADOK_FN = C.PADOK_FN[:_i] + ["    If (What = 'FROM') And (Ref = 'X3') And (PN = 'B') And (pnet = '') Then",
                              '    Begin',
                              "        Info := Info + 'X3-B had no net before this script; it is put on GND here' + #13#10;",
                              '        pnet := Net;',
                              '    End;'] + C.PADOK_FN[_i:]

PRE_FN = ['Function NPadsOf(D : String) : Integer;',
          'Var',
          '    C  : IPCB_Component;',
          '    It : IPCB_GroupIterator;',
          '    P  : IPCB_Pad;',
          'Begin',
          '    Result := -1;',
          '    C := Brd.GetPcbComponentByRefDes(D);',
          '    If C = Nil Then Exit;',
          '    Result := 0;',
          '    It := C.GroupIterator_Create;',
          '    It.AddFilter_ObjectSet(MkSet(ePadObject));',
          '    P := It.FirstPCBObject;',
          '    While P <> Nil Do',
          '    Begin',
          '        Result := Result + 1;',
          '        P := It.NextPCBObject;',
          '    End;',
          '    C.GroupIterator_Destroy(It);',
          'End;',
          '',
          '{ precondition on a part: footprint, side, rotation, pad count; its origin too when ChkOrg }',
          'Procedure PreComp(Ref, Pat : String; NP : Integer; Bot : Boolean; Rot, X, Y : Double; ChkOrg : Boolean);',
          'Var',
          '    C : IPCB_Component;',
          '    cx, cy : Double;',
          'Begin',
          '    C := Brd.GetPcbComponentByRefDes(Ref);',
          '    If C = Nil Then',
          '    Begin',
          "        Fail(Ref + ' is not on the board');",
          '        Exit;',
          '    End;',
          "    If C.Pattern <> Pat Then Fail(Ref + ' footprint is ' + C.Pattern + ', expected ' + Pat);",
          "    If Bot And (C.Layer <> eBottomLayer) Then Fail(Ref + ' is not on the Bottom');",
          "    If (Not Bot) And (C.Layer <> eTopLayer) Then Fail(Ref + ' is not on the Top');",
          "    If NPadsOf(Ref) <> NP Then Fail(Ref + ' has ' + IntToStr(NPadsOf(Ref)) + ' pads, expected ' + IntToStr(NP));",
          '    cx := CoordToMMs(C.X - Brd.XOrigin);',
          '    cy := CoordToMMs(C.Y - Brd.YOrigin);',
          '    If ChkOrg And ((Abs(cx - X) > 0.002) Or (Abs(cy - Y) > 0.002)) Then',
          "        Fail(Ref + ' origin is ' + FmtXY(cx, cy) + ', expected ' + FmtXY(X, Y));",
          '    If RotOff(C.Rotation, Rot) > 0.01 Then',
          "        Fail(Ref + ' rotation is ' + FormatFloat('0.###', C.Rotation) + ', expected ' + FormatFloat('0.###', Rot));",
          'End;',
          '']

PLACE_FN = ['{ turn part D to Rot (trying the other quarter turns only if pads P1-P2 do not line up), then translate it so that',
            '  pad P1 lands on (X1, Y1); the side never changes. A corrected rotation goes into Info. }',
            'Procedure Place(D : String; Rot : Double; P1, P2 : String; X1, Y1, X2, Y2 : Double);',
            'Var',
            '    C : IPCB_Component;',
            '    k : Integer;',
            '    R, BestR, E, BestE : Double;',
            '    ax, ay, bx, by : Double;',
            '    nt : String;',
            '    b : Boolean;',
            'Begin',
            '    C := Brd.GetPcbComponentByRefDes(D);',
            '    If C = Nil Then',
            '    Begin',
            "        Fail(D + ' missing at the move');",
            '        Exit;',
            '    End;',
            '    If RotOff(C.Rotation, Rot) > 0.01 Then',
            '    Begin',
            '        C.BeginModify;',
            '        C.Rotation := Rot;',
            '        C.EndModify;',
            '    End;',
            '    BestR := Rot;',
            '    BestE := 1000;',
            '    If (PadInfo(D, P1, ax, ay, nt, b) = 1) And (PadInfo(D, P2, bx, by, nt, b) = 1) Then',
            '        BestE := Abs((bx - ax) - (X2 - X1)) + Abs((by - ay) - (Y2 - Y1));',
            '    If BestE > 0.005 Then',
            '    Begin',
            '        For k := 1 To 3 Do',
            '        Begin',
            '            R := Rot + 90 * k;',
            '            If R >= 360 Then R := R - 360;',
            '            C.BeginModify;',
            '            C.Rotation := R;',
            '            C.EndModify;',
            '            If (PadInfo(D, P1, ax, ay, nt, b) = 1) And (PadInfo(D, P2, bx, by, nt, b) = 1) Then',
            '            Begin',
            '                E := Abs((bx - ax) - (X2 - X1)) + Abs((by - ay) - (Y2 - Y1));',
            '                If E < BestE Then',
            '                Begin',
            '                    BestE := E;',
            '                    BestR := R;',
            '                End;',
            '            End;',
            '        End;',
            '        C.BeginModify;',
            '        C.Rotation := BestR;',
            '        C.EndModify;',
            "        Info := Info + D + ': plan rotation ' + FormatFloat('0', Rot) + ' corrected to ' + FormatFloat('0', BestR) + ' by its pads' + #13#10;",
            '    End;',
            '    If PadInfo(D, P1, ax, ay, nt, b) <> 1 Then',
            '    Begin',
            "        Fail(D + '-' + P1 + ' not found after the turn');",
            '        Exit;',
            '    End;',
            '    C.BeginModify;',
            '    C.X := C.X + MMsToCoord(X1 - ax);',
            '    C.Y := C.Y + MMsToCoord(Y1 - ay);',
            '    C.NameOn := False;',
            '    C.CommentOn := False;',
            '    C.EndModify;',
            '    NDone := NDone + 1;',
            'End;',
            '',
            'Procedure Hidden(D : String);',
            'Var',
            '    C : IPCB_Component;',
            'Begin',
            '    C := Brd.GetPcbComponentByRefDes(D);',
            '    If C = Nil Then Exit;',
            "    If C.NameOn Or C.CommentOn Then Fail(D + ' designator or comment is visible');",
            'End;',
            '']


def emit(pl, outdir):
    f, t = C.f4, REV_TXT
    o0, o1 = C.ECO_ORG, pl.org
    nm = len(pl.moves) + 1
    np = len(pl.x3_to) + sum(len(m['to']) for m in pl.moves)
    proc = C.PROC['place']
    desc = ['    %-5s %s-%s %s -> %s, %s-%s %s -> %s%s' % (
        m['ref'], m['ref'], m['orient'][0], C.txy(m['from'][m['orient'][0]]), C.txy(m['to'][m['orient'][0]]), m['ref'], m['orient'][1],
        C.txy(m['from'][m['orient'][1]]), C.txy(m['to'][m['orient'][1]]),
        ', rotation %g -> %g' % (m['rot0'], m['rot1']) if m['q'] else '') for m in pl.moves]
    L = ['{ %s -- GENERATED %s by tools/route/x3_molex/altium/emit_place.py from plan %s; do not edit by hand.' % (C.NAMES['place'], C.DATE, pl.name),
         '  Run %s after the ECO gave X3 the footprint %s in place, and before the copper script.' % (proc, C.PATTERN),
         '    X3    origin %s -> %s, rotation 270, Bottom (card mouth over the east edge)' % (C.txy(o0), C.txy(o1))] + desc + [
         "    silk  the free Top Overlay text '%s' at (%.3f, %.3f) becomes '%s' (only the string changes)" % (t['old'], t['x'], t['y'], t['new']),
         '  X3-B is put on GND once more with Net.AddPCBObject, so that the net survives the save.',
         '  Refuses with NOTHING changed unless Rev_3 asar_feather.PcbDoc is focused, X3 is the new footprint at the ECO place with',
         '  its 14 pads on their nets (A without a net, B = GND) and without a 3D body, every moved part is at its FROM pads with',
         '  its nets and its one Mechanical-13 body, and the text is there once. Afterwards all %d pads are re-measured (0.001 mm),' % np,
         '  with the X3 origin, the bodies, the hidden names and the text. DO NOT SAVE, or an Altium script-error box after the',
         '  moves: close the PcbDoc WITHOUT saving and reopen it. Copper is not touched here; shorts and clearance errors in the',
         '  online DRC are expected until %s has run. }' % C.NAMES['copper'],
         '',
         'Var',
         '    Brd : IPCB_Board;',
         '    Report, Info : String;',
         '    NBad, NDone, NPadOk : Integer;',
         '']
    L += C.target_fn('asar_feather.PcbDoc') + C.GUARD_FN + C.FAIL_FN + C.ROT_FN + C.FMT_FN + C.COMPAT_FN + C.PADINFO_FN + PADOK_FN + \
        C.NBODY_FN + C.BODYOK_FN + C.NETBY_FN + PRE_FN + TEXT_FN + PLACE_FN

    def padlines(what, tol, x3, key):
        out = []
        for n in x3:
            out.append("    PadOk('X3', '%s', %s, %s, %s, %s, True, '%s');" % (n, C.pstr(C.P.NETS[n]), f(x3[n][0]), f(x3[n][1]), tol, what))
        for m in pl.moves:
            for n in sorted(m[key]):
                out.append("    PadOk(%s, %s, %s, %s, %s, %s, %s, '%s');" % (
                    C.pstr(m['ref']), C.pstr(n), C.pstr(m['nets'][n]), f(m[key][n][0]), f(m[key][n][1]), tol, m['bottom'], what))
        return out
    L += ['Procedure %s;' % proc,
          'Var',
          '    Cm : IPCB_Component;',
          '    It : IPCB_GroupIterator;',
          '    P, EP : IPCB_Pad;',
          '    G : IPCB_Net;',
          '    TT, TX : IPCB_Text;',
          '    na, nall : Integer;',
          'Begin',
          "    Brd := GuardBoard('%s');" % proc,
          '    If Brd = Nil Then Exit;',
          "    Report := '';",
          "    Info := '';",
          '    NBad := 0;',
          '    NDone := 0;',
          '    NPadOk := 0;',
          '',
          '    { ---- preconditions: nothing changes unless all of them hold ---- }',
          "    TX := FreeText('%s', %.4f, %.4f, na, nall);" % (t['new'], t['x'], t['y']),
          "    If nall <> 0 Then Fail('before: a free text %s is already on the Top Overlay (has this script run?)');" % t['new'],
          "    TT := FreeText('%s', %.4f, %.4f, na, nall);" % (t['old'], t['x'], t['y']),
          '    If (na <> 1) Or (nall <> 1) Then TT := Nil;',
          '    If TT = Nil Then',
          "        Fail('before: free text %s: ' + IntToStr(nall) + ' on the Top Overlay, ' + IntToStr(na) + ' at (%.4f, %.4f); each must be 1')" % (t['old'], t['x'], t['y']),
          '    Else',
          '    Begin',
          "        If TT.UseTTFonts Then Fail('before: %s uses a TrueType font');" % t['old'],
          "        If (Abs(CoordToMMs(TT.Size) - %.4f) > 0.005) Or (Abs(CoordToMMs(TT.Width) - %.4f) > 0.005) Then Fail('before: %s is not %.2f / %.2f mm');" % (
              t['h'], t['w'], t['old'], t['h'], t['w']),
          "        Info := Info + '%s box ' + BoxStr(TT) + #13#10;" % t['old'],
          '    End;',
          "    G := NetByName('GND');",
          "    If G = Nil Then Fail('before: net GND not found');",
          "    PreComp('X3', %s, %d, True, %.1f, %s, %s, True);" % (C.pstr(C.PATTERN), len(pl.x3_from), C.ROT, f(o0[0]), f(o0[1])),
          "    If NBodies('X3') <> 0 Then Fail('before: X3 owns ' + IntToStr(NBodies('X3')) + ' 3D body/bodies, expected 0 after the ECO (delete the old Hirose body first)');"]
    for m in pl.moves:
        L.append("    PreComp(%s, %s, %d, %s, %.1f, 0, 0, False);" % (C.pstr(m['ref']), C.pstr(m['pattern']), len(m['from']), m['bottom'], m['rot0']))
    L += padlines('FROM', '0.002', pl.x3_from, 'from')
    for m in pl.moves:
        L.append("    BodyOk(%s, %s, %s, %s, %s, 'FROM');" % ((C.pstr(m['ref']),) + tuple(f(v) for v in m['box0'])))
    L += ["    If NPadOk <> %d Then Fail('before: ' + IntToStr(NPadOk) + ' of %d pads at their FROM places');" % (np, np),
          '    EP := Nil;',
          "    Cm := Brd.GetPcbComponentByRefDes('X3');",
          '    If Cm <> Nil Then',
          '    Begin',
          '        It := Cm.GroupIterator_Create;',
          '        It.AddFilter_ObjectSet(MkSet(ePadObject));',
          '        P := It.FirstPCBObject;',
          '        While P <> Nil Do',
          '        Begin',
          "            If P.Name = 'B' Then EP := P;",
          '            P := It.NextPCBObject;',
          '        End;',
          '        Cm.GroupIterator_Destroy(It);',
          '    End;',
          "    If EP = Nil Then Fail('before: X3-B not found');",
          '    If NBad > 0 Then',
          '    Begin',
          "        ShowMessage('Refusing (%s): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Report);" % proc,
          '        Exit;',
          '    End;',
          '    NPadOk := 0;',
          '',
          '    { ---- changes ---- }',
          '    PCBServer.PreProcess;',
          '    Try']
    a, b = '1', 'G3'                                       # X3 orientation pads: far apart in both axes
    L.append("        Place('X3', %.1f, '%s', '%s', %s, %s, %s, %s);" % ((C.ROT, a, b) + tuple(f(v) for v in pl.x3_to[a] + pl.x3_to[b])))
    for m in pl.moves:
        a, b = m['orient']
        L.append("        Place(%s, %.1f, %s, %s, %s, %s, %s, %s);" % ((C.pstr(m['ref']), m['rot1'], C.pstr(a), C.pstr(b)) + tuple(
            f(v) for v in tuple(m['to'][a]) + tuple(m['to'][b]))))
    L += ['        EP.BeginModify;',
          '        EP.Net := G;',
          '        EP.EndModify;',
          '        G.AddPCBObject(EP);',
          '        TT.BeginModify;',
          "        TT.Text := '%s';" % t['new'],
          '        TT.EndModify;',
          '        TT.GraphicallyInvalidate;',
          '    Finally',
          '        PCBServer.PostProcess;',
          '    End;',
          '    Brd.ViewManager_FullUpdate;',
          '',
          '    { ---- re-measure: every pad (0.001 mm) with its net, X3 origin, bodies, names, text ---- }']
    L += padlines('TO', '0.001', pl.x3_to, 'to')
    L += ["    If NPadOk <> %d Then Fail('after: ' + IntToStr(NPadOk) + ' of %d pads at their TO places');" % (np, np),
          "    If Not CompAt('X3', %s, %.1f, %s, %s, 0.002) Then Fail('after: X3 is not at %s rotation %.0f on the Bottom');" % (
              C.pstr(C.PATTERN), C.ROT, f(o1[0]), f(o1[1]), C.txy(o1), C.ROT)]
    for m in pl.moves:
        L.append("    BodyOk(%s, %s, %s, %s, %s, 'TO');" % ((C.pstr(m['ref']),) + tuple(f(v) for v in m['box1'])))
    for r in ['X3'] + [m['ref'] for m in pl.moves]:
        L.append("    Hidden(%s);" % C.pstr(r))
    L += ["    TX := FreeText('%s', %.4f, %.4f, na, nall);" % (t['old'], t['x'], t['y']),
          "    If nall <> 0 Then Fail('after: text %s is still there');" % t['old'],
          "    TX := FreeText('%s', %.4f, %.4f, na, nall);" % (t['new'], t['x'], t['y']),
          '    If (na <> 1) Or (nall <> 1) Then TX := Nil;',
          '    If TX = Nil Then',
          "        Fail('after: text %s is not exactly once at (%.4f, %.4f)')" % (t['new'], t['x'], t['y']),
          '    Else',
          '    Begin',
          "        If (Abs(CoordToMMs(TX.Size) - %.4f) > 0.005) Or (Abs(CoordToMMs(TX.Width) - %.4f) > 0.005) Then Fail('after: %s is not %.2f / %.2f mm');" % (
              t['h'], t['w'], t['new'], t['h'], t['w']),
          "        Info := Info + '%s box ' + BoxStr(TX) + #13#10;" % t['new'],
          '    End;',
          '    If NBad > 0 Then',
          "        ShowMessage('DO NOT SAVE (%s): ' + IntToStr(NBad) + ' check(s) failed after the moves (' + IntToStr(NPadOk) + ' of %d pads in place, ' +" % (proc, np),
          "            IntToStr(NDone) + ' of %d parts moved). Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Report + Info)" % nm,
          '    Else',
          "        ShowMessage('SAVE (%s OK): ' + IntToStr(NDone) + ' of %d parts placed, ' + IntToStr(NPadOk) + ' of %d pads within 0.001 mm on their nets; ' +" % (proc, nm, np),
          "            'X3 origin %s rotation %.0f; X3-B on GND; silk %s. Next: %s (%s), then the copper. Do not save yet: save after Repour All, the connection rebuild and the DRC.' + #13#10 + Info);" % (
              C.txy(o1), C.ROT, t['new'], C.PROC['body'], C.NAMES['body']),
          'End;']
    C.write(outdir, 'place', L)


if __name__ == '__main__':
    emit(C.Plan(sys.argv[1]), sys.argv[2])

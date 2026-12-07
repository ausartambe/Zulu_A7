"""Generate the three Altium scripts of the X3 turn (Asar Feather Rev 2) from this folder's plan files.

    python -B emit_scripts.py        (plain python; writes only the six script files in Rev_2/tools/)

  (a) tools/AsarX3Place_R3.pas + .PrjScr        from parts.json + work/bodies_measured.json: PlaceX3Turn turns X3
      rot 90 -> 270 by PAD TARGETS, moves R80 0.10 mm south and its in-pad VCC3V3 laser with it
  (b) tools/FeatherCopper_X3Rot_R3.pas + .PrjScr from plan.json through tools/emit_copper.py (PlaceX3Rot_R3); the
      emitted Rev_1 literal guard is replaced by a Chr(92)-built TargetPath on DM_FullPath AND Brd.FileName, and the
      script refuses unless PlaceX3Turn has run (X3 pads 1/8 and R80-1 at their new centres)
  (c) tools/AsarX3Keepout_R3.pas + .PrjScr      from keepouts.json: X3KeepoutR3 adds the two Hirose no-trace areas as
      Bottom keep-out fills (X3's own pads exempt from the copper pre-check, Fab B's BoundingRectangle trap)
Apply order: (a) PlaceX3Turn, (b) PlaceX3Rot_R3, (c) X3KeepoutR3; README.md has the full sequence.
Revision R3 (2026-12-06, review F1): the R2 place script handed the R80 laser back through a 'Var Found : IPCB_Via'
parameter, a pattern no script that ran on this board uses; R3 returns it as the function result (ViaOne, Nil unless
exactly one match: AsarFinalTouch2's FindVia pattern) and refuses with nothing changed when it is Nil. New file names
for all three (Altium caches a compiled .pas by its file name); the copper and keep-out content is otherwise unchanged.
Only API names that proven scripts already use are written (pas_check_x3.py verifies this). No backslash and no
absolute path is written into any script: the board path is built at run time from Chr(92)."""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, '..', '..'))
BS = chr(92)
DATE = '2026-12-06'
PLACE = 'AsarX3Place_R3.pas'
COPPER = 'FeatherCopper_X3Rot_R3.pas'
KEEP = 'AsarX3Keepout_R3.pas'
CLEAR_LIM = 0.08          # keep-out pre-check: the board Clearance rule (3 mil = 0.0762, DifferentNets) + margin
BODY_TOL = 0.005

TARGET_FN = ['Function TargetPath : String;',
             'Var',
             '    S : String;',
             'Begin',
             '    S := Chr(92);',
             "    Result := S + 'Rev_2' + S + 'Asar_feather.PrjPcb' + S + 'asar_feather.PcbDoc';",
             'End;',
             '']

GUARD_FN = ['Function GuardBoard(Who : String) : IPCB_Board;',
            'Var',
            '    Doc : IDocument;',
            'Begin',
            '    Result := Nil;',
            '    Doc := GetWorkspace.DM_FocusedDocument;',
            '    If (Doc = Nil) Or (Pos(TargetPath, Doc.DM_FullPath) = 0) Then',
            '    Begin',
            "        ShowMessage('Refusing (' + Who + '): focus Asar_feather' + TargetPath + ' first; nothing changed.');",
            '        Exit;',
            '    End;',
            '    Result := PCBServer.GetCurrentPCBBoard;',
            '    If Result = Nil Then',
            '    Begin',
            "        ShowMessage('Refusing (' + Who + '): no PCB board is current; nothing changed.');",
            '        Exit;',
            '    End;',
            '    If Pos(TargetPath, Result.FileName) = 0 Then',
            '    Begin',
            "        ShowMessage('Refusing (' + Who + '): the current board is ' + Result.FileName + ', not Asar_feather' + TargetPath + '; nothing changed.');",
            '        Result := Nil;',
            '        Exit;',
            '    End;',
            'End;',
            '']

COMMON = ['Procedure Fail(S : String);',
          'Begin',
          '    NBad := NBad + 1;',
          '    If NBad <= 40 Then Report := Report + S + #13#10;',
          'End;',
          '',
          'Function RotOff(A, B : Double) : Double;',
          'Var',
          '    d : Double;',
          'Begin',
          '    d := A - B;',
          '    While d < 0 Do d := d + 360;',
          '    While d >= 360 Do d := d - 360;',
          '    If d > 180 Then d := 360 - d;',
          '    Result := d;',
          'End;',
          '',
          'Function FmtXY(X, Y : Double) : String;',
          'Begin',
          "    Result := '(' + FormatFloat('0.0000', X) + ', ' + FormatFloat('0.0000', Y) + ')';",
          'End;',
          '',
          '{ True when Ref is the footprint Pat on the Bottom, its origin at (X, Y) within Tol and its rotation Rot }',
          'Function CompAt(Ref, Pat : String; Rot, X, Y, Tol : Double) : Boolean;',
          'Var',
          '    C : IPCB_Component;',
          '    cx, cy : Double;',
          'Begin',
          '    Result := False;',
          '    C := Brd.GetPcbComponentByRefDes(Ref);',
          '    If C = Nil Then Exit;',
          '    If C.Pattern <> Pat Then Exit;',
          '    If C.Layer <> eBottomLayer Then Exit;',
          '    cx := CoordToMMs(C.X - Brd.XOrigin);',
          '    cy := CoordToMMs(C.Y - Brd.YOrigin);',
          '    If (Abs(cx - X) > Tol) Or (Abs(cy - Y) > Tol) Then Exit;',
          '    If RotOff(C.Rotation, Rot) > 0.01 Then Exit;',
          '    Result := True;',
          'End;',
          '']


def f4(v):
    return '%.4f' % v


def pstr(s):
    return "'" + s.replace("'", "''") + "'"


def write(name, text):
    assert BS not in text, '%s: a backslash would be written' % name
    with open(os.path.join(TOOLS, name), 'w', newline='\n') as f:
        f.write(text)
    with open(os.path.join(TOOLS, name[:-4] + '.PrjScr'), 'w', newline='\n') as f:
        f.write('[Design]\nVersion=1.0\n\n[Document1]\nDocumentPath=%s\n' % name)
    print('wrote tools/%s + .PrjScr' % name)


# ===================================================================================================== (a) place
def emit_place(parts, bodies):
    P = {p['ref']: p for p in parts}
    x3, r80 = P['X3'], P['R80']
    assert set(P) == {'X3', 'R80'} and x3['from']['layer'] == x3['to']['layer'] == 'Bottom'
    assert r80['from']['layer'] == r80['to']['layer'] == 'Bottom' and r80['from']['rot'] == r80['to']['rot']
    assert not any(p['NameOn'] or p['CommentOn'] for p in parts)
    vm = r80['vias_moved']
    assert len(vm) == 1 and vm[0]['span'] == ['L5-VCC3V3', 'Bottom Layer']
    vm = vm[0]
    xb = bodies['X3'][0]
    rb = bodies['R80'][0]
    assert len(bodies['X3']) == 1 and len(bodies['R80']) == 1
    assert max(abs(a - b) for a, b in zip(xb['after'], x3['body_box'])) <= BODY_TOL
    npads = len(x3['to']['pads']) + len(r80['to']['pads'])
    a8 = x3['orient_pads']
    L = ['{ %s -- GENERATED %s by tools/route/x3_rot/emit_scripts.py from tools/route/x3_rot/parts.json and' % (PLACE, DATE),
         '  tools/route/x3_rot/work/bodies_measured.json; do not edit by hand. X3 turn, step (a) of 3 (tools/route/x3_rot/README.md).',
         '  PlaceX3Turn turns the Hirose DM3D-SF X3 on the Bottom from rotation 90 at (%.3f, %.3f) to rotation 270 by PAD' % tuple(x3['from']['origin']),
         '  TARGETS: pad %s -> %s, pad %s -> %s (card mouth to the east edge), origin then (%.4f, %.4f);' % (
             a8[0], FmtT(x3['to']['pads'][a8[0]]), a8[1], FmtT(x3['to']['pads'][a8[1]]), x3['to']['origin'][0], x3['to']['origin'][1]),
         '  and moves R80 (R0402, Bottom, rotation 90) %.2f mm south with its in-pad %s laser (L5-Bottom %.2f/%.2f),' % (
             -(r80['to']['pads']['1'][1] - r80['from']['pads']['1'][1]), vm['net'], vm['size'], vm['hole']),
         '  which is removed at %s and placed again at %s (same net, size, hole, span; mark_microvias re-marks it).' % (
             FmtT(vm['from']), FmtT(vm['to'])),
         '  Refuses with NOTHING changed unless Rev_2/Asar_feather.PrjPcb/asar_feather.PcbDoc is focused (path built from',
         '  Chr(92), checked on DM_FullPath and Brd.FileName) and: X3 is DM3D-SF on the Bottom at rotation 90 with its origin',
         '  within 0.002 mm and exactly 14 pads, each at its FROM centre within 0.002 mm with its net; R80 is R0402 on the',
         '  Bottom at rotation 90 with 2 pads likewise; the laser is found exactly once at its old centre and no via sits at',
         '  its new one; X3 and R80 each own exactly one Mechanical-13 body on its saved box (0.005 mm).',
         '  Afterwards all %d pads are re-measured (0.001 mm, Bottom), X3 origin/rotation (0.002 mm), both body boxes' % npads,
         '  (Mechanical 13, 0.005 mm) and the laser (exactly once at the new centre, none at the old). Any miss shows',
         '  DO NOT SAVE: close the PcbDoc WITHOUT saving and reopen it. An Altium script-error box after the moves means the',
         '  same. The R80 laser is found by ViaOne (Nil unless exactly one), so a lookup miss refuses before any move.',
         '  Designators/comments stay hidden (False today).',
         '  Copper is not touched here: FeatherCopper_X3Rot_R3.pas (PlaceX3Rot_R3) follows, then AsarX3Keepout_R3.pas. }',
         '',
         'Var',
         '    Brd : IPCB_Board;',
         '    Report : String;',
         '    NBad, NDone, NPadOk, NViaHit : Integer;',
         '']
    L += TARGET_FN + GUARD_FN + COMMON
    L += ['{ number of pads named PN on part D (1 expected); X, Y, Net and OnBot of the last one }',
          'Function PadInfo(D, PN : String; Var X, Y : Double; Var Net : String; Var OnBot : Boolean) : Integer;',
          'Var',
          '    C  : IPCB_Component;',
          '    It : IPCB_GroupIterator;',
          '    P  : IPCB_Pad;',
          'Begin',
          '    Result := 0;',
          '    C := Brd.GetPcbComponentByRefDes(D);',
          '    If C = Nil Then Exit;',
          '    It := C.GroupIterator_Create;',
          '    It.AddFilter_ObjectSet(MkSet(ePadObject));',
          '    P := It.FirstPCBObject;',
          '    While P <> Nil Do',
          '    Begin',
          '        If P.Name = PN Then',
          '        Begin',
          '            X := CoordToMMs(P.X - Brd.XOrigin);',
          '            Y := CoordToMMs(P.Y - Brd.YOrigin);',
          "            Net := '';",
          '            If P.Net <> Nil Then Net := P.Net.Name;',
          '            OnBot := (P.Layer = eBottomLayer);',
          '            Result := Result + 1;',
          '        End;',
          '        P := It.NextPCBObject;',
          '    End;',
          '    C.GroupIterator_Destroy(It);',
          'End;',
          '',
          'Function NPadsOf(D : String) : Integer;',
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
          '{ precondition on a part: footprint, Bottom, rotation, pad count; origin too when ChkOrg }',
          'Procedure PreComp(Ref, Pat : String; NP : Integer; Rot, X, Y : Double; ChkOrg : Boolean);',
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
          "    If C.Layer <> eBottomLayer Then Fail(Ref + ' is not on the Bottom');",
          "    If NPadsOf(Ref) <> NP Then Fail(Ref + ' has ' + IntToStr(NPadsOf(Ref)) + ' pads, expected ' + IntToStr(NP));",
          '    cx := CoordToMMs(C.X - Brd.XOrigin);',
          '    cy := CoordToMMs(C.Y - Brd.YOrigin);',
          '    If ChkOrg And ((Abs(cx - X) > 0.002) Or (Abs(cy - Y) > 0.002)) Then',
          "        Fail(Ref + ' origin is ' + FmtXY(cx, cy) + ', expected ' + FmtXY(X, Y));",
          '    If RotOff(C.Rotation, Rot) > 0.01 Then',
          "        Fail(Ref + ' rotation is ' + FormatFloat('0.###', C.Rotation) + ', expected ' + FormatFloat('0.###', Rot));",
          'End;',
          '',
          '{ a pad at (X, Y) within Tol on the Bottom (and with net Net when ChkNet); counts NPadOk when it is }',
          'Procedure PadOk(Ref, PN, Net : String; X, Y, Tol : Double; ChkNet : Boolean; What : String);',
          'Var',
          '    px, py : Double;',
          '    pnet : String;',
          '    b : Boolean;',
          '    n : Integer;',
          'Begin',
          '    px := 0;',
          '    py := 0;',
          "    pnet := '';",
          '    b := False;',
          '    n := PadInfo(Ref, PN, px, py, pnet, b);',
          '    If n <> 1 Then',
          '    Begin',
          "        Fail(What + ' ' + Ref + '-' + PN + ' found ' + IntToStr(n) + ' times');",
          '        Exit;',
          '    End;',
          '    If ChkNet And (pnet <> Net) Then',
          "        Fail(What + ' ' + Ref + '-' + PN + ' net is \"' + pnet + '\", expected \"' + Net + '\"');",
          '    If (Abs(px - X) > Tol) Or (Abs(py - Y) > Tol) Or (Not b) Then',
          "        Fail(What + ' ' + Ref + '-' + PN + ' is at ' + FmtXY(px, py) + ', expected ' + FmtXY(X, Y) + ' on the Bottom')",
          '    Else',
          '        NPadOk := NPadOk + 1;',
          'End;',
          '',
          '{ THE via of net Net at (X, Y) within 0.002 mm with this size, hole and span (LowLayer = the upper layer):',
          '  Nil unless exactly one matches; NViaHit holds the number found. The via comes back as the function result',
          '  (the FindVia / NetByName pattern of the scripts that ran on this board), never through a Var parameter. }',
          'Function ViaOne(Net : String; X, Y, S, H : Double; Lo, Hi : TLayer) : IPCB_Via;',
          'Var',
          '    It : IPCB_BoardIterator;',
          '    O  : IPCB_Via;',
          '    nm : String;',
          'Begin',
          '    Result := Nil;',
          '    NViaHit := 0;',
          '    It := Brd.BoardIterator_Create;',
          '    It.AddFilter_ObjectSet(MkSet(eViaObject));',
          '    It.AddFilter_LayerSet(AllLayers);',
          '    It.AddFilter_Method(eProcessAll);',
          '    O := It.FirstPCBObject;',
          '    While O <> Nil Do',
          '    Begin',
          "        nm := '';",
          '        If O.Net <> Nil Then nm := O.Net.Name;',
          '        If (Abs(CoordToMMs(O.X - Brd.XOrigin) - X) < 0.002) And (Abs(CoordToMMs(O.Y - Brd.YOrigin) - Y) < 0.002) And',
          '           (nm = Net) And (Abs(CoordToMMs(O.Size) - S) < 0.002) And (Abs(CoordToMMs(O.HoleSize) - H) < 0.002) And',
          '           (O.LowLayer = Lo) And (O.HighLayer = Hi) Then',
          '        Begin',
          '            NViaHit := NViaHit + 1;',
          '            Result := O;',
          '        End;',
          '        O := It.NextPCBObject;',
          '    End;',
          '    Brd.BoardIterator_Destroy(It);',
          '    If NViaHit <> 1 Then Result := Nil;',
          'End;',
          '',
          '{ any via whose centre is within 0.002 mm of (X, Y) }',
          'Function AnyViaAt(X, Y : Double) : Integer;',
          'Var',
          '    It : IPCB_BoardIterator;',
          '    O  : IPCB_Via;',
          'Begin',
          '    Result := 0;',
          '    It := Brd.BoardIterator_Create;',
          '    It.AddFilter_ObjectSet(MkSet(eViaObject));',
          '    It.AddFilter_LayerSet(AllLayers);',
          '    It.AddFilter_Method(eProcessAll);',
          '    O := It.FirstPCBObject;',
          '    While O <> Nil Do',
          '    Begin',
          '        If (Abs(CoordToMMs(O.X - Brd.XOrigin) - X) < 0.002) And (Abs(CoordToMMs(O.Y - Brd.YOrigin) - Y) < 0.002) Then',
          '            Result := Result + 1;',
          '        O := It.NextPCBObject;',
          '    End;',
          '    Brd.BoardIterator_Destroy(It);',
          'End;',
          '',
          '{ part Ref owns exactly one 3D body, on Mechanical 13, whose extent is (X0, Y0)-(X1, Y1) within 0.005 mm }',
          'Procedure BodyOk(Ref : String; X0, Y0, X1, Y1 : Double; What : String);',
          'Var',
          '    Cm : IPCB_Component;',
          '    GI : IPCB_GroupIterator;',
          '    O  : IPCB_Primitive;',
          '    R  : TCoordRect;',
          '    nb, ok : Integer;',
          '    got : String;',
          'Begin',
          '    Cm := Brd.GetPcbComponentByRefDes(Ref);',
          '    If Cm = Nil Then',
          '    Begin',
          "        Fail(What + ' ' + Ref + ' missing');",
          '        Exit;',
          '    End;',
          '    nb := 0;',
          '    ok := 0;',
          "    got := '';",
          '    GI := Cm.GroupIterator_Create;',
          '    GI.AddFilter_ObjectSet(MkSet(eComponentBodyObject));',
          '    O := GI.FirstPCBObject;',
          '    While O <> Nil Do',
          '    Begin',
          '        nb := nb + 1;',
          '        R := O.BoundingRectangle;',
          "        got := got + ' ' + FmtXY(CoordToMMs(R.Left - Brd.XOrigin), CoordToMMs(R.Bottom - Brd.YOrigin)) + '-' +",
          '               FmtXY(CoordToMMs(R.Right - Brd.XOrigin), CoordToMMs(R.Top - Brd.YOrigin));',
          '        If (Abs(CoordToMMs(R.Left - Brd.XOrigin) - X0) <= 0.005) And (Abs(CoordToMMs(R.Bottom - Brd.YOrigin) - Y0) <= 0.005) And',
          '           (Abs(CoordToMMs(R.Right - Brd.XOrigin) - X1) <= 0.005) And (Abs(CoordToMMs(R.Top - Brd.YOrigin) - Y1) <= 0.005) And',
          '           (O.Layer = eMechanical13) Then ok := ok + 1;',
          '        O := GI.NextPCBObject;',
          '    End;',
          '    Cm.GroupIterator_Destroy(GI);',
          '    If (nb <> 1) Or (ok <> 1) Then',
          "        Fail(What + ' ' + Ref + ' owns ' + IntToStr(nb) + ' body/bodies,' + got + '; expected one Mechanical-13 body ' +",
          '             FmtXY(X0, Y0) + \'-\' + FmtXY(X1, Y1));',
          'End;',
          '',
          '{ turn part D to Rot (trying the other quarter turns only if pads P1-P2 do not line up), then translate it so',
          '  pad P1 lands on (X1, Y1); AsarMountPlace.pas Place without the side change (both parts stay on the Bottom) }',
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
          '    If Abs(C.Rotation - Rot) > 0.01 Then',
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
          "        Fail(D + ' plan rotation ' + FormatFloat('0', Rot) + ' did not line up ' + P1 + '-' + P2 + ', used ' + FormatFloat('0', BestR));",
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
          'Procedure PlaceX3Turn;',
          'Var',
          '    OldV, NewV : IPCB_Via;',
          '    N : IPCB_Net;',
          'Begin',
          "    Brd := GuardBoard('PlaceX3Turn');",
          '    If Brd = Nil Then Exit;',
          "    Report := '';",
          '    NBad := 0;',
          '    NDone := 0;',
          '    NPadOk := 0;',
          "    If CompAt('X3', %s, %.1f, %s, %s, 0.002) Then" % (pstr(x3['pattern']), x3['to']['rot'], f4(x3['to']['origin'][0]), f4(x3['to']['origin'][1])),
          '    Begin',
          "        ShowMessage('PlaceX3Turn: X3 is already at rotation %.0f, origin %s; nothing changed.');" % (x3['to']['rot'], FmtT(x3['to']['origin'])),
          '        Exit;',
          '    End;',
          '',
          '    { ---- preconditions: nothing changes unless all of them hold ---- }',
          "    PreComp('X3', %s, %d, %.1f, %s, %s, True);" % (pstr(x3['pattern']), len(x3['from']['pads']), x3['from']['rot'],
                                                          f4(x3['from']['origin'][0]), f4(x3['from']['origin'][1])),
          "    PreComp('R80', %s, %d, %.1f, 0, 0, False);" % (pstr(r80['pattern']), len(r80['from']['pads']), r80['from']['rot'])]
    for p in (x3, r80):
        for pn, (x, y) in p['from']['pads'].items():
            L.append("    PadOk('%s', '%s', %s, %s, %s, 0.002, True, 'FROM');" % (p['ref'], pn, pstr(p['nets'][pn]), f4(x), f4(y)))
    L += ["    OldV := ViaOne(%s, %s, %s, %s, %s, eMidLayer4, eBottomLayer);" % (
              pstr(vm['net']), f4(vm['from'][0]), f4(vm['from'][1]), f4(vm['size']), f4(vm['hole'])),
          '    If OldV = Nil Then',
          "        Fail('R80 laser (%s L5-Bottom %.2f/%.2f) not found exactly once at %s (' + IntToStr(NViaHit) + ' found)');" % (
              vm['net'], vm['size'], vm['hole'], FmtT(vm['from'])),
          '    If AnyViaAt(%s, %s) <> 0 Then' % (f4(vm['to'][0]), f4(vm['to'][1])),
          "        Fail('a via already sits at the new R80 laser centre %s');" % FmtT(vm['to']),
          "    BodyOk('X3', %s, %s, %s, %s, 'FROM');" % tuple(f4(v) for v in xb['box']),
          "    BodyOk('R80', %s, %s, %s, %s, 'FROM');" % tuple(f4(v) for v in rb['box']),
          '    If NBad > 0 Then',
          '    Begin',
          "        ShowMessage('Refusing: ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Report);",
          '        Exit;',
          '    End;',
          '    NPadOk := 0;',
          '',
          '    { ---- moves: X3 turned by pad targets, R80 0.10 mm south ---- }',
          '    PCBServer.PreProcess;']
    for p in (x3, r80):
        a, b = p['orient_pads']
        t = p['to']['pads']
        L.append("    Place('%s', %.1f, '%s', '%s', %s, %s, %s, %s);" % (p['ref'], p['to']['rot'], a, b, f4(t[a][0]), f4(t[a][1]),
                                                                       f4(t[b][0]), f4(t[b][1])))
    L += ['    PCBServer.PostProcess;',
          '',
          "    { ---- R80's in-pad laser: removed at its old centre, placed again at the new one (emit_copper's V pattern) ---- }",
          "    OldV := ViaOne(%s, %s, %s, %s, %s, eMidLayer4, eBottomLayer);" % (
              pstr(vm['net']), f4(vm['from'][0]), f4(vm['from'][1]), f4(vm['size']), f4(vm['hole'])),
          '    If OldV <> Nil Then',
          '    Begin',
          '        N := OldV.Net;',
          '        Brd.RemovePCBObject(OldV);',
          '        NewV := PCBServer.PCBObjectFactory(eViaObject, eNoDimension, eCreate_Default);',
          '        NewV.X := Brd.XOrigin + MMsToCoord(%s); NewV.Y := Brd.YOrigin + MMsToCoord(%s);' % (f4(vm['to'][0]), f4(vm['to'][1])),
          '        NewV.Size := MMsToCoord(%s); NewV.HoleSize := MMsToCoord(%s);' % (f4(vm['size']), f4(vm['hole'])),
          '        NewV.LowLayer := eMidLayer4; NewV.HighLayer := eBottomLayer;',
          '        NewV.Net := N; Brd.AddPCBObject(NewV); N.AddPCBObject(NewV);',
          '        NDone := NDone + 1;',
          '    End',
          '    Else',
          "        Fail('R80 laser vanished before its move');",
          '    Brd.ViewManager_FullUpdate;',
          '',
          '    { ---- re-measure: every pad (0.001 mm), X3 origin/rotation, both bodies, the laser ---- }']
    for p in (x3, r80):
        for pn, (x, y) in p['to']['pads'].items():
            L.append("    PadOk('%s', '%s', %s, %s, %s, 0.001, True, 'TO');" % (p['ref'], pn, pstr(p['nets'][pn]), f4(x), f4(y)))
    L += ["    If Not CompAt('X3', %s, %.1f, %s, %s, 0.002) Then Fail('X3 origin/rotation after the turn is not %.0f at %s');" % (
              pstr(x3['pattern']), x3['to']['rot'], f4(x3['to']['origin'][0]), f4(x3['to']['origin'][1]), x3['to']['rot'], FmtT(x3['to']['origin'])),
          "    BodyOk('X3', %s, %s, %s, %s, 'TO');" % tuple(f4(v) for v in xb['after']),
          "    BodyOk('R80', %s, %s, %s, %s, 'TO');" % tuple(f4(v) for v in rb['after']),
          "    NewV := ViaOne(%s, %s, %s, %s, %s, eMidLayer4, eBottomLayer);" % (
              pstr(vm['net']), f4(vm['to'][0]), f4(vm['to'][1]), f4(vm['size']), f4(vm['hole'])),
          "    If NewV = Nil Then Fail('R80 laser not found once at %s (' + IntToStr(NViaHit) + ' found)');" % FmtT(vm['to']),
          "    If AnyViaAt(%s, %s) <> 0 Then Fail('a via is still at the old R80 laser centre %s');" % (
              f4(vm['from'][0]), f4(vm['from'][1]), FmtT(vm['from'])),
          '    If NBad > 0 Then',
          "        ShowMessage('DO NOT SAVE: ' + IntToStr(NBad) + ' check(s) failed after the moves (' + IntToStr(NPadOk) +",
          "            ' of %d pads in place, ' + IntToStr(NDone) + ' of 3 moves done). Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Report)" % npads,
          '    Else',
          "        ShowMessage('PlaceX3Turn OK: X3 rotation %.0f, origin %s; R80 %.2f mm south; ' + IntToStr(NDone) + ' of 3 moves (X3, R80, laser); ' +" % (
              x3['to']['rot'], FmtT(x3['to']['origin']), -(r80['to']['pads']['1'][1] - r80['from']['pads']['1'][1])),
          "            IntToStr(NPadOk) + ' of %d pads within 0.001 mm; X3 and R80 bodies on Mechanical 13 at their new boxes; laser moved. ' +" % npads,
          "            'Next: PlaceX3Rot_R3 (FeatherCopper_X3Rot_R3.pas). Save only after the copper and keep-out scripts report success.');",
          'End;', '']
    write(PLACE, '\n'.join(L))


def FmtT(p):
    return '(%.4f, %.4f)' % (p[0], p[1])


# ===================================================================================================== (b) copper
def emit_copper(parts, plan):
    r = subprocess.run([sys.executable, '-B', os.path.join(TOOLS, 'emit_copper.py'), os.path.join(HERE, 'plan.json'),
                        'X3Rot_R3'], cwd=TOOLS, capture_output=True, text=True)
    print(r.stdout.strip(), r.stderr.strip())
    assert r.returncode == 0
    path = os.path.join(TOOLS, COPPER)
    s = open(path).read()
    lit = BS + 'Rev_1' + BS + 'Asar_feather.PrjPcb' + BS + 'asar_feather.PcbDoc'
    old_pos = "Pos('%s', Doc.DM_FullPath)" % lit
    old_msg = "ShowMessage('Refusing: focus Asar_feather%s first.');" % lit
    old_brd = '    Brd := PCBServer.GetCurrentPCBBoard;\n    It := Brd.BoardIterator_Create;\n'
    old_end = "Save, then mark microvias.');"
    head_at = 'Procedure PlaceX3Rot_R3;\n'
    for o in (old_pos, old_msg, old_brd, old_end, head_at):
        assert s.count(o) == 1, 'emit_copper text changed: %r' % o
    P = {p['ref']: p for p in parts}
    x3t, r80t = P['X3']['to']['pads'], P['R80']['to']['pads']
    placed_fn = [
        '{ x3_rot: the copper goes in only after AsarX3Place_R3 (PlaceX3Turn) turned X3 and moved R80: X3 pads 1 and 8',
        '  and R80-1 must sit on their new centres (0.002 mm); otherwise this returns why }',
        'Function X3Placed : String;',
        'Var',
        '    Cm : IPCB_Component;',
        '    PIt : IPCB_GroupIterator;',
        '    Pd : IPCB_Pad;',
        '    cnt : Integer;',
        'Begin',
        "    Result := '';",
        '    cnt := 0;',
        "    Cm := Brd.GetPcbComponentByRefDes('X3');",
        "    If Cm = Nil Then Begin Result := 'X3 missing'; Exit; End;",
        '    PIt := Cm.GroupIterator_Create;',
        '    PIt.AddFilter_ObjectSet(MkSet(ePadObject));',
        '    Pd := PIt.FirstPCBObject;',
        '    While Pd <> Nil Do',
        '    Begin']
    for pn in ('1', '8'):
        placed_fn.append("        If (Pd.Name = '%s') And (Abs(CoordToMMs(Pd.X - Brd.XOrigin) - %s) < 0.002) And (Abs(CoordToMMs(Pd.Y - Brd.YOrigin) - %s) < 0.002) Then cnt := cnt + 1;" % (
            pn, f4(x3t[pn][0]), f4(x3t[pn][1])))
    placed_fn += [
        '        Pd := PIt.NextPCBObject;',
        '    End;',
        '    Cm.GroupIterator_Destroy(PIt);',
        "    Cm := Brd.GetPcbComponentByRefDes('R80');",
        "    If Cm = Nil Then Begin Result := 'R80 missing'; Exit; End;",
        '    PIt := Cm.GroupIterator_Create;',
        '    PIt.AddFilter_ObjectSet(MkSet(ePadObject));',
        '    Pd := PIt.FirstPCBObject;',
        '    While Pd <> Nil Do',
        '    Begin',
        "        If (Pd.Name = '1') And (Abs(CoordToMMs(Pd.X - Brd.XOrigin) - %s) < 0.002) And (Abs(CoordToMMs(Pd.Y - Brd.YOrigin) - %s) < 0.002) Then cnt := cnt + 1;" % (
            f4(r80t['1'][0]), f4(r80t['1'][1])),
        '        Pd := PIt.NextPCBObject;',
        '    End;',
        '    Cm.GroupIterator_Destroy(PIt);',
        "    If cnt <> 3 Then Result := 'X3 pads 1/8 and R80-1 are not on their x3_rot centres (' + IntToStr(cnt) + ' of 3); run PlaceX3Turn (AsarX3Place_R3.pas) first';",
        'End;',
        '',
        '']
    new_brd = ('    Brd := PCBServer.GetCurrentPCBBoard;\n'
               "    If Brd = Nil Then Begin ShowMessage('Refusing: no PCB board is current; nothing changed.'); Exit; End;\n"
               '    If Pos(TargetPath, Brd.FileName) = 0 Then\n'
               '    Begin\n'
               "        ShowMessage('Refusing: the current board is ' + Brd.FileName + ', not Asar_feather' + TargetPath + '; nothing changed.');\n"
               '        Exit;\n'
               '    End;\n'
               '    Missing := X3Placed;\n'
               "    If Missing <> '' Then\n"
               '    Begin\n'
               "        ShowMessage('Refusing: ' + Missing + '; nothing changed.');\n"
               '        Exit;\n'
               '    End;\n'
               '    It := Brd.BoardIterator_Create;\n')
    s = s.replace(old_pos, 'Pos(TargetPath, Doc.DM_FullPath)')
    s = s.replace(old_msg, "ShowMessage('Refusing: focus Asar_feather' + TargetPath + ' first; nothing changed.');")
    s = s.replace(old_brd, new_brd)
    s = s.replace(old_end, "Next: X3KeepoutR3 (AsarX3Keepout_R3.pas), then Repour All, AsarSeriesRConn, DRC.');")
    s = s.replace(head_at, '\n'.join(TARGET_FN + placed_fn) + head_at)
    assert 'Rev_1' not in s and BS not in s
    head = ('{ x3_rot (X3 turn, step (b) of 3): generated by tools/emit_copper.py from tools/route/x3_rot/plan.json by\n'
            '  tools/route/x3_rot/emit_scripts.py %s; do not edit by hand. The emitted literal board guard is replaced\n'
            '  by TargetPath (built from Chr(92)) on DM_FullPath AND Brd.FileName, and X3Placed refuses unless PlaceX3Turn\n'
            '  (AsarX3Place_R3.pas) has run. All %d tracks and %d vias of the rip set must be found (net, layer/span, width or\n'
            '  hole, centre or ends within 0.002 mm) before anything is removed; then %d vias and %d tracks are placed.\n'
            '  No part moves here. A refusal changes nothing. An Altium script-error box after the removals leaves a\n'
            '  half-ripped board in memory: close the PcbDoc WITHOUT saving and reopen it (or restore the backup).\n'
            '  Then X3KeepoutR3 (AsarX3Keepout_R3.pas), Repour All, AsarSeriesRConn, DRC. }\n' % (
                DATE, len(plan['remove']), len(plan['remove_vias']), len(plan['vias']), len(plan['tracks'])))
    with open(path, 'w', newline='\n') as f:
        f.write(head + s)
    print('patched tools/%s: Chr(92) guard on DM_FullPath + Brd.FileName, X3Placed precondition, header' % COPPER)


# ===================================================================================================== (c) keep-out
def emit_keepout(ko, parts):
    assert ko['layer'] == 'Bottom Layer'
    x3 = [p for p in parts if p['ref'] == 'X3'][0]
    areas = sorted(ko['areas'].items())
    n = len(areas)
    L = ['{ %s -- GENERATED %s by tools/route/x3_rot/emit_scripts.py from tools/route/x3_rot/keepouts.json; do not' % (KEEP, DATE),
         '  edit by hand. X3 turn, step (c) of 3. X3 = Hirose DM3D-SF on the Bottom at rotation %.0f, origin %s.' % (
             x3['to']['rot'], FmtT(x3['to']['origin'])),
         '  %d Bottom Layer keep-out FILLS, the Hirose no-trace areas (%s):' % (n, ko['source'].split(';')[0]),
         ] + ['    %-6s x %.3f..%.3f, y %.3f..%.3f' % (k.upper(), a[0], a[2], a[1], a[3]) for k, a in areas] + [
         '  A Bottom keep-out bars Bottom tracks, arcs, fills, regions and every via whose span reaches the Bottom (HighLayer',
         '  eBottomLayer: through vias and L5-Bottom lasers); inner layers are not restricted. The board Clearance rule',
         '  (3 mil, DifferentNets) applies around each fill. Run X3KeepoutR3 with Rev_2 asar_feather.PcbDoc focused AFTER',
         '  PlaceX3Turn and PlaceX3Rot_R3. Refuses, changing nothing, unless the board guard holds (Chr(92) path on',
         '  DM_FullPath and Brd.FileName), X3 is at its new place, none of these fills exists yet, and no Bottom copper',
         '  (track, arc, fill, region, via with a Bottom land, Bottom or multi-layer pad; poured polygon pieces skipped, they',
         '  repour) comes within %.3f mm of a box (listed if it does). X3\'s OWN pads are exempt from that pre-check: a pad\'s' % CLEAR_LIM,
         '  BoundingRectangle reads larger than its copper (FabB_X3Keepout2 trap), and none of X3\'s pads is near these boxes',
         '  (gates_x3.py measures the real copper). Then adds the fills and re-counts them. Check in the Properties panel that',
         '  the Via / Track / Copper restrictions are ticked (the default for a new keep-out), then Repour All, AsarSeriesRConn,',
         '  DRC with Component Clearance. A refusal changes nothing; DO NOT SAVE or an Altium script-error box: close the',
         '  PcbDoc WITHOUT saving and reopen it (or restore the backup). }',
         '',
         'Var',
         '    Brd : IPCB_Board;',
         '    Report : String;',
         '    NBad : Integer;',
         '']
    L += TARGET_FN + GUARD_FN + COMMON
    L += ['{ keep-out box k (1..%d): name, and x0 y0 x1 y1 in board mm }' % n,
          'Function KBox(k : Integer; Var x0, y0, x1, y1 : Double) : String;',
          'Begin',
          "    Result := '';"]
    for i, (k, a) in enumerate(areas, 1):
        L.append("    If k = %d Then Begin Result := '%s'; x0 := %s; y0 := %s; x1 := %s; y1 := %s; End;" % (
            i, k.upper(), '%.6f' % a[0], '%.6f' % a[1], '%.6f' % a[2], '%.6f' % a[3]))
    L += ['End;',
          '',
          '{ True when the rectangle (a0, b0, a1, b1) grown by r comes within %.3f mm of keep-out box k (no Sqrt needed) }' % CLEAR_LIM,
          'Function NearBox(k : Integer; a0, b0, a1, b1, r : Double) : Boolean;',
          'Var',
          '    x0, y0, x1, y1, dx, dy, lim : Double;',
          '    nm : String;',
          'Begin',
          '    nm := KBox(k, x0, y0, x1, y1);',
          '    dx := 0;',
          '    If x0 - a1 > dx Then dx := x0 - a1;',
          '    If a0 - x1 > dx Then dx := a0 - x1;',
          '    dy := 0;',
          '    If y0 - b1 > dy Then dy := y0 - b1;',
          '    If b0 - y1 > dy Then dy := b0 - y1;',
          '    lim := %.4f + r;' % CLEAR_LIM,
          '    Result := (dx * dx + dy * dy) < lim * lim;',
          'End;',
          '',
          '{ a round-ended track of half-width r from (x1, y1) to (x2, y2), sampled every <= 0.02 mm }',
          'Function TrackNear(k : Integer; x1, y1, x2, y2, r : Double) : Boolean;',
          'Var',
          '    n, i : Integer;',
          '    x, y : Double;',
          'Begin',
          '    n := Round((Abs(x2 - x1) + Abs(y2 - y1)) / 0.02) + 1;',
          '    Result := False;',
          '    For i := 0 To n Do',
          '    Begin',
          '        x := x1 + (x2 - x1) * i / n;',
          '        y := y1 + (y2 - y1) * i / n;',
          '        If NearBox(k, x, y, x, y, r) Then Result := True;',
          '    End;',
          'End;',
          '',
          'Function NN(O : IPCB_Primitive) : String;',
          'Begin',
          "    Result := '';",
          '    If O.Net <> Nil Then Result := O.Net.Name;',
          'End;',
          '',
          'Procedure CheckCopper;',
          'Var',
          '    own : Boolean;',
          '    It : IPCB_BoardIterator;',
          '    O  : IPCB_Primitive;',
          '    Rc : TCoordRect;',
          '    k  : Integer;',
          '    hit : Boolean;',
          '    x0, y0, x1, y1 : Double;',
          '    what : String;',
          'Begin',
          '    It := Brd.BoardIterator_Create;',
          '    It.AddFilter_ObjectSet(MkSet(eTrackObject, eArcObject, eFillObject, eRegionObject, eViaObject, ePadObject));',
          '    It.AddFilter_LayerSet(AllLayers);',
          '    It.AddFilter_Method(eProcessAll);',
          '    O := It.FirstPCBObject;',
          '    While O <> Nil Do',
          '    Begin',
          '        For k := 1 To %d Do' % n,
          '        Begin',
          '            hit := False;',
          "            what := '';",
          '            If O.ObjectId = eTrackObject Then',
          '            Begin',
          '                If (O.Layer = eBottomLayer) And (Not O.IsKeepout) Then',
          '                Begin',
          '                    hit := TrackNear(k, CoordToMMs(O.X1 - Brd.XOrigin), CoordToMMs(O.Y1 - Brd.YOrigin),',
          '                                     CoordToMMs(O.X2 - Brd.XOrigin), CoordToMMs(O.Y2 - Brd.YOrigin), CoordToMMs(O.Width) / 2);',
          "                    what := 'track';",
          '                End;',
          '            End',
          '            Else If O.ObjectId = eViaObject Then',
          '            Begin',
          '                If O.HighLayer = eBottomLayer Then',
          '                Begin',
          '                    x0 := CoordToMMs(O.X - Brd.XOrigin);',
          '                    y0 := CoordToMMs(O.Y - Brd.YOrigin);',
          '                    hit := NearBox(k, x0, y0, x0, y0, CoordToMMs(O.Size) / 2);',
          "                    what := 'via ' + FmtXY(x0, y0);",
          '                End;',
          '            End',
          '            Else If (O.Layer = eBottomLayer) Or ((O.ObjectId = ePadObject) And (O.Layer = eMultiLayer)) Then',
          '            Begin',
          "                { X3's own pads are exempt (Fab B trap: a pad's BoundingRectangle reads larger than its copper) }",
          '                own := False;',
          '                If O.InComponent Then',
          "                    If O.Component.Name.Text = 'X3' Then own := True;",
          '                If (Not O.IsKeepout) And (Not O.InPolygon) And (Not own) Then',
          '                Begin',
          '                    Rc := O.BoundingRectangle;',
          '                    hit := NearBox(k, CoordToMMs(Rc.Left - Brd.XOrigin), CoordToMMs(Rc.Bottom - Brd.YOrigin),',
          '                                   CoordToMMs(Rc.Right - Brd.XOrigin), CoordToMMs(Rc.Top - Brd.YOrigin), 0);',
          "                    what := 'object kind ' + IntToStr(O.ObjectId);",
          '                End;',
          '            End;',
          '            If hit Then',
          "                Fail(what + ' ' + NN(O) + ' within %.3f mm of ' + KBox(k, x0, y0, x1, y1));" % CLEAR_LIM,
          '        End;',
          '        O := It.NextPCBObject;',
          '    End;',
          '    Brd.BoardIterator_Destroy(It);',
          'End;',
          '',
          '{ Bottom keep-out fills that match box k within 0.005 mm }',
          'Function FillsAt(k : Integer) : Integer;',
          'Var',
          '    It : IPCB_BoardIterator;',
          '    F  : IPCB_Fill;',
          '    x0, y0, x1, y1, t, a0, b0, a1, b1 : Double;',
          '    nm : String;',
          'Begin',
          '    Result := 0;',
          '    nm := KBox(k, a0, b0, a1, b1);',
          '    It := Brd.BoardIterator_Create;',
          '    It.AddFilter_ObjectSet(MkSet(eFillObject));',
          '    It.AddFilter_LayerSet(AllLayers);',
          '    It.AddFilter_Method(eProcessAll);',
          '    F := It.FirstPCBObject;',
          '    While F <> Nil Do',
          '    Begin',
          '        If F.IsKeepout And (F.Layer = eBottomLayer) Then',
          '        Begin',
          '            x0 := CoordToMMs(F.X1Location - Brd.XOrigin);',
          '            y0 := CoordToMMs(F.Y1Location - Brd.YOrigin);',
          '            x1 := CoordToMMs(F.X2Location - Brd.XOrigin);',
          '            y1 := CoordToMMs(F.Y2Location - Brd.YOrigin);',
          '            If x0 > x1 Then Begin t := x0; x0 := x1; x1 := t; End;',
          '            If y0 > y1 Then Begin t := y0; y0 := y1; y1 := t; End;',
          '            If (Abs(x0 - a0) < 0.005) And (Abs(y0 - b0) < 0.005) And (Abs(x1 - a1) < 0.005) And (Abs(y1 - b1) < 0.005) Then',
          '                Result := Result + 1;',
          '        End;',
          '        F := It.NextPCBObject;',
          '    End;',
          '    Brd.BoardIterator_Destroy(It);',
          'End;',
          '',
          'Procedure X3KeepoutR3;',
          'Var',
          '    F : IPCB_Fill;',
          '    k, n : Integer;',
          '    x0, y0, x1, y1 : Double;',
          '    nm : String;',
          'Begin',
          "    Brd := GuardBoard('X3KeepoutR3');",
          '    If Brd = Nil Then Exit;',
          "    Report := '';",
          '    NBad := 0;',
          "    If Not CompAt('X3', %s, %.1f, %s, %s, 0.002) Then" % (pstr(x3['pattern']), x3['to']['rot'], f4(x3['to']['origin'][0]), f4(x3['to']['origin'][1])),
          '    Begin',
          "        ShowMessage('Refusing (X3KeepoutR3): X3 is not the %s at %s rotation %.0f on the Bottom (run PlaceX3Turn first); nothing changed.');" % (
              x3['pattern'], FmtT(x3['to']['origin']), x3['to']['rot']),
          '        Exit;',
          '    End;',
          '    n := 0;',
          '    For k := 1 To %d Do n := n + FillsAt(k);' % n,
          '    If n > 0 Then',
          '    Begin',
          "        ShowMessage('Refusing (X3KeepoutR3): ' + IntToStr(n) + ' of these keep-out fills already exist; nothing changed.');",
          '        Exit;',
          '    End;',
          '    CheckCopper;',
          '    If NBad > 0 Then',
          '    Begin',
          "        ShowMessage('Refusing (X3KeepoutR3): ' + IntToStr(NBad) + ' Bottom copper object(s) within %.3f mm of a keep-out box ' +" % CLEAR_LIM,
          "            '(run PlaceX3Rot_R3 first, or fix these); nothing changed.' + #13#10 + Report);",
          '        Exit;',
          '    End;',
          '    PCBServer.PreProcess;',
          '    Try',
          '        For k := 1 To %d Do' % n,
          '        Begin',
          '            nm := KBox(k, x0, y0, x1, y1);',
          '            F := PCBServer.PCBObjectFactory(eFillObject, eNoDimension, eCreate_Default);',
          '            F.X1Location := Brd.XOrigin + MMsToCoord(x0);',
          '            F.Y1Location := Brd.YOrigin + MMsToCoord(y0);',
          '            F.X2Location := Brd.XOrigin + MMsToCoord(x1);',
          '            F.Y2Location := Brd.YOrigin + MMsToCoord(y1);',
          '            F.Rotation := 0;',
          '            F.Layer := eBottomLayer;',
          '            F.IsKeepout := True;',
          '            Brd.AddPCBObject(F);',
          '        End;',
          '    Finally',
          '        PCBServer.PostProcess;',
          '    End;',
          '    Brd.ViewManager_FullUpdate;',
          '    n := 0;',
          '    For k := 1 To %d Do' % n,
          '    Begin',
          '        If FillsAt(k) = 1 Then n := n + 1',
          "        Else Fail(KBox(k, x0, y0, x1, y1) + ' fill not found exactly once after adding');",
          '    End;',
          '    If NBad > 0 Then',
          "        ShowMessage('DO NOT SAVE: ' + IntToStr(NBad) + ' check(s) failed (' + IntToStr(n) + ' of %d fills found once). Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Report)" % n,
          '    Else',
          "        ShowMessage('X3KeepoutR3 OK: ' + IntToStr(n) + ' of %d Bottom keep-out fills added (%s). Check their restrictions in the ' +" % (
              n, ' + '.join(k.upper() for k, _ in areas)),
          "            'Properties panel, then Repour All, AsarSeriesRConn, DRC with Component Clearance, save.');",
          'End;', '']
    write(KEEP, '\n'.join(L))


def main():
    parts = json.load(open(os.path.join(HERE, 'parts.json')))
    plan = json.load(open(os.path.join(HERE, 'plan.json')))
    ko = json.load(open(os.path.join(HERE, 'keepouts.json')))
    bodies = json.load(open(os.path.join(HERE, 'work', 'bodies_measured.json')))
    assert 'moves' not in plan, 'the copper script must not move parts (PlaceX3Turn does)'
    emit_place(parts, bodies)
    emit_copper(parts, plan)
    emit_keepout(ko, parts)


if __name__ == '__main__':
    main()

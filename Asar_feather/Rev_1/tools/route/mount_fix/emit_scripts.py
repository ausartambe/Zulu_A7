"""Generate the three Altium scripts of the merged Level 1 mounting-hole fix PORTED TO REV 1 from this folder's plan
files (Rev 1 copy of Rev_2/tools/route/mount_fix/emit_scripts.py, made by work/port_emit.py: Rev_1 guards and
paths; Rev_1/tools/emit_copper.py already writes the Rev_1 guard, so (b) is not patched, only headed).

    python emit_scripts.py        (plain python; writes only the six script files in Rev_1/tools/)

  (a) tools/AsarMountPlace.pas + .PrjScr   from parts.json: PlaceMount moves / turns / flips every part by PAD TARGETS
  (b) tools/FeatherCopper_MountFix.pas + .PrjScr   from plan.json via tools/emit_copper.py (PlaceMountFix), then the
      board guard stays Rev_1 as emit_copper writes it, and a header is added
  (c) tools/AsarMountSilk.pas + .PrjScr    from silk.json: MoveMountSilk moves the free 'X1' legend and checks the
      component-owned silk that travelled with its part
Apply order: (a) PlaceMount, (b) PlaceMountFix, (c) MoveMountSilk; README.md has the full sequence.
Only API names that the proven Rev_1 scripts already use are written (pas_check.py verifies this)."""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, '..', '..'))
GUARD = '\\Rev_1\\Asar_feather.PrjPcb\\asar_feather.PcbDoc'
FOCUS = 'Asar_feather\\Rev_1\\Asar_feather.PrjPcb\\asar_feather.PcbDoc'
DATE = '2026-12-02'


def f4(v):
    return '%.4f' % v


def write(name, text):
    with open(os.path.join(TOOLS, name), 'w', newline='\n') as f:
        f.write(text)
    with open(os.path.join(TOOLS, name[:-4] + '.PrjScr'), 'w', newline='\n') as f:
        f.write('[Design]\nVersion=1.0\n\n[Document1]\nDocumentPath=%s\n' % name)
    print('wrote tools/%s + .PrjScr' % name)


def pstr(s):
    return "'" + s.replace("'", "''") + "'"


# ===================================================================================================== (a) parts
def emit_place(parts):
    flips = [p['ref'] for p in parts if p['from']['layer'] != p['to']['layer']]
    turns = [p['ref'] for p in parts if p['from']['rot'] != p['to']['rot'] and p['from']['layer'] == p['to']['layer']]
    L = ['{ AsarMountPlace.pas -- GENERATED %s by tools/route/mount_fix/emit_scripts.py from tools/route/mount_fix/parts.json;' % DATE,
         '  do not edit by hand. Level 1 mounting-hole fix, all four corners (tools/route/mount_fix/README.md), step (a) of 3.',
         '  PlaceMount places the %d parts of the merged plan by PAD TARGETS (AsarC11Place.pas / AsarLtcPlace3.pas pattern):' % len(parts),
         '  ' + ', '.join('%s (hole %s)' % (p['ref'], p['hole']) for p in parts) + '.',
         '  Flips to the Bottom: %s. Turns: %s.' % (', '.join(flips) or 'none', ', '.join(turns) or 'none'),
         '  Refuses with NOTHING changed unless Rev_1\\Asar_feather.PrjPcb\\asar_feather.PcbDoc is focused and every part is on',
         '  its plan side with exactly its plan pads, each at its plan FROM position within 0.005 mm on the FROM side.',
         '  Then, inside one PreProcess/PostProcess, each part is flipped if the plan says so, set to its plan rotation (the',
         '  other three quarter turns are tried only if the plan rotation does not line its two orientation pads up; the',
         '  report names any such part), translated so its anchor pad lands on its target, and NameOn/CommentOn are set',
         '  False (they are False on the board today). Component-owned silk (cathode dots, U4 outline and pin-1 dot, U10',
         '  pin-1 tick), hidden texts and 3D bodies move with their parts. Afterwards EVERY pad is checked at its TO position',
         '  within 0.005 mm and on its TO side; any pad off plan is listed: Undo (Ctrl+Z) if the count is not 0.',
         '  Copper is not touched: FeatherCopper_MountFix.pas (PlaceMountFix) follows, then AsarMountSilk.pas. }',
         '',
         'Var',
         '    Brd : IPCB_Board;',
         '    Report : String;',
         '    NBad, NDone : Integer;',
         '',
         'Function PadAt(D, PN : String; Var X, Y : Double; Var OnTop, OnBot : Boolean) : Integer;',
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
         '            OnTop := (P.Layer = eTopLayer);',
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
         'Procedure NeedSide(D : String; WantBot : Boolean; NPads : Integer);',
         'Var',
         '    C : IPCB_Component;',
         '    n : Integer;',
         'Begin',
         '    C := Brd.GetPcbComponentByRefDes(D);',
         '    If C = Nil Then',
         '    Begin',
         "        NBad := NBad + 1;",
         "        Report := Report + D + ' missing; ';",
         '        Exit;',
         '    End;',
         '    If WantBot And (C.Layer <> eBottomLayer) Then',
         '    Begin',
         '        NBad := NBad + 1;',
         "        Report := Report + D + ' is not on the Bottom; ';",
         '    End;',
         '    If (Not WantBot) And (C.Layer <> eTopLayer) Then',
         '    Begin',
         '        NBad := NBad + 1;',
         "        Report := Report + D + ' is not on the Top; ';",
         '    End;',
         '    n := NPadsOf(D);',
         '    If n <> NPads Then',
         '    Begin',
         '        NBad := NBad + 1;',
         "        Report := Report + D + ' has ' + IntToStr(n) + ' pads (plan ' + IntToStr(NPads) + '); ';",
         '    End;',
         'End;',
         '',
         'Procedure Check(D, PN : String; PX, PY : Double; WantBot : Boolean; What : String);',
         'Var',
         '    x, y : Double;',
         '    t, b : Boolean;',
         '    n : Integer;',
         'Begin',
         '    t := False;',
         '    b := False;',
         '    n := PadAt(D, PN, x, y, t, b);',
         '    If n <> 1 Then',
         '    Begin',
         '        NBad := NBad + 1;',
         "        Report := Report + What + ' ' + D + '-' + PN + ' found ' + IntToStr(n) + ' times; ';",
         '        Exit;',
         '    End;',
         '    If (Abs(x - PX) > 0.005) Or (Abs(y - PY) > 0.005) Or (WantBot And (Not b)) Or ((Not WantBot) And (Not t)) Then',
         '    Begin',
         '        NBad := NBad + 1;',
         "        Report := Report + What + ' ' + D + '-' + PN + ' at ' + FormatFloat('0.000', x) + ',' + FormatFloat('0.000', y);",
         "        If b Then Report := Report + ' Bottom';",
         "        If t Then Report := Report + ' Top';",
         "        Report := Report + ' (plan ' + FormatFloat('0.000', PX) + ',' + FormatFloat('0.000', PY) + '); ';",
         '    End;',
         'End;',
         '',
         'Procedure Place(D : String; ToBot : Boolean; Rot : Double; P1, P2 : String; X1, Y1, X2, Y2 : Double);',
         'Var',
         '    C : IPCB_Component;',
         '    k : Integer;',
         '    R, BestR, E, BestE : Double;',
         '    ax, ay, bx, by : Double;',
         '    t, b : Boolean;',
         'Begin',
         '    C := Brd.GetPcbComponentByRefDes(D);',
         '    If C = Nil Then',
         '    Begin',
         '        NBad := NBad + 1;',
         "        Report := Report + D + ' missing; ';",
         '        Exit;',
         '    End;',
         '    If ToBot And (C.Layer <> eBottomLayer) Then',
         '    Begin',
         '        C.BeginModify;',
         '        C.Layer := eBottomLayer;',
         '        C.EndModify;',
         '    End;',
         '    If (Not ToBot) And (C.Layer <> eTopLayer) Then',
         '    Begin',
         '        C.BeginModify;',
         '        C.Layer := eTopLayer;',
         '        C.EndModify;',
         '    End;',
         '    If Abs(C.Rotation - Rot) > 0.01 Then',
         '    Begin',
         '        C.BeginModify;',
         '        C.Rotation := Rot;',
         '        C.EndModify;',
         '    End;',
         '    BestR := Rot;',
         '    BestE := 1000;',
         '    If (PadAt(D, P1, ax, ay, t, b) = 1) And (PadAt(D, P2, bx, by, t, b) = 1) Then',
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
         '            If (PadAt(D, P1, ax, ay, t, b) = 1) And (PadAt(D, P2, bx, by, t, b) = 1) Then',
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
         "        Report := Report + D + ' plan rotation ' + FormatFloat('0', Rot) + ' did not line up ' + P1 + '-' + P2 + ', used ' + FormatFloat('0', BestR) + '; ';",
         '    End;',
         '    If PadAt(D, P1, ax, ay, t, b) <> 1 Then',
         '    Begin',
         '        NBad := NBad + 1;',
         "        Report := Report + D + '-' + P1 + ' not found after the turn; ';",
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
         'Procedure PlaceMount;',
         'Var',
         '    Doc : IDocument;',
         'Begin',
         '    Doc := GetWorkspace.DM_FocusedDocument;',
         '    If (Doc = Nil) Or (Pos(%s, Doc.DM_FullPath) = 0) Then' % pstr(GUARD),
         '    Begin',
         "        ShowMessage('Refusing: focus %s first; nothing changed.');" % FOCUS.replace("'", "''"),
         '        Exit;',
         '    End;',
         '    Brd := PCBServer.GetCurrentPCBBoard;',
         "    If Brd = Nil Then Begin ShowMessage('Refusing: no PCB is focused; nothing changed.'); Exit; End;",
         '    If Pos(%s, Brd.FileName) = 0 Then' % pstr(GUARD),
         '    Begin',
         "        ShowMessage('Refusing: the current PCB is not %s; nothing changed.');" % FOCUS,
         '        Exit;',
         '    End;',
         "    Report := '';",
         '    NBad := 0;',
         '    NDone := 0;',
         '    { guard: every part on its FROM side with its plan pads, every pad at its FROM position }']
    for p in parts:
        bot = 'True' if p['from']['layer'] == 'Bottom' else 'False'
        L.append("    NeedSide('%s', %s, %d);" % (p['ref'], bot, len(p['from']['pads'])))
        for pn, (x, y) in p['from']['pads'].items():
            L.append("    Check('%s', '%s', %s, %s, %s, 'FROM');" % (p['ref'], pn, f4(x), f4(y), bot))
    L += ['    If NBad > 0 Then',
          '    Begin',
          "        ShowMessage('Refusing, nothing changed (' + IntToStr(NBad) + ' problems): ' + Report);",
          '        Exit;',
          '    End;',
          '    PCBServer.PreProcess;']
    for p in parts:
        a, b = p['orient_pads']
        t = p['to']['pads']
        L.append("    Place('%s', %s, %.1f, '%s', '%s', %s, %s, %s, %s);" % (
            p['ref'], 'True' if p['to']['layer'] == 'Bottom' else 'False', p['to']['rot'], a, b,
            f4(t[a][0]), f4(t[a][1]), f4(t[b][0]), f4(t[b][1])))
    L += ['    PCBServer.PostProcess;',
          '    { check: every pad at its TO position and on its TO side }']
    for p in parts:
        bot = 'True' if p['to']['layer'] == 'Bottom' else 'False'
        for pn, (x, y) in p['to']['pads'].items():
            L.append("    Check('%s', '%s', %s, %s, %s, 'TO');" % (p['ref'], pn, f4(x), f4(y), bot))
    npads = sum(len(p['to']['pads']) for p in parts)
    L += ['    Brd.ViewManager_FullUpdate;',
          "    ShowMessage('PlaceMount: placed ' + IntToStr(NDone) + ' of %d parts (%d pads checked). Pads off plan: ' + IntToStr(NBad) + '. ' + Report +" % (len(parts), npads),
          "        'Undo if that is not 0; else run PlaceMountFix (FeatherCopper_MountFix.pas).');",
          'End;', '']
    write('AsarMountPlace.pas', '\n'.join(L))


# ===================================================================================================== (b) copper
def emit_copper():
    r = subprocess.run([sys.executable, '-B', os.path.join(TOOLS, 'emit_copper.py'), os.path.join(HERE, 'plan.json'),
                        'MountFix'], cwd=TOOLS, capture_output=True, text=True)
    print(r.stdout.strip(), r.stderr.strip())
    assert r.returncode == 0
    path = os.path.join(TOOLS, 'FeatherCopper_MountFix.pas')
    s = open(path).read()
    old_pos = "Pos('\\Rev_1\\Asar_feather.PrjPcb\\asar_feather.PcbDoc', Doc.DM_FullPath)"
    old_msg = "focus Asar_feather\\Rev_1\\Asar_feather.PrjPcb\\asar_feather.PcbDoc first."
    assert s.count(old_pos) == 1 and s.count(old_msg) == 1, 'emit_copper guard text changed'
    assert 'Rev_2' not in s                  # Rev_1/tools/emit_copper.py writes the Rev_1 guard: kept as it is
    head = ('{ mount_fix (Level 1 mounting-hole fix, all four corners, step (b) of 3): generated by tools/emit_copper.py from\n'
            '  tools/route/mount_fix/plan.json by tools/route/mount_fix/emit_scripts.py; board guard Rev_1 as emitted.\n'
            '  Run AFTER PlaceMount (AsarMountPlace.pas) has placed the parts; no part moves here. Then MoveMountSilk\n'
            '  (AsarMountSilk.pas), Repour All, RebuildConnections (AsarRebuildConn.pas), DRC, save. }\n')
    with open(path, 'w', newline='\n') as f:
        f.write(head + s)
    print('headed tools/FeatherCopper_MountFix.pas (guard Rev_1 as emitted)')


# ===================================================================================================== (c) silk
def emit_silk(silk):
    moves = [s for s in silk if s['op'] == 'move']
    free = [s for s in moves if s['owner'] is None]
    owned = [s for s in moves if s['owner'] is not None]
    assert all(s['kind'] == 'text' and s['layer'] == 'Top Overlay' for s in free), 'only free Top texts are scripted'
    assert all(s['kind'] in ('arc', 'track') and s['layer'] == 'Top Overlay' for s in owned)
    L = ['{ AsarMountSilk.pas -- GENERATED %s by tools/route/mount_fix/emit_scripts.py from tools/route/mount_fix/silk.json;' % DATE,
         '  do not edit by hand. Level 1 mounting-hole fix, all four corners, step (c) of 3 (after PlaceMount and PlaceMountFix).',
         '  MoveMountSilk moves the free Top Overlay legend%s: %s.' % ('s' if len(free) > 1 else '', '; '.join(
             "'%s' (%.3f, %.3f) -> (%.3f, %.3f), hole %s" % (s['old']['text'], s['old']['x'], s['old']['y'], s['new']['x'],
                                                             s['new']['y'], s['hole']) for s in free)),
         '  The %d component-owned primitives in silk.json (cathode dots, U4 outline and pin-1 dot, U10 pin-1 tick) moved' % len(owned),
         '  with their parts in PlaceMount; this script only checks them. Refuses with NOTHING changed unless the Rev_1',
         '  board is focused, every free text is found exactly once at its OLD place (text, size, stroke, rotation) and not',
         '  yet at its NEW place, and every owned primitive is found exactly once at its NEW place and no longer at its OLD',
         '  place (i.e. PlaceMount has run). Designators and comments of the moved parts stay hidden (NameOn/CommentOn False).',
         '  Then Repour All, RebuildConnections (AsarRebuildConn.pas), DRC, save. }',
         '',
         'Var',
         '    Brd : IPCB_Board;',
         '    Found : IPCB_Text;',
         '    Report : String;',
         '    NBad : Integer;',
         '',
         'Function FreeTexts(Txt : String; X, Y, H, W, Rot : Double) : Integer;',
         'Var',
         '    It : IPCB_BoardIterator;',
         '    T  : IPCB_Text;',
         'Begin',
         '    Result := 0;',
         '    Found := Nil;',
         '    It := Brd.BoardIterator_Create;',
         '    It.AddFilter_ObjectSet(MkSet(eTextObject));',
         '    It.AddFilter_LayerSet(MkSet(eTopOverlay));',
         '    It.AddFilter_Method(eProcessAll);',
         '    T := It.FirstPCBObject;',
         '    While T <> Nil Do',
         '    Begin',
         '        If (Not T.InComponent) And (T.Text = Txt) And (Abs(CoordToMMs(T.XLocation - Brd.XOrigin) - X) < 0.005) And',
         '           (Abs(CoordToMMs(T.YLocation - Brd.YOrigin) - Y) < 0.005) And (Abs(CoordToMMs(T.Size) - H) < 0.005) And',
         '           (Abs(CoordToMMs(T.Width) - W) < 0.005) And (Abs(T.Rotation - Rot) < 0.01) Then',
         '        Begin',
         '            Result := Result + 1;',
         '            Found := T;',
         '        End;',
         '        T := It.NextPCBObject;',
         '    End;',
         '    Brd.BoardIterator_Destroy(It);',
         'End;',
         '',
         'Function OwnedArcs(D : String; X, Y, R, W : Double) : Integer;',
         'Var',
         '    C  : IPCB_Component;',
         '    GI : IPCB_GroupIterator;',
         '    O  : IPCB_Primitive;',
         'Begin',
         '    Result := -1;',
         '    C := Brd.GetPcbComponentByRefDes(D);',
         '    If C = Nil Then Exit;',
         '    Result := 0;',
         '    GI := C.GroupIterator_Create;',
         '    GI.AddFilter_ObjectSet(MkSet(eArcObject));',
         '    O := GI.FirstPCBObject;',
         '    While O <> Nil Do',
         '    Begin',
         '        If (O.Layer = eTopOverlay) And (Abs(CoordToMMs(O.XCenter - Brd.XOrigin) - X) < 0.005) And',
         '           (Abs(CoordToMMs(O.YCenter - Brd.YOrigin) - Y) < 0.005) And (Abs(CoordToMMs(O.Radius) - R) < 0.005) And',
         '           (Abs(CoordToMMs(O.LineWidth) - W) < 0.005) Then Result := Result + 1;',
         '        O := GI.NextPCBObject;',
         '    End;',
         '    C.GroupIterator_Destroy(GI);',
         'End;',
         '',
         'Function OwnedTracks(D : String; X1, Y1, X2, Y2, W : Double) : Integer;',
         'Var',
         '    C  : IPCB_Component;',
         '    GI : IPCB_GroupIterator;',
         '    O  : IPCB_Primitive;',
         '    ax, ay, bx, by : Double;',
         'Begin',
         '    Result := -1;',
         '    C := Brd.GetPcbComponentByRefDes(D);',
         '    If C = Nil Then Exit;',
         '    Result := 0;',
         '    GI := C.GroupIterator_Create;',
         '    GI.AddFilter_ObjectSet(MkSet(eTrackObject));',
         '    O := GI.FirstPCBObject;',
         '    While O <> Nil Do',
         '    Begin',
         '        If O.Layer = eTopOverlay Then',
         '        Begin',
         '            ax := CoordToMMs(O.X1 - Brd.XOrigin);',
         '            ay := CoordToMMs(O.Y1 - Brd.YOrigin);',
         '            bx := CoordToMMs(O.X2 - Brd.XOrigin);',
         '            by := CoordToMMs(O.Y2 - Brd.YOrigin);',
         '            If (Abs(CoordToMMs(O.Width) - W) < 0.005) And',
         '               (((Abs(ax - X1) < 0.005) And (Abs(ay - Y1) < 0.005) And (Abs(bx - X2) < 0.005) And (Abs(by - Y2) < 0.005)) Or',
         '                ((Abs(ax - X2) < 0.005) And (Abs(ay - Y2) < 0.005) And (Abs(bx - X1) < 0.005) And (Abs(by - Y1) < 0.005))) Then',
         '                Result := Result + 1;',
         '        End;',
         '        O := GI.NextPCBObject;',
         '    End;',
         '    C.GroupIterator_Destroy(GI);',
         'End;',
         '',
         'Procedure Want(n, Need : Integer; What : String);',
         'Begin',
         '    If n <> Need Then',
         '    Begin',
         '        NBad := NBad + 1;',
         "        Report := Report + What + ' found ' + IntToStr(n) + ' times (want ' + IntToStr(Need) + '); ';",
         '    End;',
         'End;',
         '',
         'Procedure MoveMountSilk;',
         'Var',
         '    Doc : IDocument;',
         '    R : TCoordRect;',
         '    S : String;',
         'Begin',
         '    Doc := GetWorkspace.DM_FocusedDocument;',
         '    If (Doc = Nil) Or (Pos(%s, Doc.DM_FullPath) = 0) Then' % pstr(GUARD),
         '    Begin',
         "        ShowMessage('Refusing: focus %s first; nothing changed.');" % FOCUS,
         '        Exit;',
         '    End;',
         '    Brd := PCBServer.GetCurrentPCBBoard;',
         "    If Brd = Nil Then Begin ShowMessage('Refusing: no PCB is focused; nothing changed.'); Exit; End;",
         '    If Pos(%s, Brd.FileName) = 0 Then' % pstr(GUARD),
         '    Begin',
         "        ShowMessage('Refusing: the current PCB is not %s; nothing changed.');" % FOCUS,
         '        Exit;',
         '    End;',
         "    Report := '';",
         '    NBad := 0;',
         '    { owned silk: moved with its part by PlaceMount (new place exactly once, old place empty) }']
    for s in owned:
        o, n = s['old'], s['new']
        if s['kind'] == 'arc':
            L.append("    Want(OwnedArcs('%s', %s, %s, %s, %s), 1, '%s dot at new (%.3f,%.3f)');" % (
                s['owner'], f4(n['x']), f4(n['y']), f4(n['r']), f4(n['w']), s['owner'], n['x'], n['y']))
            L.append("    Want(OwnedArcs('%s', %s, %s, %s, %s), 0, '%s dot still at old (%.3f,%.3f)');" % (
                s['owner'], f4(o['x']), f4(o['y']), f4(o['r']), f4(o['w']), s['owner'], o['x'], o['y']))
        else:
            L.append("    Want(OwnedTracks('%s', %s, %s, %s, %s, %s), 1, '%s line at new (%.3f,%.3f)-(%.3f,%.3f)');" % (
                s['owner'], f4(n['x1']), f4(n['y1']), f4(n['x2']), f4(n['y2']), f4(n['w']), s['owner'], n['x1'], n['y1'], n['x2'], n['y2']))
            L.append("    Want(OwnedTracks('%s', %s, %s, %s, %s, %s), 0, '%s line still at old (%.3f,%.3f)-(%.3f,%.3f)');" % (
                s['owner'], f4(o['x1']), f4(o['y1']), f4(o['x2']), f4(o['y2']), f4(o['w']), s['owner'], o['x1'], o['y1'], o['x2'], o['y2']))
    L.append('    { free texts: old place exactly once, new place empty }')
    for s in free:
        o, n = s['old'], s['new']
        L.append("    Want(FreeTexts(%s, %s, %s, %s, %s, %.1f), 0, 'free %s already at new (%.3f,%.3f)');" % (
            pstr(o['text']), f4(n['x']), f4(n['y']), f4(o['h']), f4(o['stroke']), o['rot'], o['text'], n['x'], n['y']))
        L.append("    Want(FreeTexts(%s, %s, %s, %s, %s, %.1f), 1, 'free %s at old (%.3f,%.3f)');" % (
            pstr(o['text']), f4(o['x']), f4(o['y']), f4(o['h']), f4(o['stroke']), o['rot'], o['text'], o['x'], o['y']))
    L += ['    If NBad > 0 Then',
          '    Begin',
          "        ShowMessage('Refusing, nothing changed (' + IntToStr(NBad) + ' problems): ' + Report);",
          '        Exit;',
          '    End;',
          "    S := '';"]
    for s in free:
        o, n = s['old'], s['new']
        L += ["    FreeTexts(%s, %s, %s, %s, %s, %.1f);" % (pstr(o['text']), f4(o['x']), f4(o['y']), f4(o['h']), f4(o['stroke']), o['rot']),
              '    PCBServer.PreProcess;',
              '    Found.BeginModify;',
              '    Found.XLocation := Brd.XOrigin + MMsToCoord(%s);' % f4(n['x']),
              '    Found.YLocation := Brd.YOrigin + MMsToCoord(%s);' % f4(n['y']),
              '    Found.EndModify;',
              '    PCBServer.PostProcess;',
              "    Want(FreeTexts(%s, %s, %s, %s, %s, %.1f), 1, 'free %s at new after the move');" % (
                  pstr(o['text']), f4(n['x']), f4(n['y']), f4(o['h']), f4(o['stroke']), o['rot'], o['text']),
              "    Want(FreeTexts(%s, %s, %s, %s, %s, %.1f), 0, 'free %s at old after the move');" % (
                  pstr(o['text']), f4(o['x']), f4(o['y']), f4(o['h']), f4(o['stroke']), o['rot'], o['text']),
              "    FreeTexts(%s, %s, %s, %s, %s, %.1f);" % (pstr(o['text']), f4(n['x']), f4(n['y']), f4(o['h']), f4(o['stroke']), o['rot']),
              '    If Found <> Nil Then',
              '    Begin',
              '        R := Found.BoundingRectangle;',
              "        S := S + Found.Text + ' box x ' + FormatFloat('0.000', CoordToMMs(R.Left - Brd.XOrigin)) + '..' + FormatFloat('0.000', CoordToMMs(R.Right - Brd.XOrigin)) +",
              "             ' y ' + FormatFloat('0.000', CoordToMMs(R.Bottom - Brd.YOrigin)) + '..' + FormatFloat('0.000', CoordToMMs(R.Top - Brd.YOrigin)) + '; ';",
              '    End;']
    L += ['    Brd.ViewManager_FullUpdate;',
          "    ShowMessage('MoveMountSilk: moved %d free text(s); %d owned primitives checked. ' + S + 'Problems after the move: ' + IntToStr(NBad) + ' ' + Report +" % (len(free), len(owned)),
          "        'Undo if that is not 0; else Repour All, RebuildConnections, DRC, save.');",
          'End;', '']
    write('AsarMountSilk.pas', '\n'.join(L))


def main():
    parts = json.load(open(os.path.join(HERE, 'parts.json')))
    plan = json.load(open(os.path.join(HERE, 'plan.json')))
    silk = json.load(open(os.path.join(HERE, 'silk.json')))
    assert 'moves' not in plan, 'the copper script must not move parts (PlaceMount does)'
    emit_place(parts)
    emit_copper()
    emit_silk(silk)


if __name__ == '__main__':
    main()

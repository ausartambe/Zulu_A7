"""pascal_r6.py -- DelphiScript building blocks for the Rev 6 scripts.  Imported by part_*.py; writes nothing.

Routines that already ran in Altium are not retyped: they are cut out of the emitted Rev 5 scripts in Rev_6/tools (PROVEN), and only the
board path changes (Rev_5 -> Rev_6).  NEW holds the few routines written for this job; they use no API name that PROVEN or the Asar
Rev 3 scripts of the same socket change do not use (pas_check_r6.py).

Traps this file answers for: an undeclared name is fatal (Try / Except never runs), a pad net survives a save only with
Net.AddPCBObject, InNet('No Net') matches nothing, a script run from Run Script has no parameters, string literals stay under 255
characters, no literal backslash (Chr(92)).
"""
import os
import re

import plan_r6 as R

GENERATED = '2026-12-16'                                             # fixed, so that two runs give the same bytes
PROVEN = ('FabBCopper_Rev5NE.pas', 'FabB5N_Place.pas', 'FabB5N_Check.pas', 'FabB5_Title.pas')
LY = {'Top Layer': 'eTopLayer', 'L2-GND': 'eMidLayer3', 'L3-SIG': 'eMidLayer1', 'L4-SIG': 'eMidLayer2', 'L5-VCC3V3': 'eMidLayer4', 'Bottom Layer': 'eBottomLayer'}
OVL = {33: 'eTopOverlay', 34: 'eBottomOverlay'}
GUARD = ['TargetPath', 'EndsWithTarget', 'GuardBoard']
BASIC = ['Fail', 'RotOff', 'FmtXY', 'MX', 'MY', 'FindPad', 'PadNameCount', 'PadCount', 'NetOf', 'PadOk', 'PrePad']
VARS = """Var
    Brd    : IPCB_Board;
    Bad    : String;
    NBad   : Integer;
    NPadOk : Integer;
    Info   : String;
"""

NEW = {
    # ------------------------------------------------------------------------------------------------ FabB6_Place
    'SetPadNet': """{ pad PName of part Ref goes on net G; without Net.AddPCBObject the net is lost at the next save }
Procedure SetPadNet(Ref, PName : String; G : IPCB_Net);
Var
    C : IPCB_Component;
    P : IPCB_Pad;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    P := FindPad(C, PName);
    If (P = Nil) Or (G = Nil) Then Begin Fail('after: ' + Ref + '-' + PName + ' or its net is missing'); Exit; End;
    P.BeginModify;
    P.Net := G;
    P.EndModify;
    G.AddPCBObject(P);
End;
""",
    'MouthOk': """{ X3: every pad on the Top copper, the card mouth WEST (contacts 1-8 at smaller X than G3 and G4), pad 1 south of pad 8 }
Procedure MouthOk(Stage : String);
Var
    C  : IPCB_Component;
    It : IPCB_GroupIterator;
    P, P1, P8, G3, G4 : IPCB_Pad;
    xc : Double;
    nt : Integer;
Begin
    C := Brd.GetPcbComponentByRefDes('X3');
    If C = Nil Then Begin Fail(Stage + ': X3 is not on the board'); Exit; End;
    nt := 0;
    xc := -1000;
    It := C.GroupIterator_Create;
    It.AddFilter_ObjectSet(MkSet(ePadObject));
    P := It.FirstPCBObject;
    While P <> Nil Do
    Begin
        If P.Layer = eTopLayer Then nt := nt + 1;
        If Length(P.Name) = 1 Then
        Begin
            If (P.Name <> 'A') And (P.Name <> 'B') And (MX(P.X) > xc) Then xc := MX(P.X);
        End;
        P := It.NextPCBObject;
    End;
    C.GroupIterator_Destroy(It);
    If nt <> 14 Then Fail(Stage + ': ' + IntToStr(nt) + ' of 14 pads of X3 are on the Top Layer');
    P1 := FindPad(C, '1');
    P8 := FindPad(C, '8');
    G3 := FindPad(C, 'G3');
    G4 := FindPad(C, 'G4');
    If (P1 = Nil) Or (P8 = Nil) Or (G3 = Nil) Or (G4 = Nil) Then Begin Fail(Stage + ': X3 lacks pad 1, 8, G3 or G4'); Exit; End;
    If (xc > MX(G3.X) - 5) Or (xc > MX(G4.X) - 5) Then Fail(Stage + ': the card mouth of X3 is not WEST');
    If MY(P1.Y) > MY(P8.Y) - 5 Then Fail(Stage + ': X3 pad 1 is not south of pad 8 (mirrored or turned the wrong way)');
End;
""",
    'TextOk': """{ free texts Txt on Lay: NWant in all, NHere of them at (X, Y) / Rot }
Procedure TextOk(Lay : TLayer; Txt : String; X, Y, Rot : Double; NWant, NHere : Integer; Stage : String);
Var
    O : IPCB_Text;
    na, nall : Integer;
Begin
    O := FreeText(Lay, Txt, X, Y, Rot, 0.002, na, nall);
    If (na <> NHere) Or (nall <> NWant) Then
        Fail(Stage + ': free text "' + Txt + '": ' + IntToStr(nall) + ' on the layer (expected ' + IntToStr(NWant) + '), ' + IntToStr(na) + ' at ' + FmtXY(X, Y) +
             ' (expected ' + IntToStr(NHere) + ')');
End;
""",
    'MoveText': """{ the free text Txt on Lay at (X0, Y0) / Rot goes to (X1, Y1): anchor only }
Procedure MoveText(Lay : TLayer; Txt : String; X0, Y0, Rot, X1, Y1 : Double);
Var
    O : IPCB_Text;
    na, nall : Integer;
Begin
    O := FreeText(Lay, Txt, X0, Y0, Rot, 0.002, na, nall);
    If O = Nil Then Begin Fail('after: free text "' + Txt + '" was not at ' + FmtXY(X0, Y0)); Exit; End;
    O.BeginModify;
    O.XLocation := Brd.XOrigin + MMsToCoord(X1);
    O.YLocation := Brd.YOrigin + MMsToCoord(Y1);
    O.EndModify;
    O.GraphicallyInvalidate;
End;
""",
    # ------------------------------------------------------------------------------------------------ FabB6_Copper
    'Expect': """{ how often key S has to be found: once when it is in the sorted list L, plus once for every entry in the list X of identical copies }
Function Expect(L, X : TStringList; S : String) : Integer;
Begin
    Result := CountOf(X, S);
    If L.IndexOf(S) >= 0 Then Result := Result + 1;
End;
""",
    'Scan': """{ every track and via once: keys that are to go are collected in FT (and the objects in Kill / KillV), keys that are to come in FA }
Procedure Scan;
Var
    It : IPCB_BoardIterator;
    K  : IPCB_Track;
    KV : IPCB_Via;
    s  : String;
Begin
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTrackObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    K := It.FirstPCBObject;
    While K <> Nil Do
    Begin
        If (LN(K.Layer) <> '?') And (Not K.InComponent) Then
        Begin
            s := TrackKey(K);
            If RT.IndexOf(s) >= 0 Then
            Begin
                Kill.Add(K);
                FT.Add(s);
            End;
            If AT.IndexOf(s) >= 0 Then FA.Add(s);
        End;
        K := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eViaObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    KV := It.FirstPCBObject;
    While KV <> Nil Do
    Begin
        s := ViaKey(KV);
        If RV.IndexOf(s) >= 0 Then
        Begin
            KillV.Add(KV);
            FT.Add(s);
        End;
        If AV.IndexOf(s) >= 0 Then FA.Add(s);
        KV := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;
""",
    'CountsBefore': """{ before: each removal key is found exactly as often as the plan lists it; an added key is absent, or it is one of the removed ones }
Procedure CountsBefore(L, X : TStringList);
Var
    i, n, w : Integer;
Begin
    For i := 0 To L.Count - 1 Do
    Begin
        n := CountOf(FT, L.Strings[i]);
        w := Expect(L, X, L.Strings[i]);
        If n <> w Then Fail('before: found ' + IntToStr(n) + ' times, expected ' + IntToStr(w) + ': ' + L.Strings[i]);
    End;
End;
""",
    'AbsentBefore': """Procedure AbsentBefore(A, L : TStringList);
Var
    i : Integer;
Begin
    For i := 0 To A.Count - 1 Do
        If (CountOf(FA, A.Strings[i]) > 0) And (L.IndexOf(A.Strings[i]) < 0) Then Fail('before: already on the board: ' + A.Strings[i]);
End;
""",
    'CountsAfter': """{ after: each added key is there exactly once; a removed key is gone, unless the plan adds the same object again }
Procedure CountsAfter(A, L : TStringList);
Var
    i, n : Integer;
Begin
    For i := 0 To A.Count - 1 Do
    Begin
        n := CountOf(FA, A.Strings[i]);
        If n <> 1 Then Fail('after: added key found ' + IntToStr(n) + ' times: ' + A.Strings[i]);
    End;
    For i := 0 To L.Count - 1 Do
        If (CountOf(FT, L.Strings[i]) > 0) And (A.IndexOf(L.Strings[i]) < 0) Then Fail('after: still on the board: ' + L.Strings[i]);
End;
""",
    # ------------------------------------------------------------------------------------------------ FabB6_Keepout
    'NearBox': """{ True when the rectangle (a0, b0, a1, b1) grown by r comes closer than the limit to box k (no Sqrt needed) }
Function NearBox(k : Integer; a0, b0, a1, b1, r : Double) : Boolean;
Var
    x0, y0, x1, y1, dx, dy, lim : Double;
    nm : String;
Begin
    nm := KBox(k, x0, y0, x1, y1);
    dx := 0;
    If x0 - a1 > dx Then dx := x0 - a1;
    If a0 - x1 > dx Then dx := a0 - x1;
    dy := 0;
    If y0 - b1 > dy Then dy := y0 - b1;
    If b0 - y1 > dy Then dy := b0 - y1;
    lim := 0.0890 + r;
    Result := (dx * dx + dy * dy) < lim * lim;
End;
""",
    'TrackNear': """{ a round-ended track of half-width r from (x1, y1) to (x2, y2), sampled every 0.02 mm or closer }
Function TrackNear(k : Integer; x1, y1, x2, y2, r : Double) : Boolean;
Var
    n, i : Integer;
    x, y : Double;
Begin
    n := Round((Abs(x2 - x1) + Abs(y2 - y1)) / 0.02) + 1;
    Result := False;
    For i := 0 To n Do
    Begin
        x := x1 + (x2 - x1) * i / n;
        y := y1 + (y2 - y1) * i / n;
        If NearBox(k, x, y, x, y, r) Then Result := True;
    End;
End;
""",
    'NN': """Function NN(O : IPCB_Primitive) : String;
Begin
    Result := '';
    If O.Net <> Nil Then Result := O.Net.Name;
End;
""",
    'CheckCopper': """{ every Top copper object against every new fill; a track is sampled only when its box is near }
Procedure CheckCopper;
Var
    own : Boolean;
    It : IPCB_BoardIterator;
    O  : IPCB_Primitive;
    Rc : TCoordRect;
    k  : Integer;
    hit : Boolean;
    x0, y0, x1, y1 : Double;
    what : String;
Begin
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTrackObject, eArcObject, eFillObject, eRegionObject, eViaObject, ePadObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    O := It.FirstPCBObject;
    While O <> Nil Do
    Begin
        For k := 1 To @NEW@ Do
        Begin
            hit := False;
            what := '';
            If O.ObjectId = eTrackObject Then
            Begin
                If (O.Layer = eTopLayer) And (Not O.IsKeepout) Then
                Begin
                    Rc := O.BoundingRectangle;
                    If NearBox(k, CoordToMMs(Rc.Left - Brd.XOrigin), CoordToMMs(Rc.Bottom - Brd.YOrigin),
                               CoordToMMs(Rc.Right - Brd.XOrigin), CoordToMMs(Rc.Top - Brd.YOrigin), 0) Then
                        hit := TrackNear(k, CoordToMMs(O.X1 - Brd.XOrigin), CoordToMMs(O.Y1 - Brd.YOrigin),
                                         CoordToMMs(O.X2 - Brd.XOrigin), CoordToMMs(O.Y2 - Brd.YOrigin), CoordToMMs(O.Width) / 2);
                    what := 'track';
                End;
            End
            Else If O.ObjectId = eViaObject Then
            Begin
                If O.LowLayer = eTopLayer Then
                Begin
                    x0 := CoordToMMs(O.X - Brd.XOrigin);
                    y0 := CoordToMMs(O.Y - Brd.YOrigin);
                    hit := NearBox(k, x0, y0, x0, y0, CoordToMMs(O.Size) / 2);
                    what := 'via ' + FmtXY(x0, y0);
                End;
            End
            Else If (O.Layer = eTopLayer) Or ((O.ObjectId = ePadObject) And (O.Layer = eMultiLayer)) Then
            Begin
                own := False;
                If O.InComponent Then
                    If (O.Component.Name.Text = 'X3')@EXEMPT@ Then own := True;
                If (Not O.IsKeepout) And (Not O.InPolygon) And (Not own) Then
                Begin
                    Rc := O.BoundingRectangle;
                    hit := NearBox(k, CoordToMMs(Rc.Left - Brd.XOrigin), CoordToMMs(Rc.Bottom - Brd.YOrigin),
                                   CoordToMMs(Rc.Right - Brd.XOrigin), CoordToMMs(Rc.Top - Brd.YOrigin), 0);
                    what := 'object kind ' + IntToStr(O.ObjectId);
                End;
            End;
            If hit Then
                Fail('before: ' + what + ' ' + NN(O) + ' closer than 0.089 mm to ' + KBox(k, x0, y0, x1, y1));
        End;
        O := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;
""",
    'FillAt': """{ the Top keep-out fill on box k within 0.002 mm, Nil unless exactly one.  NKeep = keep-out fills on the board, of parts too, NOther = all
  other fills (the paste windows of U2, only counted).  InComponent is not read here: no script has used it on an IPCB_Fill yet }
Function FillAt(k : Integer) : IPCB_Fill;
Var
    It : IPCB_BoardIterator;
    F  : IPCB_Fill;
    x0, y0, x1, y1, t, a0, b0, a1, b1 : Double;
    nm : String;
    hits : Integer;
Begin
    Result := Nil;
    hits := 0;
    NKeep := 0;
    NOther := 0;
    nm := KBox(k, a0, b0, a1, b1);
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eFillObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    F := It.FirstPCBObject;
    While F <> Nil Do
    Begin
        If F.IsKeepout Then NKeep := NKeep + 1 Else NOther := NOther + 1;
        If F.IsKeepout And (F.Layer = eTopLayer) Then
        Begin
            x0 := CoordToMMs(F.X1Location - Brd.XOrigin);
            y0 := CoordToMMs(F.Y1Location - Brd.YOrigin);
            x1 := CoordToMMs(F.X2Location - Brd.XOrigin);
            y1 := CoordToMMs(F.Y2Location - Brd.YOrigin);
            If x0 > x1 Then Begin t := x0; x0 := x1; x1 := t; End;
            If y0 > y1 Then Begin t := y0; y0 := y1; y1 := t; End;
            If (Abs(x0 - a0) < 0.002) And (Abs(y0 - b0) < 0.002) And (Abs(x1 - a1) < 0.002) And (Abs(y1 - b1) < 0.002) Then
            Begin
                hits := hits + 1;
                Result := F;
            End;
        End;
        F := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    If hits <> 1 Then Result := Nil;
End;
""",
}


def proven():
    """{routine: its text with the comment above it}, from the emitted Rev 5 scripts, board path on Rev 6"""
    out = {}
    for f in PROVEN:
        with open(os.path.join(R.TOOLS, f), encoding='ascii') as h:
            s = h.read().replace('\r\n', '\n')
        for m in re.finditer(r'(?ms)^((?:\{[^}]*\}\n)?)((?:Function|Procedure) (\w+).*?^End;\n)', s):
            t = m.group(1) + m.group(2)
            t = t.replace("'Rev_1_4'", "'Rev_1_5'").replace('not the Rev 5 board', 'not the Rev 6 board')
            out.setdefault(m.group(3), t)
    return out


def q(s):
    """a Pascal string literal; long ones are broken up"""
    s = s.replace("'", "''")
    cut = []
    while len(s) > 180:
        i = s.rfind(' ', 0, 180) + 1 or 180
        cut.append(s[:i])
        s = s[i:]
    return ' + '.join("'%s'" % c for c in cut + [s])


def script(name, proc, head, vars_, names, main):
    """the whole .pas text: header comment, globals, the named routines in order, the main procedure"""
    lib = proven()
    text = ['{ %s.pas -- GENERATED %s by tools/route/x3_molex/altium/emit_all.py; do not edit by hand.' % (name, GENERATED)]
    text += ['  ' + x for x in head]
    text[-1] += '  Procedure %s. }' % proc
    out = '\n'.join(text) + '\n\n' + vars_ + '\n'
    for n in names:
        if isinstance(n, tuple):                                      # (name, text): routines made for this plan
            out += n[1] + '\n'
        else:
            assert (n in NEW) != (n in lib), 'routine %s: not found, or found in both places' % n
            out += (NEW.get(n) or lib[n]) + '\n'
    return out + main


def chunks(name, lines, per=100):
    """LoadRT1 .. LoadRTn + LoadRTAll: one long procedure is cut into short ones; -> ([(name, text)], name of the last)"""
    parts = [lines[i:i + per] for i in range(0, len(lines), per)] or [[]]
    out = []
    for i, p in enumerate(parts):
        out.append(('%s%d' % (name, i + 1), 'Procedure %s%d;\nBegin\n%sEnd;\n' % (name, i + 1, ''.join('    %s\n' % x for x in p))))
    out.append((name + 'All', 'Procedure %sAll;\nBegin\n%sEnd;\n' % (name, ''.join('    %s;\n' % n for n, _ in out))))
    return out


def refuse(proc, free=''):
    return """    If NBad > 0 Then
    Begin
%s        ShowMessage('Refusing (%s): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad + #13#10 + Info);
        Exit;
    End;
""" % (free, proc)


def finish(proc, ok):
    return """    If NBad > 0 Then
        ShowMessage('DO NOT SAVE (%s): ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad + #13#10 + Info)
    Else
        ShowMessage('%s OK: ' + %s);
End;
""" % (proc, proc, ok)


def start(proc, locals_):
    return """Procedure %s;
Var
%sBegin
    Brd := GuardBoard('%s');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    NPadOk := 0;
    Info := '';
""" % (proc, locals_, proc)


def comp(pl, ref, stage, tol='0.002', hint=''):
    """CompOk line of X3 or a moved part at its FROM or TO place"""
    if ref == 'X3':
        o, r, pat, bot = (pl.org_eco, R.ROT_ECO, R.PATTERN, False) if stage == 'before' and not hint else (pl.org, R.ROT, R.PATTERN, False)
    else:
        m = next(m for m in pl.moves if m['ref'] == ref)
        o, r, pat, bot = (m['org0'], m['rot0'], m['pattern'], True) if stage == 'before' and not hint else (m['org1'], m['rot1'], m['pattern'], True)
    return "    If Not CompOk('%s', '%s', %s, %.1f, %s, %s, %s, Why) Then Fail('%s%s: ' + Why);\n" % (ref, pat, bot, r, R.f4(o[0]), R.f4(o[1]), tol, stage, hint)


def placed(pl, hint):
    """preconditions of the later scripts: X3 and the moved parts are where FabB6_Place puts them, every pad on its net"""
    s = comp(pl, 'X3', 'before', hint=hint) + ''.join(comp(pl, m['ref'], 'before', hint=hint) for m in pl.moves)
    for n in R.P.PADS:
        s += "    PrePad('X3', '%s', '%s', %s, %s);\n" % (n, pl.net[n], R.f4(pl.x3[n]['to'][0]), R.f4(pl.x3[n]['to'][1]))
    for m in pl.moves:
        for n in sorted(m['to']):
            s += "    PrePad('%s', '%s', '%s', %s, %s);\n" % (m['ref'], n, m['nets'][n], R.f4(m['to'][n][0]), R.f4(m['to'][n][1]))
    return s

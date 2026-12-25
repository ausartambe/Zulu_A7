"""Emit AsarLibMolex_MX1.pas: draw the footprint MOLEX-503398-1892 in the focused Rev_3 asar_feather.PcbLib.

    python -B emit_lib.py PLANDIR OUTDIR

Order of calls = NoPmodX3_3M.pas, whose footprint saved complete (12 pads + 10 tracks, decoded): CreatePCBLibComp, name,
description, height, RegisterComponent, AddPCBObject for every primitive, CurrentComponent LAST. (AsarX4Footprint4.pas set
CurrentComponent first and saved an empty footprint.) No SendMessageToRobots (it crashes 26.11.1 in a library script).
Layers as the DM3D-SF of this library (decoded 2026-12-16): Mechanical 3 = body outline 0.127 wide; Mechanical 7 = the
same outline broken at the pads plus a pin-1 dot; no courtyard layer, no Top Overlay there. The 3D body cannot be made in
a library script: AsarX3Body_MX1.pas adds it on the board, as for every other part (Mechanical 13).
"""
import sys

import common_mx as C
import pattern as P
import silk_mx as S

MECH_W = 0.127
DESC = 'Molex 503398-1892 microSD push-push socket, 1.28 mm high; land pattern per Molex SD-503398-003 sheet 2; GCT MEM2080-00-128-00-A fits the same pads'
ORDER = [str(k) for k in range(1, 9)] + ['G1', 'G2', 'G3', 'G4', 'A', 'B']


def body_edges():
    x0, y0, x1, y1 = C.fp_box(P.BODY)
    return [(x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)]


def broken(gap=0.15):
    """the body outline minus the parts whose stroke edge is under `gap` from own copper"""
    import math
    out, g = [], gap + MECH_W / 2
    pads = list(C.fp_pads().values())
    for x1, y1, x2, y2 in body_edges():
        n = int(round(math.hypot(x2 - x1, y2 - y1) / 0.01))
        run = None
        for k in range(n + 2):
            t = min(k, n) / n
            x, y = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
            ok = k <= n and all(math.hypot(max(p[0] - x, x - p[2], 0), max(p[1] - y, y - p[3], 0)) >= g for p in pads)
            if ok and run is None:
                run = (x, y)
            if ok:
                last = (x, y)
            if not ok and run is not None:
                if math.hypot(last[0] - run[0], last[1] - run[1]) >= 0.30:
                    out.append(tuple(round(v, 3) for v in run + last))
                run = None
    return out


def spec(pl):
    """everything the footprint must hold; emit() writes it and check_lib_mx.py compares the saved library with it"""
    geo = S.geometry(pl)
    d = geo['dot']
    tr = [('eMechanical3', MECH_W) + e for e in body_edges()] + [('eMechanical7', MECH_W) + e for e in broken()] + \
         [('eTopOverlay', S.SILK_W) + l for l in geo['lines']]
    return {'pads': {n: C.fp_pads()[n] for n in ORDER}, 'tracks': tr,
            'arcs': [('eMechanical7', S.DOT_R, S.DOT_W) + d, ('eTopOverlay', S.DOT_R, S.DOT_W) + d],
            'height': P.HEIGHT, 'desc': DESC, 'notes': geo['notes']}


def emit(pl, outdir):
    sp = spec(pl)
    np, nt, na = len(sp['pads']), len(sp['tracks']), len(sp['arcs'])
    b, bm = P.BODY, P.BODY_MAX
    ntop = sum(1 for t in sp['tracks'] if t[0] == 'eTopOverlay')
    f = C.f4
    L = ['{ %s -- GENERATED %s by tools/route/x3_molex/altium/emit_lib.py; do not edit by hand.' % (C.NAMES['lib'], C.DATE),
         '  Draws %s (X3, microSD push-push socket) in the focused Rev_3 asar_feather.PcbLib: %d pads, %d tracks, %d arcs.' % (C.PATTERN, np, nt, na),
         '  Land pattern: Molex drawing SD-503398-003 sheet 2 (tools/route/x3_molex/pattern.py; the GCT MEM2080 has the same pads).',
         '  Frame: origin = body centre, card mouth -Y, pin 1 at the +X end, as the DM3D-SF it replaces. Body %.2f x %.2f, %.2f high' % (b[2] - b[0], b[3] - b[1], P.HEIGHT),
         '  (largest %.2f x %.2f x %.2f). The front 0.20 mm of the body overhangs the board edge, so there is no front silk line.' % (bm[2] - bm[0], bm[3] - bm[1], P.HEIGHT_MAX),
         '  Pads are Top SMD rectangles; the mask opening comes from the board rule InComponent(X3) (0.04).',
         '  Mechanical 3 = body outline %.3f; Mechanical 7 = the outline broken at the pads + pin-1 dot (as the DM3D-SF).' % MECH_W,
         '  Top Overlay = outline %.2f outside the LARGEST body, 0.254 clear of every mask opening and of the neighbours at the' % S.SILK_W,
         '  planned position (origin %s, rotation 270, Bottom), and a 0.40 mm pin-1 dot beside G1, visible after assembly.' % C.txy(pl.org),
         '  The 3D body is added on the board by %s (a library script cannot make one).' % C.NAMES['body'],
         '  Refuses unless the focused document is Rev_3 asar_feather.PcbLib and has no %s yet. Re-counts and' % C.PATTERN,
         '  re-measures everything before it reports. SAVE = File > Save the PcbLib only. DO NOT SAVE, or an Altium script-error',
         '  box: close the PcbLib WITHOUT saving and reopen it. }',
         '',
         'Var',
         '    Report : String;',
         '    NBad : Integer;',
         '    OffX, OffY : TCoord;',
         '']
    L += C.target_fn('asar_feather.PcbLib')
    L += ['Function LibOrNil : IPCB_Library;',
          'Var',
          '    Doc : IDocument;',
          'Begin',
          '    Result := Nil;',
          '    Doc := GetWorkspace.DM_FocusedDocument;',
          '    If Doc = Nil Then',
          '    Begin',
          "        ShowMessage('Refusing (%s): no document is focused; nothing changed.');" % C.PROC['lib'],
          '        Exit;',
          '    End;',
          '    If Not EndsWithTarget(Doc.DM_FullPath) Then',
          '    Begin',
          "        ShowMessage('Refusing (%s): the focused document is ' + Doc.DM_FullPath + '; its path must end in ' + TargetPath + '. Nothing changed.');" % C.PROC['lib'],
          '        Exit;',
          '    End;',
          '    Result := PCBServer.GetCurrentPCBLibrary;',
          '    If Result = Nil Then',
          '    Begin',
          "        ShowMessage('Refusing (%s): no PCB library is current; nothing changed.');" % C.PROC['lib'],
          '        Exit;',
          '    End;',
          '    If Not EndsWithTarget(Result.Board.FileName) Then',
          '    Begin',
          "        ShowMessage('Refusing (%s): the current library is ' + Result.Board.FileName + ', not ' + TargetPath + '; nothing changed.');" % C.PROC['lib'],
          '        Result := Nil;',
          '        Exit;',
          '    End;',
          'End;',
          '']
    L += C.FAIL_FN
    L += ['Function FindFp(Lib : IPCB_Library; AName : String) : IPCB_LibComponent;',
          'Var',
          '    It : IPCB_LibraryIterator;',
          '    Fp : IPCB_LibComponent;',
          'Begin',
          '    Result := Nil;',
          '    It := Lib.LibraryIterator_Create;',
          '    It.SetState_FilterAll;',
          '    Fp := It.FirstPCBObject;',
          '    While Fp <> Nil Do',
          '    Begin',
          '        If Fp.Name = AName Then Result := Fp;',
          '        Fp := It.NextPCBObject;',
          '    End;',
          '    Lib.LibraryIterator_Destroy(It);',
          'End;',
          '',
          'Procedure MPad(Fp : IPCB_LibComponent; AName : String; X, Y, DX, DY : Double);',
          'Var',
          '    P : IPCB_Pad;',
          'Begin',
          '    P := PCBServer.PCBObjectFactory(ePadObject, eNoDimension, eCreate_Default);',
          '    P.Name := AName;',
          '    P.X := MMsToCoord(X);',
          '    P.Y := MMsToCoord(Y);',
          '    P.TopShape := eRectangular;',
          '    P.MidShape := eRectangular;',
          '    P.BotShape := eRectangular;',
          '    P.TopXSize := MMsToCoord(DX);',
          '    P.TopYSize := MMsToCoord(DY);',
          '    P.MidXSize := MMsToCoord(DX);',
          '    P.MidYSize := MMsToCoord(DY);',
          '    P.BotXSize := MMsToCoord(DX);',
          '    P.BotYSize := MMsToCoord(DY);',
          '    P.Layer := eTopLayer;',
          '    P.HoleSize := 0;',
          '    Fp.AddPCBObject(P);',
          'End;',
          '',
          'Procedure MLine(Fp : IPCB_LibComponent; L : TLayer; W, X1, Y1, X2, Y2 : Double);',
          'Var',
          '    T : IPCB_Track;',
          'Begin',
          '    T := PCBServer.PCBObjectFactory(eTrackObject, eNoDimension, eCreate_Default);',
          '    T.X1 := MMsToCoord(X1);',
          '    T.Y1 := MMsToCoord(Y1);',
          '    T.X2 := MMsToCoord(X2);',
          '    T.Y2 := MMsToCoord(Y2);',
          '    T.Width := MMsToCoord(W);',
          '    T.Layer := L;',
          '    Fp.AddPCBObject(T);',
          'End;',
          '',
          'Procedure MDot(Fp : IPCB_LibComponent; L : TLayer; R, W, X, Y : Double);',
          'Var',
          '    A : IPCB_Arc;',
          'Begin',
          '    A := PCBServer.PCBObjectFactory(eArcObject, eNoDimension, eCreate_Default);',
          '    A.XCenter := MMsToCoord(X);',
          '    A.YCenter := MMsToCoord(Y);',
          '    A.Radius := MMsToCoord(R);',
          '    A.LineWidth := MMsToCoord(W);',
          '    A.StartAngle := 0;',
          '    A.EndAngle := 360;',
          '    A.Layer := L;',
          '    Fp.AddPCBObject(A);',
          'End;',
          '',
          '{ objects of the footprint: pads (k = 1), tracks (k = 2) or arcs (k = 3); -1 for another k }',
          'Function CountOf(Fp : IPCB_LibComponent; k : Integer) : Integer;',
          'Var',
          '    GI : IPCB_GroupIterator;',
          '    O  : IPCB_Primitive;',
          'Begin',
          '    Result := -1;',
          '    If (k < 1) Or (k > 3) Then Exit;',
          '    Result := 0;',
          '    GI := Fp.GroupIterator_Create;',
          '    If k = 1 Then GI.AddFilter_ObjectSet(MkSet(ePadObject));',
          '    If k = 2 Then GI.AddFilter_ObjectSet(MkSet(eTrackObject));',
          '    If k = 3 Then GI.AddFilter_ObjectSet(MkSet(eArcObject));',
          '    O := GI.FirstPCBObject;',
          '    While O <> Nil Do',
          '    Begin',
          '        Result := Result + 1;',
          '        O := GI.NextPCBObject;',
          '    End;',
          '    Fp.GroupIterator_Destroy(GI);',
          'End;',
          '',
          'Function PadOf(Fp : IPCB_LibComponent; AName : String) : IPCB_Pad;',
          'Var',
          '    GI : IPCB_GroupIterator;',
          '    O  : IPCB_Pad;',
          'Begin',
          '    Result := Nil;',
          '    GI := Fp.GroupIterator_Create;',
          '    GI.AddFilter_ObjectSet(MkSet(ePadObject));',
          '    O := GI.FirstPCBObject;',
          '    While O <> Nil Do',
          '    Begin',
          '        If O.Name = AName Then Result := O;',
          '        O := GI.NextPCBObject;',
          '    End;',
          '    Fp.GroupIterator_Destroy(GI);',
          'End;',
          '',
          '{ one pad re-measured from pad 1: centre and size within 0.001 mm }',
          'Procedure ChkPad(Fp : IPCB_LibComponent; AName : String; X, Y, DX, DY : Double);',
          'Var',
          '    P : IPCB_Pad;',
          'Begin',
          '    P := PadOf(Fp, AName);',
          '    If P = Nil Then',
          '    Begin',
          "        Fail('pad ' + AName + ' is missing');",
          '        Exit;',
          '    End;',
          '    If (Abs(CoordToMMs(P.X - OffX) - X) > 0.001) Or (Abs(CoordToMMs(P.Y - OffY) - Y) > 0.001) Or',
          '       (Abs(CoordToMMs(P.TopXSize) - DX) > 0.001) Or (Abs(CoordToMMs(P.TopYSize) - DY) > 0.001) Then',
          "        Fail('pad ' + AName + ' is ' + FormatFloat('0.0000', CoordToMMs(P.X - OffX)) + ', ' + FormatFloat('0.0000', CoordToMMs(P.Y - OffY)) +",
          "             ' size ' + FormatFloat('0.0000', CoordToMMs(P.TopXSize)) + ' x ' + FormatFloat('0.0000', CoordToMMs(P.TopYSize)));",
          'End;',
          '',
          'Procedure %s;' % C.PROC['lib'],
          'Var',
          '    Lib : IPCB_Library;',
          '    Fp, Chk : IPCB_LibComponent;',
          '    P1 : IPCB_Pad;',
          'Begin',
          '    Lib := LibOrNil;',
          '    If Lib = Nil Then Exit;',
          "    Report := '';",
          '    NBad := 0;',
          '    If FindFp(Lib, %s) <> Nil Then' % C.pstr(C.PATTERN),
          '    Begin',
          "        ShowMessage('Refusing (%s): %s already exists in this library; nothing changed.');" % (C.PROC['lib'], C.PATTERN),
          '        Exit;',
          '    End;',
          "    If FindFp(Lib, 'DM3D-SF') = Nil Then",
          '    Begin',
          "        ShowMessage('Refusing (%s): the DM3D-SF is not in this library, so it is not the Asar Feather library; nothing changed.');" % C.PROC['lib'],
          '        Exit;',
          '    End;',
          '',
          '    Fp := PCBServer.CreatePCBLibComp;',
          '    Fp.Name := %s;' % C.pstr(C.PATTERN),
          '    Fp.Description := %s;' % C.pstr(DESC),
          '    Fp.Height := MMsToCoord(%.2f);' % P.HEIGHT,
          '    Lib.RegisterComponent(Fp);',
          '']
    box = lambda n: ((sp['pads'][n][0] + sp['pads'][n][2]) / 2, (sp['pads'][n][1] + sp['pads'][n][3]) / 2,
                     sp['pads'][n][2] - sp['pads'][n][0], sp['pads'][n][3] - sp['pads'][n][1])
    for n in ORDER:
        L.append("    MPad(Fp, '%s', %s, %s, %s, %s);" % ((n,) + tuple(f(v) for v in box(n))))
    L.append('')
    for lay, w, x1, y1, x2, y2 in sp['tracks']:
        L.append('    MLine(Fp, %s, %s, %s, %s, %s, %s);' % ((lay, '%.3f' % w) + tuple(f(v) for v in (x1, y1, x2, y2))))
    for lay, r, w, x, y in sp['arcs']:
        L.append('    MDot(Fp, %s, %.2f, %.2f, %s, %s);' % (lay, r, w, f(x), f(y)))
    p1 = box('1')
    L += ['',
          '    Lib.CurrentComponent := Fp;',
          '    Lib.Board.ViewManager_FullUpdate;',
          '',
          '    { ---- re-count and re-measure what the library now holds under this name ---- }',
          '    Chk := FindFp(Lib, %s);' % C.pstr(C.PATTERN),
          '    If Chk = Nil Then',
          "        Fail('the footprint is not in the library after drawing')",
          '    Else',
          '    Begin',
          "        If CountOf(Chk, 1) <> %d Then Fail('pads ' + IntToStr(CountOf(Chk, 1)) + ', expected %d');" % (np, np),
          "        If CountOf(Chk, 2) <> %d Then Fail('tracks ' + IntToStr(CountOf(Chk, 2)) + ', expected %d');" % (nt, nt),
          "        If CountOf(Chk, 3) <> %d Then Fail('arcs ' + IntToStr(CountOf(Chk, 3)) + ', expected %d');" % (na, na),
          "        P1 := PadOf(Chk, '1');",
          '        If P1 = Nil Then',
          "            Fail('pad 1 is missing')",
          '        Else',
          '        Begin',
          '            OffX := P1.X - MMsToCoord(%s);' % f(p1[0]),
          '            OffY := P1.Y - MMsToCoord(%s);' % f(p1[1])]
    for n in ORDER:
        L.append("            ChkPad(Chk, '%s', %s, %s, %s, %s);" % ((n,) + tuple(f(v) for v in box(n))))
    L += ['        End;',
          '    End;',
          '    If NBad > 0 Then',
          "        ShowMessage('DO NOT SAVE (%s): ' + IntToStr(NBad) + ' check(s) failed. Close the PcbLib WITHOUT saving and reopen it.' + #13#10 + Report)" % C.PROC['lib'],
          '    Else',
          "        ShowMessage('SAVE (%s OK): %s drawn with %d pads, %d tracks (%d of them Top Overlay) and %d arcs, height %.2f mm. ' +" % (
              C.PROC['lib'], C.PATTERN, np, nt, ntop, na, P.HEIGHT),
          "            'File > Save this PcbLib only, close it, then run check_lib_mx.py on the saved file before the ECO.');",
          'End;']
    C.write(outdir, 'lib', L)
    for n in sp['notes']:
        print('  silk trim: ' + n)
    return sp


if __name__ == '__main__':
    emit(C.Plan(sys.argv[1]), sys.argv[2])

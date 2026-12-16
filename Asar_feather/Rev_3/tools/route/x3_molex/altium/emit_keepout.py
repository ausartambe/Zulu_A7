"""Emit AsarX3Keepout_MX1.pas: the two Hirose no-trace fills out, the Molex no-copper areas in (Bottom keep-out fills).

    python -B emit_keepout.py PLANDIR OUTDIR

The areas are pattern.KO (Molex "pattern prohibition area", = keepouts.json). Fills are not drawn exactly on them:
  * the areas touch X3's own pads (G2, G4, A; B is 0.065 away), and the board Clearance rule (3 mil, different nets) also
    runs between a keep-out and a pad, so each fill stays PAD_GAP = 0.10 off X3's own pads;
  * gates_mx.py allows plan copper from 0.05 outside an area, the rule needs 0.0762 from the fill: where plan copper is
    closer than CU_GAP = 0.08 to a fill edge, that edge is pulled in by the missing hundredths (MAX_PULL at most, else the
    emitter stops: the plan itself is then too close).
The FULL areas stay judged by gates_mx.py (gate O) on the saved board. The fills are the guard for later edits.
Fills follow AsarX3Keepout_R3.pas (ran 2026-12-06). Its pre-check reads other parts' pads through BoundingRectangle, which
is larger than the copper; parts whose real pad gap is fine but under that margin are exempted by name, measured here.
"""
import math
import sys

import common_mx as C

OLD = [('HIROSE-LONG', (42.5000, 7.8050, 44.6000, 16.4050)), ('HIROSE-SMALL', (38.3000, 10.8550, 40.4000, 13.4550))]
PAD_GAP, CU_GAP, MAX_PULL, MIN_W, MIN_ADD = 0.10, 0.08, 0.035, 0.12, 0.10
BBOX_OVER = 0.12                  # a pad's BoundingRectangle can read this much larger than its copper


def cut(r, b):
    """rectangle r minus rectangle b -> the up to four LARGEST rectangles left (they may overlap)"""
    x0, y0, x1, y1 = r
    if max(x0, b[0]) >= min(x1, b[2]) or max(y0, b[1]) >= min(y1, b[3]):
        return [r]
    out = [(x0, y0, b[0], y1), (b[2], y0, x1, y1), (x0, y0, x1, b[1]), (x0, b[3], x1, y1)]
    return [q for q in out if q[2] - q[0] > 1e-9 and q[3] - q[1] > 1e-9]


def choose(rs):
    """the fewest of these overlapping rectangles that leave less than MIN_ADD mm2 of their union out"""
    out, full = [], union_area(rs)
    while full - (union_area(out) if out else 0) >= MIN_ADD:
        out.append(max((r for r in rs if r not in out), key=lambda r: union_area(out + [r])))
    return out


def gap_rect(a, b):
    return math.hypot(max(a[0] - b[2], b[0] - a[2], 0), max(a[1] - b[3], b[1] - a[3], 0))


def gap_seg(t, r):
    """copper edge of a track to rectangle r, and the nearest point of its axis"""
    n = max(1, int(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) / 0.005))
    best = (1e9, 0, 0)
    for k in range(n + 1):
        x, y = t['x1'] + (t['x2'] - t['x1']) * k / n, t['y1'] + (t['y2'] - t['y1']) * k / n
        best = min(best, (math.hypot(max(r[0] - x, x - r[2], 0), max(r[1] - y, y - r[3], 0)), x, y))
    return best[0] - t['w'] / 2, best[1], best[2]


def bottom_copper(M):
    """[(what, function rect -> (edge gap, x, y))] of every Bottom track and via land"""
    out = []
    for t in M['tracks']:
        if t['layer'] == 'Bottom Layer':
            out.append(('track %s (%.3f,%.3f)-(%.3f,%.3f)' % (t['net'], t['x1'], t['y1'], t['x2'], t['y2']),
                        lambda r, t=t: gap_seg(t, r)))
    for v in M['vias']:
        if v['span'][-1] == 'Bottom Layer':
            s = {'x1': v['x'], 'y1': v['y'], 'x2': v['x'], 'y2': v['y'], 'w': v['size']}
            out.append(('via %s (%.3f,%.3f)' % (v['net'], v['x'], v['y']), lambda r, s=s: gap_seg(s, r)))
    return out


def fills(pl, M=None, quiet=False):
    """([(name, rect)], exempt refs, notes): the fills to draw, judged against the placed model"""
    M = M or C.load(pl.dir, 'model_placed.json')
    own = [tuple(v) for v in pl.B['pads'].values()]
    out, notes, near = [], [], []
    cu = bottom_copper(M)
    for i, a in enumerate(pl.B['ko'], 1):
        rs = [tuple(a)]
        for p in own:
            g = (p[0] - PAD_GAP, p[1] - PAD_GAP, p[2] + PAD_GAP, p[3] + PAD_GAP)
            rs = [q for r in rs for q in cut(r, g)]
        keep = []
        for r in choose([q for q in rs if min(q[2] - q[0], q[3] - q[1]) >= MIN_W]):
            for what, fn in cu:
                g, x, y = fn(r)
                if g >= CU_GAP:
                    continue
                need = CU_GAP - g + 0.0005
                if need > MAX_PULL:
                    near.append('area %d: %s is %.4f mm from its fill (%.4f, %.4f)-(%.4f, %.4f)' % ((i, what, g) + r))
                    continue
                e = {0: r[0] - x, 1: r[1] - y, 2: x - r[2], 3: y - r[3]}
                k = max(e, key=lambda q: e[q])
                r = tuple(v + (need if k == j else 0) * (1 if j < 2 else -1) for j, v in enumerate(r))
                notes.append('fill of area %d: edge %s pulled in %.4f mm for %s' % (i, 'x0 y0 x1 y1'.split()[k], need, what))
            keep.append(tuple(round(v, 4) for v in r))
        for j, r in enumerate(keep):
            out.append(('KO%d%s' % (i, chr(97 + j) if len(keep) > 1 else ''), r))
    if near:
        raise SystemExit('KEEP-OUT STOP: the plan has Bottom copper in or too near a no-copper area:\n  ' + '\n  '.join(near))
    assert len({n for n, _ in out}) == len(out)
    for n, r in out:                                                       # proof on the final rectangles
        for p in own:
            assert gap_rect(r, p) >= PAD_GAP - 2e-4, (n, r, p)
        for what, fn in cu:
            assert fn(r)[0] >= CU_GAP - 2e-4, (n, what, fn(r))
    exempt = {}
    for p in M['pads']:
        if p['ref'] != 'X3' and 'Bottom Layer' in p['layers']:
            b = (p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2)
            g = min(gap_rect(r, b) for _, r in out)
            if g < CU_GAP:
                raise SystemExit('KEEP-OUT STOP: pad %s-%s is %.4f mm from a fill' % (p['ref'], p['pad'], g))
            if g < CU_GAP + BBOX_OVER:
                exempt[p['ref']] = min(exempt.get(p['ref'], 9), round(g, 4))
    if not quiet:
        full, got = union_area([tuple(a) for a in pl.B['ko']]), union_area([r for _, r in out])
        print('  keep-out: %d areas -> %d fills covering %.2f of %.2f mm2 (%.1f %%); pad-box exemptions %s' % (
            len(pl.B['ko']), len(out), got, full, 100 * got / full, exempt or 'none'))
        for n in notes:
            print('  ' + n)
    return out, sorted(exempt), notes


def union_area(rs):
    xs = sorted({v for r in rs for v in (r[0], r[2])})
    ys = sorted({v for r in rs for v in (r[1], r[3])})
    return sum((xs[i + 1] - xs[i]) * (ys[j + 1] - ys[j]) for i in range(len(xs) - 1) for j in range(len(ys) - 1)
               if any(r[0] <= xs[i] and xs[i + 1] <= r[2] and r[1] <= ys[j] and ys[j + 1] <= r[3] for r in rs))


NEAR_FN = [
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
    '    lim := %.4f + r;' % (CU_GAP - 0.001),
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
    '']


def check_fn(n, own):
    return [
        '{ every Bottom copper object against every new fill; a track is sampled only when its box is near }',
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
        '                    Rc := O.BoundingRectangle;',
        '                    If NearBox(k, CoordToMMs(Rc.Left - Brd.XOrigin), CoordToMMs(Rc.Bottom - Brd.YOrigin),',
        '                               CoordToMMs(Rc.Right - Brd.XOrigin), CoordToMMs(Rc.Top - Brd.YOrigin), 0) Then',
        '                        hit := TrackNear(k, CoordToMMs(O.X1 - Brd.XOrigin), CoordToMMs(O.Y1 - Brd.YOrigin),',
        '                                         CoordToMMs(O.X2 - Brd.XOrigin), CoordToMMs(O.Y2 - Brd.YOrigin), CoordToMMs(O.Width) / 2);',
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
        '                own := False;',
        '                If O.InComponent Then',
        '                    If %s Then own := True;' % own,
        '                If (Not O.IsKeepout) And (Not O.InPolygon) And (Not own) Then',
        '                Begin',
        '                    Rc := O.BoundingRectangle;',
        '                    hit := NearBox(k, CoordToMMs(Rc.Left - Brd.XOrigin), CoordToMMs(Rc.Bottom - Brd.YOrigin),',
        '                                   CoordToMMs(Rc.Right - Brd.XOrigin), CoordToMMs(Rc.Top - Brd.YOrigin), 0);',
        "                    what := 'object kind ' + IntToStr(O.ObjectId);",
        '                End;',
        '            End;',
        '            If hit Then',
        "                Fail(what + ' ' + NN(O) + ' within %.2f mm of ' + KBox(k, x0, y0, x1, y1));" % CU_GAP,
        '        End;',
        '        O := It.NextPCBObject;',
        '    End;',
        '    Brd.BoardIterator_Destroy(It);',
        'End;',
        '']


FILL_FN = [
    '{ the Bottom keep-out fill on box k within 0.002 mm, Nil unless exactly one; NFill = fills of any kind on the board }',
    'Function FillAt(k : Integer) : IPCB_Fill;',
    'Var',
    '    It : IPCB_BoardIterator;',
    '    F  : IPCB_Fill;',
    '    x0, y0, x1, y1, t, a0, b0, a1, b1 : Double;',
    '    nm : String;',
    '    hits : Integer;',
    'Begin',
    '    Result := Nil;',
    '    hits := 0;',
    '    NFill := 0;',
    '    nm := KBox(k, a0, b0, a1, b1);',
    '    It := Brd.BoardIterator_Create;',
    '    It.AddFilter_ObjectSet(MkSet(eFillObject));',
    '    It.AddFilter_LayerSet(AllLayers);',
    '    It.AddFilter_Method(eProcessAll);',
    '    F := It.FirstPCBObject;',
    '    While F <> Nil Do',
    '    Begin',
    '        NFill := NFill + 1;',
    '        If F.IsKeepout And (F.Layer = eBottomLayer) Then',
    '        Begin',
    '            x0 := CoordToMMs(F.X1Location - Brd.XOrigin);',
    '            y0 := CoordToMMs(F.Y1Location - Brd.YOrigin);',
    '            x1 := CoordToMMs(F.X2Location - Brd.XOrigin);',
    '            y1 := CoordToMMs(F.Y2Location - Brd.YOrigin);',
    '            If x0 > x1 Then Begin t := x0; x0 := x1; x1 := t; End;',
    '            If y0 > y1 Then Begin t := y0; y0 := y1; y1 := t; End;',
    '            If (Abs(x0 - a0) < 0.002) And (Abs(y0 - b0) < 0.002) And (Abs(x1 - a1) < 0.002) And (Abs(y1 - b1) < 0.002) Then',
    '            Begin',
    '                hits := hits + 1;',
    '                Result := F;',
    '            End;',
    '        End;',
    '        F := It.NextPCBObject;',
    '    End;',
    '    Brd.BoardIterator_Destroy(It);',
    '    If hits <> 1 Then Result := Nil;',
    'End;',
    '']


def emit(pl, outdir):
    f, proc = C.f4, C.PROC['keepout']
    new, exempt, _ = fills(pl)
    n, m = len(new), len(OLD)
    own = ' Or '.join("(O.Component.Name.Text = '%s')" % r for r in ['X3'] + exempt)
    L = ['{ %s -- GENERATED %s by tools/route/x3_molex/altium/emit_keepout.py from plan %s; do not edit by hand.' % (
            C.NAMES['keepout'], C.DATE, pl.name),
         '  Run %s after %s. Deletes the two Bottom keep-out fills of the old Hirose X3:' % (proc, C.PROC['copper'])] + [
         '    %-13s x %.3f..%.3f, y %.3f..%.3f' % (k, r[0], r[2], r[1], r[3]) for k, r in OLD] + [
         '  and adds the no-copper areas of the Molex 503398-1892 (SD-503398-003 sheet 2) as %d Bottom keep-out fills:' % n] + [
         '    %-13s x %.4f..%.4f, y %.4f..%.4f' % (k, r[0], r[2], r[1], r[3]) for k, r in new] + [
         "  Each fill stays %.2f mm off X3's own pads, because the areas touch pads G2, G4 and A and the Clearance rule (3 mil)" % PAD_GAP,
         '  also runs between a keep-out and a pad. The full areas are judged by gates_mx.py on the saved board.',
         '  Refuses with NOTHING changed unless Rev_3 asar_feather.PcbDoc is focused, the parts are placed, the board holds exactly',
         '  the two old fills and no other, and no Bottom copper (track, arc, fill, region, via land, pad) comes within %.2f mm of' % CU_GAP,
         "  a new fill. X3's own pads%s are exempt from that test: it reads a pad's BoundingRectangle, which is" % (
             ' and those of %s' % ', '.join(exempt) if exempt else ''),
         '  larger than its copper; the emitter measured the real gaps. Counts again afterwards. DO NOT SAVE or a script-error',
         '  box: close WITHOUT saving and reopen. Then Repour All, %s, DRC with Component Clearance, save. }' % C.PROC['conn'],
         '',
         'Var',
         '    Brd : IPCB_Board;',
         '    Report : String;',
         '    NBad, NPadOk, NFill : Integer;',
         '']
    L += C.target_fn('asar_feather.PcbDoc') + C.GUARD_FN + C.FAIL_FN + C.ROT_FN + C.FMT_FN + C.COMPAT_FN + C.PADINFO_FN + \
        C.PADOK_FN + C.placed_fn(pl)
    L += ['{ box k in board mm: 1..%d the new fills, %d..%d the old Hirose fills; returns its name }' % (n, n + 1, n + m),
          'Function KBox(k : Integer; Var x0, y0, x1, y1 : Double) : String;',
          'Begin',
          "    Result := '';"]
    for i, (k, r) in enumerate(new + OLD, 1):
        L.append("    If k = %d Then Begin Result := '%s'; x0 := %s; y0 := %s; x1 := %s; y1 := %s; End;" % ((i, k) + tuple(f(v) for v in r)))
    L += ['End;',
          '',
          '{ True when the rectangle (a0, b0, a1, b1) grown by r comes within %.2f mm of box k (no Sqrt needed) }' % CU_GAP]
    L += NEAR_FN + check_fn(n, own) + FILL_FN
    L += ['Procedure %s;' % proc,
          'Var',
          '    F : IPCB_Fill;',
          '    k, nnew, nold : Integer;',
          '    x0, y0, x1, y1 : Double;',
          '    nm, why : String;',
          'Begin',
          "    Brd := GuardBoard('%s');" % proc,
          '    If Brd = Nil Then Exit;',
          "    Report := '';",
          '    NBad := 0;',
          '    NFill := 0;',
          '    why := NotPlaced;',
          "    If why <> '' Then",
          '    Begin',
          "        ShowMessage('Refusing (%s): ' + why + '. Nothing changed.');" % proc,
          '        Exit;',
          '    End;',
          "    Report := '';",
          '    NBad := 0;',
          '    For k := %d To %d Do' % (n + 1, n + m),
          '    Begin',
          '        F := FillAt(k);',
          "        If F = Nil Then Fail('before: the old fill ' + KBox(k, x0, y0, x1, y1) + ' is not there exactly once');",
          '    End;',
          "    If NFill <> %d Then Fail('before: the board holds ' + IntToStr(NFill) + ' fills, expected the %d old ones only');" % (m, m),
          '    CheckCopper;',
          '    If NBad > 0 Then',
          '    Begin',
          "        ShowMessage('Refusing (%s): ' + IntToStr(NBad) + ' precondition(s) failed (is %s done?); NOTHING was changed.' + #13#10 + Report);" % (
              proc, C.PROC['copper']),
          '        Exit;',
          '    End;',
          '    PCBServer.PreProcess;',
          '    Try',
          '        For k := %d To %d Do' % (n + 1, n + m),
          '        Begin',
          '            F := FillAt(k);',
          '            If F <> Nil Then Brd.RemovePCBObject(F);',
          '        End;',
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
          '    nnew := 0;',
          '    nold := 0;',
          '    For k := 1 To %d Do' % n,
          '    Begin',
          '        F := FillAt(k);',
          '        If F <> Nil Then nnew := nnew + 1',
          "        Else Fail('after: fill ' + KBox(k, x0, y0, x1, y1) + ' is not there exactly once');",
          '    End;',
          '    For k := %d To %d Do' % (n + 1, n + m),
          '    Begin',
          '        F := FillAt(k);',
          '        If F <> Nil Then nold := nold + 1;',
          '    End;',
          "    If nold <> 0 Then Fail('after: ' + IntToStr(nold) + ' old fill(s) still there');",
          "    If NFill <> %d Then Fail('after: the board holds ' + IntToStr(NFill) + ' fills, expected %d');" % (n, n),
          '    If NBad > 0 Then',
          "        ShowMessage('DO NOT SAVE (%s): ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Report)" % proc,
          '    Else',
          "        ShowMessage('SAVE (%s OK): the %d Hirose keep-out fills are gone, ' + IntToStr(nnew) + ' of %d Molex Bottom keep-out fills are in. ' +" % (
              proc, m, n),
          "            'Check their Via / Track / Copper restrictions in the Properties panel, then Repour All, %s, DRC with Component Clearance, save.');" % C.PROC['conn'],
          'End;']
    C.write(outdir, 'keepout', L)
    return new


if __name__ == '__main__':
    emit(C.Plan(sys.argv[1]), sys.argv[2])

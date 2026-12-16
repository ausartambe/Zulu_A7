"""Emit FeatherCopper_X3Molex_MX1.pas: the plan's rip-up and new copper, all or nothing, with exact counts.

    python -B emit_copper.py PLANDIR OUTDIR

Same technique as tools/emit_copper.py + x3_rot/emit_scripts.py (V, T, NetByName, the span match, the TInterfaceList
removal), written fresh here because the base generator writes into tools/ and carries the Rev_1 guard. Added: each
object is identified by a KEY (TrkKey / ViaKey: 1..R = a planned removal, 10001.. = a planned addition, 0 = neither), so
that the script can prove before the change that every removal exists exactly once and no addition is there yet, and
after it that every removal is gone, every addition is there exactly once, and the board totals moved by exactly the
plan's numbers. Nets are resolved before anything is removed.
"""
import collections
import sys

import common_mx as C

ADD0 = 10000


def keyed(pl):
    """net -> [(key, object)] for tracks and for vias; keys 1..R removals, ADD0+1.. additions, in plan order"""
    t, v = collections.OrderedDict(), collections.OrderedDict()
    for d, rem, add in ((t, pl.plan['remove'], pl.plan['tracks']), (v, pl.plan['remove_vias'], pl.plan['vias'])):
        for base, lst in ((0, rem), (ADD0, add)):
            for i, o in enumerate(lst, 1):
                d.setdefault(o['net'], []).append((base + i, o))
    return t, v


def emit(pl, outdir):
    f, proc, plan = C.f4, C.PROC['copper'], pl.plan
    rt, rv, at, av = (len(plan[k]) for k in ('remove', 'remove_vias', 'tracks', 'vias'))
    nt, nv = len(pl.base['tracks']), len(pl.base['vias'])
    tk, vk = keyed(pl)
    nets = sorted({o['net'] for k in ('tracks', 'vias') for o in plan[k]})
    layers = ' Or '.join('(L = %s)' % C.LAYER[x] for x in C.STACK)
    L = ['{ %s -- GENERATED %s by tools/route/x3_molex/altium/emit_copper.py from plan %s; do not edit by hand.' % (C.NAMES['copper'], C.DATE, pl.name),
         '  Run %s after %s and %s. Removes %d tracks and %d vias, then places %d tracks and %d vias' % (
             proc, C.PROC['place'], C.PROC['body'], rt, rv, at, av),
         '  on %d nets. Copper tracks %d -> %d, vias %d -> %d. No part moves here.' % (len(nets), nt, nt - rt + at, nv, nv - rv + av),
         '  Refuses with NOTHING changed unless Rev_3 asar_feather.PcbDoc is focused, the parts are placed, every net exists, the',
         '  board holds exactly %d copper tracks and %d vias, each object to remove is found exactly once (net, layer or span,' % (nt, nv),
         '  width or size and hole, ends either way round or centre, 0.002 mm) and none of the new objects is there yet.',
         '  Afterwards it counts again: totals, no removed object left, every new object exactly once. DO NOT SAVE, or an Altium',
         '  script-error box: a half-ripped board may be in memory; close the PcbDoc WITHOUT saving and reopen it.',
         '  The lasers save as plain blind vias until tools/mark_microvias.py marks them in the closed file. }',
         '',
         'Var',
         '    Brd : IPCB_Board;',
         '    Report : String;',
         '    NBad, NPadOk : Integer;',
         '    NTrk, NVia, NRemT, NRemV, NAddT, NAddV, NDup : Integer;',
         '    Seen : String;',
         '']
    L += C.target_fn('asar_feather.PcbDoc') + C.GUARD_FN + C.FAIL_FN + C.ROT_FN + C.FMT_FN + C.COMPAT_FN + C.PADINFO_FN + C.PADOK_FN + \
        C.NETBY_FN + C.placed_fn(pl)
    L += ['Procedure V(N : IPCB_Net; X, Y, S, H : Double; Lo, Hi : TLayer);',
          'Var',
          '    O : IPCB_Via;',
          'Begin',
          '    O := PCBServer.PCBObjectFactory(eViaObject, eNoDimension, eCreate_Default);',
          '    O.X := Brd.XOrigin + MMsToCoord(X); O.Y := Brd.YOrigin + MMsToCoord(Y);',
          '    O.Size := MMsToCoord(S); O.HoleSize := MMsToCoord(H);',
          '    O.LowLayer := Lo; O.HighLayer := Hi;',
          '    O.Net := N; Brd.AddPCBObject(O); N.AddPCBObject(O);',
          'End;',
          '',
          'Procedure T(N : IPCB_Net; L : TLayer; W, X1, Y1, X2, Y2 : Double);',
          'Var',
          '    O : IPCB_Track;',
          'Begin',
          '    O := PCBServer.PCBObjectFactory(eTrackObject, eNoDimension, eCreate_Default);',
          '    O.X1 := Brd.XOrigin + MMsToCoord(X1); O.Y1 := Brd.YOrigin + MMsToCoord(Y1);',
          '    O.X2 := Brd.XOrigin + MMsToCoord(X2); O.Y2 := Brd.YOrigin + MMsToCoord(Y2);',
          '    O.Layer := L; O.Width := MMsToCoord(W); O.Net := N; Brd.AddPCBObject(O);',
          'End;',
          '',
          'Function IsCopper(L : TLayer) : Boolean;',
          'Begin',
          '    Result := %s;' % layers,
          'End;',
          '',
          '{ within 0.002 mm }',
          'Function Eq(A, B : Double) : Boolean;',
          'Begin',
          '    Result := Abs(A - B) < 0.002;',
          'End;',
          '',
          '{ the four ends of a track, either way round }',
          'Function Ends(a1, b1, a2, b2, x1, y1, x2, y2 : Double) : Boolean;',
          'Begin',
          '    Result := (Eq(a1, x1) And Eq(b1, y1) And Eq(a2, x2) And Eq(b2, y2)) Or (Eq(a1, x2) And Eq(b1, y2) And Eq(a2, x1) And Eq(b2, y1));',
          'End;',
          '',
          '{ plan key of a board track: 1..%d to remove, %d.. to add, 0 neither }' % (rt, ADD0 + 1),
          'Function TrkKey(K : IPCB_Track) : Integer;',
          'Var',
          '    nm : String;',
          '    a1, b1, a2, b2, w : Double;',
          'Begin',
          '    Result := 0;',
          '    If K.Net = Nil Then Exit;',
          '    nm := K.Net.Name;',
          '    a1 := CoordToMMs(K.X1 - Brd.XOrigin); b1 := CoordToMMs(K.Y1 - Brd.YOrigin);',
          '    a2 := CoordToMMs(K.X2 - Brd.XOrigin); b2 := CoordToMMs(K.Y2 - Brd.YOrigin);',
          '    w := CoordToMMs(K.Width);']
    for net, lst in tk.items():
        L += ['    If nm = %s Then' % C.pstr(net), '    Begin']
        L += ['        If (K.Layer = %s) And Eq(w, %s) And Ends(a1, b1, a2, b2, %s, %s, %s, %s) Then Result := %d;' % (
            C.LAYER[o['layer']], f(o['w']), f(o['x1']), f(o['y1']), f(o['x2']), f(o['y2']), key) for key, o in lst]
        L += ['    End;']
    L += ['End;',
          '',
          '{ plan key of a board via: 1..%d to remove, %d.. to add, 0 neither; LowLayer is the upper layer of the span }' % (rv, ADD0 + 1),
          'Function ViaKey(K : IPCB_Via) : Integer;',
          'Var',
          '    nm : String;',
          '    x, y, s, h : Double;',
          'Begin',
          '    Result := 0;',
          '    If K.Net = Nil Then Exit;',
          '    nm := K.Net.Name;',
          '    x := CoordToMMs(K.X - Brd.XOrigin); y := CoordToMMs(K.Y - Brd.YOrigin);',
          '    s := CoordToMMs(K.Size); h := CoordToMMs(K.HoleSize);']
    for net, lst in vk.items():
        L += ['    If nm = %s Then' % C.pstr(net), '    Begin']
        for key, o in lst:
            lo, hi = C.Plan.ends(o)
            L.append('        If Eq(x, %s) And Eq(y, %s) And Eq(s, %s) And Eq(h, %s) And (K.LowLayer = %s) And (K.HighLayer = %s) Then Result := %d;' % (
                f(o['x']), f(o['y']), f(o['size']), f(o['hole']), C.LAYER[lo], C.LAYER[hi], key))
        L += ['    End;']
    L += ['End;',
          '',
          '{ books key k (kind T or V) once: counts removals and additions, NDup when the same key turns up again }',
          'Procedure Book(Kind : String; k : Integer);',
          'Var',
          '    tag : String;',
          'Begin',
          '    If k = 0 Then Exit;',
          "    tag := '|' + Kind + IntToStr(k) + '|';",
          '    If Pos(tag, Seen) > 0 Then',
          '    Begin',
          '        NDup := NDup + 1;',
          "        Fail('found twice: ' + Kind + IntToStr(k));",
          '    End;',
          '    Seen := Seen + tag;',
          "    If (Kind = 'T') And (k <= %d) Then NRemT := NRemT + 1;" % ADD0,
          "    If (Kind = 'T') And (k > %d) Then NAddT := NAddT + 1;" % ADD0,
          "    If (Kind = 'V') And (k <= %d) Then NRemV := NRemV + 1;" % ADD0,
          "    If (Kind = 'V') And (k > %d) Then NAddV := NAddV + 1;" % ADD0,
          'End;',
          '',
          '{ one pass over the board: copper tracks and vias counted, every plan key booked; Kill / KillV collect the removals }',
          'Procedure Scan(Kill, KillV : TInterfaceList);',
          'Var',
          '    It : IPCB_BoardIterator;',
          '    K  : IPCB_Track;',
          '    KV : IPCB_Via;',
          '    n  : Integer;',
          'Begin',
          '    NTrk := 0; NVia := 0; NRemT := 0; NRemV := 0; NAddT := 0; NAddV := 0; NDup := 0;',
          "    Seen := '';",
          '    It := Brd.BoardIterator_Create;',
          '    It.AddFilter_ObjectSet(MkSet(eTrackObject));',
          '    It.AddFilter_LayerSet(AllLayers);',
          '    It.AddFilter_Method(eProcessAll);',
          '    K := It.FirstPCBObject;',
          '    While K <> Nil Do',
          '    Begin',
          '        If IsCopper(K.Layer) Then',
          '        Begin',
          '            NTrk := NTrk + 1;',
          '            n := TrkKey(K);',
          "            Book('T', n);",
          '            If (n > 0) And (n <= %d) Then Kill.Add(K);' % ADD0,
          '        End;',
          '        K := It.NextPCBObject;',
          '    End;',
          '    Brd.BoardIterator_Destroy(It);',
          '    It := Brd.BoardIterator_Create;',
          '    It.AddFilter_ObjectSet(MkSet(eViaObject));',
          '    It.AddFilter_LayerSet(AllLayers);',
          '    It.AddFilter_Method(eProcessAll);',
          '    KV := It.FirstPCBObject;',
          '    While KV <> Nil Do',
          '    Begin',
          '        NVia := NVia + 1;',
          '        n := ViaKey(KV);',
          "        Book('V', n);",
          '        If (n > 0) And (n <= %d) Then KillV.Add(KV);' % ADD0,
          '        KV := It.NextPCBObject;',
          '    End;',
          '    Brd.BoardIterator_Destroy(It);',
          'End;',
          '',
          '{ the counts of one Scan against what the plan says }',
          'Procedure Counts(What : String; T0, V0, R0, RV0, A0, AV0 : Integer);',
          'Begin',
          "    If NTrk <> T0 Then Fail(What + ': ' + IntToStr(NTrk) + ' copper tracks, expected ' + IntToStr(T0));",
          "    If NVia <> V0 Then Fail(What + ': ' + IntToStr(NVia) + ' vias, expected ' + IntToStr(V0));",
          "    If NRemT <> R0 Then Fail(What + ': ' + IntToStr(NRemT) + ' of the tracks to remove found, expected ' + IntToStr(R0));",
          "    If NRemV <> RV0 Then Fail(What + ': ' + IntToStr(NRemV) + ' of the vias to remove found, expected ' + IntToStr(RV0));",
          "    If NAddT <> A0 Then Fail(What + ': ' + IntToStr(NAddT) + ' of the new tracks found, expected ' + IntToStr(A0));",
          "    If NAddV <> AV0 Then Fail(What + ': ' + IntToStr(NAddV) + ' of the new vias found, expected ' + IntToStr(AV0));",
          'End;',
          '',
          'Procedure NeedNet(AName : String);',
          'Begin',
          "    If NetByName(AName) = Nil Then Fail('net ' + AName + ' not found');",
          'End;',
          '',
          'Procedure %s;' % proc,
          'Var',
          '    N : IPCB_Net;',
          '    Kill, KillV : TInterfaceList;',
          '    i : Integer;',
          '    why : String;',
          'Begin',
          "    Brd := GuardBoard('%s');" % proc,
          '    If Brd = Nil Then Exit;',
          "    Report := '';",
          '    NBad := 0;',
          '    why := NotPlaced;',
          "    If why <> '' Then",
          '    Begin',
          "        ShowMessage('Refusing (%s): ' + why + '. Nothing changed.');" % proc,
          '        Exit;',
          '    End;',
          "    Report := '';",
          '    NBad := 0;']
    L += ['    NeedNet(%s);' % C.pstr(n) for n in nets]
    L += ['    Kill := TInterfaceList.Create;',
          '    KillV := TInterfaceList.Create;',
          '    Scan(Kill, KillV);',
          "    Counts('before', %d, %d, %d, %d, 0, 0);" % (nt, nv, rt, rv),
          "    If (Kill.Count <> %d) Or (KillV.Count <> %d) Then Fail('before: the removal lists hold ' + IntToStr(Kill.Count) + ' tracks and ' + IntToStr(KillV.Count) + ' vias');" % (rt, rv),
          '    If NBad > 0 Then',
          '    Begin',
          '        Kill.Free;',
          '        KillV.Free;',
          "        ShowMessage('Refusing (%s): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Report);" % proc,
          '        Exit;',
          '    End;',
          '',
          '    { ---- removals: vias, then tracks ---- }',
          '    For i := 0 To KillV.Count - 1 Do Brd.RemovePCBObject(KillV.Items[i]);',
          '    For i := 0 To Kill.Count - 1 Do Brd.RemovePCBObject(Kill.Items[i]);',
          '    Kill.Free;',
          '    KillV.Free;',
          '',
          '    { ---- additions, net by net ---- }']
    for net in nets:
        L.append('    N := NetByName(%s);' % C.pstr(net))
        for v in plan['vias']:
            if v['net'] == net:
                lo, hi = C.Plan.ends(v)
                L.append('    V(N, %s, %s, %s, %s, %s, %s);' % (f(v['x']), f(v['y']), f(v['size']), f(v['hole']), C.LAYER[lo], C.LAYER[hi]))
        for t in plan['tracks']:
            if t['net'] == net:
                L.append('    T(N, %s, %s, %s, %s, %s, %s);' % (C.LAYER[t['layer']], f(t['w']), f(t['x1']), f(t['y1']), f(t['x2']), f(t['y2'])))
    L += ['    Brd.ViewManager_FullUpdate;',
          '',
          '    { ---- counted again on the changed board ---- }',
          "    Report := '';",
          '    NBad := 0;',
          '    Kill := TInterfaceList.Create;',
          '    KillV := TInterfaceList.Create;',
          '    Scan(Kill, KillV);',
          '    Kill.Free;',
          '    KillV.Free;',
          "    Counts('after', %d, %d, 0, 0, %d, %d);" % (nt - rt + at, nv - rv + av, at, av),
          '    If NBad > 0 Then',
          "        ShowMessage('DO NOT SAVE (%s): ' + IntToStr(NBad) + ' check(s) failed after the change. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Report)" % proc,
          '    Else',
          "        ShowMessage('SAVE (%s OK): removed %d tracks and %d vias, placed %d tracks and %d vias; the board now holds ' + IntToStr(NTrk) + ' copper tracks and ' +" % (proc, rt, rv, at, av),
          "            IntToStr(NVia) + ' vias. Next: %s (%s). DO NOT SAVE YET: first keep-outs, Repour All, connections, DRC.');" % (C.PROC['keepout'], C.NAMES['keepout']),
          'End;']
    C.write(outdir, 'copper', L)
    lasers0 = sum(1 for v in pl.base['vias'] if C.Plan.ends(v) in LASER_SPANS)
    lasers1 = lasers0 + sum(1 for v in plan['vias'] if C.Plan.ends(v) in LASER_SPANS) - sum(
        1 for v in plan['remove_vias'] if C.Plan.ends(v) in LASER_SPANS)
    print('  copper: -%dt -%dv +%dt +%dv; tracks %d -> %d, vias %d -> %d; mark_microvias.py --expect %d (base %d)' % (
        rt, rv, at, av, nt, nt - rt + at, nv, nv - rv + av, lasers1, lasers0))
    return lasers1


LASER_SPANS = {('Top Layer', 'L2-GND'), ('L2-GND', 'L3-SIG'), ('L4-SIG', 'L5-VCC3V3'), ('L5-VCC3V3', 'Bottom Layer')}

if __name__ == '__main__':
    emit(C.Plan(sys.argv[1]), sys.argv[2])

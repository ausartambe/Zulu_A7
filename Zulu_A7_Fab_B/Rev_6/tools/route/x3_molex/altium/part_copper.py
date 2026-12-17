"""part_copper.py -- FabB6_Copper.pas, procedure CopperRev6, from a plan_r6.Plan.  Run through emit_all.py.

Removal goes by key (net | layer | width | ends in 0.1 um).  The base holds identical copies of some tracks; a sorted Delphi string list
keeps one of them, so RT holds each key once and RX every further copy, and the number found must equal 1 + the copies in RX.
"""
import pascal_r6 as S
import plan_r6 as R

F = R.f4
NAME, PROC = 'FabB6_Copper', 'CopperRev6'
VARS = S.VARS + """    AT, AV, RT, RV, RX, RY, FT, FA : TStringList;
    Kill, KillV : TInterfaceList;
"""


def add_parts(pl, per=100):
    """AddPart1..n: one block per net, vias first, as the Rev 5 copper script"""
    lines = []
    for n in sorted({t['net'] for t in pl.at} | {v['net'] for v in pl.av}):
        body = ['V(N, %s, %s, %s, %s, %s, %s);' % (F(v['x']), F(v['y']), F(v['size']), F(v['hole']), S.LY[v['from']], S.LY[v['to']])
                for v in sorted((v for v in pl.av if v['net'] == n), key=pl.key_v)]
        body += ['T(N, %s, %s, %s, %s, %s, %s);' % (S.LY[t['layer']], F(t['w']), F(t['x1']), F(t['y1']), F(t['x2']), F(t['y2']))
                 for t in sorted((t for t in pl.at if t['net'] == n), key=pl.key_t)]
        for i in range(0, len(body), per):
            lines.append((n, body[i:i + per]))
    out, cur, size = [], [], 0
    for n, body in lines:
        if cur and size + len(body) > per:
            out.append(cur)
            cur, size = [], 0
        cur.append((n, body))
        size += len(body)
    out.append(cur)
    parts = []
    for i, p in enumerate(out):
        t = ''.join("    N := NetByName('%s');\n    If N = Nil Then Fail('after: net %s is missing') Else\n    Begin\n%s    End;\n" % (n, n, ''.join('        %s\n' % x for x in b)) for n, b in p)
        parts.append(('AddPart%d' % (i + 1), 'Procedure AddPart%d;\nVar\n    N : IPCB_Net;\nBegin\n%sEnd;\n' % (i + 1, t or '    N := Nil;\n')))
    parts.append(('AddAll', 'Procedure AddAll;\nBegin\n%sEnd;\n' % ''.join('    %s;\n' % n for n, _ in parts)))
    return parts


def emit(pl):
    K, t0, t1 = pl.keys, pl.totals['base'], pl.totals['final']
    n = {k: sum(c.values()) for k, c in K.items()}
    extra = {k: sorted((c - type(c)(set(c))).elements()) for k, c in K.items()}
    nets = sorted({t['net'] for t in pl.at} | {v['net'] for v in pl.av})
    head = ['Fab B Rev 6, step 2, after FabB6_Place.  Plan %s.' % pl.stamp,
            'Removes %d tracks and %d vias, adds %d tracks and %d vias on %d nets, exactly plan.json.  Via types: laser 0.30/0.15 on adjacent' % (n['rt'], n['rv'], n['at'], n['av'], len(nets)),
            'layers, buried 0.27/0.15 L3-L4, through 0.35/0.20.  %d of the removed objects are identical copies of another one: every copy goes.' % (len(extra['rt']) + len(extra['rv']))]
    if pl.again:
        head.append('%d object(s) are removed and added again unchanged, as the plan lists them.' % len(pl.again))
    head += ['Refuses, changing nothing, unless the parts are where FabB6_Place puts them, every net is on the board, the copper is %d + %d, every' % t0,
             'removal key is found exactly as often as planned and no added key is on the board already.',
             'After: each added key exactly once, each removed key gone, %d tracks + %d vias; a miss is DO NOT SAVE.' % t1]
    load = []
    for lst, keys in (('RT', sorted(set(K['rt']))), ('RV', sorted(set(K['rv']))), ('RX', extra['rt']), ('RY', extra['rv']), ('AT', sorted(K['at'])), ('AV', sorted(K['av']))):
        load += S.chunks('Load' + lst, ["%s.Add('%s');" % (lst, k) for k in keys])
    names = S.GUARD + S.BASIC + ['CompOk', 'NetByName', 'LN', 'UM', 'TrackKey', 'ViaKey', 'CuTotals', 'TotalsOk', 'NetWanted', 'V', 'T', 'CountOf', 'Expect', 'Scan',
                                 'CountsBefore', 'AbsentBefore', 'CountsAfter'] + load + add_parts(pl)
    if not n['av']:
        names.remove('V')
    if not n['at']:
        names.remove('T')
    b = S.start(PROC, '    Why : String;\n    i   : Integer;\n')
    b += S.placed(pl, ' (run FabB6_Place > PlaceRev6 first)')
    b += ''.join("    NetWanted('%s', 'before');\n" % x for x in nets)
    b += """    AT := TStringList.Create; AV := TStringList.Create; RT := TStringList.Create; RV := TStringList.Create;
    RX := TStringList.Create; RY := TStringList.Create; FT := TStringList.Create; FA := TStringList.Create;
    AT.Sorted := True; AV.Sorted := True; RT.Sorted := True; RV.Sorted := True;
    LoadRTAll; LoadRVAll; LoadRXAll; LoadRYAll; LoadATAll; LoadAVAll;
    Kill := TInterfaceList.Create; KillV := TInterfaceList.Create;
    TotalsOk(%d, %d, 'before');
    Scan;
    CountsBefore(RT, RX);
    CountsBefore(RV, RY);
    AbsentBefore(AT, RT);
    AbsentBefore(AV, RV);
""" % t0
    b += """    If (RT.Count + RX.Count <> %(rt)d) Or (RV.Count + RY.Count <> %(rv)d) Or (Kill.Count <> %(rt)d) Or (KillV.Count <> %(rv)d) Then
        Fail('before: found ' + IntToStr(Kill.Count) + ' of %(rt)d tracks and ' + IntToStr(KillV.Count) + ' of %(rv)d vias to remove');
    If (AT.Count <> %(at)d) Or (AV.Count <> %(av)d) Then Fail('before: the lists of added keys hold ' + IntToStr(AT.Count) + ' + ' + IntToStr(AV.Count) + ', expected %(at)d + %(av)d');
""" % n
    b += S.refuse(PROC, '        Kill.Free;\n        KillV.Free;\n')          # as the Asar script: no list keeps board objects when the document is closed
    b += """
    For i := 0 To KillV.Count - 1 Do Brd.RemovePCBObject(KillV.Items[i]);
    For i := 0 To Kill.Count - 1 Do Brd.RemovePCBObject(Kill.Items[i]);
    AddAll;
    Brd.ViewManager_FullUpdate;

    { ---- after ---- }
    FT.Free; FA.Free; Kill.Free; KillV.Free;
    FT := TStringList.Create; FA := TStringList.Create;
    Kill := TInterfaceList.Create; KillV := TInterfaceList.Create;
    Scan;
    Kill.Free; KillV.Free;
    CountsAfter(AT, RT);
    CountsAfter(AV, RV);
    TotalsOk(%d, %d, 'after');
""" % t1
    b += S.finish(PROC, "'removed %(rt)d tracks and %(rv)d vias, added %(at)d tracks and %(av)d vias on " % n + '%d nets.' % len(nets) + "' + #13#10 + Info + 'Do not save yet. Next: FabB6_Keepout > KeepoutRev6.'")
    return S.script(NAME, PROC, head, VARS, names, b)

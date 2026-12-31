"""part_keepout.py -- FabB6_Keepout.pas, procedure KeepoutRev6, from a plan_r6.Plan.  Run through emit_all.py.

How the old keep-outs are stored in the PcbDoc (Fills6, read by plan_r6): nine free fills on the Top Layer (layer 1) with the keep-out kind
byte 2, no net, no component, rotation 0, and the restriction byte 0x1f = all five restrictions (via, track, copper, SMD pad, TH pad).  The
new ones are made the way FabB_X3Keepout2.pas and the Asar script made theirs (IsKeepout := True on a default fill), which the Asar save
shows to give the same kind and the same 0x1f.
"""
import pascal_r6 as S
import plan_r6 as R

F = R.f4
NAME, PROC = 'FabB6_Keepout', 'KeepoutRev6'
VARS = S.VARS + '    NKeep, NOther : Integer;\n'


def kbox(pl):
    n = len(pl.fills)
    rows = [('MOLEX-%d' % (i + 1), b) for i, b in enumerate(pl.fills)] + [('3M-%d' % (i + 1), b) for i, b in enumerate(R.KO_OLD)]
    s = '{ box k in board mm: 1..%d the new Molex fills, %d..%d the old 3M fills; returns its name }\n' % (n, n + 1, len(rows))
    s += 'Function KBox(k : Integer; Var x0, y0, x1, y1 : Double) : String;\nBegin\n    Result := \'\';\n'
    for i, (nm, b) in enumerate(rows):
        s += "    If k = %d Then Begin Result := '%s'; x0 := %s; y0 := %s; x1 := %s; y1 := %s; End;\n" % ((i + 1, nm) + tuple(map(F, b)))
    return s + 'End;\n'


def emit(pl):
    n, m = len(pl.fills), len(R.KO_OLD)
    head = ['Fab B Rev 6, step 3, after FabB6_Copper.  Plan %s.' % pl.stamp,
            'Deletes the %d Top keep-out fills of the 3M socket and adds the %d of the Molex: no-layout areas of SD-503398-003 plus 0.10 mm,' % (m, n),
            'pulled back to 0.10 mm from the socket\'s own pads (harness keepouts.json).  Same kind as before: free fill, Top Layer, keep-out, all five',
            'restrictions.  Refuses, changing nothing, unless the parts and the copper are as FabB6_Place and FabB6_Copper leave them, the %d old' % m,
            'fills are there once each and no other keep-out fill is, and no Top copper is closer than 0.089 mm to a new fill (the socket\'s own',
            'pads excepted).  After: %d new, 0 old; a miss is DO NOT SAVE.' % n]
    ex = ''.join(" Or ((O.Component.Name.Text = '%s') And (O.ObjectId = ePadObject))" % r for r in sorted({r for r, _ in pl.near_pads}))
    if ex:                                                            # measured in plan_r6: their copper is clear, their Altium box is not
        head.insert(-1, 'The pads of %s lie 0.09 to 0.15 mm from a fill; their copper was measured by the emitter and they are not boxed here.' % ', '.join(sorted({r for r, _ in pl.near_pads})))
    cc = S.NEW['CheckCopper'].replace('@NEW@', str(n)).replace('@EXEMPT@', ex)
    names = S.GUARD + S.BASIC + ['CompOk', 'LN', 'CuTotals', 'TotalsOk', ('KBox', kbox(pl)), 'NearBox', 'TrackNear', 'NN', ('CheckCopper', cc), 'FillAt']
    b = S.start(PROC, '    Why : String;\n    F : IPCB_Fill;\n    k, nnew, nold, other : Integer;\n    x0, y0, x1, y1 : Double;\n    nm : String;\n')
    b += '    NKeep := 0;\n    NOther := 0;\n'
    b += S.placed(pl, ' (run FabB6_Place > PlaceRev6 first)')
    b += "    TotalsOk(%d, %d, 'before (FabB6_Copper > CopperRev6 done)');\n" % pl.totals['final']
    b += """    For k := %(a)d To %(z)d Do
    Begin
        F := FillAt(k);
        If F = Nil Then Fail('before: the old fill ' + KBox(k, x0, y0, x1, y1) + ' is not there exactly once');
    End;
    If NKeep <> %(m)d Then Fail('before: the board holds ' + IntToStr(NKeep) + ' keep-out fills, expected the %(m)d of the 3M');
    other := NOther;
    CheckCopper;
""" % dict(a=n + 1, z=n + m, m=m)
    b += S.refuse(PROC)
    b += """
    PCBServer.PreProcess;
    Try
        For k := %(a)d To %(z)d Do
        Begin
            F := FillAt(k);
            If F <> Nil Then Brd.RemovePCBObject(F);
        End;
        For k := 1 To %(n)d Do
        Begin
            nm := KBox(k, x0, y0, x1, y1);
            F := PCBServer.PCBObjectFactory(eFillObject, eNoDimension, eCreate_Default);
            F.X1Location := Brd.XOrigin + MMsToCoord(x0);
            F.Y1Location := Brd.YOrigin + MMsToCoord(y0);
            F.X2Location := Brd.XOrigin + MMsToCoord(x1);
            F.Y2Location := Brd.YOrigin + MMsToCoord(y1);
            F.Rotation := 0;
            F.Layer := eTopLayer;
            F.IsKeepout := True;
            Brd.AddPCBObject(F);
        End;
    Finally
        PCBServer.PostProcess;
    End;
    Brd.ViewManager_FullUpdate;

    { ---- after ---- }
    nnew := 0;
    nold := 0;
    For k := 1 To %(n)d Do
    Begin
        F := FillAt(k);
        If F <> Nil Then nnew := nnew + 1 Else Fail('after: the new fill ' + KBox(k, x0, y0, x1, y1) + ' is not there exactly once');
    End;
    For k := %(a)d To %(z)d Do
    Begin
        F := FillAt(k);
        If F <> Nil Then nold := nold + 1;
    End;
    If nold <> 0 Then Fail('after: ' + IntToStr(nold) + ' old fill(s) still there');
    If NKeep <> %(n)d Then Fail('after: the board holds ' + IntToStr(NKeep) + ' keep-out fills, expected %(n)d');
    If NOther <> other Then Fail('after: the other fills went from ' + IntToStr(other) + ' to ' + IntToStr(NOther));
    TotalsOk(%(t)d, %(v)d, 'after');
""" % dict(a=n + 1, z=n + m, n=n, t=pl.totals['final'][0], v=pl.totals['final'][1])
    b += S.finish(PROC, "'the %d keep-out fills of the 3M are gone, ' + IntToStr(nnew) + ' of %d Molex Top keep-out fills are in. ' + #13#10 + Info + " % (m, n) +
                  "'Do not save yet. Next: Tools > Polygon Pours > Repour All, then FabB6_Conn > ConnRev6.'")
    return S.script(NAME, PROC, head, VARS, names, b)

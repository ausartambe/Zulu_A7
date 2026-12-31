"""part_place.py -- FabB6_Place.pas, procedure PlaceRev6, from a plan_r6.Plan.  Run through emit_all.py."""
import pascal_r6 as S
import plan_r6 as R

F = R.f4
NAME, PROC = 'FabB6_Place', 'PlaceRev6'
# limits of the revision text (FabB5_Title.pas): its box against the mask openings of C123-2 below and R134-2 above
REV_BOX = """(MX(R.Left) < 41.8583) Or (MX(R.Left) > 42.6583) Or (MY(R.Bottom) < 14.9150) Or (MX(R.Right) < 48.9250) Or (MX(R.Right) > 49.2250) Or (MY(R.Top) > 16.3350)"""


def rev_text(var, txt, stage, o):
    x, y = [F(R.D.mm(v)) for v in o.pts[0]]
    h, w = R.D.mm(o.nums[0]), R.D.mm(o.nums[1])
    return """    %(v)s := OneTextAt(eBottomOverlay, '%(t)s', %(x)s, %(y)s, %(r).1f, 0.002, Why);
    If %(v)s = Nil Then Fail('%(s)s: ' + Why)
    Else
    Begin
        If Not %(v)s.MirrorFlag Then Fail('%(s)s: %(t)s is not mirrored');
        If %(v)s.UseTTFonts Then Fail('%(s)s: %(t)s uses a TrueType font');
        If (Abs(CoordToMMs(%(v)s.Size) - %(h).4f) > 0.005) Or (Abs(CoordToMMs(%(v)s.Width) - %(w).4f) > 0.005) Then Fail('%(s)s: %(t)s is not %(h).2f / %(w).2f mm');
        R := %(v)s.BoundingRectangle;
        If %(box)s Then
            Fail('%(s)s: %(t)s box ' + BoxStr(%(v)s) + ' is outside Left 41.8583..42.6583, Bottom >= 14.9150 (C123-2), Right 48.9250..49.2250, Top <= 16.3350 (R134-2)');
        Info := Info + '%(s)s %(t)s: ' + BoxStr(%(v)s) + #13#10;
    End;
""" % dict(v=var, t=txt, s=stage, x=x, y=y, r=o.nums[2], h=h, w=w, box=REV_BOX)


def emit(pl):
    npad = 14 + sum(len(m['to']) for m in pl.moves)
    xp, w = pl.x3, []
    head = ['Fab B Rev 6, step 1, after the ECO (X3 is the Molex 503398-1892 at the place of the 3M) and before FabB6_Copper.  Plan %s.' % pl.stamp,
            '  X3    (%s, %s) rot %g -> (%s, %s) rot %g TOP, card mouth WEST; pad B on GND' % (F(pl.org_eco[0]), F(pl.org_eco[1]), R.ROT_ECO, F(pl.org[0]), F(pl.org[1]), R.ROT)]
    for m in pl.moves:
        head.append('  %-5s (%s, %s) rot %g -> (%s, %s) rot %g BOTTOM' % (m['ref'], F(m['org0'][0]), F(m['org0'][1]), m['rot0'], F(m['org1'][0]), F(m['org1'][1]), m['rot1']))
    for s in pl.silk_moves:
        head.append('  text %s on the %s (%s, %s) -> (%s, %s)' % ((s['text'], R.D.LAYER[s['layer']]) + tuple(map(F, s['from'] + s['to']))))
    head += ['  free Bottom Overlay text %s -> %s, string only' % (R.REV_OLD, R.REV_NEW),
             'PlaceRN: rotation, then origin; accepted only when two named pads land within 0.001 mm.  Dot, outline and 3D body ride with the part.',
             'Refuses, changing nothing, unless footprint, pads, nets, hidden texts, the one 3D body X3 brings along, the texts and the copper',
             '(%d + %d) are as expected.  After: %d pads within 0.001 mm with their nets; a miss is DO NOT SAVE.' % (pl.totals['base'] + (npad,))]
    # ---------------------------------------------------------------- before
    b = S.start(PROC, '    Why : String;\n    G : IPCB_Net;\n    TT, TC : IPCB_Text;\n    R : TCoordRect;\n')
    b += S.comp(pl, 'X3', 'before', '0.002') + "    ShowOk('X3', 'before', False, 14);\n"
    for n in R.P.PADS:
        if n != 'B':
            b += "    PrePad('X3', '%s', '%s', %s, %s);\n" % (n, pl.net[n], F(xp[n]['from'][0]), F(xp[n]['from'][1]))
    xb, yb = F(xp['B']['from'][0]), F(xp['B']['from'][1])
    b += """    If PadOk('X3', 'B', 'GND', %s, %s, 0.002, Why) Then Info := Info + 'before: X3-B is on GND already' + #13#10
    Else
    Begin
        If PadOk('X3', 'B', '', %s, %s, 0.002, Why) Then Info := Info + 'before: X3-B has no net' + #13#10 Else Fail('before: ' + Why);
    End;
""" % (xb, yb, xb, yb)
    b += "    BodyOk('X3', %s, %s, %s, %s, 'before');\n" % tuple(map(F, pl.body['from']))
    b += "    DotOk('X3', %s, %s, 0.003, 'before');\n" % tuple(map(F, pl.dot['from']))
    for m in pl.moves:
        b += S.comp(pl, m['ref'], 'before') + "    ShowOk('%s', 'before', False, %d);\n" % (m['ref'], len(m['from']))
        for n in sorted(m['from']):
            b += "    PrePad('%s', '%s', '%s', %s, %s);\n" % (m['ref'], n, m['nets'][n], F(m['from'][n][0]), F(m['from'][n][1]))
        b += "    BodyOk('%s', %s, %s, %s, %s, 'before');\n" % ((m['ref'],) + tuple(map(F, m['body0'])))
    b += "    G := NetByName('GND');\n    If G = Nil Then Fail('before: net GND is not on the board');\n"
    b += rev_text('TT', R.REV_OLD, 'before', pl.rev_text)
    for ly in ('eTopOverlay', 'eBottomOverlay'):
        b += "    TextOk(%s, '%s', 0, 0, 0, 0, 0, 'before');\n" % (ly, R.REV_NEW)
    for s in pl.silk_moves:
        t = (S.OVL[s['layer']], s['text'].replace("'", "''"))
        b += "    TextOk(%s, '%s', %s, %s, %.1f, %d, 1, 'before');\n" % (t + (F(s['from'][0]), F(s['from'][1]), s['rot'], s['all']))
    for r, p in (('R134', '2'), ('C123', '2')):                       # the two openings the text box limits stand for
        o = next(o for o in pl.B.of('pad', r) if o.name == p)
        b += "    PrePad('%s', '%s', '%s', %s, %s);\n" % (r, p, o.net, F(R.D.mm(o.pts[0][0])), F(R.D.mm(o.pts[0][1])))
    b += "    TotalsOk(%d, %d, 'before');\n" % pl.totals['base']
    b += S.refuse(PROC)
    # ---------------------------------------------------------------- apply
    b += "\n    { ---- apply ---- }\n    PCBServer.PreProcess;\n    Try\n"
    b += "        PlaceRN('X3', %.1f, %s, %s, '1', %s, %s, 'G3', %s, %s);\n" % ((R.ROT, F(pl.org[0]), F(pl.org[1])) + tuple(map(F, xp['1']['to'] + xp['G3']['to'])))
    b += "        SetPadNet('X3', 'B', G);\n"
    for m in pl.moves:
        p, r = m['anchor']
        b += "        PlaceRN('%s', %.1f, %s, %s, '%s', %s, %s, '%s', %s, %s);\n" % ((m['ref'], m['rot1'], F(m['org1'][0]), F(m['org1'][1]), p) + tuple(map(F, m['to'][p])) + (r,) + tuple(map(F, m['to'][r])))
    for s in pl.silk_moves:
        b += "        MoveText(%s, '%s', %s, %s, %.1f, %s, %s);\n" % (S.OVL[s['layer']], s['text'], F(s['from'][0]), F(s['from'][1]), s['rot'], F(s['to'][0]), F(s['to'][1]))
    b += """        TT.BeginModify;
        TT.Text := '%s';
        TT.EndModify;
        TT.GraphicallyInvalidate;
    Finally
        PCBServer.PostProcess;
    End;
    Brd.ViewManager_FullUpdate;

    { ---- after ---- }
""" % R.REV_NEW
    # ---------------------------------------------------------------- after
    b += S.comp(pl, 'X3', 'after') + "    ShowOk('X3', 'after', False, 14);\n"
    for n in R.P.PADS:
        b += "    VPad('X3', '%s', '%s', %s, %s);\n" % (n, pl.net[n], F(xp[n]['to'][0]), F(xp[n]['to'][1]))
    b += "    MouthOk('after');\n"
    b += "    BodyOk('X3', %s, %s, %s, %s, 'after');\n" % tuple(map(F, pl.body['to']))
    b += "    DotOk('X3', %s, %s, 0.001, 'after');\n" % tuple(map(F, pl.dot['to']))
    for m in pl.moves:
        b += S.comp(pl, m['ref'], 'after') + "    ShowOk('%s', 'after', False, %d);\n" % (m['ref'], len(m['to']))
        for n in sorted(m['to']):
            b += "    VPad('%s', '%s', '%s', %s, %s);\n" % (m['ref'], n, m['nets'][n], F(m['to'][n][0]), F(m['to'][n][1]))
        b += "    BodyOk('%s', %s, %s, %s, %s, 'after');\n" % ((m['ref'],) + tuple(map(F, m['body1'])))
    b += "    If NPadOk <> %d Then Fail('after: ' + IntToStr(NPadOk) + ' of %d pads in place');\n" % (npad, npad)
    b += rev_text('TC', R.REV_NEW, 'after', pl.rev_text)
    for ly in ('eTopOverlay', 'eBottomOverlay'):
        b += "    TextOk(%s, '%s', 0, 0, 0, 0, 0, 'after');\n" % (ly, R.REV_OLD)
    for s in pl.silk_moves:
        t = (S.OVL[s['layer']], s['text'])
        b += "    TextOk(%s, '%s', %s, %s, %.1f, %d, 1, 'after');\n" % (t + (F(s['to'][0]), F(s['to'][1]), s['rot'], s['all']))
        b += "    TextOk(%s, '%s', %s, %s, %.1f, %d, 0, 'after');\n" % (t + (F(s['from'][0]), F(s['from'][1]), s['rot'], s['all']))
    b += "    TotalsOk(%d, %d, 'after');\n" % pl.totals['base']
    what = 'X3%s placed; ' % (' and %d Bottom part(s)' % len(pl.moves) if pl.moves else '')
    tail = ' of %d pads within 0.001 mm with their nets; X3-B on GND; card mouth WEST; dot and 3D body in place; %ssilk %s. ' % (
        npad, '%d label(s) moved; ' % len(pl.silk_moves) if pl.silk_moves else '', R.REV_NEW)
    b += S.finish(PROC, "'%s' + IntToStr(NPadOk) + %s + #13#10 + Info + 'Do not save yet. Next: FabB6_Copper > CopperRev6.'" % (what, S.q(tail)))
    names = S.GUARD + S.BASIC + ['VPad', 'CompOk', 'ShowOk', 'OwnArc', 'PlaceAt', 'PadAt', 'PlaceRN', 'NetByName', 'LN', 'CuTotals', 'TotalsOk', 'DotOk', 'BodyCount', 'BodyOk',
                                 'FreeText', 'OneTextAt', 'BoxStr', 'SetPadNet', 'MouthOk', 'TextOk'] + (['MoveText'] if pl.silk_moves else [])
    return S.script(NAME, PROC, head, S.VARS, names, b)

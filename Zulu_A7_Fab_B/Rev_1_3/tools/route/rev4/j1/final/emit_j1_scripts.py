"""emit_j1_scripts.py -- judge stage 2026-12-11 (Fab B Rev 4: J1 1.27 mm west, board cut to 2.70 in, title ZULU A7 +
Bottom REV 2.7; judged plan B v6, tools/route/rev4/j1/DECISION.md): writes the non-copper Altium DelphiScripts into
tools/ (NEW file and procedure names: Altium caches compiled .pas by file name).
    python -B tools/route/rev4/j1/final/emit_j1_scripts.py [--force]
Writes (tools/):
  FabB4_J1Place.pas / .PrjScr  procedure PlaceJ1Rev4: J1 (Top, rot 90) and R26 R29 R32 R90 R93 (Bottom) to
                               final/placement.json "new" (PlaceRN with NAMED anchor pads: rotation, then origin,
                               accepted only when both anchors land within 0.001 mm).  Preconditions: the JTAG step is on
                               the board (its seven movers at jtag/final/placement.json "new"), the six parts at their
                               post-JTAG origins / rotations / sides with designators and comments hidden, all 22 pads
                               with their nets at their post-JTAG places, J1's single Top Overlay arc (pin-1 dot) at
                               (63.40, 19.05) r 0.10 w 0.20.  After: origins, 22 pads within 0.001 mm with nets, the dot at
                               (62.13, 19.05) (it is J1-owned and rides with J1), designators / comments still hidden.
  FabB4_Outline.pas / .PrjScr  procedure OutlineRev4: the no-PMOD NoPmod_Board.pas method (Rev_1 / Rev_2 / Rev_4 ran it):
                               the four Mechanical 1 edge tracks of the 69.85 x 25.40 rectangle replaced by 68.58 x 25.40
                               ones (Edge() copied verbatim), PCB:PlaceBoardOutline from the selected tracks, then the two
                               plane polygons' east vertices 69.60 -> 68.33 (0.25 pullback kept) and Rebuild.  Refuses
                               unless J1 is placed, Mechanical 1 holds exactly the four old edges, the outline vertices
                               are on x 0 / 69.85 with box 0,0..69.85,25.40, and exactly the two plane polygons exist with
                               two vertices on x 69.60 and the rest on 0.25.  After: the same probes on 68.58 / 68.33.
  FabB4_Title.pas / .PrjScr    procedure TitleRev4: Top 'ZULU A7 2.2' (37.70, 3.77) re-lettered 'ZULU A7' and moved to
                               (40.30, 3.77) (1.30 / 0.18 kept, old centre kept); NEW Bottom Overlay 'REV 2.7' MIRRORED
                               1.00 / 0.15 at (49.00, 15.125) rot 0 (fix stage 2026-12-11: was 15.20; 0.075 S balances
                               the R134-2 / C123-2 mask-opening allowances at 0.145 each).  Refuses unless exactly one
                               'ZULU A7 2.2', no free 'ZULU A7' and no free 'REV 2.7' on either overlay, the title's measured
                               box is inside the envelope of the model box, AND the title's measured Top / Bottom offsets
                               are inside the REV text's own north / south tolerance (a readback that would put REV 2.7 past
                               its legality limit refuses before any write; the emitter asserts the title envelope sits
                               inside the REV tolerance, so there is no accept-then-DO-NOT-SAVE band); the post-check is
                               RELATIVE to that measured box (the box offset Altium shows for the old text must reappear on
                               the new one) plus the per-side legality allowances of final/title_margins.json.
  FabB4_J1Conn.pas / .PrjScr   procedure RebuildConnRev4J1: tools/FabB4_Conn.pas with the name and the log changed.
  FabB4_J1Check.pas / .PrjScr  procedure CheckRev4J1: READ-ONLY probe of all of it (JTAG movers, J1-step movers, 22 pads,
                               the dot, Mechanical 1 edges, board outline vertices / box, plane vertices, title, REV, every
                               added / removed copper key, the via counts at every touched site).
Pascal blocks VARS / GUARD / HELPERS / PADS / TEXTS / PLACE / VIACOUNT / SHOW / COUNTOF are taken from
tools/route/rev4/jtag/final/emit_rev4_scripts.py, whose prove_blocks() proves them byte-equal to the Rev_3 generators
of scripts that ran (re-run here); OwnArc is copied from Rev_3 tools/FabB3_Silk.pas (ran); Edge from no-PMOD
Rev_2 tools/NoPmod_Board.pas (ran); TrackKey / ViaKey / LN / UM are emit_delta's text from tools/FabBCopper_Rev4J1.pas.
"""
import hashlib
import importlib.util
import json
import os
import re
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
J1 = os.path.dirname(HERE)
TOOLS = os.path.abspath(os.path.join(J1, '..', '..', '..'))
REV4 = os.path.dirname(TOOLS)
ZULU = os.path.dirname(os.path.dirname(REV4))
R3T = os.path.join(os.path.dirname(REV4), 'Rev_1_2', 'tools')
NPM = os.path.join(ZULU, 'Zulu_A7_no_pmod')
JT_FINAL = os.path.join(TOOLS, 'route', 'rev4', 'jtag', 'final')
STAMP = '2026-12-11'
MD5 = {'final_plan.json': '3fb3ee95753735cbcd2aa928facd1db4', 'base_moved.json': 'cca12d47b57e0aabeaa29119fa937c7c',
       'placement.json': '1cb3c014367290e2718ecbddf7e74065', 'spots.json': 'cbc135bb5c8dc2fded81e642e22a6964',
       'spec.json': '650ec78e780de3e1175aa9538f297064'}
E4_PY = os.path.join(JT_FINAL, 'emit_rev4_scripts.py')
JT_PLACEMENT = os.path.join(JT_FINAL, 'placement.json')
JT_PLACEMENT_MD5 = 'fd9b01dc111b01d5abbaa062b7436d76'
COPPER_PAS = os.path.join(TOOLS, 'FabBCopper_Rev4J1.pas')
CONN_SRC = os.path.join(TOOLS, 'FabB4_Conn.pas')
SILK3 = os.path.join(R3T, 'FabB3_Silk.pas')
NOPMOD_BOARD = os.path.join(NPM, 'Rev_2', 'tools', 'NoPmod_Board.pas')
BS = chr(92)
LOG_JT = 'C:' + BS.join(['', 'Users', 'tambe', 'Documents', 'Electronics', 'Zulu_A7', 'Zulu_A7_Fab_B', 'Rev_4', 'tools',
                         'route', 'rev4', 'jtag', 'final', 'connections_after_rev4.txt'])
LOG_J1 = 'C:' + BS.join(['', 'Users', 'tambe', 'Documents', 'Electronics', 'Zulu_A7', 'Zulu_A7_Fab_B', 'Rev_4', 'tools',
                         'route', 'rev4', 'j1', 'final', 'connections_after_j1.txt'])
JTAG5 = ('FabB4_JtagPlace.pas', 'FabBCopper_Rev4Jtag.pas', 'FabB4_Silk.pas', 'FabB4_Conn.pas', 'FabB4_Check.pas')
NEW6 = ('FabB4_J1Place.pas', 'FabB4_Outline.pas', 'FabBCopper_Rev4J1.pas', 'FabB4_Title.pas', 'FabB4_J1Conn.pas',
        'FabB4_J1Check.pas')
# proven set (scripts that already ran): Rev_4 tools/FabB*.pas except the JTAG scripts (not applied yet) and this step's,
# Rev_3 tools/FabB3_*.pas + FabBCopper_LD6.pas, no-PMOD Rev_1 / Rev_2 / Rev_4 tools/*.pas
CORPUS = sorted([os.path.join(TOOLS, n) for n in os.listdir(TOOLS) if n.startswith('FabB') and n.endswith('.pas')
                 and n not in JTAG5 + NEW6] +
                [os.path.join(R3T, n) for n in os.listdir(R3T) if (n.startswith('FabB3_') and n.endswith('.pas')) or n == 'FabBCopper_LD6.pas'] +
                [os.path.join(NPM, r, 'tools', n) for r in ('Rev_1', 'Rev_2', 'Rev_4')
                 for n in os.listdir(os.path.join(NPM, r, 'tools')) if n.endswith('.pas')])
MOVERS = [('J1', '2X06', False, 12, '1', '12'), ('R26', 'R0201', True, 2, '1', '2'), ('R29', 'R0201', True, 2, '1', '2'),
          ('R32', 'R0201', True, 2, '1', '2'), ('R90', 'R0201', True, 2, '1', '2'), ('R93', 'R0201', True, 2, '1', '2')]
W_OLD, W_NEW, H = 69.85, 68.58, 25.40
PB = 0.25
TITLE_OLD, TITLE_NEW, REV = 'ZULU A7 2.2', 'ZULU A7', 'REV 2.7'
DOT_FROM, DOT_TO = (63.40, 19.05), (62.13, 19.05)
GATE = os.path.join(HERE, 'gates', 'B')
f4 = lambda v: '%.4f' % v  # noqa: E731
# fix stage 2026-12-11: released silkscreen Gerbers that calibrate the title text (read-only; same stroke font, 1.30 / 0.18)
FABB = os.path.dirname(REV4)
PO = os.path.join('Imported zulu_a7.PrjPcb', 'Project Outputs for zulu_a7_fab_b')
GTO_REV2 = (os.path.join(FABB, 'Rev_1_1', PO, 'zulu_a7_fab_b.GTO'), 'df09d4240ef09acc4a599b6c3b748e4c')   # 'ZULU A7 2.2' at (37.70, 3.77)
GTO_REV3 = (os.path.join(FABB, 'Rev_1_2', PO, 'zulu_a7_fab_b.GTO'), '1e369d7b50916ebdf8aed3e5c301ebc5')   # 'ZULU A7' at (38.00, 3.77)
REV3_TITLE_X = 38.00


def md5(p):
    with open(p, 'rb') as f:
        return hashlib.md5(f.read()).hexdigest()


def rd(p):
    with open(p, newline='') as f:
        return f.read()


def jl(p):
    with open(p) as f:
        return json.load(f)


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


E4 = load_module('emit_rev4_scripts', E4_PY)
VARS, GUARD, HELPERS, PADS, TEXTS, PLACE, VIACOUNT, SHOW, COUNTOF = (E4.VARS, E4.GUARD, E4.HELPERS, E4.PADS, E4.TEXTS,
                                                                     E4.PLACE, E4.VIACOUNT, E4.SHOW, E4.COUNTOF)


def gerber_ink(path, win, apw):
    """ink box (stroke edges) of the D01 G01 draws of the round aperture of diameter apw wholly inside win, RS-274X
    FSLAX44Y44 mm absolute (Altium, board origin 0|0)"""
    txt = rd(path)
    ap = {int(a): float(d) for a, d in re.findall(r'%ADD(\d+)C,([\d.]+)\*%', txt)}
    cur, x, y, mode, segs = None, 0.0, 0.0, 'G01', []
    for ln in txt.split('*'):
        ln = ln.strip()
        m = re.fullmatch(r'D(\d+)', ln)
        if m and int(m.group(1)) >= 10:
            cur = int(m.group(1))
            continue
        if ln in ('G01', 'G02', 'G03'):
            mode = ln
            continue
        m = re.fullmatch(r'(G0[123])?(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+))?(?:J(-?\d+))?D0([123])', ln)
        if not m:
            continue
        mode = m.group(1) or mode
        nx = int(m.group(2)) / 1e4 if m.group(2) else x
        ny = int(m.group(3)) / 1e4 if m.group(3) else y
        if int(m.group(6)) == 1 and mode == 'G01' and abs(ap.get(cur, -1) - apw) < 1e-9 and \
                win[0] <= min(x, nx) and max(x, nx) <= win[2] and win[1] <= min(y, ny) and max(y, ny) <= win[3]:
            segs.append((x, y, nx, ny))
        x, y = nx, ny
    assert segs, (path, win, apw)
    r = apw / 2
    return (round(min(min(a[0], a[2]) for a in segs) - r, 4), round(min(min(a[1], a[3]) for a in segs) - r, 4),
            round(max(max(a[0], a[2]) for a in segs) + r, 4), round(max(max(a[1], a[3]) for a in segs) + r, 4))


def title_calibration(SIL):
    """the title's ink on the released Gerbers vs the model box: L / B / T coincide (0.001), the Right edge depends on
    the last glyph ('2' of 'ZULU A7 2.2' ends 0.2211 short of the model, '7' of 'ZULU A7' 0.0028 short), so the re-lettered
    title's Right readback moves by the ink shift, not the model shift (the JTAG step's CheckRev4 readback, x 37.520..51.526
    y 3.590..5.250, is that ink grown by w/2 = 0.09 on every side)"""
    for pth, m in (GTO_REV2, GTO_REV3):
        assert md5(pth) == m, (pth, md5(pth))
    tb, ta = SIL['title_before'], SIL['title_after']
    io = gerber_ink(GTO_REV2[0], (37.0, 3.3, 52.5, 5.4), tb['stroke'])
    i3 = gerber_ink(GTO_REV3[0], (37.0, 3.3, 47.5, 5.4), ta['stroke'])
    dx = ta['x'] - REV3_TITLE_X
    inew = (i3[0] + dx, i3[1], i3[2] + dx, i3[3])
    B0, TA = tb['box'], ta['box']
    for k in (0, 1, 3):
        assert abs((io[k] - B0[k]) - (inew[k] - TA[k])) <= 0.001, ('glyph-dependent side', k, io, inew, B0, TA)
    corr = round((inew[2] - TA[2]) - (io[2] - B0[2]), 4)
    return {'ink_old': io, 'ink_new': [round(v, 4) for v in inew], 'right_corr': corr}


def own_arc_block():
    m = re.search(r'^\{ the single Top Overlay arc owned by Cm.*?^End;\n', rd(SILK3), re.S | re.M)
    assert m
    return '\n' + m.group(0)


def edge_block():
    m = re.search(r'^Procedure Edge\(Board : IPCB_Board; ax1, ay1, ax2, ay2 : Double\);\n.*?^End;\n', rd(NOPMOD_BOARD), re.S | re.M)
    assert m
    return '\n' + m.group(0)


OUTLINE = r"""
{ Mechanical 1 tracks: how many there are }
Function Mech1Count : Integer;
Var
    It : IPCB_BoardIterator;
    T  : IPCB_Track;
Begin
    Result := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTrackObject));
    It.AddFilter_LayerSet(MkSet(eMechanical1));
    It.AddFilter_Method(eProcessAll);
    T := It.FirstPCBObject;
    While T <> Nil Do
    Begin
        Result := Result + 1;
        T := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

{ Mechanical 1 tracks from (X1, Y1) to (X2, Y2) (either order, 0.002 mm), 0.10 mm wide, not in a component; AddKill: also
  collect them in Kill }
Function EdgeCount(X1, Y1, X2, Y2 : Double; AddKill : Boolean) : Integer;
Var
    It : IPCB_BoardIterator;
    T  : IPCB_Track;
    a, b : Boolean;
Begin
    Result := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTrackObject));
    It.AddFilter_LayerSet(MkSet(eMechanical1));
    It.AddFilter_Method(eProcessAll);
    T := It.FirstPCBObject;
    While T <> Nil Do
    Begin
        a := (Abs(MX(T.X1) - X1) < 0.002) And (Abs(MY(T.Y1) - Y1) < 0.002) And (Abs(MX(T.X2) - X2) < 0.002) And (Abs(MY(T.Y2) - Y2) < 0.002);
        b := (Abs(MX(T.X1) - X2) < 0.002) And (Abs(MY(T.Y1) - Y2) < 0.002) And (Abs(MX(T.X2) - X1) < 0.002) And (Abs(MY(T.Y2) - Y1) < 0.002);
        If (a Or b) And (Abs(CoordToMMs(T.Width) - 0.1) < 0.002) And (Not T.InComponent) Then
        Begin
            Result := Result + 1;
            If AddKill Then Kill.Add(T);
        End;
        T := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

{ the four Mechanical 1 edges of the W x 25.40 rectangle, each exactly once, and nothing else on Mechanical 1 }
Procedure EdgesOk(W : Double; Stage : String);
Var
    n1, n2, n3, n4, nall : Integer;
Begin
    n1 := EdgeCount(0, 0, W, 0, False);
    n2 := EdgeCount(W, 0, W, 25.4, False);
    n3 := EdgeCount(W, 25.4, 0, 25.4, False);
    n4 := EdgeCount(0, 25.4, 0, 0, False);
    nall := Mech1Count;
    If (n1 <> 1) Or (n2 <> 1) Or (n3 <> 1) Or (n4 <> 1) Or (nall <> 4) Then
        Fail(Stage + ': Mechanical 1 holds ' + IntToStr(nall) + ' tracks; edges of the ' + FormatFloat('0.00', W) +
             ' x 25.40 rectangle (S, E, N, W) found ' + IntToStr(n1) + IntToStr(n2) + IntToStr(n3) + IntToStr(n4) + ' times (each must be 1, 4 tracks in all)');
End;

{ Brd.BoardOutline: 4 or 5 vertices, every vertex x on 0 or W (two on W), box 0,0 .. W,25.40 (0.002 mm) }
Procedure OutlineOk(W : Double; Stage : String);
Var
    k, n, ne : Integer;
    Seg : TPolySegment;
    x : Double;
    s : String;
    R : TCoordRect;
Begin
    n := Brd.BoardOutline.PointCount;
    ne := 0;
    s := '';
    For k := 0 To n - 1 Do
    Begin
        Seg := Brd.BoardOutline.Segments[k];
        x := MX(Seg.vx);
        s := s + FormatFloat('0.000', x) + ' ';
        If Abs(x - W) <= 0.002 Then ne := ne + 1
        Else If Abs(x) > 0.002 Then Fail(Stage + ': board outline vertex x ' + FormatFloat('0.0000', x) + ' is neither 0 nor ' + FormatFloat('0.00', W));
    End;
    If (n < 4) Or (n > 5) Or (ne <> 2) Then
        Fail(Stage + ': board outline has ' + IntToStr(n) + ' vertices, ' + IntToStr(ne) + ' of them on x ' + FormatFloat('0.00', W) + ' (expected 4 or 5, and 2): x ' + s);
    R := Brd.BoardOutline.BoundingRectangle;
    If (Abs(MX(R.Left)) > 0.002) Or (Abs(MY(R.Bottom)) > 0.002) Or (Abs(MX(R.Right) - W) > 0.002) Or (Abs(MY(R.Top) - 25.4) > 0.002) Then
        Fail(Stage + ': board outline box x ' + FormatFloat('0.0000', MX(R.Left)) + '..' + FormatFloat('0.0000', MX(R.Right)) + ' y ' +
             FormatFloat('0.0000', MY(R.Bottom)) + '..' + FormatFloat('0.0000', MY(R.Top)) + ', expected 0..' + FormatFloat('0.00', W) + ' x 0..25.40');
    Info := Info + Stage + ' outline: ' + IntToStr(n) + ' vertices, x ' + s + '; box x ' + FormatFloat('0.000', MX(R.Left)) + '..' +
            FormatFloat('0.000', MX(R.Right)) + ' y ' + FormatFloat('0.000', MY(R.Bottom)) + '..' + FormatFloat('0.000', MY(R.Top)) + #13#10;
End;

{ every polygon of the board into Polys }
Procedure FindPolys;
Var
    It : IPCB_BoardIterator;
    P  : IPCB_Polygon;
Begin
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(ePolyObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    P := It.FirstPCBObject;
    While P <> Nil Do
    Begin
        Polys.Add(P);
        P := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

{ the polygon of Polys named Nm (Nil when not exactly one) }
Function PolyNamed(Nm : String) : IPCB_Polygon;
Var
    i, n : Integer;
    P : IPCB_Polygon;
Begin
    Result := Nil;
    n := 0;
    For i := 0 To Polys.Count - 1 Do
    Begin
        P := Polys.Items[i];
        If P.Name = Nm Then
        Begin
            Result := P;
            n := n + 1;
        End;
    End;
    If n <> 1 Then Result := Nil;
End;

{ plane polygon Nm: on layer Ly, net Net, 4 or 5 vertices, exactly two of them on x XE and the others on x X0 (0.002 mm) }
Procedure PolyOk(Nm : String; Ly : TLayer; Net : String; X0, XE : Double; Stage : String);
Var
    P : IPCB_Polygon;
    k, n, ne, nbad : Integer;
    Seg : TPolySegment;
    x : Double;
    s, nn : String;
Begin
    P := PolyNamed(Nm);
    If P = Nil Then Begin Fail(Stage + ': not exactly one polygon named ' + Nm); Exit; End;
    nn := '';
    If P.Net <> Nil Then nn := P.Net.Name;
    If P.Layer <> Ly Then Fail(Stage + ': polygon ' + Nm + ' is not on its plane layer');
    If nn <> Net Then Fail(Stage + ': polygon ' + Nm + ' net is "' + nn + '", expected "' + Net + '"');
    n := P.PointCount;
    ne := 0;
    nbad := 0;
    s := '';
    For k := 0 To n - 1 Do
    Begin
        Seg := P.Segments[k];
        x := MX(Seg.vx);
        s := s + FormatFloat('0.000', x) + ' ';
        If Abs(x - XE) <= 0.002 Then ne := ne + 1
        Else If Abs(x - X0) > 0.002 Then nbad := nbad + 1;
    End;
    If (n < 4) Or (n > 5) Or (ne <> 2) Or (nbad <> 0) Then
        Fail(Stage + ': polygon ' + Nm + ' vertex x ' + s + '(expected 4 or 5 vertices, two on ' + FormatFloat('0.00', XE) + ', the rest on ' + FormatFloat('0.00', X0) + ')');
    Info := Info + Stage + ' ' + Nm + ' x ' + s + #13#10;
End;
"""


def place_script(PL, JPL):
    cur, new, pads, before = PL['current'], PL['new'], PL['pads'], PL['pads_before']
    hdr = """{ FabB4_J1Place.pas -- GENERATED %s by tools/route/rev4/j1/final/emit_j1_scripts.py; do not edit by hand.
  Fab B Rev 4 J1 step (owner 2026-12-11: J1 west, board 2.70 in; judged plan B v6, tools/route/rev4/j1/DECISION.md).
  RUN FIRST, on the saved post-JTAG board.  Moves (origins mm, Components6-calibrated in j1/final/placement.json):
%s
  Rev_3 PlaceRN pattern with NAMED anchor pads (set rotation, then origin; accepted only when both anchors land within
  0.001 mm).  A placement moves component primitives only (J1's pin-1 dot arc, Mechanical 7 outline, hidden designator /
  comment and 3D body ride with J1); the free copper stays, so j1/final/base_moved.json is what FabBCopper_Rev4J1 expects.
  Preconditions (nothing changes unless ALL hold): the JTAG step's seven movers at jtag/final/placement.json "new"; the six
  parts' footprint, side, origin (0.002 mm) and rotation; designators and comments hidden; pad counts; all 22 pads' names,
  nets and places (0.002 mm); J1 owns exactly one Top Overlay arc, at %s r 0.10 w 0.20.  After: origins, 22 pads within
  0.001 mm with their nets, designators / comments still hidden, J1's dot at %s; any miss is DO NOT SAVE.
  Procedure PlaceJ1Rev4. }
""" % (STAMP, '\n'.join('    %-4s %s rot %g %s -> %s rot %g %s' % (r, E4.xy(cur[r]), cur[r]['rot'], cur[r]['layer'], E4.xy(new[r]),
                                                                  new[r]['rot'], new[r]['layer']) for r, *_ in MOVERS),
       E4.xy(DOT_FROM), E4.xy(DOT_TO))
    L = []
    a = L.append
    a('Procedure PlaceJ1Rev4;')
    a('Var')
    a('    Why : String;')
    a('    Cm  : IPCB_Component;')
    a('    A   : IPCB_Arc;')
    a('    na  : Integer;')
    a('Begin')
    a("    Brd := GuardBoard('PlaceJ1Rev4');")
    a('    If Brd = Nil Then Exit;')
    a("    Bad := '';")
    a('    NBad := 0;')
    a('    NPadOk := 0;')
    a("    Info := '';")
    n = new['J1']
    a("    If CompOk('J1', '2X06', False, %s, %s, %s, 0.002, Why) Then" % ('%.1f' % n['rot'], f4(n['x']), f4(n['y'])))
    a('    Begin')
    a("        ShowMessage('PlaceJ1Rev4: J1 is already at %s rot %g; nothing changed (was this script run before?).');" % (E4.xy(n), n['rot']))
    a('        Exit;')
    a('    End;')
    a('    { the JTAG step is on the board (post-JTAG preconditions) }')
    for ref, pat, bot, _, _, _ in E4.MOVERS:
        j = JPL['new'][ref]
        a("    If Not CompOk('%s', '%s', %s, %s, %s, %s, 0.002, Why) Then Fail('before (JTAG step not applied?): ' + Why);"
          % (ref, pat, 'True' if bot else 'False', '%.1f' % j['rot'], f4(j['x']), f4(j['y'])))
    a('    { the six movers at their post-JTAG places }')
    for ref, pat, bot, np_, _, _ in MOVERS:
        c = cur[ref]
        a("    If Not CompOk('%s', '%s', %s, %s, %s, %s, 0.002, Why) Then Fail('before: ' + Why);"
          % (ref, pat, 'True' if bot else 'False', '%.1f' % c['rot'], f4(c['x']), f4(c['y'])))
        a("    ShowOk('%s', 'before', False, %d);" % (ref, np_))
        for key in sorted((k for k in before if k.split('-')[0] == ref), key=lambda k: int(k.split('-')[1])):
            p = before[key]
            a("    PrePad('%s', '%s', '%s', %s, %s);" % (ref, key.split('-')[1], p['net'], f4(p['x']), f4(p['y'])))
    a("    Cm := Brd.GetPcbComponentByRefDes('J1');")
    a('    A := Nil;')
    a('    If Cm <> Nil Then A := OwnArc(Cm, na);')
    a("    If (A = Nil) Or (na <> 1) Then Fail('before: J1 must own exactly one Top Overlay arc (its pin-1 dot)')")
    a('    Else If (Abs(MX(A.XCenter) - %s) > 0.003) Or (Abs(MY(A.YCenter) - %s) > 0.003) Or (Abs(CoordToMMs(A.Radius) - 0.1) > 0.002) Or' % (f4(DOT_FROM[0]), f4(DOT_FROM[1])))
    a('            (Abs(CoordToMMs(A.LineWidth) - 0.2) > 0.002) Then')
    a("        Fail('before: J1 dot is at ' + FmtXY(MX(A.XCenter), MY(A.YCenter)) + ', expected %s (r 0.10, w 0.20)');" % E4.xy(DOT_FROM))
    a('    If NBad > 0 Then')
    a('    Begin')
    a("        ShowMessage('Refusing (PlaceJ1Rev4): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad);")
    a('        Exit;')
    a('    End;')
    a('')
    a('    { ---- apply ---- }')
    a('    PCBServer.PreProcess;')
    a('    Try')
    for ref, pat, bot, np_, pa, pb in MOVERS:
        n, A, B = new[ref], pads[ref + '-' + pa], pads[ref + '-' + pb]
        a("        PlaceRN('%s', %s, %s, %s, '%s', %s, %s, '%s', %s, %s);" % (
            ref, '%.1f' % n['rot'], f4(n['x']), f4(n['y']), pa, f4(A['x']), f4(A['y']), pb, f4(B['x']), f4(B['y'])))
    a('    Finally')
    a('        PCBServer.PostProcess;')
    a('    End;')
    a('    Brd.ViewManager_FullUpdate;')
    a('')
    a('    { ---- after ---- }')
    for ref, pat, bot, np_, _, _ in MOVERS:
        n = new[ref]
        a("    If Not CompOk('%s', '%s', %s, %s, %s, %s, 0.002, Why) Then Fail('after: ' + Why);"
          % (ref, pat, 'True' if bot else 'False', '%.1f' % n['rot'], f4(n['x']), f4(n['y'])))
        a("    ShowOk('%s', 'after', False, %d);" % (ref, np_))
    for key in sorted(pads, key=lambda k: (k.split('-')[0], int(k.split('-')[1]))):
        p = pads[key]
        a("    VPad('%s', '%s', '%s', %s, %s);" % (key.split('-')[0], key.split('-')[1], p['net'], f4(p['x']), f4(p['y'])))
    a('    A := Nil;')
    a('    If Cm <> Nil Then A := OwnArc(Cm, na);')
    a("    If (A = Nil) Or (na <> 1) Then Fail('after: J1 no longer owns exactly one Top Overlay arc')")
    a('    Else If (Abs(MX(A.XCenter) - %s) > 0.001) Or (Abs(MY(A.YCenter) - %s) > 0.001) Then' % (f4(DOT_TO[0]), f4(DOT_TO[1])))
    a("        Fail('after: J1 dot is at ' + FmtXY(MX(A.XCenter), MY(A.YCenter)) + ', expected %s');" % E4.xy(DOT_TO))
    a('    If NBad > 0 Then')
    a("        ShowMessage('DO NOT SAVE (PlaceJ1Rev4): ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad)")
    a('    Else')
    a("        ShowMessage('PlaceJ1Rev4 OK: 6 parts placed; ' + IntToStr(NPadOk) + ' of %d pads within 0.001 mm; J1 dot %s; designators "
      "and comments hidden; ' + Info + #13#10 + 'Next: FabB4_Outline > OutlineRev4.');" % (len(pads), E4.xy(DOT_TO)))
    a('End;')
    body = VARS + GUARD + HELPERS + PADS + SHOW + own_arc_block() + PLACE + '\n' + '\n'.join(L) + '\n'
    return hdr, body


def outline_script(PL, NAT):
    new = PL['new']
    hdr = """{ FabB4_Outline.pas -- GENERATED %s by tools/route/rev4/j1/final/emit_j1_scripts.py; do not edit by hand.
  Fab B Rev 4 J1 step: cut the board from 69.85 x 25.40 mm (2.75 x 1.00 in) to 68.58 x 25.40 mm (2.70 x 1.00 in).
  RUN SECOND (after FabB4_J1Place > PlaceJ1Rev4).  The method of no-PMOD tools/NoPmod_Board.pas (NoPmodOutline +
  NoPmodPolygons, run on no-PMOD revisions 1, 2 and 4; writing Board.BoardOutline directly does not stick):
   - the four Mechanical 1 edge tracks (0.10 mm) of the old rectangle are removed and four new ones drawn (Edge(),
     copied verbatim), selected, and PCB:PlaceBoardOutline (Mode BOARDOUTLINE_FROM_SEL_PRIMS) redefines the board shape
     (Board6 outline and the layer-stack board region) from them;
   - the L2_GND_PLANE (L2-GND, GND) and L5_VCC3V3_PLANE (L5-VCC3V3, VCC3V3) polygons' east vertices move %s -> %s
     (the 0.25 mm pullback kept on every edge), PolygonRepour := eAlwaysRepour, Rebuild.
  Preconditions (nothing changes unless ALL hold): J1 at %s rot %g (FabB4_J1Place ran); Mechanical 1 holds exactly four
  tracks, the edges of the %s x 25.40 rectangle, 0.10 wide, free; the board outline has 4 or 5 vertices, all on x 0 or
  %s (two on %s), box 0,0..%s,25.40; exactly two polygons, the two planes, each with two vertices on x %s and the rest on
  x %s.  After: the same probes on %s / %s; any miss is DO NOT SAVE.  Procedure OutlineRev4. }
""" % (STAMP, f4(W_OLD - PB), f4(W_NEW - PB), E4.xy(new['J1']), new['J1']['rot'], '%.2f' % W_OLD, '%.2f' % W_OLD, '%.2f' % W_OLD,
       '%.2f' % W_OLD, '%.2f' % (W_OLD - PB), '%.2f' % PB, '%.2f' % W_NEW, '%.2f' % (W_NEW - PB))
    n = new['J1']
    L = []
    a = L.append
    a('Procedure OutlineRev4;')
    a('Var')
    a('    Why : String;')
    a('    P   : IPCB_Polygon;')
    a('    Seg : TPolySegment;')
    a('    i, k, n, nk, moved : Integer;')
    a('Begin')
    a("    Brd := GuardBoard('OutlineRev4');")
    a('    If Brd = Nil Then Exit;')
    a("    Bad := '';")
    a('    NBad := 0;')
    a('    NPadOk := 0;')
    a("    Info := '';")
    a('    Kill := TInterfaceList.Create;')
    a('    Polys := TInterfaceList.Create;')
    a("    If (EdgeCount(%s, 0, %s, 25.4, False) = 1) And (EdgeCount(%s, 0, %s, 25.4, False) = 0) Then" % (
        '%.2f' % W_NEW, '%.2f' % W_NEW, '%.2f' % W_OLD, '%.2f' % W_OLD))
    a('    Begin')
    a("        ShowMessage('OutlineRev4: the %s mm east edge is already on Mechanical 1; nothing changed (was this script run before?).');" % ('%.2f' % W_NEW))
    a('        Kill.Free;')
    a('        Polys.Free;')
    a('        Exit;')
    a('    End;')
    a("    If Not CompOk('J1', '2X06', False, %s, %s, %s, 0.002, Why) Then Fail('before (run FabB4_J1Place first): ' + Why);"
      % ('%.1f' % n['rot'], f4(n['x']), f4(n['y'])))
    a("    EdgesOk(%s, 'before');" % ('%.2f' % W_OLD))
    a("    OutlineOk(%s, 'before');" % ('%.2f' % W_OLD))
    a('    FindPolys;')
    a("    If Polys.Count <> 2 Then Fail('before: ' + IntToStr(Polys.Count) + ' polygons on the board, expected 2 (the planes)');")
    a("    PolyOk('L2_GND_PLANE', eMidLayer3, 'GND', %s, %s, 'before');" % ('%.2f' % PB, '%.2f' % (W_OLD - PB)))
    a("    PolyOk('L5_VCC3V3_PLANE', eMidLayer4, 'VCC3V3', %s, %s, 'before');" % ('%.2f' % PB, '%.2f' % (W_OLD - PB)))
    for (x1, y1, x2, y2) in ((0, 0, W_OLD, 0), (W_OLD, 0, W_OLD, H), (W_OLD, H, 0, H), (0, H, 0, 0)):
        a('    nk := EdgeCount(%s, %s, %s, %s, True);' % tuple('%.2f' % v for v in (x1, y1, x2, y2)))
    a("    If Kill.Count <> 4 Then Fail('before: collected ' + IntToStr(Kill.Count) + ' old edge tracks, expected 4');")
    a('    If NBad > 0 Then')
    a('    Begin')
    a("        ShowMessage('Refusing (OutlineRev4): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad + #13#10 + Info);")
    a('        Kill.Free;')
    a('        Polys.Free;')
    a('        Exit;')
    a('    End;')
    a('')
    a('    { ---- apply: outline (NoPmodOutline) ---- }')
    a('    Brd.CurrentLayer := eMechanical1;')
    a('    ResetParameters;')
    a("    AddStringParameter('Scope', 'All');")
    a("    RunProcess('PCB:DeSelect');")
    a('    PCBServer.PreProcess;')
    a('    Try')
    a('        For i := 0 To Kill.Count - 1 Do Brd.RemovePCBObject(Kill.Items[i]);')
    for (x1, y1, x2, y2) in ((0, 0, W_NEW, 0), (W_NEW, 0, W_NEW, H), (W_NEW, H, 0, H), (0, H, 0, 0)):
        a('        Edge(Brd, %s, %s, %s, %s);' % tuple('%.2f' % v for v in (x1, y1, x2, y2)))
    a('    Finally')
    a('        PCBServer.PostProcess;')
    a('    End;')
    a('    Brd.ViewManager_FullUpdate;')
    a('    ResetParameters;')
    a("    AddStringParameter('Mode', 'BOARDOUTLINE_FROM_SEL_PRIMS');")
    a("    RunProcess('PCB:PlaceBoardOutline');")
    a('    ResetParameters;')
    a("    AddStringParameter('Scope', 'All');")
    a("    RunProcess('PCB:DeSelect');")
    a('')
    a('    { ---- apply: planes (NoPmodPolygons) ---- }')
    a('    PCBServer.SystemOptions.PolygonRepour := eAlwaysRepour;')
    a('    For i := 0 To Polys.Count - 1 Do')
    a('    Begin')
    a('        P := Polys.Items[i];')
    a('        n := P.PointCount;')
    a('        moved := 0;')
    a('        P.BeginModify;')
    a('        For k := 0 To n - 1 Do')
    a('        Begin')
    a('            Seg := P.Segments[k];')
    a('            If Abs(MX(Seg.vx) - %s) <= 0.002 Then' % ('%.2f' % (W_OLD - PB)))
    a('            Begin')
    a('                Seg.vx := Brd.XOrigin + MMsToCoord(%s);' % ('%.2f' % (W_NEW - PB)))
    a('                P.Segments[k] := Seg;')
    a('                moved := moved + 1;')
    a('            End;')
    a('        End;')
    a('        P.EndModify;')
    a('        P.Rebuild;')
    a("        Info := Info + P.Name + ': ' + IntToStr(moved) + ' vertices moved of ' + IntToStr(n) + #13#10;")
    a('    End;')
    a('    Brd.ViewManager_FullUpdate;')
    a('')
    a('    { ---- after ---- }')
    a("    EdgesOk(%s, 'after');" % ('%.2f' % W_NEW))
    a("    If EdgeCount(%s, 0, %s, 25.4, False) <> 0 Then Fail('after: the old east edge is still on Mechanical 1');" % ('%.2f' % W_OLD, '%.2f' % W_OLD))
    a("    OutlineOk(%s, 'after');" % ('%.2f' % W_NEW))
    a("    PolyOk('L2_GND_PLANE', eMidLayer3, 'GND', %s, %s, 'after');" % ('%.2f' % PB, '%.2f' % (W_NEW - PB)))
    a("    PolyOk('L5_VCC3V3_PLANE', eMidLayer4, 'VCC3V3', %s, %s, 'after');" % ('%.2f' % PB, '%.2f' % (W_NEW - PB)))
    a('    If NBad > 0 Then')
    a("        ShowMessage('DO NOT SAVE (OutlineRev4): ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad + #13#10 + Info)")
    a('    Else')
    a("        ShowMessage('OutlineRev4 OK: board %s x 25.40 mm (Mechanical 1 edges, board outline), planes pulled back to x %s.' + #13#10 + Info + "
      "'Next: FabBCopper_Rev4J1 > CopperRev4J1.');" % ('%.2f' % W_NEW, '%.2f' % (W_NEW - PB)))
    a('    Kill.Free;')
    a('    Polys.Free;')
    a('End;')
    body = VARS.rstrip('\n') + '\n    Kill   : TInterfaceList;\n    Polys  : TInterfaceList;\n' + GUARD + HELPERS + PADS + \
        edge_block() + OUTLINE + '\n' + '\n'.join(L) + '\n'
    return hdr, body


def title_script(PL, SIL, MAR, RM, CAL):
    new = PL['new']
    tb, ta, rb = SIL['title_before'], SIL['title_after'], SIL['rev']
    sp = SIL['spots']
    alw = {k: {s: MAR['texts'][k]['sides'][s]['allow'] for s in 'WSEN'} for k in ('title', 'rev')}
    # post-check tolerances: legality = the computed allowance less 0.01 mm (capped at the 0.40 / 0.15 sanity envelope
    # of Rev 3's Silk3 where the allowance is larger)
    tol = {k: {s: round(min(alw[k][s] - 0.01, 0.40 if s in 'WE' else 0.15), 3) for s in 'WSEN'} for k in alw}
    tol['rev']['E'] = 0.15                               # Rev 3: REV 2.6 Right within 0.15 (it read 0.085 east)
    # no accept-then-DO-NOT-SAVE band (verifier 2026-12-11): every title Top / Bottom readback offset the precondition
    # accepts (dT <= tol title N, dB >= -tol title S), applied as-is to the smaller REV text, must stay inside REV's own
    # post-check (= legality) tolerance; the coupling refusal below enforces it on the measured value as well
    assert tol['title']['N'] <= tol['rev']['N'] + 1e-9 and tol['title']['S'] <= tol['rev']['S'] + 1e-9, \
        'title envelope wider than the REV tolerance: %s' % tol
    nb = {}
    for ref, pad in (('R134', '2'), ('C123', '2')):
        p = [q for q in RM['pads'] if q['ref'] == ref and q['pad'] == pad][0]
        nb[ref] = p
    hdr = """{ FabB4_Title.pas -- GENERATED %s by tools/route/rev4/j1/final/emit_j1_scripts.py; do not edit by hand.
  Fab B Rev 4 silkscreen title (owner 2026-12-11: "write ZULU A7 on top layer, and find a place at the bottom layer to
  write REV 2.7"; spots verified by gate_j1.py, gates/B/silk.txt; per-side margins final/title_margins.json):
   - title '%s' %s -> '%s' at %s, %g / %g kept (the old text's centre kept); model ink x %s..%s y %s..%s; nearest
     ruled neighbours: text C19 to the south (allowance %s), text U1 to the north (%s); west / east free (>= %s);
   - NEW Bottom Overlay '%s', MIRRORED, %g / %g, anchor %s rot 0 (a mirrored text's ink runs -x from the anchor: model
     x %s..%s y %s..%s), off every Bottom body, %s mm from J1's pads; nearest: R134-2's mask opening to the north
     (allowance %s), C123-2's to the south (%s).
  RUN after FabBCopper_Rev4J1.  Refuses unless J1 is placed, exactly one free Top '%s' sits at %s (%g / %g, stroke font,
  not mirrored) and its measured box is inside the envelope of the model box (Left / Right within 0.15 / 0.40, Bottom
  -%s..+0.15, Top -0.15..+%s: a title already lower / higher than that would break the rule after the move), its
  measured Top offset <= %s and Bottom offset >= -%s (the REV text's north / south tolerance: the same readback offset on
  the new text would cross the R134-2 / C123-2 limit, so it refuses BEFORE writing instead of ending in DO NOT SAVE), no free
  '%s' on Top and no free '%s' on either overlay exist, and the neighbours that bound the margins are where the plan has
  them.  The new text is fully built (MirrorFlag first) before anything on the board changes.  After (RELATIVE to the
  measured readback): the re-lettered title's Left / Bottom / Top must keep the offsets the old box showed (0.02 mm) and
  its Right within 0.15 of the model + offset + %s (fix stage: the model's right edge overstates the ink of the old
  last glyph '2' by %s and of the new '7' by %s, measured on the released Rev 2 / Rev 3 GTO Gerbers; the JTAG step's
  CheckRev4 readback of the old title is that ink grown by w/2 = 0.09 on every side, so the expected readback is x
  %s..%s y %s..%s); both boxes inside the per-side legality limits; a miss is DO NOT SAVE.
  Procedure TitleRev4. }
""" % (STAMP, TITLE_OLD, E4.xy((tb['x'], tb['y'])), TITLE_NEW, E4.xy((sp['title']['x'], sp['title']['y'])), tb['h'], tb['stroke'],
       f4(ta['box'][0]), f4(ta['box'][2]), f4(ta['box'][1]), f4(ta['box'][3]), alw['title']['S'], alw['title']['N'],
       min(alw['title']['W'], alw['title']['E']), REV, rb['h'], rb['stroke'], E4.xy((rb['x'], rb['y'])),
       f4(rb['box'][0]), f4(rb['box'][2]), f4(rb['box'][1]), f4(rb['box'][3]), '%.2f' % SIL['rev_gaps']['gap_to_j1_pads'],
       alw['rev']['N'], alw['rev']['S'], TITLE_OLD, E4.xy((tb['x'], tb['y'])), tb['h'], tb['stroke'], tol['title']['S'],
       tol['title']['N'], '%.3f' % tol['rev']['N'], '%.3f' % tol['rev']['S'], TITLE_NEW, REV, f4(CAL['right_corr']),
       f4(tb['box'][2] - CAL['ink_old'][2]), f4(ta['box'][2] - CAL['ink_new'][2]), '%.3f' % (CAL['ink_new'][0] - tb['stroke'] / 2),
       '%.3f' % (CAL['ink_new'][2] + tb['stroke'] / 2), '%.3f' % (CAL['ink_new'][1] - tb['stroke'] / 2), '%.3f' % (CAL['ink_new'][3] + tb['stroke'] / 2))
    n = new['J1']
    B0 = tb['box']
    TA = ta['box']
    RB = rb['box']
    L = []
    a = L.append
    a('Procedure TitleRev4;')
    a('Var')
    a('    Why : String;')
    a('    TT, TR, TX, TC : IPCB_Text;')
    a('    R, R0 : TCoordRect;')
    a('    na, nall : Integer;')
    a('    dL, dB, dR, dT : Double;')
    a('Begin')
    a("    Brd := GuardBoard('TitleRev4');")
    a('    If Brd = Nil Then Exit;')
    a("    Bad := '';")
    a('    NBad := 0;')
    a('    NPadOk := 0;')
    a("    Info := '';")
    a('    dL := 0;')
    a('    dB := 0;')
    a('    dR := 0;')
    a('    dT := 0;')
    a("    If Not CompOk('J1', '2X06', False, %s, %s, %s, 0.002, Why) Then Fail('before (run FabB4_J1Place first): ' + Why);"
      % ('%.1f' % n['rot'], f4(n['x']), f4(n['y'])))
    a("    TT := OneTextAt(eTopOverlay, '%s', %s, %s, 0, 0.01, Why);" % (TITLE_OLD, f4(tb['x']), f4(tb['y'])))
    a("    If TT = Nil Then Fail('before: ' + Why)")
    a('    Else')
    a('    Begin')
    a("        If (Abs(CoordToMMs(TT.Size) - %s) > 0.005) Or (Abs(CoordToMMs(TT.Width) - %s) > 0.005) Then Fail('before: title is not %g / %g mm');"
      % (f4(tb['h']), f4(tb['stroke']), tb['h'], tb['stroke']))
    a("        If TT.UseTTFonts Then Fail('before: the title uses a TrueType font (the plan is the stroke font)');")
    a("        If TT.MirrorFlag Then Fail('before: the Top title is mirrored');")
    a('        R0 := TT.BoundingRectangle;')
    a('        dL := MX(R0.Left) - %s;' % f4(B0[0]))
    a('        dB := MY(R0.Bottom) - %s;' % f4(B0[1]))
    a('        dR := MX(R0.Right) - %s;' % f4(B0[2]))
    a('        dT := MY(R0.Top) - %s;' % f4(B0[3]))
    a("        Info := Info + 'title before: ' + BoxStr(TT) + ' (model x %s..%s y %s..%s; offsets L ' + FormatFloat('0.000', dL) + "
      "' B ' + FormatFloat('0.000', dB) + ' R ' + FormatFloat('0.000', dR) + ' T ' + FormatFloat('0.000', dT) + ')' + #13#10;"
      % (f4(B0[0]), f4(B0[2]), f4(B0[1]), f4(B0[3])))
    a('        If (Abs(dL) > 0.15) Or (Abs(dR) > 0.40) Or (dB < -%s) Or (dB > 0.15) Or (dT > %s) Or (dT < -0.15) Then' % (
        '%.3f' % tol['title']['S'], '%.3f' % tol['title']['N']))
    a("            Fail('before: the title box ' + BoxStr(TT) + ' is outside the envelope of the model box x %s..%s y %s..%s "
      "(Left 0.15, Right 0.40, Bottom -%s..+0.15, Top -0.15..+%s)');" % (f4(B0[0]), f4(B0[2]), f4(B0[1]), f4(B0[3]),
                                                                        '%.3f' % tol['title']['S'], '%.3f' % tol['title']['N']))
    a('        { the same readback offset on the new %s (smaller text, so as-is is conservative) must stay inside its legality limits }' % REV)
    a('        If (dT > %s) Or (dB < -%s) Then' % ('%.3f' % tol['rev']['N'], '%.3f' % tol['rev']['S']))
    a("            Fail('before: the title readback offsets T ' + FormatFloat('0.000', dT) + ' / B ' + FormatFloat('0.000', dB) + "
      "' exceed the %s tolerance (Top <= +%s: R134-2 opening to the north; Bottom >= -%s: C123-2 opening to the south); "
      "a %s box offset the same way would break Silk To Solder Mask 0.254');" % (REV, '%.3f' % tol['rev']['N'], '%.3f' % tol['rev']['S'], REV))
    a('    End;')
    a("    TX := FreeText(eTopOverlay, '%s', 0, 0, 0, 0, na, nall);" % TITLE_NEW)
    a("    If nall <> 0 Then Fail('before: a free Top text %s already exists');" % TITLE_NEW)
    a("    TX := FreeText(eBottomOverlay, '%s', 0, 0, 0, 0, na, nall);" % REV)
    a("    If nall <> 0 Then Fail('before: a free Bottom text %s already exists');" % REV)
    a("    TX := FreeText(eTopOverlay, '%s', 0, 0, 0, 0, na, nall);" % REV)
    a("    If nall <> 0 Then Fail('before: a free Top text %s already exists');" % REV)
    a('    { the neighbours that bound the margins }')
    for t in SIL['neighbour_texts']:
        a("    If OneTextAt(eTopOverlay, '%s', %s, %s, 0, 0.002, Why) = Nil Then Fail('before: ' + Why);" % (t['text'], f4(t['x']), f4(t['y'])))
    for ref, p in nb.items():
        a("    PrePad('%s', '%s', '%s', %s, %s);" % (ref, p['pad'], p['net'], f4(p['x']), f4(p['y'])))
    a('    If NBad > 0 Then')
    a('    Begin')
    a("        ShowMessage('Refusing (TitleRev4): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad + #13#10 + Info);")
    a('        Exit;')
    a('    End;')
    a('')
    a('    { the new text is complete before the board is touched (MirrorFlag first: if that name were rejected, nothing changed) }')
    a('    TR := PCBServer.PCBObjectFactory(eTextObject, eNoDimension, eCreate_Default);')
    a('    TR.MirrorFlag := True;')
    a('    TR.Layer := eBottomOverlay;')
    a("    TR.Text := '%s';" % REV)
    a('    TR.UseTTFonts := False;')
    a('    TR.Size := MMsToCoord(%s);' % f4(rb['h']))
    a('    TR.Width := MMsToCoord(%s);' % f4(rb['stroke']))
    a('    TR.Rotation := 0;')
    a('    TR.XLocation := Brd.XOrigin + MMsToCoord(%s);' % f4(rb['x']))
    a('    TR.YLocation := Brd.YOrigin + MMsToCoord(%s);' % f4(rb['y']))
    a('')
    a('    PCBServer.PreProcess;')
    a('    Try')
    a('        Brd.AddPCBObject(TR);')
    a('        PCBServer.SendMessageToRobots(Brd.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, TR.I_ObjectAddress);')
    a('        TT.BeginModify;')
    a("        TT.Text := '%s';" % TITLE_NEW)
    a('        TT.MoveToXY(Brd.XOrigin + MMsToCoord(%s), Brd.YOrigin + MMsToCoord(%s));' % (f4(sp['title']['x']), f4(sp['title']['y'])))
    a('        TT.EndModify;')
    a('        TT.GraphicallyInvalidate;')
    a('    Finally')
    a('        PCBServer.PostProcess;')
    a('    End;')
    a('    Brd.ViewManager_FullUpdate;')
    a('')
    a('    { ---- after: re-read, relative to the measured before box, then the legality limits ---- }')
    a("    TC := OneTextAt(eTopOverlay, '%s', %s, %s, 0, 0.002, Why);" % (TITLE_NEW, f4(sp['title']['x']), f4(sp['title']['y'])))
    a("    If TC = Nil Then Fail('after: ' + Why)")
    a('    Else')
    a('    Begin')
    a("        If (Abs(CoordToMMs(TC.Size) - %s) > 0.005) Or (Abs(CoordToMMs(TC.Width) - %s) > 0.005) Then Fail('after: title is not %g / %g mm');"
      % (f4(tb['h']), f4(tb['stroke']), tb['h'], tb['stroke']))
    a('        R := TC.BoundingRectangle;')
    a('        If (Abs(MX(R.Left) - (%s + dL)) > 0.02) Or (Abs(MY(R.Bottom) - (%s + dB)) > 0.02) Or (Abs(MY(R.Top) - (%s + dT)) > 0.02) Or' % (
        f4(TA[0]), f4(TA[1]), f4(TA[3])))
    a('           (Abs(MX(R.Right) - (%s + dR)) > 0.15) Then' % f4(TA[2] + CAL['right_corr']))
    a("            Fail('after: title box ' + BoxStr(TC) + ' does not keep the offsets of the old box (model x %s..%s y %s..%s plus "
      "L ' + FormatFloat('0.000', dL) + ' B ' + FormatFloat('0.000', dB) + ' R ' + FormatFloat('0.000', dR) + ' (+%s last-glyph ink correction) T ' + FormatFloat('0.000', dT) + ')');"
      % (f4(TA[0]), f4(TA[2]), f4(TA[1]), f4(TA[3]), f4(CAL['right_corr'])))
    a('        If (MX(R.Left) < %s) Or (MY(R.Bottom) < %s) Or (MX(R.Right) > %s) Or (MY(R.Top) > %s) Then' % (
        f4(TA[0] - tol['title']['W']), f4(TA[1] - tol['title']['S']), f4(TA[2] + tol['title']['E']), f4(TA[3] + tol['title']['N'])))
    a("            Fail('after: title box ' + BoxStr(TC) + ' is outside the legality limits x >= %s, y >= %s, x <= %s, y <= %s');" % (
        f4(TA[0] - tol['title']['W']), f4(TA[1] - tol['title']['S']), f4(TA[2] + tol['title']['E']), f4(TA[3] + tol['title']['N'])))
    a("        Info := Info + 'title after: ' + BoxStr(TC) + ' (model x %s..%s y %s..%s)' + #13#10;" % (f4(TA[0]), f4(TA[2]), f4(TA[1]), f4(TA[3])))
    a('    End;')
    a("    TX := FreeText(eTopOverlay, '%s', 0, 0, 0, 0, na, nall);" % TITLE_OLD)
    a("    If nall <> 0 Then Fail('after: the old title text is still there');")
    a("    TC := OneTextAt(eBottomOverlay, '%s', %s, %s, 0, 0.002, Why);" % (REV, f4(rb['x']), f4(rb['y'])))
    a("    If TC = Nil Then Fail('after: ' + Why)")
    a('    Else')
    a('    Begin')
    a("        If Not TC.MirrorFlag Then Fail('after: %s is not mirrored');" % REV)
    a("        If (Abs(CoordToMMs(TC.Size) - %s) > 0.005) Or (Abs(CoordToMMs(TC.Width) - %s) > 0.005) Then Fail('after: %s is not %g / %g mm');"
      % (f4(rb['h']), f4(rb['stroke']), REV, rb['h'], rb['stroke']))
    a('        R := TC.BoundingRectangle;')
    a('        If (MX(R.Left) < %s) Or (MX(R.Left) > %s) Or (MY(R.Bottom) < %s) Or (MX(R.Right) < %s) Or (MX(R.Right) > %s) Or (MY(R.Top) > %s) Then' % (
        f4(RB[0] - tol['rev']['W']), f4(RB[0] + tol['rev']['W']), f4(RB[1] - tol['rev']['S']), f4(RB[2] - tol['rev']['E']),
        f4(RB[2] + tol['rev']['E']), f4(RB[3] + tol['rev']['N'])))
    a("            Fail('after: %s box is ' + BoxStr(TC) + '; the plan has the ink at x %s..%s y %s..%s (mirrored text runs -x from the "
      "anchor); limits Left %s..%s, Bottom >= %s, Right %s..%s, Top <= %s (R134-2 opening to the north). Check it on screen before saving.');" % (
          REV, f4(RB[0]), f4(RB[2]), f4(RB[1]), f4(RB[3]), f4(RB[0] - tol['rev']['W']), f4(RB[0] + tol['rev']['W']),
          f4(RB[1] - tol['rev']['S']), f4(RB[2] - tol['rev']['E']), f4(RB[2] + tol['rev']['E']), f4(RB[3] + tol['rev']['N'])))
    a("        Info := Info + '%s (Bottom, mirrored): ' + BoxStr(TC) + ' (model x %s..%s y %s..%s)' + #13#10;" % (
        REV, f4(RB[0]), f4(RB[2]), f4(RB[1]), f4(RB[3])))
    a('    End;')
    a('    If NBad > 0 Then')
    a("        ShowMessage('DO NOT SAVE (TitleRev4): ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad + #13#10 + Info)")
    a('    Else')
    a("        ShowMessage('TitleRev4 OK.' + #13#10 + Info + 'Next: Tools > Polygon Pours > Repour All, FabB4_J1Conn > RebuildConnRev4J1, "
      "FabB4_J1Check > CheckRev4J1, then save.');")
    a('End;')
    body = VARS + GUARD + HELPERS + PADS + TEXTS + '\n' + '\n'.join(L) + '\n'
    return hdr, body, tol


def conn_script():
    src = rd(CONN_SRC)
    body = src[src.index('}') + 1:]
    assert body.count(LOG_JT) == 1 and body.count('RebuildConnRev4') == 2 and body.count("'Rev_1_3'") == 1, 'FabB4_Conn.pas body changed'
    body = body.replace(LOG_JT, LOG_J1).replace('RebuildConnRev4', 'RebuildConnRev4J1')
    hdr = """{ FabB4_J1Conn.pas -- GENERATED %s by tools/route/rev4/j1/final/emit_j1_scripts.py from tools/FabB4_Conn.pas (itself Rev_3
  tools/FabB3_LD6Conn.pas with the Rev_4 guard); do not edit by hand.  Same body (invalidate every net and re-analyse,
  remove the remaining connection objects, re-analyse, list survivors = real opens); only the procedure name
  (RebuildConnRev4J1, so Altium's compiled-script cache is not reused) and the log
  (tools/route/rev4/j1/final/connections_after_j1.txt) differ.  Run after FabB4_Title and Repour All, then FabB4_J1Check,
  then save.  Expect "... 0 after second" (0 remain); any survivor is a real open: do not save. }
""" % STAMP
    return hdr, body


def keyfuncs():
    s = rd(COPPER_PAS)
    out = []
    for nm in ('LN', 'UM', 'TrackKey', 'ViaKey'):
        m = re.search(r'^Function %s\(.*?^End;\n' % nm, s, re.S | re.M)
        assert m, nm
        out.append(m.group(0))
    return '\n' + '\n'.join(out)


def check_script(PL, JPL, P, R, ed, SIL, tol):
    new, pads = PL['new'], PL['pads']
    at = [ed.tkey(t) for t in P['tracks']]
    av = [ed.vkey(v) for v in P['vias']]
    rt = [ed.tkey(t) for t in P['remove']]
    rv = [ed.vkey(v) for v in P['remove_vias']]
    for lst in (at, av, rt, rv):
        assert len(lst) == len(set(lst)), 'duplicate keys in the plan'
    assert not (set(at) & set(rt)) and not (set(av) & set(rv)), 'a key is both added and removed'
    sites = {}
    for v in P['vias'] + P['remove_vias']:
        k = (round(v['x'], 4), round(v['y'], 4))
        sites[k] = sum(1 for w in R['vias'] if abs(w['x'] - k[0]) <= 0.001 and abs(w['y'] - k[1]) <= 0.001)
    ta, rb, sp = SIL['title_after'], SIL['rev'], SIL['spots']
    TA, RB = ta['box'], rb['box']
    hdr = """{ FabB4_J1Check.pas -- GENERATED %s by tools/route/rev4/j1/final/emit_j1_scripts.py; do not edit by hand.
  READ-ONLY probe of the Fab B Rev 4 J1 step (changes nothing): the JTAG step's seven movers still at their places; J1,
  R26, R29, R32, R90, R93 placed (footprint, side, origin, rotation), designators and comments hidden, all 22 pads within
  0.001 mm with their nets; J1's pin-1 dot at %s; Mechanical 1 = the four edges of the %s x 25.40 rectangle; the board
  outline's vertices on x 0 / %s and its box 0,0..%s,25.40; the two plane polygons with two vertices on x %s and the
  rest on 0.25; exactly one free Top '%s' at %s (%g / %g) inside the legality limits and no '%s'; exactly one free
  Bottom '%s' at %s, mirrored, %g / %g, inside the limits; copper: each of the %d added tracks and %d added vias of
  final_plan.json exactly once (emit_delta TrackKey / ViaKey), none of the %d removed tracks / %d removed vias left, and
  the %d via sites they touch hold the result model's via counts.  Run after FabB4_J1Conn (before saving) and again
  after save / close / mark_microvias / reopen.  Procedure CheckRev4J1. }
""" % (STAMP, E4.xy(DOT_TO), '%.2f' % W_NEW, '%.2f' % W_NEW, '%.2f' % W_NEW, '%.2f' % (W_NEW - PB), TITLE_NEW,
       E4.xy((sp['title']['x'], sp['title']['y'])), ta['h'], ta['stroke'], TITLE_OLD, REV, E4.xy((rb['x'], rb['y'])), rb['h'],
       rb['stroke'], len(at), len(av), len(rt), len(rv), len(sites))
    L = ['']
    L += E4.table('LoadAT', 'AT', at) + E4.table('LoadAV', 'AV', av) + E4.table('LoadRT', 'RT', rt) + E4.table('LoadRV', 'RV', rv)
    L += ['Procedure CopperOk;', 'Var', '    It : IPCB_BoardIterator;', '    K  : IPCB_Track;', '    KV : IPCB_Via;',
          '    SA, SV : TStringList;', '    s  : String;', '    i, n : Integer;', 'Begin',
          '    SA := TStringList.Create;', '    SV := TStringList.Create;',
          '    It := Brd.BoardIterator_Create;', '    It.AddFilter_ObjectSet(MkSet(eTrackObject));',
          '    It.AddFilter_LayerSet(AllLayers);', '    It.AddFilter_Method(eProcessAll);', '    K := It.FirstPCBObject;',
          '    While K <> Nil Do', '    Begin', '        s := TrackKey(K);',
          '        If AT.IndexOf(s) >= 0 Then SA.Add(s);',
          "        If RT.IndexOf(s) >= 0 Then Fail('removed track still on the board: ' + s);",
          '        K := It.NextPCBObject;', '    End;', '    Brd.BoardIterator_Destroy(It);',
          '    It := Brd.BoardIterator_Create;', '    It.AddFilter_ObjectSet(MkSet(eViaObject));',
          '    It.AddFilter_LayerSet(AllLayers);', '    It.AddFilter_Method(eProcessAll);', '    KV := It.FirstPCBObject;',
          '    While KV <> Nil Do', '    Begin', '        s := ViaKey(KV);',
          '        If AV.IndexOf(s) >= 0 Then SV.Add(s);',
          "        If RV.IndexOf(s) >= 0 Then Fail('removed via still on the board: ' + s);",
          '        KV := It.NextPCBObject;', '    End;', '    Brd.BoardIterator_Destroy(It);',
          '    For i := 0 To AT.Count - 1 Do', '    Begin', '        n := CountOf(SA, AT.Strings[i]);',
          "        If n <> 1 Then Fail('added track ' + AT.Strings[i] + ' found ' + IntToStr(n) + ' times');", '    End;',
          '    For i := 0 To AV.Count - 1 Do', '    Begin', '        n := CountOf(SV, AV.Strings[i]);',
          "        If n <> 1 Then Fail('added via ' + AV.Strings[i] + ' found ' + IntToStr(n) + ' times');", '    End;',
          "    Info := Info + 'copper: ' + IntToStr(SA.Count) + ' of ' + IntToStr(AT.Count) + ' added tracks and ' + IntToStr(SV.Count) + "
          "' of ' + IntToStr(AV.Count) + ' added vias found; ' + IntToStr(RT.Count) + ' + ' + IntToStr(RV.Count) + ' removal keys checked absent' + #13#10;",
          '    SA.Free;', '    SV.Free;', 'End;', '']
    a = L.append
    a('Procedure CheckRev4J1;')
    a('Var')
    a('    Why : String;')
    a('    TX  : IPCB_Text;')
    a('    Cm  : IPCB_Component;')
    a('    A   : IPCB_Arc;')
    a('    R   : TCoordRect;')
    a('    na, nall, n : Integer;')
    a('Begin')
    a("    Brd := GuardBoard('CheckRev4J1');")
    a('    If Brd = Nil Then Exit;')
    a("    Bad := '';")
    a('    NBad := 0;')
    a('    NPadOk := 0;')
    a("    Info := '';")
    a('    Polys := TInterfaceList.Create;')
    for ref, pat, bot, _, _, _ in E4.MOVERS:
        j = JPL['new'][ref]
        a("    If Not CompOk('%s', '%s', %s, %s, %s, %s, 0.002, Why) Then Fail('JTAG step: ' + Why);"
          % (ref, pat, 'True' if bot else 'False', '%.1f' % j['rot'], f4(j['x']), f4(j['y'])))
    for ref, pat, bot, np_, _, _ in MOVERS:
        n = new[ref]
        a("    If Not CompOk('%s', '%s', %s, %s, %s, %s, 0.002, Why) Then Fail(Why);"
          % (ref, pat, 'True' if bot else 'False', '%.1f' % n['rot'], f4(n['x']), f4(n['y'])))
        a("    ShowOk('%s', 'check', False, %d);" % (ref, np_))
    for key in sorted(pads, key=lambda k: (k.split('-')[0], int(k.split('-')[1]))):
        p = pads[key]
        a("    VPad('%s', '%s', '%s', %s, %s);" % (key.split('-')[0], key.split('-')[1], p['net'], f4(p['x']), f4(p['y'])))
    a("    Cm := Brd.GetPcbComponentByRefDes('J1');")
    a('    A := Nil;')
    a('    If Cm <> Nil Then A := OwnArc(Cm, na);')
    a("    If (A = Nil) Or (na <> 1) Then Fail('J1 does not own exactly one Top Overlay arc')")
    a('    Else If (Abs(MX(A.XCenter) - %s) > 0.001) Or (Abs(MY(A.YCenter) - %s) > 0.001) Then' % (f4(DOT_TO[0]), f4(DOT_TO[1])))
    a("        Fail('J1 dot is at ' + FmtXY(MX(A.XCenter), MY(A.YCenter)) + ', expected %s');" % E4.xy(DOT_TO))
    a("    EdgesOk(%s, 'check');" % ('%.2f' % W_NEW))
    a("    OutlineOk(%s, 'check');" % ('%.2f' % W_NEW))
    a('    FindPolys;')
    a("    If Polys.Count <> 2 Then Fail(IntToStr(Polys.Count) + ' polygons on the board, expected 2 (the planes)');")
    a("    PolyOk('L2_GND_PLANE', eMidLayer3, 'GND', %s, %s, 'check');" % ('%.2f' % PB, '%.2f' % (W_NEW - PB)))
    a("    PolyOk('L5_VCC3V3_PLANE', eMidLayer4, 'VCC3V3', %s, %s, 'check');" % ('%.2f' % PB, '%.2f' % (W_NEW - PB)))
    a("    TX := OneTextAt(eTopOverlay, '%s', %s, %s, 0, 0.002, Why);" % (TITLE_NEW, f4(sp['title']['x']), f4(sp['title']['y'])))
    a("    If TX = Nil Then Fail('title: ' + Why)")
    a('    Else')
    a('    Begin')
    a("        If (Abs(CoordToMMs(TX.Size) - %s) > 0.005) Or (Abs(CoordToMMs(TX.Width) - %s) > 0.005) Then Fail('title is not %g / %g mm');"
      % (f4(ta['h']), f4(ta['stroke']), ta['h'], ta['stroke']))
    a('        R := TX.BoundingRectangle;')
    a('        If (MX(R.Left) < %s) Or (MY(R.Bottom) < %s) Or (MX(R.Right) > %s) Or (MY(R.Top) > %s) Then' % (
        f4(TA[0] - tol['title']['W']), f4(TA[1] - tol['title']['S']), f4(TA[2] + tol['title']['E']), f4(TA[3] + tol['title']['N'])))
    a("            Fail('title box ' + BoxStr(TX) + ' is outside the legality limits');")
    a("        Info := Info + 'title %s box ' + BoxStr(TX) + #13#10;" % TITLE_NEW)
    a('    End;')
    a("    TX := FreeText(eTopOverlay, '%s', 0, 0, 0, 0, na, nall);" % TITLE_OLD)
    a("    If nall <> 0 Then Fail(IntToStr(nall) + ' free %s text(s) left on Top Overlay');" % TITLE_OLD)
    a("    TX := OneTextAt(eBottomOverlay, '%s', %s, %s, 0, 0.002, Why);" % (REV, f4(rb['x']), f4(rb['y'])))
    a("    If TX = Nil Then Fail('REV: ' + Why)")
    a('    Else')
    a('    Begin')
    a("        If Not TX.MirrorFlag Then Fail('%s is not mirrored');" % REV)
    a("        If (Abs(CoordToMMs(TX.Size) - %s) > 0.005) Or (Abs(CoordToMMs(TX.Width) - %s) > 0.005) Then Fail('%s is not %g / %g mm');"
      % (f4(rb['h']), f4(rb['stroke']), REV, rb['h'], rb['stroke']))
    a('        R := TX.BoundingRectangle;')
    a('        If (MX(R.Left) < %s) Or (MX(R.Left) > %s) Or (MY(R.Bottom) < %s) Or (MX(R.Right) < %s) Or (MX(R.Right) > %s) Or (MY(R.Top) > %s) Then' % (
        f4(RB[0] - tol['rev']['W']), f4(RB[0] + tol['rev']['W']), f4(RB[1] - tol['rev']['S']), f4(RB[2] - tol['rev']['E']),
        f4(RB[2] + tol['rev']['E']), f4(RB[3] + tol['rev']['N'])))
    a("            Fail('%s box ' + BoxStr(TX) + ' is outside the legality limits');" % REV)
    a("        Info := Info + '%s box ' + BoxStr(TX) + #13#10;" % REV)
    a('    End;')
    a('    AT := TStringList.Create; AV := TStringList.Create; RT := TStringList.Create; RV := TStringList.Create;')
    a('    AT.Sorted := True; AV.Sorted := True; RT.Sorted := True; RV.Sorted := True;')
    a('    LoadATAll; LoadAVAll; LoadRTAll; LoadRVAll;')
    a('    CopperOk;')
    for (x, y), cnt in sorted(sites.items()):
        a("    n := ViaCount('', %s, %s, eTopLayer, eTopLayer, 0, 0, True);" % (f4(x), f4(y)))
        a("    If n <> %d Then Fail('via site %s holds ' + IntToStr(n) + ' vias, expected %d');" % (cnt, E4.xy((x, y)), cnt))
    a('    AT.Free; AV.Free; RT.Free; RV.Free;')
    a('    Polys.Free;')
    a('    If NBad > 0 Then')
    a("        ShowMessage('CheckRev4J1 FAIL: ' + IntToStr(NBad) + ' check(s):' + #13#10 + Bad + #13#10 + Info)")
    a('    Else')
    a("        ShowMessage('CheckRev4J1 PASS: JTAG movers in place; 6 parts placed, ' + IntToStr(NPadOk) + ' of %d pads in place with their nets, "
      "J1 dot %s; board %s x 25.40; planes to %s; title %s and %s as planned; %d added tracks + %d added vias present once, %d + %d removed absent, "
      "%d via sites as planned.' + #13#10 + Info);" % (len(pads), E4.xy(DOT_TO), '%.2f' % W_NEW, '%.2f' % (W_NEW - PB), TITLE_NEW, REV,
                                                       len(at), len(av), len(rt), len(rv), len(sites)))
    a('End;')
    body = VARS.rstrip('\n') + '\n    AT, AV, RT, RV : TStringList;\n    Kill   : TInterfaceList;\n    Polys  : TInterfaceList;\n' + \
        GUARD + HELPERS + PADS + TEXTS + SHOW + own_arc_block() + OUTLINE + VIACOUNT + COUNTOF + keyfuncs() + '\n'.join(L) + '\n'
    return hdr, body, dict(at=at, av=av, rt=rt, rv=rv, sites=sites)


def write(name, header, body, proc):
    pas = os.path.join(TOOLS, name + '.pas')
    if os.path.exists(pas) and '--force' not in sys.argv:
        raise SystemExit('%s exists (use --force to regenerate)' % pas)
    text = header.rstrip() + '\n' + body
    assert 'Procedure %s;' % proc in text
    assert '\r' not in text and all(ord(c) < 128 for c in text)
    with open(pas, 'w', newline='\n') as f:
        f.write(text)
    with open(os.path.join(TOOLS, name + '.PrjScr'), 'w', newline='\n') as f:
        f.write('[Design]\nVersion=1.0\n\n[Document1]\nDocumentPath=%s.pas\n' % name)
    return text


def corpus_tokens():
    txt = ''
    for p in CORPUS:
        txt += rd(p) + '\n'
    code = re.sub(r"'[^']*'", "''", re.sub(r'\{[^}]*\}', '', txt))
    return (set(re.findall(r'\.([A-Za-z_]\w*)', code)), set(re.findall(r'\b(e[A-Z]\w*|ePadMode_\w+)\b', code)),
            set(re.findall(r'\b([A-Za-z_]\w*)\b', code)))


def read_back(texts, PL, JPL, keys, SIL, tol, MAR):
    probs = []
    members, enums, words = corpus_tokens()
    builtin = {'ShowMessage', 'IntToStr', 'FloatToStr', 'FormatFloat', 'CoordToMMs', 'MMsToCoord', 'MkSet', 'Abs', 'Copy',
               'Length', 'UpperCase', 'Chr', 'Layer2String', 'GetWorkspace', 'If', 'And', 'Or', 'Not', 'While', 'Round',
               'ResetParameters', 'AddStringParameter', 'RunProcess'}
    used = {}
    for nm, t in texts.items():
        if t.count('Function TargetPath') != 1 or 'EndsWithTarget(Doc.DM_FullPath)' not in t or \
                'EndsWithTarget(Result.FileName)' not in t or "'Rev_1_3'" not in t or 'Pos(' in t or 'Rev_1_1' in t or \
                'Rev_3' in t.split('}', 1)[1]:
            probs.append(nm + ': ENDS-WITH Rev 4 guard missing, a contains-guard, or Rev_2 / Rev_3 text in the body')
        code = re.sub(r"'[^']*'", "''", re.sub(r'\{[^}]*\}', '', t))
        decl = re.findall(r'^(?:Function|Procedure) (\w+)', code, re.M)
        calls = set(re.findall(r'(?<![.\w])([A-Z]\w*)\s*\(', code))
        und = sorted(calls - set(decl) - builtin)
        if und:
            probs.append(nm + ': undeclared routines ' + ', '.join(und))
        if len(decl) != len(set(decl)):
            probs.append(nm + ': a routine is declared twice')
        if re.search(r'\bNear\b', code) or re.search(r'\bLocal\b', code):
            probs.append(nm + ': reserved word Near / directive Local used as an identifier')
        bi_unproven = sorted(b for b in (calls & builtin) if b not in words)
        if bi_unproven:
            probs.append(nm + ': built-ins never used in a script that ran: %s' % bi_unproven)
        mu = set(re.findall(r'\.([A-Za-z_]\w*)', code))
        eu = set(re.findall(r'\b(e[A-Z]\w*|ePadMode_\w+)\b', code))
        um, ue = sorted(mu - members), sorted(eu - enums)
        if um or ue:
            probs.append(nm + ': members %s / enums %s never used in a script that ran' % (um, ue))
        used[nm] = (len(mu), len(eu))
        proc = re.findall(r'^Procedure (\w+);$', t, re.M)[-1]
        body = t[t.index('Procedure %s;' % proc):]
        if nm == 'FabB4_J1Conn':
            continue
        # every refusal before the first write; DO NOT SAVE on post-check failure; Check has no write
        if nm == 'FabB4_J1Check':
            for bad in ('BeginModify', 'EndModify', 'PreProcess', 'PostProcess', 'MoveToXY', 'SaveToFile', 'GraphicallyInvalidate',
                        'RemovePCBObject', 'AddPCBObject', 'ViewManager_FullUpdate', 'PlaceRN(', 'RunProcess', 'Rebuild',
                        'PCBObjectFactory', 'SendMessageToRobots', 'PolygonRepour'):
                if bad in code:
                    probs.append('Check is not read-only: %r' % bad)
            wchk = sorted(set(re.findall(r'([A-Za-z_]\w*(?:\.\w+)+)\s*:=', code)))
            if wchk != ['AT.Sorted', 'AV.Sorted', 'RT.Sorted', 'RV.Sorted']:
                probs.append('Check property writes %r' % wchk)
            continue
        ref_at = body.index("ShowMessage('Refusing (%s): " % proc)
        first_write = min(body.index(w) for w in ('PCBServer.PreProcess', 'BeginModify', 'PlaceRN(', 'RemovePCBObject', 'CurrentLayer :=',
                                                  'RunProcess(', 'PCBObjectFactory', 'PolygonRepour', 'Rebuild') if w in body)
        if not ref_at < first_write:
            probs.append(nm + ': the refusal block is not before the first write')
        if "Fail('before" in body[first_write:] or 'PrePad(' in body[first_write:]:
            probs.append(nm + ': a precondition runs after the first write')
        if body.count("ShowMessage('DO NOT SAVE (%s): " % proc) != 1 or body.index("'DO NOT SAVE (%s): " % proc) < first_write:
            probs.append(nm + ': DO NOT SAVE message missing or misplaced')
    tp, to, tt, tc, tn = (texts[k] for k in ('FabB4_J1Place', 'FabB4_Outline', 'FabB4_Title', 'FabB4_J1Check', 'FabB4_J1Conn'))
    new, pads, before = PL['new'], PL['pads'], PL['pads_before']
    # Place: PlaceRN == placement.json; PrePad == pads_before (== the post-JTAG model); VPad == pads (== base_moved)
    pr = re.findall(r"PlaceRN\('(\w+)', ([\d.]+), ([\d.]+), ([\d.]+), '(\w+)', ([\d.]+), ([\d.]+), '(\w+)', ([\d.]+), ([\d.]+)\);", tp)
    want = [(r, '%.1f' % new[r]['rot'], f4(new[r]['x']), f4(new[r]['y']), a, f4(pads[r + '-' + a]['x']), f4(pads[r + '-' + a]['y']),
             b, f4(pads[r + '-' + b]['x']), f4(pads[r + '-' + b]['y'])) for r, _, _, _, a, b in MOVERS]
    if pr != want:
        probs.append('PlaceRN %r' % pr)
    cur_m = {(p['ref'], p['pad']): p for p in jl(os.path.join(JT_FINAL, 'gates', 'final3', 'result_model.json'))['pads']}
    pre = re.findall(r"PrePad\('(\w+)', '(\w+)', '([^']*)', ([\d.]+), ([\d.]+)\)", tp)
    if len(pre) != 22:
        probs.append('Place PrePad count %d' % len(pre))
    for ref, n, net, x, y in pre:
        b = cur_m[(ref, n)]
        if b['net'] != net or abs(b['x'] - float(x)) > 1e-4 or abs(b['y'] - float(y)) > 1e-4:
            probs.append('PrePad %s-%s vs the post-JTAG model %r' % (ref, n, (b['net'], b['x'], b['y'])))
    bm = {(p['ref'], p['pad']): p for p in jl(os.path.join(HERE, 'base_moved.json'))['pads']}
    for nm, t in (('Place', tp), ('Check', tc)):
        vp = re.findall(r"VPad\('(\w+)', '(\w+)', '([^']*)', ([\d.]+), ([\d.]+)\)", t)
        if len(vp) != 22:
            probs.append(nm + ' VPad count %d' % len(vp))
        for ref, n, net, x, y in vp:
            r = bm[(ref, n)]
            if r['net'] != net or abs(r['x'] - float(x)) > 1e-4 or abs(r['y'] - float(y)) > 1e-4:
                probs.append('%s VPad %s-%s vs base_moved %r' % (nm, ref, n, (r['net'], r['x'], r['y'])))
    for ref, pat, bot, _, _, _ in E4.MOVERS:
        j = JPL['new'][ref]
        s = "If Not CompOk('%s', '%s', %s, %s, %s, %s, 0.002, Why) Then Fail(" % (ref, pat, 'True' if bot else 'False', '%.1f' % j['rot'],
                                                                             f4(j['x']), f4(j['y']))
        if s not in tp or s not in tc:
            probs.append('JTAG precondition / check of %s' % ref)
    for ref, pat, bot, np_, _, _ in MOVERS:
        c = PL['current'][ref]
        if "CompOk('%s', '%s', %s, %s, %s, %s, 0.002, Why) Then Fail('before: ' + Why);" % (
                ref, pat, 'True' if bot else 'False', '%.1f' % c['rot'], f4(c['x']), f4(c['y'])) not in tp:
            probs.append('Place: post-JTAG origin precondition of %s missing' % ref)
    wset = sorted(set(re.findall(r'([A-Za-z_]\w*(?:\.\w+)+)\s*:=', re.sub(r"'[^']*'", "''", re.sub(r'\{[^}]*\}', '', tp)))))
    if wset != ['C.Rotation', 'C.X', 'C.Y']:
        probs.append('Place: property writes %r' % wset)
    # Outline: exactly the NoPmod writes
    wset = sorted(set(re.findall(r'([A-Za-z_]\w*(?:\.\w+)+)\s*:=', re.sub(r"'[^']*'", "''", re.sub(r'\{[^}]*\}', '', to)))))
    if wset != ['Brd.CurrentLayer', 'P.Segments[k]', 'PCBServer.SystemOptions.PolygonRepour', 'Seg.vx', 'T.Layer', 'T.Selected',
                'T.Width', 'T.X1', 'T.X2', 'T.Y1', 'T.Y2'] and wset != ['Brd.CurrentLayer', 'PCBServer.SystemOptions.PolygonRepour',
                                                                  'Seg.vx', 'T.Layer', 'T.Selected', 'T.Width', 'T.X1', 'T.X2', 'T.Y1', 'T.Y2']:
        probs.append('Outline: property writes %r' % wset)
    nb = rd(NOPMOD_BOARD)
    for s in ("AddStringParameter('Mode', 'BOARDOUTLINE_FROM_SEL_PRIMS');", "RunProcess('PCB:PlaceBoardOutline');",
              "RunProcess('PCB:DeSelect');", "AddStringParameter('Scope', 'All');", 'PCBServer.SystemOptions.PolygonRepour := eAlwaysRepour;',
              'P.Segments[k] := Seg;', 'P.Rebuild;', 'P.BeginModify;', 'P.EndModify;', 'Seg := P.Segments[k];'):
        if s not in nb or s not in to:
            probs.append('Outline: NoPmod_Board statement %r' % s)
    if edge_block()[1:] not in nb or edge_block() not in to:
        probs.append('Outline: Edge() is not NoPmod_Board.pas text')
    for k in ('Edge(Brd, 0.00, 0.00, 68.58, 0.00);', 'Edge(Brd, 68.58, 0.00, 68.58, 25.40);', 'Edge(Brd, 68.58, 25.40, 0.00, 25.40);',
              'Edge(Brd, 0.00, 25.40, 0.00, 0.00);', 'Seg.vx := Brd.XOrigin + MMsToCoord(68.33);', 'If Abs(MX(Seg.vx) - 69.60) <= 0.002 Then',
              "PolyOk('L2_GND_PLANE', eMidLayer3, 'GND', 0.25, 69.60, 'before');", "PolyOk('L5_VCC3V3_PLANE', eMidLayer4, 'VCC3V3', 0.25, 69.60, 'before');",
              "PolyOk('L2_GND_PLANE', eMidLayer3, 'GND', 0.25, 68.33, 'after');", "PolyOk('L5_VCC3V3_PLANE', eMidLayer4, 'VCC3V3', 0.25, 68.33, 'after');",
              "EdgesOk(69.85, 'before');", "OutlineOk(69.85, 'before');", "EdgesOk(68.58, 'after');", "OutlineOk(68.58, 'after');"):
        if to.count(k) != 1:
            probs.append('Outline: %r appears %d times' % (k, to.count(k)))
    # the outline numbers == the planned native outline (placement.json "outline")
    o = PL['outline']
    if o['east'] != W_NEW or o['east_old'] != W_OLD or any(v != [[PB, PB], [W_NEW - PB, PB], [W_NEW - PB, H - PB], [PB, H - PB], [PB, PB]]
                                                           for v in (p['vertices'] for p in o['polygons'].values())):
        probs.append('placement.json outline differs from the script constants')
    # Title: the numbers == gate silk record + margins
    ta, rb, sp = SIL['title_after'], SIL['rev'], SIL['spots']
    for s in ("TT := OneTextAt(eTopOverlay, '%s', 37.7000, 3.7700, 0, 0.01, Why);" % TITLE_OLD,
              "TT.MoveToXY(Brd.XOrigin + MMsToCoord(%s), Brd.YOrigin + MMsToCoord(%s));" % (f4(sp['title']['x']), f4(sp['title']['y'])),
              "TT.Text := '%s';" % TITLE_NEW, "TR.Text := '%s';" % REV, 'TR.MirrorFlag := True;', 'TR.Layer := eBottomOverlay;',
              'TR.Size := MMsToCoord(%s);' % f4(rb['h']), 'TR.Width := MMsToCoord(%s);' % f4(rb['stroke']),
              'TR.XLocation := Brd.XOrigin + MMsToCoord(%s);' % f4(rb['x']), 'TR.YLocation := Brd.YOrigin + MMsToCoord(%s);' % f4(rb['y'])):
        if tt.count(s) != 1:
            probs.append('Title: %r appears %d times' % (s, tt.count(s)))
    body_t = tt[tt.index('Procedure TitleRev4;'):]
    if not body_t.index('TR.MirrorFlag := True;') < body_t.index('PCBServer.PreProcess'):
        probs.append('Title: the new text is not built before the board is touched')
    if (sp['title']['x'], sp['title']['y'], sp['rev']['x'], sp['rev']['y'], sp['rev']['h'], sp['rev']['stroke']) != (40.30, 3.77, 49.00, 15.125, 1.00, 0.15):
        probs.append('spots.json title / rev differ from the gated spots')
    for k in ('title', 'rev'):
        for sd in 'WSEN':
            if tol[k][sd] > MAR['texts'][k]['sides'][sd]['allow'] - 0.01 + 1e-9:
                probs.append('post-check tolerance %s %s %.3f exceeds the margin %s less 0.01' % (k, sd, tol[k][sd], MAR['texts'][k]['sides'][sd]['allow']))
    if tol['title']['N'] > tol['rev']['N'] + 1e-9 or tol['title']['S'] > tol['rev']['S'] + 1e-9:
        probs.append('title precondition envelope wider than the REV tolerance (accept-then-DO-NOT-SAVE band) %s' % tol)
    cal = title_calibration(SIL)
    if body_t.count('           (Abs(MX(R.Right) - (%s + dR)) > 0.15) Then' % f4(ta['box'][2] + cal['right_corr'])) != 1 or \
            not 0.20 <= cal['right_corr'] <= 0.24:
        probs.append('Title: the Right relative check is not model + the measured last-glyph correction %s' % cal)
    cpl = '        If (dT > %s) Or (dB < -%s) Then' % ('%.3f' % tol['rev']['N'], '%.3f' % tol['rev']['S'])
    if body_t.count(cpl) != 1 or not body_t.index(cpl) < body_t.index("ShowMessage('Refusing (TitleRev4): "):
        probs.append('Title: the REV coupling refusal is missing or after the refusal block')
    rtop = re.findall(r'Or \(MY\(R\.Top\) > ([\d.]+)\) Then', body_t)
    if not rtop or abs(float(rtop[-1]) - (rb['box'][3] + tol['rev']['N'])) > 1e-4:
        probs.append('Title: REV Top post-check limit %r != model top + tolerance' % rtop)
    # Conn: FabB4_Conn.pas with the two substitutions
    src = rd(CONN_SRC)
    cb = tn.split('}', 1)[1]
    back = cb.replace('RebuildConnRev4J1', 'RebuildConnRev4').replace(LOG_J1, LOG_JT)
    if back[:1] != '\n' or back[1:] != src[src.index('}') + 1:] or cb.count(LOG_J1) != 1 or 'Procedure RebuildConnRev4J1;' not in cb:
        probs.append('Conn body is not FabB4_Conn.pas with the name / log substitutions')
    # Check tables
    for lst, k in (('AT', 'at'), ('AV', 'av'), ('RT', 'rt'), ('RV', 'rv')):
        got = re.findall(r"    %s\.Add\('([^']*)'\);" % lst, tc)
        if got != keys[k]:
            probs.append('Check %s table differs from final_plan.json' % lst)
    vc = re.findall(r"n := ViaCount\('', ([\d.]+), ([\d.]+), eTopLayer, eTopLayer, 0, 0, True\);\n    If n <> (\d+) Then", tc)
    if sorted((float(x), float(y), int(c)) for x, y, c in vc) != sorted((x, y, c) for (x, y), c in keys['sites'].items()):
        probs.append('Check via site counts')
    cp = rd(COPPER_PAS)
    for fn in ('LN', 'UM', 'TrackKey', 'ViaKey'):
        m = re.search(r'^Function %s\(.*?^End;\n' % fn, cp, re.S | re.M)
        if not m or m.group(0) not in tc:
            probs.append('Check: %s is not emit_delta text' % fn)
    oa = own_arc_block()[1:]
    if oa not in rd(SILK3) or oa not in tp or oa not in tc:
        probs.append('OwnArc is not FabB3_Silk.pas text')
    cpc = re.sub(r"'[^']*'", "''", re.sub(r'\{[^}]*\}', '', cp))
    um = sorted(set(re.findall(r'\.([A-Za-z_]\w*)', cpc)) - members)
    ue = sorted(set(re.findall(r'\b(e[A-Z]\w*|ePadMode_\w+)\b', cpc)) - enums)
    if um or ue:
        probs.append('FabBCopper_Rev4J1: members %s / enums %s never used in a script that ran' % (um, ue))
    used['FabBCopper_Rev4J1'] = (len(set(re.findall(r'\.([A-Za-z_]\w*)', cpc))), len(set(re.findall(r'\b(e[A-Z]\w*|ePadMode_\w+)\b', cpc))))
    return probs, used


def silk_record():
    """the gate's silk record for plan B (gates/B/silk.txt): title before / after and the REV text, plus the spots"""
    rec = {}
    with open(os.path.join(GATE, 'silk.txt')) as f:
        for ln in f:
            for key in ('title: ', 'rev: ', 'rev gaps: '):
                if ln.startswith(key):
                    rec[key[:-2]] = json.loads(ln[len(key):])
    spots = jl(os.path.join(HERE, 'spots.json'))
    T = rec['title']
    assert T['changed'] and T['before']['text'] == TITLE_OLD and T['after']['text'] == TITLE_NEW
    assert (T['before']['x'], T['before']['y']) == (37.7, 3.77) and (T['after']['x'], T['after']['y']) == (spots['title']['x'], spots['title']['y'])
    R = rec['rev']
    assert R['text'] == REV and R['mirrored'] and (R['x'], R['y'], R['h'], R['stroke']) == (spots['rev']['x'], spots['rev']['y'], spots['rev']['h'], spots['rev']['stroke'])
    G = jl(os.path.join(GATE, 'geom_res.json'))
    nbt = [dict(text=t['text'], x=t['x'], y=t['y']) for t in G['texts'] if t['kind'] == 'free' and t['layer'] == 33 and
           ((t['text'] == 'C19' and abs(t['x'] - 38.3032) < 1e-3) or (t['text'] == 'U1' and abs(t['x'] - 45.867) < 1e-3))]
    assert len(nbt) == 2, nbt
    tb = dict(T['before'])
    RG = rec['rev gaps']
    assert RG['box'] == R['box'] and not RG['below_copper'] and not RG['below_opening'] and not RG['bodies_hit'], RG
    return {'title_before': tb, 'title_after': T['after'], 'rev': R, 'rev_gaps': RG, 'spots': spots, 'neighbour_texts': nbt}


def main():
    for f, m in MD5.items():
        assert md5(os.path.join(HERE, f)) == m, (f, md5(os.path.join(HERE, f)))
    assert md5(JT_PLACEMENT) == JT_PLACEMENT_MD5
    assert os.path.exists(COPPER_PAS), 'run emit_j1_copper.py first'
    blocks = E4.prove_blocks()
    ed = load_module('emit_delta', os.path.join(TOOLS, 'emit_delta.py'))
    PL = jl(os.path.join(HERE, 'placement.json'))
    JPL = jl(JT_PLACEMENT)
    P = jl(os.path.join(HERE, 'final_plan.json'))
    R = jl(os.path.join(GATE, 'result_model.json'))
    MAR = jl(os.path.join(HERE, 'title_margins.json'))
    assert [m[0] for m in MOVERS] == PL['moved']
    SIL = silk_record()
    texts = {}
    h, b = place_script(PL, JPL)
    texts['FabB4_J1Place'] = write('FabB4_J1Place', h, b, 'PlaceJ1Rev4')
    h, b = outline_script(PL, None)
    texts['FabB4_Outline'] = write('FabB4_Outline', h, b, 'OutlineRev4')
    CAL = title_calibration(SIL)
    h, b, tol = title_script(PL, SIL, MAR, R, CAL)
    texts['FabB4_Title'] = write('FabB4_Title', h, b, 'TitleRev4')
    h, b = conn_script()
    texts['FabB4_J1Conn'] = write('FabB4_J1Conn', h, b, 'RebuildConnRev4J1')
    h, b, keys = check_script(PL, JPL, P, R, ed, SIL, tol)
    texts['FabB4_J1Check'] = write('FabB4_J1Check', h, b, 'CheckRev4J1')
    probs, used = read_back(texts, PL, JPL, keys, SIL, tol, MAR)
    for n, t in texts.items():
        if rd(os.path.join(TOOLS, n + '.pas')) != t:
            probs.append(n + ' on disk differs from the generated text')
    print('verbatim blocks proven equal to Rev_3 (jtag emitter prove_blocks): %s' % ', '.join(blocks))
    print('corpus: %d proven scripts (Rev_4 FabB* except the JTAG and J1 scripts, Rev_3 FabB3_* + FabBCopper_LD6, no-PMOD Rev_1 / 2 / 4)'
          % len(CORPUS))
    print('title / REV post-check tolerances (mm, per side): %s' % tol)
    print('title Gerber calibration: %s' % CAL)
    for n, t in texts.items():
        proc = re.findall(r'^Procedure (\w+);$', t, re.M)[-1]
        print('%-20s %4d lines  md5 %s  procedure %-18s PrjScr md5 %s  (members %d, enums %d all in CORPUS)' % (
            n + '.pas', t.count('\n') + 1, md5(os.path.join(TOOLS, n + '.pas')), proc, md5(os.path.join(TOOLS, n + '.PrjScr')),
            used[n][0], used[n][1]))
    print('read-back: %s' % ('OK, 0 problems' if not probs else '%d PROBLEMS' % len(probs)))
    for p in probs:
        print('  ', p)
    return 1 if probs else 0


if __name__ == '__main__':
    sys.exit(main())

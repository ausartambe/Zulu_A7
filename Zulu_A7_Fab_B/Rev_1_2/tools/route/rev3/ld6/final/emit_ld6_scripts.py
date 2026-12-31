"""emit_ld6_scripts.py -- judge stage 2026-12-10 (LD6 move, owner: "LD6 only, keep U2"): writes the four non-copper
Altium DelphiScripts of the LD6 move into tools/ (NEW file and procedure names: Altium caches compiled .pas by name).
    python -B tools/route/rev3/ld6/final/emit_ld6_scripts.py [--force]
Writes (tools/):
  FabB3_LD6Place.pas / .PrjScr  procedure PlaceLD6L: LD6 (35.50, 19.97) rot 180 -> (27.875, 20.525) rot 0 and R136
                                (35.60, 19.10) rot 0 -> (27.30, 21.42) rot 0, both Top; FabB3_Place PlaceR pattern with
                                NAMED pads (LD6: K / A); the cathode dot must ride to (29.65, 20.55).
  FabB3_LD6Silk.pas / .PrjScr   procedure SilkLD6: free Top Overlay "LD6" (37.14, 19.60) -> (24.07, 20.92); LD6's dot
                                (29.65, 20.55) -> (28.675, 21.475) (north of LD6-K: the riding spot is beside X1-MH1).
  FabB3_LD6Check.pas / .PrjScr  procedure CheckLD6: READ-ONLY probe (pads, label, dot and its nearest pad, mask rules and
                                caches, the new / removed / kept vias).
  FabB3_LD6Conn.pas / .PrjScr   procedure RebuildConnLD6: FabB3_Fix1Conn.pas with its own name and log.
Every number comes from final/placement.json (place_ld6.py on final/spec.json, Components6-calibrated), final/spots.json,
final/final_plan.json and the gate's silk report (final/gates/final/silk.txt).  Pascal helpers are the texts of the
generators whose scripts already ran on this board (tools/route/rev3/final/emit_rev3_scripts.py: guard, Fail, pads,
texts; tools/route/rev3/fix1/emit_fix1.py: rules, OwnArc, DotWhere, DomRule, MaskCache).  Then every script is read
back (guard, undeclared routines, numbers, read-only-ness).
"""
import hashlib
import importlib.util
import json
import os
import re
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
LD6 = os.path.dirname(HERE)
R3 = os.path.dirname(LD6)
TOOLS = os.path.abspath(os.path.join(R3, '..', '..'))
sys.path.insert(0, os.path.join(R3, 'final'))
sys.path.insert(0, os.path.join(R3, 'fix1'))
sys.path.insert(0, os.path.join(LD6, 'harness'))
import emit_rev3_scripts as E3  # noqa: E402  (GUARD / HELPERS / PADS / TEXTS; main() not run)
import emit_fix1 as F1  # noqa: E402          (VARS / EXTRA / POSTRULE; main() not run)
import ld6lib  # noqa: E402                   (KEEP_VIAS)

STAMP = '2026-12-10'
MD5 = {'final_plan.json': '39a5951b6a7e2bc8abbeceff0bbd8428', 'spots.json': '4177eec3feecb312782312523cd390d7',
       'base_moved.json': 'f86cc90edd899aaf90c8a292ab406a17', 'placement.json': 'd931932e22cc7fa5420231a9a9b8c7b7',
       'spec.json': '581030624c52d5368d5eb3b6571fe005'}
CONN_SRC_MD5 = '9650f88ad77b9b5aecab215dca079f42'      # tools/FabB3_Fix1Conn.pas, ran on this board 2026-12-10 04:46
BS = chr(92)
LOG = 'C:' + BS.join(['', 'Users', 'tambe', 'Documents', 'Electronics', 'Zulu_A7', 'Zulu_A7_Fab_B', 'Rev_3', 'tools',
                      'route', 'rev3', 'ld6', 'final', 'connections_after_ld6.txt'])
LOG_F1 = 'C:' + BS.join(['', 'Users', 'tambe', 'Documents', 'Electronics', 'Zulu_A7', 'Zulu_A7_Fab_B', 'Rev_3', 'tools',
                         'route', 'rev3', 'fix1', 'connections_after_fix1.txt'])
LAY = {'Top Layer': 'eTopLayer', 'L2-GND': 'eMidLayer3', 'L3-SIG': 'eMidLayer1', 'L4-SIG': 'eMidLayer2',
       'L5-VCC3V3': 'eMidLayer4', 'Bottom Layer': 'eBottomLayer'}
f4 = lambda v: '%.4f' % v  # noqa: E731
CONTROLS = [('R136', '1', 'SolderMaskExpansion', 0.05), ('R136', '2', 'SolderMaskExpansion', 0.05),
            ('X1', 'MH1', 'SolderMaskExpansion', None)]


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def write(name, header, body, proc):
    pas = os.path.join(TOOLS, name + '.pas')
    if os.path.exists(pas) and '--force' not in sys.argv:
        raise SystemExit('%s exists (use --force to regenerate)' % pas)
    text = header.rstrip() + '\n' + body
    assert 'Procedure %s;' % proc in text
    assert '\r' not in text
    open(pas, 'w', newline='\n').write(text)
    open(os.path.join(TOOLS, name + '.PrjScr'), 'w', newline='\n').write(
        '[Design]\nVersion=1.0\n\n[Document1]\nDocumentPath=%s.pas\n' % name)
    return text


HIDDEN = r"""
Procedure HiddenOk(Ref, Stage : String; NP : Integer);
Var
    C : IPCB_Component;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Begin Fail(Stage + ': ' + Ref + ' is not on the board'); Exit; End;
    If C.NameOn Then Fail(Stage + ': ' + Ref + ' designator is shown (the silk plan assumes it hidden)');
    If C.CommentOn Then Fail(Stage + ': ' + Ref + ' comment is shown (the silk plan assumes it hidden)');
    If PadCount(C) <> NP Then Fail(Stage + ': ' + Ref + ' has ' + IntToStr(PadCount(C)) + ' pads, expected ' + IntToStr(NP));
End;
"""

PLACE = r"""
Procedure PlaceAt(Ref : String; Rot, X, Y : Double);
Var
    C : IPCB_Component;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    C.BeginModify;
    C.Rotation := Rot;
    C.EndModify;
    C.BeginModify;
    C.X := Brd.XOrigin + MMsToCoord(X);
    C.Y := Brd.YOrigin + MMsToCoord(Y);
    C.EndModify;
End;

Function PadAt(Ref, PName : String; X, Y : Double) : Boolean;
Var
    C : IPCB_Component;
    P : IPCB_Pad;
Begin
    Result := False;
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Exit;
    P := FindPad(C, PName);
    If P = Nil Then Exit;
    If (Abs(MX(P.X) - X) <= 0.001) And (Abs(MY(P.Y) - Y) <= 0.001) Then Result := True;
End;

{ FabB3_Place PlaceR with NAMED pads (LD6: K / A, R136: 1 / 2): set the rotation, then the origin; accepted only when
  both pads land on the planned spots within 0.001 mm, trying +90 steps.  The side never changes (Top, checked before). }
Procedure PlaceRN(Ref : String; Rot, X, Y : Double; PA : String; XA, YA : Double; PB : String; XB, YB : Double);
Var
    k  : Integer;
    ok : Boolean;
    r  : Double;
Begin
    ok := False;
    k := 0;
    While (Not ok) And (k < 4) Do
    Begin
        r := Rot + 90 * k;
        While r >= 360 Do r := r - 360;
        PlaceAt(Ref, r, X, Y);
        ok := PadAt(Ref, PA, XA, YA) And PadAt(Ref, PB, XB, YB);
        k := k + 1;
    End;
    If Not ok Then
        Fail('after: ' + Ref + ' pads ' + PA + '/' + PB + ' do not land on ' + FmtXY(XA, YA) + ' / ' + FmtXY(XB, YB) + ' at any rotation')
    Else
        Info := Info + Ref + ' rotation ' + FormatFloat('0.#', r) + '; ';
End;
"""

BOX = r"""
{ the label's bounding rectangle against the planned ink box: left / bottom within 0.10 mm (Altium's box of a
  stroke text starts at anchor - stroke/2, as C7 / C20 read in X2Pads3), right / top within 0.30 mm (font advance) }
Function BoxOk(TX : IPCB_Text; L, B, R, U : Double) : Boolean;
Var
    Rc : TCoordRect;
Begin
    Rc := TX.BoundingRectangle;
    Result := (Abs(MX(Rc.Left) - L) <= 0.10) And (Abs(MY(Rc.Bottom) - B) <= 0.10) And
              (Abs(MX(Rc.Right) - R) <= 0.30) And (Abs(MY(Rc.Top) - U) <= 0.30);
End;
"""

PROBE = r"""
{ vias at (X, Y) within 0.001 mm: AnyKind = every via there; else only net Net, LowLayer Lo, HighLayer Hi, size S, hole H }
Function ViaCount(Net : String; X, Y : Double; Lo, Hi : TLayer; S, H : Double; AnyKind : Boolean) : Integer;
Var
    It : IPCB_BoardIterator;
    O  : IPCB_Via;
    nm : String;
    ok : Boolean;
Begin
    Result := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eViaObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    O := It.FirstPCBObject;
    While O <> Nil Do
    Begin
        If (Abs(MX(O.X) - X) <= 0.001) And (Abs(MY(O.Y) - Y) <= 0.001) Then
        Begin
            nm := '';
            If O.Net <> Nil Then nm := O.Net.Name;
            ok := AnyKind;
            If Not ok Then
            Begin
                If (nm = Net) And (O.LowLayer = Lo) And (O.HighLayer = Hi) Then
                    If (Abs(CoordToMMs(O.Size) - S) <= 0.001) And (Abs(CoordToMMs(O.HoleSize) - H) <= 0.001) Then ok := True;
            End;
            If ok Then Result := Result + 1;
        End;
        O := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

{ nearest pad on the Top side (Top Layer SMD or multi-layer) to (X, Y) by the gap to its bounding rectangle (which
  reads larger than the copper; ranking only).  Returns the squared gap; Nm = Ref-Pad; GK2 = LD6-K's squared gap. }
Function NearestPad(X, Y : Double; Var Nm : String; Var GK2 : Double) : Double;
Var
    It : IPCB_BoardIterator;
    P  : IPCB_Pad;
    Rc : TCoordRect;
    dx, dy, d2, best : Double;
    s  : String;
Begin
    best := 1000000.0;
    Nm := '';
    GK2 := -1;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(ePadObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    P := It.FirstPCBObject;
    While P <> Nil Do
    Begin
        If (P.Layer = eTopLayer) Or (P.Layer = eMultiLayer) Then
        Begin
            Rc := P.BoundingRectangle;
            dx := 0;
            dy := 0;
            If X < MX(Rc.Left) Then dx := MX(Rc.Left) - X;
            If X > MX(Rc.Right) Then dx := X - MX(Rc.Right);
            If Y < MY(Rc.Bottom) Then dy := MY(Rc.Bottom) - Y;
            If Y > MY(Rc.Top) Then dy := Y - MY(Rc.Top);
            d2 := dx * dx + dy * dy;
            s := '(free)-' + P.Name;
            If P.InComponent Then s := P.Component.Name.Text + '-' + P.Name;
            If s = 'LD6-K' Then GK2 := d2;
            If d2 < best Then
            Begin
                best := d2;
                Nm := s;
            End;
        End;
        P := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    Result := best;
End;
"""


def place_script(PL):
    cur, new, pads, before, dot = PL['current'], PL['new'], PL['pads'], PL['pads_before'], PL['dot']
    assert cur['LD6']['layer'] == new['LD6']['layer'] == cur['R136']['layer'] == new['R136']['layer'] == 'TOP'
    hdr = """{ FabB3_LD6Place.pas -- GENERATED %s by tools/route/rev3/ld6/final/emit_ld6_scripts.py; do not edit by hand.
  Fab B Rev 3, LD6 move (owner: "LD6 only, keep U2"; judged plan C, tools/route/rev3/ld6/DECISION.md):
  LD6 (LED0603, Top) (%s, %s) rot %g -> (%s, %s) rot %g: K (cathode, FT-RXTX-LED) east at %s, A (NetLD6_A) west
  at %s, west of X1's shell; R136 (R0201, Top) (%s, %s) rot %g -> (%s, %s) rot %g: 1 (VCC3V3) %s, 2 (NetLD6_A) %s.
  FabB3_Place PlaceR pattern with NAMED pads (set rotation, then origin; accepted only when both pads land within
  0.001 mm, trying +90 steps).  LD6's cathode dot (an LD6-owned Top Overlay arc, r 0.10 / w 0.20) rides with LD6:
  (%s, %s) -> %s (rotated about the origin, then translated); FabB3_LD6Silk moves it next.
  Placement moves component primitives only; the free copper stays, so final/base_moved.json is what FabBCopper_LD6
  expects next.  RUN FIRST.  Preconditions (nothing moves unless all hold): both parts' footprint, side, origin and
  rotation (0.002 mm), designator and comment hidden, 2 pads each, every pad's name, net and place (0.002 mm), the dot
  at its released spot.  After: 4 pads (0.001 mm), origins, hidden texts, the dot at %s, the free "LD6" label
  untouched; a miss is DO NOT SAVE.  Procedure PlaceLD6L. }
""" % (STAMP, f4(cur['LD6']['x']), f4(cur['LD6']['y']), cur['LD6']['rot'], f4(new['LD6']['x']), f4(new['LD6']['y']),
       new['LD6']['rot'], E3_xy(pads['LD6-K']), E3_xy(pads['LD6-A']), f4(cur['R136']['x']), f4(cur['R136']['y']),
       cur['R136']['rot'], f4(new['R136']['x']), f4(new['R136']['y']), new['R136']['rot'], E3_xy(pads['R136-1']),
       E3_xy(pads['R136-2']), f4(dot['from'][0]), f4(dot['from'][1]), E3_xy((dot['x'], dot['y'])), E3_xy((dot['x'], dot['y'])))
    lab = PL['label_now']
    L = []
    a = L.append
    a('Procedure PlaceLD6L;')
    a('Var')
    a('    Why : String;')
    a('    W   : String;')
    a('    k   : Integer;')
    a('Begin')
    a("    Brd := GuardBoard('PlaceLD6L');")
    a('    If Brd = Nil Then Exit;')
    a("    Bad := '';")
    a('    NBad := 0;')
    a('    NPadOk := 0;')
    a("    Info := '';")
    a("    If CompOk('LD6', 'LED0603', False, %s, %s, %s, 0.002, Why) Then" % ('%.1f' % new['LD6']['rot'], f4(new['LD6']['x']), f4(new['LD6']['y'])))
    a('    Begin')
    a("        ShowMessage('PlaceLD6L: LD6 is already at (%s, %s) rot %g; nothing changed (was this script run before?).');"
      % (f4(new['LD6']['x']), f4(new['LD6']['y']), new['LD6']['rot']))
    a('        Exit;')
    a('    End;')
    for ref, pat in (('LD6', 'LED0603'), ('R136', 'R0201')):
        c = cur[ref]
        a("    If Not CompOk('%s', '%s', False, %s, %s, %s, 0.002, Why) Then Fail('before: ' + Why);"
          % (ref, pat, '%.1f' % c['rot'], f4(c['x']), f4(c['y'])))
        a("    HiddenOk('%s', 'before', 2);" % ref)
        for key in sorted(k for k in before if k.startswith(ref + '-')):
            p = before[key]
            a("    PrePad('%s', '%s', '%s', %s, %s);" % (ref, key.split('-')[1], p['net'], f4(p['x']), f4(p['y'])))
        if ref == 'LD6':
            a("    If DotWhere(%s, %s, %s, %s, W) <> 1 Then Fail('before: LD6 dot is ' + W + ', expected %s r 0.100 w 0.200');"
              % (f4(dot['from'][0]), f4(dot['from'][1]), f4(dot['from'][0]), f4(dot['from'][1]), E3_xy(dot['from'])))
    a("    If OneTextAt(eTopOverlay, 'LD6', %s, %s, %s, 0.002, Why) = Nil Then Fail('before: ' + Why);"
      % (f4(lab['x']), f4(lab['y']), '%.1f' % lab['rot']))
    a('    If NBad > 0 Then')
    a('    Begin')
    a("        ShowMessage('Refusing (PlaceLD6L): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad);")
    a('        Exit;')
    a('    End;')
    a('')
    a('    { ---- apply ---- }')
    a('    PCBServer.PreProcess;')
    a('    Try')
    for ref, pa, pb in (('LD6', 'K', 'A'), ('R136', '1', '2')):
        n, A, B = new[ref], pads[ref + '-' + pa], pads[ref + '-' + pb]
        a("        PlaceRN('%s', %s, %s, %s, '%s', %s, %s, '%s', %s, %s);" % (
            ref, '%.1f' % n['rot'], f4(n['x']), f4(n['y']), pa, f4(A['x']), f4(A['y']), pb, f4(B['x']), f4(B['y'])))
    a('    Finally')
    a('        PCBServer.PostProcess;')
    a('    End;')
    a('    Brd.ViewManager_FullUpdate;')
    a('')
    a('    { ---- after ---- }')
    for ref, pat in (('LD6', 'LED0603'), ('R136', 'R0201')):
        n = new[ref]
        a("    If Not CompOk('%s', '%s', False, %s, %s, %s, 0.002, Why) Then Fail('after: ' + Why);"
          % (ref, pat, '%.1f' % n['rot'], f4(n['x']), f4(n['y'])))
        a("    HiddenOk('%s', 'after', 2);" % ref)
    for key in ('LD6-K', 'LD6-A', 'R136-1', 'R136-2'):
        p = pads[key]
        a("    VPad('%s', '%s', '%s', %s, %s);" % (key.split('-')[0], key.split('-')[1], p['net'], f4(p['x']), f4(p['y'])))
    a("    k := DotWhere(%s, %s, %s, %s, W);" % (f4(dot['x']), f4(dot['y']), f4(dot['from'][0]), f4(dot['from'][1])))
    a("    If k = 1 Then Info := Info + 'LD6 dot rode with LD6 to ' + W + '; '")
    a("    Else If k = 2 Then Fail('after: LD6 dot stayed at ' + W + ' (it did not move with LD6)')")
    a("    Else Fail('after: LD6 dot is ' + W + ', expected %s r 0.100 w 0.200');" % E3_xy((dot['x'], dot['y'])))
    a("    If OneTextAt(eTopOverlay, 'LD6', %s, %s, %s, 0.002, Why) = Nil Then Fail('after: ' + Why);"
      % (f4(lab['x']), f4(lab['y']), '%.1f' % lab['rot']))
    a('    If NBad > 0 Then')
    a("        ShowMessage('DO NOT SAVE (PlaceLD6L): ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad)")
    a('    Else')
    a("        ShowMessage('PlaceLD6L OK: LD6 at (%s, %s) rot %g and R136 at (%s, %s) rot %g (Top); ' + IntToStr(NPadOk) + "
      "' of 4 pads within 0.001 mm; ' + Info + #13#10 + 'Next: FabBCopper_LD6 > CopperLD6.');"
      % (f4(new['LD6']['x']), f4(new['LD6']['y']), new['LD6']['rot'], f4(new['R136']['x']), f4(new['R136']['y']), new['R136']['rot']))
    a('End;')
    body = F1.VARS + E3.GUARD + E3.HELPERS + E3.PADS + E3.TEXTS + F1.EXTRA + HIDDEN + PLACE + '\n' + '\n'.join(L) + '\n'
    return hdr, body


def silk_script(PL, SP, ink):
    lab, dot = PL['label_now'], PL['dot']
    new, pads = PL['new'], PL['pads']
    ls, ds = SP['label'], SP['dot']
    assert abs(ls['height'] - lab['h']) < 1e-9 and abs(ls['width'] - lab['stroke']) < 1e-9 and ls['rot'] == lab['rot'] == 0
    hdr = """{ FabB3_LD6Silk.pas -- GENERATED %s by tools/route/rev3/ld6/final/emit_ld6_scripts.py; do not edit by hand.
  Fab B Rev 3, LD6 move, silkscreen (spots tools/route/rev3/ld6/final/spots.json, checked by gate_ld6.py and
  final/indep_check.py; rules 0.254 silk-silk and silk to exposed copper / mask opening):
   - free Top Overlay "LD6" (stroke, %g / %g mm) %s -> %s rot 0, west of LD6-A (the only free side: X1 east,
     USB pair south); planned ink x %s..%s y %s..%s, worst 0.319 to the C7 / C8 texts, 0.346 to LD6-A copper;
   - LD6's cathode dot (LD6-owned Top Overlay arc, r 0.10 / w 0.20) %s (where it rode) -> %s, north of LD6-K
     (the riding spot is east of K, beside X1-MH1); 0.300 to K's copper and opening, K the nearest pad (lead 0.425).
  RUN after FabB3_LD6Place and FabBCopper_LD6.  Refuses unless LD6 / R136 are placed, exactly one free "LD6" text exists
  and sits at the old anchor with the board's size, and the dot is where it rode.  After: re-reads both; the label box
  is reported (and checked loosely against the planned ink); a miss is DO NOT SAVE.  Procedure SilkLD6. }
""" % (STAMP, lab['h'], lab['stroke'], E3_xy((lab['x'], lab['y'])), E3_xy((ls['x'], ls['y'])), f4(ink[0]), f4(ink[2]),
       f4(ink[1]), f4(ink[3]), E3_xy((dot['x'], dot['y'])), E3_xy((ds['x'], ds['y'])))
    L = []
    a = L.append
    a('Procedure SilkLD6;')
    a('Var')
    a('    Why : String;')
    a('    W   : String;')
    a('    TL, TX : IPCB_Text;')
    a('    LD : IPCB_Component;')
    a('    A  : IPCB_Arc;')
    a('    na, nall : Integer;')
    a('Begin')
    a("    Brd := GuardBoard('SilkLD6');")
    a('    If Brd = Nil Then Exit;')
    a("    Bad := '';")
    a('    NBad := 0;')
    a('    NPadOk := 0;')
    a("    Info := '';")
    a("    TX := FreeText(eTopOverlay, 'LD6', %s, %s, 0, 0.002, na, nall);" % (f4(ls['x']), f4(ls['y'])))
    a("    If (na = 1) And (nall = 1) And (DotWhere(%s, %s, %s, %s, W) = 1) Then" % (f4(ds['x']), f4(ds['y']), f4(ds['x']), f4(ds['y'])))
    a('    Begin')
    a("        ShowMessage('SilkLD6: the LD6 label and dot are already at %s / %s; nothing changed (was this script run before?).');"
      % (E3_xy((ls['x'], ls['y'])), E3_xy((ds['x'], ds['y']))))
    a('        Exit;')
    a('    End;')
    a('    { parts where FabB3_LD6Place put them }')
    a("    If Not CompOk('LD6', 'LED0603', False, %s, %s, %s, 0.002, Why) Then Fail('before (FabB3_LD6Place first): ' + Why);"
      % ('%.1f' % new['LD6']['rot'], f4(new['LD6']['x']), f4(new['LD6']['y'])))
    for key in ('LD6-K', 'LD6-A', 'R136-1', 'R136-2'):
        p = pads[key]
        a("    If Not PadOk('%s', '%s', '%s', %s, %s, 0.002, Why) Then Fail('before: ' + Why);"
          % (key.split('-')[0], key.split('-')[1], p['net'], f4(p['x']), f4(p['y'])))
    a("    TL := OneTextAt(eTopOverlay, 'LD6', %s, %s, 0, 0.002, Why);" % (f4(lab['x']), f4(lab['y'])))
    a("    If TL = Nil Then Fail('before: ' + Why)")
    a("    Else If (Abs(CoordToMMs(TL.Size) - %s) > 0.005) Or (Abs(CoordToMMs(TL.Width) - %s) > 0.005) Then Fail('before: the LD6 label is not %g / %g mm');"
      % (f4(lab['h']), f4(lab['stroke']), lab['h'], lab['stroke']))
    a("    LD := Brd.GetPcbComponentByRefDes('LD6');")
    a('    A := Nil;')
    a('    If LD <> Nil Then A := OwnArc(LD, na);')
    a("    If DotWhere(%s, %s, %s, %s, W) <> 1 Then Fail('before: LD6 dot is ' + W + ', expected %s r 0.100 w 0.200 (FabB3_LD6Place first)');"
      % (f4(dot['x']), f4(dot['y']), f4(dot['x']), f4(dot['y']), E3_xy((dot['x'], dot['y']))))
    a('    If NBad > 0 Then')
    a('    Begin')
    a("        ShowMessage('Refusing (SilkLD6): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad);")
    a('        Exit;')
    a('    End;')
    a('')
    a('    { ---- apply (FabB3_Silk pattern) ---- }')
    a('    PCBServer.PreProcess;')
    a('    Try')
    a('        TL.BeginModify;')
    a('        TL.MoveToXY(Brd.XOrigin + MMsToCoord(%s), Brd.YOrigin + MMsToCoord(%s));' % (f4(ls['x']), f4(ls['y'])))
    a('        TL.EndModify;')
    a('        TL.GraphicallyInvalidate;')
    a('        A.BeginModify;')
    a('        A.XCenter := Brd.XOrigin + MMsToCoord(%s);' % f4(ds['x']))
    a('        A.YCenter := Brd.YOrigin + MMsToCoord(%s);' % f4(ds['y']))
    a('        A.EndModify;')
    a('        A.GraphicallyInvalidate;')
    a('    Finally')
    a('        PCBServer.PostProcess;')
    a('    End;')
    a('    Brd.ViewManager_FullUpdate;')
    a('')
    a('    { ---- after ---- }')
    a("    TX := OneTextAt(eTopOverlay, 'LD6', %s, %s, 0, 0.002, Why);" % (f4(ls['x']), f4(ls['y'])))
    a("    If TX = Nil Then Fail('after: ' + Why)")
    a('    Else')
    a('    Begin')
    a("        Info := Info + 'label box ' + BoxStr(TX) + ' (planned ink x %s..%s y %s..%s); ';" % (f4(ink[0]), f4(ink[2]), f4(ink[1]), f4(ink[3])))
    a("        If Not BoxOk(TX, %s, %s, %s, %s) Then Fail('after: LD6 label box is ' + BoxStr(TX) + '; the plan has the ink at x %s..%s y %s..%s. Check it on screen before saving.');"
      % (f4(ink[0]), f4(ink[1]), f4(ink[2]), f4(ink[3]), f4(ink[0]), f4(ink[2]), f4(ink[1]), f4(ink[3])))
    a('    End;')
    a("    If DotWhere(%s, %s, %s, %s, W) <> 1 Then Fail('after: LD6 dot is ' + W + ', expected %s r 0.100 w 0.200')"
      % (f4(ds['x']), f4(ds['y']), f4(ds['x']), f4(ds['y']), E3_xy((ds['x'], ds['y']))))
    a("    Else Info := Info + 'LD6 dot ' + W + '; ';")
    a('    If NBad > 0 Then')
    a("        ShowMessage('DO NOT SAVE (SilkLD6): ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad + #13#10 + Info)")
    a('    Else')
    a("        ShowMessage('SilkLD6 OK: LD6 label at %s rot 0; ' + Info + #13#10 + 'Next: Tools > Polygon Pours > Repour All, then FabB3_LD6Check > CheckLD6.');"
      % E3_xy((ls['x'], ls['y'])))
    a('End;')
    body = F1.VARS + E3.GUARD + E3.HELPERS + E3.PADS + E3.TEXTS + F1.EXTRA + BOX + '\n' + '\n'.join(L) + '\n'
    return hdr, body


def check_script(PL, SP, ink, P):
    new, pads = PL['new'], PL['pads']
    ls, ds = SP['label'], SP['dot']
    lab = PL['label_now']
    hdr = """{ FabB3_LD6Check.pas -- GENERATED %s by tools/route/rev3/ld6/final/emit_ld6_scripts.py; do not edit by hand.
  READ-ONLY probe of the LD6 move (changes nothing): LD6 / R136 placed (footprint, side, origin, rotation, hidden texts,
  4 pads within 0.001 mm with their nets); exactly one free "LD6" text, at %s, %g / %g mm (box reported); LD6's
  cathode dot at %s r 0.10 / w 0.20 and the nearest Top-side pad to it is LD6-K; SolderMaskExpansion_LD6 (once,
  InComponent('LD6'), 0 mm) is still the dominant mask rule of LD6-K / LD6-A and their caches, when computed, read 0;
  controls R136-1 / R136-2 / X1-MH1 keep SolderMaskExpansion (R136 caches 0.05); the copper delta's vias: the new
  microvia stack in LD6-K and the two buried L3-L4, the removed via sites empty, the kept U2 stacks still there.
  Run after FabB3_LD6Silk + Repour All (before saving) and again after the save / close / mark / reopen.  Procedure
  CheckLD6. }
""" % (STAMP, E3_xy((ls['x'], ls['y'])), lab['h'], lab['stroke'], E3_xy((ds['x'], ds['y'])))
    L = []
    a = L.append
    a('Procedure CheckLD6;')
    a('Var')
    a('    Why : String;')
    a('    W   : String;')
    a('    TX  : IPCB_Text;')
    a('    k, n : Integer;')
    a('    v, g2, gk2 : Double;')
    a('    nm  : String;')
    a('Begin')
    a("    Brd := GuardBoard('CheckLD6');")
    a('    If Brd = Nil Then Exit;')
    a("    Bad := '';")
    a('    NBad := 0;')
    a('    NPadOk := 0;')
    a("    Info := '';")
    for ref, pat in (('LD6', 'LED0603'), ('R136', 'R0201')):
        n = new[ref]
        a("    If Not CompOk('%s', '%s', False, %s, %s, %s, 0.002, Why) Then Fail(Why);"
          % (ref, pat, '%.1f' % n['rot'], f4(n['x']), f4(n['y'])))
        a("    HiddenOk('%s', 'check', 2);" % ref)
    for key in ('LD6-K', 'LD6-A', 'R136-1', 'R136-2'):
        p = pads[key]
        a("    VPad('%s', '%s', '%s', %s, %s);" % (key.split('-')[0], key.split('-')[1], p['net'], f4(p['x']), f4(p['y'])))
    a("    TX := OneTextAt(eTopOverlay, 'LD6', %s, %s, 0, 0.002, Why);" % (f4(ls['x']), f4(ls['y'])))
    a("    If TX = Nil Then Fail('label: ' + Why)")
    a('    Else')
    a('    Begin')
    a("        If (Abs(CoordToMMs(TX.Size) - %s) > 0.005) Or (Abs(CoordToMMs(TX.Width) - %s) > 0.005) Then Fail('label is not %g / %g mm');"
      % (f4(lab['h']), f4(lab['stroke']), lab['h'], lab['stroke']))
    a("        Info := Info + 'label box ' + BoxStr(TX) + ' (planned ink x %s..%s y %s..%s)' + #13#10;" % (f4(ink[0]), f4(ink[2]), f4(ink[1]), f4(ink[3])))
    a("        If Not BoxOk(TX, %s, %s, %s, %s) Then Fail('label box ' + BoxStr(TX) + ' is off the planned ink');"
      % (f4(ink[0]), f4(ink[1]), f4(ink[2]), f4(ink[3])))
    a('    End;')
    a("    k := DotWhere(%s, %s, %s, %s, W);" % (f4(ds['x']), f4(ds['y']), f4(PL['dot']['x']), f4(PL['dot']['y'])))
    a("    If k = 1 Then Info := Info + 'LD6 dot ' + W + #13#10")
    a("    Else If k = 2 Then Fail('LD6 dot is still where it rode, ' + W + ' (FabB3_LD6Silk not run)')")
    a("    Else Fail('LD6 dot is ' + W + ', expected %s');" % E3_xy((ds['x'], ds['y'])))
    a("    g2 := NearestPad(%s, %s, nm, gk2);" % (f4(ds['x']), f4(ds['y'])))
    a("    If nm <> 'LD6-K' Then Fail('the nearest Top-side pad to the LD6 dot is ' + nm + ', not LD6-K')")
    a("    Else Info := Info + 'nearest pad to the dot: LD6-K (bounding-box gap squared ' + FormatFloat('0.0000', g2) + ' mm2)' + #13#10;")
    a("    PostRule('SolderMaskExpansion_LD6', 'LD6');")
    for pn in ('K', 'A'):
        a("    If DomRule('LD6', '%s') <> 'SolderMaskExpansion_LD6' Then Fail('LD6-%s mask rule is ' + DomRule('LD6', '%s') + ', expected SolderMaskExpansion_LD6');"
          % (pn, pn, pn))
        a("    k := MaskCache('LD6', '%s', v);" % pn)
        a("    If k = eCacheManual Then Fail('LD6-%s mask is MANUAL')" % pn)
        a("    Else If (k <> eCacheInvalid) And (Abs(v) > 0.0001) Then Fail('LD6-%s mask cache reads ' + FormatFloat('0.0000', v) + ' mm, expected 0');" % pn)
        a("    Info := Info + MaskInfo('LD6', '%s') + #13#10;" % pn)
    for ref, pn, rn, ev in CONTROLS:
        a("    If DomRule('%s', '%s') <> '%s' Then Fail('control %s-%s mask rule is ' + DomRule('%s', '%s') + ', expected %s');"
          % (ref, pn, rn, ref, pn, ref, pn, rn))
        if ev is not None:
            a("    k := MaskCache('%s', '%s', v);" % (ref, pn))
            a("    If k = eCacheManual Then Fail('%s-%s mask is MANUAL')" % (ref, pn))
            a("    Else If (k <> eCacheInvalid) And (Abs(v - %s) > 0.0001) Then Fail('%s-%s mask cache reads ' + FormatFloat('0.0000', v) + ' mm, expected %s');"
              % (f4(ev), ref, pn, '%g' % ev))
            a("    Info := Info + MaskInfo('%s', '%s') + #13#10;" % (ref, pn))
    # vias: the plan's new vias (each once, exact kind), the site totals, the removed sites empty, the kept stacks
    sites = {}
    for v in P['vias']:
        a("    If ViaCount('%s', %s, %s, %s, %s, %s, %s, False) <> 1 Then Fail('new via %s %s %s-%s %g/%g not found exactly once');"
          % (v['net'], f4(v['x']), f4(v['y']), LAY[v['from']], LAY[v['to']], f4(v['size']), f4(v['hole']),
             v['net'], E3_xy((v['x'], v['y'])), v['from'], v['to'], v['size'], v['hole']))
        sites[(round(v['x'], 4), round(v['y'], 4))] = sites.get((round(v['x'], 4), round(v['y'], 4)), 0) + 1
    gone = sorted({(round(v['x'], 4), round(v['y'], 4)) for v in P['remove_vias']})
    for (x, y), cnt in sorted(sites.items()):
        a("    n := ViaCount('', %s, %s, eTopLayer, eTopLayer, 0, 0, True);" % (f4(x), f4(y)))
        a("    If n <> %d Then Fail('via site %s holds ' + IntToStr(n) + ' vias, expected %d');" % (cnt, E3_xy((x, y)), cnt))
    for x, y in gone:
        a("    n := ViaCount('', %s, %s, eTopLayer, eTopLayer, 0, 0, True);" % (f4(x), f4(y)))
        a("    If n <> 0 Then Fail('removed via site %s still holds ' + IntToStr(n) + ' vias');" % E3_xy((x, y)))
    for net, x, y, s, h, fr, to in ld6lib.KEEP_VIAS:
        a("    If ViaCount('%s', %s, %s, %s, %s, %s, %s, False) <> 1 Then Fail('kept via %s %s %s-%s missing');"
          % (net, f4(x), f4(y), LAY[fr], LAY[to], f4(s), f4(h), net, E3_xy((x, y)), fr, to))
    a('    If NBad > 0 Then')
    a("        ShowMessage('CheckLD6 FAIL: ' + IntToStr(NBad) + ' check(s):' + #13#10 + Bad + #13#10 + Info)")
    a('    Else')
    a("        ShowMessage('CheckLD6 PASS: LD6 + R136 ' + IntToStr(NPadOk) + ' of 4 pads in place, label + dot placed, dot nearest LD6-K, "
      "SolderMaskExpansion_LD6 dominant on LD6, controls unchanged, %d new vias / %d removed sites / %d kept vias as planned.' + #13#10 + Info);"
      % (len(P['vias']), len(gone), len(ld6lib.KEEP_VIAS)))
    a('End;')
    body = F1.VARS + E3.GUARD + E3.HELPERS + E3.PADS + E3.TEXTS + F1.EXTRA + F1.POSTRULE + HIDDEN + BOX + PROBE + '\n' + '\n'.join(L) + '\n'
    return hdr, body


def conn_script():
    src_p = os.path.join(TOOLS, 'FabB3_Fix1Conn.pas')
    assert md5(src_p) == CONN_SRC_MD5, ('FabB3_Fix1Conn.pas changed', md5(src_p))
    src = open(src_p, newline='').read()
    body = src[src.index('}') + 1:]
    assert body.count(LOG_F1) == 1 and body.count('RebuildConnF1') == 2, 'FabB3_Fix1Conn.pas body changed'
    body = body.replace(LOG_F1, LOG).replace('RebuildConnF1', 'RebuildConnLD6')
    hdr = """{ FabB3_LD6Conn.pas -- GENERATED %s by tools/route/rev3/ld6/final/emit_ld6_scripts.py from FabB3_Fix1Conn.pas
  (itself FabB3_RebuildConn.pas); do not edit by hand.  Same body (invalidate every net and re-analyse, remove the
  remaining connection objects, re-analyse, list survivors = real opens); only the procedure name (RebuildConnLD6, so
  Altium's compiled-script cache of RebuildConnF1 is not reused) and the log
  (tools/route/rev3/ld6/final/connections_after_ld6.txt) differ.  Run after FabB3_LD6Silk and Repour All, then
  FabB3_LD6Check, then save.  Expect "... 0 after second" (0 remain); any survivor is a real open: do not save. }
""" % STAMP
    return hdr, body


def E3_xy(p):
    if isinstance(p, dict):
        p = (p['x'], p['y'])
    return '(%s, %s)' % (f4(p[0]), f4(p[1]))


def read_back(PL, SP, ink, P, texts):
    probs = []
    builtin = {'ShowMessage', 'IntToStr', 'FloatToStr', 'FormatFloat', 'CoordToMMs', 'MMsToCoord', 'MkSet', 'Abs', 'Copy',
               'Length', 'UpperCase', 'Chr', 'Layer2String', 'GetWorkspace', 'If', 'And', 'Or', 'Not', 'While'}
    for nm, t in texts.items():
        if t.count('Function TargetPath') != 1 or 'EndsWithTarget(Doc.DM_FullPath)' not in t or \
                'EndsWithTarget(Result.FileName)' not in t or "'Rev_1_2'" not in t or 'Pos(' in t:
            probs.append(nm + ': ENDS-WITH Rev 3 guard missing or a contains-guard')
        code = re.sub(r"'[^']*'", "''", re.sub(r'\{[^}]*\}', '', t))
        decl = set(re.findall(r'^(?:Function|Procedure) (\w+)', code, re.M))
        calls = set(re.findall(r'(?<![.\w])([A-Z]\w*)\s*\(', code))
        und = sorted(calls - decl - builtin)
        if und:
            probs.append(nm + ': undeclared routines ' + ', '.join(und))
        dup = [d for d in re.findall(r'^(?:Function|Procedure) (\w+)', code, re.M)]
        if len(dup) != len(set(dup)):
            probs.append(nm + ': a routine is declared twice')
        if re.search(r'\bNear\b', code):
            probs.append(nm + ': reserved word Near used')
        for bad in ('PCBObjectFactory', 'PCBRuleFactory', 'RemovePCBObject', 'AddPCBObject', 'SendMessageToRobots', '.Net :=',
                    'FileSave', 'eBottomLayer;'):
            if bad in t and nm != 'FabB3_LD6Conn':
                probs.append('%s: unexpected %r' % (nm, bad))
    tp, ts, tc, tn = (texts[k] for k in ('FabB3_LD6Place', 'FabB3_LD6Silk', 'FabB3_LD6Check', 'FabB3_LD6Conn'))
    new, pads, before, dot = PL['new'], PL['pads'], PL['pads_before'], PL['dot']
    # Place: PlaceRN numbers == placement.json
    pr = re.findall(r"PlaceRN\('(\w+)', ([\d.]+), ([\d.]+), ([\d.]+), '(\w)', ([\d.]+), ([\d.]+), '(\w)', ([\d.]+), ([\d.]+)\);", tp)
    want = [(r, '%.1f' % new[r]['rot'], f4(new[r]['x']), f4(new[r]['y']), a, f4(pads[r + '-' + a]['x']), f4(pads[r + '-' + a]['y']),
             b, f4(pads[r + '-' + b]['x']), f4(pads[r + '-' + b]['y'])) for r, a, b in (('LD6', 'K', 'A'), ('R136', '1', '2'))]
    if pr != want:
        probs.append('PlaceRN %r' % pr)
    pre = re.findall(r"PrePad\('(\w+)', '(\w+)', '([^']*)', ([\d.]+), ([\d.]+)\)", tp)
    if sorted(pre) != sorted((k.split('-')[0], k.split('-')[1], p['net'], f4(p['x']), f4(p['y'])) for k, p in before.items()):
        probs.append('PrePad %r' % pre)
    base = {(p['ref'], p['pad']): p for p in json.load(open(os.path.join(R3, 'fix2', 'model_saved_eco.json')))['pads']}
    for ref, n, net, x, y in pre:
        b = base[(ref, n)]
        if b['net'] != net or abs(b['x'] - float(x)) > 1e-4 or abs(b['y'] - float(y)) > 1e-4:
            probs.append('PrePad %s-%s vs model_saved_eco %r' % (ref, n, (b['net'], b['x'], b['y'])))
    bm = {(p['ref'], p['pad']): p for p in json.load(open(os.path.join(HERE, 'base_moved.json')))['pads']}
    for nm, t in (('Place', tp), ('Check', tc)):
        vp = re.findall(r"VPad\('(\w+)', '(\w+)', '([^']*)', ([\d.]+), ([\d.]+)\)", t)
        if len(vp) != 4:
            probs.append(nm + ' VPad count %d' % len(vp))
        for ref, n, net, x, y in vp:
            r = bm[(ref, n)]
            if r['net'] != net or abs(r['x'] - float(x)) > 1e-4 or abs(r['y'] - float(y)) > 1e-4:
                probs.append('%s VPad %s-%s vs base_moved %r' % (nm, ref, n, (r['net'], r['x'], r['y'])))
    if "CompOk('LD6', 'LED0603', False, 180.0, 35.5000, 19.9700" not in tp or "CompOk('R136', 'R0201', False, 0.0, 35.6000, 19.1000" not in tp:
        probs.append('Place: released-origin preconditions missing')
    if "DotWhere(33.7250, 19.9450, 33.7250, 19.9450, W) <> 1" not in tp or "k := DotWhere(29.6500, 20.5500, 33.7250, 19.9450, W);" not in tp:
        probs.append('Place: dot before / after numbers')
    if (round(dot['x'], 4), round(dot['y'], 4)) != (29.65, 20.55):
        probs.append('placement.json dot %r' % dot)
    # Silk
    ls, ds = SP['label'], SP['dot']
    if 'TL.MoveToXY(Brd.XOrigin + MMsToCoord(%s), Brd.YOrigin + MMsToCoord(%s));' % (f4(ls['x']), f4(ls['y'])) not in ts or \
            'A.XCenter := Brd.XOrigin + MMsToCoord(%s);' % f4(ds['x']) not in ts or \
            'A.YCenter := Brd.YOrigin + MMsToCoord(%s);' % f4(ds['y']) not in ts:
        probs.append('Silk: move numbers')
    if "TL := OneTextAt(eTopOverlay, 'LD6', 37.1400, 19.6000, 0, 0.002, Why);" not in ts:
        probs.append('Silk: old label anchor')
    if ts.count('BeginModify') != 2 or ts.count('MoveToXY') != 1:
        probs.append('Silk: edits other than the label and the dot')
    for t, nm in ((ts, 'Silk'), (tc, 'Check')):
        if 'BoxOk(TX, %s, %s, %s, %s)' % tuple(f4(v) for v in ink) not in t:
            probs.append(nm + ': planned ink box')
    # Check is read-only
    for bad in ('BeginModify', 'EndModify', 'PreProcess', 'MoveToXY', '.X :=', '.Y :=', 'XCenter :=', 'Rotation :=', 'SaveToFile',
                'Cache :='):
        if bad in tc:
            probs.append('Check is not read-only: %r' % bad)
    nv = re.findall(r"ViaCount\('([^']+)', ([\d.]+), ([\d.]+), (\w+), (\w+), ([\d.]+), ([\d.]+), False\) <> 1", tc)
    want_v = [(v['net'], f4(v['x']), f4(v['y']), LAY[v['from']], LAY[v['to']], f4(v['size']), f4(v['hole'])) for v in P['vias']] + \
             [(n, f4(x), f4(y), LAY[fr], LAY[to], f4(s), f4(h)) for n, x, y, s, h, fr, to in ld6lib.KEEP_VIAS]
    if nv != want_v:
        probs.append('Check ViaCount %r' % nv)
    if "If DomRule('LD6', 'K') <> 'SolderMaskExpansion_LD6'" not in tc or "PostRule('SolderMaskExpansion_LD6', 'LD6');" not in tc:
        probs.append('Check: LD6 mask rule')
    if "If nm <> 'LD6-K' Then" not in tc or 'NearestPad(%s, %s, nm, gk2)' % (f4(ds['x']), f4(ds['y'])) not in tc:
        probs.append('Check: nearest-pad test')
    # Conn
    cb = tn.split('}', 1)[1]
    if 'Procedure RebuildConnLD6;' not in cb or "GuardBoard('RebuildConnLD6')" not in cb or cb.count(LOG) != 1 \
            or 'RebuildConnF1' in cb or 'connections_after_fix1' in cb:
        probs.append('LD6Conn name / log')
    src = open(os.path.join(TOOLS, 'FabB3_Fix1Conn.pas'), newline='').read()
    if '\n' + cb.replace('RebuildConnLD6', 'RebuildConnF1').replace(LOG, LOG_F1)[1:] != '\n' + src[src.index('}') + 1:]:  # cb = '\n' + body
        probs.append('LD6Conn body is not FabB3_Fix1Conn.pas with the two substitutions')
    return probs


def main():
    for f, m in MD5.items():
        assert md5(os.path.join(HERE, f)) == m, (f, md5(os.path.join(HERE, f)))
    PL = json.load(open(os.path.join(HERE, 'placement.json')))
    SP = json.load(open(os.path.join(HERE, 'spots.json')))
    P = json.load(open(os.path.join(HERE, 'final_plan.json')))
    silk = [ln for ln in open(os.path.join(HERE, 'gates', 'final', 'silk.txt')) if ln.startswith('label {')]
    assert len(silk) == 1
    lr = json.loads(silk[0][6:])
    assert lr['at'] == [SP['label']['x'], SP['label']['y']]
    ink = lr['ink_box']
    texts = {}
    for name, proc, (h, b) in (('FabB3_LD6Place', 'PlaceLD6L', place_script(PL)),
                               ('FabB3_LD6Silk', 'SilkLD6', silk_script(PL, SP, ink)),
                               ('FabB3_LD6Check', 'CheckLD6', check_script(PL, SP, ink, P)),
                               ('FabB3_LD6Conn', 'RebuildConnLD6', conn_script())):
        texts[name] = write(name, h, b, proc)
    probs = read_back(PL, SP, ink, P, texts)
    for n, t in texts.items():
        on_disk = open(os.path.join(TOOLS, n + '.pas'), newline='').read()
        if on_disk != t:
            probs.append(n + ' on disk differs from the generated text')
        if '\r' in on_disk:
            probs.append(n + ' has CR')
    for n, t in texts.items():
        proc = re.findall(r'^Procedure (\w+);$', t, re.M)[-1]
        print('%-20s %4d lines  md5 %s  procedure %-15s  PrjScr md5 %s' % (
            n + '.pas', t.count('\n') + 1, md5(os.path.join(TOOLS, n + '.pas')), proc, md5(os.path.join(TOOLS, n + '.PrjScr'))))
    print('read-back: %s' % ('OK, 0 problems' if not probs else '%d PROBLEMS' % len(probs)))
    for p in probs:
        print('  ', p)
    return 1 if probs else 0


if __name__ == '__main__':
    sys.exit(main())

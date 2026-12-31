"""emit_rev4_scripts.py -- judge stage 2026-12-11 (Fab B Rev 4: JP3 / JP4 moved beside X3 as on no-PMOD; judged plan
C, tools/route/rev4/jtag/DECISION.md): writes the three non-copper Altium DelphiScripts into tools/ (NEW file and
procedure names: Altium caches compiled .pas by file name).
    python -B tools/route/rev4/jtag/final/emit_rev4_scripts.py [--force]
Writes (tools/):
  FabB4_JtagPlace.pas / .PrjScr  procedure PlaceJtag4: JP3, JP4 (Top) and C11, C12, C13, R34, R35 (Bottom) to the
                                 final/placement.json "new" origins (Rev_3 PlaceRN pattern with NAMED pads: rotation, then
                                 origin, accepted only when both anchor pads land within 0.001 mm); JP3 / JP4 pads to a
                                 local (top / mid / bottom) stack with a 1.30 mm Bottom land, with the exact writes of
                                 Zulu_A7_no_pmod/Rev_4/tools/NoPmodJtagFix.pas; X3, R34, JP3, JP4 designators hidden.
                                 Preconditions also prove JP3 / JP4 / R34 / X3 designators SHOWN with comments hidden and
                                 X3 at its Components6 origin / rotation / side (fix round 2026-12-11).
  FabB4_Check.pas / .PrjScr      procedure CheckRev4: READ-ONLY probe of all of it (7 parts, 22 pads + nets, the JP pad
                                 stacks, hidden designators, the title UNCHANGED (exactly one free Top Overlay "ZULU A7
                                 2.2" at (37.70, 3.77), none reading "ZULU A7 2.7"), every added / removed copper key of
                                 final_plan.json, the via site counts of the result model).
  FabB4_Conn.pas / .PrjScr       procedure RebuildConnRev4: Rev_3 tools/FabB3_LD6Conn.pas with Rev_4 guard, name and log.
FIX ROUND 2026-12-11: the owner moved the title change (ZULU A7 on Top, REV 2.7 on Bottom) to a later step after the
J1 move / board shortening, so this step does not touch the title: FabB4_Silk.pas / .PrjScr (procedure SilkRev4) are no
longer emitted (the read-back refuses while either file exists).  StackOk's parameter 'Local' (a Delphi directive,
never used as an identifier in a script that ran) is renamed IsLocal.  CORPUS is the owner's proven set: Rev_4
tools/FabB*.pas except the five JTAG scripts, Rev_3 tools/FabB3_*.pas and FabBCopper_LD6.pas, no-PMOD Rev_4 tools/*.pas.
Pascal blocks are COPIED VERBATIM from the Rev_3 generators whose scripts ran on the Rev_3 board (emit_rev3_scripts.py
GUARD / HELPERS / PADS / TEXTS, emit_fix1.py VARS, ld6 emit_ld6_scripts.py PLACE / BOX / PROBE ViaCount) and proven
byte-equal to them here (GUARD with Rev_3 -> Rev_4 only); TrackKey / ViaKey / LN / UM are emit_delta.py's text, taken
from tools/FabBCopper_Rev4Jtag.pas.  Every member (.Name) and enum constant (eXxx) the scripts use must appear in a
script that already ran (CORPUS); every routine called must be declared.

OCTILINEAR ROUND 2026-12-11: final_plan.json = final/octi_round.py's output (136bf037; 104 added tracks); the gate record
read here is gates/final3 (result_model 024ff3fc, geom_res and silk.txt byte-identical to final2).

PAD STACK NOTE (measured 2026-12-11 from the PcbDoc Pads6 records): JP3 / JP4 pads are today in FULL-STACK mode (byte 62
= 2) with a size-and-shape table (inner L3 / L4 / L2 = 1.524 round, pin 1 1.408 round; L5 = 0).  NoPmodJtagFix's writes
(Mode := ePadMode_LocalStack; BotXSize / BotYSize := 1.30) took no-PMOD's identical pads (Rev_3 board / backup
.jtag-pre-microvia) to mode 1 with Top 1.524 (pin 1 square, 2 / 3 round), Mid 1.408 round (pin 1) / 1.524 round
(2 / 3), Bottom 1.30 (Top shape).  The same writes here give the same records; the Mid land of pin 1 stays 1.408 round
(the gate and indep checks modelled 1.524 on every inner layer, so their clearances are conservative).
"""
import hashlib
import json
import math
import os
import re
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
JT = os.path.dirname(HERE)
TOOLS = os.path.abspath(os.path.join(JT, '..', '..', '..'))
REV4 = os.path.dirname(TOOLS)
ZULU = os.path.dirname(os.path.dirname(REV4))
R3T = os.path.join(os.path.dirname(REV4), 'Rev_1_2', 'tools')
STAMP = '2026-12-11'
MD5 = {'final_plan.json': '136bf03725683c330466db0c77f0d661', 'spots.json': '746c75729507e28da7cc4736dd339d3e',
       'base_moved.json': '273f5f2c0312ccc36f14b3bfea72df2a', 'placement.json': 'fd9b01dc111b01d5abbaa062b7436d76',
       'spec.json': 'ec94a47a60037c1be4a02a55d5b36720', os.path.join('gates', 'final3', 'result_model.json'):
       '024ff3fce62585df47be5ccb7775f362', os.path.join('gates', 'final3', 'geom_res.json'): 'd2695baca18a5e22ce50f6932db08bb6',
       os.path.join('gates', 'final3', 'silk.txt'): '63e41fdd0200ddbbb48fa3fe6dee871b'}
PCB = os.path.join(REV4, 'Imported zulu_a7.PrjPcb', 'zulu_a7_fab_b.PcbDoc')
PCB_MD5 = 'e7c1957dae58028baa9ffde699cb468b'
CUR_MODEL = os.path.join(TOOLS, 'route', 'illustration', 'base.json')
CUR_MODEL_MD5 = 'bb513e6c222d8b51413f0078f785af78'
COPPER_PAS = os.path.join(TOOLS, 'FabBCopper_Rev4Jtag.pas')
CONN_SRC = os.path.join(R3T, 'FabB3_LD6Conn.pas')
CONN_SRC_MD5 = 'a60294e5a1d927b85321472ddac82687'
BS = chr(92)
LOG3 = 'C:' + BS.join(['', 'Users', 'tambe', 'Documents', 'Electronics', 'Zulu_A7', 'Zulu_A7_Fab_B', 'Rev_3', 'tools',
                       'route', 'rev3', 'ld6', 'final', 'connections_after_ld6.txt'])
LOG4 = 'C:' + BS.join(['', 'Users', 'tambe', 'Documents', 'Electronics', 'Zulu_A7', 'Zulu_A7_Fab_B', 'Rev_4', 'tools',
                       'route', 'rev4', 'jtag', 'final', 'connections_after_rev4.txt'])
LAY = {'Top Layer': 'eTopLayer', 'L2-GND': 'eMidLayer3', 'L3-SIG': 'eMidLayer1', 'L4-SIG': 'eMidLayer2',
       'L5-VCC3V3': 'eMidLayer4', 'Bottom Layer': 'eBottomLayer'}
NEW5 = ('FabB4_JtagPlace.pas', 'FabBCopper_Rev4Jtag.pas', 'FabB4_Silk.pas', 'FabB4_Conn.pas', 'FabB4_Check.pas')
NOPMOD_FIX = os.path.join(ZULU, 'Zulu_A7_no_pmod', 'Rev_4', 'tools', 'NoPmodJtagFix.pas')
# the owner's proven set (scripts that already ran): Rev_4 tools/FabB*.pas except the five JTAG scripts, Rev_3
# tools/FabB3_*.pas and FabBCopper_LD6.pas, no-PMOD Rev_4 tools/*.pas
CORPUS = sorted([os.path.join(TOOLS, n) for n in os.listdir(TOOLS) if n.startswith('FabB') and n.endswith('.pas') and n not in NEW5] +
                [os.path.join(R3T, n) for n in os.listdir(R3T) if (n.startswith('FabB3_') and n.endswith('.pas')) or n == 'FabBCopper_LD6.pas'] +
                [os.path.join(os.path.dirname(NOPMOD_FIX), n) for n in os.listdir(os.path.dirname(NOPMOD_FIX)) if n.endswith('.pas')])
MOVERS = [('JP3', '1X03-NOSILK', False, 3, '1', '3'), ('JP4', '1X03-NOSILK', False, 3, '1', '3'),
          ('C11', 'C0402', True, 2, '1', '2'), ('C12', 'C0402', True, 2, '1', '2'), ('C13', 'C0603', True, 2, '1', '2'),
          ('R34', '742C083', True, 8, '1', '5'), ('R35', 'R0402', True, 2, '1', '2')]
HIDE = ['X3', 'R34', 'JP3', 'JP4']                    # written by PlaceJtag4
HIDDEN_ALREADY = ['C11', 'C12', 'C13', 'R35']         # must already be hidden (the gate assumed it)
SHOWN_BEFORE = ['JP3', 'JP4', 'R34']                  # movers whose designators PlaceJtag4 hides: must be SHOWN before
X3 = ('X3', '3M-2908-05WB-MG', 12)                    # not moved; its designator is hidden too (SHOWN before)
JP_TOP, JP_BOT, JP_HOLE = 1.524, 1.30, 1.016
JP_MID = {'1': 1.408, '2': 1.524, '3': 1.524}         # measured Pads6 Mid fields (= no-PMOD after NoPmodJtagFix)
TITLE_OLD, TITLE_NEW = 'ZULU A7 2.2', 'ZULU A7 2.7'   # the title stays TITLE_OLD (owner 2026-12-11); TITLE_NEW must not exist
TITLE_AT = (37.70, 3.77)
f4 = lambda v: '%.4f' % v  # noqa: E731

# ---------------- verbatim Pascal blocks (proven byte-equal to the Rev_3 generators below) ----------------
VARS = """
Var
    Brd    : IPCB_Board;
    Bad    : String;
    NBad   : Integer;
    NPadOk : Integer;
    Info   : String;
"""

GUARD = r"""
Function TargetPath : String;
Var
    S : String;
Begin
    S := Chr(92);
    Result := S + 'Zulu_A7_Fab_B' + S + 'Rev_1_3' + S + 'Imported zulu_a7.PrjPcb' + S + 'zulu_a7_fab_b.PcbDoc';
End;

Function EndsWithTarget(P : String) : Boolean;
Var
    T, U : String;
Begin
    T := UpperCase(TargetPath);
    U := UpperCase(P);
    Result := (Length(U) >= Length(T)) And (Copy(U, Length(U) - Length(T) + 1, Length(T)) = T);
End;

Function GuardBoard(Who : String) : IPCB_Board;
Var
    Doc : IDocument;
Begin
    Result := Nil;
    Doc := GetWorkspace.DM_FocusedDocument;
    If Doc = Nil Then
    Begin
        ShowMessage('Refusing (' + Who + '): no document is focused; nothing changed.');
        Exit;
    End;
    If Not EndsWithTarget(Doc.DM_FullPath) Then
    Begin
        ShowMessage('Refusing (' + Who + '): the focused document is ' + Doc.DM_FullPath + '; its path must end in ' +
            TargetPath + '. Nothing changed.');
        Exit;
    End;
    Result := PCBServer.GetCurrentPCBBoard;
    If Result = Nil Then
    Begin
        ShowMessage('Refusing (' + Who + '): no PCB board is current; nothing changed.');
        Exit;
    End;
    If Not EndsWithTarget(Result.FileName) Then
    Begin
        ShowMessage('Refusing (' + Who + '): the current board is ' + Result.FileName + ', not the Rev 4 board; nothing changed.');
        Result := Nil;
        Exit;
    End;
End;
"""

HELPERS = r"""
Procedure Fail(S : String);
Begin
    NBad := NBad + 1;
    If NBad <= 30 Then Bad := Bad + S + #13#10;
End;

Function RotOff(A, B : Double) : Double;
Var
    d : Double;
Begin
    d := A - B;
    While d < 0 Do d := d + 360;
    While d >= 360 Do d := d - 360;
    If d > 180 Then d := 360 - d;
    Result := d;
End;

Function FmtXY(X, Y : Double) : String;
Begin
    Result := '(' + FormatFloat('0.0000', X) + ', ' + FormatFloat('0.0000', Y) + ')';
End;

Function MX(C : TCoord) : Double;
Begin
    Result := CoordToMMs(C - Brd.XOrigin);
End;

Function MY(C : TCoord) : Double;
Begin
    Result := CoordToMMs(C - Brd.YOrigin);
End;
"""

PADS = r"""
Function FindPad(C : IPCB_Component; PName : String) : IPCB_Pad;
Var
    It : IPCB_GroupIterator;
    P  : IPCB_Pad;
Begin
    Result := Nil;
    It := C.GroupIterator_Create;
    It.AddFilter_ObjectSet(MkSet(ePadObject));
    P := It.FirstPCBObject;
    While P <> Nil Do
    Begin
        If P.Name = PName Then Result := P;
        P := It.NextPCBObject;
    End;
    C.GroupIterator_Destroy(It);
End;

Function PadNameCount(C : IPCB_Component; PName : String) : Integer;
Var
    It : IPCB_GroupIterator;
    P  : IPCB_Pad;
Begin
    Result := 0;
    It := C.GroupIterator_Create;
    It.AddFilter_ObjectSet(MkSet(ePadObject));
    P := It.FirstPCBObject;
    While P <> Nil Do
    Begin
        If P.Name = PName Then Result := Result + 1;
        P := It.NextPCBObject;
    End;
    C.GroupIterator_Destroy(It);
End;

Function PadCount(C : IPCB_Component) : Integer;
Var
    It : IPCB_GroupIterator;
    P  : IPCB_Pad;
Begin
    Result := 0;
    It := C.GroupIterator_Create;
    It.AddFilter_ObjectSet(MkSet(ePadObject));
    P := It.FirstPCBObject;
    While P <> Nil Do
    Begin
        Result := Result + 1;
        P := It.NextPCBObject;
    End;
    C.GroupIterator_Destroy(It);
End;

Function NetOf(P : IPCB_Pad) : String;
Begin
    Result := '';
    If P.Net <> Nil Then Result := P.Net.Name;
End;

{ pad Ref-PName: exactly one pad of that name, on Net, at (X, Y) within Tol }
Function PadOk(Ref, PName, Net : String; X, Y, Tol : Double; Var Why : String) : Boolean;
Var
    C : IPCB_Component;
    P : IPCB_Pad;
Begin
    Result := False;
    Why := '';
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Begin Why := Ref + ' not found'; Exit; End;
    If PadNameCount(C, PName) <> 1 Then Begin Why := Ref + ' has ' + IntToStr(PadNameCount(C, PName)) + ' pads named ' + PName; Exit; End;
    P := FindPad(C, PName);
    If NetOf(P) <> Net Then Begin Why := Ref + '-' + PName + ' net is "' + NetOf(P) + '", expected "' + Net + '"'; Exit; End;
    If (Abs(MX(P.X) - X) > Tol) Or (Abs(MY(P.Y) - Y) > Tol) Then
    Begin
        Why := Ref + '-' + PName + ' is at ' + FmtXY(MX(P.X), MY(P.Y)) + ', expected ' + FmtXY(X, Y);
        Exit;
    End;
    Result := True;
End;

Procedure PrePad(Ref, PName, Net : String; X, Y : Double);
Var
    Why : String;
Begin
    If Not PadOk(Ref, PName, Net, X, Y, 0.002, Why) Then Fail('before: ' + Why);
End;

Procedure VPad(Ref, PName, Net : String; X, Y : Double);
Var
    Why : String;
Begin
    If PadOk(Ref, PName, Net, X, Y, 0.001, Why) Then NPadOk := NPadOk + 1 Else Fail('after: ' + Why);
End;

{ component Ref: footprint, side, origin, rotation (Tol mm / 0.01 deg) }
Function CompOk(Ref, Pat : String; Bot : Boolean; Rot, X, Y, Tol : Double; Var Why : String) : Boolean;
Var
    C : IPCB_Component;
Begin
    Result := False;
    Why := '';
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Begin Why := Ref + ' is not on the board'; Exit; End;
    If C.Pattern <> Pat Then Begin Why := Ref + ' footprint is ' + C.Pattern + ', expected ' + Pat; Exit; End;
    If Bot And (C.Layer <> eBottomLayer) Then Begin Why := Ref + ' is not on the Bottom side'; Exit; End;
    If (Not Bot) And (C.Layer <> eTopLayer) Then Begin Why := Ref + ' is not on the Top side'; Exit; End;
    If (Abs(MX(C.X) - X) > Tol) Or (Abs(MY(C.Y) - Y) > Tol) Then
    Begin
        Why := Ref + ' origin is ' + FmtXY(MX(C.X), MY(C.Y)) + ', expected ' + FmtXY(X, Y);
        Exit;
    End;
    If RotOff(C.Rotation, Rot) > 0.01 Then
    Begin
        Why := Ref + ' rotation is ' + FormatFloat('0.###', C.Rotation) + ', expected ' + FormatFloat('0.###', Rot);
        Exit;
    End;
    Result := True;
End;
"""

TEXTS = r"""
{ free (not in a component) texts on Lay whose text is Txt: NAll anywhere, NAt at anchor (X, Y) and rotation Rot }
Function FreeText(Lay : TLayer; Txt : String; X, Y, Rot, Tol : Double; Var NAt, NAll : Integer) : IPCB_Text;
Var
    It : IPCB_BoardIterator;
    O  : IPCB_Text;
Begin
    Result := Nil;
    NAt := 0;
    NAll := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTextObject));
    It.AddFilter_LayerSet(MkSet(Lay));
    It.AddFilter_Method(eProcessAll);
    O := It.FirstPCBObject;
    While O <> Nil Do
    Begin
        If (Not O.InComponent) And (O.Text = Txt) Then
        Begin
            NAll := NAll + 1;
            If (Abs(MX(O.XLocation) - X) <= Tol) And (Abs(MY(O.YLocation) - Y) <= Tol) And (RotOff(O.Rotation, Rot) < 0.01) Then
            Begin
                Result := O;
                NAt := NAt + 1;
            End;
        End;
        O := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

{ exactly one free Txt on Lay, and it sits at (X, Y) / Rot }
Function OneTextAt(Lay : TLayer; Txt : String; X, Y, Rot, Tol : Double; Var Why : String) : IPCB_Text;
Var
    na, nall : Integer;
Begin
    Why := '';
    Result := FreeText(Lay, Txt, X, Y, Rot, Tol, na, nall);
    If (na <> 1) Or (nall <> 1) Then
    Begin
        Why := 'free text "' + Txt + '": ' + IntToStr(nall) + ' on the layer, ' + IntToStr(na) + ' at ' + FmtXY(X, Y) +
               ' rot ' + FormatFloat('0.#', Rot) + ' (each must be 1)';
        Result := Nil;
    End;
End;

Function BoxStr(T : IPCB_Text) : String;
Var
    R : TCoordRect;
Begin
    R := T.BoundingRectangle;
    Result := 'x ' + FormatFloat('0.000', MX(R.Left)) + '..' + FormatFloat('0.000', MX(R.Right)) + ' y ' +
              FormatFloat('0.000', MY(R.Bottom)) + '..' + FormatFloat('0.000', MY(R.Top));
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

VIACOUNT = r"""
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
"""

# ---------------- new Pascal blocks (proven members only; see CORPUS) ----------------
SHOW = r"""
{ part Ref: designator visibility as wanted (WantName), comment hidden, NP pads }
Procedure ShowOk(Ref, Stage : String; WantName : Boolean; NP : Integer);
Var
    C : IPCB_Component;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Begin Fail(Stage + ': ' + Ref + ' is not on the board'); Exit; End;
    If C.NameOn And (Not WantName) Then Fail(Stage + ': ' + Ref + ' designator is shown (expected hidden)');
    If (Not C.NameOn) And WantName Then Fail(Stage + ': ' + Ref + ' designator is hidden (expected shown)');
    If C.CommentOn Then Fail(Stage + ': ' + Ref + ' comment is shown (the silk plan assumes it hidden)');
    If PadCount(C) <> NP Then Fail(Stage + ': ' + Ref + ' has ' + IntToStr(PadCount(C)) + ' pads, expected ' + IntToStr(NP));
End;
"""

HIDEBLK = r"""
{ NoPmodJtagFix.pas writes: designator off }
Procedure HideName(Ref : String);
Var
    C : IPCB_Component;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    C.BeginModify;
    C.NameOn := False;
    C.EndModify;
End;
"""

SETSTACK = r"""
{ NoPmodJtagFix.pas loop, the same writes: every pad of Ref to a local (top / mid / bottom) stack, Bottom land 1.30 mm }
Procedure SetJpStack(Ref : String);
Var
    Cm : IPCB_Component;
    It : IPCB_GroupIterator;
    P  : IPCB_Pad;
Begin
    Cm := Brd.GetPcbComponentByRefDes(Ref);
    It := Cm.GroupIterator_Create;
    It.AddFilter_ObjectSet(MkSet(ePadObject));
    P := It.FirstPCBObject;
    While P <> Nil Do
    Begin
        P.BeginModify;
        P.Mode := ePadMode_LocalStack;
        P.BotXSize := MMsToCoord(1.30);
        P.BotYSize := MMsToCoord(1.30);
        P.EndModify;
        P := It.NextPCBObject;
    End;
    Cm.GroupIterator_Destroy(It);
End;
"""

STACK = r"""
Function StackStr(P : IPCB_Pad) : String;
Begin
    Result := 'mode ' + IntToStr(P.Mode) + ' top ' + FormatFloat('0.000', CoordToMMs(P.TopXSize)) + 'x' +
              FormatFloat('0.000', CoordToMMs(P.TopYSize)) + '/' + IntToStr(P.TopShape) + ' mid ' +
              FormatFloat('0.000', CoordToMMs(P.MidXSize)) + 'x' + FormatFloat('0.000', CoordToMMs(P.MidYSize)) + '/' +
              IntToStr(P.MidShape) + ' bot ' + FormatFloat('0.000', CoordToMMs(P.BotXSize)) + 'x' +
              FormatFloat('0.000', CoordToMMs(P.BotYSize)) + '/' + IntToStr(P.BotShape) + ' hole ' +
              FormatFloat('0.000', CoordToMMs(P.HoleSize));
End;

{ pad Ref-PName lands (mm): Top TX square (Sq) or round, Bottom BX, hole 1.016; IsLocal: stack mode local, Mid MXs round,
  Bottom shape = Top shape }
Procedure StackOk(Ref, PName, Stage : String; TX, MXs, BX : Double; Sq, IsLocal : Boolean);
Var
    C : IPCB_Component;
    P : IPCB_Pad;
    s : String;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Begin Fail(Stage + ': ' + Ref + ' is not on the board'); Exit; End;
    P := FindPad(C, PName);
    If P = Nil Then Begin Fail(Stage + ': ' + Ref + '-' + PName + ' not found'); Exit; End;
    s := Ref + '-' + PName + ' ' + StackStr(P);
    If (Abs(CoordToMMs(P.TopXSize) - TX) > 0.002) Or (Abs(CoordToMMs(P.TopYSize) - TX) > 0.002) Then
        Fail(Stage + ': ' + s + ' (Top land expected ' + FormatFloat('0.000', TX) + ')');
    If (Abs(CoordToMMs(P.BotXSize) - BX) > 0.002) Or (Abs(CoordToMMs(P.BotYSize) - BX) > 0.002) Then
        Fail(Stage + ': ' + s + ' (Bottom land expected ' + FormatFloat('0.000', BX) + ')');
    If Abs(CoordToMMs(P.HoleSize) - 1.016) > 0.002 Then Fail(Stage + ': ' + s + ' (hole expected 1.016)');
    If Sq And (P.TopShape = eRounded) Then Fail(Stage + ': ' + s + ' (pin 1 must stay square)');
    If (Not Sq) And (P.TopShape <> eRounded) Then Fail(Stage + ': ' + s + ' (expected round)');
    If IsLocal Then
    Begin
        If P.Mode <> ePadMode_LocalStack Then Fail(Stage + ': ' + s + ' (stack mode is not local)');
        If (Abs(CoordToMMs(P.MidXSize) - MXs) > 0.002) Or (Abs(CoordToMMs(P.MidYSize) - MXs) > 0.002) Then
            Fail(Stage + ': ' + s + ' (Mid land expected ' + FormatFloat('0.000', MXs) + ')');
        If P.MidShape <> eRounded Then Fail(Stage + ': ' + s + ' (Mid land expected round)');
        If P.BotShape <> P.TopShape Then Fail(Stage + ': ' + s + ' (Bottom shape differs from Top)');
    End;
    If Stage = 'check' Then Info := Info + s + #13#10;
End;
"""

COUNTOF = r"""
Function CountOf(L : TStringList; S : String) : Integer;
Var
    i : Integer;
Begin
    Result := 0;
    For i := 0 To L.Count - 1 Do
        If L.Strings[i] = S Then Result := Result + 1;
End;
"""


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def xy(p):
    if isinstance(p, dict):
        p = (p['x'], p['y'])
    return '(%s, %s)' % (f4(p[0]), f4(p[1]))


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


def block_of(path, name):
    """the text of a module-level string constant NAME = r\"\"\"...\"\"\" (or \"\"\"...\"\"\") in a generator source"""
    src = open(path, newline='').read()
    m = re.search(r'^%s = r?"""(.*?)"""' % name, src, re.S | re.M)
    assert m, (path, name)
    return m.group(1)


def prove_blocks():
    """the verbatim blocks equal the Rev_3 generators' (GUARD with Rev_3 -> Rev_4 / Rev 3 -> Rev 4 only)"""
    r3 = os.path.join(R3T, 'route', 'rev3')
    e3 = os.path.join(r3, 'final', 'emit_rev3_scripts.py')
    f1 = os.path.join(r3, 'fix1', 'emit_fix1.py')
    l6 = os.path.join(r3, 'ld6', 'final', 'emit_ld6_scripts.py')
    out = []
    g3 = block_of(e3, 'GUARD')
    assert g3.count("'Rev_1_2'") == 1 and g3.count('Rev 3 board') == 1
    out.append(('GUARD', GUARD == g3.replace("'Rev_1_2'", "'Rev_1_3'").replace('Rev 3 board', 'Rev 4 board')))
    for nm, blk in (('HELPERS', HELPERS), ('PADS', PADS), ('TEXTS', TEXTS)):
        out.append((nm, blk == block_of(e3, nm)))
    out.append(('VARS', VARS == block_of(f1, 'VARS')))
    out.append(('PLACE', PLACE == block_of(l6, 'PLACE')))
    probe = block_of(l6, 'PROBE')
    out.append(('ViaCount', probe.startswith(VIACOUNT.rstrip('\n')) and VIACOUNT in probe + '\n'))
    bad = [n for n, ok in out if not ok]
    assert not bad, ('blocks differ from Rev_3', bad)
    return [n for n, _ in out]


def keyfuncs():
    """LN / UM / TrackKey / ViaKey: emit_delta.py's text, from the generated tools/FabBCopper_Rev4Jtag.pas"""
    s = open(COPPER_PAS, newline='').read()
    out = []
    for nm in ('LN', 'UM', 'TrackKey', 'ViaKey'):
        m = re.search(r'^Function %s\(.*?^End;\n' % nm, s, re.S | re.M)
        assert m, nm
        out.append(m.group(0))
    return '\n' + '\n'.join(out)


def place_script(PL, X3P):
    cur, new, pads, before = PL['current'], PL['new'], PL['pads'], PL['pads_before']
    hdr = """{ FabB4_JtagPlace.pas -- GENERATED %s by tools/route/rev4/jtag/final/emit_rev4_scripts.py; do not edit by hand.
  Fab B Rev 4: JP3 / JP4 JTAG headers beside X3 as on no-PMOD (owner request; judged plan C, tools/route/rev4/jtag/
  DECISION.md).  RUN FIRST.  Moves (origins mm, Components6-calibrated in final/placement.json):
%s
  Rev_3 PlaceRN pattern with NAMED anchor pads (set rotation, then origin; accepted only when both anchors land within
  0.001 mm, trying +90 steps).  Then JP3 / JP4 pads get the NoPmodJtagFix.pas local stack (Mode := ePadMode_LocalStack,
  Bottom land 1.30 mm; Top 1.524, Mid stays 1.408 round on pin 1 / 1.524 round on pins 2-3 as stored), and the X3, R34,
  JP3, JP4 designators are hidden (C11 C12 C13 R35 already are).  A placement moves component primitives only; the free
  copper stays, so final/base_moved.json is what FabBCopper_Rev4Jtag expects next.
  Preconditions (nothing changes unless ALL hold): the seven parts' footprint, side, origin (0.002 mm) and rotation,
  comments hidden, C11 C12 C13 R35 designators hidden, JP3 JP4 R34 designators SHOWN (the ones this script hides), pad
  counts, all 22 pads' names, nets and places (0.002 mm), the six JP pads Top 1.524 / Bottom 1.524 / hole 1.016, X3
  (3M-2908-05WB-MG, 12 pads) at its Components6 origin %s rot %g on %s with its designator SHOWN and comment hidden.
  After: origins + rotations, 22 pads within 0.001 mm with their nets, the six JP stacks, 8 designators hidden; any miss
  is DO NOT SAVE.  The title is not touched (owner 2026-12-11).  Procedure PlaceJtag4. }
""" % (STAMP, '\n'.join('    %-4s %s rot %g %s -> %s rot %g %s' % (r, xy(cur[r]), cur[r]['rot'], cur[r]['layer'], xy(new[r]),
                                                                  new[r]['rot'], new[r]['layer']) for r, *_ in MOVERS),
       xy(X3P), X3P['rot'], X3P['layer'])
    L = []
    a = L.append
    a('Procedure PlaceJtag4;')
    a('Var')
    a('    Why : String;')
    a('Begin')
    a("    Brd := GuardBoard('PlaceJtag4');")
    a('    If Brd = Nil Then Exit;')
    a("    Bad := '';")
    a('    NBad := 0;')
    a('    NPadOk := 0;')
    a("    Info := '';")
    n = new['JP3']
    a("    If CompOk('JP3', '1X03-NOSILK', False, %s, %s, %s, 0.002, Why) Then" % ('%.1f' % n['rot'], f4(n['x']), f4(n['y'])))
    a('    Begin')
    a("        ShowMessage('PlaceJtag4: JP3 is already at %s rot %g; nothing changed (was this script run before?).');" % (xy(n), n['rot']))
    a('        Exit;')
    a('    End;')
    for ref, pat, bot, np_, _, _ in MOVERS:
        c = cur[ref]
        a("    If Not CompOk('%s', '%s', %s, %s, %s, %s, 0.002, Why) Then Fail('before: ' + Why);"
          % (ref, pat, 'True' if bot else 'False', '%.1f' % c['rot'], f4(c['x']), f4(c['y'])))
        if ref in HIDDEN_ALREADY:
            a("    ShowOk('%s', 'before', False, %d);" % (ref, np_))
        if ref in SHOWN_BEFORE:
            a("    ShowOk('%s', 'before', True, %d);" % (ref, np_))
        for key in sorted((k for k in before if k.split('-')[0] == ref), key=lambda k: int(k.split('-')[1])):
            p = before[key]
            a("    PrePad('%s', '%s', '%s', %s, %s);" % (ref, key.split('-')[1], p['net'], f4(p['x']), f4(p['y'])))
    for ref in ('JP3', 'JP4'):
        for pn in ('1', '2', '3'):
            a("    StackOk('%s', '%s', 'before', %s, 0, %s, %s, False);" % (ref, pn, f4(JP_TOP), f4(JP_TOP), 'True' if pn == '1' else 'False'))
    a("    If Not CompOk('%s', '%s', %s, %s, %s, %s, 0.002, Why) Then Fail('before: ' + Why);"
      % (X3[0], X3[1], 'True' if X3P['layer'] == 'BOTTOM' else 'False', '%.1f' % X3P['rot'], f4(X3P['x']), f4(X3P['y'])))
    a("    ShowOk('%s', 'before', True, %d);" % (X3[0], X3[2]))
    a('    If NBad > 0 Then')
    a('    Begin')
    a("        ShowMessage('Refusing (PlaceJtag4): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad);")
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
    a("        SetJpStack('JP3');")
    a("        SetJpStack('JP4');")
    for ref in HIDE:
        a("        HideName('%s');" % ref)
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
    a("    ShowOk('X3', 'after', False, %d);" % X3[2])
    for key in sorted(pads, key=lambda k: (k.split('-')[0], int(k.split('-')[1]))):
        p = pads[key]
        a("    VPad('%s', '%s', '%s', %s, %s);" % (key.split('-')[0], key.split('-')[1], p['net'], f4(p['x']), f4(p['y'])))
    for ref in ('JP3', 'JP4'):
        for pn in ('1', '2', '3'):
            a("    StackOk('%s', '%s', 'after', %s, %s, %s, %s, True);" % (ref, pn, f4(JP_TOP), f4(JP_MID[pn]), f4(JP_BOT),
                                                                         'True' if pn == '1' else 'False'))
    a('    If NBad > 0 Then')
    a("        ShowMessage('DO NOT SAVE (PlaceJtag4): ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad)")
    a('    Else')
    a("        ShowMessage('PlaceJtag4 OK: 7 parts placed; ' + IntToStr(NPadOk) + ' of %d pads within 0.001 mm; JP3 / JP4 local stack "
      "(Bottom 1.30); X3 R34 JP3 JP4 designators hidden; ' + Info + #13#10 + 'Next: FabBCopper_Rev4Jtag > CopperRev4Jtag.');" % len(pads))
    a('End;')
    body = VARS + GUARD + HELPERS + PADS + TEXTS + SHOW + HIDEBLK + STACK + SETSTACK + PLACE + '\n' + '\n'.join(L) + '\n'
    return hdr, body


def chunks(seq, n):
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


def table(proc, lst, items, n=60):
    out = []
    parts = list(chunks(items, n))
    for i, part in enumerate(parts):
        out += ['Procedure %s%d;' % (proc, i + 1), 'Begin'] + ["    %s.Add('%s');" % (lst, k.replace("'", "''")) for k in part] + ['End;', '']
    out += ['Procedure %sAll;' % proc, 'Begin'] + ['    %s%d;' % (proc, i + 1) for i in range(len(parts))] + ['End;', '']
    return out


def check_script(PL, TT, X3P, P, R, ed):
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
    hdr = """{ FabB4_Check.pas -- GENERATED %s by tools/route/rev4/jtag/final/emit_rev4_scripts.py; do not edit by hand.
  READ-ONLY probe of the Fab B Rev 4 JTAG move (changes nothing): the seven parts placed (footprint, side, origin,
  rotation), designators and comments hidden (and X3's; X3 still at %s rot %g), all 22 pads within 0.001 mm with their
  nets, JP3 / JP4 local stacks (Top 1.524, Mid 1.408 pin 1 / 1.524 pins 2-3 round, Bottom 1.30, hole 1.016), the
  title UNTOUCHED (owner 2026-12-11: the title change comes later): exactly one free Top Overlay "%s" at %s (%g / %g mm)
  and no free "%s"; copper: each of the %d added tracks and %d added vias of final_plan.json exactly once (emit_delta
  TrackKey / ViaKey), none of the %d removed tracks / %d removed vias left, and the %d via sites they touch hold the
  result model's via counts.  Run after FabB4_Conn (before saving) and again after save / close / mark_microvias /
  reopen.  Procedure CheckRev4. }
""" % (STAMP, xy(X3P), X3P['rot'], TITLE_OLD, xy((TT['x'], TT['y'])), TT['h'], TT['stroke'], TITLE_NEW, len(at), len(av),
       len(rt), len(rv), len(sites))
    L = ['']
    L += table('LoadAT', 'AT', at) + table('LoadAV', 'AV', av) + table('LoadRT', 'RT', rt) + table('LoadRV', 'RV', rv)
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
    a('Procedure CheckRev4;')
    a('Var')
    a('    Why : String;')
    a('    TX  : IPCB_Text;')
    a('    na, nall, n : Integer;')
    a('Begin')
    a("    Brd := GuardBoard('CheckRev4');")
    a('    If Brd = Nil Then Exit;')
    a("    Bad := '';")
    a('    NBad := 0;')
    a('    NPadOk := 0;')
    a("    Info := '';")
    for ref, pat, bot, np_, _, _ in MOVERS:
        n = new[ref]
        a("    If Not CompOk('%s', '%s', %s, %s, %s, %s, 0.002, Why) Then Fail(Why);"
          % (ref, pat, 'True' if bot else 'False', '%.1f' % n['rot'], f4(n['x']), f4(n['y'])))
        a("    ShowOk('%s', 'check', False, %d);" % (ref, np_))
    a("    If Not CompOk('%s', '%s', %s, %s, %s, %s, 0.002, Why) Then Fail(Why);"
      % (X3[0], X3[1], 'True' if X3P['layer'] == 'BOTTOM' else 'False', '%.1f' % X3P['rot'], f4(X3P['x']), f4(X3P['y'])))
    a("    ShowOk('X3', 'check', False, %d);" % X3[2])
    for key in sorted(pads, key=lambda k: (k.split('-')[0], int(k.split('-')[1]))):
        p = pads[key]
        a("    VPad('%s', '%s', '%s', %s, %s);" % (key.split('-')[0], key.split('-')[1], p['net'], f4(p['x']), f4(p['y'])))
    for ref in ('JP3', 'JP4'):
        for pn in ('1', '2', '3'):
            a("    StackOk('%s', '%s', 'check', %s, %s, %s, %s, True);" % (ref, pn, f4(JP_TOP), f4(JP_MID[pn]), f4(JP_BOT),
                                                                         'True' if pn == '1' else 'False'))
    a('    { the title is out of scope (owner 2026-12-11): it must still read %s, once, at its anchor }' % TITLE_OLD)
    a("    TX := OneTextAt(eTopOverlay, '%s', %s, %s, 0, 0.002, Why);" % (TITLE_OLD, f4(TT['x']), f4(TT['y'])))
    a("    If TX = Nil Then Fail('title: ' + Why)")
    a('    Else')
    a('    Begin')
    a("        If (Abs(CoordToMMs(TX.Size) - %s) > 0.005) Or (Abs(CoordToMMs(TX.Width) - %s) > 0.005) Then Fail('title is not %g / %g mm');"
      % (f4(TT['h']), f4(TT['stroke']), TT['h'], TT['stroke']))
    a("        Info := Info + 'title %s box ' + BoxStr(TX) + #13#10;" % TITLE_OLD)
    a('    End;')
    a("    TX := FreeText(eTopOverlay, '%s', %s, %s, 0, 0.002, na, nall);" % (TITLE_NEW, f4(TT['x']), f4(TT['y'])))
    a("    If nall <> 0 Then Fail(IntToStr(nall) + ' free %s text(s) on Top Overlay (the title must not change in this step)');" % TITLE_NEW)
    a('    AT := TStringList.Create; AV := TStringList.Create; RT := TStringList.Create; RV := TStringList.Create;')
    a('    AT.Sorted := True; AV.Sorted := True; RT.Sorted := True; RV.Sorted := True;')
    a('    LoadATAll; LoadAVAll; LoadRTAll; LoadRVAll;')
    a('    CopperOk;')
    for (x, y), cnt in sorted(sites.items()):
        a("    n := ViaCount('', %s, %s, eTopLayer, eTopLayer, 0, 0, True);" % (f4(x), f4(y)))
        a("    If n <> %d Then Fail('via site %s holds ' + IntToStr(n) + ' vias, expected %d');" % (cnt, xy((x, y)), cnt))
    a('    AT.Free; AV.Free; RT.Free; RV.Free;')
    a('    If NBad > 0 Then')
    a("        ShowMessage('CheckRev4 FAIL: ' + IntToStr(NBad) + ' check(s):' + #13#10 + Bad + #13#10 + Info)")
    a('    Else')
    a("        ShowMessage('CheckRev4 PASS: 7 parts placed, ' + IntToStr(NPadOk) + ' of %d pads in place with their nets, JP3 / JP4 "
      "stacks local (Bottom 1.30), 8 designators hidden, title %s unchanged, %d added tracks + %d added vias present once, %d + %d "
      "removed absent, %d via sites as planned.' + #13#10 + Info);" % (len(pads), TITLE_OLD, len(at), len(av), len(rt), len(rv), len(sites)))
    a('End;')
    body = VARS.rstrip('\n') + '\n    AT, AV, RT, RV : TStringList;\n' + GUARD + HELPERS + PADS + TEXTS + SHOW + STACK + VIACOUNT + \
        COUNTOF + keyfuncs() + '\n'.join(L) + '\n'
    return hdr, body, dict(at=at, av=av, rt=rt, rv=rv, sites=sites)


def conn_script():
    assert md5(CONN_SRC) == CONN_SRC_MD5, ('FabB3_LD6Conn.pas changed', md5(CONN_SRC))
    src = open(CONN_SRC, newline='').read()
    body = src[src.index('}') + 1:]
    assert body.count(LOG3) == 1 and body.count('RebuildConnLD6') == 2 and body.count("'Rev_1_2'") == 1 and \
        body.count('Rev 3 board') == 1, 'FabB3_LD6Conn.pas body changed'
    body = body.replace(LOG3, LOG4).replace('RebuildConnLD6', 'RebuildConnRev4').replace("'Rev_1_2'", "'Rev_1_3'") \
        .replace('Rev 3 board', 'Rev 4 board')
    hdr = """{ FabB4_Conn.pas -- GENERATED %s by tools/route/rev4/jtag/final/emit_rev4_scripts.py from Rev_3 tools/FabB3_LD6Conn.pas
  (itself FabB3_Fix1Conn.pas / FabB3_RebuildConn.pas); do not edit by hand.  Same body (invalidate every net and
  re-analyse, remove the remaining connection objects, re-analyse, list survivors = real opens); only the board guard
  (Rev_4), the procedure name (RebuildConnRev4, so Altium's compiled-script cache is not reused) and the log
  (tools/route/rev4/jtag/final/connections_after_rev4.txt) differ.  Run after FabBCopper_Rev4Jtag and Repour All,
  then FabB4_Check, then save.  Expect "... 0 after second" (0 remain); any survivor is a real open: do not save. }
""" % STAMP
    return hdr, body


def corpus_tokens():
    txt = ''
    for p in CORPUS:
        assert os.path.exists(p), p
        txt += open(p, newline='').read() + '\n'
    code = re.sub(r"'[^']*'", "''", re.sub(r'\{[^}]*\}', '', txt))
    members = set(re.findall(r'\.([A-Za-z_]\w*)', code))
    enums = set(re.findall(r'\b(e[A-Z]\w*|ePadMode_\w+)\b', code))
    words = set(re.findall(r'\b([A-Za-z_]\w*)\b', code))
    return members, enums, words


def read_back(texts, PL, TT, X3P, P, R, keys):
    probs = []
    members, enums, words = corpus_tokens()
    builtin = {'ShowMessage', 'IntToStr', 'FloatToStr', 'FormatFloat', 'CoordToMMs', 'MMsToCoord', 'MkSet', 'Abs', 'Copy',
               'Length', 'UpperCase', 'Chr', 'Layer2String', 'GetWorkspace', 'If', 'And', 'Or', 'Not', 'While', 'Round'}
    used = {}
    for nm, t in texts.items():
        if t.count('Function TargetPath') != 1 or 'EndsWithTarget(Doc.DM_FullPath)' not in t or \
                'EndsWithTarget(Result.FileName)' not in t or "'Rev_1_3'" not in t or 'Pos(' in t or 'Rev_1_2' in t.split('}', 1)[1] \
                or 'Rev_2' in t:
            probs.append(nm + ': ENDS-WITH Rev 4 guard missing, a contains-guard, or Rev_2 / Rev_3 text in the body')
        code = re.sub(r"'[^']*'", "''", re.sub(r'\{[^}]*\}', '', t))
        decl = re.findall(r'^(?:Function|Procedure) (\w+)', code, re.M)
        calls = set(re.findall(r'(?<![.\w])([A-Z]\w*)\s*\(', code))
        und = sorted(calls - set(decl) - builtin)
        if und:
            probs.append(nm + ': undeclared routines ' + ', '.join(und))
        if len(decl) != len(set(decl)):
            probs.append(nm + ': a routine is declared twice')
        if re.search(r'\bNear\b', code):
            probs.append(nm + ': reserved word Near used')
        bi_unproven = sorted(b for b in (calls & builtin) if b not in words)
        if bi_unproven:
            probs.append(nm + ': built-ins never used in a script that ran: %s' % bi_unproven)
        mu = set(re.findall(r'\.([A-Za-z_]\w*)', code))
        eu = set(re.findall(r'\b(e[A-Z]\w*|ePadMode_\w+)\b', code))
        um, ue = sorted(mu - members), sorted(eu - enums)
        if um or ue:
            probs.append(nm + ': members %s / enums %s never used in a script that ran' % (um, ue))
        used[nm] = (len(mu), len(eu))
        allowed_bad = {'FabB4_Conn': ('RemovePCBObject',)}
        for bad in ('PCBObjectFactory', 'PCBRuleFactory', 'RemovePCBObject', 'AddPCBObject', 'SendMessageToRobots', '.Net :=',
                    'FileSave', 'SaveToFile', 'MoveToXY', 'MoveByXY', 'XLocation :=', 'ChangeNameAutoposition'):
            if bad in code and bad not in allowed_bad.get(nm, ()) and not (nm == 'FabB4_Conn' and bad == 'SaveToFile'):
                probs.append('%s: unexpected %r' % (nm, bad))
        if re.search(r'\bLocal\b', code):
            probs.append(nm + ": the Delphi directive 'Local' is used as an identifier")
    if sorted(texts) != ['FabB4_Check', 'FabB4_Conn', 'FabB4_JtagPlace']:
        probs.append('scripts emitted: %s' % sorted(texts))
    for ext in ('.pas', '.PrjScr'):
        if os.path.exists(os.path.join(TOOLS, 'FabB4_Silk' + ext)):
            probs.append('tools/FabB4_Silk%s still exists (the title is out of scope; delete it)' % ext)
    tp, tc, tn = (texts[k] for k in ('FabB4_JtagPlace', 'FabB4_Check', 'FabB4_Conn'))
    new, pads, before = PL['new'], PL['pads'], PL['pads_before']
    # Place: PlaceRN numbers == placement.json, anchors are the named pads
    pr = re.findall(r"PlaceRN\('(\w+)', ([\d.]+), ([\d.]+), ([\d.]+), '(\w+)', ([\d.]+), ([\d.]+), '(\w+)', ([\d.]+), ([\d.]+)\);", tp)
    want = [(r, '%.1f' % new[r]['rot'], f4(new[r]['x']), f4(new[r]['y']), a, f4(pads[r + '-' + a]['x']), f4(pads[r + '-' + a]['y']),
             b, f4(pads[r + '-' + b]['x']), f4(pads[r + '-' + b]['y'])) for r, _, _, _, a, b in MOVERS]
    if pr != want:
        probs.append('PlaceRN %r' % pr)
    pre = re.findall(r"PrePad\('(\w+)', '(\w+)', '([^']*)', ([\d.]+), ([\d.]+)\)", tp)
    if sorted(pre) != sorted((k.split('-')[0], k.split('-')[1], p['net'], f4(p['x']), f4(p['y'])) for k, p in before.items()) or len(pre) != 22:
        probs.append('PrePad %r' % pre)
    cur_m = {(p['ref'], p['pad']): p for p in json.load(open(CUR_MODEL))['pads']}
    for ref, n, net, x, y in pre:
        b = cur_m[(ref, n)]
        if b['net'] != net or abs(b['x'] - float(x)) > 1e-4 or abs(b['y'] - float(y)) > 1e-4:
            probs.append('PrePad %s-%s vs the CURRENT model %r' % (ref, n, (b['net'], b['x'], b['y'])))
    bm = {(p['ref'], p['pad']): p for p in json.load(open(os.path.join(HERE, 'base_moved.json')))['pads']}
    for nm, t in (('Place', tp), ('Check', tc)):
        vp = re.findall(r"VPad\('(\w+)', '(\w+)', '([^']*)', ([\d.]+), ([\d.]+)\)", t)
        if len(vp) != 22:
            probs.append(nm + ' VPad count %d' % len(vp))
        for ref, n, net, x, y in vp:
            r = bm[(ref, n)]
            if r['net'] != net or abs(r['x'] - float(x)) > 1e-4 or abs(r['y'] - float(y)) > 1e-4:
                probs.append('%s VPad %s-%s vs base_moved %r' % (nm, ref, n, (r['net'], r['x'], r['y'])))
        st = re.findall(r"StackOk\('(JP\d)', '(\d)', '(\w+)', ([\d.]+), ([\d.]+), ([\d.]+), (True|False), True\);", t)
        if sorted(st) != sorted((r, pn, 'after' if nm == 'Place' else 'check', f4(JP_TOP), f4(JP_MID[pn]), f4(JP_BOT),
                                 'True' if pn == '1' else 'False') for r in ('JP3', 'JP4') for pn in '123'):
            probs.append(nm + ' StackOk %r' % st)
        hid = re.findall(r"ShowOk\('(\w+)', '(?:after|check)', False, (\d+)\);", t)
        if sorted(r for r, _ in hid) != sorted([m[0] for m in MOVERS] + ['X3']):
            probs.append(nm + ' hidden designators %r' % hid)
    for ref, pat, bot, np_, _, _ in MOVERS:
        c = PL['current'][ref]
        if "CompOk('%s', '%s', %s, %s, %s, %s, 0.002, Why) Then Fail('before: ' + Why);" % (
                ref, pat, 'True' if bot else 'False', '%.1f' % c['rot'], f4(c['x']), f4(c['y'])) not in tp:
            probs.append('Place: released-origin precondition of %s missing' % ref)
    # exact NoPmodJtagFix writes, and only these writes in Place
    nf = open(NOPMOD_FIX, newline='').read()
    seq = ['P.BeginModify;', 'P.Mode := ePadMode_LocalStack;', 'P.BotXSize := MMsToCoord(1.30);', 'P.BotYSize := MMsToCoord(1.30);', 'P.EndModify;']
    for w in seq:
        if w not in nf or tp.count(w) != 1:
            probs.append('Place: NoPmodJtagFix write %r' % w)
    if 'X3.NameOn := False;' not in nf or tp.count('C.NameOn := False;') != 1:
        probs.append('Place: NameOn write')
    wset = sorted(set(re.findall(r'([A-Za-z_]\w*(?:\.\w+)+)\s*:=', re.sub(r"'[^']*'", "''", re.sub(r'\{[^}]*\}', '', tp)))))
    if wset != ['C.NameOn', 'C.Rotation', 'C.X', 'C.Y', 'P.BotXSize', 'P.BotYSize', 'P.Mode']:
        probs.append('Place: property writes %r' % wset)
    # Place preconditions (fix round S3): JP3 / JP4 / R34 / X3 designators SHOWN + comments hidden, X3 origin / rot /
    # side, all of them before the refusal block, which comes before the first write
    pre_need = ["ShowOk('%s', 'before', True, %d);" % (r, np_) for r, _, _, np_, _, _ in MOVERS if r in SHOWN_BEFORE] + \
               ["ShowOk('%s', 'before', False, %d);" % (r, np_) for r, _, _, np_, _, _ in MOVERS if r in HIDDEN_ALREADY] + \
               ["If Not CompOk('%s', '%s', %s, %s, %s, %s, 0.002, Why) Then Fail('before: ' + Why);" % (
                   X3[0], X3[1], 'True' if X3P['layer'] == 'BOTTOM' else 'False', '%.1f' % X3P['rot'], f4(X3P['x']), f4(X3P['y'])),
                "ShowOk('%s', 'before', True, %d);" % (X3[0], X3[2])]
    body_p = tp[tp.index('Procedure PlaceJtag4;'):]
    ref_at = body_p.index("ShowMessage('Refusing (PlaceJtag4): ")
    apply_at = body_p.index('    PCBServer.PreProcess;')
    first_write = min(body_p.index(w) for w in ('PreProcess', 'BeginModify', 'PlaceRN(', 'SetJpStack(', 'HideName(') if w in body_p)
    if not ref_at < apply_at <= first_write:
        probs.append('Place: the refusal block is not before the first write')
    for w in pre_need:
        if body_p.count(w) != 1 or not body_p.index(w) < ref_at:
            probs.append('Place: precondition %r missing, repeated or after the refusal block' % w)
    if "'before'" in body_p[apply_at:] or 'PrePad(' in body_p[apply_at:] or "Fail('before: '" in body_p[apply_at:]:
        probs.append('Place: a precondition runs after the first write')
    # the title is out of scope: no script writes text; Check proves 2.2 still there once at its anchor and no 2.7
    for nm, t in texts.items():
        code_t = re.sub(r"'[^']*'", "''", re.sub(r'\{[^}]*\}', '', t))
        if re.search(r'\.Text\s*:=', code_t) or 'TitleBoxOk' in t or 'SilkRev4' in t:
            probs.append(nm + ': writes or envelopes a text / names SilkRev4')
        if TITLE_NEW in t and nm != 'FabB4_Check':
            probs.append(nm + ': mentions %s' % TITLE_NEW)
    if "TX := OneTextAt(eTopOverlay, '%s', %s, %s, 0, 0.002, Why);" % (TITLE_OLD, f4(TT['x']), f4(TT['y'])) not in tc or \
            "TX := FreeText(eTopOverlay, '%s', %s, %s, 0, 0.002, na, nall);\n    If nall <> 0 Then Fail(" % (
                TITLE_NEW, f4(TT['x']), f4(TT['y'])) not in tc or (f4(TT['x']), f4(TT['y'])) != ('37.7000', '3.7700'):
        probs.append('Check: title-unchanged probe (one %s at (37.70, 3.77), no %s)' % (TITLE_OLD, TITLE_NEW))
    if "If Not CompOk('%s', '%s', %s, %s, %s, %s, 0.002, Why) Then Fail(Why);" % (
            X3[0], X3[1], 'True' if X3P['layer'] == 'BOTTOM' else 'False', '%.1f' % X3P['rot'], f4(X3P['x']), f4(X3P['y'])) not in tc:
        probs.append('Check: X3 origin probe')
    for nm, t in (('Place', tp), ('Check', tc)):
        if t.count('Procedure StackOk(Ref, PName, Stage : String; TX, MXs, BX : Double; Sq, IsLocal : Boolean);') != 1 or \
                t.count('    If IsLocal Then') != 1:
            probs.append(nm + ': StackOk IsLocal parameter')
    cpas = open(COPPER_PAS, newline='').read()
    if 'Silk' in cpas or 'Next: Repour All, FabB4_Conn > RebuildConnRev4, FabB4_Check > CheckRev4' not in cpas:
        probs.append('FabBCopper_Rev4Jtag: closing message still names a Silk step')
    # Check is read-only
    code_c = re.sub(r"'[^']*'", "''", re.sub(r'\{[^}]*\}', '', tc))
    for bad in ('BeginModify', 'EndModify', 'PreProcess', 'PostProcess', 'MoveToXY', 'SaveToFile', 'GraphicallyInvalidate',
                'RemovePCBObject', 'AddPCBObject', 'ViewManager_FullUpdate', 'SetJpStack(', 'HideName(', 'PlaceRN('):
        if bad in code_c:
            probs.append('Check is not read-only: %r' % bad)
    wchk = sorted(set(re.findall(r'([A-Za-z_]\w*(?:\.\w+)+)\s*:=', code_c)))
    if wchk != ['AT.Sorted', 'AV.Sorted', 'RT.Sorted', 'RV.Sorted']:
        probs.append('Check property writes %r' % wchk)
    for lst, k in (('AT', 'at'), ('AV', 'av'), ('RT', 'rt'), ('RV', 'rv')):
        got = re.findall(r"    %s\.Add\('([^']*)'\);" % lst, tc)
        if got != keys[k]:
            probs.append('Check %s table differs from final_plan.json' % lst)
    vc = re.findall(r"n := ViaCount\('', ([\d.]+), ([\d.]+), eTopLayer, eTopLayer, 0, 0, True\);\n    If n <> (\d+) Then", tc)
    if sorted((float(x), float(y), int(c)) for x, y, c in vc) != sorted((x, y, c) for (x, y), c in keys['sites'].items()):
        probs.append('Check via site counts')
    # the key functions are emit_delta's, verbatim from the copper script
    cp = open(COPPER_PAS, newline='').read()
    for fn in ('LN', 'UM', 'TrackKey', 'ViaKey'):
        m = re.search(r'^Function %s\(.*?^End;\n' % fn, cp, re.S | re.M)
        if not m or m.group(0) not in tc:
            probs.append('Check: %s is not emit_delta text' % fn)
    # Conn
    cb = tn.split('}', 1)[1]
    if 'Procedure RebuildConnRev4;' not in cb or "GuardBoard('RebuildConnRev4')" not in cb or cb.count(LOG4) != 1 \
            or 'RebuildConnLD6' in cb or 'connections_after_ld6' in cb or "'Rev_1_3'" not in cb:
        probs.append('Conn name / log / guard')
    src = open(CONN_SRC, newline='').read()
    back = cb.replace('RebuildConnRev4', 'RebuildConnLD6').replace(LOG4, LOG3).replace("'Rev_1_3'", "'Rev_1_2'").replace('Rev 4 board', 'Rev 3 board')
    if back[:1] != '\n' or back[1:] != src[src.index('}') + 1:]:   # write() puts one newline after the header
        probs.append('Conn body is not FabB3_LD6Conn.pas with the four substitutions')
    cpc = re.sub(r"'[^']*'", "''", re.sub(r'\{[^}]*\}', '', cp))
    um = sorted(set(re.findall(r'\.([A-Za-z_]\w*)', cpc)) - members)
    ue = sorted(set(re.findall(r'\b(e[A-Z]\w*|ePadMode_\w+)\b', cpc)) - enums)
    if um or ue:
        probs.append('FabBCopper_Rev4Jtag: members %s / enums %s never used in a script that ran' % (um, ue))
    used['FabBCopper_Rev4Jtag'] = (len(set(re.findall(r'\.([A-Za-z_]\w*)', cpc))), len(set(re.findall(r'\b(e[A-Z]\w*|ePadMode_\w+)\b', cpc))))
    return probs, used


def main():
    for f, m in MD5.items():
        assert md5(os.path.join(HERE, f)) == m, (f, md5(os.path.join(HERE, f)))
    assert md5(CUR_MODEL) == CUR_MODEL_MD5
    blocks = prove_blocks()
    import importlib.util
    spec = importlib.util.spec_from_file_location('emit_delta', os.path.join(TOOLS, 'emit_delta.py'))
    ed = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ed)
    PL = json.load(open(os.path.join(HERE, 'placement.json')))
    P = json.load(open(os.path.join(HERE, 'final_plan.json')))
    R = json.load(open(os.path.join(HERE, 'gates', 'final3', 'result_model.json')))
    G = json.load(open(os.path.join(HERE, 'gates', 'final3', 'geom_res.json')))
    assert [m[0] for m in MOVERS] == PL['moved']
    # the title is UNCHANGED (owner 2026-12-11): the gate's final3 silk record says so, and the result geometry holds
    # exactly one free Top Overlay ZULU A7 2.2 and no ZULU A7 2.7
    tl = [ln for ln in open(os.path.join(HERE, 'gates', 'final3', 'silk.txt')) if ln.startswith('title: ')]
    assert len(tl) == 1
    TT = json.loads(tl[0][len('title: '):])
    assert TT['from'] == TITLE_OLD and TT['to'] == TITLE_OLD and TT['box_before'] == TT['box_after'], TT
    assert (TT['x'], TT['y'], TT['rot']) == (TITLE_AT[0], TITLE_AT[1], 0.0), TT
    TG = [t for t in G['texts'] if t['text'] == TITLE_OLD and t['kind'] == 'free' and t['layer'] == 33]
    assert len(TG) == 1 and all(abs(a_ - b_) < 1e-3 for a_, b_ in zip(TG[0]['box'], TT['box_before']))
    assert not [t for t in G['texts'] if t['text'] == TITLE_NEW]
    # X3 (not moved) and the designator / comment state the preconditions assert, from the PcbDoc's Components6 (read-only)
    assert md5(PCB) == PCB_MD5, ('the PcbDoc is not the e7c1957d release copy', md5(PCB))
    sys.path.insert(0, os.path.join(JT, 'harness'))
    import jtaglib as JL
    CP6 = JL.placements(PCB)
    X3P = CP6[X3[0]]
    assert X3P['pattern'] == X3[1] and X3P['layer'] == 'TOP', X3P
    state = {r: (CP6[r]['nameon'], CP6[r]['commenton']) for r in SHOWN_BEFORE + HIDDEN_ALREADY + [X3[0]]}
    want_state = dict([(r, (True, False)) for r in SHOWN_BEFORE + [X3[0]]] + [(r, (False, False)) for r in HIDDEN_ALREADY])
    assert state == want_state, ('Components6 designator / comment state', state)
    texts = {}
    h, b = place_script(PL, X3P)
    texts['FabB4_JtagPlace'] = write('FabB4_JtagPlace', h, b, 'PlaceJtag4')
    h, b, keys = check_script(PL, TT, X3P, P, R, ed)
    texts['FabB4_Check'] = write('FabB4_Check', h, b, 'CheckRev4')
    h, b = conn_script()
    texts['FabB4_Conn'] = write('FabB4_Conn', h, b, 'RebuildConnRev4')
    probs, used = read_back(texts, PL, TT, X3P, P, R, keys)
    for n, t in texts.items():
        on_disk = open(os.path.join(TOOLS, n + '.pas'), newline='').read()
        if on_disk != t:
            probs.append(n + ' on disk differs from the generated text')
        if '\r' in on_disk:
            probs.append(n + ' has CR')
    print('verbatim blocks proven equal to Rev_3: %s' % ', '.join(blocks))
    print('corpus: %d proven scripts (Rev_4 FabB* except the five JTAG scripts, Rev_3 FabB3_* + FabBCopper_LD6, no-PMOD Rev_4)'
          % len(CORPUS))
    print('title: unchanged %r at (%.2f, %.2f), box %s (gate final3); X3 Components6 %s rot %g %s; designator / comment state %s'
          % (TITLE_OLD, TT['x'], TT['y'], TT['box_before'], xy(X3P), X3P['rot'], X3P['layer'], state))
    for n, t in texts.items():
        proc = re.findall(r'^Procedure (\w+);$', t, re.M)[-1]
        print('%-20s %4d lines  md5 %s  procedure %-16s  PrjScr md5 %s  (members %d, enums %d all in CORPUS)' % (
            n + '.pas', t.count('\n') + 1, md5(os.path.join(TOOLS, n + '.pas')), proc, md5(os.path.join(TOOLS, n + '.PrjScr')),
            used[n][0], used[n][1]))
    print('read-back: %s' % ('OK, 0 problems' if not probs else '%d PROBLEMS' % len(probs)))
    for p in probs:
        print('  ', p)
    return 1 if probs else 0


if __name__ == '__main__':
    sys.exit(main())

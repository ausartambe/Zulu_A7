{ FabB3_LD6Check.pas -- GENERATED 2026-12-10 by tools/route/rev3/ld6/final/emit_ld6_scripts.py; do not edit by hand.
  READ-ONLY probe of the LD6 move (changes nothing): LD6 / R136 placed (footprint, side, origin, rotation, hidden texts,
  4 pads within 0.001 mm with their nets); exactly one free "LD6" text, at (24.0700, 20.9200), 0.8 / 0.15 mm (box reported); LD6's
  cathode dot at (28.6750, 21.4750) r 0.10 / w 0.20 and the nearest Top-side pad to it is LD6-K; SolderMaskExpansion_LD6 (once,
  InComponent('LD6'), 0 mm) is still the dominant mask rule of LD6-K / LD6-A and their caches, when computed, read 0;
  controls R136-1 / R136-2 / X1-MH1 keep SolderMaskExpansion (R136 caches 0.05); the copper delta's vias: the new
  microvia stack in LD6-K and the two buried L3-L4, the removed via sites empty, the kept U2 stacks still there.
  Run after FabB3_LD6Silk + Repour All (before saving) and again after the save / close / mark / reopen.  Procedure
  CheckLD6. }

Var
    Brd    : IPCB_Board;
    Bad    : String;
    NBad   : Integer;
    NPadOk : Integer;
    Info   : String;

Function TargetPath : String;
Var
    S : String;
Begin
    S := Chr(92);
    Result := S + 'Zulu_A7_Fab_B' + S + 'Rev_1_2' + S + 'Imported zulu_a7.PrjPcb' + S + 'zulu_a7_fab_b.PcbDoc';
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
        ShowMessage('Refusing (' + Who + '): the current board is ' + Result.FileName + ', not the Rev 3 board; nothing changed.');
        Result := Nil;
        Exit;
    End;
End;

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

Function RuleCount(AName : String) : Integer;
Var
    It : IPCB_BoardIterator;
    R  : IPCB_Rule;
Begin
    Result := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eRuleObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    R := It.FirstPCBObject;
    While R <> Nil Do
    Begin
        If R.Name = AName Then Result := Result + 1;
        R := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

Function FindRule(AName : String) : IPCB_Rule;
Var
    It : IPCB_BoardIterator;
    R  : IPCB_Rule;
Begin
    Result := Nil;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eRuleObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    R := It.FirstPCBObject;
    While R <> Nil Do
    Begin
        If R.Name = AName Then Result := R;
        R := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

Function OwnArc(Cm : IPCB_Component; Var Na : Integer) : IPCB_Arc;
Var
    GI : IPCB_GroupIterator;
    O  : IPCB_Arc;
Begin
    Result := Nil;
    Na := 0;
    GI := Cm.GroupIterator_Create;
    GI.AddFilter_ObjectSet(MkSet(eArcObject));
    O := GI.FirstPCBObject;
    While O <> Nil Do
    Begin
        If O.Layer = eTopOverlay Then
        Begin
            Result := O;
            Na := Na + 1;
        End;
        O := GI.NextPCBObject;
    End;
    Cm.GroupIterator_Destroy(GI);
End;

{ LD6's cathode dot: exactly one LD6-owned Top Overlay arc, r 0.10 / w 0.20; 1 = at (X1, Y1), 2 = at (X2, Y2), 0 = neither }
Function DotWhere(X1, Y1, X2, Y2 : Double; Var Where : String) : Integer;
Var
    C  : IPCB_Component;
    A  : IPCB_Arc;
    na : Integer;
Begin
    Result := 0;
    Where := '';
    C := Brd.GetPcbComponentByRefDes('LD6');
    If C = Nil Then Begin Where := 'LD6 not found'; Exit; End;
    A := OwnArc(C, na);
    If (A = Nil) Or (na <> 1) Then Begin Where := 'LD6 owns ' + IntToStr(na) + ' Top Overlay arcs, expected 1 (its cathode dot)'; Exit; End;
    Where := FmtXY(MX(A.XCenter), MY(A.YCenter)) + ' r ' + FormatFloat('0.000', CoordToMMs(A.Radius)) + ' w ' +
             FormatFloat('0.000', CoordToMMs(A.LineWidth));
    If (Abs(CoordToMMs(A.Radius) - 0.1) > 0.002) Or (Abs(CoordToMMs(A.LineWidth) - 0.2) > 0.002) Then Exit;
    If (Abs(MX(A.XCenter) - X1) <= 0.001) And (Abs(MY(A.YCenter) - Y1) <= 0.001) Then Result := 1
    Else If (Abs(MX(A.XCenter) - X2) <= 0.001) And (Abs(MY(A.YCenter) - Y2) <= 0.001) Then Result := 2;
End;

{ name of the dominant SolderMaskExpansion rule of pad Ref-PName ('' if none / no pad) }
Function DomRule(Ref, PName : String) : String;
Var
    C : IPCB_Component;
    P : IPCB_Pad;
    R : IPCB_Rule;
Begin
    Result := '';
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Exit;
    P := FindPad(C, PName);
    If P = Nil Then Exit;
    R := Brd.FindDominantRuleForObject(P, eRule_SolderMaskExpansion);
    If R <> Nil Then Result := R.Name;
End;

{ the pad's solder-mask cache: -1 = no pad, else the validity (eCacheInvalid / eCacheManual / other = valid) }
Function MaskCache(Ref, PName : String; Var V : Double) : Integer;
Var
    C : IPCB_Component;
    P : IPCB_Pad;
Begin
    Result := -1;
    V := -1;
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Exit;
    P := FindPad(C, PName);
    If P = Nil Then Exit;
    Result := P.Cache.SolderMaskExpansionValid;
    V := CoordToMMs(P.Cache.SolderMaskExpansion);
End;

Function MaskInfo(Ref, PName : String) : String;
Var
    k : Integer;
    v : Double;
Begin
    k := MaskCache(Ref, PName, v);
    Result := Ref + '-' + PName + ': ' + DomRule(Ref, PName) + ', cache ';
    If k = eCacheInvalid Then Result := Result + 'not yet recomputed'
    Else If k = eCacheManual Then Result := Result + 'MANUAL ' + FormatFloat('0.0000', v)
    Else Result := Result + FormatFloat('0.0000', v) + ' mm';
End;

Procedure PostRule(AName, Ref : String);
Var
    R : IPCB_Rule;
Begin
    If RuleCount(AName) <> 1 Then Fail('after: ' + IntToStr(RuleCount(AName)) + ' rules named ' + AName + ', expected 1');
    R := FindRule(AName);
    If R = Nil Then Exit;
    If R.Scope1Expression <> 'InComponent(''' + Ref + ''')' Then Fail('after: ' + AName + ' scope 1 is ' + R.Scope1Expression);
    If R.Scope2Expression <> 'All' Then Fail('after: ' + AName + ' scope 2 is ' + R.Scope2Expression);
    If Abs(CoordToMMs(R.Expansion)) > 0.0001 Then Fail('after: ' + AName + ' expansion reads ' + FloatToStr(CoordToMMs(R.Expansion)));
End;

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

Procedure CheckLD6;
Var
    Why : String;
    W   : String;
    TX  : IPCB_Text;
    k, n : Integer;
    v, g2, gk2 : Double;
    nm  : String;
Begin
    Brd := GuardBoard('CheckLD6');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    NPadOk := 0;
    Info := '';
    If Not CompOk('LD6', 'LED0603', False, 0.0, 27.8750, 20.5250, 0.002, Why) Then Fail(Why);
    HiddenOk('LD6', 'check', 2);
    If Not CompOk('R136', 'R0201', False, 0.0, 27.3000, 21.4200, 0.002, Why) Then Fail(Why);
    HiddenOk('R136', 'check', 2);
    VPad('LD6', 'K', 'FT-RXTX-LED', 28.6751, 20.5250);
    VPad('LD6', 'A', 'NetLD6_A', 27.0749, 20.5250);
    VPad('R136', '1', 'VCC3V3', 27.0000, 21.4200);
    VPad('R136', '2', 'NetLD6_A', 27.6000, 21.4200);
    TX := OneTextAt(eTopOverlay, 'LD6', 24.0700, 20.9200, 0, 0.002, Why);
    If TX = Nil Then Fail('label: ' + Why)
    Else
    Begin
        If (Abs(CoordToMMs(TX.Size) - 0.8000) > 0.005) Or (Abs(CoordToMMs(TX.Width) - 0.1500) > 0.005) Then Fail('label is not 0.8 / 0.15 mm');
        Info := Info + 'label box ' + BoxStr(TX) + ' (planned ink x 23.9950..26.2783 y 20.8450..21.7950)' + #13#10;
        If Not BoxOk(TX, 23.9950, 20.8450, 26.2783, 21.7950) Then Fail('label box ' + BoxStr(TX) + ' is off the planned ink');
    End;
    k := DotWhere(28.6750, 21.4750, 29.6500, 20.5500, W);
    If k = 1 Then Info := Info + 'LD6 dot ' + W + #13#10
    Else If k = 2 Then Fail('LD6 dot is still where it rode, ' + W + ' (FabB3_LD6Silk not run)')
    Else Fail('LD6 dot is ' + W + ', expected (28.6750, 21.4750)');
    g2 := NearestPad(28.6750, 21.4750, nm, gk2);
    If nm <> 'LD6-K' Then Fail('the nearest Top-side pad to the LD6 dot is ' + nm + ', not LD6-K')
    Else Info := Info + 'nearest pad to the dot: LD6-K (bounding-box gap squared ' + FormatFloat('0.0000', g2) + ' mm2)' + #13#10;
    PostRule('SolderMaskExpansion_LD6', 'LD6');
    If DomRule('LD6', 'K') <> 'SolderMaskExpansion_LD6' Then Fail('LD6-K mask rule is ' + DomRule('LD6', 'K') + ', expected SolderMaskExpansion_LD6');
    k := MaskCache('LD6', 'K', v);
    If k = eCacheManual Then Fail('LD6-K mask is MANUAL')
    Else If (k <> eCacheInvalid) And (Abs(v) > 0.0001) Then Fail('LD6-K mask cache reads ' + FormatFloat('0.0000', v) + ' mm, expected 0');
    Info := Info + MaskInfo('LD6', 'K') + #13#10;
    If DomRule('LD6', 'A') <> 'SolderMaskExpansion_LD6' Then Fail('LD6-A mask rule is ' + DomRule('LD6', 'A') + ', expected SolderMaskExpansion_LD6');
    k := MaskCache('LD6', 'A', v);
    If k = eCacheManual Then Fail('LD6-A mask is MANUAL')
    Else If (k <> eCacheInvalid) And (Abs(v) > 0.0001) Then Fail('LD6-A mask cache reads ' + FormatFloat('0.0000', v) + ' mm, expected 0');
    Info := Info + MaskInfo('LD6', 'A') + #13#10;
    If DomRule('R136', '1') <> 'SolderMaskExpansion' Then Fail('control R136-1 mask rule is ' + DomRule('R136', '1') + ', expected SolderMaskExpansion');
    k := MaskCache('R136', '1', v);
    If k = eCacheManual Then Fail('R136-1 mask is MANUAL')
    Else If (k <> eCacheInvalid) And (Abs(v - 0.0500) > 0.0001) Then Fail('R136-1 mask cache reads ' + FormatFloat('0.0000', v) + ' mm, expected 0.05');
    Info := Info + MaskInfo('R136', '1') + #13#10;
    If DomRule('R136', '2') <> 'SolderMaskExpansion' Then Fail('control R136-2 mask rule is ' + DomRule('R136', '2') + ', expected SolderMaskExpansion');
    k := MaskCache('R136', '2', v);
    If k = eCacheManual Then Fail('R136-2 mask is MANUAL')
    Else If (k <> eCacheInvalid) And (Abs(v - 0.0500) > 0.0001) Then Fail('R136-2 mask cache reads ' + FormatFloat('0.0000', v) + ' mm, expected 0.05');
    Info := Info + MaskInfo('R136', '2') + #13#10;
    If DomRule('X1', 'MH1') <> 'SolderMaskExpansion' Then Fail('control X1-MH1 mask rule is ' + DomRule('X1', 'MH1') + ', expected SolderMaskExpansion');
    If ViaCount('FT-RXTX-LED', 32.4500, 21.3500, eMidLayer1, eMidLayer2, 0.2700, 0.1500, False) <> 1 Then Fail('new via FT-RXTX-LED (32.4500, 21.3500) L3-SIG-L4-SIG 0.27/0.15 not found exactly once');
    If ViaCount('FT-RXTX-LED', 31.9000, 21.9000, eMidLayer1, eMidLayer2, 0.2700, 0.1500, False) <> 1 Then Fail('new via FT-RXTX-LED (31.9000, 21.9000) L3-SIG-L4-SIG 0.27/0.15 not found exactly once');
    If ViaCount('FT-RXTX-LED', 28.6751, 20.5250, eTopLayer, eMidLayer3, 0.3000, 0.1500, False) <> 1 Then Fail('new via FT-RXTX-LED (28.6751, 20.5250) Top Layer-L2-GND 0.3/0.15 not found exactly once');
    If ViaCount('FT-RXTX-LED', 28.6751, 20.5250, eMidLayer3, eMidLayer1, 0.3000, 0.1500, False) <> 1 Then Fail('new via FT-RXTX-LED (28.6751, 20.5250) L2-GND-L3-SIG 0.3/0.15 not found exactly once');
    n := ViaCount('', 28.6751, 20.5250, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 2 Then Fail('via site (28.6751, 20.5250) holds ' + IntToStr(n) + ' vias, expected 2');
    n := ViaCount('', 31.9000, 21.9000, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 1 Then Fail('via site (31.9000, 21.9000) holds ' + IntToStr(n) + ' vias, expected 1');
    n := ViaCount('', 32.4500, 21.3500, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 1 Then Fail('via site (32.4500, 21.3500) holds ' + IntToStr(n) + ' vias, expected 1');
    n := ViaCount('', 34.4500, 19.7000, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 0 Then Fail('removed via site (34.4500, 19.7000) still holds ' + IntToStr(n) + ' vias');
    n := ViaCount('', 35.5750, 19.6000, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 0 Then Fail('removed via site (35.5750, 19.6000) still holds ' + IntToStr(n) + ' vias');
    If ViaCount('FT-RXTX-LED', 31.7500, 19.1000, eTopLayer, eMidLayer3, 0.3000, 0.1500, False) <> 1 Then Fail('kept via FT-RXTX-LED (31.7500, 19.1000) Top Layer-L2-GND missing');
    If ViaCount('FT-RXTX-LED', 31.7500, 19.1000, eMidLayer3, eMidLayer1, 0.3000, 0.1500, False) <> 1 Then Fail('kept via FT-RXTX-LED (31.7500, 19.1000) L2-GND-L3-SIG missing');
    If ViaCount('VCC3V3', 34.0000, 19.7000, eTopLayer, eMidLayer3, 0.3000, 0.1500, False) <> 1 Then Fail('kept via VCC3V3 (34.0000, 19.7000) Top Layer-L2-GND missing');
    If ViaCount('VCC3V3', 34.0000, 19.7000, eMidLayer3, eMidLayer1, 0.3000, 0.1500, False) <> 1 Then Fail('kept via VCC3V3 (34.0000, 19.7000) L2-GND-L3-SIG missing');
    If ViaCount('VCC3V3', 34.0000, 19.7000, eMidLayer1, eMidLayer2, 0.2700, 0.1500, False) <> 1 Then Fail('kept via VCC3V3 (34.0000, 19.7000) L3-SIG-L4-SIG missing');
    If ViaCount('VCC3V3', 34.0000, 19.7000, eMidLayer2, eMidLayer4, 0.3000, 0.1500, False) <> 1 Then Fail('kept via VCC3V3 (34.0000, 19.7000) L4-SIG-L5-VCC3V3 missing');
    If NBad > 0 Then
        ShowMessage('CheckLD6 FAIL: ' + IntToStr(NBad) + ' check(s):' + #13#10 + Bad + #13#10 + Info)
    Else
        ShowMessage('CheckLD6 PASS: LD6 + R136 ' + IntToStr(NPadOk) + ' of 4 pads in place, label + dot placed, dot nearest LD6-K, SolderMaskExpansion_LD6 dominant on LD6, controls unchanged, 4 new vias / 2 removed sites / 6 kept vias as planned.' + #13#10 + Info);
End;

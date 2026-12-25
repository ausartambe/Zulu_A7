{ AsarX3Place_MX1.pas -- GENERATED 2026-12-16 by tools/route/x3_molex/altium/emit_place.py from plan final; do not edit by hand.
  Run PlaceX3MolexMX1 after the ECO gave X3 the footprint MOLEX-503398-1892 in place, and before the copper script.
    X3    origin (44.0750, 11.4549) -> (43.9750, 11.4300), rotation 270, Bottom (card mouth over the east edge)
    C12   C12-1 (35.3300, 7.2300) -> (34.8200, 7.2300), C12-2 (36.6300, 7.2300) -> (36.1200, 7.2300)
    C146  C146-1 (34.4001, 17.9000) -> (34.1101, 17.9000), C146-2 (36.0999, 17.9000) -> (35.8099, 17.9000)
    C3    C3-1 (36.9500, 10.7800) -> (33.9400, 7.2300), C3-2 (36.9500, 12.0800) -> (32.6400, 7.2300), rotation 90 -> 180
    C9    C9-1 (30.5300, 7.2300) -> (30.4600, 7.2300), C9-2 (31.8300, 7.2300) -> (31.7600, 7.2300)
    R80   R80-1 (40.8500, 3.1500) -> (42.0500, 3.5000), R80-2 (40.8500, 4.4500) -> (40.7500, 3.5000), rotation 90 -> 180
    silk  the free Top Overlay text 'REV2' at (5.450, 12.250) becomes 'REV3' (only the string changes)
  X3-B is put on GND once more with Net.AddPCBObject, so that the net survives the save.
  Refuses with NOTHING changed unless Rev_3 asar_feather.PcbDoc is focused, X3 is the new footprint at the ECO place with
  its 14 pads on their nets (A without a net, B = GND) and without a 3D body, every moved part is at its FROM pads with
  its nets and its one Mechanical-13 body, and the text is there once. Afterwards all 24 pads are re-measured (0.001 mm),
  with the X3 origin, the bodies, the hidden names and the text. DO NOT SAVE, or an Altium script-error box after the
  moves: close the PcbDoc WITHOUT saving and reopen it. Copper is not touched here; shorts and clearance errors in the
  online DRC are expected until FeatherCopper_X3Molex_MX1.pas has run. }

Var
    Brd : IPCB_Board;
    Report, Info : String;
    NBad, NDone, NPadOk : Integer;

{ the tail of the only path this script accepts; Chr(92) is the path separator }
Function TargetPath : String;
Var
    S : String;
Begin
    S := Chr(92);
    Result := S + 'Asar_feather' + S + 'Rev_3' + S + 'Asar_feather.PrjPcb' + S + 'asar_feather.PcbDoc';
End;

Function EndsWithTarget(P : String) : Boolean;
Var
    tail, full : String;
Begin
    tail := UpperCase(TargetPath);
    full := UpperCase(P);
    Result := (Length(full) >= Length(tail)) And (Copy(full, Length(full) - Length(tail) + 1, Length(tail)) = tail);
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
        ShowMessage('Refusing (' + Who + '): the current board is ' + Result.FileName + ', not ' + TargetPath + '; nothing changed.');
        Result := Nil;
        Exit;
    End;
End;

Procedure Fail(S : String);
Begin
    NBad := NBad + 1;
    If NBad <= 30 Then Report := Report + S + #13#10;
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

{ True when Ref is the footprint Pat on the Bottom, its origin at (X, Y) within Tol and its rotation Rot }
Function CompAt(Ref, Pat : String; Rot, X, Y, Tol : Double) : Boolean;
Var
    C : IPCB_Component;
    cx, cy : Double;
Begin
    Result := False;
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Exit;
    If C.Pattern <> Pat Then Exit;
    If C.Layer <> eBottomLayer Then Exit;
    cx := CoordToMMs(C.X - Brd.XOrigin);
    cy := CoordToMMs(C.Y - Brd.YOrigin);
    If (Abs(cx - X) > Tol) Or (Abs(cy - Y) > Tol) Then Exit;
    If RotOff(C.Rotation, Rot) > 0.01 Then Exit;
    Result := True;
End;

{ number of pads named PN on part D (1 expected); X, Y, Net and OnBot of the last one }
Function PadInfo(D, PN : String; Var X, Y : Double; Var Net : String; Var OnBot : Boolean) : Integer;
Var
    C  : IPCB_Component;
    It : IPCB_GroupIterator;
    P  : IPCB_Pad;
Begin
    Result := 0;
    C := Brd.GetPcbComponentByRefDes(D);
    If C = Nil Then Exit;
    It := C.GroupIterator_Create;
    It.AddFilter_ObjectSet(MkSet(ePadObject));
    P := It.FirstPCBObject;
    While P <> Nil Do
    Begin
        If P.Name = PN Then
        Begin
            X := CoordToMMs(P.X - Brd.XOrigin);
            Y := CoordToMMs(P.Y - Brd.YOrigin);
            Net := '';
            If P.Net <> Nil Then Net := P.Net.Name;
            OnBot := (P.Layer = eBottomLayer);
            Result := Result + 1;
        End;
        P := It.NextPCBObject;
    End;
    C.GroupIterator_Destroy(It);
End;

{ a pad at (X, Y) within Tol, on the Bottom when Bot, with net Net; counts NPadOk when all hold }
Procedure PadOk(Ref, PN, Net : String; X, Y, Tol : Double; Bot : Boolean; What : String);
Var
    px, py : Double;
    pnet : String;
    b : Boolean;
    n : Integer;
Begin
    px := 0;
    py := 0;
    pnet := '';
    b := False;
    n := PadInfo(Ref, PN, px, py, pnet, b);
    If n <> 1 Then
    Begin
        Fail(What + ' ' + Ref + '-' + PN + ' found ' + IntToStr(n) + ' times');
        Exit;
    End;
    If (What = 'FROM') And (Ref = 'X3') And (PN = 'B') And (pnet = '') Then
    Begin
        Info := Info + 'X3-B had no net before this script; it is put on GND here' + #13#10;
        pnet := Net;
    End;
    If pnet <> Net Then
    Begin
        Fail(What + ' ' + Ref + '-' + PN + ' net is "' + pnet + '", expected "' + Net + '"');
        Exit;
    End;
    If Not Bot Then b := Not b;
    If (Abs(px - X) > Tol) Or (Abs(py - Y) > Tol) Or (Not b) Then
        Fail(What + ' ' + Ref + '-' + PN + ' is at ' + FmtXY(px, py) + ' or on the wrong side, expected ' + FmtXY(X, Y))
    Else
        NPadOk := NPadOk + 1;
End;

{ number of 3D bodies part Ref owns; -1 when the part is missing }
Function NBodies(Ref : String) : Integer;
Var
    Cm : IPCB_Component;
    GI : IPCB_GroupIterator;
    O  : IPCB_Primitive;
Begin
    Result := -1;
    Cm := Brd.GetPcbComponentByRefDes(Ref);
    If Cm = Nil Then Exit;
    Result := 0;
    GI := Cm.GroupIterator_Create;
    GI.AddFilter_ObjectSet(MkSet(eComponentBodyObject));
    O := GI.FirstPCBObject;
    While O <> Nil Do
    Begin
        Result := Result + 1;
        O := GI.NextPCBObject;
    End;
    Cm.GroupIterator_Destroy(GI);
End;

{ part Ref owns exactly one 3D body, on Mechanical 13, whose extent is (X0, Y0)-(X1, Y1) within 0.005 mm }
Procedure BodyOk(Ref : String; X0, Y0, X1, Y1 : Double; What : String);
Var
    Cm : IPCB_Component;
    GI : IPCB_GroupIterator;
    O  : IPCB_Primitive;
    R  : TCoordRect;
    nb, ok : Integer;
    got : String;
Begin
    Cm := Brd.GetPcbComponentByRefDes(Ref);
    If Cm = Nil Then
    Begin
        Fail(What + ' ' + Ref + ' missing');
        Exit;
    End;
    nb := 0;
    ok := 0;
    got := '';
    GI := Cm.GroupIterator_Create;
    GI.AddFilter_ObjectSet(MkSet(eComponentBodyObject));
    O := GI.FirstPCBObject;
    While O <> Nil Do
    Begin
        nb := nb + 1;
        R := O.BoundingRectangle;
        got := got + ' ' + FmtXY(CoordToMMs(R.Left - Brd.XOrigin), CoordToMMs(R.Bottom - Brd.YOrigin)) + '-' +
               FmtXY(CoordToMMs(R.Right - Brd.XOrigin), CoordToMMs(R.Top - Brd.YOrigin));
        If (Abs(CoordToMMs(R.Left - Brd.XOrigin) - X0) <= 0.005) And (Abs(CoordToMMs(R.Bottom - Brd.YOrigin) - Y0) <= 0.005) And
           (Abs(CoordToMMs(R.Right - Brd.XOrigin) - X1) <= 0.005) And (Abs(CoordToMMs(R.Top - Brd.YOrigin) - Y1) <= 0.005) And
           (O.Layer = eMechanical13) Then ok := ok + 1;
        O := GI.NextPCBObject;
    End;
    Cm.GroupIterator_Destroy(GI);
    If (nb <> 1) Or (ok <> 1) Then
        Fail(What + ' ' + Ref + ' owns ' + IntToStr(nb) + ' body/bodies,' + got + '; expected one Mechanical-13 body ' +
             FmtXY(X0, Y0) + '-' + FmtXY(X1, Y1));
End;

Function NetByName(AName : String) : IPCB_Net;
Var
    It : IPCB_BoardIterator;
    N  : IPCB_Net;
Begin
    Result := Nil;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eNetObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    N := It.FirstPCBObject;
    While N <> Nil Do
    Begin
        If N.Name = AName Then Result := N;
        N := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

Function NPadsOf(D : String) : Integer;
Var
    C  : IPCB_Component;
    It : IPCB_GroupIterator;
    P  : IPCB_Pad;
Begin
    Result := -1;
    C := Brd.GetPcbComponentByRefDes(D);
    If C = Nil Then Exit;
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

{ precondition on a part: footprint, side, rotation, pad count; its origin too when ChkOrg }
Procedure PreComp(Ref, Pat : String; NP : Integer; Bot : Boolean; Rot, X, Y : Double; ChkOrg : Boolean);
Var
    C : IPCB_Component;
    cx, cy : Double;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then
    Begin
        Fail(Ref + ' is not on the board');
        Exit;
    End;
    If C.Pattern <> Pat Then Fail(Ref + ' footprint is ' + C.Pattern + ', expected ' + Pat);
    If Bot And (C.Layer <> eBottomLayer) Then Fail(Ref + ' is not on the Bottom');
    If (Not Bot) And (C.Layer <> eTopLayer) Then Fail(Ref + ' is not on the Top');
    If NPadsOf(Ref) <> NP Then Fail(Ref + ' has ' + IntToStr(NPadsOf(Ref)) + ' pads, expected ' + IntToStr(NP));
    cx := CoordToMMs(C.X - Brd.XOrigin);
    cy := CoordToMMs(C.Y - Brd.YOrigin);
    If ChkOrg And ((Abs(cx - X) > 0.002) Or (Abs(cy - Y) > 0.002)) Then
        Fail(Ref + ' origin is ' + FmtXY(cx, cy) + ', expected ' + FmtXY(X, Y));
    If RotOff(C.Rotation, Rot) > 0.01 Then
        Fail(Ref + ' rotation is ' + FormatFloat('0.###', C.Rotation) + ', expected ' + FormatFloat('0.###', Rot));
End;

{ free (not in a component) Top Overlay texts whose text is Txt: NAll anywhere, NAt at anchor (X, Y), unrotated }
Function FreeText(Txt : String; X, Y : Double; Var NAt, NAll : Integer) : IPCB_Text;
Var
    It : IPCB_BoardIterator;
    O  : IPCB_Text;
Begin
    Result := Nil;
    NAt := 0;
    NAll := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTextObject));
    It.AddFilter_LayerSet(MkSet(eTopOverlay));
    It.AddFilter_Method(eProcessAll);
    O := It.FirstPCBObject;
    While O <> Nil Do
    Begin
        If (Not O.InComponent) And (O.Text = Txt) Then
        Begin
            NAll := NAll + 1;
            If (Abs(CoordToMMs(O.XLocation - Brd.XOrigin) - X) <= 0.002) And (Abs(CoordToMMs(O.YLocation - Brd.YOrigin) - Y) <= 0.002) And
               (RotOff(O.Rotation, 0) < 0.01) Then
            Begin
                Result := O;
                NAt := NAt + 1;
            End;
        End;
        O := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

Function BoxStr(T : IPCB_Text) : String;
Var
    R : TCoordRect;
Begin
    R := T.BoundingRectangle;
    Result := FmtXY(CoordToMMs(R.Left - Brd.XOrigin), CoordToMMs(R.Bottom - Brd.YOrigin)) + '-' +
              FmtXY(CoordToMMs(R.Right - Brd.XOrigin), CoordToMMs(R.Top - Brd.YOrigin));
End;

{ turn part D to Rot (trying the other quarter turns only if pads P1-P2 do not line up), then translate it so that
  pad P1 lands on (X1, Y1); the side never changes. A corrected rotation goes into Info. }
Procedure Place(D : String; Rot : Double; P1, P2 : String; X1, Y1, X2, Y2 : Double);
Var
    C : IPCB_Component;
    k : Integer;
    R, BestR, E, BestE : Double;
    ax, ay, bx, by : Double;
    nt : String;
    b : Boolean;
Begin
    C := Brd.GetPcbComponentByRefDes(D);
    If C = Nil Then
    Begin
        Fail(D + ' missing at the move');
        Exit;
    End;
    If RotOff(C.Rotation, Rot) > 0.01 Then
    Begin
        C.BeginModify;
        C.Rotation := Rot;
        C.EndModify;
    End;
    BestR := Rot;
    BestE := 1000;
    If (PadInfo(D, P1, ax, ay, nt, b) = 1) And (PadInfo(D, P2, bx, by, nt, b) = 1) Then
        BestE := Abs((bx - ax) - (X2 - X1)) + Abs((by - ay) - (Y2 - Y1));
    If BestE > 0.005 Then
    Begin
        For k := 1 To 3 Do
        Begin
            R := Rot + 90 * k;
            If R >= 360 Then R := R - 360;
            C.BeginModify;
            C.Rotation := R;
            C.EndModify;
            If (PadInfo(D, P1, ax, ay, nt, b) = 1) And (PadInfo(D, P2, bx, by, nt, b) = 1) Then
            Begin
                E := Abs((bx - ax) - (X2 - X1)) + Abs((by - ay) - (Y2 - Y1));
                If E < BestE Then
                Begin
                    BestE := E;
                    BestR := R;
                End;
            End;
        End;
        C.BeginModify;
        C.Rotation := BestR;
        C.EndModify;
        Info := Info + D + ': plan rotation ' + FormatFloat('0', Rot) + ' corrected to ' + FormatFloat('0', BestR) + ' by its pads' + #13#10;
    End;
    If PadInfo(D, P1, ax, ay, nt, b) <> 1 Then
    Begin
        Fail(D + '-' + P1 + ' not found after the turn');
        Exit;
    End;
    C.BeginModify;
    C.X := C.X + MMsToCoord(X1 - ax);
    C.Y := C.Y + MMsToCoord(Y1 - ay);
    C.NameOn := False;
    C.CommentOn := False;
    C.EndModify;
    NDone := NDone + 1;
End;

Procedure Hidden(D : String);
Var
    C : IPCB_Component;
Begin
    C := Brd.GetPcbComponentByRefDes(D);
    If C = Nil Then Exit;
    If C.NameOn Or C.CommentOn Then Fail(D + ' designator or comment is visible');
End;

Procedure PlaceX3MolexMX1;
Var
    Cm : IPCB_Component;
    It : IPCB_GroupIterator;
    P, EP : IPCB_Pad;
    G : IPCB_Net;
    TT, TX : IPCB_Text;
    na, nall : Integer;
Begin
    Brd := GuardBoard('PlaceX3MolexMX1');
    If Brd = Nil Then Exit;
    Report := '';
    Info := '';
    NBad := 0;
    NDone := 0;
    NPadOk := 0;

    { ---- preconditions: nothing changes unless all of them hold ---- }
    TX := FreeText('REV3', 5.4500, 12.2500, na, nall);
    If nall <> 0 Then Fail('before: a free text REV3 is already on the Top Overlay (has this script run?)');
    TT := FreeText('REV2', 5.4500, 12.2500, na, nall);
    If (na <> 1) Or (nall <> 1) Then TT := Nil;
    If TT = Nil Then
        Fail('before: free text REV2: ' + IntToStr(nall) + ' on the Top Overlay, ' + IntToStr(na) + ' at (5.4500, 12.2500); each must be 1')
    Else
    Begin
        If TT.UseTTFonts Then Fail('before: REV2 uses a TrueType font');
        If (Abs(CoordToMMs(TT.Size) - 0.8000) > 0.005) Or (Abs(CoordToMMs(TT.Width) - 0.1500) > 0.005) Then Fail('before: REV2 is not 0.80 / 0.15 mm');
        Info := Info + 'REV2 box ' + BoxStr(TT) + #13#10;
    End;
    G := NetByName('GND');
    If G = Nil Then Fail('before: net GND not found');
    PreComp('X3', 'MOLEX-503398-1892', 14, True, 270.0, 44.0750, 11.4549, True);
    If NBodies('X3') <> 0 Then Fail('before: X3 owns ' + IntToStr(NBodies('X3')) + ' 3D body/bodies, expected 0 after the ECO (delete the old Hirose body first)');
    PreComp('C12', 'C0402', 2, True, 0.0, 0, 0, False);
    PreComp('C146', 'C0805', 2, True, 0.0, 0, 0, False);
    PreComp('C3', 'C0402', 2, True, 90.0, 0, 0, False);
    PreComp('C9', 'C0402', 2, True, 0.0, 0, 0, False);
    PreComp('R80', 'R0402', 2, True, 90.0, 0, 0, False);
    PadOk('X3', '1', 'SD-DAT2', 49.7000, 9.0749, 0.002, True, 'FROM');
    PadOk('X3', '2', 'SD-DAT3', 49.7000, 10.1749, 0.002, True, 'FROM');
    PadOk('X3', '3', 'SD-CMD', 49.7000, 11.2749, 0.002, True, 'FROM');
    PadOk('X3', '4', 'VCC3V3', 49.7000, 12.3749, 0.002, True, 'FROM');
    PadOk('X3', '5', 'SD-CLK', 49.7000, 13.4749, 0.002, True, 'FROM');
    PadOk('X3', '6', 'GND', 49.7000, 14.5749, 0.002, True, 'FROM');
    PadOk('X3', '7', 'SD-DAT0', 49.7000, 15.6749, 0.002, True, 'FROM');
    PadOk('X3', '8', 'SD-DAT1', 49.7000, 16.7749, 0.002, True, 'FROM');
    PadOk('X3', 'G1', 'GND', 49.6850, 5.1949, 0.002, True, 'FROM');
    PadOk('X3', 'G2', 'GND', 49.2000, 17.8549, 0.002, True, 'FROM');
    PadOk('X3', 'G3', 'GND', 38.4350, 4.9749, 0.002, True, 'FROM');
    PadOk('X3', 'G4', 'GND', 38.4350, 17.9349, 0.002, True, 'FROM');
    PadOk('X3', 'A', '', 37.1600, 11.5499, 0.002, True, 'FROM');
    PadOk('X3', 'B', 'GND', 37.2350, 7.2849, 0.002, True, 'FROM');
    PadOk('C12', '1', 'GND', 35.3300, 7.2300, 0.002, True, 'FROM');
    PadOk('C12', '2', 'VCC3V3', 36.6300, 7.2300, 0.002, True, 'FROM');
    PadOk('C146', '1', 'VCC3V3', 34.4001, 17.9000, 0.002, True, 'FROM');
    PadOk('C146', '2', 'GND', 36.0999, 17.9000, 0.002, True, 'FROM');
    PadOk('C3', '1', 'GND', 36.9500, 10.7800, 0.002, True, 'FROM');
    PadOk('C3', '2', 'VCC3V3', 36.9500, 12.0800, 0.002, True, 'FROM');
    PadOk('C9', '1', 'GND', 30.5300, 7.2300, 0.002, True, 'FROM');
    PadOk('C9', '2', 'VCC3V3', 31.8300, 7.2300, 0.002, True, 'FROM');
    PadOk('R80', '1', 'VCC3V3', 40.8500, 3.1500, 0.002, True, 'FROM');
    PadOk('R80', '2', 'N$LD0B', 40.8500, 4.4500, 0.002, True, 'FROM');
    BodyOk('C12', 35.4800, 6.9800, 36.4800, 7.4800, 'FROM');
    BodyOk('C146', 34.2500, 17.2750, 36.2500, 18.5250, 'FROM');
    BodyOk('C3', 36.7000, 10.9300, 37.2000, 11.9300, 'FROM');
    BodyOk('C9', 30.6800, 6.9800, 31.6800, 7.4800, 'FROM');
    BodyOk('R80', 40.6000, 3.3000, 41.1000, 4.3000, 'FROM');
    If NPadOk <> 24 Then Fail('before: ' + IntToStr(NPadOk) + ' of 24 pads at their FROM places');
    EP := Nil;
    Cm := Brd.GetPcbComponentByRefDes('X3');
    If Cm <> Nil Then
    Begin
        It := Cm.GroupIterator_Create;
        It.AddFilter_ObjectSet(MkSet(ePadObject));
        P := It.FirstPCBObject;
        While P <> Nil Do
        Begin
            If P.Name = 'B' Then EP := P;
            P := It.NextPCBObject;
        End;
        Cm.GroupIterator_Destroy(It);
    End;
    If EP = Nil Then Fail('before: X3-B not found');
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing (PlaceX3MolexMX1): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Report);
        Exit;
    End;
    NPadOk := 0;

    { ---- changes ---- }
    PCBServer.PreProcess;
    Try
        Place('X3', 270.0, '1', 'G3', 49.6000, 9.0500, 38.3350, 4.9500);
        Place('C12', 0.0, '1', '2', 34.8200, 7.2300, 36.1200, 7.2300);
        Place('C146', 0.0, '1', '2', 34.1101, 17.9000, 35.8099, 17.9000);
        Place('C3', 180.0, '1', '2', 33.9400, 7.2300, 32.6400, 7.2300);
        Place('C9', 0.0, '1', '2', 30.4600, 7.2300, 31.7600, 7.2300);
        Place('R80', 180.0, '1', '2', 42.0500, 3.5000, 40.7500, 3.5000);
        EP.BeginModify;
        EP.Net := G;
        EP.EndModify;
        G.AddPCBObject(EP);
        TT.BeginModify;
        TT.Text := 'REV3';
        TT.EndModify;
        TT.GraphicallyInvalidate;
    Finally
        PCBServer.PostProcess;
    End;
    Brd.ViewManager_FullUpdate;

    { ---- re-measure: every pad (0.001 mm) with its net, X3 origin, bodies, names, text ---- }
    PadOk('X3', '1', 'SD-DAT2', 49.6000, 9.0500, 0.001, True, 'TO');
    PadOk('X3', '2', 'SD-DAT3', 49.6000, 10.1500, 0.001, True, 'TO');
    PadOk('X3', '3', 'SD-CMD', 49.6000, 11.2500, 0.001, True, 'TO');
    PadOk('X3', '4', 'VCC3V3', 49.6000, 12.3500, 0.001, True, 'TO');
    PadOk('X3', '5', 'SD-CLK', 49.6000, 13.4500, 0.001, True, 'TO');
    PadOk('X3', '6', 'GND', 49.6000, 14.5500, 0.001, True, 'TO');
    PadOk('X3', '7', 'SD-DAT0', 49.6000, 15.6500, 0.001, True, 'TO');
    PadOk('X3', '8', 'SD-DAT1', 49.6000, 16.7500, 0.001, True, 'TO');
    PadOk('X3', 'G1', 'GND', 49.5850, 5.1700, 0.001, True, 'TO');
    PadOk('X3', 'G2', 'GND', 49.1000, 17.8300, 0.001, True, 'TO');
    PadOk('X3', 'G3', 'GND', 38.3350, 4.9500, 0.001, True, 'TO');
    PadOk('X3', 'G4', 'GND', 38.3350, 17.9100, 0.001, True, 'TO');
    PadOk('X3', 'A', '', 37.0600, 11.5250, 0.001, True, 'TO');
    PadOk('X3', 'B', 'GND', 37.1350, 7.2600, 0.001, True, 'TO');
    PadOk('C12', '1', 'GND', 34.8200, 7.2300, 0.001, True, 'TO');
    PadOk('C12', '2', 'VCC3V3', 36.1200, 7.2300, 0.001, True, 'TO');
    PadOk('C146', '1', 'VCC3V3', 34.1101, 17.9000, 0.001, True, 'TO');
    PadOk('C146', '2', 'GND', 35.8099, 17.9000, 0.001, True, 'TO');
    PadOk('C3', '1', 'GND', 33.9400, 7.2300, 0.001, True, 'TO');
    PadOk('C3', '2', 'VCC3V3', 32.6400, 7.2300, 0.001, True, 'TO');
    PadOk('C9', '1', 'GND', 30.4600, 7.2300, 0.001, True, 'TO');
    PadOk('C9', '2', 'VCC3V3', 31.7600, 7.2300, 0.001, True, 'TO');
    PadOk('R80', '1', 'VCC3V3', 42.0500, 3.5000, 0.001, True, 'TO');
    PadOk('R80', '2', 'N$LD0B', 40.7500, 3.5000, 0.001, True, 'TO');
    If NPadOk <> 24 Then Fail('after: ' + IntToStr(NPadOk) + ' of 24 pads at their TO places');
    If Not CompAt('X3', 'MOLEX-503398-1892', 270.0, 43.9750, 11.4300, 0.002) Then Fail('after: X3 is not at (43.9750, 11.4300) rotation 270 on the Bottom');
    BodyOk('C12', 34.9700, 6.9800, 35.9700, 7.4800, 'TO');
    BodyOk('C146', 33.9600, 17.2750, 35.9600, 18.5250, 'TO');
    BodyOk('C3', 32.7900, 6.9800, 33.7900, 7.4800, 'TO');
    BodyOk('C9', 30.6100, 6.9800, 31.6100, 7.4800, 'TO');
    BodyOk('R80', 40.9000, 3.2500, 41.9000, 3.7500, 'TO');
    Hidden('X3');
    Hidden('C12');
    Hidden('C146');
    Hidden('C3');
    Hidden('C9');
    Hidden('R80');
    TX := FreeText('REV2', 5.4500, 12.2500, na, nall);
    If nall <> 0 Then Fail('after: text REV2 is still there');
    TX := FreeText('REV3', 5.4500, 12.2500, na, nall);
    If (na <> 1) Or (nall <> 1) Then TX := Nil;
    If TX = Nil Then
        Fail('after: text REV3 is not exactly once at (5.4500, 12.2500)')
    Else
    Begin
        If (Abs(CoordToMMs(TX.Size) - 0.8000) > 0.005) Or (Abs(CoordToMMs(TX.Width) - 0.1500) > 0.005) Then Fail('after: REV3 is not 0.80 / 0.15 mm');
        Info := Info + 'REV3 box ' + BoxStr(TX) + #13#10;
    End;
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE (PlaceX3MolexMX1): ' + IntToStr(NBad) + ' check(s) failed after the moves (' + IntToStr(NPadOk) + ' of 24 pads in place, ' +
            IntToStr(NDone) + ' of 6 parts moved). Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Report + Info)
    Else
        ShowMessage('SAVE (PlaceX3MolexMX1 OK): ' + IntToStr(NDone) + ' of 6 parts placed, ' + IntToStr(NPadOk) + ' of 24 pads within 0.001 mm on their nets; ' +
            'X3 origin (43.9750, 11.4300) rotation 270; X3-B on GND; silk REV3. Next: X3BodyMX1 (AsarX3Body_MX1.pas), then the copper. Do not save yet: save after Repour All, the connection rebuild and the DRC.' + #13#10 + Info);
End;

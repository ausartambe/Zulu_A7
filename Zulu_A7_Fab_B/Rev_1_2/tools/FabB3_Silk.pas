{ FabB3_Silk.pas -- GENERATED 2026-12-10 by tools/route/rev3/final/emit_rev3_scripts.py; do not edit by hand.
  Fab B Rev 3 silkscreen (spots verified by tools/route/rev3/silk/rev3_silk.py; rules 0.254 silk-silk and silk to exposed
  copper, every new spot also >= 0.26 to the mask OPENING; full-board result: 0 findings on the DRC metric):
   - title 'ZULU A7 2.2' (37.7000, 3.7700) -> 'ZULU A7' at (38.0000, 3.7700), 1.3 / 0.18 kept: clear of X4's moved outline and MP2
     (ink x 37.9100..46.7567, y 3.6800..5.1600; worst 0.37 to opening X4-MP2);
   - NEW Bottom Overlay 'REV 2.6', MIRRORED, 1.0 mm / 0.15 mm stroke font, anchor (57.3000, 15.9000) rot 0 (a mirrored text's ink
     runs -x from the anchor: x 50.5583..57.3750, y 15.8250..16.9750), in the clear lane between the FPGA decoupling rows, off every
     body (worst 1.225 to copper R91-1);
   - free 'LD6' label (36.8000, 20.0000) -> (37.1400, 19.6000), east of the moved LD6 in its row (worst 0.3149 to copper LD6-A);
   - LD6's cathode dot (an LD6-owned arc, r 0.10 / w 0.20) moved with LD6 onto U2-50: -> (33.7250, 19.9750), west of LD6-K on the
     LED axis, 0.3249 mm from K's copper and nearer K than any other pad;
   - U2's north-east corner L (two U2-owned tracks, (34.75, 19.15)-(35.10, 19.15) and (35.10, 18.80)-(35.10, 19.15))
     would print on R136-1's land: deleted (no trim keeps 0.254). U2 keeps three corners, its pin-1 tick and pin-1 dot;
   - checked, NOT moved: C19 (38.3032, 2.4110) is legal with X4 at +2.00 (worst 0.304); C7 / C20 where FabB3_X2Pads put them.
  RUN after FabB3_X2Pads, FabB3_Place (and the copper / body scripts). Refuses unless every item is found exactly once
  at its expected place and the parts are placed; the new text object is fully built (MirrorFlag first) before anything
  on the board changes. After: re-reads every edited object; a miss is DO NOT SAVE. Procedure Silk3. }

Var
    Brd    : IPCB_Board;
    Bad    : String;
    NBad   : Integer;
    NPadOk : Integer;
    Kill   : TInterfaceList;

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

Function OverlayTracks(Cm : IPCB_Component) : Integer;
Var
    GI : IPCB_GroupIterator;
    O  : IPCB_Track;
Begin
    Result := 0;
    GI := Cm.GroupIterator_Create;
    GI.AddFilter_ObjectSet(MkSet(eTrackObject));
    O := GI.FirstPCBObject;
    While O <> Nil Do
    Begin
        If O.Layer = eTopOverlay Then Result := Result + 1;
        O := GI.NextPCBObject;
    End;
    Cm.GroupIterator_Destroy(GI);
End;

{ U2-owned Top Overlay track with these ends (either order, 0.003 mm) -> Kill; Nm counts the matches }
Procedure TrkMatch(Cm : IPCB_Component; X1, Y1, X2, Y2 : Double; Var Nm : Integer);
Var
    GI : IPCB_GroupIterator;
    O  : IPCB_Track;
    a, b : Boolean;
Begin
    GI := Cm.GroupIterator_Create;
    GI.AddFilter_ObjectSet(MkSet(eTrackObject));
    O := GI.FirstPCBObject;
    While O <> Nil Do
    Begin
        If O.Layer = eTopOverlay Then
        Begin
            a := (Abs(MX(O.X1) - X1) < 0.003) And (Abs(MY(O.Y1) - Y1) < 0.003) And (Abs(MX(O.X2) - X2) < 0.003) And (Abs(MY(O.Y2) - Y2) < 0.003);
            b := (Abs(MX(O.X1) - X2) < 0.003) And (Abs(MY(O.Y1) - Y2) < 0.003) And (Abs(MX(O.X2) - X1) < 0.003) And (Abs(MY(O.Y2) - Y1) < 0.003);
            If a Or b Then
            Begin
                Kill.Add(O);
                Nm := Nm + 1;
            End;
        End;
        O := GI.NextPCBObject;
    End;
    Cm.GroupIterator_Destroy(GI);
End;

{ the single Top Overlay arc owned by Cm (Na = how many there are) }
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

Procedure Silk3;
Var
    Why : String;
    TT, TL, TC, TR, TX : IPCB_Text;
    U2, LD : IPCB_Component;
    A : IPCB_Arc;
    R : TCoordRect;
    i, nm, na, nall, n0 : Integer;
Begin
    Brd := GuardBoard('Silk3');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    NPadOk := 0;
    Kill := TInterfaceList.Create;
    { parts where FabB3_X2Pads / FabB3_Place put them }
    If Not PadOk('X2', '10', 'CHAN7', 26.6700, 24.1300, 0.002, Why) Then Fail('before: ' + Why);
    If Not PadOk('X2', '30', 'CHAN20', 26.6700, 1.2700, 0.002, Why) Then Fail('before: ' + Why);
    If Not CompOk('X4', 'JST-S2B-PH-SM4-TB', False, 0, 33.3900, 4.9000, 0.002, Why) Then Fail('before: ' + Why);
    If Not CompOk('LD6', 'LED0603', False, 180, 35.5000, 20.0000, 0.002, Why) Then Fail('before: ' + Why);
    If Not PadOk('R136', '1', 'VCC3V3', 35.3000, 19.1000, 0.002, Why) Then Fail('before: ' + Why);
    If Not PadOk('LD6', 'K', 'FT-RXTX-LED', 34.6999, 20.0000, 0.002, Why) Then Fail('before: ' + Why);
    { texts }
    TT := OneTextAt(eTopOverlay, 'ZULU A7 2.2', 37.7000, 3.7700, 0, 0.01, Why);
    If TT = Nil Then Fail('before: ' + Why)
    Else If (Abs(CoordToMMs(TT.Size) - 1.3) > 0.005) Or (Abs(CoordToMMs(TT.Width) - 0.18) > 0.005) Then Fail('before: title is not 1.3 / 0.18 mm');
    TX := FreeText(eTopOverlay, 'ZULU A7', 0, 0, 0, 0, na, nall);
    If nall <> 0 Then Fail('before: a free Top text ZULU A7 already exists');
    TL := OneTextAt(eTopOverlay, 'LD6', 36.8000, 20.0000, 0, 0.01, Why);
    If TL = Nil Then Fail('before: ' + Why);
    TX := FreeText(eBottomOverlay, 'REV 2.6', 0, 0, 0, 0, na, nall);
    If nall <> 0 Then Fail('before: a free Bottom text REV 2.6 already exists');
    If OneTextAt(eTopOverlay, 'C19', 38.3032, 2.4110, 0, 0.002, Why) = Nil Then Fail('before: ' + Why);
    If OneTextAt(eTopOverlay, 'C7', 26.1302, 22.1890, 0, 0.002, Why) = Nil Then Fail('before (FabB3_X2Pads first): ' + Why);
    If OneTextAt(eTopOverlay, 'C20', 25.7300, 2.4110, 0, 0.002, Why) = Nil Then Fail('before (FabB3_X2Pads first): ' + Why);
    { LD6 dot: one Top Overlay arc of LD6, where FabB3_Place moved it }
    LD := Brd.GetPcbComponentByRefDes('LD6');
    A := Nil;
    If LD <> Nil Then A := OwnArc(LD, na);
    If (A = Nil) Or (na <> 1) Then Fail('before: LD6 must own exactly one Top Overlay arc (its cathode dot)')
    Else If (Abs(MX(A.XCenter) - 33.7500) > 0.003) Or (Abs(MY(A.YCenter) - 19.4250) > 0.003) Or (Abs(CoordToMMs(A.Radius) - 0.1) > 0.002) Or
            (Abs(CoordToMMs(A.LineWidth) - 0.2) > 0.002) Then
        Fail('before: LD6 dot is at ' + FmtXY(MX(A.XCenter), MY(A.YCenter)) + ', expected (33.7500, 19.4250) (r 0.10, w 0.20)');
    { U2 north-east corner: exactly the two tracks, 9 U2 overlay tracks in all }
    U2 := Brd.GetPcbComponentByRefDes('U2');
    nm := 0;
    n0 := 0;
    If U2 = Nil Then Fail('before: U2 not found')
    Else
    Begin
        n0 := OverlayTracks(U2);
        If n0 <> 9 Then Fail('before: U2 owns ' + IntToStr(n0) + ' Top Overlay tracks, expected 9');
        TrkMatch(U2, 34.7500, 19.1500, 35.1000, 19.1500, nm);
        TrkMatch(U2, 35.1000, 18.8000, 35.1000, 19.1500, nm);
        If nm <> 2 Then Fail('before: found ' + IntToStr(nm) + ' of the 2 U2 north-east corner tracks');
    End;
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing (Silk3): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad);
        Kill.Free;
        Exit;
    End;

    { the new text is complete before the board is touched (MirrorFlag first: if that name were rejected, nothing changed) }
    TR := PCBServer.PCBObjectFactory(eTextObject, eNoDimension, eCreate_Default);
    TR.MirrorFlag := True;
    TR.Layer := eBottomOverlay;
    TR.Text := 'REV 2.6';
    TR.UseTTFonts := False;
    TR.Size := MMsToCoord(1.0000);
    TR.Width := MMsToCoord(0.1500);
    TR.Rotation := 0;
    TR.XLocation := Brd.XOrigin + MMsToCoord(57.3000);
    TR.YLocation := Brd.YOrigin + MMsToCoord(15.9000);

    PCBServer.PreProcess;
    Try
        Brd.AddPCBObject(TR);
        PCBServer.SendMessageToRobots(Brd.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, TR.I_ObjectAddress);
        TT.BeginModify;
        TT.Text := 'ZULU A7';
        TT.MoveToXY(Brd.XOrigin + MMsToCoord(38.0000), Brd.YOrigin + MMsToCoord(3.7700));
        TT.EndModify;
        TT.GraphicallyInvalidate;
        TL.BeginModify;
        TL.MoveToXY(Brd.XOrigin + MMsToCoord(37.1400), Brd.YOrigin + MMsToCoord(19.6000));
        TL.EndModify;
        TL.GraphicallyInvalidate;
        A.BeginModify;
        A.XCenter := Brd.XOrigin + MMsToCoord(33.7250);
        A.YCenter := Brd.YOrigin + MMsToCoord(19.9750);
        A.EndModify;
        A.GraphicallyInvalidate;
        For i := 0 To Kill.Count - 1 Do
        Begin
            U2.RemovePCBObject(Kill.Items[i]);
            Brd.RemovePCBObject(Kill.Items[i]);
        End;
    Finally
        PCBServer.PostProcess;
    End;
    Brd.ViewManager_FullUpdate;

    { re-read }
    If OneTextAt(eTopOverlay, 'ZULU A7', 38.0000, 3.7700, 0, 0.002, Why) = Nil Then Fail('after: ' + Why);
    TX := FreeText(eTopOverlay, 'ZULU A7 2.2', 0, 0, 0, 0, na, nall);
    If nall <> 0 Then Fail('after: the old title text is still there');
    If OneTextAt(eTopOverlay, 'LD6', 37.1400, 19.6000, 0, 0.002, Why) = Nil Then Fail('after: ' + Why);
    TC := OneTextAt(eBottomOverlay, 'REV 2.6', 57.3000, 15.9000, 0, 0.002, Why);
    If TC = Nil Then Fail('after: ' + Why)
    Else
    Begin
        If Not TC.MirrorFlag Then Fail('after: REV 2.6 is not mirrored');
        R := TC.BoundingRectangle;
        If (Abs(MX(R.Right) - 57.3750) > 0.15) Or (Abs(MX(R.Left) - 50.5583) > 0.40) Then
            Fail('after: REV 2.6 box is ' + BoxStr(TC) + '; the plan has the ink at x 50.5583..57.3750 (mirrored text runs -x from ' +
                 'the anchor). Check it on screen before saving.');
    End;
    If (Abs(MX(A.XCenter) - 33.7250) > 0.001) Or (Abs(MY(A.YCenter) - 19.9750) > 0.001) Then Fail('after: LD6 dot is at ' + FmtXY(MX(A.XCenter), MY(A.YCenter)));
    If OverlayTracks(U2) <> 7 Then Fail('after: U2 owns ' + IntToStr(OverlayTracks(U2)) + ' Top Overlay tracks, expected 7');
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE: ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad)
    Else
        ShowMessage('Silk3 OK: title ZULU A7 ' + BoxStr(TT) + '; REV 2.6 (Bottom, mirrored) ' + BoxStr(TC) + '; LD6 label ' +
            BoxStr(TL) + '; LD6 dot ' + FmtXY(MX(A.XCenter), MY(A.YCenter)) + '; U2 NE corner removed (' + IntToStr(Kill.Count) +
            ' tracks). Planned ink: title 37.9100 3.6800 46.7567 5.1600; REV 50.5583 15.8250 57.3750 16.9750; LD6 37.0650 19.5250 39.3483 20.4750. Next: Repour All, FabB3_RebuildConn, save.');
    Kill.Free;
End;

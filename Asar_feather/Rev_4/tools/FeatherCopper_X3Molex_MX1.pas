{ FeatherCopper_X3Molex_MX1.pas -- GENERATED 2026-12-16 by tools/route/x3_molex/altium/emit_copper.py from plan final; do not edit by hand.
  Run CopperX3MolexMX1 after PlaceX3MolexMX1 and X3BodyMX1. Removes 114 tracks and 46 vias, then places 55 tracks and 56 vias
  on 13 nets. Copper tracks 4803 -> 4744, vias 1799 -> 1809. No part moves here.
  Refuses with NOTHING changed unless Rev_3 asar_feather.PcbDoc is focused, the parts are placed, every net exists, the
  board holds exactly 4803 copper tracks and 1799 vias, each object to remove is found exactly once (net, layer or span,
  width or size and hole, ends either way round or centre, 0.002 mm) and none of the new objects is there yet.
  Afterwards it counts again: totals, no removed object left, every new object exactly once. DO NOT SAVE, or an Altium
  script-error box: a half-ripped board may be in memory; close the PcbDoc WITHOUT saving and reopen it.
  The lasers save as plain blind vias until tools/mark_microvias.py marks them in the closed file. }

Var
    Brd : IPCB_Board;
    Report : String;
    NBad, NPadOk : Integer;
    NTrk, NVia, NRemT, NRemV, NAddT, NAddV, NDup : Integer;
    Seen : String;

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

{ empty when PlaceX3MolexMX1 has run: X3 at its final origin and every moved part on its TO pads (0.002 mm) }
Function NotPlaced : String;
Var
    ok, want : Integer;
Begin
    Result := '';
    NPadOk := 0;
    If Not CompAt('X3', 'MOLEX-503398-1892', 270.0, 43.9750, 11.4300, 0.002) Then Result := 'X3 is not the MOLEX-503398-1892 at (43.9750, 11.4300) rotation 270 on the Bottom';
    PadOk('C12', '1', 'GND', 34.8200, 7.2300, 0.002, True, 'placed');
    PadOk('C12', '2', 'VCC3V3', 36.1200, 7.2300, 0.002, True, 'placed');
    PadOk('C146', '1', 'VCC3V3', 34.1101, 17.9000, 0.002, True, 'placed');
    PadOk('C146', '2', 'GND', 35.8099, 17.9000, 0.002, True, 'placed');
    PadOk('C3', '1', 'GND', 33.9400, 7.2300, 0.002, True, 'placed');
    PadOk('C3', '2', 'VCC3V3', 32.6400, 7.2300, 0.002, True, 'placed');
    PadOk('C9', '1', 'GND', 30.4600, 7.2300, 0.002, True, 'placed');
    PadOk('C9', '2', 'VCC3V3', 31.7600, 7.2300, 0.002, True, 'placed');
    PadOk('R80', '1', 'VCC3V3', 42.0500, 3.5000, 0.002, True, 'placed');
    PadOk('R80', '2', 'N$LD0B', 40.7500, 3.5000, 0.002, True, 'placed');
    ok := NPadOk;
    want := 10;
    If ok <> want Then Result := Result + ' ' + IntToStr(ok) + ' of ' + IntToStr(want) + ' pads of the moved parts (C12 C146 C3 C9 R80) are in place';
    If Result <> '' Then Result := Result + '; run PlaceX3MolexMX1 (AsarX3Place_MX1.pas) first';
End;

Procedure V(N : IPCB_Net; X, Y, S, H : Double; Lo, Hi : TLayer);
Var
    O : IPCB_Via;
Begin
    O := PCBServer.PCBObjectFactory(eViaObject, eNoDimension, eCreate_Default);
    O.X := Brd.XOrigin + MMsToCoord(X); O.Y := Brd.YOrigin + MMsToCoord(Y);
    O.Size := MMsToCoord(S); O.HoleSize := MMsToCoord(H);
    O.LowLayer := Lo; O.HighLayer := Hi;
    O.Net := N; Brd.AddPCBObject(O); N.AddPCBObject(O);
End;

Procedure T(N : IPCB_Net; L : TLayer; W, X1, Y1, X2, Y2 : Double);
Var
    O : IPCB_Track;
Begin
    O := PCBServer.PCBObjectFactory(eTrackObject, eNoDimension, eCreate_Default);
    O.X1 := Brd.XOrigin + MMsToCoord(X1); O.Y1 := Brd.YOrigin + MMsToCoord(Y1);
    O.X2 := Brd.XOrigin + MMsToCoord(X2); O.Y2 := Brd.YOrigin + MMsToCoord(Y2);
    O.Layer := L; O.Width := MMsToCoord(W); O.Net := N; Brd.AddPCBObject(O);
End;

Function IsCopper(L : TLayer) : Boolean;
Begin
    Result := (L = eTopLayer) Or (L = eMidLayer3) Or (L = eMidLayer1) Or (L = eMidLayer2) Or (L = eMidLayer4) Or (L = eBottomLayer);
End;

{ within 0.002 mm }
Function Eq(A, B : Double) : Boolean;
Begin
    Result := Abs(A - B) < 0.002;
End;

{ the four ends of a track, either way round }
Function Ends(a1, b1, a2, b2, x1, y1, x2, y2 : Double) : Boolean;
Begin
    Result := (Eq(a1, x1) And Eq(b1, y1) And Eq(a2, x2) And Eq(b2, y2)) Or (Eq(a1, x2) And Eq(b1, y2) And Eq(a2, x1) And Eq(b2, y1));
End;

{ plan key of a board track: 1..114 to remove, 10001.. to add, 0 neither }
Function TrkKey(K : IPCB_Track) : Integer;
Var
    nm : String;
    a1, b1, a2, b2, w : Double;
Begin
    Result := 0;
    If K.Net = Nil Then Exit;
    nm := K.Net.Name;
    a1 := CoordToMMs(K.X1 - Brd.XOrigin); b1 := CoordToMMs(K.Y1 - Brd.YOrigin);
    a2 := CoordToMMs(K.X2 - Brd.XOrigin); b2 := CoordToMMs(K.Y2 - Brd.YOrigin);
    w := CoordToMMs(K.Width);
    If nm = 'SD-DAT2' Then
    Begin
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 32.6250, 19.8250, 35.2528, 17.1972) Then Result := 1;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 35.2500, 17.2000, 35.4500, 17.0750) Then Result := 2;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 35.4500, 17.0750, 35.6750, 16.8500) Then Result := 3;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 35.6750, 16.8500, 35.7000, 16.7750) Then Result := 4;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 35.6993, 16.7757, 36.1750, 16.3000) Then Result := 5;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 36.1750, 16.3000, 38.3000, 16.3250) Then Result := 6;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 38.3000, 16.3250, 38.3250, 16.3250) Then Result := 7;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 38.3250, 16.3250, 38.3500, 16.3500) Then Result := 8;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 38.3500, 16.3500, 38.5500, 16.3500) Then Result := 9;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 38.5500, 16.3500, 38.5750, 16.3250) Then Result := 10;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 38.5750, 16.3250, 38.6000, 16.3250) Then Result := 11;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 38.6000, 16.3250, 40.2750, 14.6500) Then Result := 12;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 40.2750, 14.6500, 40.5000, 14.6500) Then Result := 13;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 40.5000, 14.6500, 45.3250, 9.8250) Then Result := 14;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 45.3250, 9.8250, 48.7500, 8.2750) Then Result := 15;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 32.6250, 19.8250, 33.8500, 18.6000) Then Result := 10032;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 33.8500, 18.6000, 34.3000, 18.6000) Then Result := 10033;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 34.3000, 18.6000, 35.3500, 19.6500) Then Result := 10034;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 35.3500, 19.6500, 38.6000, 19.6500) Then Result := 10035;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 38.6000, 19.6500, 49.2000, 9.0500) Then Result := 10036;
    End;
    If nm = 'SD-DAT3' Then
    Begin
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 34.0750, 18.9000, 36.4250, 16.5500) Then Result := 16;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 36.4250, 16.5500, 38.6250, 16.5500) Then Result := 17;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 38.6250, 16.5500, 38.6500, 16.5250) Then Result := 18;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 38.6500, 16.5250, 38.6750, 16.5250) Then Result := 19;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 38.6750, 16.5250, 38.7250, 16.5000) Then Result := 20;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 38.7250, 16.5000, 40.3750, 14.8500) Then Result := 21;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 40.3750, 14.8500, 40.5750, 14.8500) Then Result := 22;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 40.5750, 14.8500, 40.6000, 14.8250) Then Result := 23;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 40.6000, 14.8250, 40.6250, 14.8250) Then Result := 24;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 40.6250, 14.8250, 43.8500, 11.6000) Then Result := 25;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 43.8500, 11.6000, 43.8750, 11.6000) Then Result := 26;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 43.8750, 11.6000, 48.7500, 9.3750) Then Result := 27;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 34.0750, 18.9000, 35.0500, 19.8750) Then Result := 10037;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 35.0500, 19.8750, 39.4750, 19.8750) Then Result := 10038;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 39.4750, 19.8750, 49.2000, 10.1500) Then Result := 10039;
    End;
    If nm = 'SD-CMD' Then
    Begin
        If (K.Layer = eMidLayer1) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 48.1000, 10.1250, 48.7500, 10.4250) Then Result := 28;
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 36.1500, 12.6750, 37.5500, 12.6750) Then Result := 59;
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 37.5500, 12.6750, 37.5750, 12.6500) Then Result := 60;
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 37.5750, 12.6500, 37.6000, 12.6500) Then Result := 61;
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 37.6000, 12.6500, 37.6250, 12.6250) Then Result := 62;
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 37.6250, 12.6250, 37.6500, 12.6250) Then Result := 63;
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 36.1500, 12.6750, 36.5950, 12.6750) Then Result := 10019;
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 36.5950, 12.6750, 36.9500, 12.3200) Then Result := 10020;
        If (K.Layer = eMidLayer1) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 36.9500, 12.3200, 37.3450, 12.3200) Then Result := 10021;
        If (K.Layer = eMidLayer1) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 37.3450, 12.3200, 37.6450, 12.6200) Then Result := 10022;
        If (K.Layer = eMidLayer1) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 48.1000, 10.1250, 49.2000, 11.2250) Then Result := 10023;
    End;
    If nm = 'SD-CLK' Then
    Begin
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 48.6750, 7.9500, 48.9250, 7.9500) Then Result := 29;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 48.9250, 7.9500, 48.9750, 7.9750) Then Result := 30;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 48.9750, 7.9750, 49.0750, 8.0750) Then Result := 31;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 49.0750, 8.0750, 49.0750, 8.1000) Then Result := 32;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 49.0750, 8.1000, 49.1000, 8.1250) Then Result := 33;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 49.1000, 8.1250, 49.1000, 11.9500) Then Result := 34;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 48.8000, 12.6000, 49.1000, 11.9500) Then Result := 35;
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 36.5750, 8.2500, 36.7500, 8.4250) Then Result := 81;
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 36.7500, 8.4250, 36.7500, 9.0500) Then Result := 82;
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 36.7500, 9.0500, 37.3000, 9.6000) Then Result := 83;
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 37.2750, 9.5750, 38.6250, 8.2250) Then Result := 84;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 48.6750, 7.9500, 49.3500, 7.9500) Then Result := 10011;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 49.3500, 7.9500, 49.5500, 8.1500) Then Result := 10012;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 49.5500, 8.1500, 49.5500, 13.1000) Then Result := 10013;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 49.5500, 13.1000, 49.2000, 13.4500) Then Result := 10014;
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 36.5750, 8.2500, 36.5750, 8.5000) Then Result := 10015;
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 36.5750, 8.5000, 36.9750, 8.9000) Then Result := 10016;
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 36.9750, 8.9000, 37.9500, 8.9000) Then Result := 10017;
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 37.9500, 8.9000, 38.6250, 8.2250) Then Result := 10018;
    End;
    If nm = 'SD-DAT0' Then
    Begin
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 49.0000, 7.7500, 49.0500, 7.7750) Then Result := 36;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 49.0500, 7.7750, 49.0750, 7.8000) Then Result := 37;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 49.0750, 7.8000, 49.1000, 7.8000) Then Result := 38;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 49.1000, 7.8000, 49.2500, 7.9500) Then Result := 39;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 49.2500, 7.9500, 49.2500, 7.9750) Then Result := 40;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 49.2500, 7.9750, 49.2750, 8.0000) Then Result := 41;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 49.2750, 8.0000, 49.3000, 8.0500) Then Result := 42;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 49.3000, 8.0500, 49.3000, 13.7250) Then Result := 43;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 48.8000, 14.8000, 49.3000, 13.7250) Then Result := 44;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 49.0000, 7.7500, 49.6000, 7.7500) Then Result := 10024;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 49.6000, 7.7500, 49.8500, 8.0000) Then Result := 10025;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 49.8500, 8.0000, 49.8500, 15.0000) Then Result := 10026;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 49.8500, 15.0000, 49.2000, 15.6500) Then Result := 10027;
    End;
    If nm = 'SD-DAT1' Then
    Begin
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 49.0750, 7.5500, 49.1000, 7.5750) Then Result := 45;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 49.1000, 7.5750, 49.1250, 7.5750) Then Result := 46;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 49.1250, 7.5750, 49.1500, 7.6000) Then Result := 47;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 49.1500, 7.6000, 49.1750, 7.6000) Then Result := 48;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 49.1750, 7.6000, 49.2250, 7.6250) Then Result := 49;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 49.2250, 7.6250, 49.4250, 7.8250) Then Result := 50;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 49.4250, 7.8250, 49.4250, 7.8500) Then Result := 51;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 49.4250, 7.8500, 49.4500, 7.8750) Then Result := 52;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 49.4500, 7.8750, 49.4500, 7.9000) Then Result := 53;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 49.4500, 7.9000, 49.4750, 7.9250) Then Result := 54;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 49.4750, 7.9250, 49.4750, 7.9500) Then Result := 55;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 49.4750, 7.9500, 49.5000, 7.9750) Then Result := 56;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 49.5000, 7.9750, 49.5000, 14.3750) Then Result := 57;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 48.8000, 15.9000, 49.5000, 14.3750) Then Result := 58;
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 36.5000, 6.6000, 37.7500, 6.6250) Then Result := 111;
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 37.7500, 6.6250, 37.7750, 6.6250) Then Result := 112;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 37.7750, 6.6250, 39.8750, 7.5500) Then Result := 113;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 49.0750, 7.5500, 49.9000, 7.5500) Then Result := 10028;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 49.9000, 7.5500, 50.1500, 7.8000) Then Result := 10029;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 50.1500, 7.8000, 50.1500, 15.8000) Then Result := 10030;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 50.1500, 15.8000, 49.2000, 16.7500) Then Result := 10031;
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 36.5000, 6.6000, 36.6500, 6.5500) Then Result := 10050;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 36.6500, 6.5500, 37.2000, 6.5500) Then Result := 10051;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 37.2000, 6.5500, 38.2000, 7.5500) Then Result := 10052;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 38.2000, 7.5500, 39.8750, 7.5500) Then Result := 10053;
    End;
    If nm = 'A10' Then
    Begin
        If (K.Layer = eBottomLayer) And Eq(w, 0.1000) And Ends(a1, b1, a2, b2, 33.5000, 17.2000, 33.5000, 18.0000) Then Result := 64;
        If (K.Layer = eBottomLayer) And Eq(w, 0.1000) And Ends(a1, b1, a2, b2, 33.5000, 17.2000, 33.7250, 16.9750) Then Result := 65;
        If (K.Layer = eBottomLayer) And Eq(w, 0.1000) And Ends(a1, b1, a2, b2, 33.7250, 16.9750, 34.4500, 16.9500) Then Result := 66;
        If (K.Layer = eBottomLayer) And Eq(w, 0.1000) And Ends(a1, b1, a2, b2, 34.4500, 16.9500, 34.8720, 16.9289) Then Result := 67;
        If (K.Layer = eBottomLayer) And Eq(w, 0.1000) And Ends(a1, b1, a2, b2, 34.8750, 16.9250, 35.0250, 16.9250) Then Result := 68;
        If (K.Layer = eBottomLayer) And Eq(w, 0.1000) And Ends(a1, b1, a2, b2, 35.0250, 16.9250, 35.2000, 17.1000) Then Result := 69;
        If (K.Layer = eBottomLayer) And Eq(w, 0.1000) And Ends(a1, b1, a2, b2, 35.2000, 17.1000, 35.2500, 18.7250) Then Result := 70;
        If (K.Layer = eMidLayer2) And Eq(w, 0.1000) And Ends(a1, b1, a2, b2, 35.2500, 18.6500, 35.2500, 18.7250) Then Result := 71;
        If (K.Layer = eMidLayer2) And Eq(w, 0.1000) And Ends(a1, b1, a2, b2, 35.2500, 18.6500, 35.9000, 18.0000) Then Result := 72;
        If (K.Layer = eMidLayer2) And Eq(w, 0.1000) And Ends(a1, b1, a2, b2, 35.9000, 17.9750, 35.9000, 18.0000) Then Result := 73;
        If (K.Layer = eMidLayer2) And Eq(w, 0.1000) And Ends(a1, b1, a2, b2, 35.9000, 17.9750, 35.9250, 17.9500) Then Result := 74;
        If (K.Layer = eMidLayer2) And Eq(w, 0.1000) And Ends(a1, b1, a2, b2, 35.9250, 17.9500, 36.5250, 16.9000) Then Result := 75;
        If (K.Layer = eBottomLayer) And Eq(w, 0.1000) And Ends(a1, b1, a2, b2, 36.5250, 16.7250, 36.5250, 16.9000) Then Result := 76;
        If (K.Layer = eBottomLayer) And Eq(w, 0.1000) And Ends(a1, b1, a2, b2, 36.5081, 16.7258, 36.7750, 16.7000) Then Result := 77;
        If (K.Layer = eBottomLayer) And Eq(w, 0.1000) And Ends(a1, b1, a2, b2, 36.7750, 16.7000, 36.8000, 16.6750) Then Result := 78;
        If (K.Layer = eBottomLayer) And Eq(w, 0.1000) And Ends(a1, b1, a2, b2, 36.8000, 16.6750, 36.8250, 16.6750) Then Result := 79;
        If (K.Layer = eBottomLayer) And Eq(w, 0.1000) And Ends(a1, b1, a2, b2, 36.8250, 16.6750, 38.0750, 15.4250) Then Result := 80;
        If (K.Layer = eMidLayer2) And Eq(w, 0.1000) And Ends(a1, b1, a2, b2, 33.5000, 18.0000, 35.5000, 18.0000) Then Result := 10001;
        If (K.Layer = eMidLayer2) And Eq(w, 0.1000) And Ends(a1, b1, a2, b2, 35.5000, 18.0000, 38.0750, 15.4250) Then Result := 10002;
    End;
    If nm = 'GND' Then
    Begin
        If (K.Layer = eBottomLayer) And Eq(w, 0.2000) And Ends(a1, b1, a2, b2, 48.2750, 6.5500, 48.6000, 6.5050) Then Result := 85;
        If (K.Layer = eBottomLayer) And Eq(w, 0.2000) And Ends(a1, b1, a2, b2, 40.0750, 5.3000, 40.4001, 5.3000) Then Result := 86;
        If (K.Layer = eBottomLayer) And Eq(w, 0.2000) And Ends(a1, b1, a2, b2, 41.5750, 16.7250, 41.5750, 17.0549) Then Result := 87;
        If (K.Layer = eBottomLayer) And Eq(w, 0.2000) And Ends(a1, b1, a2, b2, 50.0002, 17.7549, 50.1750, 18.0500) Then Result := 88;
        If (K.Layer = eBottomLayer) And Eq(w, 0.2000) And Ends(a1, b1, a2, b2, 48.2750, 14.1250, 48.5999, 14.0549) Then Result := 89;
        If (K.Layer = eBottomLayer) And Eq(w, 0.2000) And Ends(a1, b1, a2, b2, 36.0799, 5.4800, 36.7000, 5.3250) Then Result := 90;
        If (K.Layer = eMidLayer2) And Eq(w, 0.2500) And Ends(a1, b1, a2, b2, 36.4228, 18.7043, 36.5999, 18.3500) Then Result := 91;
        If (K.Layer = eBottomLayer) And Eq(w, 0.2000) And Ends(a1, b1, a2, b2, 37.2950, 11.0300, 37.2950, 11.3850) Then Result := 92;
        If (K.Layer = eBottomLayer) And Eq(w, 0.2000) And Ends(a1, b1, a2, b2, 36.1500, 11.0300, 36.4900, 11.3850) Then Result := 93;
        If (K.Layer = eBottomLayer) And Eq(w, 0.2000) And Ends(a1, b1, a2, b2, 36.4900, 11.3850, 36.6000, 11.0300) Then Result := 94;
        If (K.Layer = eMidLayer4) And Eq(w, 0.2000) And Ends(a1, b1, a2, b2, 37.2000, 10.9800, 37.2950, 11.3850) Then Result := 95;
        If (K.Layer = eMidLayer4) And Eq(w, 0.2000) And Ends(a1, b1, a2, b2, 36.1250, 11.0050, 36.4900, 11.3850) Then Result := 96;
        If (K.Layer = eBottomLayer) And Eq(w, 0.2000) And Ends(a1, b1, a2, b2, 48.7000, 14.5500, 49.1500, 14.5500) Then Result := 10003;
        If (K.Layer = eBottomLayer) And Eq(w, 0.2000) And Ends(a1, b1, a2, b2, 48.8000, 6.0200, 48.8000, 5.6400) Then Result := 10004;
        If (K.Layer = eBottomLayer) And Eq(w, 0.2000) And Ends(a1, b1, a2, b2, 48.6000, 16.3000, 48.6000, 17.5000) Then Result := 10005;
        If (K.Layer = eBottomLayer) And Eq(w, 0.2000) And Ends(a1, b1, a2, b2, 39.6500, 5.6000, 39.6500, 5.2000) Then Result := 10006;
        If (K.Layer = eBottomLayer) And Eq(w, 0.2000) And Ends(a1, b1, a2, b2, 40.1500, 18.6500, 39.7500, 18.2500) Then Result := 10007;
        If (K.Layer = eBottomLayer) And Eq(w, 0.2000) And Ends(a1, b1, a2, b2, 39.7500, 18.2500, 39.7500, 18.1000) Then Result := 10008;
        If (K.Layer = eBottomLayer) And Eq(w, 0.2000) And Ends(a1, b1, a2, b2, 36.7400, 5.5600, 36.0800, 5.5600) Then Result := 10009;
        If (K.Layer = eMidLayer2) And Eq(w, 0.2500) And Ends(a1, b1, a2, b2, 36.3000, 18.3200, 36.4228, 18.7043) Then Result := 10010;
        If (K.Layer = eMidLayer2) And Eq(w, 0.2500) And Ends(a1, b1, a2, b2, 36.0900, 10.9850, 36.2000, 10.9850) Then Result := 10040;
        If (K.Layer = eMidLayer2) And Eq(w, 0.2500) And Ends(a1, b1, a2, b2, 36.2000, 10.9850, 36.6000, 11.3850) Then Result := 10041;
    End;
    If nm = 'CHAN-CLK' Then
    Begin
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 36.9500, 8.1000, 36.9500, 8.2500) Then Result := 97;
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 36.9500, 8.1000, 37.5500, 7.5000) Then Result := 98;
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 37.5500, 7.5000, 38.9000, 7.5000) Then Result := 99;
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 38.9000, 7.5000, 39.0250, 7.3750) Then Result := 100;
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 39.0250, 7.3750, 39.3750, 7.3750) Then Result := 101;
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 39.3750, 7.3750, 39.4500, 7.3000) Then Result := 102;
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 39.4500, 7.3000, 39.9250, 7.3250) Then Result := 103;
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 39.9250, 7.3250, 40.3000, 7.3250) Then Result := 104;
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 40.3000, 7.3250, 40.9750, 6.6500) Then Result := 105;
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 40.9750, 6.6500, 41.1500, 6.6500) Then Result := 106;
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 41.1500, 6.6500, 41.8250, 6.0000) Then Result := 107;
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 41.8250, 6.0000, 42.7750, 5.0500) Then Result := 108;
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 42.7750, 5.0500, 44.2000, 1.9000) Then Result := 109;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 30.4250, 7.8750, 36.9500, 8.2500) Then Result := 110;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 30.4250, 7.8750, 35.4000, 7.8750) Then Result := 10042;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 35.4000, 7.8750, 35.7450, 8.2200) Then Result := 10043;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 35.7450, 8.2200, 36.8600, 8.2200) Then Result := 10044;
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 36.8600, 8.2200, 37.1000, 7.9800) Then Result := 10045;
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 37.1000, 7.9800, 37.9500, 7.9800) Then Result := 10046;
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 37.9500, 7.9800, 38.8300, 7.1000) Then Result := 10047;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 38.8300, 7.1000, 44.4500, 1.4800) Then Result := 10048;
        If (K.Layer = eMidLayer2) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 44.4500, 1.4800, 44.4500, 1.2700) Then Result := 10049;
    End;
    If nm = 'N$LD0B' Then
    Begin
        If (K.Layer = eBottomLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 40.0750, 4.5500, 40.8500, 4.5500) Then Result := 114;
        If (K.Layer = eTopLayer) And Eq(w, 0.0762) And Ends(a1, b1, a2, b2, 40.0750, 4.5500, 40.0750, 4.3000) Then Result := 10054;
        If (K.Layer = eBottomLayer) And Eq(w, 0.1000) And Ends(a1, b1, a2, b2, 40.0750, 4.3000, 40.6250, 3.7500) Then Result := 10055;
    End;
End;

{ plan key of a board via: 1..46 to remove, 10001.. to add, 0 neither; LowLayer is the upper layer of the span }
Function ViaKey(K : IPCB_Via) : Integer;
Var
    nm : String;
    x, y, s, h : Double;
Begin
    Result := 0;
    If K.Net = Nil Then Exit;
    nm := K.Net.Name;
    x := CoordToMMs(K.X - Brd.XOrigin); y := CoordToMMs(K.Y - Brd.YOrigin);
    s := CoordToMMs(K.Size); h := CoordToMMs(K.HoleSize);
    If nm = 'SD-DAT2' Then
    Begin
        If Eq(x, 48.8000) And Eq(y, 8.2550) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer2) And (K.HighLayer = eMidLayer4) Then Result := 1;
        If Eq(x, 48.8000) And Eq(y, 8.2550) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 2;
        If Eq(x, 49.2000) And Eq(y, 9.0500) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer2) And (K.HighLayer = eMidLayer4) Then Result := 10030;
        If Eq(x, 49.2000) And Eq(y, 9.0500) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 10031;
    End;
    If nm = 'SD-DAT3' Then
    Begin
        If Eq(x, 48.8000) And Eq(y, 9.3548) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer2) And (K.HighLayer = eMidLayer4) Then Result := 3;
        If Eq(x, 48.8000) And Eq(y, 9.3548) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 4;
        If Eq(x, 49.2000) And Eq(y, 10.1500) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer2) And (K.HighLayer = eMidLayer4) Then Result := 10032;
        If Eq(x, 49.2000) And Eq(y, 10.1500) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 10033;
    End;
    If nm = 'SD-CMD' Then
    Begin
        If Eq(x, 48.8000) And Eq(y, 10.4549) And Eq(s, 0.2700) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer1) And (K.HighLayer = eMidLayer2) Then Result := 5;
        If Eq(x, 48.8000) And Eq(y, 10.4549) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer2) And (K.HighLayer = eMidLayer4) Then Result := 6;
        If Eq(x, 48.8000) And Eq(y, 10.4549) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 7;
        If Eq(x, 37.6450) And Eq(y, 12.6200) And Eq(s, 0.2700) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer1) And (K.HighLayer = eMidLayer2) Then Result := 15;
        If Eq(x, 37.6450) And Eq(y, 12.6200) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer2) And (K.HighLayer = eMidLayer4) Then Result := 16;
        If Eq(x, 37.6450) And Eq(y, 12.6200) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 17;
        If Eq(x, 36.9500) And Eq(y, 12.3200) And Eq(s, 0.2700) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer1) And (K.HighLayer = eMidLayer2) Then Result := 10020;
        If Eq(x, 36.9500) And Eq(y, 12.3200) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer2) And (K.HighLayer = eMidLayer4) Then Result := 10021;
        If Eq(x, 36.9500) And Eq(y, 12.3200) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 10022;
        If Eq(x, 49.2000) And Eq(y, 11.2250) And Eq(s, 0.2700) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer1) And (K.HighLayer = eMidLayer2) Then Result := 10023;
        If Eq(x, 49.2000) And Eq(y, 11.2250) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer2) And (K.HighLayer = eMidLayer4) Then Result := 10024;
        If Eq(x, 49.2000) And Eq(y, 11.2250) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 10025;
    End;
    If nm = 'SD-CLK' Then
    Begin
        If Eq(x, 48.8000) And Eq(y, 12.6548) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer2) And (K.HighLayer = eMidLayer4) Then Result := 8;
        If Eq(x, 48.8000) And Eq(y, 12.6548) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 9;
        If Eq(x, 49.2000) And Eq(y, 13.4500) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer2) And (K.HighLayer = eMidLayer4) Then Result := 10018;
        If Eq(x, 49.2000) And Eq(y, 13.4500) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 10019;
    End;
    If nm = 'SD-DAT0' Then
    Begin
        If Eq(x, 48.8000) And Eq(y, 14.8550) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer2) And (K.HighLayer = eMidLayer4) Then Result := 10;
        If Eq(x, 48.8000) And Eq(y, 14.8550) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 11;
        If Eq(x, 49.2000) And Eq(y, 15.6500) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer2) And (K.HighLayer = eMidLayer4) Then Result := 10026;
        If Eq(x, 49.2000) And Eq(y, 15.6500) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 10027;
    End;
    If nm = 'SD-DAT1' Then
    Begin
        If Eq(x, 48.8000) And Eq(y, 15.9550) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer2) And (K.HighLayer = eMidLayer4) Then Result := 12;
        If Eq(x, 48.8000) And Eq(y, 15.9550) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 13;
        If Eq(x, 37.7750) And Eq(y, 6.6250) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 44;
        If Eq(x, 37.7750) And Eq(y, 6.6250) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer2) And (K.HighLayer = eMidLayer4) Then Result := 45;
        If Eq(x, 49.2000) And Eq(y, 16.7500) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer2) And (K.HighLayer = eMidLayer4) Then Result := 10028;
        If Eq(x, 49.2000) And Eq(y, 16.7500) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 10029;
        If Eq(x, 36.6500) And Eq(y, 6.5500) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer2) And (K.HighLayer = eMidLayer4) Then Result := 10049;
        If Eq(x, 36.6500) And Eq(y, 6.5500) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 10050;
    End;
    If nm = 'VCC3V3' Then
    Begin
        If Eq(x, 49.4250) And Eq(y, 11.5550) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 14;
        If Eq(x, 36.6000) And Eq(y, 11.8000) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 33;
        If Eq(x, 33.9000) And Eq(y, 17.3000) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 34;
        If Eq(x, 40.8500) And Eq(y, 3.1500) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 35;
        If Eq(x, 49.6000) And Eq(y, 12.3500) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 10034;
        If Eq(x, 33.6100) And Eq(y, 17.3000) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 10035;
        If Eq(x, 32.5000) And Eq(y, 6.9500) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 10040;
        If Eq(x, 42.0500) And Eq(y, 3.5000) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 10056;
    End;
    If nm = 'A10' Then
    Begin
        If Eq(x, 33.5000) And Eq(y, 18.0000) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer2) And (K.HighLayer = eMidLayer4) Then Result := 18;
        If Eq(x, 33.5000) And Eq(y, 18.0000) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 19;
        If Eq(x, 35.2500) And Eq(y, 18.7250) And Eq(s, 0.2500) And Eq(h, 0.1000) And (K.LowLayer = eMidLayer2) And (K.HighLayer = eMidLayer4) Then Result := 20;
        If Eq(x, 35.2500) And Eq(y, 18.7250) And Eq(s, 0.2500) And Eq(h, 0.1000) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 21;
        If Eq(x, 36.5250) And Eq(y, 16.9000) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer2) And (K.HighLayer = eMidLayer4) Then Result := 22;
        If Eq(x, 36.5250) And Eq(y, 16.9000) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 23;
        If Eq(x, 38.0750) And Eq(y, 15.4250) And Eq(s, 0.3500) And Eq(h, 0.2000) And (K.LowLayer = eTopLayer) And (K.HighLayer = eBottomLayer) Then Result := 24;
        If Eq(x, 38.0750) And Eq(y, 15.4250) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eTopLayer) And (K.HighLayer = eMidLayer3) Then Result := 10001;
        If Eq(x, 38.0750) And Eq(y, 15.4250) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer3) And (K.HighLayer = eMidLayer1) Then Result := 10002;
        If Eq(x, 38.0750) And Eq(y, 15.4250) And Eq(s, 0.2700) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer1) And (K.HighLayer = eMidLayer2) Then Result := 10003;
    End;
    If nm = 'FLASH-D02' Then
    Begin
        If Eq(x, 40.3350) And Eq(y, 14.3310) And Eq(s, 0.3500) And Eq(h, 0.2000) And (K.LowLayer = eTopLayer) And (K.HighLayer = eBottomLayer) Then Result := 25;
        If Eq(x, 40.3350) And Eq(y, 14.3310) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eTopLayer) And (K.HighLayer = eMidLayer3) Then Result := 10004;
        If Eq(x, 40.3350) And Eq(y, 14.3310) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer3) And (K.HighLayer = eMidLayer1) Then Result := 10005;
        If Eq(x, 40.3350) And Eq(y, 14.3310) And Eq(s, 0.2700) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer1) And (K.HighLayer = eMidLayer2) Then Result := 10006;
    End;
    If nm = 'GNDADC' Then
    Begin
        If Eq(x, 38.1750) And Eq(y, 18.3000) And Eq(s, 0.3500) And Eq(h, 0.2000) And (K.LowLayer = eTopLayer) And (K.HighLayer = eBottomLayer) Then Result := 26;
        If Eq(x, 38.1750) And Eq(y, 18.3000) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eTopLayer) And (K.HighLayer = eMidLayer3) Then Result := 10015;
        If Eq(x, 38.1750) And Eq(y, 18.3000) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer3) And (K.HighLayer = eMidLayer1) Then Result := 10016;
        If Eq(x, 38.1750) And Eq(y, 18.3000) And Eq(s, 0.2700) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer1) And (K.HighLayer = eMidLayer2) Then Result := 10017;
    End;
    If nm = 'GND' Then
    Begin
        If Eq(x, 48.2750) And Eq(y, 6.5500) And Eq(s, 0.3500) And Eq(h, 0.2000) And (K.LowLayer = eTopLayer) And (K.HighLayer = eBottomLayer) Then Result := 27;
        If Eq(x, 40.0750) And Eq(y, 5.3000) And Eq(s, 0.3500) And Eq(h, 0.2000) And (K.LowLayer = eTopLayer) And (K.HighLayer = eBottomLayer) Then Result := 28;
        If Eq(x, 41.5750) And Eq(y, 16.7250) And Eq(s, 0.3500) And Eq(h, 0.2000) And (K.LowLayer = eTopLayer) And (K.HighLayer = eBottomLayer) Then Result := 29;
        If Eq(x, 50.1750) And Eq(y, 18.0500) And Eq(s, 0.3500) And Eq(h, 0.2000) And (K.LowLayer = eTopLayer) And (K.HighLayer = eBottomLayer) Then Result := 30;
        If Eq(x, 48.2750) And Eq(y, 14.1250) And Eq(s, 0.3500) And Eq(h, 0.2000) And (K.LowLayer = eTopLayer) And (K.HighLayer = eBottomLayer) Then Result := 31;
        If Eq(x, 36.7000) And Eq(y, 5.3250) And Eq(s, 0.3500) And Eq(h, 0.2000) And (K.LowLayer = eTopLayer) And (K.HighLayer = eBottomLayer) Then Result := 32;
        If Eq(x, 36.5999) And Eq(y, 18.3500) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer2) And (K.HighLayer = eMidLayer4) Then Result := 36;
        If Eq(x, 36.5999) And Eq(y, 18.3500) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 37;
        If Eq(x, 37.2000) And Eq(y, 10.9800) And Eq(s, 0.2500) And Eq(h, 0.1000) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 38;
        If Eq(x, 37.2950) And Eq(y, 11.3850) And Eq(s, 0.3500) And Eq(h, 0.2000) And (K.LowLayer = eTopLayer) And (K.HighLayer = eBottomLayer) Then Result := 39;
        If Eq(x, 36.4900) And Eq(y, 11.3850) And Eq(s, 0.3500) And Eq(h, 0.2000) And (K.LowLayer = eTopLayer) And (K.HighLayer = eBottomLayer) Then Result := 40;
        If Eq(x, 36.1250) And Eq(y, 11.0050) And Eq(s, 0.2500) And Eq(h, 0.1000) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 41;
        If Eq(x, 48.7000) And Eq(y, 14.5500) And Eq(s, 0.3500) And Eq(h, 0.2000) And (K.LowLayer = eTopLayer) And (K.HighLayer = eBottomLayer) Then Result := 10007;
        If Eq(x, 48.8000) And Eq(y, 6.0200) And Eq(s, 0.3500) And Eq(h, 0.2000) And (K.LowLayer = eTopLayer) And (K.HighLayer = eBottomLayer) Then Result := 10008;
        If Eq(x, 48.6000) And Eq(y, 16.3000) And Eq(s, 0.3500) And Eq(h, 0.2000) And (K.LowLayer = eTopLayer) And (K.HighLayer = eBottomLayer) Then Result := 10009;
        If Eq(x, 39.6500) And Eq(y, 5.6000) And Eq(s, 0.3500) And Eq(h, 0.2000) And (K.LowLayer = eTopLayer) And (K.HighLayer = eBottomLayer) Then Result := 10010;
        If Eq(x, 40.1500) And Eq(y, 18.6500) And Eq(s, 0.3500) And Eq(h, 0.2000) And (K.LowLayer = eTopLayer) And (K.HighLayer = eBottomLayer) Then Result := 10011;
        If Eq(x, 36.7400) And Eq(y, 5.5600) And Eq(s, 0.3500) And Eq(h, 0.2000) And (K.LowLayer = eTopLayer) And (K.HighLayer = eBottomLayer) Then Result := 10012;
        If Eq(x, 36.3000) And Eq(y, 18.3200) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer2) And (K.HighLayer = eMidLayer4) Then Result := 10013;
        If Eq(x, 36.3000) And Eq(y, 18.3200) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 10014;
        If Eq(x, 33.7500) And Eq(y, 6.8500) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer3) And (K.HighLayer = eMidLayer1) Then Result := 10036;
        If Eq(x, 33.7500) And Eq(y, 6.8500) And Eq(s, 0.2700) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer1) And (K.HighLayer = eMidLayer2) Then Result := 10037;
        If Eq(x, 33.7500) And Eq(y, 6.8500) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer2) And (K.HighLayer = eMidLayer4) Then Result := 10038;
        If Eq(x, 33.7500) And Eq(y, 6.8500) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 10039;
        If Eq(x, 36.0900) And Eq(y, 10.9850) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer2) And (K.HighLayer = eMidLayer4) Then Result := 10041;
        If Eq(x, 36.0900) And Eq(y, 10.9850) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 10042;
        If Eq(x, 36.6000) And Eq(y, 11.3850) And Eq(s, 0.2700) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer1) And (K.HighLayer = eMidLayer2) Then Result := 10043;
        If Eq(x, 36.6000) And Eq(y, 11.3850) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer3) And (K.HighLayer = eMidLayer1) Then Result := 10044;
        If Eq(x, 37.0000) And Eq(y, 6.9650) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer2) And (K.HighLayer = eMidLayer4) Then Result := 10051;
        If Eq(x, 37.0000) And Eq(y, 6.9650) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 10052;
        If Eq(x, 37.0000) And Eq(y, 6.9650) And Eq(s, 0.2700) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer1) And (K.HighLayer = eMidLayer2) Then Result := 10053;
        If Eq(x, 37.0000) And Eq(y, 6.9650) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer3) And (K.HighLayer = eMidLayer1) Then Result := 10054;
    End;
    If nm = 'CHAN-CLK' Then
    Begin
        If Eq(x, 36.9500) And Eq(y, 8.2500) And Eq(s, 0.2500) And Eq(h, 0.1000) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 42;
        If Eq(x, 36.9500) And Eq(y, 8.2500) And Eq(s, 0.2500) And Eq(h, 0.1000) And (K.LowLayer = eMidLayer2) And (K.HighLayer = eMidLayer4) Then Result := 43;
        If Eq(x, 36.8600) And Eq(y, 8.2200) And Eq(s, 0.2500) And Eq(h, 0.1000) And (K.LowLayer = eMidLayer2) And (K.HighLayer = eMidLayer4) Then Result := 10045;
        If Eq(x, 36.8600) And Eq(y, 8.2200) And Eq(s, 0.2500) And Eq(h, 0.1000) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 10046;
        If Eq(x, 38.8300) And Eq(y, 7.1000) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer2) And (K.HighLayer = eMidLayer4) Then Result := 10047;
        If Eq(x, 38.8300) And Eq(y, 7.1000) And Eq(s, 0.3000) And Eq(h, 0.1500) And (K.LowLayer = eMidLayer4) And (K.HighLayer = eBottomLayer) Then Result := 10048;
    End;
    If nm = 'N$LD0B' Then
    Begin
        If Eq(x, 40.0750) And Eq(y, 4.5500) And Eq(s, 0.3500) And Eq(h, 0.2000) And (K.LowLayer = eTopLayer) And (K.HighLayer = eBottomLayer) Then Result := 46;
        If Eq(x, 40.0750) And Eq(y, 4.3000) And Eq(s, 0.3500) And Eq(h, 0.2000) And (K.LowLayer = eTopLayer) And (K.HighLayer = eBottomLayer) Then Result := 10055;
    End;
End;

{ books key k (kind T or V) once: counts removals and additions, NDup when the same key turns up again }
Procedure Book(Kind : String; k : Integer);
Var
    tag : String;
Begin
    If k = 0 Then Exit;
    tag := '|' + Kind + IntToStr(k) + '|';
    If Pos(tag, Seen) > 0 Then
    Begin
        NDup := NDup + 1;
        Fail('found twice: ' + Kind + IntToStr(k));
    End;
    Seen := Seen + tag;
    If (Kind = 'T') And (k <= 10000) Then NRemT := NRemT + 1;
    If (Kind = 'T') And (k > 10000) Then NAddT := NAddT + 1;
    If (Kind = 'V') And (k <= 10000) Then NRemV := NRemV + 1;
    If (Kind = 'V') And (k > 10000) Then NAddV := NAddV + 1;
End;

{ one pass over the board: copper tracks and vias counted, every plan key booked; Kill / KillV collect the removals }
Procedure Scan(Kill, KillV : TInterfaceList);
Var
    It : IPCB_BoardIterator;
    K  : IPCB_Track;
    KV : IPCB_Via;
    n  : Integer;
Begin
    NTrk := 0; NVia := 0; NRemT := 0; NRemV := 0; NAddT := 0; NAddV := 0; NDup := 0;
    Seen := '';
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTrackObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    K := It.FirstPCBObject;
    While K <> Nil Do
    Begin
        If IsCopper(K.Layer) Then
        Begin
            NTrk := NTrk + 1;
            n := TrkKey(K);
            Book('T', n);
            If (n > 0) And (n <= 10000) Then Kill.Add(K);
        End;
        K := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eViaObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    KV := It.FirstPCBObject;
    While KV <> Nil Do
    Begin
        NVia := NVia + 1;
        n := ViaKey(KV);
        Book('V', n);
        If (n > 0) And (n <= 10000) Then KillV.Add(KV);
        KV := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

{ the counts of one Scan against what the plan says }
Procedure Counts(What : String; T0, V0, R0, RV0, A0, AV0 : Integer);
Begin
    If NTrk <> T0 Then Fail(What + ': ' + IntToStr(NTrk) + ' copper tracks, expected ' + IntToStr(T0));
    If NVia <> V0 Then Fail(What + ': ' + IntToStr(NVia) + ' vias, expected ' + IntToStr(V0));
    If NRemT <> R0 Then Fail(What + ': ' + IntToStr(NRemT) + ' of the tracks to remove found, expected ' + IntToStr(R0));
    If NRemV <> RV0 Then Fail(What + ': ' + IntToStr(NRemV) + ' of the vias to remove found, expected ' + IntToStr(RV0));
    If NAddT <> A0 Then Fail(What + ': ' + IntToStr(NAddT) + ' of the new tracks found, expected ' + IntToStr(A0));
    If NAddV <> AV0 Then Fail(What + ': ' + IntToStr(NAddV) + ' of the new vias found, expected ' + IntToStr(AV0));
End;

Procedure NeedNet(AName : String);
Begin
    If NetByName(AName) = Nil Then Fail('net ' + AName + ' not found');
End;

Procedure CopperX3MolexMX1;
Var
    N : IPCB_Net;
    Kill, KillV : TInterfaceList;
    i : Integer;
    why : String;
Begin
    Brd := GuardBoard('CopperX3MolexMX1');
    If Brd = Nil Then Exit;
    Report := '';
    NBad := 0;
    why := NotPlaced;
    If why <> '' Then
    Begin
        ShowMessage('Refusing (CopperX3MolexMX1): ' + why + '. Nothing changed.');
        Exit;
    End;
    Report := '';
    NBad := 0;
    NeedNet('A10');
    NeedNet('CHAN-CLK');
    NeedNet('FLASH-D02');
    NeedNet('GND');
    NeedNet('GNDADC');
    NeedNet('N$LD0B');
    NeedNet('SD-CLK');
    NeedNet('SD-CMD');
    NeedNet('SD-DAT0');
    NeedNet('SD-DAT1');
    NeedNet('SD-DAT2');
    NeedNet('SD-DAT3');
    NeedNet('VCC3V3');
    Kill := TInterfaceList.Create;
    KillV := TInterfaceList.Create;
    Scan(Kill, KillV);
    Counts('before', 4803, 1799, 114, 46, 0, 0);
    If (Kill.Count <> 114) Or (KillV.Count <> 46) Then Fail('before: the removal lists hold ' + IntToStr(Kill.Count) + ' tracks and ' + IntToStr(KillV.Count) + ' vias');
    If NBad > 0 Then
    Begin
        Kill.Free;
        KillV.Free;
        ShowMessage('Refusing (CopperX3MolexMX1): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Report);
        Exit;
    End;

    { ---- removals: vias, then tracks ---- }
    For i := 0 To KillV.Count - 1 Do Brd.RemovePCBObject(KillV.Items[i]);
    For i := 0 To Kill.Count - 1 Do Brd.RemovePCBObject(Kill.Items[i]);
    Kill.Free;
    KillV.Free;

    { ---- additions, net by net ---- }
    N := NetByName('A10');
    V(N, 38.0750, 15.4250, 0.3000, 0.1500, eTopLayer, eMidLayer3);
    V(N, 38.0750, 15.4250, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
    V(N, 38.0750, 15.4250, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
    T(N, eMidLayer2, 0.1000, 33.5000, 18.0000, 35.5000, 18.0000);
    T(N, eMidLayer2, 0.1000, 35.5000, 18.0000, 38.0750, 15.4250);
    N := NetByName('CHAN-CLK');
    V(N, 36.8600, 8.2200, 0.2500, 0.1000, eMidLayer2, eMidLayer4);
    V(N, 36.8600, 8.2200, 0.2500, 0.1000, eMidLayer4, eBottomLayer);
    V(N, 38.8300, 7.1000, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
    V(N, 38.8300, 7.1000, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
    T(N, eMidLayer2, 0.0762, 30.4250, 7.8750, 35.4000, 7.8750);
    T(N, eMidLayer2, 0.0762, 35.4000, 7.8750, 35.7450, 8.2200);
    T(N, eMidLayer2, 0.0762, 35.7450, 8.2200, 36.8600, 8.2200);
    T(N, eBottomLayer, 0.0762, 36.8600, 8.2200, 37.1000, 7.9800);
    T(N, eBottomLayer, 0.0762, 37.1000, 7.9800, 37.9500, 7.9800);
    T(N, eBottomLayer, 0.0762, 37.9500, 7.9800, 38.8300, 7.1000);
    T(N, eMidLayer2, 0.0762, 38.8300, 7.1000, 44.4500, 1.4800);
    T(N, eMidLayer2, 0.0762, 44.4500, 1.4800, 44.4500, 1.2700);
    N := NetByName('FLASH-D02');
    V(N, 40.3350, 14.3310, 0.3000, 0.1500, eTopLayer, eMidLayer3);
    V(N, 40.3350, 14.3310, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
    V(N, 40.3350, 14.3310, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
    N := NetByName('GND');
    V(N, 48.7000, 14.5500, 0.3500, 0.2000, eTopLayer, eBottomLayer);
    V(N, 48.8000, 6.0200, 0.3500, 0.2000, eTopLayer, eBottomLayer);
    V(N, 48.6000, 16.3000, 0.3500, 0.2000, eTopLayer, eBottomLayer);
    V(N, 39.6500, 5.6000, 0.3500, 0.2000, eTopLayer, eBottomLayer);
    V(N, 40.1500, 18.6500, 0.3500, 0.2000, eTopLayer, eBottomLayer);
    V(N, 36.7400, 5.5600, 0.3500, 0.2000, eTopLayer, eBottomLayer);
    V(N, 36.3000, 18.3200, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
    V(N, 36.3000, 18.3200, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
    V(N, 33.7500, 6.8500, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
    V(N, 33.7500, 6.8500, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
    V(N, 33.7500, 6.8500, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
    V(N, 33.7500, 6.8500, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
    V(N, 36.0900, 10.9850, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
    V(N, 36.0900, 10.9850, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
    V(N, 36.6000, 11.3850, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
    V(N, 36.6000, 11.3850, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
    V(N, 37.0000, 6.9650, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
    V(N, 37.0000, 6.9650, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
    V(N, 37.0000, 6.9650, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
    V(N, 37.0000, 6.9650, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
    T(N, eBottomLayer, 0.2000, 48.7000, 14.5500, 49.1500, 14.5500);
    T(N, eBottomLayer, 0.2000, 48.8000, 6.0200, 48.8000, 5.6400);
    T(N, eBottomLayer, 0.2000, 48.6000, 16.3000, 48.6000, 17.5000);
    T(N, eBottomLayer, 0.2000, 39.6500, 5.6000, 39.6500, 5.2000);
    T(N, eBottomLayer, 0.2000, 40.1500, 18.6500, 39.7500, 18.2500);
    T(N, eBottomLayer, 0.2000, 39.7500, 18.2500, 39.7500, 18.1000);
    T(N, eBottomLayer, 0.2000, 36.7400, 5.5600, 36.0800, 5.5600);
    T(N, eMidLayer2, 0.2500, 36.3000, 18.3200, 36.4228, 18.7043);
    T(N, eMidLayer2, 0.2500, 36.0900, 10.9850, 36.2000, 10.9850);
    T(N, eMidLayer2, 0.2500, 36.2000, 10.9850, 36.6000, 11.3850);
    N := NetByName('GNDADC');
    V(N, 38.1750, 18.3000, 0.3000, 0.1500, eTopLayer, eMidLayer3);
    V(N, 38.1750, 18.3000, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
    V(N, 38.1750, 18.3000, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
    N := NetByName('N$LD0B');
    V(N, 40.0750, 4.3000, 0.3500, 0.2000, eTopLayer, eBottomLayer);
    T(N, eTopLayer, 0.0762, 40.0750, 4.5500, 40.0750, 4.3000);
    T(N, eBottomLayer, 0.1000, 40.0750, 4.3000, 40.6250, 3.7500);
    N := NetByName('SD-CLK');
    V(N, 49.2000, 13.4500, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
    V(N, 49.2000, 13.4500, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
    T(N, eMidLayer2, 0.0762, 48.6750, 7.9500, 49.3500, 7.9500);
    T(N, eMidLayer2, 0.0762, 49.3500, 7.9500, 49.5500, 8.1500);
    T(N, eMidLayer2, 0.0762, 49.5500, 8.1500, 49.5500, 13.1000);
    T(N, eMidLayer2, 0.0762, 49.5500, 13.1000, 49.2000, 13.4500);
    T(N, eBottomLayer, 0.0762, 36.5750, 8.2500, 36.5750, 8.5000);
    T(N, eBottomLayer, 0.0762, 36.5750, 8.5000, 36.9750, 8.9000);
    T(N, eBottomLayer, 0.0762, 36.9750, 8.9000, 37.9500, 8.9000);
    T(N, eBottomLayer, 0.0762, 37.9500, 8.9000, 38.6250, 8.2250);
    N := NetByName('SD-CMD');
    V(N, 36.9500, 12.3200, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
    V(N, 36.9500, 12.3200, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
    V(N, 36.9500, 12.3200, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
    V(N, 49.2000, 11.2250, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
    V(N, 49.2000, 11.2250, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
    V(N, 49.2000, 11.2250, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
    T(N, eBottomLayer, 0.0762, 36.1500, 12.6750, 36.5950, 12.6750);
    T(N, eBottomLayer, 0.0762, 36.5950, 12.6750, 36.9500, 12.3200);
    T(N, eMidLayer1, 0.0762, 36.9500, 12.3200, 37.3450, 12.3200);
    T(N, eMidLayer1, 0.0762, 37.3450, 12.3200, 37.6450, 12.6200);
    T(N, eMidLayer1, 0.0762, 48.1000, 10.1250, 49.2000, 11.2250);
    N := NetByName('SD-DAT0');
    V(N, 49.2000, 15.6500, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
    V(N, 49.2000, 15.6500, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
    T(N, eMidLayer2, 0.0762, 49.0000, 7.7500, 49.6000, 7.7500);
    T(N, eMidLayer2, 0.0762, 49.6000, 7.7500, 49.8500, 8.0000);
    T(N, eMidLayer2, 0.0762, 49.8500, 8.0000, 49.8500, 15.0000);
    T(N, eMidLayer2, 0.0762, 49.8500, 15.0000, 49.2000, 15.6500);
    N := NetByName('SD-DAT1');
    V(N, 49.2000, 16.7500, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
    V(N, 49.2000, 16.7500, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
    V(N, 36.6500, 6.5500, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
    V(N, 36.6500, 6.5500, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
    T(N, eMidLayer2, 0.0762, 49.0750, 7.5500, 49.9000, 7.5500);
    T(N, eMidLayer2, 0.0762, 49.9000, 7.5500, 50.1500, 7.8000);
    T(N, eMidLayer2, 0.0762, 50.1500, 7.8000, 50.1500, 15.8000);
    T(N, eMidLayer2, 0.0762, 50.1500, 15.8000, 49.2000, 16.7500);
    T(N, eBottomLayer, 0.0762, 36.5000, 6.6000, 36.6500, 6.5500);
    T(N, eMidLayer2, 0.0762, 36.6500, 6.5500, 37.2000, 6.5500);
    T(N, eMidLayer2, 0.0762, 37.2000, 6.5500, 38.2000, 7.5500);
    T(N, eMidLayer2, 0.0762, 38.2000, 7.5500, 39.8750, 7.5500);
    N := NetByName('SD-DAT2');
    V(N, 49.2000, 9.0500, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
    V(N, 49.2000, 9.0500, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
    T(N, eMidLayer2, 0.0762, 32.6250, 19.8250, 33.8500, 18.6000);
    T(N, eMidLayer2, 0.0762, 33.8500, 18.6000, 34.3000, 18.6000);
    T(N, eMidLayer2, 0.0762, 34.3000, 18.6000, 35.3500, 19.6500);
    T(N, eMidLayer2, 0.0762, 35.3500, 19.6500, 38.6000, 19.6500);
    T(N, eMidLayer2, 0.0762, 38.6000, 19.6500, 49.2000, 9.0500);
    N := NetByName('SD-DAT3');
    V(N, 49.2000, 10.1500, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
    V(N, 49.2000, 10.1500, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
    T(N, eMidLayer2, 0.0762, 34.0750, 18.9000, 35.0500, 19.8750);
    T(N, eMidLayer2, 0.0762, 35.0500, 19.8750, 39.4750, 19.8750);
    T(N, eMidLayer2, 0.0762, 39.4750, 19.8750, 49.2000, 10.1500);
    N := NetByName('VCC3V3');
    V(N, 49.6000, 12.3500, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
    V(N, 33.6100, 17.3000, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
    V(N, 32.5000, 6.9500, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
    V(N, 42.0500, 3.5000, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
    Brd.ViewManager_FullUpdate;

    { ---- counted again on the changed board ---- }
    Report := '';
    NBad := 0;
    Kill := TInterfaceList.Create;
    KillV := TInterfaceList.Create;
    Scan(Kill, KillV);
    Kill.Free;
    KillV.Free;
    Counts('after', 4744, 1809, 0, 0, 55, 56);
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE (CopperX3MolexMX1): ' + IntToStr(NBad) + ' check(s) failed after the change. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Report)
    Else
        ShowMessage('SAVE (CopperX3MolexMX1 OK): removed 114 tracks and 46 vias, placed 55 tracks and 56 vias; the board now holds ' + IntToStr(NTrk) + ' copper tracks and ' +
            IntToStr(NVia) + ' vias. Next: X3KeepoutMX1 (AsarX3Keepout_MX1.pas). DO NOT SAVE YET: first keep-outs, Repour All, connections, DRC.');
End;

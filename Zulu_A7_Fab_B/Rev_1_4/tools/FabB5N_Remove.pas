{ FabB5N_Remove.pas -- GENERATED 2026-12-16 by tools/route/rev5/apply_ne/emit_ne.py; do not edit by hand.
  Fab B Rev 5, north-east plan, step 1: takes 153 tracks + 42 vias off the board that carries plan D (ne/final2/delta_vs_live.json).
  Refuses, changing nothing, unless the eight parts stand at their plan D places with their pads and nets, the board holds 5616 routed
  tracks + 2026 vias, and EVERY removal key selects exactly one object.  After: 5463 + 1984; a miss is DO NOT SAVE.
  Keys (0.1 um): net|layer|width|x1|y1|x2|y2 and net|x|y|hole|size|low|high.  Procedure RemoveRev5NE. }

Var
    Brd    : IPCB_Board;
    Bad    : String;
    NBad   : Integer;
    NPadOk : Integer;
    Info   : String;
    RT, RV, FT : TStringList;
    Kill, KillV : TInterfaceList;

Function TargetPath : String;
Var
    S : String;
Begin
    S := Chr(92);
    Result := S + 'Zulu_A7_Fab_B' + S + 'Rev_1_4' + S + 'Imported zulu_a7.PrjPcb' + S + 'zulu_a7_fab_b.PcbDoc';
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
        ShowMessage('Refusing (' + Who + '): the current board is ' + Result.FileName + ', not the Rev 5 board; nothing changed.');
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

{ part Ref owns exactly one Top Overlay arc, at (X, Y) within Tol, radius 0.10, line 0.20: its pin-1 dot }
Procedure DotOk(Ref : String; X, Y, Tol : Double; Stage : String);
Var
    Cm : IPCB_Component;
    A  : IPCB_Arc;
    na : Integer;
Begin
    Cm := Brd.GetPcbComponentByRefDes(Ref);
    If Cm = Nil Then Begin Fail(Stage + ': ' + Ref + ' is not on the board'); Exit; End;
    na := 0;
    A := OwnArc(Cm, na);
    If (A = Nil) Or (na <> 1) Then
    Begin
        Fail(Stage + ': ' + Ref + ' owns ' + IntToStr(na) + ' Top Overlay arcs, expected 1 (its pin-1 dot)');
        Exit;
    End;
    If (Abs(MX(A.XCenter) - X) > Tol) Or (Abs(MY(A.YCenter) - Y) > Tol) Or (Abs(CoordToMMs(A.Radius) - 0.1) > 0.002) Or (Abs(CoordToMMs(A.LineWidth) - 0.2) > 0.002) Then
        Fail(Stage + ': ' + Ref + ' dot is at ' + FmtXY(MX(A.XCenter), MY(A.YCenter)) + ', expected ' + FmtXY(X, Y) + ' (r 0.10, w 0.20)');
End;

Function LN(Ly : TLayer) : String;
Begin
    Result := '?';
    If Ly = eTopLayer Then Result := 'T'
    Else If Ly = eMidLayer3 Then Result := '2'
    Else If Ly = eMidLayer1 Then Result := '3'
    Else If Ly = eMidLayer2 Then Result := '4'
    Else If Ly = eMidLayer4 Then Result := '5'
    Else If Ly = eBottomLayer Then Result := 'B';
End;

Function UM(Cv : TCoord) : Integer;
Begin
    Result := Round(CoordToMMs(Cv) * 10000);
End;

Function TrackKey(K : IPCB_Track) : String;
Var
    nm : String;
    a, b, c, d, tmp : Integer;
Begin
    nm := '';
    If K.Net <> Nil Then nm := K.Net.Name;
    a := UM(K.X1 - Brd.XOrigin); b := UM(K.Y1 - Brd.YOrigin);
    c := UM(K.X2 - Brd.XOrigin); d := UM(K.Y2 - Brd.YOrigin);
    If (a > c) Or ((a = c) And (b > d)) Then
    Begin
        tmp := a; a := c; c := tmp;
        tmp := b; b := d; d := tmp;
    End;
    Result := nm + '|' + LN(K.Layer) + '|' + IntToStr(UM(K.Width)) + '|' + IntToStr(a) + '|' + IntToStr(b) + '|' + IntToStr(c) + '|' + IntToStr(d);
End;

Function ViaKey(K : IPCB_Via) : String;
Var
    nm : String;
Begin
    nm := '';
    If K.Net <> Nil Then nm := K.Net.Name;
    Result := nm + '|' + IntToStr(UM(K.X - Brd.XOrigin)) + '|' + IntToStr(UM(K.Y - Brd.YOrigin)) + '|' + IntToStr(UM(K.HoleSize)) + '|' + IntToStr(UM(K.Size)) + '|' + LN(K.LowLayer) + '|' + LN(K.HighLayer);
End;

{ routed copper: tracks on the six copper layers outside components (NT with a net), vias (NV with a net), N0 = either without a net }
Procedure CuTotals(Var NT, NV, N0 : Integer);
Var
    It : IPCB_BoardIterator;
    K  : IPCB_Track;
    KV : IPCB_Via;
Begin
    NT := 0;
    NV := 0;
    N0 := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTrackObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    K := It.FirstPCBObject;
    While K <> Nil Do
    Begin
        If (LN(K.Layer) <> '?') And (Not K.InComponent) Then
        Begin
            If K.Net = Nil Then N0 := N0 + 1 Else NT := NT + 1;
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
        If KV.Net = Nil Then N0 := N0 + 1 Else NV := NV + 1;
        KV := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

{ the board must hold WT routed tracks and WV vias, none without a net }
Procedure TotalsOk(WT, WV : Integer; Stage : String);
Var
    nt, nv, n0 : Integer;
Begin
    nt := 0;
    nv := 0;
    n0 := 0;
    CuTotals(nt, nv, n0);
    If (nt <> WT) Or (nv <> WV) Or (n0 <> 0) Then
        Fail(Stage + ': the board has ' + IntToStr(nt) + ' routed tracks and ' + IntToStr(nv) + ' vias (expected ' + IntToStr(WT) + ' and ' + IntToStr(WV) + '), and ' + IntToStr(n0) + ' without a net (expected 0)');
    Info := Info + Stage + ': ' + IntToStr(nt) + ' tracks, ' + IntToStr(nv) + ' vias' + #13#10;
End;

Procedure LoadRT1;
Begin
    RT.Add('BTN|3|762|514200|107200|515300|108300');
    RT.Add('BTN|3|762|515300|108300|520900|108300');
    RT.Add('BTN|3|762|520900|108300|527500|114900');
    RT.Add('BTN|3|762|527500|114900|527500|116015');
    RT.Add('BTN|3|762|527500|116015|533835|122350');
    RT.Add('BTN|3|762|533835|122350|540350|122350');
    RT.Add('BTN|3|762|540350|122350|546000|128000');
    RT.Add('BTN|T|762|509000|104000|512200|107200');
    RT.Add('BTN|T|762|512200|107200|514200|107200');
    RT.Add('CHAN-CLK|3|762|519500|103000|525500|103000');
    RT.Add('CHAN-CLK|3|762|525500|103000|531000|108500');
    RT.Add('GND|T|2000|613500|20000|617500|16000');
    RT.Add('GND|T|2000|617500|16000|624000|16000');
    RT.Add('GND|T|2000|624000|16000|631000|23000');
    RT.Add('GND|T|2000|631000|23000|634050|23000');
    RT.Add('GND|T|3000|660500|10000|672800|10000');
    RT.Add('GND|T|3000|660500|66000|672800|66000');
    RT.Add('I2C-SCL|3|762|520000|111500|526000|117500');
    RT.Add('I2C-SCL|3|762|526000|117500|526530|117500');
    RT.Add('I2C-SCL|3|762|526530|117500|533230|124200');
    RT.Add('I2C-SCL|3|762|533230|124200|538200|124200');
    RT.Add('I2C-SCL|3|762|538200|124200|547000|133000');
    RT.Add('I2C-SCL|3|762|547000|133000|557000|133000');
    RT.Add('I2C-SCL|3|762|601000|116250|610500|106750');
    RT.Add('I2C-SCL|3|762|610500|95500|610500|106750');
    RT.Add('I2C-SCL|T|762|509000|108999|510501|110500');
    RT.Add('I2C-SCL|T|762|510501|110500|519000|110500');
    RT.Add('I2C-SCL|T|762|519000|110500|520000|111500');
    RT.Add('I2C-SCL|T|762|557000|133000|585000|133000');
    RT.Add('I2C-SCL|T|762|585000|133000|594000|124000');
    RT.Add('I2C-SCL|T|762|594000|123250|594000|124000');
    RT.Add('I2C-SCL|T|762|594000|123250|601000|116250');
    RT.Add('I2C-SCL|T|762|610500|95500|616500|89500');
    RT.Add('I2C-SCL|T|762|616500|88900|616500|89500');
    RT.Add('I2C-SCL|T|762|616500|88900|634050|71350');
    RT.Add('I2C-SCL|T|762|634050|53000|634050|71350');
    RT.Add('I2C-SDA|3|762|512400|100600|517900|106100');
    RT.Add('I2C-SDA|3|762|512400|98600|512400|100600');
    RT.Add('I2C-SDA|3|762|517900|106100|521200|106100');
    RT.Add('I2C-SDA|3|762|521200|106100|529500|114400');
    RT.Add('I2C-SDA|3|762|529500|114400|529500|115560');
    RT.Add('I2C-SDA|3|762|529500|115560|534490|120550');
    RT.Add('I2C-SDA|3|762|534490|120550|566050|120550');
    RT.Add('I2C-SDA|3|762|566050|120550|570500|125000');
    RT.Add('I2C-SDA|3|762|570500|125000|570500|125750');
    RT.Add('I2C-SDA|4|762|570500|125750|570500|129750');
    RT.Add('I2C-SDA|4|762|570500|129750|572250|131500');
    RT.Add('I2C-SDA|4|762|572250|131500|575500|131500');
    RT.Add('I2C-SDA|4|762|575500|131500|581250|125750');
    RT.Add('I2C-SDA|4|762|580750|107250|580750|111000');
    RT.Add('I2C-SDA|4|762|580750|107250|583250|104750');
    RT.Add('I2C-SDA|4|762|580750|111000|581250|111500');
    RT.Add('I2C-SDA|4|762|581250|111500|581250|125750');
    RT.Add('I2C-SDA|T|762|509000|98999|512001|98999');
    RT.Add('I2C-SDA|T|762|512001|98999|512400|98600');
    RT.Add('I2C-SDA|T|762|583250|104750|594500|104750');
    RT.Add('I2C-SDA|T|762|594500|104750|622000|77250');
    RT.Add('I2C-SDA|T|762|622000|50500|622000|77250');
    RT.Add('I2C-SDA|T|762|622000|50500|629500|43000');
    RT.Add('I2C-SDA|T|762|629500|43000|634050|43000');
    RT.Add('JA10|4|762|520750|77750|546000|103000');
    RT.Add('JA10|4|762|546000|103000|552000|103000');
    RT.Add('JA10|4|762|572000|106000|573000|112000');
    RT.Add('JA10|4|762|573000|112000|577000|120000');
    RT.Add('JA10|B|762|552000|103000|569000|103000');
    RT.Add('JA10|B|762|569000|103000|572000|106000');
    RT.Add('JA10|B|762|577000|120000|579000|121000');
    RT.Add('JA10|B|762|579000|121000|593499|135499');
    RT.Add('JA10|B|762|593499|135499|593499|141700');
    RT.Add('JA1|4|762|624000|167500|624000|236000');
    RT.Add('JA1|B|762|624000|236000|628500|240500');
    RT.Add('JA4|3|762|500500|137000|501500|136000');
    RT.Add('JA4|3|762|501500|131500|501500|136000');
    RT.Add('JA4|4|762|499500|147500|500500|146500');
    RT.Add('JA4|4|762|500500|137000|500500|146500');
    RT.Add('JA4|B|762|614000|98500|624500|98500');
    RT.Add('JA4|T|762|501500|123000|501500|131500');
    RT.Add('JA4|T|762|501500|123000|503000|121500');
    RT.Add('JA4|T|762|503000|121500|505000|121500');
    RT.Add('JA4|T|762|505000|121500|506500|120000');
    RT.Add('JA4|T|762|506500|118000|506500|120000');
    RT.Add('JA4|T|762|506500|118000|508000|116500');
    RT.Add('JA4|T|762|508000|116500|512000|116500');
    RT.Add('JA4|T|762|512000|116500|512500|117000');
    RT.Add('JA4|T|762|512500|117000|513500|117000');
    RT.Add('JA4|T|762|513500|117000|514000|117500');
    RT.Add('JA4|T|762|514000|117500|515000|117500');
    RT.Add('JA4|T|762|515000|117500|517500|115000');
    RT.Add('JA4|T|762|517500|115000|520500|115000');
    RT.Add('JA4|T|762|520500|115000|522000|116500');
    RT.Add('JA4|T|762|522000|116500|575000|116500');
    RT.Add('JA4|T|762|575000|116500|583500|108000');
    RT.Add('JA4|T|762|583500|108000|594000|108000');
    RT.Add('JA4|T|762|594000|108000|603500|98500');
    RT.Add('JA4|T|762|603500|98500|617000|98500');
    RT.Add('JA4|T|762|617000|98500|624500|98500');
    RT.Add('JA7|4|762|582500|92000|594000|107500');
    RT.Add('JA7|B|762|593499|113300|594000|107500');
    RT.Add('JA7|T|762|509000|94000|522250|99500');
    RT.Add('JA7|T|762|522250|99500|538000|99500');
    RT.Add('JA7|T|762|538000|99500|539000|98500');
    RT.Add('JA7|T|762|539000|84500|539000|98500');
    RT.Add('JA7|T|762|539000|84500|540000|83500');
    RT.Add('JA7|T|762|540000|83500|574000|83500');
    RT.Add('JA7|T|762|574000|83500|582500|92000');
    RT.Add('JA9|B|762|552000|92000|575000|95000');
    RT.Add('PMOD-10|B|762|587500|141700|591800|146000');
    RT.Add('PMOD-10|B|762|591800|146000|596000|146000');
    RT.Add('PMOD-10|T|762|596000|141050|596000|146000');
    RT.Add('PMOD-10|T|762|596000|141050|599250|137800');
    RT.Add('PMOD-10|T|762|599250|137800|601700|137800');
    RT.Add('PMOD-10|T|762|601700|137800|607500|132000');
    RT.Add('PMOD-10|T|762|607500|121000|607500|132000');
    RT.Add('PMOD-10|T|762|607500|121000|626900|101600');
    RT.Add('PMOD-10|T|762|626900|101600|647300|101600');
    RT.Add('PMOD-10|T|762|647300|101600|651300|105600');
    RT.Add('PMOD-10|T|762|651300|105600|651300|127000');
    RT.Add('PMOD-10|T|762|651300|127000|664000|139700');
    RT.Add('PMOD-1|B|762|634500|240500|638600|236400');
    RT.Add('PMOD-1|B|762|638600|215900|638600|236400');
End;

Procedure LoadRT2;
Begin
    RT.Add('PMOD-2|T|762|624750|108750|624750|176650');
    RT.Add('PMOD-2|T|762|624750|176650|638600|190500');
    RT.Add('PMOD-3|4|762|621000|147500|638600|165100');
    RT.Add('PMOD-3|4|762|621000|87250|621000|147500');
    RT.Add('PMOD-4|B|762|608001|103600|627900|103600');
    RT.Add('PMOD-4|B|762|608001|98500|608001|103600');
    RT.Add('PMOD-4|B|762|627900|103600|629900|101600');
    RT.Add('PMOD-4|B|762|629900|101600|647300|101600');
    RT.Add('PMOD-4|B|762|638600|139700|651300|127000');
    RT.Add('PMOD-4|B|762|647300|101600|651300|105600');
    RT.Add('PMOD-4|B|762|651300|105600|651300|127000');
    RT.Add('PMOD-7|B|762|619000|141000|619000|154000');
    RT.Add('PMOD-7|B|762|619000|154000|624500|159500');
    RT.Add('PMOD-7|B|762|624500|159500|624500|201200');
    RT.Add('PMOD-7|B|762|624500|201200|626500|203200');
    RT.Add('PMOD-7|B|762|626500|203200|651300|203200');
    RT.Add('PMOD-7|B|762|651300|203200|664000|215900');
    RT.Add('PMOD-8|B|762|621300|148100|626700|153500');
    RT.Add('PMOD-8|B|762|626700|153500|626700|175800');
    RT.Add('PMOD-8|B|762|626700|175800|628700|177800');
    RT.Add('PMOD-8|B|762|628700|177800|651300|177800');
    RT.Add('PMOD-8|B|762|651300|177800|664000|190500');
    RT.Add('PMOD-9|B|762|624000|123000|626500|125500');
    RT.Add('PMOD-9|B|762|626500|125500|626500|150000');
    RT.Add('PMOD-9|B|762|626500|150000|628900|152400');
    RT.Add('PMOD-9|B|762|628900|152400|651300|152400');
    RT.Add('PMOD-9|B|762|651300|152400|664000|165100');
    RT.Add('VCC3V3|B|2000|613999|170100|618200|170000');
    RT.Add('VCC3V3|T|2000|613500|26000|616500|29000');
    RT.Add('VCC3V3|T|2000|616500|29000|622000|29000');
    RT.Add('VCC3V3|T|2000|622000|29000|622000|44500');
    RT.Add('VCC3V3|T|2000|622500|88900|638600|88900');
    RT.Add('VCC3V3|T|3000|622000|33000|634050|33000');
End;

Procedure LoadRTAll;
Begin
    LoadRT1;
    LoadRT2;
End;

Procedure LoadRV1;
Begin
    RV.Add('BTN|514200|107200|1500|3000|2|3');
    RV.Add('BTN|514200|107200|1500|3000|T|2');
    RV.Add('GND|576500|110500|2000|3500|T|B');
    RV.Add('GND|622000|16000|2000|3500|T|B');
    RV.Add('GND|660500|10000|2000|3500|T|B');
    RV.Add('GND|660500|66000|2000|3500|T|B');
    RV.Add('I2C-SCL|520000|111500|1500|3000|2|3');
    RV.Add('I2C-SCL|520000|111500|1500|3000|T|2');
    RV.Add('I2C-SCL|557000|133000|1500|3000|2|3');
    RV.Add('I2C-SCL|557000|133000|1500|3000|T|2');
    RV.Add('I2C-SCL|601000|116250|1500|3000|2|3');
    RV.Add('I2C-SCL|601000|116250|1500|3000|T|2');
    RV.Add('I2C-SCL|610500|95500|1500|3000|2|3');
    RV.Add('I2C-SCL|610500|95500|1500|3000|T|2');
    RV.Add('I2C-SDA|512400|98600|1500|3000|2|3');
    RV.Add('I2C-SDA|512400|98600|1500|3000|T|2');
    RV.Add('I2C-SDA|570500|125750|1500|2700|3|4');
    RV.Add('I2C-SDA|583250|104750|2000|3500|T|B');
    RV.Add('JA10|552000|103000|1500|3000|4|5');
    RV.Add('JA10|552000|103000|1500|3000|5|B');
    RV.Add('JA10|572000|106000|1500|3000|4|5');
    RV.Add('JA10|572000|106000|1500|3000|5|B');
    RV.Add('JA10|577000|120000|1500|3000|4|5');
    RV.Add('JA10|577000|120000|1500|3000|5|B');
    RV.Add('JA1|624000|236000|1500|3000|4|5');
    RV.Add('JA1|624000|236000|1500|3000|5|B');
    RV.Add('JA4|500500|137000|1500|2700|3|4');
    RV.Add('JA4|501500|131500|1500|3000|2|3');
    RV.Add('JA4|501500|131500|1500|3000|T|2');
    RV.Add('JA4|624500|98500|2000|3500|T|B');
    RV.Add('JA7|582500|92000|1500|2700|3|4');
    RV.Add('JA7|582500|92000|1500|3000|2|3');
    RV.Add('JA7|582500|92000|1500|3000|T|2');
    RV.Add('JA7|594000|107500|1500|3000|4|5');
    RV.Add('JA7|594000|107500|1500|3000|5|B');
    RV.Add('PMOD-10|596000|146000|1500|2700|3|4');
    RV.Add('PMOD-10|596000|146000|1500|3000|2|3');
    RV.Add('PMOD-10|596000|146000|1500|3000|4|5');
    RV.Add('PMOD-10|596000|146000|1500|3000|5|B');
    RV.Add('PMOD-10|596000|146000|1500|3000|T|2');
    RV.Add('VCC3V3|618200|170000|2000|3500|T|B');
    RV.Add('VCC3V3|622000|29000|2000|3500|T|B');
End;

Procedure LoadRVAll;
Begin
    LoadRV1;
End;

Procedure RemoveRev5NE;
Var
    Why, s : String;
    It : IPCB_BoardIterator;
    K  : IPCB_Track;
    KV : IPCB_Via;
    i  : Integer;
Begin
    Brd := GuardBoard('RemoveRev5NE');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    NPadOk := 0;
    Info := '';
    If Not CompOk('X5', 'JST-SM04B-SRSS-TB', False, 90.0, 65.8000, 3.8000, 0.002, Why) Then Fail('before: ' + Why);
    ShowOk('X5', 'before', False, 6);
    If Not CompOk('R137', 'R0201', False, 90.0, 62.2000, 4.7500, 0.002, Why) Then Fail('before: ' + Why);
    ShowOk('R137', 'before', False, 2);
    If Not CompOk('R138', 'R0201', False, 0.0, 61.9500, 8.8900, 0.002, Why) Then Fail('before: ' + Why);
    ShowOk('R138', 'before', False, 2);
    If Not CompOk('C169', 'C0201', False, 90.0, 61.3500, 2.3000, 0.002, Why) Then Fail('before: ' + Why);
    ShowOk('C169', 'before', False, 2);
    If Not CompOk('J1', '2X06', False, 90.0, 65.1300, 15.2400, 0.002, Why) Then Fail('before: ' + Why);
    ShowOk('J1', 'before', False, 12);
    If Not CompOk('R26', 'R0201', True, 0.0, 63.1500, 24.0500, 0.002, Why) Then Fail('before: ' + Why);
    ShowOk('R26', 'before', False, 2);
    If Not CompOk('R29', 'R0201', True, 180.0, 61.1000, 9.8500, 0.002, Why) Then Fail('before: ' + Why);
    ShowOk('R29', 'before', False, 2);
    If Not CompOk('R33', 'R0201', True, 0.0, 59.0500, 14.1700, 0.002, Why) Then Fail('before: ' + Why);
    ShowOk('R33', 'before', False, 2);
    PrePad('X5', '1', 'GND', 63.4050, 2.3000);
    PrePad('X5', '2', 'VCC3V3', 63.4050, 3.3000);
    PrePad('X5', '3', 'I2C-SDA', 63.4050, 4.3000);
    PrePad('X5', '4', 'I2C-SCL', 63.4050, 5.3000);
    PrePad('X5', 'MP1', 'GND', 67.2800, 1.0000);
    PrePad('X5', 'MP2', 'GND', 67.2800, 6.6000);
    PrePad('R137', '2', 'I2C-SDA', 62.2000, 5.0500);
    PrePad('R137', '1', 'VCC3V3', 62.2000, 4.4500);
    PrePad('R138', '2', 'VCC3V3', 62.2500, 8.8900);
    PrePad('R138', '1', 'I2C-SCL', 61.6500, 8.8900);
    PrePad('C169', '2', 'VCC3V3', 61.3500, 2.6000);
    PrePad('C169', '1', 'GND', 61.3500, 2.0000);
    PrePad('J1', '1', 'PMOD-1', 63.8600, 21.5900);
    PrePad('J1', '2', 'PMOD-2', 63.8600, 19.0500);
    PrePad('J1', '3', 'PMOD-3', 63.8600, 16.5100);
    PrePad('J1', '4', 'PMOD-4', 63.8600, 13.9700);
    PrePad('J1', '5', 'GND', 63.8600, 11.4300);
    PrePad('J1', '6', 'VCC3V3', 63.8600, 8.8900);
    PrePad('J1', '7', 'PMOD-7', 66.4000, 21.5900);
    PrePad('J1', '8', 'PMOD-8', 66.4000, 19.0500);
    PrePad('J1', '9', 'PMOD-9', 66.4000, 16.5100);
    PrePad('J1', '10', 'PMOD-10', 66.4000, 13.9700);
    PrePad('J1', '11', 'GND', 66.4000, 11.4300);
    PrePad('J1', '12', 'VCC3V3', 66.4000, 8.8900);
    PrePad('R26', '2', 'PMOD-1', 63.4500, 24.0500);
    PrePad('R26', '1', 'JA1', 62.8500, 24.0500);
    PrePad('R29', '2', 'PMOD-4', 60.8000, 9.8500);
    PrePad('R29', '1', 'JA4', 61.4000, 9.8500);
    PrePad('R33', '2', 'JA10', 59.3499, 14.1700);
    PrePad('R33', '1', 'PMOD-10', 58.7500, 14.1700);
    DotOk('X5', 62.1050, 2.4500, 0.003, 'before');
    DotOk('J1', 62.1300, 21.5900, 0.003, 'before');
    TotalsOk(5616, 2026, 'before');
    RT := TStringList.Create; RV := TStringList.Create; FT := TStringList.Create;
    RT.Sorted := True; RV.Sorted := True; FT.Sorted := True;
    LoadRTAll; LoadRVAll;
    Kill := TInterfaceList.Create; KillV := TInterfaceList.Create;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTrackObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    K := It.FirstPCBObject;
    While K <> Nil Do
    Begin
        s := TrackKey(K);
        If RT.IndexOf(s) >= 0 Then
        Begin
            Kill.Add(K);
            If FT.IndexOf(s) >= 0 Then Fail('before: found more than once: ' + s);
            FT.Add(s);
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
        s := ViaKey(KV);
        If RV.IndexOf(s) >= 0 Then
        Begin
            KillV.Add(KV);
            If FT.IndexOf(s) >= 0 Then Fail('before: found more than once: ' + s);
            FT.Add(s);
        End;
        KV := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    If (RT.Count <> 153) Or (RV.Count <> 42) Or (Kill.Count <> 153) Or (KillV.Count <> 42) Or (FT.Count <> 195) Then
        Fail('before: found ' + IntToStr(Kill.Count) + ' of 153 tracks and ' + IntToStr(KillV.Count) + ' of 42 vias (' + IntToStr(FT.Count) + ' different keys of 195)');
    For i := 0 To RT.Count - 1 Do
        If FT.IndexOf(RT.Strings[i]) < 0 Then Fail('before: not found: ' + RT.Strings[i]);
    For i := 0 To RV.Count - 1 Do
        If FT.IndexOf(RV.Strings[i]) < 0 Then Fail('before: not found: ' + RV.Strings[i]);
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing (RemoveRev5NE): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad + #13#10 + Info);
        Exit;
    End;

    For i := 0 To KillV.Count - 1 Do Brd.RemovePCBObject(KillV.Items[i]);
    For i := 0 To Kill.Count - 1 Do Brd.RemovePCBObject(Kill.Items[i]);
    Brd.ViewManager_FullUpdate;

    { ---- after ---- }
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTrackObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    K := It.FirstPCBObject;
    While K <> Nil Do
    Begin
        s := TrackKey(K);
        If RT.IndexOf(s) >= 0 Then Fail('after: still on the board: ' + s);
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
        s := ViaKey(KV);
        If RV.IndexOf(s) >= 0 Then Fail('after: still on the board: ' + s);
        KV := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    TotalsOk(5463, 1984, 'after');
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE (RemoveRev5NE): ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad + #13#10 + Info)
    Else
        ShowMessage('RemoveRev5NE OK: removed 153 tracks and 42 vias.' + #13#10 + Info + 'Next: FabB5N_Place > PlaceRev5NE.');
End;

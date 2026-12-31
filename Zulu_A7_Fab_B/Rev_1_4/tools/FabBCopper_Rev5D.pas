{ FabBCopper_Rev5D.pas -- GENERATED 2026-12-15 by tools/route/rev5/apply/emit_rev5.py; do not edit by hand.
  Fab B Rev 5, plan D: run after FabB5_Place.  Adds the plan's 132 tracks + 29 vias (stemma/D/plan.json) on 16 nets; removes nothing.
  Via spans and sizes as FabBCopper_Rev4J1: laser 0.30/0.15 on adjacent layers, buried 0.27/0.15 L3-L4, through 0.35/0.20.
  Refuses, changing nothing, unless: the six parts are where FabB5_Place puts them, the re-netted and new pads carry their nets,
  every net of the plan is on the board, the copper is FabB5_Remove's 5482 + 1997, and no added or removed key is on the board.
  After: each added key exactly once, 5614 tracks + 2026 vias; a miss is DO NOT SAVE.  Procedure CopperRev5D. }

Var
    Brd    : IPCB_Board;
    Bad    : String;
    NBad   : Integer;
    NPadOk : Integer;
    Info   : String;
    AT, AV, RT, RV : TStringList;

Function TargetPath : String;
Var
    S : String;
Begin
    S := Chr(92);
    Result := S + 'Zulu_A7_Fab_B' + S + 'Rev_1_4' + S + 'Imported zulu_a7.PrjPcb' + S + 'zulu_a7_fab_b.PcbDoc';
End;

Function EndsWithTarget(P : String) : Boolean;
Var
    Tg, Up : String;
Begin
    Tg := UpperCase(TargetPath);
    Up := UpperCase(P);
    Result := (Length(Up) >= Length(Tg)) And (Copy(Up, Length(Up) - Length(Tg) + 1, Length(Tg)) = Tg);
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

Procedure NetWanted(Nm, Stage : String);
Begin
    If NetByName(Nm) = Nil Then Fail(Stage + ': net ' + Nm + ' is not on the board');
End;

Procedure NetGone(Nm, Stage : String);
Begin
    If NetByName(Nm) <> Nil Then Fail(Stage + ': net ' + Nm + ' is still on the board (its ECO Remove Nets row was not executed)');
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

Procedure LoadAT1;
Begin
    AT.Add('PMOD-1|B|762|634500|240500|638600|236400');
    AT.Add('PMOD-1|B|762|638600|215900|638600|236400');
    AT.Add('JA1|4|762|624000|167500|624000|236000');
    AT.Add('JA1|B|762|624000|236000|628500|240500');
    AT.Add('PMOD-2|T|762|624750|108750|624750|176650');
    AT.Add('PMOD-2|T|762|624750|176650|638600|190500');
    AT.Add('PMOD-3|4|762|621000|87250|621000|147500');
    AT.Add('PMOD-3|4|762|621000|147500|638600|165100');
    AT.Add('PMOD-4|B|762|627900|103600|629900|101600');
    AT.Add('PMOD-4|B|762|629900|101600|647300|101600');
    AT.Add('PMOD-4|B|762|647300|101600|651300|105600');
    AT.Add('PMOD-4|B|762|651300|105600|651300|127000');
    AT.Add('PMOD-4|B|762|638600|139700|651300|127000');
    AT.Add('PMOD-7|B|762|619000|154000|624500|159500');
    AT.Add('PMOD-7|B|762|624500|159500|624500|201200');
    AT.Add('PMOD-7|B|762|624500|201200|626500|203200');
    AT.Add('PMOD-7|B|762|626500|203200|651300|203200');
    AT.Add('PMOD-7|B|762|651300|203200|664000|215900');
    AT.Add('PMOD-8|B|762|621300|148100|626700|153500');
    AT.Add('PMOD-8|B|762|626700|153500|626700|175800');
    AT.Add('PMOD-8|B|762|626700|175800|628700|177800');
    AT.Add('PMOD-8|B|762|628700|177800|651300|177800');
    AT.Add('PMOD-8|B|762|651300|177800|664000|190500');
    AT.Add('PMOD-9|B|762|624000|123000|626500|125500');
    AT.Add('PMOD-9|B|762|626500|125500|626500|150000');
    AT.Add('PMOD-9|B|762|626500|150000|628900|152400');
    AT.Add('PMOD-9|B|762|628900|152400|651300|152400');
    AT.Add('PMOD-9|B|762|651300|152400|664000|165100');
    AT.Add('PMOD-10|T|762|626900|101600|647300|101600');
    AT.Add('PMOD-10|T|762|647300|101600|651300|105600');
    AT.Add('PMOD-10|T|762|651300|105600|651300|127000');
    AT.Add('PMOD-10|T|762|651300|127000|664000|139700');
    AT.Add('CHAN-CLK|3|762|519500|103000|525500|103000');
    AT.Add('CHAN-CLK|3|762|525500|103000|531000|108500');
    AT.Add('I2C-SDA|T|762|509000|98999|512001|98999');
    AT.Add('I2C-SDA|T|762|512001|98999|512400|98600');
    AT.Add('I2C-SDA|3|762|512400|98600|512400|100600');
    AT.Add('I2C-SDA|3|762|512400|100600|517900|106100');
    AT.Add('I2C-SDA|3|762|517900|106100|521200|106100');
    AT.Add('I2C-SDA|3|762|521200|106100|529500|114400');
    AT.Add('I2C-SDA|3|762|529500|114400|529500|115560');
    AT.Add('I2C-SDA|3|762|529500|115560|534490|120550');
    AT.Add('I2C-SDA|3|762|534490|120550|566050|120550');
    AT.Add('I2C-SDA|3|762|566050|120550|570500|125000');
    AT.Add('I2C-SDA|3|762|570500|125000|570500|125750');
    AT.Add('BTN|T|762|509000|104000|512200|107200');
    AT.Add('BTN|T|762|512200|107200|514200|107200');
    AT.Add('BTN|3|762|514200|107200|515300|108300');
    AT.Add('BTN|3|762|515300|108300|520900|108300');
    AT.Add('BTN|3|762|520900|108300|527500|114900');
    AT.Add('BTN|3|762|527500|114900|527500|116015');
    AT.Add('BTN|3|762|527500|116015|533835|122350');
    AT.Add('BTN|3|762|533835|122350|540350|122350');
    AT.Add('BTN|3|762|540350|122350|546000|128000');
    AT.Add('I2C-SCL|T|762|509000|108999|510501|110500');
    AT.Add('I2C-SCL|T|762|510501|110500|519000|110500');
    AT.Add('I2C-SCL|T|762|519000|110500|520000|111500');
    AT.Add('I2C-SCL|3|762|520000|111500|526000|117500');
    AT.Add('I2C-SCL|3|762|526000|117500|526530|117500');
    AT.Add('I2C-SCL|3|762|526530|117500|533230|124200');
    AT.Add('I2C-SCL|3|762|533230|124200|538200|124200');
    AT.Add('I2C-SCL|3|762|538200|124200|547000|133000');
    AT.Add('I2C-SCL|3|762|547000|133000|557000|133000');
    AT.Add('I2C-SDA|4|762|570500|125750|570500|129750');
    AT.Add('I2C-SDA|4|762|570500|129750|572250|131500');
    AT.Add('I2C-SDA|4|762|572250|131500|575500|131500');
    AT.Add('I2C-SDA|4|762|575500|131500|581250|125750');
    AT.Add('I2C-SDA|4|762|581250|111500|581250|125750');
    AT.Add('I2C-SDA|4|762|580750|111000|581250|111500');
    AT.Add('I2C-SDA|4|762|580750|107250|580750|111000');
    AT.Add('I2C-SDA|4|762|580750|107250|583250|104750');
    AT.Add('I2C-SDA|T|762|583250|104750|594500|104750');
    AT.Add('I2C-SDA|T|762|594500|104750|622000|77250');
    AT.Add('I2C-SDA|T|762|622000|50500|622000|77250');
    AT.Add('I2C-SDA|T|762|622000|50500|629500|43000');
    AT.Add('I2C-SDA|T|762|629500|43000|634050|43000');
    AT.Add('I2C-SCL|T|762|616500|88900|634050|71350');
    AT.Add('I2C-SCL|T|762|634050|53000|634050|71350');
    AT.Add('VCC3V3|T|2000|622500|88900|638600|88900');
    AT.Add('VCC3V3|T|2000|622000|29000|622000|44500');
    AT.Add('VCC3V3|T|3000|622000|33000|634050|33000');
    AT.Add('VCC3V3|T|2000|616500|29000|622000|29000');
    AT.Add('VCC3V3|T|2000|613500|26000|616500|29000');
    AT.Add('GND|T|2000|631000|23000|634050|23000');
    AT.Add('GND|T|2000|624000|16000|631000|23000');
    AT.Add('GND|T|2000|617500|16000|624000|16000');
    AT.Add('GND|T|2000|613500|20000|617500|16000');
    AT.Add('GND|T|3000|660500|10000|672800|10000');
    AT.Add('GND|T|3000|660500|66000|672800|66000');
    AT.Add('I2C-SCL|T|762|557000|133000|585000|133000');
    AT.Add('I2C-SCL|T|762|585000|133000|594000|124000');
    AT.Add('I2C-SCL|T|762|594000|123250|594000|124000');
    AT.Add('I2C-SCL|T|762|594000|123250|601000|116250');
    AT.Add('I2C-SCL|3|762|601000|116250|610500|106750');
    AT.Add('I2C-SCL|3|762|610500|95500|610500|106750');
    AT.Add('I2C-SCL|T|762|610500|95500|616500|89500');
    AT.Add('I2C-SCL|T|762|616500|88900|616500|89500');
    AT.Add('LED2|T|762|501500|111500|504001|108999');
    AT.Add('LED2|T|762|487750|111500|501500|111500');
    AT.Add('LED2|T|762|487000|110750|487750|111500');
    AT.Add('LED2|3|762|447500|110750|487000|110750');
    AT.Add('LED2|3|762|437500|120750|447500|110750');
    AT.Add('LED2|B|762|432750|120750|437500|120750');
    AT.Add('LED2|B|762|427750|125750|432750|120750');
    AT.Add('LED2|B|762|427750|125750|427750|128750');
    AT.Add('LED2|4|762|427750|128750|427750|131000');
    AT.Add('LED2|4|762|420750|138000|427750|131000');
    AT.Add('LED2|4|762|420750|138000|420750|146750');
    AT.Add('LED2|3|762|420750|146750|421250|146750');
    AT.Add('LED2|3|762|421250|146750|427250|152750');
    AT.Add('LED2|3|762|427250|152750|427250|155250');
    AT.Add('LED2|3|762|415250|167250|427250|155250');
    AT.Add('LED2|3|762|411500|167250|415250|167250');
    AT.Add('LED2|3|762|409750|165500|411500|167250');
    AT.Add('LED2|3|762|395250|165500|409750|165500');
    AT.Add('LED2|3|762|392250|168500|395250|165500');
    AT.Add('LED2|T|762|379500|181250|392250|168500');
    AT.Add('LED2|T|762|373750|181250|379500|181250');
    AT.Add('LED2|T|762|363500|191500|373750|181250');
    AT.Add('LED2|T|762|363500|191500|363500|196500');
End;

Procedure LoadAT2;
Begin
    AT.Add('LED2|T|762|363500|196500|366000|199000');
    AT.Add('LED2|T|762|366000|199000|366000|209000');
    AT.Add('LED2|T|762|358500|216500|366000|209000');
    AT.Add('LED2|T|762|350250|216500|358500|216500');
    AT.Add('LED2|B|762|340250|226500|350250|216500');
    AT.Add('LED2|B|762|311000|226500|340250|226500');
    AT.Add('LED2|B|762|307250|222750|311000|226500');
    AT.Add('LED2|B|762|307250|220000|307250|222750');
    AT.Add('LED2|B|762|307000|219750|307250|220000');
    AT.Add('LED2|B|762|307000|215500|307000|219750');
    AT.Add('LED2|B|762|302000|210500|307000|215500');
    AT.Add('LED2|B|762|302000|208499|302000|210500');
End;

Procedure LoadATAll;
Begin
    LoadAT1;
    LoadAT2;
End;

Procedure LoadAV1;
Begin
    AV.Add('JA1|624000|236000|1500|3000|4|5');
    AV.Add('JA1|624000|236000|1500|3000|5|B');
    AV.Add('I2C-SDA|512400|98600|1500|3000|T|2');
    AV.Add('I2C-SDA|512400|98600|1500|3000|2|3');
    AV.Add('I2C-SDA|570500|125750|1500|2700|3|4');
    AV.Add('BTN|514200|107200|1500|3000|T|2');
    AV.Add('BTN|514200|107200|1500|3000|2|3');
    AV.Add('I2C-SCL|520000|111500|1500|3000|T|2');
    AV.Add('I2C-SCL|520000|111500|1500|3000|2|3');
    AV.Add('I2C-SCL|557000|133000|1500|3000|T|2');
    AV.Add('I2C-SCL|557000|133000|1500|3000|2|3');
    AV.Add('I2C-SDA|583250|104750|2000|3500|T|B');
    AV.Add('VCC3V3|622000|29000|2000|3500|T|B');
    AV.Add('GND|622000|16000|2000|3500|T|B');
    AV.Add('GND|660500|10000|2000|3500|T|B');
    AV.Add('GND|660500|66000|2000|3500|T|B');
    AV.Add('I2C-SCL|601000|116250|1500|3000|T|2');
    AV.Add('I2C-SCL|601000|116250|1500|3000|2|3');
    AV.Add('I2C-SCL|610500|95500|1500|3000|T|2');
    AV.Add('I2C-SCL|610500|95500|1500|3000|2|3');
    AV.Add('LED2|487000|110750|1500|3000|T|2');
    AV.Add('LED2|487000|110750|1500|3000|2|3');
    AV.Add('LED2|437500|120750|2000|3500|T|B');
    AV.Add('LED2|427750|128750|1500|3000|4|5');
    AV.Add('LED2|427750|128750|1500|3000|5|B');
    AV.Add('LED2|420750|146750|1500|2700|3|4');
    AV.Add('LED2|392250|168500|1500|3000|T|2');
    AV.Add('LED2|392250|168500|1500|3000|2|3');
    AV.Add('LED2|350250|216500|2000|3500|T|B');
End;

Procedure LoadAVAll;
Begin
    LoadAV1;
End;

Procedure LoadRT1;
Begin
    RT.Add('PMOD-9|B|762|651300|127000|664000|139700');
    RT.Add('PMOD-9|B|762|628000|127000|651300|127000');
    RT.Add('PMOD-9|B|762|624000|123000|628000|127000');
    RT.Add('PMOD-8|B|762|651300|152400|664000|165100');
    RT.Add('PMOD-8|B|762|625600|152400|651300|152400');
    RT.Add('PMOD-8|B|762|621300|148100|625600|152400');
    RT.Add('PMOD-7|B|762|651300|177800|664000|190500');
    RT.Add('PMOD-7|B|762|627800|177800|651300|177800');
    RT.Add('PMOD-7|B|762|626000|176000|627800|177800');
    RT.Add('PMOD-7|B|762|626000|161000|626000|176000');
    RT.Add('PMOD-7|B|762|619000|154000|626000|161000');
    RT.Add('PMOD-4|B|762|627900|103600|638600|114300');
    RT.Add('PMOD-1|B|762|638600|190500|638600|221800');
    RT.Add('PMOD-1|B|762|634500|225900|638600|221800');
    RT.Add('UART_FT_DTR#|B|762|417750|122250|440250|116500');
    RT.Add('UART_FT_DTR#|B|762|387500|123750|392750|123750');
    RT.Add('UART_FT_DTR#|B|762|387250|124000|387500|123750');
    RT.Add('UART_FT_DTR#|B|762|387000|124000|387250|124000');
    RT.Add('UART_FT_DTR#|B|762|373000|138000|387000|124000');
    RT.Add('FT-PWREN#|B|762|433000|120750|437250|120750');
    RT.Add('FT-PWREN#|B|762|432750|121000|433000|120750');
    RT.Add('FT-PWREN#|B|762|432500|121000|432750|121000');
    RT.Add('FT-PWREN#|B|762|427500|126000|432500|121000');
    RT.Add('FT-PWREN#|B|762|427500|126000|427500|128750');
    RT.Add('FT-PWREN#|B|762|411500|140500|422500|140500');
    RT.Add('FT-PWREN#|B|762|422500|140500|424250|142250');
    RT.Add('FT-PWREN#|B|762|424250|142250|424250|142500');
    RT.Add('FT-PWREN#|B|762|424250|142500|424500|142750');
    RT.Add('FT-PWREN#|B|762|424500|142750|424500|146250');
    RT.Add('FT-PWREN#|B|762|424250|146500|424500|146250');
    RT.Add('FT-PWREN#|B|762|424250|146500|424250|146750');
    RT.Add('FT-PWREN#|B|762|420500|153250|424250|146750');
    RT.Add('LED2|B|762|304750|212000|305500|213750');
    RT.Add('LED2|B|762|305500|213750|307000|215250');
    RT.Add('LED2|B|762|307000|215250|307000|217000');
    RT.Add('LED2|B|762|307000|217000|307250|217250');
    RT.Add('LED2|B|762|307250|217250|309750|223250');
    RT.Add('LED2|B|762|309750|223250|310000|223500');
    RT.Add('LED2|B|762|310000|223500|310000|225750');
    RT.Add('LED2|B|762|310000|225750|310750|226500');
    RT.Add('LED2|B|762|310750|226500|319250|226500');
    RT.Add('LED2|B|762|319250|226500|320250|225500');
    RT.Add('LED2|B|762|320250|225500|338500|225500');
    RT.Add('LED2|B|762|338500|225500|339000|225250');
    RT.Add('LED2|B|762|339000|225250|341750|222500');
    RT.Add('LED2|B|762|341750|222500|344500|222500');
    RT.Add('LED2|B|762|344500|222500|344750|222250');
    RT.Add('LED2|B|762|344750|222250|345000|222250');
    RT.Add('LED2|B|762|345000|222250|347000|220250');
    RT.Add('LED2|B|762|347000|220250|347250|219750');
    RT.Add('LED2|B|762|347250|215500|347250|219750');
    RT.Add('LED2|B|762|347250|215500|348250|214500');
    RT.Add('LED2|B|762|547000|180000|550000|180000');
    RT.Add('LED2|B|762|539500|187500|547000|180000');
    RT.Add('LED2|B|762|526500|187500|539500|187500');
    RT.Add('LED2|B|762|523000|191000|526500|187500');
    RT.Add('PMOD-2|T|762|624750|151250|638600|165100');
    RT.Add('PMOD-2|T|762|624750|108750|624750|151250');
    RT.Add('PMOD-10|T|762|651300|101600|664000|114300');
    RT.Add('PMOD-10|T|762|626900|101600|651300|101600');
    RT.Add('UART_FT_DTR#|T|762|352750|156750|373000|138000');
    RT.Add('UART_FT_DTR#|T|762|352000|157000|352750|156750');
    RT.Add('FT-PWREN#|T|762|383000|177750|389250|171500');
    RT.Add('FT-PWREN#|T|762|382500|178000|383000|177750');
    RT.Add('FT-PWREN#|T|762|382250|178000|382500|178000');
    RT.Add('FT-PWREN#|T|762|382000|178250|382250|178000');
    RT.Add('FT-PWREN#|T|762|355500|181500|382000|178250');
    RT.Add('FT-PWREN#|T|762|303000|183750|305000|183500');
    RT.Add('FT-PWREN#|T|762|300750|184000|303000|183750');
    RT.Add('FT-PWREN#|T|762|297250|184250|300750|184000');
    RT.Add('FT-PWREN#|T|762|294500|184500|297250|184250');
    RT.Add('FT-PWREN#|T|762|290750|184500|294500|184500');
    RT.Add('FT-PWREN#|T|762|290500|184750|290750|184500');
    RT.Add('FT-PWREN#|T|762|290250|184750|290500|184750');
    RT.Add('FT-PWREN#|T|762|288750|186250|290250|184750');
    RT.Add('FT-PWREN#|T|762|288500|187000|288750|186250');
    RT.Add('FT-PWREN#|T|762|383000|178000|392750|168250');
    RT.Add('FT-PWREN#|T|762|382750|178000|383000|178000');
    RT.Add('FT-PWREN#|T|762|382500|178250|382750|178000');
    RT.Add('FT-PWREN#|T|762|363000|178250|382500|178250');
    RT.Add('FT-PWREN#|T|762|359500|181750|363000|178250');
    RT.Add('UART_FT_DTR#|T|762|499750|111500|504001|108999');
    RT.Add('UART_FT_DTR#|T|762|492500|111500|499750|111500');
    RT.Add('UART_FT_DTR#|T|762|491500|112500|492500|111500');
    RT.Add('LED2|T|762|520000|110500|520000|111500');
    RT.Add('LED2|T|762|510501|110500|520000|110500');
    RT.Add('LED2|T|762|509000|108999|510501|110500');
    RT.Add('LED2|T|762|378000|207000|381500|207000');
    RT.Add('LED2|T|762|372000|201000|378000|207000');
    RT.Add('BTN|T|762|516500|104000|520000|107500');
    RT.Add('BTN|T|762|509000|104000|516500|104000');
    RT.Add('UART_FT_DTR#|3|762|392750|123750|405000|117750');
    RT.Add('UART_FT_DTR#|3|762|490250|112500|491500|112500');
    RT.Add('UART_FT_DTR#|3|762|487250|115500|490250|112500');
    RT.Add('UART_FT_DTR#|3|762|487250|115500|487250|120500');
    RT.Add('UART_FT_DTR#|3|762|485500|122250|487250|120500');
    RT.Add('UART_FT_DTR#|3|762|472000|122250|485500|122250');
    RT.Add('UART_FT_DTR#|3|762|465500|115750|472000|122250');
    RT.Add('UART_FT_DTR#|3|762|452250|115750|465500|115750');
    RT.Add('UART_FT_DTR#|3|762|448750|114000|452250|115750');
    RT.Add('UART_FT_DTR#|3|762|446500|114000|448750|114000');
    RT.Add('UART_FT_DTR#|3|762|440250|116500|446500|114000');
    RT.Add('FT-PWREN#|3|762|476750|103500|496250|97500');
    RT.Add('FT-PWREN#|3|762|476500|103500|476750|103500');
    RT.Add('FT-PWREN#|3|762|476250|103750|476500|103500');
    RT.Add('FT-PWREN#|3|762|476000|103750|476250|103750');
    RT.Add('FT-PWREN#|3|762|475750|104000|476000|103750');
    RT.Add('FT-PWREN#|3|762|475500|104000|475750|104000');
    RT.Add('FT-PWREN#|3|762|475250|104250|475500|104000');
    RT.Add('FT-PWREN#|3|762|474500|104500|475250|104250');
    RT.Add('FT-PWREN#|3|762|473750|104750|474500|104500');
    RT.Add('FT-PWREN#|3|762|473000|105000|473750|104750');
    RT.Add('FT-PWREN#|3|762|472000|105250|473000|105000');
    RT.Add('FT-PWREN#|3|762|471250|105500|472000|105250');
    RT.Add('FT-PWREN#|3|762|470500|105750|471250|105500');
    RT.Add('FT-PWREN#|3|762|469750|106000|470500|105750');
    RT.Add('FT-PWREN#|3|762|468250|107250|469750|106000');
    RT.Add('FT-PWREN#|3|762|468000|107250|468250|107250');
    RT.Add('FT-PWREN#|3|762|467750|107500|468000|107250');
    RT.Add('FT-PWREN#|3|762|467500|107500|467750|107500');
End;

Procedure LoadRT2;
Begin
    RT.Add('FT-PWREN#|3|762|467250|107750|467500|107500');
    RT.Add('FT-PWREN#|3|762|453000|111000|467250|107750');
    RT.Add('FT-PWREN#|3|762|449750|111250|453000|111000');
    RT.Add('FT-PWREN#|3|762|447000|111500|449750|111250');
    RT.Add('FT-PWREN#|3|762|446750|111750|447000|111500');
    RT.Add('FT-PWREN#|3|762|446500|111750|446750|111750');
    RT.Add('FT-PWREN#|3|762|446250|112000|446500|111750');
    RT.Add('FT-PWREN#|3|762|446000|112000|446250|112000');
    RT.Add('FT-PWREN#|3|762|445250|112250|446000|112000');
    RT.Add('FT-PWREN#|3|762|445000|112500|445250|112250');
    RT.Add('FT-PWREN#|3|762|444750|112500|445000|112500');
    RT.Add('FT-PWREN#|3|762|444000|112750|444750|112500');
    RT.Add('FT-PWREN#|3|762|443750|113000|444000|112750');
    RT.Add('FT-PWREN#|3|762|443500|113000|443750|113000');
    RT.Add('FT-PWREN#|3|762|439250|113250|443500|113000');
    RT.Add('FT-PWREN#|3|762|439000|113500|439250|113250');
    RT.Add('FT-PWREN#|3|762|438750|113500|439000|113500');
    RT.Add('FT-PWREN#|3|762|437250|115000|438750|113500');
    RT.Add('FT-PWREN#|3|762|437250|115000|437250|115250');
    RT.Add('FT-PWREN#|3|762|437000|115500|437250|115250');
    RT.Add('FT-PWREN#|3|762|437000|115500|437000|120500');
    RT.Add('FT-PWREN#|3|762|437000|120500|437250|120750');
    RT.Add('FT-PWREN#|3|762|417250|143000|420250|146500');
    RT.Add('FT-PWREN#|3|762|417000|142500|417250|143000');
    RT.Add('FT-PWREN#|3|762|415500|141000|417000|142500');
    RT.Add('FT-PWREN#|3|762|415250|141000|415500|141000');
    RT.Add('FT-PWREN#|3|762|415000|140750|415250|141000');
    RT.Add('FT-PWREN#|3|762|411500|140500|415000|140750');
    RT.Add('FT-PWREN#|3|762|420500|158000|420750|162750');
    RT.Add('FT-PWREN#|3|762|420750|162750|420750|163000');
    RT.Add('FT-PWREN#|3|762|420750|163000|421000|163250');
    RT.Add('FT-PWREN#|3|762|421000|163250|421000|163500');
    RT.Add('FT-PWREN#|3|762|421000|163500|421250|163750');
    RT.Add('FT-PWREN#|3|762|421250|163750|421250|164750');
    RT.Add('FT-PWREN#|3|762|421000|165000|421250|164750');
    RT.Add('FT-PWREN#|3|762|421000|165000|421000|165250');
    RT.Add('FT-PWREN#|3|762|420750|165500|421000|165250');
    RT.Add('FT-PWREN#|3|762|420750|165500|420750|165750');
    RT.Add('FT-PWREN#|3|762|419750|166750|420750|165750');
    RT.Add('FT-PWREN#|3|762|419250|167000|419750|166750');
    RT.Add('FT-PWREN#|3|762|419000|167000|419250|167000');
    RT.Add('FT-PWREN#|3|762|418750|167250|419000|167000');
    RT.Add('FT-PWREN#|3|762|416750|168500|418750|167250');
    RT.Add('FT-PWREN#|3|762|416500|168500|416750|168500');
    RT.Add('FT-PWREN#|3|762|416250|168750|416500|168500');
    RT.Add('FT-PWREN#|3|762|416000|168750|416250|168750');
    RT.Add('FT-PWREN#|3|762|415750|169000|416000|168750');
    RT.Add('FT-PWREN#|3|762|415500|169000|415750|169000');
    RT.Add('FT-PWREN#|3|762|415250|169250|415500|169000');
    RT.Add('FT-PWREN#|3|762|411500|167000|414000|170000');
    RT.Add('FT-PWREN#|3|762|410000|165500|411500|167000');
    RT.Add('FT-PWREN#|3|762|395500|165500|410000|165500');
    RT.Add('FT-PWREN#|3|762|392750|168250|395500|165500');
    RT.Add('FT-PWREN#|3|762|323500|181750|359500|181750');
    RT.Add('FT-PWREN#|3|762|309750|183750|316500|184250');
    RT.Add('FT-PWREN#|3|762|305500|183750|309750|183750');
    RT.Add('FT-PWREN#|3|762|305000|183500|305500|183750');
    RT.Add('FT-PWREN#|3|762|414000|170000|415250|169250');
    RT.Add('LED2|3|762|340750|207250|346500|201500');
    RT.Add('LED2|3|762|344250|210750|348250|214500');
    RT.Add('LED2|3|762|340750|207250|344250|210750');
    RT.Add('LED2|3|762|550000|178500|550000|180000');
    RT.Add('LED2|3|762|549000|177500|550000|178500');
    RT.Add('LED2|3|762|549000|146500|549000|177500');
    RT.Add('LED2|3|762|548000|145500|549000|146500');
    RT.Add('LED2|3|762|536500|122500|549000|135000');
    RT.Add('LED2|3|762|534000|122500|536500|122500');
    RT.Add('LED2|3|762|530000|118500|534000|122500');
    RT.Add('LED2|3|762|527000|118500|530000|118500');
    RT.Add('LED2|3|762|520000|111500|527000|118500');
    RT.Add('LED2|3|762|509500|204500|519500|194500');
    RT.Add('LED2|3|762|509500|204500|509500|209500');
    RT.Add('LED2|3|762|463000|209500|472500|209500');
    RT.Add('LED2|3|762|457000|203500|463000|209500');
    RT.Add('LED2|3|762|371500|201500|372000|201000');
    RT.Add('LED2|3|762|346500|201500|371500|201500');
    RT.Add('CHAN-CLK|3|762|525000|108500|531000|108500');
    RT.Add('CHAN-CLK|3|762|519500|103000|525000|108500');
    RT.Add('BTN|3|762|538500|120500|546000|128000');
    RT.Add('BTN|3|762|534500|120500|538500|120500');
    RT.Add('BTN|3|762|521500|107500|534500|120500');
    RT.Add('BTN|3|762|520000|107500|521500|107500');
    RT.Add('PMOD-3|4|762|621000|122100|638600|139700');
    RT.Add('PMOD-3|4|762|621000|87250|621000|122100');
    RT.Add('JA1|4|762|624000|221400|628500|225900');
    RT.Add('JA1|4|762|624000|167500|624000|221400');
    RT.Add('UART_FT_DTR#|4|762|415500|122250|417750|122250');
    RT.Add('UART_FT_DTR#|4|762|412250|119000|415500|122250');
    RT.Add('UART_FT_DTR#|4|762|412250|118000|412250|119000');
    RT.Add('UART_FT_DTR#|4|762|412000|117500|412250|118000');
    RT.Add('UART_FT_DTR#|4|762|410500|116000|412000|117500');
    RT.Add('UART_FT_DTR#|4|762|410250|116000|410500|116000');
    RT.Add('UART_FT_DTR#|4|762|410000|115750|410250|116000');
    RT.Add('UART_FT_DTR#|4|762|408000|115750|410000|115750');
    RT.Add('UART_FT_DTR#|4|762|407750|116000|408000|115750');
    RT.Add('UART_FT_DTR#|4|762|407500|116000|407750|116000');
    RT.Add('UART_FT_DTR#|4|762|405000|117750|407500|116000');
    RT.Add('FT-PWREN#|4|762|506250|97000|509500|98500');
    RT.Add('FT-PWREN#|4|762|506000|97000|506250|97000');
    RT.Add('FT-PWREN#|4|762|505750|96750|506000|97000');
    RT.Add('FT-PWREN#|4|762|505500|96750|505750|96750');
    RT.Add('FT-PWREN#|4|762|505250|96500|505500|96750');
    RT.Add('FT-PWREN#|4|762|497250|96500|505250|96500');
    RT.Add('FT-PWREN#|4|762|496250|97500|497250|96500');
    RT.Add('FT-PWREN#|4|762|426500|130750|427500|128750');
    RT.Add('FT-PWREN#|4|762|420250|137000|426500|130750');
    RT.Add('FT-PWREN#|4|762|420250|137000|420250|146500');
    RT.Add('FT-PWREN#|4|762|420500|153250|420500|158000');
    RT.Add('FT-PWREN#|4|762|321000|184250|323500|181750');
    RT.Add('FT-PWREN#|4|762|320500|184500|321000|184250');
    RT.Add('FT-PWREN#|4|762|316750|184500|320500|184500');
    RT.Add('FT-PWREN#|4|762|316500|184250|316750|184500');
    RT.Add('LED2|4|762|548000|136000|549000|135000');
    RT.Add('LED2|4|762|548000|136000|548000|145500');
    RT.Add('LED2|4|762|519500|194500|523000|191000');
    RT.Add('LED2|4|762|472500|209500|509500|209500');
    RT.Add('LED2|4|762|455000|203500|457000|203500');
    RT.Add('LED2|4|762|452500|206000|455000|203500');
    RT.Add('LED2|4|762|402000|206000|452500|206000');
    RT.Add('LED2|4|762|396500|211500|402000|206000');
End;

Procedure LoadRT3;
Begin
    RT.Add('LED2|4|762|394000|211500|396500|211500');
    RT.Add('LED2|4|762|389500|207000|394000|211500');
    RT.Add('LED2|4|762|381500|207000|389500|207000');
End;

Procedure LoadRTAll;
Begin
    LoadRT1;
    LoadRT2;
    LoadRT3;
End;

Procedure LoadRV1;
Begin
    RV.Add('JA1|628500|225900|1500|3000|5|B');
    RV.Add('JA1|628500|225900|1500|3000|4|5');
    RV.Add('UART_FT_DTR#|440250|116500|2000|3500|T|B');
    RV.Add('UART_FT_DTR#|417750|122250|1500|3000|4|5');
    RV.Add('UART_FT_DTR#|417750|122250|1500|3000|5|B');
    RV.Add('UART_FT_DTR#|405000|117750|1500|2700|3|4');
    RV.Add('UART_FT_DTR#|392750|123750|1500|2700|3|4');
    RV.Add('UART_FT_DTR#|392750|123750|1500|3000|4|5');
    RV.Add('UART_FT_DTR#|392750|123750|1500|3000|5|B');
    RV.Add('UART_FT_DTR#|373000|138000|2000|3500|T|B');
    RV.Add('FT-PWREN#|509500|98500|1500|3000|T|2');
    RV.Add('FT-PWREN#|509500|98500|1500|3000|2|3');
    RV.Add('FT-PWREN#|509500|98500|1500|2700|3|4');
    RV.Add('FT-PWREN#|496250|97500|1500|2700|3|4');
    RV.Add('FT-PWREN#|437250|120750|2000|3500|T|B');
    RV.Add('FT-PWREN#|427500|128750|1500|3000|4|5');
    RV.Add('FT-PWREN#|427500|128750|1500|3000|5|B');
    RV.Add('FT-PWREN#|420250|146500|1500|2700|3|4');
    RV.Add('FT-PWREN#|411500|140500|1500|2700|3|4');
    RV.Add('FT-PWREN#|411500|140500|1500|3000|4|5');
    RV.Add('FT-PWREN#|411500|140500|1500|3000|5|B');
    RV.Add('FT-PWREN#|420500|153250|1500|3000|4|5');
    RV.Add('FT-PWREN#|420500|153250|1500|3000|5|B');
    RV.Add('FT-PWREN#|420500|158000|1500|2700|3|4');
    RV.Add('FT-PWREN#|355500|181500|1500|3000|T|2');
    RV.Add('FT-PWREN#|355500|181500|1500|3000|2|3');
    RV.Add('FT-PWREN#|305000|183500|1500|3000|T|2');
    RV.Add('FT-PWREN#|305000|183500|1500|3000|2|3');
    RV.Add('FT-PWREN#|392750|168250|1500|3000|T|2');
    RV.Add('FT-PWREN#|392750|168250|1500|3000|2|3');
    RV.Add('FT-PWREN#|359500|181750|1500|3000|T|2');
    RV.Add('FT-PWREN#|359500|181750|1500|3000|2|3');
    RV.Add('FT-PWREN#|323500|181750|1500|2700|3|4');
    RV.Add('FT-PWREN#|316500|184250|1500|2700|3|4');
    RV.Add('LED2|348250|214500|2000|3500|T|B');
    RV.Add('UART_FT_DTR#|491500|112500|1500|2700|3|4');
    RV.Add('UART_FT_DTR#|491500|112500|1500|3000|2|3');
    RV.Add('UART_FT_DTR#|491500|112500|1500|3000|T|2');
    RV.Add('LED2|520000|111500|1500|3000|2|3');
    RV.Add('LED2|520000|111500|1500|3000|T|2');
    RV.Add('LED2|549000|135000|1500|2700|3|4');
    RV.Add('LED2|548000|145500|1500|2700|3|4');
    RV.Add('LED2|550000|180000|1500|3000|5|B');
    RV.Add('LED2|550000|180000|1500|3000|4|5');
    RV.Add('LED2|550000|180000|1500|2700|3|4');
    RV.Add('LED2|523000|191000|1500|3000|5|B');
    RV.Add('LED2|523000|191000|1500|3000|4|5');
    RV.Add('LED2|519500|194500|1500|2700|3|4');
    RV.Add('LED2|509500|209500|1500|2700|3|4');
    RV.Add('LED2|472500|209500|1500|2700|3|4');
    RV.Add('LED2|457000|203500|1500|2700|3|4');
    RV.Add('LED2|381500|207000|1500|2700|3|4');
    RV.Add('LED2|381500|207000|1500|3000|2|3');
    RV.Add('LED2|381500|207000|1500|3000|T|2');
    RV.Add('LED2|372000|201000|1500|3000|2|3');
    RV.Add('LED2|372000|201000|1500|3000|T|2');
    RV.Add('BTN|520000|107500|1500|3000|2|3');
    RV.Add('BTN|520000|107500|1500|3000|T|2');
End;

Procedure LoadRVAll;
Begin
    LoadRV1;
End;

Procedure AddPart1;
Var
    N : IPCB_Net;
Begin
    N := NetByName('BTN');
    If N = Nil Then Fail('after: net BTN is missing') Else
    Begin
        V(N, 51.4200, 10.7200, 0.3000, 0.1500, eTopLayer, eMidLayer3);
        V(N, 51.4200, 10.7200, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        T(N, eTopLayer, 0.0762, 50.9000, 10.4000, 51.2200, 10.7200);
        T(N, eTopLayer, 0.0762, 51.2200, 10.7200, 51.4200, 10.7200);
        T(N, eMidLayer1, 0.0762, 51.4200, 10.7200, 51.5300, 10.8300);
        T(N, eMidLayer1, 0.0762, 51.5300, 10.8300, 52.0900, 10.8300);
        T(N, eMidLayer1, 0.0762, 52.0900, 10.8300, 52.7500, 11.4900);
        T(N, eMidLayer1, 0.0762, 52.7500, 11.4900, 52.7500, 11.6015);
        T(N, eMidLayer1, 0.0762, 52.7500, 11.6015, 53.3835, 12.2350);
        T(N, eMidLayer1, 0.0762, 53.3835, 12.2350, 54.0350, 12.2350);
        T(N, eMidLayer1, 0.0762, 54.0350, 12.2350, 54.6000, 12.8000);
    End;
    N := NetByName('CHAN-CLK');
    If N = Nil Then Fail('after: net CHAN-CLK is missing') Else
    Begin
        T(N, eMidLayer1, 0.0762, 51.9500, 10.3000, 52.5500, 10.3000);
        T(N, eMidLayer1, 0.0762, 52.5500, 10.3000, 53.1000, 10.8500);
    End;
    N := NetByName('GND');
    If N = Nil Then Fail('after: net GND is missing') Else
    Begin
        V(N, 62.2000, 1.6000, 0.3500, 0.2000, eTopLayer, eBottomLayer);
        V(N, 66.0500, 1.0000, 0.3500, 0.2000, eTopLayer, eBottomLayer);
        V(N, 66.0500, 6.6000, 0.3500, 0.2000, eTopLayer, eBottomLayer);
        T(N, eTopLayer, 0.2000, 63.4050, 2.3000, 63.1000, 2.3000);
        T(N, eTopLayer, 0.2000, 63.1000, 2.3000, 62.4000, 1.6000);
        T(N, eTopLayer, 0.2000, 62.4000, 1.6000, 61.7500, 1.6000);
        T(N, eTopLayer, 0.2000, 61.7500, 1.6000, 61.3500, 2.0000);
        T(N, eTopLayer, 0.3000, 66.0500, 1.0000, 67.2800, 1.0000);
        T(N, eTopLayer, 0.3000, 66.0500, 6.6000, 67.2800, 6.6000);
    End;
    N := NetByName('I2C-SCL');
    If N = Nil Then Fail('after: net I2C-SCL is missing') Else
    Begin
        V(N, 52.0000, 11.1500, 0.3000, 0.1500, eTopLayer, eMidLayer3);
        V(N, 52.0000, 11.1500, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        V(N, 55.7000, 13.3000, 0.3000, 0.1500, eTopLayer, eMidLayer3);
        V(N, 55.7000, 13.3000, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        V(N, 60.1000, 11.6250, 0.3000, 0.1500, eTopLayer, eMidLayer3);
        V(N, 60.1000, 11.6250, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        V(N, 61.0500, 9.5500, 0.3000, 0.1500, eTopLayer, eMidLayer3);
        V(N, 61.0500, 9.5500, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        T(N, eTopLayer, 0.0762, 50.9000, 10.8999, 51.0501, 11.0500);
        T(N, eTopLayer, 0.0762, 51.0501, 11.0500, 51.9000, 11.0500);
        T(N, eTopLayer, 0.0762, 51.9000, 11.0500, 52.0000, 11.1500);
        T(N, eMidLayer1, 0.0762, 52.0000, 11.1500, 52.6000, 11.7500);
        T(N, eMidLayer1, 0.0762, 52.6000, 11.7500, 52.6530, 11.7500);
        T(N, eMidLayer1, 0.0762, 52.6530, 11.7500, 53.3230, 12.4200);
        T(N, eMidLayer1, 0.0762, 53.3230, 12.4200, 53.8200, 12.4200);
        T(N, eMidLayer1, 0.0762, 53.8200, 12.4200, 54.7000, 13.3000);
        T(N, eMidLayer1, 0.0762, 54.7000, 13.3000, 55.7000, 13.3000);
        T(N, eTopLayer, 0.0762, 61.6500, 8.8900, 63.4050, 7.1350);
        T(N, eTopLayer, 0.0762, 63.4050, 7.1350, 63.4050, 5.3000);
        T(N, eTopLayer, 0.0762, 55.7000, 13.3000, 58.5000, 13.3000);
        T(N, eTopLayer, 0.0762, 58.5000, 13.3000, 59.4000, 12.4000);
        T(N, eTopLayer, 0.0762, 59.4000, 12.4000, 59.4000, 12.3250);
        T(N, eTopLayer, 0.0762, 59.4000, 12.3250, 60.1000, 11.6250);
        T(N, eMidLayer1, 0.0762, 60.1000, 11.6250, 61.0500, 10.6750);
        T(N, eMidLayer1, 0.0762, 61.0500, 10.6750, 61.0500, 9.5500);
        T(N, eTopLayer, 0.0762, 61.0500, 9.5500, 61.6500, 8.9500);
        T(N, eTopLayer, 0.0762, 61.6500, 8.9500, 61.6500, 8.8900);
    End;
    N := NetByName('I2C-SDA');
    If N = Nil Then Fail('after: net I2C-SDA is missing') Else
    Begin
        V(N, 51.2400, 9.8600, 0.3000, 0.1500, eTopLayer, eMidLayer3);
        V(N, 51.2400, 9.8600, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        V(N, 57.0500, 12.5750, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        V(N, 58.3250, 10.4750, 0.3500, 0.2000, eTopLayer, eBottomLayer);
        T(N, eTopLayer, 0.0762, 50.9000, 9.8999, 51.2001, 9.8999);
        T(N, eTopLayer, 0.0762, 51.2001, 9.8999, 51.2400, 9.8600);
        T(N, eMidLayer1, 0.0762, 51.2400, 9.8600, 51.2400, 10.0600);
        T(N, eMidLayer1, 0.0762, 51.2400, 10.0600, 51.7900, 10.6100);
        T(N, eMidLayer1, 0.0762, 51.7900, 10.6100, 52.1200, 10.6100);
        T(N, eMidLayer1, 0.0762, 52.1200, 10.6100, 52.9500, 11.4400);
        T(N, eMidLayer1, 0.0762, 52.9500, 11.4400, 52.9500, 11.5560);
        T(N, eMidLayer1, 0.0762, 52.9500, 11.5560, 53.4490, 12.0550);
        T(N, eMidLayer1, 0.0762, 53.4490, 12.0550, 56.6050, 12.0550);
        T(N, eMidLayer1, 0.0762, 56.6050, 12.0550, 57.0500, 12.5000);
        T(N, eMidLayer1, 0.0762, 57.0500, 12.5000, 57.0500, 12.5750);
        T(N, eMidLayer2, 0.0762, 57.0500, 12.5750, 57.0500, 12.9750);
        T(N, eMidLayer2, 0.0762, 57.0500, 12.9750, 57.2250, 13.1500);
        T(N, eMidLayer2, 0.0762, 57.2250, 13.1500, 57.5500, 13.1500);
        T(N, eMidLayer2, 0.0762, 57.5500, 13.1500, 58.1250, 12.5750);
        T(N, eMidLayer2, 0.0762, 58.1250, 12.5750, 58.1250, 11.1500);
        T(N, eMidLayer2, 0.0762, 58.1250, 11.1500, 58.0750, 11.1000);
        T(N, eMidLayer2, 0.0762, 58.0750, 11.1000, 58.0750, 10.7250);
        T(N, eMidLayer2, 0.0762, 58.0750, 10.7250, 58.3250, 10.4750);
        T(N, eTopLayer, 0.0762, 58.3250, 10.4750, 59.4500, 10.4750);
        T(N, eTopLayer, 0.0762, 59.4500, 10.4750, 62.2000, 7.7250);
        T(N, eTopLayer, 0.0762, 62.2000, 7.7250, 62.2000, 5.0500);
        T(N, eTopLayer, 0.0762, 62.2000, 5.0500, 62.9500, 4.3000);
        T(N, eTopLayer, 0.0762, 62.9500, 4.3000, 63.4050, 4.3000);
    End;
    N := NetByName('JA1');
    If N = Nil Then Fail('after: net JA1 is missing') Else
    Begin
        V(N, 62.4000, 23.6000, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
        V(N, 62.4000, 23.6000, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
        T(N, eMidLayer2, 0.0762, 62.4000, 16.7500, 62.4000, 23.6000);
        T(N, eBottomLayer, 0.0762, 62.4000, 23.6000, 62.8500, 24.0500);
    End;
End;

Procedure AddPart2;
Var
    N : IPCB_Net;
Begin
    N := NetByName('LED2');
    If N = Nil Then Fail('after: net LED2 is missing') Else
    Begin
        V(N, 48.7000, 11.0750, 0.3000, 0.1500, eTopLayer, eMidLayer3);
        V(N, 48.7000, 11.0750, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        V(N, 43.7500, 12.0750, 0.3500, 0.2000, eTopLayer, eBottomLayer);
        V(N, 42.7750, 12.8750, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
        V(N, 42.7750, 12.8750, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
        V(N, 42.0750, 14.6750, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        V(N, 39.2250, 16.8500, 0.3000, 0.1500, eTopLayer, eMidLayer3);
        V(N, 39.2250, 16.8500, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        V(N, 35.0250, 21.6500, 0.3500, 0.2000, eTopLayer, eBottomLayer);
        T(N, eTopLayer, 0.0762, 50.4001, 10.8999, 50.1500, 11.1500);
        T(N, eTopLayer, 0.0762, 50.1500, 11.1500, 48.7750, 11.1500);
        T(N, eTopLayer, 0.0762, 48.7750, 11.1500, 48.7000, 11.0750);
        T(N, eMidLayer1, 0.0762, 48.7000, 11.0750, 44.7500, 11.0750);
        T(N, eMidLayer1, 0.0762, 44.7500, 11.0750, 43.7500, 12.0750);
        T(N, eBottomLayer, 0.0762, 43.7500, 12.0750, 43.2750, 12.0750);
        T(N, eBottomLayer, 0.0762, 43.2750, 12.0750, 42.7750, 12.5750);
        T(N, eBottomLayer, 0.0762, 42.7750, 12.5750, 42.7750, 12.8750);
        T(N, eMidLayer2, 0.0762, 42.7750, 12.8750, 42.7750, 13.1000);
        T(N, eMidLayer2, 0.0762, 42.7750, 13.1000, 42.0750, 13.8000);
        T(N, eMidLayer2, 0.0762, 42.0750, 13.8000, 42.0750, 14.6750);
        T(N, eMidLayer1, 0.0762, 42.0750, 14.6750, 42.1250, 14.6750);
        T(N, eMidLayer1, 0.0762, 42.1250, 14.6750, 42.7250, 15.2750);
        T(N, eMidLayer1, 0.0762, 42.7250, 15.2750, 42.7250, 15.5250);
        T(N, eMidLayer1, 0.0762, 42.7250, 15.5250, 41.5250, 16.7250);
        T(N, eMidLayer1, 0.0762, 41.5250, 16.7250, 41.1500, 16.7250);
        T(N, eMidLayer1, 0.0762, 41.1500, 16.7250, 40.9750, 16.5500);
        T(N, eMidLayer1, 0.0762, 40.9750, 16.5500, 39.5250, 16.5500);
        T(N, eMidLayer1, 0.0762, 39.5250, 16.5500, 39.2250, 16.8500);
        T(N, eTopLayer, 0.0762, 39.2250, 16.8500, 37.9500, 18.1250);
        T(N, eTopLayer, 0.0762, 37.9500, 18.1250, 37.3750, 18.1250);
        T(N, eTopLayer, 0.0762, 37.3750, 18.1250, 36.3500, 19.1500);
        T(N, eTopLayer, 0.0762, 36.3500, 19.1500, 36.3500, 19.6500);
        T(N, eTopLayer, 0.0762, 36.3500, 19.6500, 36.6000, 19.9000);
        T(N, eTopLayer, 0.0762, 36.6000, 19.9000, 36.6000, 20.9000);
        T(N, eTopLayer, 0.0762, 36.6000, 20.9000, 35.8500, 21.6500);
        T(N, eTopLayer, 0.0762, 35.8500, 21.6500, 35.0250, 21.6500);
        T(N, eBottomLayer, 0.0762, 35.0250, 21.6500, 34.0250, 22.6500);
        T(N, eBottomLayer, 0.0762, 34.0250, 22.6500, 31.1000, 22.6500);
        T(N, eBottomLayer, 0.0762, 31.1000, 22.6500, 30.7250, 22.2750);
        T(N, eBottomLayer, 0.0762, 30.7250, 22.2750, 30.7250, 22.0000);
        T(N, eBottomLayer, 0.0762, 30.7250, 22.0000, 30.7000, 21.9750);
        T(N, eBottomLayer, 0.0762, 30.7000, 21.9750, 30.7000, 21.5500);
        T(N, eBottomLayer, 0.0762, 30.7000, 21.5500, 30.2000, 21.0500);
        T(N, eBottomLayer, 0.0762, 30.2000, 21.0500, 30.2000, 20.8499);
    End;
    N := NetByName('PMOD-1');
    If N = Nil Then Fail('after: net PMOD-1 is missing') Else
    Begin
        T(N, eBottomLayer, 0.0762, 63.4500, 24.0500, 63.8600, 23.6400);
        T(N, eBottomLayer, 0.0762, 63.8600, 23.6400, 63.8600, 21.5900);
    End;
    N := NetByName('PMOD-10');
    If N = Nil Then Fail('after: net PMOD-10 is missing') Else
    Begin
        T(N, eTopLayer, 0.0762, 62.6900, 10.1600, 64.7300, 10.1600);
        T(N, eTopLayer, 0.0762, 64.7300, 10.1600, 65.1300, 10.5600);
        T(N, eTopLayer, 0.0762, 65.1300, 10.5600, 65.1300, 12.7000);
        T(N, eTopLayer, 0.0762, 65.1300, 12.7000, 66.4000, 13.9700);
    End;
    N := NetByName('PMOD-2');
    If N = Nil Then Fail('after: net PMOD-2 is missing') Else
    Begin
        T(N, eTopLayer, 0.0762, 62.4750, 10.8750, 62.4750, 17.6650);
        T(N, eTopLayer, 0.0762, 62.4750, 17.6650, 63.8600, 19.0500);
    End;
    N := NetByName('PMOD-3');
    If N = Nil Then Fail('after: net PMOD-3 is missing') Else
    Begin
        T(N, eMidLayer2, 0.0762, 62.1000, 8.7250, 62.1000, 14.7500);
        T(N, eMidLayer2, 0.0762, 62.1000, 14.7500, 63.8600, 16.5100);
    End;
    N := NetByName('PMOD-4');
    If N = Nil Then Fail('after: net PMOD-4 is missing') Else
    Begin
        T(N, eBottomLayer, 0.0762, 62.7900, 10.3600, 62.9900, 10.1600);
        T(N, eBottomLayer, 0.0762, 62.9900, 10.1600, 64.7300, 10.1600);
        T(N, eBottomLayer, 0.0762, 64.7300, 10.1600, 65.1300, 10.5600);
        T(N, eBottomLayer, 0.0762, 65.1300, 10.5600, 65.1300, 12.7000);
        T(N, eBottomLayer, 0.0762, 65.1300, 12.7000, 63.8600, 13.9700);
    End;
    N := NetByName('PMOD-7');
    If N = Nil Then Fail('after: net PMOD-7 is missing') Else
    Begin
        T(N, eBottomLayer, 0.0762, 61.9000, 15.4000, 62.4500, 15.9500);
        T(N, eBottomLayer, 0.0762, 62.4500, 15.9500, 62.4500, 20.1200);
        T(N, eBottomLayer, 0.0762, 62.4500, 20.1200, 62.6500, 20.3200);
        T(N, eBottomLayer, 0.0762, 62.6500, 20.3200, 65.1300, 20.3200);
        T(N, eBottomLayer, 0.0762, 65.1300, 20.3200, 66.4000, 21.5900);
    End;
    N := NetByName('PMOD-8');
    If N = Nil Then Fail('after: net PMOD-8 is missing') Else
    Begin
        T(N, eBottomLayer, 0.0762, 62.1300, 14.8100, 62.6700, 15.3500);
        T(N, eBottomLayer, 0.0762, 62.6700, 15.3500, 62.6700, 17.5800);
        T(N, eBottomLayer, 0.0762, 62.6700, 17.5800, 62.8700, 17.7800);
        T(N, eBottomLayer, 0.0762, 62.8700, 17.7800, 65.1300, 17.7800);
        T(N, eBottomLayer, 0.0762, 65.1300, 17.7800, 66.4000, 19.0500);
    End;
    N := NetByName('PMOD-9');
    If N = Nil Then Fail('after: net PMOD-9 is missing') Else
    Begin
        T(N, eBottomLayer, 0.0762, 62.4000, 12.3000, 62.6500, 12.5500);
        T(N, eBottomLayer, 0.0762, 62.6500, 12.5500, 62.6500, 15.0000);
        T(N, eBottomLayer, 0.0762, 62.6500, 15.0000, 62.8900, 15.2400);
        T(N, eBottomLayer, 0.0762, 62.8900, 15.2400, 65.1300, 15.2400);
        T(N, eBottomLayer, 0.0762, 65.1300, 15.2400, 66.4000, 16.5100);
    End;
    N := NetByName('VCC3V3');
    If N = Nil Then Fail('after: net VCC3V3 is missing') Else
    Begin
        V(N, 62.2000, 2.9000, 0.3500, 0.2000, eTopLayer, eBottomLayer);
        T(N, eTopLayer, 0.2000, 62.2500, 8.8900, 63.8600, 8.8900);
        T(N, eTopLayer, 0.2000, 62.2000, 4.4500, 62.2000, 2.9000);
        T(N, eTopLayer, 0.3000, 62.2000, 3.3000, 63.4050, 3.3000);
        T(N, eTopLayer, 0.2000, 62.2000, 2.9000, 61.6500, 2.9000);
        T(N, eTopLayer, 0.2000, 61.6500, 2.9000, 61.3500, 2.6000);
    End;
End;

Procedure AddAll;
Begin
    AddPart1;
    AddPart2;
End;

{ no added key and no removed key may be on the board }
Procedure NoKeyYet;
Var
    It : IPCB_BoardIterator;
    K  : IPCB_Track;
    KV : IPCB_Via;
    s  : String;
Begin
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTrackObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    K := It.FirstPCBObject;
    While K <> Nil Do
    Begin
        s := TrackKey(K);
        If AT.IndexOf(s) >= 0 Then Fail('before: already on the board: ' + s);
        If RT.IndexOf(s) >= 0 Then Fail('before: FabB5_Remove left: ' + s);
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
        If AV.IndexOf(s) >= 0 Then Fail('before: already on the board: ' + s);
        If RV.IndexOf(s) >= 0 Then Fail('before: FabB5_Remove left: ' + s);
        KV := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

Function CountOf(L : TStringList; S : String) : Integer;
Var
    i : Integer;
Begin
    Result := 0;
    For i := 0 To L.Count - 1 Do
        If L.Strings[i] = S Then Result := Result + 1;
End;

Procedure CopperOk;
Var
    It : IPCB_BoardIterator;
    K  : IPCB_Track;
    KV : IPCB_Via;
    SA, SV : TStringList;
    s  : String;
    i, n : Integer;
Begin
    SA := TStringList.Create;
    SV := TStringList.Create;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTrackObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    K := It.FirstPCBObject;
    While K <> Nil Do
    Begin
        s := TrackKey(K);
        If AT.IndexOf(s) >= 0 Then SA.Add(s);
        If RT.IndexOf(s) >= 0 Then Fail('removed track still on the board: ' + s);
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
        If AV.IndexOf(s) >= 0 Then SV.Add(s);
        If RV.IndexOf(s) >= 0 Then Fail('removed via still on the board: ' + s);
        KV := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    For i := 0 To AT.Count - 1 Do
    Begin
        n := CountOf(SA, AT.Strings[i]);
        If n <> 1 Then Fail('added track ' + AT.Strings[i] + ' found ' + IntToStr(n) + ' times');
    End;
    For i := 0 To AV.Count - 1 Do
    Begin
        n := CountOf(SV, AV.Strings[i]);
        If n <> 1 Then Fail('added via ' + AV.Strings[i] + ' found ' + IntToStr(n) + ' times');
    End;
    Info := Info + 'copper: ' + IntToStr(SA.Count) + ' of ' + IntToStr(AT.Count) + ' added tracks and ' + IntToStr(SV.Count) + ' of ' + IntToStr(AV.Count) + ' added vias found; ' + IntToStr(RT.Count) + ' + ' + IntToStr(RV.Count) + ' removal keys checked absent' + #13#10;
    SA.Free;
    SV.Free;
End;

Procedure CopperRev5D;
Var
    Why : String;
Begin
    Brd := GuardBoard('CopperRev5D');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    NPadOk := 0;
    Info := '';
    If Not CompOk('X5', 'JST-SM04B-SRSS-TB', False, 90.0, 65.8000, 3.8000, 0.002, Why) Then Fail('before (run FabB5_Place > PlaceRev5D first): ' + Why);
    If Not CompOk('R137', 'R0201', False, 90.0, 62.2000, 4.7500, 0.002, Why) Then Fail('before (run FabB5_Place > PlaceRev5D first): ' + Why);
    If Not CompOk('R138', 'R0201', False, 0.0, 61.9500, 8.8900, 0.002, Why) Then Fail('before (run FabB5_Place > PlaceRev5D first): ' + Why);
    If Not CompOk('C169', 'C0201', False, 90.0, 61.3500, 2.3000, 0.002, Why) Then Fail('before (run FabB5_Place > PlaceRev5D first): ' + Why);
    If Not CompOk('J1', '2X06', False, 90.0, 65.1300, 15.2400, 0.002, Why) Then Fail('before (run FabB5_Place > PlaceRev5D first): ' + Why);
    If Not CompOk('R26', 'R0201', True, 0.0, 63.1500, 24.0500, 0.002, Why) Then Fail('before (run FabB5_Place > PlaceRev5D first): ' + Why);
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
    PrePad('X5', '1', 'GND', 63.4050, 2.3000);
    PrePad('X5', '2', 'VCC3V3', 63.4050, 3.3000);
    PrePad('X5', '3', 'I2C-SDA', 63.4050, 4.3000);
    PrePad('X5', '4', 'I2C-SCL', 63.4050, 5.3000);
    PrePad('X5', 'MP1', 'GND', 67.2800, 1.0000);
    PrePad('X5', 'MP2', 'GND', 67.2800, 6.6000);
    PrePad('R137', '1', 'VCC3V3', 62.2000, 4.4500);
    PrePad('R137', '2', 'I2C-SDA', 62.2000, 5.0500);
    PrePad('R138', '1', 'I2C-SCL', 61.6500, 8.8900);
    PrePad('R138', '2', 'VCC3V3', 62.2500, 8.8900);
    PrePad('C169', '1', 'GND', 61.3500, 2.0000);
    PrePad('C169', '2', 'VCC3V3', 61.3500, 2.6000);
    PrePad('U1', 'P19', 'I2C-SDA', 50.9000, 9.8999);
    PrePad('U1', 'M19', 'I2C-SCL', 50.9000, 10.8999);
    PrePad('U1', 'M18', 'LED2', 50.4001, 10.8999);
    PrePad('U2', '60', '', 28.7500, 18.9750);
    PrePad('U2', '43', '', 34.9250, 15.8000);
    NetWanted('BTN', 'before');
    NetWanted('CHAN-CLK', 'before');
    NetWanted('GND', 'before');
    NetWanted('I2C-SCL', 'before');
    NetWanted('I2C-SDA', 'before');
    NetWanted('JA1', 'before');
    NetWanted('LED2', 'before');
    NetWanted('PMOD-1', 'before');
    NetWanted('PMOD-10', 'before');
    NetWanted('PMOD-2', 'before');
    NetWanted('PMOD-3', 'before');
    NetWanted('PMOD-4', 'before');
    NetWanted('PMOD-7', 'before');
    NetWanted('PMOD-8', 'before');
    NetWanted('PMOD-9', 'before');
    NetWanted('VCC3V3', 'before');
    AT := TStringList.Create; AV := TStringList.Create; RT := TStringList.Create; RV := TStringList.Create;
    AT.Sorted := True; AV.Sorted := True; RT.Sorted := True; RV.Sorted := True;
    LoadATAll; LoadAVAll; LoadRTAll; LoadRVAll;
    TotalsOk(5482, 1997, 'before');
    NoKeyYet;
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing (CopperRev5D): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad + #13#10 + Info);
        Exit;
    End;

    AddAll;
    Brd.ViewManager_FullUpdate;

    { ---- after ---- }
    CopperOk;
    TotalsOk(5614, 2026, 'after');
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE (CopperRev5D): ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad + #13#10 + Info)
    Else
        ShowMessage('CopperRev5D OK: placed 29 vias and 132 tracks on 16 nets.' + #13#10 + Info + 'Next: FabB5_Title > TitleRev5, then Tools > Polygon Pours > Repour All, FabB5_Conn > RebuildConnRev5, FabB5_Check > CheckRev5D, save.');
End;

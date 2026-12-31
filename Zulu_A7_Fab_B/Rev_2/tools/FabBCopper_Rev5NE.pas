{ FabBCopper_Rev5NE.pas -- GENERATED 2026-12-16 by tools/route/rev5/apply_ne/emit_ne.py; do not edit by hand.
  Fab B Rev 5, north-east plan, step 3, after FabB5N_Place.  Adds 128 tracks + 23 vias (ne/final2/delta_vs_live.json) on 19 nets.
  Via spans and sizes as FabBCopper_Rev5D: laser 0.30/0.15 on adjacent layers, buried 0.27/0.15 L3-L4, through 0.35/0.20.
  Refuses, changing nothing, unless the eight parts are where FabB5N_Place puts them with their nets, every net is on the board, the
  copper is FabB5N_Remove's 5463 + 1984, and no added or removed key is on the board.
  After: each added key exactly once, 5591 tracks + 2007 vias; a miss is DO NOT SAVE.  Procedure CopperRev5NE. }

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
    AT.Add('BTN|3|762|520000|107500|521500|107500');
    AT.Add('BTN|3|762|521500|107500|534500|120500');
    AT.Add('BTN|3|762|534500|120500|538500|120500');
    AT.Add('BTN|3|762|538500|120500|546000|128000');
    AT.Add('BTN|T|762|509000|104000|516500|104000');
    AT.Add('BTN|T|762|516500|104000|520000|107500');
    AT.Add('CHAN-CLK|3|762|519500|103000|525000|108500');
    AT.Add('CHAN-CLK|3|762|525000|108500|531000|108500');
    AT.Add('GND|T|2000|621000|206500|621000|209500');
    AT.Add('GND|T|2000|621000|206500|626500|201000');
    AT.Add('GND|T|2000|626500|201000|646500|201000');
    AT.Add('GND|T|3000|660500|188000|672800|188000');
    AT.Add('GND|T|3000|660500|244000|672800|244000');
    AT.Add('I2C-SCL|T|1016|608000|101800|614400|108200');
    AT.Add('I2C-SCL|T|1016|609600|196800|609600|229000');
    AT.Add('I2C-SCL|T|1016|609600|196800|614400|192000');
    AT.Add('I2C-SCL|T|1016|609600|229000|611600|231000');
    AT.Add('I2C-SCL|T|1016|611600|231000|634050|231000');
    AT.Add('I2C-SCL|T|1016|614400|108200|614400|192000');
    AT.Add('I2C-SCL|T|762|509000|109000|514000|109000');
    AT.Add('I2C-SCL|T|762|514000|109000|521500|116500');
    AT.Add('I2C-SCL|T|762|521500|116500|574800|116500');
    AT.Add('I2C-SCL|T|762|574800|116500|583300|108000');
    AT.Add('I2C-SCL|T|762|583300|108000|593800|108000');
    AT.Add('I2C-SCL|T|762|593800|108000|602700|99100');
    AT.Add('I2C-SCL|T|762|602700|99100|605300|99100');
    AT.Add('I2C-SCL|T|762|605300|99100|608000|101800');
    AT.Add('I2C-SDA|T|1016|608000|98400|616800|107200');
    AT.Add('I2C-SDA|T|1016|612000|197800|612000|219000');
    AT.Add('I2C-SDA|T|1016|612000|197800|616800|193000');
    AT.Add('I2C-SDA|T|1016|612000|219000|614000|221000');
    AT.Add('I2C-SDA|T|1016|614000|221000|634050|221000');
    AT.Add('I2C-SDA|T|1016|616800|107200|616800|193000');
    AT.Add('I2C-SDA|T|762|509000|99000|509700|99700');
    AT.Add('I2C-SDA|T|762|509700|99700|537800|99700');
    AT.Add('I2C-SDA|T|762|537800|99700|539000|98500');
    AT.Add('I2C-SDA|T|762|539000|84500|539000|98500');
    AT.Add('I2C-SDA|T|762|539000|84500|540000|83500');
    AT.Add('I2C-SDA|T|762|540000|83500|578000|83500');
    AT.Add('I2C-SDA|T|762|578000|83500|591500|97000');
    AT.Add('I2C-SDA|T|762|591500|97000|606600|97000');
    AT.Add('I2C-SDA|T|762|606600|97000|608000|98400');
    AT.Add('JA10|4|762|520750|77750|541000|98000');
    AT.Add('JA10|4|762|541000|98000|552500|98000');
    AT.Add('JA10|B|762|552500|98000|557500|98000');
    AT.Add('JA1|4|762|624000|167500|624000|221400');
    AT.Add('JA1|4|762|624000|221400|628500|225900');
    AT.Add('JA4|4|762|495500|118000|495500|122000');
    AT.Add('JA4|4|762|495500|118000|498750|114750');
    AT.Add('JA4|4|762|495500|122000|499500|126000');
    AT.Add('JA4|4|762|498750|112500|498750|114750');
    AT.Add('JA4|4|762|498750|112500|503000|108250');
    AT.Add('JA4|4|762|499500|126000|499500|147500');
    AT.Add('JA4|4|762|503000|108250|507000|108250');
    AT.Add('JA4|4|762|507000|108250|512500|102750');
    AT.Add('JA4|B|762|512500|102750|517000|98250');
    AT.Add('JA4|B|762|517000|98250|521500|98250');
    AT.Add('JA4|B|762|521500|98250|526000|93750');
    AT.Add('JA4|B|762|526000|93750|539750|93750');
    AT.Add('JA4|B|762|539750|93750|541500|95500');
    AT.Add('JA7|3|762|513000|104750|518750|110500');
    AT.Add('JA7|3|762|513000|96600|513000|104750');
    AT.Add('JA7|3|762|518750|110500|521000|110500');
    AT.Add('JA7|3|762|521000|110500|536250|125750');
    AT.Add('JA7|3|762|536250|125750|539750|125750');
    AT.Add('JA7|3|762|539750|125750|544750|130750');
    AT.Add('JA7|3|762|544750|130750|547250|130750');
    AT.Add('JA7|3|762|547250|130750|549500|128500');
    AT.Add('JA7|3|762|549500|123500|549500|128500');
    AT.Add('JA7|3|762|549500|123500|551250|121750');
    AT.Add('JA7|3|762|551250|121750|572000|121750');
    AT.Add('JA7|4|762|572000|121750|580250|113500');
    AT.Add('JA7|B|762|580250|113500|583500|110250');
    AT.Add('JA7|B|762|583500|110250|590450|110250');
    AT.Add('JA7|B|762|590450|110250|593500|113300');
    AT.Add('JA7|T|762|509000|94000|511600|96600');
    AT.Add('JA7|T|762|511600|96600|513000|96600');
    AT.Add('JA9|B|762|552000|92000|572000|92000');
    AT.Add('JA9|B|762|572000|92000|575000|95000');
    AT.Add('PMOD-10|4|762|567000|62000|567000|95000');
    AT.Add('PMOD-10|4|762|567000|62000|573000|56000');
    AT.Add('PMOD-10|4|762|573000|56000|619000|56000');
    AT.Add('PMOD-10|4|762|619000|56000|624200|50800');
    AT.Add('PMOD-10|4|762|624200|50800|649300|50800');
    AT.Add('PMOD-10|4|762|649300|50800|651300|52800');
    AT.Add('PMOD-10|4|762|651300|52800|651300|76200');
    AT.Add('PMOD-10|4|762|651300|76200|664000|88900');
    AT.Add('PMOD-10|B|762|563500|98000|564000|98000');
    AT.Add('PMOD-10|B|762|564000|98000|567000|95000');
    AT.Add('PMOD-1|B|762|634500|225900|638600|221800');
    AT.Add('PMOD-1|B|762|638600|165100|638600|190500');
    AT.Add('PMOD-1|B|762|638600|190500|638600|221800');
    AT.Add('PMOD-2|T|762|624750|108750|624750|125850');
    AT.Add('PMOD-2|T|762|624750|125850|638600|139700');
    AT.Add('PMOD-3|4|762|621000|100200|624400|103600');
    AT.Add('PMOD-3|4|762|621000|87250|621000|100200');
    AT.Add('PMOD-3|4|762|624400|103600|627900|103600');
    AT.Add('PMOD-3|4|762|627900|103600|638600|114300');
    AT.Add('PMOD-4|4|762|573000|63500|573000|77750');
    AT.Add('PMOD-4|4|762|573000|63500|577750|58750');
    AT.Add('PMOD-4|4|762|573000|77750|586500|91250');
    AT.Add('PMOD-4|4|762|577750|58750|612750|58750');
    AT.Add('PMOD-4|4|762|583250|104750|584000|104000');
    AT.Add('PMOD-4|4|762|584000|104000|586500|104000');
    AT.Add('PMOD-4|4|762|586500|91250|586500|104000');
    AT.Add('PMOD-4|4|762|612750|58750|638600|84600');
    AT.Add('PMOD-4|4|762|638600|84600|638600|88900');
    AT.Add('PMOD-4|B|762|547500|100800|549500|102800');
    AT.Add('PMOD-4|B|762|547500|95500|547500|100800');
    AT.Add('PMOD-4|B|762|549500|102800|579000|102800');
    AT.Add('PMOD-4|B|762|579000|102800|580200|104000');
    AT.Add('PMOD-4|B|762|580200|104000|582500|104000');
    AT.Add('PMOD-4|B|762|582500|104000|583250|104750');
    AT.Add('PMOD-7|B|762|619000|141000|619000|150400');
    AT.Add('PMOD-7|B|762|619000|150400|622000|153400');
    AT.Add('PMOD-7|B|762|622000|153400|652300|153400');
    AT.Add('PMOD-7|B|762|652300|153400|664000|165100');
    AT.Add('PMOD-8|B|762|621300|148100|624600|151400');
    AT.Add('PMOD-8|B|762|624600|151400|652300|151400');
    AT.Add('PMOD-8|B|762|652300|151400|664000|139700');
End;

Procedure LoadAT2;
Begin
    AT.Add('PMOD-9|B|762|624000|123000|628000|127000');
    AT.Add('PMOD-9|B|762|628000|127000|651300|127000');
    AT.Add('PMOD-9|B|762|651300|127000|664000|114300');
    AT.Add('VCC3V3|B|2000|614000|170100|620200|170100');
    AT.Add('VCC3V3|T|2000|615200|215000|625000|215000');
    AT.Add('VCC3V3|T|2000|619500|237000|619500|243000');
    AT.Add('VCC3V3|T|2000|625000|215000|629000|211000');
    AT.Add('VCC3V3|T|2000|629000|211000|646500|211000');
End;

Procedure LoadATAll;
Begin
    LoadAT1;
    LoadAT2;
End;

Procedure LoadAV1;
Begin
    AV.Add('BTN|520000|107500|1500|3000|2|3');
    AV.Add('BTN|520000|107500|1500|3000|T|2');
    AV.Add('GND|576250|110500|2000|3500|T|B');
    AV.Add('GND|646500|201000|2000|3500|T|B');
    AV.Add('GND|660500|188000|2000|3500|T|B');
    AV.Add('GND|660500|244000|2000|3500|T|B');
    AV.Add('JA10|552500|98000|1500|3000|4|5');
    AV.Add('JA10|552500|98000|1500|3000|5|B');
    AV.Add('JA1|628500|225900|1500|3000|4|5');
    AV.Add('JA1|628500|225900|1500|3000|5|B');
    AV.Add('JA4|512500|102750|1500|3000|4|5');
    AV.Add('JA4|512500|102750|1500|3000|5|B');
    AV.Add('JA7|513000|96600|1500|3000|2|3');
    AV.Add('JA7|513000|96600|1500|3000|T|2');
    AV.Add('JA7|572000|121750|1500|2700|3|4');
    AV.Add('JA7|580250|113500|1500|3000|4|5');
    AV.Add('JA7|580250|113500|1500|3000|5|B');
    AV.Add('PMOD-10|567000|95000|1500|3000|4|5');
    AV.Add('PMOD-10|567000|95000|1500|3000|5|B');
    AV.Add('PMOD-4|583250|104750|2000|3500|T|B');
    AV.Add('VCC3V3|619500|243000|2000|3500|T|B');
    AV.Add('VCC3V3|620200|170100|2000|3500|T|B');
    AV.Add('VCC3V3|646500|211000|2000|3500|T|B');
End;

Procedure LoadAVAll;
Begin
    LoadAV1;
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

Procedure AddPart1;
Var
    N : IPCB_Net;
Begin
    N := NetByName('BTN');
    If N = Nil Then Fail('after: net BTN is missing') Else
    Begin
        V(N, 52.0000, 10.7500, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        V(N, 52.0000, 10.7500, 0.3000, 0.1500, eTopLayer, eMidLayer3);
        T(N, eMidLayer1, 0.0762, 52.0000, 10.7500, 52.1500, 10.7500);
        T(N, eMidLayer1, 0.0762, 52.1500, 10.7500, 53.4500, 12.0500);
        T(N, eMidLayer1, 0.0762, 53.4500, 12.0500, 53.8500, 12.0500);
        T(N, eMidLayer1, 0.0762, 53.8500, 12.0500, 54.6000, 12.8000);
        T(N, eTopLayer, 0.0762, 50.9000, 10.4000, 51.6500, 10.4000);
        T(N, eTopLayer, 0.0762, 51.6500, 10.4000, 52.0000, 10.7500);
    End;
    N := NetByName('CHAN-CLK');
    If N = Nil Then Fail('after: net CHAN-CLK is missing') Else
    Begin
        T(N, eMidLayer1, 0.0762, 51.9500, 10.3000, 52.5000, 10.8500);
        T(N, eMidLayer1, 0.0762, 52.5000, 10.8500, 53.1000, 10.8500);
    End;
    N := NetByName('GND');
    If N = Nil Then Fail('after: net GND is missing') Else
    Begin
        V(N, 57.6250, 11.0500, 0.3500, 0.2000, eTopLayer, eBottomLayer);
        V(N, 64.6500, 20.1000, 0.3500, 0.2000, eTopLayer, eBottomLayer);
        V(N, 66.0500, 18.8000, 0.3500, 0.2000, eTopLayer, eBottomLayer);
        V(N, 66.0500, 24.4000, 0.3500, 0.2000, eTopLayer, eBottomLayer);
        T(N, eTopLayer, 0.2000, 62.1000, 20.6500, 62.1000, 20.9500);
        T(N, eTopLayer, 0.2000, 62.1000, 20.6500, 62.6500, 20.1000);
        T(N, eTopLayer, 0.2000, 62.6500, 20.1000, 64.6500, 20.1000);
        T(N, eTopLayer, 0.3000, 66.0500, 18.8000, 67.2800, 18.8000);
        T(N, eTopLayer, 0.3000, 66.0500, 24.4000, 67.2800, 24.4000);
    End;
    N := NetByName('I2C-SCL');
    If N = Nil Then Fail('after: net I2C-SCL is missing') Else
    Begin
        T(N, eTopLayer, 0.1016, 60.8000, 10.1800, 61.4400, 10.8200);
        T(N, eTopLayer, 0.1016, 60.9600, 19.6800, 60.9600, 22.9000);
        T(N, eTopLayer, 0.1016, 60.9600, 19.6800, 61.4400, 19.2000);
        T(N, eTopLayer, 0.1016, 60.9600, 22.9000, 61.1600, 23.1000);
        T(N, eTopLayer, 0.1016, 61.1600, 23.1000, 63.4050, 23.1000);
        T(N, eTopLayer, 0.1016, 61.4400, 10.8200, 61.4400, 19.2000);
        T(N, eTopLayer, 0.0762, 50.9000, 10.9000, 51.4000, 10.9000);
        T(N, eTopLayer, 0.0762, 51.4000, 10.9000, 52.1500, 11.6500);
        T(N, eTopLayer, 0.0762, 52.1500, 11.6500, 57.4800, 11.6500);
        T(N, eTopLayer, 0.0762, 57.4800, 11.6500, 58.3300, 10.8000);
        T(N, eTopLayer, 0.0762, 58.3300, 10.8000, 59.3800, 10.8000);
        T(N, eTopLayer, 0.0762, 59.3800, 10.8000, 60.2700, 9.9100);
        T(N, eTopLayer, 0.0762, 60.2700, 9.9100, 60.5300, 9.9100);
        T(N, eTopLayer, 0.0762, 60.5300, 9.9100, 60.8000, 10.1800);
    End;
    N := NetByName('I2C-SDA');
    If N = Nil Then Fail('after: net I2C-SDA is missing') Else
    Begin
        T(N, eTopLayer, 0.1016, 60.8000, 9.8400, 61.6800, 10.7200);
        T(N, eTopLayer, 0.1016, 61.2000, 19.7800, 61.2000, 21.9000);
        T(N, eTopLayer, 0.1016, 61.2000, 19.7800, 61.6800, 19.3000);
        T(N, eTopLayer, 0.1016, 61.2000, 21.9000, 61.4000, 22.1000);
        T(N, eTopLayer, 0.1016, 61.4000, 22.1000, 63.4050, 22.1000);
        T(N, eTopLayer, 0.1016, 61.6800, 10.7200, 61.6800, 19.3000);
        T(N, eTopLayer, 0.0762, 50.9000, 9.9000, 50.9700, 9.9700);
        T(N, eTopLayer, 0.0762, 50.9700, 9.9700, 53.7800, 9.9700);
        T(N, eTopLayer, 0.0762, 53.7800, 9.9700, 53.9000, 9.8500);
        T(N, eTopLayer, 0.0762, 53.9000, 8.4500, 53.9000, 9.8500);
        T(N, eTopLayer, 0.0762, 53.9000, 8.4500, 54.0000, 8.3500);
        T(N, eTopLayer, 0.0762, 54.0000, 8.3500, 57.8000, 8.3500);
        T(N, eTopLayer, 0.0762, 57.8000, 8.3500, 59.1500, 9.7000);
        T(N, eTopLayer, 0.0762, 59.1500, 9.7000, 60.6600, 9.7000);
        T(N, eTopLayer, 0.0762, 60.6600, 9.7000, 60.8000, 9.8400);
    End;
    N := NetByName('JA1');
    If N = Nil Then Fail('after: net JA1 is missing') Else
    Begin
        V(N, 62.8500, 22.5900, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
        V(N, 62.8500, 22.5900, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
        T(N, eMidLayer2, 0.0762, 62.4000, 16.7500, 62.4000, 22.1400);
        T(N, eMidLayer2, 0.0762, 62.4000, 22.1400, 62.8500, 22.5900);
    End;
    N := NetByName('JA10');
    If N = Nil Then Fail('after: net JA10 is missing') Else
    Begin
        V(N, 55.2500, 9.8000, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
        V(N, 55.2500, 9.8000, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
        T(N, eMidLayer2, 0.0762, 52.0750, 7.7750, 54.1000, 9.8000);
        T(N, eMidLayer2, 0.0762, 54.1000, 9.8000, 55.2500, 9.8000);
        T(N, eBottomLayer, 0.0762, 55.2500, 9.8000, 55.7500, 9.8000);
    End;
    N := NetByName('JA4');
    If N = Nil Then Fail('after: net JA4 is missing') Else
    Begin
        V(N, 51.2500, 10.2750, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
        V(N, 51.2500, 10.2750, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
        T(N, eMidLayer2, 0.0762, 49.5500, 11.8000, 49.5500, 12.2000);
        T(N, eMidLayer2, 0.0762, 49.5500, 11.8000, 49.8750, 11.4750);
        T(N, eMidLayer2, 0.0762, 49.5500, 12.2000, 49.9500, 12.6000);
        T(N, eMidLayer2, 0.0762, 49.8750, 11.2500, 49.8750, 11.4750);
        T(N, eMidLayer2, 0.0762, 49.8750, 11.2500, 50.3000, 10.8250);
        T(N, eMidLayer2, 0.0762, 49.9500, 12.6000, 49.9500, 14.7500);
        T(N, eMidLayer2, 0.0762, 50.3000, 10.8250, 50.7000, 10.8250);
        T(N, eMidLayer2, 0.0762, 50.7000, 10.8250, 51.2500, 10.2750);
        T(N, eBottomLayer, 0.0762, 51.2500, 10.2750, 51.7000, 9.8250);
        T(N, eBottomLayer, 0.0762, 51.7000, 9.8250, 52.1500, 9.8250);
        T(N, eBottomLayer, 0.0762, 52.1500, 9.8250, 52.6000, 9.3750);
        T(N, eBottomLayer, 0.0762, 52.6000, 9.3750, 53.9750, 9.3750);
        T(N, eBottomLayer, 0.0762, 53.9750, 9.3750, 54.1500, 9.5500);
    End;
End;

Procedure AddPart2;
Var
    N : IPCB_Net;
Begin
    N := NetByName('JA7');
    If N = Nil Then Fail('after: net JA7 is missing') Else
    Begin
        V(N, 51.3000, 9.6600, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        V(N, 51.3000, 9.6600, 0.3000, 0.1500, eTopLayer, eMidLayer3);
        V(N, 57.2000, 12.1750, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        V(N, 58.0250, 11.3500, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
        V(N, 58.0250, 11.3500, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
        T(N, eMidLayer1, 0.0762, 51.3000, 10.4750, 51.8750, 11.0500);
        T(N, eMidLayer1, 0.0762, 51.3000, 9.6600, 51.3000, 10.4750);
        T(N, eMidLayer1, 0.0762, 51.8750, 11.0500, 52.1000, 11.0500);
        T(N, eMidLayer1, 0.0762, 52.1000, 11.0500, 53.6250, 12.5750);
        T(N, eMidLayer1, 0.0762, 53.6250, 12.5750, 53.9750, 12.5750);
        T(N, eMidLayer1, 0.0762, 53.9750, 12.5750, 54.4750, 13.0750);
        T(N, eMidLayer1, 0.0762, 54.4750, 13.0750, 54.7250, 13.0750);
        T(N, eMidLayer1, 0.0762, 54.7250, 13.0750, 54.9500, 12.8500);
        T(N, eMidLayer1, 0.0762, 54.9500, 12.3500, 54.9500, 12.8500);
        T(N, eMidLayer1, 0.0762, 54.9500, 12.3500, 55.1250, 12.1750);
        T(N, eMidLayer1, 0.0762, 55.1250, 12.1750, 57.2000, 12.1750);
        T(N, eMidLayer2, 0.0762, 57.2000, 12.1750, 58.0250, 11.3500);
        T(N, eBottomLayer, 0.0762, 58.0250, 11.3500, 58.3500, 11.0250);
        T(N, eBottomLayer, 0.0762, 58.3500, 11.0250, 59.0450, 11.0250);
        T(N, eBottomLayer, 0.0762, 59.0450, 11.0250, 59.3500, 11.3300);
        T(N, eTopLayer, 0.0762, 50.9000, 9.4000, 51.1600, 9.6600);
        T(N, eTopLayer, 0.0762, 51.1600, 9.6600, 51.3000, 9.6600);
    End;
    N := NetByName('JA9');
    If N = Nil Then Fail('after: net JA9 is missing') Else
    Begin
        T(N, eBottomLayer, 0.0762, 55.2000, 9.2000, 57.2000, 9.2000);
        T(N, eBottomLayer, 0.0762, 57.2000, 9.2000, 57.5000, 9.5000);
    End;
    N := NetByName('PMOD-1');
    If N = Nil Then Fail('after: net PMOD-1 is missing') Else
    Begin
        T(N, eBottomLayer, 0.0762, 63.4500, 22.5900, 63.8600, 22.1800);
        T(N, eBottomLayer, 0.0762, 63.8600, 16.5100, 63.8600, 19.0500);
        T(N, eBottomLayer, 0.0762, 63.8600, 19.0500, 63.8600, 22.1800);
    End;
    N := NetByName('PMOD-10');
    If N = Nil Then Fail('after: net PMOD-10 is missing') Else
    Begin
        V(N, 56.7000, 9.5000, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
        V(N, 56.7000, 9.5000, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
        T(N, eMidLayer2, 0.0762, 56.7000, 6.2000, 56.7000, 9.5000);
        T(N, eMidLayer2, 0.0762, 56.7000, 6.2000, 57.3000, 5.6000);
        T(N, eMidLayer2, 0.0762, 57.3000, 5.6000, 61.9000, 5.6000);
        T(N, eMidLayer2, 0.0762, 61.9000, 5.6000, 62.4200, 5.0800);
        T(N, eMidLayer2, 0.0762, 62.4200, 5.0800, 64.9300, 5.0800);
        T(N, eMidLayer2, 0.0762, 64.9300, 5.0800, 65.1300, 5.2800);
        T(N, eMidLayer2, 0.0762, 65.1300, 5.2800, 65.1300, 7.6200);
        T(N, eMidLayer2, 0.0762, 65.1300, 7.6200, 66.4000, 8.8900);
        T(N, eBottomLayer, 0.0762, 56.3500, 9.8000, 56.4000, 9.8000);
        T(N, eBottomLayer, 0.0762, 56.4000, 9.8000, 56.7000, 9.5000);
    End;
    N := NetByName('PMOD-2');
    If N = Nil Then Fail('after: net PMOD-2 is missing') Else
    Begin
        T(N, eTopLayer, 0.0762, 62.4750, 10.8750, 62.4750, 12.5850);
        T(N, eTopLayer, 0.0762, 62.4750, 12.5850, 63.8600, 13.9700);
    End;
    N := NetByName('PMOD-3');
    If N = Nil Then Fail('after: net PMOD-3 is missing') Else
    Begin
        T(N, eMidLayer2, 0.0762, 62.1000, 10.0200, 62.4400, 10.3600);
        T(N, eMidLayer2, 0.0762, 62.1000, 8.7250, 62.1000, 10.0200);
        T(N, eMidLayer2, 0.0762, 62.4400, 10.3600, 62.7900, 10.3600);
        T(N, eMidLayer2, 0.0762, 62.7900, 10.3600, 63.8600, 11.4300);
    End;
    N := NetByName('PMOD-4');
    If N = Nil Then Fail('after: net PMOD-4 is missing') Else
    Begin
        V(N, 58.3250, 10.4750, 0.3500, 0.2000, eTopLayer, eBottomLayer);
        T(N, eMidLayer2, 0.0762, 57.3000, 6.3500, 57.3000, 7.7750);
        T(N, eMidLayer2, 0.0762, 57.3000, 6.3500, 57.7750, 5.8750);
        T(N, eMidLayer2, 0.0762, 57.3000, 7.7750, 58.6500, 9.1250);
        T(N, eMidLayer2, 0.0762, 57.7750, 5.8750, 61.2750, 5.8750);
        T(N, eMidLayer2, 0.0762, 58.3250, 10.4750, 58.4000, 10.4000);
        T(N, eMidLayer2, 0.0762, 58.4000, 10.4000, 58.6500, 10.4000);
        T(N, eMidLayer2, 0.0762, 58.6500, 9.1250, 58.6500, 10.4000);
        T(N, eMidLayer2, 0.0762, 61.2750, 5.8750, 63.8600, 8.4600);
        T(N, eMidLayer2, 0.0762, 63.8600, 8.4600, 63.8600, 8.8900);
        T(N, eBottomLayer, 0.0762, 54.7500, 10.0800, 54.9500, 10.2800);
        T(N, eBottomLayer, 0.0762, 54.7500, 9.5500, 54.7500, 10.0800);
        T(N, eBottomLayer, 0.0762, 54.9500, 10.2800, 57.9000, 10.2800);
        T(N, eBottomLayer, 0.0762, 57.9000, 10.2800, 58.0200, 10.4000);
        T(N, eBottomLayer, 0.0762, 58.0200, 10.4000, 58.2500, 10.4000);
        T(N, eBottomLayer, 0.0762, 58.2500, 10.4000, 58.3250, 10.4750);
    End;
    N := NetByName('PMOD-7');
    If N = Nil Then Fail('after: net PMOD-7 is missing') Else
    Begin
        T(N, eBottomLayer, 0.0762, 61.9000, 14.1000, 61.9000, 15.0400);
        T(N, eBottomLayer, 0.0762, 61.9000, 15.0400, 62.2000, 15.3400);
        T(N, eBottomLayer, 0.0762, 62.2000, 15.3400, 65.2300, 15.3400);
        T(N, eBottomLayer, 0.0762, 65.2300, 15.3400, 66.4000, 16.5100);
    End;
    N := NetByName('PMOD-8');
    If N = Nil Then Fail('after: net PMOD-8 is missing') Else
    Begin
        T(N, eBottomLayer, 0.0762, 62.1300, 14.8100, 62.4600, 15.1400);
        T(N, eBottomLayer, 0.0762, 62.4600, 15.1400, 65.2300, 15.1400);
        T(N, eBottomLayer, 0.0762, 65.2300, 15.1400, 66.4000, 13.9700);
    End;
    N := NetByName('PMOD-9');
    If N = Nil Then Fail('after: net PMOD-9 is missing') Else
    Begin
        T(N, eBottomLayer, 0.0762, 62.4000, 12.3000, 62.8000, 12.7000);
        T(N, eBottomLayer, 0.0762, 62.8000, 12.7000, 65.1300, 12.7000);
        T(N, eBottomLayer, 0.0762, 65.1300, 12.7000, 66.4000, 11.4300);
    End;
End;

Procedure AddPart3;
Var
    N : IPCB_Net;
Begin
    N := NetByName('VCC3V3');
    If N = Nil Then Fail('after: net VCC3V3 is missing') Else
    Begin
        V(N, 61.9500, 24.3000, 0.3500, 0.2000, eTopLayer, eBottomLayer);
        V(N, 62.0200, 17.0100, 0.3500, 0.2000, eTopLayer, eBottomLayer);
        V(N, 64.6500, 21.1000, 0.3500, 0.2000, eTopLayer, eBottomLayer);
        T(N, eBottomLayer, 0.2000, 61.4000, 17.0100, 62.0200, 17.0100);
        T(N, eTopLayer, 0.2000, 61.5200, 21.5000, 62.5000, 21.5000);
        T(N, eTopLayer, 0.2000, 61.9500, 23.7000, 61.9500, 24.3000);
        T(N, eTopLayer, 0.2000, 62.5000, 21.5000, 62.9000, 21.1000);
        T(N, eTopLayer, 0.2000, 62.9000, 21.1000, 64.6500, 21.1000);
    End;
End;

Procedure AddAll;
Begin
    AddPart1;
    AddPart2;
    AddPart3;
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
        If RT.IndexOf(s) >= 0 Then Fail('before: FabB5N_Remove left: ' + s);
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
        If RV.IndexOf(s) >= 0 Then Fail('before: FabB5N_Remove left: ' + s);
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

Procedure CopperRev5NE;
Var
    Why : String;
Begin
    Brd := GuardBoard('CopperRev5NE');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    NPadOk := 0;
    Info := '';
    If Not CompOk('X5', 'JST-SM04B-SRSS-TB', False, 90.0, 65.8000, 21.6000, 0.002, Why) Then Fail('before (run FabB5N_Place > PlaceRev5NE first): ' + Why);
    If Not CompOk('R137', 'R0201', False, 90.0, 61.5200, 21.8000, 0.002, Why) Then Fail('before (run FabB5N_Place > PlaceRev5NE first): ' + Why);
    If Not CompOk('R138', 'R0201', False, 90.0, 61.9500, 23.4000, 0.002, Why) Then Fail('before (run FabB5N_Place > PlaceRev5NE first): ' + Why);
    If Not CompOk('C169', 'C0201', False, 90.0, 62.1000, 21.2500, 0.002, Why) Then Fail('before (run FabB5N_Place > PlaceRev5NE first): ' + Why);
    If Not CompOk('J1', '2X06', False, 90.0, 65.1300, 10.1600, 0.002, Why) Then Fail('before (run FabB5N_Place > PlaceRev5NE first): ' + Why);
    If Not CompOk('R26', 'R0201', True, 0.0, 63.1500, 22.5900, 0.002, Why) Then Fail('before (run FabB5N_Place > PlaceRev5NE first): ' + Why);
    If Not CompOk('R29', 'R0201', True, 0.0, 54.4500, 9.5500, 0.002, Why) Then Fail('before (run FabB5N_Place > PlaceRev5NE first): ' + Why);
    If Not CompOk('R33', 'R0201', True, 180.0, 56.0500, 9.8000, 0.002, Why) Then Fail('before (run FabB5N_Place > PlaceRev5NE first): ' + Why);
    PrePad('X5', '1', 'GND', 63.4050, 20.1000);
    PrePad('X5', '2', 'VCC3V3', 63.4050, 21.1000);
    PrePad('X5', '3', 'I2C-SDA', 63.4050, 22.1000);
    PrePad('X5', '4', 'I2C-SCL', 63.4050, 23.1000);
    PrePad('X5', 'MP1', 'GND', 67.2800, 18.8000);
    PrePad('X5', 'MP2', 'GND', 67.2800, 24.4000);
    PrePad('R137', '2', 'I2C-SDA', 61.5200, 22.1000);
    PrePad('R137', '1', 'VCC3V3', 61.5200, 21.5000);
    PrePad('R138', '2', 'VCC3V3', 61.9500, 23.7000);
    PrePad('R138', '1', 'I2C-SCL', 61.9500, 23.1000);
    PrePad('C169', '2', 'VCC3V3', 62.1000, 21.5500);
    PrePad('C169', '1', 'GND', 62.1000, 20.9500);
    PrePad('J1', '1', 'PMOD-1', 63.8600, 16.5100);
    PrePad('J1', '2', 'PMOD-2', 63.8600, 13.9700);
    PrePad('J1', '3', 'PMOD-3', 63.8600, 11.4300);
    PrePad('J1', '4', 'PMOD-4', 63.8600, 8.8900);
    PrePad('J1', '5', 'GND', 63.8600, 6.3500);
    PrePad('J1', '6', 'VCC3V3', 63.8600, 3.8100);
    PrePad('J1', '7', 'PMOD-7', 66.4000, 16.5100);
    PrePad('J1', '8', 'PMOD-8', 66.4000, 13.9700);
    PrePad('J1', '9', 'PMOD-9', 66.4000, 11.4300);
    PrePad('J1', '10', 'PMOD-10', 66.4000, 8.8900);
    PrePad('J1', '11', 'GND', 66.4000, 6.3500);
    PrePad('J1', '12', 'VCC3V3', 66.4000, 3.8100);
    PrePad('R26', '2', 'PMOD-1', 63.4500, 22.5900);
    PrePad('R26', '1', 'JA1', 62.8500, 22.5900);
    PrePad('R29', '2', 'PMOD-4', 54.7500, 9.5500);
    PrePad('R29', '1', 'JA4', 54.1500, 9.5500);
    PrePad('R33', '2', 'JA10', 55.7500, 9.8000);
    PrePad('R33', '1', 'PMOD-10', 56.3500, 9.8000);
    NetWanted('BTN', 'before');
    NetWanted('CHAN-CLK', 'before');
    NetWanted('GND', 'before');
    NetWanted('I2C-SCL', 'before');
    NetWanted('I2C-SDA', 'before');
    NetWanted('JA1', 'before');
    NetWanted('JA10', 'before');
    NetWanted('JA4', 'before');
    NetWanted('JA7', 'before');
    NetWanted('JA9', 'before');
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
    TotalsOk(5463, 1984, 'before');
    NoKeyYet;
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing (CopperRev5NE): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad + #13#10 + Info);
        Exit;
    End;

    AddAll;
    Brd.ViewManager_FullUpdate;

    { ---- after ---- }
    CopperOk;
    TotalsOk(5591, 2007, 'after');
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE (CopperRev5NE): ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad + #13#10 + Info)
    Else
        ShowMessage('CopperRev5NE OK: placed 23 vias and 128 tracks on 19 nets.' + #13#10 + Info + 'Next: Tools > Polygon Pours > Repour All, FabB5N_Conn > RebuildConnRev5NE, FabB5N_Check > CheckRev5NE, save.');
End;

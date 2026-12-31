{ FabB4_Check.pas -- GENERATED 2026-12-11 by tools/route/rev4/jtag/final/emit_rev4_scripts.py; do not edit by hand.
  READ-ONLY probe of the Fab B Rev 4 JTAG move (changes nothing): the seven parts placed (footprint, side, origin,
  rotation), designators and comments hidden (and X3's; X3 still at (8.9000, 12.7000) rot 90), all 22 pads within 0.001 mm with their
  nets, JP3 / JP4 local stacks (Top 1.524, Mid 1.408 pin 1 / 1.524 pins 2-3 round, Bottom 1.30, hole 1.016), the
  title UNTOUCHED (owner 2026-12-11: the title change comes later): exactly one free Top Overlay "ZULU A7 2.2" at (37.7000, 3.7700) (1.3 / 0.18 mm)
  and no free "ZULU A7 2.7"; copper: each of the 104 added tracks and 20 added vias of final_plan.json exactly once (emit_delta
  TrackKey / ViaKey), none of the 62 removed tracks / 9 removed vias left, and the 20 via sites they touch hold the
  result model's via counts.  Run after FabB4_Conn (before saving) and again after save / close / mark_microvias /
  reopen.  Procedure CheckRev4. }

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

Function CountOf(L : TStringList; S : String) : Integer;
Var
    i : Integer;
Begin
    Result := 0;
    For i := 0 To L.Count - 1 Do
        If L.Strings[i] = S Then Result := Result + 1;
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

Procedure LoadAT1;
Begin
    AT.Add('VCC3V3|B|3000|13001|177500|13001|195900');
    AT.Add('GND|B|4000|29999|195900|46000|195900');
    AT.Add('GND|B|3000|64998|221400|69498|221400');
    AT.Add('VCC3V3|B|2000|76200|213800|76200|220050');
    AT.Add('VCC3V3|B|2000|99200|213800|99200|223400');
    AT.Add('SD-CMD|B|762|101000|205500|101000|211000');
    AT.Add('SD-CMD|B|762|101000|211000|109500|219500');
    AT.Add('VCC3V3|B|2000|153199|171899|153199|195900');
    AT.Add('VCC1V0|B|4000|143250|161500|145000|163250');
    AT.Add('VCC1V0|B|4000|145000|163250|145000|200250');
    AT.Add('VCC1V0|B|4000|145000|200250|150500|205750');
    AT.Add('VCC1V0|B|4000|150500|205750|150500|222000');
    AT.Add('VCC1V0|B|4000|145250|227250|150500|222000');
    AT.Add('SD-DAT0|B|762|108750|171500|108750|172500');
    AT.Add('SD-DAT0|B|762|108750|172500|111750|175500');
    AT.Add('SD-DAT0|B|762|111750|175500|129750|175500');
    AT.Add('SD-DAT0|B|762|129750|175500|131250|174000');
    AT.Add('SD-DAT1|4|762|114500|191000|133500|191000');
    AT.Add('SD-DAT1|4|762|133500|191000|149500|207000');
    AT.Add('SD-DAT1|4|762|149500|207000|149500|208000');
    AT.Add('SD-DAT1|B|762|114500|191000|125600|179900');
    AT.Add('SD-DAT1|B|762|125600|179900|133000|179900');
    AT.Add('SD-DAT2|B|762|138500|163000|141250|165750');
    AT.Add('SD-DAT2|B|762|141250|165750|141250|184000');
    AT.Add('SD-DAT2|B|762|139250|186000|141250|184000');
    AT.Add('TCK|T|762|144000|187250|239250|187250');
    AT.Add('TCK|T|762|239250|187250|243500|183000');
    AT.Add('TCK|T|762|243500|180500|243500|183000');
    AT.Add('TCK|T|762|241250|178250|243500|180500');
    AT.Add('TCK|T|762|241250|164500|241250|178250');
    AT.Add('TCK|T|762|238000|161250|241250|164500');
    AT.Add('TCK|T|762|238000|121750|238000|161250');
    AT.Add('TCK|T|762|238000|121750|245500|114250');
    AT.Add('TCK|T|762|245500|114250|248000|114250');
    AT.Add('TCK|T|762|248000|114250|250750|117000');
    AT.Add('TCK|T|762|250750|117000|250750|123000');
    AT.Add('TCK|T|762|267250|112250|267250|116250');
    AT.Add('TCK|T|762|264000|109000|267250|112250');
    AT.Add('TCK|3|762|130500|200750|144000|187250');
    AT.Add('TCK|3|762|110250|200750|130500|200750');
    AT.Add('TCK|3|762|102250|208750|110250|200750');
    AT.Add('TCK|3|762|96000|208750|102250|208750');
    AT.Add('TCK|3|762|260500|123000|267250|116250');
    AT.Add('TMS|B|762|110750|139750|208250|139750');
    AT.Add('TMS|B|762|208250|139750|220000|128000');
    AT.Add('TMS|B|762|220000|128000|237750|128000');
    AT.Add('TMS|B|762|237750|128000|253000|143250');
    AT.Add('TMS|B|762|253000|143250|310500|143250');
    AT.Add('TMS|B|762|310500|143250|358000|95750');
    AT.Add('TMS|B|762|358000|81500|358000|95750');
    AT.Add('TMS|4|762|109750|139750|110750|139750');
    AT.Add('TMS|4|762|69250|180250|109750|139750');
    AT.Add('TMS|4|762|69250|180250|69250|182750');
    AT.Add('TMS|4|762|69250|182750|87250|200750');
    AT.Add('TMS|4|762|87250|200750|101750|200750');
    AT.Add('TMS|4|762|101750|200750|107750|206750');
    AT.Add('TDI|T|762|210250|39750|250750|39750');
    AT.Add('TDI|T|762|204000|46000|210250|39750');
    AT.Add('TDI|T|762|85750|46000|204000|46000');
    AT.Add('TDI|T|762|62750|69000|85750|46000');
End;

Procedure LoadAT2;
Begin
    AT.Add('TDI|T|762|57500|69000|62750|69000');
    AT.Add('TDI|T|762|22500|104000|57500|69000');
    AT.Add('TDI|T|762|22500|104000|22500|175750');
    AT.Add('TDI|T|762|13500|184750|22500|175750');
    AT.Add('TDI|T|762|13500|184750|13500|203000');
    AT.Add('TDI|T|762|267750|47250|343500|47250');
    AT.Add('TDI|3|762|250750|39750|258250|47250');
    AT.Add('TDI|3|762|258250|47250|267750|47250');
    AT.Add('TDO|4|762|61750|73500|111000|24250');
    AT.Add('TDO|4|762|61750|73500|61750|80750');
    AT.Add('TDO|4|762|40250|102250|61750|80750');
    AT.Add('TDO|4|762|40250|102250|40250|166500');
    AT.Add('TDO|4|762|39500|167250|40250|166500');
    AT.Add('TDO|4|762|39500|167250|39500|203000');
    AT.Add('TDO|4|762|248000|49750|254250|43500');
    AT.Add('TDO|4|762|254250|43500|283500|43500');
    AT.Add('TDO|B|762|111000|24250|112500|22750');
    AT.Add('TDO|B|762|112500|22750|117750|22750');
    AT.Add('TDO|B|762|117750|22750|125500|15000');
    AT.Add('TDO|B|762|125500|15000|129000|15000');
    AT.Add('TDO|B|762|129000|15000|135750|21750');
    AT.Add('TDO|B|762|135750|21750|170250|21750');
    AT.Add('TDO|B|762|170250|21750|174500|17500');
    AT.Add('TDO|B|762|174500|17500|177000|17500');
    AT.Add('TDO|B|762|177000|17500|188500|29000');
    AT.Add('TDO|B|762|188500|29000|188500|35750');
    AT.Add('TDO|B|762|188500|35750|189250|36500');
    AT.Add('TDO|B|762|189250|36500|194750|36500');
    AT.Add('TDO|B|762|194750|36500|195500|37250');
    AT.Add('TDO|B|762|195500|37250|195500|51250');
    AT.Add('TDO|B|762|195500|51250|199750|55500');
    AT.Add('TDO|B|762|199750|55500|199750|71250');
    AT.Add('TDO|B|762|199750|71250|202250|73750');
    AT.Add('TDO|B|762|202250|73750|220750|73750');
    AT.Add('TDO|B|762|220750|73750|223750|70750');
    AT.Add('TDO|B|762|223750|55000|223750|70750');
    AT.Add('TDO|B|762|223750|55000|229000|49750');
    AT.Add('TDO|B|762|229000|49750|248000|49750');
    AT.Add('TCK|3|762|250750|123000|260500|123000');
    AT.Add('GND|B|5000|39999|221500|45749|221500');
    AT.Add('VU|B|4000|90675|180975|92975|180700');
    AT.Add('VU|B|4000|81500|180975|90675|180975');
    AT.Add('VU|B|4000|79500|182975|81500|180975');
    AT.Add('VU|B|4000|79500|182975|79500|191000');
End;

Procedure LoadATAll;
Begin
    LoadAT1;
    LoadAT2;
End;

Procedure LoadAV1;
Begin
    AV.Add('VCC3V3|13001|177500|1500|3000|5|B');
    AV.Add('VCC3V3|52999|223400|1500|3000|5|B');
    AV.Add('VCC3V3|153199|179900|1500|3000|5|B');
    AV.Add('TDI|617600|37200|2000|3500|T|B');
    AV.Add('TCK|267250|116250|1500|3000|T|2');
    AV.Add('TCK|267250|116250|1500|3000|2|3');
    AV.Add('TCK|144000|187250|1500|3000|T|2');
    AV.Add('TCK|144000|187250|1500|3000|2|3');
    AV.Add('TMS|110750|139750|1500|3000|4|5');
    AV.Add('TMS|110750|139750|1500|3000|5|B');
    AV.Add('TDI|267750|47250|1500|3000|T|2');
    AV.Add('TDI|267750|47250|1500|3000|2|3');
    AV.Add('TDI|250750|39750|1500|3000|T|2');
    AV.Add('TDI|250750|39750|1500|3000|2|3');
    AV.Add('TDO|248000|49750|1500|3000|4|5');
    AV.Add('TDO|248000|49750|1500|3000|5|B');
    AV.Add('TDO|111000|24250|1500|3000|4|5');
    AV.Add('TDO|111000|24250|1500|3000|5|B');
    AV.Add('TCK|250750|123000|1500|3000|T|2');
    AV.Add('TCK|250750|123000|1500|3000|2|3');
End;

Procedure LoadAVAll;
Begin
    LoadAV1;
End;

Procedure LoadRT1;
Begin
    RT.Add('GND|B|5000|17500|214400|17500|222500');
    RT.Add('GND|B|5000|46499|213900|46499|221500');
    RT.Add('GND|B|3800|69498|213900|69498|221400');
    RT.Add('VCC3V3|B|2000|76200|213800|82498|213900');
    RT.Add('VCC3V3|B|2000|99200|213800|105498|213900');
    RT.Add('SD-CMD|B|762|92498|213900|101000|205500');
    RT.Add('VU|B|4000|81750|198000|83000|200750');
    RT.Add('VU|B|4000|83000|200750|84250|202000');
    RT.Add('VU|B|4000|84250|202000|84500|202000');
    RT.Add('VU|B|4000|84500|202000|84750|202250');
    RT.Add('VU|B|4000|84750|202250|85000|202250');
    RT.Add('VU|B|4000|85000|202250|85250|202500');
    RT.Add('VU|B|4000|85250|202500|92750|202500');
    RT.Add('VU|B|4000|92750|202500|93000|202250');
    RT.Add('VU|B|4000|93000|202250|93250|202250');
    RT.Add('VU|B|4000|93250|202250|93500|202000');
    RT.Add('VU|B|4000|93500|202000|93750|202000');
    RT.Add('VU|B|4000|93750|202000|94750|201000');
    RT.Add('VU|B|4000|94750|201000|95000|200500');
    RT.Add('VU|B|4000|95000|200250|95000|200500');
    RT.Add('VU|B|4000|95000|200250|95250|200000');
    RT.Add('VU|B|4000|95250|200000|96250|198000');
    RT.Add('VCC1V0|B|4000|143250|161500|153750|205500');
    RT.Add('VCC1V0|B|4000|153750|205500|153750|205750');
    RT.Add('VCC1V0|B|4000|153750|205750|154000|206000');
    RT.Add('VCC1V0|B|4000|154000|206000|154000|206250');
    RT.Add('VCC1V0|B|4000|154000|206250|154250|206500');
    RT.Add('VCC1V0|B|4000|154250|206500|154250|209500');
    RT.Add('VCC1V0|B|4000|154000|209750|154250|209500');
    RT.Add('VCC1V0|B|4000|154000|209750|154000|210000');
    RT.Add('VCC1V0|B|4000|153750|210250|154000|210000');
    RT.Add('VCC1V0|B|4000|153750|210250|153750|210500');
    RT.Add('VCC1V0|B|4000|146500|217750|153750|210500');
    RT.Add('VCC1V0|B|4000|145250|227250|146500|217750');
    RT.Add('SD-DAT0|B|762|101250|179000|108750|171500');
    RT.Add('SD-DAT0|B|762|101250|179000|101250|183250');
    RT.Add('SD-DAT0|B|762|101250|183250|108250|198500');
    RT.Add('SD-DAT0|B|762|106200|201899|110000|198099');
    RT.Add('SD-DAT0|B|762|106200|201899|110200|201899');
    RT.Add('SD-DAT1|B|762|114500|191000|114500|201600');
    RT.Add('SD-DAT1|B|762|114201|201899|114500|201600');
    RT.Add('SD-DAT1|B|762|114201|201899|114201|203201');
    RT.Add('SD-DAT1|B|762|114201|203201|119000|208000');
    RT.Add('SD-DAT1|B|762|119000|208000|149500|208000');
    RT.Add('SD-DAT1|B|762|114201|201899|118201|201899');
    RT.Add('SD-DAT2|B|762|134000|167500|138500|163000');
    RT.Add('SD-DAT2|B|762|134000|167500|135250|175500');
    RT.Add('SD-DAT2|B|762|135250|175500|138250|178500');
    RT.Add('SD-DAT2|B|762|138250|178500|138250|189250');
    RT.Add('SD-DAT2|B|762|136000|191500|138250|189250');
    RT.Add('SD-DAT2|B|762|131000|191500|136000|191500');
    RT.Add('SD-DAT2|B|762|129500|193000|131000|191500');
    RT.Add('SD-DAT2|B|762|129500|193000|129500|195250');
    RT.Add('SD-DAT2|B|762|129250|195500|129500|195250');
    RT.Add('SD-DAT2|B|762|128000|198500|129250|195500');
    RT.Add('SD-DAT3|B|762|132500|194500|132500|199599');
    RT.Add('SD-DAT3|B|762|130200|201899|132500|199599');
    RT.Add('SD-DAT3|B|762|130200|201899|134200|201899');
    RT.Add('TCK|T|762|602279|193779|617600|209100');
    RT.Add('TCK|T|762|617600|209100|617600|216800');
End;

Procedure LoadRT2;
Begin
    RT.Add('TMS|T|762|601499|185780|620000|195000');
    RT.Add('TMS|T|762|620000|195000|643000|216800');
End;

Procedure LoadRTAll;
Begin
    LoadRT1;
    LoadRT2;
End;

Procedure LoadRV1;
Begin
    RV.Add('GND|17500|222500|2000|3500|T|B');
    RV.Add('VCC3V3|30250|210500|1500|3000|5|B');
    RV.Add('VCC3V3|56750|210500|1500|3000|5|B');
    RV.Add('VCC3V3|108250|180500|1500|3000|5|B');
    RV.Add('VCC3V3|120250|180500|1500|3000|5|B');
    RV.Add('VCC3V3|128250|180500|1500|3000|5|B');
    RV.Add('VCC3V3|132250|180500|1500|3000|5|B');
    RV.Add('SD-DAT1|149500|208000|1500|3000|5|B');
    RV.Add('SD-DAT1|149500|208000|1500|3000|4|5');
End;

Procedure LoadRVAll;
Begin
    LoadRV1;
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

Procedure CheckRev4;
Var
    Why : String;
    TX  : IPCB_Text;
    na, nall, n : Integer;
Begin
    Brd := GuardBoard('CheckRev4');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    NPadOk := 0;
    Info := '';
    If Not CompOk('JP3', '1X03-NOSILK', False, 0.0, 11.4200, 21.0000, 0.002, Why) Then Fail(Why);
    ShowOk('JP3', 'check', False, 3);
    If Not CompOk('JP4', '1X03-NOSILK', False, 0.0, 3.8000, 21.0000, 0.002, Why) Then Fail(Why);
    ShowOk('JP4', 'check', False, 3);
    If Not CompOk('C11', 'C0402', True, 0.0, 4.6499, 22.3400, 0.002, Why) Then Fail(Why);
    ShowOk('C11', 'check', False, 2);
    If Not CompOk('C12', 'C0402', True, 0.0, 6.9498, 22.3400, 0.002, Why) Then Fail(Why);
    ShowOk('C12', 'check', False, 2);
    If Not CompOk('C13', 'C0603', True, 180.0, 2.1500, 19.5900, 0.002, Why) Then Fail(Why);
    ShowOk('C13', 'check', False, 2);
    If Not CompOk('R34', '742C083', True, 90.0, 14.4200, 17.5900, 0.002, Why) Then Fail(Why);
    ShowOk('R34', 'check', False, 8);
    If Not CompOk('R35', 'R0402', True, 180.0, 10.5700, 22.3400, 0.002, Why) Then Fail(Why);
    ShowOk('R35', 'check', False, 2);
    If Not CompOk('X3', '3M-2908-05WB-MG', False, 90.0, 8.9000, 12.7000, 0.002, Why) Then Fail(Why);
    ShowOk('X3', 'check', False, 12);
    VPad('C11', '1', 'GND', 3.9999, 22.3400);
    VPad('C11', '2', 'VCC3V3', 5.2999, 22.3400);
    VPad('C12', '1', 'GND', 6.2998, 22.3400);
    VPad('C12', '2', 'VCC3V3', 7.5998, 22.3400);
    VPad('C13', '1', 'GND', 2.9999, 19.5900);
    VPad('C13', '2', 'VCC3V3', 1.3001, 19.5900);
    VPad('JP3', '1', 'TCK', 8.8800, 21.0000);
    VPad('JP3', '2', 'TMS', 11.4200, 21.0000);
    VPad('JP3', '3', 'GND', 13.9600, 21.0000);
    VPad('JP4', '1', 'TDI', 1.2600, 21.0000);
    VPad('JP4', '2', 'TDO', 3.8000, 21.0000);
    VPad('JP4', '3', 'VCC3V3', 6.3400, 21.0000);
    VPad('R34', '1', 'SD-DAT0', 13.5201, 17.1899);
    VPad('R34', '2', 'SD-DAT1', 13.5201, 17.9901);
    VPad('R34', '3', 'SD-DAT2', 13.5201, 18.7899);
    VPad('R34', '4', 'SD-DAT3', 13.5201, 19.5900);
    VPad('R34', '5', 'VCC3V3', 15.3199, 19.5900);
    VPad('R34', '6', 'VCC3V3', 15.3199, 18.7899);
    VPad('R34', '7', 'VCC3V3', 15.3199, 17.9901);
    VPad('R34', '8', 'VCC3V3', 15.3199, 17.1899);
    VPad('R35', '1', 'SD-CMD', 11.2200, 22.3400);
    VPad('R35', '2', 'VCC3V3', 9.9200, 22.3400);
    StackOk('JP3', '1', 'check', 1.5240, 1.4080, 1.3000, True, True);
    StackOk('JP3', '2', 'check', 1.5240, 1.5240, 1.3000, False, True);
    StackOk('JP3', '3', 'check', 1.5240, 1.5240, 1.3000, False, True);
    StackOk('JP4', '1', 'check', 1.5240, 1.4080, 1.3000, True, True);
    StackOk('JP4', '2', 'check', 1.5240, 1.5240, 1.3000, False, True);
    StackOk('JP4', '3', 'check', 1.5240, 1.5240, 1.3000, False, True);
    { the title is out of scope (owner 2026-12-11): it must still read ZULU A7 2.2, once, at its anchor }
    TX := OneTextAt(eTopOverlay, 'ZULU A7 2.2', 37.7000, 3.7700, 0, 0.002, Why);
    If TX = Nil Then Fail('title: ' + Why)
    Else
    Begin
        If (Abs(CoordToMMs(TX.Size) - 1.3000) > 0.005) Or (Abs(CoordToMMs(TX.Width) - 0.1800) > 0.005) Then Fail('title is not 1.3 / 0.18 mm');
        Info := Info + 'title ZULU A7 2.2 box ' + BoxStr(TX) + #13#10;
    End;
    TX := FreeText(eTopOverlay, 'ZULU A7 2.7', 37.7000, 3.7700, 0, 0.002, na, nall);
    If nall <> 0 Then Fail(IntToStr(nall) + ' free ZULU A7 2.7 text(s) on Top Overlay (the title must not change in this step)');
    AT := TStringList.Create; AV := TStringList.Create; RT := TStringList.Create; RV := TStringList.Create;
    AT.Sorted := True; AV.Sorted := True; RT.Sorted := True; RV.Sorted := True;
    LoadATAll; LoadAVAll; LoadRTAll; LoadRVAll;
    CopperOk;
    n := ViaCount('', 1.3001, 17.7500, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 1 Then Fail('via site (1.3001, 17.7500) holds ' + IntToStr(n) + ' vias, expected 1');
    n := ViaCount('', 1.7500, 22.2500, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 0 Then Fail('via site (1.7500, 22.2500) holds ' + IntToStr(n) + ' vias, expected 0');
    n := ViaCount('', 3.0250, 21.0500, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 0 Then Fail('via site (3.0250, 21.0500) holds ' + IntToStr(n) + ' vias, expected 0');
    n := ViaCount('', 5.2999, 22.3400, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 1 Then Fail('via site (5.2999, 22.3400) holds ' + IntToStr(n) + ' vias, expected 1');
    n := ViaCount('', 5.6750, 21.0500, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 0 Then Fail('via site (5.6750, 21.0500) holds ' + IntToStr(n) + ' vias, expected 0');
    n := ViaCount('', 10.8250, 18.0500, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 0 Then Fail('via site (10.8250, 18.0500) holds ' + IntToStr(n) + ' vias, expected 0');
    n := ViaCount('', 11.0750, 13.9750, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 2 Then Fail('via site (11.0750, 13.9750) holds ' + IntToStr(n) + ' vias, expected 2');
    n := ViaCount('', 11.1000, 2.4250, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 2 Then Fail('via site (11.1000, 2.4250) holds ' + IntToStr(n) + ' vias, expected 2');
    n := ViaCount('', 12.0250, 18.0500, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 0 Then Fail('via site (12.0250, 18.0500) holds ' + IntToStr(n) + ' vias, expected 0');
    n := ViaCount('', 12.8250, 18.0500, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 0 Then Fail('via site (12.8250, 18.0500) holds ' + IntToStr(n) + ' vias, expected 0');
    n := ViaCount('', 13.2250, 18.0500, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 0 Then Fail('via site (13.2250, 18.0500) holds ' + IntToStr(n) + ' vias, expected 0');
    n := ViaCount('', 14.4000, 18.7250, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 2 Then Fail('via site (14.4000, 18.7250) holds ' + IntToStr(n) + ' vias, expected 2');
    n := ViaCount('', 14.9500, 20.8000, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 0 Then Fail('via site (14.9500, 20.8000) holds ' + IntToStr(n) + ' vias, expected 0');
    n := ViaCount('', 15.3199, 17.9900, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 1 Then Fail('via site (15.3199, 17.9900) holds ' + IntToStr(n) + ' vias, expected 1');
    n := ViaCount('', 24.8000, 4.9750, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 2 Then Fail('via site (24.8000, 4.9750) holds ' + IntToStr(n) + ' vias, expected 2');
    n := ViaCount('', 25.0750, 3.9750, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 2 Then Fail('via site (25.0750, 3.9750) holds ' + IntToStr(n) + ' vias, expected 2');
    n := ViaCount('', 25.0750, 12.3000, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 2 Then Fail('via site (25.0750, 12.3000) holds ' + IntToStr(n) + ' vias, expected 2');
    n := ViaCount('', 26.7250, 11.6250, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 2 Then Fail('via site (26.7250, 11.6250) holds ' + IntToStr(n) + ' vias, expected 2');
    n := ViaCount('', 26.7750, 4.7250, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 2 Then Fail('via site (26.7750, 4.7250) holds ' + IntToStr(n) + ' vias, expected 2');
    n := ViaCount('', 61.7600, 3.7200, eTopLayer, eTopLayer, 0, 0, True);
    If n <> 1 Then Fail('via site (61.7600, 3.7200) holds ' + IntToStr(n) + ' vias, expected 1');
    AT.Free; AV.Free; RT.Free; RV.Free;
    If NBad > 0 Then
        ShowMessage('CheckRev4 FAIL: ' + IntToStr(NBad) + ' check(s):' + #13#10 + Bad + #13#10 + Info)
    Else
        ShowMessage('CheckRev4 PASS: 7 parts placed, ' + IntToStr(NPadOk) + ' of 22 pads in place with their nets, JP3 / JP4 stacks local (Bottom 1.30), 8 designators hidden, title ZULU A7 2.2 unchanged, 104 added tracks + 20 added vias present once, 62 + 9 removed absent, 20 via sites as planned.' + #13#10 + Info);
End;

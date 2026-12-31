{ FabB5_Remove.pas -- GENERATED 2026-12-15 by tools/route/rev5/apply/emit_rev5.py; do not edit by hand.
  Fab B Rev 5, plan D, step 1 of the PCB work: run on the released Rev 4 copper, BEFORE the ECO.
  Removes the plan's 243 tracks + 58 vias (stemma/D/plan.json remove / remove_vias, OLD net names): all copper of FT-PWREN#,
  UART_FT_DTR# and LED2, and the parts of BTN, CHAN-CLK, JA1 and the Pmod nets that plan D re-lays.
  Refuses, changing nothing, unless: J1 and R26 are at their Rev 4 places, X5 / R137 / R138 / C169 are not on the board, the five
  pads still carry the old nets, the board holds 5725 routed tracks + 2055 vias, and EVERY removal key selects exactly one object.
  After: none of the keys is left and the board holds 5482 + 1997; a miss is DO NOT SAVE.
  Keys (0.1 um): net|layer|width|x1|y1|x2|y2 and net|x|y|hole|size|low|high, as FabBCopper_Rev4J1.  Procedure RemoveRev5D. }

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

Procedure AbsentOk(Ref : String);
Begin
    If Brd.GetPcbComponentByRefDes(Ref) <> Nil Then Fail('before: ' + Ref + ' is already on the board (this script runs BEFORE the ECO)');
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

Procedure RemoveRev5D;
Var
    Why, s : String;
    It : IPCB_BoardIterator;
    K  : IPCB_Track;
    KV : IPCB_Via;
    i  : Integer;
Begin
    Brd := GuardBoard('RemoveRev5D');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    NPadOk := 0;
    Info := '';
    If Not CompOk('J1', '2X06', False, 90.0, 65.1300, 12.7000, 0.002, Why) Then Fail('before: ' + Why);
    If Not CompOk('R26', 'R0201', True, 0.0, 63.1501, 22.5900, 0.002, Why) Then Fail('before: ' + Why);
    AbsentOk('X5');
    AbsentOk('R137');
    AbsentOk('R138');
    AbsentOk('C169');
    PrePad('U1', 'P19', 'FT-PWREN#', 50.9000, 9.8999);
    PrePad('U1', 'M19', 'LED2', 50.9000, 10.8999);
    PrePad('U1', 'M18', 'UART_FT_DTR#', 50.4001, 10.8999);
    PrePad('U2', '60', 'FT-PWREN#', 28.7500, 18.9750);
    PrePad('U2', '43', 'UART_FT_DTR#', 34.9250, 15.8000);
    TotalsOk(5725, 2055, 'before');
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
    If (RT.Count <> 243) Or (RV.Count <> 58) Or (Kill.Count <> 243) Or (KillV.Count <> 58) Or (FT.Count <> 301) Then
        Fail('before: found ' + IntToStr(Kill.Count) + ' of 243 tracks and ' + IntToStr(KillV.Count) + ' of 58 vias (' + IntToStr(FT.Count) + ' different keys of 301)');
    For i := 0 To RT.Count - 1 Do
        If FT.IndexOf(RT.Strings[i]) < 0 Then Fail('before: not found: ' + RT.Strings[i]);
    For i := 0 To RV.Count - 1 Do
        If FT.IndexOf(RV.Strings[i]) < 0 Then Fail('before: not found: ' + RV.Strings[i]);
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing (RemoveRev5D): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad + #13#10 + Info);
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
    TotalsOk(5482, 1997, 'after');
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE (RemoveRev5D): ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad + #13#10 + Info)
    Else
        ShowMessage('RemoveRev5D OK: removed 243 tracks and 58 vias.' + #13#10 + Info + 'Next: the ECO (tools/route/rev5/apply/APPLY.md).');
End;

{ FabB6_Copper.pas -- GENERATED 2026-12-16 by tools/route/x3_molex/altium/emit_all.py; do not edit by hand.
  Fab B Rev 6, step 2, after FabB6_Place.  Plan design.json f08ab8e1 plan.json e8dff7cf.
  Removes 166 tracks and 86 vias, adds 97 tracks and 130 vias on 13 nets, exactly plan.json.  Via types: laser 0.30/0.15 on adjacent
  layers, buried 0.27/0.15 L3-L4, through 0.35/0.20.  5 of the removed objects are identical copies of another one: every copy goes.
  Refuses, changing nothing, unless the parts are where FabB6_Place puts them, every net is on the board, the copper is 5592 + 2007, every
  removal key is found exactly as often as planned and no added key is on the board already.
  After: each added key exactly once, each removed key gone, 5523 tracks + 2051 vias; a miss is DO NOT SAVE.  Procedure CopperRev6. }

Var
    Brd    : IPCB_Board;
    Bad    : String;
    NBad   : Integer;
    NPadOk : Integer;
    Info   : String;
    AT, AV, RT, RV, RX, RY, FT, FA : TStringList;
    Kill, KillV : TInterfaceList;

Function TargetPath : String;
Var
    S : String;
Begin
    S := Chr(92);
    Result := S + 'Zulu_A7_Fab_B' + S + 'Rev_1_5' + S + 'Imported zulu_a7.PrjPcb' + S + 'zulu_a7_fab_b.PcbDoc';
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
        ShowMessage('Refusing (' + Who + '): the current board is ' + Result.FileName + ', not the Rev 6 board; nothing changed.');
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

Function CountOf(L : TStringList; S : String) : Integer;
Var
    i : Integer;
Begin
    Result := 0;
    For i := 0 To L.Count - 1 Do
        If L.Strings[i] = S Then Result := Result + 1;
End;

{ how often key S has to be found: once when it is in the sorted list L, plus once for every entry in the list X of identical copies }
Function Expect(L, X : TStringList; S : String) : Integer;
Begin
    Result := CountOf(X, S);
    If L.IndexOf(S) >= 0 Then Result := Result + 1;
End;

{ every track and via once: keys that are to go are collected in FT (and the objects in Kill / KillV), keys that are to come in FA }
Procedure Scan;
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
        If (LN(K.Layer) <> '?') And (Not K.InComponent) Then
        Begin
            s := TrackKey(K);
            If RT.IndexOf(s) >= 0 Then
            Begin
                Kill.Add(K);
                FT.Add(s);
            End;
            If AT.IndexOf(s) >= 0 Then FA.Add(s);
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
            FT.Add(s);
        End;
        If AV.IndexOf(s) >= 0 Then FA.Add(s);
        KV := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

{ before: each removal key is found exactly as often as the plan lists it; an added key is absent, or it is one of the removed ones }
Procedure CountsBefore(L, X : TStringList);
Var
    i, n, w : Integer;
Begin
    For i := 0 To L.Count - 1 Do
    Begin
        n := CountOf(FT, L.Strings[i]);
        w := Expect(L, X, L.Strings[i]);
        If n <> w Then Fail('before: found ' + IntToStr(n) + ' times, expected ' + IntToStr(w) + ': ' + L.Strings[i]);
    End;
End;

Procedure AbsentBefore(A, L : TStringList);
Var
    i : Integer;
Begin
    For i := 0 To A.Count - 1 Do
        If (CountOf(FA, A.Strings[i]) > 0) And (L.IndexOf(A.Strings[i]) < 0) Then Fail('before: already on the board: ' + A.Strings[i]);
End;

{ after: each added key is there exactly once; a removed key is gone, unless the plan adds the same object again }
Procedure CountsAfter(A, L : TStringList);
Var
    i, n : Integer;
Begin
    For i := 0 To A.Count - 1 Do
    Begin
        n := CountOf(FA, A.Strings[i]);
        If n <> 1 Then Fail('after: added key found ' + IntToStr(n) + ' times: ' + A.Strings[i]);
    End;
    For i := 0 To L.Count - 1 Do
        If (CountOf(FT, L.Strings[i]) > 0) And (A.IndexOf(L.Strings[i]) < 0) Then Fail('after: still on the board: ' + L.Strings[i]);
End;

Procedure LoadRT1;
Begin
    RT.Add('GND|B|3000|112000|97750|112250|97750');
    RT.Add('GND|B|3000|27250|117250|27250|119750');
    RT.Add('GND|B|3000|27250|119750|27250|120000');
    RT.Add('GND|B|3000|64000|97750|64250|97750');
    RT.Add('LD4_A|3|762|37000|138250|50000|143750');
    RT.Add('LD4_A|3|762|50000|143750|91750|143750');
    RT.Add('LD4_A|T|762|145500|146750|169000|170250');
    RT.Add('LD4_A|T|762|169000|170250|178750|172500');
    RT.Add('LD4_A|T|762|91750|143750|92000|143750');
    RT.Add('LD4_A|T|762|92000|143750|93750|145500');
    RT.Add('LD4_A|T|762|93750|145500|145500|146750');
    RT.Add('PWR_CHRG|3|762|112000|124250|114500|125500');
    RT.Add('PWR_CHRG|3|762|114500|125500|120250|125500');
    RT.Add('PWR_CHRG|3|762|120250|125500|122750|124250');
    RT.Add('PWR_CHRG|3|762|122750|124250|133000|134500');
    RT.Add('PWR_CHRG|3|762|133000|134500|133000|142250');
    RT.Add('PWR_CHRG|3|762|133000|142250|137750|147000');
    RT.Add('PWR_CHRG|3|762|86250|86750|112000|124250');
    RT.Add('PWR_CHRG|4|762|137750|147000|161500|170750');
    RT.Add('PWR_CHRG|4|762|161500|170750|161750|170750');
    RT.Add('PWR_CHRG|4|762|161750|170750|162000|171000');
    RT.Add('PWR_CHRG|T|762|79250|74750|85750|81250');
    RT.Add('PWR_CHRG|T|762|85750|81250|85750|86250');
    RT.Add('PWR_CHRG|T|762|85750|86250|86250|86750');
    RT.Add('SD-CLK|3|762|162750|107750|166250|104500');
    RT.Add('SD-CLK|3|762|67000|140500|91750|115750');
    RT.Add('SD-CLK|T|762|135250|113750|142750|107750');
    RT.Add('SD-CLK|T|762|142750|107750|162750|107750');
    RT.Add('SD-CLK|T|762|58750|148500|67000|140500');
    RT.Add('SD-CLK|T|762|91750|115750|93750|113750');
    RT.Add('SD-CLK|T|762|93750|113750|135250|113750');
    RT.Add('SD-CMD|3|762|101000|189500|101000|205500');
    RT.Add('SD-CMD|3|762|101000|189500|130000|160500');
    RT.Add('SD-CMD|3|762|129250|135000|130000|136000');
    RT.Add('SD-CMD|3|762|130000|136000|130000|160500');
    RT.Add('SD-CMD|3|762|133500|130750|158000|121500');
    RT.Add('SD-CMD|3|762|158000|117000|158000|121500');
    RT.Add('SD-CMD|3|762|158000|117000|175000|100000');
    RT.Add('SD-CMD|3|762|91500|164000|109000|181500');
    RT.Add('SD-CMD|4|762|129250|135000|133500|130750');
    RT.Add('SD-CMD|T|762|58750|132750|67750|136750');
    RT.Add('SD-CMD|T|762|67750|136750|91500|164000');
    RT.Add('SD-DAT0|3|762|110500|160000|119500|151000');
    RT.Add('SD-DAT0|3|762|119500|151000|127000|141000');
    RT.Add('SD-DAT0|3|762|79250|161250|110500|160000');
    RT.Add('SD-DAT0|4|762|127000|141000|127500|141000');
    RT.Add('SD-DAT0|4|762|127500|141000|153250|115250');
    RT.Add('SD-DAT0|4|762|153250|113250|153250|115250');
    RT.Add('SD-DAT0|4|762|153250|113250|161250|105250');
    RT.Add('SD-DAT0|B|762|238500|184000|239500|183000');
    RT.Add('SD-DAT0|B|762|239500|183000|247250|183000');
    RT.Add('SD-DAT0|B|762|247250|168500|247250|183000');
    RT.Add('SD-DAT0|T|762|58750|171000|64250|171000');
    RT.Add('SD-DAT0|T|762|64250|171000|79250|161250');
    RT.Add('SD-DAT1|4|762|114500|181500|114500|191000');
    RT.Add('SD-DAT1|4|762|72500|181500|114500|181500');
    RT.Add('SD-DAT1|T|762|58750|181500|72500|181500');
    RT.Add('SD-DAT2|3|762|151250|157250|159750|156500');
    RT.Add('SD-DAT2|3|762|91250|122500|117500|147500');
    RT.Add('SD-DAT2|4|762|117500|147500|138500|163000');
    RT.Add('SD-DAT2|B|762|138500|163000|141250|165750');
    RT.Add('SD-DAT2|B|762|139250|186000|141250|184000');
    RT.Add('SD-DAT2|B|762|141250|165750|141250|184000');
    RT.Add('SD-DAT2|T|762|138500|163000|151250|157250');
    RT.Add('SD-DAT2|T|762|159750|156500|170500|167000');
    RT.Add('SD-DAT2|T|762|58750|110750|65250|113000');
    RT.Add('SD-DAT2|T|762|65250|113000|78250|119750');
    RT.Add('SD-DAT2|T|762|78250|119750|91250|122500');
    RT.Add('SD-DAT3|3|762|132500|163000|132500|194500');
    RT.Add('SD-DAT3|3|762|138250|150750|138250|151250');
    RT.Add('SD-DAT3|3|762|138250|150750|140750|148000');
    RT.Add('SD-DAT3|3|762|140750|144250|140750|148000');
    RT.Add('SD-DAT3|4|762|140750|144000|140750|144250');
    RT.Add('SD-DAT3|4|762|140750|144000|143000|144000');
    RT.Add('SD-DAT3|4|762|143000|144000|169500|170500');
    RT.Add('SD-DAT3|4|762|169500|170500|171500|170500');
    RT.Add('SD-DAT3|T|762|131000|153000|131000|161500');
    RT.Add('SD-DAT3|T|762|131000|153000|131250|153000');
    RT.Add('SD-DAT3|T|762|131000|161500|132500|163000');
    RT.Add('SD-DAT3|T|762|131250|153000|138250|151250');
    RT.Add('SD-DAT3|T|762|62750|121750|93750|156500');
    RT.Add('SD-DAT3|T|762|93750|156500|131000|156500');
    RT.Add('TDI|T|762|13500|184750|13500|203000');
    RT.Add('TDI|T|762|13500|184750|22500|175750');
    RT.Add('TDI|T|762|22500|104000|22500|175750');
    RT.Add('TDI|T|762|22500|104000|57500|69000');
    RT.Add('TDI|T|762|57500|69000|62750|69000');
    RT.Add('TDI|T|762|62750|69000|85750|46000');
    RT.Add('USB5V0|B|4000|163750|72750|169000|78000');
    RT.Add('USB5V0|T|2000|131750|190750|132000|190750');
    RT.Add('USB5V0|T|2000|132000|190750|132250|191000');
    RT.Add('USB5V0|T|2000|132250|191000|212250|191000');
    RT.Add('USB5V0|T|2000|212250|191000|231750|210500');
    RT.Add('USB5V0|T|2000|38750|143250|39000|143250');
    RT.Add('USB5V0|T|2000|39000|143250|39250|143500');
    RT.Add('USB5V0|T|2000|39000|170250|39750|143000');
    RT.Add('USB5V0|T|2000|39000|170250|43500|189750');
    RT.Add('USB5V0|T|2000|39250|143500|40000|143750');
    RT.Add('USB5V0|T|2000|39750|143000|41000|140500');
    RT.Add('USB5V0|T|2000|40000|143750|40250|143750');
End;

Procedure LoadRT2;
Begin
    RT.Add('USB5V0|T|2000|40250|143750|40500|144000');
    RT.Add('USB5V0|T|2000|41000|140500|43750|94750');
    RT.Add('USB5V0|T|2000|43500|189750|45000|191000');
    RT.Add('USB5V0|T|2000|43750|94750|59000|72500');
    RT.Add('USB5V0|T|2000|45000|191000|131750|190750');
    RT.Add('USB5V0|T|4000|100250|64500|100500|64500');
    RT.Add('USB5V0|T|4000|100500|64500|100750|64250');
    RT.Add('USB5V0|T|4000|100750|64250|101000|64250');
    RT.Add('USB5V0|T|4000|101000|64250|101250|64000');
    RT.Add('USB5V0|T|4000|101250|64000|128750|60750');
    RT.Add('USB5V0|T|4000|114750|64000|120750|58000');
    RT.Add('USB5V0|T|4000|120750|58000|148500|58000');
    RT.Add('USB5V0|T|4000|128750|60750|131000|58500');
    RT.Add('USB5V0|T|4000|131000|58500|131250|58500');
    RT.Add('USB5V0|T|4000|131250|58500|131500|58250');
    RT.Add('USB5V0|T|4000|131500|58250|132000|58000');
    RT.Add('USB5V0|T|4000|132000|58000|148500|58000');
    RT.Add('USB5V0|T|4000|148500|58000|149000|58250');
    RT.Add('USB5V0|T|4000|149000|58250|149250|58500');
    RT.Add('USB5V0|T|4000|149250|58500|149500|58500');
    RT.Add('USB5V0|T|4000|149500|58500|163750|72750');
    RT.Add('USB5V0|T|4000|59000|72500|72500|72500');
    RT.Add('USB5V0|T|4000|69500|88000|74250|73250');
    RT.Add('USB5V0|T|4000|72500|72500|73000|72250');
    RT.Add('USB5V0|T|4000|73000|72250|73250|72000');
    RT.Add('USB5V0|T|4000|73250|72000|73500|72000');
    RT.Add('USB5V0|T|4000|73500|72000|81500|64000');
    RT.Add('USB5V0|T|4000|74250|73250|74500|73000');
    RT.Add('USB5V0|T|4000|74500|72750|74500|73000');
    RT.Add('USB5V0|T|4000|74500|72750|74750|72500');
    RT.Add('USB5V0|T|4000|74750|72250|74750|72500');
    RT.Add('USB5V0|T|4000|74750|72250|76750|70250');
    RT.Add('USB5V0|T|4000|76750|70250|77000|70250');
    RT.Add('USB5V0|T|4000|77000|70250|77250|70000');
    RT.Add('USB5V0|T|4000|77250|70000|77500|70000');
    RT.Add('USB5V0|T|4000|77500|70000|77750|69750');
    RT.Add('USB5V0|T|4000|77750|69750|92000|69500');
    RT.Add('USB5V0|T|4000|81500|64000|114750|64000');
    RT.Add('USB5V0|T|4000|92000|69500|92250|69500');
    RT.Add('USB5V0|T|4000|92250|69500|92500|69250');
    RT.Add('USB5V0|T|4000|92500|69250|95500|69250');
    RT.Add('USB5V0|T|4000|95500|69250|100250|64500');
    RT.Add('VU|B|2000|70250|111750|74000|111750');
    RT.Add('VU|B|4000|128750|90500|134250|85000');
    RT.Add('VU|B|4000|134250|85000|155000|82750');
    RT.Add('VU|B|4000|84750|116750|88250|117000');
    RT.Add('VU|T|4000|112250|92750|119250|93000');
    RT.Add('VU|T|4000|119250|93000|128750|90500');
    RT.Add('VU|T|4000|53250|94250|65500|97500');
    RT.Add('VU|T|4000|58500|88500|65500|97500');
    RT.Add('VU|T|4000|65500|97500|70250|111750');
    RT.Add('VU|T|4000|70250|111750|74000|111750');
    RT.Add('VU|T|4000|74000|111750|76750|111750');
    RT.Add('VU|T|4000|76750|111750|77000|112000');
    RT.Add('VU|T|4000|77000|112000|77250|112000');
    RT.Add('VU|T|4000|77250|112000|77500|112250');
    RT.Add('VU|T|4000|77500|112250|77750|112250');
    RT.Add('VU|T|4000|77750|112250|82000|116500');
    RT.Add('VU|T|4000|82000|116500|84750|116750');
    RT.Add('VU|T|4000|84750|116750|94000|74500');
    RT.Add('VU|T|4000|94000|74500|112250|92750');
End;

Procedure LoadRTAll;
Begin
    LoadRT1;
    LoadRT2;
End;

Procedure LoadRV1;
Begin
    RV.Add('GND|10000|61000|1500|3000|T|2');
    RV.Add('GND|112000|97750|1500|2700|3|4');
    RV.Add('GND|112000|97750|1500|3000|2|3');
    RV.Add('GND|112000|97750|1500|3000|4|5');
    RV.Add('GND|112000|97750|1500|3000|5|B');
    RV.Add('GND|120500|85000|2000|3500|T|B');
    RV.Add('GND|156000|115000|1500|3000|T|2');
    RV.Add('GND|156000|124000|1500|3000|T|2');
    RV.Add('GND|156000|172000|1500|3000|T|2');
    RV.Add('GND|156000|181000|1500|3000|T|2');
    RV.Add('GND|19000|61000|1500|3000|T|2');
    RV.Add('GND|20000|192500|1500|3000|T|2');
    RV.Add('GND|23250|98250|2000|3500|T|B');
    RV.Add('GND|27250|117250|2000|3500|T|B');
    RV.Add('GND|29000|192500|1500|3000|T|2');
    RV.Add('GND|42750|168500|2000|3500|T|B');
    RV.Add('GND|51000|162600|1500|3000|T|2');
    RV.Add('GND|62750|167750|2000|3500|T|B');
    RV.Add('GND|64000|97750|1500|2700|3|4');
    RV.Add('GND|64000|97750|1500|3000|2|3');
    RV.Add('GND|64000|97750|1500|3000|4|5');
    RV.Add('GND|64000|97750|1500|3000|5|B');
    RV.Add('GND|73000|46750|2000|3500|T|B');
    RV.Add('GND|82750|82750|1500|3000|T|2');
    RV.Add('GND|85750|186500|2000|3500|T|B');
    RV.Add('LD4_A|91750|143750|1500|3000|2|3');
    RV.Add('LD4_A|91750|143750|1500|3000|T|2');
    RV.Add('PWR_CHRG|137750|147000|1500|2700|3|4');
    RV.Add('PWR_CHRG|79250|74750|1500|2700|3|4');
    RV.Add('PWR_CHRG|79250|74750|1500|3000|2|3');
    RV.Add('PWR_CHRG|79250|74750|1500|3000|T|2');
    RV.Add('PWR_CHRG|86250|86750|1500|3000|2|3');
    RV.Add('PWR_CHRG|86250|86750|1500|3000|T|2');
    RV.Add('SD-CLK|162750|107750|1500|3000|2|3');
    RV.Add('SD-CLK|162750|107750|1500|3000|T|2');
    RV.Add('SD-CLK|166250|104500|1500|2700|3|4');
    RV.Add('SD-CLK|67000|140500|1500|3000|2|3');
    RV.Add('SD-CLK|67000|140500|1500|3000|T|2');
    RV.Add('SD-CLK|91750|115750|1500|3000|2|3');
    RV.Add('SD-CLK|91750|115750|1500|3000|T|2');
    RV.Add('SD-CMD|129250|135000|1500|2700|3|4');
    RV.Add('SD-CMD|133500|130750|1500|2700|3|4');
    RV.Add('SD-CMD|91500|164000|1500|3000|2|3');
    RV.Add('SD-CMD|91500|164000|1500|3000|T|2');
    RV.Add('SD-DAT0|127000|141000|1500|2700|3|4');
    RV.Add('SD-DAT0|238500|184000|1500|3000|5|B');
    RV.Add('SD-DAT0|79250|161250|1500|3000|2|3');
    RV.Add('SD-DAT0|79250|161250|1500|3000|T|2');
    RV.Add('SD-DAT1|72500|181500|2000|3500|T|B');
    RV.Add('SD-DAT2|117500|147500|1500|2700|3|4');
    RV.Add('SD-DAT2|138500|163000|1500|2700|3|4');
    RV.Add('SD-DAT2|138500|163000|1500|3000|2|3');
    RV.Add('SD-DAT2|138500|163000|1500|3000|4|5');
    RV.Add('SD-DAT2|138500|163000|1500|3000|5|B');
    RV.Add('SD-DAT2|138500|163000|1500|3000|T|2');
    RV.Add('SD-DAT2|151250|157250|1500|3000|2|3');
    RV.Add('SD-DAT2|151250|157250|1500|3000|T|2');
    RV.Add('SD-DAT2|159750|156500|1500|3000|2|3');
    RV.Add('SD-DAT2|159750|156500|1500|3000|T|2');
    RV.Add('SD-DAT2|170500|167000|2000|3500|T|B');
    RV.Add('SD-DAT2|91250|122500|1500|3000|2|3');
    RV.Add('SD-DAT2|91250|122500|1500|3000|T|2');
    RV.Add('SD-DAT3|132500|163000|1500|3000|2|3');
    RV.Add('SD-DAT3|132500|163000|1500|3000|T|2');
    RV.Add('SD-DAT3|132500|194500|1500|2700|3|4');
    RV.Add('SD-DAT3|132500|194500|1500|3000|4|5');
    RV.Add('SD-DAT3|132500|194500|1500|3000|5|B');
    RV.Add('SD-DAT3|138250|151250|1500|3000|2|3');
    RV.Add('SD-DAT3|138250|151250|1500|3000|T|2');
    RV.Add('SD-DAT3|140750|144250|1500|2700|3|4');
    RV.Add('USB5V0|163750|72750|2000|3500|T|B');
    RV.Add('USB5V0|59000|72500|1500|3000|2|3');
    RV.Add('USB5V0|59000|72500|1500|3000|T|2');
    RV.Add('USB5V0|69500|88000|1500|3000|2|3');
    RV.Add('USB5V0|69500|88000|1500|3000|T|2');
    RV.Add('VCC3V3|51000|140600|1500|2700|3|4');
    RV.Add('VCC3V3|51000|140600|1500|3000|2|3');
    RV.Add('VCC3V3|51000|140600|1500|3000|4|5');
    RV.Add('VCC3V3|51000|140600|1500|3000|T|2');
    RV.Add('VU|119250|93000|1500|3000|2|3');
    RV.Add('VU|119250|93000|1500|3000|T|2');
    RV.Add('VU|128750|90500|2000|3500|T|B');
    RV.Add('VU|53250|94250|2000|3500|T|B');
    RV.Add('VU|58500|88500|2000|3500|T|B');
    RV.Add('VU|70250|111750|2000|3500|T|B');
    RV.Add('VU|84750|116750|2000|3500|T|B');
End;

Procedure LoadRVAll;
Begin
    LoadRV1;
End;

Procedure LoadRX1;
Begin
    RX.Add('USB5V0|B|4000|163750|72750|169000|78000');
    RX.Add('USB5V0|T|4000|148500|58000|149000|58250');
    RX.Add('USB5V0|T|4000|149000|58250|149250|58500');
    RX.Add('USB5V0|T|4000|149250|58500|149500|58500');
    RX.Add('USB5V0|T|4000|149500|58500|163750|72750');
End;

Procedure LoadRXAll;
Begin
    LoadRX1;
End;

Procedure LoadRY1;
Begin
End;

Procedure LoadRYAll;
Begin
    LoadRY1;
End;

Procedure LoadAT1;
Begin
    AT.Add('GND|B|2500|106000|98500|115000|98500');
    AT.Add('GND|B|2500|67000|98500|76000|98500');
    AT.Add('LD4_A|3|762|109500|173500|145500|173500');
    AT.Add('LD4_A|3|762|145500|173500|146500|172500');
    AT.Add('LD4_A|3|762|37000|138250|66750|138250');
    AT.Add('LD4_A|3|762|66750|138250|96000|167500');
    AT.Add('LD4_A|4|762|103500|167500|109500|173500');
    AT.Add('LD4_A|4|762|96000|167500|103500|167500');
    AT.Add('LD4_A|T|762|146500|172500|178750|172500');
    AT.Add('PWR_CHRG|4|762|125000|90000|145750|110750');
    AT.Add('PWR_CHRG|4|762|145750|110750|145750|153750');
    AT.Add('PWR_CHRG|4|762|145750|153750|155000|163000');
    AT.Add('PWR_CHRG|4|762|160500|172500|160500|178000');
    AT.Add('PWR_CHRG|4|762|160500|172500|162000|171000');
    AT.Add('PWR_CHRG|4|762|79250|74750|94500|90000');
    AT.Add('PWR_CHRG|4|762|94500|90000|125000|90000');
    AT.Add('PWR_CHRG|B|762|155000|163000|159500|167500');
    AT.Add('PWR_CHRG|B|762|159500|167500|159500|177000');
    AT.Add('PWR_CHRG|B|762|159500|177000|160500|178000');
    AT.Add('SD-CLK|3|762|131500|128500|157200|102800');
    AT.Add('SD-CLK|3|762|25000|136000|32500|128500');
    AT.Add('SD-CLK|3|762|32500|128500|55500|128500');
    AT.Add('SD-CLK|3|762|79000|128500|131500|128500');
    AT.Add('SD-CLK|4|762|157200|102800|164550|102800');
    AT.Add('SD-CLK|4|762|164550|102800|166250|104500');
    AT.Add('SD-CLK|4|762|55500|128500|79000|128500');
    AT.Add('SD-CMD|3|762|101000|172500|101000|205500');
    AT.Add('SD-CMD|3|762|101000|172500|103000|170500');
    AT.Add('SD-CMD|3|762|103000|170500|108500|170500');
    AT.Add('SD-CMD|3|762|108500|170500|114750|164250');
    AT.Add('SD-CMD|3|762|114750|160250|114750|164250');
    AT.Add('SD-CMD|3|762|114750|160250|175000|100000');
    AT.Add('SD-CMD|3|762|25000|114000|46500|114000');
    AT.Add('SD-CMD|3|762|46500|114000|103000|170500');
    AT.Add('SD-DAT0|3|762|110500|156000|110500|160000');
    AT.Add('SD-DAT0|3|762|110500|156000|155500|111000');
    AT.Add('SD-DAT0|3|762|25000|158000|82500|158000');
    AT.Add('SD-DAT0|3|762|82500|158000|89000|164500');
    AT.Add('SD-DAT0|4|762|105250|164500|109750|160000');
    AT.Add('SD-DAT0|4|762|109750|160000|110500|160000');
    AT.Add('SD-DAT0|4|762|155500|111000|161250|105250');
    AT.Add('SD-DAT0|4|762|89000|164500|105250|164500');
    AT.Add('SD-DAT1|3|762|25000|169000|47000|191000');
    AT.Add('SD-DAT1|3|762|47000|191000|97500|191000');
    AT.Add('SD-DAT1|4|762|97500|191000|114500|191000');
    AT.Add('SD-DAT2|3|762|166000|155000|166000|162800');
    AT.Add('SD-DAT2|3|762|166000|162800|167000|163800');
    AT.Add('SD-DAT2|3|762|25000|94000|40000|94000');
    AT.Add('SD-DAT2|3|762|40000|94000|110000|164000');
    AT.Add('SD-DAT2|4|762|110000|164000|132250|186250');
    AT.Add('SD-DAT2|4|762|132250|186250|136250|186250');
    AT.Add('SD-DAT2|4|762|136250|186250|159000|163500');
    AT.Add('SD-DAT2|4|762|159000|161500|159000|163500');
    AT.Add('SD-DAT2|4|762|159000|161500|165500|155000');
    AT.Add('SD-DAT2|4|762|165500|155000|166000|155000');
    AT.Add('SD-DAT2|4|762|167000|163800|167300|163800');
    AT.Add('SD-DAT2|4|762|167300|163800|170500|167000');
    AT.Add('SD-DAT3|3|762|25000|103000|43000|103000');
    AT.Add('SD-DAT3|3|762|43000|103000|107500|167500');
    AT.Add('SD-DAT3|4|762|107500|167500|128000|188000');
    AT.Add('SD-DAT3|4|762|128000|188000|129200|189200');
    AT.Add('SD-DAT3|4|762|129200|189200|137800|189200');
    AT.Add('SD-DAT3|4|762|137800|189200|162000|165000');
    AT.Add('SD-DAT3|4|762|162000|165000|164250|165000');
    AT.Add('SD-DAT3|4|762|164250|165000|169750|170500');
    AT.Add('SD-DAT3|4|762|169750|170500|171500|170500');
    AT.Add('SD-DAT3|B|762|128000|188000|128000|190000');
    AT.Add('SD-DAT3|B|762|128000|190000|132000|194000');
    AT.Add('TDI|4|762|12600|47500|12600|210000');
    AT.Add('TDI|4|762|12600|47500|20600|39500');
    AT.Add('TDI|4|762|20600|39500|60500|39500');
    AT.Add('TDI|4|762|60500|39500|64000|43000');
    AT.Add('TDI|4|762|64000|43000|64000|46000');
    AT.Add('TDI|T|762|64000|46000|85750|46000');
    AT.Add('USB5V0|3|11000|13500|194000|25500|194000');
    AT.Add('USB5V0|3|11000|13500|93000|13500|194000');
    AT.Add('USB5V0|3|11000|13500|93000|21500|85000');
    AT.Add('USB5V0|3|11000|21500|85000|43000|85000');
    AT.Add('USB5V0|3|11000|43000|85000|51800|76200');
    AT.Add('USB5V0|3|11000|51800|76200|59000|76200');
    AT.Add('USB5V0|3|11000|59000|72500|59000|76200');
    AT.Add('USB5V0|3|11000|59000|76200|69500|86700');
    AT.Add('USB5V0|T|4000|215250|194000|231750|210500');
    AT.Add('USB5V0|T|6000|13500|194000|20000|194000');
    AT.Add('USB5V0|T|6000|20000|194000|215250|194000');
    AT.Add('VU|3|11000|55500|91500|55500|96500');
    AT.Add('VU|3|11000|55500|96500|57850|98850');
    AT.Add('VU|3|11000|57850|98850|94000|98850');
    AT.Add('VU|3|11000|84600|116600|91200|110000');
    AT.Add('VU|3|11000|91200|98850|91200|110000');
    AT.Add('VU|3|11000|94000|74500|94000|98850');
    AT.Add('VU|3|11000|94000|93500|120000|93500');
    AT.Add('VU|B|4000|85500|116600|85500|121000');
    AT.Add('VU|B|4000|85500|118300|91000|118300');
    AT.Add('VU|T|4000|94000|57500|94000|60000');
    AT.Add('VU|T|4000|94000|70200|94000|74500');
    AT.Add('VU|T|8000|94000|60000|94000|70200');
End;

Procedure LoadATAll;
Begin
    LoadAT1;
End;

Procedure LoadAV1;
Begin
    AV.Add('GND|105000|82000|1500|2700|3|4');
    AV.Add('GND|105000|82000|1500|3000|2|3');
    AV.Add('GND|105000|82000|1500|3000|4|5');
    AV.Add('GND|105000|82000|1500|3000|5|B');
    AV.Add('GND|106000|101700|1500|2700|3|4');
    AV.Add('GND|106000|101700|1500|3000|2|3');
    AV.Add('GND|106000|101700|1500|3000|4|5');
    AV.Add('GND|106000|101700|1500|3000|5|B');
    AV.Add('GND|120500|85000|1500|2700|3|4');
    AV.Add('GND|120500|85000|1500|3000|2|3');
    AV.Add('GND|120500|85000|1500|3000|4|5');
    AV.Add('GND|120500|85000|1500|3000|5|B');
    AV.Add('GND|125000|180600|1500|3000|T|2');
    AV.Add('GND|125000|51000|1500|3000|T|2');
    AV.Add('GND|144000|180600|1500|3000|T|2');
    AV.Add('GND|144000|51000|1500|3000|T|2');
    AV.Add('GND|146650|74100|1500|3000|T|2');
    AV.Add('GND|16500|53200|1500|3000|T|2');
    AV.Add('GND|19000|179800|1500|3000|T|2');
    AV.Add('GND|22000|147000|1500|3000|T|2');
    AV.Add('GND|23250|98250|1500|2700|3|4');
    AV.Add('GND|23250|98250|1500|3000|2|3');
    AV.Add('GND|23250|98250|1500|3000|4|5');
    AV.Add('GND|23250|98250|1500|3000|5|B');
    AV.Add('GND|26000|53200|1500|3000|T|2');
    AV.Add('GND|31000|122000|1500|2700|3|4');
    AV.Add('GND|31000|122000|1500|3000|2|3');
    AV.Add('GND|31000|122000|1500|3000|4|5');
    AV.Add('GND|31000|122000|1500|3000|5|B');
    AV.Add('GND|34000|179800|1500|3000|T|2');
    AV.Add('GND|42750|168500|1500|2700|3|4');
    AV.Add('GND|42750|168500|1500|3000|2|3');
    AV.Add('GND|42750|168500|1500|3000|4|5');
    AV.Add('GND|42750|168500|1500|3000|5|B');
    AV.Add('GND|62750|167750|1500|2700|3|4');
    AV.Add('GND|62750|167750|1500|3000|2|3');
    AV.Add('GND|62750|167750|1500|3000|4|5');
    AV.Add('GND|62750|167750|1500|3000|5|B');
    AV.Add('GND|73000|46750|1500|2700|3|4');
    AV.Add('GND|73000|46750|1500|3000|2|3');
    AV.Add('GND|73000|46750|1500|3000|4|5');
    AV.Add('GND|73000|46750|1500|3000|5|B');
    AV.Add('GND|77000|82000|1500|2700|3|4');
    AV.Add('GND|77000|82000|1500|3000|2|3');
    AV.Add('GND|77000|82000|1500|3000|4|5');
    AV.Add('GND|77000|82000|1500|3000|5|B');
    AV.Add('GND|82500|90500|1500|2700|3|4');
    AV.Add('GND|82500|90500|1500|3000|2|3');
    AV.Add('GND|82500|90500|1500|3000|4|5');
    AV.Add('GND|82500|90500|1500|3000|5|B');
    AV.Add('GND|85750|186500|1500|2700|3|4');
    AV.Add('GND|85750|186500|1500|3000|2|3');
    AV.Add('GND|85750|186500|1500|3000|4|5');
    AV.Add('GND|85750|186500|1500|3000|5|B');
    AV.Add('LD4_A|109500|173500|1500|2700|3|4');
    AV.Add('LD4_A|146500|172500|1500|3000|2|3');
    AV.Add('LD4_A|146500|172500|1500|3000|T|2');
    AV.Add('LD4_A|96000|167500|1500|2700|3|4');
    AV.Add('PWR_CHRG|155000|163000|1500|3000|4|5');
    AV.Add('PWR_CHRG|155000|163000|1500|3000|5|B');
    AV.Add('PWR_CHRG|160500|178000|1500|3000|4|5');
    AV.Add('PWR_CHRG|160500|178000|1500|3000|5|B');
    AV.Add('SD-CLK|157200|102800|1500|2700|3|4');
    AV.Add('SD-CLK|25000|136000|1500|3000|2|3');
    AV.Add('SD-CLK|25000|136000|1500|3000|T|2');
    AV.Add('SD-CLK|55500|128500|1500|2700|3|4');
    AV.Add('SD-CLK|79000|128500|1500|2700|3|4');
    AV.Add('SD-CMD|25000|114000|1500|3000|2|3');
    AV.Add('SD-CMD|25000|114000|1500|3000|T|2');
    AV.Add('SD-DAT0|155500|111000|1500|2700|3|4');
    AV.Add('SD-DAT0|25000|158000|1500|3000|2|3');
    AV.Add('SD-DAT0|25000|158000|1500|3000|T|2');
    AV.Add('SD-DAT0|89000|164500|1500|2700|3|4');
    AV.Add('SD-DAT1|25000|169000|1500|3000|2|3');
    AV.Add('SD-DAT1|25000|169000|1500|3000|T|2');
    AV.Add('SD-DAT1|97500|191000|1500|2700|3|4');
    AV.Add('SD-DAT2|110000|164000|1500|2700|3|4');
    AV.Add('SD-DAT2|135000|186250|1500|3000|4|5');
    AV.Add('SD-DAT2|135000|186250|1500|3000|5|B');
    AV.Add('SD-DAT2|166000|155000|1500|2700|3|4');
    AV.Add('SD-DAT2|167000|163800|1500|2700|3|4');
    AV.Add('SD-DAT2|25000|94000|1500|3000|2|3');
    AV.Add('SD-DAT2|25000|94000|1500|3000|T|2');
    AV.Add('SD-DAT3|107500|167500|1500|2700|3|4');
    AV.Add('SD-DAT3|128000|188000|1500|3000|4|5');
    AV.Add('SD-DAT3|128000|188000|1500|3000|5|B');
    AV.Add('SD-DAT3|25000|103000|1500|3000|2|3');
    AV.Add('SD-DAT3|25000|103000|1500|3000|T|2');
    AV.Add('TDI|64000|46000|1500|2700|3|4');
    AV.Add('TDI|64000|46000|1500|3000|2|3');
    AV.Add('TDI|64000|46000|1500|3000|T|2');
    AV.Add('USB5V0|13500|194000|1500|3000|2|3');
    AV.Add('USB5V0|13500|194000|1500|3000|T|2');
    AV.Add('USB5V0|19500|194000|1500|3000|2|3');
    AV.Add('USB5V0|19500|194000|1500|3000|T|2');
    AV.Add('USB5V0|25500|194000|1500|3000|2|3');
    AV.Add('USB5V0|25500|194000|1500|3000|T|2');
    AV.Add('USB5V0|65000|88600|1500|2700|3|4');
    AV.Add('USB5V0|65000|88600|1500|3000|4|5');
    AV.Add('USB5V0|65000|88600|1500|3000|5|B');
End;

Procedure LoadAV2;
Begin
    AV.Add('VCC3V3|22000|125000|1500|2700|3|4');
    AV.Add('VCC3V3|22000|125000|1500|3000|2|3');
    AV.Add('VCC3V3|22000|125000|1500|3000|4|5');
    AV.Add('VCC3V3|22000|125000|1500|3000|T|2');
    AV.Add('VU|114500|93000|1500|2700|3|4');
    AV.Add('VU|114500|93000|1500|3000|4|5');
    AV.Add('VU|114500|93000|1500|3000|5|B');
    AV.Add('VU|53250|94250|1500|2700|3|4');
    AV.Add('VU|53250|94250|1500|3000|4|5');
    AV.Add('VU|53250|94250|1500|3000|5|B');
    AV.Add('VU|56000|91000|1500|2700|3|4');
    AV.Add('VU|56000|91000|1500|3000|4|5');
    AV.Add('VU|56000|91000|1500|3000|5|B');
    AV.Add('VU|59000|87900|1500|2700|3|4');
    AV.Add('VU|59000|87900|1500|3000|4|5');
    AV.Add('VU|59000|87900|1500|3000|5|B');
    AV.Add('VU|68500|104000|1500|2700|3|4');
    AV.Add('VU|68500|104000|1500|3000|4|5');
    AV.Add('VU|68500|104000|1500|3000|5|B');
    AV.Add('VU|85500|116600|1500|2700|3|4');
    AV.Add('VU|85500|116600|1500|3000|4|5');
    AV.Add('VU|85500|116600|1500|3000|5|B');
    AV.Add('VU|85500|121000|1500|2700|3|4');
    AV.Add('VU|85500|121000|1500|3000|4|5');
    AV.Add('VU|85500|121000|1500|3000|5|B');
    AV.Add('VU|90000|118300|1500|2700|3|4');
    AV.Add('VU|90000|118300|1500|3000|4|5');
    AV.Add('VU|90000|118300|1500|3000|5|B');
    AV.Add('VU|94000|70200|1500|3000|2|3');
    AV.Add('VU|94000|70200|1500|3000|T|2');
End;

Procedure LoadAVAll;
Begin
    LoadAV1;
    LoadAV2;
End;

Procedure AddPart1;
Var
    N : IPCB_Net;
Begin
    N := NetByName('GND');
    If N = Nil Then Fail('after: net GND is missing') Else
    Begin
        V(N, 10.5000, 8.2000, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        V(N, 10.5000, 8.2000, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        V(N, 10.5000, 8.2000, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
        V(N, 10.5000, 8.2000, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
        V(N, 10.6000, 10.1700, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        V(N, 10.6000, 10.1700, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        V(N, 10.6000, 10.1700, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
        V(N, 10.6000, 10.1700, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
        V(N, 12.0500, 8.5000, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        V(N, 12.0500, 8.5000, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        V(N, 12.0500, 8.5000, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
        V(N, 12.0500, 8.5000, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
        V(N, 12.5000, 18.0600, 0.3000, 0.1500, eTopLayer, eMidLayer3);
        V(N, 12.5000, 5.1000, 0.3000, 0.1500, eTopLayer, eMidLayer3);
        V(N, 14.4000, 18.0600, 0.3000, 0.1500, eTopLayer, eMidLayer3);
        V(N, 14.4000, 5.1000, 0.3000, 0.1500, eTopLayer, eMidLayer3);
        V(N, 14.6650, 7.4100, 0.3000, 0.1500, eTopLayer, eMidLayer3);
        V(N, 1.6500, 5.3200, 0.3000, 0.1500, eTopLayer, eMidLayer3);
        V(N, 1.9000, 17.9800, 0.3000, 0.1500, eTopLayer, eMidLayer3);
        V(N, 2.2000, 14.7000, 0.3000, 0.1500, eTopLayer, eMidLayer3);
        V(N, 2.3250, 9.8250, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        V(N, 2.3250, 9.8250, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        V(N, 2.3250, 9.8250, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
        V(N, 2.3250, 9.8250, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
        V(N, 2.6000, 5.3200, 0.3000, 0.1500, eTopLayer, eMidLayer3);
        V(N, 3.1000, 12.2000, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        V(N, 3.1000, 12.2000, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        V(N, 3.1000, 12.2000, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
        V(N, 3.1000, 12.2000, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
        V(N, 3.4000, 17.9800, 0.3000, 0.1500, eTopLayer, eMidLayer3);
        V(N, 4.2750, 16.8500, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        V(N, 4.2750, 16.8500, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        V(N, 4.2750, 16.8500, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
        V(N, 4.2750, 16.8500, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
        V(N, 6.2750, 16.7750, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        V(N, 6.2750, 16.7750, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        V(N, 6.2750, 16.7750, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
        V(N, 6.2750, 16.7750, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
        V(N, 7.3000, 4.6750, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        V(N, 7.3000, 4.6750, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        V(N, 7.3000, 4.6750, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
        V(N, 7.3000, 4.6750, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
        V(N, 7.7000, 8.2000, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        V(N, 7.7000, 8.2000, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        V(N, 7.7000, 8.2000, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
        V(N, 7.7000, 8.2000, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
        V(N, 8.2500, 9.0500, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        V(N, 8.2500, 9.0500, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        V(N, 8.2500, 9.0500, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
        V(N, 8.2500, 9.0500, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
        V(N, 8.5750, 18.6500, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        V(N, 8.5750, 18.6500, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        V(N, 8.5750, 18.6500, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
        V(N, 8.5750, 18.6500, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
        T(N, eBottomLayer, 0.2500, 11.5000, 9.8500, 10.6000, 9.8500);
        T(N, eBottomLayer, 0.2500, 6.7000, 9.8500, 7.6000, 9.8500);
    End;
    N := NetByName('LD4_A');
    If N = Nil Then Fail('after: net LD4_A is missing') Else
    Begin
        V(N, 10.9500, 17.3500, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        V(N, 14.6500, 17.2500, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        V(N, 14.6500, 17.2500, 0.3000, 0.1500, eTopLayer, eMidLayer3);
        V(N, 9.6000, 16.7500, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        T(N, eMidLayer1, 0.0762, 10.9500, 17.3500, 14.5500, 17.3500);
        T(N, eMidLayer1, 0.0762, 14.5500, 17.3500, 14.6500, 17.2500);
        T(N, eMidLayer1, 0.0762, 3.7000, 13.8250, 6.6750, 13.8250);
        T(N, eMidLayer1, 0.0762, 6.6750, 13.8250, 9.6000, 16.7500);
        T(N, eMidLayer2, 0.0762, 10.3500, 16.7500, 10.9500, 17.3500);
        T(N, eMidLayer2, 0.0762, 9.6000, 16.7500, 10.3500, 16.7500);
        T(N, eTopLayer, 0.0762, 14.6500, 17.2500, 17.8750, 17.2500);
    End;
    N := NetByName('PWR_CHRG');
    If N = Nil Then Fail('after: net PWR_CHRG is missing') Else
    Begin
        V(N, 15.5000, 16.3000, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
        V(N, 15.5000, 16.3000, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
        V(N, 16.0500, 17.8000, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
        V(N, 16.0500, 17.8000, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
        T(N, eMidLayer2, 0.0762, 12.5000, 9.0000, 14.5750, 11.0750);
        T(N, eMidLayer2, 0.0762, 14.5750, 11.0750, 14.5750, 15.3750);
        T(N, eMidLayer2, 0.0762, 14.5750, 15.3750, 15.5000, 16.3000);
        T(N, eMidLayer2, 0.0762, 16.0500, 17.8000, 16.0500, 17.2500);
        T(N, eMidLayer2, 0.0762, 16.0500, 17.2500, 16.2000, 17.1000);
        T(N, eMidLayer2, 0.0762, 7.9250, 7.4750, 9.4500, 9.0000);
        T(N, eMidLayer2, 0.0762, 9.4500, 9.0000, 12.5000, 9.0000);
        T(N, eBottomLayer, 0.0762, 15.5000, 16.3000, 15.9500, 16.7500);
        T(N, eBottomLayer, 0.0762, 15.9500, 16.7500, 15.9500, 17.7000);
        T(N, eBottomLayer, 0.0762, 15.9500, 17.7000, 16.0500, 17.8000);
    End;
    N := NetByName('SD-CLK');
    If N = Nil Then Fail('after: net SD-CLK is missing') Else
    Begin
        V(N, 15.7200, 10.2800, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        V(N, 2.5000, 13.6000, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        V(N, 2.5000, 13.6000, 0.3000, 0.1500, eTopLayer, eMidLayer3);
        V(N, 5.5500, 12.8500, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        V(N, 7.9000, 12.8500, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        T(N, eMidLayer1, 0.0762, 13.1500, 12.8500, 15.7200, 10.2800);
        T(N, eMidLayer1, 0.0762, 2.5000, 13.6000, 3.2500, 12.8500);
        T(N, eMidLayer1, 0.0762, 3.2500, 12.8500, 5.5500, 12.8500);
        T(N, eMidLayer1, 0.0762, 7.9000, 12.8500, 13.1500, 12.8500);
        T(N, eMidLayer2, 0.0762, 15.7200, 10.2800, 16.4550, 10.2800);
        T(N, eMidLayer2, 0.0762, 16.4550, 10.2800, 16.6250, 10.4500);
        T(N, eMidLayer2, 0.0762, 5.5500, 12.8500, 7.9000, 12.8500);
    End;
End;

Procedure AddPart2;
Var
    N : IPCB_Net;
Begin
    N := NetByName('SD-CMD');
    If N = Nil Then Fail('after: net SD-CMD is missing') Else
    Begin
        V(N, 2.5000, 11.4000, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        V(N, 2.5000, 11.4000, 0.3000, 0.1500, eTopLayer, eMidLayer3);
        T(N, eMidLayer1, 0.0762, 10.1000, 17.2500, 10.1000, 20.5500);
        T(N, eMidLayer1, 0.0762, 10.3000, 17.0500, 10.1000, 17.2500);
        T(N, eMidLayer1, 0.0762, 10.3000, 17.0500, 10.8500, 17.0500);
        T(N, eMidLayer1, 0.0762, 10.8500, 17.0500, 11.4750, 16.4250);
        T(N, eMidLayer1, 0.0762, 11.4750, 16.4250, 11.4750, 16.0250);
        T(N, eMidLayer1, 0.0762, 11.4750, 16.0250, 17.5000, 10.0000);
        T(N, eMidLayer1, 0.0762, 2.5000, 11.4000, 4.6500, 11.4000);
        T(N, eMidLayer1, 0.0762, 4.6500, 11.4000, 10.3000, 17.0500);
    End;
    N := NetByName('SD-DAT0');
    If N = Nil Then Fail('after: net SD-DAT0 is missing') Else
    Begin
        V(N, 15.5500, 11.1000, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        V(N, 2.5000, 15.8000, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        V(N, 2.5000, 15.8000, 0.3000, 0.1500, eTopLayer, eMidLayer3);
        V(N, 8.9000, 16.4500, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        T(N, eMidLayer1, 0.0762, 11.0500, 16.0000, 11.0500, 15.6000);
        T(N, eMidLayer1, 0.0762, 11.0500, 15.6000, 15.5500, 11.1000);
        T(N, eMidLayer1, 0.0762, 2.5000, 15.8000, 8.2500, 15.8000);
        T(N, eMidLayer1, 0.0762, 8.2500, 15.8000, 8.9000, 16.4500);
        T(N, eMidLayer2, 0.0762, 10.5250, 16.4500, 10.9750, 16.0000);
        T(N, eMidLayer2, 0.0762, 10.9750, 16.0000, 11.0500, 16.0000);
        T(N, eMidLayer2, 0.0762, 15.5500, 11.1000, 16.1250, 10.5250);
        T(N, eMidLayer2, 0.0762, 8.9000, 16.4500, 10.5250, 16.4500);
    End;
    N := NetByName('SD-DAT1');
    If N = Nil Then Fail('after: net SD-DAT1 is missing') Else
    Begin
        V(N, 2.5000, 16.9000, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        V(N, 2.5000, 16.9000, 0.3000, 0.1500, eTopLayer, eMidLayer3);
        V(N, 9.7500, 19.1000, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        T(N, eMidLayer1, 0.0762, 2.5000, 16.9000, 4.7000, 19.1000);
        T(N, eMidLayer1, 0.0762, 4.7000, 19.1000, 9.7500, 19.1000);
        T(N, eMidLayer2, 0.0762, 9.7500, 19.1000, 11.4500, 19.1000);
    End;
    N := NetByName('SD-DAT2');
    If N = Nil Then Fail('after: net SD-DAT2 is missing') Else
    Begin
        V(N, 11.0000, 16.4000, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        V(N, 13.5000, 18.6250, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
        V(N, 13.5000, 18.6250, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
        V(N, 16.6000, 15.5000, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        V(N, 16.7000, 16.3800, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        V(N, 2.5000, 9.4000, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        V(N, 2.5000, 9.4000, 0.3000, 0.1500, eTopLayer, eMidLayer3);
        T(N, eMidLayer1, 0.0762, 16.6000, 15.5000, 16.6000, 16.2800);
        T(N, eMidLayer1, 0.0762, 16.6000, 16.2800, 16.7000, 16.3800);
        T(N, eMidLayer1, 0.0762, 2.5000, 9.4000, 4.0000, 9.4000);
        T(N, eMidLayer1, 0.0762, 4.0000, 9.4000, 11.0000, 16.4000);
        T(N, eMidLayer2, 0.0762, 11.0000, 16.4000, 13.2250, 18.6250);
        T(N, eMidLayer2, 0.0762, 13.2250, 18.6250, 13.6250, 18.6250);
        T(N, eMidLayer2, 0.0762, 13.6250, 18.6250, 15.9000, 16.3500);
        T(N, eMidLayer2, 0.0762, 15.9000, 16.3500, 15.9000, 16.1500);
        T(N, eMidLayer2, 0.0762, 15.9000, 16.1500, 16.5500, 15.5000);
        T(N, eMidLayer2, 0.0762, 16.5500, 15.5000, 16.6000, 15.5000);
        T(N, eMidLayer2, 0.0762, 16.7000, 16.3800, 16.7300, 16.3800);
        T(N, eMidLayer2, 0.0762, 16.7300, 16.3800, 17.0500, 16.7000);
    End;
    N := NetByName('SD-DAT3');
    If N = Nil Then Fail('after: net SD-DAT3 is missing') Else
    Begin
        V(N, 10.7500, 16.7500, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        V(N, 12.8000, 18.8000, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
        V(N, 12.8000, 18.8000, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
        V(N, 2.5000, 10.3000, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        V(N, 2.5000, 10.3000, 0.3000, 0.1500, eTopLayer, eMidLayer3);
        T(N, eMidLayer1, 0.0762, 2.5000, 10.3000, 4.3000, 10.3000);
        T(N, eMidLayer1, 0.0762, 4.3000, 10.3000, 10.7500, 16.7500);
        T(N, eMidLayer2, 0.0762, 10.7500, 16.7500, 12.8000, 18.8000);
        T(N, eMidLayer2, 0.0762, 12.8000, 18.8000, 12.9200, 18.9200);
        T(N, eMidLayer2, 0.0762, 12.9200, 18.9200, 13.7800, 18.9200);
        T(N, eMidLayer2, 0.0762, 13.7800, 18.9200, 16.2000, 16.5000);
        T(N, eMidLayer2, 0.0762, 16.2000, 16.5000, 16.4250, 16.5000);
        T(N, eMidLayer2, 0.0762, 16.4250, 16.5000, 16.9750, 17.0500);
        T(N, eMidLayer2, 0.0762, 16.9750, 17.0500, 17.1500, 17.0500);
        T(N, eBottomLayer, 0.0762, 12.8000, 18.8000, 12.8000, 19.0000);
        T(N, eBottomLayer, 0.0762, 12.8000, 19.0000, 13.2000, 19.4000);
    End;
    N := NetByName('TDI');
    If N = Nil Then Fail('after: net TDI is missing') Else
    Begin
        V(N, 6.4000, 4.6000, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        V(N, 6.4000, 4.6000, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        V(N, 6.4000, 4.6000, 0.3000, 0.1500, eTopLayer, eMidLayer3);
        T(N, eMidLayer2, 0.0762, 1.2600, 21.0000, 1.2600, 4.7500);
        T(N, eMidLayer2, 0.0762, 1.2600, 4.7500, 2.0600, 3.9500);
        T(N, eMidLayer2, 0.0762, 2.0600, 3.9500, 6.0500, 3.9500);
        T(N, eMidLayer2, 0.0762, 6.0500, 3.9500, 6.4000, 4.3000);
        T(N, eMidLayer2, 0.0762, 6.4000, 4.3000, 6.4000, 4.6000);
        T(N, eTopLayer, 0.0762, 6.4000, 4.6000, 8.5750, 4.6000);
    End;
    N := NetByName('USB5V0');
    If N = Nil Then Fail('after: net USB5V0 is missing') Else
    Begin
        V(N, 1.3500, 19.4000, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        V(N, 1.3500, 19.4000, 0.3000, 0.1500, eTopLayer, eMidLayer3);
        V(N, 1.9500, 19.4000, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        V(N, 1.9500, 19.4000, 0.3000, 0.1500, eTopLayer, eMidLayer3);
        V(N, 2.5500, 19.4000, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        V(N, 2.5500, 19.4000, 0.3000, 0.1500, eTopLayer, eMidLayer3);
        V(N, 6.5000, 8.8600, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        V(N, 6.5000, 8.8600, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
        V(N, 6.5000, 8.8600, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
        T(N, eMidLayer1, 1.1000, 2.5500, 19.4000, 1.3500, 19.4000);
        T(N, eMidLayer1, 1.1000, 1.3500, 19.4000, 1.3500, 9.3000);
        T(N, eMidLayer1, 1.1000, 1.3500, 9.3000, 2.1500, 8.5000);
        T(N, eMidLayer1, 1.1000, 2.1500, 8.5000, 4.3000, 8.5000);
        T(N, eMidLayer1, 1.1000, 4.3000, 8.5000, 5.1800, 7.6200);
        T(N, eMidLayer1, 1.1000, 5.1800, 7.6200, 5.9000, 7.6200);
        T(N, eMidLayer1, 1.1000, 5.9000, 7.2500, 5.9000, 7.6200);
        T(N, eMidLayer1, 1.1000, 5.9000, 7.6200, 6.9500, 8.6700);
        T(N, eTopLayer, 0.4000, 23.1750, 21.0500, 21.5250, 19.4000);
        T(N, eTopLayer, 0.6000, 2.0000, 19.4000, 1.3500, 19.4000);
        T(N, eTopLayer, 0.6000, 21.5250, 19.4000, 2.0000, 19.4000);
    End;
    N := NetByName('VCC3V3');
    If N = Nil Then Fail('after: net VCC3V3 is missing') Else
    Begin
        V(N, 2.2000, 12.5000, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        V(N, 2.2000, 12.5000, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        V(N, 2.2000, 12.5000, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
        V(N, 2.2000, 12.5000, 0.3000, 0.1500, eTopLayer, eMidLayer3);
    End;
End;

Procedure AddPart3;
Var
    N : IPCB_Net;
Begin
    N := NetByName('VU');
    If N = Nil Then Fail('after: net VU is missing') Else
    Begin
        V(N, 11.4500, 9.3000, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        V(N, 11.4500, 9.3000, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
        V(N, 11.4500, 9.3000, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
        V(N, 5.3250, 9.4250, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        V(N, 5.3250, 9.4250, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
        V(N, 5.3250, 9.4250, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
        V(N, 5.6000, 9.1000, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        V(N, 5.6000, 9.1000, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
        V(N, 5.6000, 9.1000, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
        V(N, 5.9000, 8.7900, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        V(N, 5.9000, 8.7900, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
        V(N, 5.9000, 8.7900, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
        V(N, 6.8500, 10.4000, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        V(N, 6.8500, 10.4000, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
        V(N, 6.8500, 10.4000, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
        V(N, 8.5500, 11.6600, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        V(N, 8.5500, 11.6600, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
        V(N, 8.5500, 11.6600, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
        V(N, 8.5500, 12.1000, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        V(N, 8.5500, 12.1000, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
        V(N, 8.5500, 12.1000, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
        V(N, 9.0000, 11.8300, 0.2700, 0.1500, eMidLayer1, eMidLayer2);
        V(N, 9.0000, 11.8300, 0.3000, 0.1500, eMidLayer2, eMidLayer4);
        V(N, 9.0000, 11.8300, 0.3000, 0.1500, eMidLayer4, eBottomLayer);
        V(N, 9.4000, 7.0200, 0.3000, 0.1500, eMidLayer3, eMidLayer1);
        V(N, 9.4000, 7.0200, 0.3000, 0.1500, eTopLayer, eMidLayer3);
        T(N, eMidLayer1, 1.1000, 5.5500, 9.1500, 5.5500, 9.6500);
        T(N, eMidLayer1, 1.1000, 5.5500, 9.6500, 5.7850, 9.8850);
        T(N, eMidLayer1, 1.1000, 5.7850, 9.8850, 9.4000, 9.8850);
        T(N, eMidLayer1, 1.1000, 9.1200, 11.0000, 8.4600, 11.6600);
        T(N, eMidLayer1, 1.1000, 9.1200, 9.8850, 9.1200, 11.0000);
        T(N, eMidLayer1, 1.1000, 9.4000, 9.8850, 9.4000, 7.4500);
        T(N, eMidLayer1, 1.1000, 9.4000, 9.3500, 12.0000, 9.3500);
        T(N, eBottomLayer, 0.4000, 8.5500, 11.6600, 8.5500, 12.1000);
        T(N, eBottomLayer, 0.4000, 9.1000, 11.8300, 8.5500, 11.8300);
        T(N, eTopLayer, 0.4000, 9.4000, 6.0000, 9.4000, 5.7500);
        T(N, eTopLayer, 0.4000, 9.4000, 7.4500, 9.4000, 7.0200);
        T(N, eTopLayer, 0.8000, 9.4000, 7.0200, 9.4000, 6.0000);
    End;
End;

Procedure AddAll;
Begin
    AddPart1;
    AddPart2;
    AddPart3;
End;

Procedure CopperRev6;
Var
    Why : String;
    i   : Integer;
Begin
    Brd := GuardBoard('CopperRev6');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    NPadOk := 0;
    Info := '';
    If Not CompOk('X3', 'MOLEX-503398-1892', False, 270.0, 7.8250, 11.5800, 0.002, Why) Then Fail('before (run FabB6_Place > PlaceRev6 first): ' + Why);
    PrePad('X3', '1', 'SD-DAT2', 2.2000, 9.2000);
    PrePad('X3', '2', 'SD-DAT3', 2.2000, 10.3000);
    PrePad('X3', '3', 'SD-CMD', 2.2000, 11.4000);
    PrePad('X3', '4', 'VCC3V3', 2.2000, 12.5000);
    PrePad('X3', '5', 'SD-CLK', 2.2000, 13.6000);
    PrePad('X3', '6', 'GND', 2.2000, 14.7000);
    PrePad('X3', '7', 'SD-DAT0', 2.2000, 15.8000);
    PrePad('X3', '8', 'SD-DAT1', 2.2000, 16.9000);
    PrePad('X3', 'G1', 'GND', 2.2150, 5.3200);
    PrePad('X3', 'G2', 'GND', 2.7000, 17.9800);
    PrePad('X3', 'G3', 'GND', 13.4650, 5.1000);
    PrePad('X3', 'G4', 'GND', 13.4650, 18.0600);
    PrePad('X3', 'A', '', 14.7400, 11.6750);
    PrePad('X3', 'B', 'GND', 14.6650, 7.4100);
    NetWanted('GND', 'before');
    NetWanted('LD4_A', 'before');
    NetWanted('PWR_CHRG', 'before');
    NetWanted('SD-CLK', 'before');
    NetWanted('SD-CMD', 'before');
    NetWanted('SD-DAT0', 'before');
    NetWanted('SD-DAT1', 'before');
    NetWanted('SD-DAT2', 'before');
    NetWanted('SD-DAT3', 'before');
    NetWanted('TDI', 'before');
    NetWanted('USB5V0', 'before');
    NetWanted('VCC3V3', 'before');
    NetWanted('VU', 'before');
    AT := TStringList.Create; AV := TStringList.Create; RT := TStringList.Create; RV := TStringList.Create;
    RX := TStringList.Create; RY := TStringList.Create; FT := TStringList.Create; FA := TStringList.Create;
    AT.Sorted := True; AV.Sorted := True; RT.Sorted := True; RV.Sorted := True;
    LoadRTAll; LoadRVAll; LoadRXAll; LoadRYAll; LoadATAll; LoadAVAll;
    Kill := TInterfaceList.Create; KillV := TInterfaceList.Create;
    TotalsOk(5592, 2007, 'before');
    Scan;
    CountsBefore(RT, RX);
    CountsBefore(RV, RY);
    AbsentBefore(AT, RT);
    AbsentBefore(AV, RV);
    If (RT.Count + RX.Count <> 166) Or (RV.Count + RY.Count <> 86) Or (Kill.Count <> 166) Or (KillV.Count <> 86) Then
        Fail('before: found ' + IntToStr(Kill.Count) + ' of 166 tracks and ' + IntToStr(KillV.Count) + ' of 86 vias to remove');
    If (AT.Count <> 97) Or (AV.Count <> 130) Then Fail('before: the lists of added keys hold ' + IntToStr(AT.Count) + ' + ' + IntToStr(AV.Count) + ', expected 97 + 130');
    If NBad > 0 Then
    Begin
        Kill.Free;
        KillV.Free;
        ShowMessage('Refusing (CopperRev6): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad + #13#10 + Info);
        Exit;
    End;

    For i := 0 To KillV.Count - 1 Do Brd.RemovePCBObject(KillV.Items[i]);
    For i := 0 To Kill.Count - 1 Do Brd.RemovePCBObject(Kill.Items[i]);
    AddAll;
    Brd.ViewManager_FullUpdate;

    { ---- after ---- }
    FT.Free; FA.Free; Kill.Free; KillV.Free;
    FT := TStringList.Create; FA := TStringList.Create;
    Kill := TInterfaceList.Create; KillV := TInterfaceList.Create;
    Scan;
    Kill.Free; KillV.Free;
    CountsAfter(AT, RT);
    CountsAfter(AV, RV);
    TotalsOk(5523, 2051, 'after');
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE (CopperRev6): ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad + #13#10 + Info)
    Else
        ShowMessage('CopperRev6 OK: ' + 'removed 166 tracks and 86 vias, added 97 tracks and 130 vias on 13 nets.' + #13#10 + Info + 'Do not save yet. Next: FabB6_Keepout > KeepoutRev6.');
End;

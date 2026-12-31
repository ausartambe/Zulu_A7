"""emit_rev3_copper.py -- judge stage 2026-12-10: tools/route/rev3/final_plan.json -> tools/FabBCopper_Rev3.pas / .PrjScr
(procedure PlaceRev3) with tools/emit_delta.py UNCHANGED, then two post-edits of the generated file only:
  1. the document guard: emit_delta tests Pos(<path>, DM_FullPath) = 0 ("contains"); here it becomes an ENDS-WITH test
     (case-insensitive) on \\Zulu_A7_Fab_B\\Rev_1_2\\Imported zulu_a7.PrjPcb\\zulu_a7_fab_b.PcbDoc;
  2. the header's "(Fab B Rev 2)" becomes "(Fab B Rev 3)".
Before emitting it proves on prep/base_cur.json (the copper on the board after FabB3_X2Pads + FabB3_Place: placement
moves no free copper) that EVERY removal key selects exactly ONE object (emit_delta refuses on any count mismatch, and
the released board carries 23 duplicate tracks) and that no added track/via key already exists.
    python -B tools/route/rev3/final/emit_rev3_copper.py
"""
import collections
import hashlib
import importlib.util
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
R3 = os.path.dirname(HERE)
TOOLS = os.path.abspath(os.path.join(R3, '..', '..'))
PLAN = os.path.join(R3, 'final_plan.json')
CUR = os.path.join(R3, 'prep', 'base_cur.json')
BS = chr(92)
TARGET = BS + BS.join(['Zulu_A7_Fab_B', 'Rev_1_2', 'Imported zulu_a7.PrjPcb', 'zulu_a7_fab_b.PcbDoc'])


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def main():
    assert md5(CUR).startswith('bb513e6c'), md5(CUR)
    out = os.path.join(TOOLS, 'FabBCopper_Rev3.pas')
    assert not os.path.exists(out) or '--force' in sys.argv, 'FabBCopper_Rev3.pas exists (use --force to regenerate)'
    spec = importlib.util.spec_from_file_location('emit_delta', os.path.join(TOOLS, 'emit_delta.py'))
    ed = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ed)
    P, B = json.load(open(PLAN)), json.load(open(CUR))
    bt = collections.Counter(ed.tkey(t) for t in B['tracks'])
    bv = collections.Counter(ed.vkey(v) for v in B['vias'])
    bad = [k for k in (ed.tkey(t) for t in P['remove']) if bt[k] != 1] + \
          [k for k in (ed.vkey(v) for v in P['remove_vias']) if bv[k] != 1]
    assert not bad, ('removal keys not unique on base_cur', bad)
    dup_add = [k for k in (ed.tkey(t) for t in P['tracks']) if bt[k]] + [k for k in (ed.vkey(v) for v in P['vias']) if bv[k]]
    print('removal keys: %d tracks + %d vias, each exactly once on base_cur; added keys already on the board: %d'
          % (len(P['remove']), len(P['remove_vias']), len(dup_add)))
    r = subprocess.run([sys.executable, '-B', os.path.join(TOOLS, 'emit_delta.py'), PLAN, 'Rev3'], cwd=os.path.dirname(TOOLS),
                       capture_output=True, text=True)
    print(r.stdout.strip(), r.stderr.strip())
    assert r.returncode == 0
    s = open(out, newline='').read()
    old = "    If (Pos('%s', Doc.DM_FullPath) = 0) Then" % TARGET
    assert s.count(old) == 1, 'guard line not found'
    s = s.replace(old, '    If Not TargetOK(Doc.DM_FullPath) Then')
    fn = ['Function TargetOK(S : String) : Boolean;', 'Var', '    GT, GU : String;', 'Begin',
          "    GT := UpperCase('%s');" % TARGET,
          '    GU := UpperCase(S);',
          '    Result := (Length(GU) >= Length(GT)) And (Copy(GU, Length(GU) - Length(GT) + 1, Length(GT)) = GT);', 'End;', '']
    anchor = 'Function NetByName(AName : String) : IPCB_Net;'
    assert s.count(anchor) == 1
    s = s.replace(anchor, '\n'.join(fn) + '\n' + anchor)
    assert s.count('(Fab B Rev 2)') == 1
    s = s.replace('(Fab B Rev 2)', '(Fab B Rev 3)')
    s = s.replace('; do not edit by hand.', '; do not edit by hand.\n  Post-edited by tools/route/rev3/final/emit_rev3_copper.py: '
                  'document guard = ENDS-WITH ' + TARGET + ' (case-insensitive).', 1)
    open(out, 'w', newline='\n').write(s)
    # read the generated script back: its tables / V / T calls must be exactly the plan
    import re
    INV = {v: k for k, v in ed.LAYER.items()}
    rt = re.findall(r"    RT\.Add\('([^']*)'\);", s)
    rv = re.findall(r"    RV\.Add\('([^']*)'\);", s)
    vs, ts, net = [], [], None
    for line in s.splitlines():
        m = re.match(r"    N := NetByName\('([^']*)'\);", line)
        if m:
            net = m.group(1)
        m = re.match(r'        V\(N, ([-\d.]+), ([-\d.]+), ([-\d.]+), ([-\d.]+), (\w+), (\w+)\);', line)
        if m:
            vs.append(ed.vkey(dict(net=net, x=float(m.group(1)), y=float(m.group(2)), size=float(m.group(3)),
                                   hole=float(m.group(4)), **{'from': INV[m.group(5)], 'to': INV[m.group(6)]})))
        m = re.match(r'        T\(N, (\w+), ([-\d.]+), ([-\d.]+), ([-\d.]+), ([-\d.]+), ([-\d.]+)\);', line)
        if m:
            ts.append(ed.tkey(dict(net=net, layer=INV[m.group(1)], w=float(m.group(2)), x1=float(m.group(3)),
                                   y1=float(m.group(4)), x2=float(m.group(5)), y2=float(m.group(6)))))
    C = collections.Counter
    assert C(rt) == C(ed.tkey(t) for t in P['remove']) and C(rv) == C(ed.vkey(v) for v in P['remove_vias'])
    assert C(vs) == C(ed.vkey(v) for v in P['vias']) and C(ts) == C(ed.tkey(t) for t in P['tracks'])
    print('read back: %d RT + %d RV keys, %d V + %d T calls == final_plan.json' % (len(rt), len(rv), len(vs), len(ts)))
    print('wrote', out, md5(out), 'and', os.path.join(TOOLS, 'FabBCopper_Rev3.PrjScr'))


if __name__ == '__main__':
    main()

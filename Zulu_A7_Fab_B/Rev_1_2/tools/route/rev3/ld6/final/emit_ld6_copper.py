"""emit_ld6_copper.py -- judge stage 2026-12-10 (LD6 move): tools/route/rev3/ld6/final/final_plan.json ->
tools/FabBCopper_LD6.pas / .PrjScr (procedure CopperLD6) with tools/emit_delta.py UNCHANGED, then post-edits of the
generated file only.  A copy of tools/route/rev3/final/emit_rev3_copper.py with its paths changed and two more edits:
  1. the document guard: emit_delta tests Pos(<path>, DM_FullPath) = 0 ("contains"); here it becomes an ENDS-WITH test
     (case-insensitive) on \\Zulu_A7_Fab_B\\Rev_1_2\\Imported zulu_a7.PrjPcb\\zulu_a7_fab_b.PcbDoc (as emit_rev3_copper);
  2. the header's "(Fab B Rev 2)" becomes "(Fab B Rev 3)" (as emit_rev3_copper);
  3. the procedure emit_delta names PlaceLD6 becomes CopperLD6 (the run order names it so; FabB3_LD6Place.pas holds
     PlaceLD6L, and a distinct name keeps Altium's compiled-script cache apart);
  4. the closing message names the next steps of tools/route/rev3/ld6/APPLY.md instead of "Save only the PCB".
Before emitting it proves on final/base_moved.json (the copper on the board after FabB3_LD6Place: a placement moves no
free copper, so it is the released copper, CURRENT fix2/model_saved_eco.json, with only the LD6 / R136 pads moved)
that EVERY removal key selects exactly ONE object (emit_delta refuses on any count mismatch, and the released board
carries 23 duplicate tracks) and that no added track / via key already exists.  After writing, it reads the script
back: its RT / RV tables and V / T calls must equal final_plan.json, and every routine it calls must be declared.
    python -B tools/route/rev3/ld6/final/emit_ld6_copper.py [--force]
"""
import collections
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
PLAN = os.path.join(HERE, 'final_plan.json')
PLAN_MD5 = '39a5951b6a7e2bc8abbeceff0bbd8428'
CUR = os.path.join(HERE, 'base_moved.json')
CUR_MD5 = 'f86cc90edd899aaf90c8a292ab406a17'
NAME = 'LD6'
PROC = 'CopperLD6'
BS = chr(92)
TARGET = BS + BS.join(['Zulu_A7_Fab_B', 'Rev_1_2', 'Imported zulu_a7.PrjPcb', 'zulu_a7_fab_b.PcbDoc'])


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def main():
    assert md5(PLAN) == PLAN_MD5, ('final_plan.json changed', md5(PLAN))
    assert md5(CUR) == CUR_MD5, ('base_moved.json changed', md5(CUR))
    out = os.path.join(TOOLS, 'FabBCopper_%s.pas' % NAME)
    assert not os.path.exists(out) or '--force' in sys.argv, 'FabBCopper_%s.pas exists (use --force to regenerate)' % NAME
    spec = importlib.util.spec_from_file_location('emit_delta', os.path.join(TOOLS, 'emit_delta.py'))
    ed = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ed)
    P, B = json.load(open(PLAN)), json.load(open(CUR))
    assert not P.get('moves'), 'final_plan.json must have moves []'
    bt = collections.Counter(ed.tkey(t) for t in B['tracks'])
    bv = collections.Counter(ed.vkey(v) for v in B['vias'])
    bad = [k for k in (ed.tkey(t) for t in P['remove']) if bt[k] != 1] + \
          [k for k in (ed.vkey(v) for v in P['remove_vias']) if bv[k] != 1]
    assert not bad, ('removal keys not unique on base_moved', bad)
    dup_add = [k for k in (ed.tkey(t) for t in P['tracks']) if bt[k]] + [k for k in (ed.vkey(v) for v in P['vias']) if bv[k]]
    assert not dup_add, ('added keys already on the board', dup_add)
    print('removal keys: %d tracks + %d vias, each exactly once on base_moved; added keys already on the board: %d'
          % (len(P['remove']), len(P['remove_vias']), len(dup_add)))
    r = subprocess.run([sys.executable, '-B', os.path.join(TOOLS, 'emit_delta.py'), PLAN, NAME], cwd=os.path.dirname(TOOLS),
                       capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
    print(r.stdout.strip(), r.stderr.strip())
    assert r.returncode == 0
    s = open(out, newline='').read()
    # 1. guard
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
    # 2. header
    assert s.count('(Fab B Rev 2)') == 1
    s = s.replace('(Fab B Rev 2)', '(Fab B Rev 3)')
    s = s.replace('; do not edit by hand.', '; do not edit by hand.\n  Post-edited by tools/route/rev3/ld6/final/emit_ld6_copper.py: '
                  'document guard = ENDS-WITH ' + TARGET + ' (case-insensitive);\n  procedure Place%s renamed %s; '
                  'closing message names the next steps (tools/route/rev3/ld6/APPLY.md).' % (NAME, PROC), 1)
    # 3. procedure name
    assert s.count('Procedure Place%s;' % NAME) == 1 and s.count('Run Place%s with' % NAME) == 1
    s = s.replace('Procedure Place%s;' % NAME, 'Procedure %s;' % PROC).replace('Run Place%s with' % NAME, 'Run %s with' % PROC)
    assert s.count('Place%s' % NAME) == 1, 'only the header note may still name Place%s' % NAME
    # 4. closing message
    old_msg = ". Save only the PCB, then mark microvias.');"
    assert s.count(old_msg) == 1
    s = s.replace(old_msg, ". Next: FabB3_LD6Silk > SilkLD6, Repour All, FabB3_LD6Conn > RebuildConnLD6, then save the PCB "
                           "and mark microvias (APPLY.md).');")
    open(out, 'w', newline='\n').write(s)

    # read the generated script back: its tables / V / T calls must be exactly the plan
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
    assert len(vs) == len(P['vias']) and len(ts) == len(P['tracks']) and len(rt) == len(P['remove']) and len(rv) == len(P['remove_vias'])
    # the guard is the ENDS-WITH one, once, before anything else in the procedure body
    assert s.count('If Not TargetOK(Doc.DM_FullPath) Then') == 1 and 'Pos(' not in s and s.count('Procedure %s;' % PROC) == 1
    # every routine called is declared (an undeclared name halts DelphiScript before any handler runs)
    builtin = {'ShowMessage', 'IntToStr', 'FloatToStr', 'FormatFloat', 'CoordToMMs', 'MMsToCoord', 'MkSet', 'Abs', 'Copy',
               'Length', 'UpperCase', 'Chr', 'Round', 'GetWorkspace', 'If', 'And', 'Or', 'Not'}
    code = re.sub(r"'[^']*'", "''", re.sub(r'\{[^}]*\}', '', s))
    decl = set(re.findall(r'^(?:Function|Procedure) (\w+)', code, re.M))
    calls = set(re.findall(r'(?<![.\w])([A-Z]\w*)\s*\(', code))
    und = sorted(calls - decl - builtin)
    assert not und, ('undeclared routines', und)
    assert '\r' not in s
    print('read back: %d RT + %d RV keys, %d V + %d T calls == final_plan.json; guard ENDS-WITH; 0 undeclared routines'
          % (len(rt), len(rv), len(vs), len(ts)))
    print('wrote', out, md5(out), 'and', os.path.join(TOOLS, 'FabBCopper_%s.PrjScr' % NAME),
          md5(os.path.join(TOOLS, 'FabBCopper_%s.PrjScr' % NAME)))


if __name__ == '__main__':
    main()

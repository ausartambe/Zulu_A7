"""prove_scripts.py -- fix round 2026-12-11 (Fab B Rev 4 JTAG row): independent proofs on the emitted Altium scripts,
written apart from the emitters.  Read-only on the project; the PcbDoc is read from a SCRATCH COPY only.

    python -B tools/route/rev4/jtag/final/prove_scripts.py <scratch_dir> [out.json]

S4  tables: FabBCopper_Rev4Jtag.pas RT / RV removal tables and its V / T calls (net from the NetByName line above) ==
    final_plan.json as multisets (emit_delta tkey / vkey); FabB4_Check.pas AT / AV / RT / RV tables == the plan keys;
    CheckRev4's per-site ViaCount expectations == the via count at each site in gates/final3/result_model.json.
    native: the PcbDoc is copied to <scratch_dir>, the copy's md5 must be e7c1957d, its Tracks6 / Vias6 records are
    decoded with olefile (tools/route/x3_3m/A/scripts/native_extract.py method: free copper = net set, polygon 65535,
    no component, not keep-out; coordinates minus the Board6 origin) and every removal key must select exactly ONE native
    object and exactly ONE base_moved object; no added key may already exist natively or on base_moved.
S5  API corpus: comments ({ }, (* *), //) and strings removed; every .member and every identifier the script does not
    declare itself (routine names, parameters, Var names) must occur (case-insensitive) in a proven script: Rev_4
    tools/FabB*.pas except the five JTAG scripts, Rev_3 tools/FabB3_*.pas and FabBCopper_LD6.pas, no-PMOD Rev_4
    tools/*.pas.  'Local' must not be an identifier.  Guards: the ENDS-WITH Rev_4 path guard; Place / Copper refusals
    before the first write; PlaceJtag4's DO NOT SAVE on a post-check failure; CheckRev4 has no write; FabB4_Silk.* gone.
"""
import hashlib
import importlib.util
import json
import os
import re
import shutil
import struct
import sys
from collections import Counter

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
REV4 = os.path.dirname(TOOLS)
R3T = os.path.join(os.path.dirname(REV4), 'Rev_1_2', 'tools')
NPT = os.path.join(os.path.dirname(os.path.dirname(REV4)), 'Zulu_A7_no_pmod', 'Rev_4', 'tools')
PCB = os.path.join(REV4, 'Imported zulu_a7.PrjPcb', 'zulu_a7_fab_b.PcbDoc')
PCB_MD5 = 'e7c1957dae58028baa9ffde699cb468b'
NEW5 = ('FabB4_JtagPlace.pas', 'FabBCopper_Rev4Jtag.pas', 'FabB4_Silk.pas', 'FabB4_Conn.pas', 'FabB4_Check.pas')
SCRIPTS = ('FabB4_JtagPlace', 'FabBCopper_Rev4Jtag', 'FabB4_Conn', 'FabB4_Check')
U = 2.54e-6
NLAYER = {1: 'Top Layer', 4: 'L2-GND', 2: 'L3-SIG', 3: 'L4-SIG', 5: 'L5-VCC3V3', 32: 'Bottom Layer'}
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
KEYWORDS = {w.lower() for w in (
    'and array as begin case const div do downto else end except exit finally for function if in is mod nil not of or '
    'procedure repeat result then to try type until uses var while with xor true false shl shr').split()}
TARGET = '\\Zulu_A7_Fab_B\\Rev_1_3\\Imported zulu_a7.PrjPcb\\zulu_a7_fab_b.PcbDoc'


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def strip(code):
    code = re.sub(r'\{[^}]*\}', ' ', code)
    code = re.sub(r'\(\*.*?\*\)', ' ', code, flags=re.S)
    code = re.sub(r"'(?:[^']|'')*'", "''", code)
    code = re.sub(r'//[^\n]*', ' ', code)
    return code


def members_and_idents(code):
    members = {m.lower() for m in re.findall(r'\.\s*([A-Za-z_]\w*)', code)}
    no_members = re.sub(r'\.\s*[A-Za-z_]\w*', ' ', code)
    no_members = re.sub(r'#\d+', ' ', no_members)
    idents = {w.lower() for w in re.findall(r'\b([A-Za-z_]\w*)\b', no_members)}
    return members, idents


def declared(code):
    out = set()
    for m in re.finditer(r'\b(?:Procedure|Function)\s+(\w+)\s*(\(([^)]*)\))?', code, re.I):
        out.add(m.group(1).lower())
        for part in (m.group(3) or '').split(';'):
            names = part.split(':')[0]
            names = re.sub(r'^\s*(?:Var|Const)\s+', '', names, flags=re.I)
            out |= {n.strip().lower() for n in names.split(',') if n.strip()}
    for blk in re.finditer(r'\bVar\b(.*?)(?=\bBegin\b|\bProcedure\b|\bFunction\b)', code, re.S | re.I):
        for line in blk.group(1).split(';'):
            if ':' in line:
                out |= {n.strip().lower() for n in line.split(':')[0].split(',') if n.strip()}
    return out


def native(copy):
    import olefile
    f = olefile.OleFileIO(copy)

    def kvs(stream, key):
        d = f.openstream(stream).read().decode('latin-1', 'replace')
        out = []
        for r in (x for x in d.split(chr(0)) if key in x):
            out.append(dict(i.split('=', 1) for i in r.strip('|').split('|') if '=' in i))
        return out
    nets = {i: kv.get('NAME') for i, kv in enumerate(kvs('Nets6/Data', 'NAME='))}
    b6 = kvs('Board6/Data', 'ORIGINX')[0]
    ox, oy = (float(b6[k].replace('mil', '')) * 0.0254 for k in ('ORIGINX', 'ORIGINY'))
    tracks, vias = [], []
    d = f.openstream('Tracks6/Data').read()
    i = 0
    while i + 5 <= len(d):
        t = d[i]
        ln = struct.unpack('<I', d[i + 1:i + 5])[0]
        b = d[i + 5:i + 5 + ln]
        i += 5 + ln
        if t != 4:
            continue
        net = struct.unpack('<h', b[3:5])[0]
        poly = struct.unpack('<H', b[5:7])[0]
        comp = struct.unpack('<H', b[7:9])[0]
        if b[0] not in NLAYER or net < 0 or poly != 65535 or comp != 65535 or b[2] == 2:
            continue
        x1, y1, x2, y2, w = (struct.unpack('<i', b[o:o + 4])[0] * U for o in (13, 17, 21, 25, 29))
        tracks.append(dict(net=nets[net], layer=NLAYER[b[0]], w=w, x1=x1 - ox, y1=y1 - oy, x2=x2 - ox, y2=y2 - oy))
    d = f.openstream('Vias6/Data').read()
    i = 0
    while i + 5 <= len(d):
        t = d[i]
        ln = struct.unpack('<I', d[i + 1:i + 5])[0]
        b = d[i + 5:i + 5 + ln]
        i += 5 + ln
        if t != 3:
            continue
        net = struct.unpack('<h', b[3:5])[0]
        if net < 0:
            continue
        i0, i1 = sorted((STACK.index(NLAYER[b[29]]), STACK.index(NLAYER[b[30]])))
        x, y, size, hole = (struct.unpack('<i', b[o:o + 4])[0] * U for o in (13, 17, 21, 25))
        vias.append(dict(net=nets[net], x=x - ox, y=y - oy, size=size, hole=hole, span=STACK[i0:i1 + 1]))
    f.close()
    return tracks, vias, (ox, oy)


def main():
    scratch = sys.argv[1]
    out_p = sys.argv[2] if len(sys.argv) > 2 else None
    probs, rep = [], {}
    spec = importlib.util.spec_from_file_location('emit_delta', os.path.join(TOOLS, 'emit_delta.py'))
    ed = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ed)
    INV = {v: k for k, v in ed.LAYER.items()}
    P = json.load(open(os.path.join(HERE, 'final_plan.json')))
    B = json.load(open(os.path.join(HERE, 'base_moved.json')))
    R = json.load(open(os.path.join(HERE, 'gates', 'final3', 'result_model.json')))
    rep['md5'] = {n: md5(os.path.join(HERE, n)) for n in ('final_plan.json', 'base_moved.json')}
    rep['md5']['result_model'] = md5(os.path.join(HERE, 'gates', 'final3', 'result_model.json'))
    pk = {'rt': Counter(ed.tkey(t) for t in P['remove']), 'rv': Counter(ed.vkey(v) for v in P['remove_vias']),
          'at': Counter(ed.tkey(t) for t in P['tracks']), 'av': Counter(ed.vkey(v) for v in P['vias'])}
    # ---------------- S4 copper script tables
    cp = open(os.path.join(TOOLS, 'FabBCopper_Rev4Jtag.pas'), newline='').read()
    rt = Counter(re.findall(r"^    RT\.Add\('([^']*)'\);$", cp, re.M))
    rv = Counter(re.findall(r"^    RV\.Add\('([^']*)'\);$", cp, re.M))
    vs, ts, net = Counter(), Counter(), None
    for line in cp.splitlines():
        m = re.match(r"^    N := NetByName\('([^']*)'\);$", line)
        if m:
            net = m.group(1)
        m = re.match(r'^        V\(N, ([-\d.]+), ([-\d.]+), ([-\d.]+), ([-\d.]+), (\w+), (\w+)\);$', line)
        if m:
            vs[ed.vkey(dict(net=net, x=float(m.group(1)), y=float(m.group(2)), size=float(m.group(3)), hole=float(m.group(4)),
                            **{'from': INV[m.group(5)], 'to': INV[m.group(6)]}))] += 1
        m = re.match(r'^        T\(N, (\w+), ([-\d.]+), ([-\d.]+), ([-\d.]+), ([-\d.]+), ([-\d.]+)\);$', line)
        if m:
            ts[ed.tkey(dict(net=net, layer=INV[m.group(1)], w=float(m.group(2)), x1=float(m.group(3)), y1=float(m.group(4)),
                            x2=float(m.group(5)), y2=float(m.group(6))))] += 1
    rep['copper_tables'] = {'RT': sum(rt.values()), 'RV': sum(rv.values()), 'T': sum(ts.values()), 'V': sum(vs.values()),
                            'equal': [rt == pk['rt'], rv == pk['rv'], ts == pk['at'], vs == pk['av']]}
    if not all(rep['copper_tables']['equal']):
        probs.append('FabBCopper_Rev4Jtag tables != final_plan.json %s' % rep['copper_tables'])
    # ---------------- S4 check script tables + via sites
    ck = open(os.path.join(TOOLS, 'FabB4_Check.pas'), newline='').read()
    ctab = {k: Counter(re.findall(r"^    %s\.Add\('([^']*)'\);$" % k.upper(), ck, re.M)) for k in ('at', 'av', 'rt', 'rv')}
    rep['check_tables'] = {k: [sum(v.values()), v == pk[k]] for k, v in ctab.items()}
    if not all(v[1] for v in rep['check_tables'].values()):
        probs.append('FabB4_Check tables != final_plan.json %s' % rep['check_tables'])
    vc = re.findall(r"n := ViaCount\('', ([\d.]+), ([\d.]+), eTopLayer, eTopLayer, 0, 0, True\);\n    If n <> (\d+) Then", ck)
    sites_p = {(round(v['x'], 4), round(v['y'], 4)) for v in P['vias'] + P['remove_vias']}
    got = {(float(x), float(y)): int(c) for x, y, c in vc}
    want = {s: sum(1 for w in R['vias'] if abs(w['x'] - s[0]) <= 0.001 and abs(w['y'] - s[1]) <= 0.001) for s in sites_p}
    rep['check_sites'] = {'n': len(vc), 'equal': got == want, 'counts': sorted(Counter(want.values()).items())}
    if got != want or len(vc) != len(sites_p):
        probs.append('FabB4_Check ViaCount sites != result model')
    # ---------------- S4 native keys on a scratch copy
    os.makedirs(scratch, exist_ok=True)
    copy = os.path.join(scratch, 'zulu_a7_fab_b.PcbDoc.copy')
    shutil.copyfile(PCB, copy)
    rep['pcb_copy'] = {'path': copy, 'md5': md5(copy), 'pcb_md5_after': md5(PCB)}
    if rep['pcb_copy']['md5'] != PCB_MD5 or rep['pcb_copy']['pcb_md5_after'] != PCB_MD5:
        probs.append('PcbDoc / copy md5 %s' % rep['pcb_copy'])
    nt, nv, origin = native(copy)
    ntk, nvk = Counter(ed.tkey(t) for t in nt), Counter(ed.vkey(v) for v in nv)
    btk, bvk = Counter(ed.tkey(t) for t in B['tracks']), Counter(ed.vkey(v) for v in B['vias'])
    miss = {'native_rt': [k for k in pk['rt'] if ntk[k] != 1], 'native_rv': [k for k in pk['rv'] if nvk[k] != 1],
            'base_rt': [k for k in pk['rt'] if btk[k] != 1], 'base_rv': [k for k in pk['rv'] if bvk[k] != 1],
            'native_added_present': [k for k in pk['at'] if ntk[k]] + [k for k in pk['av'] if nvk[k]],
            'base_added_present': [k for k in pk['at'] if btk[k]] + [k for k in pk['av'] if bvk[k]]}
    rep['native'] = {'origin_mm': origin, 'tracks': len(nt), 'vias': len(nv), 'base_moved_tracks': len(B['tracks']),
                     'base_moved_vias': len(B['vias']), 'removal_keys': [sum(pk['rt'].values()), sum(pk['rv'].values())],
                     'misses': {k: len(v) for k, v in miss.items()}}
    if any(miss.values()):
        probs.append('native / base_moved key misses %s' % {k: v[:5] for k, v in miss.items() if v})
    # ---------------- S5 API corpus
    corpus = sorted([os.path.join(TOOLS, n) for n in os.listdir(TOOLS) if n.startswith('FabB') and n.endswith('.pas') and n not in NEW5] +
                    [os.path.join(R3T, n) for n in os.listdir(R3T) if (n.startswith('FabB3_') and n.endswith('.pas')) or n == 'FabBCopper_LD6.pas'] +
                    [os.path.join(NPT, n) for n in os.listdir(NPT) if n.endswith('.pas')])
    cm, ci = set(), set()
    for p in corpus:
        m, i_ = members_and_idents(strip(open(p, newline='', encoding='latin-1').read()))
        cm |= m
        ci |= i_
    rep['corpus'] = {'files': len(corpus), 'members': len(cm), 'identifiers': len(ci)}
    rep['scripts'] = {}
    for nm in SCRIPTS:
        t = open(os.path.join(TOOLS, nm + '.pas'), newline='').read()
        code = strip(t)
        m, i_ = members_and_idents(code)
        dec = declared(code)
        ext = i_ - dec - KEYWORDS
        um, ui = sorted(m - cm), sorted(ext - ci)
        r = {'md5': md5(os.path.join(TOOLS, nm + '.pas')), 'prjscr_md5': md5(os.path.join(TOOLS, nm + '.PrjScr')),
             'members': len(m), 'external_identifiers': len(ext), 'declared': len(dec), 'unproven_members': um,
             'unproven_identifiers': ui, 'Local_identifier': 'local' in i_, 'CR': '\r' in t, 'non_ascii': any(ord(c) > 127 for c in t)}
        # guards
        if nm == 'FabBCopper_Rev4Jtag':
            g = ("GT := UpperCase('%s');" % TARGET in t and 'If Not TargetOK(Doc.DM_FullPath) Then' in t and
                 'Copy(GU, Length(GU) - Length(GT) + 1, Length(GT)) = GT' in t)
            body = t[t.index('Procedure CopperRev4Jtag;'):]
            order = body.index('TargetOK(') < body.index('MoverMiss(') < body.index("'Refusing: found ") < body.index('RemovePCBObject')
            r['guard_ends_with'], r['refusals_before_writes'] = g, order
        else:
            g = ("Result := S + 'Zulu_A7_Fab_B' + S + 'Rev_1_3' + S + 'Imported zulu_a7.PrjPcb' + S + 'zulu_a7_fab_b.PcbDoc';" in t and
                 'If Not EndsWithTarget(Doc.DM_FullPath) Then' in t and 'If Not EndsWithTarget(Result.FileName) Then' in t and
                 'Copy(U, Length(U) - Length(T) + 1, Length(T)) = T' in t)
            r['guard_ends_with'] = g
            proc = re.findall(r'^Procedure (\w+);$', t, re.M)[-1]
            body = t[t.index('Procedure %s;' % proc):]
            r['guard_first'] = body.index('GuardBoard(') < min(body.index(w) for w in ('BeginModify', 'RemovePCBObject', 'Fail(', 'CopperOk;')
                                                               if w in body)
            if nm == 'FabB4_JtagPlace':
                r['refusals_before_writes'] = body.index("'Refusing (PlaceJtag4): ") < body.index('PCBServer.PreProcess;') < \
                    min(body.index(w) for w in ('PlaceRN(', 'SetJpStack(', 'HideName('))
                post = body[body.index('{ ---- after ---- }'):]
                r['do_not_save_on_post_fail'] = "If NBad > 0 Then\n        ShowMessage('DO NOT SAVE (PlaceJtag4): " in post
            if nm == 'FabB4_Check':
                r['read_only'] = not re.search(r'BeginModify|EndModify|PreProcess|PostProcess|RemovePCBObject|AddPCBObject|'
                                               r'SaveToFile|GraphicallyInvalidate|\.Text\s*:=', code)
        rep['scripts'][nm] = r
        bad = [k for k in ('guard_ends_with', 'guard_first', 'refusals_before_writes', 'do_not_save_on_post_fail', 'read_only')
               if k in r and not r[k]]
        if um or ui or r['Local_identifier'] or r['CR'] or r['non_ascii'] or bad:
            probs.append('%s: unproven members %s, identifiers %s, Local %s, CR %s, non-ASCII %s, failed %s' % (
                nm, um, ui, r['Local_identifier'], r['CR'], r['non_ascii'], bad))
    rep['silk_gone'] = not any(os.path.exists(os.path.join(TOOLS, 'FabB4_Silk' + e)) for e in ('.pas', '.PrjScr'))
    if not rep['silk_gone']:
        probs.append('tools/FabB4_Silk.* still exist')
    rep['problems'] = probs
    if out_p:
        json.dump(rep, open(out_p, 'w', newline='\n'), indent=1, default=str)
    print('S4 copper tables: %s' % rep['copper_tables'])
    print('S4 check tables: %s; via sites %s' % (rep['check_tables'], rep['check_sites']))
    print('S4 native (scratch copy %s, md5 %s; PcbDoc after %s): %s' % (copy, rep['pcb_copy']['md5'], rep['pcb_copy']['pcb_md5_after'],
                                                                       rep['native']))
    print('S5 corpus: %s' % rep['corpus'])
    for nm, r in rep['scripts'].items():
        print('   %-20s %s' % (nm, {k: v for k, v in r.items()}))
    print('FabB4_Silk.* gone: %s' % rep['silk_gone'])
    print('prove_scripts: %s' % ('PASS' if not probs else 'FAIL'))
    for p in probs:
        print('   ', p)
    return 1 if probs else 0


if __name__ == '__main__':
    sys.exit(main())

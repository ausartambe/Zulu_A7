"""prove_scripts.py -- judge stage 2026-12-11 (Fab B Rev 4 J1 step, plan B v6): independent proofs on the emitted Altium
scripts, written apart from the emitters (an adaptation of tools/route/rev4/jtag/final/prove_scripts.py).  Read-only on
the project; a PcbDoc is only ever read from a SCRATCH COPY: the pre-JTAG backup (backups/zulu_a7_fab_b.PcbDoc.pre-jtag,
e7c1957d) by default, or --pcb <a scratch copy of the SAVED post-JTAG file> once jtag/final/APPLIED.txt exists.

    python -B tools/route/rev4/j1/final/prove_scripts.py <scratch_dir> [out.json] [--pcb <post-JTAG copy>]

S4  tables: FabBCopper_Rev4J1.pas RT / RV removal tables and its V / T calls (net from the NetByName line above) ==
    final_plan.json as multisets (emit_delta tkey / vkey); FabB4_J1Check.pas AT / AV / RT / RV tables == the plan keys;
    CheckRev4J1's per-site ViaCount expectations == the via count at each site in gates/B/result_model.json.
    native copper: the backup is copied to <scratch_dir> (md5 e7c1957d), its Tracks6 / Vias6 free copper decoded with
    olefile (the JTAG prover's decoder, imported unchanged), the JTAG step's final_plan.json applied to it as a multiset
    (each JTAG removal key must select exactly one native object) -> the post-JTAG copper; that must equal the post-JTAG
    model (jtag gates/final3/result_model.json) key for key, and every J1 removal key must select exactly ONE object of it
    and of final/base_moved.json; no J1 added key may already exist.  With --pcb the copy is read directly (no compose).
    native outline / planes / silk / parts: Board6 outline, Mechanical 1 edge tracks, plane polygons (j1lib.native_outline)
    match FabB4_Outline's preconditions; exactly one free Top Overlay 'ZULU A7 2.2' at (37.70, 3.77) 1.30 / 0.18 and no
    'ZULU A7' / 'REV 2.7' (FabB4_Title's); J1 owns one Top Overlay arc at (63.40, 19.05) r 0.10 w 0.20 and the six movers
    sit at placement.json "current" with designators / comments hidden (FabB4_J1Place's), from Components6 / Texts6 /
    Arcs6 of the copy (gate geom.py output gates/B/geom_cur.json for texts / arcs).
S5  API corpus: comments and strings removed; every .member and every identifier a script does not declare itself must
    occur (case-insensitive) in a proven script: Rev_4 tools/FabB*.pas except the JTAG step's five and this step's six
    (none has run), Rev_3 tools/FabB3_*.pas + FabBCopper_LD6.pas, no-PMOD Rev_1 / Rev_2 / Rev_4 tools/*.pas.  'Local' /
    'Near' must not be identifiers.  Guards: ENDS-WITH Rev_4 path; refusals before the first write; DO NOT SAVE on a
    post-check failure (Place, Outline, Title); CheckRev4J1 has no write.
S6  title / REV readback band (fix stage 2026-12-11, verifier "scripts" finding): parsed from FabB4_Title.pas itself:
    the title precondition envelope (dT max, dB min), the REV coupling refusal (before the refusal block) and the REV
    post-check limits.  Every title Top / Bottom readback offset the script accepts, applied as-is to the REV text's
    model box, must stay inside the REV post-check (no accept-then-DO-NOT-SAVE band), and the REV post-check limits must
    stay >= 0.254 from the R134-2 / C123-2 mask openings (gates/B/geom_res.json; Silk To Solder Mask 0.254).  The REV
    anchor must equal spots.json and gates/B/silk.txt; the model box must be anchor - w/2 .. anchor + h + w/2 (y), the
    Rev 3 calibration: REV 2.6 (1.00 / 0.15, mirrored, anchor 57.30, 15.90) measured on Rev 3's released Bottom Overlay
    Gerber (read-only) must print exactly that y extent (0.002 mm).
S7  readback dry run (fix stage 2026-12-11): TitleRev4's and CheckRev4J1's box arithmetic evaluated on the PREDICTED
    Altium BoundingRectangle readbacks, from measurements only: the JTAG step's CheckRev4 readback of 'ZULU A7 2.2'
    (jtag/final/APPLIED.txt) against that text's ink on the released Rev 2 GTO gives Altium's inflation per side
    (w/2 = 0.09 measured); the new title = 'ZULU A7' ink on the released Rev 3 GTO moved to the new anchor, grown by that
    inflation; REV 2.7 = 'REV 2.6' ink on the Rev 3 GBO (same font, 1.00 / 0.15, mirrored) moved to the new anchor, grown by
    0.075 (w/2) and, as a worst case, by the title's 0.09; its left (last-glyph) edge bracketed between the '6' ink and the
    model.  Every precondition must pass (no refusal) and every post-check must pass (no DO NOT SAVE).
        python -B tools/route/rev4/j1/final/prove_scripts.py --dry-run <FabB4_Title.pas> [<FabB4_J1Check.pas>]   (S7 alone)
"""
import hashlib
import importlib.util
import json
import os
import re
import shutil
import sys
from collections import Counter

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
J1 = os.path.dirname(HERE)
TOOLS = os.path.abspath(os.path.join(J1, '..', '..', '..'))
REV4 = os.path.dirname(TOOLS)
R3T = os.path.join(os.path.dirname(REV4), 'Rev_1_2', 'tools')
NPM = os.path.join(os.path.dirname(os.path.dirname(REV4)), 'Zulu_A7_no_pmod')
JT_FINAL = os.path.join(TOOLS, 'route', 'rev4', 'jtag', 'final')
BACKUP = os.path.join(REV4, 'backups', 'zulu_a7_fab_b.PcbDoc.pre-jtag')
BACKUP_MD5 = 'e7c1957dae58028baa9ffde699cb468b'
POST_JTAG = os.path.join(JT_FINAL, 'gates', 'final3', 'result_model.json')
POST_JTAG_MD5 = '024ff3fce62585df47be5ccb7775f362'
JTAG_PLAN = os.path.join(JT_FINAL, 'final_plan.json')
JTAG_PLAN_MD5 = '136bf03725683c330466db0c77f0d661'
GATE = os.path.join(HERE, 'gates', 'B')
JTAG5 = ('FabB4_JtagPlace.pas', 'FabBCopper_Rev4Jtag.pas', 'FabB4_Silk.pas', 'FabB4_Conn.pas', 'FabB4_Check.pas')
SCRIPTS = ('FabB4_J1Place', 'FabB4_Outline', 'FabBCopper_Rev4J1', 'FabB4_Title', 'FabB4_J1Conn', 'FabB4_J1Check')
NEW6 = tuple(s + '.pas' for s in SCRIPTS)
TARGET = '\\Zulu_A7_Fab_B\\Rev_1_3\\Imported zulu_a7.PrjPcb\\zulu_a7_fab_b.PcbDoc'


def md5(p):
    with open(p, 'rb') as f:
        return hashlib.md5(f.read()).hexdigest()


def rd(p, enc=None):
    with open(p, newline='', encoding=enc) as f:
        return f.read()


def jl(p):
    with open(p) as f:
        return json.load(f)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def gerber_ink_y(path, win):
    """y extent (stroke edges) of the D01 draws / D03 flashes of round apertures wholly inside win on an RS-274X file
    (FSLAX44Y44, mm, absolute) -> [ymin, ymax] or None"""
    txt = rd(path, 'latin-1')
    ap = {int(a): float(d) for a, d in re.findall(r'%ADD(\d+)C,([\d.]+)\*%', txt)}
    cur, x, y, mode, ys = None, 0.0, 0.0, 'G01', []
    for ln in txt.split('*'):
        ln = ln.strip()
        m = re.fullmatch(r'D(\d+)', ln)
        if m and int(m.group(1)) >= 10:
            cur = int(m.group(1))
            continue
        if ln in ('G01', 'G02', 'G03'):
            mode = ln
            continue
        m = re.fullmatch(r'(G0[123])?(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+))?(?:J(-?\d+))?D0([123])', ln)
        if not m:
            continue
        mode = m.group(1) or mode
        nx = int(m.group(2)) / 1e4 if m.group(2) else x
        ny = int(m.group(3)) / 1e4 if m.group(3) else y
        d = int(m.group(6))
        seg = (x, y, nx, ny) if (d == 1 and mode == 'G01') else ((nx, ny, nx, ny) if d == 3 else None)
        if seg and cur in ap and win[0] <= min(seg[0], seg[2]) and max(seg[0], seg[2]) <= win[2] and \
                win[1] <= min(seg[1], seg[3]) and max(seg[1], seg[3]) <= win[3]:
            ys += [min(seg[1], seg[3]) - ap[cur] / 2, max(seg[1], seg[3]) + ap[cur] / 2]
        x, y = nx, ny
    return [round(min(ys), 4), round(max(ys), 4)] if ys else None


def gerber_ink_box(path, win, apw):
    """ink box of the D01 G01 draws of the round aperture apw wholly inside win -> [x0, y0, x1, y1] or None"""
    txt = rd(path, 'latin-1')
    ap = {int(a): float(d) for a, d in re.findall(r'%ADD(\d+)C,([\d.]+)\*%', txt)}
    cur, x, y, mode, b = None, 0.0, 0.0, 'G01', None
    for ln in txt.split('*'):
        ln = ln.strip()
        m = re.fullmatch(r'D(\d+)', ln)
        if m and int(m.group(1)) >= 10:
            cur = int(m.group(1))
            continue
        if ln in ('G01', 'G02', 'G03'):
            mode = ln
            continue
        m = re.fullmatch(r'(G0[123])?(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+))?(?:J(-?\d+))?D0([123])', ln)
        if not m:
            continue
        mode = m.group(1) or mode
        nx = int(m.group(2)) / 1e4 if m.group(2) else x
        ny = int(m.group(3)) / 1e4 if m.group(3) else y
        if int(m.group(6)) == 1 and mode == 'G01' and abs(ap.get(cur, -1) - apw) < 1e-9 and win[0] <= min(x, nx) and \
                max(x, nx) <= win[2] and win[1] <= min(y, ny) and max(y, ny) <= win[3]:
            r = apw / 2
            c = [min(x, nx) - r, min(y, ny) - r, max(x, nx) + r, max(y, ny) + r]
            b = c if b is None else [min(b[0], c[0]), min(b[1], c[1]), max(b[2], c[2]), max(b[3], c[3])]
        x, y = nx, ny
    return [round(v, 4) for v in b] if b else None


def dry_run(title_txt, check_txt):
    """S7: the scripts' box arithmetic on the predicted readbacks -> (report, failures)"""
    F = lambda pat, txt: [tuple(float(v) for v in g) if isinstance(g, tuple) else float(g) for g in re.findall(pat, txt)]  # noqa: E731
    num = r'(-?[\d.]+)'
    fails, rep7 = [], {}
    tb_ = title_txt[title_txt.index('Procedure TitleRev4;'):]
    # measurements
    applied = rd(os.path.join(JT_FINAL, 'APPLIED.txt'))
    m = re.search(r'title readback \(Altium BoundingRectangle\) of "ZULU A7 2.2" at \(37.70, 3.77\) h1.30 s0.18:\s+'
                  r'x ([\d.]+)\.\.([\d.]+), y ([\d.]+)\.\.([\d.]+)', applied)
    if not m:
        return {}, ['APPLIED.txt has no CheckRev4 title readback']
    rb_old = [float(m.group(1)), float(m.group(3)), float(m.group(2)), float(m.group(4))]
    fabb = os.path.dirname(REV4)
    po = os.path.join('Imported zulu_a7.PrjPcb', 'Project Outputs for zulu_a7_fab_b')
    g2, g3t, g3b = (os.path.join(fabb, 'Rev_1_1', po, 'zulu_a7_fab_b.GTO'), os.path.join(fabb, 'Rev_1_2', po, 'zulu_a7_fab_b.GTO'),
                    os.path.join(fabb, 'Rev_1_2', po, 'zulu_a7_fab_b.GBO'))
    ink_old = gerber_ink_box(g2, (37.0, 3.3, 52.5, 5.4), 0.18)          # 'ZULU A7 2.2' (37.70, 3.77)
    ink_r3t = gerber_ink_box(g3t, (37.0, 3.3, 47.5, 5.4), 0.18)         # 'ZULU A7' (38.00, 3.77)
    ink_r3b = gerber_ink_box(g3b, (49.5, 15.0, 58.5, 17.8), 0.15)       # 'REV 2.6' mirrored (57.30, 15.90)
    infl = [round(ink_old[0] - rb_old[0], 4), round(ink_old[1] - rb_old[1], 4), round(rb_old[2] - ink_old[2], 4), round(rb_old[3] - ink_old[3], 4)]
    rep7['measured'] = {'readback_old_title': rb_old, 'ink_old_title_rev2_gto': ink_old, 'ink_zulu_a7_rev3_gto': ink_r3t,
                        'ink_rev26_rev3_gbo': ink_r3b, 'inflation_LBRT': infl,
                        'gerber_md5': {'rev2_gto': md5(g2), 'rev3_gto': md5(g3t), 'rev3_gbo': md5(g3b)}}
    if any(abs(v - 0.09) > 0.002 for v in infl):
        fails.append('Altium readback is not the ink grown by w/2 = 0.09: %s' % infl)
    # the scripts' numbers
    md = {k: F(r'd%s := M[XY]\(R0\.%s\) - %s;' % (k[0], k[1:], num), tb_) for k in ('LLeft', 'BBottom', 'RRight', 'TTop')}
    env = F(r'If \(Abs\(dL\) > %s\) Or \(Abs\(dR\) > %s\) Or \(dB < -%s\) Or \(dB > %s\) Or \(dT > %s\) Or \(dT < -%s\) Then' % ((num,) * 6), tb_)
    cpl = F(r'\n        If \(dT > %s\) Or \(dB < -%s\) Then\n' % (num, num), tb_)
    relc = F(r'If \(Abs\(MX\(R\.Left\) - \(%s \+ dL\)\) > %s\) Or \(Abs\(MY\(R\.Bottom\) - \(%s \+ dB\)\) > %s\) Or \(Abs\(MY\(R\.Top\) - '
             r'\(%s \+ dT\)\) > %s\) Or\n\s+\(Abs\(MX\(R\.Right\) - \(%s \+ dR\)\) > %s\) Then' % ((num,) * 8), tb_)
    lim4 = r'If \(MX\(R\.Left\) < %s\) Or \(MY\(R\.Bottom\) < %s\) Or \(MX\(R\.Right\) > %s\) Or \(MY\(R\.Top\) > %s\) Then' % ((num,) * 4)
    revl = (r'If \(MX\(R\.Left\) < %s\) Or \(MX\(R\.Left\) > %s\) Or \(MY\(R\.Bottom\) < %s\) Or \(MX\(R\.Right\) < %s\) Or '
            r'\(MX\(R\.Right\) > %s\) Or \(MY\(R\.Top\) > %s\) Then' % ((num,) * 6))
    t_abs, r_lim = F(lim4, tb_), F(revl, tb_)
    new_t = F(r'TT\.MoveToXY\(Brd\.XOrigin \+ MMsToCoord\(%s\), Brd\.YOrigin \+ MMsToCoord\(%s\)\);' % (num, num), tb_)
    rx, ry = F(r'TR\.XLocation := Brd\.XOrigin \+ MMsToCoord\(%s\);' % num, tb_), F(r'TR\.YLocation := Brd\.YOrigin \+ MMsToCoord\(%s\);' % num, tb_)
    ck = check_txt[check_txt.index('Procedure CheckRev4J1;'):] if check_txt else ''
    c_abs, c_rev = F(lim4, ck), F(revl, ck)
    if not (all(len(v) == 1 for v in md.values()) and len(env) == 1 and len(relc) == 1 and len(t_abs) == 1 and len(r_lim) == 1
            and len(new_t) == 1 and len(rx) == 1 and len(ry) == 1 and len(cpl) <= 1):
        return rep7, ['TitleRev4 box arithmetic not found as expected']
    env, relc, t_abs, r_lim, new_t = env[0], relc[0], t_abs[0], r_lim[0], new_t[0]
    # predicted readbacks
    dx = new_t[0] - 38.00
    t_after = [ink_r3t[0] + dx - infl[0], ink_r3t[1] - infl[1], ink_r3t[2] + dx + infl[2], ink_r3t[3] + infl[3]]
    ax, ay = rx[0], ry[0]
    rel = [ink_r3b[0] - 57.30, ink_r3b[1] - 15.90, ink_r3b[2] - 57.30, ink_r3b[3] - 15.90]
    model_left = ax - (57.30 - 50.5583)                                  # the model's left edge (Rev 3 plan offset)
    cases = {}
    for name, g in (('w/2 0.075', 0.075), ('title as-is 0.09', 0.09)):
        for lname, left in (("'6' ink", ax + rel[0]), ('model', model_left)):
            cases['%s, left %s' % (name, lname)] = [left - g, ay + rel[1] - g, ax + rel[2] + g, ay + rel[3] + g]
    dL, dB, dR, dT = rb_old[0] - md['LLeft'][0], rb_old[1] - md['BBottom'][0], rb_old[2] - md['RRight'][0], rb_old[3] - md['TTop'][0]
    chk = []
    # TitleRev4 precondition (refusal if any is True)
    chk.append(('Title pre: envelope', not (abs(dL) > env[0] or abs(dR) > env[1] or dB < -env[2] or dB > env[3] or dT > env[4] or dT < -env[5]),
                min(env[0] - abs(dL), env[1] - abs(dR), dB + env[2], env[3] - dB, env[4] - dT, dT + env[5])))
    if cpl:
        chk.append(('Title pre: REV coupling', not (dT > cpl[0][0] or dB < -cpl[0][1]), min(cpl[0][0] - dT, dB + cpl[0][1])))
    # TitleRev4 after: title relative + absolute
    r = t_after
    chk.append(('Title post: relative L/B/T', abs(r[0] - (relc[0] + dL)) <= relc[1] and abs(r[1] - (relc[2] + dB)) <= relc[3] and
                abs(r[3] - (relc[4] + dT)) <= relc[5], min(relc[1] - abs(r[0] - (relc[0] + dL)), relc[3] - abs(r[1] - (relc[2] + dB)),
                                                         relc[5] - abs(r[3] - (relc[4] + dT)))))
    chk.append(('Title post: relative Right', abs(r[2] - (relc[6] + dR)) <= relc[7], relc[7] - abs(r[2] - (relc[6] + dR))))
    for nm, lim in (('Title post: absolute', t_abs), ('Check: title absolute', c_abs[0] if len(c_abs) == 1 else None)):
        if lim is None:
            continue
        chk.append((nm, not (r[0] < lim[0] or r[1] < lim[1] or r[2] > lim[2] or r[3] > lim[3]),
                    min(r[0] - lim[0], r[1] - lim[1], lim[2] - r[2], lim[3] - r[3])))
    for cname, b in cases.items():
        for nm, lim in (('Title post: REV', r_lim), ('Check: REV', c_rev[0] if len(c_rev) == 1 else None)):
            if lim is None:
                continue
            chk.append(('%s (%s)' % (nm, cname), not (b[0] < lim[0] or b[0] > lim[1] or b[1] < lim[2] or b[2] < lim[3] or b[2] > lim[4] or b[3] > lim[5]),
                        min(b[0] - lim[0], lim[1] - b[0], b[1] - lim[2], b[2] - lim[3], lim[4] - b[2], lim[5] - b[3])))
    rep7['predicted'] = {'offsets_dL_dB_dR_dT': [round(v, 4) for v in (dL, dB, dR, dT)], 'title_after': [round(v, 4) for v in t_after],
                         'rev': {k: [round(v, 4) for v in b] for k, b in cases.items()}}
    rep7['checks'] = [(n, ok, round(mg, 4)) for n, ok, mg in chk]
    fails += ['%s fails on the predicted readback (margin %.4f)' % (n, mg) for n, ok, mg in chk if not ok]
    return rep7, fails


JP = load('jtag_prove_scripts', os.path.join(JT_FINAL, 'prove_scripts.py'))   # strip / members_and_idents / declared / native
KEYWORDS = JP.KEYWORDS


def main():
    args = [a for a in sys.argv[1:]]
    if args[:1] == ['--dry-run']:
        r7, f7 = dry_run(rd(args[1]), rd(args[2]) if len(args) > 2 else '')
        print(json.dumps(r7, indent=1))
        print('S7 dry run of %s: %s' % (args[1], 'PASS' if not f7 else 'FAIL'))
        for f in f7:
            print('   ', f)
        return 1 if f7 else 0
    pcb_arg = None
    if '--pcb' in args:
        i = args.index('--pcb')
        pcb_arg = args[i + 1]
        del args[i:i + 2]
    scratch = args[0]
    out_p = args[1] if len(args) > 1 else None
    probs, rep = [], {}
    ed = load('emit_delta', os.path.join(TOOLS, 'emit_delta.py'))
    INV = {v: k for k, v in ed.LAYER.items()}
    P = jl(os.path.join(HERE, 'final_plan.json'))
    B = jl(os.path.join(HERE, 'base_moved.json'))
    R = jl(os.path.join(GATE, 'result_model.json'))
    PL = jl(os.path.join(HERE, 'placement.json'))
    rep['md5'] = {n: md5(os.path.join(HERE, n)) for n in ('final_plan.json', 'base_moved.json', 'placement.json', 'spots.json')}
    rep['md5']['result_model'] = md5(os.path.join(GATE, 'result_model.json'))
    rep['md5']['post_jtag_model'] = md5(POST_JTAG)
    rep['md5']['jtag_final_plan'] = md5(JTAG_PLAN)
    if rep['md5']['post_jtag_model'] != POST_JTAG_MD5 or rep['md5']['jtag_final_plan'] != JTAG_PLAN_MD5:
        probs.append('post-JTAG model / JTAG plan changed %s' % rep['md5'])
    pk = {'rt': Counter(ed.tkey(t) for t in P['remove']), 'rv': Counter(ed.vkey(v) for v in P['remove_vias']),
          'at': Counter(ed.tkey(t) for t in P['tracks']), 'av': Counter(ed.vkey(v) for v in P['vias'])}
    # ---------------- S4 copper script tables
    cp = rd(os.path.join(TOOLS, 'FabBCopper_Rev4J1.pas'))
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
        probs.append('FabBCopper_Rev4J1 tables != final_plan.json %s' % rep['copper_tables'])
    mm = re.findall(r"MoverMiss\('(\w+)', (True|False), ([\d.]+), ([\d.]+), ([\d.]+)\);", cp)
    want_mm = [(r, 'True' if PL['new'][r]['layer'] == 'BOTTOM' else 'False', '%.1f' % PL['new'][r]['rot'], '%.4f' % PL['new'][r]['x'],
                '%.4f' % PL['new'][r]['y']) for r in PL['moved']]
    rep['copper_movers'] = mm == want_mm
    if mm != want_mm:
        probs.append('FabBCopper_Rev4J1 mover preconditions %r' % mm)
    # ---------------- S4 check script tables + via sites
    ck = rd(os.path.join(TOOLS, 'FabB4_J1Check.pas'))
    ctab = {k: Counter(re.findall(r"^    %s\.Add\('([^']*)'\);$" % k.upper(), ck, re.M)) for k in ('at', 'av', 'rt', 'rv')}
    rep['check_tables'] = {k: [sum(v.values()), v == pk[k]] for k, v in ctab.items()}
    if not all(v[1] for v in rep['check_tables'].values()):
        probs.append('FabB4_J1Check tables != final_plan.json %s' % rep['check_tables'])
    vc = re.findall(r"n := ViaCount\('', ([\d.]+), ([\d.]+), eTopLayer, eTopLayer, 0, 0, True\);\n    If n <> (\d+) Then", ck)
    sites_p = {(round(v['x'], 4), round(v['y'], 4)) for v in P['vias'] + P['remove_vias']}
    got = {(float(x), float(y)): int(c) for x, y, c in vc}
    want = {s: sum(1 for w in R['vias'] if abs(w['x'] - s[0]) <= 0.001 and abs(w['y'] - s[1]) <= 0.001) for s in sites_p}
    rep['check_sites'] = {'n': len(vc), 'equal': got == want, 'counts': sorted(Counter(want.values()).items())}
    if got != want or len(vc) != len(sites_p):
        probs.append('FabB4_J1Check ViaCount sites != result model')
    # ---------------- S4 native copper on a scratch copy
    os.makedirs(scratch, exist_ok=True)
    if pcb_arg:
        copy = os.path.abspath(pcb_arg)
        assert os.path.normcase(copy) != os.path.normcase(os.path.join(REV4, 'Imported zulu_a7.PrjPcb', 'zulu_a7_fab_b.PcbDoc')), \
            'give a scratch COPY, never the live PcbDoc'
        rep['pcb_copy'] = {'path': copy, 'md5': md5(copy), 'mode': 'saved post-JTAG copy'}
    else:
        copy = os.path.join(scratch, 'pre_jtag.PcbDoc.copy')
        shutil.copyfile(BACKUP, copy)
        rep['pcb_copy'] = {'path': copy, 'md5': md5(copy), 'backup_md5_after': md5(BACKUP), 'mode': 'pre-JTAG backup + JTAG plan'}
        if rep['pcb_copy']['md5'] != BACKUP_MD5 or rep['pcb_copy']['backup_md5_after'] != BACKUP_MD5:
            probs.append('backup / copy md5 %s' % rep['pcb_copy'])
    nt, nv, origin = JP.native(copy)
    ntk, nvk = Counter(ed.tkey(t) for t in nt), Counter(ed.vkey(v) for v in nv)
    if not pcb_arg:
        JPLAN = jl(JTAG_PLAN)
        jrt, jrv = Counter(ed.tkey(t) for t in JPLAN['remove']), Counter(ed.vkey(v) for v in JPLAN['remove_vias'])
        jmiss = [k for k in jrt if ntk[k] != 1] + [k for k in jrv if nvk[k] != 1]
        if jmiss:
            probs.append('JTAG removal keys not exactly once natively: %s' % jmiss[:5])
        ntk = ntk - jrt + Counter(ed.tkey(t) for t in JPLAN['tracks'])
        nvk = nvk - jrv + Counter(ed.vkey(v) for v in JPLAN['vias'])
    M = jl(POST_JTAG)
    mtk = Counter(ed.tkey(t) for t in M['tracks'])
    mvk = Counter(ed.vkey(v) for v in M['vias'])
    btk, bvk = Counter(ed.tkey(t) for t in B['tracks']), Counter(ed.vkey(v) for v in B['vias'])
    miss = {'native_rt': [k for k in pk['rt'] if ntk[k] != 1], 'native_rv': [k for k in pk['rv'] if nvk[k] != 1],
            'base_rt': [k for k in pk['rt'] if btk[k] != 1], 'base_rv': [k for k in pk['rv'] if bvk[k] != 1],
            'native_added_present': [k for k in pk['at'] if ntk[k]] + [k for k in pk['av'] if nvk[k]],
            'base_added_present': [k for k in pk['at'] if btk[k]] + [k for k in pk['av'] if bvk[k]]}
    rep['native'] = {'origin_mm': origin, 'tracks_post_jtag': sum(ntk.values()), 'vias_post_jtag': sum(nvk.values()),
                     'post_jtag_model': [sum(mtk.values()), sum(mvk.values())],
                     'native_equals_post_jtag_model': [ntk == mtk, nvk == mvk],
                     'base_moved_equals_post_jtag_model': [btk == mtk, bvk == mvk],
                     'removal_keys': [sum(pk['rt'].values()), sum(pk['rv'].values())],
                     'misses': {k: len(v) for k, v in miss.items()}}
    if any(miss.values()):
        probs.append('native / base_moved key misses %s' % {k: v[:5] for k, v in miss.items() if v})
    if not all(rep['native']['native_equals_post_jtag_model']):
        d = {'tracks_native_only': list((ntk - mtk).elements())[:5], 'tracks_model_only': list((mtk - ntk).elements())[:5],
             'vias_native_only': list((nvk - mvk).elements())[:5], 'vias_model_only': list((mvk - nvk).elements())[:5]}
        probs.append('native post-JTAG copper != post-JTAG model %s' % d)
    if not all(rep['native']['base_moved_equals_post_jtag_model']):
        probs.append('base_moved copper != post-JTAG model')
    # ---------------- S4 native outline / planes / parts / silk
    sys.path.insert(0, os.path.join(J1, 'harness'))
    import j1lib as L
    nat = L.native_outline(copy)
    mech_ok = sorted(tuple(t['geom']) for t in nat['mech1_tracks']) == sorted(
        [(0.0, 0.0, 0.0, 25.4, 0.1), (0.0, 25.4, 69.85, 25.4, 0.1), (69.85, 0.0, 69.85, 25.4, 0.1), (0.0, 0.0, 69.85, 0.0, 0.1)]) and \
        all(t['free'] for t in nat['mech1_tracks'])
    b6 = nat['board6']
    pol = nat['polygons']
    pol_ok = sorted(pol) == ['L2_GND_PLANE', 'L5_VCC3V3_PLANE'] and pol['L2_GND_PLANE']['layer'] == 'MID3' and \
        pol['L5_VCC3V3_PLANE']['layer'] == 'MID4' and all(
            sum(1 for v in p['vertices'] if abs(v[0] - 69.6) < 1e-3) == 2 and
            all(abs(v[0] - 69.6) < 1e-3 or abs(v[0] - 0.25) < 1e-3 for v in p['vertices']) and len(p['vertices']) in (4, 5)
            for p in pol.values())
    out_ok = sorted({round(x, 3) for x, _ in b6}) == [0.0, 69.85] and sorted({round(y, 3) for _, y in b6}) == [0.0, 25.4] and \
        len(b6) in (4, 5)
    rep['native_outline'] = {'mech1_four_old_edges': mech_ok, 'board6': b6, 'board6_ok': out_ok, 'planes_ok': pol_ok,
                             'planes': {k: v['vertices'] for k, v in pol.items()}, 'regions': nat['board_regions']}
    if not (mech_ok and out_ok and pol_ok):
        probs.append('native outline / Mechanical 1 / planes differ from FabB4_Outline preconditions %s' % rep['native_outline'])
    place, mode = L.placements_post(copy)
    pbad = []
    for r in PL['moved']:
        c, q = PL['current'][r], place[r]
        if abs(c['x'] - q['x']) > 0.002 or abs(c['y'] - q['y']) > 0.002 or abs((c['rot'] - q['rot'] + 180) % 360 - 180) > 0.01 or \
                c['layer'] != q['layer'] or q['nameon'] or q['commenton']:
            pbad.append((r, q))
    rep['native_parts'] = {'mode': mode, 'movers_at_current_hidden': not pbad, 'patterns': {r: place[r]['pattern'] for r in PL['moved']}}
    if pbad or rep['native_parts']['patterns'] != {'J1': '2X06', 'R26': 'R0201', 'R29': 'R0201', 'R32': 'R0201', 'R90': 'R0201', 'R93': 'R0201'}:
        probs.append('Components6 movers %s' % pbad)
    G = jl(os.path.join(GATE, 'geom_cur.json'))
    free_top = [t for t in G['texts'] if t['kind'] == 'free' and t['layer'] == 33]
    free_bot = [t for t in G['texts'] if t['kind'] == 'free' and t['layer'] == 34]
    title = [t for t in free_top if t['text'] == 'ZULU A7 2.2']
    silk_ok = len(title) == 1 and abs(title[0]['x'] - 37.70) < 1e-3 and abs(title[0]['y'] - 3.77) < 1e-3 and \
        abs(title[0]['h'] - 1.30) < 1e-3 and abs(title[0]['stroke'] - 0.18) < 1e-3 and \
        not [t for t in free_top + free_bot if t['text'] in ('ZULU A7', 'REV 2.7')]
    arcs = [a for a in G['arcs'] if a.get('ref') == 'J1' and a['layer'] == 33]
    dot_ok = len(arcs) == 1 and abs(arcs[0]['cx'] - 63.40) < 1e-3 and abs(arcs[0]['cy'] - 19.05) < 1e-3 and \
        abs(arcs[0]['r'] - 0.10) < 1e-3 and abs(arcs[0]['w'] - 0.20) < 1e-3
    rep['native_silk'] = {'geom_cur_md5': md5(os.path.join(GATE, 'geom_cur.json')), 'title_ok': silk_ok, 'j1_dot_ok': dot_ok,
                          'title': title}
    if not (silk_ok and dot_ok):
        probs.append('native title / dot differ from FabB4_Title / FabB4_J1Place preconditions %s' % rep['native_silk'])
    # ---------------- S5 API corpus
    corpus = sorted([os.path.join(TOOLS, n) for n in os.listdir(TOOLS) if n.startswith('FabB') and n.endswith('.pas')
                     and n not in JTAG5 + NEW6] +
                    [os.path.join(R3T, n) for n in os.listdir(R3T) if (n.startswith('FabB3_') and n.endswith('.pas')) or n == 'FabBCopper_LD6.pas'] +
                    [os.path.join(NPM, r, 'tools', n) for r in ('Rev_1', 'Rev_2', 'Rev_4')
                     for n in os.listdir(os.path.join(NPM, r, 'tools')) if n.endswith('.pas')])
    cm, ci = set(), set()
    for p in corpus:
        m, i_ = JP.members_and_idents(JP.strip(rd(p, 'latin-1')))
        cm |= m
        ci |= i_
    rep['corpus'] = {'files': len(corpus), 'members': len(cm), 'identifiers': len(ci)}
    rep['scripts'] = {}
    for nm in SCRIPTS:
        t = rd(os.path.join(TOOLS, nm + '.pas'))
        code = JP.strip(t)
        m, i_ = JP.members_and_idents(code)
        dec = JP.declared(code)
        ext = i_ - dec - KEYWORDS
        um, ui = sorted(m - cm), sorted(ext - ci)
        r = {'md5': md5(os.path.join(TOOLS, nm + '.pas')), 'prjscr_md5': md5(os.path.join(TOOLS, nm + '.PrjScr')),
             'prjscr_ok': rd(os.path.join(TOOLS, nm + '.PrjScr')) == '[Design]\nVersion=1.0\n\n[Document1]\nDocumentPath=%s.pas\n' % nm,
             'members': len(m), 'external_identifiers': len(ext), 'declared': len(dec), 'unproven_members': um,
             'unproven_identifiers': ui, 'Local_or_Near_identifier': bool({'local', 'near'} & i_), 'CR': '\r' in t,
             'non_ascii': any(ord(c) > 127 for c in t)}
        if nm == 'FabBCopper_Rev4J1':
            g = ("GT := UpperCase('%s');" % TARGET in t and 'If Not TargetOK(Doc.DM_FullPath) Then' in t and
                 'Copy(GU, Length(GU) - Length(GT) + 1, Length(GT)) = GT' in t)
            body = t[t.index('Procedure CopperRev4J1;'):]
            order = body.index('TargetOK(') < body.index('MoverMiss(') < body.index("'Refusing: found ") < body.index('RemovePCBObject')
            r['guard_ends_with'], r['refusals_before_writes'] = g, order
        else:
            g = ("Result := S + 'Zulu_A7_Fab_B' + S + 'Rev_1_3' + S + 'Imported zulu_a7.PrjPcb' + S + 'zulu_a7_fab_b.PcbDoc';" in t and
                 'If Not EndsWithTarget(Doc.DM_FullPath) Then' in t and 'If Not EndsWithTarget(Result.FileName) Then' in t and
                 'Copy(U, Length(U) - Length(T) + 1, Length(T)) = T' in t)
            r['guard_ends_with'] = g
            proc = re.findall(r'^Procedure (\w+);$', t, re.M)[-1]
            body = t[t.index('Procedure %s;' % proc):]
            firsts = [body.index(w) for w in ('BeginModify', 'RemovePCBObject', 'Fail(', 'CopperOk;', 'InvalidateAll(') if w in body]
            r['guard_first'] = body.index('GuardBoard(') < min(firsts)
            if nm in ('FabB4_J1Place', 'FabB4_Outline', 'FabB4_Title'):
                writes = [body.index(w) for w in ('PCBServer.PreProcess', 'PlaceRN(', 'RemovePCBObject', 'CurrentLayer :=', 'RunProcess(',
                                                  'PCBObjectFactory', 'PolygonRepour :=', '.Rebuild', 'BeginModify', 'MoveToXY',
                                                  'AddPCBObject') if w in body]
                fw = min(writes)
                r['refusals_before_writes'] = body.index("'Refusing (%s): " % proc) < fw and "Fail('before" not in body[fw:] \
                    and 'PrePad(' not in body[fw:]
                r['do_not_save_on_post_fail'] = body.count("If NBad > 0 Then\n        ShowMessage('DO NOT SAVE (%s): " % proc) == 1 and \
                    body.index("'DO NOT SAVE (%s): " % proc) > fw
            if nm == 'FabB4_J1Check':
                r['read_only'] = not re.search(r'BeginModify|EndModify|PreProcess|PostProcess|RemovePCBObject|AddPCBObject|RunProcess|'
                                               r'SaveToFile|GraphicallyInvalidate|MoveToXY|PCBObjectFactory|PolygonRepour|\.Rebuild|'
                                               r'\.Text\s*:=|\.vx\s*:=|\.X\s*:=|\.Y\s*:=|\.Rotation\s*:=', code)
            if nm == 'FabB4_J1Conn':
                src = rd(os.path.join(TOOLS, 'FabB4_Conn.pas'))
                r['conn_is_fabb4_conn'] = t.split('}', 1)[1].replace('RebuildConnRev4J1', 'RebuildConnRev4').replace(
                    'j1\\final\\connections_after_j1.txt', 'jtag\\final\\connections_after_rev4.txt') == '\n' + src.split('}', 1)[1]
        rep['scripts'][nm] = r
        bad = [k for k in ('guard_ends_with', 'guard_first', 'refusals_before_writes', 'do_not_save_on_post_fail', 'read_only',
                           'conn_is_fabb4_conn', 'prjscr_ok') if k in r and not r[k]]
        if um or ui or r['Local_or_Near_identifier'] or r['CR'] or r['non_ascii'] or bad:
            probs.append('%s: unproven members %s, identifiers %s, Local/Near %s, CR %s, non-ASCII %s, failed %s' % (
                nm, um, ui, r['Local_or_Near_identifier'], r['CR'], r['non_ascii'], bad))
    # ---------------- S6 title / REV readback band
    s6 = {}
    tt = rd(os.path.join(TOOLS, 'FabB4_Title.pas'))
    tb_ = tt[tt.index('Procedure TitleRev4;'):]
    m_env = re.findall(r'Or \(dB < -([\d.]+)\) Or \(dB > ([\d.]+)\) Or \(dT > ([\d.]+)\) Or \(dT < -([\d.]+)\) Then', tb_)
    m_cpl = re.findall(r'\n        If \(dT > ([\d.]+)\) Or \(dB < -([\d.]+)\) Then\n', tb_)
    m_rev = re.findall(r'If \(MX\(R\.Left\) < [\d.]+\) Or \(MX\(R\.Left\) > [\d.]+\) Or \(MY\(R\.Bottom\) < ([\d.]+)\) Or '
                       r'\(MX\(R\.Right\) < [\d.]+\) Or \(MX\(R\.Right\) > [\d.]+\) Or \(MY\(R\.Top\) > ([\d.]+)\) Then', tb_)
    m_x = re.findall(r'TR\.XLocation := Brd\.XOrigin \+ MMsToCoord\(([\d.]+)\);', tb_)
    m_y = re.findall(r'TR\.YLocation := Brd\.YOrigin \+ MMsToCoord\(([\d.]+)\);', tb_)
    m_hw = re.findall(r'TR\.Size := MMsToCoord\(([\d.]+)\);\n    TR\.Width := MMsToCoord\(([\d.]+)\);', tb_)
    if not (len(m_env) == len(m_cpl) == len(m_rev) == len(m_x) == len(m_y) == len(m_hw) == 1):
        probs.append('S6: TitleRev4 envelope / coupling / REV post-check / anchor not found exactly once %s' % (
            [len(v) for v in (m_env, m_cpl, m_rev, m_x, m_y, m_hw)]))
    else:
        refuse_at = tb_.index("ShowMessage('Refusing (TitleRev4): ")
        cpl_at = tb_.index('\n        If (dT > %s) Or (dB < -%s) Then\n' % m_cpl[0])
        env_dB_min, env_dT_max = -float(m_env[0][0]), float(m_env[0][2])
        cpl_dT_max, cpl_dB_min = float(m_cpl[0][0]), -float(m_cpl[0][1])
        acc_dT, acc_dB = min(env_dT_max, cpl_dT_max), max(env_dB_min, cpl_dB_min)
        lim_bot, lim_top = float(m_rev[0][0]), float(m_rev[0][1])
        ax, ay, h, w = float(m_x[0]), float(m_y[0]), float(m_hw[0][0]), float(m_hw[0][1])
        spots = jl(os.path.join(HERE, 'spots.json'))['rev']
        srec = None
        for ln in open(os.path.join(GATE, 'silk.txt')):
            if ln.startswith('rev: '):
                srec = json.loads(ln[5:])
        mb, mt = ay - w / 2, ay + h + w / 2
        G = jl(os.path.join(GATE, 'geom_res.json'))
        op = {(p['ref'], p['pad']): p['mask'] for p in G['pads'] if (p['ref'], p['pad']) in (('R134', '2'), ('C123', '2'))
              and p['side'] == 'Bottom'}
        n_open, s_open = op[('R134', '2')][1], op[('C123', '2')][3]
        # Rev 3 calibration: REV 2.6 on the released Bottom Overlay Gerber
        gbo = os.path.join(os.path.dirname(REV4), 'Rev_1_2', 'Imported zulu_a7.PrjPcb', 'Project Outputs for zulu_a7_fab_b', 'zulu_a7_fab_b.GBO')
        cal = gerber_ink_y(gbo, (49.5, 15.0, 58.5, 17.8))
        s6 = {'title_env_dT_max': env_dT_max, 'title_env_dB_min': env_dB_min, 'coupling_dT_max': cpl_dT_max,
              'coupling_dB_min': cpl_dB_min, 'coupling_before_refusal': cpl_at < refuse_at, 'accepted_dT_max': acc_dT,
              'accepted_dB_min': acc_dB, 'rev_anchor': [ax, ay], 'rev_h_w': [h, w], 'rev_model_y': [round(mb, 4), round(mt, 4)],
              'rev_postcheck_bottom_min': lim_bot, 'rev_postcheck_top_max': lim_top,
              'worst_accepted_rev_y': [round(mb + acc_dB, 4), round(mt + acc_dT, 4)],
              'band_top': round(lim_top - (mt + acc_dT), 4), 'band_bottom': round((mb + acc_dB) - lim_bot, 4),
              'R134_2_opening_bottom': round(n_open, 4), 'C123_2_opening_top': round(s_open, 4),
              'model_gap_north': round(n_open - mt, 4), 'model_gap_south': round(mb - s_open, 4),
              'postcheck_top_to_rule': round(n_open - 0.254 - lim_top, 4), 'postcheck_bottom_to_rule': round(lim_bot - (s_open + 0.254), 4),
              'rev3_gerber_calibration': {'file_md5': md5(gbo), 'ink_y': cal, 'model_y': [15.825, 16.975]}}
        bad6 = []
        if not s6['coupling_before_refusal']:
            bad6.append('coupling refusal after the refusal block')
        if (spots['x'], spots['y'], spots['h'], spots['stroke']) != (ax, ay, h, w) or srec is None or (srec['x'], srec['y']) != (ax, ay):
            bad6.append('REV anchor script %s / spots %s / silk.txt %s differ' % ((ax, ay, h, w), spots, srec))
        elif abs(srec['box'][1] - mb) > 1e-4 or abs(srec['box'][3] - mt) > 1e-4:
            bad6.append('gate REV box y %s != anchor - w/2 .. anchor + h + w/2 %s' % (srec['box'], (mb, mt)))
        if s6['band_top'] < -1e-9 or s6['band_bottom'] < -1e-9:
            bad6.append('accept-then-DO-NOT-SAVE band: a title readback the script accepts puts REV at %s, post-check %s..%s' % (
                s6['worst_accepted_rev_y'], lim_bot, lim_top))
        if s6['postcheck_top_to_rule'] < -1e-9 or s6['postcheck_bottom_to_rule'] < -1e-9:
            bad6.append('REV post-check limits allow a box within 0.254 of a mask opening %s' % s6)
        if cal is None or abs(cal[0] - 15.825) > 0.002 or abs(cal[1] - 16.975) > 0.002:
            bad6.append('Rev 3 REV 2.6 Gerber ink y %s != model 15.825..16.975' % (cal,))
        if bad6:
            probs.append('S6: ' + '; '.join(bad6))
    rep['title_band'] = s6
    # ---------------- S7 readback dry run
    r7, f7 = dry_run(rd(os.path.join(TOOLS, 'FabB4_Title.pas')), rd(os.path.join(TOOLS, 'FabB4_J1Check.pas')))
    rep['readback_dry_run'] = r7
    if f7:
        probs.append('S7: ' + '; '.join(f7))
    rep['problems'] = probs
    if out_p:
        with open(out_p, 'w', newline='\n') as f:
            json.dump(rep, f, indent=1, default=str)
    print('S4 copper tables: %s; mover preconditions == placement.json: %s' % (rep['copper_tables'], rep['copper_movers']))
    print('S4 check tables: %s; via sites %s' % (rep['check_tables'], rep['check_sites']))
    print('S4 native copper (%s): %s' % (rep['pcb_copy'], rep['native']))
    print('S4 native outline: mech1 %s, board6 %s %s, planes %s' % (mech_ok, b6, out_ok, pol_ok))
    print('S4 native parts: %s' % rep['native_parts'])
    print('S4 native silk: title %s, J1 dot %s' % (silk_ok, dot_ok))
    print('S5 corpus: %s' % rep['corpus'])
    print('S6 title / REV band: %s' % rep['title_band'])
    print('S7 readback dry run: %s' % rep['readback_dry_run'].get('checks'))
    for nm, r in rep['scripts'].items():
        print('   %-18s %s' % (nm, {k: v for k, v in r.items()}))
    print('prove_scripts: %s' % ('PASS' if not probs else 'FAIL'))
    for p in probs:
        print('   ', p)
    return 1 if probs else 0


if __name__ == '__main__':
    sys.exit(main())

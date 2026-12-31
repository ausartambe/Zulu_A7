"""prove_ne.py -- prove the five north-east scripts without Altium.

    python -B tools/route/rev5/apply_ne/prove_ne.py --model <result_model.json of "gate_ne.py final2 ...">

Parses every script completely, runs the sequence on a mock board filled from backups/*.pre-ne, compares each stage with compare_ne.check
and the end with the gate's result model, and runs cases that must be refused.
"""
import argparse
import collections
import copy
import json
import os
import re
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import emit_ne as E  # noqa: E402  (adds ../apply to the path)
import compare_ne as N  # noqa: E402
import compare_rev5 as C  # noqa: E402
import sim_altium as A  # noqa: E402

TOOLS, BAD, RES, Ctr = E.TOOLS, [], [], collections.Counter
FOCUS = 'C:' + E.R.BS + 'x' + E.R.TARGET


def say(ok, name, text=''):
    RES.append([bool(ok), name, text])
    if not ok:
        BAD.append(name)
    print('%-5s %s%s' % ('ok' if ok else 'FAIL', name, ': ' + text.replace('\r\n', ' / ')[:420] if text else ''))


def saved(R, B):
    """the mock board in the shape compare_rev5.load() gives"""
    O = copy.deepcopy(R)
    rf = C.refs(R)
    for i, r in enumerate(rf):
        m, c = B.comps[r], O['comps'][i]
        c.update(X='%.4fmil' % (m.x / 1e4), Y='%.4fmil' % (m.y / 1e4), ROTATION=str(m.rotation), LAYER={1: 'TOP', 32: 'BOTTOM'}[m.layer])
        for kind, key, attr in (('pad', 'pads', ('x', 'y')), ('arc', 'arcs', ('xcenter', 'ycenter')), ('body', 'bodies', None)):
            src = [p for p in m.prims if p.kind == kind]
            dst = [q for q in O[key] if q['comp'] == i]
            assert len(src) == len(dst)
            for p, q in zip(src, dst):
                if kind == 'body':
                    q['box'] = p.box
                else:
                    q['x'], q['y'] = getattr(p, attr[0]), getattr(p, attr[1])
                if kind == 'pad':
                    q['net'] = p.net.name if p.net else ''
    t, v = A.export(B)
    O['tracks'] = [x for x in R['tracks'] if not (x['layer'] in C.CODE and x['comp'] is None)] + [dict(x, comp=None, poly=False, keepout=False) for x in t]
    O['vias'] = [dict(x, mark=0) for x in v]
    return O


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', required=True)
    a = ap.parse_args()
    X, D = E.expected()
    X = json.loads(json.dumps(X))
    say(X == json.load(open(os.path.join(HERE, 'expected_ne.json'))), 'expected_ne.json is current')
    B = C.load(E.BASE)
    S = {n: open(os.path.join(TOOLS, n + '.pas'), newline='').read() for n, _ in E.SCRIPTS}
    builtin = set(A.World(A.Board(FOCUS)).builtins())
    for n, proc in E.SCRIPTS:
        s = S[n]
        q = A.Parser(s, builtin)
        q.unit()
        prj = open(os.path.join(TOOLS, n + '.PrjScr'), newline='').read()
        say(s.isascii() and '\r' not in s and proc.lower() in q.f and prj == '[Design]\nVersion=1.0\n\n[Document1]\nDocumentPath=%s.pas\n' % n and "'Rev_1_4'" in s and "'Rev_1_3'" not in s,
            n + ' form', 'parses, every name declared or a known API name, procedure %s' % proc)
    ids = lambda s: {w.lower() for w in re.findall(r'[A-Za-z_]\w*', re.sub(r"'(?:[^'\n]|'')*'|\{[^}]*\}", ' ', s))}  # noqa: E731
    ran = set().union(*(ids(open(os.path.join(TOOLS, f + '.pas'), encoding='latin-1').read()) for f in ('FabB5_Remove', 'FabB5_Place', 'FabBCopper_Rev5D', 'FabB5_Conn', 'FabB5_Check')))
    new = {n: sorted(ids(s) - ran) for n, s in S.items()}
    say(all({w for w in v if not re.fullmatch(r'addpart[0-9]+', w)} <= {'removerev5ne', 'placerev5ne', 'copperrev5ne', 'rebuildconnrev5ne', 'checkrev5ne'} for v in new.values()), 'names',
        'no identifier that the five scripts run in Altium on 2026-12-16 did not use: %s' % new)

    M = json.load(open(a.model))
    K = {k: Ctr(v) for k, v in X['keys'].items()}
    say(K['at'] == Ctr(map(C.mtkey, D['tracks'])) and K['av'] == Ctr(map(C.mvkey, D['vias'])), 'added keys = delta')
    inv = {'eTopLayer': 'T', 'eMidLayer3': '2', 'eMidLayer1': '3', 'eMidLayer2': '4', 'eMidLayer4': '5', 'eBottomLayer': 'B'}
    gt, gv, net = Ctr(), Ctr(), None
    for ln in S['FabBCopper_Rev5NE'].split('\n'):
        m = re.match(r"    N := NetByName\('(.*)'\);", ln)
        net = m.group(1) if m else net
        m = re.match(r'        T\(N, (\w+), (.*)\);', ln)
        if m:
            w, x1, y1, x2, y2 = (C.umm(float(v)) for v in m.group(2).split(', '))
            (x1, y1), (x2, y2) = sorted([(x1, y1), (x2, y2)])
            gt['|'.join(map(str, (net, inv[m.group(1)], w, x1, y1, x2, y2)))] += 1
        m = re.match(r'        V\(N, (.*), (\w+), (\w+)\);', ln)
        if m:
            x, y, sz, h = (C.umm(float(v)) for v in m.group(1).split(', '))
            gv['|'.join(map(str, (net, x, y, h, sz, inv[m.group(2)], inv[m.group(3)])))] += 1
    say(gt == K['at'] and gv == K['av'], 'T() / V() calls = delta', '%d + %d' % (sum(gt.values()), sum(gv.values())))
    for n, ls in (('FabB5N_Remove', 'RT RV'), ('FabBCopper_Rev5NE', 'AT AV RT RV'), ('FabB5N_Check', 'AT AV RT RV')):
        got = {k: Ctr(re.findall(r"^    %s\.Add\('([^']*)'\);$" % k, S[n], re.M)) for k in ls.split()}
        say(all(got[k] == K[k.lower()] for k in got), n + ' tables', str({k: sum(v.values()) for k, v in got.items()}))

    W = A.World(A.make_board(B, FOCUS))

    def step(w, n, proc):
        try:
            t = w.run(S[n], proc)
            return t[0] if len(t) == 1 else repr(t)
        except (A.Halt, AssertionError, AttributeError, TypeError) as e:
            return 'HALT %s: %s' % (type(e).__name__, e)

    def stage(st, good=True, R=None):
        b, i = N.check(R or saved(B, W.board), B, X, st)
        say(bool(b) != good, 'compare_ne --stage ' + st + ('' if good else ' finds the planted fault'), i if good else str(b[:1]))
    stage('base')
    RM, PL, CU, CO, CK = E.SCRIPTS
    log = {}
    for sc, start, st in ((RM, 'RemoveRev5NE OK', 'removed'), (PL, 'PlaceRev5NE OK', 'placed'), (CU, 'CopperRev5NE OK', 'final'),
                          (CO, 'RebuildConn: removed 0 connection objects; 0 remain', 'final'), (CK, 'CheckRev5NE PASS', 'final')):
        t = log[sc[1]] = step(W, *sc)
        say(t.startswith(start), 'sim ' + sc[1], t)
        stage(st)
    Z = saved(B, W.board)
    Z['vias'].pop()
    stage('final', False, Z)
    Z = saved(B, W.board)
    next(p for p in Z['pads'] if p['name'] == '3' and C.refs(B)[p['comp']] == 'X5')['net'] = ''
    stage('final', False, Z)

    # the end state against the gate's result model (other code, other source: Rev 4 + plan)
    t, v = A.export(W.board)
    say(Ctr(map(C.mtkey, M['tracks'])) == Ctr(map(C.tkey, t)) and Ctr(map(C.mvkey, M['vias'])) == Ctr(map(C.vkey, v)), "simulated copper = gate's result model", '%d tracks, %d vias' % (len(t), len(v)))
    sp = [(r, p.name, p.net.name if p.net else '', p.x * C.U, p.y * C.U) for r, c in W.board.comps.items() for p in c.prims if p.kind == 'pad']
    miss = [(q['ref'], q['pad'], q['net']) for q in M['pads'] if not any(z[:3] == (q['ref'], q['pad'], q['net']) and abs(z[3] - q['x']) < 0.0012 and abs(z[4] - q['y']) < 0.0012 for z in sp)]
    say(len(sp) == len(M['pads']) == 914 and not miss, "simulated pads = gate's result model", '%d pads %s' % (len(sp), miss[:3] or ''))

    def neg(name, pre, sc, start, inside):
        w = A.World(A.make_board(B, FOCUS))
        for p in pre:
            p(w) if callable(p) else step(w, *p)
        s0 = A.snapshot(w.board)
        t = step(w, *sc)
        say(t.startswith(start) and inside in t and A.snapshot(w.board) == s0, 'refuses: ' + name, t)
    neg('wrong board', [lambda w: setattr(w, 'focus', FOCUS.replace('Rev_1_4', 'Rev_1_3'))], RM, 'Refusing (RemoveRev5NE)', 'Rev_1_3')
    neg('Remove twice', [RM], RM, 'Refusing (RemoveRev5NE)', 'found 0 of 153')
    neg('Place before Remove', [], PL, 'Refusing (PlaceRev5NE)', '5616 routed tracks')
    neg('Place twice', [RM, PL], PL, 'Refusing (PlaceRev5NE)', 'X5 origin is')
    neg('Copper before Place', [RM], CU, 'Refusing (CopperRev5NE)', 'PlaceRev5NE first')
    neg('Copper twice', [RM, PL, CU], CU, 'Refusing (CopperRev5NE)', 'already on the board')
    neg('Check on the plan D board', [], CK, 'CheckRev5NE FAIL', 'X5 origin is')
    neg('Check with a via lost', [RM, PL, CU, lambda w: w.board.objs.remove(next(o for o in w.board.objs if o.kind == 'via' and o.net.name == 'PMOD-4'))], CK, 'CheckRev5NE FAIL', '2006')
    json.dump(dict(result='FAIL' if BAD else 'PASS', checks=RES, dialogs=log, scripts={n + x: E.R.md5(os.path.join(TOOLS, n + x)) for n, _ in E.SCRIPTS for x in ('.pas', '.PrjScr')}),
              open(os.path.join(HERE, 'prove_ne.json'), 'w', newline='\n'), indent=1)
    print('PROVE %s: %d checks, %d failed' % ('FAIL' if BAD else 'PASS', len(RES), len(BAD)))
    return 1 if BAD else 0


if __name__ == '__main__':
    sys.exit(main())

"""emit_all.py -- write the four Altium scripts of Fab B Rev 6 from a plan folder.

    python -B altium/emit_all.py PLANDIR [--out DIR] [--run-order FILE]

Reads PLANDIR/design.json, plan.json, keepouts.json and the Rev 5 board (read only).  Writes into DIR (default Rev_6/tools)
    FabB6_Place.pas, FabB6_Copper.pas, FabB6_Keepout.pas, FabB6_Conn.pas and their .PrjScr
and with --run-order the filled-in copy of RUN_ORDER.md.  Same input, same bytes: plain ASCII, LF, no clock, no paths of this computer.
Every file is made and checked (pas_check_r6) in memory first; nothing is written when one of them fails.
Exit 0 written, 1 refused.
"""
import argparse
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import plan_r6 as R  # noqa: E402
import part_conn  # noqa: E402
import part_copper  # noqa: E402
import part_keepout  # noqa: E402
import part_place  # noqa: E402
import pas_check_r6  # noqa: E402

PARTS = (part_place, part_copper, part_keepout, part_conn)


def make(pl):
    """{file name: text}"""
    out = {}
    for m in PARTS:
        out[m.NAME + '.pas'] = m.emit(pl)
        out[m.NAME + '.PrjScr'] = '[Design]\nVersion=1.0\n\n[Document1]\nDocumentPath=%s.pas\n' % m.NAME
    return out


def facts(pl):
    """the numbers of this plan that RUN_ORDER.md leaves open"""
    k = {n: sum(c.values()) for n, c in pl.keys.items()}
    mv = ', '.join(m['ref'] for m in pl.moves)
    mx, d = os.path.normcase(os.path.realpath(R.MX)) + os.sep, os.path.realpath(pl.dir)                  # the commands name the folder from x3_molex on
    plan = d[len(mx):].replace(os.sep, '/') if os.path.normcase(d).startswith(mx) else pl.name
    return {'PLAN': plan, 'STAMP': pl.stamp, 'X3_X': R.f4(pl.org[0]), 'X3_Y': R.f4(pl.org[1]),
            'PARTS': 'X3' + (' and %d Bottom part(s)' % len(pl.moves) if pl.moves else ''), 'MOVES': mv or 'none',
            'NPAD': str(14 + sum(len(m['to']) for m in pl.moves)), 'LABELS': '%d label(s) moved; ' % len(pl.silk_moves) if pl.silk_moves else '',
            'RT': str(k['rt']), 'RV': str(k['rv']), 'AT': str(k['at']), 'AV': str(k['av']), 'NETS': str(len({t['net'] for t in pl.at} | {v['net'] for v in pl.av})),
            'T0': str(pl.totals['base'][0]), 'V0': str(pl.totals['base'][1]), 'T1': str(pl.totals['final'][0]), 'V1': str(pl.totals['final'][1]),
            'FILLS': str(len(pl.fills)), 'LASERS': str(pl.lasers), 'NEWLASERS': str(sum(v for q, v in pl.keys['av'].items() if q.split('|')[3:5] == ['1500', '3000']))}


def run_order(pl):
    with open(os.path.join(HERE, 'RUN_ORDER.md'), encoding='utf-8') as f:
        s = f.read()
    for k, v in facts(pl).items():
        s = s.replace('{%s}' % k, v)
    return s


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('plandir')
    ap.add_argument('--out', default=R.TOOLS)
    ap.add_argument('--run-order', metavar='FILE')
    a = ap.parse_args()
    try:
        pl = R.Plan(a.plandir)
        files = make(pl)
    except (R.PlanError, OSError, KeyError, ValueError) as e:
        print('REFUSED, nothing written: %s: %s' % (type(e).__name__, e))
        return 1
    bad = pas_check_r6.check_all({n: t for n, t in files.items() if n.endswith('.pas')})
    if bad:
        print('REFUSED, nothing written: pas_check_r6:\n  ' + '\n  '.join(bad))
        return 1
    if a.run_order:
        files[os.path.abspath(a.run_order)] = run_order(pl)
    os.makedirs(a.out, exist_ok=True)
    for n, t in files.items():
        p = n if os.path.isabs(n) else os.path.join(a.out, n)
        with open(p, 'w', newline='\n', encoding='utf-8') as f:
            f.write(t)
        print('%s %7d bytes  %s' % (R.D.md5(p), os.path.getsize(p), os.path.basename(p)))
    f = facts(pl)
    print('plan %s (%s): X3 -> (%s, %s) rot %g; moved parts %s; labels %d; copper -%s-%s +%s+%s, %s + %s -> %s + %s; keep-out fills 9 -> %s; lasers %s' % (
        pl.name, pl.stamp, f['X3_X'], f['X3_Y'], R.ROT, f['MOVES'], len(pl.silk_moves), f['RT'], f['RV'], f['AT'], f['AV'], f['T0'], f['V0'], f['T1'], f['V1'], f['FILLS'], f['LASERS']))
    print('nearest Top copper to a new fill: %.4f mm (%s)' % min(pl.ko_gap))
    return 0


if __name__ == '__main__':
    sys.exit(main())

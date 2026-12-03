"""One-off porter: Rev_2/tools/route/mount_fix/checks.py -> Rev_1/tools/route/mount_fix/checks.py (asserted
replacements only; the logic is unchanged). Kept for the record.
    python -B work/port_checks.py"""
import os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'Rev_2', 'tools', 'route', 'mount_fix', 'checks.py'))
src = open(SRC).read()


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (a, src.count(a))
    src = src.replace(a, b)


rep('"""Own checks of the MERGED four-hole delta (Asar Feather Rev 2), independent of the gate tools\' blind spots.',
    '"""Own checks of the merged four-hole delta PORTED TO REV 1 (Asar Feather Rev 1, board f1c7daee), independent of the\n'
    'gate tools\' blind spots. Rev 1 copy of Rev_2/tools/route/mount_fix/checks.py (2026-12-02, made by\n'
    'work/port_checks.py): the same checks, with\n'
    '  * the gate libraries (body_check, route_conn, router, hole_gate, pad_gate) read-only from Rev_2/tools -- the\n'
    '    corrected 2026-11-30 set; body_check / route_conn are byte-identical in Rev_1/tools, router differs only by the\n'
    '    Rev 2 SDRAM-Dn names (absent on Rev 1), Rev_1 hole_gate lacks pad_hole_gap (same-net PTH drills, X1 slots);\n'
    '  * mask expansions, sliver and silk clearances read from the REV 1 PcbDoc Rules6 (pad_gate.read_rules /\n'
    '    mask_rules; Rev 1 has no SolderMaskExpansion_SeriesR) instead of the Rev 2 hard-coded table;\n'
    '  * the Rev 1 base / comps / silk through the local build.py (BOARD, COMPS).\n')
rep("""T = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, T)
sys.path.insert(0, HERE)""", """T = os.path.normpath(os.path.join(HERE, '..', '..'))                                   # Rev_1/tools
T2 = os.path.normpath(os.path.join(T, '..', '..', 'Rev_2', 'tools'))                   # Rev_2/tools (gate libraries)
sys.path.insert(0, T2)
sys.path.insert(0, HERE)""")
rep("""import build  # noqa: E402  (span, tkey, vkey, via_kind)
""", """import build  # noqa: E402  (span, tkey, vkey, via_kind)
import pad_gate as PG  # noqa: E402  (Rules6 reader, Rev_2/tools)
assert os.path.dirname(os.path.abspath(R.__file__)) == T2 and os.path.dirname(os.path.abspath(build.__file__)) == HERE
""")
rep("""MASK = {'U2': 0.035, 'C3': 0.02, 'X3': 0.04, 'U1': 0.0, 'R130': 0.035, 'R133': 0.035}   # Rules6 SolderMaskExpansion_*
MASK_DEF = 0.05
SLIVER, SILK_CU, SILK_SILK = 0.10, 0.254, 0.254""", """RULES = PG.read_rules(BOARD)                                    # the Rev 1 PcbDoc's Rules6
EXP, SLIVER, _scope = PG.mask_rules(RULES)


def _rule(kind, field):
    v = [PG.to_mm(r[field]) for r in RULES if r.get('RULEKIND') == kind and r.get('ENABLED') == 'TRUE']
    assert len(v) == 1, (kind, v)
    return v[0]


SILK_CU = _rule('SilkToSolderMaskClearance', 'MINSILKSCREENTOMASKGAP')
SILK_SILK = _rule('SilkToSilkClearance', 'SILKTOSILKCLEARANCE')
MASK_DEF = PG.expansion(EXP, '__no_such_part__')                 # the 'All' rule
print('Rev 1 Rules6: mask expansions %s, sliver %.4f, silk-to-exposed-copper %.4f, silk-to-silk %.4f' % (
    [(p, sorted(r) if r else 'All', round(e, 4)) for p, r, e in EXP], SLIVER, SILK_CU, SILK_SILK))""")
rep("""def mask_e(ref):
    return MASK.get(ref, MASK_DEF)""", """def mask_e(ref):
    return PG.expansion(EXP, ref)""")
rep("""'Level 1 keepout, merged four-hole delta on Asar Feather Rev 2 (board 9909beed). Written by checks.py.""",
    """'Level 1 keepout, merged four-hole delta ported to Asar Feather Rev 1 (board f1c7daee). Written by checks.py.""")
assert 'Rev 2 (board' not in src and '9909' not in src
with open(os.path.join(HERE, 'checks.py'), 'w', newline='\n') as f:
    f.write(src)
print('wrote checks.py (Rev 1 port)')

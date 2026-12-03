"""One-off porter: Rev_2/tools/route/mount_fix/emit_scripts.py and pas_check.py -> this folder's Rev 1 copies
(asserted replacements only; generator and checker logic unchanged). Kept for the record.
    python -B work/port_emit.py"""
import os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R2 = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'Rev_2', 'tools', 'route', 'mount_fix'))
BS = chr(92)


def port(name, reps, banned):
    src = open(os.path.join(R2, name)).read()
    for a, b, n in reps:
        assert src.count(a) == n, (name, a, src.count(a))
        src = src.replace(a, b)
    for x in banned:
        assert x not in src, (name, x)
    with open(os.path.join(HERE, name), 'w', newline='\n') as f:
        f.write(src)
    print('wrote %s (Rev 1 port, %d replacements)' % (name, len(reps)))


R2G = BS + 'Rev_2' + BS
R1G = BS + 'Rev_1' + BS
port('emit_scripts.py', [
    ('"""Generate the three Altium scripts of the merged Level 1 mounting-hole fix (Rev 2) from this folder\'s plan files.',
     '"""Generate the three Altium scripts of the merged Level 1 mounting-hole fix PORTED TO REV 1 from this folder\'s plan\n'
     'files (Rev 1 copy of Rev_2/tools/route/mount_fix/emit_scripts.py, made by work/port_emit.py: Rev_1 guards and\n'
     'paths; Rev_1/tools/emit_copper.py already writes the Rev_1 guard, so (b) is not patched, only headed).', 1),
    ('writes only the six script files in Rev_2/tools/)', 'writes only the six script files in Rev_1/tools/)', 1),
    ('      board guard is changed Rev_1 -> Rev_2 (as FeatherCopper_NpthFix.pas was) and the header says so',
     '      board guard stays Rev_1 as emit_copper writes it, and a header is added', 1),
    ('Only API names that the proven Rev_2 scripts already use', 'Only API names that the proven Rev_1 scripts already use', 1),
    ("GUARD = '" + BS + BS + "Rev_2" + BS + BS, "GUARD = '" + BS + BS + "Rev_1" + BS + BS, 1),
    ("FOCUS = 'Asar_feather" + BS + BS + "Rev_2" + BS + BS, "FOCUS = 'Asar_feather" + BS + BS + "Rev_1" + BS + BS, 1),
    ("Refuses with NOTHING changed unless Rev_2" + BS + BS, "Refuses with NOTHING changed unless Rev_1" + BS + BS, 1),
    ("""    s = s.replace(old_pos, old_pos.replace('Rev_1', 'Rev_2')).replace(old_msg, old_msg.replace('Rev_1', 'Rev_2'))
    assert 'Rev_1' not in s
""", """    assert 'Rev_2' not in s                  # Rev_1/tools/emit_copper.py writes the Rev_1 guard: kept as it is
""", 1),
    ("tools/route/mount_fix/plan.json by tools/route/mount_fix/emit_scripts.py; board guard changed Rev_1 -> Rev_2.",
     "tools/route/mount_fix/plan.json by tools/route/mount_fix/emit_scripts.py; board guard Rev_1 as emitted.", 1),
    ("RebuildConnections (AsarSeriesRConn.pas)", "RebuildConnections (AsarRebuildConn.pas)", 2),
    ("    print('patched tools/FeatherCopper_MountFix.pas: guard Rev_1 -> Rev_2, header added')",
     "    print('headed tools/FeatherCopper_MountFix.pas (guard Rev_1 as emitted)')", 1),
    ("Refuses with NOTHING changed unless the Rev_2", "Refuses with NOTHING changed unless the Rev_1", 1),
], [BS + BS + 'Rev_2' + BS + BS, 'Rev_1 -> Rev_2', 'unless Rev_2', 'unless the Rev_2', 'proven Rev_2', 'SeriesRConn'])

port('pas_check.py', [
    ("3. Content: Rev_2 guards (DM_FullPath and Brd.FileName) and no Rev_1;",
     "3. Content: Rev_1 guards (DM_FullPath and Brd.FileName) and no Rev_2;", 1),
    ("   AsarSeriesRConn, FeatherSilk4, FeatherSilkFix4, AsarX1Clean.",
     "   AsarRebuildConn, FeatherSilk4, FeatherSilkFix4, AsarX1Clean -- the Rev_1/tools copies (Rev 1 copy of\n"
     "   Rev_2/tools/route/mount_fix/pas_check.py, made by work/port_emit.py: Rev_1 guards, Rev 1 corpus with\n"
     "   AsarRebuildConn.pas for Rev 2's AsarSeriesRConn.pas, control seeds a Rev_2 guard).", 1),
    ("'AsarNpthRules.pas', 'AsarSeriesRConn.pas',", "'AsarNpthRules.pas', 'AsarRebuildConn.pas',", 1),
    ('GUARD = r"' + BS + 'Rev_2' + BS, 'GUARD = r"' + BS + 'Rev_1' + BS, 1),
    ("""replace(r"\\Rev_2\\Asar", r"\\Rev_1\\Asar", 1)""".replace(BS + BS, BS),
     """replace(r"\\Rev_1\\Asar", r"\\Rev_2\\Asar", 1)""".replace(BS + BS, BS), 1),
    ("""        if 'Rev_1' in strip(s).replace('_S_', '') or "Rev_1""" + BS + BS + """" in s.replace('Rev_1 -> Rev_2', ''):
            fail('%s mentions Rev_1 outside the header note' % f)""",
     """        if 'Rev_2' in s:
            fail('%s mentions Rev_2' % f)""", 1),
    ("fail('%s: DM_FullPath Rev_2 guard count %d' % (f, n_dm))", "fail('%s: DM_FullPath Rev_1 guard count %d' % (f, n_dm))", 1),
    ("fail('%s: Brd.FileName Rev_2 guard count %d' % (f, n_fn))", "fail('%s: Brd.FileName Rev_1 guard count %d' % (f, n_fn))", 1),
    ("case clash, Rev_1 guard)", "case clash, Rev_2 guard)", 1),
], ['DM_FullPath Rev_2', 'Brd.FileName Rev_2', 'Rev_2 guards', "'AsarSeriesRConn.pas',"])

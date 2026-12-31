"""pas_check_r6.py -- static check of the emitted Rev 6 DelphiScript files against the traps of this project.

    python -B altium/pas_check_r6.py [DIR]          (default Rev_6/tools; looks at FabB6_*.pas)

  parse      sim_r6's parser accepts the file: balanced blocks, every name declared or a known API name, argument counts of own routines
  proven     every API name occurs in a script that already ran in Altium in this project (CORPUS) -- and in the same use: a function with
             that number of arguments, a member that is read / written / called / indexed there
  text       plain ASCII, LF, no tab, no backslash, every string literal under 255 characters, no comment end inside a comment
  entry      exactly one parameterless entry procedure, its name unique among all scripts in Rev_6/tools; routine names used once
  board      the guard names this board's path through Chr(92) and the entry procedure calls it first; no name of another revision
  length     no routine above 330 lines (the longest of the scripts that ran has 347)
Exit 0 only without a finding.
"""
import glob
import os
import re
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import plan_r6 as R  # noqa: E402
import sim_r6 as V  # noqa: E402

CORPUS_HERE = ('FabB5N_Place.pas', 'FabB5N_Remove.pas', 'FabB5N_Check.pas', 'FabB5N_Conn.pas', 'FabBCopper_Rev5NE.pas', 'FabB5_Title.pas', 'FabB4_Title.pas', 'FabB_X3Keepout2.pas')
CORPUS_ASAR = ('AsarX3Place_MX1.pas', 'AsarX3Keepout_MX1.pas', 'FeatherCopper_X3Molex_MX1.pas', 'AsarRebuildConn_MX1.pas')
PATH = "S + 'Zulu_A7_Fab_B' + S + 'Rev_1_5' + S + 'Imported zulu_a7.PrjPcb' + S + 'zulu_a7_fab_b.PcbDoc'"


def corpus():
    out = []
    for d, names in ((R.TOOLS, CORPUS_HERE), (os.path.join(R.REPO, 'Asar_feather', 'Rev_3', 'tools'), CORPUS_ASAR)):
        for n in names:
            with open(os.path.join(d, n), encoding='latin1') as f:
                out.append(f.read())
    return out


def tokens(src):
    out, p = [], 0
    while p < len(src):
        m = V.TOK.match(src, p)
        if not m:
            raise V.PascalError('line %d: cannot read %r' % (src.count('\n', 0, p) + 1, src[p:p + 20]))
        for k in ('str', 'num', 'id', 'op'):
            if m.group(k) is not None:
                out.append((k, m.group(k)))
        p = m.end()
    return out + [('eof', '')]


def uses(src):
    """(declared names, {use of every other name}); a use is (name, how): '.x read', '.x write', '.x(2)', '.x[]', 'f(1)', 'name', 'type'"""
    t = tokens(src)
    low = [(k, v.lower()) for k, v in t]
    decl, out, types = set(), set(), set()
    for i, (k, v) in enumerate(low):
        if v in ('function', 'procedure') and k == 'id':
            decl.add(low[i + 1][1])
        if v == ':' and k == 'op' and low[i + 1][0] == 'id':
            types.add(low[i + 1][1])
            j = i - 1
            while low[j][0] == 'id' and low[j][1] not in V.KW:
                decl.add(low[j][1])
                if low[j - 1] != ('op', ','):
                    break
                j -= 2
    decl.add('result')

    def nargs(i):
        """number of arguments of the bracket that opens at token i"""
        d, n, any_ = 0, 1, False
        while True:
            k, v = low[i]
            if v in ('(', '[') and k == 'op':
                d += 1
            elif v in (')', ']') and k == 'op':
                d -= 1
                if not d:
                    return n if any_ else 0
            elif d == 1 and v == ',' and k == 'op':
                n += 1
            if d >= 1 and not (d == 1 and v in ('(', '[')):
                any_ = True
            i += 1
    for i, (k, v) in enumerate(low):
        if k != 'id' or v in V.KW:
            continue
        nx = low[i + 1]
        if low[i - 1] == ('op', '.'):
            how = '.%s(%d)' % (v, nargs(i + 1)) if nx == ('op', '(') else '.%s[]' % v if nx == ('op', '[') else '.%s write' % v if nx == ('op', ':=') else '.%s read' % v
            out.add(how)
        elif v not in decl:
            out.add(v + ' type' if v in types else '%s(%d)' % (v, nargs(i + 1)) if nx == ('op', '(') else v)
    return decl, out


_known = None


def known():
    global _known
    if _known is None:
        _known = set()
        for s in corpus():
            _known |= uses(s)[1]
    return _known


def check(name, src, others):
    """list of findings for one script; others = {file: text} of the other scripts in the tools folder"""
    bad = []
    say = lambda m: bad.append('%s: %s' % (name, m))                  # noqa: E731
    if any(ord(c) > 126 or (ord(c) < 32 and c != '\n') for c in src):
        say('not plain ASCII with LF line ends')
    if chr(92) in src:
        say('a literal backslash')
    for c in re.findall(r'\{[^}]*\}', src):
        if '{' in c[1:]:
            say('a comment opens inside a comment: %s' % c[:60])
    for k, v in tokens(src):
        if k == 'str' and max(map(len, re.findall(r"'((?:[^'\n]|'')*)'", v) or [''])) >= 255:
            say('string literal of 255 characters or more: %s...' % v[:50])
    proc = re.findall(r'(?m)^(?:Procedure|Function) (\w+)(.*)$', src)
    names = [n.lower() for n, _ in proc]
    for n in sorted(set(names)):
        if names.count(n) > 1:
            say('routine %s is defined %d times' % (n, names.count(n)))
    entry = proc[-1][0] if proc else ''
    if not proc or proc[-1][1] != ';':
        say('the last routine is not a parameterless procedure')
    for f, t in others.items():
        if re.search(r'(?im)^\s*(?:procedure|function)\s+%s\b' % re.escape(entry), t):
            say('entry procedure %s exists in %s too' % (entry, f))
    if PATH not in src:
        say('the guard does not name this board')
    m = re.search(r'(?ms)^Procedure %s;.*' % re.escape(entry), src)
    if not m or not re.search(r"Begin\n    Brd := GuardBoard\('%s'\);\n    If Brd = Nil Then Exit;\n" % re.escape(entry), m.group(0)):
        say('%s does not start with its board guard' % entry)
    if re.search(r"Rev_?[1-57-9]|FabB[1-57-9]", re.sub(r'\{[^}]*\}', '', src)):
        say('names another revision')
    for r in re.finditer(r'(?ms)^(?:Procedure|Function) (\w+).*?^End;\n', src):
        if r.group(0).count('\n') > 330:
            say('routine %s is %d lines long' % (r.group(1), r.group(0).count('\n')))
    try:
        V.Parser(src, set(V.World(V.Board('x')).builtins())).unit()
    except V.PascalError as e:
        say('does not parse: %s' % e)
    for u in sorted(uses(src)[1] - known()):
        say('API use not seen in a proven script: %s' % u)
    return bad


def check_all(files, folder=None):
    """files {name: text}; the other scripts are read from folder (default Rev_6/tools)"""
    others = {}
    for p in glob.glob(os.path.join(folder or R.TOOLS, '*.pas')):
        n = os.path.basename(p)
        if n not in files:
            with open(p, encoding='latin1') as f:
                others[n] = f.read()
    bad = []
    for n, s in sorted(files.items()):
        bad += check(n, s, dict(others, **{m: t for m, t in files.items() if m != n}))
    return bad


def main():
    d = sys.argv[1] if len(sys.argv) > 1 else R.TOOLS
    files = {}
    for p in sorted(glob.glob(os.path.join(d, 'FabB6_*.pas'))):
        with open(p, newline='', encoding='latin1') as f:
            files[os.path.basename(p)] = f.read()
    if len(files) != 4:
        print('expected four FabB6_*.pas in the folder, found %d' % len(files))
        return 1
    bad = check_all(files)
    for b in bad:
        print(b)
    print('pas_check_r6: %d files, %d different API uses, all seen in %d proven scripts: %s' % (
        len(files), len(set().union(*(uses(s)[1] for s in files.values()))), len(CORPUS_HERE) + len(CORPUS_ASAR), 'FAIL' if bad else 'PASS'))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())

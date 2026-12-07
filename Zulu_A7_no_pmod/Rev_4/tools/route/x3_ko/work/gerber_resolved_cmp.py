"""gerber_resolved_cmp.py <old.zip> <outputs_dir> <ext...> -- compare Gerbers with D-code numbers resolved.

Altium renumbers apertures when the aperture list changes, so a text compare calls a layer 'changed' when only its
D-codes moved. Each coordinate/operation line is keyed by the aperture DEFINITION in force (and the region and
polarity state), then the two files are compared as multisets (order ignored) and as sequences."""
import collections
import os
import re
import sys
import zipfile


def ops(text):
    ap, cur, region, pol, out = {}, None, False, 'D', []
    for raw in re.split(r'[\r\n]+', text):
        line = raw.strip()
        if not line or line.startswith(('G04', '%TF', '%TA', '%TD', '%TO')):
            continue
        m = re.match(r'%ADD(\d+)(.*)\*%', line)
        if m:
            ap[m.group(1)] = m.group(2)
            continue
        if line.startswith('%LP'):
            pol = line[3]
            continue
        if line.startswith('G36'):
            region = True
            continue
        if line.startswith('G37'):
            region = False
            continue
        m = re.match(r'(?:G54)?D(\d+)\*$', line)
        if m and int(m.group(1)) >= 10:
            cur = m.group(1)
            continue
        if re.match(r'(G0[123])?X|(G0[123])?Y|G0[123]\*|D0[123]\*', line):
            out.append((pol, 'region' if region else ap.get(cur), line))
    return out


def main():
    old_zip, outdir, exts = sys.argv[1], sys.argv[2], sys.argv[3:]
    z = zipfile.ZipFile(old_zip)
    names = {os.path.basename(n): n for n in z.namelist()}
    for ext in exts:
        fn = [n for n in names if n.endswith('.' + ext)]
        if len(fn) != 1:
            print(ext, 'not found once in the old zip', fn)
            continue
        a = ops(z.read(names[fn[0]]).decode('latin-1'))
        b = ops(open(os.path.join(outdir, fn[0]), 'rb').read().decode('latin-1'))
        ca, cb = collections.Counter(a), collections.Counter(b)
        print('%-4s ops old %6d new %6d | multiset %s | sequence %s | only old %d, only new %d'
              % (ext, len(a), len(b), 'SAME' if ca == cb else 'DIFF', 'SAME' if a == b else 'DIFF',
                 sum((ca - cb).values()), sum((cb - ca).values())))


if __name__ == '__main__':
    main()

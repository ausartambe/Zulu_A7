"""Rev 2 release review (2026-12-02): leak scan of both release zips (every member, nested), the loose release files,
member names, zip comments and extra fields; raw bytes, UTF-16LE/BE, PDF Flate/other streams decompressed, PDF text
strings decoded and PDF page text extracted (since 2026-12-03, finding P1 below), PNG text chunks.

Post-release fix of 2026-12-02 (finding L1 of the Rev 1 release review, which Rev 2 shared): this file used to list
the order ids and the personal names as literal strings, and the Rev_2 folder as a hard-coded absolute local path.
It became Rev 1's hashed version (Rev_1/tools/route/mount_fix/release_check/leak_scan.py), pointed at Rev 2 through
a root computed from this file's own location.

Review of the post-release fixes (2026-12-02, finding R2-HASH): the token digests are no longer in this file either.
Unsalted SHA-256 digests of short tokens can be brute-forced from a public file in seconds to minutes, so this file
holds no token material at all. The digests live in a local secrets file that git never sees:

    the file named by the LEAK_SCAN_SECRETS environment variable, else
    leak_scan_secrets.sha256 beside this script (ignored by Rev_2/.gitignore: never commit it, never copy it into
    the repository under another name).

Its format: one lower-case hex SHA-256 per line, of the lower-cased token; '#' starts a comment; an optional line
"windows <min> <max>" sets the window lengths hashed (default 4 to 16; two integers, 1 <= min <= max <= 64). Without
the file, or with no digest in it, the scan refuses (exit 2): the generic patterns alone are not a release check.

Every window of WINDOWS characters inside every run of letters, digits and '-' of the scanned bytes (as latin-1, and
the ASCII characters of UTF-16LE and UTF-16BE runs) is lower-cased, hashed and compared, so a token is found inside a
longer word, in any letter case and in either UTF-16 byte order. The generic patterns (local-path fragments, other
vendors, a webmail domain) are plain text in GENERIC. Prints counts only, never a matched string and never a digest:
a secret hit is reported by its line number in the secrets file.

Port of 2026-12-03 (findings P1, P2 and P7 of Rev 1's "Review of the post-release fixes (2026-12-03)", which Rev 2
shared): the scanning, masking and exit logic is now Rev 1's, line for line. The source of this port is
Rev_1/tools/route/mount_fix/release_check/leak_scan.py (its docstring and Rev_1/docs/release_2026-12-02.md give the
findings in full); this file differs from it only in this docstring and the root comment (the F1 fix below was
made here first and ported back to Rev 1 on 2026-12-03; the W1 and ENC1 fixes were made in both). Rev 2's root,
scan targets (its own fabrication/* and assembly/* release files and any extra files) and secrets file are its own.
  P1  The text drawn on a PDF page was not seen: MuPDF (the assembly drawings) writes every text run as a <hex>
      string inside a TJ array, and the raw-byte scan of a decompressed stream sees only hex digits. Now every
      literal and hex string of every PDF stream and of the uncompressed objects is decoded (pdf_strings; the strings
      of one TJ array are joined, so a kerned word stays whole), and the page text, annotations, metadata and outline
      that MuPDF extracts are scanned as well (pdf_text, NFKC-normalised, dashes folded to '-'; pymupdf, which the
      assembly generator already needs, is required once a PDF is scanned).
  P2  "Never a matched string" did not hold for labels: a token in a zip member name or in a file name was printed
      inside the hit's label, and e-mail addresses were printed whole. Every printed label, dictionary key and
      address now goes through mask(), which replaces each secret window with "<secret line N>", and only PCBWay
      addresses are printed whole (others as "<address hidden>@domain"). Loose file names are scanned too.
  P7  A malformed secrets file ended in a traceback with exit 1, the "found" code. It now exits 2 with a message
      that quotes no line content, and so does a file that cannot be scanned (its label masked).

Review of the port (2026-12-03, finding F1; Rev 1's copy got the same code later that day): MuPDF's own
messages went past mask(). PyMuPDF prints MuPDF's errors to stdout, which is what leak_scan.txt records, and they quote
the PDF's bytes: a token written as a bare word in a content stream came back as "MuPDF error: syntax error: unknown
keyword: '<the token>'". pdf_text now turns MuPDF's error and warning display off and points PyMuPDF's message
stream (some PyMuPDF messages repeat the last MuPDF warning) at QUIET, which prints nothing. The messages are only
counted, per PDF, and the counts are printed. A pymupdf without these calls makes the scan refuse (exit 2).

Secrets-file parse errors (2026-12-03, finding W1, the residual of the port's self-test; the same change in Rev 1's
copy): a "windows" line with a non-integer value exited 2, but the message carried Python's int() error text, which
quotes the value. Testing that found worse: a reversed ("windows 9 5") or negative minimum made the secret scan find
nothing, exit 0, and a huge maximum stalled the scan. The "windows" line must now hold two integers, 1 <= min <= max
<= WINDOW_LIMIT (64), and nothing else. Every parse error (a non-ASCII line, a line that is not a digest, a bad
"windows" line) raises SecretsFileError, whose message is the line number and a fixed reason; main() prints only
that, or the exception's type name for any other failure, and exits 2.

Output encoding (2026-12-03, finding ENC1 of the review of Rev 1's F1 back-port; the same change in Rev 1's copy):
stdout is cp1252 when it is redirected, which is how leak_scan.txt is made, so a file, zip-member or extra-file name
with a character outside cp1252 made print() raise UnicodeEncodeError. The scan then ended in a traceback with exit
1, the "found" code, even on clean files. The traceback shows this script's absolute path, which holds the Windows
user name, and in the "cannot scan" branch it also showed the original exception (a missing file's full path, a
zip's member names) unmasked. main() now sets stdout and stderr to print such characters as backslash escapes, and
the command-line entry turns any exception that escapes main() into one line with its type name only, and exit 2.

Compressed zip payloads (2026-12-25, Asar Rev 4 neck check, finding Z1; Rev 4's copy only): the raw-byte pass over a
zip also ran over each member's deflate data, where any 2-3 byte pattern turns up by chance ('C:' + backslash, 3 bytes,
did inside asar_feather.GBL's compressed data: a hit with no text behind it). Every member is scanned decompressed
anyway, so the raw pass now blanks the compressed payload of each member that is not stored (method 0); local and
central headers, names, extra fields, comments and stored members are still scanned raw. The same holds for a PDF's
Flate streams (fix check T7): the raw pass blanks each stream body that pdf_streams() decompresses (it is scanned
decompressed); a stream that does not decompress stays in the raw pass.

    python -B tools/route/mount_fix/release_review/leak_scan.py [extra files...]   (extra files are scanned too)
Exit 0 if nothing is found, 1 if anything is found, 2 if the secrets file is missing, empty or malformed, pymupdf or
its message calls are missing, a file cannot be scanned, or the scan stops on any other error (finding ENC1)."""
import glob
import hashlib
import io
import os
import re
import struct
import sys
import unicodedata
import zipfile
import zlib

sys.dont_write_bytecode = True
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Rev_2/
GENERIC = ['Users', 'C:' + chr(92), 'C:/', chr(92) + 'Users', 'JLCPCB', 'LCSC', 'gmail', 'Zulu_A7', 'Electronics',
           'Documents', 'AppData']
SECRETS = os.environ.get('LEAK_SCAN_SECRETS') or os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                                'leak_scan_secrets.sha256')
SECRET_INDEX = {}                           # digest -> its line number in the secrets file (filled by load_secrets)
WINDOWS = range(4, 17)                      # window lengths hashed; the secrets file may narrow them
WINDOW_LIMIT = 64                           # the longest window a secrets file's "windows" line may ask for (W1)
RUN = {}


class SecretsFileError(ValueError):
    """a malformed secrets-file line (findings P7 and W1): carries the line number and a fixed reason, never any of
    the line's content, so the message printed for it cannot quote a token"""

    def __init__(self, line, reason):
        ValueError.__init__(self, 'line %d %s' % (line, reason))
        self.line, self.reason = line, reason


def load_secrets(path=None):
    """Read the local secrets file into SECRET_INDEX, WINDOWS and RUN; return the number of digests. A malformed line
    raises SecretsFileError (line number and fixed reason only, finding W1)."""
    global WINDOWS
    SECRET_INDEX.clear()
    lo, hi = WINDOWS.start, WINDOWS.stop - 1
    with open(path or SECRETS, 'rb') as f:
        data = f.read()
    for number, raw in enumerate(data.splitlines(), 1):
        try:
            line = raw.decode('ascii')
        except UnicodeDecodeError:
            raise SecretsFileError(number, 'is not ASCII') from None
        line = line.split('#', 1)[0].strip()
        if not line:
            continue
        if line.startswith('windows'):
            # finding W1: int()'s error text quoted a bad value; a reversed or negative range made the secret scan
            # find nothing (exit 0) and a huge one stalled it. Only 1 <= min <= max <= WINDOW_LIMIT is accepted.
            m = re.fullmatch(r'windows\s+([0-9]{1,3})\s+([0-9]{1,3})', line)
            if not m or not 1 <= int(m.group(1)) <= int(m.group(2)) <= WINDOW_LIMIT:
                raise SecretsFileError(number, 'is not "windows <min> <max>" with 1 <= min <= max <= %d' % WINDOW_LIMIT)
            lo, hi = int(m.group(1)), int(m.group(2))
            continue
        if not re.fullmatch(r'[0-9a-f]{64}', line):
            raise SecretsFileError(number, 'is not a lower-case hex SHA-256')
        SECRET_INDEX[bytes.fromhex(line)] = number
    WINDOWS = range(lo, hi + 1)
    RUN.update({'latin-1': re.compile(rb'[A-Za-z0-9-]{%d,}' % lo),
                'utf-16-le': re.compile(rb'(?:[A-Za-z0-9-]\x00){%d,}' % lo),
                'utf-16-be': re.compile(rb'(?:\x00[A-Za-z0-9-]){%d,}' % lo)})
    return len(SECRET_INDEX)


def variants(p):
    return [p.encode('latin-1'), p.encode('utf-16-le'), p.encode('utf-16-be')]


def runs(data):
    """the lower-cased ASCII text of every candidate run, per encoding"""
    for enc, rx in RUN.items():
        for m in rx.finditer(data):
            s = m.group(0)
            if enc == 'utf-16-le':
                s = s[0::2]
            elif enc == 'utf-16-be':
                s = s[1::2]
            yield enc, s.lower()


def secret_hits(data):
    """{(encoding, secrets-file line): occurrences} of the secret tokens in data"""
    if not SECRET_INDEX:
        raise RuntimeError('no secret digests loaded: call load_secrets() first')
    found = {}
    for enc, s in runs(data):
        for n in WINDOWS:
            for i in range(len(s) - n + 1):
                k = SECRET_INDEX.get(hashlib.sha256(s[i:i + n]).digest())
                if k:
                    found[(enc, k)] = found.get((enc, k), 0) + 1
    return found


def mask(text):
    """text with every secret window replaced by '<secret line N>' (finding P2): applied to everything printed that
    comes from the scanned data or from file names - hit labels, dictionary keys, e-mail addresses."""
    spans = []
    for m in re.finditer(r'[A-Za-z0-9-]+', text):
        s = m.group(0).lower().encode('ascii')
        for n in WINDOWS:
            for i in range(len(s) - n + 1):
                k = SECRET_INDEX.get(hashlib.sha256(s[i:i + n]).digest())
                if k:
                    spans.append((m.start() + i, m.start() + i + n, k))
    merged = []
    for a, b, k in sorted(spans):
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b, k])
    out, pos = [], 0
    for a, b, k in merged:
        out += [text[pos:a], '<secret line %d>' % k]
        pos = b
    return ''.join(out) + text[pos:]


def show_address(addr):
    """an e-mail-like string as printed: whole for PCBWay's own domain, else only its (masked) domain (finding P2)"""
    domain = addr.rpartition('@')[2]
    if domain.lower() == 'pcbway.com' or domain.lower().endswith('.pcbway.com'):
        return mask(addr)
    return '<address hidden>@' + mask(domain)


def scan_bytes(label, data, hits):
    low = data.lower()
    for p in GENERIC:
        for v in variants(p):
            n = low.count(v.lower())
            if n:
                hits.append((label, p, n))
    for (enc, number), n in sorted(secret_hits(data).items()):
        hits.append((label, 'secret on line %d of the secrets file (%s)' % (number, enc), n))


def pdf_streams(data, spans=None):
    """Decompressed stream bodies; with a list in spans, also the (start, end) byte range of each one that decoded."""
    out = []
    for m in re.finditer(rb'stream\r?\n', data):
        s = m.end()
        e = data.find(b'endstream', s)
        if e < 0:
            continue
        raw = data[s:e]
        for cand in (raw, raw.rstrip(b'\r\n')):
            try:
                out.append(zlib.decompress(cand))
            except Exception:
                try:
                    out.append(zlib.decompressobj().decompress(cand))
                except Exception:
                    continue
            if spans is not None:            # only the bytes the inflater consumed; trailing bytes stay in the raw pass
                d = zlib.decompressobj()
                try:
                    d.decompress(cand)
                    spans.append((s, s + len(cand) - len(d.unused_data)))
                except Exception:
                    pass
            break
    return out


def blank_pdf_streams(data):
    """The PDF's bytes with every stream body that decompresses zeroed (fix check T7); those bodies are scanned
    decompressed by scan_member()."""
    spans = []
    pdf_streams(data, spans)
    out = bytearray(data)
    for s, e in spans:
        out[s:e] = bytes(e - s)
    return bytes(out)


PDF_SPECIAL = re.compile(rb'[(<\[\]%]')
HYPHENS = {c: '-' for c in (0x00ad, 0x2010, 0x2011, 0x2012, 0x2013, 0x2014, 0x2212, 0xfe63, 0xff0d)}
PDF_ESCAPES = {ord('n'): 10, ord('r'): 13, ord('t'): 9, ord('b'): 8, ord('f'): 12}


def pdf_literal(s, i):
    """(decoded bytes, index after it) of the PDF literal string that opens at s[i] == '(': balanced parentheses,
    the escapes n r t b f ( ) and backslash, 1-3 digit octal codes and backslash-newline continuations"""
    depth, i, buf = 1, i + 1, bytearray()
    while i < len(s):
        c = s[i]
        if c == 0x5c:
            i += 1
            if i >= len(s):
                break
            e = s[i]
            if e in PDF_ESCAPES:
                buf.append(PDF_ESCAPES[e])
            elif 0x30 <= e <= 0x37:
                j, v = i, 0
                while j < len(s) and j < i + 3 and 0x30 <= s[j] <= 0x37:
                    v, j = v * 8 + s[j] - 0x30, j + 1
                buf.append(v & 0xff)
                i = j - 1
            elif e == 0x0d:
                if i + 1 < len(s) and s[i + 1] == 0x0a:
                    i += 1
            elif e != 0x0a:
                buf.append(e)
        elif c == 0x28:
            depth += 1
            buf.append(c)
        elif c == 0x29:
            depth -= 1
            if not depth:
                return bytes(buf), i + 1
            buf.append(c)
        else:
            buf.append(c)
        i += 1
    return bytes(buf), i


def pdf_strings(s):
    """(decoded text, number of strings) of a PDF stream or object text (finding P1): every literal (...) and hex
    <...> string decoded; the strings of one [...] array (a TJ array: kerning numbers split a word into several
    strings) are joined, other strings are separated by a newline. Comments and dictionary brackets are skipped."""
    out, arr, i, n, count = [], None, 0, len(s), 0
    while True:
        m = PDF_SPECIAL.search(s, i)
        if not m:
            break
        i, c = m.start(), s[m.start()]
        if c == 0x28:
            text, i = pdf_literal(s, i)
        elif c == 0x3c:
            if s[i + 1:i + 2] == b'<':
                i += 2
                continue
            j = s.find(b'>', i + 1)
            j = n if j < 0 else j
            digits = re.sub(rb'\s', b'', s[i + 1:j])
            i = j + 1
            if not re.fullmatch(rb'[0-9A-Fa-f]*', digits):
                continue
            text = bytes.fromhex((digits + b'0' * (len(digits) % 2)).decode('ascii'))
        elif c == 0x5b:
            if arr is not None:
                out.append(b''.join(arr))
            arr, i = [], i + 1
            continue
        elif c == 0x5d:
            if arr is not None:
                out.append(b''.join(arr))
            arr, i = None, i + 1
            continue
        else:
            j = s.find(b'\n', i)
            i = n if j < 0 else j + 1
            continue
        count += 1
        if arr is None:
            out.append(text)
        else:
            arr.append(text)
    if arr:
        out.append(b''.join(arr))
    return b'\n'.join(out), count


class Quiet:
    """PyMuPDF's message stream during the scan (review finding F1): counts the non-blank messages, prints nothing"""
    count = 0

    def write(self, text):
        if text.strip():
            self.count += 1

    def flush(self):
        pass


QUIET = Quiet()


def pdf_text(data):
    """(the text MuPDF extracts from every page, the page annotations' text and the document metadata, as UTF-8
    (finding P1); the number of MuPDF and PyMuPDF messages suppressed while reading it (finding F1)). pymupdf is
    required: without it the PDFs' text would go unchecked."""
    try:
        import pymupdf
    except ImportError:
        raise RuntimeError('pymupdf is needed to read the text of the PDFs (the assembly generator needs it too)')
    # finding F1: MuPDF's error and warning messages quote the PDF's own bytes (a bare word in a content stream comes
    # back as "unknown keyword: '<word>'") and went to stdout unmasked; PyMuPDF repeats some of them through its own
    # message stream. Display off, messages counted, never printed. Without these calls the scan refuses (exit 2).
    pymupdf.TOOLS.mupdf_display_errors(False)
    pymupdf.TOOLS.mupdf_display_warnings(False)
    pymupdf.set_messages(stream=QUIET)
    pymupdf.TOOLS.reset_mupdf_warnings()
    before = QUIET.count
    parts = []
    with pymupdf.open(stream=data, filetype='pdf') as doc:
        for page in doc:
            parts.append(page.get_text())
            for annot in page.annots():
                parts += [str(v) for v in annot.info.values() if v]
        parts += [str(v) for v in (doc.metadata or {}).values() if v]
        parts += [str(entry[1]) for entry in doc.get_toc()]
    stored = [w for w in pymupdf.TOOLS.mupdf_warnings().splitlines() if w.strip()]
    # a TrueType font's hyphen glyph comes back as a soft hyphen (U+00AD) or another dash: fold them to '-', which the
    # token runs contain; NFKC folds full-width and compatibility forms
    text = unicodedata.normalize('NFKC', '\n'.join(parts)).translate(HYPHENS).encode('utf-8')
    return text, len(stored) + QUIET.count - before


def png_text(data):
    out = []
    if not data.startswith(b'\x89PNG'):
        return out
    i = 8
    while i + 8 <= len(data):
        n = struct.unpack('>I', data[i:i + 4])[0]
        t = data[i + 4:i + 8]
        body = data[i + 8:i + 8 + n]
        if t in (b'tEXt', b'iTXt'):
            out.append(body)
        if t == b'zTXt':
            k, rest = body.split(b'\x00', 1)
            out.append(k + zlib.decompress(rest[1:]))
        i += 12 + n
    return out


def blank_compressed(data):
    """The zip's bytes with the compressed payload of every non-stored member zeroed (finding Z1); members are read
    decompressed by scan_zip(). A local header that does not parse raises, so the zip is reported as not scannable."""
    out = bytearray(data)
    for i in zipfile.ZipFile(io.BytesIO(data)).infolist():
        if i.compress_type == zipfile.ZIP_STORED:
            continue
        o = i.header_offset
        sig, n, x = data[o:o + 4], struct.unpack('<H', data[o + 26:o + 28])[0], struct.unpack('<H', data[o + 28:o + 30])[0]
        if sig != b'PK\x03\x04':
            raise ValueError('local header not found')
        start = o + 30 + n + x
        out[start:start + i.compress_size] = bytes(i.compress_size)
    return bytes(out)


def scan_member(label, data, hits, stats):
    scan_bytes(label, blank_compressed(data) if data[:2] == b'PK' else
               blank_pdf_streams(data) if data[:4] == b'%PDF' else data, hits)
    if data[:4] == b'%PDF':
        ss = pdf_streams(data)
        stats.setdefault('streams', {})[label] = len(ss)
        strings = 0
        for k, s in enumerate(ss):
            scan_bytes(label + '#stream%d' % k, s, hits)
            text, count = pdf_strings(s)
            strings += count
            scan_bytes(label + '#stream%d#strings' % k, text, hits)
        text, count = pdf_strings(re.sub(rb'stream\r?\n.*?endstream', b'', data, flags=re.S))
        scan_bytes(label + '#objects#strings', text, hits)
        stats.setdefault('strings', {})[label] = strings + count
        text, messages = pdf_text(data)
        stats.setdefault('text', {})[label] = len(text.decode('utf-8'))
        stats.setdefault('mupdf', {})[label] = messages
        scan_bytes(label + '#text', text, hits)
    for k, t in enumerate(png_text(data)):
        scan_bytes(label + '#pngtext%d' % k, t, hits)
    if data[:2] == b'PK':
        scan_zip(label, data, hits, stats)


def scan_zip(label, data, hits, stats):
    z = zipfile.ZipFile(io.BytesIO(data))
    scan_bytes(label + '#comment', z.comment, hits)
    for i in z.infolist():
        scan_bytes(label + '#name:' + i.filename, i.filename.encode('utf-8'), hits)
        scan_bytes(label + '#extra:' + i.filename, i.extra + (i.comment or b''), hits)
        scan_member(label + '/' + i.filename, z.read(i), hits, stats)


def main(extra):
    # finding ENC1: a redirected stdout is cp1252 here, and a name outside it made print() raise UnicodeEncodeError,
    # a traceback with exit 1 that also showed the original exception unmasked; such characters are now escaped
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors='backslashreplace')
        except Exception:                    # not a text stream that can be reconfigured (an in-memory caller's)
            pass
    try:
        count = load_secrets()
    except OSError:
        count = 0
    except SecretsFileError as e:            # findings P7 and W1: the line number and a fixed reason, never content
        print('the secrets file is malformed: line %d %s (see the docstring)' % (e.line, e.reason))
        return 2
    except Exception as e:                   # finding W1: any other parse failure; its type only, never its text
        print('the secrets file cannot be parsed (%s): see the docstring' % type(e).__name__)
        return 2
    if not count:
        print('no secrets file, or no digest in it: set LEAK_SCAN_SECRETS or create leak_scan_secrets.sha256 beside '
              'this script (see the docstring); the generic patterns alone are not a release check')
        return 2
    print('secret digests loaded:', count, '(local secrets file, not in git); window lengths', WINDOWS.start, 'to',
          WINDOWS.stop - 1)
    hits, stats = [], {}
    files = sorted(glob.glob(R + 'fabrication/*') + glob.glob(R + 'assembly/*')) + list(extra)
    for f in files:
        label = os.path.relpath(f, R).replace(chr(92), '/') if f.startswith(R) else os.path.basename(f)
        try:
            scan_bytes(label + '#name', label.encode('utf-8'), hits)     # 2026-12-03: loose file names too (P2)
            scan_member(label, open(f, 'rb').read(), hits, stats)
        except Exception as e:               # finding P7: no traceback, whose text could carry a member name
            print('cannot scan %s (%s): the scan is incomplete' % (mask(label), type(e).__name__))
            return 2
    masked = lambda d: {mask(k): v for k, v in d.items()}
    print('files scanned:', len(files))
    print('pdf streams decompressed:', masked(stats.get('streams', {})))
    print('pdf strings decoded (literal and hex, all streams and objects):', masked(stats.get('strings', {})))
    print('pdf text characters extracted (MuPDF):', masked(stats.get('text', {})))
    print('MuPDF messages while reading (counted, not printed, finding F1):', masked(stats.get('mupdf', {})))
    at = []
    for f in files:
        for m in re.finditer(rb'[\w.+-]+@[\w-]+\.[\w.]+', open(f, 'rb').read()):
            at.append((mask(os.path.basename(f)), show_address(m.group(0).decode('latin-1'))))
    print('email-like strings in loose text files:', sorted(set(a for a in at if a[0].endswith(('.txt', '.csv')))))
    print('hits:', len(hits))
    for label, pattern, n in hits:
        print('  HIT', (mask(label), pattern, n))
    return 1 if hits else 0


if __name__ == '__main__':
    try:
        rc = main(sys.argv[1:])
    except (Exception, KeyboardInterrupt) as e:  # finding ENC1: no traceback (it shows this script's absolute path
        try:                                     # and can quote names unmasked): the type name only, exit 2
            print('internal error (%s): the scan is incomplete' % type(e).__name__)
        except Exception:
            pass
        rc = 2
    sys.exit(rc)

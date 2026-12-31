"""leak_scan.py: last look at the release files before they leave: names, order numbers, local paths and prices that must not be in them.

    LEAK_SCAN_SECRETS=<file> python -B tools/leak_scan.py [more files or folders ...]

Scans everything in this board's fabrication/ and assembly/ and the files and folders named after it. Exit 0 if nothing is found, 1 if
something is found, 2 if the scan could not be done or not completely (no secrets file, a file that cannot be read, nothing to scan).

SECRETS. The words themselves are not in this repository, and their digests are not either: a short word is guessed from its digest in
minutes. The file is named by the environment variable LEAK_SCAN_SECRETS and by nothing else, and must stay out of git. One lower-case
hex SHA-256 of a lower-cased word per line; '#' starts a comment; a line 'windows <min> <max>' gives the word lengths looked for (4 to 16
if absent, at most 64). Without it the scan refuses: the open patterns alone are no release check.

WHAT IS READ. File names, ZIP names, comments and extra fields, every ZIP member unpacked (ZIPs in ZIPs too), every PDF stream unpacked,
the strings in it (a PDF may write its text as hex or cut a word into pieces), the text, notes, metadata and bookmarks of its pages, and
the text blocks of a PNG. Every piece of 4 to 16 letters, digits and '-' is hashed in lower case, from latin-1, UTF-16LE and UTF-16BE. The
raw pass over a ZIP or PDF leaves its compressed parts out: they are read unpacked, and packed bytes match a short pattern by chance.

WHAT IS PRINTED. Never a matched word and never a digest: a hit is the place, the line number in the secrets file and a count, and mask()
hides the words in names and labels too. No message of another library is passed on, because it may quote the file."""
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
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import release_constants as RC   # noqa: E402

FRAGMENTS = ("appdata", "gmail", "jlcpcb")          # in any letter case: a user folder, a private address, another fab's name
FOLDERS = re.compile(rb"[\\/](?:users|documents|electronics)[\\/]", re.I)      # a piece of a local path without its drive
DRIVE = re.compile(rb"(?<![A-Za-z])[A-Za-z]:[\\/][\w .()-]{2,}[\\/]")           # in binary data: a drive and a whole folder name
WINDOW_LIMIT = 64
MAIL = re.compile(rb"[\w.+-]+@(?!pcbway\.com\b)[\w-]+\.[a-z]{2,}", re.I)          # PCBWay's own addresses may stand in the notes
BLOCK = 100 * 2 ** 20                                 # bytes: the largest unpacked member


class SecretsFileError(ValueError):
    """A line of the secrets file that is not understood: its number and a fixed reason, never its content."""


class Secrets:
    """The digests of the words, with the line each stands on."""

    def __init__(self, path):
        with open(path, "rb") as handle:
            data = handle.read()
        self.line, low, high = {}, 4, 16
        for number, raw in enumerate(data.splitlines(), 1):
            if not raw.isascii():
                raise SecretsFileError("line %d is not ASCII" % number)
            text = raw.decode("ascii").split("#", 1)[0].strip()
            if text.startswith("windows"):
                m = re.fullmatch(r"windows\s+(\d{1,3})\s+(\d{1,3})", text)
                if not m or not 1 <= int(m.group(1)) <= int(m.group(2)) <= WINDOW_LIMIT:
                    raise SecretsFileError("line %d is not 'windows <min> <max>' with 1 <= min <= max <= %d" % (number, WINDOW_LIMIT))
                low, high = int(m.group(1)), int(m.group(2))
            elif re.fullmatch(r"[0-9a-f]{64}", text):
                self.line[bytes.fromhex(text)] = number
            elif text:
                raise SecretsFileError("line %d is not a lower-case hex SHA-256" % number)
        self.windows = range(low, high + 1)
        self.runs = (("latin-1", re.compile(rb"[A-Za-z0-9-]{%d,}" % low), slice(None)),
                     ("utf-16-le", re.compile(rb"(?:[A-Za-z0-9-]\x00){%d,}" % low), slice(0, None, 2)),
                     ("utf-16-be", re.compile(rb"(?:\x00[A-Za-z0-9-]){%d,}" % low), slice(1, None, 2)))

    def windows_of(self, word):
        """(start, length, line in the secrets file) of every secret word inside a lower-case ASCII word."""
        for n in self.windows:
            for i in range(len(word) - n + 1):
                line = self.line.get(hashlib.sha256(word[i:i + n]).digest())
                if line:
                    yield i, n, line

    def hits(self, data):
        """{(line, encoding): count} in bytes."""
        found, known = {}, {}
        for name, rx, take in self.runs:
            for m in rx.finditer(data):
                word = m.group(0)[take].lower()
                if word not in known:                 # drawing files repeat the same numbers thousands of times
                    known[word] = [line for _, _, line in self.windows_of(word)]
                for line in known[word]:
                    found[line, name] = found.get((line, name), 0) + 1
        return found

    def mask(self, text):
        """The text with every secret word replaced by '<secret line N>'; also order numbers and paths, which names may hold."""
        spans = []
        for m in re.finditer(r"[A-Za-z0-9-]+", text):
            spans += [(m.start() + i, m.start() + i + n, line) for i, n, line in self.windows_of(m.group(0).lower().encode("ascii"))]
        out, at = [], 0
        for a, b, line in sorted(spans):
            if a >= at:
                out += [text[at:a], "<secret line %d>" % line]
            at = max(at, b)
        text = "".join(out) + text[at:]
        return "<name hidden: an order number in it>" if RC.names_order(text) else text


# ---- PDF ----------------------------------------------------------------------------------------------------------------
def pdf_streams(data):
    """[(unpacked stream, start, end of the packed bytes)] of every Flate stream of a PDF."""
    out = []
    for m in re.finditer(rb"stream\r?\n", data):
        end = data.find(b"endstream", m.end())
        if end < 0:
            continue
        d = zlib.decompressobj()
        try:
            body = d.decompress(data[m.end():end])
        except zlib.error:
            continue                                  # not packed, or another filter: it stays in the raw pass
        out.append((body, m.end(), end - len(d.unused_data)))
    return out


ESCAPES = {ord("n"): 10, ord("r"): 13, ord("t"): 9, ord("b"): 8, ord("f"): 12}


def pdf_literal(s, i):
    """(bytes, index behind it) of the string that opens with '(' at i: nested brackets, escapes, octal codes, broken lines."""
    depth, i, out = 1, i + 1, bytearray()
    while i < len(s):
        c = s[i]
        if c == 0x5c and i + 1 < len(s):
            i += 1
            octal = re.compile(rb"[0-7]{1,3}").match(s, i)
            if octal:
                out.append(int(octal.group(0), 8) & 0xff)
                i = octal.end() - 1
            elif s[i:i + 2] == b"\r\n":
                i += 1
            elif s[i] not in (10, 13):
                out.append(ESCAPES.get(s[i], s[i]))
        elif c == 0x29 and depth == 1:
            return bytes(out), i + 1
        else:
            depth += (c == 0x28) - (c == 0x29)
            out.append(c)
        i += 1
    return bytes(out), i


def pdf_strings(s):
    """Every string of a PDF stream or object, one per line; the pieces of one [...] array, which kerning cuts apart, are joined."""
    out, row, i = [], None, 0
    special = re.compile(rb"[(<\[\]%]")
    while True:
        m = special.search(s, i)
        if not m:
            break
        i, c = m.start(), m.group(0)
        if c == b"(":
            text, i = pdf_literal(s, i)
        elif c == b"<" and s[i + 1:i + 2] != b"<":
            j = s.find(b">", i + 1)
            j = len(s) if j < 0 else j
            digits = re.sub(rb"\s", b"", s[i + 1:j])
            i = j + 1
            if not re.fullmatch(rb"[0-9A-Fa-f]*", digits):
                continue
            text = bytes.fromhex((digits + b"0" * (len(digits) % 2)).decode("ascii"))
        else:
            if c in b"[]" and row is not None:
                out.append(b"".join(row))
            row = [] if c == b"[" else None if c == b"]" else row
            j = s.find(b"\n", i) if c == b"%" else i + (2 if c == b"<" else 1) - 1
            i = len(s) if j < 0 else j + 1
            continue
        (out if row is None else row).append(text)
    return b"\n".join(out + ([b"".join(row)] if row else []))


class Quiet:
    """Takes PyMuPDF's messages and drops them: they quote the file."""

    def write(self, text):
        pass

    def flush(self):
        pass


def pdf_text(data):
    """Text, notes, metadata and bookmarks of a PDF, as UTF-8. Every sort of dash becomes '-', wide letters become plain ones."""
    import pymupdf
    pymupdf.TOOLS.mupdf_display_errors(False)
    pymupdf.TOOLS.mupdf_display_warnings(False)
    pymupdf.set_messages(stream=Quiet())
    parts = []
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        for page in doc:
            parts.append(page.get_text())
            for note in page.annots():
                parts += [str(v) for v in note.info.values() if v]
        parts += [str(v) for v in (doc.metadata or {}).values() if v] + [str(e[1]) for e in doc.get_toc()]
    dashes = {c: "-" for c in (0xad, 0x2010, 0x2011, 0x2012, 0x2013, 0x2014, 0x2212, 0xfe63, 0xff0d)}
    return unicodedata.normalize("NFKC", "\n".join(parts)).translate(dashes).encode("utf-8")


def png_text(data):
    """The text blocks of a PNG, unpacked."""
    out, i = [], 8
    while i + 8 <= len(data):
        size, kind = struct.unpack(">I", data[i:i + 4])[0], data[i + 4:i + 8]
        body = data[i + 8:i + 8 + size]
        if kind in (b"tEXt", b"iTXt"):
            out.append(body)
        elif kind == b"zTXt":
            word, _, rest = body.partition(b"\0")
            out.append(word + b"\n" + zlib.decompress(rest[1:]))
        i += 12 + size
    return out


def blank(data, spans):
    out = bytearray(data)
    for a, b in spans:
        out[a:b] = bytes(b - a)
    return bytes(out)


# ---- scan ---------------------------------------------------------------------------------------------------------------
class Scan:
    """Collects hits [(place, what, count)] and counts what was read."""

    def __init__(self, secrets):
        self.secrets, self.hits = secrets, []
        self.count = dict.fromkeys(("ZIP members", "PDF streams", "PDF text characters"), 0)

    def piece(self, place, data, text):
        """One run of bytes. text: it is meant to be read, so the strict patterns for paths and prices hold."""
        plain = data.replace(b"\0", b"")              # UTF-16 text becomes plain
        low = plain.lower()
        found = [("'%s'" % f, low.count(f.encode("ascii"))) for f in FRAGMENTS]
        found.append(("a folder of a local path", len(FOLDERS.findall(plain))))
        found.append(("a local path", len((RC.LOCAL_PATH if text else DRIVE).findall(plain))))
        found.append(("an order number", int(RC.names_order(plain))))
        if text:
            found += [("a price", len(RC.PRICE.findall(plain))), ("an e-mail address", len(MAIL.findall(plain)))]
        found += [("the secret on line %d (%s)" % k, n) for k, n in sorted(self.secrets.hits(data).items())]
        self.hits += [(place, what, n) for what, n in found if n]

    def file(self, place, data):
        """A file or a ZIP member with all that is inside it."""
        self.piece(place + " (its name)", place.encode("utf-8"), True)
        if data[:4] == b"%PDF":
            streams = pdf_streams(data)
            raw = blank(data, [(a, b) for _, a, b in streams])
            self.piece(place, raw, False)
            for k, (body, _, _) in enumerate(streams):
                self.piece("%s, stream %d" % (place, k), body, False)
                self.piece("%s, strings of stream %d" % (place, k), pdf_strings(body), False)
            self.piece(place + ", strings of its objects", pdf_strings(raw), False)
            text = pdf_text(data)
            self.piece(place + ", page text", text, True)
            self.count["PDF streams"] += len(streams)
            self.count["PDF text characters"] += len(text.decode("utf-8"))
        elif data[:2] == b"PK":
            self.zip(place, data)
        elif data[:4] == b"\x89PNG":
            self.piece(place, data, False)
            for body in png_text(data):
                self.piece(place + ", text block", body, True)
        else:
            self.piece(place, data, b"\0" not in data or data[:2] in (b"\xff\xfe", b"\xfe\xff"))

    def zip(self, place, data):
        z = zipfile.ZipFile(io.BytesIO(data))
        packed = []
        for i in z.infolist():
            o = i.header_offset
            if data[o:o + 4] != b"PK\x03\x04" or i.file_size > BLOCK:
                raise ValueError("a member without a header, or too large")
            start = o + 30 + sum(struct.unpack("<HH", data[o + 26:o + 30]))
            packed.append((start, start + i.compress_size))
        self.piece(place, blank(data, packed), False)
        self.piece(place + " (its comment)", z.comment, True)
        for i in z.infolist():
            self.piece("%s/%s (extra field)" % (place, i.filename), i.extra + i.comment, False)
            self.count["ZIP members"] += 1
            self.file("%s/%s" % (place, i.filename), z.read(i))


def files_of(paths):
    """[(path, the name to print)], folders with all that is in them. OSError if one does not exist."""
    out = []
    for p in paths:
        if os.path.isdir(p):
            base = os.path.dirname(os.path.abspath(p))
            for folder, _, names in os.walk(p):
                out += [(os.path.join(folder, n), os.path.relpath(os.path.join(folder, n), base).replace(os.sep, "/")) for n in sorted(names)]
        elif os.path.isfile(p):
            out.append((p, os.path.basename(p)))
        else:
            raise OSError("not there")
    return out


def main(more):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")   # a redirected output cannot print every letter
    path = os.environ.get("LEAK_SCAN_SECRETS")
    if not path:
        print("REFUSED: LEAK_SCAN_SECRETS is not set. It must name the secrets file, which is not in the repository")
        return 2
    try:
        secrets = Secrets(path)
    except SecretsFileError as exc:
        print("REFUSED: the secrets file is malformed: %s" % exc)
        return 2
    except OSError:
        print("REFUSED: the secrets file named by LEAK_SCAN_SECRETS cannot be read")
        return 2
    if not secrets.line:
        print("REFUSED: no digest in the secrets file")
        return 2
    folders = [p for p in (RC.FABRICATION, RC.ASSEMBLY) if os.path.isdir(p)]
    try:
        files = files_of(folders + list(more))
    except OSError:
        print("REFUSED: a file or folder named on the command line does not exist")
        return 2
    if not files:
        print("REFUSED: nothing to scan: fabrication/ and assembly/ hold no file, and none was named")
        return 2
    lack = [os.path.basename(p) for p in (RC.FABRICATION, RC.ASSEMBLY) if p not in folders or not os.listdir(p)]
    scan = Scan(secrets)
    for path, name in files:
        try:
            with open(path, "rb") as handle:
                scan.file(name, handle.read())
        except Exception as exc:                          # its type only: the text may quote the file
            print("REFUSED: cannot scan %s (%s): the scan is not complete" % (secrets.mask(name), type(exc).__name__))
            return 2
    print("%d digests, words of %d to %d characters" % (len(secrets.line), secrets.windows[0], secrets.windows[-1]))
    print("%d files, %s" % (len(files), ", ".join("%d %s" % (n, k) for k, n in scan.count.items())))
    if lack:
        print("note: no release file in %s/" % "/ and ".join(lack))
    for place, what, n in scan.hits:
        print("HIT  %s: %s, %d times" % (secrets.mask(place), what, n))
    print("FAIL: %d hits" % len(scan.hits) if scan.hits else "PASS: nothing found")
    return 1 if scan.hits else 0


if __name__ == "__main__":
    try:
        code = main(sys.argv[1:])
    except (Exception, KeyboardInterrupt) as exc:         # no traceback: it shows local paths and may quote a name
        print("REFUSED: internal error (%s): the scan is not complete" % type(exc).__name__)
        code = 2
    sys.exit(code)

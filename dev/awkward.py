"""Writes a folder of awkward files, always the same ones: awkward.py FOLDER"""
import os
import random
import sys

folder = sys.argv[1]
rng = random.Random(1547)
MIB = 1 << 20

files = {
    "empty.txt": b"",
    "one-byte.bin": b"\xff",
    "one-letter.txt": b"x",
    "nul.bin": b"\0",
    "exactly-1mib.bin": rng.randbytes(MIB),
    "1mib-and-1.bin": rng.randbytes(MIB + 1),
    "20mb.bin": rng.randbytes(20_000_000),
    "long-text.txt": b'line "# of $text \\ {x}\n' * 400_000,
    "repeats.bin": b"\xfe\0\"\\" * 300_000,
    "every-byte.bin": bytes(range(256)) * 3,
    "quotes.txt": b'"#"##"###"####" $x ${y} $$ \\ \\n \\u{41} """ r#"a"# \'',
    "ends-in-quote.txt": b'say "',
    "ends-in-hash.txt": b'"#',
    "crlf.txt": b"a\r\nb\rc\n\r\n",
    "bom.txt": b"\xef\xbb\xbfhello",
    "invalid.txt": b"ok \xc3\x28 \xed\xa0\x80 \xf5",
    "control.txt": bytes(range(1, 32)) + b"\x7f",
    "bidi.txt": "\u202eabc\u2028\u2029\u200b\U0001f600e\u0301".encode(),
    # Names.
    "1.txt": b"digit",
    "fn": b"keyword",
    "self.txt": b"keyword",
    "namespace": b"keyword",
    "test": b"keyword",
    "a b.txt": b"space",
    "a_b.txt": b"clash",
    "a-b.txt": b"clash",
    "\u00e9.txt": b"unicode",
    "\u65e5\u672c.txt": b"unicode only",
    '"#.txt': b"quote",
    "back\\slash`tick.txt": b"backslash",
    "new\nline.txt": b"control",
    "$x ${y}.txt": b"dollar",
    "\u202egpj.txt": b"bidi",
    "n" * 250 + ".txt": b"long",
    "deep/er/est/file.css": b"p { }\n" * 1000,
    ".hidden": b"must not be embedded",
}

# Files with the same contents as another: `gen` stores them once.
files["copies/empty.css"] = files["empty.txt"]
files["copies/quotes.css"] = files["quotes.txt"]
files["copies/1mib-and-1.dat"] = files["1mib-and-1.bin"]
files["copies/repeats.png"] = files["repeats.bin"]
# These sort just before and after the folder `copies/`, and aren't in it.
files["copies-old/x.txt"] = b"before the folder"
files["copies.txt"] = b"before the folder too"
files["copies0.txt"] = b"after the folder"

for name, data in files.items():
    path = os.path.join(folder, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as out:
        out.write(data)
print(len(files) - 1)

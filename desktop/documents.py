"""Read bounded Office samples locally. No macros, links or document text are saved."""

import hashlib
import re
import unicodedata
import zipfile
from pathlib import PurePosixPath
from xml.etree import ElementTree as ET

WORD = {".docx", ".docm", ".dotx", ".dotm"}
EXCEL = {".xlsx", ".xlsm", ".xltx", ".xltm"}
LIMIT = 3 * 1024 * 1024


def family(path):
    suffix = PurePosixPath(path).suffix.lower()
    return "word" if suffix in WORD else "excel" if suffix in EXCEL else ""


def owner_names(path):
    folder, _, name = path.rpartition("/")
    group = family(path)
    if not group:
        return ()
    # Word can replace the first one or two letters with ~$.
    return tuple(
        (folder + "/" if folder else "") + "~$" + name[cut:]
        for cut in (range(3) if group == "word" else [0])
        if len(name) > cut + 5
    )


def pieces(book, group):
    budget = LIMIT

    def part(path):
        nonlocal budget
        info = book.getinfo(path)
        if (
            info.file_size > budget
            or info.compress_type not in (0, 8)
            or info.flag_bits & 1
        ):
            raise ValueError("Skipped XML part")
        budget -= info.file_size
        data = book.read(info)
        if b"\0" in data or b"<!" in data:
            raise ValueError("Unsupported XML declarations")
        return ET.fromstring(data)

    def text(node):
        return "".join(
            t.text or "" for t in node.iter() if t.tag.rsplit("}", 1)[-1] == "t"
        )

    if group == "word":
        for paragraph in part("word/document.xml").iterfind(".//{*}p"):
            yield text(paragraph)
    else:
        shared = []
        names = book.namelist()
        if "xl/sharedStrings.xml" in names:
            shared = [text(si) for si in part("xl/sharedStrings.xml").findall("{*}si")]
        for name in sorted(
            n for n in names if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n)
        )[:8]:
            for cell in part(name).iterfind(".//{*}c"):
                value = cell.findtext("{*}v", "")
                if cell.get("t") == "s":
                    if (
                        not value.isdigit()
                        or len(value) > 8
                        or int(value) >= len(shared)
                    ):
                        continue
                    value = shared[int(value)]
                elif cell.get("t") == "inlineStr":
                    value = text(cell)
                if value:
                    yield name + ":" + cell.get("r", "") + "=" + value


def features(stream, path, salt):
    group = family(path)
    if not group:
        return []
    # Bound both the ZIP directory and the decompressed content. Reject huge,
    # encrypted, malformed or unsupported documents without failing the scan.
    try:
        length = stream.seek(0, 2)
        if length > 64 * 1024 * 1024 or length < 22:
            return []
        stream.seek(-22, 2)
        footer = stream.read(22)
        if (
            footer[:4] != b"PK\x05\x06"
            or int.from_bytes(footer[10:12], "little") > 3000
            or int.from_bytes(footer[12:16], "little") > 512 * 1024
        ):
            return []
        stream.seek(0)
        items = set()
        with zipfile.ZipFile(stream) as archive:
            for value in pieces(archive, group):
                line = " ".join(unicodedata.normalize("NFC", value).split())
                if not line:
                    continue
                items.add(
                    hashlib.blake2s(
                        line.encode("utf8"), key=salt, digest_size=12
                    ).hexdigest()
                )
                if len(items) >= 192:
                    break
        return sorted(items)
    except (
        ValueError,
        KeyError,
        RuntimeError,
        OSError,
        EOFError,
        IndexError,
        ET.ParseError,
        zipfile.BadZipFile,
        LookupError,
        OverflowError,
        NotImplementedError,
    ):
        return []
    except Exception:
        # A failed optional parser may only reduce the available evidence.
        return []


def match(a, b):
    if not a or not b:
        return False
    overlap = len(set(a).intersection(b))
    return overlap >= 3 and 2 * overlap / (len(a) + len(b)) >= 0.70

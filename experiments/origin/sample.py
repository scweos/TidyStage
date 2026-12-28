"""Build two plausible histories using the same final DOCX bytes. Standard library."""

import base64
import io
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from origin import Session, trace

NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
TYPE = (
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"
)
TYPES = (
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
    '<Default Extension="xml" ContentType="application/xml"/>'
    f'<Override PartName="/word/document.xml" ContentType="{TYPE}"/></Types>'
)
RELS = (
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
    'Target="word/document.xml"/></Relationships>'
)
NAMES = [
    "Course plan.docx",
    "Lab copy.docx",
    "Revised schedule.docx",
    "Friday handout.docx",
]


def pack(parts):
    target = io.BytesIO()
    with zipfile.ZipFile(target, "w") as z:
        for name, value in parts.items():
            z.writestr(zipfile.ZipInfo(name), value)
    return target.getvalue()


def fixture():
    lines = [
        "OPTICS LAB",
        "Friday session",
        "Room 204",
        "09:00",
        "Bring a lab notebook.",
    ]
    body = ""
    for i, text in enumerate(lines):
        attrs = (
            '<w:b/><w:color w:val="215EDD"/><w:sz w:val="32"/>'
            if i == 0
            else '<w:sz w:val="24"/>'
        )
        body += f"<w:p><w:r><w:rPr>{attrs}</w:rPr><w:t>{text}</w:t></w:r></w:p>"
    content = (
        f'<w:document xmlns:w="{NS}"><w:body>{body}<w:sectPr/></w:body></w:document>'
    )
    return pack(
        {
            "[Content_Types].xml": TYPES,
            "_rels/.rels": RELS,
            "word/document.xml": content,
        }
    )


def change(data, old, new):
    # For these generated samples only. Not a general-purpose Word editor.
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        parts = {path: z.read(path) for path in z.namelist()}
    xml = parts["word/document.xml"]
    if xml.count(old) != 1:
        raise ValueError("Unexpected fixture")
    parts["word/document.xml"] = xml.replace(old, new)
    return pack(parts)


def read_lines(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    return [node.text for node in root.iter("{" + NS + "}t")]


def generate(path, branch):
    s = Session(path)
    first = s.create(NAMES[0], original=fixture())
    copy = s.create(NAMES[1], parent=first)
    edit = s.create(
        NAMES[2],
        parent=(copy if branch == "A" else first),
        transform=lambda b: change(b, b"Room 204", b"Room 206"),
    )
    last = s.create(
        NAMES[3], parent=edit, transform=lambda b: change(b, b"09:00", b"10:00")
    )
    trail = trace(s.records, s.contents(), s.verify(), last)
    assert trail == (
        [last, edit, copy, first] if branch == "A" else [last, edit, first]
    )
    return s


def scenarios(folder):
    a, b = generate(Path(folder) / "A", "A"), generate(Path(folder) / "B", "B")
    assert list(a.contents().values()) == list(b.contents().values())
    files = [
        {"body": base64.b64encode(raw).decode(), "lines": read_lines(raw)}
        for raw in a.contents().values()
    ]
    return {"files": files, "histories": {"A": a.records, "B": b.records}}

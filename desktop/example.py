"""An isolated three-document exercise. All changes go through the actual observer."""

import shutil
from zipfile import ZipFile


def exercise(tracker):
    root = tracker.root
    syllabus = root / "Course plan.docx"
    copy = root / "Lab copy.docx"
    final = root / "Revised schedule.docx"

    def document(path, room):
        with ZipFile(path, "x") as doc:
            doc.writestr(
                "[Content_Types].xml",
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>',
            )
            doc.writestr(
                "_rels/.rels",
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="id1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>',
            )
            text = "".join(
                "<w:p><w:r><w:t>" + line + "</w:t></w:r></w:p>"
                for line in (
                    "Optics lab",
                    "Friday session",
                    room,
                    "09:00",
                    "Bring a notebook.",
                )
            )
            doc.writestr(
                "word/document.xml",
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
                + text
                + "<w:sectPr/></w:body></w:document>",
            )

    document(syllabus, "Room 204")
    tracker.start(markers=True, background=False)
    shutil.copy2(syllabus, copy)
    if tracker.markers:
        if __package__:
            from . import macids
        else:
            import macids
        with syllabus.open("rb") as src, copy.open("rb") as dst:
            token = macids.read(src.fileno())
            if token and not macids.read(dst.fileno()):
                macids.write(dst.fileno(), "", token)
    lock = root / "~$b copy.docx"
    lock.touch()
    tracker.scan()
    lock.unlink()
    document(final, "Room 206")
    lock = root / "~$vised schedule.docx"
    lock.touch()
    tracker.scan()
    lock.unlink()
    tracker.pause()

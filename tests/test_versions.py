"""No user data. Tests use a new private application store and generated documents."""

import io
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from desktop.documents import features
from desktop.worker import Session, Problem, ignored
from desktop.versions import Versions, HistoryError, MAC, matches_handle, stamp

if MAC:
    from desktop import macids


def word(room, seed="A"):
    with io.BytesIO() as out:
        with ZipFile(out, "w") as z:
            lines = [
                seed + " seminar",
                seed + " optics",
                seed + " 09:00",
                seed + " Friday",
                str(room),
            ]
            xml = (
                '<w:document xmlns:w="urn:word"><w:body>'
                + "".join("<w:p><w:r><w:t>" + s + "</w:t></w:r></w:p>" for s in lines)
                + "</w:body></w:document>"
            )
            z.writestr("word/document.xml", xml)
        return out.getvalue()


def excel(room, shared):
    with io.BytesIO() as out:
        with ZipFile(out, "w") as z:
            if shared:
                z.writestr("xl/sharedStrings.xml", "<sst><si><t>Class</t></si></sst>")
            cells = (
                '<c t="s" r="A1"><v>0</v></c>'
                if shared
                else '<c t="inlineStr" r="A1"><is><t>Class</t></is></c>'
            )
            for i, n in enumerate((1, 2, 3, room)):
                cells += f'<c r="B{i + 1}"><v>{n}</v></c>'
            z.writestr(
                "xl/worksheets/sheet1.xml",
                "<worksheet><sheetData><row>"
                + cells
                + "</row></sheetData></worksheet>",
            )
        return out.getvalue()


class HistoryTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name).resolve()
        self.folder = base / "Office"
        self.folder.mkdir()
        self.store = base / "Store"
        self.t = Versions(self.folder, ignored, self.store)
        self.addCleanup(self.t.close)

    def put(self, name, data):
        p = self.folder / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        return p

    def path(self, name):
        v = self.t.view(search=name)
        return [(e["path"], e["kind"]) for e in v["trail"]]

    def test_no_writes_without_opt_in(self):
        self.put("a.txt", b"data")
        s = Session(self.store)
        self.addCleanup(s.close)
        s.select(self.folder)
        s.command(dict(op="versionView", folder=str(self.folder)))
        with self.assertRaises(Problem):
            s.command(dict(op="versionStart", folder=str(self.folder)))
        self.assertFalse(self.store.exists())

    def test_baseline_and_ambiguous_copy(self):
        self.put("a", b"123")
        self.put("b", b"123")
        self.t.start(background=False)
        self.assertTrue(all(e["kind"] == "first" for e in self.t.log.values()))
        self.put("other/file.txt", b"123")
        self.t.scan()
        self.assertEqual(self.path("other/"), [("other/file.txt", "ambiguous")])
        self.assertEqual(
            set(self.t.view(search="other/")["trail"][0]["others"]), {"a", "b"}
        )

    def test_duplicate_no_proof(self):
        self.put("a", b"123")
        self.t.start(background=False)
        self.put("b", b"123")
        self.t.scan()
        self.assertTrue(self.t.view(search="b")["possible"])
        self.assertEqual(self.path("b"), [("b", "same"), ("a", "first")])

    def test_rename_edit_delete(self):
        p = self.put("Plan.md", b"1")
        self.t.start(background=False)
        new = p.rename(self.folder / "Another.md")
        self.t.scan()
        new.write_bytes(b"2")
        self.t.scan()
        self.assertEqual(
            [k for _, k in self.path("Another")], ["edit", "rename", "first"]
        )
        new.unlink()
        self.t.scan()
        self.assertEqual(self.t.view()["total"], 0)
        self.assertEqual(len(self.t.log), 3)

    def test_save_as_with_two_identical_candidates(self):
        for name in ["Source.docx", "Second.docx"]:
            self.put(name, word(204))
        lock = self.put("~$cond.docx", b"")
        self.t.start(background=False)
        lock.unlink()
        self.put("~$vised.docx", b"")
        self.put("Revised.docx", word(206))
        self.t.scan()
        self.assertEqual(
            self.path("Revised"), [("Revised.docx", "office"), ("Second.docx", "first")]
        )
        self.assertTrue(self.t.view(search="Revised")["possible"])
        self.assertEqual(len(self.t.active), 3)

    def test_word_retained_lock(self):
        self.put("Course.docx", word(101))
        self.put("~$urse.docx", b"")
        self.t.start(background=False)
        self.put("New.docx", word(201))
        self.put("~$New.docx", b"")
        self.t.scan()
        self.assertEqual(self.path("New")[0][1], "open")

    def test_excel_shared_strings(self):
        self.put("A.xlsx", excel(204, False))
        self.put("B.xlsx", excel(101, False))
        lock = self.put("~$A.xlsx", b"")
        self.t.start(background=False)
        lock.unlink()
        self.put("C.xlsx", excel(305, True))
        self.put("~$C.xlsx", b"")
        self.t.scan()
        self.assertEqual(
            self.path("C.xlsx"), [("C.xlsx", "office"), ("A.xlsx", "first")]
        )
        self.assertTrue(self.t.view(search="C.xlsx")["possible"])

    def test_intermediate_empty_word_file(self):
        self.put("Plan.docx", word(104))
        self.t.start(background=False)
        self.put("Empty.docx", b"")
        self.t.scan()
        self.assertEqual(len(self.t.log), 1)
        self.put("Empty.docx", word(105))
        self.t.scan()
        self.assertEqual(self.path("Empty")[0][1], "content")

    def test_unknown_content_and_reused_name(self):
        p = self.put("Same.docx", word(204))
        self.t.start(background=False)
        tmp = self.put("Other.docx", word(310, "B"))
        os.replace(tmp, p)
        self.t.scan()
        self.assertEqual(self.path("Same"), [("Same.docx", "replaced")])

    def test_archive_limits(self):
        for body in [
            b"broken",
            b"<!DOCTYPE data><data/>",
            b"<x>" + b" " * 3200000 + b"</x>",
        ]:
            data = io.BytesIO()
            with ZipFile(data, "w") as z:
                z.writestr("word/document.xml", body)
            self.assertEqual(features(data, "x.docx", b"secret"), [])

    def test_private_store_pause_reopen_clear(self):
        self.put("a.docx", word(240, "PRIVATE-LINE"))
        self.t.start(background=False)
        first = self.t.view()["trail"][0]["id"]
        self.t.pause()
        self.t.close()
        self.assertEqual(Versions.last(self.store), self.folder)
        self.assertNotIn(
            b"PRIVATE-LINE", next(self.store.glob("*.sqlite3")).read_bytes()
        )
        t = Versions(self.folder, ignored, self.store)
        self.addCleanup(t.close)
        self.assertTrue(t.connect())
        self.assertFalse(t.enabled)
        self.assertEqual(t.view()["trail"][0]["id"], first)
        t.clear()
        self.assertFalse(Versions.last(self.store))
        self.assertEqual(
            (self.folder / "a.docx").read_bytes(), word(240, "PRIVATE-LINE")
        )

    def test_reject_stale_folder(self):
        self.t.start(background=False)
        self.folder.rename(self.folder.parent / "moved")
        self.folder.mkdir()
        self.assertIsNone(Versions.last(self.store))
        with self.assertRaises(HistoryError):
            self.t.scan()

    def test_tamper_stops(self):
        self.put("test", b"original")
        self.t.start(background=False)
        with self.t.connection:
            self.t.connection.execute("UPDATE events SET body='{}'")
        t = Versions(self.folder, ignored, self.store)
        self.addCleanup(t.close)
        with self.assertRaises(HistoryError):
            t.connect()

    def test_exclusions(self):
        f = self.put("normal", b"x")
        self.put("OneDrive/docs.docx", word(120))
        self.put(".tidystage/held/x", b"x")
        self.put("project/.git/HEAD", b"x")
        self.put("App.app/sub", b"x")
        self.put("~$account.docx", b"x")
        if os.name != "nt":
            (self.folder / "shortcut").symlink_to(f)
            os.link(f, self.folder / "another")
        self.t.start(background=False)
        self.assertEqual(set(self.t.active), {"normal"} if os.name == "nt" else set())

    def test_windows_path_and_handle_may_report_different_ctime(self):
        metadata = self.put("report.txt", b"notes").lstat()
        expected = stamp(metadata)
        expected[4] += 123456789
        with patch("desktop.versions.sys.platform", "win32"):
            self.assertTrue(matches_handle(metadata, expected))
            for index in (0, 1, 2, 3, 5):
                changed = expected.copy()
                changed[index] += 1
                self.assertFalse(matches_handle(metadata, changed))
        with patch("desktop.versions.sys.platform", "darwin"):
            self.assertFalse(matches_handle(metadata, expected))

    def test_incremental_and_filter(self):
        for n in range(67):
            self.put(f"Name{n:02}.txt", str(n).encode())
        self.t.start(background=False)
        with patch.object(
            self.t, "read", side_effect=AssertionError("unchanged files read")
        ):
            self.t.scan()
        self.assertEqual(len(self.t.view(offset=60)["items"]), 7)
        self.assertEqual(len(self.t.view(search="name03")["items"]), 1)

    def test_integration(self):
        s = Session(self.store)
        self.addCleanup(s.close)
        s.command(dict(op="versionSample"))
        v = s.command(dict(op="versionView", folder="", search="Revised"))["view"]
        self.assertEqual(
            [x["path"] for x in v["trail"]],
            ["Revised schedule.docx", "Lab copy.docx", "Course plan.docx"],
        )
        self.assertTrue(v["possible"])
        self.assertFalse(self.store.exists())

    def test_folder_switch_preserves_capture(self):
        s = Session(self.store)
        self.addCleanup(s.close)
        s.select(self.folder)
        s.command(dict(op="versionStart", folder=str(self.folder), confirmed=True))
        t = s.tracker
        other = self.folder.parent / "Other"
        other.mkdir()
        s.select(other)
        self.assertTrue(t.thread.is_alive())
        self.assertFalse(s.tracker.enabled)
        self.assertTrue(
            s.command(dict(op="versionView", folder=str(self.folder)))["ignore"]
        )

    @unittest.skipUnless(MAC, "Finder IDs require macOS")
    def test_copy_id_finder(self):
        a = self.put("A", b"same")
        b = self.put("B", b"same")
        self.t.start(markers=True, background=False)
        c = self.put("Copy", b"same")
        with b.open("rb") as src, c.open("rb") as dst:
            self.assertTrue(macids.write(dst.fileno(), "", macids.read(src.fileno())))
        self.t.scan()
        self.assertEqual(self.path("Copy"), [("Copy", "copy"), ("B", "first")])
        self.assertFalse(self.t.view(search="Copy")["possible"])
        self.assertEqual(self.t.clear(), 0)
        for p in [a, b, c]:
            with p.open("rb") as f:
                self.assertEqual(macids.read(f.fileno()), "")
            self.assertEqual(p.read_bytes(), b"same")

    @unittest.skipUnless(MAC, "Finder IDs require macOS")
    def test_default_does_not_tag(self):
        a = self.put("a", b"test")
        self.t.start(background=False)
        with a.open("rb") as f:
            self.assertEqual(macids.read(f.fileno()), "")

    def test_reveal_only_valid_live_file(self):
        f = self.put("Today.docx", word(204))
        self.t.start(background=False)
        event = self.t.view()["trail"][0]
        self.assertEqual(self.t.locate(event["id"]), str(f))
        with self.assertRaises(HistoryError):
            self.t.locate("../outside")
        f.write_bytes(b"changed")
        with self.assertRaises(ValueError):
            self.t.locate(event["id"])
        self.t.pause()
        with self.assertRaises(HistoryError):
            self.t.locate(event["id"])

    def test_automatic_resume_and_background_capture(self):
        self.put("Course.docx", word(304))
        self.t.start(background=False)
        self.t.close()
        s = Session(self.store)
        self.addCleanup(s.close)
        result = s.command({"op": "resumeVersions"})
        self.assertTrue(result["recording"])

        def wait(predicate):
            end = time.monotonic() + 6
            while time.monotonic() < end:
                if predicate():
                    return
                time.sleep(0.06)
            self.fail("observer timeout")

        t = s.tracker
        wait(lambda: not t.loading)
        self.put("~$urse.docx", b"")
        t.pulse.set()
        wait(lambda: "Course.docx" in t.owners)
        self.put("After.docx", b"")
        t.pulse.set()
        wait(lambda: t.skipped > 0)
        self.put("After.docx", word(306))
        (self.folder / "~$urse.docx").unlink()
        self.put("~$After.docx", b"")
        t.pulse.set()
        wait(lambda: "After.docx" in t.active)
        self.assertEqual(len(t.log), 2)
        self.assertEqual(t.view(search="After")["trail"][0]["kind"], "office")
        t.pause()
        self.put("Later.txt", b"new")
        self.assertFalse(t.enabled)
        self.assertNotIn("Later.txt", t.active)

"""Synthetic fixtures only. Never scan the user's workspace."""

import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from desktop.worker import Problem, Session, Stop, allowed, issue, run
from escape_file_tools import journal
from escape_file_tools.utils import Refuse, watch


class DesktopTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.session = Session()
        self.addCleanup(self.session.close)
        self.session.select(self.root)

    def put(self, name, body=b"abc"):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(body)
        return p

    def preview(self, action="dedup", **opts):
        return self.session.command(
            dict(op="preview", settings=dict(action=action, **opts))
        )["plan"]

    def apply(self, plan, subset=None, **opts):
        msg = dict(
            op="apply",
            id=plan["plan_id"],
            confirmed=True,
            indexes=list(range(plan["changes"])) if subset is None else subset,
        )
        msg.update(opts)
        return self.session.command(msg)

    def test_full_demo(self):
        self.session.select()
        plan = self.preview(recursive=True)
        self.assertEqual(plan["changes"], 2)
        self.assertEqual(self.apply(plan)["batches"], 1)
        self.assertTrue(self.apply(self.preview("undo"))["verified"])

    def test_choice_then_partial_apply(self):
        for name in ["A", "B", "C"]:
            self.put(name)
        plan = self.preview()
        alternate = self.session.command(dict(op="keep", id=plan["plan_id"], index=0))[
            "plan"
        ]
        self.assertEqual(alternate["moves"][0]["keep"], "B")
        self.apply(alternate, [0])
        self.assertTrue((self.root / "B").exists() and (self.root / "C").exists())
        self.assertFalse((self.root / "A").exists())
        self.apply(self.preview("undo"))
        self.assertEqual((self.root / "A").read_bytes(), b"abc")

    def test_persist_across_windows(self):
        self.put("原稿/課程表.TXT")
        self.apply(self.preview("organize", recursive=True))
        fresh = Session()
        self.assertEqual(fresh.select(self.root)["batches"], 1)
        self.session = fresh
        self.apply(self.preview("undo"))
        self.assertEqual((self.root / "原稿/課程表.TXT").read_bytes(), b"abc")

    def test_scope_guards(self):
        for p in [
            Path.home(),
            self.root.parent.parent.anchor,
            self.root / "one.app",
            self.root / "OneDrive",
            self.root / ".tidystage",
            self.root / "CloudStorage",
        ]:
            p = Path(p)
            if self.root in p.parents:
                p.mkdir(exist_ok=True)
            with self.assertRaises(Problem):
                allowed(p)

    def test_skip_hidden_packages_and_repository(self):
        for name in [
            ".hidden",
            "x.photoslibrary/file.jpg",
            "tool.app/foo",
            "subdir/.git/refs",
            "subdir/app.py",
            "visible.txt",
        ]:
            self.put(name)
        self.assertEqual(self.preview("organize", recursive=True)["files"], 1)
        self.put(".git/HEAD")
        with self.assertRaises(Problem):
            allowed(self.root)

    def test_cleanup_skips_nested_sync_folders_and_owner_files(self):
        for name in (
            "OneDrive - Campus",
            "CloudStorage",
            "Dropbox",
            "Mobile Documents",
            "iCloud Drive",
            "GoogleDrive-school",
        ):
            self.put(name + "/class.txt")
        self.put("agenda.docx")
        self.put("~$enda.docx")
        self.put("scores.xlsx")
        self.put("~$scores.xlsx")
        self.put("local.txt")
        for action in ("organize", "rename", "dedup"):
            result = self.preview(action, recursive=True)
            self.assertEqual((result["files"], result["skipped"]), (1, 10))

    def test_new_word_owner_invalidates_review(self):
        self.put("Agenda.docx")
        self.put("Copy.docx")
        plan = self.preview()
        self.put("~$enda.docx")
        with self.assertRaisesRegex(Problem, "stale"):
            self.apply(plan)
        self.assertFalse((self.root / ".tidystage").exists())
        self.assertTrue((self.root / "Copy.docx").is_file())

    def test_preview_does_not_create_state(self):
        self.put("a")
        self.put("b")
        self.preview()
        self.assertEqual({p.name for p in self.root.iterdir()}, {"a", "b"})

    def test_user_confirmation_is_required(self):
        self.put("notes.txt")
        with self.assertRaises(Problem):
            self.apply(self.preview("organize"), confirmed=False)
        self.assertTrue((self.root / "notes.txt").is_file())

    def test_no_out_of_range_or_repeated_rows(self):
        self.put("file.pdf")
        for selection in [[], [-1], [True], [0, 0], [1], ["0"]]:
            with self.assertRaises(Problem):
                self.apply(self.preview("organize"), selection)

    def test_rename_works_with_taiwanese_names(self):
        self.put("光學實驗/教室.txt")
        self.apply(
            self.preview(
                "rename", recursive=True, prefix="課務_", start=4, suffix="_附檔"
            )
        )
        self.assertTrue((self.root / "光學實驗/課務_0004_附檔.txt").exists())

    def test_rename_rejects_relative_and_absolute_names(self):
        self.put("old.txt")
        for bad in ["../", "C:\\", "*", "|", "/opt"]:
            with self.assertRaises(Problem):
                self.preview("rename", prefix=bad)

    def test_modified_plan_stops(self):
        self.put("a")
        self.put("b")
        before = self.preview()
        self.put("a", b"xyz")
        with self.assertRaises(Problem):
            self.apply(before)
        self.assertTrue((self.root / "b").exists())

    def test_replay_stops(self):
        self.put("data.txt")
        task = self.preview("organize")
        self.apply(task)
        with self.assertRaises(Problem):
            self.apply(task)

    def test_partial_undo_stops(self):
        self.put("a.csv")
        self.put("b.csv")
        self.apply(self.preview("organize"))
        with self.assertRaises(Problem):
            self.apply(self.preview("undo"), [1])
        self.assertTrue((self.root / "csv/b.csv").exists())

    def test_cancel_hashing_without_writing(self):
        self.put("a")
        self.put("b")

        def cancel(phase, *args):
            if phase == "read":
                raise Stop()

        token = watch.set(cancel)
        try:
            with self.assertRaises(Stop):
                self.preview()
        finally:
            watch.reset(token)
        self.assertFalse((self.root / ".tidystage").exists())

    def test_interruption_requires_recovery(self):
        self.put("report.csv")
        with patch.object(journal, "relocate", side_effect=OSError("offline")):
            with self.assertRaises(Refuse):
                self.apply(self.preview("organize"))
        with self.assertRaises(Problem):
            self.preview("rename")
        self.assertEqual(self.apply(self.preview("undo"))["batches"], 0)

    def test_original_path_protected(self):
        self.put("a.txt")
        self.apply(self.preview("organize"))
        self.put("a.txt", b"new")
        with self.assertRaises(Refuse) as result:
            self.preview("undo")
        self.assertEqual(issue(result.exception), "occupied")
        self.assertEqual((self.root / "a.txt").read_bytes(), b"new")

    def test_ui_cannot_supply_root_or_move_targets(self):
        self.put("only.txt")
        with self.assertRaises(Problem):
            self.session.command(dict(op="select", folder="/"))
        plan = self.preview("organize")
        self.apply(plan, target="../outside")
        self.assertTrue((self.root / "txt/only.txt").exists())

    def test_wire_protocol(self):
        msgs = []
        commands = [
            b'Q{"op":"hello"}',
            b'Q{"op":"sample"}',
            b'Q{"op":"preview","settings":{"action":"dedup","recursive":true}}',
        ]
        run(io.BytesIO(b"\n".join(commands)), msgs.append)
        self.assertTrue(msgs[1]["sample"])
        self.assertEqual(msgs[-1]["plan"]["changes"], 2)
        self.assertNotIn("TidyStage-demo-", json.dumps([msgs[1]["folder"]]))

    def test_safe_error_on_bad_request(self):
        msgs = []
        run(io.BytesIO(b'Q{"op":"bad","path":"sensitive.txt"}\n'), msgs.append)
        self.assertEqual(msgs[0]["kind"], "error")
        self.assertNotIn("sensitive.txt", json.dumps(msgs))

    def test_renaming_hostile_display_names(self):
        self.put("hello & 'draft'.txt")
        self.assertEqual(
            self.preview("rename")["moves"][0]["from"], "hello & 'draft'.txt"
        )

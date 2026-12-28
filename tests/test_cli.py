"""End-to-end checks on disposable directories. No external services."""
import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from escape_file_tools import cli, journal
from escape_file_tools.demo import SAMPLE, populate
from escape_file_tools.utils import Refuse, snapshot


class FileTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name).resolve() / "work"
        self.root.mkdir()

    def put(self, name, data=b"x"):
        path = self.root / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(data)
        return path

    def call(self, name, *args, expected=0):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            status = cli.main([name, str(self.root), *args])
        self.assertEqual(status, expected, err.getvalue())
        return err.getvalue() if expected else out.getvalue()

    def report(self, name, *args):
        return json.loads(self.call(name, *args, "--json"))

    def files(self):
        return {f.path: (self.root / f.path).read_bytes()
                for f in snapshot(self.root, True)[0]}

    def test_demo(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(cli.main(["demo"]), 0)
        self.assertIn("8/8", out.getvalue())

    def test_dry_runs_write_nothing(self):
        populate(self.root)
        before = self.files()
        for cmd in ("dedup", "organize", "rename", "undo"):
            self.assertEqual(self.report(cmd)["mode"], "preview")
            self.assertEqual(self.files(), before)
            self.assertFalse((self.root / ".tidystage").exists())

    def test_dedup_keep_order_and_counts(self):
        populate(self.root)
        r = self.report("dedup")
        self.assertEqual((r["files"], r["candidates_hashed"], r["groups"],
                          r["bytes_moved"]), (8, 5, 2, 57))
        self.assertEqual([m["keep"] for m in r["moves"]], ["agenda.txt", "rubric.csv"])

    def test_one_byte_change(self):
        populate(self.root)
        self.put("email/welcome.txt", SAMPLE["agenda.txt"].replace("204", "205").encode())
        r = self.report("dedup")
        self.assertEqual((r["groups"], r["candidates_hashed"], r["bytes_moved"]), (1, 5, 31))

    def test_empty_files(self):
        self.put("a", b"")
        self.put("b", b"")
        self.assertEqual(self.report("dedup")["changes"], 1)

    def test_skip_sync_and_office_inputs(self):
        for name in ("Dropbox/report.pdf", "OneDrive - Campus/notes", "record.icloud",
                     "Budget.xlsx", "~$Budget.xlsx", "~$st.docx", "List.docx", "ok.txt"):
            self.put(name)
        plan = self.report("dedup")
        self.assertEqual((plan["files"], plan["skipped"], plan["changes"]), (1, 7, 0))
        self.root /= "Dropbox"
        self.call("dedup", "--apply", expected=1)
        self.assertFalse((self.root / ".tidystage").exists())

    def test_extension_cannot_route_into_sync_folder(self):
        self.put("notes.dropbox")
        self.call("organize", "--apply", expected=1)
        self.assertTrue((self.root / "notes.dropbox").exists())

    def test_spans_multiple_chunks(self):
        body = b"a" * (1024 * 1024)
        self.put("a", body + b"x")
        self.put("b", body + b"y")
        self.assertEqual(self.report("dedup")["changes"], 0)

    def test_ignore_by_basename_or_path(self):
        populate(self.root)
        r = self.report("dedup", "--ignore", "email/*", "*_v2.csv")
        self.assertEqual((r["groups"], r["skipped"]), (0, 2))

    def test_recursion_defaults(self):
        populate(self.root)
        self.assertEqual(self.report("dedup", "--no-recursive")["files"], 5)
        for cmd in ("organize", "rename"):
            self.assertEqual(self.report(cmd)["files"], 5)
            self.assertEqual(self.report(cmd, "--recursive")["files"], 8)

    def test_hardlinks_excluded(self):
        a = self.put("a")
        os.link(a, self.root / "b")
        r = self.report("dedup")
        self.assertEqual((r["files"], r["skipped"]), (0, 2))

    def symlink(self, link, target, directory=False):
        try:
            (self.root / link).symlink_to(target, target_is_directory=directory)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(str(exc))

    def test_skip_links_directories_and_broken_links(self):
        a = self.put("dir/a")
        self.symlink("ref", a)
        self.symlink("tree", a.parent, True)
        self.symlink("broken", self.root / "gone")
        r = self.report("dedup")
        self.assertEqual((r["files"], r["skipped"]), (1, 3))

    def test_state_link_rejected(self):
        self.put("a")
        self.put("b")
        self.symlink(".tidystage", self.root.parent, True)
        self.call("dedup", "--apply", expected=1)
        self.assertFalse((self.root.parent / "held").exists())

    def test_output_parent_link_rejected(self):
        self.put("a.txt")
        self.symlink("txt", self.root.parent, True)
        self.call("organize", "--apply", expected=1)
        self.assertFalse((self.root.parent / "a.txt").exists())

    def test_unknown_link_as_input_root(self):
        self.symlink("alias", self.root.parent, True)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(cli.main(["dedup", str(self.root / "alias")]), 1)

    def test_unknown_directory(self):
        self.root.rmdir()
        self.call("dedup", expected=1)

    def test_conflicting_destinations_reserved(self):
        populate(self.root)
        r = self.report("organize", "--recursive")
        self.assertEqual(r["changes"], 7)
        dest = [m["to"] for m in r["moves"]]
        self.assertEqual(len(set(dest)), 7)
        self.assertIn("txt/agenda_1.txt", dest)
        self.assertIn("txt/agenda_2.txt", dest)
        self.assertIn("md/outline.MD", dest)
        self.assertIn("no_extension/README", dest)

    def test_casefolded_reservations(self):
        self.put("a/NOTE.txt")
        self.put("b/note.txt")
        dest = [m["to"] for m in self.report("organize", "--recursive")["moves"]]
        self.assertEqual(dest, ["txt/NOTE.txt", "txt/note_1.txt"])

    def test_organize_second_pass_is_empty(self):
        populate(self.root)
        self.call("organize", "--recursive", "--apply")
        self.assertEqual(self.report("organize", "--recursive")["changes"], 0)

    def test_already_named_is_noop(self):
        self.put("lab_0001.txt")
        self.assertEqual(self.report("rename", "--prefix", "lab_")["changes"], 0)

    def test_rename_preserves_folder_and_extension(self):
        self.put("文檔/範例.MD")
        r = self.report("rename", "--start", "0", "--pattern", "lab=unit",
                        "--prefix", "lab_", "--suffix", "_a", "--recursive")
        self.assertEqual(r["moves"][0]["to"], "文檔/unit_0000_a.MD")

    def test_date_and_replacement(self):
        self.put("old.txt")
        dest = self.report("rename", "--date", "--pattern", "0001=ok")["moves"][0]["to"]
        self.assertRegex(dest, r"^\d{8}_ok\.txt$")

    def test_invalid_rule_and_name(self):
        self.put("a.txt")
        for arg in [("--start", "-1"), ("--pattern", "x"), ("--pattern", "=y"),
                    ("--prefix", "../"), ("--suffix", "/dir"), ("--prefix", "D:")]:
            self.call("rename", *arg, "--apply", expected=1)
        self.assertEqual(self.files(), {"a.txt": b"x"})

    def test_summary_omits_identity(self):
        populate(self.root)
        r = self.report("dedup", "--summary")
        self.assertEqual(r["changes"], 2)
        for key in ("moves", "plan_id", "agenda", "sha256", str(self.root)):
            self.assertNotIn(key, str(r))

    def test_legacy_writes(self):
        self.put("a.txt")
        self.call("organize", "--no-dry-run")
        self.assertTrue((self.root / "txt/a.txt").exists())

    def test_legacy_delete_cannot_remove_files(self):
        self.put("a")
        self.put("b")
        self.call("dedup", "--delete", expected=1)
        self.assertEqual(len(self.files()), 2)

    def test_plan_check(self):
        self.put("a.txt")
        token = self.report("rename")["plan_id"]
        self.put("b.txt")
        self.call("rename", "--apply", "--expect", token, expected=1)
        self.assertFalse((self.root / ".tidystage").exists())
        new = self.report("rename")["plan_id"]
        self.call("rename", "--apply", "--expect", new)
        self.assertTrue((self.root / "0001.txt").exists())

    def test_dedup_undo(self):
        populate(self.root)
        before = self.files()
        self.call("dedup", "--apply")
        self.assertEqual(len(self.files()), 6)
        self.assertEqual(self.report("dedup")["groups"], 0)
        self.assertTrue((self.root / ".tidystage/held/email/welcome.txt").is_file())
        self.assertEqual(self.report("undo")["changes"], 2)
        self.call("undo", "--apply")
        self.assertEqual(self.files(), before)
        self.assertEqual(self.report("undo")["changes"], 0)

    def test_undo_stack(self):
        populate(self.root)
        original = self.files()
        self.call("organize", "--recursive", "--apply")
        middle = self.files()
        self.call("rename", "--prefix", "l_", "--recursive", "--apply")
        self.call("undo", "--apply")
        self.assertEqual(self.files(), middle)
        self.call("undo", "--apply")
        self.assertEqual(self.files(), original)

    def test_undo_does_not_overwrite_recreated_path(self):
        populate(self.root)
        self.call("dedup", "--apply")
        self.put("email/welcome.txt", b"changed")
        self.call("undo", "--apply", expected=1)
        self.assertEqual((self.root / "email/welcome.txt").read_bytes(), b"changed")
        self.assertFalse((self.root / "rubric_v2.csv").exists())

    def test_undo_rejects_edits(self):
        self.put("a.txt")
        self.call("organize", "--apply")
        self.put("txt/a.txt", b"y")
        self.call("undo", "--apply", expected=1)
        self.assertFalse((self.root / "a.txt").exists())

    def test_journal_scope(self):
        self.put("a.txt")
        self.call("organize", "--apply")
        entry = journal.history(self.root)[0]
        data = json.loads(entry.read_text())
        data["actions"][0]["from"] = "../outside.txt"
        entry.write_text(json.dumps(data))
        self.call("undo", "--apply", expected=1)
        self.assertFalse((self.root.parent / "outside.txt").exists())

    def test_interrupted_move(self):
        populate(self.root)
        before = self.files()
        real = journal.relocate
        count = []

        def interrupted(root, move):
            if count:
                raise OSError("simulated I/O failure")
            count.append(1)
            real(root, move)

        with patch.object(journal, "relocate", interrupted):
            self.call("dedup", "--apply", expected=1)
        self.assertEqual(self.report("undo")["changes"], 1)
        self.call("organize", "--apply", expected=1)
        self.call("undo", "--apply")
        self.assertEqual(self.files(), before)

    def test_unsupported_volume_stops(self):
        self.put("a.txt")
        with patch.object(journal.os, "link", side_effect=OSError("no link")):
            self.call("rename", "--apply", expected=1)
        self.assertEqual((self.root / "a.txt").read_bytes(), b"x")
        self.call("undo", "--apply")
        self.assertFalse(journal.history(self.root))

    def test_lock_prevents_concurrent_apply(self):
        self.put("a.txt")
        with journal.exclusive(self.root):
            self.call("rename", "--apply", expected=1)
        self.assertTrue((self.root / "a.txt").is_file())

    def test_changed_keep_before_stage(self):
        populate(self.root)
        args = cli.build_parser().parse_args(["dedup", str(self.root)])
        plan = cli.prepare(self.root, args)
        self.put("agenda.txt", b"edited")
        with self.assertRaises(Refuse):
            journal.apply(self.root, plan)
        self.assertEqual(len(self.files()), 8)

    def test_owner_created_after_preview_prevents_move(self):
        self.put("Agenda.docx")
        self.put("Copy.docx")
        args = cli.build_parser().parse_args(["dedup", str(self.root)])
        plan = cli.prepare(self.root, args)
        self.put("~$enda.docx")
        with self.assertRaisesRegex(Refuse, "Office"):
            journal.apply(self.root, plan)
        self.assertFalse(journal.history(self.root))
        self.assertTrue((self.root / "Copy.docx").is_file())

    def test_reserved_names(self):
        self.put(".git/HEAD")
        self.put(".tidystage/held/x")
        self.assertEqual(self.report("dedup")["files"], 0)


if __name__ == "__main__":
    unittest.main()

"""Exercise restart and background tracking against disposable folders only."""

import tempfile
import time
import unittest
from pathlib import Path

from desktop.worker import Session, Problem


class WatchListTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        base = Path(temporary.name).resolve()
        self.store = base / "Private"
        self.a = base / "Course"
        self.b = base / "Staff"
        for root in [self.a, self.b]:
            root.mkdir()
            (root / "Notes.txt").write_text("first")
        self.reopen()

    def reopen(self):
        if hasattr(self, "s"):
            self.s.close()
        self.s = Session(self.store)
        self.addCleanup(self.s.close)
        return self.s.command(dict(op="hello"))["watches"]

    def start(self, root):
        self.s.select(root)
        self.s.command(dict(op="versionStart", folder=str(root), confirmed=True))
        return self.s.tracker

    def test_two_observers_outlive_sample_and_restart(self):
        one, two = self.start(self.a), self.start(self.b)
        self.s.command(dict(op="sample"))
        self.assertTrue(one.thread.is_alive() and two.thread.is_alive())
        watches = self.reopen()
        self.assertEqual(len(watches), 2)
        self.assertTrue(all(w["active"] for w in watches))
        for root in [self.a, self.b]:
            (root / "Later.txt").write_text("new")
        self.s.wake()
        until = time.monotonic() + 6
        while time.monotonic() < until:
            if all("Later.txt" in t.active for t in self.s.pool.values()):
                break
            time.sleep(0.05)
        for t in self.s.pool.values():
            self.assertIn("Later.txt", t.active)
        self.s.close()
        self.assertFalse(one.thread or two.thread)

    def test_independent_pause_remove_and_reopen(self):
        one, two = self.start(self.a), self.start(self.b)
        self.s.command(dict(op="watchOpen", key=one.scope))
        self.assertIs(self.s.tracker, one)
        self.s.command(dict(op="versionPause", folder=str(self.a)))
        self.assertTrue(two.enabled)
        rows = {r["key"]: r for r in self.reopen()}
        self.assertFalse(rows[one.scope]["active"])
        self.assertTrue(rows[two.scope]["active"])
        self.s.command(dict(op="watchRemove", key=two.scope, confirmed=True))
        self.assertEqual([r["key"] for r in self.reopen()], [one.scope])
        self.s.select(self.b)
        self.assertFalse(self.s.tracker.enabled)
        self.assertTrue(self.s.tracker.view()["exists"])
        self.assertTrue((self.b / "Notes.txt").exists())

    def test_missing_or_replaced_directory_cannot_be_resumed(self):
        one, two = self.start(self.a), self.start(self.b)
        self.s.close()
        self.a.rename(self.a.parent / "Old")
        self.a.mkdir()
        rows = {r["key"]: r for r in self.reopen()}
        self.assertTrue(rows[one.scope]["unavailable"])
        self.assertTrue(rows[two.scope]["active"])
        with self.assertRaises(Problem):
            self.s.command(dict(op="watchOpen", key=one.scope))
        self.assertNotIn(one.scope, self.s.pool)
        self.s.command(dict(op="watchRemove", key=one.scope, confirmed=True))
        self.assertEqual(len(self.reopen()), 1)

    def test_overlap_and_unapproved_paths(self):
        t = self.start(self.a)
        nested = self.a / "sub"
        nested.mkdir()
        with self.assertRaisesRegex(Problem, "overlap"):
            self.start(nested)
        for verb in ["watchOpen", "watchRemove"]:
            with self.assertRaises(Problem):
                self.s.command(dict(op=verb, key=str(self.b), confirmed=True))
        with self.assertRaisesRegex(Problem, "confirm"):
            self.s.command(dict(op="watchRemove", key=t.scope))
        self.assertTrue(t.enabled)
        self.assertIs(self.start(self.a), t)
        self.assertEqual(len(self.s.pool), 1)

    def test_clear_does_not_resume_legacy_folder(self):
        self.start(self.a)
        self.s.command(dict(op="versionClear", folder=str(self.a), confirmed=True))
        self.assertEqual(self.reopen(), [])
        self.assertTrue((self.a / "Notes.txt").exists())

import copy
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from origin import sha, trace, validate
from sample import generate, read_lines


class OriginTest(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.a = generate(Path(self.tmp.name) / "A", "A")
        self.b = generate(Path(self.tmp.name) / "B", "B")
        self.ids = list(self.a.paths)
        self.raw = self.a.contents()
        self.stamp = self.a.verify()

    def test_two_histories(self):
        self.assertEqual(
            list(self.a.contents().values()), list(self.b.contents().values())
        )
        self.assertNotEqual(self.stamp, self.b.verify())
        self.assertEqual(
            trace(self.a.records, self.raw, self.stamp, self.ids[2]), self.ids[2::-1]
        )
        ids = list(self.b.paths)
        self.assertEqual(
            trace(self.b.records, self.b.contents(), self.b.verify(), ids[2]),
            [ids[2], ids[0]],
        )

    def test_roles(self):
        a, b, c, d = self.ids
        self.assertNotEqual(a, b)
        self.assertEqual(self.raw[a], self.raw[b])
        self.assertEqual(len(set(map(len, self.raw.values()))), 1)
        self.assertEqual(len(set(map(sha, self.raw.values()))), 3)
        self.assertEqual(read_lines(self.raw[c])[2], "Room 206")
        self.assertEqual(read_lines(self.raw[d])[3], "10:00")

    def test_missing_parent(self):
        with self.assertRaises(ValueError):
            validate(self.a.records[1:], self.raw, self.stamp)

    def test_changed_source(self):
        self.a.paths[self.ids[1]].write_bytes(b"different")
        with self.assertRaises(ValueError):
            self.a.create("second.docx", parent=self.ids[1])

    def test_unknown_identity(self):
        with self.assertRaises(ValueError):
            trace(self.a.records, self.raw, self.stamp, "unknown")

    def test_changed_event(self):
        records = copy.deepcopy(self.a.records)
        records[2]["event"]["parent"] = self.ids[0]
        with self.assertRaises(ValueError):
            validate(records, self.raw, self.stamp)

    def test_crossed_receipts(self):
        with self.assertRaises(ValueError):
            validate(self.b.records, self.b.contents(), self.stamp)

    def test_incomplete_files(self):
        self.raw.pop(self.ids[2])
        with self.assertRaises(ValueError):
            validate(self.a.records, self.raw, self.stamp)

    def test_no_overwrite(self):
        with self.assertRaises(FileExistsError):
            self.a.create("Course plan.docx", parent=self.ids[2])
        self.assertEqual(self.a.verify(), self.stamp)

    def test_no_escape(self):
        with self.assertRaises(ValueError):
            self.a.create("../other.docx", parent=self.ids[0])


if __name__ == "__main__":
    unittest.main()

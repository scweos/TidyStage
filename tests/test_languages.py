"""Language choices are independent of version tracking."""

import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from desktop.worker import LOCALES, Problem, Session


class LanguageTests(unittest.TestCase):
    def test_preference_is_local_and_validated(self):
        with tempfile.TemporaryDirectory() as temp:
            store = Path(temp).resolve() / "Private"
            s = Session(store)
            self.assertEqual(s.command({"op": "hello"})["locale"], "en-US")
            self.assertFalse(store.exists())
            for locale in LOCALES:
                s.command({"op": "language", "locale": locale})
                fresh = Session(store)
                self.assertEqual(fresh.command({"op": "hello"})["locale"], locale)
                self.assertEqual(list(store.iterdir()), [store / "language.json"])
                fresh.close()
            with self.assertRaises(Problem):
                s.command({"op": "language", "locale": "../other"})
            (store / "language.json").write_text('["fr-FR"]')
            self.assertEqual(s.command({"op": "hello"})["locale"], "en-US")

    def test_self_test_does_not_restore_or_save_personal_settings(self):
        with tempfile.TemporaryDirectory() as temp:
            store = Path(temp).resolve() / "Private"
            with patch("desktop.worker.private_folder", return_value=store), patch.dict(
                "os.environ", {"TIDYSTAGE_TEST": "1"}
            ):
                session = Session()
                self.assertEqual(session.command({"op": "hello"})["watches"], [])
                session.command({"op": "language", "locale": "uk-UA"})
                self.assertFalse(store.exists())
                session.close()

    def test_all_static_desktop_strings_have_two_more_translations(self):
        ui = Path(__file__).resolve().parents[1] / "desktop/ui"
        js = (ui / "app.js").read_text("utf8")
        errors = js.split("const errors = {", 1)[1].split("};", 1)[0]
        static = set(re.findall(r':\s*\[\s*"([^"]+)"', errors))
        for source in (js, (ui / "versions.js").read_text("utf8")):
            static.update(re.findall(r'\bL\(\s*"([^"]+)"\s*,', source))
        text = (ui / "catalog.json").read_text("utf8")
        catalog = json.loads(text)
        self.assertEqual(static, set(catalog))
        for label, pair in catalog.items():
            self.assertEqual(len(pair), 2, label)
            self.assertTrue(all(word.strip() for word in pair), label)

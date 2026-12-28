"""Offline checks for the read-only activity report."""
import io
import json
import os
import unittest
import zipfile
from unittest.mock import patch

import project_activity as monitor


class ActivityTests(unittest.TestCase):
    def test_deltas(self):
        self.assertEqual(monitor.change(12, None), "—")
        self.assertEqual(monitor.change(0, 2), "-2")
        self.assertEqual(monitor.change(3, 3), "0")
        self.assertEqual(monitor.change(7, 2), "+5")

    def test_owner_invitation_and_bots_do_not_count_as_feedback(self):
        def item(page, login, kind="User"):
            return {"html_url": monitor.PROJECT + page, "title": "Untrusted title",
                    "user": {"type": kind, "login": login}, "created_at": "2026-02-01T02:00:00Z"}

        events = [item("/issues/1", "scweos"), item("/issues/2", "reader"),
                  item("/pull/3", "helper[bot]"), item("/issues/4", "app", "Bot"),
                  item("/issues/9](https://invalid.example)", "reader")]
        replies = [item("/issues/1#issuecomment-42", "reader"), item("/issues/1#issuecomment-43", "scweos")]
        with patch.object(monitor, "github", side_effect=[events, replies, []]):
            result = "\n".join(monitor.feedback("2026-01-31T00:00:00Z"))
        self.assertIn("/issues/2)", result)
        self.assertIn("#issuecomment-42", result)
        for value in ("#issuecomment-43", "invalid.example", "reader", "Untrusted title", "/pull/3", "/issues/4"):
            self.assertNotIn(value, result)

    def test_directory_status_does_not_assume_publication(self):
        self.assertIn("Closed", monitor.ticket({"state": "closed"}))
        self.assertIn("check the catalog", monitor.ticket({"merged": True}))
        self.assertEqual(monitor.ticket({"state": "open", "mergeable": False}), "Merge conflict")
        with patch.dict(os.environ, {"FOS_REFERENCE": "a" * 24}), patch.object(
                monitor, "text_only", side_effect=["nothing matched tidystage",
                                                 "scweos/tidystage waiting for editor approval"]):
            self.assertIn("awaiting editor", monitor.directory("FindOpenSources"))
        with patch.object(monitor, "text_only", return_value="service unavailable"):
            self.assertEqual(monitor.directory("TiloBox"), "Check manually")

    def test_only_previous_trusted_workflow_supplies_counts(self):
        previous = {"repo": monitor.REPO, "metrics": {"stars": 9}}
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as bundle:
            bundle.writestr("activity.json", json.dumps(previous))
        runs = {"workflow_runs": [{"event": "pull_request", "id": 5},
                                  {"event": "schedule", "id": 4}]}
        artifacts = {"artifacts": [{"name": monitor.ARTIFACT, "expired": False, "id": 2}]}
        with patch.dict(os.environ, {"GITHUB_RUN_ID": "6"}), patch.object(
                monitor, "github", side_effect=[runs, artifacts]) as api, patch.object(
                monitor, "request", return_value=buf.getvalue()):
            self.assertEqual(monitor.previous(), previous)
            self.assertIn("/runs/4/artifacts", api.call_args.args[0])

    def test_external_service_never_receives_github_credentials(self):
        with patch("urllib.request.urlopen", return_value=io.BytesIO(b"ok")) as send:
            monitor.request(monitor.TILO, "dummy")
            self.assertFalse(send.call_args.args[0].has_header("Authorization"))
        with patch("urllib.request.urlopen", return_value=io.BytesIO(b"ok")) as send:
            monitor.request(monitor.API + monitor.REPO, "dummy")
            self.assertNotIn("Authorization", send.call_args.args[0].headers)

    def test_failed_lookup_is_not_a_new_zero(self):
        old = {"metrics": {"stars": 2}, "directories": {"TiloBox": "No public result yet"}}
        metrics = dict(stars=3, forks=0, comments=1, downloads=2)

        def directory(name):
            if name == "TiloBox":
                raise OSError("private URL")
            return "Open"

        with patch.object(monitor, "counts", return_value=metrics), patch.object(
                monitor, "previous", return_value=old), patch.object(monitor, "feedback", return_value=[]), \
                patch.object(monitor, "directory", side_effect=directory), patch("builtins.print"):
            data, report = monitor.collect()
        self.assertIn("| Stars | 3 | +1 |", report)
        self.assertIn("Check manually", report)
        self.assertNotIn("private URL", report)
        self.assertEqual(data["directories"]["TiloBox"], old["directories"]["TiloBox"])


if __name__ == "__main__":
    unittest.main()

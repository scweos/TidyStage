"""Exercise the release gates without a keychain, signing identity or network."""

import contextlib
import io
import json
from pathlib import Path
import unittest
from unittest.mock import call, patch

from tools.release import macos_release as release


class SigningTests(unittest.TestCase):
    team = "ABCDEF1234"
    key = "A" * 40
    receipt = "39cbc9c2-ac61-4057-becb-d34305295b1f"

    def test_check_is_the_default_and_never_implies_submission(self):
        self.assertFalse(release.arguments([]).submit)
        self.assertFalse(release.arguments(["--rehearse"]).submit)
        for args in (
            ["--submit"],
            ["--submit", "--rehearse"],
            ["--profile", "TidyStage"],
        ):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(
                SystemExit
            ):
                release.arguments(args)

    def test_only_one_application_identity_for_the_explicit_team(self):
        data = "\n".join(
            f'  {i}) {self.key} "{label}: Fixture ({self.team})"'
            for i, label in enumerate(
                [
                    "Apple Development",
                    "Developer ID Installer",
                    "Developer ID Application",
                ]
            )
        )
        found = release.identities(data)
        self.assertEqual(found, [(self.key, self.team)])
        self.assertEqual(release.choose(found, self.team), self.key)
        for choices in (
            [],
            [(self.key, "ABCDE12345")],
            found + [("B" * 40, self.team)],
        ):
            with self.assertRaises(ValueError):
                release.choose(choices, self.team)

    def test_only_accepted_submission_can_be_stapled(self):
        for status in ("Rejected", "In Progress", "Invalid", None):
            result = json.dumps({"id": self.receipt, "status": status})
            with patch.object(release, "output", return_value=result), patch.object(
                release.dmg, "run"
            ) as run:
                with self.assertRaises(ValueError):
                    release.notarize(Path("test.dmg"), "local-test")
                run.assert_not_called()
        with self.assertRaises(ValueError):
            release.accepted('{"status":"Accepted"}')

    def test_submit_waits_for_acceptance_and_assesses_the_stapled_image(self):
        result = json.dumps({"id": self.receipt, "status": "Accepted"})
        image = Path("test.dmg")
        with patch.object(
            release, "output", return_value=result
        ) as submit, patch.object(
            release.dmg, "run"
        ) as run, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(release.notarize(image, "local-test"), self.receipt)
            submit.assert_called_once_with(
                "xcrun",
                "notarytool",
                "submit",
                image,
                "--keychain-profile",
                "local-test",
                "--wait",
                "--output-format",
                "json",
            )
            self.assertEqual(
                run.call_args_list[:2],
                [
                    call("xcrun", "stapler", "staple", image),
                    call("xcrun", "stapler", "validate", image),
                ],
            )
            self.assertEqual(run.call_args_list[2].args[0], "spctl")

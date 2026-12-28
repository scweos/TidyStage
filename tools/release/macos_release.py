"""Local Developer ID release. Only --submit can contact the notary service."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import uuid

if __package__:
    from . import dmg
else:
    import dmg


def output(*args):
    return subprocess.run(args, check=True, text=True, stdout=subprocess.PIPE).stdout


def identities(text):
    # Use the fingerprint to disambiguate keychain items. Never print account names.
    return re.findall(
        r'(?m)^\s*\d+\)\s+([A-F0-9]{40})\s+"Developer ID Application: [^"\n]+ \(([A-Z0-9]{10})\)"\s*$',
        text,
    )


def choose(items, team):
    matches = {key for key, suffix in items if suffix == team}
    if len(matches) != 1:
        raise ValueError(
            "Expected exactly one valid Developer ID Application identity for the requested team."
        )
    return matches.pop()


def accepted(text):
    report = json.loads(text)
    identifier = str(uuid.UUID(str(report.get("id"))))
    if report.get("status") != "Accepted":
        raise ValueError("Not accepted. Check the notary log for " + identifier)
    return identifier


def check_signature(path, team, runtime):
    dmg.run("codesign", "--verify", "--strict", path)
    for arch in ("arm64", "x86_64") if runtime else (None,):
        options = ["--arch", arch] if arch else []
        result = subprocess.run(
            ["codesign", "-d", "--verbose=4", *options, path],
            capture_output=True,
            check=True,
            text=True,
        ).stderr
        if runtime and not re.search(
            r"^CodeDirectory .*flags=\S*\bruntime\b", result, re.M
        ):
            raise ValueError("Hardened runtime missing on " + path.name)
        if team and not (
            f"TeamIdentifier={team}" in result.splitlines()
            and "Authority=Developer ID Application:" in result
            and "Timestamp=" in result
        ):
            raise ValueError(
                "Missing team, authority or secure timestamp on " + path.name
            )


def sign(path, key, team, runtime=True):
    options = ["--options", "runtime"] if runtime else []
    dmg.run(
        "codesign",
        "--force",
        "--sign",
        key,
        "--timestamp" if team else "--timestamp=none",
        *options,
        path,
    )
    check_signature(path, team, runtime)


def sign_bundle(app, key, team):
    contents = app / "Contents"
    if any(p.is_symlink() for p in app.rglob("*")):
        raise ValueError("Unexpected link inside the app")
    libraries = sorted((contents / "Frameworks").iterdir())
    if not libraries or any(
        not p.is_file() or p.suffix not in {".so", ".dylib"} for p in libraries
    ):
        raise ValueError("Review changes to the bundled libraries before signing")
    if {p.name for p in (contents / "MacOS").iterdir()} != {"TidyStage", "StageEngine"}:
        raise ValueError("Unexpected application executables")
    for part in [*libraries, contents / "MacOS/StageEngine", app]:
        sign(part, key, team)
    dmg.run("codesign", "--verify", "--deep", "--strict", app)
    print(f"Checked {len(libraries)} libraries, helper and app for both architectures.")


def notarize(image, profile):
    raw = output(
        "xcrun",
        "notarytool",
        "submit",
        image,
        "--keychain-profile",
        profile,
        "--wait",
        "--output-format",
        "json",
    )
    receipt = accepted(raw)
    print("Apple accepted submission", receipt)
    dmg.run("xcrun", "stapler", "staple", image)
    dmg.run("xcrun", "stapler", "validate", image)
    dmg.run(
        "spctl",
        "--assess",
        "--type",
        "open",
        "--context",
        "context:primary-signature",
        "--verbose=4",
        image,
    )
    return receipt


def arguments(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--check", action="store_true", help="List prerequisites only (default)"
    )
    mode.add_argument(
        "--rehearse", action="store_true", help="Ad hoc practice on a disposable copy"
    )
    mode.add_argument(
        "--submit", action="store_true", help="Sign and send the final DMG to Apple"
    )
    parser.add_argument("--team-id", help="Developer team ID, required with --submit")
    parser.add_argument("--profile", help="Local notarytool Keychain profile name")
    args = parser.parse_args(argv)
    if args.submit and not (
        re.fullmatch("[A-Z0-9]{10}", args.team_id or "")
        and re.fullmatch("[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", args.profile or "")
    ):
        parser.error("--submit requires --team-id and --profile")
    if not args.submit and (args.team_id or args.profile):
        parser.error("Signing options require --submit")
    return args


def main(argv=None):
    args = arguments(argv)
    if sys.platform != "darwin":
        raise SystemExit("Run on macOS with the Apple command line tools installed.")
    from build import DIST, VERSION, WORK

    for tool in ("notarytool", "stapler"):
        output("xcrun", "--find", tool)
    items = identities(output("security", "find-identity", "-v", "-p", "codesigning"))
    source = WORK / "mac/TidyStage.app"
    print(
        f"Developer ID Application identities: {len(items)}. App built: {source.is_dir()}."
    )
    if not (args.rehearse or args.submit):
        return
    key = choose(items, args.team_id) if args.submit else "-"
    target = DIST / f"TidyStage-{VERSION}-macOS-universal-notarized.dmg"
    record = target.with_suffix(".json")
    if args.submit and (target.exists() or record.exists()):
        raise ValueError("A previous signed image or receipt already exists")
    dmg.run("codesign", "--verify", "--deep", "--strict", source)
    dmg.run(source / "Contents/MacOS/TidyStage", "--self-test")
    with tempfile.TemporaryDirectory(dir=WORK) as space:
        app = Path(space) / source.name
        dmg.run("ditto", "--norsrc", "--noextattr", source, app)
        sign_bundle(app, key, args.team_id)
        image = Path(space) / "TidyStage.dmg"
        dmg.create(app, image)
        sign(image, key, args.team_id, runtime=False)
        # Ad hoc libraries have no team ID for hardened library validation.
        dmg.verify(image, smoke=args.submit)
        if not args.submit:
            print("Ad hoc rehearsal only. No upload, ticket or release image.")
            return
        receipt = notarize(image, args.profile)
        check_signature(image, args.team_id, False)
        dmg.verify(image, gatekeeper=True)
        digest = hashlib.sha256(image.read_bytes()).hexdigest()
        os.link(image, target)
        with record.open("x", encoding="utf-8") as stream:
            json.dump(
                {"image": target.name, "submission": receipt, "sha256": digest},
                stream,
                indent=2,
            )
        print(digest, target.name)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc)) from exc

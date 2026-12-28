"""Build a read-only drag-to-install disk image from the universal Mac app."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

from build import DIST, VERSION, WORK


def run(*args):
    subprocess.run(args, check=True)


def main():
    if sys.platform != "darwin":
        raise SystemExit("Build the disk image on a Mac.")
    source = WORK / "mac/TidyStage.app"
    output = DIST / f"TidyStage-{VERSION}-macOS-universal.dmg"
    with tempfile.TemporaryDirectory(dir=WORK) as space:
        temp = Path(space)
        folder = temp / "image"
        folder.mkdir()
        run("ditto", "--norsrc", "--noextattr", source, folder / source.name)
        (folder / "Applications").symlink_to("/Applications", target_is_directory=True)
        image = temp / output.name
        run(
            "hdiutil",
            "create",
            "-fs",
            "HFS+",
            "-volname",
            "TidyStage",
            "-srcfolder",
            folder,
            "-format",
            "UDZO",
            "-imagekey",
            "zlib-level=9",
            image,
        )
        run("hdiutil", "verify", image)
        mount = temp / "mounted"
        mount.mkdir()
        run("hdiutil", "attach", "-readonly", "-nobrowse", "-mountpoint", mount, image)
        try:
            app = mount / source.name
            assert os.readlink(mount / "Applications") == "/Applications"
            assert {p.name for p in mount.iterdir() if not p.name.startswith(".")} == {
                "Applications",
                "TidyStage.app",
            }
            run("codesign", "--verify", "--strict", "--deep", app)
            for binary in ("TidyStage", "StageEngine"):
                run(
                    "lipo",
                    app / "Contents/MacOS" / binary,
                    "-verify_arch",
                    "arm64",
                    "x86_64",
                )
            run(app / "Contents/MacOS/TidyStage", "--self-test")
        finally:
            run("hdiutil", "detach", mount)
        image.replace(output)
    print(output.name)


if __name__ == "__main__":
    main()

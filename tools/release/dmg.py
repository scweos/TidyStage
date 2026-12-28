"""Create a read-only disk image and test the installed layout on its mounted volume."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path


def run(*args):
    subprocess.run(args, check=True)


def create(source, image):
    with tempfile.TemporaryDirectory(dir=image.parent) as folder:
        folder = Path(folder)
        run("ditto", "--norsrc", "--noextattr", source, folder / source.name)
        (folder / "Applications").symlink_to("/Applications", target_is_directory=True)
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


def verify(image, *, gatekeeper=False, smoke=True):
    run("hdiutil", "verify", image)
    with tempfile.TemporaryDirectory(dir=image.parent) as folder:
        mount = Path(folder)
        run("hdiutil", "attach", "-readonly", "-nobrowse", "-mountpoint", mount, image)
        try:
            app = mount / "TidyStage.app"
            if (
                app.is_symlink()
                or not app.is_dir()
                or os.readlink(mount / "Applications") != "/Applications"
                or {p.name for p in mount.iterdir() if not p.name.startswith(".")}
                != {"Applications", "TidyStage.app"}
            ):
                raise ValueError("Unexpected contents in the mounted image")
            run("codesign", "--verify", "--strict", "--deep", app)
            for binary in ("TidyStage", "StageEngine"):
                run(
                    "lipo",
                    app / "Contents/MacOS" / binary,
                    "-verify_arch",
                    "arm64",
                    "x86_64",
                )
            if gatekeeper:
                run("spctl", "--assess", "--type", "execute", "--verbose=4", app)
            if smoke:
                run(app / "Contents/MacOS/TidyStage", "--self-test")
        finally:
            run("hdiutil", "detach", mount)


def main():
    if sys.platform != "darwin":
        raise SystemExit("Build the disk image on a Mac.")
    from build import DIST, VERSION, WORK

    source = WORK / "mac/TidyStage.app"
    output = DIST / f"TidyStage-{VERSION}-macOS-universal.dmg"
    with tempfile.TemporaryDirectory(dir=WORK) as space:
        image = Path(space) / output.name
        create(source, image)
        verify(image)
        image.replace(output)
    print(output.name)


if __name__ == "__main__":
    main()

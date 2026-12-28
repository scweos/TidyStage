"""Integration test for the Mac window delegate, real engine and file events."""

import json
import os
import sqlite3
import subprocess
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def recorded(base):
    files = []
    for db in base.glob("*.sqlite3"):
        with sqlite3.connect(str(db), timeout=1) as con:
            files.extend(row[0] for row in con.execute("SELECT name FROM files"))
        con.close()
    return sorted(files)


def wait_for(store, expected):
    timeout = time.monotonic() + 10
    while time.monotonic() < timeout:
        if recorded(store) == sorted(expected):
            return
        time.sleep(0.1)
    raise AssertionError(recorded(store))


def main():
    with tempfile.TemporaryDirectory(prefix="TidyStage-Window-") as temp:
        home = Path(temp).resolve()
        app = home / "Probe.app"
        mac = app / "Contents/MacOS"
        binary = mac / "TidyStage"
        subprocess.run(
            ["ditto", ROOT / "build/desktop/mac/TidyStage.app", app], check=True
        )
        subprocess.run(
            [
                "clang",
                "-fobjc-arc",
                "-framework",
                "Cocoa",
                "-framework",
                "WebKit",
                "-framework",
                "CoreServices",
                "-framework",
                "ServiceManagement",
                ROOT / "tests/mac_background.m",
                "-o",
                binary,
            ],
            check=True,
        )
        subprocess.run(["codesign", "--force", "-s", "-", app], check=True)
        env = dict(os.environ, HOME=str(home))
        env.pop("TIDYSTAGE_TEST", None)
        store = home / "Library/Application Support/TidyStage/Versions"
        folders = [home / "Test A", home / "Test B"]
        messages = []
        for folder in folders:
            folder.mkdir()
            (folder / "First").write_bytes(b"sample")
            messages.extend(
                [
                    "D" + json.dumps(str(folder)),
                    "Q"
                    + json.dumps(
                        {"op": "versionStart", "folder": str(folder), "confirmed": True}
                    ),
                ]
            )
        subprocess.run(
            [mac / "StageEngine"],
            env=env,
            input="\n".join(messages) + "\n",
            text=True,
            stdout=subprocess.PIPE,
            check=True,
            timeout=12,
        )
        assert (store / "folders.json").exists()
        with subprocess.Popen(
            [binary, "--background"],
            env=env,
            stdin=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        ) as process:
            try:
                for line in process.stderr:
                    if "Background probe ready" in line:
                        break
                else:
                    raise AssertionError("Window test failed: " + str(process.wait()))
                wait_for(store, ["First", "First"])
                for folder in folders:
                    (folder / "After close").write_bytes(b"second")
                wait_for(store, ["First", "First", "After close", "After close"])
                process.stdin.write("q\n")
                process.stdin.flush()
                assert process.wait(timeout=8) == 0
            finally:
                if process.poll() is None:
                    process.kill()
        print("PASS hidden launch, open, close, two live folders, reopen and quit")


if __name__ == "__main__":
    main()

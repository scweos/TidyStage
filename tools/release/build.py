"""Package the desktop UI and isolated engine using local, checksum-pinned inputs."""

import base64
import hashlib
import io
import os
import plistlib
import shutil
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from escape_file_tools import __version__ as VERSION

DESK = ROOT / "desktop"
WORK = ROOT / "build" / "desktop"
DIST = ROOT / "dist"
CACHE = Path(
    os.environ.get("TIDYSTAGE_INPUTS", str(ROOT / "build" / "inputs"))
).resolve()
MAC_VER = "3.13"
PINS = {
    "python.pkg": (
        "3053592af66128269efab37fe7851a4894920b27c442aeec99ce4d34d17c07e3",
        "https://www.python.org/ftp/python/3.13.17/python-3.13.17-macos11.pkg",
    ),
    "python-win.zip": (
        "9e35319bffedab8b36ad44d8f377cb4f1733bcec257a0b6d04d94f01486ddb38",
        "https://www.python.org/ftp/python/3.13.17/python-3.13.17-embed-amd64.zip",
    ),
    "wv2.zip": (
        "a570cb0767db31c525040c4f889aa32cedbd71ff92d5fc2e0e98b85f9530d44b",
        "https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/1.0.4443.33/microsoft.web.webview2.1.0.4443.33.nupkg",
    ),
}


def verified(name):
    p = CACHE / name
    expect, url = PINS[name]
    if not p.exists():
        CACHE.mkdir(exist_ok=True, parents=True)
        run("curl", "-fLsS", "--retry", "3", url, "-o", p)
    if hashlib.sha256(p.read_bytes()).hexdigest() != expect:
        raise SystemExit("Unexpected SHA-256 for " + name)
    return p


def run(*args):
    subprocess.run(list(map(str, args)), check=True)


def fresh(folder):
    if folder.exists():
        if folder.is_symlink() or folder.parent.resolve() != WORK.resolve():
            raise ValueError("Not an isolated build folder")
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    return folder


def render_ui():
    ui = DESK / "ui"
    css = (
        (ui / "app.css")
        .read_text(encoding="utf-8")
        .replace(
            "@@FONT@@",
            base64.b64encode((ROOT / "web/inter.woff2").read_bytes()).decode(),
        )
    )
    css += (ui / "versions.css").read_text(encoding="utf8")
    page = (ui / "app.html").read_text(encoding="utf-8")
    for k, v in (
        ("CSS", css),
        ("SCENE", (ROOT / "web/landscape.svg").read_text(encoding="utf-8")),
        ("ART", (ROOT / "web/art.svg").read_text(encoding="utf-8")),
        ("LOGO", (DESK / "icon.svg").read_text(encoding="utf-8")),
        (
            "JS",
            "const catalog = "
            + (ui / "catalog.json").read_text(encoding="utf8")
            + ";"
            + "\n"
            + (ui / "language.js").read_text(encoding="utf8")
            + "\n"
            + (ui / "app.js")
            .read_text(encoding="utf-8")
            .replace(
                'request("hello");',
                (ui / "versions.js").read_text(encoding="utf8") + '\nrequest("hello");',
            ),
        ),
    ):
        page = page.replace("@@" + k + "@@", v)
    assert "@@" not in page and len(page.encode("utf-8")) < 1000000
    return page


def web():
    (WORK / "app.html").write_text(render_ui(), encoding="utf-8")
    with zipfile.ZipFile(WORK / "engine.pyz", "w") as z:

        def add(k, data):
            z.writestr(zipfile.ZipInfo(k), data, compress_type=zipfile.ZIP_DEFLATED)

        add("__main__.py", "from worker import main\nmain()\n")
        for module in (
            "worker.py",
            "versions.py",
            "documents.py",
            "macids.py",
            "example.py",
        ):
            add(module, (DESK / module).read_bytes())
        for p in sorted((ROOT / "escape_file_tools").glob("*.py")):
            add("escape_file_tools/" + p.name, p.read_bytes())


def common(dest):
    dest.mkdir(exist_ok=True, parents=True)
    for p in [
        WORK / "engine.pyz",
        WORK / "app.html",
        ROOT / "LICENSE",
        ROOT / "web/INTER-LICENSE.txt",
    ]:
        shutil.copyfile(p, dest / p.name)


def sign(p):
    run("codesign", "--force", "-s", "-", "--timestamp=none", p)


def mac():
    pkg = verified("python.pkg")
    stage = fresh(WORK / "mac")
    unpack = CACHE / "python_universal"
    if not unpack.exists():
        run("pkgutil", "--check-signature", pkg)
        run("pkgutil", "--expand-full", pkg, unpack)
    framework = unpack / "Python_Framework.pkg/Payload/Versions" / MAC_VER
    lib = framework / "lib" / ("python" + MAC_VER)
    app = stage / "TidyStage.app"
    contents = app / "Contents"
    resources, libs, binary = (
        contents / n for n in ("Resources", "Frameworks", "MacOS")
    )
    common(resources)
    libs.mkdir()
    binary.mkdir()
    shutil.copyfile(ROOT / "desktop/icons/AppIcon.icns", resources / "AppIcon.icns")
    shutil.copyfile(lib / "LICENSE.txt", resources / "PYTHON-LICENSE.txt")
    info = dict(
        CFBundleIdentifier="io.github.scweos.TidyStage",
        CFBundleDisplayName="TidyStage",
        CFBundleName="TidyStage",
        CFBundlePackageType="APPL",
        CFBundleExecutable="TidyStage",
        CFBundleIconFile="AppIcon",
        CFBundleVersion="5001",
        CFBundleShortVersionString="0.5.0",
        CFBundleDevelopmentRegion="en",
        LSMinimumSystemVersion="12.0",
        NSHighResolutionCapable=True,
        NSPrincipalClass="NSApplication",
        NSHumanReadableCopyright="TidyStage · scweos · MIT · " + VERSION,
        NSDocumentsFolderUsageDescription="Review and organize files in a folder you select.",
        NSDesktopFolderUsageDescription="Review and organize files in a folder you select.",
        NSDownloadsFolderUsageDescription="Review and organize files in a folder you select.",
    )
    (contents / "Info.plist").write_bytes(plistlib.dumps(info))
    core = libs / "libpython3.13.dylib"
    shutil.copyfile(framework / "Python", core)
    run("install_name_tool", "-id", "@executable_path/../Frameworks/" + core.name, core)
    sign(core)
    modules = (
        "_bisect _blake2 _codecs_cn _codecs_hk _codecs_tw _contextvars _datetime _heapq "
        "_sqlite3 pyexpat _ctypes _elementtree _json _md5 _multibytecodec _opcode _pickle _queue _random _sha1 _sha2 _sha3 _struct "
        "array binascii fcntl grp math select termios unicodedata zlib"
    ).split()
    for mod in modules:
        p = next((lib / "lib-dynload").glob(mod + ".*.so"))
        shutil.copyfile(p, libs / p.name)
        sign(libs / p.name)
    with zipfile.ZipFile(
        resources / "stdlib.zip", "w", compression=zipfile.ZIP_DEFLATED
    ) as z:
        folders = {
            "sysconfig",
            "sqlite3",
            "ctypes",
            "xml",
            "encodings",
            "collections",
            "importlib",
            "re",
            "json",
            "pathlib",
            "concurrent",
            "zipfile",
            "logging",
            "urllib",
        }
        for p in sorted(lib.rglob("*.py")):
            rel = p.relative_to(lib)
            if len(rel.parts) == 1 or rel.parts[0] in folders:
                z.write(p, rel.as_posix())
    flags = [
        "clang",
        "-Os",
        "-arch",
        "arm64",
        "-arch",
        "x86_64",
        "-fobjc-arc",
        "-mmacosx-version-min=12.0",
        "-framework",
        "Foundation",
    ]
    run(
        *flags,
        "-I",
        framework / "Headers",
        DESK / "mac/engine.m",
        core,
        "-o",
        binary / "StageEngine",
    )
    run(
        *flags,
        "-framework",
        "Cocoa",
        "-framework",
        "WebKit",
        "-framework",
        "CoreServices",
        "-framework",
        "ServiceManagement",
        DESK / "mac/TidyStage.m",
        "-o",
        binary / "TidyStage",
    )
    for name in ["StageEngine", "TidyStage"]:
        sign(binary / name)
    sign(app)
    run("codesign", "--verify", "--strict", "--deep", app)
    run(
        "ditto",
        "-c",
        "-k",
        "--norsrc",
        "--keepParent",
        app,
        DIST / f"TidyStage-{VERSION}-macOS-universal.zip",
    )


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    DIST.mkdir(exist_ok=True)
    web()
    for task in sys.argv[1:]:
        if task == "mac":
            mac()
        elif task == "win":
            windows()
        elif task == "linux":
            linux()
        else:
            raise SystemExit("Unknown target: " + task)


def windows():
    package = verified("python-win.zip")
    sdk = verified("wv2.zip")
    folder = fresh(WORK / "win")
    sdk_dir = folder / "sdk"
    sdk_dir.mkdir()
    app = folder / "TidyStage"
    rt = app / "runtime"
    common(rt)
    with zipfile.ZipFile(package) as z:
        z.extractall(rt)
    (rt / "python313._pth").write_text(
        "python313.zip\n.\nengine.pyz\n", encoding="ascii"
    )
    with zipfile.ZipFile(sdk) as z:
        (sdk_dir / "WebView2.h").write_bytes(z.read("build/native/include/WebView2.h"))
        (rt / "WebView2Loader.dll").write_bytes(
            z.read("build/native/x64/WebView2Loader.dll")
        )
        (rt / "WEBVIEW2-LICENSE.txt").write_bytes(z.read("LICENSE.txt"))
    # The Windows SDK defines this one-field struct. MinGW omits EventToken.h.
    (sdk_dir / "EventToken.h").write_text(
        "#pragma once\ntypedef struct EventRegistrationToken { __int64 value; } EventRegistrationToken;\n"
    )
    zig = os.environ.get("ZIG", "zig")
    rc = folder / "app.res"
    run(zig, "rc", "/i", DESK / "icons", "/fo", rc, DESK / "win/app.rc")
    run(
        zig,
        "cc",
        "-target",
        "x86_64-windows-gnu",
        "-I",
        sdk_dir,
        "-Os",
        "-Wl,--subsystem,windows",
        "-s",
        DESK / "win/TidyStage.c",
        rc,
        "-lole32",
        "-luuid",
        "-lshell32",
        "-luser32",
        "-o",
        app / "TidyStage.exe",
    )
    (app / "Start here.txt").write_text(
        "Extract the entire ZIP, then double-click TidyStage.exe. Keep the runtime folder beside it.\n"
        "Windows x64 requires Microsoft Edge WebView2 Runtime. Try the sample before using a working copy.\n"
        "請先完整解壓縮，再按兩下 TidyStage.exe。請將 runtime 資料夾保留在同一層。\n"
        "需要 Microsoft Edge WebView2 執行階段。建議先試用範例，再處理有備份的檔案。\n",
        encoding="utf-8-sig",
    )
    with zipfile.ZipFile(
        DIST / f"TidyStage-{VERSION}-Windows-x64.zip",
        "w",
        compression=zipfile.ZIP_DEFLATED,
    ) as z:
        for p in sorted(app.rglob("*")):
            if p.is_file():
                z.write(p, p.relative_to(folder).as_posix())


def tar_bytes(items):
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode="w:gz", format=tarfile.GNU_FORMAT) as tar:
        for name, content, mode in items:
            info = tarfile.TarInfo("./" + name)
            info.size, info.mode = len(content), mode
            tar.addfile(info, io.BytesIO(content))
    return output.getvalue()


def linux():
    folder = fresh(WORK / "linux")
    common(folder)
    items = [
        ("usr/lib/tidystage/" + p.name, p.read_bytes(), 0o644)
        for p in sorted(folder.iterdir())
    ]
    items.extend(
        [
            (
                "usr/bin/tidystage-desktop",
                (DESK / "linux/tidystage-desktop").read_bytes(),
                0o755,
            ),
            (
                "usr/share/applications/tidystage.desktop",
                (DESK / "linux/tidystage.desktop").read_bytes(),
                0o644,
            ),
            (
                "usr/share/icons/hicolor/scalable/apps/tidystage.svg",
                (DESK / "icon.svg").read_bytes(),
                0o644,
            ),
            (
                "usr/share/doc/tidystage/copyright",
                (ROOT / "LICENSE").read_bytes(),
                0o644,
            ),
        ]
    )
    # Include directory entries for dpkg, even when an uninstaller runs later.
    dirs = sorted(
        {d.as_posix() for n, _, _ in items for d in Path(n).parents if str(d) != "."}
    )
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w:gz", format=tarfile.GNU_FORMAT) as tar:
        for n in dirs:
            item = tarfile.TarInfo("./" + n + "/")
            item.type = tarfile.DIRTYPE
            item.mode = 0o755
            tar.addfile(item)
        for n, data, mode in items:
            item = tarfile.TarInfo("./" + n)
            item.size, item.mode = len(data), mode
            tar.addfile(item, io.BytesIO(data))
    size = sum((len(data) + 1023) // 1024 for _, data, _ in items)
    control = f"""Package: tidystage
Version: {VERSION.replace("rc", "~rc").replace("b", "~b")}-1
Section: utils
Priority: optional
Architecture: all
Maintainer: scweos <scweos@users.noreply.github.com>
Installed-Size: {size}
Depends: python3 (>= 3.9), python3-gi, gir1.2-gtk-3.0, gir1.2-webkit2-4.1, fonts-dejavu-core
Homepage: https://github.com/scweos/Escape-file-tools
Description: Review and undo local file changes
 Preview duplicate groups, organize files, batch rename and undo the latest operation.
"""
    with (DIST / f"TidyStage-{VERSION}-Linux-all.deb").open("wb") as deb:
        deb.write(b"!<arch>\n")
        for name, data in [
            ("debian-binary", b"2.0\n"),
            ("control.tar.gz", tar_bytes([("control", control.encode(), 0o644)])),
            ("data.tar.gz", out.getvalue()),
        ]:
            deb.write(
                f"{name:<16}{0:<12}{0:<6}{0:<6}{'100644':<8}{len(data):<10}`\n".encode()
            )
            deb.write(data)
            if len(data) % 2:
                deb.write(b"\n")


if __name__ == "__main__":
    main()

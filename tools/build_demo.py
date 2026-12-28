"""Build the self-contained demo, capturing live CLI records from this checkout."""
import base64
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
DOCS = ROOT / "docs"
PKG = ROOT / "escape_file_tools"
sys.path.insert(0, str(ROOT))
from tools.release.build import render_ui
from escape_file_tools import __version__
from escape_file_tools.demo import SAMPLE, populate

BASE = "bfc46e036e1808a424544849a481b9e1e73153ab"


def b64(raw):
    return base64.b64encode(raw).decode("ascii")


def archive(mapping):
    blob = io.BytesIO()
    with zipfile.ZipFile(blob, "w") as out:
        for name, data in sorted(mapping.items()):
            out.writestr(zipfile.ZipInfo(name), data, compress_type=zipfile.ZIP_DEFLATED)
    return blob.getvalue()


def capture(directory, command, *flags):
    cmd = [sys.executable, "-B", "-m", "escape_file_tools", command, str(directory),
           *flags, "--json"]
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, check=True)
    doc = json.loads(proc.stdout)
    assert doc.pop("plan_id")
    return json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True)


def trial():
    """Use the desktop UI with a browser-only map of the same eight samples."""
    manifest = {
        "files": SAMPLE,
        "version": __version__,
        "reference": {
            value: hashlib.sha256(value.encode()).hexdigest()
            for value in SAMPLE.values()
        },
    }
    payload = json.dumps(manifest, ensure_ascii=False).replace("<", r"\u003c")
    adapter = (WEB / "trial.js").read_text(encoding="utf-8")
    css = (WEB / "trial.css").read_text(encoding="utf-8")
    licenses = (WEB / "INTER-LICENSE.txt").read_text(encoding="utf-8")
    page = render_ui().replace("<title>TidyStage</title>", "<title>TidyStage · Course handover</title>")
    page = page.replace('"autofocus"', '""')
    page = page.replace("</style>", css + "</style>", 1)
    page = page.replace(
        "<script>",
        '<script type="application/json" id="trial-data">' + payload
        + '</script><script>' + adapter + '</script><script>', 1)
    return page.replace("</body>", '<template id="font-license">' + licenses + '</template></body>')


def main():
    DOCS.mkdir(exist_ok=True)
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    source = {p.name: p.read_text(encoding="utf-8") for p in sorted(PKG.glob("*.py"))}
    source["LICENSE"] = (ROOT / "LICENSE").read_text(encoding="utf-8")
    pyz = archive({**{"escape_file_tools/" + name: content for name, content in source.items()},
                   "__main__.py": "from escape_file_tools.cli import main\nraise SystemExit(main())\n"})
    (dist / "tidystage.pyz").write_bytes(pyz)
    demo = subprocess.run([sys.executable, "-B", str(dist / "tidystage.pyz"), "demo"],
                          cwd=dist, text=True, capture_output=True, check=True)
    assert "8/8" in demo.stdout
    data = dict(files=SAMPLE, logs={}, audit=[], source=source, sha=BASE, version=__version__,
                python=sys.version.split()[0], pyz=b64(pyz), cliDemo=demo.stdout,
                binaryDigest=hashlib.sha256(pyz).hexdigest(),
                ofl=(WEB / "INTER-LICENSE.txt").read_text(encoding="utf-8"),
                desktop=b64((DOCS / "desktop.gif").read_bytes()),
                native=(DOCS / "desktop.svg").read_text(encoding="utf-8"),
                diagram=(DOCS / "architecture.svg").read_text(encoding="utf-8"))
    for variant in (0, 1):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp).resolve() / "handover"
            populate(folder)
            if variant:
                p = folder / "email/welcome.txt"
                p.write_bytes(p.read_bytes().replace(b"204", b"205"))
            contents = {name: (folder / name).read_bytes() for name in SAMPLE}
            sizes = Counter(map(len, contents.values()))
            data["audit"].append([
                {"path": k, "n": len(v),
                 "sha256": hashlib.sha256(v).hexdigest() if sizes[len(v)] > 1 else None}
                for k, v in contents.items()
            ])
            data["logs"][f"d{variant}"] = capture(folder, "dedup")
            if not variant:
                for rec in (0, 1):
                    extra = ["--recursive"] if rec else []
                    data["logs"][f"o{rec}"] = capture(folder, "organize", *extra)
                    for pref in ("lab_", "optics_", "unit_"):
                        for num in (1, 10, 100):
                            data["logs"][f"r{rec}{pref}{num}"] = capture(
                                folder, "rename", "--prefix", pref, "--start", str(num), *extra)
            files = {"handover/" + name: v for name, v in contents.items()}
            files["SHA256SUMS.txt"] = "".join(
                f"{hashlib.sha256(v).hexdigest()}  {k}\n" for k, v in files.items())
            files["readme.txt"] = (
                f"TidyStage {__version__} — 8 synthetic files / 8 份範例檔案\n"
                f"Room / 教室 {204 + variant}    Groups / 重複群組 {2 - variant}\n"
                "Run in the unzipped folder with tidystage.pyz present.\n"
                "將 tidystage.pyz 放入解壓縮後的資料夾，再執行下列指令以預覽變更。\n"
                "python3 tidystage.pyz dedup handover --json\n"
                "python3 tidystage.pyz organize handover --recursive --json\n"
                "python3 tidystage.pyz rename handover --prefix lab_ --json\n"
                "The recorded output omits the local plan_id. 預先儲存的紀錄省略本機作業編號。\n")
            for key in (f"d{variant}", "o0", "o1", "r0lab_1"):
                files[f"reference/{key}.json"] = data["logs"][key]
            data[f"zip{variant}"] = b64(archive(files))
    assert len(data["logs"]) == 22
    sample_app = trial()
    (DOCS / "try.html").write_text(sample_app, encoding="utf-8")
    data["trial"] = b64(sample_app.encode("utf-8"))
    origin = (ROOT / "experiments/origin/index.html").read_bytes()
    data["history"] = b64(origin)
    parts = {
        "CSS": (WEB / "style.css").read_text(encoding="utf-8").replace(
            "@@FONT@@", b64((WEB / "inter.woff2").read_bytes())),
        "LOGO": (ROOT / "desktop/icon.svg").read_text(encoding="utf-8"),
        "SHA": BASE, "ART": (WEB / "art.svg").read_text(encoding="utf-8"),
        "SCRIPT": (WEB / "page.js").read_text(encoding="utf-8"),
        "EVIDENCE": json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace(
            "<", r"\u003c").replace(">", r"\u003e"),
    }
    text = (WEB / "case.html").read_text(encoding="utf-8")
    for placeholder, value in parts.items():
        text = text.replace("@@" + placeholder + "@@", value)
    assert "/Users/" not in text
    (DOCS / "index.html").write_bytes(text.encode("utf-8"))
    print(f"Built {len(data['logs'])} previews and a verified zipapp.")


if __name__ == "__main__":
    main()

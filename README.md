# TidyStage

**A lightweight, open-source duplicate file finder with reversible cleanup.**

TidyStage compares file sizes first, then checks matching candidates with SHA-256. Pick the copy you want to keep. Review each move before sending the others to a local holding folder. Undo the batch if you change your mind.

**Staging keeps every copy on disk and frees no space.** Work on a backed-up local folder. File grouping and batch renaming are optional tools.

[繁體中文（臺灣）](README.zh-TW.md) · [Recovery guide](docs/recovery.md) · [How the engine works](docs/engineering.md) · [Build and test](CONTRIBUTING.md) · [MIT](LICENSE)

## Trace a revision

Choose **Versions → Choose folder → Start tracking**. Continue working in Finder, Word or Excel. Open the revised file’s entry to see its likely source and first recorded file. Dashed lines mark uncertain links. File 0 is the earliest record available.

On macOS, enable **Add Finder copy IDs** to distinguish identical copies. This writes a hidden attribute that may travel with the file. Tracking works without IDs. [Privacy, evidence and limits](docs/versions.md)

![A Word revision, its source copy and the first recorded file](docs/versions-en.png)

## Keep folders in view

Choose **Versions → Folders → Add folder** and start tracking each folder once. Each gets its own history. Switching views or using the sample leaves the other folders running. Select a folder to pause or resume it.

On a Mac, close the window to keep tracking from the menu bar. **Quit TidyStage** stops all observers. To start automatically after you sign in, move the app to **Applications**, open it there and select **Open at Login** in the menu bar (macOS 13 or later). If macOS requests approval, allow the login item in System Settings.

## Which copy should stay?

Two files named `agenda.txt` give different room numbers. A third file, `welcome.txt`, matches one of them byte for byte. Which copy belongs in the course folder?

**[Open the eight-file sample](docs/try.html)** · [Technical case study](docs/index.html)

[Trace a Word revision](experiments/origin/index.html) · [How the sample histories work](experiments/origin/README.md)

The browser experiment uses generated files. Desktop tracking runs separately.

On the desktop, open TidyStage and choose **Try a sample**. It creates eight files in a temporary folder. Keep the attachment, stage the other copy, then choose **Undo**. TidyStage checks all eight paths and contents after the last undo.

![TidyStage desktop comparing course documents, reviewing two proposed moves and restoring the original files](docs/desktop.gif)

## Getting started

**0.5.0b1 · Local test build.** The Mac disk image has an ad hoc signature and has not been notarized. No public release is available yet.

Use the language menu at the top right for **English (US)**, **繁體中文（臺灣）**, **Français** or **Українська**. TidyStage remembers your choice on this device.

| System | Open the application | Verification |
| --- | --- | --- |
| macOS 12 or later, Apple silicon or Intel | Open the DMG, drag **TidyStage** into **Applications**, eject the image and open the installed app. | Tested on macOS 15.8 using Apple silicon and Rosetta. Ad hoc signature only. |
| Windows 10/11, x64 | Extract **all** files. Keep `runtime` beside **TidyStage.exe**, then double-click the app. Requires [Microsoft Edge WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/). | Cross-compiled. Native testing and publisher signing pending. |
| Debian 12 or Ubuntu 24.04 desktop | Open the `.deb` in the system installer, install its dependencies, then open **TidyStage** from Applications. | Package structure checked. Installation and GTK runtime testing pending. |

The desktop packages need no command-line setup. Windows and macOS include the Python runtime. The Linux installer uses system Python, GTK 3 and WebKitGTK 4.1. If the system blocks an untrusted build, use the offline demonstration or wait for a signed release.

**Prefer a browser?** Save [the eight-file exercise](docs/try.html) locally and open it in a browser. Click **View files** to read each sample. Choose **SHA-256** to see the digest for a matching pair. In [the technical case study](docs/index.html), try a second experiment. Change one byte to see a duplicate group disappear. Check 22 browser previews against recorded Python runs. This page operates on samples in memory. The desktop app works on disk.

## A first pass through your own folder

1. **Choose a folder** that you have backed up. Pause sync and close files that other programs might edit.
2. **Duplicates** checks file sizes, then hashes equal-size candidates with SHA-256. Choose **Keep this one** to retain a different path. Clear any copies you want to leave alone.
3. **Review changes** lists every selected move, including selections hidden by search. Check the source and destination. Confirm only when you can account for each move.
4. **Undo** checks the last outstanding batch in that folder. Reopen the same folder after a restart to see its history.

**Staging frees zero bytes.** Copies remain under `.tidystage/held`. The journal records relative paths, file identifiers and digests. Keep it private. Moving files requires hard links on a single local volume. An interruption may leave a partial batch. Read [the recovery limits](docs/recovery.md) before processing working copies.

| Tool | A useful detail |
| --- | --- |
| Organize files | If `txt/agenda.txt` exists, two incoming files with that name get distinct destinations during preview. Including subfolders combines their contents by extension. |
| Batch rename | Choose a prefix, start number, suffix and optional date. Each file keeps its folder and last extension. |
| Privacy | The application uses local process pipes. It has no accounts, analytics or upload service. The desktop scan skips hidden entries, links and common app bundles. |

## For people who script file work

The Python CLI uses the standard library. From the source directory, these commands run a temporary demonstration and two read-only previews.

```sh
python3 -m tidystage demo
python3 -m tidystage dedup ./handover --json --summary
python3 -m tidystage organize ./handover --recursive
```

Use [the command reference](docs/cli.md) for plan checks, recovery and installation. The legacy `escape-files` command remains available. The old permanent deletion flag is disabled.

## Reproduce the checks

```sh
python3 -B -m unittest discover -s tests -v
python3 -B tools/verify_roundtrip.py
```

The second command creates 1,200 small synthetic files, runs each operation and reverses it. In the [recorded run](docs/roundtrip.json), 720 files met the size filter and 240 copies were staged. After each undo, all 1,200 relative paths and SHA-256 digests matched the initial set. See the [test conditions](docs/engineering.md) for limitations.

## Help improve the next build

What would stop you from acting on a preview? A useful report includes an invented folder tree, your platform and the move you expected. Leave out real records, screenshots with names and local journals. See [Contributing](CONTRIBUTING.md) and [Security](SECURITY.md).

TidyStage continues [Escape File Tools](https://github.com/scweos/Escape-file-tools/tree/bfc46e036e1808a424544849a481b9e1e73153ab). [Change history](CHANGELOG.md)

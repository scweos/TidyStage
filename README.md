# TidyStage

**Find duplicate files, choose which copy stays and undo the whole batch.**

[**Try 8 files**](https://scweos.github.io/TidyStage/#try) · [**Trace a Word revision**](https://scweos.github.io/TidyStage/#history) · [How it works](https://scweos.github.io/TidyStage/#architecture) · [繁體中文（臺灣）](README.zh-TW.md)

Two schedules named `agenda.txt` list different rooms. An attachment named `welcome.txt` matches one of them exactly. TidyStage checks the contents before you choose what to keep.

[![Review two matching pairs, stage the copies and restore the original paths](docs/desktop.gif)](https://scweos.github.io/TidyStage/#try)

The browser examples use invented files. No account, installation or upload is needed. **The desktop app moves copies to a holding folder. Staging frees zero bytes.**

## Try a cleanup

1. In the [course handover](https://scweos.github.io/TidyStage/#try), keep the email attachment. Select **Review changes** and check the two destinations.
2. Choose **Stage copies**, then **Review undo**. Confirm the restore and select **Check all 8 files**. Expand a filename to compare the original and restored SHA-256 digests.
3. In the [comparison](https://scweos.github.io/TidyStage/#demo), change Room 204 to 205. One byte changes. One matching pair disappears.

The [Python engine](docs/engineering.md) groups files by size, then computes SHA-256 for equal-size candidates. The browser uses the same fixtures in memory. [Compare 22 previews with recorded Python runs](https://scweos.github.io/TidyStage/#demo) or save the page as a single offline HTML file.

## Which copy did you edit?

[Open the Word example](https://scweos.github.io/TidyStage/#history). Keep **#02** selected and switch between **History A** and **History B**. The four documents are identical across both histories. Only one history includes a step through **#01**.

The experiment records every edit. The desktop app can miss events. **File 0 is the earliest recorded file.** A dashed line indicates a possible source. When several files fit, the app leaves the choice open. A possible source never qualifies a file for cleanup.

[![A Word revision, its source copy and the first recorded file](docs/versions-en.png)](https://scweos.github.io/TidyStage/#history)

### On the desktop

Choose **Versions → Folders → Add folder** and start tracking each folder once. Work as usual in Finder, Word or Excel. Each folder has its own history. You can pause or remove it at any time.

On macOS, closing the window keeps tracking active in the menu bar. **Quit TidyStage** stops all observers. To start at sign-in, move the app to **Applications**, open it there and select **Open at Login** on macOS 13 or later.

**Add Finder copy IDs** on macOS is optional. It writes an extended attribute that can travel with a file. [What the app records](docs/versions.md) · [How the experiment works](experiments/origin/README.md) · [Recovery guide](docs/recovery.md) · [MIT license](LICENSE)

## Getting started

**0.5.0b1 · Source preview.** [Try it online](https://scweos.github.io/TidyStage/#try) or [build from source](CONTRIBUTING.md#desktop-builds). The instructions below are for locally built packages. There is no signed desktop download yet.

[Desktop test runs](https://github.com/scweos/TidyStage/actions/workflows/desktop.yml) exercise the packaged app using temporary files. Clean desktop installations and interactive file choosers still need testing.

Use the language menu at the top right for **English (US)**, **繁體中文（臺灣）**, **Français** or **Українська**. TidyStage remembers your choice on this device.

| System | Open the application | Verification |
| --- | --- | --- |
| macOS 12 or later, Apple silicon or Intel | Open the DMG, drag **TidyStage** into **Applications**, eject the image and open the installed app. | Tested on macOS 15.8 using Apple silicon and Rosetta. Ad hoc signature only. |
| Windows 10/11, x64 | Extract **all** files. Keep `runtime` beside **TidyStage.exe**, then double-click the app. Requires [Microsoft Edge WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/). | The packaged app ran the WebView2 recovery test on Windows Server 2022. Publisher signing is pending. |
| Debian 12 or Ubuntu 24.04 desktop | Open the `.deb` in the system installer, install its dependencies, then open **TidyStage** from Applications. | The package installed and passed the GTK recovery test on Ubuntu 24.04 under a virtual display. Debian verification is pending. |

The desktop packages need no command-line setup. Windows and macOS include the Python runtime. The Linux installer uses system Python, GTK 3 and WebKitGTK 4.1. If the system blocks an untrusted build, use the offline demonstration or wait for a signed release.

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

[Tell us where the sample was unclear](https://github.com/scweos/TidyStage/issues/new?template=trial.md). What would stop you from acting on a preview? A useful report includes an invented folder tree, your platform and the move you expected. Leave out real records, screenshots with names and local journals. See [Contributing](CONTRIBUTING.md) and [Security](SECURITY.md).

TidyStage continues [Escape File Tools](https://github.com/scweos/Escape-file-tools/tree/bfc46e036e1808a424544849a481b9e1e73153ab). [Change history](CHANGELOG.md)

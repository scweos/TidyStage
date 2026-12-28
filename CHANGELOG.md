# Changes

## Unreleased

- Skip recognized sync folders below the selected root and documents with matching Office owner files. Recheck owner files before moving a document.
- Compare two histories of the same four Word files. After undo in the browser, inspect all eight sample digests and save the results as JSON.
- Check both examples offline at phone and desktop widths. Add a separate Mac signing rehearsal and notarization checks.

## 0.5.0b1 · Background tracking

- Track separate local folders at the same time. Pause, resume or remove each one independently.
- On macOS, close the window and reopen it from the menu bar. Enable Open at Login on macOS 13 and later.
- Choose US English, Traditional Chinese (Taiwan), French or Ukrainian. The desktop app remembers the language locally.
- Build and verify a universal Mac disk image. Developer ID signing and notarization are pending.

## 0.4.0b1 · Versions

- Track a selected local folder and its subfolders while TidyStage runs. Reopen the last enabled folder on launch.
- Trace copies, edits and renames. Review possible Word and Excel sources separately from duplicate cleanup.
- On macOS, opt into Finder copy IDs and reveal available versions in Finder.
- Pause the observer or clear local history. [Storage and limits](docs/versions.md)

## 0.3.0rc2 · File comparison

- Review matching files side by side and open a group to inspect its full SHA-256 digest.
- Separate the copy that stays from those marked for staging.
- Open the eight-file sample in a browser, inspect the files, choose a keeper, stage copies and reverse the changes in memory.
- Refresh the desktop and standalone case study in English and Traditional Chinese (Taiwan).
- Keep the existing planner, on-disk format and recovery checks.

## 0.3.0rc1 · TidyStage Desktop

- Open a folder through the system picker, choose a keeper, search a preview, move selected files and recover the most recent batch in that folder.
- Added a temporary course-handover exercise, desktop help, a light and dark theme, and English with Traditional Chinese (Taiwan).
- Added native hosts for macOS, Windows and Linux. The Python worker runs locally and shares its planners and journal with the CLI.
- Added 20 desktop tests and native self-test entry points. The Windows and Linux packages still need desktop acceptance testing.
- Updated the offline case, source excerpts and architecture diagrams. The CLI remains available separately.

## 0.2.0rc1 · Candidate

- Proposed name TidyStage. Both `tidystage` and `escape-files` console commands use the same CLI.
- Added a disposable eight-file demo, JSON previews, path-free summary output and optional plan matching.
- Reserved pending destinations so a recursive preview no longer proposes the same target for multiple inputs. Files already in position are left alone.
- Added local staging, a recovery journal and last-batch undo. **Breaking change.** The permanent `--delete` option is rejected. `--apply` stages copies without releasing storage. The older `--no-dry-run` spelling still works for organize and rename.
- Discovery now excludes symlinks and multi-link files. Operational failures return a nonzero status. CLI output and internal Python function signatures changed.
- Added tests, an offline bilingual demo and a proposed multi-platform test workflow. A hosted CI run and a public release are separate steps.

## 0.1.0 · Escape File Tools

[Source baseline](https://github.com/scweos/Escape-file-tools/tree/bfc46e036e1808a424544849a481b9e1e73153ab). Python CLI for duplicate detection, organization and batch renaming.

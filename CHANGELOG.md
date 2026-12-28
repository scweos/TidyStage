# Changes

## 0.2.0rc1 · Candidate

- Proposed name TidyStage. Both `tidystage` and `escape-files` console commands use the same CLI.
- Added a disposable eight-file demo, JSON previews, path-free summary output and optional plan matching.
- Reserved pending destinations so a recursive preview no longer proposes the same target for multiple inputs. Files already in position are left alone.
- Added local staging, a recovery journal and last-batch undo. **Breaking change.** The permanent `--delete` option is rejected. `--apply` stages copies without releasing storage. The older `--no-dry-run` spelling still works for organize and rename.
- Discovery now excludes symlinks and multi-link files. Operational failures return a nonzero status. CLI output and internal Python function signatures changed.
- Added tests, an offline bilingual demo and a proposed multi-platform test workflow. A hosted CI run and a public release are separate steps.

## 0.1.0 · Escape File Tools

[Source baseline](https://github.com/scweos/Escape-file-tools/tree/bfc46e036e1808a424544849a481b9e1e73153ab). Python CLI for duplicate detection, organization and batch renaming.

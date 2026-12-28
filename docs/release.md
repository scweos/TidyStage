# 0.3.0rc2 · release review

## Package contents

- The universal Mac ZIP and disk image contain a Cocoa app and the Python runtime. The local build has an ad hoc signature.
- The Windows ZIP contains a GUI executable, WebView2 loader and embedded CPython. Users must extract the whole folder. The executable is unsigned.
- The Debian package installs an application launcher and declares its Python, GTK and WebKitGTK dependencies.
- The portable Python command, source code and offline case study provide separate ways to inspect the behavior.

## Sign-off before a public release

- [ ] Verify name availability again. Update links, package metadata and current documentation if the repository is renamed. Preserve the original commit reference.
- [ ] Run all hosted workflows on the proposed commit. Check skipped tests, the sample round trip and the native file chooser on a clean installation of each target.
- [ ] Reproduce an interrupted operation, an occupied destination, a read-only location, insufficient space and a volume without hard links. Check the recovery instructions against the result.
- [ ] Verify that the command line and the desktop present the same content groups given the same scan scope. Review the English and Traditional Chinese layouts with a keyboard and assistive technology.
- [ ] Sign the Mac app and nested code with a Developer ID certificate, enable the hardened runtime and complete [Apple notarization](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution). Verify the downloaded package on another Mac.
- [ ] Sign and timestamp the Windows executable, verify its publisher and test the [WebView2 runtime requirement](https://learn.microsoft.com/en-us/microsoft-edge/webview2/concepts/distribution) on a clean Windows desktop.
- [ ] Test installation, upgrade, opening, undo and removal on Debian and Ubuntu. Retain checksums and signature records for final packages.
- [ ] Review security reporting, privacy, licenses, the release notes and download links. Ensure the public site contains only intended assets.
- [ ] Rebuild from the release commit and calculate final checksums after signing. Publish only verified platforms. Label any trial release as a pre-release and record outstanding limitations.

## Migration

`escape-files` remains a command alias. `--delete` now returns an error. In deduplication, `--apply` stages copies without releasing space. `--no-dry-run` continues to write changes for organization and renaming. Users of scripts should check the new output, exit codes and recovery behavior on a disposable copy first.

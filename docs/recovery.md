# Recovery and limits

Use a trusted local working copy, a separate backup and one writer at a time. Keep the application outside the directory you are reorganizing. A repository root, shared upload directory or live sync folder is a poor first test.

## What the application records

1. The planner takes a sorted snapshot. It skips links, multi-link files, special files, recognized offline placeholders, other devices and reserved metadata directories. Permission and I/O errors stop processing. An ignored directory is counted once. Skips are not an inventory.
2. The preview reserves destinations in memory, including case-folded and Unicode-normalized target names. A name already in use can get a numeric suffix. The preview creates no directories.
3. With `--apply`, a per-root lock prevents another cooperating process from applying to that same root. Files are rechecked. A manifest containing relative paths, original inode numbers and SHA-256 digests is flushed under `.tidystage/` before moving anything.
4. A move creates a hard link at an unused destination and then unlinks the old name. The two operations are separate. The filesystem must support hard links on the same volume. No copy-and-delete fallback is used.
5. A successful batch has a numbered JSON journal. The latest outstanding batch is undone first. Preview `undo`, then supply `--apply` to restore. Repeated undo works back through history. Empty directories, history and completed `.undone` entries remain.

## What can stop a restore

Undo checks file identity and contents before moving files back. It refuses to replace a file at the original path. Save any new work separately before deciding what to do. Do not edit a manifest to force a move. A plan ID detects planning changes. It is not a digital signature.

A batch is **not atomic**. A failed batch can leave a `.pending` journal. Stop other writers, back up the current folder including its hidden state, then preview `undo`. Files still at the original location are checked and left there. If a crash left both links, a damaged journal or a missing file, restore from your independent backup or seek local support. A stale `busy` file requires checking that no process is running before moving that marker aside. Never discard the entire state folder to clear a lock.

## Privacy and scope

Staging retains the full data. It frees zero bytes and is not encryption, a recycle bin or a retention policy. A cloud client may sync hidden files and logs independently. Avoid overlapping roots, concurrent modifications, untrusted directories, network drives and elevated privileges. This CLI does not defend against adversarial filesystem races. Use `--summary` for counts and synthetic names in bug reports.

## 中文操作要点

请用可信的本机目录和独立备份。程序先记录清单，再用同卷硬链接移动文件。整批操作无法保证原子性。失败后先停止写入，完整备份当前目录及隐藏记录，再预览 `undo`。文件缺失、两处名称同时存在或日志损坏时，不强行修改记录。暂存不会释放空间，撤回会保留空目录和历史记录。不要用清空 `.tidystage` 的方式解除锁定。

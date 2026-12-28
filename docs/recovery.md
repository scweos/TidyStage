# Recovery and limits

Use a trusted local working copy, a separate backup and one writer at a time. Keep the application outside the directory you are reorganizing. A repository root, shared upload directory or live sync folder is a poor first test.

## From the desktop

Select the same local folder, then choose **Undo**. Review all paths and confirm the restore. A full batch must be restored together. An edited file, an occupied original path or missing journal data stops the operation. Reselect the same folder after a restart. The sample lives only for the current session.

## Working folders

Cleanup skips common sync folder names even below the chosen root, `.icloud` placeholders, Office owner files (`~$`) and documents with recognized owner files. A newly detected owner file can also stop a move or undo. Close the document, wait for the editor to release it and preview again. Never delete a lock file to force an operation. Name checks can miss a renamed sync folder or an open document, and may skip a local folder named Dropbox.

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

## 復原時的注意事項

桌面版請重新選取同一個資料夾，按「復原」，逐一確認路徑後再復原。復原時須一次處理整批檔案。重新開啟程式後，只要原本的資料夾與操作紀錄仍在，就能查閱尚未復原的批次。練習用的範例檔案會在離開範例或結束程式時清除。

請選擇可信任的本機資料夾，並另外備份。程式先寫入操作清單，再透過同一磁碟區的硬連結移動檔案。整批操作可能中途停止。失敗後先停止寫入，完整備份目前資料夾及隱藏紀錄，再預覽 `undo`。檔案遺失、兩處名稱同時存在或操作紀錄損壞時，請勿自行更動紀錄。暫存不會釋放空間，復原會保留空資料夾和歷史紀錄。請勿用清空 `.tidystage` 的方式解除鎖定。

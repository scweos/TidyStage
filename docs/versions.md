# File history

Select **Versions → Choose folder → Start tracking**. For another folder, use **Versions → Folders → Add folder** and start tracking there too. Files in its subfolders are included. Changes appear after the file has settled. **Pause** stops observation. **Clear history** also forgets the folder’s version records.

On a Mac, **Add Finder copy IDs** writes a small extended attribute to eligible files. It is off by default. Use it to distinguish identical copies in Finder. It does not change document bytes. The ID may travel with a copy, including one shared outside the folder. Clearing history removes matching IDs only from unchanged files TidyStage can still identify in the folder. A moved, edited or exported file may keep an ID.

## Read a trail

| Display | Meaning |
| --- | --- |
| First recorded · 0 | The earliest available entry for this trail. A document may have an earlier history elsewhere. |
| Copy ID matched | The new file inherited a tracked file’s ID and matches its SHA-256 digest. A missing intermediate copy is still possible. |
| Moved or renamed • Edited | The file retained its observed identity. |
| Dashed line | A possible source based on an Office editing session, matching bytes, similar content, a retained ID or a path replacement. |
| Multiple matches | Several plausible inputs. The app leaves the source undecided. |

Choose a file to see the trail. Expand **How it matched** for the evidence. On macOS, the folder button reveals an available file in Finder. It cannot reopen a past version that no longer exists. History never authorizes cleanup.

## Data and limits

Each approved folder has an independent observer and database. Parent and child folders cannot both be added. Version trails stop at the folder boundary. A move between two tracked folders does not establish a source link. A new folder starts with a baseline. Earlier copy order is unknown.

On launch TidyStage checks each saved path and directory identity before resuming. Missing or replaced folders stay unavailable. Reconnect the drive and select the saved folder to retry. Paused folders stay paused. **Remove** takes a folder off the list and stops observation. Its existing history is available if you choose it again. To erase that history use **Clear history** instead.

On macOS the menu bar opens the window, shows the number of active folders and offers **Open at Login** on macOS 13 or later. Install in Applications before enabling it. On macOS 12 use Login Items in System Preferences. Closing a window keeps the app running on the Mac. Quitting ends the session. On Windows and Linux keep the desktop app open. Edits between scans, during a pause or while the app is closed may go unrecorded.

On macOS, FSEvents schedules a fresh check. A periodic check covers missed notifications. Windows and Linux use periodic checks. A scan reads metadata first and hashes changed files. It skips hidden folders, links, known cloud locations, unavailable placeholders, protected packages and files over 512 MiB. Use a smaller folder for more than 10,000 eligible files. Tracking stops at 60,000 recorded entries. Keep the folder on a local disk. Cloud and network paths cannot all be identified.

For modern Word and Excel files, the observer compares short samples of paragraphs or cells. It observes the names of Office owner files when present and does not read their contents. It does not install Office macros, read the clipboard or control other applications. Office files may use common templates, lose identifiers or be saved without an owner file. Encrypted documents and older binary formats have no content comparison beyond the file digest. Sample limits include 64 MiB per Office archive, 3 MiB of XML, eight sheets and 192 distinct values. A missing link stays unknown.

The private SQLite database contains relative paths, file identities, observation times, relationships, SHA-256 digests and keyed content fingerprints. The local folders.json list stores approved paths and identifiers. A legacy last.json entry can seed this list on upgrade. Language preferences are in language.json. No document body is saved. Event digests link consecutive records to detect inconsistent local changes. A person who controls the database can replace the entire history. The desktop app has no blockchain or network dependency. Keep independent backups.

| System | Local history |
| --- | --- |
| macOS | `~/Library/Application Support/TidyStage/Versions` |
| Windows | `%LOCALAPPDATA%\TidyStage\Versions` |
| Linux | `~/.local/state/tidystage/versions` |

## 繁體中文（臺灣）

選「版本」→「選擇資料夾」→「開始追蹤」。要增加其他資料夾，選「資料夾」→「加入資料夾」。子資料夾會一併追蹤，不必重複加入。各資料夾分開記錄，跨資料夾複製時無法直接追溯來源。

重新開啟時，程式會檢查各資料夾的路徑和識別碼，略過已暫停或無法開啟的資料夾。若已重新接上外接硬碟，可從清單選取該資料夾再試一次。「移除」會停止追蹤並保留紀錄。要一併刪除版本紀錄，請選「清除紀錄」。

Mac 版關閉視窗後會留在選單列。要停止全部追蹤，請選「結束 TidyStage」。macOS 13 以上可在選單列勾選「登入時開啟」。macOS 12 請用「系統偏好設定」的「登入項目」。Windows 和 Linux 版請保持程式開啟。

Mac 版可勾選「加入 Finder 副本識別碼」。識別碼寫在檔案的延伸屬性裡，複製或分享檔案時可能一併保留。清除紀錄時，只會移除仍在資料夾內且未變更的檔案所帶的對應識別碼。

0 號代表最早記錄的檔案。虛線代表推測。若多份文件都符合，程式會列出候選檔案。選取檔名旁的資料夾圖示，即可在 Finder 中查看仍在原處的檔案。

Word 和 Excel 的「另存新檔」可能不會保留原本的識別碼。程式會參考暫存檔的變動，並比對段落或儲存格。不需安裝巨集。舊版二進位格式或加密文件僅能比對整份檔案的摘要。

紀錄存放在本機，包含檔名、路徑、時間、檔案識別碼、來源關係和摘要，不保存文件全文。程式關閉、暫停或檔案快速連續變動時，可能漏記。版本紀錄無法還原舊檔，請另外備份。請勿在雲端同步資料夾內使用。

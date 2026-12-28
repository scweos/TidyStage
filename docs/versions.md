# File history

Select **Versions → Choose folder → Start tracking**. Leave TidyStage running with that local folder selected. Files in its subfolders are included. Changes appear after the file has settled. **Pause** stops observation. **Clear history** also forgets the folder’s version records.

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

The desktop app observes one selected local folder. It reopens the last enabled folder on launch if the path and directory identity still match. Switching folders closes the previous observer. A previously enabled folder resumes when selected again. Pause before leaving a folder to disable automatic resumption. Operations between checks, while paused or while the app is closed can be missed. An existing folder starts with a baseline. Its earlier copy order is unknown.

On macOS, FSEvents schedules a fresh check. A periodic check covers missed notifications. Windows and Linux use periodic checks. A scan reads metadata first and hashes changed files. It skips hidden folders, links, known cloud locations, unavailable placeholders, protected packages and files over 512 MiB. Use a smaller folder for more than 10,000 eligible files. Tracking stops at 60,000 recorded entries. Keep the folder on a local disk. Cloud and network paths cannot all be identified.

For modern Word and Excel files, the observer compares short samples of paragraphs or cells. It observes the names of Office owner files when present and does not read their contents. It does not install Office macros, read the clipboard or control other applications. Office files may use common templates, lose identifiers or be saved without an owner file. Encrypted documents and older binary formats have no content comparison beyond the file digest. Sample limits include 64 MiB per Office archive, 3 MiB of XML, eight sheets and 192 distinct values. A missing link stays unknown.

The private SQLite database contains relative paths, file identities, observation times, relationships, SHA-256 digests and keyed content fingerprints. The last folder path is stored separately to support reopening. No document body is saved. Event digests link consecutive records to detect inconsistent local changes. A person who controls the database can replace the entire history. The desktop app has no blockchain or network dependency. Keep independent backups.

| System | Local history |
| --- | --- |
| macOS | `~/Library/Application Support/TidyStage/Versions` |
| Windows | `%LOCALAPPDATA%\TidyStage\Versions` |
| Linux | `~/.local/state/tidystage/versions` |

## 繁體中文（臺灣）

選「版本」→「選擇資料夾」→「開始追蹤」。在 TidyStage 開著這個資料夾時，子資料夾也會一起追蹤。重新啟動程式後，會嘗試繼續追蹤上次啟用的資料夾。若不希望自動繼續，先按「暫停」。

Mac 版可勾選「加入 Finder 副本識別碼」。識別碼寫在檔案的延伸屬性裡，複製或分享檔案時可能一併保留。清除紀錄時，只會移除仍在資料夾內且未變更的檔案所帶的對應識別碼。

0 號代表最早記錄的檔案。虛線代表推測。若多份文件都符合，程式會列出候選檔案。選取檔名旁的資料夾圖示，即可在 Finder 中查看仍在原處的檔案。

Word 和 Excel 的「另存新檔」可能不會保留原本的識別碼。程式會參考暫存檔的變動，並比對段落或儲存格。不需安裝巨集。舊版二進位格式或加密文件僅能比對整份檔案的摘要。

紀錄存放在本機，包含檔名、路徑、時間、檔案識別碼、來源關係和摘要，不保存文件全文。程式關閉、暫停或檔案快速連續變動時，可能漏記。版本紀錄無法還原舊檔，請另外備份。請勿在雲端同步資料夾內使用。

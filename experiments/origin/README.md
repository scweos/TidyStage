# Which copy did you edit?

Open [index.html](index.html) in a current browser. The page works offline. It uses four invented Word documents. It never asks for access to your own files.

A course coordinator has two copies of the same lab schedule. Someone changes Room 204 to Room 206. Which document did that person open?

## Reproduce the ambiguity

1. Select **#02 Revised schedule.docx** and **Files only**. Compare the room numbers. Both earlier copies are possible starting points.
2. Choose **History A**. The editor opened **#01 Lab copy.docx**, a copy of **#00 Course plan.docx**.
3. Choose **History B**. The editor opened **#00** directly. The four documents match their counterparts in A byte for byte. The two histories disagree about the source of #02.
4. Select **#03**. Its immediate parent is #02 in both histories. The path back to #00 depends on the history.
5. To run a new edit, select **#01** and expand **Try it yourself**. Change the room to **305**, then save the Word file and the history. Select **#00** and repeat. Save each pair in a separate folder. Compare the two new documents and the `parent` fields in their last records. The documents are identical. The parent IDs differ.

Each new edit starts from one of the four fixtures. Changing the selected file, history or language clears the preview. The saved JSON is separate from the document. Opening the Word file elsewhere will not carry the history forward.

## How the evidence works

| Question | Evidence | Limit |
| --- | --- | --- |
| Do these copies contain the same bytes? | Length, SHA-256 and a byte comparison in the fixture generator | Identical copies can have different histories. |
| Which copy was used? | A fresh ID for each output and the ID of the specific input read by this program | Word, Finder and other apps can make changes outside this experiment. |
| What is the earliest file? | Follow recorded parent IDs to the first registration | Earlier activity is unknown. |
| Does the log match the saved checkpoint? | Recalculate each event digest in order, compare the last digest with the saved transaction input | The test network is temporary. There is no outside witness to identity, time or truth. |

`parent` records the document used in a particular edit. `previous` links consecutive log entries. History B makes the distinction visible. The immediately preceding operation produced #01, yet the editor used #00.

`origin.py` records the input digest, output digest, chosen parent, root, action and event order. `sample.py` creates both sets of small DOCX files in fresh temporary directories. `edit.js` edits only the controlled, uncompressed Word fixtures, replacing a three-digit room number and updating the ZIP checksums. The file picker, desktop cleanup engine and cloud services play no part in this experiment.

`checkpoint.py` uses an isolated [eth-tester](https://github.com/ApeWorX/eth-tester) PyEVM instance. It places a 32-byte log digest in the input of each of two zero-value transactions. It reads back the input, status and block membership during the build. The browser checks the supplied files and records against a saved copy of the transaction input. It has no connection to a live ledger. A new in-browser edit is local and has no transaction. A replacement of the entire package could replace the evidence as well. A dishonest recorder could supply a false account of an event from the outset.

## Developer checks

Run from this directory. The ten unit tests use only the Python standard library.

```sh
python3 -B -m unittest discover -s . -p 'test_origin.py' -v
```

To check a downloaded revision, keep the four original samples together in a folder named `Word`. Supply the paths to the exported JSON and the matching new DOCX. The checker reconstructs the room edit and compares the full document. A successful check establishes internal consistency only.

```sh
python3 -B verify_export.py Word 'Room 305 history.json' 'Room 305.docx'
```

Rebuilding the page requires the full TidyStage source tree for the icon and font. Use a separate Python 3.12 environment. The optional dependencies in `requirements-test.txt` are used only for the test chain. A new build generates fresh identifiers and receipts.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-test.txt
.venv/bin/python -B build.py
```

On Windows use `.venv\Scripts\python.exe` for the last two commands. The desktop application and command-line tool have no dependency on this experiment.

## 繁體中文（臺灣）

用瀏覽器開啟 `index.html`，按右上角的「繁體中文」。先選 #02，依序切換「只看檔案」、「紀錄 A」和「紀錄 B」。兩組成品逐一比對都相同，這次改教室用的檔案卻不同。

再選 #01，展開「自己試試看」，把教室改成 305，下載 Word 檔和操作紀錄。換成 #00 重做一次，兩組檔案請分開存放。兩份新檔內容相同，操作紀錄最後一筆的 `parent` 會指向不同的來源。

#00 代表最早登記的檔案。登記前的來源、事後在 Word 或 Finder 進行的操作，都無從確認。測試鏈只記錄兩組範例各自的摘要，沒有使用公鏈。你在頁面上建立的新版本只會留在分頁裡，切換前請先下載。這項實驗不參與重複檔案的清理。

"use strict";
const $ = (q) => document.querySelector(q),
  el = (id) => document.getElementById(id);
const paths = {
  versions:
    "M6 8v8M7 12h6a5 5 0 0 0 5-5M9 5a3 3 0 1 1-6 0 3 3 0 0 1 6 0M9 19a3 3 0 1 1-6 0 3 3 0 0 1 6 0M21 5a3 3 0 1 1-6 0 3 3 0 0 1 6 0",
  pause: "M8 5v14m8-14v14",
  equal: "M6 9h12M6 15h12",
  reset: "M3 10a9 9 0 1 1 2 8M3 3v7h7M12 7v6l3 1",
  fingerprint:
    "M4 8C6 2 16 0 20 7M2 14C2 5 15 2 20 11l1 5M7 21c2-2 3-7 3-9s4-3 4 1c0 2 0 5 2 8M12 15a15 15 0 0 1-1 7M4 18c2-3 1-5 2-7 3-6 11-4 11 2 0 2 .5 4 2 6",

  dedup:
    "M9 8h10a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H9a2 2 0 0 1-2-2v-9a2 2 0 0 1 2-2ZM16 5v-.5A1.5 1.5 0 0 0 14.5 3h-10A1.5 1.5 0 0 0 3 4.5v10A1.5 1.5 0 0 0 4.5 16H5",
  organize: "M3 4h7v6H3zM14 4h7v6h-7zM3 14h7v6H3zM14 14h7v6h-7z",
  rename: "M15 5l4 4M4 16 16 4a2.8 2.8 0 0 1 4 4L8 20l-5 1 1-5ZM13 21h8",
  undo: "M3 11a9 9 0 1 1 2 7M3 5v6h6M12 7v5l3 1.5",
  help: "M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0ZM9 9a3 3 0 1 1 4.5 2.6Q12 12.5 12 14M12 17h.01",
  shield: "M12 2 4 5v6q0 7 8 11 8-4 8-11V5ZM8.5 11.5l2.5 2.5 4.5-5",
  folder: "M2 7V5a1 1 0 0 1 1-1h6l3 3h8a2 2 0 0 1 2 2v1H5L2 19V7ZM2 19h17l3-9",
  file: "M6 2h8l5 5v15H5V2h1ZM13 3v5h5M9 13h6M9 17h4",
  right: "m9 5 7 7-7 7",
  left: "m15 5-7 7 7 7",
  arrow: "M3 12h17M14 6l6 6-6 6",
  check: "m4 12 5 5L20 6",
  complete: "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0ZM7 12l3 3 7-7",
  search: "M18 10a7.5 7.5 0 1 1-15 0 7.5 7.5 0 0 1 15 0Zm-2 6 5 5",
  lock: "M5 11h14v10H5zM8 11V7a4 4 0 0 1 8 0v4M12 15v2",
  play: "M7 4v16l13-8Z",
  moon: "M21 15A9 9 0 0 1 9 3a9.5 9.5 0 1 0 12 12Z",
  sun: "M17 12a5 5 0 1 0-10 0 5 5 0 0 0 10 0ZM12 2v2M12 20v2M2 12h2M20 12h2M5 5l1 1M18 18l1 1M19 5l-1 1M6 18l-1 1",
  warn: "M12 3 2 21h20ZM12 9v5M12 17h.01",
  refresh:
    "M4 11a8 8 0 0 1 14-5l2 2M20 3v5h-5M20 13a8 8 0 0 1-14 5l-2-2M4 21v-5h5",
  globe:
    "M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0ZM3 12h18M12 3c-5 4-5 14 0 18 5-4 5-14 0-18Z",
  box: "m3 7 9-5 9 5v10l-9 5-9-5ZM3 7l9 5 9-5M12 12v10M7.5 4.5l9 5",
};
function icon(n, cls = "") {
  return `<svg class="ico ${cls}" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="${paths[n]}"/></svg>`;
}
function escapeHTML(v) {
  return String(v ?? "")
    .replace(
      /[&<>"']/g,
      (c) =>
        ({
          "&": "&amp;",
          "<": "&lt;",
          ">": "&gt;",
          '"': "&quot;",
          "'": "&#39;",
        })[c],
    )
    .replace(/[\u202a-\u202e\u2066-\u2069]/g, "�");
}
const esc = escapeHTML,
  doc = document.documentElement,
  panel = el("panel");
const trial = window.TidyTrial;
let locale = doc.lang === "zh-TW" ? "zh-TW" : "en-US",
  tw = doc.lang === "zh-TW",
  dark = false,
  landing = false;
function L(en, tc, fr, uk) {
  if (tw) return tc;
  if (locale === "fr-FR") return fr ?? catalog[en]?.[0] ?? en;
  if (locale === "uk-UA") return uk ?? catalog[en]?.[1] ?? en;
  return en;
}
const title = (k) =>
  ({
    versions: L("File versions", "檔案版本"),
    dedup: L("Find duplicates", "找出重複檔案"),
    organize: L("Organize files", "分類整理"),
    rename: L("Batch rename", "批次重新命名"),
    undo: L("Undo a batch", "復原上一批"),
  })[k];
const explain = (k) =>
  ({
    dedup: L(
      "Compare file contents and choose which copy stays in place.",
      "比對檔案內容，選擇要留在原處的檔案。",
    ),
    organize: L(
      "Group files in folders by extension. Review any changes to existing names.",
      "依副檔名分類，預覽檔案位置與同名檔案的處理方式。",
    ),
    rename: L(
      "Number files in path order. Each file keeps its folder and last extension.",
      "按路徑順序編號，保留原資料夾與最後一個副檔名。",
    ),
    undo: L(
      "Review the most recent batch in this folder before restoring it.",
      "先檢查這個資料夾最近一次的操作，再決定是否復原。",
    ),
  })[k];
let restoreScroll = null;
let state = null,
  plan = null,
  busy = "",
  mode = "dedup",
  version = "",
  done = null,
  problem = "",
  chosen = new Set(),
  query = "",
  page = 0,
  waitingKeep = null;
const prefs = {
  dedup: { recursive: true },
  organize: { recursive: false },
  rename: {
    recursive: false,
    prefix: "File_",
    start: 1,
    suffix: "",
    date: false,
  },
  undo: {},
};
const submit = (x) => {
  if (trial) return trial.send(x);
  if (window.chrome?.webview) window.chrome.webview.postMessage(x);
  else window.webkit.messageHandlers.stage.postMessage(x);
};
if (!trial && window.chrome?.webview)
  window.chrome.webview.addEventListener("message", (e) =>
    window.receive(e.data),
  );
const button = (id, label, name = "", cls = "", extra = "") =>
  `<button type="button" data-go="${id}" class="${cls}" ${extra}>${name ? icon(name) : ""}${label ? " <span>" + label + "</span>" : ""}</button>`;
const fmt = (n) => new Intl.NumberFormat(locale).format(n);
function bytes(n) {
  let i = 0;
  while (n >= 1024 && i < 4) {
    n /= 1024;
    i++;
  }
  return (
    (i
      ? n.toLocaleString(locale, {
          maximumFractionDigits: n >= 100 ? 0 : 1,
          minimumFractionDigits: n >= 100 ? 0 : 1,
        })
      : fmt(n)) +
    " " +
    ["B", "KiB", "MiB", "GiB", "TiB"][i]
  );
}
const file = (p) => `<bdi class="path">${esc(p)}</bdi>`;
const sampleLabel = () => L("Course handover", "課程交接範例");
const choose = () =>
  button("choose", L("Choose folder", "選擇資料夾"), "folder", "primary");
const sample = () =>
  button("sample", L("Try a sample", "試用範例"), "play", "border");
function request(op, fields = {}) {
  if (busy) return;
  busy = op;
  done = null;
  problem = "";
  render();
  submit(JSON.stringify({ op, ...fields }));
}
function preview() {
  query = "";
  page = 0;
  waitingKeep = null;
  request("preview", { settings: { action: mode, ...prefs[mode] } });
}
function reset() {
  query = "";
  page = 0;
  plan = null;
  problem = "";
  done = null;
  waitingKeep = null;
  chosen.clear();
}
function issue(k) {
  const errors = {
    overlap: [
      "This folder overlaps a saved folder. Remove the other one first.",
      "這個資料夾與清單中的資料夾重疊。請先從清單移除其中一個。",
    ],
    versions: [
      "Could not read local history. Check the folder and reopen TidyStage.",
      "無法讀取本機紀錄。請確認資料夾後重新開啟 TidyStage。",
    ],
    scope: [
      "Choose a smaller local working folder. Home, system, package and storage roots are protected.",
      "請在本機選擇要整理的子資料夾。為了保護檔案，無法直接選取個人專屬資料夾、系統資料夾、應用程式套件或整個磁碟區。",
    ],
    cloud: [
      "Choose a local backup copy outside cloud storage.",
      "請選擇雲端同步範圍以外的本機備份。",
    ],
    repo: [
      "Use a working copy outside the Git repository.",
      "請選擇 Git 儲存庫以外的工作副本。",
    ],
    stale: [
      "The files or destinations have changed. Review a fresh preview.",
      "檔案或目的地已變更，請重新預覽。",
    ],
    occupied: [
      "An original path is occupied. Save the newer file separately, then preview again.",
      "原路徑已有檔案。請將新檔另存到其他位置，再重新預覽。",
    ],
    edited: [
      "A file has changed since the move. Save a copy and check your backup before restoring.",
      "檔案移動後曾被修改或替換。請先另存副本並核對備份。",
    ],
    names: [
      "Check filenames and shorten the prefix or suffix. Avoid slashes, control characters and reserved names.",
      "請檢查檔名、縮短前後綴，並避開斜線、控制字元與系統保留名稱。",
    ],
    permission: [
      "Access was denied. Close open files and choose a folder you can read and write.",
      "無法存取。請關閉開啟中的檔案，並選擇有讀寫權限的資料夾。",
    ],
    missing: [
      "A file or folder is missing. Check your backup before continuing.",
      "找不到檔案或資料夾，請先核對備份。",
    ],
    pending: [
      "A batch stopped partway through. Back up the entire folder including .tidystage. Preview Undo to see what can be restored.",
      "有一批操作尚未完成。請先備份整個資料夾（含 .tidystage），再預覽可以復原的項目。",
    ],
    busy: [
      "Another operation may be running. Check for another window or an interrupted batch. Keep the hidden journal.",
      "其他視窗可能正在執行操作，或上次操作曾中斷。請保留隱藏的操作紀錄。",
    ],
    history: [
      "The recovery journal could not be verified. Keep it intact and check your backup.",
      "無法驗證復原紀錄，請保留紀錄並核對備份。",
    ],
    volume: [
      "This location must support hard links on the same volume. Choose a local working copy.",
      "儲存位置必須支援同一磁碟區內的硬連結。請選擇本機工作副本。",
    ],
    full: [
      "There is not enough disk space to record this batch.",
      "磁碟空間不足，無法寫入本批操作紀錄。",
    ],
    confirm: [
      "Review the plan and choose at least one change.",
      "請檢查預覽結果，並至少選取一個項目。",
    ],
    io: [
      "Check folder permissions and free space.",
      "操作已停止。請檢查權限、可用空間與上一批操作紀錄。",
    ],
    engine: [
      "The local engine stopped. Reopen TidyStage and check Undo before retrying.",
      "本機程式已停止。請重新開啟 TidyStage，並先查看復原紀錄。",
    ],
    refused: [
      "The plan could not be verified. Check your files and preview again.",
      "無法確認操作內容，請檢查檔案後再預覽。",
    ],
  };
  return L(...(errors[k] || errors.refused));
}
window.receive = (m) => {
  if (typeof m === "string") m = JSON.parse(m);
  if (m.kind === "language") {
    if (m.error) {
      problem = "permission";
      render();
    }
    return;
  }
  if (!trial && m.watches) {
    watched = m.watches;
    if (m.kind === "watchList") {
      if (
        state &&
        state.recording &&
        !watched.some((x) => x.active && x.path === state.folder)
      ) {
        state.recording = false;
        if (vdata) vdata.active = false;
        render();
        refreshHistory(true);
      }
      return foldersPanel();
    }
  }
  if (m.kind === "progress") {
    meter(m);
    return;
  }
  if (!trial && m.kind === "locateMiss") {
    if (mode === "versions") {
      problem = "missing";
      render();
      refreshHistory(true);
    }
    return;
  }
  if (!trial && m.kind === "versionView") return vreceive(m);
  const operation = busy;
  busy = "";
  if (m.kind === "hello") {
    version = m.version;
    if (trial) return request("sample");
    platform = m.system;
    useLocale(m.locale);
    if (m.resume && auto) {
      mode = "versions";
      return request("resumeVersions");
    }
    render();
    return;
  }
  if (m.kind === "dismiss") {
    render();
    return;
  }
  if ("sample" in m)
    state = {
      folder: m.folder,
      sample: m.sample,
      batches: m.batches,
      pending: m.pending,
      name: m.name,
      exercise: !!m.exercise,
      recording: !!m.recording,
    };
  if (
    !trial &&
    ["versionPause", "versionStart", "versionClear"].includes(m.kind)
  ) {
    cleared = m.left || 0;
    updateHistory(m.view);
    return;
  }
  if (m.kind === "folder") {
    if (!trial) vreset();
    landing = false;
    reset();
    if (state.pending) mode = "undo";
    if (mode === "versions") {
      render();
      return refreshHistory(true);
    }
    if (mode === "dedup" || mode === "undo" || state.sample) preview();
    else render();
    return;
  }
  if (m.kind === "error") {
    reset();
    if (operation === "resumeVersions" && !state) mode = "dedup";
    problem = m.code === "cancel" ? "" : m.code;
    if (mode === "versions" && !vdata && state && m.code !== "overlap")
      vdata = { issue: "history", items: [], trail: [], total: 0, count: 0 };
    render();
    return;
  }
  if (m.kind === "plan") {
    plan = m.plan;
    plan.journal = m.journal;
    chosen = new Set(
      plan.moves
        .map((v, i) => i)
        .filter((i) => !waitingKeep || !waitingKeep.has(plan.moves[i].from)),
    );
    waitingKeep = null;
  }
  if (m.kind === "done") {
    reset();
    done = m;
  }
  render();
};
const tools = () => [
  ["dedup", L("Duplicates", "重複檔案")],
  ...(trial ? [] : [["versions", L("Versions", "版本")]]),
  ["organize", L("Organize", "分類整理")],
  ["rename", L("Rename", "重新命名")],
  ["undo", L("Undo", "復原")],
];
function nav() {
  const hasPlan = state && !landing;
  const sampleAction = state?.sample
    ? L("Reset sample", "重設範例")
    : L("Try a sample", "試用範例");
  const tool = (id, k, name) =>
    button(id, "", k, "slot", `aria-label="${name}" title="${name}"`);
  el("bar").innerHTML =
    `<div class="brand">${el("icon").innerHTML}TidyStage</div>
    <nav aria-label="${L("Tools", "檔案工具")}">${tools()
      .map(([k, t]) =>
        button(
          k,
          t,
          k,
          (k === mode ? "current " : "") +
            (k === "versions" && !trial && watched.some((x) => x.active)
              ? "running"
              : ""),
          `title="${title(k)}" aria-label="${title(k)}" aria-pressed="${k === mode}"`,
        ),
      )
      .join("")}</nav>
    <div class="utilities">${hasPlan ? tool("sample", state.sample ? "reset" : "play", sampleAction) : ""}
    ${tool("help", "help", L("Help & recovery", "說明與復原"))}
    ${tool("theme", dark ? "sun" : "moon", L("Toggle appearance", "切換顯示模式"))}
    ${trial ? button("lang", tw ? "English" : "繁體中文", "globe", "language") : languageButton()}</div>`;
  doc.lang = trial ? (tw ? "zh-TW" : "en") : locale;
  doc.toggleAttribute("data-dark", dark);
  doc.toggleAttribute("data-home", !hasPlan && !busy);
  if (busy)
    document
      .querySelectorAll("#bar button:not([data-go=theme])")
      .forEach((b) => (b.disabled = true));
}
function welcome() {
  const words = {
    versions: [
      L("File history", "版本紀錄"),
      L(
        "Choose a folder to track copies and edits.",
        "選取資料夾，自動記錄複製與修改。",
      ),
    ],
    dedup: [
      L("Find duplicates", "找出重複檔案"),
      L(
        "Compare contents and choose which files to keep.",
        "比對內容，選擇要保留的檔案。",
      ),
    ],
    organize: [L("Organize files", "依類型分類"), explain("organize")],
    rename: [L("Batch rename", "批次重新命名"), explain("rename")],
    undo: [
      L("Undo last batch", "復原上一批"),
      L(
        "Choose the folder you used before. Check the original paths and restore the latest batch together.",
        "選擇上次整理的資料夾。核對原始路徑後，就能整批復原。",
      ),
    ],
  }[mode];
  const resume = state && landing;
  return `<div class="welcome"><div class="intro">
    <div class="introcopy"><h1>${words[0]}</h1><p>${words[1]}</p>
    <div class="row">${trial ? "" : choose()}${mode === "versions" && !trial ? folderButton() : ""}${resume ? button("resume", L("Resume", "繼續整理"), "arrow", "border") : ""}</div></div>
    <div class="illustration">${el("art").innerHTML}</div></div>
    ${
      mode === "versions"
        ? `<div class="practice"><div class="miniatures">${paper("course.docx")}${paper("copy.docx")}</div><div class="grow"><h2>${L("Course files", "課程資料")}</h2><p>${L("Trace three Word files.", "查看三份 Word 檔的版本紀錄。")}</p></div>${sample()}</div>`
        : mode === "undo"
          ? ""
          : `<div class="practice"><div class="miniatures">${paper("agenda.txt")}${paper("rubric.csv")}</div>
      <div class="grow"><h2>${L("Course handover", "課程資料交接")}</h2>
      <p>${L("Practice with 8 temporary files. Your own folders stay untouched.", "用 8 份暫存檔案試做，不會變更你的資料夾。")}</p></div>${sample()}</div>`
    }
  </div>`;
}
function paper(path) {
  const ext = path.includes(".") ? path.split(".").pop().toLowerCase() : "";
  const kind = /^(xlsx?|csv|tsv|ods|numbers)$/.test(ext)
    ? "gridfile"
    : /^(pptx?|pdf|key)$/.test(ext)
      ? "slide"
      : /^(png|heic|jpe?g|gif|webp|svg)$/.test(ext)
        ? "photo"
        : "doc";
  const label = /^[a-z0-9]{1,4}$/.test(ext) ? ext.toUpperCase() : "";
  return `<span class="sheet ${kind}" aria-hidden="true"><i></i><em>${label}</em></span>`;
}
function settings() {
  if (mode === "undo" || (mode === "dedup" && plan)) return "";
  const p = prefs[mode];
  const field = (k, t) =>
    `<label class="opt">${t}<input data-pref="${k}" type="${k === "start" ? "number" : "text"}" maxlength="80" min="0" max="99999999" value="${esc(p[k])}"></label>`;
  const flag = (k, t) =>
    `<label class="check"><input data-pref="${k}" type="checkbox" ${p[k] ? "checked" : ""}>${t}</label>`;
  return `<div class="options">${mode === "rename" ? field("prefix", L("Prefix", "前綴")) + field("start", L("Start at", "起始編號")) + field("suffix", L("Suffix", "後綴")) : ""}
 <div class="row">${flag("recursive", L("Include subfolders", "包含子資料夾"))}${mode === "rename" ? flag("date", L("Add date", "加上日期")) : ""}
 <div class="grow"></div>${button("preview", plan ? L("Scan again", "重新掃描") : L("Preview changes", "預覽變更"), plan ? "refresh" : "search", plan ? "border" : "primary")}</div></div>
 ${mode === "organize" && p.recursive ? `<div class="message">${icon("warn")}<p>${L("Files from subfolders will be grouped together at the top level. Check the proposed paths.", "子資料夾中的檔案會集中歸到最上層，請確認每個檔案的目的地。")}</p></div>` : ""}`;
}
function card() {
  const name = state.sample
    ? L("Course handover", "課程資料交接")
    : esc(state.name);
  const desc =
    mode === "dedup" && plan
      ? L(
          `${fmt(plan.files)} scanned · ${fmt(plan.groups)} ${plan.groups === 1 ? "matching group" : "matching groups"}`,
          `掃描 ${fmt(plan.files)} 份檔案，找到 ${fmt(plan.groups)} 組重複檔案`,
          `${amount(plan.files, "file")} · ${amount(plan.groups, "group")}`,
          `Перевірено ${amount(plan.files, "file")} · ${amount(plan.groups, "group")}`,
        )
      : explain(mode);
  return `<div class="folder">
    <div class="panorama">${el("scene").innerHTML.replace("890 410", "890 380").replace("<svg ", "<svg preserveAspectRatio='xMidYMid slice' ")}</div>
    <div class="folderinfo"><div class="crumbs">${button("back", L("Home", "首頁"), "left", "back")}${icon("right")}<span class="truncate" title="${state.sample ? sampleLabel() : esc(state.folder)}">${state.sample ? (trial ? L("Browser sample", "瀏覽器試用") : L("Sample folder", "範例資料夾")) : esc(state.folder)}</span></div>
    <div class="name"><h1 class="truncate" title="${name}">${name}</h1>${trial ? button("inventory", L("View files", "查看檔案"), "folder", "switch") : button("choose", L("Change folder", "更換資料夾"), "folder", "switch")}</div>
    <p>${desc}${mode === "dedup" && plan?.skipped ? L(" · " + fmt(plan.skipped) + " skipped", "，略過 " + fmt(plan.skipped) + " 項", " · Ignorés " + fmt(plan.skipped), " · Пропущено " + fmt(plan.skipped)) : ""}</p></div></div>`;
}
function showDigest(index) {
  const move = plan.moves[index];
  const group = plan.moves.filter((m) => m.sha256 === move.sha256);
  panel.innerHTML = `<div class="stamp">${icon("fingerprint")} SHA-256</div>
    <h2 id="title">${L("Matching files", "內容相同的檔案")}</h2>
    <p>${L("Each file below has the same size and SHA-256 digest. Choose the path you need to keep.", "以下檔案的大小和 SHA-256 摘要都相同。請依照用途，決定要保留哪一份。")}</p>
    <code class="digest">${esc(move.sha256)}</code>${trial ? trial.inspect(move.keep) : ""}<div class="list">${[move.keep, ...group.map((m) => m.from)].map((p) => `<div class="pair">${paper(p)}<span>${file(p)}</span>${bytes(move.bytes)}</div>`).join("")}</div>
    <div class="row end">${button("close", L("Done", "完成"), "", "primary")}</div>`;
  panel.showModal();
}
function notice() {
  if (problem)
    return `<div role="alert" class="message">${icon("warn")}<div class="grow"><h3>${L("Check before continuing", "請先確認")}</h3><p>${issue(problem)}</p></div>${state?.batches && mode !== "undo" ? button("undo", L("Review undo", "預覽復原內容"), "undo", "border") : ""}</div>`;
  if (!done) return "";
  const restore = done.action === "undo";
  return `<div class="message ok" role="status">${icon("complete")}<div class="grow"><h3>${restore ? L("Batch restored", "已復原整批操作") : L("Batch complete", "本批操作已完成")}</h3><p>${done.verified ? L("All 8 original paths and file contents verified.", "已核對全部 8 份原始檔案的路徑與內容。") : L(`Files moved: ${done.count}.`, `已移動 ${done.count} 份檔案。`, `Fichiers déplacés · ${fmt(done.count)}`, `Переміщено файлів · ${fmt(done.count)}`)} ${done.action === "dedup" ? (trial ? L("Your files were not accessed.", "這次操作未讀取你的檔案。") : L("The copies are still on disk.", "副本仍保留在磁碟中。")) : ""}</p></div>${trial && done.verified ? trial.proofButton() : state.batches ? button("undo", L("Review undo", "預覽復原內容"), "undo", "border") : button("dedup", L("Find duplicates", "找出重複檔案"), "dedup", "border")}</div>`;
}
function meter(m = {}) {
  if (!el("meter")) return;
  const labels = {
    scan: L("Reading folder", "讀取資料夾"),
    hash: L("Comparing file contents", "比對檔案內容"),
    restore: L("Checking the original paths", "檢查原始路徑"),
    check: L("Verifying files", "核對檔案"),
    move: L("Moving files", "移動檔案"),
  };
  el("phase").textContent =
    labels[m.phase] || L("Checking files", "正在檢查檔案");
  el("amount").textContent = m.total
    ? fmt(m.step) + " / " + fmt(m.total)
    : m.step
      ? fmt(m.step)
      : "";
  el("meter").innerHTML = m.total
    ? '<i style="width:' + (100 * m.step) / m.total + '%"></i>'
    : '<i class="wait"></i>';
}
function render() {
  nav();
  const canStop = ["preview", "keep"].includes(busy);
  let html = busy
    ? `<div role="status" class="progress"><h2 id="phase"></h2><div class="meter" id="meter"></div><p id="amount"></p><p>${busy === "apply" ? L("Please keep this window open until the batch finishes.", "請等操作結束後再關閉視窗。") : L("Scanning leaves your files in place.", "目前僅預覽，檔案會留在原處。")}</p>${canStop ? button("cancel", L("Cancel scan", "取消掃描"), "", "border") : ""}</div>`
    : !state || landing
      ? notice() + welcome()
      : mode === "versions"
        ? notice() + versionsPage()
        : card() +
          notice() +
          (mode === "undo" && !plan
            ? `<div class="empty">${icon("undo", "large")}<h3>${state.batches ? L("Review the latest batch", "檢查最近一批操作") : L("No batches to undo", "沒有可復原的操作")}</h3><p>${L("History belongs to the selected folder. Completed batches are restored in reverse order.", "每個資料夾分別記錄操作，會從最近一次開始復原。")}</p>${state.batches ? button("preview", L("Preview undo", "預覽復原內容"), "undo", "primary") : ""}</div>`
            : settings()) +
          '<div id="table"></div>';
  el("content").innerHTML = '<div class="page">' + html + "</div>";
  el("content").scrollTop = 0;
  if (busy) meter();
  if (plan && !busy && !landing) results();
  if (!busy && restoreScroll !== null) {
    if (!problem && plan) el("content").scrollTop = restoreScroll;
    restoreScroll = null;
  }
  footer();
}
function results() {
  let tab = el("table");
  if (!tab || !plan) return;
  const stat = (n, msg) =>
    tw
      ? `<span>${msg} <b>${fmt(n)}</b></span>`
      : `<span><b>${fmt(n)}</b> ${msg}</span>`;
  let counts =
    stat(plan.files, L("scanned", "已掃描")) +
    (mode === "dedup"
      ? stat(plan.groups, tw ? "重複群組" : quantity(plan.groups, "group"))
      : "") +
    stat(plan.changes, tw ? "待變更" : quantity(plan.changes, "change")) +
    (plan.skipped ? stat(plan.skipped, L("skipped", "已略過")) : "");
  const isDuplicate = mode === "dedup";
  const tools = isDuplicate
    ? `<h2>${L("Matching files", "比對結果")}</h2>`
    : `<div class="stats">${counts}</div>`;
  const selects =
    plan.changes && mode !== "undo"
      ? `<button type="button" class="selecttoggle" data-go="${chosen.size === plan.moves.length ? "none" : "all"}"></button>`
      : "";
  tab.innerHTML = `<div class="toolbar">${tools}<div class="grow"></div>
    ${selects}${plan.changes ? `<label class="search">${icon("search")}<input type="search" id="filter" aria-label="${L("Search paths", "搜尋路徑")}" placeholder="${L("Search paths", "搜尋路徑")}" value="${esc(query)}"></label>` : ""}
    ${isDuplicate ? `<label class="check"><input type="checkbox" data-pref="recursive" ${prefs.dedup.recursive ? "checked" : ""}>${L("Subfolders", "包含子資料夾")}</label>${button("preview", "", "refresh", "border refresh", `aria-label="${L("Scan again", "重新掃描")}" title="${L("Scan again", "重新掃描")}"`)}` : ""}
  </div><div id="rows"></div>`;
  if (!plan.changes) {
    el("rows").innerHTML =
      `<div class="empty">${icon("complete", "large")}<h3>${plan.journal ? L("All files are already back", "所有檔案已回到原處") : mode === "undo" ? L("No batches to undo", "沒有可復原的操作") : mode === "dedup" ? L("No matching copies found", "未找到內容相同的副本") : L("No changes needed", "沒有需要變更的項目")}</h3><p>${plan.journal ? L("Finish undo to close the interrupted journal.", "上次操作中斷了。請先完成復原，程式會一併更新操作紀錄。") : L("Check the current folder and subfolder setting. Hidden items and links are excluded.", "請確認資料夾和子資料夾設定。隱藏項目與連結不在掃描範圍內。")}</p>${mode === "undo" ? button("dedup", L("Find duplicates", "找出重複檔案"), "dedup", "border") : ""}</div>`;
    return;
  }
  el("filter").oninput = (e) => {
    query = e.target.value;
    page = 0;
    rows();
  };
  rows();
}
function rows() {
  let groups = new Map(),
    ded = mode === "dedup",
    undo = mode === "undo";
  plan.moves.forEach((m, i) => {
    let k = ded ? m.sha256 : i;
    if (!groups.has(k)) groups.set(k, []);
    groups.get(k).push({ ...m, i });
  });
  const groupOrder = new Map([...groups.keys()].map((v, i) => [v, i + 1]));
  const text = query.toLowerCase().trim();
  let filtered = [...groups.values()].filter(
    (g) =>
      !text ||
      g.some((m) =>
        [m.from, m.to, m.keep, m.sha256].some(
          (t) => t && t.toLowerCase().includes(text),
        ),
      ),
  );
  const per = ded ? 25 : 80,
    count = Math.ceil(filtered.length / per);
  page = Math.min(page, Math.max(0, count - 1));
  const cb = (i) =>
    `<input type="checkbox" data-index="${i}" aria-label="${esc(plan.moves[i].from)}" ${chosen.has(i) ? "checked" : ""}>`;
  const entry = (p, size, k, idx) => {
    const folder = p.includes("/")
      ? p.slice(0, p.lastIndexOf("/"))
      : state.sample
        ? L("Course handover", "課程資料交接")
        : state.name;
    const stage = chosen.has(idx);
    return `<div class="entry ${k ? "keeper" : stage ? "candidate" : "skipped"}">
      ${paper(p)}<div class="grow">
      <strong>${file(p.split("/").pop())}</strong>
      <div class="sub" title="${esc(p)}">${icon("folder")}${file(folder)}</div></div>
      ${
        k
          ? `<span class="fixed">${icon("check")}${L("Keep", "留在原處")}</span>`
          : `<div class="status"><label class="choice">${cb(idx)}${stage ? L("Stage copy", "暫存副本") : L("Skip", "略過")}</label>
        ${button("keep", L("Keep this one", "改留這份"), "", "swap", 'data-id="' + idx + '"')}</div>`
      }</div>`;
  };
  const top =
    !ded && !undo
      ? `<div class="listhead">${icon("file")}${L("Current path", "原路徑")}<span class="grow"></span>${L("New path", "新路徑")}<span class="grow"></span></div>`
      : "";
  const html = filtered
    .slice(page * per, (page + 1) * per)
    .map((g, i) => {
      const m = g[0];
      if (!ded)
        return `<div class="pair">${undo ? icon("undo") : cb(m.i)}${paper(m.from)}<span>${file(m.from)}</span>${icon("arrow")}<span>${file(m.to)}</span></div>`;
      const groupID = groupOrder.get(m.sha256);
      const detail = button(
        "digest",
        "SHA-256 " + icon("right"),
        "fingerprint",
        "hashlink",
        `data-id="${m.i}" title="${m.sha256}" aria-label="${L("View SHA-256 for group ", "查看 SHA-256 摘要，群組 ") + groupID}"`,
      );
      return `<section class="match">
      <div class="headrow"><b>${L("Group " + groupID, "第 " + groupID + " 組", "Groupe " + groupID, "Група " + groupID)}</b><span>${L(g.length + 1 + " files · " + bytes(m.bytes) + " each", g.length + 1 + " 份檔案 · 每份 " + bytes(m.bytes), amount(g.length + 1, "file") + " · " + bytes(m.bytes) + " par fichier", amount(g.length + 1, "file") + " · по " + bytes(m.bytes))}</span><div class="grow"></div>${detail}</div>
      <div class="duo">${entry(m.keep, m.bytes, true)}<div class="linkmark" aria-hidden="true">${icon("equal")}</div>
        <div class="copies">${g.map((x) => entry(x.from, x.bytes, false, x.i)).join("")}</div></div></section>`;
    })
    .join("");
  el("rows").innerHTML =
    '<div class="results' +
    (ded ? " matches" : "") +
    '">' +
    top +
    (html ||
      '<div class="entry">' +
        L("No matching paths.", "沒有符合的路徑。") +
        "</div>") +
    "</div>" +
    (count > 1
      ? `<div class="row pages">${button("prev", L("Previous", "上一頁"), "left", "border", page === 0 ? "disabled" : "")} ${page + 1} / ${count} ${button("next", L("Next", "下一頁"), "right", "border", page + 1 === count ? "disabled" : "")}</div>`
      : "");
}
const verb = () =>
  mode === "undo"
    ? L("Restore batch", "復原整批")
    : mode === "dedup"
      ? L("Stage copies", "暫存副本")
      : mode === "rename"
        ? L("Rename files", "重新命名")
        : L("Move files", "移動檔案");
function footer() {
  const f = el("foot");
  if (!busy && !landing && state && mode === "versions") {
    f.innerHTML = versionFooter();
    return;
  }
  const toggle = $(".selecttoggle");
  if (toggle && plan) {
    const all = chosen.size === plan.moves.length;
    toggle.dataset.go = all ? "none" : "all";
    toggle.textContent = all
      ? L("Clear all", "全部取消")
      : L("Select all", "全部選取");
  }
  if (!busy && !landing && plan && (plan.changes || plan.journal)) {
    const size = plan.moves.reduce(
      (s, m, i) => s + (chosen.has(i) ? m.bytes : 0),
      0,
    );
    f.innerHTML = `<div class="round">${icon(mode === "undo" ? "undo" : "box")}</div><div class="grow"><b>${mode === "dedup" ? L(fmt(chosen.size) + (chosen.size === 1 ? " copy selected" : " copies selected"), "已選取 " + fmt(chosen.size) + " 份副本", amount(chosen.size, "copy"), "Вибрано копій · " + fmt(chosen.size)) : L(fmt(chosen.size) + " selected", "已選取 " + fmt(chosen.size) + " 項", "Sélection · " + fmt(chosen.size), "Вибрано · " + fmt(chosen.size))} <span>·</span> ${bytes(size)}</b>
 <div class="sub">${query ? L("Selection includes hidden results.", "已選取的項目包含搜尋結果以外的檔案。") : mode === "dedup" ? (trial ? L("In-memory sample. Your files stay untouched.", "只在記憶體中試做，不會變更你的檔案。") : L("Staging keeps all copies on disk.", "暫存後所有副本仍保留在磁碟中。")) : L("Review all selected paths before applying.", "執行前請逐一檢查所選路徑。")}</div></div>
 ${button("review", mode === "undo" ? L("Review undo", "確認復原內容") : L("Review changes", "確認變更內容"), "arrow", "primary", !chosen.size && !plan.journal ? "disabled" : "")}`;
  } else
    f.innerHTML = `<div class="shield">${icon("shield")}${trial ? L("Browser sample", "瀏覽器試用") : L("On this device", "本機處理")}</div><div class="grow"></div><span>${state?.sample ? (trial ? L("Reload to reset the sample.", "重新載入即可重設範例。") : L("Practice files are temporary.", "範例檔案只供本次練習。")) : L("No uploads or sign-in", "無須上傳檔案或登入")}</span>`;
}
function help() {
  if (trial) return trial.help();
  panel.innerHTML = `<h2 id="title">TidyStage　${esc(version)}</h2>
 <h3>${L("Start with a working copy", "先準備工作副本")}</h3><p>${L("Choose a backed-up local folder. Avoid shared drives, live sync and simultaneous edits. A move requires hard links on one volume. Hidden entries, links and common application packages are skipped.", "請使用已備份的本機資料夾。避免使用共用磁碟、即時同步資料夾或同時編輯檔案。移動檔案時須支援同一磁碟區內的硬連結。程式會略過隱藏項目、連結及常見的應用程式套件。")}</p>
 <h3>${L("What gets saved", "儲存哪些資料")}</h3><p>${L("A preview leaves your files in place. Applying a batch records relative paths and SHA-256 digests under .tidystage in the selected folder. Duplicate copies stay in .tidystage/held and still take up space. Keep this folder private.", "預覽時不移動檔案。實際執行後，相對路徑與 SHA-256 摘要會記錄在所選資料夾的 .tidystage 內。重複副本存放在 .tidystage/held，仍會佔用空間。請勿分享這個資料夾。")}</p>
 <h3>${L("Versions", "版本")}</h3><p>${L("Each folder has its own history. A dashed line marks a possible source. File 0 is the earliest recorded file. History contains no backups.", "各資料夾分別記錄。虛線表示可能的來源。0 號檔案是最早記錄到的檔案。版本紀錄不含檔案備份。")}</p>
 <h3>${L("Recover a batch", "復原與中斷處理")}</h3><p>${L("Choose the same folder, then select Undo. An interrupted move can leave two links. If recovery stops, back up the entire folder including hidden items. Keep new work separate and consult your independent backup. Empty folders and history can remain after undo.", "選取同一個資料夾，再按「復原」。操作中斷可能讓同一檔案留下兩個硬連結。若無法復原，請先完整備份資料夾（含隱藏項目），另外保存新檔，再核對原先的備份。復原後可能會留下空資料夾與操作紀錄。")}</p>
 <div class="row end">${button("close", L("Close", "關閉"), "", "primary")}</div>`;
  panel.showModal();
}
function review() {
  const moves = plan.moves.filter((_, i) => chosen.has(i));
  panel.innerHTML = `<h2 id="title">${verb()} · ${moves.length}</h2><p class="path">${state.sample ? sampleLabel() : esc(state.folder)}</p>
 <div class="list">${moves.map((m) => `<div class="pair"><span>${file(m.from)}</span>${icon("arrow")}<span>${file(m.to)}</span></div>`).join("")}</div>
 <p>${mode === "dedup" ? L("Copies move to .tidystage/held. This frees no disk space.", "副本會移到 .tidystage/held，不會釋放磁碟空間。") : mode === "undo" ? L("Restore these files to the original paths. The operation stops if a path is occupied.", "將這些檔案移回原路徑。若路徑已被佔用，程式會停止操作。") : L("The selected files will move to the paths on the right. The journal stays in this folder.", "所選檔案會移到右側路徑，操作紀錄會留在目前的資料夾。")}</p>
 ${state.sample ? `<p class="sub">${trial ? L("This preview uses only the eight sample files in browser memory.", "這次操作只會變更瀏覽器記憶體中的 8 份範例檔案。") : L("Only temporary sample files will change.", "只會變更暫存資料夾中的範例檔案。")}</p>` : `<label class="check"><input type="checkbox" id="accept">${L("I have a separate backup. Sync and other edits are paused.", "我已另外備份檔案，並暫停同步及其他編輯作業。")}</label>`}
 <div class="row end">${button("close", L("Cancel", "取消"), "", "border", "autofocus")}${button("apply", verb(), mode === "undo" ? "undo" : "check", "primary", state.sample ? "" : "disabled")}</div>`;
  if (el("accept"))
    el("accept").onchange = (e) =>
      ($("[data-go=apply]").disabled = !e.target.checked);
  panel.showModal();
}
document.addEventListener("input", (e) => {
  const t = e.target,
    k = t.dataset.pref;
  if (!k) return;
  prefs[mode][k] =
    t.type === "checkbox"
      ? t.checked
      : t.type === "number"
        ? t.valueAsNumber
        : t.value;
  reset();
  footer();
  if (t.type === "checkbox" && mode === "dedup") preview();
  else if (t.type === "checkbox") render();
  else {
    if (el("table")) el("table").innerHTML = "";
    el("content")
      .querySelectorAll(".message")
      .forEach((x) => x.remove());
    const b = $("[data-go=preview]");
    if (b) {
      b.className = "primary";
      b.innerHTML = icon("search") + L("Preview changes", "預覽變更");
    }
  }
});
document.addEventListener("change", (e) => {
  if (e.target.hasAttribute("data-index")) {
    const i = Number(e.target.dataset.index);
    e.target.checked ? chosen.add(i) : chosen.delete(i);
    if (mode === "dedup") {
      rows();
      document
        .querySelector('[data-index="' + i + '"]')
        ?.focus({ preventScroll: true });
    }
    footer();
  }
});
document.addEventListener("click", (e) => {
  const b = e.target.closest("[data-go]");
  if (!b || b.disabled) return;
  const g = b.dataset.go;
  if (g === "close") return panel.close();
  if (g === "help") return help();
  if (g === "theme") {
    dark = !dark;
    return nav();
  }
  if (g === "cancel") {
    b.disabled = true;
    return submit("cancel");
  }
  if (busy) return;
  if (!trial && g.startsWith("watch")) return watchAction(g, b);
  if (!trial && /^v(locate|select|next|prev|start|pause|forget|clear)$/.test(g))
    return vaction(g, b);
  if (g === "proof" && trial) return trial.proof();
  if (g === "inventory" && trial) return trial.inventory();
  if (g === "back") {
    landing = true;
    return render();
  }
  if (g === "resume") {
    landing = false;
    if (mode === "versions") {
      render();
      return refreshHistory(true);
    }
    if (!plan && !done && (mode === "dedup" || mode === "undo"))
      return preview();
    return render();
  }
  if (g === "digest") return showDigest(Number(b.dataset.id));
  if (g === "locale" && !trial) {
    panel.close();
    useLocale(b.dataset.locale);
    submit(JSON.stringify({ op: "language", locale }));
    return render();
  }
  if (g === "lang") {
    if (!trial) return languagePanel();
    useLocale(tw ? "en-US" : "zh-TW");
    return render();
  }
  if (g === "choose") return trial ? trial.inventory() : submit("choose");
  if (g === "sample") {
    if (mode === "versions") return request("versionSample");
    if (mode === "undo") mode = "dedup";
    prefs.dedup.recursive = true;
    return request("sample");
  }
  if (g === "versions" && !trial) {
    reset();
    vreset();
    mode = g;
    if (state?.sample && !state?.exercise) return request("versionSample");
    render();
    return refreshHistory(true);
  }
  if (g in prefs) {
    if (state?.exercise) {
      mode = g;
      return request("sample");
    }
    reset();
    mode = g;
    if (state && !landing && (g === "dedup" || g === "undo")) return preview();
    render();
    return;
  }
  if (g === "preview") return preview();
  if (g === "review") return review();
  if (g === "apply") {
    panel.close();
    return request("apply", {
      id: plan.plan_id,
      indexes: [...chosen],
      confirmed: true,
    });
  }
  if (g === "keep") {
    restoreScroll = el("content").scrollTop;
    waitingKeep = new Set(
      plan.moves.filter((m, i) => !chosen.has(i)).map((m) => m.from),
    );
    return request("keep", { id: plan.plan_id, index: Number(b.dataset.id) });
  }
  if (g === "all" || g === "none") {
    chosen = new Set(g === "all" ? plan.moves.map((_, i) => i) : []);
    rows();
    footer();
  }
  if (g === "prev" || g === "next") {
    page += g === "next" ? 1 : -1;
    rows();
    el("table").scrollIntoView();
  }
});
window.addEventListener("keydown", (e) => {
  if (
    (e.metaKey || e.ctrlKey) &&
    e.key.toLowerCase() === "o" &&
    !busy &&
    !panel.open
  ) {
    e.preventDefault();
    if (trial) trial.inventory();
    else submit("choose");
  }
});
window.addEventListener("drop", (e) => e.preventDefault());
window.addEventListener("dragover", (e) => e.preventDefault());
window.selfRun = async () => {
  if (!trial) auto = false;
  const until = async (f) => {
    for (let i = 0; i < 600; i++) {
      if (f()) return;
      await new Promise((r) => setTimeout(r, 25));
    }
    throw Error("timeout");
  };
  const tap = (g) => $("[data-go=" + g + "]").click();
  try {
    await until(() => version && !busy && !state);
    tap("sample");
    await until(() => !busy && plan?.changes === 2 && state?.sample);
    tap("review");
    tap("apply");
    await until(() => done?.count === 2 && state.sample);
    tap("undo");
    await until(() => !busy && plan?.command === "undo" && plan.changes === 2);
    tap("review");
    tap("apply");
    await until(() => done?.verified === true);
    for (const target of ["fr-FR", "uk-UA", "en-US", "zh-TW"]) {
      tap("lang");
      if (panel.querySelectorAll(".flag").length !== 4) throw Error("flags");
      panel.querySelector('[data-locale="' + target + '"]').click();
      if (
        doc.lang !== target ||
        !document
          .querySelector("[data-go=versions]")
          .textContent.includes(
            {
              "en-US": "Versions",
              "zh-TW": "版本",
              "fr-FR": "Versions",
              "uk-UA": "Версії",
            }[target],
          )
      )
        throw Error("language");
    }
    tap("versions");
    await until(() => vdata?.items?.length === 3 && vdata?.trail?.length > 0);
    const revision = vdata.items.find(
      (x) => x.path === "Revised schedule.docx",
    );
    document.querySelector('[data-key="' + revision.id + '"]').click();
    await until(() => vdata.trail.length === 3);
    if (vdata.trail[2].path !== "Course plan.docx" || !vdata.possible)
      throw Error("history");
    submit("test-pass");
  } catch (e) {
    submit("test-fail");
  }
};
request("hello");

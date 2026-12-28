// This view is present only in the desktop build. Polling never touches files.
let platform = "",
  vdata = null,
  pick = "",
  term = "",
  offset = 0,
  sequence = 0,
  inflight = 0,
  delay = null,
  auto = true,
  cleared = 0;
function vreset() {
  vdata = null;
  pick = term = "";
  offset = inflight = cleared = 0;
  sequence++;
  clearTimeout(delay);
}
function refreshHistory(force = false) {
  if (
    mode !== "versions" ||
    busy ||
    !state ||
    landing ||
    (!state.exercise && state.sample) ||
    (!force && inflight)
  )
    return;
  inflight = ++sequence;
  submit(
    JSON.stringify({
      op: "versionView",
      folder: state.folder,
      selected: pick,
      search: term,
      offset,
      seq: sequence,
    }),
  );
}
function vreceive(m) {
  if (m.seq === inflight) inflight = 0;
  if (
    m.ignore ||
    m.seq !== sequence ||
    busy ||
    mode !== "versions" ||
    !state ||
    state.folder !== m.folder ||
    landing
  )
    return;
  if (m.view.updating) return;
  const old = vdata,
    v = m.view;
  if (
    old &&
    old.generation === v.generation &&
    old.loading === v.loading &&
    old.issue === v.issue &&
    old.skipped === v.skipped &&
    old.unmarked === v.unmarked &&
    old.matches === v.matches &&
    old.trail[0]?.id === v.trail[0]?.id &&
    old.offset === v.offset &&
    old.active === v.active &&
    old.term === term
  )
    return;
  updateHistory(v);
}
function updateHistory(v) {
  const input = el("versionFind");
  const focus = document.activeElement === input && !!input;
  const caret = focus ? [input.selectionStart, input.selectionEnd] : null;
  const scroll = el("versionList")?.scrollTop || 0;
  const contentTop = el("content").scrollTop;
  const current = document.activeElement?.dataset?.key;
  const same = vdata?.offset === v.offset && term === vdata?.term;
  const expanded = el("vproof")?.open && pick === v.trail[0]?.id;
  vdata = v;
  vdata.term = term;
  pick = v.trail[0]?.id || "";
  offset = v.offset || 0;
  state.recording = v.active;
  render();
  if (el("versionList") && same) el("versionList").scrollTop = scroll;
  if (expanded && el("vproof")) el("vproof").open = true;
  if (focus && el("versionFind")) {
    el("versionFind").focus({ preventScroll: true });
    el("versionFind").setSelectionRange(...caret);
  } else if (current && /^[a-f0-9]{32}$/.test(current))
    document
      .querySelector('[data-key="' + current + '"]')
      ?.focus({ preventScroll: true });
  el("content").scrollTop = contentTop;
}
setInterval(() => {
  if (
    !document.hidden &&
    !panel.open &&
    (!vdata || vdata.active || vdata.loading)
  )
    refreshHistory();
}, 1100);
window.addEventListener("focus", () => refreshHistory());
function vaction(g, b) {
  const ctx = { folder: state?.folder };
  if (g === "vlocate") {
    submit(
      JSON.stringify({
        op: "versionLocate",
        folder: state.folder,
        key: b.dataset.key,
      }),
    );
    return;
  }
  if (g === "vselect") {
    pick = b.dataset.key;
    return refreshHistory(true);
  }
  if (g === "vnext" || g === "vprev") {
    offset += g === "vnext" ? 60 : -60;
    pick = "";
    return refreshHistory(true);
  }
  if (g === "vstart") {
    const markers = !!el("markCopies")?.checked;
    cleared = 0;
    request("versionStart", { ...ctx, markers, confirmed: true });
    return;
  }
  if (g === "vpause") return request("versionPause", ctx);
  if (g === "vforget") {
    panel.innerHTML = `<h2 id="title">${L("Clear version history?", "清除版本紀錄？")}</h2>
    <p>${esc(state.folder)}</p><p>${L("This stops tracking and removes this folder’s history. Your files stay in place.", "將停止追蹤並清除這個資料夾的版本紀錄。檔案會留在原處。")}</p>
    ${platform === "darwin" ? "<p>" + L("Copy IDs are removed from unchanged files still in this folder.", "仍在資料夾內且未變更的檔案會一併移除副本識別碼。") + "</p>" : ""}
    <div class="row end">${button("close", L("Cancel", "取消"), "", "border", "autofocus")}${button("vclear", L("Clear history", "清除紀錄"), "", "primary")}</div>`;
    panel.showModal();
    return;
  }
  if (g === "vclear") {
    panel.close();
    vreset();
    request("versionClear", { ...ctx, confirmed: true });
    return;
  }
}
const vkind = (k) =>
  ({
    first: L("First seen", "首次記錄"),
    edit: L("Edited", "已修改"),
    rename: L("Moved or renamed", "移動或重新命名"),
    copy: L("Copy ID matched", "副本識別碼相符"),
    same: L("Same contents", "內容相同"),
    open: L("Likely Save As", "可能為另存新檔"),
    office: L("Likely Save As", "可能為另存新檔"),
    content: L("Similar contents", "內容相近"),
    lost: L("ID retained", "保留舊識別碼"),
    ambiguous: L("Multiple matches", "多份檔案相符"),
    replace: L("Same path", "路徑相同"),
    replaced: L("Replaced", "檔案已替換"),
  })[k] || "";
const uncertain = (k) =>
  ["open", "same", "office", "content", "lost", "replace"].includes(k);
const vtime = (t) =>
  new Intl.DateTimeFormat(locale, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false,
  }).format(t);
const basename = (p) => p.split("/").pop();
function vtrace(v) {
  const a = v.trail;
  if (!a.length)
    return `<div class="quiet">${icon("file")}${term ? L("No matching files", "找不到符合的檔案") : L("No files yet", "尚無檔案")}</div>`;
  const target = a[0],
    root = a[a.length - 1],
    parent = a[1],
    unclear = root.kind === "ambiguous" || root.kind === "replaced";
  const hint = {
    open: L(
      "A similar file was open when this one appeared.",
      "新檔出現時，另有一份內容相近的檔案開啟中。",
    ),
    office: L(
      "The Office editing session changed files. Some contents match.",
      "Office 的編輯檔案有變動，部分內容相符。",
    ),
    same: L(
      "Matching contents alone cannot identify the source.",
      "僅憑相同內容，無法確認複製來源。",
    ),
    content: L(
      "The files share paragraphs or cells. A common template can also produce a match.",
      "段落或儲存格相近，也可能只是共用範本。",
    ),
    replace: L(
      "The path stayed the same. The file ID changed.",
      "路徑相同，檔案識別碼已變更。",
    ),
    lost: L(
      "An older copy ID was found. An intermediate edit may be missing.",
      "找到舊識別碼，中間可能有未記錄的修改。",
    ),
    copy: L(
      "The copy inherited this file’s ID and contents.",
      "副本保留了來源檔的識別碼與內容。",
    ),
    ambiguous: L(
      "Several files match. The source is unknown.",
      "多份檔案相符，無法判定來源。",
    ),
    first: L("Tracking starts here.", "追蹤從這份檔案開始。"),
    replaced: L(
      "A different file appeared at this path.",
      "同一路徑出現了另一份檔案。",
    ),
  };
  const result = (label, entry) =>
    `<div><small>${label}</small><strong title="${esc(entry?.path || "")}">${entry ? file(basename(entry.path)) : L("Unknown", "無法判定")}</strong></div>`;
  const route = [...a].reverse();
  return `<div class="vtitle">${paper(target.path)}<div class="grow"><h2>${file(basename(target.path))}</h2><div class="sub">${file(target.path.includes("/") ? target.path.slice(0, target.path.lastIndexOf("/")) : state.exercise ? sampleLabel() : state.name)}</div></div></div>
  <div class="answers">${result(parent && uncertain(target.kind) ? L("Possible source", "可能來源") : L("Direct source", "直接來源"), parent)}
  ${result(v.possible ? L("Possible first file · 0", "可能的 0 號檔案") : L("First recorded · 0", "最早記錄 · 0 號檔案"), unclear ? null : root)}</div>
  <div class="vline">${route
    .map(
      (
        e,
        i,
      ) => `${i === 1 && v.length > a.length ? '<div class="vmissing">⋮　' + L("Earlier entries omitted", "已省略部分紀錄") + "</div>" : ""}
   <div class="vstep ${uncertain(e.kind) || e.kind === "ambiguous" ? "likely" : ""} ${e.id === target.id ? "here" : ""}">
    <i>${i === 0 && !unclear ? "0" : ""}</i><div class="grow"><b>${file(e.path)}</b>
    <div class="vlabels"><span>${vkind(e.kind)}</span><time title="${new Date(e.at).toLocaleString(locale)}">${vtime(e.at)}</time></div>
    ${e.others?.length ? '<div class="vothers">' + e.others.map(file).join("<br>") + "</div>" : ""}
    </div>${platform === "darwin" && e.available && !state.exercise ? button("vlocate", "", "folder", "vfind", `data-key="${esc(e.id)}" title="${L("Show in Finder", "在 Finder 中顯示")}" aria-label="${L("Show in Finder", "在 Finder 中顯示")} · ${esc(basename(e.path))}"`) : ""}</div>`,
    )
    .join("")}</div>
    <details class="vproof" id="vproof"><summary>${L("How it matched", "比對依據")}</summary>
    ${[...new Set(a.map((x) => hint[x.kind]).filter(Boolean))].map((t) => "<p>" + t + "</p>").join("")}
    <small>SHA-256</small><code class="path">${esc(target.sha)}</code></details>`;
}
function versionsPage() {
  const v = vdata;
  if (!v || v.loading)
    return (
      folderButton() +
      `<div class="quiet" role="status">${icon("refresh")}${L("Reading files…", "正在讀取檔案…")}</div>`
    );
  const example = state.exercise;
  const start = `<div class="vstart">
    <div class="grow"><h3>${v.exists ? L("Tracking paused", "已暫停追蹤") : L("Track this folder", "追蹤這個資料夾")}</h3>
    <p>${L("Includes subfolders. Tracking resumes when you reopen TidyStage.", "包含子資料夾。重新開啟 TidyStage 時會繼續追蹤。")}</p>
    ${
      platform === "darwin"
        ? `<label class="check"><input type="checkbox" id="markCopies" ${v.markers ? "checked" : ""}>${L("Add Finder copy IDs", "加入 Finder 副本識別碼")}</label>
    <p class="sub">${L("Adds hidden metadata to each file. Copies can carry it outside this folder.", "會寫入隱藏的檔案屬性。複製到其他位置時，識別碼可能一併保留。")}</p>`
        : ""
    }</div>
    ${button("vstart", v.exists ? L("Resume", "繼續追蹤") : L("Start tracking", "開始追蹤"), "play", "primary", state.pending ? "disabled" : "")}</div>`;
  const top = `<div class="vbar"><div class="grow">
    <div class="crumbs">${button("back", L("Home", "首頁"), "left", "back")}${icon("right")}<span class="truncate" title="${esc(state.folder)}">${example ? L("Sample", "範例") : esc(state.folder)}</span></div>
    <div class="row"><h1 class="truncate">${example ? L("Course files", "課程資料") : esc(state.name)}</h1>${v.active ? `<span class="recording"><i></i>${L("Tracking", "追蹤中")}</span>` : ""}</div>
    </div>
    ${v.active ? button("vpause", L("Pause", "暫停"), "pause", "border") : ""}${folderButton()}
    </div>`;
  const alerts = v.issue
    ? L(
        "Tracking stopped. Check folder access and local history.",
        "已停止追蹤，請檢查資料夾權限和本機紀錄。",
      )
    : cleared
      ? L("Some copy IDs could not be removed.", "部分副本識別碼無法移除。")
      : state.pending
        ? L("Finish the interrupted batch first.", "請先復原未完成的操作。")
        : "";
  return (
    top +
    (alerts ? '<div class="message">' + icon("warn") + alerts + "</div>" : "") +
    (!v.active && !example && !v.issue ? start : "") +
    (!v.exists || v.issue
      ? ""
      : `<div class="vgrid"><section class="vfiles">
    <div class="vsearch"><label class="search">${icon("search")}<input type="search" id="versionFind" aria-label="${L("Find a file", "搜尋檔案")}" placeholder="${L("Find a file", "搜尋檔案")}" value="${esc(term)}"></label></div>
    <div id="versionList">${v.items.map((e) => `<button class="vfile" data-go="vselect" data-key="${esc(e.id)}" aria-pressed="${e.id === pick}" title="${esc(e.path)}">${paper(e.path)}<span class="grow"><b class="truncate">${file(basename(e.path))}</b><span class="sub truncate">${e.path.includes("/") ? file(e.path.slice(0, e.path.lastIndexOf("/"))) : vkind(e.kind)}</span></span>${icon("right")}</button>`).join("")}</div>
    ${v.matches > 60 ? `<div class="row vpages">${button("vprev", "", "left", "", offset ? "" : "disabled")}${Math.floor(offset / 60) + 1} / ${Math.ceil(v.matches / 60)}${button("vnext", "", "right", "", offset + 60 >= v.matches ? "disabled" : "")}</div>` : ""}</section>
    <section class="vdetail">${vtrace(v)}</section></div>`)
  );
}
function versionFooter() {
  const v = vdata;
  if (!v || v.loading) return "";
  const counts = [amount(v.total, "file"), amount(v.count, "entry")];
  if (v.skipped)
    counts.push(
      L(
        v.skipped + " skipped",
        "略過 " + v.skipped + " 項",
        "Ignorés " + fmt(v.skipped),
        "Пропущено " + fmt(v.skipped),
      ),
    );
  if (v.unmarked)
    counts.push(
      L(
        v.unmarked + " without IDs",
        v.unmarked + " 份未加識別碼",
        "Sans identifiant " + fmt(v.unmarked),
        "Без ідентифікатора " + fmt(v.unmarked),
      ),
    );
  return `<span class="shield">${icon("shield")}${state.exercise ? L("Sample", "範例") : L("Local history", "本機紀錄")}</span><span>${counts.join(" · ")}</span><span class="grow"></span>${v.exists && !state.exercise ? button("vforget", L("Clear history", "清除紀錄"), "", "muted") : ""}`;
}
document.addEventListener("input", (e) => {
  if (e.target.id !== "versionFind") return;
  term = e.target.value;
  pick = "";
  offset = 0;
  clearTimeout(delay);
  delay = setTimeout(() => refreshHistory(true), 140);
});

// Only the system picker may supply a new path. UI actions use stored IDs.
let watched = [];
function folderButton() {
  return button(
    "watchList",
    L("Folders", "資料夾") +
      (watched.length ? " · " + fmt(watched.length) : ""),
    "folder",
    "border",
  );
}
function foldersPanel() {
  const row = (
    w,
  ) => `<div class="watchrow"><button class="watchopen" data-go="watchOpen" data-token="${w.key}" title="${esc(w.path)}">
 ${icon("folder")}<span class="grow"><b class="truncate">${esc(w.name)}</b><small class="truncate" dir="auto">${esc(w.path)}</small></span>
 <span class="${w.active ? "recording" : "sub"}">${w.active ? "<i></i>" + L("Tracking", "追蹤中") : w.unavailable ? L("Unavailable", "無法開啟") : L("Paused", "已暫停")}</span>${icon("right")}</button>
 ${button("watchForget", L("Remove", "移除"), "", "muted", `data-token="${w.key}"`)}</div>`;
  panel.innerHTML = `<div class="row"><h2 class="grow" id="title">${L("Tracked folders", "追蹤的資料夾")}</h2>${button("watchAdd", L("Add folder", "加入資料夾"), "folder", "primary")}</div>
 <div class="watchrows">${watched.length ? watched.map(row).join("") : "<p>" + L("Choose a folder, then select Start tracking.", "選取資料夾後，按「開始追蹤」。") + "</p>"}</div>
 <div id="loginSlot"></div>
 <div class="row end">${button("close", L("Done", "完成"), "", "border")}</div>`;
  if (!panel.open) panel.showModal();
  if (platform === "darwin") {
    window.setLogin(loginMode);
    submit("loginState");
  }
}
function watchAction(g, b) {
  const key = b.dataset.token;
  if (g === "watchLogin" && platform === "darwin") return submit("loginToggle");
  if (g === "watchList") return submit(JSON.stringify({ op: g }));
  if (g === "watchAdd") {
    panel.close();
    mode = "versions";
    return submit("choose");
  }
  const item = watched.find((x) => x.key === key);
  if (!item) return;
  if (g === "watchForget") {
    panel.innerHTML = `<h2 id="title">${L("Remove from list?", "從清單移除？")}</h2><p>${esc(item.path)}</p><p>${L("Tracking stops. Your files and history stay in place.", "停止追蹤，保留檔案和版本紀錄。")}</p>
   <div class="row end">${button("watchList", L("Cancel", "取消"), "", "border", "autofocus")}${button("watchRemove", L("Remove", "移除"), "", "primary", `data-token="${key}"`)}</div>`;
  } else if (g === "watchRemove") {
    b.disabled = true;
    submit(JSON.stringify({ op: g, key, confirmed: true }));
  } else if (g === "watchOpen") {
    panel.close();
    mode = "versions";
    request(g, { key });
  }
}

let loginMode = "";
window.setLogin = (value) => {
  loginMode = value;
  const target = el("loginSlot");
  if (!target || platform !== "darwin") return;
  const message =
    {
      install: L(
        "Move TidyStage to Applications and reopen it to enable this option.",
        "請先將 TidyStage 移到「應用程式」，再重新開啟。",
      ),
      unsupported: L(
        "Add TidyStage to Login Items in System Preferences.",
        "請在「系統偏好設定」的「登入項目」加入 TidyStage。",
      ),
      approve: L(
        "Allow TidyStage in System Settings.",
        "請在「系統設定」中允許 TidyStage。",
      ),
    }[value] || "";
  const disabled = !["off", "on", "approve"].includes(value);
  target.innerHTML = `<div class="loginrow"><div class="grow"><b id="loginLabel">${L("Open at Login", "登入時開啟")}</b>
 <small>${message || L("Close the window to keep tracking. Quit from the menu bar to stop.", "關閉視窗後會繼續追蹤。要停止，請從選單列結束 TidyStage。")}</small></div>${value === "approve" ? button("watchLogin", L("Settings", "設定"), "", "border") : `<button type="button" role="switch" class="loginSwitch" data-go="watchLogin" aria-labelledby="loginLabel" aria-checked="${value === "on"}" ${disabled ? "disabled" : ""}><i></i></button>`}</div>`;
};

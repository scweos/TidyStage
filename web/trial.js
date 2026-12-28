/* The sample host works on a fixed map of synthetic UTF-8 strings.
   It never receives a file handle. Closing the page discards the map. */
window.TidyTrial = (() => {
  const data = JSON.parse(document.getElementById("trial-data").textContent);
  const initial = new Map(Object.entries(data.files));
  const encoder = new TextEncoder();
  const hold = ".tidystage/held/";
  let active,
    history,
    selection,
    last,
    previous,
    serial = 0;
  const info = (kind, fields = {}) => ({
    kind,
    folder: "Course handover",
    name: "Course handover",
    sample: true,
    batches: history.length,
    pending: false,
    ...fields,
  });
  const fail = (code) => {
    throw new Error(code);
  };
  const tag = (p) => p.normalize("NFC").toLowerCase();
  const size = (p) => encoder.encode(active.get(p)).byteLength;
  const extension = (p) =>
    p.lastIndexOf(".") > p.lastIndexOf("/") + 1
      ? p.slice(p.lastIndexOf("."))
      : "";
  const reserve = (p, taken) => {
    const ext = extension(p),
      stem = p.slice(0, p.length - ext.length);
    for (let i = 1; taken.has(tag(p)); i++) p = stem + "_" + i + ext;
    taken.add(tag(p));
    return p;
  };
  async function hash(p) {
    const value = active.get(p);
    if (!window.crypto?.subtle) return data.reference[value];
    const raw = await crypto.subtle.digest("SHA-256", encoder.encode(value));
    return Array.from(new Uint8Array(raw), (b) =>
      b.toString(16).padStart(2, "0"),
    ).join("");
  }
  async function preview(settings) {
    const command = settings.action;
    const list = [...active.keys()]
      .filter(
        (p) => !p.startsWith(hold) && (settings.recursive || !p.includes("/")),
      )
      .sort();
    const taken = new Set([...active.keys()].map(tag));
    const moves = [];
    let groups = 0;
    if (command === "dedup") {
      const buckets = new Map();
      const lengths = list.map(size);
      for (const p of list) {
        if (lengths.indexOf(size(p)) === lengths.lastIndexOf(size(p))) continue;
        const digest = await hash(p);
        if (!buckets.has(digest)) buckets.set(digest, []);
        buckets.get(digest).push(p);
      }
      for (const [sha256, paths] of buckets) {
        if (paths.length < 2) continue;
        groups++;
        const keep = selection.get(sha256) || paths[0];
        for (const from of paths)
          if (from !== keep)
            moves.push({
              from,
              to: reserve(hold + from, taken),
              keep,
              sha256,
              bytes: size(from),
            });
      }
    } else if (command === "undo") {
      for (const m of history[history.length - 1] || [])
        moves.push({ from: m.to, to: m.from, bytes: m.bytes });
    } else {
      const d = new Date();
      const date = settings.date
        ? String(d.getFullYear()) +
          String(d.getMonth() + 1).padStart(2, "0") +
          String(d.getDate()).padStart(2, "0") +
          "_"
        : "";
      if (command === "rename") {
        if (
          !Number.isInteger(settings.start) ||
          settings.start < 0 ||
          settings.start > 99999999
        )
          fail("names");
        for (const s of [settings.prefix, settings.suffix])
          if (/[<>:"/\\|?*\u0000-\u001f]/.test(s) || s.startsWith("."))
            fail("names");
      }
      list.forEach((from, i) => {
        const slash = from.lastIndexOf("/") + 1,
          ext = extension(from);
        const target =
          command === "organize"
            ? (ext.slice(1).toLowerCase() || "no_extension") +
              "/" +
              from.slice(slash)
            : from.slice(0, slash) +
              date +
              settings.prefix +
              String(settings.start + i).padStart(4, "0") +
              settings.suffix +
              ext;
        if (target !== from)
          moves.push({ from, to: reserve(target, taken), bytes: size(from) });
      });
    }
    last = {
      command,
      plan_id: String(++serial),
      moves,
      groups,
      changes: moves.length,
      files: command === "undo" ? moves.length : list.length,
      skipped: 0,
    };
    return info("plan", { plan: { ...last } });
  }
  async function dispatch(q) {
    if (q.op === "hello") return { kind: "hello", version: data.version };
    if (q.op === "sample") {
      active = new Map(initial);
      history = [];
      last = null;
      return info("folder");
    }
    if (q.op === "preview") {
      selection = new Map();
      previous = q.settings;
      return preview(q.settings);
    }
    if (!last || q.id !== last.plan_id) fail("stale");
    if (q.op === "keep") {
      const m = last.moves[q.index];
      selection.set(m.sha256, m.from);
      return preview(previous);
    }
    if (q.op !== "apply" || !q.confirmed) fail("confirm");
    const moves = last.moves.filter((_, i) => q.indexes.includes(i));
    const action = last.command;
    if (
      !moves.length ||
      (action === "undo" && moves.length !== last.moves.length)
    )
      fail("confirm");
    const copy = new Map(active);
    for (const m of moves) {
      if (!copy.has(m.from) || copy.has(m.to)) fail("occupied");
      copy.set(m.to, copy.get(m.from));
      copy.delete(m.from);
    }
    active = copy;
    if (action === "undo") history.pop();
    else history.push(moves);
    const verified =
      action === "undo" &&
      history.length === 0 &&
      active.size === initial.size &&
      [...initial].every(([k, v]) => active.get(k) === v);
    last = null;
    return info("done", { action, verified, count: moves.length });
  }
  function dialog(title, body) {
    panel.innerHTML = `<h2 id="title">${title}</h2>${body}<div class="row end">${button("close", L("Done", "完成"), "", "primary")}</div>`;
    panel.showModal();
  }
  function inspect(p) {
    return `<pre class="sampleText">${esc(active.get(p))}</pre>`;
  }
  return {
    inspect,
    proofButton() {
      return button(
        "proof",
        L("Check all 8 files", "核對 8 份檔案"),
        "fingerprint",
        "border",
      );
    },
    async proof() {
      const checks = await Promise.all(
        [...initial].map(async ([path, before]) => {
          const present = active.has(path);
          const match = present && active.get(path) === before;
          const sha256 =
            window.crypto?.subtle && present ? await hash(path) : null;
          const expected = data.reference[before];
          return {
            path,
            match,
            sha256,
            expected,
            ok: match && (!sha256 || expected === sha256),
          };
        }),
      );
      const total = checks.filter((c) => c.ok).length;
      const local = checks.every((c) => c.sha256);
      const text = local
        ? L(
            "Each restored path and file contents match the original sample. Your browser recomputed the SHA-256 digests below.",
            "逐一比對復原前後的路徑與內容，並由瀏覽器重新計算以下 SHA-256 摘要。",
          )
        : L(
            "Only paths and contents were compared. This browser cannot compute new SHA-256 digests here.",
            "已比對路徑和內容。這個瀏覽器目前無法重新計算 SHA-256 摘要。",
          );
      dialog(
        L("Restored files", "復原結果") + " · " + total + " / " + initial.size,
        `<p>${total === initial.size ? text : L("Some paths or contents differ.", "部分路徑或內容有差異。")}</p>
        <div class="proof-list">${checks
          .map(
            (
              c,
            ) => `<details><summary><b>${c.ok ? "✓" : "!"}</b> ${esc(c.path)}</summary>
          <div>${L("Original SHA-256", "原始摘要")}<code>${c.expected}</code></div>
          <div>${L("After undo", "復原後")}<code>${c.sha256 || "—"}</code></div></details>`,
          )
          .join("")}</div>
        <button class="border" type="button" id="proofFile">${L("Save check results · JSON", "儲存核對結果 · JSON")}</button>`,
      );
      document.getElementById("proofFile").onclick = () => {
        const payload = {
          sample: "course-handover",
          version: data.version,
          verified: total,
          checks,
        };
        const a = document.createElement("a");
        a.href = URL.createObjectURL(
          new Blob([JSON.stringify(payload, null, 2)], {
            type: "application/json",
          }),
        );
        a.download = "TidyStage-sample-recovery.json";
        a.click();
        setTimeout(() => URL.revokeObjectURL(a.href), 5000);
      };
    },
    inventory() {
      dialog(
        L("Eight sample files", "8 份範例檔案"),
        `<p>${L("Open a file to read its contents. Two schedules have the same name and give different room numbers.", "點選檔名就能看內容。有兩份課表同名，教室編號卻不一樣。")}</p>
       <div class="inventory">${[...active.keys()]
         .sort()
         .map(
           (p) =>
             `<details><summary>${paper(p)}${file(p)}<span>${bytes(size(p))}</span></summary>${inspect(p)}</details>`,
         )
         .join("")}</div>`,
      );
    },
    help() {
      const text = L(
        "This browser version uses eight invented files. Reloading resets the folder. Nothing is read from your device.",
        "這個版本只會使用 8 份範例檔案。重新載入網頁就會重設範例，不會讀取你裝置上的檔案。",
      );
      dialog(
        L("Try the course handover", "試做課程交接"),
        `<p>${text}</p><p>${L("Find the file in the email folder and choose Keep this one. Review the proposed paths and stage the copies. Select Undo to restore the last batch.", "找到 email 裡的附件，點選「改留這份」。確認變更內容，暫存副本，再選「復原」，將檔案移回原處。")}</p><p>${L("Select SHA-256 to inspect a match. The desktop app uses Python for file operations. Here you are using a simulation in browser memory.", "點選 SHA-256 可查看完整摘要。桌面版以 Python 處理檔案，這個網頁只在瀏覽器記憶體中模擬操作。")}</p>`,
      );
    },
    async send(message) {
      if (message === "cancel") return;
      try {
        window.receive(await dispatch(JSON.parse(message)));
      } catch (e) {
        window.receive({ kind: "error", code: e.message });
      }
    },
  };
})();

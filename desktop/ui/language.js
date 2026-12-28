// Flags are inline vectors so every system shows the same four choices offline.
const languages = {
  "en-US": ["English (US)", "EN"],
  "zh-TW": ["繁體中文（臺灣）", "繁中"],
  "fr-FR": ["Français", "FR"],
  "uk-UA": ["Українська", "УКР"],
};
function flag(code) {
  const image = (w, h, art) =>
    `<svg class="flag" viewBox="0 0 ${w} ${h}" aria-hidden="true" focusable="false">${art}</svg>`;
  switch (code) {
    case "zh-TW":
      return image(
        90,
        60,
        `<path fill="#fe0000" d="M0 0h90v60H0z"/><path fill="#000095" d="M0 0h45v30H0z"/><g transform="translate(22.5 15)" fill="white">${Array.from({ length: 12 }, (_, n) => `<path transform="rotate(${30 * n})" d="M0 -11.25L-1.9 -5H1.9Z"/>`).join("")}<circle r="6.38" fill="#000095"/><circle r="5.625"/></g>`,
      );
    case "fr-FR":
      return image(
        30,
        20,
        '<path fill="#002654" d="M0 0h10v20H0z"/><path fill="#fff" d="M10 0h10v20H10z"/><path fill="#ed2939" d="M20 0h10v20H20z"/>',
      );
    case "uk-UA":
      return image(
        30,
        20,
        '<path fill="#0057b7" d="M0 0h30v10H0z"/><path fill="#ffd700" d="M0 10h30v10H0z"/>',
      );
    default:
      return image(
        247,
        130,
        `<path fill="white" d="M0 0h247v130H0Z"/><path fill="#b22234" d="${Array.from({ length: 7 }, (_, i) => `M0 ${20 * i}h247v10H0z`).join("")}"/><path fill="#3c3b6e" d="M0 0h98.8v70H0z"/>${Array.from({ length: 9 }, (_, i) => Array.from({ length: 6 - (i % 2) }, (_, j) => `<path transform="translate(${((j * 2 + 1 + (i % 2)) * 98.8) / 12} ${7 * i + 7})" fill="white" d="M0 -4L2.35 3.24 -3.8 -1.24H3.8L-2.35 3.24Z"/>`).join("")).join("")}`,
      );
  }
}
function useLocale(key) {
  locale = Object.prototype.hasOwnProperty.call(languages, key) ? key : "en-US";
  tw = locale === "zh-TW";
  doc.lang = locale;
}
const languageTitle = () => L("Language", "語言", "Langue", "Мова");
function languageButton() {
  return button(
    "lang",
    languages[locale][1] + flag(locale),
    "",
    "language",
    `aria-label="${languageTitle()} · ${languages[locale][0]}" title="${languageTitle()}"`,
  );
}
function languagePanel() {
  panel.innerHTML = `<div class="langpanel"><h2 id="title">${languageTitle()}</h2>${Object.entries(
    languages,
  )
    .map(
      ([k, [name]]) =>
        `<button class="langoption" type="button" data-go="locale" lang="${k}" data-locale="${k}" aria-pressed="${locale === k}"><i aria-hidden="true">${k === locale ? "✓" : ""}</i><span class="grow">${name}</span>${flag(k)}</button>`,
    )
    .join("")}
 <div class="row end">${button("close", L("Close", "關閉"), "", "border")}</div></div>`;
  panel.showModal();
}
function quantity(n, key) {
  const forms = {
    file: [
      "file",
      "files",
      "份檔案",
      "fichier",
      "fichiers",
      "файл",
      "файли",
      "файлів",
    ],
    entry: [
      "entry",
      "entries",
      "筆紀錄",
      "entrée",
      "entrées",
      "запис",
      "записи",
      "записів",
    ],
    group: [
      "group",
      "groups",
      "組",
      "groupe",
      "groupes",
      "група",
      "групи",
      "груп",
    ],
    change: [
      "change",
      "changes",
      "項變更",
      "modification",
      "modifications",
      "зміна",
      "зміни",
      "змін",
    ],
    copy: [
      "copy selected",
      "copies selected",
      "份副本",
      "copie sélectionnée",
      "copies sélectionnées",
      "копія",
      "копії",
      "копій",
    ],
  }[key];
  const form = new Intl.PluralRules(locale).select(n);
  const idx =
    locale === "uk-UA"
      ? form === "one"
        ? 5
        : form === "few"
          ? 6
          : 7
      : locale === "fr-FR"
        ? form === "one"
          ? 3
          : 4
        : tw
          ? 2
          : n === 1
            ? 0
            : 1;
  return forms[idx];
}
const amount = (n, k) => fmt(n) + " " + quantity(n, k);

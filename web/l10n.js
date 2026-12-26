/* Localisation of the screens: every text a person reads comes from a table of the chosen language, by key.

  t("key", {name: value})      the text of that key, with its {name} holes filled
  tn("key", n, {...})          the same for a count: the key holds one form per plural category ("one", "other"…), and {n} is the count
  L10N.lang                    the language of this screen: "fr" or "en"
  L10N.set("en")               choose another language on this screen (kept, the page reloads)

The language: the player's choice on this screen, else the table's (the server writes it in <html data-lang>), else French. The
server sends the table of that language over the French one (/l10n/<lang>.js), loaded before any script of the page, so a missing
English text shows in French, never as a key. Texts of the page itself are marked in the HTML: data-l10n="key" for the text,
data-l10n-title / -placeholder / -aria-label for the attributes; they are filled once, by a call placed just before the page's own scripts (later changes are the code's). */
(() => {
  const KEY = "dnd-lang";
  const html = document.documentElement;
  let lang = "";
  try { lang = localStorage.getItem(KEY) || ""; } catch { /* storage blocked */ }
  lang = lang || html.dataset.lang || "fr";
  if (!["fr", "en"].includes(lang)) lang = "fr";
  // what a screen says to the game master and the server (a player's action, a roll's label) is in the TABLE's language,
  // whatever language this screen shows: proto("key") and pn(name)
  const tableLang = html.dataset.lang === "en" ? "en" : "fr";
  html.lang = lang;
  const rules = new Intl.PluralRules(lang);
  const fill = (s, p) => String(s).replace(/\{(\w+)\}/g, (m, k) => (p && p[k] != null ? p[k] : m));
  const table = () => window.L10N_TABLE || {};
  function t(key, params) {
    const v = table()[key];
    if (v == null) { if (window.L10N_TABLE) console.warn("l10n: no text for", key); return key; }
    return fill(typeof v === "object" ? (v.other ?? Object.values(v)[0]) : v, params);
  }
  function tn(key, n, params = {}) {
    const v = table()[key];
    if (v == null) return t(key, { n, ...params });
    const form = typeof v === "object" ? (v[rules.select(n)] ?? v.other) : v;
    return fill(form, { n, ...params });
  }
  function apply(root = document) {          // a key the table does not hold keeps the French written in the page
    const has = k => table()[k] != null;
    for (const e of root.querySelectorAll("[data-l10n]")) if (has(e.dataset.l10n)) e.textContent = t(e.dataset.l10n);
    for (const attr of ["title", "placeholder", "aria-label", "alt"]) {
      const data = "data-l10n-" + attr;
      for (const e of root.querySelectorAll(`[${data}]`)) if (has(e.getAttribute(data))) e.setAttribute(attr, t(e.getAttribute(data)));
    }
  }
  // rules data and contents the data files write in French (names, descriptions, effects): the code keeps comparing the French,
  // the screens show rn(text), the official English term or our English text (web/l10n/rules_<lang>.js), else the text itself
  const fold = s => String(s).normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/’/g, "'").replace(/\s+/g, " ").toLowerCase().trim();
  let index = null;
  function dataIndex() {
    if (index) return index;
    index = new Map();
    const r = window.L10N_RULES;
    for (const part of [window.L10N_THINGS, window.L10N_CREATION]) for (const [k, v] of Object.entries(part || {})) index.set(fold(k), v);
    if (r) {
      for (const [k, v] of Object.entries(r.spells || {})) index.set(fold(k), v.name);
      for (const [k, v] of Object.entries(r.data || {})) index.set(fold(k), v);
      for (const [k, v] of Object.entries(r.names || {})) index.set(fold(k), v);
    }
    return index;
  }
  function english(text) {
    if (text == null || text === "") return text;
    return known(text) ?? compose(text) ?? text;
  }
  const known = text => window.L10N_RULES?.names?.[text] ?? window.L10N_RULES?.data?.[text] ?? window.L10N_CREATION?.[text] ?? window.L10N_THINGS?.[text] ?? dataIndex().get(fold(text));
  // a line made of short pieces ("1d6+2 perforant, finesse, lancer (6/18 m) ; botte : Ouverture"): each piece in English, or the text as it is
  const PIECES = [
    [/^([\dd+\- ]*\d) (\D+)$/, (m, n, x) => known(x) && `${n} ${known(x).toLowerCase()}`],
    [/^botte : (.+)$/, (m, x) => known(x) && `mastery: ${known(x)}`],
    [/^lancer \((\S+)\/(\S+) m\)$/, (m, a, b) => `thrown (${span(a, b)})`],
    [/^munitions \((\S+)\/(\S+) m, (.+)\)$/, (m, a, b, x) => known(x) && `ammunition (${span(a, b)}, ${known(x)})`],
    [/^polyvalente \((.+)\)$/, (m, d) => `versatile (${d})`],
    [/^CA ([+\d]+)( \+ Dex)?( \(2 au plus\))?$/, (m, n, dex, two) => `AC ${n}${dex ? " + Dex" : ""}${two ? " (max 2)" : ""}`],
    [/^Force (\d+) requise$/, (m, n) => `Strength ${n} required`],
    [/^par (\d+)$/, (m, n) => `per ${n}`],
    [/^niveau (\d+)$/, (m, n) => `level ${n}`],
    [/^choix dit pour le niveau (\d+)$/, (m, n) => `chosen for level ${n}`],
    [/^(sphère|cône|ligne|cube) de (\S+) m$/, (m, x, n) => `${len(metres(n))} ${{ sphère: "sphere", cône: "cone", ligne: "line", cube: "cube" }[x]}`],
  ];
  const metres = x => Number(x.replace(",", "."));
  const span = (a, b) => `${num(metres(a))}/${len(metres(b))}`;
  function compose(text) {
    text = String(text);
    if (!/[\d,;:]/.test(text) || text.length > 200) return null;
    const one = x => known(x) ?? PIECES.reduce((got, [re, say]) => got || (re.test(x) ? x.replace(re, (...m) => say(...m) || "") : ""), "");
    const line = part => { const out = part.split(/, (?![^(]*\))/).map(one); return out.every(Boolean) ? out.join(", ") : null; };
    const parts = text.split(" ; "), said = parts.map(p => known(p) ?? line(p));          // the player's own note after a semicolon stays as written
    return said.some(Boolean) ? said.map((x, i) => x ?? parts[i]).join("; ") : null;
  }
  // canon(text): a message of an English table in the French words the effects and the log parser read (names of spells,
  // weapons, items back to their French identifiers, and the few sentence shapes they look for); a French table's text as it is
  let back = null;
  function canon(text) {
    if (tableLang === "fr" || text == null) return text;
    if (!back) {
      const r = window.L10N_RULES || {}, pairs = [];
      for (const [fr, v] of Object.entries(r.spells || {})) if (v.name) pairs.push([v.name, fr]);
      for (const [fr, en] of Object.entries({ ...(r.data || {}), ...(r.names || {}) })) if (en && en.length > 2 && !/\{/.test(en)) pairs.push([en, fr]);
      const map = new Map(pairs.sort((a, b) => b[0].length - a[0].length));
      const esc = s => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
      back = { map, re: map.size ? new RegExp(`\\b(?:${[...map.keys()].map(esc).join("|")})\\b`, "g") : null };
    }
    let s = String(text)
      .replace(/^I attack (.+?) with /, "J'attaque $1 avec ").replace(/^Damage of (.+?) against (.+?):/, "Dégâts de $1 contre $2 :")
      .replace(/^Damage, /, "Dégâts, ").replace(/\bI cast /g, "Je lance ").replace(/ casts /g, " lance ")
      .replace(/ on (.+?):/, " sur $1 :").replace(/ on ([^.]+?)\.$/, " sur $1.");
    if (back.re) s = s.replace(back.re, m => back.map.get(m) ?? m);
    return s;
  }
  const rn = text => lang === "fr" ? text : english(text);
  const pn = text => tableLang === "fr" ? text : english(text);
  function proto(key, params) {
    const own = tableLang === lang ? table() : window.L10N_PROTO || {};
    const v = own[key] ?? table()[key];
    if (v == null) return t(key, params);
    return fill(typeof v === "object" ? (v.other ?? Object.values(v)[0]) : v, params);
  }
  function rspell(nom) { return lang === "fr" ? null : (window.L10N_RULES?.spells || {})[nom] || [...Object.entries(window.L10N_RULES?.spells || {})].find(([k]) => fold(k) === fold(nom))?.[1] || null; }
  // a distance the table counts in metres, in the screen's units: num() the number, len() with its unit
  let units = "";
  try { units = localStorage.getItem("dnd-units") || ""; } catch { /* storage blocked */ }
  let feet = units ? units === "ft" : lang === "en";          // this screen's choice in Settings, else feet in English and metres in French
  const num = m => feet ? String(Math.round(Number(m) / 1.5 * 5)) : Number(m).toLocaleString(lang === "en" ? "en-GB" : "fr-FR");
  const len = m => feet ? `${num(m)} ft` : `${num(m)} m`;
  window.t = t;
  window.tn = tn;
  window.rn = rn;
  window.L10N = {
    lang, tableLang, units, t, tn, rn, pn, proto, canon, rspell, num, len, apply, has: k => table()[k] != null,
    set(next) { try { localStorage.setItem(KEY, next); } catch { /* not kept */ } location.reload(); },
    setUnits(next) {          // metres or feet, changed live: the next drawing of the page uses them
      units = next || ""; feet = units ? units === "ft" : lang === "en"; this.units = units;
      try { localStorage.setItem("dnd-units", units); } catch { /* not kept */ }
    },
  };
  // the table of the language, before the rest of the page runs (a script written while the page is being read runs in order)
  if (tableLang !== lang) document.write(`<script src="/l10n/${tableLang}.js"><\/script><script>window.L10N_PROTO = window.L10N_TABLE;<\/script>`);
  document.write(`<script src="/l10n/${lang}.js"><\/script>`);
  if (lang !== "fr" || tableLang !== "fr") document.write(`<script src="/static/l10n/rules_en.js"><\/script><script src="/static/l10n/creation_en.js"><\/script>`);
})();

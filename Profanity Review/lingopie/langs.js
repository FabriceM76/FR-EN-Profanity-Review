/*
 * Languages of the Lingopie CMS, their matching rules, and the word-list packs.
 *
 * - LANGUAGES: every target language of the CMS (id = the catalog id in /cms/shows/<id>),
 *   with the dialects that point to it and how its words are matched.
 * - parsePack(text): reads a team profanity list (the .txt made with the
 *   "Profanity Wordlist Prompt": category | severity | match | forms | note,
 *   then INNOCENT LOOK-ALIKES, LANGUAGE RULES, TEST SENTENCES).
 * - loadPack(code): the list of a language — one imported by the user (saved in
 *   this Chrome profile) or the one built into the extension (packs/<code>.json).
 *   French and English use the hand-tuned lists of lexicon*.js.
 * - detectLanguage(lines): guesses the language of subtitle lines.
 */
(function (root) {
  "use strict";

  // fold: how letters are compared
  //   latin   = capitals and accents ignored (é = e)
  //   latin-n = same, but ñ stays ñ (coño ≠ cono)
  //   none    = capitals ignored, accents kept (ä ≠ a, å ≠ a): the lists hold the unaccented spellings
  //   greek   = capitals ignored, tonos kept (μαλάκα ≠ μαλακά), final ς = σ
  //   cyrillic= capitals ignored, ё = е
  //   cjk     = full-width Latin letters = normal letters
  // boundary: word = whole words · none = anywhere in the text (Chinese, Japanese) · start = word start (Korean particles)
  // capName : a Capitalised word in mid-sentence is a name (not for German: every noun has a capital)
  // clitics : letters glued in front of a word (Hebrew ו ה ב כ ל מ ש)
  const HE_CLITICS = ["לכשה", "וכשה", "וכש", "ומש", "כשה", "לכש", "ושה", "ושכ", "מהש", "וה", "וב", "וכ", "ול", "ומ", "וש", "מה", "שה", "כש", "מש", "לש", "בש", "שב", "של", "שכ", "שמ", "ו", "ה", "ב", "כ", "ל", "מ", "ש"];
  const LANGUAGES = [
    { code: "fr", id: 32, name: "French", native: "Français", fold: "latin", boundary: "word", capName: true, dialects: ["France", "Corsica", "New Caledonia", "Belgium", "Switzerland", "Canada", "Morocco"] },
    { code: "en", id: 29, name: "English", native: "English", fold: "latin", boundary: "word", capName: true, dialects: ["USA", "UK", "Australia", "Scotland", "South Africa", "Canada", "India"] },
    { code: "es", id: 31, name: "Spanish", native: "Español", fold: "latin-n", boundary: "word", capName: true, dialects: ["Spain", "Mexico", "Argentina", "Bolivia", "Chile", "Colombia", "Costa Rica", "Cuba", "Dominican Republic", "Ecuador", "Guatemala", "Nicaragua", "Panama", "Paraguay", "Peru", "Puerto Rico", "Uruguay", "Venezuela", "El Salvador", "Honduras"] },
    { code: "de", id: 41, name: "German", native: "Deutsch", fold: "none", boundary: "word", capName: false, dialects: ["Germany", "Austria", "Switzerland"] },
    { code: "it", id: 42, name: "Italian", native: "Italiano", fold: "latin", boundary: "word", capName: true, dialects: ["Italy", "Switzerland"] },
    { code: "pt", id: 33, name: "Portuguese", native: "Português", fold: "latin", boundary: "word", capName: true, dialects: ["Brazil", "Portugal", "Angola", "Mozambique"] },
    { code: "ru", id: 23, name: "Russian", native: "Русский", fold: "cyrillic", boundary: "word", capName: true, dialects: ["Russia", "Belarus", "Kazakhstan", "Kyrgyzstan"] },
    { code: "zh", id: 46, name: "Chinese", native: "中文", fold: "cjk", boundary: "none", capName: false, dialects: ["China", "Taiwan", "Hong Kong"] },
    { code: "ja", id: 43, name: "Japanese", native: "日本語", fold: "cjk", boundary: "none", capName: false, dialects: ["Japan"] },
    { code: "ko", id: 44, name: "Korean", native: "한국어", fold: "cjk", boundary: "start", capName: false, dialects: ["Korea"] },
    { code: "nl", id: 52, name: "Dutch", native: "Nederlands", fold: "latin", boundary: "word", capName: true, dialects: ["Netherlands", "Belgium"] },
    { code: "sv", id: 56, name: "Swedish", native: "Svenska", fold: "none", boundary: "word", capName: true, dialects: ["Sweden"] },
    { code: "no", id: 55, name: "Norwegian", native: "Norsk", fold: "none", boundary: "word", capName: true, dialects: ["Norway"] },
    { code: "da", id: 58, name: "Danish", native: "Dansk", fold: "none", boundary: "word", capName: true, dialects: ["Denmark"] },
    { code: "el", id: 54, name: "Greek", native: "Ελληνικά", fold: "greek", boundary: "word", capName: true, dialects: ["Greece", "Cyprus"] },
    { code: "he", id: 30, name: "Hebrew", native: "עברית", fold: "hebrew", boundary: "word", capName: false, clitics: HE_CLITICS, rtl: true, dialects: ["Israel"] },
    { code: "pl", id: 53, name: "Polish", native: "Polski", fold: "none", boundary: "word", capName: true, dialects: ["Poland"] },
    { code: "tr", id: 47, name: "Turkish", native: "Türkçe", fold: "none", boundary: "word", capName: true, dialects: ["Turkey"] },
    { code: "uk", id: 45, name: "Ukrainian", native: "Українська", fold: "none", boundary: "word", capName: true, dialects: ["Ukraine"] },
    { code: "ar", id: 50, name: "Arabic", native: "العربية", fold: "none", boundary: "word", capName: false, rtl: true, dialects: ["Morocco", "Egypt", "Lebanon", "Saudi Arabia"] },
    { code: "hi", id: 40, name: "Hindi", native: "हिन्दी", fold: "none", boundary: "word", capName: false, dialects: ["India"] },
    { code: "cy", id: 57, name: "Welsh", native: "Cymraeg", fold: "latin", boundary: "word", capName: true, dialects: ["Wales"] }
  ];
  /**
   * Languages this build scans (null = every language). The FR · EN · EL build sets ["fr", "en", "el"]:
   * the others are still recognised, so the warning can say a show is in a language it does not scan.
   */
  const ENABLED = ["fr", "en", "el"];
  const isEnabled = (code) => !ENABLED || ENABLED.includes(code);
  const PICKABLE = LANGUAGES.filter((l) => isEnabled(l.code));
  const BY_CODE = new Map(LANGUAGES.map((l) => [l.code, l]));
  const BY_ID = new Map(LANGUAGES.map((l) => [String(l.id), l]));
  /** built-in lists shipped with the extension (French and English are in lexicon*.js) */
  const BUILTIN = ["fr", "en", "es", "de", "it", "ru", "zh", "nl", "sv", "el", "he"].filter(isEnabled);

  function lang(code) { return BY_CODE.get(code) || { code, name: String(code || "").toUpperCase(), native: "", fold: "none", boundary: "word", capName: true, dialects: [], custom: true }; }
  const langName = (code) => lang(code).name;
  const langByCatalogId = (id) => BY_ID.get(String(id)) || null;
  /** the language a CMS dialect points to, if only one language uses it */
  function langOfDialect(d) {
    d = String(d || "").trim();
    if (!d || /^(no dialect|neutral|select)$/i.test(d)) return null;
    const hits = LANGUAGES.filter((l) => l.dialects.includes(d));
    return hits.length === 1 ? hits[0].code : null;
  }

  /**
   * English swear words that turn up in every language's subtitles (Fuck off, Bullshit, WTF).
   * Added after the language's own list, so its own rows win; switch off in the Words tab.
   */
  const INTL_EN = [
    ["fuck|fucking|fucked|fucker|fuckers|fucks|fuckin|fuck off|fuck you|fucking hell|what the fuck|motherfucker|motherfuckers|motherfucking", "anglicism", "high", "", "English swear word"],
    ["cunt|cunts", "anglicism", "high", "", "English swear word (very strong)"],
    ["shit|shitty|bullshit|holy shit|goddamn|goddammit|son of a bitch", "anglicism", "medium", "", "English swear word"],
    ["bitch|bitches|asshole|assholes|dickhead|dickheads", "anglicism", "medium", "", "English insult"],
    ["wtf|stfu|gtfo|omfg", "anglicism", "medium", "", "English abbreviation (what the fuck, shut the fuck up…)"]
  ];

  // ------------------------------------------------------------ team list parser
  const CATS = new Set(["swear", "insult", "sexual", "slur", "slang", "abbrev", "regional", "religious", "anglicism", "context", "euphemism", "drugs", "violence", "verlan", "sacre"]);
  const SEVS = new Set(["high", "medium", "low", "check"]);
  const lowerEach = (s) => { let o = ""; for (const ch of s) { const l = ch.toLowerCase(); o += l.length === 1 ? l : ch; } return o; };
  const field = (note, name) => { const m = note.match(new RegExp("(?:^|\\s/\\s)" + name + ":\\s*(.*?)(?=\\s/\\s[A-Z][\\w /()-]{1,30}:\\s|$)")); return m ? m[1].trim() : ""; };

  /**
   * Text of a team list -> { code, name, generated, reviewedBy, LEXICON, PROTECT, TESTS, RULES, stats }
   * LEXICON entry: [forms "a|b", category, severity, flags "", note, cues[]]
   */
  function parsePack(text, codeHint) {
    const lines = String(text || "").replace(/^﻿/, "").split(/\r?\n/);
    const head = lines[0] || "";
    const hm = head.match(/PROFANITY LIST\s*-\s*(.*?)\s*\(([A-Za-z]{2,3}(?:-[A-Za-z]+)?)\)/i);
    const code = (codeHint || (hm ? hm[2] : "") || "").toLowerCase();
    const gen = (head.match(/generated\s+([\d-]+)/i) || [])[1] || "";
    const rev = (head.match(/reviewed by:\s*(.*)$/i) || [])[1] || "";
    const LEXICON = [], PROTECT = [], TESTS = [], RULES = [];
    let sec = null, rows = 0, forms = 0, skipped = 0;
    const seenForm = new Set();
    for (const raw of lines.slice(1)) {
      const line = raw.trim();
      if (!line) continue;
      const sm = line.match(/^===\s*(.*?)\s*===$/);
      if (sm) { const s = sm[1].toUpperCase(); sec = /INNOCENT|LOOK-?ALIKE/.test(s) ? "look" : /RULES/.test(s) ? "rules" : /TEST/.test(s) ? "tests" : /SUMMARY/.test(s) ? "summary" : "lex"; continue; }
      if (!sec || sec === "summary") continue;
      if (sec === "rules") { RULES.push(line); continue; }
      if (sec === "tests") {
        const p = line.split(/\s\|\s/);
        if (p.length >= 2 && /^T\d+/i.test(p[0])) {
          const exp = (p.slice(2).join(" | ").match(/expected:\s*([^|]*)/i) || [])[1] || "";
          TESTS.push([p[0].trim(), p[1].trim(), exp.trim().replace(/^\((?:none|nothing)\)$/i, "")]);
        }
        continue;
      }
      if (sec === "look") {
        const m = line.match(/^(.*?)\s+-\s+looks like\s+/i);
        if (!m) continue;
        m[1].split(/\s+\/\s+|;\s*/).map((x) => x.replace(/\([^)]*\)/g, "").replace(/\s+/g, " ").trim()).filter((x) => x && x.length < 60).forEach((x) => PROTECT.push(x));
        continue;
      }
      // lexicon row: category | severity | match | forms | note
      const p = line.split(/(?<!\\)\s\|\s/);
      if (p.length < 4) { skipped++; continue; }
      let [cat, sev, match, fl] = p.map((x) => x.trim().toLowerCase());
      fl = p[3].trim();
      const note = p.slice(4).join(" | ").replace(/\\\|/g, "|").trim();
      if (!CATS.has(cat)) cat = cat === "verlan" ? "verlan" : "slang";
      if (!SEVS.has(sev)) sev = cat === "context" ? "check" : "medium";
      const list = [];
      for (let f of fl.replace(/\\\|/g, "|").split(/;\s*/)) {
        f = f.replace(/\s+/g, " ").trim().replace(/[.!?]+$/, "");
        if (!f || f.length > 80) continue;
        const k = lowerEach(f);
        if (seenForm.has(cat + "|" + k) || list.some((x) => lowerEach(x) === k)) continue;
        list.push(f);
      }
      if (!list.length) { skipped++; continue; }
      list.forEach((f) => seenForm.add(cat + "|" + lowerEach(f)));
      rows++; forms += list.length;
      // short note for the reviewer: the meaning, then the row ID
      const id = (note.match(/\bID:\s*([a-z]{2,3}-\d+)/i) || note.match(/\[([a-z]{2,3}-\d+)\]/i) || [])[1] || "";
      let short = field(note, "Meaning") || note.replace(/\bID:\s*[a-z]{2,3}-\d+\s*\/?\s*/i, "").split(/\s+-\s+censored:|\s\/\s(?:Sources|Example|Region\/register):/i)[0];
      short = short.replace(/\s+/g, " ").trim();
      if (short.length > 170) short = short.slice(0, 167).replace(/\s+\S*$/, "") + "…";
      if (id) short += (short ? " " : "") + "[" + id + "]";
      const cues = field(note, "Innocent cues").split(/;\s*/).map((x) => x.trim()).filter((x) => x && x.length < 40);
      LEXICON.push([list.join("|"), cat, sev, "", short, cues.length ? cues : undefined]);
    }
    // strongest rows first: when a form is listed twice (e.g. swear and context), the stronger row is reported
    const RANK = { high: 3, medium: 2, low: 1, check: 0 };
    LEXICON.sort((a, b) => RANK[b[2]] - RANK[a[2]]);
    // a look-alike spelled exactly like a listed word is the same word (e.g. a name): it stays flagged
    const all = new Set(LEXICON.flatMap((e) => e[0].split("|").map(lowerEach)));
    const protect = [...new Set(PROTECT)].filter((x) => !all.has(lowerEach(x)));
    return { code, name: lang(code).name, generated: gen, reviewedBy: rev, LEXICON, PROTECT: protect, TESTS, RULES,
      stats: { rows, forms, lookalikes: protect.length, tests: TESTS.length, skipped } };
  }

  // ------------------------------------------------------------ pack loading
  const STORE_KEY = (code) => "lpfr_pack_" + code;
  const hasChrome = typeof chrome !== "undefined" && chrome.storage && chrome.storage.local;
  const cache = new Map();

  function builtinLex(code) {
    if (code === "fr") return root.LPFR_LEXICON || null;
    if (code === "en") return root.LPFR_LEXICON_EN || null;
    return null;
  }
  /** imported lists saved in this Chrome profile: { code: {name, generated, rows, forms, importedAt} } */
  function importedIndex() {
    return new Promise((res) => {
      if (!hasChrome) return res({});
      chrome.storage.local.get("lpfr_pack_index", (o) => res((o && o.lpfr_pack_index) || {}));
    });
  }
  async function loadPack(code) {
    if (!code) return null;
    if (cache.has(code)) return cache.get(code);
    const p = (async () => {
      const idx = await importedIndex();
      if (idx[code] && hasChrome) {
        const o = await new Promise((res) => chrome.storage.local.get(STORE_KEY(code), res));
        if (o && o[STORE_KEY(code)]) return Object.assign({ source: "imported" }, o[STORE_KEY(code)]);
      }
      const b = builtinLex(code);
      if (b) return { code, source: "builtin", LEXICON: b.LEXICON, NEVER: b.NEVER, KISS_BEFORE: b.KISS_BEFORE, PROTECT: [] };
      if (BUILTIN.includes(code)) {
        try {
          const url = hasChrome && chrome.runtime && chrome.runtime.getURL ? chrome.runtime.getURL(`packs/${code}.json`) : `packs/${code}.json`;
          const r = await fetch(url);
          if (r.ok) return Object.assign({ source: "builtin" }, await r.json());
        } catch (e) { /* fall through */ }
      }
      return null;
    })();
    cache.set(code, p);
    const v = await p;
    if (!v) cache.delete(code);
    return v;
  }
  function loadPackSync(code) {     // node tests: packs/<code>.json next to this file
    const b = builtinLex(code);
    if (b) return { code, source: "builtin", LEXICON: b.LEXICON, NEVER: b.NEVER, KISS_BEFORE: b.KISS_BEFORE, PROTECT: [] };
    try { return JSON.parse(require("fs").readFileSync(require("path").join(__dirname, "packs", code + ".json"), "utf8")); } catch (e) { return null; }
  }
  async function saveImportedPack(pack) {
    const idx = await importedIndex();
    idx[pack.code] = { name: pack.name || langName(pack.code), generated: pack.generated, reviewedBy: pack.reviewedBy, rows: pack.stats.rows, forms: pack.stats.forms, importedAt: Date.now() };
    await new Promise((res) => chrome.storage.local.set({ [STORE_KEY(pack.code)]: { code: pack.code, name: pack.name, generated: pack.generated, LEXICON: pack.LEXICON, PROTECT: pack.PROTECT, TESTS: pack.TESTS }, lpfr_pack_index: idx }, res));
    cache.delete(pack.code);
  }
  async function removeImportedPack(code) {
    const idx = await importedIndex();
    delete idx[code];
    await new Promise((res) => chrome.storage.local.set({ lpfr_pack_index: idx }, res));
    await new Promise((res) => chrome.storage.local.remove(STORE_KEY(code), res));
    cache.delete(code);
  }
  /** languages that have a word list (built in or imported) */
  async function availableCodes() {
    const idx = await importedIndex();
    return [...new Set(BUILTIN.concat(Object.keys(idx).filter(isEnabled)))];
  }
  function forgetPack(code) { cache.delete(code); }

  // ------------------------------------------------------------ language detection
  const STOP = {
    en: "the you and to it that is of what i in this not we me be have for my your on he was do are no just don't i'm it's with can know all so get but they she her him like there right go here at well",
    fr: "le la les de des du un une et est je tu il elle pas que qui ce ça vous nous on mais avec pour dans c'est j'ai qu'il sur oui non bien très tout fait suis moi toi rien",
    es: "el la los las de que y en un una no es por con para lo se me te qué está pero mi tu yo eso esto muy bien sí ya su al del cómo nada",
    it: "il la le di che e è non un una per con mi ti si sono lo gli ma cosa questo come ho hai più perché sei della del bene sì anche",
    de: "der die das und ist nicht ich du ein eine zu es sie er wir was mit den dem auf ja nein mir dich mich hast habe bin sind auch noch aber wie",
    nl: "de het een en is niet ik je dat wat van zijn we hij ze er maar met voor op dan nee ja heb hebt jij mij me wel dit hoe",
    sv: "och det att jag du är en ett inte på som har med för vad han hon vi de mig dig var så kan här nu ska bara",
    no: "og det at jeg du er en et ikke på som har med for hva han hun vi de meg deg var så kan her nå skal bare",
    da: "og det at jeg du er en et ikke på som har med for hvad han hun vi de mig dig var så kan her nu skal bare",
    pt: "o a os as de que e é não um uma do da em para com eu você se me te isso mas por mais muito está bem sim já",
    pl: "nie to się jest że na w z co jak ja ty mi go już tak czy do ale mnie jestem",
    tr: "bir ve bu da de ne için ben sen o mı mi değil var çok ama gibi daha evet hayır",
    cy: "y yr a i yn ac mae ni dw ti fi beth ar o hi fe ddim chi ond"
  };
  const STOPSETS = Object.fromEntries(Object.entries(STOP).map(([k, v]) => [k, new Set(v.split(" "))]));
  /**
   * lines: array of strings -> { code, confidence (0..1), why }
   * Scripts first (Greek, Cyrillic, Hebrew, Arabic, Chinese, Japanese, Korean, Devanagari),
   * then the most frequent small words for Latin-script languages.
   */
  function detectLanguage(lines) {
    const text = (Array.isArray(lines) ? lines.join("\n") : String(lines || "")).slice(0, 40000);
    const count = (re) => (text.match(re) || []).length;
    const letters = count(/\p{L}/gu) || 1;
    const scripts = [
      ["he", count(/[֐-׿]/g)], ["el", count(/[Ͱ-Ͽἀ-῿]/g)], ["ar", count(/[؀-ۿ]/g)],
      ["hi", count(/[ऀ-ॿ]/g)], ["ko", count(/[가-힯ᄀ-ᇿ]/g)], ["ja", count(/[぀-ヿ]/g)],
      ["zh", count(/[一-鿿]/g)], ["cyr", count(/[Ѐ-ӿ]/g)]
    ].sort((a, b) => b[1] - a[1]);
    let [best, n] = scripts[0];
    if (n / letters > 0.3) {
      if (best === "zh" && count(/[぀-ヿ]/g) > n * 0.05) best = "ja";
      if (best === "cyr") best = count(/[іїєґІЇЄҐ]/g) > n * 0.004 ? "uk" : "ru";
      return { code: best, confidence: Math.min(1, n / letters + 0.2), why: "alphabet" };
    }
    const words = text.toLowerCase().replace(/[’‘]/g, "'").match(/[\p{L}']+/gu) || [];
    if (words.length < 8) return { code: null, confidence: 0, why: "too little text" };
    const score = {};
    for (const w of words) for (const k in STOPSETS) if (STOPSETS[k].has(w)) score[k] = (score[k] || 0) + 1;
    const ranked = Object.entries(score).sort((a, b) => b[1] - a[1]);
    if (!ranked.length) return { code: null, confidence: 0, why: "no common word found" };
    const [c1, s1] = ranked[0], s2 = ranked[1] ? ranked[1][1] : 0;
    const share = s1 / words.length, margin = s2 ? s1 / s2 : 3;
    const confidence = Math.max(0, Math.min(1, (share * 2.5) * Math.min(1, (margin - 1) / 0.6)));
    return { code: c1, confidence, why: "common words", second: ranked[1] ? ranked[1][0] : null };
  }

  root.LPFR_LANGS = { LANGUAGES, PICKABLE, ENABLED, isEnabled, BUILTIN, INTL_EN, lang, langName, langByCatalogId, langOfDialect, parsePack, loadPack, loadPackSync,
    saveImportedPack, removeImportedPack, importedIndex, availableCodes, forgetPack, detectLanguage, lowerEach };
  if (typeof module !== "undefined" && module.exports) module.exports = root.LPFR_LANGS;
})(typeof self !== "undefined" ? self : globalThis);

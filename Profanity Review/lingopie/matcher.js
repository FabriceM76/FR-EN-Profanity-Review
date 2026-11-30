/*
 * French profanity matcher - JavaScript port of the flagging logic of the
 * VTT FR tool (vttfr/french.py: _find_terms, find_profanity,
 * find_sexual_context, censor convention) plus a minimal VTT parser
 * (vttfr/vtt.py).
 *
 * Rules kept from the Python tool:
 *   - whole words only, case-insensitive, typographic apostrophes = '
 *   - a hyphen INSIDE a word is part of the word: "cul-de-sac" is not "cul"
 *   - "un baiser" (a kiss) is not the verb "baiser"
 *   - when two terms overlap, only the longest is reported
 *     ("ferme ta gueule" rather than "ta gueule")
 *   - nothing is changed: words are only flagged for a human to review
 *   - client convention: "putain" is written "P**ain"
 * Every other language (v2): the rules of LPFR_LANGS (langs.js) and the word list of
 * its pack — accents kept or ignored, whole words or anywhere (Chinese), Hebrew
 * prefixes, German capitals, look-alikes protected (Scunthorpe, kukeliku, 操作).
 * Added for the CMS:
 *   - a dialogue dash glued to a word ("-Putain !") is NOT a word hyphen
 *   - accent-insensitive matching ("batard" = "bâtard"), unless flagged "n"
 *   - conjugations of -er verbs and plurals are generated automatically
 *   - "*" wildcard in custom words ("merd*")
 */
(function (root) {
  "use strict";

  const req = (f) => (typeof require !== "undefined" ? require(f) : null);
  const LEX_FR = () => root.LPFR_LEXICON || req("./lexicon.js");
  const LEX_EN = () => root.LPFR_LEXICON_EN || req("./lexicon-en.js");
  const REG = () => root.LPFR_LANGS || req("./langs.js");
  const PACKS = new Map();             // code -> pack set by setPack() (loaded by the content script)

  // ----------------------------------------------------------- normalisation
  const APOS = /[’‘ʼ`´′]/;
  const SPACES = /[    ]/;

  // Same-length transforms, so match positions map back to the original text.
  function lowerChar(ch) {
    if (APOS.test(ch)) return "'";
    if (SPACES.test(ch)) return " ";
    const l = ch.toLowerCase();
    return l.length === 1 ? l : ch;
  }
  function foldChar(ch) {
    const l = lowerChar(ch);
    const d = l.normalize("NFD");
    return d.length > 1 && /[a-z]/.test(d[0]) ? d[0] : l;
  }
  function lowerText(t) { let o = ""; for (let i = 0; i < t.length; i++) o += lowerChar(t[i]); return o; }
  function foldText(t) { let o = ""; for (let i = 0; i < t.length; i++) o += foldChar(t[i]); return o; }

  /**
   * Letter comparison of a language (same-length transforms, so positions still match the text).
   * latin: accents ignored · latin-n: accents ignored except ñ · none: accents kept ·
   * greek: tonos kept, ς = σ · cyrillic: ё = е · hebrew: maqaf = hyphen, geresh = ' · cjk: full-width = ASCII
   */
  const FOLDERS = {};
  function folder(kind) {
    if (FOLDERS[kind]) return FOLDERS[kind];
    let low = lowerChar, fold;
    if (kind === "hebrew") low = (ch) => (ch === "\u05BE" ? "-" : ch === "\u05F3" ? "'" : ch === "\u05F4" ? '"' : lowerChar(ch));
    if (kind === "cjk") low = (ch) => { const c = ch.charCodeAt(0); if (c >= 0xFF01 && c <= 0xFF5E) return lowerChar(String.fromCharCode(c - 0xFEE0)); return c === 0x3000 ? " " : lowerChar(ch); };
    if (kind === "latin") fold = foldChar;
    else if (kind === "latin-n") fold = (ch) => { const l = lowerChar(ch); return l === "ñ" ? l : foldChar(ch); };
    else if (kind === "greek") fold = (ch) => { const l = lowerChar(ch); return l === "ς" ? "σ" : l; };
    else if (kind === "cyrillic") fold = (ch) => { const l = lowerChar(ch); return l === "ё" ? "е" : l; };
    else fold = low;
    const cache = (fn) => { const m = new Map(); return (t) => { let o = ""; for (let i = 0; i < t.length; i++) { const ch = t[i]; let v = m.get(ch); if (v === undefined) { v = fn(ch); if (v.length !== 1) v = ch; m.set(ch, v); } o += v; } return o; }; };
    const lowerT = kind === "latin" ? lowerText : cache(low), foldT = kind === "latin" ? foldText : cache(fold);
    return (FOLDERS[kind] = { lowerText: lowerT, foldText: foldT, cleanTerm: (t) => lowerT(String(t || "").normalize("NFC")).replace(/\s+/g, " ").trim() });
  }

  // normalise a term typed by a person: lower case, one space, ' apostrophe
  function cleanTerm(t) {
    return lowerText(String(t || "").normalize("NFC")).replace(/\s+/g, " ").trim();
  }

  // ----------------------------------------------------------- inflection
  const VERB_ENDINGS = ["er", "e", "es", "ent", "ons", "ez", "é", "ée", "és", "ées",
    "ais", "ait", "aient", "ions", "iez", "ant",
    "erai", "eras", "era", "erons", "erez", "eront",
    "erais", "erait", "erions", "eriez", "eraient"];

  function conjugateEr(verb) {
    if (!/^[\p{L}]+er$/u.test(verb)) return [verb];
    const stem = verb.slice(0, -2);
    return VERB_ENDINGS.map((e) => {
      const hard = /^[ao]/.test(e);
      if (hard && stem.endsWith("c")) return stem.slice(0, -1) + "ç" + e;
      if (hard && stem.endsWith("g")) return stem + "e" + e;
      return stem + e;
    });
  }
  function pluralise(w) {
    if (w.includes(" ") || /[sxz*]$/.test(w)) return [w];
    return [w, w + "s"];
  }
  function inflectAdj(w) {           // custom "plural + feminine" mode
    const out = new Set(pluralise(w));
    if (!w.includes(" ") && !w.endsWith("*")) {
      if (w.endsWith("é")) ["ée", "és", "ées"].forEach((s) => out.add(w.slice(0, -1) + s));
      else if (!w.endsWith("e")) [w + "e", w + "es"].forEach((s) => out.add(s));
    }
    return [...out];
  }

  // ---- English: verbs (-s/-es, -ed, -ing, -in, -in', -er, -ers) and plurals
  function inflectEn(w) {
    if (!/^[a-z]+$/.test(w)) return [w];
    const sib = /(s|sh|ch|x|z)$/.test(w);
    const dbl = /[^aeiou][aeiou][bdgklmnprt]$/.test(w) && w.length <= 5 ? w + w.slice(-1) : w;   // shit -> shitt-
    const stemE = w.endsWith("e") ? w.slice(0, -1) : dbl;
    return [w, sib ? w + "es" : w + "s", w.endsWith("e") ? w + "d" : dbl + "ed", stemE + "ing", stemE + "in", stemE + "in'",
      w.endsWith("e") ? w + "r" : dbl + "er", w.endsWith("e") ? w + "rs" : dbl + "ers"];
  }
  function pluralEn(w) {
    if (w.includes(" ") || w.includes("*")) return [w];
    if (/[^aeiou]y$/.test(w)) return [w, w.slice(0, -1) + "ies"];
    if (/(s|sh|ch|x|z)$/.test(w)) return [w, w + "es"];
    return [w, w + "s"];
  }

  /**
   * Language profiles. French: a hyphen inside a word keeps it whole
   * (cul-de-sac), except detachable particles (con-là, nique-le) and dialogue
   * dashes. English: a hyphen separates words (half-assed, dumb-ass).
   */
  const SUFFIX_OK = "(?:là|la|ci|moi|toi|le|les|lui|nous|vous|leur|en|y|t)(?![\\p{L}\\p{N}])";
  const LANGS = {
    fr: { name: "French", lex: LEX_FR, verb: conjugateEr, verbOk: (f) => /er$/.test(f), plural: pluralise, gender: inflectAdj,
          before: "(?<![\\p{L}\\p{N}_*])(?<![\\p{L}\\p{N}]-)",
          after: "(?![\\p{L}\\p{N}_*])(?!-(?!" + SUFFIX_OK + ")[\\p{L}\\p{N}])" },
    en: { name: "English", lex: LEX_EN, verb: inflectEn, verbOk: () => true, plural: pluralEn, gender: pluralEn,
          before: "(?<![\\p{L}\\p{N}_*])", after: "(?![\\p{L}\\p{N}_*])" }
  };

  /** the rules of any language: French and English above, the others from langs.js */
  function profile(lang) {
    if (LANGS[lang]) return LANGS[lang];
    const L = REG() ? REG().lang(lang) : { code: lang, name: lang, fold: "none", boundary: "word", capName: true };
    const same = (w) => [w];
    const word = L.boundary === "none" ? "" : "(?<![\\p{L}\\p{N}_*])";
    return (LANGS[lang] = { name: L.name, lex: () => PACKS.get(lang) || null, verb: same, verbOk: () => false, plural: same, gender: same,
      fold: L.fold || "none", boundary: L.boundary || "word", capName: L.capName !== false, clitics: L.clitics || null, generic: true,
      before: L.clitics ? "" : word, after: L.boundary === "word" ? "(?![\\p{L}\\p{N}_*])" : "" });
  }
  function setPack(code, pack) {
    const P = profile(code);
    if (!P.generic) P.override = pack && pack.source === "imported" ? pack : null;    // fr/en: an imported list replaces the built-in one
    else if (pack) PACKS.set(code, pack); else PACKS.delete(code);
  }
  /** the word list used for a language (null = none yet) */
  function getPack(code) { const P = profile(code); return P.override || P.lex() || null; }

  function expandForms(forms, flags, lang) {
    const P = profile(lang);
    const out = [];
    for (const f of forms) {
      if (flags.includes("v") && P.verbOk(f) && !f.includes(" ") && !f.includes("*")) out.push(...P.verb(f));
      if (flags.includes("p")) out.push(...P.plural(f));
      else if (flags.includes("i")) out.push(...P.gender(f));
      else out.push(f);
    }
    return [...new Set(out)];
  }

  // ----------------------------------------------------------- regex building
  function escapeRe(s) { return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }
  function formToPattern(form, P) {
    // spaces and hyphens inside an expression match a space OR a hyphen;
    // "*" is a wildcard for the rest of a word
    const pat = form.split(/[\s-]+/).map((w) =>
      w.split("*").map(escapeRe).join("[\\p{L}\\p{N}]*").replace(/'/g, "'\\s?")
    ).join("[\\s\\-]+");
    // no word boundaries (Chinese): Latin letters and digits must still be whole (sb, 2B, but not USB)
    if (P && P.boundary === "none") return (/^[a-z0-9]/.test(form) ? "(?<![a-z0-9])" : "") + pat + (/[a-z0-9]$/.test(form) ? "(?![a-z0-9])" : "");
    return pat;
  }

  const SEV_RANK = { high: 3, medium: 2, low: 1, check: 0 };

  function normaliseCustom(c, CT) {
    const mode = c.mode || "exact";
    const flags = mode === "verb" ? "v" : mode === "plural" ? "i" : "";      // "i" = plural (+ gender in French)
    let forms = String(c.term || "").split(/[|,;\n]/).map(CT || cleanTerm).filter(Boolean);
    if (mode === "prefix") forms = forms.map((f) => (f.endsWith("*") ? f : f + "*"));    // word + any ending
    return {
      forms,
      cat: c.cat || "custom", sev: c.sev || "high", flags, note: c.note || "",
      custom: true, id: c.id
    };
  }

  /**
   * settings = { custom: [...], disabled: [form,...], includeContext: bool,
   *              checkCensor: bool }
   */
  function buildMatcher(settings, lang, pack) {
    settings = settings || {};
    lang = lang || "fr";
    const P = profile(lang);
    const LEX = pack || P.override || P.lex() || { LEXICON: [] };
    // French and English keep their exact v1 rules; another list for them (imported) uses the generic ones
    const G = P.generic || LEX !== P.lex();
    const F = P.generic ? folder(P.fold) : { lowerText, foldText, cleanTerm };
    const foldText_ = F.foldText, lowerText_ = F.lowerText, cleanTerm_ = F.cleanTerm;
    const disabled = new Set((settings.disabled || []).map((f) => foldText_(cleanTerm_(f))));
    const includeContext = settings.includeContext !== false;
    const includeDV = settings.includeDrugsViolence !== false;
    const kissBefore = new Set(LEX.KISS_BEFORE || []);

    const entries = [];
    (settings.custom || []).filter((c) => c.enabled !== false).forEach((c) => entries.push(normaliseCustom(c, cleanTerm_)));
    (LEX.LEXICON || []).forEach(([forms, cat, sev, flags, note, cues]) => {
      if (cat === "context" && !includeContext) return;
      if ((cat === "drugs" || cat === "violence") && !includeDV) return;
      entries.push({ forms: forms.split("|").map(cleanTerm_), cat, sev, flags: flags || "", note: note || "", custom: false, cues: compileCues(cues) });
    });
    // English swear words in the subtitles of other languages (Fuck off, Bullshit, WTF)
    if (G && lang !== "en" && settings.includeEnglish !== false && REG() && REG().INTL_EN)
      REG().INTL_EN.forEach(([forms, cat, sev, flags, note]) => entries.push({ forms: forms.split("|").map(cleanTerm_), cat, sev, flags, note, custom: false, cues: null }));

    // one alternative per form; two regexes (accent-folded and exact-accent)
    const alts = { fold: [], exact: [] };
    const seen = new Set();
    let formCount = 0;
    for (const e of entries) {
      const base = e.forms.filter((f) => !disabled.has(foldText_(f)));
      for (const form of expandForms(base, e.flags, lang)) {
        const exact = e.flags.includes("n");
        const sk = (exact ? "x:" + form : "f:" + foldText_(form));
        if (seen.has(sk) || disabled.has(foldText_(form))) continue;
        seen.add(sk);
        formCount++;
        const target = exact ? alts.exact : alts.fold;
        const key = exact ? lowerText_(form) : foldText_(form);
        if (!key) continue;
        target.push({ pat: formToPattern(key, P), key, len: form.replace(/\*/g, "").length + (form.includes("*") ? 0.5 : 0), form, entry: e });
      }
    }
    /**
     * One sticky regex per first character ("bucket"), tried only where a word starts.
     * With several thousand forms this is ~50x faster than one huge alternation.
     * Forms starting with "*" (e.g. *fuck*) go in the "*" bucket, tried at every word start.
     */
    // big lists (other languages): buckets of the first TWO letters, so each place tries a few dozen forms only
    const two = (k) => G && k.length > 1 && /^[\p{L}\p{N}]{2}/u.test(k);
    function compile(list, after) {
      if (!list.length) return null;
      list.sort((a, b) => b.len - a.len);
      const groups = new Map();
      for (const a of list) {
        const k = a.key[0] === "*" ? "*" : two(a.key) ? a.key.slice(0, 2) : a.key[0];
        if (!groups.has(k)) groups.set(k, []);
        groups.get(k).push(a);
      }
      const out = new Map();
      for (const [k, l] of groups) out.set(k, { re: new RegExp(P.before + "(?:" + l.map((a) => "(" + a.pat + ")").join("|") + ")" + (after == null ? P.after : after), "uy"), list: l });
      return out;
    }
    const rx = { fold: compile(alts.fold), exact: compile(alts.exact) };

    /**
     * Innocent cues: words that show the innocent meaning of a "check in context" word
     * (baleine + océan, anal + retentive). Short cues (3 letters or fewer) must be right
     * next to the word; longer cues anywhere within 30 characters before or after.
     */
    function compileCues(cues) {
      if (!cues || !cues.length) return null;
      return cues.map((c) => foldText_(cleanTerm_(c))).filter(Boolean).map((c) => {
        const p = formToPattern(c);
        return c.replace(/[\s'-]/g, "").length <= 3
          ? { near: true, before: new RegExp("(?:^|[^\\p{L}\\p{N}])" + p + "[\\s'’-]*$", "u"), after: new RegExp("^[\\s'’-]*" + p + "(?![\\p{L}\\p{N}])", "u") }
          : { near: false, any: new RegExp("(?:^|[^\\p{L}\\p{N}])" + p + "(?![\\p{L}\\p{N}])", "u") };
      });
    }
    function hasCue(prepared, start, end, cues) {
      // window of 30 characters, but never across a sentence end
      const before = prepared.slice(Math.max(0, start - 30), start).split(/[.!?…]\s|\n/).pop();
      const after = prepared.slice(end, end + 30).split(/[.!?…](?:\s|$)|\n/)[0];
      return cues.some((c) => (c.near ? c.before.test(before) || c.after.test(after) : c.any.test(before) || c.any.test(after)));
    }

    function prevWord(low, pos) {
      const m = /([\p{L}']+)[^\p{L}']*$/u.exec(low.slice(Math.max(0, pos - 40), pos));
      return m ? m[1] : "";
    }

    // words that must never be flagged (look-alikes: shiitake, branlant, gerbera…)
    const never = new Set((LEX.NEVER || []).map((w) => foldText_(cleanTerm_(w))));
    // look-alikes of the team lists (Scunthorpe, kukeliku, 我操作): a word found INSIDE one of them is not reported
    const protect = compileProtect(LEX.PROTECT || []);
    // "Do not consider": words the reviewer dragged out of the results (exact word or expression, any capitals/accents)
    const normIg = (t) => foldText_(cleanTerm_(t)).replace(/[\s-]+/g, " ").trim();
    const ignore = new Set((settings.ignore || []).map(normIg).filter(Boolean));
    const ignored = (t) => ignore.size > 0 && ignore.has(normIg(t));
    // a sentence starts at the line start, after . ! ? … : ; or a line break, an opening quote, or a dialogue dash
    const SENT_START = /(?:^|[.!?…:;]["'»”)\]]*\s+|\n|["«“(\[]\s*)\s*[-–—«"“'….(\[¡¿]*\s*$/u;
    const isAllCaps = (t) => { const l = t.replace(/[^\p{L}]/gu, ""); return l.length >= 2 && l === l.toUpperCase() && l !== l.toLowerCase(); };
    const WORDCH = /[\p{L}\p{N}_]/u;

    let spans = [];                  // protected look-alike spans of the text being scanned
    function accept(alt, prepared, text, start, end) {
      const e = alt.entry;
      // inside a look-alike: not reported. A look-alike that was only matched with an extra ending
      // (jäv -> jävla) protects a word found inside it, or a wildcard word (piss* in pissoaren), not the same word.
      if (spans.length && spans.some((s) => s[0] <= start && end <= s[1] && (!s[2] || s[0] < start || end < s[1] || alt.form.includes("*")))) return false;
      if (e.flags.includes("k") && /^baisers?$/.test(prepared.slice(start, end)) && kissBefore.has(prevWord(prepared, start))) return false;
      if (e.cues && hasCue(prepared, start, end, e.cues)) return false;
      if (never.has(foldText_(text.slice(start, end)).replace(/\s+/g, " "))) return false;
      if (ignored(text.slice(start, end))) return false;
      // a Capitalised word in the middle of a sentence is a name or a title (Dick, Ken, Les Enfoirés, Maine Coon);
      // ALL-CAPS (shouting, NTM) and the first word of a sentence are still flagged
      // (a single capital letter + hyphen is not a name: F-bomb, N-word, C-word)
      const t = text.slice(start, end);
      if (P.capName !== false && /^\p{Lu}/u.test(t) && !/^\p{Lu}[-'’]/u.test(t) && !isAllCaps(t) && !SENT_START.test(text.slice(0, start))) return false;
      return true;
    }

    function compileProtect(list) {
      const words = [...new Set(list.map((w) => foldText_(cleanTerm_(w))).filter((w) => w && w.length > 1))];
      if (P.boundary === "none") {
        // Chinese: also the word found + the next or previous character of the look-alike (我操作一下 -> 我操作)
        const keys = [...new Set(alts.fold.map((a) => a.key).filter((k) => !k.includes("*")))];
        const isHan = (c) => /[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}\p{Script=Hangul}]/u.test(c || "");
        const listed = new Set(keys);
        for (const L of words.slice()) for (const k of keys) {
          let i = L.indexOf(k);
          while (i >= 0) {
            const a = L.slice(i - 1, i + k.length), b = L.slice(i, i + k.length + 1);
            if (isHan(L[i - 1]) && !listed.has(a)) words.push(a);       // never protect a listed word (妈的 + 他 = 他妈的)
            if (isHan(L[i + k.length]) && !listed.has(b)) words.push(b);
            i = L.indexOf(k, i + 1);
          }
        }
      }
      const uniq = [...new Set(words)];
      if (!uniq.length) return null;
      // whole words, with any ending (pissoar -> pissoaren, Kontich -> Kontichs)
      return compile(uniq.map((k) => ({ pat: formToPattern(k, P) + (P.boundary === "word" ? "[\\p{L}\\p{N}]*" : ""), key: k, len: k.length, form: k, entry: null })), P.boundary === "word" ? null : "");
    }

    const anywhere = P.boundary === "none", clitics = P.clitics || null;
    function run(c, prepared, text, found, raw) {
      if (!c) return;
      const wild = c.get("*");
      const tryAt = (i) => {
        const ch = prepared[i];
        for (const b of G ? [c.get(prepared.substr(i, 2)), c.get(ch), wild] : [c.get(ch), wild]) {
          if (!b) continue;
          b.re.lastIndex = i;
          const m = b.re.exec(prepared);
          if (!m || !m[0].length) continue;
          let gi = 1; while (gi < m.length && m[gi] === undefined) gi++;
          const alt = b.list[gi - 1], end = i + m[0].length;
          if (raw) { found.push([i, end, m[0].length > alt.len]); continue; }
          if (!accept(alt, prepared, text, i, end)) continue;
          const e = alt.entry;
          found.push({ start: i, end, text: text.slice(i, end), form: alt.form, cat: e.cat, sev: e.sev, note: e.note, custom: e.custom, base: e.forms[0] });
        }
      };
      for (let i = 0; i < prepared.length; i++) {
        const ch = prepared[i];
        if (ch === " " || ch === "\n" || ch === "\t") continue;
        if (!anywhere && i > 0 && WORDCH.test(prepared[i - 1])) continue;          // only where a word starts
        tryAt(i);
        // Hebrew: ו ה ב כ ל מ ש glued in front of the word (ובן זונה, שהזין): one closed group, then the word
        if (clitics) for (const cl of clitics) if (prepared.startsWith(cl, i) && i + cl.length < prepared.length) tryAt(i + cl.length);
      }
    }

    // Elongated spellings: "Fuuuuck", "Merdeeee", "Putaiiiin" -> scan the word with the repeated letters squeezed
    function elongated(text, found) {
      const re = /[\p{L}\p{N}]*(\p{L})\1{2,}[\p{L}\p{N}]*/gu;
      let m;
      while ((m = re.exec(text))) {
        const word = m[0];
        for (const squeezed of [word.replace(/(\p{L})\1{2,}/gu, "$1"), word.replace(/(\p{L})\1{2,}/gu, "$1$1")]) {
          const sub = [];
          run(rx.fold, foldText_(squeezed), squeezed, sub);
          run(rx.exact, lowerText_(squeezed), squeezed, sub);
          const whole = sub.find((h) => h.start === 0 && h.end === squeezed.length);
          if (whole && !ignored(word)) { found.push(Object.assign({}, whole, { start: m.index, end: m.index + word.length, text: word })); break; }
        }
      }
    }

    function scan(text) {
      text = String(text || "").normalize("NFC");
      const found = [];
      const prepared = foldText_(text);
      spans = [];
      if (protect) run(protect, prepared, text, spans, true);
      run(rx.fold, prepared, text, found);
      run(rx.exact, lowerText_(text), text, found);
      spans = [];
      elongated(text, found);
      if (settings.checkCensor !== false) {
        // censored forms: "P..ain", "p**ain", "m*rde", "p…ain", "f***"
        const cre = /(?<![\p{L}\p{N}*])(?:\p{L}+(?:(?:\*+|\.{2,}|\u2026)\p{L}+)+|\p{L}+\*+(?![\p{L}])|\*+\p{L}+)\*?(?![\p{L}\p{N}])/gu;
        let m;
        while ((m = cre.exec(text))) {
          const house = (settings.censorStyle || "").trim();
          const ok = house && m[0].toLowerCase() === house.toLowerCase();
          if (ignored(m[0])) continue;
          found.push({ start: m.index, end: m.index + m[0].length, text: m[0], form: m[0], cat: "censor", sev: ok ? "check" : "low",
            note: ok ? "Already censored in the house style" : "Censored swear word - check it follows the house style",
            custom: false, base: m[0] });
        }
      }
      // real profanity before "check" words, then the longest, then the strongest; no overlaps
      // ("fucking monkey": the line is reported for "fucking", not for a check phrase)
      found.sort((a, b) => (a.sev === "check") - (b.sev === "check") || (b.end - b.start) - (a.end - a.start) || SEV_RANK[b.sev] - SEV_RANK[a.sev] || a.start - b.start);
      const kept = [];
      for (const h of found) if (!kept.some((k) => h.start < k.end && k.start < h.end)) kept.push(h);
      return kept.sort((a, b) => a.start - b.start);
    }

    return { scan, formCount, entries, lang, foldText: foldText_, cleanTerm: cleanTerm_ };
  }

  // ----------------------------------------------------------- VTT parsing
  function parseVTT(raw) {
    const text = String(raw || "").replace(/^﻿/, "").replace(/\r\n?/g, "\n");
    const blocks = text.split(/\n[ \t]*\n+/);
    const cues = [];
    for (const b of blocks) {
      const lines = b.split("\n").filter((l, i, a) => !(i === a.length - 1 && l.trim() === ""));
      const ti = lines.findIndex((l) => l.includes("-->"));
      if (ti < 0) continue;
      const t = lines[ti].trim().split(/\s+/);
      const body = lines.slice(ti + 1).join("\n").replace(/<[^>]+>/g, "").trim();
      cues.push({ n: cues.length + 1, id: ti > 0 ? lines[ti - 1].trim() : "", start: t[0], end: t[2] || "", ts: t[0] + " --> " + (t[2] || ""), text: body });
    }
    return cues;
  }

  root.LPFR = { buildMatcher, parseVTT, foldText, lowerText, cleanTerm, conjugateEr, inflectEn, pluralEn, expandForms, SEV_RANK, LANGS, profile, setPack, getPack, folder };
  if (typeof module !== "undefined" && module.exports) module.exports = root.LPFR;
})(typeof self !== "undefined" ? self : globalThis);

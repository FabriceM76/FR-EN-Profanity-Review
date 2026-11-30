# -*- coding: utf-8 -*-
"""
Profanity review (French, English, Greek) 2.0 - Subtitle Edit 5.4+ plugin.
Copyright (c) 2026 Fabrice B. MOUVEAU. Released under the MIT License (see LICENSE.txt).

Runs the word lists and the matcher of the "Lingopie Profanity Scanner" Chrome extension V8.1
(lingopie/*.js + packs/el.json, unchanged) inside Chrome's JavaScript engine (V8, via mini-racer),
so a line is flagged exactly as the extension flags it. Then a review window lets you mark every
flagged line OK or Fixed (or correct it in place), with progress bars, undo, "mark file checked"
and a history of the checks, as in the extension's Results and Checks tabs.

Subtitle Edit runs:  SeProfanityReview.exe <request.json>  (Windows)
                     SeProfanityReview.sh  <request.json>  (Mac / Linux)
                 ->  python3 plugin.py <request.json>
"""
import copy
import datetime as dt
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import traceback

VERSION = "2.0.0"
AUTHOR = "Fabrice B. MOUVEAU"
COPYRIGHT = f"© 2026 {AUTHOR}"
TITLE = "Profanity review (French, English, Greek)"

HERE = os.path.dirname(os.path.abspath(__file__))
LEX_DIR = os.path.join(HERE, "lingopie")
JS_FILES = ["langs.js", "lexicon.js", "lexicon-fr-plus.js", "lexicon-en.js", "lexicon-en-plus.js",
            "lexicon-en-plus2.js", "matcher.js"]                      # same order as the extension's manifest
PACKS = {"el": os.path.join(LEX_DIR, "packs", "el.json")}
BM_PREFIX = "[PROFANITY]"
SEV_LABEL = {"high": "Strong", "medium": "Medium", "low": "Mild", "check": "Check"}
SEV_ORDER = ["high", "medium", "low", "check"]
SEV_COLOR = {"high": "#ff8a8a", "medium": "#ffc078", "low": "#ffe98a", "check": "#c9d7ff"}
LANG_NAME = {"fr": "French", "en": "English", "el": "Greek"}
SCANNED = ("fr", "en", "el")
STATUS_LABEL = {"todo": "To do", "ok": "✓ OK", "fixed": "✎ Fixed", "incheck": "✓ In check"}
PRESETS = {"kids": ["high", "medium", "low", "check"], "adult": ["high", "medium", "check"]}   # the extension's profiles
DEFAULTS = {"language": "auto", "severities": ["high", "medium", "low", "check"], "includeContext": True,
            "includeDrugsViolence": True, "checkCensor": True, "includeEnglish": True, "only_selected": True,
            "open_report": True, "initials": ""}
TAG_RE = re.compile(r"<[^>]*>|\{\\[^}]*\}")
UNDO_SECONDS = 30
IS_MAC = sys.platform == "darwin"


def now_iso():
    return dt.datetime.now().replace(microsecond=0).isoformat()


def short_date(iso):
    try:
        d = dt.datetime.fromisoformat(iso)
        return d.strftime("%d/%m/%Y %H:%M")
    except Exception:
        return iso or ""


def plain_map(raw):
    """Plain text without tags, plus the raw index of every plain character."""
    out, idx, pos = [], [], 0
    raw = raw or ""
    for m in TAG_RE.finditer(raw):
        for k in range(pos, m.start()):
            out.append(raw[k])
            idx.append(k)
        pos = m.end()
    for k in range(pos, len(raw)):
        out.append(raw[k])
        idx.append(k)
    return "".join(out), idx


def plain(text):
    return TAG_RE.sub("", text or "")


def norm(text):
    return re.sub(r"\s+", " ", plain(text)).strip().lower()


def line_hash(text):
    return hashlib.sha1(norm(text).encode("utf-8")).hexdigest()[:10]


def fmt_ts(ms):
    ms = int(round(float(ms or 0)))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


# ------------------------------------------------------------------ JS engine (V8)
class Matcher:
    """The extension's matcher.js, word lists and Greek pack, running in V8."""

    def __init__(self):
        from py_mini_racer import MiniRacer
        self.ctx = MiniRacer()
        for f in JS_FILES:
            with open(os.path.join(LEX_DIR, f), encoding="utf-8") as fh:
                self.ctx.eval(fh.read())
        for code, p in PACKS.items():
            if os.path.isfile(p):
                with open(p, encoding="utf-8") as fh:
                    self.ctx.eval(f"LPFR.setPack({json.dumps(code)}, Object.assign({{source: 'builtin'}}, {fh.read()}));")
        self.ctx.eval(r"""
            var LPFR_M = {};
            function lpfrMatcher(lang, st, extraDisabled) {
              var key = lang + "|" + JSON.stringify(st) + "|" + (extraDisabled || "");
              if (!LPFR_M[key]) {
                var s = extraDisabled ? Object.assign({}, st, { disabled: (st.disabled || []).concat([extraDisabled]) }) : st;
                LPFR_M[key] = LPFR.buildMatcher(s, lang);
              }
              return LPFR_M[key];
            }
            // Keep only the ticked severities. When an expression of an unticked severity is dropped,
            // look inside it (with that expression switched off) for words of a ticked severity:
            // "dumb fuck" (Mild) still yields "fuck" (Strong) when only Strong is ticked.
            function lpfrPick(lang, st, keep, hits, depth) {
              var out = [];
              hits.forEach(function (h) {
                if (keep.indexOf(h.sev) >= 0) { out.push(h); return; }
                if (depth < 3 && /[\s\-'’]/.test(h.text) && h.form) {
                  var inner = lpfrMatcher(lang, st, h.form).scan(h.text);
                  lpfrPick(lang, st, keep, inner, depth + 1).forEach(function (x) {
                    out.push(Object.assign({}, x, { start: x.start + h.start, end: x.end + h.start }));
                  });
                }
              });
              return out;
            }
            function lpfrScan(lang, settingsJson, linesJson, keepJson) {
              var st = JSON.parse(settingsJson), keep = JSON.parse(keepJson), m = lpfrMatcher(lang, st, "");
              return JSON.stringify({ forms: m.formCount, hits: JSON.parse(linesJson).map(function (t) {
                return lpfrPick(lang, st, keep, m.scan(t), 0).map(function (h) {
                  return { start: h.start, end: h.end, text: h.text, form: h.form, cat: h.cat, sev: h.sev,
                           note: h.note || "", custom: !!h.custom };
                });
              }) });
            }
            function lpfrCategories() {
              var c = (LPFR_LEXICON && LPFR_LEXICON.CATEGORIES) || {}, out = {};
              Object.keys(c).forEach(function (k) { out[k] = c[k].label; });
              out.custom = out.custom || "My words";
              return JSON.stringify(out);
            }
            function lpfrDetect(linesJson) {
              var r = LPFR_LANGS.detectLanguage(JSON.parse(linesJson));
              r.name = r.code ? LPFR_LANGS.langName(r.code) : "";
              return JSON.stringify(r);
            }""")

    def scan(self, lang, settings, lines, keep=None):
        keep = keep or list(SEV_ORDER)
        r = json.loads(self.ctx.call("lpfrScan", lang, json.dumps(settings), json.dumps(lines), json.dumps(keep)))
        return r["forms"], r["hits"]

    def categories(self):
        return json.loads(self.ctx.call("lpfrCategories"))

    def detect(self, lines):
        try:
            return json.loads(self.ctx.call("lpfrDetect", json.dumps(lines)))
        except Exception as e:
            print("detect failed:", e)
            return {"code": None, "confidence": 0}

    def close(self):
        try:
            self.ctx.close()          # without this the process can hang on exit
        except Exception:
            pass


def merge_hits(a, b):
    """Two languages' hits on one line: keep the strongest/longest, no overlaps."""
    rank = {"high": 3, "medium": 2, "low": 1, "check": 0}
    allh = sorted(a + b, key=lambda h: (h["sev"] == "check", -(h["end"] - h["start"]), -rank[h["sev"]], h["start"]))
    kept = []
    for h in allh:
        if not any(h["start"] < k["end"] and k["start"] < h["end"] for k in kept):
            kept.append(h)
    return sorted(kept, key=lambda h: h["start"])


class Scanner:
    """Scans lines with the chosen languages and options (also used live while editing a card)."""

    def __init__(self, matcher, langs, opts, data_dir):
        self.m, self.langs, self.keep = matcher, langs, sorted(set(opts["severities"]))
        self.settings, self.forms = {}, {}
        for lg in langs:
            mine, _ = load_my_words(data_dir, lg)
            self.settings[lg] = dict(mine, includeContext=opts["includeContext"], includeDrugsViolence=opts["includeDrugsViolence"],
                                     checkCensor=opts["checkCensor"], includeEnglish=opts.get("includeEnglish", True))

    def scan(self, texts):
        per = {}
        for lg in self.langs:
            self.forms[lg], hits = self.m.scan(lg, self.settings[lg], texts, self.keep)
            per[lg] = [[dict(x, lang=lg) for x in hs] for hs in hits]
        out = []
        for k in range(len(texts)):
            hs = per[self.langs[0]][k]
            for lg in self.langs[1:]:
                hs = merge_hits(hs, per[lg][k])
            out.append(hs)
        return out


# ----------------------------------------------------------------------- my words
def my_words_path(data_dir, lang):
    return os.path.join(data_dir, f"{lang}_profanity_words.json")


def load_my_words(data_dir, lang):
    p = my_words_path(data_dir, lang)
    if not os.path.isfile(p):
        return {"custom": [], "disabled": [], "ignore": []}, False
    try:
        with open(p, encoding="utf-8-sig") as f:
            d = json.load(f)
        return {"custom": [c for c in d.get("custom", []) if c and c.get("term")],
                "disabled": d.get("disabled", []), "ignore": d.get("ignore", [])}, True
    except Exception as e:
        print("could not read", p, e)
        return {"custom": [], "disabled": [], "ignore": []}, False


def import_my_words(paths, data_dir):
    """Copy exported word files (fr_/en_/el_profanity_words.json) into the plugin's data folder."""
    done = []
    for p in paths:
        try:
            with open(p, encoding="utf-8-sig") as f:
                d = json.load(f)
            lang = d.get("lang") or os.path.basename(p)[:2]
            if lang not in SCANNED:
                continue
            shutil.copyfile(p, my_words_path(data_dir, lang))
            done.append(lang)
        except Exception as e:
            print("import failed", p, e)
    return done


# ------------------------------------------------------------------ review history
class Store:
    """reviews.json in the plugin's data folder: one entry per subtitle file."""

    def __init__(self, data_dir):
        self.path = os.path.join(data_dir, "reviews.json")
        self.data = {"version": 1, "files": {}}
        if os.path.isfile(self.path):
            try:
                with open(self.path, encoding="utf-8") as f:
                    self.data = json.load(f)
                self.data.setdefault("files", {})
            except Exception as e:
                print("reviews.json unreadable, starting a new one:", e)
                try:
                    shutil.copyfile(self.path, self.path + ".broken")
                except Exception:
                    pass

    @staticmethod
    def key(sub_file, sub_name):
        if sub_file:
            return os.path.normcase(os.path.abspath(sub_file))
        return "unsaved:" + sub_name

    def get(self, key):
        return self.data["files"].get(key)

    def put(self, key, entry):
        self.data["files"][key] = entry

    def forget(self, key):
        self.data["files"].pop(key, None)

    @staticmethod
    def _clean(o):
        if isinstance(o, dict):
            return {k: Store._clean(v) for k, v in o.items() if not k.startswith("_") and k != "hits"}
        if isinstance(o, list):
            return [Store._clean(v) for v in o]
        return o

    def save(self):
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self._clean(self.data), f, ensure_ascii=False, indent=1)
        os.replace(tmp, self.path)


def new_entry(sub_file, sub_name):
    return {"path": sub_file, "name": sub_name, "folder": os.path.dirname(sub_file) if sub_file else "",
            "lines": [], "checks": [], "created": now_iso()}


def rec_status(rec):
    return rec["marks"][-1]["st"] if rec.get("marks") else "todo"


def current_round(entry):
    return len(entry["checks"]) + 1


def words_of(hits):
    out = []
    for h in hits:
        w = [h["text"], h["sev"], h.get("cat", ""), h.get("lang", "")]
        if w not in out:
            out.append(w)
    return out


def word_set(words):
    return {(w[0].lower(), w[1]) for w in words}


def reconcile(entry, paragraphs, idx, hits_by_idx, langs, keep, initials):
    """Bring the stored lines of this file up to date with a new scan.
    Returns the records of the lines in scope (flagged now, or reviewed before)."""
    starts = {}
    for i in idx:
        starts.setdefault(int(round(float(paragraphs[i].get("startMs", 0)))), i)
    by_text = {}
    for i in idx:
        by_text.setdefault(norm(paragraphs[i].get("text")), []).append(i)
    used, rnd = set(), current_round(entry)
    scope = set(idx)

    def find_par(rec):
        s = int(rec.get("startMs", -10 ** 9))
        for d in range(0, 41):
            for t in (s - d, s + d):
                if t in starts and starts[t] not in used:
                    return starts[t]
        for i in by_text.get(norm(rec["text"]), []):
            if i not in used:
                return i
        return None

    for rec in entry["lines"]:
        in_scope = rec.get("lang") in langs or set(rec.get("langs", [])) & set(langs)
        sevs_ok = all(w[1] in keep for w in rec["words"])
        i = find_par(rec)
        if i is None:
            # line deleted, or outside the lines checked this time
            if in_scope and sevs_ok and rec_status(rec) == "todo" and not rec.get("gone") and len(idx) == len(paragraphs):
                rec["gone"] = True
                rec.setdefault("marks", []).append({"st": "fixed", "date": now_iso(), "by": initials, "round": rnd,
                                                    "auto": True, "corrected": True, "why": "line removed"})
            rec["_i"] = None
            continue
        used.add(i)
        rec["_i"] = i
        rec["gone"] = False
        p = paragraphs[i]
        hs = hits_by_idx.get(i, [])
        new_words = words_of(hs)
        st = rec_status(rec)
        if hs:
            if st == "todo":
                pass
            elif st in ("ok", "incheck"):
                if not word_set(new_words) <= word_set(rec["words"]) and in_scope:
                    rec["marks"].append({"st": "todo", "date": now_iso(), "by": initials, "round": rnd, "auto": True,
                                         "why": "new words: " + ", ".join(w[0] for w in new_words if (w[0].lower(), w[1]) not in word_set(rec["words"]))})
            elif st == "fixed" and in_scope and sevs_ok:
                rec["marks"].append({"st": "todo", "date": now_iso(), "by": initials, "round": rnd, "auto": True,
                                     "why": "still contains " + ", ".join(w[0] for w in new_words)})
            rec["words"] = new_words if rec_status(rec) == "todo" else rec["words"]
        else:
            changed_text = norm(p.get("text")) != norm(rec["text"])
            if in_scope and sevs_ok and (st == "todo" or (st in ("ok", "incheck") and changed_text)):
                rec["marks"].append({"st": "fixed", "date": now_iso(), "by": initials, "round": rnd, "auto": True,
                                     "corrected": True, "why": "words gone", "was": rec["text"]})
        rec["startMs"] = int(round(float(p.get("startMs", 0))))
        rec["n"] = i + 1
        rec["text"] = p.get("text") or ""
        rec["hits"] = hs
    for i in idx:
        if i in used or not hits_by_idx.get(i):
            continue
        p = paragraphs[i]
        rec = {"id": f"{int(round(float(p.get('startMs', 0))))}-{line_hash(p.get('text'))}", "n": i + 1,
               "startMs": int(round(float(p.get("startMs", 0)))), "text": p.get("text") or "",
               "words": words_of(hits_by_idx[i]), "lang": "+".join(langs), "langs": list(langs),
               "flagged": now_iso(), "marks": [], "_i": i, "hits": hits_by_idx[i]}
        entry["lines"].append(rec)
    entry["lines"].sort(key=lambda r: (r.get("_i") is None, r.get("n", 0)))
    return [r for r in entry["lines"] if r.get("_i") is not None and (r["_i"] in scope) and (r.get("hits") or r.get("marks"))]


def set_mark(entry, rec, st, initials, corrected=False):
    """OK / Fixed: same round + same mark = remove it; other mark = correct it; else add."""
    rnd = current_round(entry)
    marks = rec.setdefault("marks", [])
    last = marks[-1] if marks else None
    if last and last.get("round") == rnd and not last.get("auto") and last["st"] in ("ok", "fixed"):
        if last["st"] == st and not corrected:
            marks.pop()
            return "removed"
        last.update(st=st, date=now_iso(), by=initials, corrected=bool(corrected or last.get("corrected") and st == "fixed"))
        return "changed"
    marks.append({"st": st, "date": now_iso(), "by": initials, "round": rnd, "corrected": bool(corrected)})
    return "added"


def progress(records):
    """(lines done, lines), {sev: (words done, words)}."""
    done = sum(1 for r in records if rec_status(r) != "todo")
    per = {s: [0, 0] for s in SEV_ORDER}
    for r in records:
        d = rec_status(r) != "todo"
        for w in r["words"]:
            per[w[1]][1] += 1
            per[w[1]][0] += d
    return (done, len(records)), per


def file_summary(entry):
    recs = [r for r in entry["lines"] if r.get("marks") or not r.get("gone")]
    counts = {"todo": 0, "ok": 0, "fixed": 0, "incheck": 0}
    for r in recs:
        counts[rec_status(r)] += 1
    total = len(recs)
    pct = int(round(100 * (total - counts["todo"]) / total)) if total else 100
    return counts, total, pct


def fingerprint(paragraphs):
    return [line_hash(p.get("text")) for p in paragraphs]


def do_mark_checked(entry, records, paragraphs, initials):
    rnd = current_round(entry)
    n_in = 0
    for r in records:
        if rec_status(r) == "todo":
            r.setdefault("marks", []).append({"st": "incheck", "date": now_iso(), "by": initials, "round": rnd})
            n_in += 1
    counts, total, pct = file_summary(entry)
    entry["checks"].append({"n": rnd, "date": now_iso(), "by": initials, "lines": len(paragraphs), "fp": fingerprint(paragraphs),
                            "flagged": total, "ok": counts["ok"], "fixed": counts["fixed"], "incheck": counts["incheck"]})
    return n_in


def undo_last_check(entry):
    if not entry["checks"]:
        return None
    c = entry["checks"].pop()
    for r in entry["lines"]:
        r["marks"] = [m for m in r.get("marks", []) if not (m["st"] == "incheck" and m.get("round") == c["n"])]
        for m in r["marks"]:
            if m.get("round", 0) > c["n"]:
                m["round"] = c["n"]
    return c


def changed_since_check(entry, paragraphs):
    if not entry["checks"]:
        return None
    last = entry["checks"][-1]
    old, new = list(last.get("fp") or []), fingerprint(paragraphs)
    if old == new:
        return None
    from collections import Counter
    a, b = Counter(old), Counter(new)
    diff = max(sum((a - b).values()), sum((b - a).values()))
    return last, diff, len(new) - len(old)


# ----------------------------------------------------------------------- bookmarks
def merge_bookmark(old, new):
    parts = [x for x in (old or "").split(" | ") if x and not x.startswith(BM_PREFIX)]
    user_had = old is not None and (old == "" or bool(parts))
    text = " | ".join(parts + ([new] if new else []))
    if text:
        return text
    return "" if user_had else None


def note_for(words):
    """'[PROFANITY] Strong: putain, connard · Medium: bordel' (strongest first)."""
    by = {}
    for w in words:
        by.setdefault(w[1], [])
        if w[0] not in by[w[1]]:
            by[w[1]].append(w[0])
    parts = [f"{SEV_LABEL[s]}: {', '.join(by[s])}" for s in SEV_ORDER if s in by]
    return f"{BM_PREFIX} " + " · ".join(parts)


# --------------------------------------------------------------------------- UI
def quick_guess(texts):
    """Language guess before the word lists are loaded (the extension's detector runs later)."""
    t = " ".join(texts)[:20000]
    greek = len(re.findall(r"[Ͱ-Ͽἀ-῿]", t))
    letters = len(re.findall(r"\w", t)) or 1
    if greek / letters > 0.3:
        return "el"
    fr = en = 0
    frw = set("le la les de des du un une et est je tu il elle pas que qui ce ça vous nous on mais avec pour dans c'est".split())
    enw = set("the you and to it that is of what i in this not we me be have for my your on he was do are".split())
    for w in re.findall(r"[a-zA-Zàâçéèêëîïôûùüÿœ']+", t.lower()):
        fr += w in frw
        en += w in enw
    return "en" if en > fr else "fr"


def center(win, w=None, h=None):
    win.update_idletasks()
    w = w or win.winfo_width()
    h = h or win.winfo_height()
    x = max(0, (win.winfo_screenwidth() - w) // 2)
    y = max(0, (win.winfo_screenheight() - h) // 3)
    win.geometry(f"{w}x{h}+{x}+{y}" if w and h else f"+{x}+{y}")


def lift(win):
    try:
        win.attributes("-topmost", True)
        win.lift()
        win.focus_force()
        win.after(600, lambda: win.attributes("-topmost", False))
    except Exception:
        pass


def ask_options(root, opts, n_selected, n_lines, lang_guess, data_dir, sub_name, store):
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
    win = tk.Toplevel(root)
    win.title(TITLE)
    win.resizable(False, False)
    frm = ttk.Frame(win, padding=12)
    frm.pack(fill="both")
    pad = {"padx": 6, "pady": 3}
    row = 0
    ttk.Label(frm, text=f"Subtitle: {sub_name}  ·  {n_lines} lines", foreground="#555").grid(row=row, column=0, columnspan=2, sticky="w", **pad)
    row += 1
    ttk.Label(frm, text="Language of the subtitles:").grid(row=row, column=0, sticky="w", **pad)
    lang = tk.StringVar(value=opts["language"] if opts["language"] in ("fr", "en", "el", "both") else lang_guess)
    lf = ttk.Frame(frm)
    lf.grid(row=row, column=1, sticky="w")
    for v, t in (("fr", "French"), ("en", "English"), ("el", "Greek"), ("both", "French + English")):
        ttk.Radiobutton(lf, text=t, value=v, variable=lang).pack(side="left", padx=(0, 10))
    row += 1
    ttk.Label(frm, text="Words to flag:").grid(row=row, column=0, sticky="nw", **pad)
    sf = ttk.Frame(frm)
    sf.grid(row=row, column=1, sticky="w")
    current = [v for v in opts.get("severities") or [] if v in SEV_LABEL] or list(SEV_ORDER)
    sev_vars = {v: tk.BooleanVar(value=v in current) for v in SEV_ORDER}
    hints = {"high": "Strong (putain, fuck, γαμώ…)", "medium": "Medium (merde, bitch, μαλάκα…)",
             "low": "Mild (idiot, crétin, damn…)", "check": "Check (innocent meaning possible)"}
    boxes = ttk.Frame(sf)
    boxes.pack(anchor="w")
    for k, v in enumerate(SEV_ORDER):
        ttk.Checkbutton(boxes, text=hints[v], variable=sev_vars[v]).grid(row=k // 2, column=k % 2, sticky="w", padx=(0, 14))
    pf = ttk.Frame(sf)
    pf.pack(anchor="w", pady=(4, 0))

    def preset(name):
        for v in SEV_ORDER:
            sev_vars[v].set(v in PRESETS[name])
    ttk.Label(pf, text="Quick choice:").pack(side="left")
    ttk.Button(pf, text="Kids – everything", command=lambda: preset("kids")).pack(side="left", padx=4)
    ttk.Button(pf, text="Adults – no Mild", command=lambda: preset("adult")).pack(side="left", padx=4)
    row += 1
    ctxv = tk.BooleanVar(value=opts["includeContext"])
    dv = tk.BooleanVar(value=opts["includeDrugsViolence"])
    cen = tk.BooleanVar(value=opts["checkCensor"])
    eng = tk.BooleanVar(value=opts.get("includeEnglish", True))
    for var, text in ((ctxv, "“Check in context” words (baiser, queue, pipe… / cock, tool…)"),
                      (dv, "Drug and violence vocabulary"),
                      (cen, "Censored forms (P**ain, m*rde, f***)"),
                      (eng, "In Greek subtitles, also flag English swear words (Fuck off, Bullshit, WTF…)")):
        ttk.Checkbutton(frm, text=text, variable=var).grid(row=row, column=0, columnspan=2, sticky="w", **pad)
        row += 1
    mw = tk.StringVar()

    def refresh_mw():
        have = [LANG_NAME[l] for l in SCANNED if os.path.isfile(my_words_path(data_dir, l))]
        mw.set("My words (from the extension): " + (", ".join(have) + " imported" if have else "none imported"))
    refresh_mw()
    mwf = ttk.Frame(frm)
    mwf.grid(row=row, column=0, columnspan=2, sticky="w", **pad)
    ttk.Label(mwf, textvariable=mw).pack(side="left")

    def do_import():
        ps = filedialog.askopenfilenames(parent=win, title="Word lists exported by the extension (Words tab › Export my words)",
                                         filetypes=[("Exported word lists", "*_profanity_words.json"), ("JSON", "*.json")])
        if ps:
            import_my_words(ps, data_dir)
            refresh_mw()
    ttk.Button(mwf, text="Import…", command=do_import).pack(side="left", padx=8)
    row += 1
    inf = ttk.Frame(frm)
    inf.grid(row=row, column=0, columnspan=2, sticky="w", **pad)
    ttk.Label(inf, text="Your initials (saved with every OK / Fixed / check):").pack(side="left")
    ini = tk.StringVar(value=opts.get("initials", ""))
    ttk.Entry(inf, textvariable=ini, width=8).pack(side="left", padx=6)
    row += 1
    only_sel = tk.BooleanVar(value=bool(opts["only_selected"]) and n_selected > 1)
    cb = ttk.Checkbutton(frm, text=(f"Only the {n_selected} selected lines" if n_selected > 1
                                    else "All lines (select several lines to check only those)"), variable=only_sel)
    cb.grid(row=row, column=0, columnspan=2, sticky="w", **pad)
    if n_selected <= 1:
        cb.state(["disabled"])
    row += 1
    rep = tk.BooleanVar(value=opts["open_report"])
    ttk.Checkbutton(frm, text="Open the report in the browser when I close the review", variable=rep).grid(row=row, column=0, columnspan=2, sticky="w", **pad)
    row += 1
    result = {}

    def finish(action):
        sev = [v for v in SEV_ORDER if sev_vars[v].get()]
        if action == "check" and not sev:
            messagebox.showwarning(TITLE, "Tick at least one kind of word to flag.", parent=win)
            return
        result["action"] = action
        result["opts"] = dict(opts, language=lang.get(), severities=sev or list(SEV_ORDER), includeContext=bool(ctxv.get()),
                              includeDrugsViolence=bool(dv.get()), checkCensor=bool(cen.get()), includeEnglish=bool(eng.get()),
                              only_selected=bool(only_sel.get()) if n_selected > 1 else opts["only_selected"],
                              open_report=bool(rep.get()), initials=ini.get().strip()[:6])
        win.destroy()

    def history():
        hw = tk.Toplevel(win)
        hw.title("Checks history – " + TITLE)
        ChecksView(hw, store, None, None).pack(fill="both", expand=True)
        center(hw, 1100, 640)
        lift(hw)

    btns = ttk.Frame(frm)
    btns.grid(row=row, column=0, columnspan=2, sticky="ew", pady=(12, 0))
    ttk.Button(btns, text="Remove [PROFANITY] bookmarks", command=lambda: finish("clear")).pack(side="left")
    ttk.Button(btns, text="Checks history…", command=history).pack(side="left", padx=6)
    ttk.Button(btns, text="Cancel", command=win.destroy).pack(side="right", padx=4)
    ttk.Button(btns, text="Check", command=lambda: finish("check")).pack(side="right", padx=4)
    win.bind("<Return>", lambda e: finish("check"))
    win.bind("<Escape>", lambda e: win.destroy())
    ttk.Label(frm, text=f"v{VERSION} · {COPYRIGHT} · MIT License", foreground="#999").grid(row=row + 1, column=0, columnspan=2, sticky="e", pady=(8, 0))
    center(win)
    lift(win)
    _autotest("options", win=win, finish=finish, lang=lang, sev_vars=sev_vars, ini=ini)
    win.wait_window()
    return result if "action" in result else None


def ask_language(root, detected, chosen_langs):
    """The extension's warning: the subtitle looks like another language than the one selected.
    Returns the language list to use, or None to cancel."""
    import tkinter as tk
    from tkinter import ttk
    code, name = detected.get("code"), detected.get("name") or detected.get("code")
    chosen = " + ".join(LANG_NAME[l] for l in chosen_langs)
    win = tk.Toplevel(root)
    win.title("Language check – " + TITLE)
    win.resizable(False, False)
    frm = ttk.Frame(win, padding=14)
    frm.pack(fill="both")
    res = {}

    def done(v):
        res["v"] = v
        win.destroy()
    if code in SCANNED:
        msg = (f"This subtitle looks {name}, but {chosen} is selected.\n\n"
               f"Checking it with the {chosen} list would miss its swear words and flag innocent words.")
        ttk.Label(frm, text=msg, wraplength=440, justify="left").pack(anchor="w")
        b = ttk.Frame(frm)
        b.pack(fill="x", pady=(14, 0))
        ttk.Button(b, text=f"Switch to {name} and check", command=lambda: done([code])).pack(side="left")
        ttk.Button(b, text=f"Check as {chosen} anyway", command=lambda: done(list(chosen_langs))).pack(side="left", padx=6)
        ttk.Button(b, text="Cancel", command=lambda: done(None)).pack(side="right")
    else:
        msg = (f"This subtitle looks {name}.\n\nThis plugin checks French, English and Greek only: "
               f"its {name} swear words would not be found.")
        ttk.Label(frm, text=msg, wraplength=440, justify="left").pack(anchor="w")
        b = ttk.Frame(frm)
        b.pack(fill="x", pady=(14, 0))
        ttk.Button(b, text=f"Check as {chosen} anyway", command=lambda: done(list(chosen_langs))).pack(side="left")
        ttk.Button(b, text="Cancel", command=lambda: done(None)).pack(side="right")
    win.protocol("WM_DELETE_WINDOW", lambda: done(None))
    center(win)
    lift(win)
    _autotest("language", win=win, done=done)
    win.wait_window()
    return res.get("v")


def bar(canvas, x, y, w, h, frac, color, text):
    canvas.create_rectangle(x, y, x + w, y + h, fill="#e9e9e9", outline="")
    canvas.create_rectangle(x, y, x + max(0, min(1, frac)) * w, y + h, fill=color, outline="")
    canvas.create_text(x + 6, y + h / 2, text=text, anchor="w", fill="#111", font=("TkDefaultFont", 9))


class ChecksView:
    """The extension's Checks tab: every file checked, grouped by folder, words fixed / OK / in check."""

    def __init__(self, parent, store, current_key, on_change):
        import tkinter as tk
        from tkinter import ttk
        self.tk, self.ttk = tk, ttk
        self.store, self.current_key, self.on_change = store, current_key, on_change
        self.frame = ttk.Frame(parent, padding=8)
        top = ttk.Frame(self.frame)
        top.pack(fill="x")
        ttk.Label(top, text="Search a folder, a file or a word:").pack(side="left")
        self.q = tk.StringVar()
        e = ttk.Entry(top, textvariable=self.q, width=30)
        e.pack(side="left", padx=6)
        self.q.trace_add("write", lambda *a: self.refresh())
        self.btn_undo = ttk.Button(top, text="↶ Undo last check of this file", command=self.undo_check)
        self.btn_undo.pack(side="right")
        self.btn_report = ttk.Button(top, text="Open its report", command=self.open_report)
        self.btn_report.pack(side="right", padx=6)
        self.btn_forget = ttk.Button(top, text="Forget this file", command=self.forget)
        self.btn_forget.pack(side="right")
        pw = ttk.PanedWindow(self.frame, orient="vertical")
        pw.pack(fill="both", expand=True, pady=(8, 0))
        f1 = ttk.Frame(pw)
        cols = ("checks", "last", "done", "fixed", "ok", "incheck", "todo", "status")
        self.files = ttk.Treeview(f1, columns=cols, height=9)
        heads = {"#0": ("Folder / file", 300), "checks": ("Checked", 70), "last": ("Last check", 200), "done": ("Done", 60),
                 "fixed": ("✎ Fixed", 64), "ok": ("✓ OK", 56), "incheck": ("✓ In check", 76), "todo": ("To do", 56), "status": ("", 150)}
        for c, (t, w) in heads.items():
            self.files.heading(c, text=t)
            self.files.column(c, width=w, stretch=(c == "#0"), anchor="w" if c in ("#0", "last", "status") else "center")
        sb = ttk.Scrollbar(f1, orient="vertical", command=self.files.yview)
        self.files.configure(yscrollcommand=sb.set)
        self.files.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.files.bind("<<TreeviewSelect>>", lambda e: self.show_selected())
        pw.add(f1, weight=1)
        nb = ttk.Notebook(pw)
        f2 = ttk.Frame(nb)
        self.lines = ttk.Treeview(f2, columns=("time", "words", "status", "date", "by", "note"), show="tree headings", height=8)
        for c, t, w in (("#0", "Line", 70), ("time", "Time", 100), ("words", "Words", 230), ("status", "Mark", 90),
                        ("date", "Date", 130), ("by", "By", 50), ("note", "", 250)):
            self.lines.heading(c, text=t)
            self.lines.column(c, width=w, stretch=(c == "note"))
        sb2 = ttk.Scrollbar(f2, orient="vertical", command=self.lines.yview)
        self.lines.configure(yscrollcommand=sb2.set)
        self.lines.pack(side="left", fill="both", expand=True)
        sb2.pack(side="right", fill="y")
        nb.add(f2, text="Lines of the selected file")
        f3 = ttk.Frame(nb)
        self.words = ttk.Treeview(f3, columns=("sev", "fixed", "ok", "incheck", "todo", "where"), show="tree headings", height=8)
        for c, t, w in (("#0", "Word", 150), ("sev", "Strength", 70), ("fixed", "✎ Fixed", 64), ("ok", "✓ OK", 56),
                        ("incheck", "✓ In check", 76), ("todo", "To do", 56), ("where", "Where", 420)):
            self.words.heading(c, text=t)
            self.words.column(c, width=w, stretch=(c == "where"), anchor="w" if c in ("#0", "where", "sev") else "center")
        sb3 = ttk.Scrollbar(f3, orient="vertical", command=self.words.yview)
        self.words.configure(yscrollcommand=sb3.set)
        self.words.pack(side="left", fill="both", expand=True)
        sb3.pack(side="right", fill="y")
        nb.add(f3, text="Words reviewed in the selected folder")
        self.nb = nb
        pw.add(nb, weight=1)
        self.refresh()

    def pack(self, **kw):
        self.frame.pack(**kw)
        return self

    def selected_key(self):
        sel = self.files.selection()
        if sel and sel[0].startswith("f:"):
            return sel[0][2:]
        return None

    def selected_folder(self):
        sel = self.files.selection()
        if not sel:
            return None
        if sel[0].startswith("d:"):
            return sel[0][2:]
        e = self.store.get(sel[0][2:])
        return e and (e.get("folder") or "(unsaved)")

    def refresh(self):
        q = self.q.get().strip().lower()
        keep_sel = self.files.selection()
        self.files.delete(*self.files.get_children())
        folders = {}
        for k, e in self.store.data["files"].items():
            folders.setdefault(e.get("folder") or "(unsaved)", []).append((k, e))
        for d in sorted(folders, key=str.lower):
            items = []
            for k, e in sorted(folders[d], key=lambda kv: kv[1].get("name", "").lower()):
                hay = (d + " " + e.get("name", "") + " " + " ".join(w[0] for r in e["lines"] for w in r["words"])).lower()
                if q and q not in hay:
                    continue
                items.append((k, e))
            if not items:
                continue
            tot = [0, 0, 0, 0, 0]
            for k, e in items:
                c, t, p = file_summary(e)
                tot = [tot[0] + c["fixed"], tot[1] + c["ok"], tot[2] + c["incheck"], tot[3] + c["todo"], tot[4] + t]
            dpct = int(round(100 * (tot[4] - tot[3]) / tot[4])) if tot[4] else 100
            did = "d:" + d
            self.files.insert("", "end", iid=did, text=f"📁 {os.path.basename(d) or d}", open=True,
                              values=("", "", f"{dpct}%" + (" ✓" if dpct == 100 else ""), tot[0], tot[1], tot[2], tot[3], d))
            for k, e in items:
                c, t, p = file_summary(e)
                ch = e["checks"]
                last = f"#{ch[-1]['n']} {short_date(ch[-1]['date'])}" + (f" by {ch[-1]['by']}" if ch[-1].get("by") else "") if ch else "not checked"
                status = "◀ open now" if k == self.current_key else ""
                self.files.insert(did, "end", iid="f:" + k, text=e.get("name", k),
                                  values=(f"×{len(ch)}" if ch else "–", last, f"{p}%" + (" ✓" if p == 100 else ""),
                                          c["fixed"], c["ok"], c["incheck"], c["todo"], status))
        for s in keep_sel:
            if self.files.exists(s):
                self.files.selection_set(s)
                break
        else:
            if self.current_key and self.files.exists("f:" + self.current_key):
                self.files.selection_set("f:" + self.current_key)
                self.files.see("f:" + self.current_key)
        self.show_selected()

    def show_selected(self):
        self.lines.delete(*self.lines.get_children())
        self.words.delete(*self.words.get_children())
        key = self.selected_key()
        for b in (self.btn_undo, self.btn_forget, self.btn_report):
            b.state(["!disabled"] if key else ["disabled"])
        if key:
            e = self.store.get(key)
            if not e["checks"]:
                self.btn_undo.state(["disabled"])
            for r in sorted(e["lines"], key=lambda r: r.get("n", 0)):
                st = rec_status(r)
                m = r["marks"][-1] if r.get("marks") else {}
                note = m.get("why", "")
                if m.get("corrected") and not note:
                    note = "corrected"
                if r.get("gone"):
                    note = "line removed"
                self.lines.insert("", "end", text=f"L{r.get('n', '?')}",
                                  values=(fmt_ts(r.get("startMs", 0)), ", ".join(w[0] for w in r["words"]), STATUS_LABEL[st],
                                          short_date(m.get("date", "")), m.get("by", ""), note))
        folder = self.selected_folder()
        if folder is None:
            return
        q = self.q.get().strip().lower()
        agg = {}
        for k, e in self.store.data["files"].items():
            if (e.get("folder") or "(unsaved)") != folder:
                continue
            short = os.path.splitext(e.get("name", ""))[0]
            for r in e["lines"]:
                st = rec_status(r)
                for w in r["words"]:
                    a = agg.setdefault((w[0].lower(), w[1]), {"fixed": 0, "ok": 0, "incheck": 0, "todo": 0, "where": {}})
                    a[st] += 1
                    a["where"].setdefault(short, []).append(f"L{r.get('n', '?')}")
        for (w, sev), a in sorted(agg.items(), key=lambda kv: (SEV_ORDER.index(kv[0][1]), kv[0][0])):
            if q and q not in w and not any(q in s.lower() for s in a["where"]):
                continue
            where = "; ".join(f"{s} {', '.join(ls)}" for s, ls in a["where"].items())
            self.words.insert("", "end", text=w, values=(SEV_LABEL[sev], a["fixed"], a["ok"], a["incheck"], a["todo"], where))

    def undo_check(self):
        from tkinter import messagebox
        key = self.selected_key()
        e = key and self.store.get(key)
        if not e or not e["checks"]:
            return
        c = e["checks"][-1]
        if not messagebox.askyesno("Undo check", f"Undo check #{c['n']} of {e.get('name')} ({short_date(c['date'])} {c.get('by', '')})?\n"
                                   "Its “In check” lines go back to To do.", parent=self.frame):
            return
        undo_last_check(e)
        self.store.save()
        if self.on_change and key == self.current_key:
            self.on_change("undo-check", c)
        self.refresh()

    def forget(self):
        from tkinter import messagebox
        key = self.selected_key()
        e = key and self.store.get(key)
        if not e:
            return
        if key == self.current_key:
            messagebox.showinfo("Forget", "This file is open in the review: close the review first.", parent=self.frame)
            return
        if messagebox.askyesno("Forget file", f"Remove {e.get('name')} and all its marks and checks from the history?", parent=self.frame):
            self.store.forget(key)
            self.store.save()
            self.refresh()

    def open_report(self):
        key = self.selected_key()
        e = key and self.store.get(key)
        if e and e.get("path"):
            p = os.path.splitext(e["path"])[0] + ".profanity.html"
            if os.path.isfile(p):
                open_file(p)
                return
        from tkinter import messagebox
        messagebox.showinfo("Report", "No report found next to this subtitle.", parent=self.frame)


def open_file(path):
    try:
        if sys.platform.startswith("win"):
            os.startfile(path)
        elif IS_MAC:
            subprocess.Popen(["open", path])
        else:
            import webbrowser
            webbrowser.open("file://" + os.path.abspath(path))
    except Exception as e:
        print("could not open", path, e)


def _autotest(stage, **kw):
    """Test hook: PROFREV_AUTOTEST=<file.py> runs that file at each window (not used by Subtitle Edit)."""
    p = os.environ.get("PROFREV_AUTOTEST")
    if p and os.path.isfile(p):
        g = dict(kw, stage=stage)
        with open(p, encoding="utf-8") as f:
            exec(f.read(), g)


class LabelButton:
    """A clickable label: keeps its colours on every platform (macOS ignores button colours)."""

    def __init__(self, parent, text, command, on_bg="#2e7d32", on_fg="#fff", tip=""):
        import tkinter as tk
        self.w = tk.Label(parent, text=text, padx=9, pady=2, cursor="hand2", relief="ridge", bd=1)
        self.on_bg, self.on_fg, self.command = on_bg, on_fg, command
        self.w.bind("<Button-1>", lambda e: self.command())
        self.set(False)

    def set(self, on):
        self.w.configure(bg=self.on_bg if on else "#f4f4f4", fg=self.on_fg if on else "#222",
                         font=("TkDefaultFont", 10, "bold" if on else "normal"))

    def pack(self, **kw):
        self.w.pack(**kw)
        return self


class ReviewWindow:
    PAGE = 30

    def __init__(self, root, entry, records, scanner, store, key, opts, sub_name, langs, changed, report_path):
        import tkinter as tk
        from tkinter import ttk
        self.tk, self.ttk = tk, ttk
        self.entry, self.records, self.scanner, self.store, self.key = entry, records, scanner, store, key
        self.opts, self.langs, self.changed, self.report_path = opts, langs, changed, report_path
        self.initials = opts.get("initials", "")
        self.page, self.undo, self.undo_after = 0, None, None
        self.result = {"apply": True}
        self.base = copy.deepcopy([r.get("marks", []) for r in entry["lines"]]), copy.deepcopy(entry["checks"])
        w = self.win = tk.Toplevel(root)
        w.title(f"Profanity review – {sub_name}")
        w.minsize(900, 560)
        w.protocol("WM_DELETE_WINDOW", self.apply_close)
        self.nb = ttk.Notebook(w)
        self.nb.pack(fill="both", expand=True, padx=6, pady=(6, 0))
        res = ttk.Frame(self.nb, padding=8)
        self.nb.add(res, text="  Results  ")
        chk = ttk.Frame(self.nb)
        self.nb.add(chk, text="  Checks  ")
        self.checks = ChecksView(chk, store, key, self.on_history_change).pack(fill="both", expand=True)
        self.nb.bind("<<NotebookTabChanged>>", lambda e: self.checks.refresh() if self.nb.index("current") == 1 else None)

        # header
        hd = ttk.Frame(res)
        hd.pack(fill="x")
        ttk.Label(hd, text=sub_name, font=("TkDefaultFont", 12, "bold")).pack(side="left")
        ttk.Label(hd, text="  ·  " + " + ".join(LANG_NAME[l] for l in langs) + " list"
                  + ("s" if len(langs) > 1 else "") + "  ·  flagging " + ", ".join(SEV_LABEL[s] for s in SEV_ORDER if s in opts["severities"]),
                  foreground="#666").pack(side="left")
        self.check_info = ttk.Frame(res)
        self.check_info.pack(fill="x", pady=(4, 0))
        if changed:
            last, diff, dn = changed
            tk.Label(res, text=f"⚠ New file: {diff} line(s) differ from check #{last['n']} ({short_date(last['date'])} {last.get('by', '')})"
                     + (f", {dn:+d} lines" if dn else "") + ". Review the changes before marking it checked again.",
                     bg="#ffe2b8", fg="#5a3500", anchor="w", padx=8, pady=4).pack(fill="x", pady=(4, 0))
        self.prog = tk.Canvas(res, height=58, highlightthickness=0, bg=w.cget("bg") if not IS_MAC else "#ececec")
        self.prog.pack(fill="x", pady=(6, 2))
        self.prog.bind("<Configure>", lambda e: self.draw_progress())

        # filters
        ft = ttk.Frame(res)
        ft.pack(fill="x", pady=(4, 4))
        ttk.Label(ft, text="Show:").pack(side="left")
        self.show = tk.StringVar(value="all")
        for v, t in (("all", "All"), ("todo", "To do"), ("done", "Done")):
            ttk.Radiobutton(ft, text=t, value=v, variable=self.show, command=self.filter_changed).pack(side="left", padx=(4, 6))
        ttk.Separator(ft, orient="vertical").pack(side="left", fill="y", padx=6)
        self.fsev = {s: tk.BooleanVar(value=True) for s in SEV_ORDER}
        for s in SEV_ORDER:
            if s in opts["severities"]:
                cb = tk.Checkbutton(ft, text=SEV_LABEL[s], variable=self.fsev[s], command=self.filter_changed,
                                    bg=SEV_COLOR[s], activebackground=SEV_COLOR[s], selectcolor="#fff", padx=4)
                cb.pack(side="left", padx=2)
        ttk.Separator(ft, orient="vertical").pack(side="left", fill="y", padx=6)
        ttk.Label(ft, text="Search:").pack(side="left")
        self.q = tk.StringVar()
        ttk.Entry(ft, textvariable=self.q, width=18).pack(side="left", padx=4)
        self.q.trace_add("write", lambda *a: self.filter_changed())
        self.pager = ttk.Frame(ft)
        self.pager.pack(side="right")

        # cards
        body = ttk.Frame(res)
        body.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(body, highlightthickness=0, bg="#fafafa")
        vs = ttk.Scrollbar(body, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=vs.set)
        vs.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.inner = tk.Frame(self.canvas, bg="#fafafa")
        self.inner_id = self.canvas.create_window(0, 0, window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self.inner_id, width=e.width))
        self.canvas.bind("<Enter>", lambda e: self._wheel(True))
        self.canvas.bind("<Leave>", lambda e: self._wheel(False))

        # undo bar + buttons
        self.undo_bar = tk.Frame(w, bg="#222")
        self.undo_lbl = tk.Label(self.undo_bar, text="", bg="#222", fg="#fff", padx=10, pady=5)
        self.undo_lbl.pack(side="left")
        ub = tk.Label(self.undo_bar, text="↶ Undo", bg="#444", fg="#fff", padx=10, pady=3, cursor="hand2")
        ub.pack(side="left", padx=4, pady=3)
        ub.bind("<Button-1>", lambda e: self.do_undo())
        bt = self.bt = ttk.Frame(w, padding=(8, 6))
        bt.pack(fill="x", side="bottom", before=self.nb)
        ttk.Button(bt, text="✓ Mark file checked", command=self.mark_checked).pack(side="left")
        self.mc_note = ttk.Label(bt, text="", foreground="#666")
        self.mc_note.pack(side="left", padx=8)
        ttk.Button(bt, text="Cancel", command=self.cancel).pack(side="right", padx=4)
        ttk.Button(bt, text="Apply and close", command=self.apply_close).pack(side="right", padx=4)
        ttk.Label(bt, text=f"{COPYRIGHT} · MIT", foreground="#aaa").pack(side="right", padx=10)
        self.cards = {}
        self.render_header()
        self.render()
        center(w, 1120, 760)
        lift(w)
        _autotest("review", app=self, win=w)

    # ---------------------------------------------------------------- helpers
    def _wheel(self, on):
        if on:
            self.win.bind_all("<MouseWheel>", self._on_wheel)
            self.win.bind_all("<Button-4>", lambda e: self.canvas.yview_scroll(-3, "units"))
            self.win.bind_all("<Button-5>", lambda e: self.canvas.yview_scroll(3, "units"))
        else:
            for s in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                self.win.unbind_all(s)

    def _on_wheel(self, e):
        d = e.delta if IS_MAC else e.delta / 120
        self.canvas.yview_scroll(int(-d * (1 if IS_MAC else 3)), "units")

    def need_initials(self):
        if not self.initials:
            from tkinter import simpledialog
            v = simpledialog.askstring("Your initials", "Your initials, saved with every mark and check:", parent=self.win)
            self.initials = (v or "").strip()[:6]
            self.opts["initials"] = self.initials
        return self.initials

    def snapshot(self):
        return [copy.deepcopy(r.get("marks", [])) for r in self.entry["lines"]], copy.deepcopy(self.entry["checks"])

    def restore(self, snap):
        marks, checks = snap
        for r, m in zip(self.entry["lines"], marks):
            r["marks"] = m
        self.entry["checks"][:] = checks

    def push_undo(self, text, snap):
        self.undo = snap
        self.undo_lbl.configure(text=text)
        self.undo_bar.pack(fill="x", side="bottom", before=self.nb)
        if self.undo_after:
            self.win.after_cancel(self.undo_after)
        self.undo_after = self.win.after(UNDO_SECONDS * 1000, self.hide_undo)

    def hide_undo(self):
        self.undo = None
        self.undo_bar.pack_forget()

    def do_undo(self):
        if self.undo:
            self.restore(self.undo)
            self.hide_undo()
            self.refresh_all()

    def visible(self):
        q = self.q.get().strip().lower()
        out = []
        for r in self.records:
            st = rec_status(r)
            if self.show.get() == "todo" and st != "todo":
                continue
            if self.show.get() == "done" and st == "todo":
                continue
            if not any(self.fsev[w[1]].get() for w in r["words"]):
                continue
            if q and q not in plain(r.get("_edit", r["text"])).lower() and not any(q in w[0].lower() for w in r["words"]):
                continue
            out.append(r)
        return out

    # ---------------------------------------------------------------- drawing
    def render_header(self):
        for c in self.check_info.winfo_children():
            c.destroy()
        ch = self.entry["checks"]
        ttk = self.ttk
        if ch:
            c = ch[-1]
            ttk.Label(self.check_info, text=f"Checked ×{len(ch)} · last: check #{c['n']} on {short_date(c['date'])}"
                      + (f" by {c['by']}" if c.get("by") else "") + "   ").pack(side="left")
            ttk.Button(self.check_info, text=f"↶ Undo check #{c['n']}", command=self.undo_check).pack(side="left")
        else:
            ttk.Label(self.check_info, text="Not marked checked yet.", foreground="#666").pack(side="left")
        self.mc_note.configure(text=f"(will be check #{current_round(self.entry)}: lines still To do become “In check”)")

    def draw_progress(self):
        c = self.prog
        c.delete("all")
        W = max(c.winfo_width(), 600)
        (done, tot), per = progress(self.records)
        pct = int(round(100 * done / tot)) if tot else 100
        bar(c, 0, 4, W - 2, 20, done / tot if tot else 1, "#4caf50",
            f"Flagged lines done: {done} / {tot}  ({pct}%)" + ("  ✓" if tot and done == tot else ""))
        sevs = [s for s in SEV_ORDER if per[s][1]]
        if sevs:
            bw = (W - 2 - 8 * (len(sevs) - 1)) / len(sevs)
            for k, s in enumerate(sevs):
                d, t = per[s]
                bar(c, k * (bw + 8), 32, bw, 18, d / t, SEV_COLOR[s], f"{SEV_LABEL[s]}: {d}/{t} words in lines done")

    def pager_draw(self, n):
        for c in self.pager.winfo_children():
            c.destroy()
        pages = max(1, (n + self.PAGE - 1) // self.PAGE)
        self.page = min(self.page, pages - 1)
        ttk = self.ttk
        a, b = self.page * self.PAGE + 1, min(n, (self.page + 1) * self.PAGE)
        ttk.Label(self.pager, text=f"{a}–{b} of {n}" if n else "nothing to show").pack(side="left", padx=6)
        if pages > 1:
            p = ttk.Button(self.pager, text="◀", width=3, command=lambda: self.goto(self.page - 1))
            p.pack(side="left")
            nx = ttk.Button(self.pager, text="▶", width=3, command=lambda: self.goto(self.page + 1))
            nx.pack(side="left")
            if self.page == 0:
                p.state(["disabled"])
            if self.page >= pages - 1:
                nx.state(["disabled"])

    def goto(self, p):
        self.page = p
        self.render()

    def filter_changed(self):
        self.page = 0
        self.render()

    def render(self):
        for c in self.inner.winfo_children():
            c.destroy()
        self.cards = {}
        vis = self.visible()
        self.pager_draw(len(vis))
        if not self.records:
            self.tk.Label(self.inner, text="✔ Nothing found with these settings.", bg="#fafafa", font=("TkDefaultFont", 13), pady=30).pack()
        for r in vis[self.page * self.PAGE:(self.page + 1) * self.PAGE]:
            self.card(r)
        self.canvas.yview_moveto(0)
        self.draw_progress()

    def refresh_all(self):
        self.render_header()
        self.render()
        try:
            self.checks.refresh()
        except Exception:
            pass

    def card(self, r):
        tk = self.tk
        st = rec_status(r)
        f = tk.Frame(self.inner, bg="#fff", highlightthickness=1, highlightbackground="#ddd", padx=8, pady=6)
        f.pack(fill="x", padx=4, pady=4)
        top = tk.Frame(f, bg="#fff")
        top.pack(fill="x")
        cue = tk.Label(top, text=f"#{r['n']}", bg="#ffd700", fg="#111", font=("TkDefaultFont", 10, "bold"), padx=6, cursor="hand2")
        cue.pack(side="left")
        cue.bind("<Button-1>", lambda e, n=r["n"], w=cue: self.copy_num(n, w))
        tk.Label(top, text=" " + fmt_ts(r.get("startMs", 0)) + "  ", bg="#fff", fg="#555", font=("Consolas" if not IS_MAC else "Menlo", 9)).pack(side="left")
        tags = tk.Frame(top, bg="#fff")
        tags.pack(side="left")
        status = tk.Label(top, text="", bg="#fff", font=("TkDefaultFont", 9))
        status.pack(side="right")
        txt = tk.Text(f, height=1, wrap="word", font=("TkDefaultFont", 11), relief="flat", bg="#fbfbfb",
                      undo=True, highlightthickness=1, highlightbackground="#eee")
        raw = r.get("_edit", (r["text"] or "").replace("\r\n", "\n"))
        txt.insert("1.0", raw)
        txt.configure(height=min(4, max(1, raw.count("\n") + 1)))
        txt.pack(fill="x", pady=(4, 2))
        for s in SEV_ORDER:
            txt.tag_configure(s, background=SEV_COLOR[s])
        bl = tk.Frame(f, bg="#fff")
        bl.pack(fill="x")
        c = {"rec": r, "frame": f, "txt": txt, "tags": tags, "status": status, "after": None}
        c["ok"] = LabelButton(bl, "✓ OK", lambda: self.mark(r, "ok"), on_bg="#2e7d32").pack(side="left")
        c["fixed"] = LabelButton(bl, "✎ Fixed", lambda: self.mark(r, "fixed"), on_bg="#1565c0").pack(side="left", padx=6)
        c["undo"] = LabelButton(bl, "↶", lambda: self.undo_line(r), on_bg="#777").pack(side="left")
        c["info"] = tk.Label(bl, text="", bg="#fff", fg="#666", font=("TkDefaultFont", 9))
        c["info"].pack(side="left", padx=10)
        self.cards[id(r)] = c
        self.highlight(c, r.get("_hits", r.get("hits") or []), raw)
        self.update_card(c)
        txt.bind("<<Modified>>", lambda e, c=c: self.on_edit(c))
        txt.edit_modified(False)

    def highlight(self, c, hits, raw):
        txt = c["txt"]
        for s in SEV_ORDER:
            txt.tag_remove(s, "1.0", "end")
        _, idx = plain_map(raw)
        for h in hits:
            if h["start"] >= len(idx):
                continue
            a = idx[h["start"]]
            b = idx[min(h["end"], len(idx)) - 1] + 1
            txt.tag_add(h["sev"], f"1.0+{a}c", f"1.0+{b}c")
        for w in c["tags"].winfo_children():
            w.destroy()
        seen = []
        for h in hits:
            k = (h["text"].lower(), h["sev"])
            if k in seen:
                continue
            seen.append(k)
            self.tk.Label(c["tags"], text=f"{SEV_LABEL[h['sev']]}: {h['text']}", bg=SEV_COLOR[h["sev"]], fg="#111",
                          font=("TkDefaultFont", 9, "bold"), padx=5).pack(side="left", padx=2)
        if not hits:
            self.tk.Label(c["tags"], text="no words left", bg="#e5f4e4", fg="#1b5e20", font=("TkDefaultFont", 9, "bold"), padx=5).pack(side="left", padx=2)

    def update_card(self, c):
        r = c["rec"]
        st = rec_status(r)
        m = r["marks"][-1] if r.get("marks") else None
        c["ok"].set(st == "ok")
        c["fixed"].set(st == "fixed")
        col = {"todo": "#b00020", "ok": "#2e7d32", "fixed": "#1565c0", "incheck": "#6a1b9a"}[st]
        txt = STATUS_LABEL[st]
        if m and st != "todo":
            txt += f" · {short_date(m['date'])}" + (f" by {m['by']}" if m.get("by") else "") + (" · corrected" if m.get("corrected") else "")
        c["status"].configure(text=txt, fg=col)
        c["frame"].configure(highlightbackground={"todo": "#e0b0b0", "ok": "#b9dcb9", "fixed": "#b6cdea", "incheck": "#d5c1e6"}[st])
        info = []
        if m and m.get("why") and m.get("auto"):
            info.append(("Auto: " if st != "todo" else "Back to To do: ") + m["why"])
        if "_edit" in r and r["_edit"] != (r["text"] or "").replace("\r\n", "\n"):
            info.append("edited here: saved to Subtitle Edit when you apply")
        if st == "fixed" and r.get("_hits", r.get("hits")) and not m.get("auto"):
            info.append("still contains flagged words: use ✓ OK if they are innocent")
        c["info"].configure(text="  ·  ".join(info))

    # ---------------------------------------------------------------- actions
    def copy_num(self, n, w):
        try:
            self.win.clipboard_clear()
            self.win.clipboard_append(str(n))
            w.configure(text="copied ✓")
            self.win.after(900, lambda: w.configure(text=f"#{n}"))
        except Exception:
            pass

    def mark(self, r, st):
        self.need_initials()
        snap = self.snapshot()
        edited = "_edit" in r and r["_edit"] != (r["text"] or "").replace("\r\n", "\n")
        what = set_mark(self.entry, r, st, self.initials, corrected=(st == "fixed" and edited))
        verb = {"added": f"marked {STATUS_LABEL[st]}", "changed": f"changed to {STATUS_LABEL[st]}", "removed": "mark removed"}[what]
        self.push_undo(f"Line #{r['n']} {verb}", snap)
        self.after_change(r)

    def undo_line(self, r):
        if not r.get("marks"):
            return
        snap = self.snapshot()
        m = r["marks"].pop()
        self.push_undo(f"Line #{r['n']}: last mark ({STATUS_LABEL[m['st']]}) removed", snap)
        self.after_change(r)

    def after_change(self, r):
        c = self.cards.get(id(r))
        if c:
            self.update_card(c)
        self.draw_progress()
        if self.show.get() != "all":
            self.win.after(700, self.render)

    def on_edit(self, c):
        if not c["txt"].edit_modified():
            return
        c["txt"].edit_modified(False)
        if c["after"]:
            self.win.after_cancel(c["after"])
        c["after"] = self.win.after(350, lambda: self.rescan(c))

    def rescan(self, c):
        r = c["rec"]
        raw = c["txt"].get("1.0", "end-1c")
        r["_edit"] = raw
        hits = self.scanner.scan([plain_map(raw)[0]])[0]
        r["_hits"] = hits
        self.highlight(c, hits, raw)
        h = raw.count("\n") + 1
        c["txt"].configure(height=min(4, max(1, h)))
        if not hits and rec_status(r) == "todo":
            self.mark(r, "fixed")
        else:
            self.update_card(c)

    def mark_checked(self):
        self.need_initials()
        snap = self.snapshot()
        n_in = do_mark_checked(self.entry, self.records, self.entry["_paragraphs"], self.initials)
        self.push_undo(f"File marked checked (check #{self.entry['checks'][-1]['n']}) · {n_in} line(s) In check", snap)
        self.refresh_all()

    def undo_check(self):
        from tkinter import messagebox
        c = self.entry["checks"][-1]
        if not messagebox.askyesno("Undo check", f"Undo check #{c['n']} ({short_date(c['date'])} {c.get('by', '')})?\n"
                                   "Its “In check” lines go back to To do.", parent=self.win):
            return
        snap = self.snapshot()
        undo_last_check(self.entry)
        self.push_undo(f"Check #{c['n']} undone", snap)
        self.refresh_all()

    def on_history_change(self, what, c):
        self.refresh_all()

    def apply_close(self):
        for c in self.cards.values():
            if c["after"]:
                self.win.after_cancel(c["after"])
                self.rescan(c)
        self.result = {"apply": True}
        self._wheel(False)
        self.win.destroy()

    def cancel(self):
        from tkinter import messagebox
        if not messagebox.askyesno("Cancel", "Close without saving the marks and corrections made in this window?\n"
                                   "(No bookmark is changed in Subtitle Edit.)", parent=self.win):
            return
        self.restore(self.base)
        self.result = {"apply": False}
        self._wheel(False)
        self.win.destroy()


# ------------------------------------------------------------------------ report
CSS = """
body{background:#fafafa;color:#222;font:14px/1.5 Segoe UI,Roboto,Arial,sans-serif;margin:24px auto;max-width:1100px;padding:0 16px}
h1{font-size:20px;margin:0 0 4px} h2{font-size:16px;margin:26px 0 8px}
.meta{color:#666;font-size:12.5px}
.warn{background:#ffe2b8;color:#5a3500;border-radius:8px;padding:8px 12px;margin:10px 0}
.stats{display:flex;gap:10px;flex-wrap:wrap;margin:14px 0}
.stat{background:#fff;border:1px solid #e2e2e2;border-radius:8px;padding:8px 14px;cursor:pointer;user-select:none}
.stat b{display:block;font-size:20px}.stat.on{outline:2px solid #222}
.bar{position:relative;background:#e9e9e9;border-radius:6px;height:22px;margin:6px 0;overflow:hidden}
.bar i{position:absolute;left:0;top:0;bottom:0;border-radius:6px}
.bar span{position:relative;padding-left:8px;font-size:12.5px;line-height:22px}
.bars{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:8px}
.words{display:flex;flex-wrap:wrap;gap:6px}
.w{border-radius:12px;padding:2px 10px;font-size:13px;cursor:pointer;border:1px solid transparent}
.w.on{outline:2px solid #222}
table{border-collapse:collapse;width:100%;background:#fff;border:1px solid #e2e2e2;border-radius:8px}
td,th{padding:7px 10px;border-bottom:1px solid #eee;text-align:left;vertical-align:top}
th{background:#f2f2f2;font-size:12.5px}
.cue{display:inline-block;background:#ffd700;color:#111;font-weight:800;padding:1px 8px;border-radius:6px;cursor:pointer;white-space:nowrap}
.tc{font-family:Consolas,Menlo,monospace;color:#555;white-space:nowrap}
mark{border-radius:3px;padding:0 2px;color:#111}
.high{background:#ff8a8a}.medium{background:#ffc078}.low{background:#ffe98a}.check{background:#c9d7ff}
.tag{display:inline-block;font-size:11px;font-weight:700;padding:0 7px;border-radius:9px;margin:1px 4px 1px 0;color:#111}
.st{font-weight:700;white-space:nowrap}.st.todo{color:#b00020}.st.ok{color:#2e7d32}.st.fixed{color:#1565c0}.st.incheck{color:#6a1b9a}
tr.done td{opacity:.62}
.note{color:#666;font-size:12.5px}
.foot{margin:36px 0 8px;padding-top:10px;border-top:1px solid #ddd;color:#888;font-size:12px;text-align:center}
"""


def write_report(path, sub_name, entry, records, opts, langs, forms, cats, total_lines, changed):
    (done, tot), per = progress(records)
    counts = {k: 0 for k in STATUS_LABEL}
    for r in records:
        counts[rec_status(r)] += 1
    pct = int(round(100 * done / tot)) if tot else 100
    h = ["<!DOCTYPE html><html><head><meta charset='utf-8'>",
         f"<title>Profanity – {html.escape(sub_name)}</title><style>{CSS}</style></head><body>",
         f"<h1>Profanity review – {html.escape(sub_name)}</h1>",
         f"<div class='meta'>Lists: {' + '.join(f'{LANG_NAME[l]} ({forms.get(l, 0)} forms)' for l in langs)} · flagged: "
         f"{', '.join(SEV_LABEL[v] for v in SEV_ORDER if v in opts['severities'])} · check-in-context words "
         f"{'on' if opts['includeContext'] else 'off'} · drugs/violence {'on' if opts['includeDrugsViolence'] else 'off'}"
         f" · {total_lines} lines checked · {short_date(now_iso())}</div>"]
    if changed:
        last, diff, dn = changed
        h.append(f"<div class='warn'>⚠ New file: {diff} line(s) differ from check #{last['n']} ({short_date(last['date'])} "
                 f"{html.escape(last.get('by', ''))}).</div>")
    ch = entry["checks"]
    h.append("<div class='meta'>" + (f"Checked ×{len(ch)} · last check #{ch[-1]['n']} on {short_date(ch[-1]['date'])}"
                                     + (f" by {html.escape(ch[-1]['by'])}" if ch[-1].get("by") else "") if ch else "Not marked checked yet.") + "</div>")
    h.append(f"<div class='bar'><i style='width:{100 * done / tot if tot else 100:.1f}%;background:#4caf50'></i>"
             f"<span>Flagged lines done: {done} / {tot} ({pct}%)</span></div><div class='bars'>")
    for s in SEV_ORDER:
        d, t = per[s]
        if t:
            h.append(f"<div class='bar'><i class='{s}' style='width:{100 * d / t:.1f}%'></i><span>{SEV_LABEL[s]}: {d}/{t} words in lines done</span></div>")
    h.append("</div><div class='stats'>")
    h.append(f"<div class='stat on' data-st='all'><b>{tot}</b>lines flagged</div>")
    for k in ("todo", "fixed", "ok", "incheck"):
        h.append(f"<div class='stat' data-st='{k}'><b>{counts[k]}</b><span class='st {k}'>{STATUS_LABEL[k]}</span></div>")
    h.append("</div>")
    if not records:
        h.append("<h2>✔ Nothing found.</h2>")
    else:
        wc = {}
        for r in records:
            for w in r["words"]:
                wc[(w[0].lower(), w[1])] = wc.get((w[0].lower(), w[1]), 0) + 1
        h.append("<h2>Words found <span class='note'>(click a word to show only its lines; click a box above to show "
                 "only To do / Fixed / OK / In check)</span></h2><div class='words'>")
        for (w, sev), n in sorted(wc.items(), key=lambda kv: (SEV_ORDER.index(kv[0][1]), -kv[1], kv[0][0])):
            h.append(f"<span class='w {sev}' data-w='{html.escape(w)}'>{html.escape(w)} ×{n}</span>")
        h.append("</div><h2>Flagged lines <span class='note'>(click a cue number to copy it · Ctrl+G in Subtitle Edit)</span></h2>")
        h.append("<table><tr><th>Cue</th><th>Time</th><th>Subtitle</th><th>Found</th><th>Review</th></tr>")
        for r in sorted(records, key=lambda r: r["n"]):
            raw = r["text"]
            t, idx = plain_map(raw)
            hits = r.get("hits") or []
            out, pos = [], 0
            for x in hits:
                if x["start"] < pos or x["end"] > len(t):
                    continue
                out.append(html.escape(t[pos:x["start"]]))
                out.append(f"<mark class='{x['sev']}'>{html.escape(t[x['start']:x['end']])}</mark>")
                pos = x["end"]
            out.append(html.escape(t[pos:]))
            found = "".join(
                f"<div><span class='tag {w[1]}'>{SEV_LABEL[w[1]]}</span><b>{html.escape(w[0])}</b> · "
                f"{html.escape(cats.get(w[2], w[2]))}</div>" for w in r["words"])
            st = rec_status(r)
            m = r["marks"][-1] if r.get("marks") else {}
            rev = f"<span class='st {st}'>{STATUS_LABEL[st]}</span>"
            if m and st != "todo":
                rev += f"<div class='note'>{short_date(m.get('date', ''))}{' by ' + html.escape(m['by']) if m.get('by') else ''}{' · corrected' if m.get('corrected') else ''}</div>"
            if m.get("why"):
                rev += f"<div class='note'>{html.escape(m['why'])}</div>"
            words = " ".join(html.escape(w[0].lower()) for w in r["words"])
            h.append(f"<tr data-st='{st}' data-words='{words}' class='{'done' if st != 'todo' else ''}'>"
                     f"<td><span class='cue' data-n='{r['n']}'>#{r['n']}</span></td><td class='tc'>{fmt_ts(r.get('startMs', 0))}</td>"
                     f"<td>{''.join(out).replace(chr(10), '<br>').replace(chr(13), '')}</td><td>{found}</td><td>{rev}</td></tr>")
        h.append("</table>")
    if ch:
        h.append("<h2>Checks of this file</h2><table><tr><th>Check</th><th>Date</th><th>By</th><th>Lines flagged</th>"
                 "<th>✎ Fixed</th><th>✓ OK</th><th>✓ In check</th></tr>")
        for c in ch:
            h.append(f"<tr><td>#{c['n']}</td><td>{short_date(c['date'])}</td><td>{html.escape(c.get('by', ''))}</td><td>{c.get('flagged', '')}</td>"
                     f"<td>{c.get('fixed', '')}</td><td>{c.get('ok', '')}</td><td>{c.get('incheck', '')}</td></tr>")
        h.append("</table>")
    h.append(f"<div class='foot'>Profanity review {VERSION} · {COPYRIGHT} · MIT License · word lists: Lingopie Profanity Scanner V8.1</div>")
    h.append("""<script>
var sel=null, st='all';
function apply(){document.querySelectorAll('tr[data-words]').forEach(function(tr){
  var okw=!sel||(' '+tr.dataset.words+' ').indexOf(' '+sel+' ')>=0||tr.dataset.words.indexOf(sel)>=0;
  var oks=st==='all'||tr.dataset.st===st; tr.style.display=okw&&oks?'':'none'})}
document.querySelectorAll('.w').forEach(function(w){w.onclick=function(){
  sel = sel===w.dataset.w ? null : w.dataset.w;
  document.querySelectorAll('.w').forEach(function(x){x.classList.toggle('on', x.dataset.w===sel)}); apply()}});
document.querySelectorAll('.stat').forEach(function(s){s.onclick=function(){
  st = st===s.dataset.st ? 'all' : s.dataset.st;
  document.querySelectorAll('.stat').forEach(function(x){x.classList.toggle('on', x.dataset.st===st)}); apply()}});
document.querySelectorAll('.cue').forEach(function(c){c.onclick=function(){
  var n=c.dataset.n, o=c.textContent, done=function(){c.textContent='copied ✓';setTimeout(function(){c.textContent=o},900)};
  if(navigator.clipboard){navigator.clipboard.writeText(n).then(done,function(){})}
  else{var t=document.createElement('textarea');t.value=n;document.body.appendChild(t);t.select();document.execCommand('copy');t.remove();done()}
}});
</script></body></html>""")
    with open(path, "w", encoding="utf-8") as f:
        f.write("".join(h))


# ------------------------------------------------------------------ plugin I/O
def main(req_path):
    with open(req_path, encoding="utf-8-sig") as f:
        req = json.load(f)
    resp_path = req.get("responseFilePath") or os.path.join(os.path.dirname(req_path), "response.json")
    data_dir = req.get("pluginDataDirectory") or os.path.join(HERE, "data")
    os.makedirs(data_dir, exist_ok=True)
    log_path = os.path.join(data_dir, "last_run.log")
    sys.stdout = sys.stderr = open(log_path, "w", encoding="utf-8", errors="replace", buffering=1)
    print(TITLE, VERSION, sys.version)

    def respond(status, message="", paragraphs=None, settings=None):
        out = {"apiVersion": 1, "status": status, "message": message}
        if paragraphs is not None:
            out["subtitle"] = {"paragraphs": paragraphs}
            out["undoDescription"] = "Profanity review"
        if settings is not None:
            out["settings"] = settings
            out["settingsVersion"] = 1
        with open(resp_path, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False)
        print("response:", status, message)

    matcher = root = None
    try:
        if req.get("requestType", "run") != "run":
            return respond("cancelled")
        paragraphs = (req.get("subtitle") or {}).get("paragraphs") or []
        if not paragraphs:
            return respond("error", "Profanity review: the subtitle has no lines.")
        opts = dict(DEFAULTS)
        if isinstance(req.get("settings"), dict):
            opts.update({k: v for k, v in req["settings"].items() if k in DEFAULTS})
        sub_file = (req.get("subtitle") or {}).get("fileName") or ""
        sub_name = os.path.basename(sub_file) or "(unsaved subtitle)"
        selected = set(req.get("selectedIndices") or [])
        store = Store(data_dir)
        key = Store.key(sub_file, sub_name)

        import tkinter as tk
        root = tk.Tk()
        root.withdraw()
        answer = ask_options(root, opts, len(selected), len(paragraphs),
                             quick_guess([plain(p.get("text")) for p in paragraphs[:300]]), data_dir, sub_name, store)
        if answer is None:
            return respond("cancelled")
        opts = answer["opts"]
        print("options:", json.dumps(opts, ensure_ascii=False))
        settings_out = {k: opts[k] for k in DEFAULTS}
        targets = (sorted(selected) if opts["only_selected"] and len(selected) > 1 else list(range(len(paragraphs))))

        if answer["action"] == "clear":
            n = 0
            for p in paragraphs:
                old = p.get("bookmark")
                new = merge_bookmark(old, None)
                if new != old:
                    n += 1
                    if new is None:
                        p.pop("bookmark", None)
                    else:
                        p["bookmark"] = new
            return respond("ok", f"Profanity review: removed {n} [PROFANITY] bookmark(s). Your marks and checks are kept.",
                           paragraphs, settings_out)

        try:
            matcher = Matcher()
        except ImportError:
            return respond("error", "Profanity review needs the Python package 'mini-racer'. "
                                    "Run INSTALL.bat (Windows) or INSTALL.command (Mac) in the plugin folder.")
        langs = ["fr", "en"] if opts["language"] == "both" else [opts["language"]]
        idx = [i for i in targets if not paragraphs[i].get("isComment")]
        texts = [plain(paragraphs[i].get("text")) for i in idx]
        det = matcher.detect(texts[:400])
        print("detected:", det)
        if det.get("code") and det.get("confidence", 0) >= 0.5 and det["code"] not in langs:
            new_langs = ask_language(root, det, langs)
            if new_langs is None:
                return respond("cancelled")
            if new_langs != langs:
                langs = new_langs
                opts["language"] = langs[0]
                settings_out["language"] = langs[0]
        scanner = Scanner(matcher, langs, opts, data_dir)
        hits = scanner.scan(texts)
        hits_by_idx = {i: hs for i, hs in zip(idx, hits) if hs}
        cats = matcher.categories()

        entry = store.get(key) or new_entry(sub_file, sub_name)
        entry.update(path=sub_file, name=sub_name, folder=os.path.dirname(sub_file) if sub_file else "")
        changed = changed_since_check(entry, paragraphs)
        records = reconcile(entry, paragraphs, idx, hits_by_idx, langs, set(opts["severities"]), opts.get("initials", ""))
        entry["_paragraphs"] = paragraphs
        entry["lastScan"] = now_iso()
        store.put(key, entry)
        if sub_file:
            report = os.path.splitext(sub_file)[0] + ".profanity.html"
            if not os.path.isdir(os.path.dirname(report) or "."):
                report = os.path.join(data_dir, "report.profanity.html")
        else:
            report = os.path.join(data_dir, "report.profanity.html")

        app = ReviewWindow(root, entry, records, scanner, store, key, opts, sub_name, langs, changed, report)
        app.win.wait_window()
        opts["initials"] = app.initials or opts.get("initials", "")
        settings_out["initials"] = opts["initials"]
        entry.pop("_paragraphs", None)
        if not app.result["apply"]:
            if sub_file:
                store.save()
            return respond("cancelled", "Profanity review: closed without changes.", None, settings_out)

        # corrections typed in the review window
        n_edit = 0
        for r in records:
            if "_edit" not in r or r.get("_i") is None:
                continue
            p = paragraphs[r["_i"]]
            old = p.get("text") or ""
            nl = "\r\n" if "\r\n" in old else "\n"
            new = r["_edit"].replace("\r\n", "\n").replace("\n", nl)
            if new != old:
                p["text"] = new
                r["text"] = new
                r["hits"] = r.get("_hits", [])
                if r["hits"]:
                    r["words"] = words_of(r["hits"])
                n_edit += 1
        # bookmarks: only lines still To do keep one
        notes = {r["_i"]: note_for(words_of(r["hits"])) for r in records
                 if r.get("_i") is not None and rec_status(r) == "todo" and r.get("hits")}
        for i in targets:
            p = paragraphs[i]
            new = merge_bookmark(p.get("bookmark"), notes.get(i))
            if new is None:
                p.pop("bookmark", None)
            else:
                p["bookmark"] = new
        if sub_file:
            store.save()
        write_report(report, sub_name, entry, records, opts, langs, scanner.forms, cats, len(idx), changed)
        if opts["open_report"] and records:
            open_file(report)
        (done, tot), per = progress(records)
        msg = (f"Profanity review: {tot} flagged line(s), {done} done ({len(notes)} still bookmarked [PROFANITY])"
               + (f", {n_edit} line(s) corrected" if n_edit else "") + f". Report: {report}") if records else "Profanity review: nothing found."
        if not sub_file:
            msg += " (Save the subtitle first to keep the review history.)"
        return respond("ok", msg, paragraphs, settings_out)
    except Exception as e:
        traceback.print_exc()
        respond("error", f"Profanity review failed: {e}\nDetails: {log_path}")
    finally:
        if matcher:
            matcher.close()
        if root:
            try:
                root.destroy()
            except Exception:
                pass


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--version":
        print(f"{TITLE} {VERSION} - {COPYRIGHT} - MIT License")
        os._exit(0)
    main(sys.argv[1])
    try:
        sys.stdout.flush()
    except Exception:
        pass
    os._exit(0)                  # never leave Subtitle Edit waiting on a lingering thread

# Profanity review (French, English, Greek) 2.0 – Subtitle Edit 5.4 plugin (Windows and Mac)

**Author:** Fabrice B. MOUVEAU · © 2026 · Free and open source under the MIT License (see `LICENSE.txt`).

Finds swear words, insults, sexual or vulgar language, slurs, drug/violence vocabulary and censored forms
(`P**ain`) in **French, English and Greek** subtitles, then lets you **review every flagged line** right in
Subtitle Edit: mark it **✓ OK** or **✎ Fixed**, or correct it in place, with progress bars, undo,
**✓ Mark file checked** and a history of all your checks – the review workflow of the Lingopie Profanity
Scanner V8.1, for subtitle files.

It uses the **word lists, Greek pack and matcher of the Lingopie Profanity Scanner V8.1, unchanged**
(the `lingopie` folder), run in Chrome's own JavaScript engine: a line is flagged here exactly as the
extension flags it (French 2,688 forms, English 4,280, Greek 20,776 with Greeklish; whole words,
conjugations and plurals, *cul-de-sac* / *un baiser* not flagged, *Merdeeee* caught, Greek tonos kept
(μαλάκα ≠ μαλακά), English swear words in Greek lines, and so on).

## Install (once)
**Windows**
1. Copy the **`Profanity Review`** folder into Subtitle Edit's `Plugins` folder
   (`C:\Users\<you>\AppData\Roaming\Subtitle Edit\Plugins\Profanity Review`).
2. Double-click **INSTALL.bat** (installs `mini-racer`, about 20 MB). Needs Python 3 from python.org
   with *Add python.exe to PATH* ticked.
3. Restart Subtitle Edit. **Plugins › Profanity review (French, English, Greek)**, or **Ctrl+Alt+Shift+P**.

**Mac**
1. In Subtitle Edit: **Plugins › Manage plugins… › Open containing folder**, and drag the
   **`Profanity Review`** folder in.
2. Open **Terminal**, type `bash ` (with a space), drag **INSTALL.command** into the window, press Return.
   Needs Python 3 from python.org (it includes tkinter, which the windows need).
3. Restart Subtitle Edit.

This plugin is separate from *Profanity check* 1.2: both can stay installed.

## 1. Options
| Option | |
|---|---|
| Language of the subtitles | French, English, Greek, or French + English (mixed dialogue). Guessed from the text. |
| Words to flag | Any combination of **Strong**, **Medium**, **Mild** and **Check** (innocent meaning possible). Quick choices: **Kids – everything**, **Adults – no Mild**. |
| Check-in-context words, drugs/violence, censored forms | On by default, as in the extension. |
| English swear words in Greek subtitles | *Fuck off, Bullshit, WTF*: on by default, as in the extension. |
| My words › Import… | The files the extension exports (**Words** tab › *Export my words*): `fr_`, `en_`, `el_profanity_words.json`. Your words, switched-off words and "Do not consider" lists are then used here too. |
| Your initials | Saved with every OK, Fixed and check, as in the extension. |
| Checks history… | Opens the history without checking anything. |
| Remove [PROFANITY] bookmarks | Removes this plugin's bookmarks only. Your marks and checks are kept. |

**Language warning** – before checking, the plugin reads the subtitle with the extension's own language
detector. If it looks like another of the three languages, you choose **Switch to Greek and check**,
**Check as French anyway** or **Cancel**. If it looks like a language the plugin does not check
(Spanish, German…), it says so: **Check anyway** or **Cancel**.

## 2. Review window – Results tab
One card per flagged line: cue number (click to copy it, then Ctrl+G in Subtitle Edit), time, the words
found in their strength colour, and the line with the words highlighted.
- **✓ OK** – the words are innocent here. The line is not bookmarked and is not flagged again in this file.
- **✎ Fixed** – you corrected the line.
- **Correct the line in the card**: the words are checked again as you type. When none is left, the line
  is marked **✎ Fixed (corrected)** by itself. Your correction goes into Subtitle Edit when you click
  **Apply and close** (one Ctrl+Z step).
- **OK ↔ Fixed**: click the other button to change a mark at any time; it corrects the mark, it does not
  count the line twice. Clicking the pressed button again (before the next check) removes the mark.
- **↶** on a card removes its last mark (the one before comes back).
- **Undo bar**: after every OK, Fixed, ↶ or *Mark file checked*, a dark bar at the bottom says what was done,
  with **↶ Undo** (30 seconds, until the next action).
- **Progress**: a bar of the flagged lines done, and one bar per strength (words in lines done).
- **Show** All / To do / Done, tick or untick a strength, or search a word.
- **✓ Mark file checked**: check #1, #2… with the date and your initials. Lines still To do become
  **✓ In check**. **↶ Undo check #n** is at the top.
- **⚠ New file**: when the subtitle has changed since the last check, an orange banner says how many lines differ.

**Apply and close** (or closing the window) updates Subtitle Edit: only lines still **To do** keep a
`[PROFANITY] Strong: putain · Medium: bordel` bookmark, so *Go to next bookmark* takes you through what is
left. **Cancel** changes nothing.

**Next run on the same file**: lines whose words are gone are marked **✎ Fixed** by themselves; OK lines
stay quiet; a line marked Fixed or OK that now has new flagged words comes back To do (the card says why).

## 3. Checks tab (history)
Every file you reviewed, grouped by folder (= the show): times checked (×1, ×2…), last check, % done,
✎ Fixed / ✓ OK / ✓ In check / To do. Select a file to see its lines (words, mark, date, initials,
"corrected"), or the **Words reviewed in the selected folder**: every word, how many lines were Fixed,
OK or In check, and where (episode02 L12, L40). Search a folder, file or word. **↶ Undo last check of
this file**, **Open its report**, **Forget this file**.

The history is saved in `reviews.json` in Subtitle Edit's `Plugins/Data/Profanity review (French, English, Greek)`
folder. Save the subtitle before checking it, otherwise its review is not kept.

## 4. Report
`name.profanity.html` next to the subtitle: progress bars, totals per status (click one to show only those
lines), the words found (click one to show only its lines), every flagged line with its review mark, and
the checks of the file.

## Updating the word lists
When you update the extension, copy its new `lexicon*.js`, `langs.js`, `matcher.js` and `packs/el.json`
into the `lingopie` folder here. Nothing else needs to change.

Logs: `launcher.log` (this folder) and `last_run.log` (the plugin's data folder).

## Author and licence
Profanity review and the Lingopie Profanity Scanner were created by **Fabrice B. MOUVEAU**.
Copyright © 2026 Fabrice B. MOUVEAU. Released under the MIT License: you may use, copy, change and share
it, including for commercial work, as long as the copyright notice and `LICENSE.txt` stay with every copy.

#!/bin/bash
# Profanity review - one-time setup on a Mac.
# Copyright (c) 2026 Fabrice B. MOUVEAU. MIT License (see LICENSE.txt).
#
# Run it from Terminal (works even when macOS blocks downloaded files):
#     bash   <drag this file into the Terminal window>   <press Return>
# Optional: give a specific Python as the second word:  bash INSTALL.command /path/to/python3

cd "$(dirname "$0")" || exit 1
HERE="$(pwd)"

finish() {
    echo
    read -r -p "Press Return to close this window. " _
    exit "$1"
}

echo "Profanity review - setting up on this computer"
echo "----------------------------------------------"

# 1. Unblock the downloaded files (macOS quarantine) and make the launcher runnable.
if command -v xattr >/dev/null 2>&1; then
    xattr -dr com.apple.quarantine "$HERE" 2>/dev/null
fi
chmod +x "$HERE"/*.sh "$HERE"/*.command 2>/dev/null
echo "Plugin files unblocked."

# 2. Find Python 3 (same order as the plugin launcher).
PY="$1"
if [ -z "$PY" ]; then
    for p in /Library/Frameworks/Python.framework/Versions/Current/bin/python3 \
             /opt/homebrew/bin/python3 /usr/local/bin/python3 /opt/local/bin/python3; do
        if [ -x "$p" ]; then PY="$p"; break; fi
    done
fi
if [ -z "$PY" ] && [ -x /usr/bin/python3 ]; then
    if [ "$(uname)" != "Darwin" ] || xcode-select -p >/dev/null 2>&1; then
        PY=/usr/bin/python3
    fi
fi
if [ -z "$PY" ] || ! "$PY" -c "import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)" 2>/dev/null; then
    echo
    echo "Python 3 is not installed (or is older than 3.8)."
    echo "Install it from https://www.python.org/downloads/macos/"
    echo "(the 'macOS 64-bit universal2 installer'), then run this setup again."
    if command -v open >/dev/null 2>&1; then
        open "https://www.python.org/downloads/macos/"
    fi
    finish 1
fi
echo "Python: $PY ($("$PY" --version 2>&1))"

# 3. Install mini-racer (Chrome's JavaScript engine, runs the extension's word lists).
pip_install() {
    "$PY" -m pip install --upgrade "$1" \
    || "$PY" -m pip install --user --upgrade "$1" \
    || "$PY" -m pip install --user --break-system-packages --upgrade "$1"
}
if ! "$PY" -m pip --version >/dev/null 2>&1; then
    "$PY" -m ensurepip --upgrade >/dev/null 2>&1
fi
echo
echo "Installing mini-racer..."
pip_install mini-racer

# 4. Check and remember this Python for the plugin.
echo
ok=1
if "$PY" -c "from py_mini_racer import MiniRacer; MiniRacer().eval('1+1')" 2>/dev/null; then
    echo "OK  mini-racer"
else
    echo "PROBLEM: mini-racer could not be installed for $PY."
    ok=0
fi
if "$PY" -c "import tkinter; tkinter.Tcl()" 2>/dev/null; then
    echo "OK  tkinter (windows)"
else
    echo "PROBLEM: tkinter is missing: the plugin's windows cannot open."
    echo "    Use the Python from python.org (it includes tkinter),"
    echo "    or with Homebrew run:  brew install python-tk"
    ok=0
fi
if [ "$ok" -ne 1 ]; then
    echo "Send a screenshot of this window to whoever supports the plugin."
    finish 1
fi
echo "$PY" > "$HERE/python_path.txt"
echo
echo "Done. Restart Subtitle Edit: the Plugins menu now has 'Profanity review (French, English, Greek)'."
finish 0

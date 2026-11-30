@echo off
chcp 65001 >nul
rem Profanity review - Copyright (c) 2026 Fabrice B. MOUVEAU. MIT License (see LICENSE.txt).
echo Installing what the Profanity review plugin needs (mini-racer = Chrome's JavaScript engine for Python)...
where py >nul 2>nul && (set "PY=py -3") || (set "PY=python")
%PY% -m pip install --upgrade mini-racer
echo.
%PY% -c "from py_mini_racer import MiniRacer; MiniRacer().eval('1+1'); import tkinter; print('OK: mini-racer and tkinter are ready.')" || echo PROBLEM: see the messages above. Python from python.org includes tkinter.
echo.
echo Done. Restart Subtitle Edit.
pause

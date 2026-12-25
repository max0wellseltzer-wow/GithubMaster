@echo off
rem Double-click me: the workbench opens in your browser. It uses no Claude.
title GHM workbench
cd /d "%~dp0"
set "PY=py -3"
where py >nul 2>nul || set "PY=python"
%PY% -B "%~dp0workbench.py" %*
if errorlevel 1 pause

@echo off
rem Double-click: sets FLYOVER up in this folder (first time about two minutes) and opens the website.
cd /d "%~dp0"
where python >nul 2>nul || (echo Python 3.11 or newer is needed: https://www.python.org/downloads/ & pause & exit /b 1)
if not exist .venv\Scripts\python.exe python -m venv .venv || (pause & exit /b 1)
echo Getting the libraries ready. The first time this takes a minute or two.
.venv\Scripts\python -m pip install -q --disable-pip-version-check -r requirements.txt || (pause & exit /b 1)
.venv\Scripts\python -m flyover serve --open
pause
